# 02 — Scientific Literature Review

**Document ID:** EON-R02  
**Phase:** 01.1 — Scientific Correction & Engineering Audit  
**Author:** Prince Kumar  
**Reference Count:** 35 Verifiable Authoritative Sources (1:1 synchronized with `references.bib`)  

---

## 1. Review Methodology and Transparency Statement

This literature review synthesizes foundational textbooks, peer-reviewed IEEE/Elsevier/Springer journal articles, national laboratory technical manuals (NREL, Sandia, FERC), open-source power-system tool publications, and international/Indian grid standards across the 20 core research topics of Project EON.

**Verification & Access Honesty Protocol:**  
Every reference listed below has been verified for exact title, authors, publication year, and DOI, ISBN, or official institutional URL. In accordance with Phase 01.1 scientific integrity standards, each entry explicitly records its **Review Depth** using four strict tiers:
- **Full-Text Reviewed:** Complete paper/report read in full (0 entries in Phase 01/01.1; paywalled/print works were not opened in full).
- **Official Documentation / Public Summary Reviewed:** Publicly accessible technical report summaries, official software documentation, or regulatory summaries inspected via web search.
- **Abstract Reviewed:** Peer-reviewed journal article abstract and key findings verified via scholarly index.
- **Metadata-Only Verified:** Print textbook, historical paper, or standard whose bibliographic metadata (title, authors, year, DOI/ISBN) and topical scope were verified.

---

## 2. Thematic Coverage Map (20 Required Topics)

| # | Research Topic | Primary Reference Keys |
|---|---|---|
| 1 | Modern smart grid architecture | `farhangi2010`, `ieee1547_2018`, `cerc_iegc_2023` |
| 2 | Electrical power system modelling | `kundur1994`, `glover2017`, `grainger1994`, `ieee1110_2002` |
| 3 | Per-unit system | `grainger1994`, `glover2017`, `sinha_nptel` |
| 4 | Bus admittance matrix | `grainger1994`, `tinney1967`, `zimmerman2011` |
| 5 | Newton–Raphson power flow | `tinney1967`, `glover2017`, `zimmerman2011` |
| 6 | DC power flow | `stott2009`, `zimmerman2011`, `brown2018` |
| 7 | Generator swing equations | `kundur1994`, `anderson2003`, `cui2021` |
| 8 | Single-area load frequency control | `elgerd1982`, `kundur1994`, `bevrani2014` |
| 9 | Two-area load frequency control | `elgerd1982`, `ibraheem2005`, `bevrani2014` |
| 10 | Governor and turbine dynamics | `kundur1994`, `anderson2003`, `cui2021` |
| 11 | Automatic generation control | `elgerd1982`, `ibraheem2005`, `cerc_iegc_2023` |
| 12 | Economic load dispatch | `wood2013`, `sinha_nptel`, `khaparde_nptel` |
| 13 | Optimal power flow | `carpentier1962`, `cain2012`, `zimmerman2011`, `brown2018` |
| 14 | Solar photovoltaic generation | `desoto2006`, `dobos2014` |
| 15 | Wind energy generation | `burton2011`, `iec61400_12_1` |
| 16 | Battery energy storage systems | `rosewater2019`, `barrows2020` |
| 17 | Renewable energy uncertainty | `conejo2010`, `bertsimas2013` |
| 18 | Constrained mathematical optimization | `nocedal2006`, `boyd2004`, `huangfu2018` |
| 19 | Numerical verification and validation | `oberkampf2010`, `thurner2018`, `cui2021` |
| 20 | Scientific decision intelligence | `conejo2010`, `bertsimas2013`, `cain2012` |

---

## 3. Comprehensive Reference Catalogue (30 Verified Sources)

### 3.1 Power System Foundations, Modelling & Power Flow

#### [R01] Power System Stability and Control
- **Authors:** P. Kundur  
- **Year:** 1994 (McGraw-Hill / EPRI)  
- **Identifier:** ISBN `978-0-07-035958-1`  
- **Contribution:** Comprehensive treatment of synchronous machine modelling, excitation systems, prime movers, governor/turbine transfer functions, swing equations, and frequency/voltage stability.  
- **Relevance to EON:** Primary reference for M06 (Frequency Dynamics), M07 (Governor/Turbine Dynamics), and M08 (LFC/AGC).  
- **Review Depth:** Citation metadata & standard textbook scope verified (print textbook; full text not read in session).

