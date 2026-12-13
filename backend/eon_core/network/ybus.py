"""M03 — Sparse Bus Admittance Matrix (Y_bus) Formation."""

from __future__ import annotations

import cmath
import math
from dataclasses import dataclass

import numpy as np
from scipy.sparse import coo_matrix, csc_matrix

from eon_core.network.topology import TopologySummary, build_topology
from eon_core.schemas import NetworkCase


@dataclass(frozen=True)
class YBusResult:
    """Sparse nodal admittance matrix Y_bus = G + jB and per-branch admittance vectors."""

    y_bus: csc_matrix
    g_bus: csc_matrix
    b_bus: csc_matrix
    y_ff: np.ndarray
    y_ft: np.ndarray
    y_tf: np.ndarray
    y_tt: np.ndarray


def build_ybus(case: NetworkCase, topo: TopologySummary | None = None) -> YBusResult:
    """Construct sparse MATPOWER-compatible Y_bus (parallel branches, taps, phase shifts, shunts)."""
    if topo is None:
        topo = build_topology(case)

    n = topo.n_bus
    m = len(topo.active_branches)

    rows: list[int] = []
    cols: list[int] = []
    vals: list[complex] = []

    y_ff = np.zeros(m, dtype=np.complex128)
    y_ft = np.zeros(m, dtype=np.complex128)
    y_tf = np.zeros(m, dtype=np.complex128)
    y_tt = np.zeros(m, dtype=np.complex128)

    for k, br in enumerate(topo.active_branches):
        i = topo.bus_id_to_idx[br.from_bus]
        j = topo.bus_id_to_idx[br.to_bus]

        ys = 1.0 / complex(br.r_pu, br.x_pu)
        bc_half = complex(0.0, 0.5 * br.b_pu)
        tap = br.tap_ratio * cmath.exp(1j * math.radians(br.shift_deg))

        y_tt_k = ys + bc_half
        y_ff_k = y_tt_k / (br.tap_ratio**2)
        y_ft_k = -ys / tap.conjugate()
        y_tf_k = -ys / tap

        y_ff[k] = y_ff_k
        y_ft[k] = y_ft_k
        y_tf[k] = y_tf_k
        y_tt[k] = y_tt_k

        rows.extend((i, i, j, j))
        cols.extend((i, j, i, j))
        vals.extend((y_ff_k, y_ft_k, y_tf_k, y_tt_k))

    # Bus shunts: g_shunt_mw + j * b_shunt_mvar in pu on base_mva
    for idx, bus in enumerate(case.buses):
        if bus.g_shunt_mw != 0.0 or bus.b_shunt_mvar != 0.0:
            y_sh = complex(bus.g_shunt_mw, bus.b_shunt_mvar) / case.base_mva
            rows.append(idx)
            cols.append(idx)
            vals.append(y_sh)

    y_bus = coo_matrix((vals, (rows, cols)), shape=(n, n), dtype=np.complex128).tocsc()
    y_bus.sum_duplicates()

    return YBusResult(
        y_bus=y_bus,
        g_bus=y_bus.real.tocsc(),
        b_bus=y_bus.imag.tocsc(),
        y_ff=y_ff,
        y_ft=y_ft,
        y_tf=y_tf,
        y_tt=y_tt,
    )
