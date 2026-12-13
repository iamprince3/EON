"""Project EON — Localhost FastAPI Gateway wrapping eon_core scientific solvers."""

from __future__ import annotations

import csv
import io
import json
import math
import time
from pathlib import Path
from typing import Any, Literal

import numpy as np
import pandapower.networks as pn
import scipy
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, ConfigDict, Field

from eon_api.db import get_experiment, init_db, list_experiments, save_experiment
from eon_core import __version__ as EON_VERSION
from eon_core.benchmarks import load_lfc_benchmark, load_network_benchmark
from eon_core.decision.assurance import compare_strategies
from eon_core.dynamics.lfc_agc import simulate_lfc
from eon_core.exceptions import EonError
from eon_core.network.topology import build_topology
from eon_core.network.ybus import build_ybus
from eon_core.optimization.eld import solve_eld
from eon_core.optimization.ems import solve_ems_milp
from eon_core.optimization.opf import solve_dc_opf
from eon_core.resources.bess import step_bess_soc
from eon_core.resources.renewables import compute_pv_profile, compute_wind_profile
from eon_core.schemas import (
    BessUnit,
    ConvergenceStatus,
    FeasibilityStatus,
    Generator,
    LfcCase,
    NetworkCase,
    OptimalityStatus,
    SolarPlant,
    WindFarm,
)
from eon_core.solvers.ac_power_flow import solve_ac_power_flow
from eon_core.solvers.dc_power_flow import solve_dc_power_flow
from eon_validation.pandapower_oracle import pandapower_ppc_to_network_case

_ROOT_DIR = Path(__file__).resolve().parent.parent.parent
_BENCHMARK_DIR = _ROOT_DIR / "backend" / "data" / "benchmarks"
_RESEARCH_DIR = _ROOT_DIR / "research"

