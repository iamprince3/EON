# 06 — Frequency Dynamics & Load Frequency Control (Models M06–M08)

**Document ID:** EON-R06  
**Phase:** 01 — Scientific Research & Engineering Architecture  
**Author:** Prince Kumar  
**Epistemic Classification:** M06–M08 are **established classical control and electromechanical models** (Kundur [R01], Elgerd [R06]).

---

## M06 — Frequency Dynamics (Aggregate Inertia & Swing Equation)

- **Engineering Purpose:** Models system-wide frequency deviation $\Delta f(t)$ following an active-power imbalance $\Delta P_L(t)$ as a function of aggregate synchronous inertia and frequency-sensitive load damping.
- **Governing Equations:**
  $$2 H_{\text{sys}} \frac{d\Delta f_{\text{pu}}}{dt} + D_{\text{sys}} \Delta f_{\text{pu}} = \Delta P_m(t) - \Delta P_L(t)$$
  In Laplace domain (with $K_p = 1/D_{\text{sys}}$ and $T_p = 2H_{\text{sys}}/D_{\text{sys}}$):
  $$G_p(s) = \frac{\Delta f_{\text{pu}}(s)}{\Delta P_m(s) - \Delta P_L(s)} = \frac{1}{2H_{\text{sys}} s + D_{\text{sys}}} = \frac{K_p}{1 + T_p s}$$
- **Step-by-Step Derivation:** For each online synchronous generator $g$ with inertia constant $H_g$ on rating $S_g$, its kinetic energy at synchronous speed $\omega_0$ is $E_{k,g} = H_g S_g$. Summing over an area on common system base $S_{\text{base}}$ gives $H_{\text{sys}} = \sum_g H_g (S_g / S_{\text{base}})$. Linearizing the swing equation $M \dot{\omega} = P_m - P_e$ around $\omega_0$ and including load damping $P_L = P_{L0} + D_{\text{sys}} \Delta f_{\text{pu}}$ yields the first-order ODE above.
- **Variable Definitions:** $\Delta f_{\text{pu}} = \Delta f / f_0$ (pu, with $f_0 = 50\text{ Hz}$ or $60\text{ Hz}$), $H_{\text{sys}}$ (seconds), $D_{\text{sys}}$ (pu MW / pu Hz), $\Delta P_m$ (pu), $\Delta P_L$ (pu step disturbance).
- **SI & Per-Unit Conventions:** Internally in per-unit on $S_{\text{base}}$ and $f_0$; UI reports both $\text{Hz}$ ($\Delta f = f_0 \Delta f_{\text{pu}}$) and $\text{pu}$.
- **Assumptions:** Coherent area (center-of-inertia) frequency; small deviations ($|\Delta f| \ll f_0$); inverter-based renewables contribute zero synthetic inertia unless explicitly parameterized.
- **Initial & Boundary Conditions:** Steady-state pre-disturbance equilibrium: $\Delta f(0) = 0$, $\Delta P_m(0) = 0$.
- **Numerical Solution Method:** Explicit/implicit ODE integration via `scipy.integrate.solve_ivp` (RK45 / Radau) with $\Delta t_{\max} \le 0.01\text{ s}$.
- **Expected Physical Behaviour:** Immediately at $t=0^+$, Rate of Change of Frequency (RoCoF) is $\dot{f}_{\text{pu}}(0^+) = -\Delta P_L / (2 H_{\text{sys}})$ ($\text{pu/s}$), or in SI units $\dot{f}(0^+) = -\Delta P_L f_0 / (2 H_{\text{sys}})$ ($\text{Hz/s}$); without governor action, frequency settles at $\Delta f_{\text{pu,ss}} = -\Delta P_L / D_{\text{sys}}$ ($\Delta f_{\text{ss}} = f_0 \Delta f_{\text{pu,ss}}\text{ Hz}$).
- **Known Limitations:** Does not capture inter-machine rotor-angle oscillations or voltage-dependent load dynamics; valid only for small-signal frequency excursions.
- **References:** Kundur (1994) [R01], Anderson & Fouad (2003) [R07].
- **Verification Cases & Acceptance Criteria:** Analytical step-response without governor: $\Delta f_{\text{pu}}(t) = -(\Delta P_L / D_{\text{sys}})(1 - e^{-t/T_p})$, converted via $\Delta f(t) = f_0 \Delta f_{\text{pu}}(t)$; numerical solution must match analytical curve within $10^{-6}\text{ Hz}$.