#### [R02] Power System Analysis
- **Authors:** J. J. Grainger and W. D. Stevenson Jr.  
- **Year:** 1994 (McGraw-Hill)  
- **Identifier:** ISBN `978-0-07-061293-8`  
- **Contribution:** Formalizes per-unit normalization across multi-voltage transformer zones, bus admittance ($Y_{\text{bus}}$) construction, and power-flow equations.  
- **Relevance to EON:** Primary reference for M01 (Per-Unit System), M02 (Network Modelling), and M03 (Y-Bus Formation).  
- **Review Depth:** Citation metadata & standard textbook scope verified.

#### [R03] Power System Analysis and Design
- **Authors:** J. D. Glover, T. J. Overbye, and M. S. Sarma  
- **Year:** 2017 (6th Edition, Cengage Learning)  
- **Identifier:** ISBN `978-1-305-63213-4`  
- **Contribution:** Pedagogical and computational treatment of Newton–Raphson power flow, Jacobian submatrices, tap-changing transformers, and economic dispatch.  
- **Relevance to EON:** Reference for M04 (AC Power Flow) and benchmark verification procedures.  
- **Review Depth:** Citation metadata & standard textbook scope verified.

#### [R04] Power Flow Solution by Newton's Method
- **Authors:** W. F. Tinney and C. E. Hart  
- **Year:** 1967  
- **Publication:** *IEEE Transactions on Power Apparatus and Systems*, vol. PAS-86, no. 11, pp. 1449–1460  
- **DOI:** `10.1109/TPAS.1967.291823`  
- **Contribution:** Introduced sparse-matrix Newton–Raphson power flow in polar coordinates, establishing quadratic convergence for large networks.  
- **Relevance to EON:** Core mathematical foundation for M04 (AC Power Flow Jacobian and sparse LU/SciPy solver).  
- **Review Depth:** Abstract & citation metadata verified via DOI/scholarly index.

#### [R05] DC Power Flow Revisited
- **Authors:** B. Stott, J. Jardim, and O. Alsaç  
- **Year:** 2009  
- **Publication:** *IEEE Transactions on Power Systems*, vol. 24, no. 3, pp. 1290–1300  
- **DOI:** `10.1109/TPWRS.2009.2021235`  
- **Contribution:** Rigorous analysis of DC power-flow approximations ($V \approx 1\text{ pu}$, $R \ll X$, small $\Delta\theta$), loss-handling variants, and error bounds relative to AC power flow.  
- **Relevance to EON:** Primary reference for M05 (DC Power Flow) assumptions, applicability limits, and M10 (DC-OPF).  
- **Review Depth:** Abstract & citation metadata verified via DOI.

---

### 3.2 Frequency Dynamics, LFC, and AGC

#### [R06] Electric Energy Systems Theory: An Introduction
- **Authors:** O. I. Elgerd  
- **Year:** 1982 (2nd Edition, McGraw-Hill)  
- **Identifier:** ISBN `978-0-07-019230-0`  
- **Contribution:** Canonical state-space formulation of single-area and two-area Load Frequency Control (LFC), Area Control Error (ACE), and tie-line bias control.  
- **Relevance to EON:** Direct mathematical basis for M08 (LFC/AGC state-space and transfer-function models) and academic benchmark parameters.  
- **Review Depth:** Citation metadata & standard textbook scope verified.

#### [R07] Power System Control and Stability
- **Authors:** P. M. Anderson and A. A. Fouad  
- **Year:** 2003 (2nd Edition, IEEE Press / Wiley; 1st Ed. 1977)  
- **Identifier:** ISBN `978-0-471-23862-1`  
- **Contribution:** Synchronous machine classical and detailed models, governor/turbine equations, and the WSCC 3-machine 9-bus benchmark system.  
- **Relevance to EON:** Reference for M06, M07, and the WSCC 9-bus benchmark dataset.  
- **Review Depth:** Citation metadata & benchmark origin verified.

#### [R08] Recent Philosophies of Automatic Generation Control Strategies in Power Systems
- **Authors:** Ibraheem, P. Kumar, and D. P. Kothari  
- **Year:** 2005  
- **Publication:** *IEEE Transactions on Power Systems*, vol. 20, no. 1, pp. 346–357  
- **DOI:** `10.1109/TPWRS.2004.840438`  
- **Contribution:** Comprehensive review of conventional PI/PID, optimal, and robust AGC strategies across single-area and multi-area interconnected grids.  
- **Relevance to EON:** Guides M08 controller design (PI/PID tuning and ACE performance metrics).  
- **Review Depth:** Abstract & citation metadata verified via DOI.

