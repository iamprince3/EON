"""Pytest suite for M11 (PV), M12 (Wind), M13 (BESS), and M14 (EMS) (V25-V30)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from eon_core.optimization.ems import solve_ems_milp
from eon_core.resources.bess import step_bess_soc
from eon_core.resources.renewables import compute_pv_profile, compute_wind_profile
from eon_core.schemas import (
    BessUnit,
    FeasibilityStatus,
    Generator,
    OptimalityStatus,
    SolarPlant,
    WindFarm,
)


def test_v25_pv_non_negative_and_inverter_clipping() -> None:
    plant = SolarPlant(plant_id=1, bus_id=1, p_rated_dc_mw=120.0, p_inv_max_mw=100.0, gamma_per_c=-0.005)
    g = np.array([0.0, 500.0, 1000.0, 1500.0])
    t = np.array([25.0, 250.0, 25.0, 10.0])  # Extreme 250 C tests non-negativity clamp
    p_ac = compute_pv_profile(plant, g, t)
    assert np.all(np.isfinite(p_ac))
    assert np.all(p_ac >= 0.0)
    assert p_ac[0] == 0.0
    assert p_ac[1] == 0.0
    assert p_ac[3] <= 100.0 + 1e-12

    with pytest.raises(ValueError):
        compute_pv_profile(plant, np.array([-10.0]), np.array([25.0]))


def test_v26_wind_power_curve_boundaries() -> None:
    farm = WindFarm(farm_id=1, bus_id=1, p_rated_mw=50.0, v_in_ms=3.0, v_rated_ms=12.0, v_out_ms=25.0)
    v = np.array([0.0, 2.9, 3.0, 7.5, 12.0, 25.0, 25.1])
    p = compute_wind_profile(farm, v)
    assert p[0] == 0.0 and p[1] == 0.0 and p[2] == 0.0
    assert 0.0 < p[3] < 50.0
    assert abs(p[4] - 50.0) < 1e-12
    assert abs(p[5] - 50.0) < 1e-12
    assert p[6] == 0.0


def test_v27_bess_timestep_consistency() -> None:
    unit = BessUnit(bess_id=1, bus_id=1, e_cap_mwh=100.0, p_ch_max_mw=50.0, p_dis_max_mw=50.0, sigma_h=0.02, soc_init=0.8)
    soc_1h = step_bess_soc(unit, unit.soc_init, 0.0, 0.0, dt_h=1.0)
    soc_sub = unit.soc_init
    for _ in range(4):
        soc_sub = step_bess_soc(unit, soc_sub, 0.0, 0.0, dt_h=0.25)
    assert abs(soc_1h - soc_sub) < 1e-12

    with pytest.raises(ValueError):
        step_bess_soc(unit, 0.5, 10.0, 10.0, dt_h=1.0)


def test_v28_v29_v30_ems_milp_balance_and_no_simultaneous_ch_dis() -> None:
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

    res = solve_ems_milp(gens, bess, demand, pv_av, w_av, dt_h=1.0, curtailment_penalty=500.0)
    assert res.optimality_status == OptimalityStatus.OPTIMAL
    assert res.feasibility_status == FeasibilityStatus.FEASIBLE
    assert not res.simultaneous_ch_dis_detected
    assert res.power_balance_error_mw < 1e-6
    assert res.energy_balance_error_mwh < 1e-6
    assert res.bess_balance_error_mwh < 1e-6
    assert res.soc_trajectory[-1] >= bess.soc_init - 1e-6
