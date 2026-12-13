"""M06–M08 — Single-Area & Two-Area LFC/AGC State-Space Solver (Strict Per-Unit Frequency)."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy.integrate import solve_ivp
from scipy.linalg import eigvals

from eon_core.schemas import ConvergenceStatus, LfcArea, LfcCase


@dataclass(frozen=True)
class LfcResult:
    time_s: np.ndarray
    df_pu: np.ndarray          # shape (n_areas, len(time_s))
    df_hz: np.ndarray          # shape (n_areas, len(time_s))
    ptie_pu: np.ndarray | None # Area 1 base pu (None for single-area)
    ptie_mw: np.ndarray | None
    ace_pu: np.ndarray         # shape (n_areas, len(time_s))
    nadir_hz: tuple[float, ...]
    max_dev_hz: tuple[float, ...]
    rocof_initial_hz_s: tuple[float, ...]
    settling_time_s: tuple[float | None, ...]
    eigenvalues_real: tuple[float, ...]
    stable: bool
    convergence_status: ConvergenceStatus


def build_lfc_state_matrix(case: LfcCase) -> np.ndarray:
    """Construct linearized closed-loop state matrix A for 1-area or 2-area non-reheat LFC."""
    f0 = case.f_nominal_hz
    if len(case.areas) == 1:
        a1 = case.areas[0]
        b1 = a1.effective_bias_pu
        m1 = 2.0 * a1.h_s
        # States: [df1_pu, dPm1, xg1, int_ACE1]
        return np.array(
            [
                [-a1.d_pu / m1, 1.0 / m1, 0.0, 0.0],
                [0.0, -1.0 / a1.t_t_s, 1.0 / a1.t_t_s, 0.0],
                [-(1.0 / a1.r_pu + a1.kp * b1) / a1.t_g_s, 0.0, -1.0 / a1.t_g_s, -a1.ki / a1.t_g_s],
                [b1, 0.0, 0.0, 0.0],
            ],
            dtype=np.float64,
        )

    a1, a2 = case.areas
    b1 = a1.effective_bias_pu
    b2 = a2.effective_bias_pu
    m1 = 2.0 * a1.h_s
    m2 = 2.0 * a2.h_s
    a12 = -a1.s_base_mva / a2.s_base_mva
    k_tie = 2.0 * math.pi * f0 * float(case.t12_pu_rad)

    # States: [df1, dPm1, xg1, df2, dPm2, xg2, dPtie12, int_ACE1, int_ACE2]
    mat = np.zeros((9, 9), dtype=np.float64)
    # Area 1
    mat[0, 0] = -a1.d_pu / m1
    mat[0, 1] = 1.0 / m1
    mat[0, 6] = -1.0 / m1
    mat[1, 1] = -1.0 / a1.t_t_s
    mat[1, 2] = 1.0 / a1.t_t_s
    mat[2, 0] = -(1.0 / a1.r_pu + a1.kp * b1) / a1.t_g_s
    mat[2, 2] = -1.0 / a1.t_g_s
    mat[2, 6] = -(a1.kp) / a1.t_g_s
    mat[2, 7] = -a1.ki / a1.t_g_s
    # Area 2
    mat[3, 3] = -a2.d_pu / m2
    mat[3, 4] = 1.0 / m2
    mat[3, 6] = -a12 / m2
    mat[4, 4] = -1.0 / a2.t_t_s
    mat[4, 5] = 1.0 / a2.t_t_s
    mat[5, 3] = -(1.0 / a2.r_pu + a2.kp * b2) / a2.t_g_s
    mat[5, 5] = -1.0 / a2.t_g_s
    mat[5, 6] = -(a2.kp * a12) / a2.t_g_s
    mat[5, 8] = -a2.ki / a2.t_g_s
    # Tie-line & ACE integrators
    mat[6, 0] = k_tie
    mat[6, 3] = -k_tie
    mat[7, 0] = b1
    mat[7, 6] = 1.0
    mat[8, 3] = b2
    mat[8, 6] = a12
    return mat


def _settling_time(time_s: np.ndarray, df_hz: np.ndarray, band_hz: float = 0.02) -> float | None:
    outside = np.where(np.abs(df_hz) > band_hz)[0]
    if len(outside) == 0:
        return 0.0
    last_idx = int(outside[-1])
    if last_idx >= len(time_s) - 1:
        return None
    return float(time_s[last_idx + 1])


def simulate_lfc(
    case: LfcCase,
    step_load_pu: tuple[float, ...],
    duration_s: float = 40.0,
    dt_s: float = 0.05,
) -> LfcResult:
    """Simulate single-area or two-area LFC/AGC step load response."""
    n_areas = len(case.areas)
    if len(step_load_pu) != n_areas:
        raise ValueError(f"Expected {n_areas} step_load_pu values, got {len(step_load_pu)}")

    f0 = case.f_nominal_hz
    a_mat = build_lfc_state_matrix(case)
    eigs = eigvals(a_mat)
    eigs_real = tuple(float(np.real(ev)) for ev in eigs)
    stable = all(r < 0.0 for r in eigs_real)

    b_dist = np.zeros(a_mat.shape[0], dtype=np.float64)
    if n_areas == 1:
        b_dist[0] = -step_load_pu[0] / (2.0 * case.areas[0].h_s)
    else:
        b_dist[0] = -step_load_pu[0] / (2.0 * case.areas[0].h_s)
        b_dist[3] = -step_load_pu[1] / (2.0 * case.areas[1].h_s)

    t_eval = np.arange(0.0, duration_s + 0.5 * dt_s, dt_s)
    x0 = np.zeros(a_mat.shape[0], dtype=np.float64)

    sol = solve_ivp(
        lambda _t, x: a_mat @ x + b_dist,
        (0.0, duration_s),
        x0,
        method="Radau",
        t_eval=t_eval,
        rtol=1e-8,
        atol=1e-10,
    )
    if not sol.success:
        return LfcResult(
            time_s=t_eval,
            df_pu=np.zeros((n_areas, len(t_eval))),
            df_hz=np.zeros((n_areas, len(t_eval))),
            ptie_pu=None,
            ptie_mw=None,
            ace_pu=np.zeros((n_areas, len(t_eval))),
            nadir_hz=tuple(f0 for _ in range(n_areas)),
            max_dev_hz=tuple(0.0 for _ in range(n_areas)),
            rocof_initial_hz_s=tuple(0.0 for _ in range(n_areas)),
            settling_time_s=tuple(None for _ in range(n_areas)),
            eigenvalues_real=eigs_real,
            stable=stable,
            convergence_status=ConvergenceStatus.NON_CONVERGED,
        )

    if n_areas == 1:
        df_pu = sol.y[0:1, :]
        ptie_pu = None
        ptie_mw = None
        ace_pu = case.areas[0].effective_bias_pu * df_pu
    else:
        df_pu = np.vstack((sol.y[0, :], sol.y[3, :]))
        ptie_pu = sol.y[6, :]
        ptie_mw = ptie_pu * case.areas[0].s_base_mva
        a12 = -case.areas[0].s_base_mva / case.areas[1].s_base_mva
        ace_1 = ptie_pu + case.areas[0].effective_bias_pu * df_pu[0, :]
        ace_2 = a12 * ptie_pu + case.areas[1].effective_bias_pu * df_pu[1, :]
        ace_pu = np.vstack((ace_1, ace_2))

    df_hz = f0 * df_pu
    nadir_hz = tuple(float(f0 + np.min(df_hz[i, :])) for i in range(n_areas))
    max_dev_hz = tuple(float(np.max(np.abs(df_hz[i, :]))) for i in range(n_areas))
    rocof_0 = tuple(float(-step_load_pu[i] * f0 / (2.0 * case.areas[i].h_s)) for i in range(n_areas))
    settling = tuple(_settling_time(sol.t, df_hz[i, :]) for i in range(n_areas))

    return LfcResult(
        time_s=sol.t,
        df_pu=df_pu,
        df_hz=df_hz,
        ptie_pu=ptie_pu,
        ptie_mw=ptie_mw,
        ace_pu=ace_pu,
        nadir_hz=nadir_hz,
        max_dev_hz=max_dev_hz,
        rocof_initial_hz_s=rocof_0,
        settling_time_s=settling,
        eigenvalues_real=eigs_real,
        stable=stable,
        convergence_status=ConvergenceStatus.CONVERGED,
    )
