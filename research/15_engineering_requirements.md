# 15 — Engineering Requirements & Application Domains

**Document ID:** EON-R15  
**Phase:** 01 — Scientific Research & Engineering Architecture  
**Author:** Prince Kumar  

---

## 1. Functional Requirements (FR)

- **FR-01 (Network & Per-Unit):** System shall parse bus, branch, transformer, generator, and load definitions in SI or per-unit and normalize to common $S_{\text{base}}$.
- **FR-02 (Y-Bus & Power Flow):** System shall construct sparse $Y_{\text{bus}}$ and solve AC-PF (Newton–Raphson) and DC-PF with configurable tolerance and iteration limits.
- **FR-03 (Frequency Dynamics):** System shall simulate single-area and two-area LFC/AGC with primary droop, non-reheat/reheat turbines, tie-line power, and PI/PID controllers.
- **FR-04 (Optimization & EMS):** System shall solve quadratic ELD, DC-OPF, and multi-period EMS (PV, wind, BESS SOC) using SciPy/HiGHS.
- **FR-05 (Decision Assurance):** System shall execute Strategies S1–S4, compute all 13 evaluation metrics, and report hard feasibility and solver convergence explicitly.
- **FR-06 (Cross-Validation & Export):** System shall support cross-checking against `pandapower` and exporting experiment inputs/outputs in JSON/CSV.

---

## 2. Non-Functional Requirements (NFR)

- **NFR-01 (Numerical Accuracy):** Steady-state PF/OPF within $10^{-6}\text{ pu}$ / $0.01\%$ of `pandapower`/MATPOWER benchmarks.
- **NFR-02 (Hardware Efficiency):** Run smoothly on Windows 11, Intel Core i5-13th Gen, 16 GB RAM, RTX 3050 (CPU-only execution supported; GPU not required for V1.0). Single PF/LFC $< 1\text{ s}$; 24-h EMS $< 10\text{ s}$.
- **NFR-03 (Local-First & Offline):** Zero paid runtime APIs, zero mandatory internet access during simulation.
- **NFR-04 (Reproducibility):** Deterministic execution given fixed inputs and PRNG seed; SQLite experiment log.
- **NFR-05 (Safety & Ethics):** Strictly offline academic simulator; no SCADA/grid connectivity; no private utility data.

---

## 3. Target Application Domains (Workstream H)

1. **Power-System Engineering Education:** Interactive visualization of per-unit math, $Y_{\text{bus}}$, NR convergence, and two-area AGC for undergraduate/postgraduate courses.
2. **Offline Utility Planning Research:** Screening transmission congestion and BESS placement on synthetic/public test feeders.
3. **Renewable Energy Integration Studies:** Quantifying solar/wind curtailment and inertia-nadir trade-offs.
4. **Industrial Energy Management Research:** Evaluating BESS peak-shaving vs. economic arbitrage strategies.
5. **Academic Frequency-Control Experiments:** Studying droop, GRC, and PI/PID AGC tuning on benchmark areas.
6. **Generation Scheduling Research:** Benchmarking rule-based vs. deterministic vs. uncertainty-aware dispatch.
7. **Engineering Strategy Comparison:** Transparent multi-metric trade-off analysis via M15 Decision Lab.
