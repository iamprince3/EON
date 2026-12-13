# 12 — Scientific Verification & Validation Protocol (Upgraded)

**Document ID:** EON-R12  
**Phase:** 01.1 — Scientific Correction & Engineering Audit  
**Author:** Prince Kumar  
**Status Notice:** All 44 checks below are **PROPOSED / NOT EXECUTED** validation tests for Phases 02–05. **Executed simulation tests in Phase 01/01.1: 0.**

---

## 1. Validation Philosophy & Priority Classification (Oberkampf & Roy [R29])

Every proposed check is classified into:
- **Mandatory (P0):** Must pass before V1.0 release. Includes mathematical basis, test input requirements, expected behaviour, numerical tolerance, and explicit failure classification.
- **Optional (P1):** Implemented after P0 validation (e.g., AC-OPF cross-check, two-stage stochastic S4).
- **Deferred (P2):** Future research extensions (e.g., 39-bus dynamic transient stability, robust min-max OPF).

---

## 2. Proposed Engineering Validation Matrix (44 Checks)

### 2.1 Network, Per-Unit, Y-Bus & Power Flow (M01–M05)

| ID | Tier | Target | Check Description | Math Basis & Input Req. | Expected Behaviour & Tolerance | Failure Class |
|---|---|---|---|---|---|---|
| **V01** | Mandatory | M01 | SI $\leftrightarrow$ pu round-trip across multi-zone transformer | $Z_{\text{pu}} = Z_{\Omega}/Z_{\text{base}}$; 2-zone test | Exact inverse; max error $< 10^{-12}$ | `UNIT_ERROR` |
| **V02** | Mandatory | M03 | Analytical 3-bus $Y_{\text{bus}}$ vs. hand calculation | KCL nodal stamp; 3-bus case | $\|Y_{\text{EON}} - Y_{\text{exact}}\|_\infty < 10^{-12}\text{ pu}$ | `NUMERICAL_MISMATCH` |
| **V03** | Mandatory | M03 | IEEE 14-bus $Y_{\text{bus}}$ (taps + shunts) vs. `pandapower` | Tap/shunt matrix; `case14` | $\|Y_{\text{EON}} - Y_{\text{pp}}\|_\infty < 10^{-10}\text{ pu}$ | `ORACLE_MISMATCH` |
| **V04** | Mandatory | M03 | Parallel branch accumulation & phase-shift $\phi \neq 0$ | Additive $b_k, P_{\text{shift}}$; 3-bus $\phi=10^\circ$ | Matches `pandapower` $< 10^{-10}\text{ pu}$ | `TOPOLOGY_STAMP_ERR` |
| **V05** | Mandatory | M02 | Lossless line ($r=0$) active power balance | $\text{Re}(S_{ij} + S_{ji}) = 0$; 2-bus | $|P_{ij} + P_{ji}| < 10^{-12}\text{ pu}$ | `PHYSICS_VIOLATION` |
| **V06** | Mandatory | M04 | Independent Jacobian verification vs. finite differences | Central FD $\frac{F(x+h)-F(x-h)}{2h}$; `case9` | $\|J_{\text{ana}} - J_{\text{FD}}\|_\infty < 10^{-6}$ | `JACOBIAN_ERROR` |
| **V07** | Mandatory | M04 | Analytical 3-bus AC-PF NR mismatch | $\|\Delta P, \Delta Q\|_\infty$; 3-bus case | Converges in $\le 6$ iter; mismatch $< 10^{-8}\text{ pu}$ | `NON_CONVERGED` |
| **V08** | Mandatory | M04 | WSCC 9-bus AC-PF vs. `pandapower.runpp` | `case9` JSON | $\max|\Delta |V|| < 10^{-6}\text{ pu}$, $\max|\Delta\theta| < 10^{-5}\text{ deg}$ | `ORACLE_MISMATCH` |
| **V09** | Mandatory | M04 | IEEE 14-bus AC-PF with $Q$-limits (PV $\to$ PQ switching) | `case14` with tight $Q_{\max}$ | Matches `pandapower` $< 10^{-6}\text{ pu}$ & PV/PQ status | `QLIMIT_MISMATCH` |
| **V10** | Mandatory | M04 | IEEE 39-bus AC-PF vs. `pandapower.runpp` | `case39` JSON | $\max|\Delta |V|| < 10^{-6}\text{ pu}$ | `ORACLE_MISMATCH` |
| **V11** | Optional | M04 | Quadratic convergence order near root | $\|\Delta F^{(k+1)}\|/\|\Delta F^{(k)}\|^2$; `case14` | Ratio bounded as $k \to k^*$ | `CONVERGENCE_ORDER` |
| **V12** | Mandatory | M05 | IEEE 14-bus & 39-bus DC-PF (incl. $\phi \neq 0$) vs. `pandapower` | $B_{\text{bus}}\theta + P_{\text{shift}} = C_g P_G - P_L$ | $\max|\Delta \theta| < 10^{-8}\text{ rad}$, $\max|\Delta P_{f}| < 10^{-6}\text{ pu}$ | `ORACLE_MISMATCH` |
| **V13** | Mandatory | M05 | DC-PF zero-loss invariant | $\sum P_G - \sum P_L = 0$ | $|\sum P_G - \sum P_L| < 10^{-10}\text{ pu}$ | `PHYSICS_VIOLATION` |

