"""M09 — Economic Load Dispatch (Quadratic & Linear Cost Functions)."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import linprog

from eon_core.schemas import (
    ConvergenceStatus,
    FeasibilityStatus,
    Generator,
    OptimalityStatus,
)


@dataclass(frozen=True)
class EldResult:
    p_gen_mw: np.ndarray
    total_cost: float
    lambda_marginal: float
    incremental_costs: np.ndarray
    power_balance_error_mw: float
    convergence_status: ConvergenceStatus
    feasibility_status: FeasibilityStatus
    optimality_status: OptimalityStatus
    violations: tuple[str, ...]


def solve_eld(
    generators: tuple[Generator, ...],
    demand_mw: float,
    tol: float = 1e-8,
    max_iter: int = 200,
) -> EldResult:
    """Solve Economic Load Dispatch for active in-service generators."""
    active_gens = [g for g in generators if g.in_service]
    n = len(active_gens)
    if n == 0:
        return EldResult(
            p_gen_mw=np.zeros(0),
            total_cost=0.0,
            lambda_marginal=0.0,
            incremental_costs=np.zeros(0),
            power_balance_error_mw=abs(demand_mw),
            convergence_status=ConvergenceStatus.NOT_APPLICABLE,
            feasibility_status=FeasibilityStatus.INFEASIBLE if abs(demand_mw) > tol else FeasibilityStatus.FEASIBLE,
            optimality_status=OptimalityStatus.INFEASIBLE,
            violations=("No in-service generators available",),
        )

    p_min = np.array([g.p_min_mw for g in active_gens], dtype=np.float64)
    p_max = np.array([g.p_max_mw for g in active_gens], dtype=np.float64)
    a = np.array([g.cost_a for g in active_gens], dtype=np.float64)
    b = np.array([g.cost_b for g in active_gens], dtype=np.float64)
    c = np.array([g.cost_c for g in active_gens], dtype=np.float64)

    sum_min = float(np.sum(p_min))
    sum_max = float(np.sum(p_max))
    if demand_mw < sum_min - 1e-6 or demand_mw > sum_max + 1e-6:
        return EldResult(
            p_gen_mw=np.zeros(n),
            total_cost=0.0,
            lambda_marginal=0.0,
            incremental_costs=np.zeros(n),
            power_balance_error_mw=abs(demand_mw),
            convergence_status=ConvergenceStatus.NOT_APPLICABLE,
            feasibility_status=FeasibilityStatus.INFEASIBLE,
            optimality_status=OptimalityStatus.INFEASIBLE,
            violations=(f"Demand {demand_mw:.3f} MW outside aggregate [{sum_min:.3f}, {sum_max:.3f}] MW",),
        )

    # Purely linear or mixed zero-a case: use HiGHS LP if all a == 0
    if np.all(a == 0.0):
        res = linprog(
            c=b,
            A_eq=np.ones((1, n), dtype=np.float64),
            b_eq=np.array([demand_mw], dtype=np.float64),
            bounds=[(float(p_min[i]), float(p_max[i])) for i in range(n)],
            method="highs",
        )
        if not res.success:
            return EldResult(
                p_gen_mw=np.zeros(n),
                total_cost=0.0,
                lambda_marginal=0.0,
                incremental_costs=np.zeros(n),
                power_balance_error_mw=abs(demand_mw),
                convergence_status=ConvergenceStatus.NON_CONVERGED,
                feasibility_status=FeasibilityStatus.INFEASIBLE if res.status == 2 else FeasibilityStatus.NOT_EVALUATED,
                optimality_status=OptimalityStatus.INFEASIBLE if res.status == 2 else OptimalityStatus.NOT_EVALUATED,
                violations=(res.message,),
            )
        p_opt = np.asarray(res.x, dtype=np.float64)
        total_cost = float(np.sum(b * p_opt + c))
        lam = float(-res.eqlin.marginals[0]) if hasattr(res, "eqlin") and res.eqlin is not None else float(np.max(b[p_opt > p_min + 1e-6]))
        err = float(abs(np.sum(p_opt) - demand_mw))
        return EldResult(
            p_gen_mw=p_opt,
            total_cost=total_cost,
            lambda_marginal=lam,
            incremental_costs=b.copy(),
            power_balance_error_mw=err,
            convergence_status=ConvergenceStatus.CONVERGED,
            feasibility_status=FeasibilityStatus.FEASIBLE,
            optimality_status=OptimalityStatus.OPTIMAL,
            violations=(),
        )

    # Mixed or strictly quadratic case (a >= 0, at least one a > 0):
    # Exact lambda-bisection (handling a_i == 0 units via step at b_i)
    lam_lo = float(np.min(2.0 * a * p_min + b)) - 1.0
    lam_hi = float(np.max(2.0 * a * p_max + b)) + 1.0

    def _dispatch_at_lambda(lam: float) -> np.ndarray:
        p = np.empty(n, dtype=np.float64)
        for i in range(n):
            if a[i] > 0.0:
                p[i] = np.clip((lam - b[i]) / (2.0 * a[i]), p_min[i], p_max[i])
            else:
                p[i] = p_max[i] if lam > b[i] else p_min[i]
        return p

    lam_mid = 0.5 * (lam_lo + lam_hi)
    p_opt = _dispatch_at_lambda(lam_mid)
    converged = False
    for _ in range(max_iter):
        lam_mid = 0.5 * (lam_lo + lam_hi)
        p_opt = _dispatch_at_lambda(lam_mid)
        mis = float(np.sum(p_opt) - demand_mw)
        if abs(mis) < tol or (lam_hi - lam_lo) < 1e-12:
            converged = abs(mis) < 1e-5
            break
        if mis < 0.0:
            lam_lo = lam_mid
        else:
            lam_hi = lam_mid

    # If a==0 plateau caused residual mismatch, distribute residual across interior a==0 units at b==lam_mid
    mis = float(np.sum(p_opt) - demand_mw)
    if abs(mis) >= 1e-6:
        for i in range(n):
            if a[i] == 0.0 and abs(b[i] - lam_mid) < 1e-6:
                avail = (p_opt[i] - p_min[i]) if mis > 0 else (p_max[i] - p_opt[i])
                step = min(abs(mis), avail)
                p_opt[i] += -step if mis > 0 else step
                mis = float(np.sum(p_opt) - demand_mw)
        converged = abs(mis) < 1e-5

    total_cost = float(np.sum(a * (p_opt**2) + b * p_opt + c))
    inc_costs = 2.0 * a * p_opt + b
    err = float(abs(np.sum(p_opt) - demand_mw))
    return EldResult(
        p_gen_mw=p_opt,
        total_cost=total_cost,
        lambda_marginal=float(lam_mid),
        incremental_costs=inc_costs,
        power_balance_error_mw=err,
        convergence_status=ConvergenceStatus.CONVERGED if converged else ConvergenceStatus.NON_CONVERGED,
        feasibility_status=FeasibilityStatus.FEASIBLE if err < 1e-5 else FeasibilityStatus.INFEASIBLE,
        optimality_status=OptimalityStatus.OPTIMAL if converged and err < 1e-5 else OptimalityStatus.NOT_EVALUATED,
        violations=() if err < 1e-5 else (f"Power balance residual {err:.3e} MW",),
    )
