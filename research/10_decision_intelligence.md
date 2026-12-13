# 10 — Decision Intelligence & Assurance Engine (Model M15)

**Document ID:** EON-R10  
**Phase:** 01 — Scientific Research & Engineering Architecture  
**Author:** Prince Kumar  
**Epistemic Classification:** M15 is a **proposed EON-specific integration and decision-assurance framework** built atop established optimization (M09–M14), power-flow (M04–M05), and LFC (M06–M08) models. Its practical engineering value is treated as a **research hypothesis** until validated in Phase 05.

---

## 1. Model M15 — Grid Decision Assurance Framework

### 1.1 Engineering Purpose
Provides a structured, auditable layer that compares competing operating strategies (S1–S4) under identical network and forecast inputs, verifies physical and numerical constraint satisfaction, quantifies forecast-uncertainty sensitivity, and generates deterministic, equation-backed explanations of why one strategy outperforms or violates constraints relative to another.

### 1.2 Four Comparative Operating Strategies

| Strategy | Name | Mathematical Basis | Control / Dispatch Logic |
|---|---|---|---|
| **S1** | Conventional Rule-Based Operation | Merit-order priority list + heuristic BESS peak-shaving ($\text{SOC} \in [0.2, 0.9]$) | Dispatches baseload thermal units first; BESS charges only when $P_{\text{RE}} > P_D$ and discharges when $P_D > P_{\text{threshold}}$; no network-congestion lookahead. |
| **S2** | Economic Optimization | M09 ELD / M10 DC-OPF (single- or multi-period) | Minimizes total thermal fuel cost $\sum C_g(P_{g,t})$ subject to power balance, ramp, and branch thermal limits; treats renewables as zero-cost must-take or freely curtailable. |
| **S3** | Renewable-Integrated Constrained Optimization | M14 EMS + DC-OPF + curtailment penalty + spinning-reserve constraint | Co-optimizes thermal, PV, wind, and BESS with explicit curtailment penalty $C_{\text{curt}}$, BESS arbitrage, and spinning reserve $\sum R_g^{\text{avail}} \ge R_{\text{req},t}$. *(Note: Does not claim full $N-1$ security-constrained OPF or synthetic inertia optimization in V1.0 unless explicit contingency/inertia constraints are added.)* |
| **S4** | Uncertainty-Aware Decision Evaluation | Scenario-based evaluation / CVaR-weighted recourse (Conejo et al. [R27]) | Evaluates dispatch across $N_s$ Monte Carlo / quantile scenarios (e.g., $\pm 15\%$ PV/wind forecast error, $\pm 5\%$ load error). Explicitly distinguishes: (a) *scenario-based evaluation* (evaluating a fixed S2/S3 schedule against $N_s$ realizations), (b) *two-stage stochastic optimization* (minimizing expected cost + $\beta \cdot \text{CVaR}_\alpha$), and (c) *robust optimization* (min-max worst-case feasibility, Bertsimas et al. [R28]). V1.0 implements (a) as P0 and (b) as P1/P2. |

**Fair Comparison Protocol (C16):** All four strategies (S1–S4) must be evaluated on identical input network topology, time horizon $T$, timestep $\Delta t$, cost curves, BESS terminal SOC policy, and common scenario realizations.

### 1.3 Independent Status Architecture & Feasibility Checks (C04)

EON strictly separates **Numerical Convergence**, **Physical Feasibility**, and **Mathematical Optimality** into three independent status fields rather than overloading a single boolean or solver string:

1. **Numerical Convergence Status (`convergence_status`):**
   - `CONVERGED` (iterative solver met residual tolerance), `NON_CONVERGED` (hit max iterations or diverged), `NOT_APPLICABLE` (non-iterative/rule-based), `NOT_EVALUATED`.
2. **Physical Feasibility Status (`feasibility_status`):**
   - `FEASIBLE` iff $r_{\text{feas}}(s) \le \varepsilon_{\text{feas}}$ (default $10^{-5}\text{ pu}$) and all physical bounds ($|V|, |S|, P_g, Q_g, \text{SOC}, P_{\text{ens}}$) hold; `INFEASIBLE` if any hard physical limit is violated; `NOT_EVALUATED`.
   - **Rule-Based Eligibility:** Strategy **S1** (rule-based) has `optimality_status = NOT_APPLICABLE` and `convergence_status = NOT_APPLICABLE` (if no iterative PF is attached), yet is fully eligible for `feasibility_status = FEASIBLE` when all physical constraints are satisfied.
   - **Failure Separation:** A `NON_CONVERGED` solver outcome must **never** be automatically reported as proven mathematical `INFEASIBLE` unless an optimization solver explicitly returns an infeasibility certificate.
3. **Mathematical Optimality Status (`optimality_status`):**
   - `OPTIMAL` (global optimum certified for convex LP/QP/MILP), `LOCAL_OPTIMUM` (KKT-stationary local solution for non-convex AC-OPF), `INFEASIBLE`, `NOT_APPLICABLE` (for S1 or pure PF), `NOT_EVALUATED`.

2. **Uncertainty-Aware Risk Metric ($\text{CVaR}_\alpha$):**
   For scenario costs $\{Z_\omega(s)\}_{\omega=1}^{N_s}$ with probabilities $\pi_\omega$:
   $$\text{CVaR}_\alpha(s) = \min_\eta \left\{ \eta + \frac{1}{1-\alpha} \sum_{\omega=1}^{N_s} \pi_\omega \max(0, Z_\omega(s) - \eta) \right\}$$

