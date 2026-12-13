# 14 — Professional UI/UX Architecture & Design Specification

**Document ID:** EON-R14  
**Phase:** 01 — Scientific Research & Engineering Architecture  
**Author:** Prince Kumar  

---

## 1. Design Philosophy: Industrial Minimalism

EON is designed as a **credible virtual grid operations and research workstation**, inspired by precision laboratory instruments, SCADA/EMS engineering consoles, and scientific notebooks—not a consumer SaaS or generic dark-mode "AI dashboard."

### Visual & Typographic System
- **Mode:** Professional Light Mode (high-contrast daylight readability for long engineering sessions).
- **Color Palette:**
  - **Primary Canvas:** Warm White (`#FAF9F6` / `#F7F6F2`)
  - **Elevated Panels / Cards:** Crisp Off-White (`#FFFFFF`) with `1px solid #E2E4E0` hairlines (no heavy drop shadows or glassmorphism).
  - **Primary Typography:** Deep Graphite (`#1E2421`) and Muted Slate (`#525B56`).
  - **Engineering Accents:** Emerald (`#059669`) for nominal/converged states; Deep Teal (`#0D9488`) for active selection and interactive flow vectors.
  - **Semantic Status Colors:** Amber (`#D97706`) for near-limit/warning ($\ge 90\%$ thermal loading or $|V| \notin [0.95, 1.05]\text{ pu}$); Crimson (`#DC2626`) for hard violations, non-convergence, or infeasibility.
- **Typography:** Clean sans-serif (`Inter` or `IBM Plex Sans`) for UI labels; `JetBrains Mono` / tabular lining numerals (`font-variant-numeric: tabular-nums`) for all bus voltages, angles, frequencies, costs, and residual tables.
- **Motion & Animation Policy:** Zero decorative animations. Framer Motion transitions are restricted to functional state changes (panel expand/collapse) and **calculated simulation playback** (e.g., stepping through 24-hour dispatch or post-fault frequency trajectories).

---

## 2. Seven Integrated Workspaces

| # | Workspace | Primary Engineering Role | Key Components |
|---|---|---|---|
| 1 | **EON Command Centre** | System overview, benchmark loader, and live validation status | Benchmark selector (`case9`, `case14`, `case39`, `RTS-GMLC`, `IndraGrid-12`), KPI summary strip, solver convergence & validation-gate badge, recent experiment log |
| 2 | **EON Grid Studio** | Interactive electrical network & AC/DC power flow | Interactive SVG/React Flow Single-Line Diagram (SLD) with bus voltage/branch loading overlays, $Y_{\text{bus}}$ sparsity inspector, NR iteration mismatch chart, bus/branch data tables |
| 3 | **EON Frequency Lab** | Single-area & two-area LFC / AGC dynamics | Area block-diagram parameter panel ($H, D, R, T_g, T_t, K_P, K_I, T_{12}$), step-disturbance injector, Plotly $\Delta f(t)$, $\Delta P_{\text{tie}}(t)$, and $\text{ACE}(t)$ time-series + eigenvalue pole plot |
| 4 | **EON Dispatch Studio** | Economic Load Dispatch & Optimal Power Flow | Quadratic cost-curve inspector ($a, b, c$), $\lambda$-marginal cost & LMP bus map, binding thermal constraint table, DC-OPF vs. AC-OPF comparison |
| 5 | **EON Renewable Lab** | PV, Wind & BESS modelling and 24-h EMS | Irradiance/temperature/wind-speed profile editor, PVWatts & turbine power-curve plots, BESS SOC & charge/discharge stacked dispatch chart, curtailment tracker |
| 6 | **EON Decision Lab** | Grid Decision Assurance Engine (S1–S4 comparison) | Side-by-side S1/S2/S3/S4 comparison matrix (13 metrics), Pareto trade-off scatter/radar, uncertainty band plots ($\text{CVaR}_{95}$), deterministic constraint-explanation drawer |
| 7 | **EON Research Centre** | Reproducibility, validation suite & mathematical docs | Equation/model inspector (M01–M15), cross-solver diff viewer (EON vs. pandapower), experiment JSON/CSV export, validation checklist status |

---

## 3. Conceptual Wireframe (Main Workstation Layout)

```text
+-----------------------------------------------------------------------+
| [EON] Energy Operation Network   [Benchmark: IEEE 14-Bus v]  [RUN]    |
+----------+------------------------------------------------------------+
|          |  WORKSPACE HEADER  |  Solver: NR (4 iter, 1.2e-10 pu) [OK] |
| 1. Cmd   +------------------------------------+-----------------------+
| 2. Grid  |                                    |  MODEL INSPECTOR      |
| 3. Freq  |   INTERACTIVE SINGLE-LINE DIAGRAM  |  - Bus V (pu) / Ang   |
| 4. Disp  |   (React Flow / SVG)               |  - Thermal %          |
| 5. Ren   |   - Click bus/branch to inspect    |  - Mismatch History   |
| 6. Dec   |   - Calculated flow arrows only    |  - [Eqns] [Limits]    |
| 7. Res   +------------------------------------+-----------------------+
|          |  SCIENTIFIC CHARTS / ENGINEERING DATA TABLE (Tabular)      |
+----------+------------------------------------------------------------+
```

---

## 4. Accessibility & Failure-Reporting Rules

- Minimum WCAG AA contrast ($\ge 4.5:1$) for all graphite-on-warm-white text.
- Full keyboard navigation for workspace tabs and data tables.
- **Explicit Solver Failure Banner:** If Newton–Raphson diverges or HiGHS returns `INFEASIBLE`, the UI must display a high-visibility diagnostic banner showing the exact iteration mismatch or violated constraint—never stale results from a previous run.