---

## M07 — Governor and Turbine Dynamics

- **Engineering Purpose:** Models primary speed-governor droop response and thermal/hydro prime-mover mechanical power lag.
- **Governing Equations:**
  - Speed governor (first-order valve lag $T_g$ with droop $R$):
    $$\dot{x}_g = \frac{1}{T_g} \left( \Delta P_{\text{ref}} - \frac{1}{R}\Delta f_{\text{pu}} - x_g \right), \quad G_g(s) = \frac{1}{1 + T_g s}$$
  - Non-reheat steam turbine (time constant $T_t$):
    $$\dot{P}_m = \frac{1}{T_t}(x_g - \Delta P_m), \quad G_t(s) = \frac{1}{1 + T_t s}$$
  - Reheat steam turbine (high-pressure fraction $F_{HP}$, reheat time constant $T_{rh}$):
    $$G_{t,\text{rh}}(s) = \frac{1 + F_{HP} T_{rh} s}{(1 + T_t s)(1 + T_{rh} s)}$$
  - Optional Generation Rate Constraint (GRC): $|\dot{P}_m| \le \text{GRC}_{\max}$ (pu/s).
- **Step-by-Step Derivation:** Transforming the transfer functions into state-space form $\dot{x} = Ax + Bu$ by introducing intermediate steam-chest/reheat states produces a linear (or piecewise-linear with GRC/deadband) ODE system suitable for time-domain integration.
- **Variable Definitions:** $R$ (speed droop, pu Hz / pu MW, typically $0.04\text{–}0.05$), $T_g$ (governor time constant, $\sim 0.08\text{–}0.2\text{ s}$), $T_t$ (turbine time constant, $\sim 0.3\text{–}0.5\text{ s}$), $T_{rh}$ ($\sim 7\text{–}10\text{ s}$), $F_{HP}$ ($\sim 0.3$).
- **SI & Per-Unit Conventions:** Time constants in seconds; droop $R$ in pu on area $S_{\text{base}}$.
- **Assumptions:** Linearized valve characteristics (unless GRC/deadband enabled); infinite boiler/steam pressure reservoir over the $0\text{–}60\text{ s}$ LFC window.
- **Initial & Boundary Conditions:** $x_g(0) = 0$, $\Delta P_m(0) = 0$.
- **Numerical Solution Method:** Integrated jointly with M06/M08 via `scipy.integrate.solve_ivp`.
- **Expected Physical Behaviour:** Primary droop arrests frequency drop at a frequency nadir $f_{\text{nadir}} = f_0(1 + \min_t \Delta f_{\text{pu}}(t))$ and settles at steady-state $\Delta f_{\text{pu,ss}} = -\Delta P_L / (D_{\text{sys}} + 1/R)$ ($\Delta f_{\text{ss}} = f_0 \Delta f_{\text{pu,ss}}\text{ Hz}$) when $\Delta P_{\text{ref}} = 0$.
- **Known Limitations:** Neglects hydro non-minimum-phase water-hammer zeros unless hydro model is explicitly selected; static power-flow data alone cannot supply $H, D, R, T_g, T_t$.
- **References:** Kundur (1994) [R01], Elgerd (1982) [R06].
- **Verification Cases & Acceptance Criteria:** Primary-only step test ($\Delta P_{\text{ref}} = 0$): steady-state frequency error vs. $-f_0 \Delta P_L / (D_{\text{sys}} + 1/R)$ must be $< 10^{-5}\text{ Hz}$.

---

## M08 — Load Frequency Control (Single-Area & Two-Area AGC)

