"""Traceable loader for EON academic network and LFC benchmark datasets."""

from __future__ import annotations

import json
from pathlib import Path

from eon_core.schemas import LfcCase, NetworkCase

_BENCHMARK_DIR = Path(__file__).resolve().parent.parent / "data" / "benchmarks"


def load_network_benchmark(filename: str) -> NetworkCase:
    """Load and validate a JSON NetworkCase benchmark from data/benchmarks/."""
    path = _BENCHMARK_DIR / filename
    data = json.loads(path.read_text(encoding="utf-8"))
    return NetworkCase.model_validate(data)


def load_lfc_benchmark(filename: str) -> LfcCase:
    """Load and validate a JSON LfcCase benchmark from data/benchmarks/."""
    path = _BENCHMARK_DIR / filename
    data = json.loads(path.read_text(encoding="utf-8"))
    return LfcCase.model_validate(data)
