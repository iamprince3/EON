# EON V1.0.0 · Release verification

These checks were run in an isolated Windows copy on December 13, 2026. They did not access a utility system or a deployed grid.

| Check | Result | Evidence |
| --- | --- | --- |
| Python tests, numerics and HTTP integration | 35 passed; no failures or skips (17 deprecation warnings) | [pytest log](python-tests.txt) |
| Frontend dependencies, TypeScript and Vite | npm ci, typecheck and production build passed. The chart bundle triggered a non-blocking size warning. | [npm log](frontend-install.txt), [typecheck](frontend-typecheck.txt), [build](frontend-build.txt) |
| Seven browser workspaces | Chromium exercised live AC-PF, LFC, ELD, DC-OPF, EMS and strategy comparison. JSON and CSV exports parsed; 15 OpenAPI routes; no browser errors or failed requests observed. | [browser log](browser-check.txt), [README screenshots](../README.md#seven-workspaces) |
| Scientific benchmarks | AC cases 9, 14 and 39 reproduced the reported oracle comparisons. The case9 DC-OPF objective matched. IndraGrid-12 EMS was feasible and optimal under its assumptions. | [measured results and conditions](scientific-benchmark.json) |

The benchmark JSON includes a separately timed solver-only run. It is not directly comparable to timing with Python allocation tracing in the prior engineering audit. The scientific criteria audit remains a separate assessment: [35 passed, 3 partial, 6 deferred](../EON_V1_ENGINEERING_AUDIT.md). Field operation, all benchmark topologies, physical devices, Firefox/Safari and dedicated mobile testing were not established by this run.

## Reproduction

From the root after installing dependencies, run:

```powershell
.\.venv\Scripts\python.exe -m pytest -c backend\pyproject.toml backend\tests
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix frontend run build
```

The test suites include selected independent pandapower comparisons and synthetic scheduling checks. See the [benchmark specification](../research/11_benchmark_specification.md) for provenance and reproducibility assumptions. These are research results, not performance guarantees.