- **Engineering Purpose:** Implements secondary Automatic Generation Control (AGC) to restore nominal frequency ($\Delta f \to 0$) and scheduled tie-line power exchange ($\Delta P_{\text{tie}} \to 0$) across interconnected areas.
- **Governing Equations (Strict Per-Unit Frequency Convention):**
  All internal LFC/AGC states use per-unit frequency deviation $\Delta f_{i,\text{pu}} = \Delta f_i / f_0$ and per-unit power on each area's respective base $S_{\text{base},i}$:
  - **Single-Area AGC:** $\text{ACE} = B \Delta f_{\text{pu}}$ (pu MW), with PI/PID controller:
    $$\Delta P_{\text{ref}}(t) = -K_P\,\text{ACE}(t) - K_I \int_0^t \text{ACE}(\tau)\,d\tau - K_D \frac{d\,\text{ACE}(t)}{dt}$$
  - **Two-Area Tie-Line & ACE:**
    $$\Delta \dot{P}_{\text{tie},12} = 2\pi f_0 T_{12} (\Delta f_{1,\text{pu}} - \Delta f_{2,\text{pu}})$$
    $$\text{ACE}_1 = \Delta P_{\text{tie},12} + B_1 \Delta f_{1,\text{pu}}, \qquad \text{ACE}_2 = a_{12}\Delta P_{\text{tie},12} + B_2 \Delta f_{2,\text{pu}}$$
    where $B_i = D_i + 1/R_i$ (pu MW / pu Hz, with $R_i$ in pu Hz / pu MW), $T_{12}$ is the synchronizing torque coefficient on Area 1 base (pu MW / rad), and $a_{12} = -S_{\text{base},1}/S_{\text{base},2}$ converts Area 1 tie-line power onto Area 2's power base.
- **Step-by-Step Derivation:** Augmenting the area state vector $x = [\Delta f_{1,\text{pu}}, \Delta P_{m1}, x_{g1}, \Delta f_{2,\text{pu}}, \Delta P_{m2}, x_{g2}, \Delta P_{\text{tie},12}, \int \text{ACE}_1, \int \text{ACE}_2]^T$ yields $\dot{x} = Ax + B_d \Delta P_L$. Note that because $\Delta \delta_i = 2\pi f_0 \int \Delta f_{i,\text{pu}}\,dt$, the factor $f_0$ appears explicitly in $\Delta\dot{P}_{\text{tie},12}$. User-facing outputs are converted via $\Delta f_i(\text{Hz}) = f_0 \Delta f_{i,\text{pu}}$ and $\Delta P_{\text{tie}}(\text{MW}) = S_{\text{base},1} \Delta P_{\text{tie},12}$.
- **Variable Definitions:** $f_0$ (nominal frequency, $50$ or $60\text{ Hz}$), $T_{12}$ (pu MW/rad on $S_{\text{base},1}$), $B_i$ (pu MW / pu Hz), $a_{12} = -S_{\text{base},1}/S_{\text{base},2}$ (dimensionless base ratio), $K_P, K_I, K_D$ (AGC gains).
- **SI & Per-Unit Conventions:** Internal ODE integration strictly in per-unit ($\Delta f_{\text{pu}}, \text{pu MW}, \text{s}$); UI and API reports provide both Hz ($\Delta f = f_0 \Delta f_{\text{pu}}$, $f_{\text{nadir}} = f_0 + \min_t \Delta f(t)$) and MW.
- **Assumptions:** Academic two-area benchmark topology; lossless AC tie-line linearized around initial operating angle; no communication delay in base mode (optional transport delay configurable).
- **Initial & Boundary Conditions:** All states zero at $t=0$; step load $\Delta P_{L1}$ or $\Delta P_{L2}$ applied at $t=t_0$.
- **Numerical Solution Method:** State-space ODE integration (`solve_ivp`, Radau/RK45) + eigenvalue check of closed-loop matrix $A$ to verify asymptotic stability ($\max \text{Re}(\lambda_i) < 0$).
- **Expected Physical Behaviour:** Under stable PI/PID gains, $\Delta f_1(t), \Delta f_2(t) \to 0$ and $\Delta P_{\text{tie},12}(t) \to 0$ asymptotically as $t \to \infty$; only the disturbed area absorbs its own steady-state load change.
- **Known Limitations:** Valid only for academic benchmark parameters; real-world AGC requires multi-area telemetry delays, deadbands, and unit-level economic participation factors.
- **References:** Elgerd (1982) [R06], Ibraheem et al. (2005) [R08], Bevrani (2014) [R09].
- **Verification Cases & Acceptance Criteria:** Elgerd single-area and two-area step load benchmarks; steady-state $|\Delta f(\infty)| < 10^{-4}\text{ Hz}$, $|\Delta P_{\text{tie}}(\infty)| < 10^{-4}\text{ pu}$, and closed-loop eigenvalues strictly in left half-plane.
