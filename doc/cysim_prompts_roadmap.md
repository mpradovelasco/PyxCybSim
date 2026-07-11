# CybSim Prompt and Operational-Layer Roadmap

**Canonical PyxCybSim path:** `doc/cysim_prompts_roadmap.md`  
**Artifact filename:** `cysim_prompts_roadmap.md`  
**Status:** executable planning document; it does not authorize implementation beyond the phase selected by the roadmap executor.  
**Revision purpose:** make the operational bootstrap executable before the CybSim book is mature and make the independent PyxCybSim/CybSim repository boundary explicit.  
**Date:** 2026-07-11

> Naming note: the filename retains the requested spelling `cysim_prompts_roadmap.md`. The project and content use the canonical spelling **CybSim**.

---

## 1. Purpose

This roadmap defines a controlled plan for:

1. creating the operational validation layer required for safe CybSim Modelica source work;
2. satisfying the operational prerequisites of the CybSim book roadmap gate **OM-1**;
3. maturing the CybSim prompt files after a useful first draft of the CybSim book exists.

The current prompt-system split has already introduced:

- `.github/prompts/cybsim-model-frmgen-review.prompt.md`;
- `.github/prompts/cybsim-model-frmgen-create.prompt.md`.

Those prompts correctly separate **CybSim Modelica source work** from the existing **PyxCybSim external Modelica/FMU read, execution, and binding flow**. The current creation prompt is intentionally conservative and still asks the agent to inspect `UseCases.Papers.PBPK.frmRyu2022` at use time. A later track will replace repeated rediscovery with compact, source-derived prompt knowledge.

The operational bootstrap is no longer blocked by the book draft. It may and should be executed first when another roadmap requires reproducible OpenModelica evidence.

---

## 2. Repository topology and ownership boundary

### 2.1 Three distinct roots

The physical layout is expected to be conceptually equivalent to:

```text
<PyxCybSim repository root>/
├── .git/                    # PyxCybSim Git repository
├── tools/agent/             # PyxCybSim-owned operational wrappers
├── notes/agent-runs/        # PyxCybSim-owned execution logs and evidence
├── book/                    # non-versioned PyxCybSim book
├── cybsim_book/             # non-versioned CybSim book
└── CybSim/
    ├── .git/                # independent CybSim Git repository
    ├── package.mo
    └── ...                  # CybSim Modelica sources
```

These roots have different ownership and authority:

| Root | Git status | Purpose | May contain source edits in this roadmap? |
|---|---|---|---|
| PyxCybSim root | versioned PyxCybSim repository | prompts, tools, tests, guides, logs configuration | Yes, only in the phase-authorized files |
| `CybSim/` | **independent nested Git repository** | authoritative CybSim `.mo`, `package.mo`, `package.order` sources | No during the operational bootstrap; only in a later explicitly authorized CybSim source phase |
| `cybsim_book/` | non-versioned | CybSim book and documentary knowledge | Read-only when its deferred knowledge track begins |
| `book/` | non-versioned | PyxCybSim book | Out of scope |

`CybSim/` is physically inside the PyxCybSim directory but is not part of the PyxCybSim repository merely because of that location. It must be treated as an independent repository. Do not assume it is a Git submodule unless Git metadata explicitly proves that it is one.

### 2.2 Mandatory repository checks

At the start and end of every executable phase, resolve and record both repositories independently:

```powershell
git -C <PYXCYBSIM_ROOT> rev-parse --show-toplevel
git -C <PYXCYBSIM_ROOT> branch --show-current
git -C <PYXCYBSIM_ROOT> rev-parse HEAD
git -C <PYXCYBSIM_ROOT> status --short

git -C <CYBSIM_ROOT> rev-parse --show-toplevel
git -C <CYBSIM_ROOT> branch --show-current
git -C <CYBSIM_ROOT> rev-parse HEAD
git -C <CYBSIM_ROOT> status --short
```

The agent must verify that the two `--show-toplevel` results are different and correspond to the expected roots.

Rules:

- Never infer CybSim status from `git status` executed at the PyxCybSim root.
- Never infer PyxCybSim status from a command executed inside `CybSim/`.
- Never stage, commit, reset, clean, checkout, or revert either repository unless the user explicitly requests it.
- Never discard unrelated changes in either repository.
- If a phase would edit a file already modified for an unrelated reason, stop and report the conflict.
- A clean state in one repository does not imply a clean state in the other.
- Final reports must list branch, HEAD, and relevant working-tree state for both repositories.

### 2.3 Write ownership

During phases C1-C8:

- operational tools, tests, prompt files, guides, and the roadmap belong to the **PyxCybSim repository**;
- CybSim sources are read-only;
- execution logs, temporary result files, flattened models, simulation results, and numerical fingerprints must be written outside the CybSim repository, normally below:

```text
<PYXCYBSIM_ROOT>/notes/agent-runs/YYYY-MM-DD/
```

The tools must not create logs, binaries, generated C code, result files, FMUs, temporary work directories, or baseline artifacts under `CybSim/`.

---

## 3. Architectural boundary

Two Modelica-related flows coexist but must not be merged.

### 3.1 PyxCybSim external Modelica/FMU flow

Owned primarily by:

```text
core/models_mo/
.github/prompts/flow-sim-modelica.prompt.md
```

Its purpose is to read, bind, execute, adapt, export, or bridge external Modelica/FMU results into PyxCybSim contracts.

### 3.2 CybSim source-validation flow

Owned by the future canonical wrappers under:

```text
tools/agent/cybsim_*.py
.github/prompts/cybsim-*.prompt.md
```

Its purpose is to validate CybSim Modelica source correctness, package consistency, OpenModelica compatibility, and selected simulation invariants.

Rules:

- Do not patch `core/models_mo` to compensate for invalid CybSim Modelica source.
- Do not patch CybSim `.mo` source to compensate for PyxCybSim external binding or dataset failures.
- Reuse existing low-level OpenModelica session/controller contracts only when this avoids duplication and does not change external-runtime semantics.
- Keep orchestration, logs, baseline manifests, and source-validation policy under `tools/agent/`.
- FMU export is not part of the minimum OM-1 bootstrap.

