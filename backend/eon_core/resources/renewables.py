"""M11 (Simplified Solar PV) & M12 (Wind Turbine Power Curve) Renewable Models."""

from __future__ import annotations

import numpy as np

from eon_core.schemas import SolarPlant, WindFarm


def compute_pv_profile(
    plant: SolarPlant,
    irradiance_w_m2: np.ndarray,
    t_amb_c: np.ndarray,
) -> np.ndarray:
    """Simplified linear temperature-corrected PV model (distinct from full NREL PVWatts v5).

    Clamps DC output at >= 0 and clips AC output at p_inv_max_mw.
    """
    g = np.asarray(irradiance_w_m2, dtype=np.float64)
    t_amb = np.asarray(t_amb_c, dtype=np.float64)
    if g.shape != t_amb.shape:
        raise ValueError("irradiance_w_m2 and t_amb_c must have identical shapes")
    if not (np.all(np.isfinite(g)) and np.all(np.isfinite(t_amb))):
        raise ValueError("irradiance_w_m2 and t_amb_c must be finite")
    if np.any(g < 0.0):
        raise ValueError("irradiance_w_m2 cannot be negative")

    t_cell = t_amb + ((plant.noct_c - 20.0) / 800.0) * g
    p_dc = np.maximum(
        0.0,
        plant.p_rated_dc_mw * (g / 1000.0) * (1.0 + plant.gamma_per_c * (t_cell - 25.0)),
    )
    p_ac = np.minimum(plant.p_inv_max_mw, plant.eta_inv * plant.eta_sys * p_dc)
    p_ac = np.where(g == 0.0, 0.0, p_ac)
    return p_ac


def compute_wind_profile(farm: WindFarm, wind_speed_ms: np.ndarray) -> np.ndarray:
    """M12 piecewise cubic wind turbine power curve with explicit cut-in/rated/cut-out bounds."""
    v = np.asarray(wind_speed_ms, dtype=np.float64)
    if not np.all(np.isfinite(v)):
        raise ValueError("wind_speed_ms must be finite")
    if np.any(v < 0.0):
        raise ValueError("wind_speed_ms cannot be negative")

    p_out = np.zeros_like(v, dtype=np.float64)
    region2 = (v >= farm.v_in_ms) & (v < farm.v_rated_ms)
    region3 = (v >= farm.v_rated_ms) & (v <= farm.v_out_ms)

    denom = (farm.v_rated_ms**3) - (farm.v_in_ms**3)
    p_out[region2] = farm.p_rated_mw * ((v[region2] ** 3 - farm.v_in_ms**3) / denom)
    p_out[region3] = farm.p_rated_mw
    return p_out


def compute_curtailment(available_mw: np.ndarray, dispatched_mw: np.ndarray, dt_h: float = 1.0) -> tuple[np.ndarray, float]:
    """Return instantaneous curtailment (MW) and total curtailed energy (MWh)."""
    avail = np.asarray(available_mw, dtype=np.float64)
    disp = np.asarray(dispatched_mw, dtype=np.float64)
    curt_mw = np.maximum(0.0, avail - disp)
    curt_mwh = float(np.sum(curt_mw) * dt_h)
    return curt_mw, curt_mwh
