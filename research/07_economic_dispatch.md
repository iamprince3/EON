# 07 — Economic Load Dispatch & Optimal Power Flow (Models M09–M10)

**Document ID:** EON-R07  
**Phase:** 01 — Scientific Research & Engineering Architecture  
**Author:** Prince Kumar  
**Epistemic Classification:** M09 and M10 are **established optimization formulations** (Wood et al. [R10], Carpentier [R11], Cain et al. [R12]).

---

## M09 — Economic Load Dispatch (ELD)

- **Engineering Purpose:** Allocates active-power generation $P_{G,i}$ across committed thermal units to minimize total fuel/operating cost while satisfying system power balance and generator output limits.
- **Governing Equations:**
  $$\min_{P_G} \sum_{i \in \mathcal{G}} C_i(P_{G,i}) = \sum_{i \in \mathcal{G}} \left( a_i P_{G,i}^2 + b_i P_{G,i} + c_i \right)$$
  subject to:
  $$\sum_{i \in \mathcal{G}} P_{G,i} = P_{D} + P_{\text{loss}}(P_G), \qquad P_{G,i}^{\min} \le P_{G,i} \le P_{G,i}^{\max} \quad \forall i \in \mathcal{G}$$
- **Step-by-Step Derivation:** Forming the Lagrangian $\mathcal{L} = \sum_i C_i(P_{G,i}) + \lambda (P_D - \sum_i P_{G,i})$ (lossless base case) and applying KKT stationarity $\partial \mathcal{L}/\partial P_{G,i} = 0$ gives the equal incremental cost criterion:
  $$\frac{dC_i}{dP_{G,i}} = 2a_i P_{G,i} + b_i = \lambda \quad \text{for } P_{G,i}^{\min} < P_{G,i} < P_{G,i}^{\max}$$
  with $P_{G,i} = P_{G,i}^{\min}$ if $2a_i P_{G,i}^{\min} + b_i > \lambda$ and $P_{G,i} = P_{G,i}^{\max}$ if $2a_i P_{G,i}^{\max} + b_i < \lambda$.
- **Variable Definitions:** $P_{G,i}$ (MW), $a_i$ ($\text{\$/MW}^2\text{h}$ or $\text{INR/MW}^2\text{h}$, $a_i \ge 0$), $b_i$ ($\text{\$/MWh}$ or $\text{INR/MWh}$), $c_i$ ($\text{\$/h}$ or $\text{INR/h}$), $\lambda$ (system marginal cost, $\text{\$/MWh}$). Note: when $a_i = 0$ for all units (purely linear cost), the problem degenerates to an LP solved via merit-order stacking or HiGHS simplex rather than $\lambda$-bisection (which would encounter flat incremental cost plateaus).
- **SI & Per-Unit Conventions:** Cost coefficients defined in $\text{MW}$ (converted internally if coupled with pu OPF).
- **Assumptions:** Convex quadratic cost curves ($a_i \ge 0$); ignores valve-point loading ripples and network congestion (handled in M10).
- **Initial & Boundary Conditions:** Feasibility requires $\sum P_{G,i}^{\min} \le P_D \le \sum P_{G,i}^{\max}$.
- **Numerical Solution Method:** Exact $\lambda$-iteration (bisection on $\lambda \in [\lambda_{\min}, \lambda_{\max}]$) for lossless ELD; QP via `scipy.optimize.minimize` (SLSQP/trust-constr) or HiGHS (piecewise-linear) when $B$-matrix losses are included.
- **Expected Physical Behaviour:** Cheaper units load to $P_{G,i}^{\max}$ first; unconstrained interior units share equal incremental cost $\lambda$.
- **Known Limitations:** Ignores transmission thermal limits and voltage constraints; infeasible if total demand exceeds $\sum P_{G,i}^{\max}$.
- **References:** Wood, Wollenberg, & Sheblé (2013) [R10], Boyd & Vandenberghe (2004) [R14].
- **Verification Cases & Acceptance Criteria:** 3-generator analytical ELD benchmark (Wood & Wollenberg); power balance residual $< 10^{-6}\text{ MW}$ and KKT optimality gap $< 10^{-6}$.

---

