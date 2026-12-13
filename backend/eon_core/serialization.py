"""Canonical deterministic serialization for scientific reproducibility (C07)."""

from __future__ import annotations

import hashlib
import json
from typing import Any


def canonical_json(data: Any) -> str:
    """Serialize deterministic scientific results to canonical sorted-key JSON."""
    return json.dumps(data, sort_keys=True, allow_nan=False, separators=(",", ":"))


def scientific_hash(scientific_result: dict[str, Any]) -> str:
    """Return SHA-256 hex digest of deterministic scientific_result (excluding execution_metadata)."""
    payload = canonical_json(scientific_result).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()
