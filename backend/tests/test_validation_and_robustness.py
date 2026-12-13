"""Pytest suite for C07 Serialization, V38 Invalid Inputs, and V39 Performance Measurement."""

from __future__ import annotations

import time
import tracemalloc

import pandapower.networks as pn
import pytest
from pydantic import ValidationError

from eon_core.schemas import Bus, BusType, LfcArea, LfcCase
from eon_core.serialization import scientific_hash
from eon_core.solvers.ac_power_flow import solve_ac_power_flow
from eon_validation.pandapower_oracle import pandapower_ppc_to_network_case


def test_v33_deterministic_scientific_hash() -> None:
    res_a = {"case": "case14", "v_mag_pu": [1.06, 1.045], "seed": 42}
    res_b = {"seed": 42, "v_mag_pu": [1.06, 1.045], "case": "case14"}
    assert scientific_hash(res_a) == scientific_hash(res_b)


def test_v38_invalid_and_non_finite_inputs_rejected() -> None:
    with pytest.raises(ValidationError):
        Bus(bus_id=1, bus_type=BusType.SLACK, base_kv=110.0, v_mag_pu=float("nan"))
    with pytest.raises(ValidationError):
        Bus(bus_id=1, bus_type=BusType.SLACK, base_kv=110.0, v_ang_deg=float("inf"))
    with pytest.raises(ValidationError):
        LfcArea(area_id=1, h_s=-1.0, d_pu=0.8, r_pu=0.05, t_g_s=0.1, t_t_s=0.3)
    with pytest.raises(ValidationError):
        LfcCase(
            name="Static Rejected",
            has_dynamic_params=False,  # type: ignore[arg-type]
            areas=(LfcArea(area_id=1, h_s=5.0, d_pu=0.8, r_pu=0.05, t_g_s=0.1, t_t_s=0.3),),
        )


def test_v39_case39_runtime_and_memory_measurement() -> None:
    case = pandapower_ppc_to_network_case(pn.case39(), "IEEE 39-Bus", "pandapower")
    tracemalloc.start()
    t0 = time.perf_counter()
    res = solve_ac_power_flow(case)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    assert res.convergence_status.value == "CONVERGED"
    assert elapsed_ms < 2000.0
    assert peak_bytes < 50 * 1024 * 1024
