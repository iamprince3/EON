# 01 — Problem Statement: Project EON (Energy Operation Network)

**Document ID:** EON-R01  
**Phase:** 01 — Scientific Research & Engineering Architecture  
**Author:** Prince Kumar  
**Classification:** Academic Engineering Research Simulator  
**Target Version:** V1.0  

---

## 1. Background and Engineering Context

Modern electrical power systems are undergoing a structural transition from centralized, dispatchable synchronous generation toward hybrid networks with high penetrations of inverter-based renewable energy resources (solar photovoltaics and wind), grid-scale battery energy storage systems (BESS), and active demand-side management. This transition couples traditionally separated engineering domains:

1. **Steady-State Network Physics:** Nonlinear AC power flow, voltage magnitude/angle bounds, reactive power limits, and thermal branch constraints.
2. **Electromechanical & Frequency Dynamics:** Reduced aggregate system inertia, primary governor droop response, secondary Automatic Generation Control (AGC), and tie-line power oscillations.
3. **Economic & Operational Optimization:** Economic Load Dispatch (ELD), DC/AC Optimal Power Flow (OPF), and multi-period energy management under renewable generation uncertainty.
4. **Engineering Decision Assurance:** Evaluating trade-offs among competing dispatch strategies (cost, renewable utilization, frequency nadir, voltage deviation, constraint satisfaction, and numerical solver reliability).

In both academic research and engineering education, these domains are frequently studied in isolation. A student or researcher typically uses one tool for steady-state power flow (e.g., MATPOWER or pandapower), a separate block-diagram environment for Load Frequency Control (e.g., MATLAB/Simulink), and a third framework for multi-period dispatch or capacity optimization (e.g., PyPSA). Bridging these layers manually introduces unit-conversion errors, inconsistent network assumptions, non-reproducible workflows, and a lack of unified constraint-verification and uncertainty reporting.

---

## 2. Core Problem Statement

**How can an integrated, local-first, mathematically validated academic research workstation unify steady-state network analysis (AC/DC power flow, OPF), dynamic frequency control (single-area and two-area LFC/AGC), renewable and storage modelling (PV, wind, BESS), and comparative decision assurance into a single reproducible engineering platform—without relying on proprietary commercial licenses, cloud APIs, or unverified black-box heuristics?**

Specifically, Project EON addresses five interconnected engineering problems:

1. **Domain Fragmentation:** Existing open-source tools excel in specific slices (steady-state OPF, distribution feeders, or EMT/RMS dynamics) but rarely provide an integrated, cross-verified workflow connecting dispatch decisions to steady-state network feasibility and post-disturbance frequency response.
2. **Verification & Reproducibility Deficit:** Academic dashboards and custom scripts often omit systematic numerical verification (e.g., power-balance residuals, KKT/feasibility checks, dimensional consistency, and cross-solver benchmarking against MATPOWER/pandapower).
3. **Opaque Decision Trade-Offs:** When comparing operating strategies (rule-based vs. economic dispatch vs. renewable-constrained vs. uncertainty-aware), engineers need quantitative, multi-metric assurance—explicitly surfacing solver convergence status, infeasibilities, curtailment, and frequency/voltage margins rather than presenting a single "optimal" number.
4. **Hardware & Licensing Accessibility:** Commercial suites (DIgSILENT PowerFactory, ETAP, PSCAD, PowerWorld) carry prohibitive licensing costs for independent researchers and students, while heavyweight simulations can strain standard engineering laptops (e.g., 16 GB RAM, Intel Core i5, Windows 11).
5. **Educational & Research Transparency:** Conventional dashboards prioritize visual polish over mathematical transparency. EON must expose governing equations, per-unit bases, Jacobian conditioning, solver tolerances, and explicit model limitations alongside interactive single-line diagrams and scientific plots.

---

## 3. Project Scope and Boundaries

### 3.1 In-Scope (V1.0 Target)

- **Network Modelling:** Per-unit normalization, bus/branch/transformer/generator/load models, sparse $Y_{\text{bus}}$ admittance matrix formation.
- **Steady-State Solvers:** Full Newton–Raphson AC power flow (polar coordinates) and linearized DC power flow.
- **Frequency & Control Dynamics:** Single-area and two-area Load Frequency Control (LFC) with governor, non-reheat/reheat turbine, swing equation, load damping, tie-line power exchange, and PI/PID Automatic Generation Control (AGC) on academic benchmark models.
- **Optimization & Scheduling:** Quadratic-cost Economic Load Dispatch (ELD), DC-OPF, and multi-period Energy Management System (EMS) integrating PV, wind, and BESS state-of-charge (SOC) constraints.
- **Decision Assurance Engine:** Structured comparison of four operating strategies (S1–S4) across 13 quantitative engineering metrics, including explicit uncertainty bounds and solver failure reporting.
- **Benchmarking & Validation:** Analytical 3-bus, WSCC/MATPOWER 9-bus, IEEE 14-bus, IEEE 39-bus, standard LFC benchmarks, and RTS-GMLC time-series datasets, cross-checked against pandapower/MATPOWER.

### 3.2 Out-of-Scope & Strict Safety Boundaries

- **No Live Grid Connection:** EON is strictly an offline academic research and educational simulator. It must never connect to SCADA, EMS, PMU streams, or physical electrical infrastructure.
- **No Unbalanced Three-Phase / EMT Simulation in V1.0:** V1.0 focuses on balanced positive-sequence steady-state models and linear/quasi-linear frequency-domain/time-domain LFC dynamics. Electromagnetic transients (EMT) and unbalanced distribution three-phase power flow are outside V1.0 scope.
- **No Private Utility Data:** All case studies (including the India-inspired synthetic regional grid) use publicly documented academic benchmarks or explicitly synthetic parameters.
- **No Proprietary Cloud Dependencies:** All computation, optimization, and storage run locally on standard consumer hardware (Windows 11, 16 GB RAM).

---

## 4. Success Criteria for Phase 01

Phase 01 establishes the complete scientific, mathematical, architectural, and UI/UX blueprint prior to writing any application code. Success requires:

1. Verifiable, traceable scientific literature review (25–40 authoritative references).
2. Objective comparative analysis of 10 existing power-system tools.
3. Complete, self-consistent mathematical specifications for models M01–M15.
4. Defined benchmark datasets and at least 30 quantitative validation checks.
5. Local-first software architecture, API contracts, and UI/UX specifications.
6. Explicit disclosure of model limitations, unresolved research questions, and a file-by-file Phase 02 implementation plan.
