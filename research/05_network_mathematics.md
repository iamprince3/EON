# 05 — Network Mathematics (Models M01–M05)

**Document ID:** EON-R05  
**Phase:** 01 — Scientific Research & Engineering Architecture  
**Author:** Prince Kumar  
**Epistemic Classification:** M01–M05 are **established classical power-system models**; EON-specific conventions are limited to unified JSON schema indexing and residual-checking wrappers.

---

## M01 — Per-Unit System

- **Engineering Purpose:** Eliminates multi-voltage transformer turns ratios from network equations and normalizes impedances, voltages, currents, and powers to $O(1)$ dimensionless quantities for numerical conditioning.
- **Governing Equations:**
  $$I_{\text{base},k} = \frac{S_{\text{base}}}{\sqrt{3}\, V_{\text{base},k}}, \quad Z_{\text{base},k} = \frac{V_{\text{base},k}^2}{S_{\text{base}}}, \quad Y_{\text{base},k} = \frac{1}{Z_{\text{base},k}}$$
  $$Z_{\text{pu,new}} = Z_{\text{pu,old}} \left(\frac{S_{\text{base,new}}}{S_{\text{base,old}}}\right)\left(\frac{V_{\text{base,old}}}{V_{\text{base,new}}}\right)^2$$
- **Step-by-Step Derivation:** Starting from three-phase apparent power $S_{3\phi} = \sqrt{3} V_{LL} I_L$ and per-phase Ohm's law $Z = V_{LN}/I_L = (V_{LL}/\sqrt{3}) / (S_{3\phi}/(\sqrt{3}V_{LL})) = V_{LL}^2/S_{3\phi}$, dividing actual quantities by base quantities yields $S_{\text{pu}} = V_{\text{pu}} I_{\text{pu}}^*$. Across a transformer with nominal ratio $V_{1,\text{nom}}:V_{2,\text{nom}}$, selecting $V_{\text{base},2}/V_{\text{base},1} = V_{2,\text{nom}}/V_{1,\text{nom}}$ eliminates ideal turns ratios; off-nominal taps $a$ remain as explicit tap multipliers.
- **Variable Definitions:** $S_{\text{base}}$ (three-phase MVA, default $100\text{ MVA}$), $V_{\text{base},k}$ (line-to-line RMS kV in zone $k$), $I_{\text{base},k}$ (kA), $Z_{\text{base},k}$ ($\Omega$), $Y_{\text{base},k}$ ($\text{S}$).
- **SI & Per-Unit Conventions:** Inputs accepted in SI ($\text{MW}$, $\text{MVAr}$, $\text{kV}$, $\Omega$, $\text{S}$) or per-unit; internal solver operates strictly in per-unit on $S_{\text{base}} = 100\text{ MVA}$.
- **Assumptions:** Balanced three-phase sinusoidal steady-state operation at nominal frequency ($50\text{ Hz}$ or $60\text{ Hz}$).
- **Initial & Boundary Conditions:** Every bus must belong to a defined voltage zone $V_{\text{base},k} > 0$; $S_{\text{base}} > 0$ globally.
- **Numerical Solution Method:** Exact algebraic scaling prior to $Y_{\text{bus}}$ assembly.
- **Expected Physical Behaviour:** All nominal bus voltages cluster near $1.0\text{ pu}$; transformer series reactances lie in $0.01\text{–}0.20\text{ pu}$.
- **Known Limitations:** Not directly applicable to unbalanced three-phase or DC-side converter circuits without separate base definitions.
- **References:** Grainger & Stevenson (1994) [R02], Glover et al. (2017) [R03].
- **Verification Cases & Acceptance Criteria:** Multi-zone 2-bus transformer test and IEEE 9-bus base conversion; round-trip SI $\leftrightarrow$ pu conversion error $< 10^{-12}$.

---

## M02 — Electrical Network Modelling

