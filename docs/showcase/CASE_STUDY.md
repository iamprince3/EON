# EON | Engineering case study

**Prince Kumar · Energy Operation Network · Academic Research Edition**

## The problem

A power-flow solution, a frequency trajectory and a scheduling result describe different questions. EON puts them in the same local workstation without calling a converged solution operationally acceptable or treating a synthetic dataset as utility measurements.

## Architecture and flow

![Original architecture diagram](../../assets/brand/architecture.svg)

1. Select a standard test system or the synthetic IndraGrid-12 case and state the assumptions.
2. Analyze topology and solve the requested AC or DC model; check voltage, dispatch and network constraints in the appropriate workspace.
3. Run frequency or scheduling experiments independently. These do not imply an integrated transient workflow.
4. Use the Decision Lab to compare strategies on comparable assumptions, and read validation status and exports in the Research Centre.

## Why the layers are separate

React and Plotly expose results; FastAPI provides the local interface; NumPy and SciPy run the models, and SQLite keeps local experiment history. Canonical scientific results are separate from execution metadata such as elapsed time. This makes it easier to compare cases without mixing numerical output and machine-specific timings.

| Evidence | Result and boundary |
| --- | --- |
| Automated verification | 35 Python tests passed in the recorded release rerun, not a new run for this documentation update. |
| AC power flow | The documented case39 comparison reported a maximum voltage magnitude difference of 2.11e-15 p.u. against pandapower for the specific benchmark case and settings. |
| DC optimization | The case9 objective matched the recorded pandapower comparison. The case14 DC-OPF comparison was not run. |
| Scheduling | IndraGrid-12 is synthetic. The optimization and strategy results describe that model and its constraints, not a physical grid. |
| Deferred | Fully coupled PF/OPF/LFC validation and robust/stochastic optimization are outside this release. |

## Development records

- [Research and scope](../../PHASE_01_RESEARCH_REPORT.md)
- [Core network implementation](../../PHASE_02_DEVELOPMENT_REPORT.md)
- [Simulation and decision models](../../PHASE_03_DEVELOPMENT_REPORT.md)
- [Application and workspaces](../../PHASE_04_DEVELOPMENT_REPORT.md)
- [Engineering audit](../../EON_V1_ENGINEERING_AUDIT.md) and [validation record](../../validation/README.md)
- [Evidence gallery](GALLERY.md), [local run instructions](../../README.md#run-locally), [third-party notices](../../NOTICES.md)

No operational grid or hardware was involved. The MP4 and GIF are walkthroughs assembled from the released captures; no new physical measurements or app execution are claimed.

