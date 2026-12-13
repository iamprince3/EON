# 04 — Research Gap & Hypothesis Formulation

**Document ID:** EON-R04  
**Phase:** 01 — Scientific Research & Engineering Architecture  
**Author:** Prince Kumar  

---

## 1. Identified Gaps in Current Academic & Open-Source Workflows

Based on the literature review (`02_literature_review.md`) and technology analysis (`03_existing_technologies.md`), four practical gaps persist in academic power-system research and engineering education:

1. **Disconnected Steady-State, Dispatch, and Frequency Layers:**  
   Open-source tools typically isolate steady-state power flow/OPF (MATPOWER, pandapower), multi-period dispatch (PyPSA), and frequency control dynamics (Simulink, ANDES). Researchers studying high-renewable grids must manually transfer dispatch setpoints into frequency-response models, often losing consistency in system inertia, spinning reserve, and per-unit bases.
2. **Lack of Automated Multi-Metric Decision Assurance:**  
   Standard OPF tools optimize a single scalar objective (e.g., generation cost) and return either a solution or an opaque solver error. They rarely present a structured comparison across rule-based, economic, renewable-constrained, and uncertainty-aware strategies alongside frequency nadir, curtailment, voltage deviation, and convergence diagnostics.
3. **Insufficient Mathematical Transparency in Visual Tools:**  
   Commercial GUI tools (ETAP, PowerWorld) hide solver internals, while CLI libraries (MATPOWER, PyPSA) lack interactive single-line diagrams, live Jacobian/Y-bus inspection, and reproducible experiment histories in a unified interface.
4. **Absence of Built-In Verification Gates in Student/Research Simulators:**  
   Custom academic scripts frequently omit automated checks for power-balance residuals, dimensional consistency, and cross-solver agreement, leading to unverified results.

---

## 2. Core Research Hypothesis

> **Hypothesis (H1):** Integrating mathematically verified steady-state network solvers (AC/DC PF, OPF), dynamic frequency control models (LFC/AGC), and renewable/storage dispatch into a single local-first **Grid Decision Assurance Engine**—which evaluates competing operating strategies (S1–S4) with explicit constraint-violation, uncertainty-bound, and solver-convergence reporting—provides measurable engineering and pedagogical value over isolated single-domain scripts, **without** sacrificing numerical accuracy relative to established benchmarks (MATPOWER, pandapower).

### Sub-Hypotheses to Test in Phases 02–05
- **H1a (Numerical Fidelity):** EON's custom NumPy/SciPy solvers will match pandapower/MATPOWER steady-state bus voltages within $10^{-6}\text{ pu}$ and branch flows within $10^{-5}\text{ pu}$ on IEEE 9-, 14-, and 39-bus benchmarks.
- **H1b (Decision Differentiation):** Evaluating Strategies S1–S4 on renewable-heavy benchmarks (e.g., RTS-GMLC and India-inspired synthetic grid) will reveal quantifiable trade-offs between cost minimization (S2), curtailment reduction (S3), and frequency/feasibility robustness under forecast error (S4).
- **H1c (Computational Feasibility):** The complete local-first stack (FastAPI + SciPy/HiGHS + React) will execute single-case AC/DC PF and LFC in $< 1\text{ s}$ and 24-hour multi-period dispatch in $< 10\text{ s}$ on the target 16 GB RAM, Core i5-13th Gen Windows 11 workstation.

---

## 3. Epistemic Honesty & Non-Claims

- EON does **not** claim novelty for established physical laws, Newton–Raphson power flow, LFC transfer functions, or linear/quadratic optimization algorithms.
- Originality in EON's **Decision Assurance Engine (M15)** and cross-domain workflow is treated strictly as a **research hypothesis** until empirically demonstrated in Phase 05 validation experiments.
- All limitations (e.g., balanced positive-sequence assumption, linear LFC validity only for small frequency deviations, deterministic/scenario-based uncertainty approximations) are explicitly documented in each model specification.
