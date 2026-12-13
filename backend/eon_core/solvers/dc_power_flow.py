"""M05 — Generalized MATPOWER-Compatible DC Power Flow Solver."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve

from eon_core.network.topology import TopologySummary, build_topology
from eon_core.schemas import (
    ConvergenceStatus,
    FeasibilityStatus,
    NetworkCase,
    OptimalityStatus,
)


@dataclass(frozen=True)
class DcPowerFlowResult:
    v_ang_rad: np.ndarray
    v_ang_deg: np.ndarray
    branch_pf_mw: np.ndarray
    p_gen_bus_mw: np.ndarray
    p_loss_mw: float
    convergence_status: ConvergenceStatus
    feasibility_status: FeasibilityStatus
    optimality_status: OptimalityStatus
    violations: tuple[str, ...]


def solve_dc_power_flow(case: NetworkCase, topo: TopologySummary | None = None) -> DcPowerFlowResult:
    """Solve B_bus * theta + P_shift = C_g * P_G - P_L - P_shunt (theta_slack = 0)."""
    if topo is None:
        topo = build_topology(case)

    n = topo.n_bus
    m = len(topo.active_branches)
    s_base = case.base_mva

    rows: list[int] = []
    cols: list[int] = []
    vals: list[float] = []
    p_shift = np.zeros(n, dtype=np.float64)
    b_branch = np.zeros(m, dtype=np.float64)
    f_idx = np.zeros(m, dtype=np.int64)
    t_idx = np.zeros(m, dtype=np.int64)
    shift_rad = np.zeros(m, dtype=np.float64)

    for k, br in enumerate(topo.active_branches):
        if br.x_pu == 0.0:
            return DcPowerFlowResult(
                v_ang_rad=np.zeros(n),
                v_ang_deg=np.zeros(n),
                branch_pf_mw=np.zeros(m),
                p_gen_bus_mw=np.zeros(n),
                p_loss_mw=0.0,
                convergence_status=ConvergenceStatus.NON_CONVERGED,
                feasibility_status=FeasibilityStatus.NOT_EVALUATED,
                optimality_status=OptimalityStatus.NOT_APPLICABLE,
                violations=(f"Branch {br.branch_id} has zero reactance (x_pu=0)",),
            )
        i = topo.bus_id_to_idx[br.from_bus]
        j = topo.bus_id_to_idx[br.to_bus]
        bk = 1.0 / (br.x_pu * br.tap_ratio)
        phi = math.radians(br.shift_deg)

        b_branch[k] = bk
        f_idx[k] = i
        t_idx[k] = j
        shift_rad[k] = phi

        rows.extend((i, j, i, j))
        cols.extend((i, j, j, i))
        vals.extend((bk, bk, -bk, -bk))

        p_shift[i] -= bk * phi
        p_shift[j] += bk * phi

    b_bus = coo_matrix((vals, (rows, cols)), shape=(n, n), dtype=np.float64).tocsc()
    b_bus.sum_duplicates()

    p_gen_pu = np.zeros(n, dtype=np.float64)
    for gen in case.generators:
        if gen.in_service:
            p_gen_pu[topo.bus_id_to_idx[gen.bus_id]] += gen.p_mw / s_base

    p_load_pu = np.zeros(n, dtype=np.float64)
    for load in case.loads:
        if load.in_service:
            p_load_pu[topo.bus_id_to_idx[load.bus_id]] += load.p_mw / s_base

    p_shunt_pu = np.array([b.g_shunt_mw / s_base for b in case.buses], dtype=np.float64)

    rhs = p_gen_pu - p_load_pu - p_shunt_pu - p_shift
    slack_idx = topo.slack_indices[0]
    keep = np.array([i for i in range(n) if i != slack_idx], dtype=np.int64)

    theta = np.zeros(n, dtype=np.float64)
    if len(keep) > 0:
        b_red = b_bus[keep, :][:, keep]
        theta_red = spsolve(b_red, rhs[keep])
        if not np.all(np.isfinite(theta_red)):
            return DcPowerFlowResult(
                v_ang_rad=np.zeros(n),
                v_ang_deg=np.zeros(n),
                branch_pf_mw=np.zeros(m),
                p_gen_bus_mw=np.zeros(n),
                p_loss_mw=0.0,
                convergence_status=ConvergenceStatus.NON_CONVERGED,
                feasibility_status=FeasibilityStatus.NOT_EVALUATED,
                optimality_status=OptimalityStatus.NOT_APPLICABLE,
                violations=("Singular B_bus_red matrix in DC power flow",),
            )
        theta[keep] = theta_red

    # Reconstruct slack bus generation from nodal balance
    p_inj_pu = b_bus @ theta + p_shift
    p_gen_total_pu = p_gen_pu.copy()
    p_gen_total_pu[slack_idx] = p_inj_pu[slack_idx] + p_load_pu[slack_idx] + p_shunt_pu[slack_idx]

    branch_pf_pu = b_branch * (theta[f_idx] - theta[t_idx] - shift_rad)
    branch_pf_mw = branch_pf_pu * s_base

    violations: list[str] = []
    for k, br in enumerate(topo.active_branches):
        if br.rate_a_mva > 0.0 and abs(branch_pf_mw[k]) > br.rate_a_mva + 1e-5:
            violations.append(
                f"Branch {br.branch_id}: |P_f|={abs(branch_pf_mw[k]):.3f} MW > {br.rate_a_mva:.3f} MVA"
            )

    feasibility = FeasibilityStatus.FEASIBLE if not violations else FeasibilityStatus.INFEASIBLE
    return DcPowerFlowResult(
        v_ang_rad=theta,
        v_ang_deg=np.degrees(theta),
        branch_pf_mw=branch_pf_mw,
        p_gen_bus_mw=p_gen_total_pu * s_base,
        p_loss_mw=0.0,
        convergence_status=ConvergenceStatus.CONVERGED,
        feasibility_status=feasibility,
        optimality_status=OptimalityStatus.NOT_APPLICABLE,
        violations=tuple(violations),
    )
