"""SQLite experiment persistence separating deterministic scientific_result from execution_metadata."""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from eon_core import __version__ as EON_VERSION
from eon_core.serialization import canonical_json, scientific_hash

_DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "eon_experiments.sqlite3"


def init_db(db_path: Path = _DEFAULT_DB_PATH) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS experiments (
                experiment_id TEXT PRIMARY KEY,
                experiment_type TEXT NOT NULL,
                benchmark_id TEXT NOT NULL,
                convergence_status TEXT NOT NULL,
                feasibility_status TEXT NOT NULL,
                optimality_status TEXT NOT NULL,
                model_version TEXT NOT NULL,
                scientific_hash TEXT NOT NULL,
                timestamp_utc TEXT NOT NULL,
                runtime_ms REAL NOT NULL,
                input_json TEXT NOT NULL,
                solver_config_json TEXT NOT NULL,
                scientific_result_json TEXT NOT NULL
            )
            """
        )
        conn.commit()


def save_experiment(
    experiment_type: str,
    benchmark_id: str,
    convergence_status: str,
    feasibility_status: str,
    optimality_status: str,
    input_params: dict[str, Any],
    solver_config: dict[str, Any],
    scientific_result: dict[str, Any],
    runtime_ms: float,
    db_path: Path = _DEFAULT_DB_PATH,
) -> dict[str, Any]:
    """Persist an experiment and return its execution_metadata envelope."""
    init_db(db_path)
    exp_id = str(uuid.uuid4())
    ts_utc = datetime.now(timezone.utc).isoformat()
    sci_hash = scientific_hash(
        {
            "experiment_type": experiment_type,
            "benchmark_id": benchmark_id,
            "input_params": input_params,
            "solver_config": solver_config,
            "scientific_result": scientific_result,
            "model_version": EON_VERSION,
        }
    )

    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO experiments (
                experiment_id, experiment_type, benchmark_id,
                convergence_status, feasibility_status, optimality_status,
                model_version, scientific_hash, timestamp_utc, runtime_ms,
                input_json, solver_config_json, scientific_result_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                exp_id,
                experiment_type,
                benchmark_id,
                convergence_status,
                feasibility_status,
                optimality_status,
                EON_VERSION,
                sci_hash,
                ts_utc,
                float(runtime_ms),
                canonical_json(input_params),
                canonical_json(solver_config),
                canonical_json(scientific_result),
            ),
        )
        conn.commit()

    return {
        "experiment_id": exp_id,
        "timestamp_utc": ts_utc,
        "runtime_ms": round(float(runtime_ms), 3),
        "model_version": EON_VERSION,
        "scientific_hash": sci_hash,
    }


def list_experiments(limit: int = 50, db_path: Path = _DEFAULT_DB_PATH) -> list[dict[str, Any]]:
    init_db(db_path)
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """
            SELECT experiment_id, experiment_type, benchmark_id,
                   convergence_status, feasibility_status, optimality_status,
                   model_version, scientific_hash, timestamp_utc, runtime_ms
            FROM experiments
            ORDER BY timestamp_utc DESC
            LIMIT ?
            """,
            (min(max(limit, 1), 200),),
        ).fetchall()
    return [dict(r) for r in rows]


def get_experiment(experiment_id: str, db_path: Path = _DEFAULT_DB_PATH) -> dict[str, Any] | None:
    init_db(db_path)
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            "SELECT * FROM experiments WHERE experiment_id = ?",
            (experiment_id,),
        ).fetchone()
    if row is None:
        return None
    return {
        "experiment_id": row["experiment_id"],
        "experiment_type": row["experiment_type"],
        "benchmark_id": row["benchmark_id"],
        "convergence_status": row["convergence_status"],
        "feasibility_status": row["feasibility_status"],
        "optimality_status": row["optimality_status"],
        "model_version": row["model_version"],
        "scientific_hash": row["scientific_hash"],
        "timestamp_utc": row["timestamp_utc"],
        "runtime_ms": row["runtime_ms"],
        "input_params": json.loads(row["input_json"]),
        "solver_config": json.loads(row["solver_config_json"]),
        "scientific_result": json.loads(row["scientific_result_json"]),
    }
