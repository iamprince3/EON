# 08 — Renewable Energy Modelling (Models M11–M12)

**Document ID:** EON-R08  
**Phase:** 01 — Scientific Research & Engineering Architecture  
**Author:** Prince Kumar  
**Epistemic Classification:** M11 and M12 use **established NREL/IEC engineering models** (Dobos [R24], Burton et al. [R25]).

---

## M11 — Solar Photovoltaic (PV) Energy Modelling

- **Engineering Purpose:** Estimates available AC active power $P_{\text{PV}}(t)$ from a PV plant given Plane-of-Array (POA) irradiance $G(t)$, ambient temperature $T_{\text{amb}}(t)$, rated DC capacity, and inverter limits.
- **Governing Equations:**
  $$T_{\text{cell}}(t) = T_{\text{amb}}(t) + \frac{\text{NOCT} - 20}{800} G(t)$$
  $$P_{\text{PV,dc}}(t) = \max\left(0,\; P_{\text{rated,dc}} \left(\frac{G(t)}{G_{\text{STC}}}\right) \left[ 1 + \gamma \left(T_{\text{cell}}(t) - T_{\text{STC}}\right) \right]\right)$$
  $$P_{\text{PV,ac}}(t) = \min\left( P_{\text{inv,max}},\; \eta_{\text{inv}} \eta_{\text{sys}} P_{\text{PV,dc}}(t) \right), \quad 0 \le P_{\text{PV,disp}}(t) \le P_{\text{PV,ac}}(t)$$
- **Step-by-Step Derivation:** Starting from Standard Test Conditions ($G_{\text{STC}} = 1000\text{ W/m}^2$, $T_{\text{STC}} = 25^\circ\text{C}$), linear irradiance scaling is corrected for thermal voltage drop using the module temperature coefficient $\gamma < 0$ (typically $-0.0035$ to $-0.0045\text{ }^\circ\text{C}^{-1}$) and cell temperature estimated via Nominal Operating Cell Temperature (NOCT). DC-to-AC conversion applies system derating $\eta_{\text{sys}}$ (soiling, wiring) and inverter clipping at $P_{\text{inv,max}}$.
- **Variable Definitions:** $G(t)$ ($\text{W/m}^2$), $T_{\text{amb}}(t)$ ($^\circ\text{C}$), $\text{NOCT}$ ($\sim 45^\circ\text{C}$), $\gamma$ ($^\circ\text{C}^{-1}$), $\eta_{\text{inv}}$ ($\sim 0.96$), $\eta_{\text{sys}}$ ($\sim 0.86$).
- **SI & Per-Unit Conventions:** Inputs in SI ($\text{W/m}^2$, $^\circ\text{C}$, $\text{MW}$); output normalized to $S_{\text{base}}$ when injected into grid models.
- **Assumptions:** Uniform array irradiance (no partial shading); neglects spectral mismatch and low-irradiance single-diode nonlinearity (De Soto et al. [R23]); unity power factor unless smart-inverter $Q$-control enabled.
- **Initial & Boundary Conditions:** $G(t) \ge 0$; when $G(t) = 0$ (night), $P_{\text{PV,ac}}(t) = 0$.
- **Numerical Solution Method:** Vectorized NumPy time-series evaluation over horizon $t \in \{1,\dots,T\}$.
- **Expected Physical Behaviour:** Output scales linearly with irradiance and decreases with rising cell temperature; clips cleanly at $P_{\text{inv,max}}$.
- **Known Limitations:** This is a **simplified linear temperature-corrected PV model**; unlike the complete NREL PVWatts v5 pipeline [R24], it omits solar position / transposition (Perez POA) from GHI/DNI/DHI, incidence-angle modifier (IAM), and part-load inverter efficiency curves, as well as 5-parameter single-diode low-irradiance nonlinearity [R23].
- **References:** Dobos (2014, NREL PVWatts v5) [R24], De Soto et al. (2006) [R23], IEEE 1547-2018 [R30].
- **Verification Cases & Acceptance Criteria:** STC point check ($G=1000, T_{\text{cell}}=25 \implies P_{\text{dc}} = P_{\text{rated,dc}}$) and NREL PVWatts reference profile comparison within $1\%$ RMS.

