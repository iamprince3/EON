# 03 — Existing Technology Analysis

**Document ID:** EON-R03  
**Phase:** 01 — Scientific Research & Engineering Architecture  
**Author:** Prince Kumar  

---

## 1. Objective

This document evaluates 10 established commercial and open-source power-system simulation platforms to benchmark EON's intended capabilities, identify realistic engineering opportunities, and ensure EON does not reinvent existing solvers where mature, permissive open-source tools already exist for independent cross-validation.

---

## 2. Comparative Matrix of Existing Power System Tools

| Tool | Primary Domain | License / Cost | Math / Solver Approach | Supported Simulations | Visualization & UI | Reproducibility | Key Limitations for EON's Use Case | Relevance to EON |
|---|---|---|---|---|---|---|---|---|
| **MATLAB / Simulink** (Simscape Electrical) | Multi-domain control, EMT/phasor dynamics | Proprietary (Commercial / Campus) | ODE/DAE solvers (`ode45`, `ode23t`), block diagrams | LFC/AGC, EMT, phasor stability, control | Simulink blocks, Scope plots | Good via `.m` / `.slx` scripts, but binary `.slx` diffs poorly | Expensive license; closed-source; not lightweight or web-native | Benchmark inspiration for M06–M08 LFC block diagrams |
| **ETAP** | Industrial/utility power engineering | Proprietary (Commercial) | Sparse NR/FDLF, short-circuit, transient | Load flow, arc flash, protection, harmonic, transient | Rich SLD CAD desktop UI | Project database; limited scriptable open research API | Closed-source; Windows-only heavy desktop; commercial licensing | UI/UX reference for industrial single-line diagram clarity |
| **DIgSILENT PowerFactory** | Transmission/distribution planning & stability | Proprietary (Commercial) | NR AC/DC, RMS/EMT, modal analysis, OPF | Load flow, RMS/EMT, small-signal, protection | Multi-view SLD + plots | DPL/Python API available, but tied to commercial license | Prohibitive cost for independent academic/student researchers | Gold-standard reference for integrated steady-state + RMS workflow |
| **PowerWorld Simulator** | Transmission operations, OPF, markets | Proprietary (Commercial / Edu demo) | NR, DC-OPF, LMP, contingency analysis | AC/DC PF, SCOPF, PV/QV curves, transient | Interactive animated SLD (contouring) | `.pwb`/`.aux` files; limited free bus count in edu version | Commercial license required for >42 buses; closed-source solvers | Reference for interactive SLD visualization and LMP/dispatch clarity |
| **PSCAD** | Electromagnetic transients (EMT) | Proprietary (Commercial) | Dommel trapezoidal EMTP | Sub-cycle switching, HVDC, IBR EMT | Schematic canvas + oscilloscope plots | Fortran/C++ user components; closed core | Overkill for steady-state/LFC; steep learning curve; commercial | Out of EON V1.0 scope (EMT); clarifies boundary of EON |
| **MATPOWER** | Academic AC/DC PF & OPF | Open-source (BSD-3-Clause) | Sparse NR, MIPS interior-point, DC-OPF | AC/DC PF, AC/DC OPF, continuation PF | None (CLI / MATLAB / Octave structs) | Excellent (`.m` case scripts, deterministic) | No GUI, no LFC/AGC dynamics, no built-in BESS/EMS time-series UI | **Primary external validation reference** for M04, M05, M10 |
| **pandapower** | Python steady-state network & OPF | Open-source (BSD-3-Clause) | Numba-accelerated NR (PYPOWER), PowerModels.jl bridge | AC/DC PF, DC-OPF, short-circuit, state est. | Static Matplotlib/Plotly helpers | Excellent (Python scripts, JSON serialization) | No built-in LFC/AGC time-domain control; no unified decision UI | **Direct Python validation oracle** in EON's backend |
| **PyPSA** | Multi-period energy system & LOPF | Open-source (MIT) | Linearized OPF (LP/MILP via HiGHS/Gurobi) | Multi-period LOPF, storage, sector coupling | Basic static plots / external | Excellent (NetCDF/CSV, deterministic) | No full nonlinear AC power flow focus; no dynamic LFC/AGC | **Direct optimization & EMS reference** for M13, M14, HiGHS |
| **ANDES** | Symbolic-numeric dynamic simulation | Open-source (GPLv3) | SymPy-generated sparse DAE + implicit trapezoidal | Transient stability, governor/exciter, eigenvalue | CLI / Matplotlib plots | Excellent (XLSX/PSS/E `.raw`/`.dyr`) | **GPLv3 license** (copyleft); steep DAE setup for simple LFC studies | Reference for DAE formulation; GPLv3 kept separate from EON core |
| **OpenDSS** | Unbalanced distribution & DER QSTS | Open-source (Modified BSD) | Nodal admittance fixed-point / NR | 3-phase unbalanced PF, QSTS, harmonics | Minimal built-in; COM/Python (`py-dss`) | Good via `.dss` scripts | Distribution-centric (3-phase); not transmission OPF or LFC/AGC | Reference for DER/PV QSTS concepts; outside V1.0 balanced scope |

---

## 3. Synthesis of Findings

### 3.1 What Existing Tools Already Do Well
- **Numerical Solvers:** MATPOWER and pandapower provide battle-tested Newton–Raphson AC power flow and DC-OPF implementations.
- **Multi-Period Energy Optimization:** PyPSA + HiGHS efficiently solves large-scale linear optimal power flow with storage coupling.
- **Electromechanical Dynamics:** ANDES and Simulink handle detailed DAE/ODE integration.

### 3.2 Realistic Engineering Opportunities for EON
EON does **not** claim to invent Newton–Raphson power flow, LFC state-space equations, or interior-point OPF. Rather, EON's realistic research and engineering opportunity lies in **integration, transparency, and decision assurance**:

1. **Unified Cross-Domain Workstation:** Connecting steady-state network feasibility (AC/DC PF, OPF), multi-period renewable/BESS dispatch (EMS), and dynamic frequency response (LFC/AGC) in a single lightweight, local-first web workstation.
2. **Built-In Dual-Solver Verification:** Running EON's transparent, inspectable NumPy/SciPy mathematical core alongside independent cross-checks (pandapower / MATPOWER benchmarks) and flagging any residual discrepancies automatically.
3. **Structured Strategy Comparison (S1–S4) & Decision Assurance:** Rather than outputting a single optimization result, EON evaluates four explicit operating strategies across 13 physical, economic, and numerical metrics—exposing constraint violations, uncertainty sensitivity, and solver failures.
4. **Permissive Local-First Stack:** Built strictly on permissive licenses (MIT / BSD-3 / Apache-2.0) to avoid GPLv3 copyleft entanglement and commercial licensing barriers, running smoothly on a 16 GB RAM Windows 11 laptop.
