# 11 — Benchmark & Case Study Specification

**Document ID:** EON-R11  
**Phase:** 01 — Scientific Research & Engineering Architecture  
**Author:** Prince Kumar  

---

## 1. Public Academic Benchmark Systems (Workstream E)

| Benchmark | Source & Reference | Data Requirements | Supported EON Experiments | License / Terms | Key Limitations | Validation Method |
|---|---|---|---|---|---|---|
| **Analytical 3-Bus System** | Textbook standard (Glover et al. [R03]) | 3 buses, 3 branches, 2 gens, 1 load, $S_{\text{base}}=100\text{ MVA}$ | M01–M05 hand-verifiable PF, $Y_{\text{bus}}$, M09 3-gen ELD | Public domain / textbook formulation | Trivial topology; no congestion complexity | Exact analytical / hand-calculation comparison ($<10^{-10}\text{ pu}$) |
| **WSCC / MATPOWER 9-Bus (`case9`)** | Anderson & Fouad (1977/2003) [R07]; MATPOWER [R16] | 9 buses, 3 gens, 3 transformers, 6 lines, 3 loads + cost curves | M04 AC-PF, M05 DC-PF, M09 ELD, M10 DC/AC-OPF | BSD-3-Clause (MATPOWER) | Static `case9` lacks $H, D, R, T_g, T_t$ dynamic parameters (must be sourced from [R07] separately) | Cross-check vs. `pandapower.networks.case9()` & MATPOWER |
| **IEEE 14-Bus (`case14`)** | IEEE Test Case Archive; MATPOWER [R16] | 14 buses, 5 gens (3 synchronous condensers), 20 branches, tap transformers | M04 AC-PF (with $Q$-limits), M05 DC-PF, M10 OPF | Public academic benchmark / BSD-3 | No dynamic governor/inertia data in static PF file; single-snapshot load | Cross-check bus $V, \theta$ and branch flows vs. pandapower ($<10^{-6}\text{ pu}$) |
| **IEEE 39-Bus New England (`case39`)** | Athay, Podmore, & Virmani (1979) [R21]; MATPOWER [R16] | 39 buses, 10 gens, 34 lines, 12 transformers | Large-network NR scaling, congestion DC-OPF, S1–S4 stress tests | Public academic benchmark / BSD-3 | Static `case39` requires dynamic parameters from [R21] for frequency studies | Cross-check vs. pandapower `case39` & solver runtime check ($<0.5\text{ s}$) |
| **Single-Area LFC Benchmark** | Elgerd (1982) [R06], Kundur (1994) [R01] | $H, D, R, T_g, T_t, K_P, K_I$, $\Delta P_L$ step | M06–M08 primary droop, PI/PID AGC, RoCoF, nadir, settling time | Textbook benchmark | Linearized small-signal model only; no network topology | Analytical step-response steady-state check & eigenvalue check |
| **Two-Area LFC Benchmark** | Elgerd (1982) [R06], Ibraheem et al. (2005) [R08] | 2 areas ($H_i, D_i, R_i, T_{gi}, T_{ti}, B_i$), tie-line $T_{12}$, $a_{12}$ | M08 tie-line oscillation, ACE, area-isolated disturbance absorption | Textbook benchmark | Academic 2-area lumped model; excludes AC voltage coupling | Steady-state $\Delta f_1, \Delta f_2, \Delta P_{\text{tie}} \to 0$ ($<10^{-4}$) |
| **RTS-GMLC Dataset** | Barrows et al. (2020) [R22], NREL GitHub | 73 buses, 120 branches, 158 gens, hourly/5-min solar, wind, hydro, load, storage | M11–M14 24-hour EMS, S1–S4 strategy comparison, uncertainty scenarios | NREL Open Data Use Agreement (free with attribution) | Large multi-area dataset; V1.0 will use curated 24-h / 7-day slices to stay lightweight | Energy balance, curtailment, and PyPSA/HiGHS cross-check |

> **Critical Engineering Rule:** Static power-flow datasets (`case9`, `case14`, `case39` from MATPOWER) do **not** contain generator inertia ($H$), governor droop ($R$), or turbine time constants ($T_g, T_t$). EON will explicitly prohibit running LFC/dynamic frequency simulations on static-only cases unless verified dynamic parameters are supplied or an explicit academic LFC parameter set is bound.

---

## 2. Proposed Fictional Regional Case Study (Workstream H)

### 2.1 "IndraGrid-12" — Synthetic Indian-Inspired Regional Test Grid
To support realistic renewable-integration and Indian-grid educational studies without touching any private utility data or real infrastructure topology, EON defines **IndraGrid-12**, a **100% synthetic** 12-bus regional transmission benchmark inspired by general characteristics of Indian regional grids (e.g., CERC IEGC 2023 [R30]):

- **Nominal Frequency:** $50.0\text{ Hz}$ (IEGC target operational band: $49.90\text{–}50.05\text{ Hz}$).
- **Voltage Levels:** $400\text{ kV}$ backbone transmission and $220\text{ kV}$ sub-transmission ($S_{\text{base}} = 100\text{ MVA}$).
- **Generation Mix (Synthetic):**
  - Coal/Thermal baseload & ramping units (Buses 1, 2, 5) with realistic ramp limits and quadratic INR/MWh cost curves.
  - High-irradiance Solar PV park in western-zone buses (Buses 7, 8; daytime duck-curve ramp).
  - Wind corridor (Bus 10; evening peak wind profile).
  - Grid-scale BESS (Bus 8, $100\text{ MW} / 400\text{ MWh}$, $\eta_c = \eta_d = 0.94$) for solar-peak shifting and evening ramp support.
- **Explicit Synthetic Disclaimer:** All bus names, line impedances, load profiles, and cost parameters in IndraGrid-12 are **synthetically constructed** for academic research and bear no operational correspondence to any real Indian state/regional load dispatch centre (SLDC/RLDC) or utility asset.