- **Engineering Purpose:** Represents buses, transmission lines ($\pi$-model), transformers (off-nominal tap & phase-shift), shunt elements, static loads, and generators in a unified graph.
- **Governing Equations:**
  - Transmission line $\pi$-model: series admittance $y_{ij} = (r_{ij} + j x_{ij})^{-1}$, total charging susceptance $j b_{ij}$ split as $j b_{ij}/2$ at each terminal.
  - Off-nominal tap transformer (tap $t_{ij} = a_{ij} e^{j\phi_{ij}}$ on "from" bus $i$, admittance $y_{ij}$):
    $$\begin{bmatrix} I_i \\ I_j \end{bmatrix} = \begin{bmatrix} \frac{y_{ij} + y_{m,i}}{a_{ij}^2} & -\frac{y_{ij}}{a_{ij} e^{-j\phi_{ij}}} \\ -\frac{y_{ij}}{a_{ij} e^{j\phi_{ij}}} & y_{ij} + y_{m,j} \end{bmatrix} \begin{bmatrix} V_i \\ V_j \end{bmatrix}$$
  - Constant-power ZIP (P-only/PQ) load: $S_{L,i} = P_{L,i} + j Q_{L,i}$.
- **Step-by-Step Derivation:** Applying KCL at ideal transformer terminals $V_i' = V_i / (a e^{j\phi})$ and power invariance $V_i I_i^* = V_i' I_i'^*$ yields the asymmetric $2\times 2$ nodal block above.
- **Variable Definitions:** $r_{ij}, x_{ij}, b_{ij}$ (pu), $a_{ij}$ (tap ratio, default $1.0$), $\phi_{ij}$ (phase shift rad, default $0$), $y_{\text{sh},i} = g_{\text{sh},i} + j b_{\text{sh},i}$ (bus shunt pu).
- **SI & Per-Unit Conventions:** All impedances/admittances converted to system $S_{\text{base}}$ via M01.
- **Assumptions:** Lumped-parameter positive-sequence $\pi$-equivalent; constant-power loads in base PF; neglects frequency dependence of $X = \omega L$ in steady-state PF.
- **Initial & Boundary Conditions:** Branch status $u_{ij} \in \{0, 1\}$; $r_{ij}^2 + x_{ij}^2 > 0$; $a_{ij} > 0$.
- **Numerical Solution Method:** Vectorized NumPy array assembly into sparse branch incidence structures.
- **Expected Physical Behaviour:** Passive branches satisfy $\text{Re}(V_i I_i^* + V_j I_j^*) \ge 0$ (non-negative active losses for $r_{ij} \ge 0$).
- **Known Limitations:** Long lines ($>250\text{ km}$) require hyperbolic correction if exact distributed-parameter accuracy is needed; no zero/negative sequence modelling in V1.0.
- **References:** Zimmerman et al. (2011) [R16], Grainger & Stevenson (1994) [R02].
- **Verification Cases & Acceptance Criteria:** Zero-loss lossless line test ($\text{Loss} = 0$ within $10^{-12}\text{ pu}$) and tap-ratio power-balance check against pandapower within $10^{-8}\text{ pu}$.

---

## M03 — Y-Bus Formation

- **Engineering Purpose:** Constructs the sparse $N \times N$ complex nodal admittance matrix $Y_{\text{bus}} = G + jB$ linking bus voltages $V$ to bus current injections $I = Y_{\text{bus}} V$.
- **Governing Equations:**
  - Without phase shift ($\phi = 0, a = 1$): $Y_{ii} = y_{\text{sh},i} + \sum_{k \in \mathcal{N}(i)} (y_{ik} + j b_{ik}/2)$, $Y_{ij} = -y_{ij}$.
  - General branch $(i,j)$ stamp:
    $$Y_{ii} \mathrel{+}= \frac{y_{ij} + j b_{ij}/2}{a_{ij}^2}, \quad Y_{jj} \mathrel{+}= y_{ij} + j b_{ij}/2, \quad Y_{ij} \mathrel{-}= \frac{y_{ij}}{a_{ij} e^{-j\phi_{ij}}}, \quad Y_{ji} \mathrel{-}= \frac{y_{ij}}{a_{ij} e^{j\phi_{ij}}}$$
