# CybSim Operational Layer Design

**Phase:** Track O Phase C1 - operational audit and design freeze
**Date:** 2026-07-11
**Status:** design frozen for C2 implementation; no wrappers implemented in C1

This document defines the smallest canonical CybSim source-validation layer that can satisfy the operational Track O without duplicating the existing PyxCybSim external Modelica/FMU runtime.

## Scope Boundary

The operational layer validates CybSim Modelica source, package reachability, selected OpenModelica commands, and selected source-level simulation fingerprints. It is separate from the PyxCybSim external execution and binding flow in `core/models_mo/`.

The existing `CybSim_book/source_audit/om1_probe.py` and its reports are valid pre-migration baseline evidence. They remain book-local audit artifacts, not canonical tooling. Future canonical tools may consume their JSON/markdown evidence only through explicit import or comparison steps; they must not overwrite or silently regenerate that baseline.

## Repository Baseline

Resolved at C1 execution time:

| Repository | Root | Branch | HEAD | Status |
|---|---|---|---|---|
| PyxCybSim | `C:/DESARROLLOYDATOS/Areas/ProyectosNoFinanciados/SciSimulationIDE/PyxCybSim` | `main` | `bc3fdfd3792de925058f7d51463824a0adcc4896` | clean before C1 edits |
| CybSim | `C:/DESARROLLOYDATOS/Areas/ProyectosNoFinanciados/CybSim/lib/CybSim` | `workingMPV` | `46a75c80c6cd3b866834606c5aa05f99eaaa005e` | clean |

`CybSim/` is an independent repository even when reached through the nested path below PyxCybSim. Every tool must record both repository identities separately and must reject ambiguous cases where both roots resolve to the same Git repository.

## Audit Findings

### Reusable OpenModelica Support

`core/models_mo/om_session.py` is the reusable low-level session contract:

- lazy OMPython import through `create_ompython_session`;
- `OMSessionController.send` returning structured `OMCommandResult`;
- file loading through `load_file` and `load_cybsim`;
- class probes through `class_exists` and `list_candidate_models`;
- FMU export support, which is out of scope for OM-1 bootstrap.

`core/models_mo/om_runtime.py` is a higher-level external execution adapter. It should not become the CybSim source-validation orchestrator. Its useful design constraints are typed reports, explicit working directories, result-file provenance, and cleanup behavior.

`scripts/cybsim_list_models.py` already demonstrates the desired fake-first seam: inject a controller factory, keep real OMPython out of import-time code, and emit structured JSON.

### Existing Preflight Gap

`tools/agent/preflight_runtime.py modelica` proves only local runtime availability:

- Python import origin checks;
- OMPython importability;
- `omc --version` availability.

It does not prove:

- the independent CybSim repository root;
- that `CybSim/package.mo` exists and belongs to a different Git root;
- real OMPython session creation;
- `loadModel(Modelica)`;
- `loadFile(CybSim/package.mo)`;
- log/workdir placement outside CybSim;
- structured CybSim-specific reports.

### Output Placement

All logs, JSON reports, temporary working directories, generated C code, result files, and fingerprints must be written below:

```text
<PYXCYBSIM_ROOT>/notes/agent-runs/YYYY-MM-DD/<run-id>/
```

No tool may create output below the independent CybSim repository. A path-safety helper must reject any configured output path whose resolved location is equal to or inside the resolved CybSim root.

## Design Decisions

1. Add a CybSim-specific helper module: `tools/agent/_cybsim_common.py`.
2. Keep `tools/agent/_common.py` neutral and reuse it for repository discovery, log paths, subprocess logging, and common errors.
3. Reuse `core.models_mo.om_session.OMSessionController` for real OpenModelica communication.
4. Do not implement a second OpenModelica runtime.
5. Every wrapper must support fake-first tests by accepting injectable Git, subprocess, clock, filesystem, and OM controller seams internally.
6. Every wrapper must write both a human-readable log and structured JSON report.
7. Ambiguous result-variable resolution is a failure unless the user supplies an explicit mapping.
8. Source-validation failures must not be hidden as environment skips.

## Shared Helper Contract

`tools/agent/_cybsim_common.py` owns CybSim-specific policy:

