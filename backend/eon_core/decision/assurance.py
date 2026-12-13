"""M15 — EON Grid Decision Assurance Engine (Strategies S1-S4 & Evaluation Metrics)."""

from __future__ import annotations

import time
from dataclasses import dataclass

import numpy as np

from eon_core.optimization.ems import EmsResult, solve_ems_milp
from eon_core.resources.bess import compute_bess_energy_balance_error, step_bess_soc
from eon_core.schemas import (
    BessUnit,
    ConvergenceStatus,
    FeasibilityStatus,
    Generator,
    OptimalityStatus,
)


@dataclass(frozen=True)
class StrategyMetrics:
    strategy_id: str
    total_operating_cost: float | None
    renewable_utilization_pct: float | None
    renewable_curtailment_mwh: float | None
    power_balance_error_mw: float | None
    energy_balance_error_mwh: float | None
    terminal_soc_pct: float | None
    frequency_nadir_hz: str | float
    frequency_settling_time_s: str | float
    max_frequency_deviation_hz: str | float
    voltage_deviation_pu: str | float
    transmission_losses_mw: str | float
    unserved_energy_mwh: float | None
    feasibility_status: FeasibilityStatus
    convergence_status: ConvergenceStatus
    optimality_status: OptimalityStatus
    uncertainty_cvar95_cost: float | None
    uncertainty_worst_ens_mwh: float | None
    violations: tuple[str, ...]


@dataclass(frozen=True)
class DecisionComparisonResult:
    strategies: dict[str, StrategyMetrics]
    strategy_runtimes_ms: dict[str, float]
    ems_trajectories: dict[str, EmsResult]
    enforce_terminal_soc: bool


def _validate_ems_constraints(
    gens: list[Generator],
    bess: BessUnit,
    demand_mw: np.ndarray,
    pv_av: np.ndarray,
    w_av: np.ndarray,
    p_gen: np.ndarray,
    p_pv_disp: np.ndarray,
    p_w_disp: np.ndarray,
    p_ch: np.ndarray,
    p_dis: np.ndarray,
    soc: np.ndarray,
    p_ens: np.ndarray,
    dt_h: float,
    enforce_terminal_soc: bool,
) -> tuple[float, float, float, bool, list[str]]:
    """Independently validate all generator, ramp, BESS SOC, RE, and balance constraints."""
    t_steps = len(demand_mw)
    r_t = np.sum(p_gen, axis=0) + p_pv_disp + p_w_disp + p_dis - p_ch + p_ens - demand_mw
    eps_p = float(np.max(np.abs(r_t)))
    eps_e = float(np.sum(np.abs(r_t)) * dt_h)
    bess_err = compute_bess_energy_balance_error(bess, soc, p_ch, p_dis, dt_h)
    sim_ch_dis = bool(np.any((p_ch > 1e-6) & (p_dis > 1e-6)))

    violations: list[str] = []
    if eps_p > 1e-4:
        violations.append(f"Instantaneous power balance residual {eps_p:.3e} MW")
    if bess_err > 1e-5:
        violations.append(f"BESS energy balance residual {bess_err:.3e} MWh")
    if sim_ch_dis:
        violations.append("Simultaneous BESS charge/discharge detected")

    tot_ens = float(np.sum(p_ens) * dt_h)
    if tot_ens > 1e-4:
        violations.append(f"Unserved energy ENS = {tot_ens:.3f} MWh")

    # BESS SOC bounds at every timestep t = 0..T
    if np.any(soc < bess.soc_min - 1e-6) or np.any(soc > bess.soc_max + 1e-6):
        violations.append(
            f"BESS SOC [{float(np.min(soc)):.4f}, {float(np.max(soc)):.4f}] violates [{bess.soc_min}, {bess.soc_max}]"
        )
    if enforce_terminal_soc and soc[-1] < bess.soc_init - 1e-6:
        violations.append(f"Terminal SOC {soc[-1]:.4f} < soc_init {bess.soc_init:.4f}")

    if np.any(p_ch < -1e-6) or np.any(p_ch > bess.p_ch_max_mw + 1e-6):
        violations.append("BESS charging power exceeds limits")
    if np.any(p_dis < -1e-6) or np.any(p_dis > bess.p_dis_max_mw + 1e-6):
        violations.append("BESS discharging power exceeds limits")

    # Renewable bounds
    if np.any(p_pv_disp < -1e-6) or np.any(p_pv_disp > pv_av + 1e-6):
        violations.append("PV dispatch exceeds availability bounds")
    if np.any(p_w_disp < -1e-6) or np.any(p_w_disp > w_av + 1e-6):
        violations.append("Wind dispatch exceeds availability bounds")

    # Generator P_min/P_max and ramp limits
    for i, gen in enumerate(gens):
        if np.any(p_gen[i, :] < gen.p_min_mw - 1e-6) or np.any(p_gen[i, :] > gen.p_max_mw + 1e-6):
            violations.append(f"Generator {gen.gen_id} violates [P_min, P_max]")
        for t in range(1, t_steps):
            dp = p_gen[i, t] - p_gen[i, t - 1]
            if gen.ramp_up_mw_h is not None and dp > gen.ramp_up_mw_h * dt_h + 1e-6:
                violations.append(f"Generator {gen.gen_id} violates ramp-up at t={t}")
                break
            if gen.ramp_down_mw_h is not None and -dp > gen.ramp_down_mw_h * dt_h + 1e-6:
                violations.append(f"Generator {gen.gen_id} violates ramp-down at t={t}")
                break

    return eps_p, eps_e, bess_err, sim_ch_dis, violations