app = FastAPI(
    title="EON — Energy Operation Network API",
    version=EON_VERSION,
    description="Offline academic smart grid research workstation backend (localhost only).",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173", "http://127.0.0.1:4173", "http://localhost:4173"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


class _StrictReq(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)


class PowerFlowRequest(_StrictReq):
    benchmark_id: str = "case14"
    method: Literal["ac_nr", "dc"] = "ac_nr"
    tol: float = Field(default=1e-8, gt=1e-12, le=1e-2)
    max_iter: int = Field(default=50, ge=1, le=200)
    enforce_q_limits: bool = True
    case: NetworkCase | None = None


class LfcRequest(_StrictReq):
    benchmark_id: str = "lfc_2area"
    case: LfcCase | None = None
    step_load_pu: tuple[float, ...] = (0.01, 0.0)
    duration_s: float = Field(default=60.0, gt=1.0, le=300.0)
    dt_s: float = Field(default=0.05, ge=0.01, le=1.0)


class EldRequest(_StrictReq):
    generators: tuple[Generator, ...] = Field(..., min_length=1, max_length=100)
    demand_mw: float = Field(..., gt=0.0, le=1e6)


class DcOpfRequest(_StrictReq):
    benchmark_id: str = "case9"
    case: NetworkCase | None = None


class RenewablesRequest(_StrictReq):
    solar_plant: SolarPlant
    wind_farm: WindFarm
    irradiance_w_m2: list[float] = Field(..., min_length=1, max_length=168)
    t_amb_c: list[float] = Field(..., min_length=1, max_length=168)
    wind_speed_ms: list[float] = Field(..., min_length=1, max_length=168)


class BessSimRequest(_StrictReq):
    bess: BessUnit
    p_ch_mw: list[float] = Field(..., min_length=1, max_length=168)
    p_dis_mw: list[float] = Field(..., min_length=1, max_length=168)
    dt_h: float = Field(default=1.0, gt=0.0, le=24.0)


class EmsRequest(_StrictReq):
    benchmark_id: str = "indragrid_12_ems"
    generators: tuple[Generator, ...] = Field(..., min_length=1, max_length=50)
    bess: BessUnit
    demand_mw: list[float] = Field(..., min_length=1, max_length=168)
    pv_avail_mw: list[float] = Field(..., min_length=1, max_length=168)
    wind_avail_mw: list[float] = Field(..., min_length=1, max_length=168)
    dt_h: float = Field(default=1.0, gt=0.0, le=24.0)
    curtailment_penalty: float = Field(default=500.0, ge=0.0)
    enforce_terminal_soc: bool = True


class DecisionCompareRequest(_StrictReq):
    benchmark_id: str = "indragrid_12_ems"
    generators: tuple[Generator, ...] = Field(..., min_length=1, max_length=50)
    bess: BessUnit
    demand_mw: list[float] = Field(..., min_length=1, max_length=168)
    pv_avail_mw: list[float] = Field(..., min_length=1, max_length=168)
    wind_avail_mw: list[float] = Field(..., min_length=1, max_length=168)
    dt_h: float = Field(default=1.0, gt=0.0, le=24.0)
    seed: int = Field(default=42, ge=0, le=1_000_000)
    enforce_terminal_soc: bool = True


_NETWORK_CACHE: dict[str, NetworkCase] = {}


def _get_network_case(benchmark_id: str) -> NetworkCase:
    if benchmark_id in _NETWORK_CACHE:
        return _NETWORK_CACHE[benchmark_id]
    if benchmark_id == "3bus_analytical":
        case = load_network_benchmark("3bus_analytical.json")
    elif benchmark_id == "case9":
        n = pn.case9()
        c = pandapower_ppc_to_network_case(n, "WSCC 9-Bus (MATPOWER)", "pandapower / MATPOWER case9")
        pc = n.poly_cost
        gens = tuple(
            g.model_copy(
                update={
                    "cost_a": float(pc.iloc[i]["cp2_eur_per_mw2"]),
                    "cost_b": float(pc.iloc[i]["cp1_eur_per_mw"]),
                    "cost_c": float(pc.iloc[i]["cp0_eur"]),
                }
            )
            for i, g in enumerate(c.generators)
        )
        case = c.model_copy(update={"generators": gens})
    elif benchmark_id == "case14":
        case = pandapower_ppc_to_network_case(pn.case14(), "IEEE 14-Bus", "pandapower / MATPOWER case14")
    elif benchmark_id == "case39":
        case = pandapower_ppc_to_network_case(pn.case39(), "IEEE 39-Bus (New England)", "pandapower / MATPOWER case39")
    else:
        raise HTTPException(status_code=404, detail=f"Unknown network benchmark: {benchmark_id}")
    _NETWORK_CACHE[benchmark_id] = case
    return case


@app.on_event("startup")
def _on_startup() -> None:
    init_db()


@app.get("/api/v1/health")
def health() -> dict[str, Any]:
    return {
        "status": "OK",
        "engine_version": EON_VERSION,
        "numpy_version": np.__version__,
        "scipy_version": scipy.__version__,
        "mode": "offline_academic_simulator",
    }


@app.get("/api/v1/benchmarks")
def list_benchmarks() -> dict[str, list[dict[str, str]]]:
    return {
        "network": [
            {"id": "3bus_analytical", "name": "Analytical 3-Bus System", "buses": "3"},
            {"id": "case9", "name": "WSCC 9-Bus (MATPOWER)", "buses": "9"},
            {"id": "case14", "name": "IEEE 14-Bus", "buses": "14"},
            {"id": "case39", "name": "IEEE 39-Bus New England", "buses": "39"},
        ],
        "lfc": [
            {"id": "lfc_1area", "name": "Elgerd Single-Area LFC", "areas": "1"},
            {"id": "lfc_2area", "name": "Elgerd Two-Area LFC", "areas": "2"},
        ],
        "ems": [
            {"id": "indragrid_12_ems", "name": "IndraGrid-12 Synthetic 24-h EMS", "horizon_h": "24"},
        ],
    }


@app.get("/api/v1/benchmarks/{benchmark_id}")
def get_benchmark(benchmark_id: str) -> dict[str, Any]:
    if benchmark_id in {"3bus_analytical", "case9", "case14", "case39"}:
        return _get_network_case(benchmark_id).model_dump(mode="json")
    if benchmark_id in {"lfc_1area", "lfc_2area"}:
        return load_lfc_benchmark(f"{benchmark_id}.json").model_dump(mode="json")
    if benchmark_id == "indragrid_12_ems":
        return json.loads((_BENCHMARK_DIR / "indragrid_12_ems.json").read_text(encoding="utf-8"))
    raise HTTPException(status_code=404, detail=f"Benchmark '{benchmark_id}' not found")


@app.post("/api/v1/simulate/power-flow")
def simulate_power_flow(req: PowerFlowRequest) -> dict[str, Any]:
    case = req.case if req.case is not None else _get_network_case(req.benchmark_id)
    try:
        t0 = time.perf_counter()
        topo = build_topology(case)
        ybus_res = build_ybus(case, topo)
        if req.method == "dc":
            res = solve_dc_power_flow(case, topo=topo)
            rt_ms = (time.perf_counter() - t0) * 1000.0
            sci = {
                "method": "dc",
                "bus_ids": list(topo.idx_to_bus_id),
                "v_mag_pu": None,  # DC assumes |V| ~ 1.0 pu; do not fabricate AC voltages
                "v_ang_deg": res.v_ang_deg.tolist(),
                "p_gen_bus_mw": res.p_gen_bus_mw.tolist(),
                "q_gen_bus_mvar": None,
                "branch_pf_mw": res.branch_pf_mw.tolist(),
                "branch_qf_mvar": None,
                "p_loss_mw": res.p_loss_mw,
                "iterations": 1,
                "max_mismatch_pu": 0.0,
                "mismatch_history": [],
                "ybus_nnz": int(ybus_res.y_bus.nnz),
                "ybus_shape": list(ybus_res.y_bus.shape),
                "violations": list(res.violations),
                "convergence_status": res.convergence_status.value,
                "feasibility_status": res.feasibility_status.value,
                "optimality_status": res.optimality_status.value,
            }
        else:
            res_ac = solve_ac_power_flow(
                case, topo=topo, ybus_res=ybus_res, tol=req.tol, max_iter=req.max_iter, enforce_q_limits=req.enforce_q_limits
            )
            rt_ms = (time.perf_counter() - t0) * 1000.0
            sci = {
                "method": "ac_nr",
                "bus_ids": list(topo.idx_to_bus_id),
                "v_mag_pu": res_ac.v_mag_pu.tolist(),
                "v_ang_deg": res_ac.v_ang_deg.tolist(),
                "p_gen_bus_mw": res_ac.p_gen_bus_mw.tolist(),
                "q_gen_bus_mvar": res_ac.q_gen_bus_mvar.tolist(),
                "branch_pf_mw": res_ac.branch_pf_mw.tolist(),
                "branch_qf_mvar": res_ac.branch_qf_mvar.tolist(),
                "p_loss_mw": res_ac.p_loss_mw,
                "iterations": res_ac.iterations,
                "max_mismatch_pu": res_ac.max_mismatch_pu,
                "mismatch_history": list(res_ac.mismatch_history),
                "pv_converted_to_pq": list(res_ac.pv_converted_to_pq),
                "ybus_nnz": int(ybus_res.y_bus.nnz),
                "ybus_shape": list(ybus_res.y_bus.shape),
                "violations": list(res_ac.violations),
                "convergence_status": res_ac.convergence_status.value,
                "feasibility_status": res_ac.feasibility_status.value,
                "optimality_status": res_ac.optimality_status.value,
            }
    except EonError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    meta = save_experiment(
        experiment_type=f"power_flow_{req.method}",
        benchmark_id=req.benchmark_id,
        convergence_status=sci["convergence_status"],
        feasibility_status=sci["feasibility_status"],
        optimality_status=sci["optimality_status"],
        input_params={"benchmark_id": req.benchmark_id, "method": req.method, "n_bus": len(case.buses)},
        solver_config={"tol": req.tol, "max_iter": req.max_iter, "enforce_q_limits": req.enforce_q_limits},
        scientific_result=sci,
        runtime_ms=rt_ms,
    )
    return {"scientific_result": sci, "execution_metadata": meta}


@app.post("/api/v1/simulate/lfc")
def simulate_lfc_endpoint(req: LfcRequest) -> dict[str, Any]:
    case = req.case if req.case is not None else load_lfc_benchmark(f"{req.benchmark_id}.json")
    if len(req.step_load_pu) != len(case.areas):
        raise HTTPException(
            status_code=422,
            detail=f"Expected {len(case.areas)} step_load_pu entries for {case.name}, got {len(req.step_load_pu)}",
        )
    t0 = time.perf_counter()
    res = simulate_lfc(case, step_load_pu=req.step_load_pu, duration_s=req.duration_s, dt_s=req.dt_s)
    rt_ms = (time.perf_counter() - t0) * 1000.0
    feas = FeasibilityStatus.FEASIBLE.value if res.stable else FeasibilityStatus.INFEASIBLE.value
    sci = {
        "name": case.name,
        "n_areas": len(case.areas),
        "time_s": res.time_s.tolist(),
        "df_hz": res.df_hz.tolist(),
        "df_pu": res.df_pu.tolist(),
        "ptie_mw": res.ptie_mw.tolist() if res.ptie_mw is not None else None,
        "ace_pu": res.ace_pu.tolist(),
        "nadir_hz": list(res.nadir_hz),
        "max_dev_hz": list(res.max_dev_hz),
        "rocof_initial_hz_s": list(res.rocof_initial_hz_s),
        "settling_time_s": list(res.settling_time_s),
        "eigenvalues_real": list(res.eigenvalues_real),
        "stable": res.stable,
        "convergence_status": res.convergence_status.value,
        "feasibility_status": feas,
        "optimality_status": OptimalityStatus.NOT_APPLICABLE.value,
    }
    meta = save_experiment(
        experiment_type="lfc_agc",
        benchmark_id=req.benchmark_id,
        convergence_status=sci["convergence_status"],
        feasibility_status=feas,
        optimality_status=OptimalityStatus.NOT_APPLICABLE.value,
        input_params={"benchmark_id": req.benchmark_id, "step_load_pu": list(req.step_load_pu)},
        solver_config={"duration_s": req.duration_s, "dt_s": req.dt_s},
        scientific_result=sci,
        runtime_ms=rt_ms,
    )
    return {"scientific_result": sci, "execution_metadata": meta}


@app.post("/api/v1/optimize/eld")
def optimize_eld(req: EldRequest) -> dict[str, Any]:
    t0 = time.perf_counter()
    res = solve_eld(req.generators, req.demand_mw)
    rt_ms = (time.perf_counter() - t0) * 1000.0
    sci = {
        "p_gen_mw": res.p_gen_mw.tolist(),
        "total_cost": res.total_cost,
        "lambda_marginal": res.lambda_marginal,
        "incremental_costs": res.incremental_costs.tolist(),
        "power_balance_error_mw": res.power_balance_error_mw,
        "violations": list(res.violations),
        "convergence_status": res.convergence_status.value,
        "feasibility_status": res.feasibility_status.value,
        "optimality_status": res.optimality_status.value,
    }
    meta = save_experiment(
        experiment_type="eld",
        benchmark_id="custom_eld",
        convergence_status=sci["convergence_status"],
        feasibility_status=sci["feasibility_status"],
        optimality_status=sci["optimality_status"],
        input_params={"demand_mw": req.demand_mw, "n_gens": len(req.generators)},
        solver_config={"method": "lambda_bisection_or_highs_lp"},
        scientific_result=sci,
        runtime_ms=rt_ms,
    )
    return {"scientific_result": sci, "execution_metadata": meta}


@app.post("/api/v1/optimize/dc-opf")
def optimize_dc_opf(req: DcOpfRequest) -> dict[str, Any]:
    case = req.case if req.case is not None else _get_network_case(req.benchmark_id)
    try:
        t0 = time.perf_counter()
        res = solve_dc_opf(case)
        rt_ms = (time.perf_counter() - t0) * 1000.0
    except EonError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    sci = {
        "p_gen_mw": res.p_gen_mw.tolist(),
        "v_ang_deg": res.v_ang_deg.tolist(),
        "branch_pf_mw": res.branch_pf_mw.tolist(),
        "total_cost": res.total_cost,
        "lmp_currency_mwh": res.lmp_currency_mwh.tolist(),
        "binding_branches": list(res.binding_branches),
        "power_balance_error_mw": res.power_balance_error_mw,
        "violations": list(res.violations),
        "ac_opf_status": "DEFERRED_P1",
        "convergence_status": res.convergence_status.value,
        "feasibility_status": res.feasibility_status.value,
        "optimality_status": res.optimality_status.value,
    }
    meta = save_experiment(
        experiment_type="dc_opf",
        benchmark_id=req.benchmark_id,
        convergence_status=sci["convergence_status"],
        feasibility_status=sci["feasibility_status"],
        optimality_status=sci["optimality_status"],
        input_params={"benchmark_id": req.benchmark_id},
        solver_config={"method": "scipy_highs_lp_slsqp_qp"},
        scientific_result=sci,
        runtime_ms=rt_ms,
    )
    return {"scientific_result": sci, "execution_metadata": meta}


@app.post("/api/v1/simulate/renewables")
def simulate_renewables(req: RenewablesRequest) -> dict[str, Any]:
    if not (len(req.irradiance_w_m2) == len(req.t_amb_c) == len(req.wind_speed_ms)):
        raise HTTPException(status_code=422, detail="Irradiance, temperature, and wind arrays must have equal length")
    try:
        g = np.array(req.irradiance_w_m2, dtype=np.float64)
        t_amb = np.array(req.t_amb_c, dtype=np.float64)
        v = np.array(req.wind_speed_ms, dtype=np.float64)
        t_cell = t_amb + ((req.solar_plant.noct_c - 20.0) / 800.0) * g
        pv_ac = compute_pv_profile(req.solar_plant, g, t_amb)
        w_ac = compute_wind_profile(req.wind_farm, v)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return {
        "scientific_result": {
            "t_cell_c": t_cell.tolist(),
            "pv_avail_mw": pv_ac.tolist(),
            "wind_avail_mw": w_ac.tolist(),
            "model_note": "Simplified linear temperature-corrected PV model + piecewise wind power curve.",
        }
    }


@app.post("/api/v1/simulate/bess")
def simulate_bess(req: BessSimRequest) -> dict[str, Any]:
    if len(req.p_ch_mw) != len(req.p_dis_mw):
        raise HTTPException(status_code=422, detail="p_ch_mw and p_dis_mw must have equal length")
    soc = [req.bess.soc_init]
    try:
        for pc, pd in zip(req.p_ch_mw, req.p_dis_mw):
            soc.append(step_bess_soc(req.bess, soc[-1], pc, pd, req.dt_h))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"scientific_result": {"soc_trajectory": soc}}


