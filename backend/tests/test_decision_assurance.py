"""Pytest suite for M15 (Decision Assurance Engine & IndraGrid-12 S1-S4) (V31-V32)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from eon_core.decision.assurance import compare_strategies
from eon_core.resources.renewables import compute_pv_profile, compute_wind_profile
from eon_core.schemas import (
    BessUnit,
    ConvergenceStatus,
    FeasibilityStatus,
    Generator,
    OptimalityStatus,
    SolarPlant,
    WindFarm,
)


def test_v31_v32_indragrid12_strategy_comparison() -> None:
    data = json.loads(
        (Path(__file__).resolve().parent.parent / "data" / "benchmarks" / "indragrid_12_ems.json").read_text(encoding="utf-8")
    )
    gens = tuple(Generator.model_validate(g) for g in data["generators"])
    pv_plant = SolarPlant.model_validate(data["solar_plant"])
    w_farm = WindFarm.model_validate(data["wind_farm"])
    bess = BessUnit.model_validate(data["bess"])

    pv_av = compute_pv_profile(pv_plant, np.array(data["irradiance_w_m2"]), np.array(data["t_amb_c"]))
    w_av = compute_wind_profile(w_farm, np.array(data["wind_speed_ms"]))
    demand = np.array(data["demand_mw"], dtype=np.float64)

    cmp = compare_strategies(gens, bess, demand, pv_av, w_av, dt_h=1.0, seed=42)
    s1, s2, s3, s4 = cmp.strategies["S1"], cmp.strategies["S2"], cmp.strategies["S3"], cmp.strategies["S4"]

    # C04: S1 rule-based is eligible for FEASIBLE without OPTIMAL
    assert s1.feasibility_status == FeasibilityStatus.FEASIBLE
    assert s1.convergence_status == ConvergenceStatus.NOT_APPLICABLE
    assert s1.optimality_status == OptimalityStatus.NOT_APPLICABLE

    # BUG-01 & BUG-02: S1 must respect soc_min >= 10% at every step and match common terminal SOC policy
    s1_soc = cmp.ems_trajectories["S1"].soc_trajectory
    assert np.all(s1_soc >= bess.soc_min - 1e-6)
    assert np.all(s1_soc <= bess.soc_max + 1e-6)
    assert s1.terminal_soc_pct is not None and s1.terminal_soc_pct >= bess.soc_init * 100.0 - 1e-4
    assert s2.total_operating_cost is not None and s1.total_operating_cost is not None
    assert s2.total_operating_cost <= s1.total_operating_cost + 1e-3

    # Independent non-applicable metrics must remain NOT_APPLICABLE
    assert s1.frequency_nadir_hz == "NOT_APPLICABLE"
    assert s4.uncertainty_cvar95_cost is not None and s4.total_operating_cost is not None
    assert s4.uncertainty_cvar95_cost >= s4.total_operating_cost - 1e-6
    assert s1.power_balance_error_mw is not None and s1.power_balance_error_mw < 1e-6
    assert s2.energy_balance_error_mwh is not None and s2.energy_balance_error_mwh < 1e-6


def test_bug01_standing_loss_soc_guard() -> None:
    """BUG-01 regression: standing loss must never pull S1 SOC below soc_min."""
    gens = (Generator(gen_id=1, bus_id=1, p_min_mw=0.0, p_max_mw=200.0, cost_b=20.0),)
    bess = BessUnit(
        bess_id=1, bus_id=1, e_cap_mwh=100.0, p_ch_max_mw=20.0, p_dis_max_mw=20.0,
        sigma_h=0.02, soc_min=0.10, soc_max=0.90, soc_init=0.10,
    )
    demand = np.full(12, 50.0)
    pv = np.zeros(12)
    wind = np.zeros(12)
    from eon_core.decision.assurance import run_s1_rule_based
    res = run_s1_rule_based(gens, bess, demand, pv, wind, dt_h=1.0, enforce_terminal_soc=False)
    assert np.all(res.soc_trajectory >= bess.soc_min - 1e-6)
    assert res.feasibility_status == FeasibilityStatus.FEASIBLE


def test_bug04_infeasible_ems_returns_none_metrics_and_skips_s4() -> None:
    """BUG-04 regression: infeasible EMS returns None metrics and S4 skips failed base schedule."""
    gens = (Generator(gen_id=1, bus_id=1, p_min_mw=0.0, p_max_mw=10.0, cost_b=20.0),)
    bess = BessUnit(
        bess_id=1, bus_id=1, e_cap_mwh=10.0, p_ch_max_mw=5.0, p_dis_max_mw=5.0,
        soc_min=0.20, soc_max=0.80, soc_init=0.50,
    )
    # Impossible demand 500 MW with reserve or terminal SOC conflict -> test MILP infeasible via reserve > sum_pmax
    from eon_core.optimization.ems import solve_ems_milp
    res_inf = solve_ems_milp(gens, bess, np.array([50.0, 50.0]), np.zeros(2), np.zeros(2), reserve_req_mw=np.array([100.0, 100.0]))
    assert res_inf.optimality_status == OptimalityStatus.INFEASIBLE
    assert res_inf.operating_cost is None
    assert res_inf.power_balance_error_mw is None
    assert res_inf.energy_balance_error_mwh is None

    cmp = compare_strategies(gens, bess, np.full(6, 500.0), np.zeros(6), np.zeros(6))
    assert cmp.strategies["S1"].feasibility_status == FeasibilityStatus.INFEASIBLE
    assert cmp.strategies["S4"].total_operating_cost is None
    assert cmp.strategies["S4"].uncertainty_cvar95_cost is None