def run_s1_rule_based(
    generators: tuple[Generator, ...],
    bess: BessUnit,
    demand_mw: np.ndarray,
    pv_avail_mw: np.ndarray,
    wind_avail_mw: np.ndarray,
    dt_h: float = 1.0,
    enforce_terminal_soc: bool = True,
) -> EmsResult:
    """S1 — Transparent deterministic rule-based merit-order + heuristic BESS baseline."""
    active_gens = sorted([g for g in generators if g.in_service], key=lambda g: g.cost_b)
    ng = len(active_gens)
    d = np.asarray(demand_mw, dtype=np.float64)
    pv_av = np.asarray(pv_avail_mw, dtype=np.float64)
    w_av = np.asarray(wind_avail_mw, dtype=np.float64)
    t_steps = len(d)

    p_gen = np.zeros((ng, t_steps), dtype=np.float64)
    p_pv_disp = np.zeros(t_steps, dtype=np.float64)
    p_w_disp = np.zeros(t_steps, dtype=np.float64)
    p_ch = np.zeros(t_steps, dtype=np.float64)
    p_dis = np.zeros(t_steps, dtype=np.float64)
    p_ens = np.zeros(t_steps, dtype=np.float64)
    soc = np.zeros(t_steps + 1, dtype=np.float64)
    soc[0] = bess.soc_init

    sum_pmin = sum(g.p_min_mw for g in active_gens)
    peak_threshold = float(np.percentile(d, 70))
    decay = (1.0 - bess.sigma_h) ** dt_h

    for t in range(t_steps):
        re_tot = pv_av[t] + w_av[t]
        net_after_re = d[t] - re_tot

        # Reserve last 3 steps to restore terminal SOC if enforce_terminal_soc=True
        steps_left = t_steps - t
        if enforce_terminal_soc and steps_left <= 3 and decay * soc[t] < bess.soc_init:
            deficit_mwh = (bess.soc_init - decay * soc[t]) * bess.e_cap_mwh
            req_ch = deficit_mwh / (dt_h * bess.eta_ch)
            headroom_mwh = max(0.0, (bess.soc_max - decay * soc[t]) * bess.e_cap_mwh)
            p_ch[t] = min(req_ch, bess.p_ch_max_mw, headroom_mwh / (dt_h * bess.eta_ch))
        elif net_after_re < sum_pmin:
            surplus = sum_pmin - net_after_re
            headroom_mwh = max(0.0, (bess.soc_max - decay * soc[t]) * bess.e_cap_mwh)
            max_ch_soc = headroom_mwh / (dt_h * bess.eta_ch)
            p_ch[t] = min(surplus, bess.p_ch_max_mw, max_ch_soc)
        elif d[t] >= peak_threshold and not (enforce_terminal_soc and steps_left <= 3):
            avail_mwh = max(0.0, (decay * soc[t] - bess.soc_min) * bess.e_cap_mwh)
            max_dis_soc = avail_mwh * bess.eta_dis / dt_h
            p_dis[t] = min(max(0.0, net_after_re - sum_pmin), bess.p_dis_max_mw, max_dis_soc)

        # Standing-loss guard (BUG-01): prevent passive decay from pulling SOC below soc_min
        if p_dis[t] == 0.0 and decay * soc[t] + (dt_h / bess.e_cap_mwh) * bess.eta_ch * p_ch[t] < bess.soc_min:
            req_mwh = (bess.soc_min - decay * soc[t]) * bess.e_cap_mwh
            p_ch[t] = min(bess.p_ch_max_mw, max(p_ch[t], req_mwh / (dt_h * bess.eta_ch)))

        soc[t + 1] = step_bess_soc(bess, soc[t], p_ch[t], p_dis[t], dt_h)

        # Rule 2: Absorb renewables up to demand + charge - discharge - sum_pmin
        max_re_take = max(0.0, d[t] + p_ch[t] - p_dis[t] - sum_pmin)
        if re_tot <= max_re_take:
            p_pv_disp[t] = pv_av[t]
            p_w_disp[t] = w_av[t]
        elif re_tot > 0.0:
            ratio = max_re_take / re_tot
            p_pv_disp[t] = pv_av[t] * ratio
            p_w_disp[t] = w_av[t] * ratio

        # Rule 3: Merit-order thermal dispatch respecting p_min, p_max, and ramp limits
        needed = max(0.0, d[t] + p_ch[t] - p_dis[t] - p_pv_disp[t] - p_w_disp[t])
        for g_idx, gen in enumerate(active_gens):
            lo = gen.p_min_mw
            if t > 0 and gen.ramp_down_mw_h is not None:
                lo = max(lo, p_gen[g_idx, t - 1] - gen.ramp_down_mw_h * dt_h)
            p_gen[g_idx, t] = lo

        rem = needed - float(np.sum(p_gen[:, t]))
        if rem > 0.0:
            for g_idx, gen in enumerate(active_gens):
                hi = gen.p_max_mw
                if t > 0 and gen.ramp_up_mw_h is not None:
                    hi = min(hi, p_gen[g_idx, t - 1] + gen.ramp_up_mw_h * dt_h)
                add = min(rem, max(0.0, hi - p_gen[g_idx, t]))
                p_gen[g_idx, t] += add
                rem -= add
            if rem > 1e-6:
                p_ens[t] = min(rem, d[t])
        elif rem < -1e-9:
            excess = -rem
            re_disp_tot = p_pv_disp[t] + p_w_disp[t]
            if re_disp_tot > 0.0:
                curt = min(excess, re_disp_tot)
                frac = (re_disp_tot - curt) / re_disp_tot
                p_pv_disp[t] *= frac
                p_w_disp[t] *= frac
                excess -= curt
            if excess > 1e-9 and p_dis[t] == 0.0:
                headroom_mwh = max(0.0, (bess.soc_max - decay * soc[t]) * bess.e_cap_mwh)
                max_ch_soc = headroom_mwh / (dt_h * bess.eta_ch)
                add_ch = min(excess, bess.p_ch_max_mw - p_ch[t], max_ch_soc)
                if add_ch > 0.0:
                    p_ch[t] += add_ch
                    soc[t + 1] = step_bess_soc(bess, soc[t], p_ch[t], p_dis[t], dt_h)

    eps_p, eps_e, bess_err, sim_ch_dis, violations = _validate_ems_constraints(
        active_gens, bess, d, pv_av, w_av, p_gen, p_pv_disp, p_w_disp, p_ch, p_dis, soc, p_ens, dt_h, enforce_terminal_soc
    )

    curt_mw = np.maximum(0.0, (pv_av - p_pv_disp) + (w_av - p_w_disp))
    tot_curt = float(np.sum(curt_mw) * dt_h)
    tot_ens = float(np.sum(p_ens) * dt_h)
    tot_re_avail = float(np.sum(pv_av + w_av) * dt_h)
    re_util = (100.0 * float(np.sum(p_pv_disp + p_w_disp) * dt_h) / tot_re_avail) if tot_re_avail > 0 else 100.0

    op_cost = sum(
        float(np.sum(gen.cost_a * (p_gen[i, :] ** 2) + gen.cost_b * p_gen[i, :] + gen.cost_c) * dt_h)
        for i, gen in enumerate(active_gens)
    )
    feas = FeasibilityStatus.FEASIBLE if not violations else FeasibilityStatus.INFEASIBLE

    return EmsResult(
        p_gen_mw=p_gen,
        p_pv_disp_mw=p_pv_disp,
        p_wind_disp_mw=p_w_disp,
        p_ch_mw=p_ch,
        p_dis_mw=p_dis,
        soc_trajectory=soc,
        p_ens_mw=p_ens,
        curtailment_mw=curt_mw,
        total_curtailment_mwh=tot_curt,
        total_ens_mwh=tot_ens,
        renewable_utilization_pct=re_util,
        operating_cost=op_cost,
        quadratic_cost_note="Rule-based heuristic dispatch (no optimization solver).",
        power_balance_error_mw=eps_p,
        energy_balance_error_mwh=eps_e,
        bess_balance_error_mwh=bess_err,
        simultaneous_ch_dis_detected=sim_ch_dis,
        convergence_status=ConvergenceStatus.NOT_APPLICABLE,
        feasibility_status=feas,
        optimality_status=OptimalityStatus.NOT_APPLICABLE,
        violations=tuple(violations),
    )