@app.post("/api/v1/optimize/ems")
def optimize_ems(req: EmsRequest) -> dict[str, Any]:
    try:
        t0 = time.perf_counter()
        res = solve_ems_milp(
            req.generators,
            req.bess,
            np.array(req.demand_mw, dtype=np.float64),
            np.array(req.pv_avail_mw, dtype=np.float64),
            np.array(req.wind_avail_mw, dtype=np.float64),
            dt_h=req.dt_h,
            curtailment_penalty=req.curtailment_penalty,
            enforce_terminal_soc=req.enforce_terminal_soc,
        )
        rt_ms = (time.perf_counter() - t0) * 1000.0
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    sci = {
        "p_gen_mw": res.p_gen_mw.tolist(),
        "p_pv_disp_mw": res.p_pv_disp_mw.tolist(),
        "p_wind_disp_mw": res.p_wind_disp_mw.tolist(),
        "p_ch_mw": res.p_ch_mw.tolist(),
        "p_dis_mw": res.p_dis_mw.tolist(),
        "soc_trajectory": res.soc_trajectory.tolist(),
        "p_ens_mw": res.p_ens_mw.tolist(),
        "curtailment_mw": res.curtailment_mw.tolist(),
        "total_curtailment_mwh": res.total_curtailment_mwh,
        "total_ens_mwh": res.total_ens_mwh,
        "renewable_utilization_pct": res.renewable_utilization_pct,
        "operating_cost": res.operating_cost,
        "quadratic_cost_note": res.quadratic_cost_note,
        "power_balance_error_mw": res.power_balance_error_mw,
        "energy_balance_error_mwh": res.energy_balance_error_mwh,
        "bess_balance_error_mwh": res.bess_balance_error_mwh,
        "simultaneous_ch_dis_detected": res.simultaneous_ch_dis_detected,
        "violations": list(res.violations),
        "convergence_status": res.convergence_status.value,
        "feasibility_status": res.feasibility_status.value,
        "optimality_status": res.optimality_status.value,
    }
    meta = save_experiment(
        experiment_type="ems_24h",
        benchmark_id=req.benchmark_id,
        convergence_status=sci["convergence_status"],
        feasibility_status=sci["feasibility_status"],
        optimality_status=sci["optimality_status"],
        input_params={"benchmark_id": req.benchmark_id, "horizon": len(req.demand_mw), "dt_h": req.dt_h},
        solver_config={"method": "scipy_highs_milp", "enforce_terminal_soc": req.enforce_terminal_soc},
        scientific_result=sci,
        runtime_ms=rt_ms,
    )
    return {"scientific_result": sci, "execution_metadata": meta}