3. **Multi-Criteria Normalized Dominance (Non-Prescriptive):**
   Rather than hiding trade-offs inside arbitrary hidden weights, M15 computes Pareto dominance across cost, renewable utilization, worst-case frequency nadir, and constraint margin, and exposes user-adjustable preference weights $w_k \ge 0, \sum w_k = 1$ with full sensitivity reporting.

### 1.4 Variable Definitions, Assumptions, & Limitations
- **Assumptions:** S1–S4 share identical input topology, cost curves, and scenario sets; frequency metrics (nadir, settling time) are evaluated by passing the committed synchronous inertia $H_{\text{sys}}(s)$ and worst-case contingency $\Delta P_L$ into M06–M08.
- **Limitations:** Scenario-based S4 depends on the quality of input forecast error distributions; deterministic explanations report exact active constraints (binding branch limits, $Q_{\max}$, $\text{SOC}_{\min}$) rather than LLM-generated speculation.
- **References:** Conejo et al. (2010) [R27], Bertsimas et al. (2013) [R28], Cain et al. (2012) [R12].
- **Verification Cases & Acceptance Criteria:** On a 9-bus + PV/BESS test case, S2 must achieve cost $\le$ S1; S3 must achieve curtailment $\le$ S2 (when $C_{\text{curt}} > 0$); S4 must exhibit lower worst-case unserved energy than deterministic S2 under $\pm 20\%$ wind error.

---

## 2. Standardized 13 Evaluation Metrics (Workstream D)

| # | Metric | Symbol / Unit | Governing Definition | Domain |
|---|---|---|---|---|
| 1 | **Generation Cost** | $C_{\text{tot}}$ ($\text{\$}$ or $\text{INR}$) | $\sum_{t,g} C_g(P_{g,t})\Delta t$ | Economic |
| 2 | **Renewable Utilization** | $\eta_{\text{RE}}$ ($\%$) | $100 \times \frac{\sum_t (P_{\text{PV,disp},t} + P_{\text{wind,disp},t})}{\sum_t (P_{\text{PV,ac},t} + P_{\text{wind},t})}$ | Renewable |
| 3 | **Renewable Curtailment** | $E_{\text{curt}}$ ($\text{MWh}$) | $\sum_t P_{\text{curt},t} \Delta t$ | Renewable |
| 4 | **Instantaneous Power Balance Error** | $\epsilon_P$ ($\text{MW}$) | $\max_t |r_t|$ where $r_t = \sum P_{\text{gen},t} + P_{\text{dis},t} - P_{\text{ch},t} + P_{\text{ens},t} - P_{D,t} - P_{\text{loss},t}$ | Numerical |
| 4b | **Accumulated Energy Balance Error** | $\epsilon_E$ ($\text{MWh}$) | $\sum_{t=1}^T |r_t|\Delta t$ | Numerical |
| 5 | **Frequency Nadir** | $f_{\text{nadir}}$ ($\text{Hz}$) | $f_0 + \min_t \Delta f(t)$ under contingency $\Delta P_L$ | Dynamic |
| 6 | **Frequency Settling Time** | $t_{\text{settle}}$ ($\text{s}$) | Earliest $t$ after which $|\Delta f(\tau)| \le 0.02\text{ Hz}\ \forall \tau \ge t$ | Dynamic |
| 7 | **Max Frequency Deviation** | $|\Delta f|_{\max}$ ($\text{Hz}$) | $\max_t |\Delta f(t)|$ | Dynamic |
| 8 | **Voltage Deviation** | $\Delta V_{\text{rms}}$ ($\text{pu}$) | $\sqrt{\frac{1}{N}\sum_{i=1}^N (|V_i| - 1.0)^2}$ and $\max_i ||V_i|-1.0|$ | Steady-State |
| 9 | **Transmission Losses** | $P_{\text{loss}}$ ($\text{MW} / \text{MWh}$) | $\sum_{(i,j)} \text{Re}(V_i I_{ij}^* + V_j I_{ji}^*)$ | Steady-State |
| 10 | **Unserved Energy** | $\text{ENS}$ ($\text{MWh}$) | $\sum_t P_{\text{ens},t} \Delta t$ | Reliability |
| 11 | **Operating Feasibility** | Enum + Margin | `FEASIBLE` / `INFEASIBLE` / `NOT_EVALUATED` + $r_{\text{feas}}$ | Assurance |
| 12 | **Solver Convergence & Optimality** | Independent Enums | `convergence_status` + `optimality_status` + $\|\Delta F\|_\infty$ + iter count | Numerical |
| 13 | **Computational Runtime** | $T_{\text{cpu}}$ ($\text{ms} / \text{s}$) | Wall-clock solver execution time (measured under documented hardware/software protocol, C18) | Performance |

---

## 3. Feasibility & Value Investigation

Does M15 add meaningful engineering value beyond running MATPOWER or PyPSA alone?
- **Engineering Value:** In standalone tools, a researcher must manually script separate runs for dispatch, AC power flow feasibility, and LFC frequency nadir, and manually tabulate results. M15 automates the **cross-domain coupling** (e.g., passing synchronous unit commitment $\to H_{\text{sys}}$ into LFC, and dispatch setpoints $\to$ AC-PF voltage/loss check) and **refuses to hide infeasibility** behind soft-penalty numbers without flagging `OPERATING_FEASIBILITY = False`.
- **Epistemic Caveat:** Whether this workflow demonstrably improves student comprehension or researcher productivity is a hypothesis to be tested in Phase 05 case studies, not an established fact in Phase 01.