- **Step-by-Step Derivation:** Summing KCL at every bus $i = 1,\dots,N$ over all incident branches and bus shunts directly yields $I_i = \sum_{j=1}^N Y_{ij} V_j$.
- **Variable Definitions:** $Y_{\text{bus}} \in \mathbb{C}^{N \times N}$ (sparse CSR/CSC), $G = \text{Re}(Y_{\text{bus}})$, $B = \text{Im}(Y_{\text{bus}})$.
- **SI & Per-Unit Conventions:** Dimensionless per-unit on $S_{\text{base}}$.
- **Assumptions:** Connected network (or each island has at least one voltage reference/slack bus and non-zero shunt/series admittance path).
- **Initial & Boundary Conditions:** Parallel branches between the same $(i,j)$ are summed additively into the branch admittance entries before stamping; disconnected islands are detected via graph BFS/DFS prior to solve.
- **Numerical Solution Method:** Sparse `scipy.sparse.csc_matrix` construction in $O(|E|)$ time.
- **Expected Physical Behaviour:** Symmetric ($Y_{ij} = Y_{ji}$) when $\phi_{ij} = 0$; note that $Y_{\text{bus}}$ is **not** strictly diagonally dominant in general when shunt charging capacitances ($b_{ij} > 0$) or off-nominal taps ($a_{ij} \neq 1$) are present.
- **Known Limitations:** Without shunt admittances or ground references, $Y_{\text{bus}}$ of a pure series network has a zero row-sum (rank $N-1$, singular until grounded or reduced by slack-bus elimination). Also singular if a bus is isolated ($Y_{ii} = 0$).
- **References:** Tinney & Hart (1967) [R04], Zimmerman et al. (2011) [R16].
- **Verification Cases & Acceptance Criteria:** Analytical 3-bus hand-calculated $Y_{\text{bus}}$ and IEEE 14-bus $Y_{\text{bus}}$; element-wise $\|Y_{\text{bus}}^{\text{EON}} - Y_{\text{bus}}^{\text{pandapower}}\|_\infty < 10^{-10}\text{ pu}$.

---

## M04 — AC Power Flow (Newton–Raphson)

- **Engineering Purpose:** Computes steady-state complex bus voltages $V_i = |V_i| e^{j\theta_i}$, branch power flows, and transmission losses under nonlinear AC physics.
- **Governing Equations:**
  $$P_i(\theta, |V|) = |V_i| \sum_{j=1}^N |V_j| \left(G_{ij}\cos\theta_{ij} + B_{ij}\sin\theta_{ij}\right) = P_{G,i} - P_{L,i}$$
  $$Q_i(\theta, |V|) = |V_i| \sum_{j=1}^N |V_j| \left(G_{ij}\sin\theta_{ij} - B_{ij}\cos\theta_{ij}\right) = Q_{G,i} - Q_{L,i}$$
  where $\theta_{ij} = \theta_i - \theta_j$.
- **Bus Classifications:**
  - **Slack (Reference) Bus:** $|V_i|, \theta_i$ specified; $P_{G,i}, Q_{G,i}$ free.
  - **PV (Generator) Bus:** $P_i, |V_i|$ specified; $\theta_i, Q_{G,i}$ free (with optional $Q_{\min,i} \le Q_{G,i} \le Q_{\max,i}$ PV-to-PQ switching).
  - **PQ (Load) Bus:** $P_i, Q_i$ specified; $|V_i|, \theta_i$ free.