@app.post("/api/v1/decision/compare")
def decision_compare(req: DecisionCompareRequest) -> dict[str, Any]:
    try:
        t0 = time.perf_counter()
        cmp = compare_strategies(
            req.generators,
            req.bess,
            np.array(req.demand_mw, dtype=np.float64),
            np.array(req.pv_avail_mw, dtype=np.float64),
            np.array(req.wind_avail_mw, dtype=np.float64),
            dt_h=req.dt_h,
            seed=req.seed,
            enforce_terminal_soc=req.enforce_terminal_soc,
        )
        rt_ms = (time.perf_counter() - t0) * 1000.0
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    strategies_json = {
        k: {
            "strategy_id": v.strategy_id,
            "total_operating_cost": v.total_operating_cost,
            "renewable_utilization_pct": v.renewable_utilization_pct,
            "renewable_curtailment_mwh": v.renewable_curtailment_mwh,
            "power_balance_error_mw": v.power_balance_error_mw,
            "energy_balance_error_mwh": v.energy_balance_error_mwh,
            "terminal_soc_pct": v.terminal_soc_pct,
            "frequency_nadir_hz": v.frequency_nadir_hz,
            "frequency_settling_time_s": v.frequency_settling_time_s,
            "max_frequency_deviation_hz": v.max_frequency_deviation_hz,
            "voltage_deviation_pu": v.voltage_deviation_pu,
            "transmission_losses_mw": v.transmission_losses_mw,
            "unserved_energy_mwh": v.unserved_energy_mwh,
            "feasibility_status": v.feasibility_status.value,
            "convergence_status": v.convergence_status.value,
            "optimality_status": v.optimality_status.value,
            "uncertainty_cvar95_cost": v.uncertainty_cvar95_cost,
            "uncertainty_worst_ens_mwh": v.uncertainty_worst_ens_mwh,
            "violations": list(v.violations),
        }
        for k, v in cmp.strategies.items()
    }
    trajectories_json = {
        k: {
            "p_gen_mw": t_res.p_gen_mw.tolist(),
            "p_pv_disp_mw": t_res.p_pv_disp_mw.tolist(),
            "p_wind_disp_mw": t_res.p_wind_disp_mw.tolist(),
            "p_ch_mw": t_res.p_ch_mw.tolist(),
            "p_dis_mw": t_res.p_dis_mw.tolist(),
            "soc_trajectory": t_res.soc_trajectory.tolist(),
        }
        for k, t_res in cmp.ems_trajectories.items()
    }
    sci = {
        "strategies": strategies_json,
        "trajectories": trajectories_json,
        "enforce_terminal_soc": cmp.enforce_terminal_soc,
        "uncertainty_method": "Scenario-based forecast-error evaluation (not robust or 2-stage stochastic optimization).",
    }
    all_feasible = all(v.feasibility_status == FeasibilityStatus.FEASIBLE for v in cmp.strategies.values())
    any_feasible = any(v.feasibility_status == FeasibilityStatus.FEASIBLE for v in cmp.strategies.values())
    overall_feas = (
        FeasibilityStatus.FEASIBLE.value
        if all_feasible
        else (FeasibilityStatus.INFEASIBLE.value if not any_feasible else "PARTIAL")
    )
    any_non_conv = any(v.convergence_status == ConvergenceStatus.NON_CONVERGED for v in cmp.strategies.values())
    overall_conv = ConvergenceStatus.NON_CONVERGED.value if any_non_conv else ConvergenceStatus.CONVERGED.value

    meta = save_experiment(
        experiment_type="decision_compare",
        benchmark_id=req.benchmark_id,
        convergence_status=overall_conv,
        feasibility_status=overall_feas,
        optimality_status=OptimalityStatus.NOT_APPLICABLE.value,
        input_params={"benchmark_id": req.benchmark_id, "seed": req.seed, "horizon": len(req.demand_mw), "enforce_terminal_soc": req.enforce_terminal_soc},
        solver_config={"strategies": ["S1", "S2", "S3", "S4"], "seed": req.seed, "enforce_terminal_soc": req.enforce_terminal_soc},
        scientific_result=sci,
        runtime_ms=rt_ms,
    )
    meta["strategy_runtimes_ms"] = cmp.strategy_runtimes_ms
    return {"scientific_result": sci, "execution_metadata": meta}