#### [R09] Robust Power System Frequency Control
- **Authors:** H. Bevrani  
- **Year:** 2014 (2nd Edition, Springer)  
- **DOI:** `10.1007/978-3-319-07278-4`  
- **Contribution:** Modern LFC/AGC modelling incorporating renewable generation variability, reduced inertia, and frequency nadir/settling-time performance criteria.  
- **Relevance to EON:** Bridges classical LFC (M08) with renewable-integrated frequency stability metrics in Workstream D.  
- **Review Depth:** Citation metadata verified via Springer/DOI.

---

### 3.3 Economic Dispatch, Optimal Power Flow & Optimization

#### [R10] Power Generation, Operation, and Control
- **Authors:** A. J. Wood, B. F. Wollenberg, and G. B. Sheblé  
- **Year:** 2013 (3rd Edition, Wiley)  
- **Identifier:** ISBN `978-0-471-79055-6`  
- **Contribution:** Definitive reference on Economic Load Dispatch (ELD), lambda-iteration, generator heat-rate curves, unit commitment, and OPF.  
- **Relevance to EON:** Primary reference for M09 (ELD) and M14 (Energy Management scheduling).  
- **Review Depth:** Citation metadata & standard textbook scope verified.

#### [R11] Contribution à l'étude du dispatching économique
- **Authors:** J. Carpentier  
- **Year:** 1962  
- **Publication:** *Bulletin de la Société Française des Électriciens*, vol. 3, no. 32, pp. 431–447  
- **URL:** Foundational historical paper (non-DOI)  
- **Contribution:** First rigorous formulation of Optimal Power Flow (OPF) combining economic dispatch with nonlinear AC network constraints and KKT optimality conditions.  
- **Relevance to EON:** Historical and mathematical foundation for M10 (OPF).  
- **Review Depth:** Citation metadata & secondary historical summary verified.

#### [R12] History of Optimal Power Flow and Formulations
- **Authors:** M. B. Cain, R. P. O'Neill, and A. Castillo  
- **Year:** 2012 (Revised 2013)  
- **Publication:** Federal Energy Regulatory Commission (FERC) Staff Technical Paper  
- **URL:** `https://www.ferc.gov/sites/default/files/2020-05/acopf-1-history-formulation-testing.pdf`  
- **Contribution:** Compares polar, rectangular, and current-voltage ACOPF formulations, DC-OPF linearizations, and solver convergence challenges.  
- **Relevance to EON:** Informs M10 formulation choices and documents known non-convex ACOPF solver limitations.  
- **Review Depth:** Open-access FERC report summary & metadata verified.

#### [R13] Numerical Optimization
- **Authors:** J. Nocedal and S. J. Wright  
- **Year:** 2006 (2nd Edition, Springer)  
- **Identifier:** ISBN `978-0-387-30303-1`  
- **Contribution:** Theory and algorithms for Newton's method, KKT conditions, interior-point methods, and sequential quadratic programming.  
- **Relevance to EON:** Mathematical basis for M04 (Newton–Raphson), M09 (ELD), and M10 (OPF) convergence analysis.  
- **Review Depth:** Citation metadata verified.

#### [R14] Convex Optimization
- **Authors:** S. Boyd and L. Vandenberghe  
- **Year:** 2004 (Cambridge University Press)  
- **DOI:** `10.1017/CBO9780511804441`  
- **Contribution:** Linear programming (LP), quadratic programming (QP), duality, and feasibility certificates.  
- **Relevance to EON:** Underpins convex DC-OPF, ELD, and LP/MILP energy management in M09, M10, and M14.  
- **Review Depth:** Citation metadata & DOI verified.

#### [R15] Parallelizing the Dual Revised Simplex Method (HiGHS)
- **Authors:** Q. Huangfu and J. A. J. Hall  
- **Year:** 2018  
- **Publication:** *Mathematical Programming Computation*, vol. 10, no. 1, pp. 119–142  
- **DOI:** `10.1007/s12532-017-0130-5`  
- **Contribution:** Algorithmic foundation of the open-source HiGHS linear/mixed-integer optimization solver.  
- **Relevance to EON:** HiGHS (MIT license) is EON's selected LP/MILP solver for DC-OPF and multi-period EMS.  
- **Review Depth:** Abstract & citation metadata verified via DOI.

