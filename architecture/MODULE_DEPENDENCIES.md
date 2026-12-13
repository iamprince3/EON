# Module Dependencies — Project EON

**Document ID:** EON-A03  
**Phase:** 01 — Scientific Research & Engineering Architecture  
**Author:** Prince Kumar  

---

## 1. Dependency Graph (Acyclic)

```mermaid
flowchart TD
    schemas["eon_core.schemas (Data Models & Units)"]
    per_unit["eon_core.network.per_unit (M01)"]
    network["eon_core.network.topology (M02)"]
    ybus["eon_core.network.ybus (M03)"]
    ac_pf["eon_core.solvers.ac_power_flow (M04)"]
    dc_pf["eon_core.solvers.dc_power_flow (M05)"]
    lfc["eon_core.dynamics.lfc_agc (M06-M08)"]
    eld["eon_core.optimization.eld (M09)"]
    opf["eon_core.optimization.opf (M10)"]
    ren["eon_core.resources.renewables (M11-M12)"]
    bess["eon_core.resources.bess (M13)"]
    ems["eon_core.optimization.ems (M14)"]
    assure["eon_core.decision.assurance (M15)"]

    schemas --> per_unit --> network --> ybus
    ybus --> ac_pf
    ybus --> dc_pf
    schemas --> lfc
    schemas --> eld
    ybus --> opf
    schemas --> ren
    schemas --> bess
    ren --> ems
    bess --> ems
    dc_pf --> ems
    ac_pf --> assure
    opf --> assure
    ems --> assure
    lfc --> assure
```

---

## 2. Dependency Rules

- **Strict DAG:** No circular imports permitted between `eon_core` submodules.
- **No Upward Imports:** `eon_core` must never import `eon_api`, `fastapi`, `sqlalchemy`, or `sqlite3`.
- **Optional Validation Isolation:** `pandapower` and `pypsa` are imported only inside `eon_validation` (never required by `eon_core` solvers).