---

## 4. Source authority hierarchy

For operational work and later prompt refinement, use this order:

1. explicit user instructions for the current task;
2. live CybSim `.mo`, `package.mo`, and `package.order` sources in the independent CybSim repository;
3. real OpenModelica validation evidence produced from those saved sources;
4. fresh CybSim source bundles generated from that repository;
5. `cybsim_book/` for explanation, terminology, and design rationale;
6. current prompt files and operational guides;
7. historical documents, old FMUs, generated code, stale result files, or previous reports.

Additional rules:

- Generated artifacts and old FMUs do not prove that the current CybSim source loads, instantiates, or simulates.
- If a bundle and live source disagree, the live source wins and the bundle is stale unless explicitly treated as a frozen snapshot.
- If `cybsim_book/` and live source disagree, preserve source semantics and report the documentary discrepancy.
- Do not infer hidden classes, connectors, variables, units, solver behavior, or package entries.

---

## 5. Relationship to the CybSim book roadmap gate OM-1

The operational track in this roadmap is designed to provide the capabilities needed by OM-1. It does not itself select the scientific validation matrix for the terminology migration; that matrix remains owned by Phase 1 of the book roadmap.

| OM-1 condition | Required roadmap evidence |
|---|---|
| 1. Real OpenModelica/OMPython preflight passes | C2 |
| 2. Repeatable `loadFile`, `checkModel`, `instantiateModel`, optional `simulate` procedure | C3 |
| 3. Canonical bootstrap exists instead of opaque commands | C1-C3 |
| 4. Real pre-migration baseline for the Phase 1 matrix | C4 and C8, using the matrix supplied by the book roadmap |
| 5. Numerical fingerprints on explicit grids with tolerances | C4 |
| 6. Logs/results outside CybSim sources | repository contract plus C2-C4 |
| 7. Both repository states remain understood | C0 and every phase entry/exit contract |

OM-1 is not passed merely because unit tests for the wrappers pass. It requires a successful real-runtime run against the actual CybSim repository and the concrete validation matrix defined by the book roadmap.

---

## 6. Two-track execution strategy

### Track O — Operational bootstrap, executable now

```text
C0 -> C1 -> C2 -> C3 -> C4 -> C5 -> C6 -> C7 -> C8
```

This track is independent of `cybsim_book/` and should be executed before any CybSim API migration that requires OM-1.

### Track K — Prompt knowledge maturation, deferred

```text
C9 -> C10 -> C11 -> C12 -> C13
```

This track begins only after `cybsim_book/` contains a useful first draft. It distills knowledge into prompts and performs prompt-guided pilots.

---

## 7. Initial phase state

| Phase | State | Main dependency |
|---|---|---|
| C0. Repository topology and roadmap contract | `DONE_IN_THIS_REVISION` | Save this artifact at the canonical path |
| C1. Operational audit and design freeze | `DONE 2026-07-11` | C0 |
| C2. CybSim environment and runtime preflight | `DONE 2026-07-11` | C1 |
| C3. Focused class validation wrapper | `DONE 2026-07-11` | C2 design/test contract |
| C4. Validation matrix and numerical fingerprints | `DONE 2026-07-11` | C3 |
| C5. Package/subtree validation | `DONE 2026-07-11` | C3-C4 |
| C6. Source-bundle freshness/context checks | `READY` | C1, C5 |
| C7. Prompt and guide integration | `BLOCKED` | C2-C6 |
| C8. Real-runtime pilot and OM-1 readiness report | `BLOCKED` | C2-C7 and book-roadmap validation matrix |
| C9. Book/source knowledge extraction | `DEFERRED` | useful `cybsim_book/` draft |
| C10. Refine create prompt | `DEFERRED` | C9 |
| C11. Refine review prompt | `DEFERRED` | C9 |
| C12. Read-only prompt pilot | `DEFERRED` | C7, C10, C11 |
| C13. Controlled source-task pilot | `DEFERRED` | C8 and C12 |

Only **Phase C6** is authorized as the next implementation phase.

---

# Track O — Operational bootstrap

## Phase C0 — Repository topology and roadmap contract

### Objective

Record the independent-repository topology, the write boundaries, and the revised execution order.

### Scope

- Store this document as `doc/cysim_prompts_roadmap.md` in the PyxCybSim repository.
- Do not edit CybSim source.
- Do not implement wrappers in C0.

### Acceptance criteria

- The roadmap explicitly distinguishes the PyxCybSim Git repository, the nested independent CybSim Git repository, `cybsim_book/`, and `book/`.
- The operational track can start before the book draft exists.
- The roadmap records the correct next executable phase.

---

## Phase C1 — Audit existing tooling and freeze the operational design

### Objective

Inspect the current implementation before creating new wrappers and define the smallest non-duplicative operational architecture.

### Read-only context

PyxCybSim repository:

- `.github/copilot-instructions.md`;
- `.github/prompts/cybsim-model-frmgen-review.prompt.md`;
- `.github/prompts/cybsim-model-frmgen-create.prompt.md`;
- `.github/prompts/flow-sim-modelica.prompt.md`;
- `doc/guia_operativa_agentes_pyxcybsim.md`;
- `doc/guia_prompt_files_copilot_codex.md`;
- `scripts/build_cybsim_sources_bundles.py`;
- `scripts/cybsim_list_models.py`;
- `tools/agent/_common.py`;
- `tools/agent/preflight_runtime.py`;
- relevant `core/models_mo/om_session.py`, `om_runtime.py`, configuration, and tests;
- the tests and pytest marker definitions relevant to Modelica and sandbox execution.

Independent CybSim repository:

- root `package.mo`;
- representative `package.order` files;
- read-only source paths needed to understand load and validation behavior.

### Required analysis

