# MVP Scope & Sprint Priorities (13–14 December 2026)

**Document ID:** EON-P07  
**Phase:** 01.1 — Scientific Correction & Engineering Audit  
**Author:** Prince Kumar  

---

## 1. Guiding Principle

For the intensive **13–14 December 2026** development sprint, **mathematical accuracy, numerical verification, and reliability take strict precedence over feature count**. The five-phase roadmap is preserved; within V1.0, features are prioritized into **P0**, **P1**, and **P2**:

| Priority Tier | Scope Definition | Included Capabilities |
|---|---|---|
| **P0 (Essential V1.0 Core)** | Mandatory for a scientifically credible, verified V1.0 release | • M01–M05 (Per-unit, Topology, $Y_{\text{bus}}$, NR AC-PF with $Q$-limits, MATPOWER DC-PF)<br>• M06–M08 (Single/Two-area LFC/AGC in pu frequency)<br>• M09, M10-DC (ELD + DC-OPF via `highspy`)<br>• M11–M14 (Simplified PV, Wind, MILP BESS, 24-h EMS)<br>• M15 (S1, S2, S3 + S4 scenario evaluation, 3-enum status architecture, 13 metrics)<br>• Mandatory Pytest suite (V01–V39 excluding P1/P2) + `pandapower` cross-check<br>• FastAPI + SQLite + Core UI (Command, Grid, Freq, Dispatch, Renewable, Decision, Research workspaces) |
| **P1 (Post-P0 V1.0 Enhancements)** | Implemented **only after** all P0 checks pass | • AC-OPF (`scipy.optimize` + `pandapower` V24)<br>• Two-stage stochastic S4 with $\text{CVaR}_{95}$ (V41)<br>• Convergence-order plotting (V11) & full Playwright E2E regression (V44) |
| **P2 (Deferred Future Releases)** | Explicitly outside the 2-day V1.0 sprint | • 73-bus full 7-day RTS-GMLC sweep (V40)<br>• Adaptive robust min-max S4 (V42)<br>• 39-bus multi-machine dynamic transient stability (V43)<br>• Unbalanced 3-phase distribution & EMT simulation |