@app.get("/api/v1/experiments")
def get_experiments(limit: int = Query(default=50, ge=1, le=200)) -> dict[str, Any]:
    return {"experiments": list_experiments(limit=limit)}


@app.get("/api/v1/experiments/{experiment_id}/export")
def export_experiment(experiment_id: str, fmt: Literal["json", "csv"] = "json") -> Any:
    exp = get_experiment(experiment_id)
    if exp is None:
        raise HTTPException(status_code=404, detail="Experiment not found")
    if fmt == "json":
        return exp
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["field", "value"])
    for k in ("experiment_id", "experiment_type", "benchmark_id", "convergence_status", "feasibility_status", "optimality_status", "model_version", "scientific_hash", "timestamp_utc", "runtime_ms"):
        writer.writerow([k, exp[k]])
    for k, v in exp["scientific_result"].items():
        if not isinstance(v, (list, dict)):
            writer.writerow([f"result.{k}", v])
    return PlainTextResponse(content=buf.getvalue(), media_type="text/csv")


@app.get("/api/v1/research/docs")
def list_research_docs() -> dict[str, Any]:
    docs = sorted(p.name for p in _RESEARCH_DIR.glob("*.md"))
    return {"documents": docs}


@app.get("/api/v1/research/docs/{doc_name}")
def read_research_doc(doc_name: str) -> dict[str, str]:
    safe_path = (_RESEARCH_DIR / doc_name).resolve()
    if safe_path.parent != _RESEARCH_DIR.resolve() or not safe_path.is_file():
        raise HTTPException(status_code=404, detail="Research document not found")
    return {"name": doc_name, "content": safe_path.read_text(encoding="utf-8")}