1. Resolve both Git roots and record branch, HEAD, and status separately.
2. Identify which OpenModelica operations already have reusable typed/controller support.
3. Identify what `preflight_runtime.py modelica` actually proves and what it does not prove.
4. Determine how working directories and logs can be forced outside the CybSim repository.
5. Define the CLI and result/report contracts for:
   - `tools/agent/cybsim_env_check.py`;
   - `tools/agent/cybsim_validate_class.py`;
   - `tools/agent/cybsim_validate_matrix.py`;
   - `tools/agent/cybsim_validate_package.py`;
   - `tools/agent/cybsim_sources_context_check.py`.
6. Decide whether shared private helpers belong in:
   - `tools/agent/_cybsim_common.py`; or
   - an existing neutral `tools/agent` helper.
7. Define fake-first test seams without creating a second OpenModelica runtime implementation.
8. Define a JSON schema or documented JSON contract for validation matrices and fingerprint reports, using only existing dependencies.
9. Define exact stop conditions for missing runtime, dirty target files, unsupported OpenModelica commands, and ambiguous class types.
10. Update this roadmap with the final file list and a complete executable prompt for C2.

### Editable files

- `doc/cysim_operational_layer_design.md`;
- `doc/cysim_prompts_roadmap.md`, only for status, decisions, and the C2 handoff.

### Prohibited edits

- `CybSim/**/*.mo`;
- `CybSim/**/package.order`;
- `core/models_mo/**`, unless the audit proves a small shared defect and a separate phase is proposed rather than implemented;
- FMUs, notebooks, `.modelspec`, `.experimentspec`, or generated runners.

### Validation

Static only:

```powershell
git -C <PYXCYBSIM_ROOT> diff --check
rg -n "cybsim_env_check|cybsim_validate_class|cybsim_validate_matrix|cybsim_validate_package|cybsim_sources_context_check|independent.*repository" doc/cysim_operational_layer_design.md doc/cysim_prompts_roadmap.md
```

No real OpenModelica evidence is required in C1.

### Acceptance criteria

- The design distinguishes source validation from external execution.
- Every proposed wrapper has a bounded CLI and output contract.
- Logs and generated runtime files are guaranteed to remain outside `CybSim/`.
- Both repository states are recorded.
- No CybSim source or runtime implementation is changed.
- A ready-to-run C2 prompt is embedded in the roadmap.

### C1 execution result

C1 produced the design-freeze artifact:

```text
doc/cysim_operational_layer_design.md
```

Decisions frozen for implementation:

- CybSim source-validation wrappers belong under `tools/agent/`.
- Shared CybSim-specific policy belongs in `tools/agent/_cybsim_common.py`.
- Existing `core.models_mo.om_session.OMSessionController` is the only approved real OpenModelica communication seam.
- `core/models_mo/om_runtime.py` remains the external PyxCybSim runtime adapter and is not the source-validation orchestrator.
- `tools/agent/preflight_runtime.py modelica` remains an environment preflight and does not satisfy CybSim package reachability.
- Canonical tools must write logs, working directories, reports, generated files, and fingerprints outside `CybSim/`, normally under `notes/agent-runs/YYYY-MM-DD/<run-id>/`.
- The existing `CybSim_book/source_audit/om1_probe.py` baseline is valid pre-migration evidence, but remains book-local and non-canonical.
- Matrix capture and matrix comparison must be separate modes; baseline files must not be updated silently.
- Ambiguous result-variable mapping is a hard failure unless an explicit mapping is supplied.

C2 may edit only:

```text
tools/agent/_cybsim_common.py
tools/agent/cybsim_env_check.py
tests/test_cybsim_env_check.py
doc/cysim_prompts_roadmap.md
```

No C2 work may edit `CybSim/**/*.mo`, `CybSim/**/package.order`, `core/models_mo/**`, FMUs, notebooks, `.modelspec`, `.experimentspec`, or generated runners.

---

## Phase C2 — Implement CybSim environment and real-runtime preflight

### Objective

Create a canonical preflight that proves the environment can reach the independent CybSim repository and create a real OpenModelica/OMPython session.

### Candidate files

```text
tools/agent/cybsim_env_check.py
tools/agent/_cybsim_common.py
tests/test_cybsim_env_check.py
```

### Required behavior

The wrapper must:

- resolve the PyxCybSim and CybSim roots independently;
- accept an explicit `--cybsim-root` and support the existing `CYBSIM_LIB` convention where appropriate;
- verify that the resolved CybSim root is a different Git root from PyxCybSim;
- verify `CybSim/package.mo`;
- report both repository branch/HEAD/status without modifying either;
- check OMPython import and real session creation;
- report OpenModelica version;
- report MSL version when it can be obtained through an inspected, supported API; otherwise report it as unavailable rather than inventing it;
- create its working and log directories below `notes/agent-runs/YYYY-MM-DD/`;
- support a `--load-package` minimal real load probe approved by C1;
- distinguish `PASS`, `SKIP/UNAVAILABLE`, `ENVIRONMENT_ERROR`, and `SOURCE_ERROR`;
- write a structured JSON report and a human-readable log;
- return a non-zero exit code on a required preflight failure.

It must not:

- edit CybSim source;
- simulate a model;
- export an FMU;
- write into `CybSim/`;
- change `core/models_mo` external behavior.

### Validation

Fake-first/sandbox tests:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_cybsim_env_check.py
```

Real preflight:

```powershell
conda run --no-capture-output -n om_env python tools/agent/cybsim_env_check.py --cybsim-root <CYBSIM_ROOT> --load-package
```

### Acceptance criteria

- Fake-first tests validate path, Git-boundary, command, diagnostic, and logging behavior.
- A real run records the actual OpenModelica version and runtime status.
- No output is created inside the CybSim repository.
- The result is sufficient to satisfy OM-1 condition 1 when it passes in the validation environment.

### C2 execution result

C2 implemented the canonical CybSim environment preflight:

```text
tools/agent/_cybsim_common.py
tools/agent/cybsim_env_check.py
tests/test_cybsim_env_check.py
```

Implemented contracts:

- independent PyxCybSim and CybSim root resolution;
- separate Git branch, HEAD, and `status --short --untracked-files=all` reporting for both repositories;
- `CybSim/package.mo` verification;
- output/run/work/log/report placement below `notes/agent-runs/YYYY-MM-DD/<run-id>/`;
- path-safety rejection for logs/reports inside the independent CybSim repository;
- lazy OMPython/OpenModelica session creation through `core.models_mo.om_session.OMSessionController`;
- OpenModelica `getVersion()` capture;
- best-effort MSL version capture, reported as unavailable instead of invented when `getVersion(Modelica)` returns no value;
- optional `--load-package` probe executing `loadModel(Modelica)` and `loadFile(CybSim/package.mo)`;
- structured JSON and human-readable log output.

Validation evidence:

```text
conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"
PASS

conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_cybsim_env_check.py
PASS
Log: notes/agent-runs/2026-07-11/pytest_sandbox_tests_test_cybsim_env_check.py_125348.log

conda run --no-capture-output -n om_env python tools/agent/cybsim_env_check.py --cybsim-root CybSim --load-package
PASS
JSON: notes/agent-runs/2026-07-11/cybsim_env_check_125456/cybsim_env_check_report.json
Log: notes/agent-runs/2026-07-11/cybsim_env_check_125456/cybsim_env_check.log
OpenModelica: OpenModelica v1.28.0-dev-125-g80b997969f (64-bit)
MSL version: unavailable through getVersion(Modelica); loadModel(Modelica) PASS
loadFile(CybSim/package.mo): PASS
```

C2 does not complete OM-1 by itself. OM-1 remains incomplete until C8 issues a real-runtime readiness report.

---

## Phase C3 — Implement focused CybSim class validation

### Objective

Create a canonical wrapper for structural and optional runtime validation of one fully qualified CybSim class.

### Candidate files

```text
tools/agent/cybsim_validate_class.py
tests/test_cybsim_validate_class.py
```

### Required operations

For a requested class, support explicit stages:

1. load the Modelica Standard Library when required and available;
2. `loadFile` on the actual CybSim `package.mo`;
3. verify class existence and class restriction/type;
4. `checkModel`;
5. `instantiateModel` or the inspected equivalent flattening operation;
6. `simulate` only when explicitly requested and appropriate for the class.

The CLI must make the requested stage explicit, for example through reviewed options equivalent to:

```text
--check
--instantiate
--simulate
```

The exact CLI is frozen in C1 and must not be invented during implementation.

### Simulation contract

Simulation is opt-in. When enabled, the request must explicitly define:

- class path;
- start and stop time;
- output grid through supported OpenModelica options;
- solver/method only when deliberately selected;
- parameter or start-value overrides;
- selected result variables;
- output directory under `notes/agent-runs/YYYY-MM-DD/`;
- result-file retention policy.

The wrapper must capture:

- commands/expressions sent;
- parsed and raw diagnostics as appropriate;
- OpenModelica and MSL versions;
- CybSim commit;
- exit code;
- working directory;
- result-file path and ownership;
- whether each stage passed, failed, or was skipped.

### Scope limits

- No source editing.
- No automatic FMU export.
- No hidden fallback from a failed stage to a weaker stage.
- No simulation of partial, package, function, connector, record, or otherwise non-simulable classes.
- No claim of successful instantiation or simulation from fake evidence.
- Warnings remain visible and their fatality policy must be explicit.

### Validation

Fake-first:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_cybsim_validate_class.py
```

Real-runtime smoke, after C2 passes:

```powershell
conda run --no-capture-output -n om_env python tools/agent/cybsim_validate_class.py <CLASS_PATH> --check --instantiate
```

Optional simulation smoke on a class approved in C1:

```powershell
conda run --no-capture-output -n om_env python tools/agent/cybsim_validate_class.py <SIMULABLE_CLASS_PATH> --simulate <EXPLICIT_OPTIONS>
```

### Acceptance criteria

- `loadFile`, `checkModel`, flattening/instantiation, and optional simulation are reproducible.
- Fake-first and real-runtime evidence are clearly separated.
- All runtime outputs are outside CybSim.
- The wrapper is sufficient for OM-1 condition 2.

### C3 execution result, 2026-07-11

Implemented contracts:

- canonical wrapper `tools/agent/cybsim_validate_class.py`;
- fake-first coverage in `tests/test_cybsim_validate_class.py`;
- lazy OMPython import and real session creation through `core.models_mo.om_session.OMSessionController`;
- independent PyxCybSim/CybSim root and Git identity reporting;
- `CybSim/package.mo` verification;
- safe output placement below `notes/agent-runs/YYYY-MM-DD/<run-id>/`;
- explicit stages `load`, `exists`, `restriction`, `check`, and `instantiate`;
- opt-in `--simulate` guarded by explicit time grid and variables;
- simulation refusal for partial or non-simulable class restrictions;
- structured command, diagnostic, artifact, status, and exit-code reporting.

Validation evidence:

```text
conda run --no-capture-output -n om_env python -c "import pathlib, core.models_mo.om_session as om; print(pathlib.Path(om.__file__).resolve())"
PASS
Origin: C:\DESARROLLOYDATOS\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\core\models_mo\om_session.py

conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_cybsim_validate_class.py
PASS
Log: notes/agent-runs/2026-07-11/pytest_sandbox_tests_test_cybsim_validate_class.py_131137.log

conda run --no-capture-output -n om_env python tools/agent/cybsim_validate_class.py CybSim.UseCases.Papers.PBPK.frmRyu2022.biCmpPK --cybsim-root CybSim --stages 'load,exists,restriction,check,instantiate'
SOURCE_ERROR
JSON: notes/agent-runs/2026-07-11/cybsim_validate_class_131259/cybsim_validate_class_report.json
Log: notes/agent-runs/2026-07-11/cybsim_validate_class_131259/cybsim_validate_class.log
Diagnostic: CLASS_NOT_FOUND after loadFile PASS; source inspection found biCmpPK under CybSim.Test.PKmetricsOne, not under CybSim.UseCases.Papers.PBPK.frmRyu2022.

conda run --no-capture-output -n om_env python tools/agent/cybsim_validate_class.py CybSim.Test.PKmetricsOne.biCmpPK --cybsim-root CybSim --stages 'load,exists,restriction,check,instantiate'
PASS
JSON: notes/agent-runs/2026-07-11/cybsim_validate_class_131426/cybsim_validate_class_report.json
Log: notes/agent-runs/2026-07-11/cybsim_validate_class_131426/cybsim_validate_class.log
OpenModelica: OpenModelica v1.28.0-dev-125-g80b997969f (64-bit)

git -C . diff --check
PASS
```