---

## M12 — Wind Energy Modelling

- **Engineering Purpose:** Converts hub-height wind speed $v(t)$ into available electrical power $P_{\text{wind}}(t)$ using aerodynamic rotor physics and piecewise turbine power curves.
- **Governing Equations:**
  - Aerodynamic power: $P_{\text{aero}}(v) = \frac{1}{2} \rho A C_p(\lambda, \beta) v^3$, bounded by Betz limit $C_p \le \frac{16}{27} \approx 0.5926$.
  - Standard piecewise turbine power curve (with explicit boundary convention: output drops to $0$ strictly below $v_{\text{in}}$ and strictly above $v_{\text{out}}$):
    $$P_{\text{wind}}(v) = \begin{cases} 0, & v < v_{\text{in}} \text{ or } v > v_{\text{out}} \\ P_{\text{rated}} \left( \dfrac{v^3 - v_{\text{in}}^3}{v_{\text{rated}}^3 - v_{\text{in}}^3} \right), & v_{\text{in}} \le v < v_{\text{rated}} \\ P_{\text{rated}}, & v_{\text{rated}} \le v \le v_{\text{out}} \end{cases}$$
    Note: At $v = v_{\text{in}}$, $P_{\text{wind}} = 0$ (continuous); at $v = v_{\text{rated}}$, $P_{\text{wind}} = P_{\text{rated}}$ (continuous); at $v = v_{\text{out}}$, $P_{\text{wind}} = P_{\text{rated}}$ and steps discontinuously to $0$ for $v > v_{\text{out}}$ (idealized furling/cut-out).
    with curtailment bounds $0 \le P_{\text{wind,disp}}(t) \le P_{\text{wind}}(t)$.
- **Step-by-Step Derivation:** Kinetic energy flux through rotor swept area $A = \pi R_{\text{rotor}}^2$ is $\frac{1}{2}\dot{m}v^2 = \frac{1}{2}\rho A v^3$. Multiplying by power coefficient $C_p$ gives $P_{\text{aero}}$. For grid-level dispatch, the cubic interpolation between cut-in ($v_{\text{in}}$) and rated ($v_{\text{rated}}$) speeds captures Region 2 MPPT operation, while Region 3 pitch control holds output constant at $P_{\text{rated}}$ up to cut-out ($v_{\text{out}}$).
- **Variable Definitions:** $v(t)$ (m/s at hub height), $\rho$ (air density, $\text{kg/m}^3$, default $1.225$), $v_{\text{in}}$ ($\sim 3\text{ m/s}$), $v_{\text{rated}}$ ($\sim 12\text{ m/s}$), $v_{\text{out}}$ ($\sim 25\text{ m/s}$).
- **SI & Per-Unit Conventions:** Wind speed in $\text{m/s}$, power in $\text{MW}$ (and pu on $S_{\text{base}}$).
- **Assumptions:** Steady-state 10-minute/hourly mean wind speed; neglects wake losses, turbulence intensity, and sub-second mechanical inertia unless explicitly added.
- **Initial & Boundary Conditions:** $v(t) \ge 0$; hard cut-out above $v_{\text{out}}$ (no hysteresis modelled in V1.0).
- **Numerical Solution Method:** Vectorized NumPy piecewise evaluation.
- **Expected Physical Behaviour:** Zero output below $v_{\text{in}}$ and above $v_{\text{out}}$; cubic ramp in Region 2; flat plateau at $P_{\text{rated}}$ in Region 3.
- **Known Limitations:** Instantaneous cut-out at $v_{\text{out}}$ is idealized compared to real storm-control hysteresis; air density assumed constant unless temperature/altitude correction is supplied.
- **References:** Burton et al. (2011) [R25], IEC 61400-12-1 [R30].
- **Verification Cases & Acceptance Criteria:** Boundary continuity at $v_{\text{in}}, v_{\text{rated}}$, Betz bound check ($C_p \le 0.5926$), and monotonic increase on $[v_{\text{in}}, v_{\text{rated}}]$.
