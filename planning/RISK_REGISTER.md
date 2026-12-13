# Risk Register — Project EON

**Document ID:** EON-P03  
**Phase:** 01 — Scientific Research & Engineering Architecture  
**Author:** Prince Kumar  

---

| ID | Risk Description | Category | Likelihood | Impact | Mitigation Strategy |
|---|---|---|---|---|---|
| **RK-01** | Non-convex AC-OPF fails to converge (`NON_CONVERGED`) or reaches only a local optimum (`LOCAL_OPTIMUM`) | Numerical | High | Medium | Warm-start from DC-OPF/AC-PF; separate `convergence_status` from `feasibility_status` and `optimality_status` (C04); cross-check with pandapower MIPS |
| **RK-02** | Static power-flow benchmarks (`case9`, `case14`, `case39`) misused for LFC without dynamic parameters | Scientific | Medium | High | Enforce schema guard rejecting LFC runs on static-only cases unless verified $H, D, R, T_g, T_t$ are supplied |
| **RK-03** | Host Python 3.14.7 lacks prebuilt Windows wheels for `highspy` or `pandapower` | Technical | High | Medium | Standardize on a dedicated Python 3.12 `.venv` in `pyproject.toml` (see `ENVIRONMENT_COMPATIBILITY_REPORT.md`) |
| **RK-04** | Per-unit base mismatch between transformer zones or MW vs. pu inputs | Numerical | Medium | High | Centralize all conversions in M01 (`per_unit.py`) with strict V01 round-trip unit tests |
| **RK-05** | S4 scenario-based uncertainty optimization exceeds 10 s runtime on 16 GB laptop | Performance | Medium | Medium | Limit default scenario count ($N_s \le 20$) with progress reporting and HiGHS warm-starting |
| **RK-06** | Scope creep into unbalanced 3-phase EMT or live SCADA integration | Scope | Low | High | Enforce Phase 01 scope boundaries; keep EON strictly offline and positive-sequence balanced in V1.0 |
