"""Pytest suite for M04-M05: AC & DC Power Flow, Jacobian, Q-limits, and Benchmarks (V05-V13, V36)."""

from __future__ import annotations

import numpy as np
import pandapower.networks as pn
import pytest

from eon_core.benchmarks import load_network_benchmark
from eon_core.network.topology import build_topology
from eon_core.network.ybus import build_ybus
from eon_core.schemas import (
    Branch,
    Bus,
    BusType,
    ConvergenceStatus,
    Generator,
    Load,
    NetworkCase,
)
from eon_core.solvers.ac_power_flow import compute_jacobian, solve_ac_power_flow
from eon_core.solvers.dc_power_flow import solve_dc_power_flow
from eon_validation.pandapower_oracle import (
    compare_ac_pf_with_pandapower,
    compare_dc_pf_with_pandapower,
    pandapower_ppc_to_network_case,
)


def test_v05_lossless_line_active_balance() -> None:
    case = NetworkCase(
        name="Lossless 2-Bus",
        buses=(
            Bus(bus_id=1, bus_type=BusType.SLACK, base_kv=230.0),
            Bus(bus_id=2, bus_type=BusType.PQ, base_kv=230.0),
        ),
        branches=(Branch(branch_id=1, from_bus=1, to_bus=2, r_pu=0.0, x_pu=0.1, b_pu=0.0),),
        generators=(Generator(gen_id=1, bus_id=1),),
        loads=(Load(load_id=1, bus_id=2, p_mw=80.0, q_mvar=20.0),),
    )
    res = solve_ac_power_flow(case)
    assert res.convergence_status == ConvergenceStatus.CONVERGED
    assert abs(res.branch_pf_mw[0] + res.branch_pt_mw[0]) < 1e-10
    assert abs(res.p_loss_mw) < 1e-10


def test_v06_jacobian_finite_difference_verification() -> None:
    pp_net = pn.case9()
    case = pandapower_ppc_to_network_case(pp_net, "WSCC 9-Bus", "pandapower")
    topo = build_topology(case)
    ybus = build_ybus(case, topo).y_bus

    non_slack = np.array(sorted(topo.pv_indices + topo.pq_indices), dtype=np.int64)
    pq_idx = np.array(sorted(topo.pq_indices), dtype=np.int64)
    v_mag = np.full(topo.n_bus, 1.0)
    v_ang = np.linspace(0.0, -0.1, topo.n_bus)
    v_complex = v_mag * np.exp(1j * v_ang)

    j_ana = compute_jacobian(ybus, v_complex, non_slack, pq_idx).toarray()

    def eval_pq(ang: np.ndarray, vm: np.ndarray) -> np.ndarray:
        vc = vm * np.exp(1j * ang)
        s = vc * np.conj(ybus @ vc)
        return np.concatenate((s.real[non_slack], s.imag[pq_idx]))

    eps = 1e-7
    n_ns = len(non_slack)
    n_pq = len(pq_idx)
    j_fd = np.zeros_like(j_ana)
    for col_i, bus_i in enumerate(non_slack):
        a_p, a_m = v_ang.copy(), v_ang.copy()
        a_p[bus_i] += eps
        a_m[bus_i] -= eps
        j_fd[:, col_i] = (eval_pq(a_p, v_mag) - eval_pq(a_m, v_mag)) / (2.0 * eps)
    for col_i, bus_i in enumerate(pq_idx):
        v_p, v_m = v_mag.copy(), v_mag.copy()
        v_p[bus_i] += eps
        v_m[bus_i] -= eps
        j_fd[:, n_ns + col_i] = (eval_pq(v_ang, v_p) - eval_pq(v_ang, v_m)) / (2.0 * eps)

    assert np.max(np.abs(j_ana - j_fd)) < 1e-6


def test_v07_analytical_3bus_ac_pf() -> None:
    case = load_network_benchmark("3bus_analytical.json")
    res, diff = compare_ac_pf_with_pandapower(case)
    assert res.convergence_status == ConvergenceStatus.CONVERGED
    assert res.max_mismatch_pu < 1e-8
    assert res.iterations <= 6
    assert diff.max_v_diff_pu < 1e-6
    assert diff.max_ang_diff_deg < 1e-5


@pytest.mark.parametrize("loader,name", [(pn.case9, "WSCC 9-Bus"), (pn.case14, "IEEE 14-Bus"), (pn.case39, "IEEE 39-Bus")])
def test_v08_v09_v10_ieee_benchmarks_ac_pf(loader, name: str) -> None:
    case = pandapower_ppc_to_network_case(loader(), name, "pandapower / MATPOWER")
    res, diff = compare_ac_pf_with_pandapower(case, enforce_q_limits=True)
    assert res.convergence_status == ConvergenceStatus.CONVERGED
    assert res.max_mismatch_pu < 1e-8
    assert diff.max_v_diff_pu < 1e-6
    assert diff.max_ang_diff_deg < 1e-5
    assert diff.p_loss_diff_mw < 1e-4


def test_v09_q_limit_pv_to_pq_switching() -> None:
    case = load_network_benchmark("3bus_analytical.json")
    # Tighten Gen 2 Q_max to 10 MVAr to force PV -> PQ switching
    tight_gens = (
        case.generators[0],
        case.generators[1].model_copy(update={"q_max_mvar": 10.0, "q_min_mvar": -10.0}),
    )
    tight_case = case.model_copy(update={"generators": tight_gens})
    res, diff = compare_ac_pf_with_pandapower(tight_case, enforce_q_limits=True)
    assert res.convergence_status == ConvergenceStatus.CONVERGED
    assert 2 in res.pv_converted_to_pq
    assert diff.max_v_diff_pu < 1e-6


def test_v12_v13_dc_pf_and_zero_loss_invariant() -> None:
    for loader, name in [(pn.case14, "IEEE 14-Bus"), (pn.case39, "IEEE 39-Bus")]:
        case = pandapower_ppc_to_network_case(loader(), name, "pandapower / MATPOWER")
        res, diff = compare_dc_pf_with_pandapower(case)
        assert res.convergence_status == ConvergenceStatus.CONVERGED
        assert diff.max_ang_diff_deg < 1e-5
        assert abs(res.p_loss_mw) < 1e-10
        total_gen = float(np.sum(res.p_gen_bus_mw))
        total_load = sum(ld.p_mw for ld in case.loads if ld.in_service) + sum(b.g_shunt_mw for b in case.buses)
        assert abs(total_gen - total_load) < 1e-8


def test_v36_non_convergence_not_misclassified_as_infeasible() -> None:
    case = load_network_benchmark("3bus_analytical.json")
    # Extreme 15x load to force NR voltage collapse / non-convergence
    heavy_loads = tuple(ld.model_copy(update={"p_mw": ld.p_mw * 15.0, "q_mvar": ld.q_mvar * 15.0}) for ld in case.loads)
    stressed = case.model_copy(update={"loads": heavy_loads})
    res = solve_ac_power_flow(stressed, max_iter=15)
    assert res.convergence_status == ConvergenceStatus.NON_CONVERGED
    assert res.feasibility_status.value == "NOT_EVALUATED"
