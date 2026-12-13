# Data Flow Specification — Project EON

**Document ID:** EON-A02  
**Phase:** 01 — Scientific Research & Engineering Architecture  
**Author:** Prince Kumar  

---

## 1. End-to-End Simulation Data Flow

```mermaid
flowchart LR
    IN["1. Input Case JSON (Buses, Branches, Gens, RE, BESS, LFC Params)"] --> VAL["2. Schema & Topology Validator (Pydantic + Graph Connectivity)"]
    VAL -->|"Valid"| PU["3. M01 Per-Unit Normalization"]
    VAL -->|"Invalid"| ERR["422 Diagnostic Error"]
    PU --> YBUS["4. M03 Sparse Y-Bus Assembly"]
    YBUS --> PF["5a. M04/M05 AC/DC Power Flow"]
    PU --> OPT["5b. M09/M10/M14 ELD / OPF / EMS (HiGHS/SciPy)"]
    PU --> LFC["5c. M06-M08 LFC/AGC ODE Solver"]
    PF --> ASSURE["6. M15 Decision Assurance & 13-Metric Evaluator"]
    OPT --> ASSURE
    LFC --> ASSURE
    ASSURE --> DB["7. SQLite Log (Canonical Scientific SHA-256 + Execution Metadata)"]
    ASSURE --> UI["8. JSON Response -> UI Charts, SLD & Failure Banners"]
```

---

## 2. Cross-Domain Coupling Rules

1. **Dispatch $\to$ AC-PF Feasibility Check:** Optimal generator active-power setpoints $P_{g,t}^*$ from M09/M10/M14 are injected into M04 Newton–Raphson AC-PF to verify true AC bus voltage magnitudes $|V_i|$, reactive limits $Q_g$, and transmission losses $P_{\text{loss}}$.
2. **Dispatch $\to$ Frequency Dynamics Coupling:** Committed synchronous capacity $\sum_{g \in \mathcal{G}_{\text{on}}} S_g$ determines aggregate inertia $H_{\text{sys}}$ passed to M06–M08 to compute post-contingency frequency nadir $f_{\text{nadir}}$ and settling time $t_{\text{settle}}$.
3. **Static-Only Guard:** If a benchmark lacks dynamic parameters ($H, D, R, T_g, T_t$), the LFC coupling step is explicitly marked `NOT_APPLICABLE_STATIC_CASE` rather than silently inventing inertia values.