---

### 3.4 Open-Source Power System Tools & Benchmarks

#### [R16] MATPOWER: Steady-State Operations, Planning, and Analysis Tools for Power Systems Research and Education
- **Authors:** R. D. Zimmerman, C. E. Murillo-Sánchez, and R. J. Thomas  
- **Year:** 2011  
- **Publication:** *IEEE Transactions on Power Systems*, vol. 26, no. 1, pp. 12–19  
- **DOI:** `10.1109/TPWRS.2010.2051168`  
- **Contribution:** Standardizes power flow and OPF data structures (`case9`, `case14`, `case39`) and interior-point solvers in open-source academic research.  
- **Relevance to EON:** Primary external benchmark reference for validating M04, M05, and M10.  
- **Review Depth:** Abstract & citation metadata verified via DOI.

#### [R17] pandapower — An Open-Source Python Tool for Convenient Modeling, Analysis, and Optimization of Electric Power Systems
- **Authors:** L. Thurner, A. Scheidler, F. Schäfer, J.-H. Menke, J. Dollichon, F. Meier, S. Meinecke, and M. Braun  
- **Year:** 2018  
- **Publication:** *IEEE Transactions on Power Systems*, vol. 33, no. 6, pp. 6510–6521  
- **DOI:** `10.1109/TPWRS.2018.2829021`  
- **Contribution:** Element-based Python power system modelling with Numba-accelerated Newton–Raphson and PYPOWER/MATPOWER cross-validation.  
- **Relevance to EON:** Independent Python cross-validation engine for EON's custom NumPy/SciPy solvers; BSD-3 licensed.  
- **Review Depth:** Preprint/abstract & license metadata verified.

#### [R18] PyPSA: Python for Power System Analysis
- **Authors:** T. Brown, J. Hörsch, and D. Schlachtberger  
- **Year:** 2018  
- **Publication:** *Journal of Open Research Software*, vol. 6, no. 1, p. 4  
- **DOI:** `10.5334/jors.188`  
- **Contribution:** Multi-period linear optimal power flow (LOPF), storage coupling, and sector-coupled renewable energy system modelling in Python.  
- **Relevance to EON:** Architectural and mathematical benchmark for M13 (BESS) and M14 (multi-period EMS).  
- **Review Depth:** Open-access abstract & metadata verified via DOI.

#### [R19] Hybrid Symbolic-Numeric Framework for Power System Modeling and Analysis (ANDES)
- **Authors:** H. Cui, F. Li, and K. Tomsovic  
- **Year:** 2021  
- **Publication:** *IEEE Transactions on Power Systems*, vol. 36, no. 2, pp. 1373–1384  
- **DOI:** `10.1109/TPWRS.2020.3017019`  
- **Contribution:** Symbolic-numeric DAE framework for transient stability, frequency dynamics, and dynamic model verification against PSS/E.  
- **Relevance to EON:** Informs dynamic DAE/ODE solver architecture and cross-validation for M06–M08.  
- **Review Depth:** Abstract & metadata verified via DOI.

#### [R20] The Open Distribution System Simulator (OpenDSS) Reference Guide
- **Authors:** R. C. Dugan and D. Montenegro  
- **Year:** 2020 (EPRI Technical Manual)  
- **URL:** `https://www.epri.com/pages/sa/opendss`  
- **Contribution:** Quasi-static time-series (QSTS) distribution simulation, DER/PV inverter models, and modified BSD open-source architecture.  
- **Relevance to EON:** Comparative benchmark in Workstream B for distribution-level DER modelling.  
- **Review Depth:** Official EPRI documentation & license terms verified.

#### [R21] A Practical Method for the Direct Analysis of Transient Stability (39-Bus New England System)
- **Authors:** T. Athay, R. Podmore, and S. Virmani  
- **Year:** 1979  
- **Publication:** *IEEE Transactions on Power Apparatus and Systems*, vol. PAS-98, no. 2, pp. 573–584  
- **DOI:** `10.1109/TPAS.1979.319407`  
- **Contribution:** Originated the 10-machine, 39-bus New England test system parameters widely adopted as `case39`.  
- **Relevance to EON:** Benchmark specification for IEEE 39-bus static and dynamic studies.  
- **Review Depth:** Abstract & citation metadata verified.