### 2.2 Frequency Dynamics & LFC/AGC (M06–M08)

| ID | Tier | Target | Check Description | Math Basis & Input Req. | Expected Behaviour & Tolerance | Failure Class |
|---|---|---|---|---|---|---|
| **V14** | Mandatory | M06 | Frequency unit conversion ($\text{pu} \leftrightarrow \text{Hz}$, RoCoF, nadir) | $\Delta f = f_0 \Delta f_{\text{pu}}$; $f_0 \in \{50, 60\}$ | Exact scaling error $< 10^{-12}\text{ Hz}$ | `UNIT_ERROR` |
| **V15** | Mandatory | M06 | Open-loop swing analytical step response | $\Delta f_{\text{pu}}(t) = -\frac{\Delta P_L}{D}(1-e^{-t/T_p})$ | Max error vs. analytical $< 10^{-6}\text{ Hz}$ | `ODE_ACCURACY_ERR` |
| **V16** | Mandatory | M06 | Initial RoCoF at $t=0^+$ | $\dot{f}(0^+) = -\Delta P_L f_0 / (2H_{\text{sys}})$ | Relative error $< 0.1\%$ | `PHYSICS_VIOLATION` |
| **V17** | Mandatory | M07 | Primary-droop steady-state $\Delta f_{\text{ss}}$ | $-f_0 \Delta P_L / (D + 1/R)$ | Error $< 10^{-5}\text{ Hz}$ | `STEADY_STATE_ERR` |
| **V18** | Mandatory | M08 | Single-area PI AGC step restoration | $\text{ACE} = B\Delta f_{\text{pu}}$; Elgerd params | $|\Delta f(t_{\text{end}})| < 10^{-4}\text{ Hz}$ | `AGC_RESTORE_ERR` |
| **V19** | Mandatory | M08 | Two-area LFC step response (equal & **unequal** area bases) | $\Delta\dot{P}_{\text{tie}} = 2\pi f_0 T_{12}(\Delta f_{1,\text{pu}}-\Delta f_{2,\text{pu}})$, $a_{12} = -S_1/S_2$ | $|\Delta f_1|, |\Delta f_2|, |\Delta P_{\text{tie}}| < 10^{-4}$ at $t_{\text{end}}$ | `TWO_AREA_ERROR` |
| **V20** | Mandatory | M08 | Closed-loop state-matrix $A$ eigenvalue stability | $\text{eig}(A)$ for benchmark gains | $\max \text{Re}(\lambda_i) < 0$ | `UNSTABLE_SYSTEM` |

### 2.3 Economic Dispatch, OPF, Renewables, BESS & EMS (M09–M14)