- resolve PyxCybSim root from `pyproject.toml`;
- resolve CybSim root from `--cybsim-root`, `CYBSIM_LIB`, or default `<PYXCYBSIM_ROOT>/CybSim`;
- verify `package.mo`;
- resolve separate Git roots, branches, HEADs, and `status --short`;
- reject equal PyxCybSim and CybSim Git roots;
- reject output paths inside CybSim;
- allocate `notes/agent-runs/YYYY-MM-DD/<run-id>/`;
- normalize diagnostics with severity, code, message, source, and optional command;
- convert `OMCommandResult` values to report entries;
- write JSON atomically enough for local agent runs;
- define shared status and exit-code vocabulary.

The helper must not import OMPython at module import time. Real sessions are created only inside command execution paths.

## Report Contract

All wrappers emit JSON with this top-level shape:

```json
{
  "schema_version": "cybsim-operational-report-v1",
  "tool": "cybsim_env_check",
  "status": "PASS",
  "exit_code": 0,
  "started_at": "ISO-8601",
  "finished_at": "ISO-8601",
  "roots": {
    "pyxcybsim": "absolute path",
    "cybsim": "absolute path",
    "output_dir": "absolute path"
  },
  "git": {
    "pyxcybsim": {"root": "...", "branch": "...", "head": "...", "status_short": []},
    "cybsim": {"root": "...", "branch": "...", "head": "...", "status_short": []}
  },
  "environment": {},
  "commands": [],
  "artifacts": {},
  "diagnostics": []
}
```

Allowed status values:

- `PASS`;
- `SKIP_UNAVAILABLE`;
- `ENVIRONMENT_ERROR`;
- `SOURCE_ERROR`;
- `TOOL_ERROR`;
- `INTERNAL_ERROR`.

Implementation phases may add fields, but they must not remove the required fields without a roadmap update.

## Wrapper Contracts

### `tools/agent/cybsim_env_check.py`

Purpose: prove that the runtime environment can reach the independent CybSim repository and create a real OpenModelica/OMPython session.

CLI:

```text
python tools/agent/cybsim_env_check.py
  [--cybsim-root PATH]
  [--run-id TEXT]
  [--log-root PATH]
  [--json-out PATH]
  [--load-package]
  [--no-load-msl]
```

Required behavior:

- resolve and report both Git repositories;
- verify `CybSim/package.mo`;
- import OMPython only during execution;
- create a real session;
- record `getVersion()` or equivalent supported OpenModelica version command;
- attempt MSL version discovery only through inspected supported APIs;
- with `--load-package`, run `loadModel(Modelica)` unless `--no-load-msl` is set, then run `loadFile(package.mo)`;
- classify missing OMPython/OMC/session as `ENVIRONMENT_ERROR`;
- classify missing or unloadable CybSim source as `SOURCE_ERROR`;
- never simulate or export FMUs.

C2 real validation should include one run with `--load-package` so OM-1 receives evidence that the package can be reached without relying on the book-local probe.

### `tools/agent/cybsim_validate_class.py`

Purpose: validate one fully qualified CybSim class through explicit stages.

CLI:

```text
python tools/agent/cybsim_validate_class.py CLASS
  [--cybsim-root PATH]
  [--run-id TEXT]
  [--stages load,exists,restriction,check,instantiate]
  [--simulate]
  [--start-time FLOAT]
  [--stop-time FLOAT]
  [--number-of-intervals INT]
  [--method TEXT]
  [--variable NAME=RESULT_NAME]
  [--json-out PATH]
```

Default stages are `load,exists,restriction,check,instantiate`. `--simulate` is opt-in and requires explicit time/grid settings plus explicit result variables. Partial classes and classes requiring unresolved `outer` context must fail simulation as `SOURCE_ERROR` or be reported as a documented partial baseline, depending on the matrix entry.

### `tools/agent/cybsim_validate_matrix.py`

Purpose: execute or compare a declared validation matrix without embedding matrix policy in Python code.

CLI:

```text
python tools/agent/cybsim_validate_matrix.py
  --matrix PATH
  --mode capture|compare
  [--baseline PATH]
  [--cybsim-root PATH]
  [--run-id TEXT]
  [--json-out PATH]
```

