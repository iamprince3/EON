"""M13 — Battery Energy Storage System (BESS) Timestep-Consistent Dynamics."""

from __future__ import annotations

import numpy as np

from eon_core.schemas import BessUnit


def step_bess_soc(
    unit: BessUnit,
    soc_t: float,
    p_ch_mw: float,
    p_dis_mw: float,
    dt_h: float,
) -> float:
    """Advance BESS SOC by dt_h using timestep-consistent standing loss (1 - sigma_h)^dt_h."""
    if dt_h <= 0.0:
        raise ValueError(f"dt_h must be positive, got {dt_h}")
    if p_ch_mw < 0.0 or p_dis_mw < 0.0:
        raise ValueError("BESS charge and discharge power must be non-negative")
    if p_ch_mw > 1e-9 and p_dis_mw > 1e-9:
        raise ValueError("Simultaneous BESS charging and discharging is physically invalid")
    if p_ch_mw > unit.p_ch_max_mw + 1e-6 or p_dis_mw > unit.p_dis_max_mw + 1e-6:
        raise ValueError("BESS power exceeds rated p_ch_max_mw / p_dis_max_mw")

    decay = (1.0 - unit.sigma_h) ** dt_h
    delta_soc = (dt_h / unit.e_cap_mwh) * (unit.eta_ch * p_ch_mw - p_dis_mw / unit.eta_dis)
    return decay * soc_t + delta_soc


def compute_bess_energy_balance_error(
    unit: BessUnit,
    soc_trajectory: np.ndarray,
    p_ch_mw: np.ndarray,
    p_dis_mw: np.ndarray,
    dt_h: float,
) -> float:
    """Return max step-wise SOC recurrence residual (MWh) across the horizon."""
    soc = np.asarray(soc_trajectory, dtype=np.float64)
    pch = np.asarray(p_ch_mw, dtype=np.float64)
    pdis = np.asarray(p_dis_mw, dtype=np.float64)
    decay = (1.0 - unit.sigma_h) ** dt_h
    expected_next = decay * soc[:-1] + (dt_h / unit.e_cap_mwh) * (unit.eta_ch * pch - pdis / unit.eta_dis)
    return float(np.max(np.abs(soc[1:] - expected_next)) * unit.e_cap_mwh)