Real simulation was intentionally skipped in C3 because no explicit variables, grid, solver policy, or tolerances were authorized. That remains a C4 responsibility. The existing OM-1 book baseline was treated as read-only evidence and was not regenerated or overwritten.

---

## Phase C4 — Implement validation matrices and numerical fingerprints

### Objective

Support a repeatable multi-class baseline with explicit simulation grids, selected variables, tolerances, and before/after comparison.

### Candidate files

```text
tools/agent/cybsim_validate_matrix.py
tests/test_cybsim_validate_matrix.py
doc/cybsim_validation_matrix_schema.md
```

A concrete migration matrix may later be stored in a user-approved PyxCybSim path such as:

```text
doc/cybsim_om_validation_matrix.json
```

The operational tool must not hardcode the terminology-migration matrix.

### Matrix contract

Each entry must identify:

- fully qualified CybSim class;
- required stages: load/check/instantiate/simulate;
- explicit simulation interval and grid when simulation is required;
- deliberate solver settings, or an explicit decision to use recorded defaults;
- parameter/start-value overrides;
- selected fingerprint variables using exact Modelica result names;
- unit provenance when known;
- absolute and relative tolerances;
- required/optional classification;
- rationale for inclusion.

### Fingerprint contract

For each simulated class, record:

- PyxCybSim repository HEAD and status summary;
- CybSim repository HEAD and status summary;
- CybSim source root and `package.mo`;
- OpenModelica and MSL versions;
- exact class and simulation request;
- explicit time samples;
- selected variable values at those samples;
- result-file provenance;
- tolerances;
- deterministic JSON serialization;
- pass/fail/skip state;
- errors and warnings.

The tool must support:

- **baseline capture** before a migration;
- **comparison** against an approved baseline after a migration;
- clear failure when variables disappear, grids differ unexpectedly, values are non-finite, or tolerances are exceeded;
- deliberate baseline replacement only with an explicit overwrite/update option.

### Outputs

All outputs must be below the PyxCybSim evidence tree, for example:

```text
notes/agent-runs/YYYY-MM-DD/cybsim-validation/<run-id>/
```

No baseline or result artifact may be written under `CybSim/`.

### Validation

Fake-first tests must cover:

- matrix parsing;
- required fields;
- path safety;
- aggregation of class reports;
- fingerprint serialization;
- tolerance comparison;
- missing variables;
- incompatible grids;
- protected baseline overwrite.

Real execution is performed only after C2 and C3 pass.

### Acceptance criteria

- The tool can consume the matrix selected by the book-roadmap Phase 1.
- It can capture a real pre-migration baseline.
- It can compare a later run against that baseline.
- It supplies the capabilities needed for OM-1 conditions 4 and 5.

### C4 execution result, 2026-07-11

Implemented contracts:

- matrix schema documentation in `doc/cybsim_validation_matrix_schema.md`;
- canonical matrix wrapper `tools/agent/cybsim_validate_matrix.py`;
- fake-first coverage in `tests/test_cybsim_validate_matrix.py`;
- structured JSON matrix parsing with required field validation;
- explicit simulation grid, solver-policy, variable, tolerance, required/optional, and rationale checks;
- C3 class-validation reuse for structural stages;
- opt-in simulation/fingerprint capture only for explicit matrix entries;
- deterministic baseline capture JSON with overwrite protection;
- compare mode with missing-variable, incompatible-grid, non-finite-value, and tolerance-exceeded diagnostics;
- output path safety for reports and baselines outside the independent CybSim repository.

Validation evidence:

```text
conda run --no-capture-output -n om_env python -m py_compile tools/agent/cybsim_validate_matrix.py tests/test_cybsim_validate_matrix.py
PASS

conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_cybsim_validate_matrix.py
PASS
Log: notes/agent-runs/2026-07-11/pytest_sandbox_tests_test_cybsim_validate_matrix.py_133040.log
```

Real matrix capture was not executed in C4 because no approved PyxCybSim-side matrix such as `doc/cybsim_om_validation_matrix.json` exists yet. The book-local OM-1 baseline was read only as context and was not converted, regenerated, overwritten, or promoted to an approved matrix. OM-1 remains incomplete until a later phase supplies or selects the explicit matrix and C8 produces the readiness report.

---

## Phase C5 — Implement bounded package/subtree validation

### Objective

Validate a selected CybSim package subtree without simulating the entire library.

### Candidate files

```text
tools/agent/cybsim_validate_package.py
tests/test_cybsim_validate_package.py
```

### Required behavior

Given a package path, the tool should:

- load the actual CybSim package;
- discover classes using inspected OpenModelica APIs or existing project helpers;
- classify class restrictions and partial status;
- select only eligible classes for requested validation stages;
- apply configurable class-count and time limits;
- run focused class validation through shared contracts, not duplicated logic;
- report every validated, skipped, and failed class;
- avoid simulation unless an explicit matrix/request selects classes for it.

### Acceptance criteria

- Validation is bounded and reproducible.
- Partial and non-simulable classes are not treated as failures merely for being non-simulable.
- Package results reuse C3 report contracts.
- Outputs remain outside CybSim.

### C5 execution result, 2026-07-11

Implemented contracts:

