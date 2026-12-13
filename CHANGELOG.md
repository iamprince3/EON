# Changelog — Project EON (Energy Operation Network)

## [1.0.0] — 2026-12-15

### Added
- **Phase 01 / 01.1 (Research & Architecture):** 36-reference verified bibliography (`research/references.bib`), 10-tool comparative matrix, mathematical specifications (`M01`–`M15`), 44-check validation protocol (`V01`–`V44`), and system/UI architecture blueprints.
- **Phase 02 (Core Power System Engineering):** `eon_core` Pydantic v2 schemas with finite-float guards, canonical SHA-256 scientific serialization, per-unit conversions (`M01`), topology/connectivity validation (`M02`), sparse `Y_bus` (`M03`), polar Newton–Raphson AC power flow with analytical Jacobian and PV→PQ `Q`-limit switching (`M04`), MATPOWER-compatible DC power flow (`M05`), and strict per-unit frequency single/two-area LFC/AGC (`M06`–`M08`) with `pandapower` validation oracle.
- **Phase 03 (Optimization & Decision Intelligence):** Quadratic/linear ELD (`M09`), MATPOWER-compatible DC-OPF (`M10`), simplified solar PV (`M11`) & piecewise wind curve (`M12`), timestep-consistent MILP BESS (`M13`), 24-hour MILP EMS (`M14`), `IndraGrid-12` synthetic benchmark, and S1–S4 Decision Assurance Engine (`M15`).
- **Phase 04 (Workstation & Integration):** FastAPI localhost gateway (15 `/api/v1` endpoints), SQLite experiment persistence, Windows startup scripts (`start_eon.ps1`), and React + TypeScript + Vite + Tailwind + Plotly workstation with 7 lazy-loaded workspaces.
- **Phase 05 (Validation & Release Prep):** 35 passing pytest checks, full headless Chrome Playwright verification across all 7 workspaces, performance/reproducibility benchmarks, and genuine application screenshots (`assets/screenshots/`).
