"""M04 — Polar Newton-Raphson AC Power Flow Solver with Analytical Jacobian & Q-Limit Switching."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy.sparse import bmat, csc_matrix, diags
from scipy.sparse.linalg import spsolve

from eon_core.network.topology import TopologySummary, build_topology
from eon_core.network.ybus import YBusResult, build_ybus
from eon_core.schemas import (
    ConvergenceStatus,
    FeasibilityStatus,
    NetworkCase,
    OptimalityStatus,
)


@dataclass(frozen=True)
class AcPowerFlowResult:
    v_mag_pu: np.ndarray
    v_ang_rad: np.ndarray
    v_ang_deg: np.ndarray
    p_gen_bus_mw: np.ndarray
    q_gen_bus_mvar: np.ndarray
    branch_pf_mw: np.ndarray
    branch_qf_mvar: np.ndarray
    branch_pt_mw: np.ndarray
    branch_qt_mvar: np.ndarray
    p_loss_mw: float
    iterations: int
    max_mismatch_pu: float
    mismatch_history: tuple[float, ...]
    pv_converted_to_pq: tuple[int, ...]
    convergence_status: ConvergenceStatus
    feasibility_status: FeasibilityStatus
    optimality_status: OptimalityStatus
    violations: tuple[str, ...]


def compute_jacobian(
    y_bus: csc_matrix,
    v_complex: np.ndarray,
    non_slack_idx: np.ndarray,
    pq_idx: np.ndarray,
) -> csc_matrix:
    """Compute exact polar Newton-Raphson Jacobian J = [[dP/dtheta, dP/d|V|], [dQ/dtheta, dQ/d|V|]]."""
    n = len(v_complex)
    v_mag = np.abs(v_complex)
    i_bus = y_bus @ v_complex
    s_bus = v_complex * np.conj(i_bus)

    diag_v = diags(v_complex, 0, shape=(n, n), format="csc")
    diag_i_conj = diags(np.conj(i_bus), 0, shape=(n, n), format="csc")
    diag_v_norm = diags(v_complex / v_mag, 0, shape=(n, n), format="csc")

    # dS/dtheta = j * diag(V) * conj(diag(I) - Y_bus * diag(V))
    ds_dtheta = 1j * diag_v @ np.conj(diag_i_conj - y_bus @ diag_v).tocsc()
    # Wait: dS/dtheta = j * diag(V) * (diag(conj(I)) - conj(Y_bus) * diag(conj(V)))
    y_v_diag = (y_bus @ diag_v).conj().tocsc()
    ds_dtheta = 1j * diag_v @ (diag_i_conj - y_v_diag)
    ds_dvm = diag_v_norm @ diag_i_conj + diag_v @ (y_bus @ diag_v_norm).conj().tocsc()

    j11 = ds_dtheta.real[non_slack_idx, :][:, non_slack_idx]
    j12 = ds_dvm.real[non_slack_idx, :][:, pq_idx]
    j21 = ds_dtheta.imag[pq_idx, :][:, non_slack_idx]
    j22 = ds_dvm.imag[pq_idx, :][:, pq_idx]

    return bmat([[j11, j12], [j21, j22]], format="csc")


def solve_ac_power_flow(
    case: NetworkCase,
    topo: TopologySummary | None = None,
    ybus_res: YBusResult | None = None,
    tol: float = 1e-8,
    max_iter: int = 50,
    enforce_q_limits: bool = True,
) -> AcPowerFlowResult:
    """Solve AC power flow via sparse polar Newton-Raphson."""
    if topo is None:
        topo = build_topology(case)
    if ybus_res is None:
        ybus_res = build_ybus(case, topo)

    n = topo.n_bus
    m = len(topo.active_branches)
    s_base = case.base_mva
    y_bus = ybus_res.y_bus

    # Initialize voltage magnitudes & angles
    v_mag = np.array([b.v_mag_pu for b in case.buses], dtype=np.float64)
    v_ang = np.radians(np.array([b.v_ang_deg for b in case.buses], dtype=np.float64))

    # Apply generator voltage setpoints at PV/SLACK buses & aggregate P/Q
    p_gen_pu = np.zeros(n, dtype=np.float64)
    q_gen_pu = np.zeros(n, dtype=np.float64)
    q_min_bus_pu = np.full(n, -1e9, dtype=np.float64)
    q_max_bus_pu = np.full(n, 1e9, dtype=np.float64)
    has_gen = np.zeros(n, dtype=bool)

    for gen in case.generators:
        if gen.in_service:
            idx = topo.bus_id_to_idx[gen.bus_id]
            p_gen_pu[idx] += gen.p_mw / s_base
            q_gen_pu[idx] += gen.q_mvar / s_base
            if not has_gen[idx]:
                q_min_bus_pu[idx] = gen.q_min_mvar / s_base
                q_max_bus_pu[idx] = gen.q_max_mvar / s_base
                has_gen[idx] = True
            else:
                q_min_bus_pu[idx] += gen.q_min_mvar / s_base
                q_max_bus_pu[idx] += gen.q_max_mvar / s_base
            if idx in topo.pv_indices or idx in topo.slack_indices:
                v_mag[idx] = gen.v_set_pu

    p_load_pu = np.zeros(n, dtype=np.float64)
    q_load_pu = np.zeros(n, dtype=np.float64)
    for load in case.loads:
        if load.in_service:
            idx = topo.bus_id_to_idx[load.bus_id]
            p_load_pu[idx] += load.p_mw / s_base
            q_load_pu[idx] += load.q_mvar / s_base

    slack_set = set(topo.slack_indices)
    pv_list = list(topo.pv_indices)
    pq_list = list(topo.pq_indices)
    pv_converted: list[int] = []

    p_spec = p_gen_pu - p_load_pu
    q_spec = q_gen_pu - q_load_pu

    total_iters = 0
    mismatch_hist: list[float] = []
    converged = False

    max_q_loops = len(pv_list) + 2 if enforce_q_limits else 1
    for _q_loop in range(max_q_loops):
        non_slack_idx = np.array(sorted(pv_list + pq_list), dtype=np.int64)
        pq_idx = np.array(sorted(pq_list), dtype=np.int64)

        inner_converged = False
        for _it in range(max_iter):
            v_complex = v_mag * np.exp(1j * v_ang)
            s_calc = v_complex * np.conj(y_bus @ v_complex)
            dp = p_spec[non_slack_idx] - s_calc.real[non_slack_idx]
            dq = q_spec[pq_idx] - s_calc.imag[pq_idx]
            f_vec = np.concatenate((dp, dq))
            max_mis = float(np.max(np.abs(f_vec))) if len(f_vec) > 0 else 0.0
            mismatch_hist.append(max_mis)

            if max_mis < tol:
                inner_converged = True
                break

            j_mat = compute_jacobian(y_bus, v_complex, non_slack_idx, pq_idx)
            dx = spsolve(j_mat, f_vec)
            if not np.all(np.isfinite(dx)):
                inner_converged = False
                break

            n_ns = len(non_slack_idx)
            v_ang[non_slack_idx] += dx[:n_ns]
            v_mag[pq_idx] += dx[n_ns:]
            if np.any(v_mag <= 0.0):
                inner_converged = False
                break
            total_iters += 1

        if not inner_converged:
            converged = False
            break

        if not enforce_q_limits or not pv_list:
            converged = True
            break

        # Check PV reactive power limits
        v_complex = v_mag * np.exp(1j * v_ang)
        s_calc = v_complex * np.conj(y_bus @ v_complex)
        violated_bus: int | None = None
        for idx in list(pv_list):
            q_gen_req = float(s_calc.imag[idx] + q_load_pu[idx])
            if q_gen_req > q_max_bus_pu[idx] + 1e-6:
                q_spec[idx] = q_max_bus_pu[idx] - q_load_pu[idx]
                violated_bus = idx
                break
            if q_gen_req < q_min_bus_pu[idx] - 1e-6:
                q_spec[idx] = q_min_bus_pu[idx] - q_load_pu[idx]
                violated_bus = idx
                break

        if violated_bus is None:
            converged = True
            break

        pv_list.remove(violated_bus)
        pq_list.append(violated_bus)
        pv_converted.append(topo.idx_to_bus_id[violated_bus])

    if not converged:
        return AcPowerFlowResult(
            v_mag_pu=v_mag,
            v_ang_rad=v_ang,
            v_ang_deg=np.degrees(v_ang),
            p_gen_bus_mw=np.zeros(n),
            q_gen_bus_mvar=np.zeros(n),
            branch_pf_mw=np.zeros(m),
            branch_qf_mvar=np.zeros(m),
            branch_pt_mw=np.zeros(m),
            branch_qt_mvar=np.zeros(m),
            p_loss_mw=0.0,
            iterations=total_iters,
            max_mismatch_pu=mismatch_hist[-1] if mismatch_hist else float("inf"),
            mismatch_history=tuple(mismatch_hist),
            pv_converted_to_pq=tuple(pv_converted),
            convergence_status=ConvergenceStatus.NON_CONVERGED,
            feasibility_status=FeasibilityStatus.NOT_EVALUATED,
            optimality_status=OptimalityStatus.NOT_APPLICABLE,
            violations=("Newton-Raphson AC power flow failed to converge",),
        )

    v_complex = v_mag * np.exp(1j * v_ang)
    s_calc = v_complex * np.conj(y_bus @ v_complex)
    p_gen_out_pu = p_gen_pu.copy()
    q_gen_out_pu = q_gen_pu.copy()
    for idx in slack_set:
        p_gen_out_pu[idx] = s_calc.real[idx] + p_load_pu[idx]
        q_gen_out_pu[idx] = s_calc.imag[idx] + q_load_pu[idx]
    for idx in pv_list:
        q_gen_out_pu[idx] = s_calc.imag[idx] + q_load_pu[idx]
    for idx in pq_list:
        if has_gen[idx] and topo.idx_to_bus_id[idx] in pv_converted:
            q_gen_out_pu[idx] = q_spec[idx] + q_load_pu[idx]

    # Branch power flows at both terminals
    f_arr = np.array([topo.bus_id_to_idx[b.from_bus] for b in topo.active_branches], dtype=np.int64)
    t_arr = np.array([topo.bus_id_to_idx[b.to_bus] for b in topo.active_branches], dtype=np.int64)
    i_f = ybus_res.y_ff * v_complex[f_arr] + ybus_res.y_ft * v_complex[t_arr]
    i_t = ybus_res.y_tf * v_complex[f_arr] + ybus_res.y_tt * v_complex[t_arr]
    s_f = v_complex[f_arr] * np.conj(i_f) * s_base
    s_t = v_complex[t_arr] * np.conj(i_t) * s_base
    p_loss_mw = float(np.sum(s_f.real + s_t.real))

    violations: list[str] = []
    for idx, bus in enumerate(case.buses):
        if v_mag[idx] < bus.v_min_pu - 1e-5 or v_mag[idx] > bus.v_max_pu + 1e-5:
            violations.append(
                f"Bus {bus.bus_id}: |V|={v_mag[idx]:.4f} pu outside [{bus.v_min_pu}, {bus.v_max_pu}]"
            )
    for k, br in enumerate(topo.active_branches):
        if br.rate_a_mva > 0.0:
            sf_abs = abs(s_f[k])
            st_abs = abs(s_t[k])
            if max(sf_abs, st_abs) > br.rate_a_mva + 1e-4:
                violations.append(
                    f"Branch {br.branch_id}: max(|S_f|,|S_t|)={max(sf_abs, st_abs):.3f} MVA > {br.rate_a_mva:.3f}"
                )

    feasibility = FeasibilityStatus.FEASIBLE if not violations else FeasibilityStatus.INFEASIBLE
    return AcPowerFlowResult(
        v_mag_pu=v_mag,
        v_ang_rad=v_ang,
        v_ang_deg=np.degrees(v_ang),
        p_gen_bus_mw=p_gen_out_pu * s_base,
        q_gen_bus_mvar=q_gen_out_pu * s_base,
        branch_pf_mw=s_f.real,
        branch_qf_mvar=s_f.imag,
        branch_pt_mw=s_t.real,
        branch_qt_mvar=s_t.imag,
        p_loss_mw=p_loss_mw,
        iterations=total_iters,
        max_mismatch_pu=mismatch_hist[-1],
        mismatch_history=tuple(mismatch_hist),
        pv_converted_to_pq=tuple(pv_converted),
        convergence_status=ConvergenceStatus.CONVERGED,
        feasibility_status=feasibility,
        optimality_status=OptimalityStatus.NOT_APPLICABLE,
        violations=tuple(violations),
    )