- **Step-by-Step Derivation:** Expanding mismatch $\Delta F(x) = [P^{\text{spec}} - P(x),\; Q^{\text{spec}} - Q(x)]^T = 0$ (ordered as $\Delta P$ for all non-slack PV+PQ buses, followed by $\Delta Q$ for all PQ buses) in a first-order Taylor series around $x^{(k)} = [\theta_{\text{PV}\cup\text{PQ}}^{(k)}, |V|_{\text{PQ}}^{(k)}]^T$ gives:
  $$J(x^{(k)}) \begin{bmatrix} \Delta\theta^{(k)} \\ \Delta |V|^{(k)} \end{bmatrix} = \begin{bmatrix} \Delta P^{(k)} \\ \Delta Q^{(k)} \end{bmatrix}, \quad J = \begin{bmatrix} J_{11} & J_{12} \\ J_{21} & J_{22} \end{bmatrix} = \begin{bmatrix} \frac{\partial P}{\partial \theta} & \frac{\partial P}{\partial |V|} \\ \frac{\partial Q}{\partial \theta} & \frac{\partial Q}{\partial |V|} \end{bmatrix}$$
  with exact Jacobian partial derivatives:
  - Off-diagonal ($i \neq j$):
    $$\frac{\partial P_i}{\partial \theta_j} = |V_i||V_j|(G_{ij}\sin\theta_{ij} - B_{ij}\cos\theta_{ij}), \quad \frac{\partial P_i}{\partial |V_j|} = |V_i|(G_{ij}\cos\theta_{ij} + B_{ij}\sin\theta_{ij})$$
    $$\frac{\partial Q_i}{\partial \theta_j} = -|V_i||V_j|(G_{ij}\cos\theta_{ij} + B_{ij}\sin\theta_{ij}), \quad \frac{\partial Q_i}{\partial |V_j|} = |V_i|(G_{ij}\sin\theta_{ij} - B_{ij}\cos\theta_{ij})$$
  - Diagonal ($i = j$):
    $$\frac{\partial P_i}{\partial \theta_i} = -Q_i - B_{ii}|V_i|^2, \quad \frac{\partial P_i}{\partial |V_i|} = \frac{P_i}{|V_i|} + G_{ii}|V_i|$$
    $$\frac{\partial Q_i}{\partial \theta_i} = P_i - G_{ii}|V_i|^2, \quad \frac{\partial Q_i}{\partial |V_i|} = \frac{Q_i}{|V_i|} - B_{ii}|V_i|$$
  with update $x^{(k+1)} = x^{(k)} + \alpha \Delta x^{(k)}$ (damping $\alpha \in (0,1]$ if needed). When `enforce_q_limits=True`, after convergence (or at each outer loop), any PV bus violating $Q_{G,i} < Q_{\min,i}$ or $Q_{G,i} > Q_{\max,i}$ is clamped at the violated bound and converted to a PQ bus; if $|V_i|$ subsequently recovers past $V_i^{\text{set}}$ in the opposite direction, it may be restored to PV with hysteresis to prevent cycling.
- **Variable Definitions:** $|V_i|$ (pu), $\theta_i$ (rad), $J$ (sparse Jacobian of dimension $(N_{\text{PV}}+2N_{\text{PQ}}) \times (N_{\text{PV}}+2N_{\text{PQ}})$).
- **SI & Per-Unit Conventions:** Angles in radians internally (displayed in degrees in UI); powers in pu ($S_{\text{base}}$).
- **Assumptions:** Balanced steady-state, single-frequency operation; constant-power loads.
- **Initial & Boundary Conditions:** Flat start ($|V_i|^{(0)} = 1.0\text{ pu}$ for PQ, $|V_i^{\text{set}}|$ for PV/Slack; $\theta_i^{(0)} = 0$) or DC-PF warm start. Convergence criterion: $\|\Delta F\|_\infty < \varepsilon_{\text{tol}}$ (default $10^{-8}\text{ pu}$), max iterations $k_{\max} = 50$.
- **Numerical Solution Method:** Sparse Jacobian solved via `scipy.sparse.linalg.spsolve` (SuperLU).
- **Expected Physical Behaviour:** Quadratic convergence near the solution (typically 3–6 iterations on well-conditioned grids).
- **Known Limitations:** May diverge or fail to converge near voltage-collapse (nose curve) limits or under severe ill-conditioning ($R/X \gg 1$). No automatic continuation PF in V1.0; solver must report non-convergence explicitly.
- **References:** Tinney & Hart (1967) [R04], Glover et al. (2017) [R03], Zimmerman et al. (2011) [R16].
- **Verification Cases & Acceptance Criteria:** Analytical 3-bus, WSCC 9-bus, IEEE 14-bus, IEEE 39-bus; $\|\Delta F\|_\infty < 10^{-8}\text{ pu}$ and $\|V^{\text{EON}} - V^{\text{pandapower}}\|_\infty < 10^{-6}\text{ pu}$.

---

## M05 — DC Power Flow