`capture` writes fresh fingerprints. `compare` requires `--baseline` and reports deltas against declared tolerances. The tool must not update baselines silently.

Matrix entries define:

- class path;
- required stages;
- expected class restriction when known;
- whether partial/outer standalone behavior is expected;
- optional simulation grid, solver, parameters, and variables;
- per-variable tolerances;
- expected failure classification when a standalone run is not meaningful.

Ambiguous variable mapping is a hard failure unless the matrix supplies an exact result variable name. The existing OM-1 book matrix and `om1_probe_report.json` may be imported as legacy evidence only after explicit schema adaptation.

### `tools/agent/cybsim_validate_package.py`

Purpose: validate package-level discoverability and structural consistency.

CLI:

```text
python tools/agent/cybsim_validate_package.py
  [--cybsim-root PATH]
  [--root-class CybSim]
  [--include-partials]
  [--max-classes INT]
  [--json-out PATH]
```

Required behavior:

- load the package;
- list classes under selected roots;
- classify models, packages, functions, records, partials, and unresolved classes when supported by OM commands;
- optionally run `checkModel` on a bounded class set;
- never simulate by default.

### `tools/agent/cybsim_sources_context_check.py`

Purpose: validate prompt/source-context freshness without OpenModelica.

CLI:

```text
python tools/agent/cybsim_sources_context_check.py
  [--cybsim-root PATH]
  [--bundle-dir PATH]
  [--check-package-order]
  [--json-out PATH]
```

Required behavior:

- call or reuse `scripts/build_cybsim_sources_bundles.py` behavior;
- report `package.order` diagnostics;
- report bundle manifest paths and fingerprints;
- remain static and sandbox-friendly.

## Matrix And Fingerprint Contract

The matrix JSON contract should use only the Python standard library plus existing project dependencies. A minimal entry:

```json
{
  "id": "biCmpPK",
  "class": "CybSim.UseCases.Papers.PBPK.frmRyu2022.biCmpPK",
  "stages": ["load", "exists", "check", "instantiate", "simulate"],
  "simulation": {
    "start_time": 0.0,
    "stop_time": 1.0,
    "number_of_intervals": 20,
    "method": "dassl",
    "variables": [
      {
        "source": "central.amount",
        "result": "central.amount",
        "required": true,
        "abs_tol": 1e-9,
        "rel_tol": 1e-6
      }
    ]
  }
}
```

Fingerprints must include class, stage statuses, OpenModelica version, git identities for both repositories, simulation options, result file provenance, variable samples, final values, finite/non-finite counts, and tolerance-comparison results.

## Stop Conditions

Wrappers must stop with non-zero exit when:

- PyxCybSim root cannot be resolved;
- CybSim root cannot be resolved;
- CybSim and PyxCybSim resolve to the same Git root;
- `CybSim/package.mo` is missing;
- required output path is inside CybSim;
- required OMPython/OpenModelica runtime is unavailable;
- an unsupported OM command is required for the selected stage;
- class restriction is ambiguous for a stage that requires a specific type;
- result-variable mapping is ambiguous;
- a required baseline compare file is missing;
- CybSim source files targeted by a future source-edit phase are dirty or concurrent edits are detected.

Dirty PyxCybSim files should stop implementation phases when they overlap files the phase would edit. Dirty CybSim files stop real source-validation phases only when they affect the requested validation target or when the phase contract requires a clean source baseline.

## Test Strategy

Fake-first tests must cover:

- root and Git-boundary resolution with temporary repositories;
- output path rejection inside CybSim;
- missing package and dirty status diagnostics;
- fake OM controller success/failure paths;
- JSON report shape and exit codes;
- variable ambiguity failure;
- matrix capture versus compare behavior.

Real OpenModelica validation is allowed only in the phase that requests it. C1 required static validation only.

## C2 Implementation File List

The next phase, C2, is approved to implement only:

```text
tools/agent/_cybsim_common.py
tools/agent/cybsim_env_check.py
tests/test_cybsim_env_check.py
```

No C2 implementation may edit `CybSim/**/*.mo`, `CybSim/**/package.order`, `core/models_mo/**`, FMUs, notebooks, `.modelspec`, `.experimentspec`, or generated runners.
