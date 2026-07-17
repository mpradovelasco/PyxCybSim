# CybSim Prompt and Operational-Layer Roadmap

**Canonical PyxCybSim path:** `doc/cysim_prompts_roadmap.md`  
**Artifact filename:** `cysim_prompts_roadmap.md`  
**Status:** executable planning document; it does not authorize implementation beyond the phase selected by the roadmap executor.  
**Revision purpose:** preserve the completed operational bootstrap and define the post-book lifecycle tooling, expanded CybSim prompt system, and developer guide required to keep source, declared architecture, validation campaigns, tutorials, and documentation synchronized.  
**Date:** 2026-07-16

> Naming note: the filename retains the requested spelling `cysim_prompts_roadmap.md`. The project and content use the canonical spelling **CybSim**.

---

## 1. Purpose

This roadmap defines a controlled plan for:

1. creating the operational validation layer required for safe CybSim Modelica source work;
2. satisfying the operational prerequisites of the CybSim book roadmap gate **OM-1**;
3. maturing the CybSim prompt files after the completed CybSim book exists;
4. implementing a permanent post-book maintenance methodology that synchronizes CybSim source, the frame manifest, validation campaigns, tutorials, and documentation;
5. creating a CybSim developer guide grounded in the final architecture, operational contracts, and prompt system.

The current prompt-system split has already introduced:

- `.github/prompts/cybsim-model-frmgen-review.prompt.md`;
- `.github/prompts/cybsim-model-frmgen-create.prompt.md`.

Those prompts correctly separate **CybSim Modelica source work** from the existing **PyxCybSim external Modelica/FMU read, execution, and binding flow**. The current creation prompt is intentionally conservative and still asks the agent to inspect `UseCases.Papers.PBPK.frmRyu2022` at use time. A later track will replace repeated rediscovery with compact, source-derived prompt knowledge.

The operational bootstrap is no longer blocked by the book draft. It may and should be executed first when another roadmap requires reproducible OpenModelica evidence.

The post-book maintenance invariant is:

```text
CybSim source ↔ frame manifest ↔ validation campaigns ↔ tutorials and documentation
```

The frame manifest and campaign contracts introduced during the book recovery are permanent lifecycle infrastructure, not one-off book artifacts.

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
C0 -> C1 -> C2 -> C3 -> C4 -> C5 -> C6 -> C7 -> C7.5 -> C7.5R1 -> C7.5R2 -> C8 -> C8R1 -> C8R2
```

This track is independent of `cybsim_book/` and should be executed before any CybSim API migration that requires OM-1.

### Track K — Post-book prompt knowledge and lifecycle synchronization, deferred until book completion

```text
C9 -> C10 -> C11 -> C12 -> C13 -> C14 -> C15 -> C16 -> C17 -> C18 -> C19 -> C20
```

This track begins only after the CybSim book roadmap completes Phase 12 and the reconstructed tutorials, final frame manifest, validation campaigns, and chapter-evidence matrix are available. It implements the three post-book lifecycle utilities, extends the CybSim prompt system, creates the developer guide, and qualifies the full maintenance workflow.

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
| C6. Source-bundle freshness/context checks | `DONE 2026-07-11` | C1, C5 |
| C7. Prompt and guide integration | `DONE 2026-07-11` | C2-C6 |
| C7.5. Materialize and approve the OM-1 validation matrix | `BLOCKED 2026-07-11 — split into C7.5R1/C7.5R2 recovery` | C7, matrix schema, and baseline compatibility |
| C7.5R1. Recover canonical matrix and baseline contracts | `DONE 2026-07-11` | C7.5 blockers |
| C7.5R2. Materialize canonical matrix and imported baseline | `DONE 2026-07-11` | C7.5R1 |
| C8. Real-runtime pilot and OM-1 readiness report | `DONE 2026-07-12 - PASS via C8R2` | C7.5R2 approved structured matrix and canonical baseline |
| C8R1. Recover matrix simulation variableFilter quoting and rerun C8 | `DONE 2026-07-12 - variableFilter fixed; rerun exposed resultFile blocker` | C8 blocker |
| C8R2. Recover matrix simulation result-file contract and rerun C8 | `DONE 2026-07-12 - result-file contract fixed; recovered C8 compare PASS` | C8R1 blocker |
| C9. Post-book maintenance baseline | `DEFERRED_POST_BOOK` | Book Phase 12 + 8P + final tutorials/manifest |
| C10. Maintenance methodology and change taxonomy | `BLOCKED BY C9` | C9 |
| C11. Impact resolver | `BLOCKED BY C10` | C10 + frame manifest/tutorial/chapter contracts |
| C12. Campaign-template generator | `BLOCKED BY C11` | C10-C11 + validation campaign contract |
| C13. Documentation consistency checker | `BLOCKED BY C12` | C9-C12 + final book/tutorial evidence |
| C14. Integrated maintenance qualification | `BLOCKED BY C13` | C11-C13 |
| C15. Expanded prompt-system design | `BLOCKED BY C14` | C9-C14 + final book |
| C16. Expanded prompt-system implementation | `BLOCKED BY C15` | C15 |
| C17. PyxCybSim-hosted CybSim developer guide | `BLOCKED BY C16` | C9-C16 |
| C18. Read-only maintenance pilot | `BLOCKED BY C17` | C11-C17 |
| C19. Controlled source-change pilot | `BLOCKED BY C18` | C18 + explicit user authorization |
| C20. Release synchronization pilot and Track K closeout | `BLOCKED BY C19` | C19 |

Track O is complete. The next executable phase is Book roadmap Phase 2, pending explicit user confirmation.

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

### C6 execution result, 2026-07-11

Implemented contracts:

- canonical source-context freshness wrapper `tools/agent/cybsim_sources_context_check.py`;
- fake-first coverage in `tests/test_cybsim_sources_context_check.py`;
- independent PyxCybSim/CybSim Git identity reporting through `_cybsim_common`;
- safe output placement under `notes/agent-runs/YYYY-MM-DD/<run-id>/`;
- safe manifest and bundle-dir path rejection inside the independent CybSim repository;
- manifest inspection for `CURRENT`, `STALE`, `MISSING`, and `UNVERIFIABLE`;
- support for current and future manifest provenance shapes with CybSim Git HEAD;
- optional `--build-if-missing` using the existing `scripts/build_cybsim_sources_bundles.py` CLI;
- no OpenModelica, OMPython, FMU export, simulation, matrix capture, or source edit path.

Validation evidence:

```text
conda run --no-capture-output -n om_env python -m py_compile tools/agent/cybsim_sources_context_check.py tests/test_cybsim_sources_context_check.py
PASS

conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_cybsim_sources_context_check.py
PASS
Log: notes/agent-runs/2026-07-11/pytest_sandbox_tests_test_cybsim_sources_context_check.py_171337.log

conda run --no-capture-output -n om_env python tools/agent/cybsim_sources_context_check.py --cybsim-root CybSim --bundle-dir artifacts/cybsim_sources_bundles --run-id c6_cybsim_sources_context
SKIP_UNAVAILABLE
Freshness: UNVERIFIABLE
Reason: SOURCE_PROVENANCE_UNVERIFIABLE; manifest records the CybSim root but not the CybSim Git HEAD.
JSON: notes/agent-runs/2026-07-11/c6_cybsim_sources_context/cybsim_sources_context_check_report.json
Log: notes/agent-runs/2026-07-11/c6_cybsim_sources_context/cybsim_sources_context_check.log