- **Engineering Purpose:** Provides a fast, non-iterative, globally linear approximation of active power flows for screening, contingency analysis, and linear DC-OPF.
- **Governing Equations (Generalized MATPOWER-Compatible DC Power Flow [R05, R16]):**
  $$B_{\text{bus}} \theta + P_{\text{shift}} = C_g P_G - P_L$$
  where for each branch $k = (i, j)$ with series reactance $x_k \neq 0$, tap ratio $a_k > 0$ (default $1.0$), and phase shift $\phi_k$ (rad):
  $$b_k = \frac{1}{x_k a_k}, \qquad P_{f,k} = b_k (\theta_i - \theta_j - \phi_k)$$
  Accumulating parallel branches $(i, j)$ additively:
  - Off-diagonal: $B_{\text{bus}, ij} \mathrel{-}= b_k$; Diagonal: $B_{\text{bus}, ii} \mathrel{+}= b_k$, $B_{\text{bus}, jj} \mathrel{+}= b_k$.
  - Phase-shift bus injection vector: $P_{\text{shift}, i} \mathrel{-}= b_k \phi_k$, $P_{\text{shift}, j} \mathrel{+}= b_k \phi_k$.
  - $C_g \in \{0,1\}^{N \times N_g}$ is the generator-to-bus incidence matrix.
- **Step-by-Step Derivation:** Starting from M04 $P_i(\theta, |V|)$, apply four standard assumptions: (1) $|V_i| \approx 1.0\text{ pu}$ for all buses, (2) $r_k \ll x_k \implies G_{ij} \approx 0$, (3) small angle differences $\sin(\theta_i - \theta_j - \phi_k) \approx \theta_i - \theta_j - \phi_k$, (4) neglect reactive power $Q$ and shunt conductances (or model $P_{\text{shunt}} = g_{\text{sh},i}$ as constant load). Removing the slack bus row/column yields $B_{\text{bus,red}} \theta_{\text{red}} = (C_g P_G - P_L - P_{\text{shift}})_{\text{red}}$ with $\theta_{\text{slack}} = 0$.
- **Variable Definitions:** $\theta \in \mathbb{R}^N$ (rad), $x_k$ (pu), $a_k$ (pu tap), $\phi_k$ (rad), $P_G \in \mathbb{R}^{N_g}$ (pu), $P_L \in \mathbb{R}^N$ (pu), $B_{\text{bus}} \in \mathbb{R}^{N \times N}$ (pu).
- **SI & Per-Unit Conventions:** All powers ($P_G, P_L, P_{f,k}, P_{\text{shift}}$) and reactances ($x_k$) strictly in per-unit on $S_{\text{base}}$; angles in radians.
- **Assumptions:** Flat voltage profile ($|V|=1\text{ pu}$), lossless lines ($R=0$, hence $\sum P_G = \sum P_L$), small phase-angle differences ($|\theta_i - \theta_j - \phi_k| < 15^\circ$), and non-zero branch reactances ($x_k \neq 0$).
- **Initial & Boundary Conditions:** $\theta_{\text{slack}} = 0$; connected network with $x_k > 0$ required so $B_{\text{bus,red}}$ is non-singular (symmetric positive definite when all $x_k > 0$).
- **Numerical Solution Method:** Direct sparse LU / Cholesky solve via `scipy.sparse.linalg.spsolve`.
- **Expected Physical Behaviour:** Non-iterative linear solve; zero active losses ($\sum P_G = \sum P_L$). Note that if any branch has $x_k = 0$ (zero-impedance jumper), negative reactance (series capacitor causing $B_{\text{bus,red}}$ indefiniteness/singularity), or disconnected islands, DC power flow does **not** guarantee a unique solution.
- **Known Limitations:** Ignores reactive power, voltage magnitude deviations, and transmission losses; accuracy degrades significantly on high-$R/X$ distribution networks or heavily loaded grids.
- **References:** Stott, Jardim, & Alsaç (2009) [R05], Zimmerman et al. (2011) [R16].
- **Verification Cases & Acceptance Criteria:** IEEE 14-bus and IEEE 39-bus DC-PF; match MATPOWER/pandapower `rundcpf` within $10^{-8}\text{ rad}$ for $\theta$ and $10^{-6}\text{ pu}$ for branch $P_{ij}$.
