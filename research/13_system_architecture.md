# 13 — System Architecture Research Summary

**Document ID:** EON-R13  
**Phase:** 01 — Scientific Research & Engineering Architecture  
**Author:** Prince Kumar  

---

## 1. Architectural Principles

1. **Local-First Execution:** Zero cloud runtime dependencies, zero paid APIs, and full offline functionality on Windows 11 (16 GB RAM, Intel Core i5-13th Gen).
2. **Strict Separation of Concerns:**
   - **Scientific Core (`eon_core`):** Pure Python + NumPy + SciPy + HiGHS; completely decoupled from HTTP/UI frameworks so every solver can be tested via Pytest directly.
   - **Validation Oracle (`eon_validation`):** Optional/dev-time cross-checkers using `pandapower` (BSD-3) and `PyPSA` (MIT) to verify custom solvers.
   - **API Gateway (`eon_api`):** FastAPI + Pydantic v2 providing typed JSON contracts and SQLite experiment persistence.
   - **Engineering Workstation UI (`eon_ui`):** React + TypeScript + Vite + Tailwind CSS + Plotly + React Flow.
3. **Permissive Licensing Compliance:** All core runtime dependencies use MIT, BSD-3, or Apache-2.0 licenses. Copyleft (GPLv3, e.g., ANDES) is excluded from core runtime packaging.
4. **Reproducibility by Design:** Every simulation run stores an immutable experiment record in SQLite containing input JSON hash, solver version, random seed (for S4 scenarios), convergence trace, and output metrics.

*(Detailed diagrams, module dependency graphs, API contracts, and directory tree are documented in `architecture/SYSTEM_ARCHITECTURE.md`, `architecture/DATA_FLOW.md`, `architecture/MODULE_DEPENDENCIES.md`, `architecture/API_CONTRACTS.md`, and `architecture/PROPOSED_DIRECTORY_TREE.md`.)*