#### [R22] The IEEE Reliability Test System: A Proposed 2019 Update (RTS-GMLC)
- **Authors:** C. P. Barrows, A. Bloom, A. Ehlen, et al.  
- **Year:** 2020  
- **Publication:** *IEEE Transactions on Power Systems*, vol. 35, no. 1, pp. 119–127  
- **DOI:** `10.1109/TPWRS.2019.2925557`  
- **Contribution:** Modernized multi-area reliability test system with hourly/5-min solar, wind, hydro, load, and storage time-series data.  
- **Relevance to EON:** Primary time-series benchmark dataset for M11–M14 and Strategy S1–S4 evaluation.  
- **Review Depth:** Abstract, NREL GitHub repository, and data-use terms verified.

---

### 3.5 Renewable Energy, Storage, Uncertainty & Validation

#### [R23] Improvement and Validation of a Model for Photovoltaic Array Performance
- **Authors:** W. De Soto, S. A. Klein, and W. A. Beckman  
- **Year:** 2006  
- **Publication:** *Solar Energy*, vol. 80, no. 1, pp. 78–88  
- **DOI:** `10.1016/j.solener.2005.06.010`  
- **Contribution:** Five-parameter single-diode PV model with irradiance and cell-temperature dependence.  
- **Relevance to EON:** Physical reference for M11 (Solar Energy Modelling) limitations relative to simplified linear temperature-corrected models.  
- **Review Depth:** Abstract & citation metadata verified via DOI.

#### [R24] PVWatts Version 5 Manual
- **Authors:** A. P. Dobos  
- **Year:** 2014  
- **Publication:** NREL Technical Report `NREL/TP-6A20-62641`  
- **URL:** `https://www.nrel.gov/docs/fy14osti/62641.pdf`  
- **Contribution:** Standardized engineering equations for irradiance, cell temperature coefficient ($\gamma$), inverter efficiency, and DC-to-AC PV power output.  
- **Relevance to EON:** Direct mathematical basis for M11 (Solar Energy Modelling).  
- **Review Depth:** Official NREL report summary & metadata verified.

#### [R25] Wind Energy Handbook
- **Authors:** T. Burton, N. Jenkins, D. Sharpe, and E. Bossanyi  
- **Year:** 2011 (2nd Edition, Wiley)  
- **Identifier:** ISBN `978-0-470-69975-1`  
- **Contribution:** Aerodynamic rotor power equation ($P = \frac{1}{2}\rho A C_p v^3$), Betz limit, pitch control, and piecewise turbine power curves.  
- **Relevance to EON:** Primary reference for M12 (Wind Energy Modelling).  
- **Review Depth:** Citation metadata verified.

#### [R26] Battery Energy Storage Models for Optimal Control
- **Authors:** D. M. Rosewater, D. A. Copp, T. A. Nguyen, R. H. Byrne, and S. Santoso  
- **Year:** 2019  
- **Publication:** *IEEE Access*, vol. 7, pp. 178357–178391  
- **DOI:** `10.1109/ACCESS.2019.2957698`  
- **Contribution:** Rigorous survey of linear, efficiency-separated, and degradation-aware BESS state-of-charge (SOC) models for optimal dispatch.  
- **Relevance to EON:** Primary reference for M13 (Battery Energy Storage) SOC dynamics and complementarity constraints.  
- **Review Depth:** Open-access abstract & citation metadata verified via DOI.

#### [R27] Decision Making Under Uncertainty in Electricity Markets
- **Authors:** A. J. Conejo, M. Carrión, and J. M. Morales  
- **Year:** 2010 (Springer)  
- **DOI:** `10.1007/978-1-4419-7421-1`  
- **Contribution:** Two-stage stochastic programming, scenario generation, CVaR risk metrics, and expected-cost vs. worst-case trade-offs.  
- **Relevance to EON:** Theoretical basis for Strategy S4 (uncertainty-aware evaluation) and M15 (Decision Assurance).  
- **Review Depth:** Citation metadata verified via DOI.

#### [R28] Adaptive Robust Optimization for the Security Constrained Unit Commitment Problem
- **Authors:** D. Bertsimas, E. Litvinov, X. A. Sun, J. Zhao, and T. Zheng  
- **Year:** 2013  
- **Publication:** *IEEE Transactions on Power Systems*, vol. 28, no. 1, pp. 52–63  
- **DOI:** `10.1109/TPWRS.2012.2205021`  
- **Contribution:** Min-max-min robust dispatch formulation guaranteeing feasibility across bounded renewable/load uncertainty sets.  
- **Relevance to EON:** Informs Strategy S4 robustness bounds and feasibility assurance in M15.  
- **Review Depth:** Abstract & citation metadata verified via DOI.

