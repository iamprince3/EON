"""M01 — Per-Unit System: base quantities, SI <-> pu conversions, and base scaling."""

from __future__ import annotations

import math

from eon_core.exceptions import UnitConversionError


def compute_base_quantities(base_mva: float, base_kv: float) -> dict[str, float]:
    """Compute three-phase per-unit base quantities (I_base in kA, Z_base in Ohm, Y_base in S)."""
    if base_mva <= 0.0 or base_kv <= 0.0:
        raise UnitConversionError(f"Base quantities must be positive: base_mva={base_mva}, base_kv={base_kv}")
    i_base_ka = base_mva / (math.sqrt(3.0) * base_kv)
    z_base_ohm = (base_kv**2) / base_mva
    y_base_s = 1.0 / z_base_ohm
    return {
        "base_mva": base_mva,
        "base_kv": base_kv,
        "i_base_ka": i_base_ka,
        "z_base_ohm": z_base_ohm,
        "y_base_s": y_base_s,
    }


def ohm_to_pu(z_ohm: complex | float, base_mva: float, base_kv: float) -> complex | float:
    """Convert impedance in Ohms to per-unit on (base_mva, base_kv)."""
    z_base = compute_base_quantities(base_mva, base_kv)["z_base_ohm"]
    return z_ohm / z_base


def pu_to_ohm(z_pu: complex | float, base_mva: float, base_kv: float) -> complex | float:
    """Convert per-unit impedance to Ohms on (base_mva, base_kv)."""
    z_base = compute_base_quantities(base_mva, base_kv)["z_base_ohm"]
    return z_pu * z_base


def change_pu_base(
    z_pu_old: complex | float,
    s_base_old: float,
    v_base_old: float,
    s_base_new: float,
    v_base_new: float,
) -> complex | float:
    """Convert per-unit impedance from old (S_base, V_base) to new (S_base, V_base)."""
    if min(s_base_old, v_base_old, s_base_new, v_base_new) <= 0.0:
        raise UnitConversionError("All base MVA and kV values must be strictly positive")
    return z_pu_old * (s_base_new / s_base_old) * ((v_base_old / v_base_new) ** 2)


def mw_to_pu(p_mw: float, base_mva: float) -> float:
    if base_mva <= 0.0:
        raise UnitConversionError(f"base_mva must be positive, got {base_mva}")
    return p_mw / base_mva


def pu_to_mw(p_pu: float, base_mva: float) -> float:
    if base_mva <= 0.0:
        raise UnitConversionError(f"base_mva must be positive, got {base_mva}")
    return p_pu * base_mva