git diff --check
PASS
```

The existing bundle in `artifacts/cybsim_sources_bundles/` was not regenerated in C6. The wrapper reported the current manifest as `UNVERIFIABLE`, not `CURRENT`, because the manifest has path-only provenance and lacks the CybSim commit `46a75c80c6cd3b866834606c5aa05f99eaaa005e`. This is intentional C6 evidence: prompt tasks must not silently rely on that bundle as current without stronger provenance or regeneration.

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

### C7 execution result, 2026-07-11

C7 connected the completed C2-C6 operational wrappers to the CybSim prompt and guide layer.

Updated prompt/guide artifacts:

- `.github/prompts/cybsim-model-frmgen-review.prompt.md`;
- `.github/prompts/cybsim-model-frmgen-create.prompt.md`;
- `doc/guia_operativa_agentes_pyxcybsim.md`;
- `doc/guia_prompt_files_copilot_codex.md`;
- `doc/cysim_prompts_roadmap.md`;
- `CybSim_book/plan_libro_cybsim.md`.

Implemented C7 content:

- references to `cybsim_env_check.py`, `cybsim_validate_class.py`, `cybsim_validate_matrix.py`, `cybsim_validate_package.py`, and `cybsim_sources_context_check.py`;
- explicit PyxCybSim/CybSim independent-repository provenance requirements;
- static source review and source-context freshness mode before using bundles;
- real preflight, focused class validation, package/subtree validation, and matrix/fingerprint modes;
- output/log placement outside CybSim under `notes/agent-runs/YYYY-MM-DD/`;
- stop conditions for missing runtime, stale or unverifiable bundles, dirty target files, missing roots/classes, and absent approved matrix;
- preserved boundary between `flow-sim-modelica.prompt.md` and `cybsim-*` prompts.

Validation:

```powershell
git diff --check
```

Result: PASS, exit code 0.

```powershell
rg -n "cybsim_env_check\.py|cybsim_validate_class\.py|cybsim_validate_matrix\.py|cybsim_validate_package\.py|cybsim_sources_context_check\.py" .github/prompts/cybsim-model-frmgen-review.prompt.md .github/prompts/cybsim-model-frmgen-create.prompt.md doc/guia_operativa_agentes_pyxcybsim.md doc/guia_prompt_files_copilot_codex.md
```

Result: PASS, exit code 0; all wrapper names are present in the updated prompt/guide set.

```powershell
rg -n "^Prompt listo para usar:$" CybSim_book/plan_libro_cybsim.md doc/cysim_prompts_roadmap.md
rg -n "Todavía no existe un wrapper|Hasta que esa capa exista|wrapper canónico dedicado bajo `tools/agent/`" doc/guia_operativa_agentes_pyxcybsim.md doc/guia_prompt_files_copilot_codex.md .github/prompts/cybsim-model-frmgen-review.prompt.md .github/prompts/cybsim-model-frmgen-create.prompt.md
```

Result: PASS as negative checks, exit code 1/no matches for both searches.

No prompt-assembly tests were run because C7 changed prompt/guide prose only and did not change prompt selection, GUI prompt-bundle behavior, or executable code.

C8 remains blocked. The book-local Markdown matrix and OM-1 baseline are valid read-only context, but no approved PyxCybSim-side structured matrix consumable by `tools/agent/cybsim_validate_matrix.py` exists yet.

---

## Phase C7.5 — Materialize and approve the OM-1 validation matrix

### Objective

Create `doc/cybsim_om_validation_matrix.json` as the canonical structured OM-1 matrix consumed by `tools/agent/cybsim_validate_matrix.py`, preserving the approved scientific coverage from the book-local matrix and the accepted pre-migration baseline evidence. This phase must stop before C8; it must not execute the real-runtime pilot or the terminology migration.

### Preconditions

- C2-C7 are complete.
- `CybSim_book/source_audit/modeling_approach_validation_matrix.md` exists and is the normative source for approved classes, grids, solver settings, variables, tolerances, and heavy-model policy.
- `tools/agent/cybsim_validate_matrix.py`, its schema documentation, and focused tests exist.
- The pre-migration OM-1 baseline evidence under `CybSim_book/source_audit/` is preserved and must not be overwritten.
- Both Git repositories are resolved and reported independently.

### Source Authority

1. `CybSim_book/source_audit/modeling_approach_validation_matrix.md`.
2. The actual schema and CLI implemented by `tools/agent/cybsim_validate_matrix.py`, `doc/cybsim_validation_matrix_schema.md`, and `tests/test_cybsim_validate_matrix.py`.
3. Preserved OM-1 evidence: `modeling_approach_om1_baseline.md`, `om1_logs/om1_probe_report.json`, and `om1_logs/result_vars_*.json`.
4. Live CybSim source, read-only, only to confirm class existence and fully qualified paths.

`om1_probe.py` is optional historical/prototype evidence only and is not part of the canonical runtime.

### Editable and Read-only Files

Editable files:

- `doc/cybsim_om_validation_matrix.json`, only if the actual schema can represent the approved matrix without loss;
- `doc/cysim_prompts_roadmap.md`, for C7.5 status and C8 handoff;
- `CybSim_book/plan_libro_cybsim.md`, only for OM-1/Track O status and handoff;
- focused matrix-schema documentation or focused tests only if the approved matrix exposes a concrete schema/tooling defect that can be safely fixed in this phase.

Read-only files:

- all CybSim `.mo`, `package.mo`, and `package.order` files;
- existing OM-1 baseline evidence;
- `core/models_mo/**`;
- prompts and guides unless a correction is strictly required to describe the materialized matrix path.

### Class-selection Rationale

C7.5 must represent the role of every selected class using the supported schema or metadata, without broadening the matrix into a full CybSim qualification suite:

- `DIRECT_API`: declarations or consumers directly affected by the rename.
- `DIRECT_DEPENDENT`: immediate dependents of the affected interfaces or compositions.
- `REQUIRED_CARRIER`: executable or instantiable models that exercise every affected propagation path.
- `REGRESSION_SENTINEL`: broader architectural and published-model sentinels.
- `NUMERIC_FINGERPRINT`: models selected for numerical before/after comparison.

Carrier coverage is blocking for `pbpkSingle`, `pbpkMcrchem`, `drugForm`, `extFlowSource`, and `chemCapture`.

### Structured Matrix Contract

The JSON must use exactly the schema accepted by `tools/agent/cybsim_validate_matrix.py`, currently `cybsim-validation-matrix-v1`. It must not invent fields, modes, statuses, or CLI options. Any approved requirement that cannot be represented as executable schema, rather than opaque notes, is a real C7.5 blocker.

The matrix must include, where supported by the schema:

- fully qualified class, stages, required/optional status, expected restriction/failure, rationale, simulation grid, solver method, overrides, selected variables, resolved result names, per-variable tolerances, and provenance metadata;
- explicit heavy-model policy for `CybSim.UseCases.Papers.PBPK.frmRyu2022.fullMod`;
- explicit stochastic policy for `stochX.so`;
- baseline provenance that remains tied to the accepted pre-migration evidence.

### Variable-resolution Policy

Fingerprint variables must use exact result names from preserved `readSimulationResultVars` evidence or accepted baseline evidence. The structured matrix must not encode fuzzy matching, wildcard first-match behavior, arbitrary enumeration-index selection, or silent replacement of requested variables.

Known C7.5 decisions from inspected evidence:

- `central.so_c[...]` in `minRecirculatory` is absent from preserved result-variable evidence and must not be replaced by an arbitrary concentration variable.
- `stochX.so` has preserved exact result-variable evidence, but no reproducible random seed or deterministic event policy was found in the accepted baseline evidence; it must not be a blocking strict before/after fingerprint unless such seed provenance is established.

### Validation

C7.5 validation must inspect:

- `tools/agent/cybsim_validate_matrix.py`;
- the schema documentation;
- focused tests;
- CLI help output;
- the preserved OM-1 baseline report and `result_vars_*.json`.

Required checks when a JSON matrix is created:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_cybsim_validate_matrix.py
conda run --no-capture-output -n om_env python tools/agent/cybsim_validate_matrix.py --help
<supported schema-validation or non-runtime preparation command for doc/cybsim_om_validation_matrix.json>
git diff --check
```

C7.5 must not execute C8, must not perform a full real-runtime matrix run, and must not overwrite the accepted baseline.

### Acceptance Criteria

C7.5 can mark the structured matrix `APPROVED` and C8 `READY` only if all of the following are true:

- `doc/cybsim_om_validation_matrix.json` exists and passes the actual tool/schema validation;
- all required class roles are represented;
- all five affected paths have required carrier coverage;
- exact fingerprint variables are resolved or explicitly optional according to the approved Markdown policy;
- stochastic policy is explicit and does not treat uncontrolled stochastic variation as a terminology-migration regression;
- the baseline reference is valid for the canonical comparison tool;
- no unresolved schema, tooling, class-path, variable, baseline, or repository-state blocker remains.

### Stop Conditions

Stop C7.5 and keep C8 blocked if:

- `tools/agent/cybsim_validate_matrix.py` is missing;
- the actual schema cannot represent an approved matrix requirement;
- a required class path is unresolved;
- a required affected path lacks carrier coverage;
- a blocking fingerprint variable remains ambiguous;
- the baseline reference is missing or incompatible with the canonical tool;
- `stochX.so` would be treated as blocking without reproducible seed evidence;
- validation of the concrete JSON fails;
- unrelated changes affect editable or authoritative files;
- implementation would require modifying CybSim source or `core/models_mo`.

### Handoff to C8

When C7.5 succeeds, add a complete C8 prompt requiring C8 to consume `doc/cybsim_om_validation_matrix.json`, use canonical `tools/agent/` wrappers, compare fingerprints against the preserved pre-migration baseline, preserve the heavy-model skip policy, fail on exact-variable mismatches, write logs outside CybSim, report both Git repositories independently, leave the terminology migration unexecuted, and stop after C8. Only a C8 readiness `PASS` may unlock Phase 2.

### Execution Result 2026-07-11

Result: `BLOCKED`.

C7.5 inspected the actual matrix schema/CLI and the preserved OM-1 evidence before writing a JSON matrix. Two blocking incompatibilities prevent approval without weakening the matrix silently:

1. `SCHEMA_SIMULATION_TOLERANCE_UNSUPPORTED`: the approved Markdown matrix records OpenModelica solver tolerances for numeric fingerprints, but `cybsim-validation-matrix-v1` has no executable simulation-level solver-tolerance field and the CLI does not pass such tolerance into the generated simulation command. Recording it only in metadata would not enforce C8 runtime behavior.
2. `BASELINE_FORMAT_INCOMPATIBLE`: compare mode requires a canonical `cybsim-validation-fingerprint-v1` baseline with top-level `fingerprints`, while the accepted preserved evidence is the book-local `om1_probe_report.json` plus result-variable files and Markdown provenance. No approved lossless import/normalization artifact exists yet, and the original evidence must not be overwritten.

Additional inspected decisions:

- `doc/cybsim_om_validation_matrix.json` was not created.
- `stochX.so` must remain non-gating or excluded from strict equivalence until a reproducible seed and deterministic policy are established.
- `minRecirculatory` has no preserved exact `central.so_c[...]` result variable and must not use arbitrary first-match selection.
- `CybSim.UseCases.Papers.PBPK.frmRyu2022.fullMod` remains heavy: `checkModel` and `instantiateModel` required, simulation optional/heavy unless separately authorized.

Recovery required before rerunning C7.5:

1. Extend or formally revise `cybsim_validate_matrix.py`, its schema documentation, and tests so approved simulation solver tolerance can be represented and enforced; or explicitly approve a supported alternative that preserves the scientific contract.
2. Define and approve a lossless import/normalization operation that converts the accepted OM-1 baseline evidence into the canonical fingerprint baseline format without overwriting or replacing the original book-local evidence.

Until both recovery items are complete, C8 remains blocked and no complete executable C8 prompt is authorized.

---

## Phase C7.5R1 — Recover canonical matrix and baseline contracts

### Objective

Resolve the C7.5 tooling-contract blockers without materializing the final project-specific matrix, without executing C8, and without modifying the independent CybSim repository.

### Scope and Source Authority

Editable files were limited to the PyxCybSim operational tooling, focused tests, schema documentation, this roadmap, and the book-roadmap status/handoff section.

Source authority:

1. `CybSim_book/source_audit/modeling_approach_validation_matrix.md` for approved solver tolerance and baseline requirements.
2. `tools/agent/cybsim_validate_matrix.py`, `doc/cybsim_validation_matrix_schema.md`, and `tests/test_cybsim_validate_matrix.py` for the executable contract.
3. `CybSim_book/source_audit/modeling_approach_om1_baseline.md`, `om1_probe_report.json`, and `result_vars_*.json` for preserved accepted evidence.

### Execution Result 2026-07-11

Result: `DONE`.

Implemented contract recovery:

- `C7.5R1: DONE`
- `Solver-tolerance contract: SUPPORTED`
- `Legacy OM-1 baseline import: SUPPORTED`
- `C7.5R2: READY`
- `C8: BLOCKED BY C7.5R2`

Schema-version strategy:

- `cybsim-validation-matrix-v1` remains the current matrix schema.
- `simulation.tolerance` is a backward-compatible optional v1 extension.
- Existing v1 matrices that omit `tolerance` remain valid.
- When present, `tolerance` is parsed as finite and strictly positive, serialized deterministically through `SimulationSpec.to_dict()`, included in fingerprint provenance through `simulation_request`, and propagated to OpenModelica as `simulate(..., tolerance=<value>, ...)`.
- A new schema version was not used because the extension is optional, unambiguous, and preserves existing v1 behavior when absent.

Legacy baseline import:

- `tools/agent/cybsim_validate_matrix.py --mode import-legacy-om1` is the explicit import/normalization operation.
- The importer consumes accepted book-local evidence through `--legacy-report`, optional `--legacy-baseline-md`, and one or more `--legacy-result-vars` paths/globs.
- It writes canonical `cybsim-validation-fingerprint-v1` JSON to `--baseline-out`, refuses overwrite unless `--overwrite-baseline` is supplied, records source paths and SHA-256 checksums, preserves accepted PyxCybSim/CybSim commits, preserves available OpenModelica/MSL provenance, transfers grid/method/tolerance/time samples/result-variable names/values/comparison tolerances, and does not run OpenModelica.
- Import is distinguished from new capture by `capture_kind: legacy-om1-import` and `import.mode: legacy-om1`.

Policy decisions:

- `stochX.so` is preserved as non-gating informational provenance unless future accepted evidence establishes a reproducible seed and deterministic event policy.
- Ambiguous legacy resolution statuses are not reused to choose variables. They may be preserved only as provenance when an exact accepted `resolved_variable` exists and that exact name is present in `readSimulationResultVars` evidence.
- Required unresolved variables, required non-finite fingerprints, and missing result-variable evidence remain blockers.
- The heavy-model policy for `CybSim.UseCases.Papers.PBPK.frmRyu2022.fullMod` remains: `checkModel` and `instantiateModel` required; simulation optional/heavy unless separately authorized.

Validation evidence:

```powershell
conda run --no-capture-output -n om_env python -m py_compile tools/agent/cybsim_validate_matrix.py tests/test_cybsim_validate_matrix.py
```

Exit code: `0`.

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_cybsim_validate_matrix.py
```

Exit code: `0`. Log:

```text
notes/agent-runs/2026-07-11/pytest_sandbox_tests_test_cybsim_validate_matrix.py_202245.log
```

### Handoff to C7.5R2

C7.5R2 must import the accepted legacy baseline into a canonical baseline artifact, materialize `doc/cybsim_om_validation_matrix.json`, validate the concrete matrix with the recovered schema/tooling, validate matrix/baseline compatibility, and keep C8 blocked unless every C7.5 acceptance criterion is satisfied.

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

# Track K — Post-book prompt knowledge and lifecycle synchronization

## Track status and governing invariant

The original deferred C9-C13 plan is superseded by this expanded Track K. Track K starts only after the CybSim book roadmap has completed Phase 12 and the following post-book authorities exist:

- a final or release-candidate CybSim source HEAD;
- a validated `cybsim-frame-manifest-v1` artifact for that HEAD;
- approved tutorial specifications and reconstructed `UseCases.Tutorial`;
- completed tutorial validation campaigns;
- the chapter-evidence/tutorial-dependency matrix;
- a book edition or release-candidate documentary baseline;
- the implemented `cybsim-validation-campaign-v1` coordinator.

The permanent lifecycle invariant is:

```text
CybSim source
    ↕
declared architecture in the frame manifest
    ↕
validation campaigns and evidence
    ↕
tutorials, developer guidance, and book documentation
```

No side of this relation may silently advance while the others remain represented as current. A change may be accepted only when its impact has been classified, the frame manifest has been refreshed or explicitly reconciled, the required campaign has been reviewed and executed, and affected tutorials/documentation have been revalidated or updated.

Track K does not turn the tooling into an autonomous scientific authority. It automates provenance, graph traversal, gate preparation, and machine-checkable consistency. Scientific equations, invariants, pedagogical decisions, GUI quality, and author approvals remain explicit human or phase-owned gates.

The expanded sequence is:

```text
C9  Post-book authority freeze
 -> C10 Maintenance methodology and change taxonomy
 -> C11 Impact resolver
 -> C12 Campaign-template generator
 -> C13 Documentation-consistency checker
 -> C14 Integrated maintenance qualification
 -> C15 Prompt-system architecture and knowledge design
 -> C16 Prompt-system implementation
 -> C17 PyxCybSim-hosted CybSim developer guide
 -> C18 Read-only maintenance pilot
 -> C19 Controlled source-change pilot
 -> C20 Release synchronization pilot and Track K closeout
```

---

## Phase C9 — Freeze the post-book maintenance baseline

### Objective

Create a reproducible authority baseline for future CybSim development after the book and tutorial reconstruction are complete. C9 does not implement utilities or modify CybSim source.

### Preconditions

All of the following must be true:

```text
Book roadmap Phase 12: DONE
Book roadmap Phase 8P: DONE
CybSim tutorial reconstruction: CREATED_AND_VALIDATED
Frame-manifest operational contract: IMPLEMENTED_AND_VALIDATED
Non-abortive validation campaign: IMPLEMENTED_AND_VALIDATED
```

The PyxCybSim operational changes introduced by 8R2I and later book phases must be committed or otherwise tied to an exact, understood working-tree state. The CybSim working tree must be clean or its deviations must be explicitly included in the baseline.

### Editable files

PyxCybSim repository:

```text
doc/cybsim_maintenance_baseline.md
doc/cybsim_maintenance_baseline.json
doc/cysim_prompts_roadmap.md
```

Book/documentation tree, status links only when necessary:

```text
CybSim_book/plan_libro_cybsim.md
CybSim_book/sources/current_code_version.md
```

No CybSim `.mo`, `package.mo`, or `package.order` file is editable.

### Required tasks

1. Resolve and record PyxCybSim and CybSim Git roots, branches, HEADs, and working-tree states independently.
2. Locate the final accepted:
   - frame manifest and validation report;
   - tutorial specification and author decision;
   - tutorial validation campaign reports;
   - chapter-evidence/tutorial-dependency matrix;
   - final book edition identifier;
   - OpenModelica/MSL/runtime provenance used for release validation.
3. Record SHA-256 hashes for every baseline authority artifact.
4. Record the exact tutorial tree and `package.order` provenance.
5. Define the post-book baseline identity:

```text
cybsim-maintenance-baseline-v1
```

6. Distinguish:
   - current-source evidence;
   - imported historical evidence;
   - manual GUI evidence;
   - book/documentary evidence;
   - future or pending claims.
7. Detect and report any inconsistent HEAD, stale manifest, stale tutorial specification, missing campaign report, unresolved required GUI gate, or book/source mismatch.
8. Update this roadmap with C9 closeout and the exact executable prompt for C10.

### Deliverables

`doc/cybsim_maintenance_baseline.json` must contain at least:

```text
schema
baseline_id
created_at
pyxcybsim_repository
cybsim_repository
frame_manifest
frame_manifest_report
tutorial_specification
tutorial_author_decision
tutorial_tree
validation_campaigns[]
chapter_evidence_matrix
book_edition
openmodelica_provenance
manual_gui_evidence[]
known_limitations[]
```

### Validation

- Parse every JSON authority artifact.
- Recalculate and compare all recorded hashes.
- Validate the frame manifest against the current CybSim HEAD.
- Run a read-only documentation consistency precheck using existing checks only; C13 does not exist yet.
- Confirm that no output resolves inside CybSim except the already-authoritative documentation and source files being referenced.
- Run `git diff --check` independently in both repositories.

### Acceptance criteria

- A single exact post-book authority baseline exists.
- Current and historical evidence cannot be confused.
- The final book, tutorials, manifest, campaigns, and source HEAD are mutually attributable.
- No source or tutorial file has been modified.
- C10 has an unambiguous input baseline.

### Stop conditions

Stop if:

- Book Phase 12 or tutorial reconstruction is incomplete;
- the current CybSim HEAD cannot be reconciled with the accepted manifest;
- required tutorial or book evidence is missing;
- manual GUI review required by the release remains unresolved;
- unrelated changes affect authoritative files;
- a baseline would need to invent missing hashes, paths, versions, or decisions.

### Success status

```text
Track K Phase C9: DONE
Post-book maintenance baseline: FROZEN
Next executable phase: Track K Phase C10
```

---

## Phase C10 — Define the maintenance methodology, change taxonomy, and synchronization contract

### Objective

Formalize the permanent development workflow that keeps CybSim source, the frame manifest, validation campaigns, tutorials, and documentation synchronized.

C10 is documentary and schema-design work. It does not implement the three utilities.

### Editable files

```text
doc/cybsim_maintenance_workflow.md
doc/cybsim_change_taxonomy.md
doc/cybsim_validation_profile_catalog.md
doc/cybsim_sync_contract.md
doc/cybsim_sync_contract_schema.md
doc/cysim_prompts_roadmap.md
```

Focused JSON examples or fixtures may be added below:

```text
doc/examples/cybsim_maintenance/
```

### Required methodology

The workflow must define these ordered stages:

```text
1. change request and scope declaration
2. repository and authority preflight
3. change classification
4. before-change manifest/source baseline
5. impact resolution
6. frame-manifest refresh or bounded reconciliation
7. campaign-template generation
8. campaign review and approval
9. source implementation
10. non-abortive validation campaign
11. tutorial revalidation or redesign
12. documentation consistency check
13. manual GUI/scientific review where required
14. release or merge decision
15. archived evidence and maintenance-baseline update
```

### Required change taxonomy

At minimum:

```text
BUG_FIX
ANNOTATION_OR_GUI_ONLY
DOCUMENTATION_ONLY
NEW_MECHANISM
MECHANISM_CHANGE
NEW_BIOSYSTEM_COMPONENT
BIOSYSTEM_CHANGE
NEW_ARTSYSTEM
ARTSYSTEM_CHANGE
NEW_ALGSYSTEM
ALGSYSTEM_CHANGE
BIODATA_CHANGE
NEW_BIODATA_PROVIDER
MODELBUILDING_CHANGE
NEW_FRAME
FRAME_CHANGE
NEW_TUTORIAL
TUTORIAL_CHANGE
PUBLIC_API_CHANGE
PACKAGE_REORGANIZATION
NEW_BIOSYSTEM_APPROACH
RELEASE_QUALIFICATION
```

For each change type, define:

- expected source owners;
- likely manifest nodes/edges;
- minimum validation profile;
- tutorial impact policy;
- documentation impact policy;
- required human gates;
- conditions requiring a separate roadmap.

### Synchronization states

At minimum:

```text
CURRENT
RECONCILED_NO_CONTROLLED_CHANGE
MANIFEST_REFRESH_REQUIRED
CAMPAIGN_REVIEW_REQUIRED
STATIC_REVALIDATION_REQUIRED
RUNTIME_REVALIDATION_REQUIRED
FINGERPRINT_REVIEW_REQUIRED
SCIENTIFIC_REVIEW_REQUIRED
GUI_REVIEW_REQUIRED
TUTORIAL_UPDATE_REQUIRED
DOCUMENTATION_UPDATE_REQUIRED
RELEASE_BLOCKED
HISTORICAL_ONLY
UNRESOLVED
```

### Validation-profile catalog

Define reusable profiles without encoding scientific variables or values:

```text
docs_only
gui_annotation
mechanism_focused
biosystem_component
artsystem_approach_adaptation
algsystem_component
biodata_or_provider
modelbuilding_or_desk
frame_or_application
tutorial_reconstruction
public_api
biosystem_approach
incremental_default
release_full
```

Each profile must list gate categories, not arbitrary commands.

### Contract rules

- Live CybSim source remains authoritative for implementation.
- The frame manifest must be refreshed or reconciled before it can support current-source claims after a HEAD change.
- Campaign templates are proposals until reviewed.
- Required gates cannot be weakened by prompt wording or optional flags.
- A failed local gate must not suppress unrelated gates.
- Every required failure, pending author decision, unavailable runtime, or unresolved provenance blocks aggregate success.
- Tutorial and documentation updates are first-class gates, not afterthoughts.
- GUI and scientific review remain distinct manual gates.
- Historical manifests and campaigns remain immutable evidence.

### Deliverables and acceptance

C10 is accepted when the methodology can be followed without inventing a workflow decision during later implementation phases and when C11-C13 can consume versioned, testable contracts.

### Success status

```text
Track K Phase C10: DONE
CybSim lifecycle synchronization methodology: DEFINED
Next executable phase: Track K Phase C11
```

---

## Phase C11 — Implement the CybSim impact resolver

### Objective

Implement the first post-book utility: a conservative resolver that maps a bounded CybSim change to affected manifest nodes, frames, validation gates, tutorials, chapters, annexes, and manual-review obligations.

### Candidate files

```text
tools/agent/cybsim_resolve_impact.py
tests/test_cybsim_resolve_impact.py
doc/cybsim_impact_report_schema.md
tools/agent/README.md
```

Optional focused fixtures:

```text
tests/fixtures/cybsim/impact/
```

### Versioned contracts

Input request:

```text
cybsim-impact-request-v1
```

Output report:

```text
cybsim-impact-report-v1
```

### Required inputs

- independent CybSim root;
- before and after Git identities or an explicitly bounded working-tree diff;
- accepted maintenance baseline;
- current frame manifest and validation report;
- tutorial specification;
- chapter-evidence/tutorial-dependency matrix;
- change taxonomy value;
- optional explicitly supplied changed paths.

### Required behavior

1. Use Git diff/name-status and source hashes to identify changed files.
2. Map changed files and anchors to manifest nodes.
3. Traverse only declared, typed graph edges.
4. Propagate impact through:
   - mechanisms to full mechanisms and consumers;
   - entities/components to frames;
   - frames to applications/metamodels;
   - source frames to tutorials;
   - tutorials/evidence to chapters and annexes.
5. Preserve `UNRESOLVED` relations and escalate them; never infer missing edges from naming conventions.
6. Distinguish direct, transitive, documentary, GUI, and uncertain impact.
7. Produce recommended synchronization states and candidate validation profiles.
8. Detect changes outside controlled paths and classify them rather than silently ignoring them.
9. Record current versus historical manifest provenance.
10. Write deterministic JSON and human-readable Markdown reports outside CybSim.

### Minimum impact categories

```text
UNAFFECTED
DIRECT_SOURCE_IMPACT
TRANSITIVE_ARCHITECTURE_IMPACT
MANIFEST_REFRESH_REQUIRED
STATIC_REVALIDATION_REQUIRED
RUNTIME_REVALIDATION_REQUIRED
FINGERPRINT_REVIEW_REQUIRED
TUTORIAL_REVALIDATION_REQUIRED
TUTORIAL_REDESIGN_REQUIRED
CHAPTER_REVIEW_REQUIRED
ANNEX_REGENERATION_REQUIRED
GUI_REVIEW_REQUIRED
SCIENTIFIC_REVIEW_REQUIRED
UNRESOLVED_IMPACT
```

### Required tests

- no-op commit range;
- documentation-only change;
- GUI annotation change;
- mechanism change propagating to a carrier and tutorial;
- frame-local ontology change;
- `inner/outer` contract change;
- tutorial-only change;
- public API rename;
- unknown changed file;
- unresolved edge escalation;
- historical manifest mismatch;
- output-path rejection inside CybSim;
- deterministic ordering and serialization.

### Prohibitions

The resolver must not:

- edit source, manifest, tutorial, book, or campaign files;
- invent graph edges;
- claim a simulation is required because a filename “looks scientific” without a typed policy;
- execute OpenModelica;
- generate or approve a campaign;
- replace author review.

### Acceptance criteria

- The resolver is conservative and traceable.
- Every impact conclusion points to a changed path/hash and one or more declared graph/policy relations.
- Uncertainty blocks automatic “unaffected” classification.
- Existing frame-manifest and campaign schemas remain backward compatible.

### Success status

```text
Track K Phase C11: DONE
Impact resolver: IMPLEMENTED_AND_VALIDATED
Next executable phase: Track K Phase C12
```

---

## Phase C12 — Implement the validation-campaign template generator

### Objective

Implement the second post-book utility: generate a reviewable `cybsim-validation-campaign-v1` candidate from an accepted impact report and a versioned validation profile.

### Candidate files

```text
tools/agent/cybsim_generate_campaign.py
tests/test_cybsim_generate_campaign.py
doc/cybsim_campaign_generation_schema.md
tools/agent/README.md
```

### Versioned contracts

Generation request:

```text
cybsim-campaign-generation-request-v1
```

Output remains the existing executable contract:

```text
cybsim-validation-campaign-v1
```

The generated campaign must include provenance linking it to the impact report and maintenance baseline.

### Required behavior

1. Accept only an impact report that matches the live CybSim identity or is explicitly historical.
2. Select a named validation profile from the C10 catalog.
3. Generate typed gates using the existing whitelisted worker kinds.
4. Include all required gates implied by direct and transitive impacts.
5. Preserve independent/dependent relationships explicitly.
6. Continue independent gates after local failure through the existing campaign coordinator.
7. Generate manual gates for GUI, scientific, tutorial, or documentation review when required.
8. Mark unresolved impact as a required blocking gate.
9. Keep stochastic fingerprints non-gating unless complete seed/event provenance is supplied.
10. Generate deterministic JSON but do not execute it.
11. Include a review summary explaining why every gate was added.
12. Reject attempts to weaken required gates through CLI flags.

### Profile examples

- `docs_only`: source/document path checks and documentation consistency.
- `gui_annotation`: source anchors, package/class structural checks, manual GUI review.
- `mechanism_focused`: manifest, relevant class/package, carriers, runtime/invariants, tutorials, docs.
- `frame_or_application`: manifest, all nested executables, provider/consumer context, runtime, GUI, chapters.
- `release_full`: complete current manifest, public API, tutorials, canonical fingerprints, GUI/manual gates, documentation consistency.

### Required tests

- same impact report generates identical campaign;
- direct mechanism change generates carrier/tutorial/document gates;
- docs-only change does not invent runtime simulation;
- GUI-only change requires manual GUI review;
- unresolved impact prevents a pass-capable campaign;
- dependent gate skip logic is represented;
- arbitrary commands are impossible;
- unsupported worker kinds fail;
- current/historical provenance is enforced;
- required gate weakening is rejected;
- output inside CybSim is rejected.

### Acceptance criteria

- Generated campaigns are complete proposals, not opaque command lists.
- Every gate is attributable to an impact item and validation profile rule.
- Campaign execution remains the responsibility of `cybsim_validate_campaign.py`.
- Human review is required before a generated campaign becomes authoritative.

### Success status

```text
Track K Phase C12: DONE
Campaign-template generator: IMPLEMENTED_AND_VALIDATED
Next executable phase: Track K Phase C13
```

---

## Phase C13 — Implement the CybSim documentation consistency checker

### Objective

Implement the third post-book utility: verify machine-checkable consistency between current CybSim source, the frame manifest, tutorials, developer guide, book chapters, annexes, prompt knowledge, and release provenance.

### Candidate files

```text
tools/agent/cybsim_check_documentation.py
tests/test_cybsim_check_documentation.py
doc/cybsim_documentation_consistency_schema.md
tools/agent/README.md
```

### Versioned report

```text
cybsim-documentation-consistency-v1
```

### Required checks

1. Exact cited Modelica paths exist.
2. Recorded class restrictions and partial/public/protected status match the accepted manifest.
3. Source anchors and hashes used for current claims are valid.
4. Tutorial paths, strategies, source frames, and author decisions match the tutorial specification.
5. Chapter-evidence and tutorial dependencies resolve.
6. State labels such as `CURRENT_IMPLEMENTATION`, `PARTIAL_SCAFFOLDING`, `FUTURE`, and `HISTORICAL` are used consistently with machine-readable authorities where available.
7. Book edition records the correct CybSim HEAD, manifest hash, tutorial-spec hash, validation campaign, OpenModelica provenance, and manual-review evidence.
8. Package/class tables and annex mappings are not stale.
9. Prompts and developer guide reference existing tools, schemas, paths, and supported CLI options.
10. Repository-relative Markdown links resolve.
11. Historical evidence is not used to satisfy current-source requirements.
12. Required placeholders, unresolved claims, or missing author figures are reported and cannot be silently accepted as complete.

### Scope limits

The checker must not claim to prove:

- scientific truth of prose;
- validity of equations from natural-language text;
- pedagogical quality;
- GUI layout quality;
- correctness of a result plot merely from its filename;
- publication interpretation.

Those remain explicit review gates.

### Required tests

- stale class path;
- changed restriction;
- stale source anchor/hash;
- tutorial-spec mismatch;
- missing chapter dependency;
- incorrect book HEAD;
- historical/current provenance confusion;
- unsupported prompt command;
- broken relative link;
- unresolved required claim;
- future capability described as current through a machine-readable fixture;
- output boundary rejection;
- deterministic report.

### Acceptance criteria

- The checker is conservative and machine-checkable.
- It complements, rather than replaces, scientific/editorial review.
- It can be used incrementally and in a release campaign.
- It does not modify any documentation automatically.

### Success status

```text
Track K Phase C13: DONE
Documentation consistency checker: IMPLEMENTED_AND_VALIDATED
Next executable phase: Track K Phase C14
```

---

## Phase C14 — Qualify the integrated maintenance workflow

### Objective

Prove that the three utilities and the existing frame-manifest/campaign tools implement the C10 synchronization methodology end to end without adding an unreviewed general-purpose orchestrator.

### Editable files

```text
doc/examples/cybsim_maintenance/**
tests/test_cybsim_maintenance_workflow.py
doc/cybsim_maintenance_workflow.md
doc/cysim_prompts_roadmap.md
```

Focused fixes to C11-C13 tools/tests are allowed only for concrete defects exposed by the qualification campaign.

### Required scenarios

At minimum:

1. documentation-only change;
2. GUI annotation change;
3. focused mechanism change;
4. frame-local ontology or `livingStructures` change;
5. tutorial change;
6. new BioData/provider change;
7. public API change;
8. full release qualification.

For each scenario:

```text
bounded diff
 -> impact report
 -> generated campaign
 -> campaign review fixture
 -> non-abortive execution with fake-first workers
 -> documentation consistency result
 -> final synchronization state
```

At least one scenario must prove a fail-first independent gate followed by later independent `PASS` gates while the aggregate result remains non-PASS.

### Incremental and release contracts

C14 must freeze two canonical patterns:

```text
incremental-maintenance-v1
release-maintenance-v1
```

The release pattern must include:

- current frame manifest;
- all public classes/package surfaces selected by policy;
- all tutorial executables;
- canonical deterministic fingerprints;
- required manual GUI/scientific gates;
- documentation consistency;
- book/developer-guide provenance.

### Acceptance criteria

- The utilities compose through versioned artifacts.
- No utility edits another authority automatically.
- No false `PASS` path remains when a required synchronization item is pending.
- The methodology can be followed manually or by prompts without hidden interpretation.
- C15 can design prompts around stable commands and schemas.

### Success status

```text
Track K Phase C14: DONE
Integrated CybSim maintenance workflow: QUALIFIED
Next executable phase: Track K Phase C15
```

---

## Phase C15 — Design the expanded CybSim prompt system and knowledge package

### Objective

Design the post-book prompt architecture that applies the maintenance methodology to future CybSim development without embedding a stale copy of the entire library in every prompt.

C15 is read-only with respect to prompt files and tools.

### Required audit

Inspect:

```text
.github/prompts/cybsim-model-frmgen-create.prompt.md
.github/prompts/cybsim-model-frmgen-review.prompt.md
.github/prompts/action-execute-roadmap-phases.prompt.md
.github/copilot-instructions.md
doc/guia_prompt_files_copilot_codex.md
doc/guia_operativa_agentes_pyxcybsim.md
```

and all C9-C14 contracts.

### Proposed prompt architecture

The design must evaluate and normally provide:

```text
.github/prompts/cybsim-change-plan.prompt.md
.github/prompts/cybsim-change-implement.prompt.md
.github/prompts/cybsim-change-review.prompt.md
.github/prompts/cybsim-maintenance-sync.prompt.md
.github/prompts/cybsim-release-qualification.prompt.md
```

The existing frame create/review prompts remain supported entry points, but should compose the general change flow and frame-specific knowledge instead of acting as isolated workflows.

### Knowledge package

Design a compact, source-derived package such as:

```text
doc/cybsim_prompt_knowledge/
├── authority_and_repository_contract.md
├── architecture_and_layers.md
├── frame_and_living_structures_patterns.md
├── mechanisms_and_component_extension_patterns.md
├── biodata_modelbuilding_and_experiment_patterns.md
├── change_taxonomy_and_validation_profiles.md
├── tutorial_documentation_sync.md
├── known_limitations_and_future_capabilities.md
└── manifest.json
```

The manifest must record source/book/manifest hashes and mark each knowledge unit as current, historical, or design rationale.

### Prompt composition rules

Every implementation or review prompt must:

1. resolve both repositories;
2. classify the change;
3. establish the before-change maintenance baseline;
4. invoke or consume impact resolution;
5. require manifest refresh/reconciliation;
6. generate and review a campaign;
7. preserve required gates;
8. execute source work only in an explicit editable scope;
9. run the campaign non-abortively;
10. synchronize tutorials and documentation;
11. run the documentation checker;
12. stop on unresolved manual/scientific/GUI gates;
13. archive evidence outside CybSim.

### Deliverables

```text
doc/cybsim_prompt_system_design.md
doc/cybsim_prompt_registry.md
doc/cybsim_prompt_knowledge_manifest_schema.md
doc/cysim_prompts_roadmap.md
```

### Acceptance criteria

- The design covers mechanisms, Biosystems, Artsystems, Algsystems, BioData, ModelBuilding, frames, tutorials, public API, bug fixes, and releases.
- It does not force every model to copy Ryu or any single frame.
- It uses compact knowledge plus live-source verification.
- The boundary with `flow-sim-modelica.prompt.md` remains explicit.
- C16 has an exact editable file list and acceptance contract.

### Success status

```text
Track K Phase C15: DONE
Expanded CybSim prompt-system design: APPROVED
Next executable phase: Track K Phase C16
```

---

## Phase C16 — Implement the expanded prompt system

### Objective

Implement the prompt architecture approved in C15 and connect it to the current maintenance utilities, frame manifest, campaign coordinator, tutorial specification, and documentation checker.

### Editable files

Subject to the C15 design:

```text
.github/prompts/cybsim-change-plan.prompt.md
.github/prompts/cybsim-change-implement.prompt.md
.github/prompts/cybsim-change-review.prompt.md
.github/prompts/cybsim-maintenance-sync.prompt.md
.github/prompts/cybsim-release-qualification.prompt.md
.github/prompts/cybsim-model-frmgen-create.prompt.md
.github/prompts/cybsim-model-frmgen-review.prompt.md
doc/cybsim_prompt_knowledge/**
doc/cybsim_prompt_registry.md
doc/guia_prompt_files_copilot_codex.md
doc/guia_operativa_agentes_pyxcybsim.md
focused prompt-selection or assembly tests
```

### Required behavior

- Prompt selection is explicit by task type.
- Planning does not authorize implementation.
- Implementation does not authorize release or documentation completion.
- Review does not modify source unless separately requested.
- Manifest reconciliation, impact resolution, campaign review, tutorial sync, and documentation consistency are explicit steps.
- Current/historical evidence is separated.
- No prompt uses unsupported CLI options or arbitrary OpenModelica command chains.
- Existing frame prompts remain backward-compatible or are explicitly deprecated with a supported replacement.
- Prompt knowledge records the final book/manifest/source provenance but still requires live-source verification.

### Validation

- Static prompt assembly and link checks.
- Every referenced tool and CLI option exists.
- Scenario tests for at least mechanism, frame, BioData, bug-fix, docs-only, and release tasks.
- Negative tests ensure prompts cannot silently skip required gates or modify the wrong repository.
- `git diff --check`.

### Acceptance criteria

- The prompt system operationalizes the C10 methodology.
- The two original frame prompts are no longer the only CybSim source-development entry points.
- No scientific content is invented.
- No prompt duplicates the complete book or source tree.
- C17 can document a stable developer workflow.

### Success status

```text
Track K Phase C16: DONE
Expanded CybSim prompt system: IMPLEMENTED_AND_VALIDATED
Next executable phase: Track K Phase C17
```

---

## Phase C17 — Create the PyxCybSim-hosted CybSim developer guide

### Objective

Create the canonical developer guide for extending and maintaining CybSim from the PyxCybSim support environment. The guide must integrate CybSim architecture and Modelica/OpenModelica practice with the prompt-file system, operational tooling, impact analysis, validation campaigns, tutorial synchronization, documentation maintenance, and release qualification.

The guide must describe a **hybrid workflow**:

- scientific modeling, interactive construction, diagram editing, component placement, and final GUI inspection remain manual activities in OpenModelica/OMEdit;
- planning, source analysis, code generation or review when explicitly authorized, impact resolution, validation orchestration, evidence capture, tutorial/documentation synchronization, and release checks are initiated and maintained from PyxCybSim.

It must not claim that the PyxCybSim tooling automates OMEdit diagram authoring, graphical layout, interactive model construction, or scientific approval.

### Canonical ownership and path

The guide is a PyxCybSim-owned operational document:

```text
<PYXCYBSIM_ROOT>/doc/cybsim_developer_guide.md
```

Rationale:

- the CybSim prompt-file system, schemas, operational wrappers, campaign tooling, reports, and evidence tree are maintained in PyxCybSim;
- the user requests CybSim creation or review support from the PyxCybSim environment;
- OpenModelica/OMEdit development remains manual and is not governed by an automated source-editing subsystem inside the CybSim repository;
- keeping the guide beside the prompts and tooling prevents divergence between the documented workflow and the executable support system.

C17 must not create a second canonical copy under `CYBSIM_ROOT`. The independent CybSim repository is read-only during C17. A short link from CybSim documentation may be proposed in a later separately authorized phase, but is not required and must not duplicate the guide.

### Required workflow boundary

The guide must distinguish four working modes.

1. **Manual OpenModelica/OMEdit development**
   - create or edit models and components interactively;
   - place and route graphical components;
   - inspect inherited and specialized diagrams;
   - make scientific modeling decisions;
   - perform exploratory translation and simulation;
   - retain human responsibility for GUI quality and scientific correctness.

2. **Prompt-assisted planning and creation from PyxCybSim**
   - select the appropriate CybSim prompt;
   - inspect current source, manifest, notes, and documentation;
   - classify the requested change;
   - resolve affected frames, tutorials, and chapters;
   - generate proposed Modelica changes only within an explicitly authorized CybSim scope;
   - return changes for manual OMEdit inspection where graphical layout or interactive behavior matters.

3. **Prompt-assisted review and validation from PyxCybSim**
   - review Modelica semantics, balance, connectors, units, `inner/outer`, `replaceable/redeclare`, events, initialization, package organization, and OpenModelica compatibility;
   - refresh or justify the frame manifest;
   - generate and execute typed validation campaigns;
   - preserve all independent gate results;
   - import manual GUI/scientific decisions as typed evidence rather than claiming automated approval.

4. **Maintenance and release synchronization**
   - synchronize CybSim source, declared frame architecture, validation evidence, tutorials, prompt knowledge, developer guide, and book documentation;
   - run incremental checks for ordinary changes;
   - run the full release profile before a public version.

### Required guide structure

1. Purpose, audience, and source authority.
2. Division of responsibility between manual OpenModelica/OMEdit work and PyxCybSim-assisted work.
3. Repository topology and ownership:
   - PyxCybSim prompts/tooling/evidence;
   - independent CybSim source repository;
   - book and documentation trees.
4. CybSim architecture:
   - four layers;
   - biosystem modeling approaches;
   - regions and mechanisms;
   - ModelBuilding/BioData/User surfaces.
5. Model frames and `livingStructures`.
6. `chemicals`, `mcrChemicals`, genes, tissues, proteins, mappings, and chemical-volume modes.
7. `inner/outer`, `replaceable/redeclare`, connectors, conditional declarations, units, initialization, events, and GUI annotations.
8. Desks, applications, metamodels, `GlobalRun`, population simulation, and rerun.
9. Manual OMEdit workflow:
   - class view versus instance/specialized view;
   - inherited diagrams and `showElement`-style navigation;
   - placement, routing, icon/diagram review, and limitations of automation;
   - what evidence must be captured manually.
10. Selecting and using the PyxCybSim CybSim prompts.
11. Change classification and impact resolution.
12. Frame-manifest refresh or bounded compatibility justification.
13. Campaign generation, review, execution, and evidence interpretation.
14. Source implementation workflow by change type.
15. Tutorial and documentation synchronization.
16. Manual GUI and scientific author gates.
17. Incremental validation and release qualification.
18. Common OpenModelica failure patterns and recovery boundaries.
19. Examples:
    - new mechanism;
    - new Biosystem component;
    - new Artsystem;
    - BioData extension/provider;
    - new frame/model family;
    - application or metamodel extension;
    - future LBio/DBio work.
20. Checklists and troubleshooting.
21. Versioning, provenance, evidence retention, and archival policy.

### Required qualities

- Scientific and technical English unless the user chooses Spanish.
- Live CybSim source and versioned operational contracts are authoritative.
- The guide distinguishes current implementation, partial scaffolding, design rationale, pending work, and future work.
- It does not present the book as an API substitute or the prompt system as a substitute for scientific judgment.
- It clearly identifies which steps are manual, prompt-assisted, automatically checked, or author-gated.
- Commands and CLI options are supported and tested.
- The guide links to prompt files, schemas, tools, the final book, and evidence artifacts without copying their full contents.
- It explains that source edits may occur in the independent CybSim repository only when a prompt/task explicitly authorizes exact files; the automation and evidence remain PyxCybSim-owned.

### Validation

- Run the documentation consistency checker against the current PyxCybSim prompt system, schemas, tools, final book references, and guide.
- Verify every referenced prompt, tool, schema, command, and supported CLI option.
- Verify that no command or passage implies automated OMEdit diagram construction or automated scientific/GUI approval.
- Review terminology and chapter-evidence consistency against the final book.
- Execute a manual developer-usability review covering at least one creation scenario and one review scenario initiated from PyxCybSim.
- Run independent Git status/diff checks for both repositories and prove that C17 changed only authorized PyxCybSim documentation files.

### Acceptance criteria

- A developer can decide what must be done manually in OpenModelica/OMEdit and what support can be requested from PyxCybSim.
- A developer can classify, plan, request creation/review support, validate, synchronize, and qualify a CybSim extension using the guide.
- The prompt selection and repository boundaries are unambiguous.
- Manual GUI and scientific review are explicit required gates where applicable.
- The guide is synchronized with the prompt system, operational schemas, tooling versions, tutorials, and final book.
- No canonical developer-guide file or duplicate is created in the CybSim repository.

### Success status

```text
Track K Phase C17: DONE
PyxCybSim-hosted CybSim developer guide: CREATED_AND_VALIDATED
Manual OMEdit / PyxCybSim assistance boundary: DOCUMENTED
Next executable phase: Track K Phase C18
```

---

## Phase C18 — Execute a read-only maintenance pilot

### Objective

Exercise the completed utilities, prompts, and developer guide on representative historical or synthetic changes without editing CybSim source.

### Required scenarios

At minimum:

- a prior mechanism change;
- a prior frame/`livingStructures` change;
- a prior GUI-only correction;
- a documentation-only drift;
- a simulated new BioData provider;
- a release-profile dry run.

### Required execution

For each scenario:

1. select the correct prompt;
2. classify the change;
3. resolve impact;
4. generate and review the campaign;
5. execute fake-first/read-only gates;
6. run documentation consistency;
7. compare results with known historical outcomes;
8. record gaps in prompts, guide, or tooling.

### Acceptance criteria

- No source edit occurs.
- The prompt system chooses the correct workflow.
- The utilities preserve uncertainty and required human gates.
- False-negative and false-positive impact classifications are reviewed.
- Any defect is fixed in the owning phase scope and retested before C19.

### Success status

```text
Track K Phase C18: DONE
Read-only maintenance pilot: PASS
Next executable phase: Track K Phase C19
```

---

## Phase C19 — Execute a controlled CybSim source-change pilot

### Objective

Use the post-book maintenance system for one small, explicitly authorized real CybSim change.

### Preconditions

- C18 passes.
- The user supplies or approves the scientific intent.
- Editable files are listed exactly.
- A before-change maintenance baseline exists.
- The generated campaign has been reviewed.
- Required tutorial/documentation/GUI gates are known.

### Suitable pilot tasks

- annotation/GUI-only correction;
- small mechanism addition with explicit equations and units;
- small user-specified component variant;
- focused BioData extension;
- minimal frame addition with no invented scientific constants.

### Required workflow

```text
preflight
-> impact resolution
-> manifest before-state
-> campaign generation and approval
-> source edit
-> manifest refresh
-> non-abortive campaign
-> tutorial impact resolution
-> documentation consistency
-> manual GUI/scientific gate
-> final maintenance-baseline update
```

### Acceptance criteria

- Only authorized CybSim files are edited.
- All affected manifest nodes and edges are current.
- Every required campaign gate passes.
- Tutorial and documentation impacts are resolved.
- Manual gates are recorded.
- Evidence is archived outside CybSim.
- PyxCybSim runtime is not patched to hide a source defect.

### Success status

```text
Track K Phase C19: DONE
Controlled CybSim maintenance pilot: PASS
Next executable phase: Track K Phase C20
```

---

## Phase C20 — Execute a release synchronization pilot and close Track K

### Objective

Run the complete release-maintenance profile against a release candidate and prove that source, architecture, validation evidence, tutorials, prompts, developer guide, and book documentation are synchronized.

### Required gates

- repository identity and clean/understood state;
- current frame manifest for live HEAD;
- complete required public/package structural validation;
- all tutorial executable gates;
- canonical deterministic fingerprints;
- stochastic provenance policy;
- required manual GUI/scientific decisions;
- documentation consistency;
- prompt and developer-guide command consistency;
- book edition and chapter-evidence provenance;
- bundle synchronization;
- release evidence archival.

### Deliverables

```text
notes/agent-runs/YYYY-MM-DD/cybsim-release-maintenance-<id>/
doc/cybsim_release_maintenance_report.md
doc/cybsim_maintenance_baseline.json
doc/cysim_prompts_roadmap.md
```

### Acceptance criteria

- The release campaign processes all independent gates.
- Any required unresolved or pending item prevents release `PASS`.
- All current artifacts point to the same accepted CybSim HEAD and maintenance baseline.
- The developer guide and prompt system describe the executed workflow accurately.
- Track K can be marked complete without claiming that future scientific changes are automatically validated.

### Success status

```text
Track K Phase C20: DONE
Post-book CybSim lifecycle tooling: QUALIFIED
Expanded prompt system: QUALIFIED
CybSim developer guide: QUALIFIED
Track K: COMPLETE
```

---

## Permanent post-Track-K workflow

After C20, future CybSim work should use this recurring pattern:

```text
1. classify the requested change
2. establish before-change source and maintenance baseline
3. run cybsim_resolve_impact.py
4. refresh or justify the frame manifest
5. run cybsim_generate_campaign.py
6. review and approve the generated campaign
7. implement only the authorized source scope
8. execute cybsim_validate_campaign.py
9. update or revalidate affected tutorials
10. run cybsim_check_documentation.py
11. complete scientific and GUI review
12. update the maintenance baseline and archive evidence
13. run release_full before a public release
```

The three post-book utilities support this workflow but do not replace the existing specialized workers:

```text
cybsim_validate_class.py
cybsim_validate_package.py
cybsim_validate_matrix.py
cybsim_validate_frame_manifest.py
cybsim_validate_campaign.py
```

The relationship is:

```text
impact resolver
    -> determines what may be affected

campaign-template generator
    -> proposes how to validate the accepted impact

existing workers + campaign coordinator
    -> execute and preserve the evidence

documentation consistency checker
    -> verifies machine-checkable synchronization after the change
```

---

## Complete executable prompt for Phase C9

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1
REASONING_EFFORT = maximum
CONTINUE_INDEPENDENT_ANALYSIS_AFTER_LOCAL_BLOCKER = true

Run from the PyxCybSim repository root.

Read and follow:

* AGENTS.md, if present;
* .github/copilot-instructions.md;
* .github/prompts/action-execute-roadmap-phases.prompt.md;
* doc/guia_operativa_agentes_pyxcybsim.md;
* doc/cysim_prompts_roadmap.md;
* the final CybSim book roadmap and Phase 12 closeout;
* the final frame manifest, frame-manifest validation report, tutorial specification, author decision, tutorial validation campaigns, chapter-evidence/tutorial-dependency matrix, and book provenance;
* the current live CybSim source and repository metadata, read-only;
* the current PyxCybSim operational tools and schemas, read-only.

Requested phase:

Track K Phase C9 — freeze the post-book CybSim maintenance baseline.

Execute only C9. Do not implement the impact resolver, campaign generator, documentation checker, prompt extensions, developer guide, or any CybSim source change. Stop after C9.

Treat PyxCybSim and CybSim as independent Git repositories. Report root, branch, HEAD, and status --short separately before and after. Do not run git add, commit, checkout, switch, reset, restore, clean, branch creation, or destructive commands.

Preconditions:

* Book roadmap Phase 12 is DONE.
* Book roadmap Phase 8P is DONE.
* Tutorial reconstruction is created and validated.
* cybsim-frame-manifest-v1 is implemented, current, and validated.
* cybsim-validation-campaign-v1 is implemented and validated.
* Required manual GUI/scientific release gates are complete.

Editable:

* doc/cybsim_maintenance_baseline.md
* doc/cybsim_maintenance_baseline.json
* doc/cysim_prompts_roadmap.md, C9 closeout and C10 handoff only
* final book current-code-version/status links only when required and authorized
* durable logs under notes/agent-runs/, outside CYBSIM_ROOT

Read-only:

* all CybSim .mo, package.mo, package.order and Tutorial files;
* all current operational tools, tests and schemas;
* bundles, FMUs, notebooks and scientific results;
* final book chapters and annexes except the explicit status-link allowance.

Required work:

1. Resolve both repository identities and working-tree states.
2. Verify Phase 12 and 8P closeouts.
3. Locate the accepted current frame manifest/report, tutorial specification/decision, tutorial campaigns, chapter-evidence matrix, book edition, OpenModelica provenance and manual GUI evidence.
4. Recalculate hashes and verify every authority against the live CybSim HEAD.
5. Create cybsim-maintenance-baseline-v1 Markdown and JSON artifacts.
6. Distinguish current, historical, manual and future evidence.
7. Report every stale, missing, mismatched or unresolved authority.
8. Do not reconcile a mismatch by inventing evidence or changing source.
9. Update the roadmap with C9 result and a complete executable C10 prompt.

Validation:

* parse all JSON authorities;
* validate the frame manifest against live CybSim;
* verify hashes and repository-relative links;
* perform direct Markdown/JSON consistency checks;
* ensure outputs are outside CYBSIM_ROOT;
* run git diff --check independently in both tracked repositories.

Success requires one exact, reproducible post-book authority baseline with no unresolved required gate.

On success:

Track K Phase C9: DONE
Post-book maintenance baseline: FROZEN
Next executable phase: Track K Phase C10

On blocker:

Track K Phase C9: BLOCKED
Next executable phase: BLOCKED — recovery required

Stop after C9 and request explicit confirmation before C10.
```


---

## 8. Track O completion and handoff

Phase C8R2 fixed the canonical wrapper result-file command contract and reran the real OpenModelica C8 matrix comparison. The active OpenModelica runtime supports `fileNamePrefix`, not `resultFile`, so the matrix wrapper now requests an output prefix, reads the returned `resultFile`, and keeps artifacts under `notes/agent-runs/` outside the independent CybSim repository.

Current status:

```text
C7.5R1: DONE
Solver-tolerance contract: SUPPORTED
Legacy OM-1 baseline import: SUPPORTED
C7.5R2: DONE
Structured validation matrix: APPROVED
Canonical imported baseline: APPROVED
Structured matrix path: doc/cybsim_om_validation_matrix.json
Canonical baseline path: notes/agent-runs/2026-07-11/c75r2_legacy_import/cybsim_om1_legacy_baseline.json
C8: BLOCKED
OM-1 readiness report: BLOCKED
Original C8 blocking report path: notes/agent-runs/2026-07-12/c8_real_runtime_20260712/cybsim_om1_readiness_report.md
C8R1 blocking report path: notes/agent-runs/2026-07-12/c8r1_real_runtime_20260712/cybsim_om1_readiness_report.md
C8R1: DONE - variableFilter fixed and covered by tests
C8R1 rerun blocker: SIMULATE_FAILED for all four simulated entries because OpenModelica rejects simulate(..., resultFile=...)
C8R2: DONE - result-file contract fixed and covered by tests
Recovered C8 compare: PASS
OM-1 readiness report: PASS
Readiness report path: notes/agent-runs/2026-07-12/c8r2_real_runtime_20260712_retry/cybsim_om1_readiness_report.md
Track O: COMPLETE
Next executable phase: Book roadmap Phase 2
Book roadmap Phase 2: READY
```

The complete executable prompt for Book roadmap Phase 2 is recorded in `CybSim_book/plan_libro_cybsim.md`. Do not execute it without explicit user confirmation.

### Archived complete executable prompt for C8R2

> ARCHIVED - NOT EXECUTABLE. This prompt is retained only as traceability for the completed C8R2 recovery. The current executable phase is Book roadmap Phase 2 in `CybSim_book/plan_libro_cybsim.md`.

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Read and follow from the PyxCybSim repository root:

* AGENTS.md, if present
* .github/copilot-instructions.md
* .github/prompts/action-execute-roadmap-phases.prompt.md
* doc/cysim_prompts_roadmap.md
* doc/cysim_operational_layer_design.md, if present
* doc/guia_operativa_agentes_pyxcybsim.md
* doc/cybsim_validation_matrix_schema.md
* CybSim_book/plan_libro_cybsim.md
* CybSim_book/source_audit/modeling_approach_validation_matrix.md
* CybSim_book/source_audit/modeling_approach_om1_baseline.md
* CybSim_book/source_audit/om1_logs/om1_probe_report.json
* CybSim_book/source_audit/om1_logs/result_vars_*.json
* tools/agent/cybsim_validate_matrix.py
* tests/test_cybsim_validate_matrix.py
* doc/cybsim_om_validation_matrix.json
* notes/agent-runs/2026-07-11/c75r2_legacy_import/cybsim_om1_legacy_baseline.json
* notes/agent-runs/2026-07-12/c8r1_real_runtime_20260712/cybsim_validate_matrix_report.json
* notes/agent-runs/2026-07-12/c8r1_real_runtime_20260712/cybsim_om1_readiness_report.md

Requested phase:

Track O Phase C8R2 - Recover matrix simulation result-file contract and rerun C8

Execute only C8R2. Do not execute Book Phase 2. Do not execute the CybSim terminology migration. Do not modify any file in the independent CybSim repository. Do not modify CybSim .mo, package.mo, or package.order files. Do not modify core/models_mo unless the phase stops first to request explicit separate authorization. Stop after C8R2.

Repository boundary:

Treat PyxCybSim and CybSim as independent Git repositories. Before and after the phase, report independently:

* Git root
* branch
* HEAD
* status --short

Do not run git add, git commit, git checkout, git switch, git reset, git restore, git clean, or branch creation.

Objective:

Recover the second canonical matrix wrapper defect found by C8R1 and rerun the real OpenModelica C8 matrix comparison. C8R1 preserved regex `variableFilter` escaping, but OpenModelica v1.28.0-dev-125-g80b997969f rejects the wrapper's `simulate(..., resultFile=...)` argument. The wrapper must use the OpenModelica-supported result-file naming mechanism, keep all generated artifacts outside the independent CybSim repository, and still read the exact result file used for fingerprint extraction.

Required deliverables:

* focused fix in tools/agent/cybsim_validate_matrix.py or a local helper used by that tool only;
* focused tests in tests/test_cybsim_validate_matrix.py proving the simulation output-file command contract, the returned/read result-file path, and preservation of the C8R1 `variableFilter` fix;
* notes/agent-runs/YYYY-MM-DD/<run-id>/cybsim_validate_matrix_report.json;
* notes/agent-runs/YYYY-MM-DD/<run-id>/cybsim_validate_matrix.log;
* notes/agent-runs/YYYY-MM-DD/<run-id>/cybsim_om1_readiness_report.md;
* roadmap updates in doc/cysim_prompts_roadmap.md recording C8R2 status and either OM-1 PASS or the exact remaining blocker;
* CybSim_book/plan_libro_cybsim.md status/handoff update only.

Source authority:

1. CybSim_book/source_audit/modeling_approach_validation_matrix.md for approved scientific coverage, classes, grids, solver settings, variables, tolerances, and heavy-model policy.
2. doc/cybsim_om_validation_matrix.json for the approved executable matrix.
3. notes/agent-runs/2026-07-11/c75r2_legacy_import/cybsim_om1_legacy_baseline.json for the canonical pre-migration baseline.
4. tools/agent/cybsim_validate_matrix.py and doc/cybsim_validation_matrix_schema.md for the executable schema and CLI.
5. Live CybSim source, read-only.
6. notes/agent-runs/2026-07-12/c8r1_real_runtime_20260712/cybsim_validate_matrix_report.json for the observed C8R1 blocker.

Execution requirements:

* Use the canonical tools/agent wrappers.
* Preserve the existing matrix schema and baseline schema.
* Do not change the approved matrix content merely to hide the blocker.
* Do not overwrite, regenerate, or mutate the canonical baseline.
* Inspect the actual OpenModelica `simulate` command contract before changing the wrapper. Use the supported output naming mechanism rather than the unsupported `resultFile` parameter.
* Preserve the C8R1 non-path string quoting behavior for `variableFilter`; regex escapes must not be path-normalized or slash-converted.
* Preserve solver tolerance propagation.
* Keep result-file paths and `cd(...)` paths as paths, and write all generated artifacts outside the independent CybSim repository.
* Add tests that fail on `simulate(..., resultFile=...)` being generated for the active contract and that prove the matrix runner reads the expected result file.
* Run real OpenModelica validation; fake-first evidence is insufficient for C8 readiness.
* Consume doc/cybsim_om_validation_matrix.json exactly; do not broaden the matrix to the full CybSim library.
* Use the preserved pre-migration baseline at notes/agent-runs/2026-07-11/c75r2_legacy_import/cybsim_om1_legacy_baseline.json.
* Execute load, existence/restriction, checkModel, and instantiateModel according to the approved stages for every matrix entry.
* Simulate only the models with an approved simulate stage in the matrix.
* Compare fingerprints against the canonical baseline; do not substitute finiteness-only checks for numerical before/after comparison.
* Preserve the heavy-model skip policy: CybSim.UseCases.Papers.PBPK.frmRyu2022.fullMod requires checkModel and instantiateModel, but simulation remains optional/heavy unless separately authorized.
* Fail on unresolved exact-variable mismatches, missing required variables, incompatible grids, non-finite required values, or tolerance exceedances.
* Keep stochX.so non-gating unless a reproducible seed and deterministic event policy is already proven by preserved evidence. Do not invent a seed.
* Report PyxCybSim and CybSim Git roots, branches, HEADs, and status --short independently.
* Leave the terminology migration unexecuted.

Required validation:

Run:

conda run --no-capture-output -n om_env python tools/agent/env_check.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_cybsim_validate_matrix.py
conda run --no-capture-output -n om_env python tools/agent/cybsim_validate_matrix.py --mode validate --matrix doc/cybsim_om_validation_matrix.json --baseline notes/agent-runs/2026-07-11/c75r2_legacy_import/cybsim_om1_legacy_baseline.json --run-id <stable C8R2 precheck id>
conda run --no-capture-output -n om_env python tools/agent/cybsim_validate_matrix.py --mode compare --matrix doc/cybsim_om_validation_matrix.json --baseline notes/agent-runs/2026-07-11/c75r2_legacy_import/cybsim_om1_legacy_baseline.json --run-id <stable C8R2 real-runtime id>
git diff --check

Do not run capture mode unless the user explicitly authorizes a new post-change artifact. Do not overwrite the preserved pre-migration baseline.

Stop conditions:

Stop C8R2 and keep OM-1 blocked if:

* environment preflight fails;
* the output-file fix would require modifying CybSim source or core/models_mo;
* the matrix or canonical baseline cannot be loaded;
* static matrix/baseline compatibility fails;
* any required class path is unresolved;
* any required load/check/instantiate stage fails;
* a required simulation fails;
* fingerprints are missing, non-finite, grid-incompatible, or outside tolerance;
* a blocking fingerprint variable remains ambiguous or mismapped;
* stochX.so would be treated as blocking without seed/event evidence;
* logs or result artifacts would be written inside the independent CybSim repository;
* unrelated repository changes affect editable or authoritative files needed by C8;
* implementation would require modifying CybSim source or core/models_mo.

Roadmap update on success:

doc/cysim_prompts_roadmap.md must record:

C8R2: DONE
Recovered C8 compare: PASS
OM-1 readiness report: PASS
Track O: COMPLETE
Next executable phase: Book Phase 2

CybSim_book/plan_libro_cybsim.md must record only status/handoff:

Baseline real premigración: PASS
Canonical tooling recovery C7.5R1: DONE
Structured matrix materialization C7.5R2: DONE
Track O: COMPLETE
Puerta OM-1: PASS
Fase 2: READY

Roadmap update when blocked:

Keep OM-1 blocked, keep Fase 2 blocked, and record the concrete blocker and recovery prompt. A partial C8 run, fake-first run, finite-only run, or skipped comparison must not unlock Phase 2.

Only a real C8 readiness report with status PASS may unlock Book Phase 2, mark Track O complete, or mark OM-1 PASS.

Final closeout:

Report files inspected, files changed, Git status for both repositories, matrix path, canonical baseline path, schema versions, real-runtime commands and exit codes, OpenModelica/MSL provenance, class-stage results, simulation/fingerprint comparisons, heavy-model policy, stochX.so policy, readiness report path, warnings/blockers, and the next executable phase.

Stop after C8R2 and request explicit user confirmation before Book Phase 2 if the recovered C8 run passes.
```

### Archived complete executable prompt for C8R1

> ARCHIVED - NOT EXECUTABLE. This prompt is retained only as traceability for the completed C8R1 recovery. Track O is complete; the current executable phase is Book roadmap Phase 2 in `CybSim_book/plan_libro_cybsim.md`.

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Read and follow from the PyxCybSim repository root:

* AGENTS.md, if present
* .github/copilot-instructions.md
* .github/prompts/action-execute-roadmap-phases.prompt.md
* doc/cysim_prompts_roadmap.md
* doc/cysim_operational_layer_design.md, if present
* doc/guia_operativa_agentes_pyxcybsim.md
* doc/cybsim_validation_matrix_schema.md
* CybSim_book/plan_libro_cybsim.md
* CybSim_book/source_audit/modeling_approach_validation_matrix.md
* CybSim_book/source_audit/modeling_approach_om1_baseline.md
* CybSim_book/source_audit/om1_logs/om1_probe_report.json
* CybSim_book/source_audit/om1_logs/result_vars_*.json
* tools/agent/cybsim_validate_matrix.py
* tests/test_cybsim_validate_matrix.py
* doc/cybsim_om_validation_matrix.json
* notes/agent-runs/2026-07-11/c75r2_legacy_import/cybsim_om1_legacy_baseline.json
* notes/agent-runs/2026-07-12/c8_real_runtime_20260712/cybsim_validate_matrix_report.json
* notes/agent-runs/2026-07-12/c8_real_runtime_20260712/cybsim_om1_readiness_report.md

Requested phase:

Track O Phase C8R1 - Recover matrix simulation variableFilter quoting and rerun C8

Execute only C8R1. Do not execute Book Phase 2. Do not execute the CybSim terminology migration. Do not modify any file in the independent CybSim repository. Do not modify CybSim .mo, package.mo, or package.order files. Do not modify core/models_mo unless the phase stops first to request explicit separate authorization. Stop after C8R1.

Repository boundary:

Treat PyxCybSim and CybSim as independent Git repositories. Before and after the phase, report independently:

* Git root
* branch
* HEAD
* status --short

Do not run git add, git commit, git checkout, git switch, git reset, git restore, git clean, or branch creation.

Objective:

Recover the canonical matrix wrapper defect found by C8 and rerun the real OpenModelica C8 matrix comparison. The defect is that `tools/agent/cybsim_validate_matrix.py` builds `variableFilter` with regex escapes and then quotes it through a path-normalizing helper, converting backslash regex escapes into slash sequences that OpenModelica rejects.

Required deliverables:

* focused fix in tools/agent/cybsim_validate_matrix.py or a local helper used by that tool only
* focused tests in tests/test_cybsim_validate_matrix.py proving `variableFilter` preserves regex escaping and does not path-normalize non-path OpenModelica string literals
* notes/agent-runs/YYYY-MM-DD/<run-id>/cybsim_validate_matrix_report.json
* notes/agent-runs/YYYY-MM-DD/<run-id>/cybsim_validate_matrix.log
* notes/agent-runs/YYYY-MM-DD/<run-id>/cybsim_om1_readiness_report.md
* roadmap updates in doc/cysim_prompts_roadmap.md recording C8R1 status and either OM-1 PASS or the exact remaining blocker
* CybSim_book/plan_libro_cybsim.md status/handoff update only

Source authority:

1. CybSim_book/source_audit/modeling_approach_validation_matrix.md for approved scientific coverage, classes, grids, solver settings, variables, tolerances, and heavy-model policy.
2. doc/cybsim_om_validation_matrix.json for the approved executable matrix.
3. notes/agent-runs/2026-07-11/c75r2_legacy_import/cybsim_om1_legacy_baseline.json for the canonical pre-migration baseline.
4. tools/agent/cybsim_validate_matrix.py and doc/cybsim_validation_matrix_schema.md for the executable schema and CLI.
5. Live CybSim source, read-only.
6. notes/agent-runs/2026-07-12/c8_real_runtime_20260712/cybsim_validate_matrix_report.json for the observed C8 blocker.

Execution requirements:

* Use the canonical tools/agent wrappers.
* Preserve the existing matrix schema and baseline schema.
* Do not change the approved matrix content merely to hide the blocker.
* Do not overwrite, regenerate, or mutate the canonical baseline.
* Fix only the non-path OpenModelica string quoting needed by matrix simulation commands. Result-file paths and `cd(...)` paths must continue to be normalized as paths.
* Add tests that fail on the observed malformed slash-normalized filter, including exact variables with dots and array brackets.
* Run real OpenModelica validation; fake-first evidence is insufficient for C8 readiness.
* Consume doc/cybsim_om_validation_matrix.json exactly; do not broaden the matrix to the full CybSim library.
* Use the preserved pre-migration baseline at notes/agent-runs/2026-07-11/c75r2_legacy_import/cybsim_om1_legacy_baseline.json.
* Execute load, existence/restriction, checkModel, and instantiateModel according to the approved stages for every matrix entry.
* Simulate only the models with an approved simulate stage in the matrix.
* Compare fingerprints against the canonical baseline; do not substitute finiteness-only checks for numerical before/after comparison.
* Preserve the heavy-model skip policy: CybSim.UseCases.Papers.PBPK.frmRyu2022.fullMod requires checkModel and instantiateModel, but simulation remains optional/heavy unless separately authorized.
* Fail on unresolved exact-variable mismatches, missing required variables, incompatible grids, non-finite required values, or tolerance exceedances.
* Keep stochX.so non-gating unless a reproducible seed and deterministic event policy is already proven by preserved evidence. Do not invent a seed.
* Write all logs, result files, flattened models, fingerprints, and readiness artifacts outside the independent CybSim repository.
* Report PyxCybSim and CybSim Git roots, branches, HEADs, and status --short independently.
* Leave the terminology migration unexecuted.

Required validation:

Run:

conda run --no-capture-output -n om_env python tools/agent/env_check.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_cybsim_validate_matrix.py
conda run --no-capture-output -n om_env python tools/agent/cybsim_validate_matrix.py --mode validate --matrix doc/cybsim_om_validation_matrix.json --baseline notes/agent-runs/2026-07-11/c75r2_legacy_import/cybsim_om1_legacy_baseline.json --run-id <stable C8 precheck id>
conda run --no-capture-output -n om_env python tools/agent/cybsim_validate_matrix.py --mode compare --matrix doc/cybsim_om_validation_matrix.json --baseline notes/agent-runs/2026-07-11/c75r2_legacy_import/cybsim_om1_legacy_baseline.json --run-id <stable C8R1 real-runtime id>
git diff --check

Do not run capture mode unless the user explicitly authorizes a new post-change artifact. Do not overwrite the preserved pre-migration baseline.

Stop conditions:

Stop C8R1 and keep OM-1 blocked if:

* environment preflight fails;
* the quoting fix would require modifying CybSim source or core/models_mo;
* the matrix or canonical baseline cannot be loaded;
* static matrix/baseline compatibility fails;
* any required class path is unresolved;
* any required load/check/instantiate stage fails;
* a required simulation fails;
* fingerprints are missing, non-finite, grid-incompatible, or outside tolerance;
* a blocking fingerprint variable remains ambiguous or mismapped;
* stochX.so would be treated as blocking without seed/event evidence;
* logs or result artifacts would be written inside the independent CybSim repository;
* unrelated repository changes affect editable or authoritative files needed by C8;
* implementation would require modifying CybSim source or core/models_mo.

Roadmap update on success:

doc/cysim_prompts_roadmap.md must record:

C8R1: DONE
Recovered C8 compare: PASS
OM-1 readiness report: PASS
Track O: COMPLETE
Next executable phase: Book Phase 2

CybSim_book/plan_libro_cybsim.md must record only status/handoff:

Baseline real premigración: PASS
Canonical tooling recovery C7.5R1: DONE
Structured matrix materialization C7.5R2: DONE
Track O: COMPLETE
Puerta OM-1: PASS
Fase 2: READY

Roadmap update when blocked:

Keep OM-1 blocked, keep Fase 2 blocked, and record the concrete blocker and recovery prompt. A partial C8 run, fake-first run, finite-only run, or skipped comparison must not unlock Phase 2.

Only a real C8 readiness report with status PASS may unlock Book Phase 2, mark Track O complete, or mark OM-1 PASS.

Final closeout:

Report files inspected, files changed, Git status for both repositories, matrix path, canonical baseline path, schema versions, real-runtime commands and exit codes, OpenModelica/MSL provenance, class-stage results, simulation/fingerprint comparisons, heavy-model policy, stochX.so policy, readiness report path, warnings/blockers, and the next executable phase.

Stop after C8R1 and request explicit user confirmation before Book Phase 2 if the recovered C8 run passes.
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

- edit CybSim `.mo` source during C0-C18; C19 permits only the exact source scope explicitly authorized by the user;
- commit either repository;
- treat `CybSim/` as part of the outer Git repository;
- change PyxCybSim external runtime behavior;
- change `.experimentspec` or `.modelspec`;
- create or update FMUs as part of OM-1 bootstrap;
- modify notebooks;
- use `book/` for the CybSim book;
- require `cybsim_book/` before implementing Track O; Track K explicitly requires the completed post-book authority baseline;
- invent scientific validation variables, grids, tolerances, graph edges, tutorial dependencies, or documentation claims that are not supplied by current source, accepted manifests/specifications, or explicit user decisions.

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

Post-book lifecycle and prompt track:
C9 maintenance baseline
-> C10 synchronization methodology
-> C11 impact resolver
-> C12 campaign-template generator
-> C13 documentation consistency checker
-> C14 integrated workflow qualification
-> C15/C16 prompt-system design and implementation
-> C17 PyxCybSim-hosted developer guide
-> C18 read-only pilot
-> C19 controlled source-change pilot
-> C20 release synchronization and closeout
```

The key invariant is:

> PyxCybSim and CybSim are separate Git repositories even though `CybSim/` is physically nested under the PyxCybSim directory. Operational wrappers, prompt infrastructure, and evidence belong to PyxCybSim; authoritative Modelica sources and the canonical developer-facing CybSim documentation belong to the independent CybSim repository when explicitly authorized; book trees retain their separately declared ownership. Future changes must keep source, manifest, campaigns, tutorials, and documentation synchronized through versioned evidence.
