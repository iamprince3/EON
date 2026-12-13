# Proposed Repository Directory Tree — Project EON

**Document ID:** EON-A05  
**Phase:** 01 — Scientific Research & Engineering Architecture  
**Author:** Prince Kumar  
**Note:** This tree is a **proposed blueprint** for Phases 02–04. None of the source code directories (`src/`, `frontend/`, `tests/`) exist in Phase 01.

```text
EON/
├── README.md
├── PHASE_01_RESEARCH_REPORT.md
├── research/                      # Phase 01/01.1 scientific & mathematical docs (01..16 + references.bib)
├── architecture/                  # Phase 01/01.1 system architecture & API contracts
├── planning/                      # Phase 01/01.1 roadmap, compatibility, MVP scope, quality gates, Phase 02 plan
├── PHASE_01_RESEARCH_REPORT.md    # Phase 01 initial audit report
├── PHASE_01_FINAL_AUDIT.md        # Phase 01.1 final engineering audit & readiness gate
├── backend/                       # [Phase 02–03] Python engineering core & FastAPI
│   ├── pyproject.toml
│   ├── eon_core/
│   │   ├── __init__.py
│   │   ├── exceptions.py          # Typed topology, convergence, and unit errors
│   │   ├── schemas.py             # Pydantic models, SI/pu units, independent status enums (C04)
│   │   ├── serialization.py       # Canonical scientific JSON hashing (C07)
│   │   ├── network/
│   │   │   ├── per_unit.py        # M01
│   │   │   ├── topology.py        # M02
│   │   │   └── ybus.py            # M03
│   │   ├── solvers/
│   │   │   ├── ac_power_flow.py   # M04
│   │   │   └── dc_power_flow.py   # M05
│   │   ├── dynamics/
│   │   │   └── lfc_agc.py         # M06, M07, M08
│   │   ├── resources/
│   │   │   ├── renewables.py      # M11, M12
│   │   │   └── bess.py            # M13
│   │   ├── optimization/
│   │   │   ├── eld.py             # M09
│   │   │   ├── opf.py             # M10
│   │   │   └── ems.py             # M14
│   │   └── decision/
│   │       └── assurance.py       # M15 (S1-S4 & 13 metrics)
│   ├── eon_validation/            # Cross-solver checks (pandapower, PyPSA)
│   ├── eon_api/                   # FastAPI routes & SQLite persistence
│   ├── data/benchmarks/           # JSON/CSV academic benchmark cases
│   └── tests/                     # Pytest suite (V01-V44)
└── frontend/                      # [Phase 04] React + TypeScript + Vite + Tailwind
    ├── package.json
    ├── src/
    │   ├── workspaces/            # 7 workspaces (Command, Grid, Freq, Dispatch, Ren, Decision, Research)
    │   ├── components/            # SLD viewer, Plotly charts, Data tables, Failure banners
    │   └── api/                   # Typed fetch client matching API_CONTRACTS.md
    └── tests/                     # Vitest + Playwright tests
```
