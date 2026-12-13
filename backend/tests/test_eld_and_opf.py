"""Pytest suite for M09 (ELD) and M10 (DC-OPF) (V21-V23, V37)."""

from __future__ import annotations

import numpy as np
import pandapower as pp
import pandapower.networks as pn

from eon_core.optimization.eld import solve_eld
from eon_core.optimization.opf import solve_dc_opf
from eon_core.schemas import (
    Branch,
    Bus,
    BusType,
    ConvergenceStatus,
    FeasibilityStatus,
    Generator,
    Load,
    NetworkCase,
    OptimalityStatus,
)
from eon_validation.pandapower_oracle import (
    network_case_to_pandapower,
    pandapower_ppc_to_network_case,
)


def test_v21_v22_quadratic_and_linear_eld() -> None:
    # Wood & Wollenberg style 3-generator quadratic ELD
    gens_quad = (
        Generator(gen_id=1, bus_id=1, p_min_mw=50.0, p_max_mw=250.0, cost_a=0.008, cost_b=7.0, cost_c=200.0),
        Generator(gen_id=2, bus_id=1, p_min_mw=40.0, p_max_mw=200.0, cost_a=0.012, cost_b=6.5, cost_c=150.0),
        Generator(gen_id=3, bus_id=1, p_min_mw=30.0, p_max_mw=150.0, cost_a=0.015, cost_b=7.5, cost_c=100.0),
    )
    res_q = solve_eld(gens_quad, demand_mw=350.0)
    assert res_q.convergence_status == ConvergenceStatus.CONVERGED
    assert res_q.feasibility_status == FeasibilityStatus.FEASIBLE
    assert res_q.optimality_status == OptimalityStatus.OPTIMAL
    assert res_q.power_balance_error_mw < 1e-6
    # Interior units must share equal incremental cost lambda
    for i, g in enumerate(gens_quad):
        if g.p_min_mw + 1e-4 < res_q.p_gen_mw[i] < g.p_max_mw - 1e-4:
            assert abs(res_q.incremental_costs[i] - res_q.lambda_marginal) < 1e-5

    # Purely linear (cost_a == 0) ELD
    gens_lin = tuple(g.model_copy(update={"cost_a": 0.0}) for g in gens_quad)
    res_l = solve_eld(gens_lin, demand_mw=350.0)
    assert res_l.optimality_status == OptimalityStatus.OPTIMAL
    assert res_l.power_balance_error_mw < 1e-6
    # Cheapest unit (gen 2, b=6.5) must be fully loaded to 200 MW
    assert abs(res_l.p_gen_mw[1] - 200.0) < 1e-5


def test_v23_dc_opf_vs_pandapower_and_phase_shift() -> None:
    pp_net = pn.case9()
    pp.rundcopp(pp_net)
    case = pandapower_ppc_to_network_case(pn.case9(), "WSCC 9-Bus OPF", "pandapower")
    pc = pp_net.poly_cost
    costed_gens = tuple(
        g.model_copy(
            update={
                "cost_a": float(pc.iloc[idx]["cp2_eur_per_mw2"]),
                "cost_b": float(pc.iloc[idx]["cp1_eur_per_mw"]),
                "cost_c": float(pc.iloc[idx]["cp0_eur"]),
            }
        )
        for idx, g in enumerate(case.generators)
    )
    eon_res = solve_dc_opf(case.model_copy(update={"generators": costed_gens}))
    assert eon_res.optimality_status == OptimalityStatus.OPTIMAL
    assert eon_res.feasibility_status == FeasibilityStatus.FEASIBLE
    assert eon_res.power_balance_error_mw < 1e-5
    rel_cost_diff = abs(eon_res.total_cost - float(pp_net.res_cost)) / float(pp_net.res_cost)
    assert rel_cost_diff < 1e-6

    # Phase-shift + linear LP DC-OPF check
    ps_case = NetworkCase(
        name="Phase-Shift DC-OPF",
        buses=(
            Bus(bus_id=1, bus_type=BusType.SLACK, base_kv=110.0),
            Bus(bus_id=2, bus_type=BusType.PV, base_kv=110.0),
        ),
        branches=(
            Branch(branch_id=1, from_bus=1, to_bus=2, r_pu=0.0, x_pu=0.1, rate_a_mva=150.0, shift_deg=5.0),
        ),
        generators=(
            Generator(gen_id=1, bus_id=1, p_min_mw=0.0, p_max_mw=200.0, cost_b=20.0),
            Generator(gen_id=2, bus_id=2, p_min_mw=0.0, p_max_mw=200.0, cost_b=35.0),
        ),
        loads=(Load(load_id=1, bus_id=2, p_mw=100.0),),
    )
    ps_res = solve_dc_opf(ps_case)
    assert ps_res.optimality_status == OptimalityStatus.OPTIMAL
    assert ps_res.power_balance_error_mw < 1e-6


def test_v37_infeasible_demand_reported_infeasible() -> None:
    case = NetworkCase(
        name="Infeasible Demand",
        buses=(
            Bus(bus_id=1, bus_type=BusType.SLACK, base_kv=110.0),
            Bus(bus_id=2, bus_type=BusType.PQ, base_kv=110.0),
        ),
        branches=(Branch(branch_id=1, from_bus=1, to_bus=2, r_pu=0.0, x_pu=0.1, rate_a_mva=50.0),),
        generators=(Generator(gen_id=1, bus_id=1, p_min_mw=0.0, p_max_mw=100.0, cost_b=20.0),),
        loads=(Load(load_id=1, bus_id=2, p_mw=80.0),),
    )
    # Branch limit 50 MW < 80 MW load -> infeasible DC-OPF
    res = solve_dc_opf(case)
    assert res.optimality_status == OptimalityStatus.INFEASIBLE
    assert res.feasibility_status == FeasibilityStatus.INFEASIBLE
