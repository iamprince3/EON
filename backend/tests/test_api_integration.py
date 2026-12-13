"""API Integration Tests for FastAPI Gateway and SQLite Persistence."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from eon_api.app import app

client = TestClient(app)


def test_api_health_and_benchmarks() -> None:
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    assert r.json()["status"] == "OK"

    rb = client.get("/api/v1/benchmarks")
    assert rb.status_code == 200
    assert len(rb.json()["network"]) == 4


def test_api_power_flow_ac_and_dc() -> None:
    r_ac = client.post("/api/v1/simulate/power-flow", json={"benchmark_id": "case14", "method": "ac_nr"})
    assert r_ac.status_code == 200
    body = r_ac.json()
    assert body["scientific_result"]["convergence_status"] == "CONVERGED"
    assert len(body["scientific_result"]["v_mag_pu"]) == 14
    assert "scientific_hash" in body["execution_metadata"]

    r_dc = client.post("/api/v1/simulate/power-flow", json={"benchmark_id": "case14", "method": "dc"})
    assert r_dc.status_code == 200
    assert r_dc.json()["scientific_result"]["v_mag_pu"] is None
    assert r_dc.json()["scientific_result"]["q_gen_bus_mvar"] is None


def test_api_lfc_eld_dc_opf_and_decision_compare() -> None:
    r_lfc = client.post("/api/v1/simulate/lfc", json={"benchmark_id": "lfc_2area", "step_load_pu": [0.01, 0.0]})
    assert r_lfc.status_code == 200
    assert r_lfc.json()["scientific_result"]["stable"] is True

    r_opf = client.post("/api/v1/optimize/dc-opf", json={"benchmark_id": "case9"})
    assert r_opf.status_code == 200
    assert r_opf.json()["scientific_result"]["optimality_status"] == "OPTIMAL"
    assert r_opf.json()["scientific_result"]["ac_opf_status"] == "DEFERRED_P1"

    data = json.loads(
        (Path(__file__).resolve().parent.parent / "data" / "benchmarks" / "indragrid_12_ems.json").read_text(encoding="utf-8")
    )
    r_ren = client.post(
        "/api/v1/simulate/renewables",
        json={
            "solar_plant": data["solar_plant"],
            "wind_farm": data["wind_farm"],
            "irradiance_w_m2": data["irradiance_w_m2"],
            "t_amb_c": data["t_amb_c"],
            "wind_speed_ms": data["wind_speed_ms"],
        },
    )
    assert r_ren.status_code == 200
    ren_res = r_ren.json()["scientific_result"]

    r_cmp = client.post(
        "/api/v1/decision/compare",
        json={
            "benchmark_id": "indragrid_12_ems",
            "generators": data["generators"],
            "bess": data["bess"],
            "demand_mw": data["demand_mw"],
            "pv_avail_mw": ren_res["pv_avail_mw"],
            "wind_avail_mw": ren_res["wind_avail_mw"],
            "seed": 42,
        },
    )
    assert r_cmp.status_code == 200
    cmp_body = r_cmp.json()
    assert cmp_body["scientific_result"]["strategies"]["S1"]["feasibility_status"] == "FEASIBLE"
    assert "runtime_ms" not in cmp_body["scientific_result"]["strategies"]["S1"]
    assert "strategy_runtimes_ms" in cmp_body["execution_metadata"]

    # BUG-03 regression: repeated identical decision/compare calls must produce identical scientific_hash
    r_cmp2 = client.post(
        "/api/v1/decision/compare",
        json={
            "benchmark_id": "indragrid_12_ems",
            "generators": data["generators"],
            "bess": data["bess"],
            "demand_mw": data["demand_mw"],
            "pv_avail_mw": ren_res["pv_avail_mw"],
            "wind_avail_mw": ren_res["wind_avail_mw"],
            "seed": 42,
        },
    )
    assert r_cmp2.status_code == 200
    assert r_cmp2.json()["execution_metadata"]["scientific_hash"] == cmp_body["execution_metadata"]["scientific_hash"]
    exp_id = cmp_body["execution_metadata"]["experiment_id"]

    r_exp = client.get(f"/api/v1/experiments/{exp_id}/export?fmt=csv")
    assert r_exp.status_code == 200
    assert "scientific_hash" in r_exp.text


def test_api_invalid_input_rejected_422() -> None:
    r = client.post("/api/v1/simulate/lfc", json={"benchmark_id": "lfc_2area", "step_load_pu": [0.01]})
    assert r.status_code == 422
    r2 = client.post("/api/v1/simulate/power-flow", json={"benchmark_id": "case14", "tol": -1.0})
    assert r2.status_code == 422
