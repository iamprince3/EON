# 09 — Storage Modelling & Energy Management (Models M13–M14)

**Document ID:** EON-R09  
**Phase:** 01 — Scientific Research & Engineering Architecture  
**Author:** Prince Kumar  
**Epistemic Classification:** M13 and M14 follow **established BESS and multi-period EMS formulations** (Rosewater et al. [R26], Brown et al. [R18]).

---

## M13 — Battery Energy Storage System (BESS)

- **Engineering Purpose:** Models state-of-charge (SOC) evolution, asymmetric charge/discharge efficiencies, power/energy limits, and inter-temporal energy balance for grid-scale batteries.
- **Governing Equations (Timestep-Consistent BESS Model):**
  $$\text{SOC}_{t+1} = (1 - \sigma_h)^{\Delta t} \text{SOC}_t + \frac{\Delta t}{E_{\text{cap}}} \left( \eta_c P_{\text{ch},t} - \frac{P_{\text{dis},t}}{\eta_d} \right)$$
  subject to:
  $$\text{SOC}_{\min} \le \text{SOC}_t \le \text{SOC}_{\max}, \quad 0 \le P_{\text{ch},t} \le P_{\text{ch}}^{\max} u_{c,t}, \quad 0 \le P_{\text{dis},t} \le P_{\text{dis}}^{\max} u_{d,t}$$
  $$u_{c,t} + u_{d,t} \le 1, \quad u_{c,t}, u_{d,t} \in \{0, 1\} \text{ (MILP)}$$
- **Step-by-Step Derivation:** Applying discrete-time energy conservation over timestep $\Delta t$ (hours) to stored energy $E_t = \text{SOC}_t E_{\text{cap}}$ with hourly standing self-discharge rate $\sigma_h \in [0, 1)\text{ h}^{-1}$, charging efficiency $\eta_c \in (0,1]$, and discharging efficiency $\eta_d \in (0,1]$ yields the timestep-invariant decay factor $(1-\sigma_h)^{\Delta t}$ (ensuring consistent energy decay whether $\Delta t = 0.25\text{ h}$ or $1.0\text{ h}$). Binary indicators $u_{c,t}, u_{d,t}$ are **mandatory** in general to prevent simultaneous charging and discharging: positive marginal costs alone do **not** guarantee $P_{\text{ch},t} P_{\text{dis},t} = 0$ when excess zero-cost/curtailed renewables or negative-price/ramp-down constraints incentivize artificial energy dissipation through round-trip losses $(1 - \eta_c\eta_d)$.
- **Variable Definitions:** $\text{SOC}_t \in [0,1]$, $E_{\text{cap}}$ ($\text{MWh}$), $P_{\text{ch},t}, P_{\text{dis},t}$ ($\text{MW}$), $\eta_c, \eta_d$ (dimensionless, e.g., $0.95$), $\sigma_h$ (hourly standing loss fraction, $\text{h}^{-1}$, default $0.0$), $\Delta t$ ($\text{h}$).
- **SI & Per-Unit Conventions:** Energy in $\text{MWh}$, power in $\text{MW}$, SOC dimensionless $[0,1]$ (or $\%$).
- **Assumptions:** Constant round-trip efficiency $\eta_{\text{rt}} = \eta_c \eta_d$; linear SOC model (neglects voltage-dependent OCV curve and nonlinear thermal/cycle aging in V1.0).
- **Initial & Boundary Conditions:** $\text{SOC}_0 = \text{SOC}_{\text{init}}$; terminal SOC policy configurable as $\text{SOC}_T \ge \text{SOC}_{\text{init}}$ (cyclic energy-neutrality, default) or free $\text{SOC}_T \ge \text{SOC}_{\min}$.
- **Numerical Solution Method:** MILP (with binary $u_{c,t}, u_{d,t}$ via `highspy` / `scipy.optimize.milp`); LP relaxation is used only for fast screening and must be checked post-solve for $P_{\text{ch},t} P_{\text{dis},t} > 10^{-6}\text{ MW}^2$.
- **Expected Physical Behaviour:** Charges during low-cost/excess-renewable periods, discharges during peak-load/high-cost periods; never violates $[\text{SOC}_{\min}, \text{SOC}_{\max}]$ or simultaneous charge/discharge.
- **Known Limitations:** Does not model cell-level electrochemistry or calendar/cycle capacity fade (Rosewater et al. [R26]).
- **References:** Rosewater et al. (2019) [R26], Brown et al. (2018) [R18].
- **Verification Cases & Acceptance Criteria:** 24-hour energy conservation test ($\sum \eta_c P_{\text{ch}} \Delta t - \sum (P_{\text{dis}}/\eta_d)\Delta t = E_{\text{cap}}(\text{SOC}(T)-\text{SOC}(0))$ within $10^{-6}\text{ MWh}$ when $\sigma_{\text{sd}}=0$).

