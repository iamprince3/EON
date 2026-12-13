# System Architecture — Project EON

**Document ID:** EON-A01  
**Phase:** 01 — Scientific Research & Engineering Architecture  
**Author:** Prince Kumar  

---

## 1. High-Level Layered Architecture

```mermaid
flowchart TB
    UI["Frontend Workstation (React + TypeScript + Vite + Tailwind + Plotly + React Flow)"]
    API["Backend API Gateway (FastAPI + Pydantic v2 + Uvicorn)"]
    DB["Local Persistence (SQLite: Experiments, Benchmarks, Runs)"]
    CORE["Engineering Core (eon_core: Pure Python + NumPy + SciPy + HiGHS)"]
    VAL["Validation Oracle (eon_validation: pandapower + PyPSA cross-checks)"]

    UI <-->|"HTTP / JSON (localhost:8000)"| API
    API <--> DB
    API --> CORE
    API -.->|"Dev / Benchmark Verification"| VAL
```

---

## 2. Layer Responsibilities

1. **Frontend Workstation (`eon_ui`):**
   - Renders the 7 workspaces (`14_ui_ux_specification.md`).
   - Holds **zero** power-system solver logic; all physics/optimization runs in `eon_core`.
   - Validates user inputs locally for immediate UX feedback before dispatching typed JSON payloads to FastAPI.
2. **Backend API Gateway (`eon_api`):**
   - Enforces strict Pydantic v2 schema validation (rejects negative $H$, disconnected buses, invalid tolerances).
   - Executes `eon_core` solvers asynchronously/in-process (or worker pool for multi-scenario S4) with wall-clock timing.
   - Persists every run's input hash, solver metadata, and results to SQLite.
3. **Engineering Core (`eon_core`):**
   - Self-contained numerical library implementing M01–M15.
   - Zero dependency on FastAPI or SQLite; testable standalone via Pytest.
4. **Validation Oracle (`eon_validation`):**
   - Wraps `pandapower` (BSD-3) and `PyPSA` (MIT) to run side-by-side numerical cross-checks during Pytest suites and on-demand in EON Research Centre.

---

## 3. Target Hardware Footprint (Lenovo LOQ 15IRX9)

- **OS:** Windows 11
- **CPU / RAM:** Intel Core i5 (13th Gen), 16 GB RAM — easily accommodates sparse SciPy LU solves and HiGHS LP/MILP for $\le 100$-bus networks ($< 200\text{ MB}$ Python RSS).
- **GPU:** NVIDIA RTX 3050 (6 GB) — not required for V1.0 CPU-bound sparse linear algebra/ODEs; reserved for optional future large-scale scenario acceleration.