## M10 — Optimal Power Flow (DC-OPF & AC-OPF)

- **Engineering Purpose:** Minimizes generation cost (or curtailment/losses) subject to both generator limits and full network power-flow physics and branch thermal constraints.
- **Governing Equations (MATPOWER-Compatible DC-OPF & AC-OPF [R12, R16]):**
  - **DC-OPF (Convex LP/QP):**
    $$\min_{P_G, \theta} \sum_{i \in \mathcal{G}} \left( a_i P_{G,i}^2 + b_i P_{G,i} + c_i \right)$$
    subject to:
    $$B_{\text{bus}} \theta + P_{\text{shift}} = C_g P_G - P_L, \quad \theta_{\text{slack}} = 0, \quad P_{G,i}^{\min} \le P_{G,i} \le P_{G,i}^{\max}, \quad |P_{f,k}(\theta)| \le P_k^{\max}$$
  - **AC-OPF (Non-Convex NLP):**
    $$\min_{P_G, Q_G, |V|, \theta} \sum_{i \in \mathcal{G}} C_i(P_{G,i})$$
    subject to M04 AC power balance equations, $V_i^{\min} \le |V_i| \le V_i^{\max}$, $P_{G,i}^{\min} \le P_{G,i} \le P_{G,i}^{\max}$, $Q_{G,i}^{\min} \le Q_{G,i} \le Q_{G,i}^{\max}$, and branch apparent power limits at **both** terminals: $|S_{f,k}| \le S_k^{\max}$ and $|S_{t,k}| \le S_k^{\max}$.
- **Step-by-Step Derivation:** DC-OPF substitutes M05 linear nodal equations into M09, yielding a strictly convex LP (when $a_i=0$ or piecewise-linearized) or convex QP ($a_i > 0$). AC-OPF retains M04 nonlinear equality constraints and nonlinear apparent-power branch inequalities.
- **Variable Definitions:** $\theta$ (rad), $|V|$ (pu), $P_G, Q_G$ (pu), $S_{ij}^{\max}$ (MVA thermal rating).
- **SI & Per-Unit Conventions:** All network quantities in pu on $S_{\text{base}}$; Locational Marginal Prices (LMPs) extracted from dual variables $\mu_i$ of nodal active power balance.
- **Assumptions:** DC-OPF assumes flat voltages and lossless lines; AC-OPF assumes balanced steady-state.
- **Initial & Boundary Conditions:** Warm-start AC-OPF from solved AC-PF or DC-OPF; explicit infeasibility reporting if constraints conflict.
- **Numerical Solution Method:**
  - **DC-OPF:** `highspy` (HiGHS native Python API) solves LP and continuous convex QP ($a_i \ge 0$) directly; `scipy.optimize.linprog(..., method="highs")` / `scipy.optimize.milp` provide SciPy's LP/MILP HiGHS interfaces (SciPy does not expose HiGHS's QP solver directly).
  - **AC-OPF:** Local NLP via `scipy.optimize.minimize` (SLSQP/trust-constr) on small/medium networks (9-, 14-bus), cross-validated against `pandapower` (`runopp` / PYPOWER MIPS interior-point).
- **Expected Physical Behaviour:** When congestion occurs ($|P_{f,k}| = P_k^{\max}$ or $|S_{f/t,k}| = S_k^{\max}$), LMPs diverge across buses and out-of-merit generation is dispatched.
- **Known Limitations:** AC-OPF is non-convex (Cain et al. [R12]); local NLP solvers guarantee **local optimality** (`LOCAL_OPTIMUM`) at best—never global optimality—and may fail to converge (`NON_CONVERGED`) on tightly constrained cases without implying proven mathematical infeasibility (`INFEASIBLE`). EON reports numerical convergence, physical feasibility, and mathematical optimality independently.
- **References:** Carpentier (1962) [R11], Cain et al. (2012) [R12], Zimmerman et al. (2011) [R16], Huangfu & Hall (2018) [R15].
- **Verification Cases & Acceptance Criteria:** MATPOWER `case9` and `case14` DC-OPF and AC-OPF; objective cost within $0.01\%$ of MATPOWER/pandapower, zero constraint violations $> 10^{-5}\text{ pu}$.