def evaluate_s4_uncertainty(
    base_schedule: EmsResult,
    generators: tuple[Generator, ...],
    demand_mw: np.ndarray,
    pv_avail_mw: np.ndarray,
    wind_avail_mw: np.ndarray,
    dt_h: float = 1.0,
    n_scenarios: int = 20,
    re_rel_std: float = 0.15,
    load_rel_std: float = 0.05,
    seed: int = 42,
    ens_penalty: float = 10000.0,
) -> tuple[float, float, float]:
    """S4 — Scenario-based forecast-error evaluation of a valid feasible dispatch schedule."""
    if base_schedule.feasibility_status != FeasibilityStatus.FEASIBLE or base_schedule.operating_cost is None:
        raise ValueError("Cannot evaluate S4 scenarios on an infeasible or failed base schedule")

    rng = np.random.default_rng(seed)
    d = np.asarray(demand_mw, dtype=np.float64)
    pv_av = np.asarray(pv_avail_mw, dtype=np.float64)
    w_av = np.asarray(wind_avail_mw, dtype=np.float64)

    active_gens = [g for g in generators if g.in_service]
    pmax_tot = sum(g.p_max_mw for g in active_gens)
    base_gen_tot = np.sum(base_schedule.p_gen_mw, axis=0)
    up_headroom = np.maximum(0.0, pmax_tot - base_gen_tot)
    avg_peaker_cost = max(g.cost_b for g in active_gens) if active_gens else 50.0

    scen_costs = np.zeros(n_scenarios, dtype=np.float64)
    scen_ens = np.zeros(n_scenarios, dtype=np.float64)

    for s in range(n_scenarios):
        pv_s = np.maximum(0.0, pv_av * (1.0 + rng.normal(0.0, re_rel_std, size=len(d))))
        w_s = np.maximum(0.0, w_av * (1.0 + rng.normal(0.0, re_rel_std, size=len(d))))
        d_s = np.maximum(0.0, d * (1.0 + rng.normal(0.0, load_rel_std, size=len(d))))

        re_realized = np.minimum(pv_s, base_schedule.p_pv_disp_mw) + np.minimum(w_s, base_schedule.p_wind_disp_mw)
        supply_base = base_gen_tot + re_realized + base_schedule.p_dis_mw - base_schedule.p_ch_mw
        deficit = np.maximum(0.0, d_s - supply_base)
        recourse_gen = np.minimum(deficit, up_headroom)
        ens_s = np.maximum(0.0, deficit - recourse_gen)

        scen_ens[s] = float(np.sum(ens_s) * dt_h)
        scen_costs[s] = (
            base_schedule.operating_cost
            + float(np.sum(recourse_gen) * avg_peaker_cost * dt_h)
            + scen_ens[s] * ens_penalty
        )

    expected_cost = float(np.mean(scen_costs))
    q95 = float(np.quantile(scen_costs, 0.95))
    tail = scen_costs[scen_costs >= q95]
    cvar95 = float(np.mean(tail)) if len(tail) > 0 else q95
    worst_ens = float(np.max(scen_ens))
    return expected_cost, cvar95, worst_ens