---

## M14 — Energy Management System (Multi-Period Dispatch)

- **Engineering Purpose:** Coordinates thermal generators, solar PV, wind, and BESS over a multi-period horizon $t \in \{1,\dots,T\}$ to minimize operating cost and curtailment while maintaining power balance and reserve margins.
- **Governing Equations:**
  $$\min \sum_{t=1}^T \left[ \sum_{g \in \mathcal{G}} C_g(P_{g,t}) \Delta t + C_{\text{curt}} P_{\text{curt},t} \Delta t + C_{\text{ens}} P_{\text{ens},t} \Delta t \right]$$
  subject to:
  $$\sum_{g \in \mathcal{G}} P_{g,t} + P_{\text{PV,disp},t} + P_{\text{wind,disp},t} + P_{\text{dis},t} - P_{\text{ch},t} + P_{\text{ens},t} = P_{D,t} + P_{\text{loss},t} \quad \forall t$$
  - Unserved load bounds: $0 \le P_{\text{ens},t} \le P_{D,t}$ (with $C_{\text{ens}} \gg \max_g MC_g$).
  - Reserve requirement (optional spinning reserve margin): $\sum_{g \in \mathcal{G}} (P_g^{\max} - P_{g,t}) \ge R_{\text{req},t}$ (subject to ramp capability).
  - Ramp limits: $-R_g^{\text{down}} \Delta t \le P_{g,t} - P_{g,t-1} \le R_g^{\text{up}} \Delta t$
  - Curtailment identity: $P_{\text{curt},t} = (P_{\text{PV,ac},t} - P_{\text{PV,disp},t}) + (P_{\text{wind},t} - P_{\text{wind,disp},t})$
  - Terminal SOC policy: $\text{SOC}_T \ge \text{SOC}_{\text{init}}$ (default) or user-specified $\text{SOC}_T^{\min}$.
  - Network-coupled mode: replaces scalar balance with M10 DC-OPF nodal equations at each $t$ (where $P_{\text{loss},t} = 0$ under DC assumptions).
  - **Power & Energy Balance Residuals (C06):** Defining $r_t = \sum_g P_{g,t} + P_{\text{PV,disp},t} + P_{\text{wind,disp},t} + P_{\text{dis},t} - P_{\text{ch},t} + P_{\text{ens},t} - P_{D,t} - P_{\text{loss},t}$ ($\text{MW}$):
    $$\epsilon_P = \max_t |r_t| \quad (\text{MW}), \qquad \epsilon_E = \sum_{t=1}^T |r_t| \Delta t \quad (\text{MWh})$$
- **Step-by-Step Derivation:** Couples single-period ELD/DC-OPF (M09/M10) with inter-temporal generator ramp constraints and BESS SOC recurrence (M13) across $T$ time steps (e.g., $T=24$ hourly or $T=96$ 15-minute intervals).
- **Variable Definitions:** $P_{\text{ens},t}$ (unserved energy / load shedding, $\text{MW}$), $P_{\text{curt},t}$ (curtailed renewable power, $\text{MW}$), $C_{\text{ens}}$ (value of lost load penalty $\gg C_g$).
- **SI & Per-Unit Conventions:** $\text{MW}$, $\text{MWh}$, $\text{h}$; coupled to $S_{\text{base}}$ in network-constrained mode.
- **Assumptions:** Perfect foresight in deterministic mode (S2, S3); scenario/uncertainty-set evaluation in S4 (M15).
- **Initial & Boundary Conditions:** Initial generator outputs $P_{g,0}$ and $\text{SOC}(0)$ specified.
- **Numerical Solution Method:** LP/MILP solved via HiGHS (`highspy`) or PyPSA-compatible formulation.
- **Expected Physical Behaviour:** Maximizes zero-marginal-cost renewable utilization before thermal dispatch; uses BESS to shift surplus renewable energy to peak hours; $P_{\text{ens},t} = 0$ whenever adequate capacity exists.
- **Known Limitations:** Deterministic EMS assumes exact renewable/load forecasts unless evaluated under M15 uncertainty scenarios.
- **References:** Wood et al. (2013) [R10], Brown et al. (2018) [R18], Conejo et al. (2010) [R27].
- **Verification Cases & Acceptance Criteria:** 24-hour RTS-GMLC single-day slice; global energy balance residual $< 10^{-6}\text{ MWh}$, zero unphysical simultaneous charge/discharge, HiGHS optimality status `OPTIMAL`.