- canonical bounded package/subtree wrapper `tools/agent/cybsim_validate_package.py`;
- fake-first coverage in `tests/test_cybsim_validate_package.py`;
- independent PyxCybSim/CybSim root and Git identity reporting through `_cybsim_common`;
- `CybSim/package.mo` verification and OpenModelica runtime reuse through `core.models_mo.om_session.OMSessionController`;
- lazy OMPython import, only during real execution;
- package/root discovery through inspected OM helper `list_classes`;
- class restriction and partial-status classification;
- configurable `--max-classes` and `--time-limit-seconds`;
- deterministic bounded selection;
- per-class C3 wrapper reuse for `load`, `exists`, `restriction`, `check`, and `instantiate`;
- explicit `VALIDATED`, `SKIPPED`, and `FAILED` class entries;
- partial and non-model classes skipped rather than failed merely for being non-simulable;
- no simulation path in the package wrapper;
- output path safety outside the independent CybSim repository.

Validation evidence:

```text
conda run --no-capture-output -n om_env python -m py_compile tools/agent/cybsim_validate_package.py tests/test_cybsim_validate_package.py
PASS

conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_cybsim_validate_package.py
PASS
Log: notes/agent-runs/2026-07-11/pytest_sandbox_tests_test_cybsim_validate_package.py_134930.log

conda run --no-capture-output -n om_env python tools/agent/cybsim_validate_package.py CybSim.Test.PKmetricsOne --cybsim-root CybSim --roots CybSim.Test.PKmetricsOne --stages 'load,exists,restriction,check,instantiate' --max-classes 3 --run-id c5_pkmetricsone_structural_max3
PASS
JSON: notes/agent-runs/2026-07-11/c5_pkmetricsone_structural_max3/cybsim_validate_package_report.json
Log: notes/agent-runs/2026-07-11/c5_pkmetricsone_structural_max3/cybsim_validate_package.log
OpenModelica: OpenModelica v1.28.0-dev-125-g80b997969f (64-bit)
Summary: discovered=6, validated=2, skipped=4, failed=0
Validated: CybSim.Test.PKmetricsOne.analyticBiCmp; CybSim.Test.PKmetricsOne.biCmpPK
Skipped: package root as package_not_model; remaining classes due max_classes_limit

git diff --check
PASS
```

No CybSim source, `package.order`, FMU, notebook, matrix, or book-local baseline artifact was modified. Real evidence is structural OpenModelica runtime evidence only; no simulation variables, grids, tolerances, fingerprints, or OM-1 readiness status were invented. OM-1 remains incomplete until C8 maps real evidence to all gate conditions.

---

## Phase C6 — Implement CybSim source-bundle freshness and context checks

### Objective

Prevent prompt and review tasks from silently relying on stale CybSim bundles.

### Candidate files

```text
tools/agent/cybsim_sources_context_check.py
tests/test_cybsim_sources_context_check.py
```

or a carefully designed extension to:

```text
scripts/build_cybsim_sources_bundles.py
```

### Required behavior

The tool should:

- resolve the independent CybSim Git HEAD;
- inspect the bundle manifest and recorded source provenance;
- report `CURRENT`, `STALE`, `MISSING`, or `UNVERIFIABLE`;
- optionally call the existing bundle builder through its real supported CLI;
- never invent `--check` or other unsupported options;
- never modify CybSim source;
- identify whether prompt context came from live source, a current bundle, or a stale snapshot.

### Acceptance criteria

- Bundle freshness is tied to source provenance, not merely timestamps when stronger evidence exists.
- Bundle output remains a derived PyxCybSim artifact.
- The tool reports rather than hides uncertainty.

---

## Phase C7 — Connect the operational layer to prompts and guides

### Objective

Replace generic or improvised validation advice with references to actual canonical wrappers.

### Editable files

- `.github/prompts/cybsim-model-frmgen-review.prompt.md`;
- `.github/prompts/cybsim-model-frmgen-create.prompt.md`;
- `doc/guia_prompt_files_copilot_codex.md`;
- `doc/guia_operativa_agentes_pyxcybsim.md`;
- `.github/copilot-instructions.md`, only if a compact global command rule is genuinely required;
- focused prompt-assembly tests if needed.

### Required content

Document:

- independent PyxCybSim/CybSim repositories;
- separate Git status and provenance requirements;
- static source review mode;
- source-context freshness mode;
- real environment preflight;
- focused class check/instantiate/simulate mode;
- validation-matrix and fingerprint mode;
- package/subtree mode;
- logs outside CybSim;
- stop conditions for missing runtime or dirty target files.

### Acceptance criteria

- Prompt files reference tools that exist.
- No prompt suggests opaque ad hoc OpenModelica command chains.
- The PyxCybSim external runtime boundary remains explicit.
- Prompt assembly tests pass when relevant.

---

## Phase C8 — Real-runtime pilot and OM-1 readiness report

### Objective

Exercise the complete operational layer against the actual independent CybSim repository and determine whether OM-1 can be passed.

### Preconditions

- C2-C7 are complete.
- OpenModelica/OMPython preflight passes.
- The book-roadmap Phase 1 has defined and approved the concrete validation matrix, selected variables, grids, and tolerances.
- Both repositories have understood working-tree states.
- No unrelated changes affect the matrix classes or operational files.

### Required execution

1. Run the real environment preflight.
2. Capture repository provenance for both repositories.
3. Run the matrix through load/check/instantiate stages.
4. Simulate only the classes marked simulable.
5. Capture numerical fingerprints.
6. Store logs and results outside CybSim.
7. Produce an OM-1 readiness report mapping evidence to all seven gate conditions.

### Deliverable

```text
notes/agent-runs/YYYY-MM-DD/<run-id>/cybsim_om1_readiness_report.md
```

A concise versioned summary may be added to `doc/` only if the user explicitly wants persistent project documentation.

### Acceptance criteria

- Every OM-1 condition is marked `PASS`, `FAIL`, or `BLOCKED`, with evidence paths.
- Fake-first tests are not presented as real-runtime proof.
- The CybSim commit and exact runtime versions are recorded.
- A failure leaves the gate closed and identifies the failure layer.
- No source file in CybSim is modified.

---

# Track K — Deferred prompt knowledge maturation

