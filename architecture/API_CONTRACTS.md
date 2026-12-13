# Proposed API Contracts — Project EON

**Document ID:** EON-A04  
**Phase:** 01 — Scientific Research & Engineering Architecture  
**Author:** Prince Kumar  
**Base URL:** `http://127.0.0.1:8000/api/v1`

---

## 1. Core Endpoints

| Method | Endpoint | Purpose | Request Payload | Response Summary |
|---|---|---|---|---|
| `GET` | `/health` | Service & solver availability check | — | `status`, `python_version`, `highs_available`, `pandapower_available` |
| `GET` | `/benchmarks` | List built-in academic benchmarks | — | List of IDs (`case9`, `case14`, `case39`, `lfc_1area`, `lfc_2area`, `rts_24h`, `indragrid_12`) + metadata |
| `GET` | `/benchmarks/{id}` | Load full benchmark JSON case | — | Complete `NetworkCase` / `LfcCase` JSON |
| `POST` | `/simulate/power-flow` | Run M04 AC-PF or M05 DC-PF | `{ case, method: "ac_nr" \| "dc", tol, max_iter, enforce_q_limits }` | `{ status, iterations, max_mismatch_pu, buses, branches, losses_mw, runtime_ms }` |
| `POST` | `/simulate/lfc` | Run M06–M08 Single/Two-Area LFC | `{ areas, tie_line, step_load_pu, duration_s, dt_s, controller }` | `{ status, stable, eigenvalues, time_s, df_hz, ptie_pu, ace, nadir_hz, settling_time_s }` |
| `POST` | `/optimize/dispatch` | Run M09 ELD, M10 OPF, or M14 EMS | `{ case, mode: "eld" \| "dc_opf" \| "ac_opf" \| "ems_24h", profiles }` | `{ status, total_cost, dispatch_mw, soc, curtailment_mwh, lmp, binding_limits }` |
| `POST` | `/decision/compare` | Run M15 Strategy Comparison (S1–S4) | `{ case, profiles, strategies: ["S1","S2","S3","S4"], uncertainty, seed }` | `{ runs: { S1..S4: { metrics_13, feasibility, explanations } }, pareto_front }` |
| `POST` | `/validate/cross-check` | Run `eon_validation` vs. pandapower | `{ case, solver_result }` | `{ passed, max_v_diff_pu, max_ang_diff_deg, cost_diff_pct }` |
| `GET` | `/experiments` | Query SQLite experiment history | `?limit=50` | List of stored run summaries + SHA-256 input hashes |

---

## 2. Standardized Independent Status Architecture (C04) & Error Envelope

All simulation endpoints separate **Numerical Convergence**, **Physical Feasibility**, and **Mathematical Optimality** into three independent fields rather than overloading a single status string:
- `convergence_status`: `"CONVERGED"` | `"NON_CONVERGED"` | `"NOT_APPLICABLE"` | `"NOT_EVALUATED"`
- `feasibility_status`: `"FEASIBLE"` | `"INFEASIBLE"` | `"NOT_EVALUATED"`
- `optimality_status`: `"OPTIMAL"` | `"LOCAL_OPTIMUM"` | `"INFEASIBLE"` | `"NOT_APPLICABLE"` | `"NOT_EVALUATED"`
- Validation errors (e.g., `NaN`, `Inf`, $H \le 0$, static-only case passed to LFC) return HTTP `422 Unprocessable Entity` with field-level engineering diagnostics.

## 3. Reproducibility & Canonical Result Envelope (C07)

Every response and SQLite record separates:
- `scientific_result`: Deterministic inputs, solver config, PRNG seed, numerical outputs, and constraint residuals (hashed via canonical JSON SHA-256).
- `execution_metadata`: Nondeterministic `experiment_id`, `timestamp_utc`, `runtime_ms`, and `hardware_info` (excluded from scientific SHA-256 hash).
