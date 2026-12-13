"""Pytest suite for M01-M03: Per-Unit, Topology, and Y-Bus (V01-V05, V35)."""

from __future__ import annotations

import math

import numpy as np
import pandapower.networks as pn
import pytest

from eon_core.benchmarks import load_network_benchmark
from eon_core.exceptions import NetworkTopologyError
from eon_core.network.per_unit import change_pu_base, ohm_to_pu, pu_to_ohm
from eon_core.network.topology import build_topology
from eon_core.network.ybus import build_ybus
from eon_core.schemas import Branch, Bus, BusType, Generator, NetworkCase
from eon_validation.pandapower_oracle import (
    network_case_to_pandapower,
    pandapower_ppc_to_network_case,
)


def test_v01_per_unit_round_trip() -> None:
    z_ohm = complex(12.5, 48.3)
    z_pu = ohm_to_pu(z_ohm, base_mva=100.0, base_kv=230.0)
    z_back = pu_to_ohm(z_pu, base_mva=100.0, base_kv=230.0)
    assert abs(z_back - z_ohm) < 1e-12

    z_scaled = change_pu_base(0.12j, s_base_old=50.0, v_base_old=132.0, s_base_new=100.0, v_base_new=138.0)
    z_reverted = change_pu_base(z_scaled, s_base_old=100.0, v_base_old=138.0, s_base_new=50.0, v_base_new=132.0)
    assert abs(z_reverted - 0.12j) < 1e-12


def test_v02_analytical_3bus_ybus() -> None:
    case = load_network_benchmark("3bus_analytical.json")
    ybus = build_ybus(case).y_bus.toarray()

    y12 = 1.0 / complex(0.02, 0.06)
    y13 = 1.0 / complex(0.08, 0.24)
    y23 = 1.0 / complex(0.06, 0.18)

    y11_exact = y12 + y13 + 1j * (0.03 / 2.0 + 0.025 / 2.0)
    assert abs(ybus[0, 0] - y11_exact) < 1e-12
    assert abs(ybus[0, 1] - (-y12)) < 1e-12
    assert abs(ybus[0, 2] - (-y13)) < 1e-12
    assert abs(ybus[1, 2] - (-y23)) < 1e-12


def test_v03_ieee14_ybus_matches_pandapower() -> None:
    import pandapower as pp

    pp_net = pn.case14()
    case = pandapower_ppc_to_network_case(pp_net, "IEEE 14-Bus", "IEEE / pandapower")
    y_eon = build_ybus(case).y_bus.toarray()

    net_rebuilt = network_case_to_pandapower(case)
    pp.runpp(net_rebuilt, calculate_voltage_angles=True)
    y_pp = net_rebuilt._ppc["internal"]["Ybus"].toarray()
    assert np.max(np.abs(y_eon - y_pp)) < 1e-10


def test_v04_parallel_branch_and_phase_shift() -> None:
    import pandapower as pp

    case = NetworkCase(
        name="Parallel + Phase-Shift 3-Bus",
        base_mva=100.0,
        buses=(
            Bus(bus_id=1, bus_type=BusType.SLACK, base_kv=110.0),
            Bus(bus_id=2, bus_type=BusType.PQ, base_kv=110.0),
            Bus(bus_id=3, bus_type=BusType.PQ, base_kv=110.0),
        ),
        branches=(
            Branch(branch_id=1, from_bus=1, to_bus=2, r_pu=0.01, x_pu=0.10, b_pu=0.02),
            Branch(branch_id=2, from_bus=1, to_bus=2, r_pu=0.02, x_pu=0.15, b_pu=0.01),
            Branch(branch_id=3, from_bus=2, to_bus=3, r_pu=0.01, x_pu=0.08, tap_ratio=1.05, shift_deg=10.0),
        ),
        generators=(Generator(gen_id=1, bus_id=1),),
    )
    y_eon = build_ybus(case).y_bus.toarray()
    net = network_case_to_pandapower(case)
    pp.runpp(net, calculate_voltage_angles=True)
    y_pp = net._ppc["internal"]["Ybus"].toarray()
    assert np.max(np.abs(y_eon - y_pp)) < 1e-10


def test_v35_disconnected_island_without_slack_raises() -> None:
    case = NetworkCase(
        name="Islanded",
        buses=(
            Bus(bus_id=1, bus_type=BusType.SLACK, base_kv=110.0),
            Bus(bus_id=2, bus_type=BusType.PQ, base_kv=110.0),
            Bus(bus_id=3, bus_type=BusType.PQ, base_kv=110.0),
        ),
        branches=(Branch(branch_id=1, from_bus=1, to_bus=2, r_pu=0.01, x_pu=0.1),),
        generators=(Generator(gen_id=1, bus_id=1),),
    )
    with pytest.raises(NetworkTopologyError):
        build_topology(case)
