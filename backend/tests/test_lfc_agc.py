"""Pytest suite for M06-M08: Frequency Dynamics & Single/Two-Area LFC/AGC (V14-V20)."""

from __future__ import annotations

import math

import numpy as np

from eon_core.benchmarks import load_lfc_benchmark
from eon_core.dynamics.lfc_agc import simulate_lfc
from eon_core.schemas import ConvergenceStatus, LfcArea, LfcCase


def test_v14_v15_v16_open_loop_swing_analytical_and_rocof() -> None:
    # Open-loop swing: set huge droop R and ki=0, kp=0 so governor/AGC action ~ 0
    case = LfcCase(
        name="Open-Loop Swing",
        f_nominal_hz=50.0,
        areas=(LfcArea(area_id=1, s_base_mva=1000.0, h_s=5.0, d_pu=1.0, r_pu=1e9, t_g_s=0.1, t_t_s=0.3, kp=0.0, ki=0.0),),
    )
    dp_l = 0.02
    res = simulate_lfc(case, step_load_pu=(dp_l,), duration_s=30.0, dt_s=0.05)
    assert res.convergence_status == ConvergenceStatus.CONVERGED

    tp = 2.0 * 5.0 / 1.0
    analytical_hz = -50.0 * (dp_l / 1.0) * (1.0 - np.exp(-res.time_s / tp))
    assert np.max(np.abs(res.df_hz[0, :] - analytical_hz)) < 1e-6

    rocof_exact = -dp_l * 50.0 / (2.0 * 5.0)
    assert abs(res.rocof_initial_hz_s[0] - rocof_exact) / abs(rocof_exact) < 1e-6


def test_v17_primary_droop_steady_state() -> None:
    case = LfcCase(
        name="Primary Droop Only",
        f_nominal_hz=50.0,
        areas=(LfcArea(area_id=1, s_base_mva=1000.0, h_s=5.0, d_pu=0.8, r_pu=0.05, t_g_s=0.08, t_t_s=0.3, kp=0.0, ki=0.0),),
    )
    dp_l = 0.01
    res = simulate_lfc(case, step_load_pu=(dp_l,), duration_s=40.0, dt_s=0.05)
    expected_ss_hz = -50.0 * dp_l / (0.8 + 1.0 / 0.05)
    assert abs(res.df_hz[0, -1] - expected_ss_hz) < 1e-5


def test_v18_v20_single_area_agc_restoration_and_stability() -> None:
    case = load_lfc_benchmark("lfc_1area.json")
    res = simulate_lfc(case, step_load_pu=(0.01,), duration_s=60.0, dt_s=0.05)
    assert res.stable
    assert abs(res.df_hz[0, -1]) < 1e-4


def test_v19_two_area_lfc_equal_and_unequal_bases() -> None:
    case_eq = load_lfc_benchmark("lfc_2area.json")
    res_eq = simulate_lfc(case_eq, step_load_pu=(0.01, 0.0), duration_s=80.0, dt_s=0.05)
    assert res_eq.stable
    assert abs(res_eq.df_hz[0, -1]) < 1e-4
    assert abs(res_eq.df_hz[1, -1]) < 1e-4
    assert res_eq.ptie_pu is not None and abs(res_eq.ptie_pu[-1]) < 1e-4

    # Unequal area bases: Area 1 = 2000 MVA, Area 2 = 1000 MVA -> a12 = -2.0
    unequal_areas = (
        case_eq.areas[0],
        case_eq.areas[1].model_copy(update={"s_base_mva": 1000.0}),
    )
    case_uneq = case_eq.model_copy(update={"areas": unequal_areas})
    res_uneq = simulate_lfc(case_uneq, step_load_pu=(0.01, 0.0), duration_s=80.0, dt_s=0.05)
    assert res_uneq.stable
    assert abs(res_uneq.df_hz[0, -1]) < 1e-4
    assert abs(res_uneq.df_hz[1, -1]) < 1e-4
    assert res_uneq.ptie_pu is not None and abs(res_uneq.ptie_pu[-1]) < 1e-4