| ID | Tier | Target | Check Description | Math Basis & Input Req. | Expected Behaviour & Tolerance | Failure Class |
|---|---|---|---|---|---|---|
| **V21** | Mandatory | M09 | Quadratic & **linear** ($a_i = 0$) ELD | Wood & Wollenberg 3-gen + $a_i=0$ LP | Cost & $P_G$ match $< 10^{-6}$; KKT gap $< 10^{-6}$ | `OPT_MISMATCH` |
| **V22** | Mandatory | M09 | Equal incremental cost $\lambda$ across interior units | $2a_i P_{G,i} + b_i = \lambda$ | $\max |MC_i - \lambda| < 10^{-5}$ | `KKT_VIOLATION` |
| **V23** | Mandatory | M10 | WSCC 9-bus & IEEE 14-bus DC-OPF (`highspy`) vs. `pandapower` | `case9`, `case14` with thermal limit | Cost diff $< 0.01\%$, flows $< 10^{-5}\text{ pu}$ | `ORACLE_MISMATCH` |
| **V24** | Optional | M10 | WSCC 9-bus AC-OPF (both terminals $|S_{f/t}| \le S^{\max}$) | `case9` AC-OPF | Cost diff $< 0.05\%$, `LOCAL_OPTIMUM`, zero violations $> 10^{-5}\text{ pu}$ | `ORACLE_MISMATCH` |
| **V25** | Mandatory | M11 | Simplified PV model non-negativity & inverter clipping | High $T_{\text{amb}}$, low/high $G(t)$ | $0 \le P_{\text{PV,ac}} \le P_{\text{inv,max}}$ always | `PHYSICS_VIOLATION` |
| **V26** | Mandatory | M12 | Wind power curve boundary continuity & Betz limit | $v \in \{0, v_{\text{in}}, v_{\text{rated}}, v_{\text{out}}, v_{\text{out}}+\epsilon\}$ | Exact $0$ outside $[v_{\text{in}}, v_{\text{out}}]$, $C_p \le 16/27$ | `BOUNDARY_ERROR` |
| **V27** | Mandatory | M13 | BESS timestep consistency ($\Delta t = 0.25\text{ h}$ vs $1.0\text{ h}$) | $(1-\sigma_h)^{\Delta t}$ decay test (no charge/disch) | $\text{SOC}_{4\times 0.25\text{h}} = \text{SOC}_{1\times 1.0\text{h}}$ within $10^{-12}$ | `TIMESTEP_INCONSIST` |
| **V28** | Mandatory | M13 | BESS no simultaneous charge/discharge under excess RE | MILP binary $u_{c,t} + u_{d,t} \le 1$ | $P_{\text{ch},t} \cdot P_{\text{dis},t} = 0\ \forall t$, SOC in bounds | `SIMULTANEOUS_CH_DIS` |
| **V29** | Mandatory | M14 | 24-h RTS-GMLC slice EMS vs. PyPSA/HiGHS | 24-h PV/wind/BESS/thermal case | Objective diff $< 0.01\%$, ramp limits satisfied | `ORACLE_MISMATCH` |
| **V30** | Mandatory | M14 | Instantaneous $\epsilon_P$ (MW) & accumulated $\epsilon_E$ (MWh) balance | C06 residual $r_t$ check | $\epsilon_P < 10^{-6}\text{ MW}$, $\epsilon_E < 10^{-6}\text{ MWh}$ | `BALANCE_ERROR` |

### 2.4 Decision Assurance, Reproducibility, Robustness & Performance (M15 & System)

| ID | Tier | Target | Check Description | Math Basis & Input Req. | Expected Behaviour & Tolerance | Failure Class |
|---|---|---|---|---|---|---|
| **V31** | Mandatory | M15 | Strategy status separation (S1 `FEASIBLE` without `OPTIMAL`) | S1–S4 on `IndraGrid-12` | S1 eligible for `FEASIBLE` with `optimality=NOT_APPLICABLE` | `STATUS_LOGIC_ERR` |
| **V32** | Optional | M15 | Fair S1–S4 comparison under common data & horizon | Identical inputs, $T=24$, $\Delta t=1\text{ h}$ | All 13 metrics populated without cross-contamination | `COMPARISON_BIAS` |
| **V33** | Mandatory | All | Deterministic scientific result serialization (C07) | Repeated run with same seed, excl. runtime metadata | Canonical scientific JSON SHA-256 identical across runs | `NONDETERMINISM` |
| **V34** | Mandatory | All | Cross-module data consistency (PF $\leftrightarrow$ OPF $\leftrightarrow$ LFC) | Common $S_{\text{base}}$, $f_0$, bus IDs | Zero unit/ID mismatch across coupled stages | `SCHEMA_MISMATCH` |
| **V35** | Mandatory | M02/M03 | Disconnected bus / island without slack | Topology BFS/DFS | Raises `NetworkTopologyError` (no NaN) | `SILENT_NAN` |
| **V36** | Mandatory | M04 | Non-convergence vs. feasibility separation on stressed grid | High-loading case where NR fails | Returns `NON_CONVERGED` (does **not** falsely label proven `INFEASIBLE`); note: overloaded grids that still have an AC root may converge | `MISCLASSIFIED_STATUS` |
| **V37** | Mandatory | M09/M10 | Infeasible demand ($P_D > \sum P_G^{\max}$) | HiGHS / SciPy OPF | Returns `optimality=INFEASIBLE`, `feasibility=INFEASIBLE` | `MISSED_INFEASIBLE` |
| **V38** | Mandatory | All | Invalid & non-finite numerical inputs (`NaN`, `Inf`, $H \le 0$) | Pydantic schema boundary | Rejected with HTTP `422` / `ValidationError` | `BAD_INPUT_ACCEPTED` |
| **V39** | Mandatory | Perf | Benchmark runtime & peak RSS memory measurement (C18) | `case39` PF & 24-h EMS on target hardware | Recorded wall-clock & `tracemalloc`/RSS (no fabricated targets) | `PERF_REGRESSION` |
| **V40–V44** | Deferred | P2 | V40: 73-bus full RTS-GMLC 7-day EMS; V41: Two-stage stochastic S4 vs. deterministic S2; V42: Robust min-max S4; V43: 39-bus dynamic transient stability; V44: Playwright UI E2E regression | Phase 03–05 | Deferred to P1/P2 milestones | `DEFERRED` |
