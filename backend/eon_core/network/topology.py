"""M02 — Electrical Network Topology & Connectivity Validation."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from eon_core.exceptions import NetworkTopologyError
from eon_core.schemas import Branch, Bus, BusType, NetworkCase


@dataclass(frozen=True)
class TopologySummary:
    """Indexed network topology after filtering in-service elements and validating connectivity."""

    n_bus: int
    bus_id_to_idx: dict[int, int]
    idx_to_bus_id: tuple[int, ...]
    slack_indices: tuple[int, ...]
    pv_indices: tuple[int, ...]
    pq_indices: tuple[int, ...]
    active_branches: tuple[Branch, ...]


def build_topology(case: NetworkCase) -> TopologySummary:
    """Validate bus/branch references, detect islands, and build contiguous 0..N-1 indexing."""
    n_bus = len(case.buses)
    if n_bus == 0:
        raise NetworkTopologyError("NetworkCase contains zero buses")

    bus_id_to_idx: dict[int, int] = {bus.bus_id: idx for idx, bus in enumerate(case.buses)}
    idx_to_bus_id: tuple[int, ...] = tuple(bus.bus_id for bus in case.buses)

    active_branches = tuple(br for br in case.branches if br.in_service)
    for br in active_branches:
        if br.from_bus not in bus_id_to_idx or br.to_bus not in bus_id_to_idx:
            raise NetworkTopologyError(
                f"Branch {br.branch_id} references unknown bus ({br.from_bus} -> {br.to_bus})"
            )

    for gen in case.generators:
        if gen.in_service and gen.bus_id not in bus_id_to_idx:
            raise NetworkTopologyError(f"Generator {gen.gen_id} references unknown bus {gen.bus_id}")

    for load in case.loads:
        if load.in_service and load.bus_id not in bus_id_to_idx:
            raise NetworkTopologyError(f"Load {load.load_id} references unknown bus {load.bus_id}")

    # Graph connectivity check using scipy.sparse.csgraph
    if n_bus > 1:
        rows: list[int] = []
        cols: list[int] = []
        for br in active_branches:
            u = bus_id_to_idx[br.from_bus]
            v = bus_id_to_idx[br.to_bus]
            rows.extend((u, v))
            cols.extend((v, u))
        adj = coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(n_bus, n_bus)).tocsr()
        n_comp, labels = connected_components(adj, directed=False, return_labels=True)
        if n_comp > 1:
            slack_comps = {
                int(labels[i])
                for i, bus in enumerate(case.buses)
                if bus.bus_type == BusType.SLACK
            }
            for comp_id in range(n_comp):
                if comp_id not in slack_comps:
                    isolated_buses = [idx_to_bus_id[i] for i in range(n_bus) if labels[i] == comp_id]
                    raise NetworkTopologyError(
                        f"Disconnected island without slack bus detected: buses {isolated_buses}"
                    )

    slack_indices = tuple(i for i, b in enumerate(case.buses) if b.bus_type == BusType.SLACK)
    pv_indices = tuple(i for i, b in enumerate(case.buses) if b.bus_type == BusType.PV)
    pq_indices = tuple(i for i, b in enumerate(case.buses) if b.bus_type == BusType.PQ)

    if not slack_indices:
        raise NetworkTopologyError("NetworkCase must have at least one SLACK bus")

    return TopologySummary(
        n_bus=n_bus,
        bus_id_to_idx=bus_id_to_idx,
        idx_to_bus_id=idx_to_bus_id,
        slack_indices=slack_indices,
        pv_indices=pv_indices,
        pq_indices=pq_indices,
        active_branches=active_branches,
    )
