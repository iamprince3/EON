"""M14 — Multi-Period Energy Management System (24-Hour MILP Scheduling via SciPy HiGHS)."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import csc_matrix

from eon_core.resources.bess import compute_bess_energy_balance_error
from eon_core.schemas import (
    BessUnit,
    ConvergenceStatus,
    FeasibilityStatus,
    Generator,
    OptimalityStatus,
)


@dataclass(frozen=True)
class EmsResult:
    p_gen_mw: np.ndarray          # (ng, T)
    p_pv_disp_mw: np.ndarray      # (T,)
    p_wind_disp_mw: np.ndarray    # (T,)
    p_ch_mw: np.ndarray           # (T,)
    p_dis_mw: np.ndarray          # (T,)
    soc_trajectory: np.ndarray    # (T+1,)
    p_ens_mw: np.ndarray          # (T,)
    curtailment_mw: np.ndarray    # (T,)
    total_curtailment_mwh: float | None
    total_ens_mwh: float | None
    renewable_utilization_pct: float | None
    operating_cost: float | None
    quadratic_cost_note: str
    power_balance_error_mw: float | None   # epsilon_P = max_t |r_t|
    energy_balance_error_mwh: float | None # epsilon_E = sum_t |r_t| * dt
    bess_balance_error_mwh: float | None
    simultaneous_ch_dis_detected: bool
    convergence_status: ConvergenceStatus
    feasibility_status: FeasibilityStatus
    optimality_status: OptimalityStatus
    violations: tuple[str, ...]


def solve_ems_milp(
    generators: tuple[Generator, ...],
    bess: BessUnit,
    demand_mw: np.ndarray,
    pv_avail_mw: np.ndarray,
    wind_avail_mw: np.ndarray,
    dt_h: float = 1.0,
    curtailment_penalty: float = 10.0,
    ens_penalty: float = 10000.0,
    reserve_req_mw: np.ndarray | None = None,
    enforce_terminal_soc: bool = True,
) -> EmsResult:
    """Solve multi-period EMS (M14) using MILP (SciPy HiGHS) with binary BESS exclusivity."""
    active_gens = [g for g in generators if g.in_service]
    ng = len(active_gens)
    d = np.asarray(demand_mw, dtype=np.float64)
    pv_av = np.asarray(pv_avail_mw, dtype=np.float64)
    w_av = np.asarray(wind_avail_mw, dtype=np.float64)
    t_steps = len(d)

    if not (len(pv_av) == t_steps and len(w_av) == t_steps):
        raise ValueError("demand_mw, pv_avail_mw, and wind_avail_mw must have identical length")
    if dt_h <= 0.0:
        raise ValueError("dt_h must be positive")

    # Variable layout:
    # 0 .. ng*T - 1 : P_g[g, t] = g*T + t
    # offset_pv = ng*T .. +T-1 : P_pv_disp[t]
    # offset_w  = offset_pv + T .. +T-1 : P_wind_disp[t]
    # offset_ch = offset_w + T .. +T-1 : P_ch[t]
    # offset_dis = offset_ch + T .. +T-1 : P_dis[t]
    # offset_uc = offset_dis + T .. +T-1 : u_c[t] in {0,1}
    # offset_ud = offset_uc + T .. +T-1 : u_d[t] in {0,1}
    # offset_soc = offset_ud + T .. +T-1 : SOC[t+1] (end of step t)
    # offset_ens = offset_soc + T .. +T-1 : P_ens[t]
    off_pv = ng * t_steps
    off_w = off_pv + t_steps
    off_ch = off_w + t_steps
    off_dis = off_ch + t_steps
    off_uc = off_dis + t_steps
    off_ud = off_uc + t_steps
    off_soc = off_ud + t_steps
    off_ens = off_soc + t_steps
    n_vars = off_ens + t_steps

    c_obj = np.zeros(n_vars, dtype=np.float64)
    lb = np.zeros(n_vars, dtype=np.float64)
    ub = np.zeros(n_vars, dtype=np.float64)
    integrality = np.zeros(n_vars, dtype=np.int64)

    has_quad = any(g.cost_a > 0.0 for g in active_gens)
    for g_idx, gen in enumerate(active_gens):
        # Linearized marginal slope at midpoint if quadratic term exists, else exact cost_b
        p_mid = 0.5 * (gen.p_min_mw + gen.p_max_mw)
        slope = gen.cost_b + 2.0 * gen.cost_a * p_mid if gen.cost_a > 0.0 else gen.cost_b
        for t in range(t_steps):
            idx = g_idx * t_steps + t
            c_obj[idx] = slope * dt_h
            lb[idx] = gen.p_min_mw
            ub[idx] = gen.p_max_mw

    for t in range(t_steps):
        c_obj[off_pv + t] = -curtailment_penalty * dt_h
        lb[off_pv + t] = 0.0
        ub[off_pv + t] = pv_av[t]

        c_obj[off_w + t] = -curtailment_penalty * dt_h
        lb[off_w + t] = 0.0
        ub[off_w + t] = w_av[t]

        lb[off_ch + t] = 0.0
        ub[off_ch + t] = bess.p_ch_max_mw
        lb[off_dis + t] = 0.0
        ub[off_dis + t] = bess.p_dis_max_mw

        lb[off_uc + t] = 0.0
        ub[off_uc + t] = 1.0
        integrality[off_uc + t] = 1

        lb[off_ud + t] = 0.0
        ub[off_ud + t] = 1.0
        integrality[off_ud + t] = 1

        lb[off_soc + t] = bess.soc_min
        ub[off_soc + t] = bess.soc_max

        c_obj[off_ens + t] = ens_penalty * dt_h
        lb[off_ens + t] = 0.0
        ub[off_ens + t] = d[t]

    if enforce_terminal_soc:
        lb[off_soc + t_steps - 1] = max(bess.soc_min, bess.soc_init)

    rows: list[int] = []
    cols: list[int] = []
    vals: list[float] = []
    lhs: list[float] = []
    rhs: list[float] = []
    row_id = 0

    def _add_row(entries: list[tuple[int, float]], lo: float, hi: float) -> None:
        nonlocal row_id
        for col, val in entries:
            rows.append(row_id)
            cols.append(col)
            vals.append(val)
        lhs.append(lo)
        rhs.append(hi)
        row_id += 1

    decay = (1.0 - bess.sigma_h) ** dt_h
    for t in range(t_steps):
        # 1. Power balance
        bal_entries = [(g * t_steps + t, 1.0) for g in range(ng)]
        bal_entries.extend([
            (off_pv + t, 1.0),
            (off_w + t, 1.0),
            (off_dis + t, 1.0),
            (off_ch + t, -1.0),
            (off_ens + t, 1.0),
        ])
        _add_row(bal_entries, d[t], d[t])

        # 2. BESS SOC evolution
        soc_entries = [
            (off_soc + t, 1.0),
            (off_ch + t, -(dt_h / bess.e_cap_mwh) * bess.eta_ch),
            (off_dis + t, (dt_h / bess.e_cap_mwh) / bess.eta_dis),
        ]
        if t == 0:
            _add_row(soc_entries, decay * bess.soc_init, decay * bess.soc_init)
        else:
            soc_entries.append((off_soc + t - 1, -decay))
            _add_row(soc_entries, 0.0, 0.0)

        # 3. Binary charge/discharge exclusivity
        _add_row([(off_uc + t, 1.0), (off_ud + t, 1.0)], -np.inf, 1.0)
        _add_row([(off_ch + t, 1.0), (off_uc + t, -bess.p_ch_max_mw)], -np.inf, 0.0)
        _add_row([(off_dis + t, 1.0), (off_ud + t, -bess.p_dis_max_mw)], -np.inf, 0.0)

        # 4. Optional spinning reserve requirement
        if reserve_req_mw is not None and reserve_req_mw[t] > 0.0:
            sum_pmax = sum(g.p_max_mw for g in active_gens)
            _add_row(
                [(g * t_steps + t, 1.0) for g in range(ng)],
                -np.inf,
                sum_pmax - float(reserve_req_mw[t]),
            )

    # 5. Generator ramp constraints
    for g_idx, gen in enumerate(active_gens):
        for t in range(1, t_steps):
            if gen.ramp_up_mw_h is not None:
                _add_row(
                    [(g_idx * t_steps + t, 1.0), (g_idx * t_steps + t - 1, -1.0)],
                    -np.inf,
                    gen.ramp_up_mw_h * dt_h,
                )
            if gen.ramp_down_mw_h is not None:
                _add_row(
                    [(g_idx * t_steps + t, 1.0), (g_idx * t_steps + t - 1, -1.0)],
                    -gen.ramp_down_mw_h * dt_h,
                    np.inf,
                )

    a_mat = csc_matrix((vals, (rows, cols)), shape=(row_id, n_vars), dtype=np.float64)
    res = milp(
        c=c_obj,
        integrality=integrality,
        bounds=Bounds(lb, ub),
        constraints=LinearConstraint(a_mat, np.array(lhs), np.array(rhs)),
    )

    if not res.success:
        is_inf = res.status == 2
        return EmsResult(
            p_gen_mw=np.zeros((ng, t_steps)),
            p_pv_disp_mw=np.zeros(t_steps),
            p_wind_disp_mw=np.zeros(t_steps),
            p_ch_mw=np.zeros(t_steps),
            p_dis_mw=np.zeros(t_steps),
            soc_trajectory=np.full(t_steps + 1, bess.soc_init),
            p_ens_mw=np.zeros(t_steps),
            curtailment_mw=np.zeros(t_steps),
            total_curtailment_mwh=None,
            total_ens_mwh=None,
            renewable_utilization_pct=None,
            operating_cost=None,
            quadratic_cost_note="EMS optimization did not succeed; metrics not evaluated.",
            power_balance_error_mw=None,
            energy_balance_error_mwh=None,
            bess_balance_error_mwh=None,
            simultaneous_ch_dis_detected=False,
            convergence_status=ConvergenceStatus.NON_CONVERGED,
            feasibility_status=FeasibilityStatus.INFEASIBLE if is_inf else FeasibilityStatus.NOT_EVALUATED,
            optimality_status=OptimalityStatus.INFEASIBLE if is_inf else OptimalityStatus.NOT_EVALUATED,
            violations=(res.message,),
        )

    x = np.asarray(res.x, dtype=np.float64)
    p_gen = x[:off_pv].reshape((ng, t_steps))
    p_pv = x[off_pv:off_w]
    p_w = x[off_w:off_ch]
    p_ch = x[off_ch:off_dis]
    p_dis = x[off_dis:off_uc]
    soc_traj = np.concatenate(([bess.soc_init], x[off_soc:off_ens]))
    p_ens = x[off_ens:]

    r_t = np.sum(p_gen, axis=0) + p_pv + p_w + p_dis - p_ch + p_ens - d
    eps_p = float(np.max(np.abs(r_t)))
    eps_e = float(np.sum(np.abs(r_t)) * dt_h)
    bess_err = compute_bess_energy_balance_error(bess, soc_traj, p_ch, p_dis, dt_h)
    sim_ch_dis = bool(np.any((p_ch > 1e-6) & (p_dis > 1e-6)))

    curt_mw = np.maximum(0.0, (pv_av - p_pv) + (w_av - p_w))
    tot_curt = float(np.sum(curt_mw) * dt_h)
    tot_ens = float(np.sum(p_ens) * dt_h)
    tot_re_avail = float(np.sum(pv_av + w_av) * dt_h)
    tot_re_disp = float(np.sum(p_pv + p_w) * dt_h)
    re_util = (100.0 * tot_re_disp / tot_re_avail) if tot_re_avail > 0.0 else 100.0

    op_cost = 0.0
    for g_idx, gen in enumerate(active_gens):
        pg = p_gen[g_idx, :]
        op_cost += float(np.sum(gen.cost_a * (pg**2) + gen.cost_b * pg + gen.cost_c) * dt_h)

    quad_note = (
        "MILP objective used midpoint-linearized slopes for quadratic cost_a > 0; operating_cost reported using exact quadratic formula."
        if has_quad
        else "Exact linear fuel cost MILP."
    )

    violations: list[str] = []
    if eps_p > 1e-4:
        violations.append(f"Instantaneous power balance residual {eps_p:.3e} MW")
    if bess_err > 1e-5:
        violations.append(f"BESS energy balance residual {bess_err:.3e} MWh")
    if sim_ch_dis:
        violations.append("Simultaneous BESS charge/discharge detected")
    if tot_ens > 1e-4:
        violations.append(f"Unserved energy ENS = {tot_ens:.3f} MWh")

    feas = FeasibilityStatus.FEASIBLE if not violations else FeasibilityStatus.INFEASIBLE
    return EmsResult(
        p_gen_mw=p_gen,
        p_pv_disp_mw=p_pv,
        p_wind_disp_mw=p_w,
        p_ch_mw=p_ch,
        p_dis_mw=p_dis,
        soc_trajectory=soc_traj,
        p_ens_mw=p_ens,
        curtailment_mw=curt_mw,
        total_curtailment_mwh=tot_curt,
        total_ens_mwh=tot_ens,
        renewable_utilization_pct=re_util,
        operating_cost=op_cost,
        quadratic_cost_note=quad_note,
        power_balance_error_mw=eps_p,
        energy_balance_error_mwh=eps_e,
        bess_balance_error_mwh=bess_err,
        simultaneous_ch_dis_detected=sim_ch_dis,
        convergence_status=ConvergenceStatus.CONVERGED,
        feasibility_status=feas,
        optimality_status=OptimalityStatus.OPTIMAL,
        violations=tuple(violations),
    )