## Phase C9 — Extract frame-generation knowledge after the book draft exists

### Objective

Use the first coherent `cybsim_book/` draft plus current CybSim source to produce a maintainable, source-derived frame-pattern report.

### Preconditions

- `cybsim_book/` exists and contains a useful explanation of architecture, frame models, PBPK composition, and `frmRyu2022`.
- C6 can establish the freshness of any source bundle used.
- Live CybSim source is available.

### Deliverable

```text
doc/cybsim_prompt_knowledge_frmgen.md
```

### Required content

- `frmRyu2022` package organization;
- frame-level declarations;
- `livingStructures`;
- `fullMod`, `lumpedMod`, `singlePK`, and application models;
- protected desk/helper classes;
- inheritance and interface patterns;
- `package.order`;
- mandatory versus optional elements;
- Ryu2022-specific elements that must not be generalized;
- source/book discrepancies.

### Acceptance criteria

- Stable architecture is separated from paper-specific science.
- Live source remains authoritative.
- No CybSim source is edited.

---

## Phase C10 — Refine the creation prompt

### Objective

Replace the dominant “reanalyze `frmRyu2022` every time” instruction with a distilled, source-derived default pattern while retaining source verification.

### Editable files

- `.github/prompts/cybsim-model-frmgen-create.prompt.md`;
- optionally the prompt-selection guide.

### Acceptance criteria

- The prompt contains compact usable frame knowledge.
- Source verification is required for live edits, uncovered details, stale-context risk, or source/book disagreement.
- No scientific constants, equations, or class contracts are invented.
- The prompt remains a CybSim source prompt, not an external PyxCybSim runtime prompt.

---

## Phase C11 — Refine the review prompt

### Objective

Add a general frame-review checklist derived from C9 without forcing all CybSim models to match Ryu2022.

### Acceptance criteria

- The prompt can detect package/frame inconsistencies with less rediscovery.
- It remains applicable to other frame-like models.
- It uses the canonical operational wrappers from C7.

---

## Phase C12 — Read-only prompt pilot

### Objective

Review a selected frame-based package with the matured prompts and operational tools without editing source.

### Candidate

```text
CybSim.UseCases.Papers.PBPK.frmRyu2022
```

### Acceptance criteria

- Source, prompt knowledge, bundle context, and runtime evidence are distinguished.
- Repository provenance is reported separately.
- No source is edited.

---

## Phase C13 — Controlled CybSim source-task pilot

### Objective

Use the matured prompt and operational layer for one small, explicitly authorized CybSim source task.

### Preconditions

- C8 has established the required real-runtime capability.
- The user provides all scientific content required by the task.
- Editable CybSim files are explicitly listed.
- The independent CybSim repository status is understood.
- Before/after validation is defined.

### Candidate tasks

- annotation/documentation-only correction;
- minimal frame skeleton with no invented scientific constants;
- small user-specified variant with explicit equations, parameters, and units.

### Acceptance criteria

- Only the CybSim repository files authorized by the task are edited.
- PyxCybSim tools and runtime code are not patched to hide source failures.
- Package and `package.order` changes are correct.
- Real before/after evidence is produced outside CybSim.

---

## 8. Next executable task: Phase C6

