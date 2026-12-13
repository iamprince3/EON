"""M10 — MATPOWER-Compatible DC Optimal Power Flow (DC-OPF)."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy.optimize import LinearConstraint, linprog, minimize
from scipy.sparse import coo_matrix

from eon_core.network.topology import TopologySummary, build_topology
from eon_core.schemas import (
    ConvergenceStatus,
    FeasibilityStatus,
    NetworkCase,
    OptimalityStatus,
)


@dataclass(frozen=True)
class DcOpfResult:
    p_gen_mw: np.ndarray
    v_ang_rad: np.ndarray
    v_ang_deg: np.ndarray
    branch_pf_mw: np.ndarray
    total_cost: float
    lmp_currency_mwh: np.ndarray
    binding_branches: tuple[int, ...]
    power_balance_error_mw: float
    convergence_status: ConvergenceStatus
    feasibility_status: FeasibilityStatus
    optimality_status: OptimalityStatus
    violations: tuple[str, ...]


def solve_dc_opf(case: NetworkCase, topo: TopologySummary | None = None) -> DcOpfResult:
    """Solve MATPOWER-compatible DC-OPF: min sum C_i(P_Gi) s.t. B_bus*theta + P_shift = C_g*P_G - P_L."""
    if topo is None:
        topo = build_topology(case)

    n = topo.n_bus
    m = len(topo.active_branches)
    active_gens = [g for g in case.generators if g.in_service]
    ng = len(active_gens)
    s_base = case.base_mva

    if ng == 0:
        return DcOpfResult(
            p_gen_mw=np.zeros(0),
            v_ang_rad=np.zeros(n),
            v_ang_deg=np.zeros(n),
            branch_pf_mw=np.zeros(m),
            total_cost=0.0,
            lmp_currency_mwh=np.zeros(n),
            binding_branches=(),
            power_balance_error_mw=0.0,
            convergence_status=ConvergenceStatus.NOT_APPLICABLE,
            feasibility_status=FeasibilityStatus.INFEASIBLE,
            optimality_status=OptimalityStatus.INFEASIBLE,
            violations=("No in-service generators",),
        )

    # Assemble B_bus, P_shift, and branch incidence Bf
    b_rows: list[int] = []
    b_cols: list[int] = []
    b_vals: list[float] = []
    bf_mat = np.zeros((m, n), dtype=np.float64)
    p_shift = np.zeros(n, dtype=np.float64)
    shift_rad = np.zeros(m, dtype=np.float64)
    b_branch = np.zeros(m, dtype=np.float64)

    for k, br in enumerate(topo.active_branches):
        if br.x_pu == 0.0:
            return DcOpfResult(
                p_gen_mw=np.zeros(ng),
                v_ang_rad=np.zeros(n),
                v_ang_deg=np.zeros(n),
                branch_pf_mw=np.zeros(m),
                total_cost=0.0,
                lmp_currency_mwh=np.zeros(n),
                binding_branches=(),
                power_balance_error_mw=0.0,
                convergence_status=ConvergenceStatus.NON_CONVERGED,
                feasibility_status=FeasibilityStatus.NOT_EVALUATED,
                optimality_status=OptimalityStatus.NOT_EVALUATED,
                violations=(f"Branch {br.branch_id} has x_pu=0",),
            )
        i = topo.bus_id_to_idx[br.from_bus]
        j = topo.bus_id_to_idx[br.to_bus]
        bk = 1.0 / (br.x_pu * br.tap_ratio)
        phi = math.radians(br.shift_deg)
        b_branch[k] = bk
        shift_rad[k] = phi

        b_rows.extend((i, j, i, j))
        b_cols.extend((i, j, j, i))
        b_vals.extend((bk, bk, -bk, -bk))

        bf_mat[k, i] += bk
        bf_mat[k, j] -= bk

        p_shift[i] -= bk * phi
        p_shift[j] += bk * phi

    b_bus = coo_matrix((b_vals, (b_rows, b_cols)), shape=(n, n), dtype=np.float64).toarray()

    cg = np.zeros((n, ng), dtype=np.float64)
    for g_idx, gen in enumerate(active_gens):
        cg[topo.bus_id_to_idx[gen.bus_id], g_idx] = 1.0

    p_load_pu = np.zeros(n, dtype=np.float64)
    for ld in case.loads:
        if ld.in_service:
            p_load_pu[topo.bus_id_to_idx[ld.bus_id]] += ld.p_mw / s_base
    p_shunt_pu = np.array([b.g_shunt_mw / s_base for b in case.buses], dtype=np.float64)

    # Decision vector x = [theta (n), P_G_pu (ng)]
    n_vars = n + ng
    a_eq = np.zeros((n + 1, n_vars), dtype=np.float64)
    a_eq[:n, :n] = b_bus
    a_eq[:n, n:] = -cg
    b_eq = np.zeros(n + 1, dtype=np.float64)
    b_eq[:n] = -p_load_pu - p_shunt_pu - p_shift

    slack_idx = topo.slack_indices[0]
    a_eq[n, slack_idx] = 1.0
    b_eq[n] = 0.0

    # Branch thermal limits: -rate/s_base + bk*phi <= (Bf * theta)_k <= rate/s_base + bk*phi
    constrained_idx = [k for k, br in enumerate(topo.active_branches) if br.rate_a_mva > 0.0]
    a_ub_rows = []
    b_ub_vals = []
    for k in constrained_idx:
        p_lim = topo.active_branches[k].rate_a_mva / s_base
        offset = b_branch[k] * shift_rad[k]
        row = np.zeros(n_vars, dtype=np.float64)
        row[:n] = bf_mat[k, :]
        a_ub_rows.append(row)
        b_ub_vals.append(p_lim + offset)
        a_ub_rows.append(-row)
        b_ub_vals.append(p_lim - offset)

    a_ub = np.vstack(a_ub_rows) if a_ub_rows else None
    b_ub = np.array(b_ub_vals, dtype=np.float64) if b_ub_vals else None

    bounds = [(-math.pi, math.pi) for _ in range(n)]
    bounds.extend((g.p_min_mw / s_base, g.p_max_mw / s_base) for g in active_gens)

    a_coeff = np.array([g.cost_a for g in active_gens], dtype=np.float64)
    b_coeff = np.array([g.cost_b for g in active_gens], dtype=np.float64)
    c_coeff = np.array([g.cost_c for g in active_gens], dtype=np.float64)

    # LP solve (exact when cost_a == 0, and warm-start for convex QP when cost_a > 0)
    c_lp = np.zeros(n_vars, dtype=np.float64)
    c_lp[n:] = b_coeff * s_base
    lp_res = linprog(c=c_lp, A_ub=a_ub, b_ub=b_ub, A_eq=a_eq, b_eq=b_eq, bounds=bounds, method="highs")

    if not lp_res.success:
        is_inf = lp_res.status == 2
        return DcOpfResult(
            p_gen_mw=np.zeros(ng),
            v_ang_rad=np.zeros(n),
            v_ang_deg=np.zeros(n),
            branch_pf_mw=np.zeros(m),
            total_cost=0.0,
            lmp_currency_mwh=np.zeros(n),
            binding_branches=(),
            power_balance_error_mw=0.0,
            convergence_status=ConvergenceStatus.NON_CONVERGED,
            feasibility_status=FeasibilityStatus.INFEASIBLE if is_inf else FeasibilityStatus.NOT_EVALUATED,
            optimality_status=OptimalityStatus.INFEASIBLE if is_inf else OptimalityStatus.NOT_EVALUATED,
            violations=(lp_res.message,),
        )

    x_sol = np.asarray(lp_res.x, dtype=np.float64)
    lmp = (
        np.asarray(lp_res.eqlin.marginals[:n], dtype=np.float64) / s_base
        if hasattr(lp_res, "eqlin") and lp_res.eqlin is not None
        else np.zeros(n)
    )
    opt_status = OptimalityStatus.OPTIMAL

    # Convex QP refinement if any quadratic cost_a > 0
    if np.any(a_coeff > 0.0):
        def _obj(x: np.ndarray) -> float:
            pg_mw = x[n:] * s_base
            return float(np.sum(a_coeff * (pg_mw**2) + b_coeff * pg_mw + c_coeff))

        def _grad(x: np.ndarray) -> np.ndarray:
            g = np.zeros(n_vars, dtype=np.float64)
            pg_mw = x[n:] * s_base
            g[n:] = (2.0 * a_coeff * pg_mw + b_coeff) * s_base
            return g

        cons = [LinearConstraint(a_eq, b_eq, b_eq)]
        if a_ub is not None and b_ub is not None:
            cons.append(LinearConstraint(a_ub, -np.inf, b_ub))

        qp_res = minimize(
            _obj,
            x0=x_sol,
            jac=_grad,
            method="SLSQP",
            bounds=bounds,
            constraints=cons,
            options={"ftol": 1e-10, "maxiter": 500},
        )
        if not qp_res.success:
            return DcOpfResult(
                p_gen_mw=np.zeros(ng),
                v_ang_rad=np.zeros(n),
                v_ang_deg=np.zeros(n),
                branch_pf_mw=np.zeros(m),
                total_cost=0.0,
                lmp_currency_mwh=np.zeros(n),
                binding_branches=(),
                power_balance_error_mw=0.0,
                convergence_status=ConvergenceStatus.NON_CONVERGED,
                feasibility_status=FeasibilityStatus.NOT_EVALUATED,
                optimality_status=OptimalityStatus.NOT_EVALUATED,
                violations=(f"QP SLSQP failed: {qp_res.message}",),
            )
        x_sol = np.asarray(qp_res.x, dtype=np.float64)
        # Estimate LMP from marginal active generators or duals if available
        opt_status = OptimalityStatus.OPTIMAL

    theta = x_sol[:n]
    pg_pu = x_sol[n:]
    pg_mw = pg_pu * s_base
    branch_pf_mw = (bf_mat @ theta - b_branch * shift_rad) * s_base

    total_cost = float(np.sum(a_coeff * (pg_mw**2) + b_coeff * pg_mw + c_coeff))
    nodal_mis_pu = b_bus @ theta + p_shift - cg @ pg_pu + p_load_pu + p_shunt_pu
    bal_err_mw = float(np.max(np.abs(nodal_mis_pu)) * s_base)

    binding = tuple(
        topo.active_branches[k].branch_id
        for k in constrained_idx
        if abs(abs(branch_pf_mw[k]) - topo.active_branches[k].rate_a_mva) < 1e-3
    )

    violations: list[str] = []
    if bal_err_mw > 1e-4:
        violations.append(f"Nodal balance residual {bal_err_mw:.3e} MW")
    for k in constrained_idx:
        lim = topo.active_branches[k].rate_a_mva
        if abs(branch_pf_mw[k]) > lim + 1e-4:
            violations.append(f"Branch {topo.active_branches[k].branch_id} flow {branch_pf_mw[k]:.3f} > {lim:.3f}")

    feas = FeasibilityStatus.FEASIBLE if not violations else FeasibilityStatus.INFEASIBLE
    return DcOpfResult(
        p_gen_mw=pg_mw,
        v_ang_rad=theta,
        v_ang_deg=np.degrees(theta),
        branch_pf_mw=branch_pf_mw,
        total_cost=total_cost,
        lmp_currency_mwh=lmp,
        binding_branches=binding,
        power_balance_error_mw=bal_err_mw,
        convergence_status=ConvergenceStatus.CONVERGED,
        feasibility_status=feas,
        optimality_status=opt_status,
        violations=tuple(violations),
    )
