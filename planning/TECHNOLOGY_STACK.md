# Technology Stack Assessment — Project EON

**Document ID:** EON-P02  
**Phase:** 01 — Scientific Research & Engineering Architecture  
**Author:** Prince Kumar  

---

## 1. Stack Evaluation & License Compatibility

| Layer | Proposed Technology | License | Local Windows 11 Feasibility | Compatibility & Engineering Notes |
|---|---|---|---|---|
| **Engineering Core** | Python (3.12 LTS preferred) | PSF | Native | Host has Python 3.14.7; pin **Python 3.12** in a dedicated `.venv` for Phase 02 to ensure prebuilt Windows wheels for `pandapower`, `highspy`, and `numba` |
| **Numerical Computation** | NumPy, SciPy | BSD-3 | Native wheels | Sparse LU (`spsolve`) and `solve_ivp` provide fast CPU execution |
| **Independent Validation** | `pandapower`, MATPOWER (published cases) | BSD-3 | Native (`pip install pandapower`) | Used strictly as validation oracle; MATPOWER `.m` cases imported as static JSON/CSV |
| **Optimization** | PyPSA, HiGHS (`highspy`) | MIT | Native wheels | `highspy` solves **LP, MILP, and continuous convex QP**; does **not** solve general NLP or general MIQP. SciPy's `linprog(..., method="highs")` and `milp` expose LP/MILP only (not QP). |
| **Backend API** | FastAPI, Pydantic v2, Uvicorn | MIT | Native | Typed JSON contracts, automatic OpenAPI docs |
| **Frontend** | React, TypeScript, Vite | MIT | Native (Node.js LTS) | Fast local HMR and lightweight production bundle |
| **Styling** | Tailwind CSS | MIT | Native | Ideal for consistent warm-white / graphite / emerald design tokens |
| **Visualization** | Plotly (`react-plotly.js`), SVG, React Flow | MIT | Native | Plotly for scientific charts; React Flow + SVG for interactive SLD |
| **Animation** | Framer Motion | MIT | Native | Restricted to calculated playback & functional panel transitions |
| **Database** | SQLite (`sqlite3`) | Public Domain | Built into Python | Zero-config local experiment persistence |
| **Testing** | Pytest, Vitest, Playwright | MIT / Apache-2.0 | Native | Full-stack automated verification |
| **Version Control** | Git & GitHub | GPLv2 (tool) | Native | Repo `iamprince3/EON` (created in Phase 02+) |

---

## 2. Key Compatibility Risks Identified

1. **Python 3.14 Host vs. Python 3.12 Target:** The host workstation has Python 3.14.7 installed globally, where several scientific/power-system wheels (`pandapower`, `numba`, `highspy`) may lack prebuilt Windows binaries. **Mitigation:** Create a dedicated Python 3.12 virtual environment (`.venv`) in Phase 02.
2. **HiGHS Solver Boundaries (C02):** `highspy` natively supports LP, MILP, and continuous convex QP ($\frac{1}{2}x^T Q x + c^T x$ with $Q \succeq 0$), whereas SciPy's `linprog`/`milp` interfaces expose HiGHS LP/MILP only. HiGHS does **not** support general nonlinear programming (AC-OPF) or general MIQP. **Mitigation:** Use `highspy` for DC-OPF (LP/convex QP) and MILP EMS, and `scipy.optimize.minimize` (SLSQP/trust-constr) + `pandapower` (`runopp`) for AC-OPF.
3. **Distribution Licensing (C20):** All core runtime dependencies (NumPy, SciPy, FastAPI, `highspy`, PyPSA, `pandapower`, React, Tailwind, Plotly, React Flow) use permissive MIT or BSD-3 licenses; GPLv3 packages (e.g., ANDES) are excluded from core runtime packaging. Benchmark dataset terms (e.g., NREL RTS-GMLC data use disclaimer) will be preserved in `NOTICES.md`.
