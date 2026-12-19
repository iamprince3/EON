<p align="center"><img src="assets/brand/banner.svg" width="1100" alt="EON · Energy Operation Network, Academic Research Edition V1.0.0"></p>

<h1 align="center">EON · Energy Operation Network</h1>

<p align="center">Run power flow, frequency control and energy scheduling in one local academic smart grid workstation.</p>

<p align="center">
<img alt="Python 3.12" src="https://img.shields.io/badge/Python-3.12-1e2421?style=flat-square">
<img alt="React and TypeScript" src="https://img.shields.io/badge/React-TypeScript-047857?style=flat-square">
<img alt="FastAPI and SQLite" src="https://img.shields.io/badge/FastAPI-SQLite-0d9488?style=flat-square">
<img alt="Academic research prototype" src="https://img.shields.io/badge/Scope-Academic_simulation-e8eee7?style=flat-square">
</p>

[Run locally](#run-locally) · [Seven workspaces](#seven-workspaces) · [Scientific evidence](#scientific-evidence) · [Engineering audit](EON_V1_ENGINEERING_AUDIT.md) · [Citation](CITATION.cff)

## Watch the walkthrough

[![Annotated EON walkthrough preview](docs/showcase/poster.png)](docs/showcase/walkthrough.mp4)

[Watch the MP4](docs/showcase/walkthrough.mp4) · [View the animated GIF](docs/showcase/walkthrough.gif) · [Evidence gallery](docs/showcase/GALLERY.md) · [Engineering case study](docs/showcase/CASE_STUDY.md)

The preview is an annotated edit of existing published screenshots and results, not a continuous screen recording.

## What EON does

EON combines **AC/DC power flow, load frequency control, economic dispatch, DC optimal power flow, renewable and storage scheduling, and strategy comparison**. Researchers and students can rerun a case, inspect the assumptions behind its result, and distinguish three questions: Did the algorithm converge? Does the result satisfy the engineering constraints? Is it an optimum under the model?

**Academic Engineering Research Prototype.** EON uses synthetic and standard academic benchmark cases. It does not control a grid or connect to SCADA. The application runs locally with no cloud or paid API runtime dependency.

## Architecture

![React workspaces use the local FastAPI gateway; the gateway calls the scientific engine and keeps experiment history in SQLite; selected benchmark cases are cross-checked with pandapower.](assets/brand/architecture.svg)

React, TypeScript, Vite and Plotly render the workspaces. FastAPI exposes **15 application endpoints** under `/api/v1`. The numerical core uses NumPy and SciPy, including SciPy's HiGHS-backed optimization, and uses pandapower for selected case data and comparison runs. SQLite stores local experiments; canonical scientific results and their hashes are separate from execution metadata such as wall-clock time.

## Mathematical models

| IDs | Implemented model group | Method |
| --- | --- | --- |
| M01–M03 | Per-unit scaling, network topology, sparse Y-bus | Base conversion, island/slack checks, taps, shifts and shunts |
| M04–M05 | AC and DC power flow | Polar Newton–Raphson with an analytical Jacobian; generalized DC formulation |
| M06–M08 | Single-/two-area LFC and AGC | Linear non-reheat dynamics, ODE integration and stability checks |
| M09–M10 | Economic dispatch and DC-OPF | Lambda bisection, linear programming and convex quadratic optimization |
| M11–M13 | Solar, wind and battery | Simplified PV temperature model, wind curve and time-consistent state of charge |
| M14 | 24-hour energy management | Mixed-integer scheduling with dispatch ramps, reserves and storage constraints |
| M15 | Decision assurance | Common-terminal-SOC strategy comparisons, scenario analysis and tail-risk metrics |

For derivations, assumptions and primary references, see the [network mathematics](research/05_network_mathematics.md), [dispatch](research/07_economic_dispatch.md), [decision methodology](research/10_decision_intelligence.md), [validation protocol](research/12_validation_protocol.md) and [bibliography](research/references.bib).

## Seven workspaces

Screenshots are browser captures of the working application. Click an image to enlarge it.

| Command Centre · system and experiment overview | Grid Studio · topology, Y-bus and power flow |
| --- | --- |
| [![EON Command Centre](assets/screenshots/01-command-centre.png)](assets/screenshots/01-command-centre.png) | [![EON Grid Studio](assets/screenshots/02-grid-studio.png)](assets/screenshots/02-grid-studio.png) |
| **Frequency Lab · LFC and AGC trajectories** | **Dispatch Studio · ELD and DC-OPF** |
| [![EON Frequency Lab](assets/screenshots/03-frequency-lab.png)](assets/screenshots/03-frequency-lab.png) | [![EON Dispatch Studio](assets/screenshots/04-dispatch-studio.png)](assets/screenshots/04-dispatch-studio.png) |
| **Renewable Lab · PV, wind, battery and 24-hour EMS** | **Decision Lab · S1–S4 comparison** |
| [![EON Renewable Lab](assets/screenshots/05-renewable-lab.png)](assets/screenshots/05-renewable-lab.png) | [![EON Decision Lab](assets/screenshots/06-decision-lab.png)](assets/screenshots/06-decision-lab.png) |

**Research Centre · validation status, reports and exports**

[![EON Research Centre](assets/screenshots/07-research-centre.png)](assets/screenshots/07-research-centre.png)

## Scientific evidence

- **35 automated Python tests passed** in a clean rerun. See [release verification](validation/README.md). Separately, the engineering audit classified **35 validation requirements as passed, 3 as partially verified, and 6 as deferred**. These are different counts measuring different things.
- Benchmarks below are results reported in the engineering validation record for these inputs and solver settings, not universal accuracy claims. The DC-OPF result is for `case9`; `case14` DC-OPF comparison was not run.

| pandapower comparison | Max voltage magnitude difference (pu) | Max voltage angle difference (deg) |
| --- | ---: | ---: |
| case9 AC-PF | 3.33e-16 | 1.78e-15 |
| case14 AC-PF | 2.22e-16 | 1.78e-15 |
| case39 AC-PF | 2.11e-15 | 1.87e-13 |

The reported `case9` DC-OPF objective matched `pandapower.rundcopp` at **5216.0266077472725** in benchmark cost units. The **IndraGrid-12** JSON fixture is synthetic; it supports repeatable 24-hour scheduling experiments with no reliance on customer or utility data.

| Prior Windows 11 CPU-only audit | Measured runtime |
| --- | ---: |
| case39 AC-PF / DC-PF | 53.18 ms / 17.04 ms |
| Single-area (60 s) / two-area LFC (80 s) | 416.07 ms / 983.76 ms |
| 3-unit ELD / case9 DC-OPF | 7.20 ms / 26.85 ms |
| IndraGrid-12 24-hour MILP / S1–S4 | 54.37 ms / 122.61 ms |

Timings are prior measurements on one Windows/Python 3.12 setup, not performance targets or field results. The [audit](EON_V1_ENGINEERING_AUDIT.md) records scope, allocations and unresolved checks.

## Run locally

Recommended: **Python 3.12** (the backend supports 3.11–3.12) and **Node.js 20+** with npm. Run these from a fresh clone on Windows:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-lock.txt
.\.venv\Scripts\python.exe -m pip install --no-deps -e .\backend
npm.cmd --prefix frontend ci
```

In two terminals, start the API and the frontend:

```powershell
# Terminal 1, from repository root
Set-Location backend
..\.venv\Scripts\python.exe -m uvicorn eon_api.app:app --host 127.0.0.1 --port 8000

# Terminal 2, separately from repository root
npm.cmd --prefix frontend run dev
```

Open **http://127.0.0.1:5173**. Local API documentation: **http://127.0.0.1:8000/docs**. The included [PowerShell launcher](start_eon.ps1) is optional where local execution policy already permits it. No policy changes are needed for the manual commands.

To reproduce Python tests from the root: `.\.venv\Scripts\python.exe -m pytest -c backend\pyproject.toml backend\tests`. The [release verification note](validation/README.md) records the tested commands and limits.

## Known limitations

- Balanced positive-sequence AC/DC analysis and linear non-reheat frequency dynamics are simplifications. EON is not qualified for live operation.
- The PV model is not a complete PVWatts implementation. S4 is scenario evaluation of forecast errors, not robust min-max or two-stage stochastic optimization.
- Whole-workflow PF/OPF/LFC coupling and PyPSA/RTS-GMLC cross-checks were not completed. AC-OPF, robust/stochastic optimization, 39-bus transient stability and automated Playwright CI remain deferred.
- This is local-first research software, not an enterprise deployment. Keep the API on localhost.

**Developer:** Prince Kumar · Electrical Engineering  
**Version:** V1.0.0, Academic Research Edition  
**Licensing:** No project license assigned for this release. See [third-party notices](NOTICES.md).