#### [R29] Verification and Validation in Scientific Computing
- **Authors:** W. L. Oberkampf and C. J. Roy  
- **Year:** 2010 (Cambridge University Press)  
- **DOI:** `10.1017/CBO9780511760396`  
- **Contribution:** Formal distinction between code verification, calculation verification, and physical validation, including convergence order and residual checks.  
- **Relevance to EON:** Framework for Workstream E (`12_validation_protocol.md`) and M15 acceptance criteria.  
- **Review Depth:** Citation metadata verified via DOI.

---

### 3.6 Smart Grid, Indian Power Grid & International Standards

#### [R30] The Path of the Smart Grid (`farhangi2010`)
- **Authors:** H. Farhangi  
- **Year:** 2010  
- **Publication:** *IEEE Power and Energy Magazine*, vol. 8, no. 1, pp. 18–28  
- **DOI:** `10.1109/MPE.2009.934876`  
- **Contribution:** Defines the architectural transition from legacy unidirectional grids to bidirectional, sensor-equipped, automated smart grids.  
- **Relevance to EON:** Architectural framing for Topic 1 (modern smart grid architecture).  
- **Review Depth:** Metadata-Only Verified via DOI.

#### [R31] IEEE Std 1547-2018 (`ieee1547_2018`)
- **Organization:** IEEE  
- **Year:** 2018  
- **DOI:** `10.1109/IEEESTD.2018.8332112`  
- **Contribution:** Standard for interconnection and interoperability of Distributed Energy Resources (DERs), including smart-inverter voltage/frequency ride-through and reactive power control.  
- **Relevance to EON:** Normative basis for PV/BESS grid-interconnection assumptions.  
- **Review Depth:** Official Documentation / Public Summary Reviewed.

#### [R32] IEEE Std 1110-2002 (`ieee1110_2002`)
- **Organization:** IEEE  
- **Year:** 2003 (superseded by IEEE Std 1110-2019, DOI: `10.1109/IEEESTD.2020.9020274`)  
- **DOI:** `10.1109/IEEESTD.2003.94408`  
- **Contribution:** Guide for synchronous generator modeling practices in steady-state, dynamic, and transient stability analyses.  
- **Relevance to EON:** Normative reference for synchronous machine modeling boundaries in M06–M07.  
- **Review Depth:** Official Documentation / Public Summary Reviewed.

#### [R33] IEC 61400-12-1 (`iec61400_12_1`)
- **Organization:** International Electrotechnical Commission (IEC)  
- **Year:** 2017 / 2022 (restructured modular edition)  
- **URL:** `https://webstore.iec.ch/publication/66071`  
- **Contribution:** International standard for wind turbine power performance measurements, power curve verification, and air-density/rotor-equivalent wind speed normalization.  
- **Relevance to EON:** Normative reference for M12 (Wind Energy Modelling).  
- **Review Depth:** Official Documentation / Public Summary Reviewed.

#### [R34] CERC Indian Electricity Grid Code (IEGC) Regulations, 2023 (`cerc_iegc_2023`)
- **Organization:** Central Electricity Regulatory Commission (CERC), Government of India  
- **Year:** 2023  
- **URL:** `https://cercind.gov.in`  
- **Contribution:** Defines 50.0 Hz nominal frequency band (49.90–50.05 Hz), Primary/Secondary/Tertiary Reserve Ancillary Services (PRAS/SRAS/TRAS), and renewable scheduling mandates.  
- **Relevance to EON:** Regulatory basis for the synthetic `IndraGrid-12` case study.  
- **Review Depth:** Official Documentation / Public Summary Reviewed.

#### [R35] NPTEL Power Systems Curriculum (`sinha_nptel`, `khaparde_nptel`)
- **Authors:** A. K. Sinha (*Power System Analysis*, IIT Kharagpur, `https://nptel.ac.in/courses/108105067`); S. A. Khaparde & A. R. Abhyankar (*Restructured Power Systems*, IIT Bombay & IIT Delhi, `https://nptel.ac.in/courses/108101005`).  
- **Contribution:** Authoritative Indian academic curriculum covering per-unit systems, load flow, stability, economic dispatch, LMPs, and Indian grid reforms.  
- **Relevance to EON:** Pedagogical alignment for Indian power-system engineering education.  
- **Review Depth:** Official Documentation / Public Summary Reviewed.
