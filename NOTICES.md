# EON · Notices and benchmark provenance

No license has been assigned to the original EON project source or the original synthetic benchmark data for this release. Third-party components remain under their own published terms; this project does not change those terms.

The project installs scientific and UI dependencies separately. Refer to the installed distributions or their upstream repositories for the appropriate license texts. In particular, power-flow benchmark conversions use [pandapower](https://github.com/e2nIEE/pandapower) and cases with [MATPOWER](https://github.com/MATPOWER/matpower) provenance. Plotly.js, React, SciPy, Python and transitive packages are not vendored.

| Benchmark | Provenance |
| --- | --- |
| 3-bus analytical case and LFC fixtures | Small project-owned numeric fixtures for independent reproducibility. |
| IndraGrid-12 | Project-owned synthetic 24-hour benchmark. Indian 50 Hz operating context is inspiration, not utility data or field measurements. |
| case9, case14, case39 | Resolved from installed pandapower network examples and documented in the research bibliography. Vendor case files are not separately bundled. |

See [CITATION.cff](CITATION.cff) for project citation details. No endorsement, field validation or utility affiliation is implied.