Use:

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1
```

Recommended agent prompt:

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/action-execute-roadmap-phases.prompt.md
- doc/cysim_prompts_roadmap.md
- doc/cysim_operational_layer_design.md
- doc/guia_operativa_agentes_pyxcybsim.md
- doc/guia_prompt_files_copilot_codex.md

Task:
Execute Phase C6 of doc/cysim_prompts_roadmap.md only.

Important repository topology:
- The PyxCybSim repository is the outer repository and owns doc/, tools/agent/, tests/, prompts, and notes/agent-runs/.
- CybSim/ is physically nested inside PyxCybSim but is an independent Git repository with its own branch, HEAD, status, and source authority.
- cybsim_book/ and book/ are separate non-versioned book trees. They may be read for OM-1 context, but Phase C6 must not overwrite book-local baseline evidence.

Resolve and record both Git roots independently. Do not stage, commit, reset, clean, revert, or discard changes in either repository.

Implement the CybSim source-bundle freshness and context-check wrapper approved by Phase C6. This phase is about prompt/source context provenance, not Modelica execution. Do not create a second OpenModelica runtime and do not import OMPython.

State from C3-C5:
- `tools/agent/cybsim_validate_class.py` exists and passed fake-first validation.
- Real structural validation of `CybSim.Test.PKmetricsOne.biCmpPK` passed with OpenModelica `v1.28.0-dev-125-g80b997969f`.
- The C3 prompt's literal class `CybSim.UseCases.Papers.PBPK.frmRyu2022.biCmpPK` produced `CLASS_NOT_FOUND`; source inspection found `biCmpPK` under `CybSim.Test.PKmetricsOne`.
- `tools/agent/cybsim_validate_matrix.py`, `tests/test_cybsim_validate_matrix.py`, and `doc/cybsim_validation_matrix_schema.md` exist and passed fake-first validation.
- Real matrix simulation capture remains blocked until an approved PyxCybSim-side matrix is selected.
- `tools/agent/cybsim_validate_package.py` and `tests/test_cybsim_validate_package.py` exist and passed fake-first validation.
- Real C5 package validation of `CybSim.Test.PKmetricsOne` passed with report `notes/agent-runs/2026-07-11/c5_pkmetricsone_structural_max3/cybsim_validate_package_report.json`, validating `CybSim.Test.PKmetricsOne.analyticBiCmp` and `CybSim.Test.PKmetricsOne.biCmpPK` structurally and skipping non-selected/non-model classes explicitly.

Allowed editable files:
- tools/agent/cybsim_sources_context_check.py
- tests/test_cybsim_sources_context_check.py
- scripts/build_cybsim_sources_bundles.py, only if inspection proves a minimal extension is safer than a new wrapper, and only using its real supported CLI/contract
- doc/cysim_prompts_roadmap.md, only for C6 status and C7 handoff
- CybSim_book/plan_libro_cybsim.md, only as needed to preserve synchronized gate state

Read-only context to inspect before editing:
- scripts/build_cybsim_sources_bundles.py
- any existing source-bundle manifest or bundle output discovered with `rg`/`rg --files`
- doc/cysim_operational_layer_design.md
- tools/agent/_cybsim_common.py
- current prompt files only as needed to understand where CybSim source bundles are referenced

Required implementation:
- create `tools/agent/cybsim_sources_context_check.py` or a carefully justified minimal extension to `scripts/build_cybsim_sources_bundles.py`;
- provide a reviewed CLI equivalent to:
  `python tools/agent/cybsim_sources_context_check.py [--cybsim-root PATH] [--bundle-dir PATH] [--manifest PATH] [--build-if-missing] [--run-id TEXT] [--json-out PATH]`;
- resolve and report the PyxCybSim and CybSim Git repositories independently;
- verify that the resolved CybSim root is a different Git root from PyxCybSim;
- create all logs, working directories, JSON reports, and any artifacts below `notes/agent-runs/YYYY-MM-DD/<run-id>/`;
- reject any output path inside the independent CybSim repository;
- resolve the independent CybSim Git HEAD and status;
- inspect the bundle manifest and recorded source provenance when a manifest exists;
- report freshness as `CURRENT`, `STALE`, `MISSING`, or `UNVERIFIABLE`;
- identify whether prompt context came from live source, a current bundle, a stale bundle, a missing bundle, or an unverifiable snapshot;
- optionally call the existing bundle builder only through its inspected and supported CLI;
- never invent `--check` or other unsupported options for the bundle builder;
- never modify CybSim source;
- keep bundle output as a derived PyxCybSim artifact;
- avoid OpenModelica, FMU export, simulation, matrix capture, or numerical fingerprints in C6;
- distinguish `PASS`, `SKIP_UNAVAILABLE`, `ENVIRONMENT_ERROR`, `SOURCE_ERROR`, `TOOL_ERROR`, and `INTERNAL_ERROR`;
- return non-zero on stale required context, invalid provenance, unsafe paths, or builder failure.

Do not modify CybSim .mo files or package.order.
Do not modify core/models_mo external behavior.
Do not export an FMU.
Do not implement C7, C8, or any later Track O phase in this run.
Do not overwrite existing OM-1 baseline artifacts.
Do not invent simulation variables, grids, tolerances, scientific expectations, source provenance, bundle manifests, or unsupported builder behavior.

Fake-first validation:
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_cybsim_sources_context_check.py

Real/static context validation:
- Run the context-check wrapper against the current independent CybSim repository and any existing bundle directory/manifest discovered by inspection.
- If no bundle manifest exists, report `MISSING` or `UNVERIFIABLE` explicitly rather than fabricating provenance.
- If `--build-if-missing` is implemented, exercise it only if the existing builder CLI supports the needed behavior and the output remains in PyxCybSim.

Static validation:
git -C <PYXCYBSIM_ROOT> diff --check

If a validation command fails due Windows sandbox or permission restrictions, retry the same command with Codex managed escalation before treating it as a project-code failure.

At the end:
- report PyxCybSim branch, HEAD, and relevant status;
- report CybSim branch, HEAD, and relevant status separately;
- list inspected and changed files;
- report fake-first, static, and any real/static context-check validation with exact commands, working directories, exit codes, and report/log paths;
- state whether evidence is fake-first, static, real repository-provenance evidence, skipped, or blocked;
- provide exact commands, exit codes, and log paths if any;
- update the roadmap with C6 status and the complete executable prompt for Phase C7;
- keep book-roadmap Phase 2 BLOCKED;
- do not mark OM-1 PASS merely because C6 completes;
- stop after Phase C6 and request explicit user confirmation before C7;
- finish with these exact status lines:
  `Next executable phase: Track O Phase C7`
  `Book roadmap Phase 2: BLOCKED`
```

---

## 9. Validation and reporting policy

Every implementation phase must report:

- PyxCybSim root, branch, HEAD, and relevant status;
- CybSim root, branch, HEAD, and relevant status;
- files inspected;
- files changed, grouped by repository;
- commands and exit codes;
- log and report paths;
- static, fake-first, or real-runtime evidence classification;
- runtime versions when relevant;
- skipped operations and reasons;
- next phase and its status.

A phase is not accepted when:

- repository identity is ambiguous;
- output is written inside CybSim unexpectedly;
- a wrapper claims real validation from mocks;
- a source error is hidden as an environment skip;
- an environment problem is converted into a source edit;
- an unrelated dirty target file is overwritten;
- unsupported OpenModelica commands are guessed rather than inspected;
- the agent crosses from one repository into the other without explicit authorization.

---

## 10. Non-goals

This roadmap does not authorize the agent to:

- edit CybSim `.mo` source during C0-C12;
- commit either repository;
- treat `CybSim/` as part of the outer Git repository;
- change PyxCybSim external runtime behavior;
- change `.experimentspec` or `.modelspec`;
- create or update FMUs as part of OM-1 bootstrap;
- modify notebooks;
- use `book/` for the CybSim book;
- require `cybsim_book/` before implementing the operational layer;
- invent scientific validation variables, grids, or tolerances before the book roadmap defines them.

---

## 11. Summary

The revised order is:

```text
Operational track now:
C0 repository contract
-> C1 tooling audit/design
-> C2 real environment preflight
-> C3 focused class validation
-> C4 validation matrix and fingerprints
-> C5 bounded package validation
-> C6 bundle freshness
-> C7 prompt/guide integration
-> C8 real pilot and OM-1 readiness

Deferred knowledge track:
C9 book/source extraction
-> C10/C11 prompt refinement
-> C12/C13 pilots
```

The key invariant is:

> PyxCybSim and CybSim are separate Git repositories even though `CybSim/` is physically nested under the PyxCybSim directory. Operational wrappers and evidence belong to PyxCybSim; authoritative Modelica sources belong to the independent CybSim repository; non-versioned book trees belong to neither Git history unless the user later changes that policy.