def compare_strategies(
    generators: tuple[Generator, ...],
    bess: BessUnit,
    demand_mw: np.ndarray,
    pv_avail_mw: np.ndarray,
    wind_avail_mw: np.ndarray,
    dt_h: float = 1.0,
    seed: int = 42,
    enforce_terminal_soc: bool = True,
) -> DecisionComparisonResult:
    """Execute S1-S4 fairly under a common terminal SOC policy and return deterministic metrics."""
    trajectories: dict[str, EmsResult] = {}
    metrics: dict[str, StrategyMetrics] = {}
    runtimes: dict[str, float] = {}

    def _to_metrics(sid: str, res: EmsResult, cvar: float | None = None, w_ens: float | None = None) -> StrategyMetrics:
        term_soc = float(res.soc_trajectory[-1] * 100.0) if res.operating_cost is not None else None
        return StrategyMetrics(
            strategy_id=sid,
            total_operating_cost=res.operating_cost,
            renewable_utilization_pct=res.renewable_utilization_pct,
            renewable_curtailment_mwh=res.total_curtailment_mwh,
            power_balance_error_mw=res.power_balance_error_mw,
            energy_balance_error_mwh=res.energy_balance_error_mwh,
            terminal_soc_pct=term_soc,
            frequency_nadir_hz="NOT_APPLICABLE",
            frequency_settling_time_s="NOT_APPLICABLE",
            max_frequency_deviation_hz="NOT_APPLICABLE",
            voltage_deviation_pu="NOT_APPLICABLE",
            transmission_losses_mw="NOT_APPLICABLE",
            unserved_energy_mwh=res.total_ens_mwh,
            feasibility_status=res.feasibility_status,
            convergence_status=res.convergence_status,
            optimality_status=res.optimality_status,
            uncertainty_cvar95_cost=cvar,
            uncertainty_worst_ens_mwh=w_ens,
            violations=res.violations,
        )

    t0 = time.perf_counter()
    r1 = run_s1_rule_based(generators, bess, demand_mw, pv_avail_mw, wind_avail_mw, dt_h, enforce_terminal_soc=enforce_terminal_soc)
    runtimes["S1"] = round((time.perf_counter() - t0) * 1000.0, 3)
    trajectories["S1"] = r1
    metrics["S1"] = _to_metrics("S1", r1)

    t0 = time.perf_counter()
    r2 = solve_ems_milp(
        generators, bess, demand_mw, pv_avail_mw, wind_avail_mw, dt_h,
        curtailment_penalty=0.0,
        enforce_terminal_soc=enforce_terminal_soc,
    )
    runtimes["S2"] = round((time.perf_counter() - t0) * 1000.0, 3)
    trajectories["S2"] = r2
    metrics["S2"] = _to_metrics("S2", r2)

    t0 = time.perf_counter()
    reserve_req = 0.10 * (np.asarray(pv_avail_mw) + np.asarray(wind_avail_mw))
    r3 = solve_ems_milp(
        generators, bess, demand_mw, pv_avail_mw, wind_avail_mw, dt_h,
        curtailment_penalty=500.0,
        reserve_req_mw=reserve_req,
        enforce_terminal_soc=enforce_terminal_soc,
    )
    runtimes["S3"] = round((time.perf_counter() - t0) * 1000.0, 3)
    trajectories["S3"] = r3
    metrics["S3"] = _to_metrics("S3", r3)

    t0 = time.perf_counter()
    if r3.feasibility_status == FeasibilityStatus.FEASIBLE and r3.operating_cost is not None:
        exp_cost, cvar95, worst_ens = evaluate_s4_uncertainty(
            r3, generators, demand_mw, pv_avail_mw, wind_avail_mw, dt_h, seed=seed
        )
        runtimes["S4"] = round((time.perf_counter() - t0) * 1000.0, 3)
        trajectories["S4"] = r3
        metrics["S4"] = StrategyMetrics(
            strategy_id="S4",
            total_operating_cost=exp_cost,
            renewable_utilization_pct=r3.renewable_utilization_pct,
            renewable_curtailment_mwh=r3.total_curtailment_mwh,
            power_balance_error_mw=r3.power_balance_error_mw,
            energy_balance_error_mwh=r3.energy_balance_error_mwh,
            terminal_soc_pct=float(r3.soc_trajectory[-1] * 100.0),
            frequency_nadir_hz="NOT_APPLICABLE",
            frequency_settling_time_s="NOT_APPLICABLE",
            max_frequency_deviation_hz="NOT_APPLICABLE",
            voltage_deviation_pu="NOT_APPLICABLE",
            transmission_losses_mw="NOT_APPLICABLE",
            unserved_energy_mwh=r3.total_ens_mwh,
            feasibility_status=r3.feasibility_status,
            convergence_status=r3.convergence_status,
            optimality_status=OptimalityStatus.NOT_APPLICABLE,
            uncertainty_cvar95_cost=cvar95,
            uncertainty_worst_ens_mwh=worst_ens,
            violations=r3.violations,
        )
    else:
        runtimes["S4"] = round((time.perf_counter() - t0) * 1000.0, 3)
        trajectories["S4"] = r3
        metrics["S4"] = StrategyMetrics(
            strategy_id="S4",
            total_operating_cost=None,
            renewable_utilization_pct=None,
            renewable_curtailment_mwh=None,
            power_balance_error_mw=None,
            energy_balance_error_mwh=None,
            terminal_soc_pct=None,
            frequency_nadir_hz="NOT_APPLICABLE",
            frequency_settling_time_s="NOT_APPLICABLE",
            max_frequency_deviation_hz="NOT_APPLICABLE",
            voltage_deviation_pu="NOT_APPLICABLE",
            transmission_losses_mw="NOT_APPLICABLE",
            unserved_energy_mwh=None,
            feasibility_status=FeasibilityStatus.INFEASIBLE if r3.feasibility_status == FeasibilityStatus.INFEASIBLE else FeasibilityStatus.NOT_EVALUATED,
            convergence_status=ConvergenceStatus.NOT_APPLICABLE,
            optimality_status=OptimalityStatus.NOT_APPLICABLE,
            uncertainty_cvar95_cost=None,
            uncertainty_worst_ens_mwh=None,
            violations=("Base S3 schedule is not feasible; S4 uncertainty evaluation skipped.",) + r3.violations,
        )

    return DecisionComparisonResult(
        strategies=metrics,
        strategy_runtimes_ms=runtimes,
        ems_trajectories=trajectories,
        enforce_terminal_soc=enforce_terminal_soc,
    )
