# PyxCybSim roadmap: external `.experimentspec` real-driver automation, notebook generation, and book/tutorial synchronization

**Status:** live roadmap for agent execution
**Owner:** PyxCybSim external Modelica/FMU + `.experimentspec` tooling layer
**Initial roadmap date:** 2026-06-27
**Recommended execution mode:** `ROADMAP_EXECUTION_MODE = stop_after_each_phase`

This document is a living roadmap. The agent must update it after each completed phase, recording what was changed, the exact validation commands, exit codes, relevant log paths, and the next implementation prompt. The roadmap is intentionally source-first: declarative sources and generated artifacts must not be conflated.

---

## 1. Scope and objective

The objective is to make the external `.experimentspec` workflow easy for users while preserving PyxCybSim's backend boundaries:

```text
.experimentspec source
  -> generated external scaffold
  -> user-owned real-runtime driver generated from a reusable template
  -> editable tutorial notebook generated from that driver
  -> tutorial/book documentation synchronized with executable artifacts
```

The desired final user workflow is:

```powershell
conda run --no-capture-output -n om_env python scripts/experimentspec_generate.py `
  experiments/tutorial/bicmpk/external_om_bicmpk_single_run.experimentspec `
  --overwrite

conda run --no-capture-output -n om_env python scripts/experimentspec_generate_real_driver.py `
  experiments/tutorial/bicmpk/external_om_bicmpk_single_run.experimentspec

conda run --no-capture-output -n om_env python scripts/experimentspec_py_to_notebook.py `
  experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.py `
  --mode external-real `
  --overwrite
```

The implementation pattern is:

```text
Solution B over Solution C

B: user-visible generation of a user-owned runtime driver from a template.
C: reusable internal helper that contains shared real-runtime driver logic.
```

Thus the user sees a concise generated driver template, while common runtime policy lives in reusable code rather than being duplicated across every tutorial driver.

### 1.1 Target capability

The target capability is a reproducible, source-first automation chain where a user can start from an external `.experimentspec`, generate the regenerable scaffold, generate a short user-owned real-runtime driver, generate an editable notebook from that driver, and then synchronize tutorial/book documentation with the checked-in executable artifacts.

The final workflow must make all boundaries inspectable:

- source declaration: `.experimentspec`;
- generated and regenerable execution scaffold: `scripts/experimentspec_generate.py`;
- user-owned real-runtime driver: generated once from a template and editable by the user;
- reusable real-runtime helper: common Direct OM / FMU policy in `core/models_mo`;
- editable notebook: generated from a Python driver without importing or executing it during generation;
- validation/tooling: canonical wrappers under `tools/agent/`;
- tutorial/book documentation: synchronized only after executable artifacts stabilize.

The roadmap is not trying to make `.experimentspec` itself execute OpenModelica or FMPy during parsing, validation, lowering, or code generation. Real-runtime execution remains an explicit later step.

Current path note (2026-06-28): the real external tutorial artifacts now live
under `experiments/tutorial/ryu2022/` and `experiments/tutorial/bicmpk/`.
The path references in this living roadmap have been normalized to those
subfolder paths; historical log filenames may still contain the original
tutorial command names.

---

## 2. Current evidence and constraints

### 2.1 Existing generated scaffold contract

The generated external scaffold currently documents that it is produced by `scripts/experimentspec_generate.py`, uses the external execution path, exposes `prepare()` and `lower()` for explicit inspection, and requires explicit backend runner injection for execution. It must not fall back to the internal `run_experiment_spec_file(...)` route.

Observed scaffold responsibilities:

- parse and prepare the external descriptor;
- lower through the explicit external lowering path;
- summarize lowered external variables, exports, backend, and runtime;
- reject execution unless `fmu_runner` or `om_runner` is explicitly supplied;
- require explicit `dose_tables` when `EXTERNAL_EXPORTS` need export dose data;
- call `run_external_experiment_spec_file(...)` only with explicit runner arguments.

### 2.2 Existing real-runtime driver contract

The current `external_om_bicmpk_real_demo.py` is a hand-maintained real-runtime driver. It imports the generated scaffold, resolves the declared `package.mo`, checks optional `OMPython`, creates a real `OMSessionController`, constructs `OMDirectRuntimeBackend`, injects `_real_om_runner` into `scaffold.run(...)`, and reports `RESULT=PASSED`, `RESULT=SKIPPED`, or `RESULT=FAILED`.

That split is correct: the generated scaffold remains regenerable, while the runtime driver owns machine-specific real-runtime policy, skip/fail handling, and evidence printing.

### 2.3 Existing notebook generator contract

`scripts/experimentspec_py_to_notebook.py` currently generates an editable notebook scaffold from a Python runner. It deliberately does not import the runner, execute simulations, validate specifications, or run the notebook during generation.

The current generated notebook assumes an internal-runner shape:

```python
result = runner.run()
```

and then inspects:

```text
outcomes
datasets
dataset_artifacts
metric_artifacts
summary_artifacts
```

External real-runtime drivers instead expose or should expose external result sections such as:

```text
status
result / outcome
dataset_artifact
export_artifacts
diagnostics
provenance
runtime evidence fields such as result_file and working_directory
```

Therefore `experimentspec_py_to_notebook.py` needs an explicit external-real notebook mode rather than forcing external drivers into the internal result layout.

### 2.4 Book chapter context

The `.experimentspec` book chapter already describes the external contract, including `VERSION: 1.1`, `VERSION: 1.2`, `EXTERNAL_MODEL`, `EXTERNAL_RUNTIME`, `EXTERNAL_VARIABLES`, `EXTERNAL_INPUT_TRAJECTORIES`, generated scaffold versus runtime driver, and real FMU/OpenModelica tutorial examples. It must be synchronized after the implementation stabilizes.

The companion external Modelica/FMU chapter is referenced as the API/runtime-contract chapter. The `.experimentspec` chapter should remain the source-language, validation, lowering, runner-injection, and grammar/reference chapter.

### 2.5 Repository anchors inspected for this roadmap

The roadmap has been aligned with these repository anchors:

- prompt contract: `.github/prompts/action-plan-roadmap.prompt.md`;
- execution contract: `.github/prompts/action-execute-roadmap-phases.prompt.md`;
- dominant workflow prompt: `.github/prompts/flow-sim-modelica.prompt.md`;
- secondary workflow prompts: `.github/prompts/flow-study.prompt.md`, `.github/prompts/create-experiment-spec.prompt.md`;
- current scaffold generator: `scripts/experimentspec_generate.py`;
- current notebook generator: `scripts/experimentspec_py_to_notebook.py`;
- current tutorial validation helper: `tools/agent/run_external_tutorials.py`;
- current Direct OM real driver: `experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.py`;
- current FMU real driver: `experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.py`;
- current external tutorial specs/scaffolds under `experiments/tutorial/`;
- current test anchors under `tests/test_external_*`, `tests/test_experiment_spec_external_*`, `tests/test_experimentspec_*`, and `tests/test_external_tutorial_validation_tool.py`;
- book source root: `DocSources/`, with `DocSources/chapters/10_modelica_integration.tex` and `DocSources/chapters/11_experimentspec_dsl.tex`;
- local LaTeX route, if a book phase is executed: `.github/prompts/latex-operational-local.prompt.md`.

### 2.6 Affected layers and source-of-truth map

| Layer | Source-of-truth artifacts | Generated or derived artifacts | Editing rule |
|---|---|---|---|
| Declarative experiment specs | `experiments/tutorial/*.experimentspec`, parser/IR/validator/lowering under `core/scenarios/experiment_specs/` | generated scaffold `.py` runners | Edit source specs or generator, not generated scaffolds, unless the phase explicitly regenerates them. |
| External runtime helper layer | `core/models_mo/external_real_driver.py` after Phase 1 | runtime reports and local result files | Keep optional runtime imports lazy and runner injection explicit. |
| User-owned real drivers | `experiments/tutorial/*_real_demo.py` | local runtime outputs under `experiments/generated_outputs/` | Generated once by template tooling; not overwritten by default. |
| Notebook generation tooling | `scripts/experimentspec_py_to_notebook.py` | `experiments/tutorial/*_real_demo.ipynb` | Generator must not import or execute drivers. Notebook edits must be notebook-aware if performed manually. |
| Tutorial validation tooling | `tools/agent/run_external_tutorials.py` and focused tests | logs under `notes/agent-runs/YYYY-MM-DD/` | Keep fake-first and real-runtime evidence separate. |
| Book/documentation | `DocSources/chapters/10_modelica_integration.tex`, `DocSources/chapters/11_experimentspec_dsl.tex` | `DocSources/main.pdf`, LaTeX auxiliaries | Update only after executable tutorial contracts stabilize; compile using the local LaTeX prompt route. |

### 2.7 Global phase gates

Every implementation phase must preserve these gates before the roadmap can advance:

- generated scaffolds are regenerated from `.experimentspec` sources or left untouched;
- real-runtime evidence is never inferred from fake-first tests;
- optional runtime skips are reported as skips with reason, not hidden as passes;
- notebook generation does not import or execute the target driver;
- no parser, validator, lowering, execution, dataset, metric, or native Python simulation semantics are changed outside the phase scope;
- validation uses canonical `tools/agent/` wrappers when available;
- the roadmap is updated after each phase with exact commands, exit codes, log paths, status, and the next implementation prompt.

---

## 3. Non-goals

Do not implement any of the following in this roadmap unless a later explicit roadmap revision adds them:

1. Do not make generated external scaffolds choose a real or fake runner automatically.
2. Do not run OpenModelica, FMPy, R, PKNCA, or NONMEM during parsing, validation, lowering, or code generation.
3. Do not move runtime preflight, machine-local paths, plotting, notebook narration, or skip/fail policies into generated scaffolds.
4. Do not edit generated scaffolds manually when the `.experimentspec` source or generator is authoritative.
5. Do not silently construct `dose_tables` for `EXTERNAL_EXPORTS`; dose tables remain explicit post-simulation export data.
6. Do not treat fake-first evidence as real runtime evidence.
7. Do not change native Python simulation semantics to support external runtime behavior.
8. Do not change `.experimentspec` grammar unless a phase explicitly states so.
9. Do not silently alter Modelica class names, FMU paths, wrapper names, table bindings, variable names, units, time units, time grids, output aliases, parameter overrides, or export semantics.

---

## 4. Architectural decision record

### ADR-1: Generated scaffold remains regenerable and policy-free

The scaffold generated from `.experimentspec` remains a thin, reproducible, regenerable wrapper around the external experiment-spec API. It may expose inspection helpers and `run(...)` with explicit runner injection. It must not contain local runtime discovery, preflight, skip/fail policy, or tutorial-specific narration.

### ADR-2: Real-runtime driver is user-owned

The real-runtime driver is a user-owned operational artifact. It can be generated once from a template, but it is not overwritten by default. The user may edit it to adapt local paths, outputs, plots, or notebook-friendly helpers.

As implemented in `scripts/experimentspec_generate_real_driver.py`, generation
parses enough of an external `.experimentspec` to confirm the external contract
and classify the backend, then emits driver source. It does not import the
generated scaffold, lower or validate the declaration, execute OpenModelica or
FMU backends, build datasets, create exports, or compile notebooks. After
generation, manual content may include selected evidence variables and aliases,
tutorial constants, plotting/notebook helpers, output directories, result
prefixes, `build_exports=True` plus explicit dose-table policy, and
environment-specific path/running policy. The default output name is
`<spec-stem>_real_demo.py`; `--output` supplies a full path, `--output-dir`
supplies a directory, `--driver-name` supplies a filename, and `--overwrite` is
required before replacing an existing user-owned driver.

Phase 1 comparison against the current generator classified the checked-in
`experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.py` and
`experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.py` drivers as
manually maintained but template-compatible. They retain the generated helper
shape and entry points while keeping tutorial-specific docstrings and constants.

### ADR-3: Common real-driver logic belongs in a reusable module

Repeated logic for path resolution, optional runtime checks, Direct OM / FMU runner construction, structured pass/skip/fail reporting, result evidence extraction, and CLI handling belongs in a reusable module, initially proposed as:

```text
core/models_mo/external_real_driver.py
```

The driver template should import this helper and remain short.

### ADR-4: External-real notebooks need an explicit mode

A generated external-real notebook should inspect `RealExternalRunReport` and external result artifacts. It should not reuse only the internal experiment notebook sections. The notebook generator should support a mode such as:

```text
--mode internal          # existing behavior, default
--mode external-real     # new external real-runtime driver behavior
```

### ADR-5: Fake-first and real-runtime evidence remain distinct

Fake-first tutorials prove parser/lowering/binding/dataset/export contracts without requiring optional runtimes. Real-runtime tutorials prove that the local FMU/OpenModelica stack can execute the external model. Both are useful and must remain explicitly labeled.

---

## 5. Phase plan overview

| Phase | Status | Main result | Primary layer |
|---:|---|---|---|
| 0 | Closed by roadmap | Design decision: B over C | planning |
| 1 | Completed | Direct OM reusable real-driver helper + biCmpPK driver refactor | `core/models_mo` + tutorial driver |
| 2 | Completed | Extend helper to FMU and refactor Ryu2022 FMU driver | `core/models_mo` + tutorial driver |
| 3 | Completed | Generate user-owned real-driver templates from external `.experimentspec` | `scripts/` tooling |
| 4 | Completed | Add `external-real` mode to `.py -> .ipynb` generator | `scripts/` notebook tooling |
| 5 | Completed | Regenerate/validate external tutorial drivers and notebooks | `experiments/tutorial` |
| 6 | Completed | Update external tutorial validation tooling and tutorial inventory | `tools/agent` + tests |
| 7 | Completed | Update book tutorial artifacts and external examples | `experiments/tutorial` + notebooks |
| 8 | Ready to implement | Update LaTeX book chapters and compile book | `DocSources` / `Docsources` |
| 9 | Planned | Final full-scope validation and handoff report | tests/docs/release |

---

## 6. Detailed phases

## Phase 1 — Direct OM reusable real-driver helper and biCmpPK driver refactor

**Status:** completed
**Goal:** introduce a reusable real-driver helper for Direct OpenModelica and reduce `external_om_bicmpk_real_demo.py` to a thin, user-owned driver using that helper.

### 6.1.1 Design contract

Implement a reusable helper module, proposed path:

```text
core/models_mo/external_real_driver.py
```

Initial scope is Direct OpenModelica only. FMU support is deliberately deferred to Phase 2 to keep the first patch small.

The helper should provide a minimal public surface such as:

```python
@dataclass(frozen=True)
class RealExternalDriverOptions:
    output_dir_name: str
    output_dir: Path | None = None
    result_prefix: str | None = None
    build_dataset: bool = True
    build_exports: bool = False
    skip_on_missing_runtime: bool = True
    query_variable_metadata: bool | None = None

@dataclass(frozen=True)
class RealExternalRunReport:
    status: Literal["passed", "skipped", "failed"]
    result: Any | None
    reason: str | None
    evidence: Mapping[str, Any]

class RealExternalDriverSkip(RuntimeError):
    ...

def run_real_from_scaffold(scaffold: Any, *, options: RealExternalDriverOptions) -> Any:
    ...

def run_report_from_scaffold(scaffold: Any, *, options: RealExternalDriverOptions) -> RealExternalRunReport:
    ...

def main_from_scaffold(scaffold: Any, *, options: RealExternalDriverOptions, argv: Sequence[str] | None = None) -> int:
    ...
```

Exact names may be adjusted if existing project naming conventions suggest better alternatives, but the boundary must remain the same.

### 6.1.2 Required behavior

The helper must:

- call `scaffold.prepare()` to derive lowered external model/runtime information;
- resolve `package_path` from the lowered external descriptor;
- preserve relative path resolution against the repository root;
- check whether `OMPython` is importable before real Direct OM execution;
- preserve caller-owned working directories;
- create missing working directories explicitly;
- normalize mutually exclusive time-grid fields exactly as the current driver does;
- create and close a real `OMDirectRuntimeBackend` safely;
- call `scaffold.run(om_runner=..., build_dataset=..., build_exports=...)`;
- return a structured report for notebooks/tooling;
- preserve existing CLI markers: `RESULT=PASSED`, `RESULT=SKIPPED`, `RESULT=FAILED`;
- preserve evidence fields printed by the existing biCmpPK driver: spec path, package path, model class or model knowledge id when available, variable/source alias, parameter override when discoverable, number of time samples, first/last selected values, result file, working directory.

The helper must not:

- import `OMPython` at module import time;
- execute OpenModelica during parse/prepare/lower;
- infer scientific semantics not declared in `.experimentspec`;
- mutate the generated scaffold;
- overwrite or edit `.experimentspec` source files;
- construct fake evidence for real-runtime paths.

### 6.1.3 Implementation tasks

1. Inspect the current Direct OM driver, generated scaffold, external execution APIs, Direct OM runtime APIs, and existing tests.
2. Add `core/models_mo/external_real_driver.py` with import-safe dataclasses, skip/fail exceptions, Direct OM runner construction, report construction, and CLI marker printing.
3. Refactor the biCmpPK real driver to delegate real-runtime policy to the helper while keeping user-owned constants and tutorial-specific selected evidence concise.
4. Add or update focused tests for helper behavior, driver public entry points, skip/fail/pass marker behavior, and import safety without `OMPython`.
5. Leave FMU helper support, notebook generation, scaffold generation, and book updates out of this phase.

### 6.1.4 Editable files

```text
core/models_mo/external_real_driver.py
core/models_mo/__init__.py
experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.py
tests/test_external_om_bicmpk_real_demo.py
tests/test_external_real_driver.py
doc/pyxcybsim_external_driver_notebook_roadmap.md
```

`core/models_mo/__init__.py` is editable only if a public package export is needed. The roadmap file is editable only for the phase completion note and next prompt.

### 6.1.5 Read-only context files

```text
experiments/tutorial/bicmpk/external_om_bicmpk_single_run.py
experiments/tutorial/bicmpk/external_om_bicmpk_single_run.experimentspec
scripts/experimentspec_generate.py
core/scenarios/experiment_specs/external_execution.py
core/models_mo/om_runtime.py
core/models_mo/om_session.py
core/models_mo/config.py
tools/agent/run_external_tutorials.py
.github/prompts/action-execute-roadmap-phases.prompt.md
.github/prompts/flow-sim-modelica.prompt.md
.github/prompts/module-extend-python.prompt.md
```

### 6.1.6 Driver refactor contract

Refactor:

```text
experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.py
```

so it becomes a concise user-owned driver, conceptually:

```python
try:
    from . import external_om_bicmpk_single_run as scaffold
except ImportError:
    import external_om_bicmpk_single_run as scaffold

from core.models_mo.external_real_driver import (
    RealExternalDriverOptions,
    main_from_scaffold,
    run_real_from_scaffold,
    run_report_from_scaffold,
)

OPTIONS = RealExternalDriverOptions(
    output_dir_name="external_om_bicmpk_real_demo",
    build_dataset=True,
    build_exports=False,
)

def run_real():
    return run_real_from_scaffold(scaffold, options=OPTIONS)

def run_report():
    return run_report_from_scaffold(scaffold, options=OPTIONS)

def run():
    return run_report()

def main(argv=None) -> int:
    return main_from_scaffold(scaffold, options=OPTIONS, argv=argv)

if __name__ == "__main__":
    raise SystemExit(main())
```

The exact body may differ, but the driver should no longer duplicate low-level Direct OM runner construction.

### 6.1.7 Tests

Add or update focused tests. Candidate files:

```text
tests/test_external_om_bicmpk_real_demo.py
tests/test_external_real_driver.py
```

Required test coverage:

- missing `OMPython` produces skip status and CLI exit code `0`;
- missing `package.mo` produces skip status and CLI exit code `0`;
- unexpected real backend error produces fail status and CLI exit code `1`;
- a fake monkeypatched real runner path can produce a pass report without importing `OMPython` directly;
- generated scaffold remains unmodified;
- driver exposes `run_real()`, `run_report()`, `run()`, and `main()`;
- CLI output still includes stable `RESULT=...` markers.

### 6.1.8 Validation commands

Minimum validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py

conda run --no-capture-output -n om_env python tools/agent/run_tests.py `
  --scope sandbox `
  --paths tests/test_external_om_bicmpk_real_demo.py
```

If a new helper test file is added:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py `
  --scope sandbox `
  --paths tests/test_external_real_driver.py tests/test_external_om_bicmpk_real_demo.py
```

Optional real-runtime smoke, only after preflight:

```powershell
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu

conda run --no-capture-output -n om_env python tools/agent/run_tests.py `
  --scope modelica `
  --paths tests/test_external_om_bicmpk_real_demo.py
```

### 6.1.9 Acceptance criteria

Phase 1 is complete only if:

- `external_om_bicmpk_real_demo.py` is shorter and delegates common logic to `core.models_mo.external_real_driver`;
- old CLI behavior is preserved for pass/skip/fail;
- the helper remains import-safe without OMPython;
- no generated scaffold is manually edited;
- focal sandbox tests pass;
- this roadmap is updated with exact commands, exit codes, logs, and the next phase prompt.

### 6.1.10 Risks and mitigations

- Risk: the helper may accidentally import optional runtime packages at module import time. Mitigation: tests must simulate missing `OMPython` and import the helper.
- Risk: pass/skip/fail CLI markers may drift and break `run_external_tutorials.py`. Mitigation: assert stable markers in tests.
- Risk: the helper may become too tutorial-specific. Mitigation: keep tutorial-specific constants in the driver and generic behavior in `core/models_mo/external_real_driver.py`.
- Risk: real-runtime errors may be misclassified as skips. Mitigation: missing runtime or missing package paths may skip; unexpected backend errors must fail.

### 6.1.11 Explicit exclusions and dependencies

Exclusions: FMU support, driver-template generation, notebook-generation changes, `.experimentspec` grammar changes, generated scaffold edits, book updates, and real-runtime validation unless preflight succeeds.

Dependencies: current generated external scaffold contract, Direct OM runtime APIs, and existing biCmpPK tutorial `.experimentspec`.

### 6.1.12 Completion note — 2026-06-27

Phase 1 was completed.

Files changed:

```text
core/models_mo/external_real_driver.py
experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.py
tests/test_external_real_driver.py
tests/test_external_om_bicmpk_real_demo.py
doc/pyxcybsim_external_driver_notebook_roadmap.md
```

Implementation summary:

- Added `core.models_mo.external_real_driver` with import-safe Direct OM real-runtime helpers, `RealExternalDriverOptions`, `RealExternalRunReport`, `RealExternalDriverSkip`, `run_real_from_scaffold(...)`, `run_report_from_scaffold(...)`, and `main_from_scaffold(...)`.
- Refactored `experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.py` into a concise user-owned driver that delegates runtime execution, skip/fail behavior, and CLI marker printing to the helper.
- Added sandbox tests for missing `OMPython`, missing `package.mo`, unexpected backend failure, monkeypatched pass path without importing `OMPython`, CLI markers, and generated scaffold policy separation.

Contracts preserved:

- The generated scaffold `experiments/tutorial/bicmpk/external_om_bicmpk_single_run.py` was not edited.
- The `.experimentspec` source was not edited.
- Direct OM runner injection remains explicit through `scaffold.run(om_runner=...)`.
- Optional runtime imports remain lazy; importing the helper or driver does not import `OMPython`.
- CLI markers `RESULT=PASSED`, `RESULT=SKIPPED`, and `RESULT=FAILED` are preserved.
- Validation evidence is sandbox only; no real-runtime success is claimed.

Validation:

```powershell
conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"
```

Exit code: `0`. Log path: none; command printed `core_origin` from this checkout.

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py
```

Exit code: `0`. Log path: none; command completed with `REQUIRED_FAILURES=0`.

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_external_real_driver.py tests/test_external_om_bicmpk_real_demo.py
```

First run exit code: `1`. Log path:

```text
notes/agent-runs/2026-06-27/pytest_sandbox_tests_test_external_real_driver.py_tests_test_external_om_bicmpk_real_demo.py_180603.log
```

Classification: stale test/monkeypatch mismatch. The test patched an old helper-module reference after the helper import-safety test reloaded `core.models_mo.external_real_driver`, and on this machine that allowed a real Direct OM path to run. The test was corrected to patch the current helper module from `sys.modules`.

Final run exit code: `0`. Log path:

```text
notes/agent-runs/2026-06-27/pytest_sandbox_tests_test_external_real_driver.py_tests_test_external_om_bicmpk_real_demo.py_180725.log
```

Next phase: Phase 2 — FMU support in reusable real-driver helper.

---

## Phase 2 — FMU support in reusable real-driver helper

**Status:** completed
**Goal:** extend the helper to support real FMU drivers and refactor `external_fmu_ryu2022_real_demo.py` to use the same infrastructure.

### Objective and rationale

Phase 2 generalizes the Phase 1 helper so real FMU tutorials and real Direct OM tutorials share one report, CLI, skip/fail, and evidence contract. This keeps later driver-template generation simple because the generated template can select backend-specific options without duplicating runtime policy.

### Scope

In scope:

- FMU path resolution from the lowered external descriptor;
- lazy `fmpy` availability checks;
- explicit `fmu_runner` injection into generated external scaffolds;
- structured `RealExternalRunReport` support for FMU runs;
- Ryu2022 real driver refactor to the shared helper;
- focused sandbox tests with monkeypatched fake real-runtime behavior.

Out of scope:

- changing `.experimentspec` grammar or lowering;
- regenerating tutorial scaffolds or notebooks;
- adding driver-template generation;
- requiring real FMPy/OpenModelica execution in sandbox validation.

### Editable files

```text
core/models_mo/external_real_driver.py
experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.py
tests/test_external_fmu_ryu2022_real_demo.py
tests/test_external_real_driver.py
doc/pyxcybsim_external_driver_notebook_roadmap.md
```

### Read-only context files

```text
experiments/tutorial/ryu2022/external_fmu_ryu2022_single_run.py
experiments/tutorial/ryu2022/external_fmu_ryu2022_single_run.experimentspec
experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.py
core/models_mo/external_runner.py
core/models_mo/fmu_runtime.py
core/scenarios/experiment_specs/external_execution.py
tools/agent/run_external_tutorials.py
tests/test_external_om_bicmpk_real_demo.py
```

### Implementation tasks

Extend `core/models_mo/external_real_driver.py` with FMU support:

- resolve declared FMU path;
- check `fmpy` availability lazily;
- inject `run_fmu_external` into the generated scaffold;
- preserve pass/skip/fail markers;
- preserve evidence fields for FMU path, variable alias, result length, backend, and result provenance.

Refactor `experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.py` to expose the same notebook/tooling entry points as the Direct OM driver:

```text
run_real()
run_report()
run()
main(argv=None)
```

The driver may keep tutorial-specific selected variable/alias constants, but FMU path resolution, skip/fail policy, runner construction, and report formatting should be delegated to the helper.

### Public/internal contracts

- `RealExternalRunReport.status` values remain `passed`, `skipped`, or `failed`.
- Missing FMU file or missing `fmpy` is a skip by default with CLI exit code `0`.
- Unexpected runtime errors are failures with CLI exit code `1`.
- Existing `RESULT=PASSED`, `RESULT=SKIPPED`, and `RESULT=FAILED` markers remain stable.
- The helper remains import-safe without `fmpy`, `OMPython`, or OpenModelica installed.
- FMU evidence must not claim real-runtime execution when only a monkeypatched or fake runner path was used.

### Validation

Minimum validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py

conda run --no-capture-output -n om_env python tools/agent/run_tests.py `
  --scope sandbox `
  --paths tests/test_external_real_driver.py tests/test_external_fmu_ryu2022_real_demo.py
```

Optional real-runtime validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode real-runtime --only external_fmu_ryu2022_real_demo
```

### Acceptance criteria

- FMU and Direct OM real drivers share the same helper-level report and CLI policy.
- `external_fmu_ryu2022_real_demo.py` remains concise and user-owned.
- Focal sandbox tests pass without requiring `fmpy` to be installed.
- Real-runtime validation, if run, is clearly labeled as real-runtime and reports preflight outcome.
- The roadmap records commands, exit codes, logs, and a Phase 3 prompt.

### Risks and mitigations

- Risk: FMU helper behavior may accidentally depend on local FMU availability. Mitigation: sandbox tests monkeypatch the runner and missing-file paths.
- Risk: FMU and OM evidence schemas may diverge too much for notebooks. Mitigation: keep common fields in `RealExternalRunReport.evidence` and backend-specific fields additive.
- Risk: optional runtime skips could hide true code regressions. Mitigation: only missing runtime/file is skip; unexpected helper or scaffold errors fail.

### Dependencies

Depends on Phase 1 helper structure and current generated FMU scaffold contract.

### 6.2.1 Completion note — 2026-06-27

**Status:** completed.

**Files changed:**

- `core/models_mo/external_real_driver.py`
- `experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.py`
- `tests/test_external_real_driver.py`
- `tests/test_external_fmu_ryu2022_real_demo.py`
- `doc/pyxcybsim_external_driver_notebook_roadmap.md`

**Implementation summary:**

- Extended `run_real_from_scaffold(...)` so it selects the declared external backend from `scaffold.prepare()` and supports both Direct OpenModelica and FMU descriptors.
- Added FMU path resolution against `project_root()`, lazy `fmpy` availability checks, missing-FMU skip behavior, explicit `scaffold.run(fmu_runner=...)` injection, and additive FMU evidence fields including `BACKEND`, `BACKEND_NAME`, `FMU`, variable alias, sample count, first/last selected values, and provenance-derived paths.
- Refactored `experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.py` into a concise user-owned driver exposing `run_real()`, `run_report()`, `run()`, and `main(argv=None)` through the shared helper.
- Added focused sandbox tests for import safety without `fmpy`/`OMPython`, missing `fmpy`, missing FMU file, monkeypatched FMU pass path, unexpected FMU failure, and Ryu2022 driver entry points.

**Contracts preserved:**

- Generated scaffolds and `.experimentspec` sources were not edited.
- Runtime execution remains explicit through injected `fmu_runner` or `om_runner`; no internal execution fallback was added.
- Optional runtime/file absence is reported as `RESULT=SKIPPED` with CLI exit code `0`; unexpected backend errors are `RESULT=FAILED` with CLI exit code `1`.
- Direct OM helper behavior and the Phase 1 driver entry points remain compatible.
- No external `.experimentspec` grammar, lowering, notebook, LaTeX, native scenario execution, units, time grid, solver, dataset, export, or metrics semantics were changed.

**Validation evidence:**

- Import-origin check: `conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"` — exit code `0`; no log file.
- Environment check: `conda run --no-capture-output -n om_env python tools/agent/env_check.py` — exit code `0`; no log file; `REQUIRED_FAILURES=0`.
- Phase 2 focused sandbox tests: `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_external_real_driver.py tests/test_external_fmu_ryu2022_real_demo.py` — exit code `0`; log `notes/agent-runs/2026-06-27/pytest_sandbox_tests_test_external_real_driver.py_tests_test_external_fmu_ryu2022_real_demo.py_181911.log`.
- Direct OM compatibility sandbox test: `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_external_om_bicmpk_real_demo.py` — exit code `0`; log `notes/agent-runs/2026-06-27/pytest_sandbox_tests_test_external_om_bicmpk_real_demo.py_181940.log`.

**Validation type:** static/readback plus sandbox tests. Optional real-runtime validation was not run in this phase; no real FMPy/OpenModelica execution evidence is claimed.

**Next phase:** Phase 3 — Generate user-owned real-runtime driver templates.

---

## Phase 3 — Generate user-owned real-runtime driver templates

**Status:** completed
**Goal:** add a user-facing script that generates a concise real-driver template beside an external `.experimentspec` or generated scaffold.

### Objective and rationale

Phase 3 turns the helper and refactored tutorial drivers into a repeatable user workflow. The new script should generate a short user-owned driver that is safe to edit, deterministic, and backend-aware, while keeping the generated scaffold regenerable and policy-free.

### Proposed command

```powershell
conda run --no-capture-output -n om_env python scripts/experimentspec_generate_real_driver.py `
  experiments/tutorial/bicmpk/external_om_bicmpk_single_run.experimentspec
```

Optional flags:

```text
--output PATH
--output-dir PATH
--overwrite
--dry-run
--driver-name NAME
--backend openmodelica|fmu|auto
--build-dataset true|false
--build-exports true|false
```

### Scope

In scope:

- a new CLI under `scripts/` for real-driver template generation;
- backend detection from the parsed external `.experimentspec` and lowered or declarative external model metadata when needed;
- deterministic text generation with stable imports, newline handling, and source comments;
- `--dry-run`, `--overwrite`, `--output`, and `--output-dir` behavior matching repository CLI conventions;
- tests that generation does not import generated scaffolds or execute runtimes.

Out of scope:

- generating or overwriting notebooks;
- executing OpenModelica, FMPy, or fake runners;
- changing `scripts/experimentspec_generate.py` scaffold behavior except for small shared helper reuse if truly needed;
- generating drivers for non-external `.experimentspec` files.

### Editable files

```text
scripts/experimentspec_generate_real_driver.py
tests/test_experimentspec_generate_real_driver_script.py
tests/test_experimentspec_tooling_external.py
doc/pyxcybsim_external_driver_notebook_roadmap.md
```

Optional only if shared generator utilities are introduced:

```text
scripts/experimentspec_generate.py
```

### Read-only context files

```text
scripts/experimentspec_generate.py
experiments/tutorial/bicmpk/external_om_bicmpk_single_run.experimentspec
experiments/tutorial/bicmpk/external_om_bicmpk_single_run.py
experiments/tutorial/ryu2022/external_fmu_ryu2022_single_run.experimentspec
experiments/tutorial/ryu2022/external_fmu_ryu2022_single_run.py
experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.py
experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.py
core/scenarios/experiment_specs/parser.py
core/scenarios/experiment_specs/ir.py
core/scenarios/experiment_specs/external_execution.py
core/models_mo/external_real_driver.py
```

### Implementation tasks

The script must:

- accept only external `.experimentspec` sources;
- parse enough to classify backend and infer the colocated scaffold module name;
- not execute the external runtime;
- not validate by running OpenModelica/FMPy;
- not overwrite existing drivers unless `--overwrite` is provided;
- generate a header stating that the driver is user-owned and safe to edit;
- produce a driver that imports the generated scaffold and delegates to `core.models_mo.external_real_driver`;
- use deterministic output text and stable newline handling.

The generated driver should include:

- `SPEC_PATH` or comments pointing to the source `.experimentspec`;
- robust relative import with script-execution fallback;
- backend-specific `RealExternalDriverOptions`;
- `run_real()`, `run_report()`, `run()`, and `main(argv=None)` entry points;
- no hardcoded local machine paths beyond deterministic default output directory naming;
- no fake-runner defaults.

### Public/internal contracts

- Existing generated scaffolds remain the source-generated execution wrappers.
- The generated real driver is user-owned and is not overwritten unless `--overwrite` is passed.
- Generation may parse source declarations but must not lower into runtime execution or call optional runtimes.
- Driver names must be deterministic; default should be `<spec-stem>_real_demo.py` unless `--driver-name` or `--output` says otherwise.
- Backend `auto` must reject unsupported or ambiguous external backends with a classified user-facing error.

### Validation

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py

conda run --no-capture-output -n om_env python tools/agent/run_tests.py `
  --scope sandbox `
  --paths tests/test_experimentspec_tooling_external.py tests/test_experimentspec_generate_real_driver_script.py
```

Optional dry-run smoke commands, if useful during implementation:

```powershell
conda run --no-capture-output -n om_env python scripts/experimentspec_generate_real_driver.py `
  experiments/tutorial/bicmpk/external_om_bicmpk_single_run.experimentspec `
  --dry-run

conda run --no-capture-output -n om_env python scripts/experimentspec_generate_real_driver.py `
  experiments/tutorial/ryu2022/external_fmu_ryu2022_single_run.experimentspec `
  --dry-run
```

### Acceptance criteria

- The script exists and is covered by focused sandbox tests.
- Non-external specs are rejected with a clear error.
- Existing outputs are protected unless `--overwrite` is used.
- Generated Direct OM and FMU driver text imports the shared helper and exposes the required entry points.
- Generation performs no runtime execution and does not import generated scaffolds.
- The roadmap records commands, exit codes, logs, and a Phase 4 prompt.

### Risks and mitigations

- Risk: generation could accidentally overwrite user-owned drivers. Mitigation: default to refusal and test existing-output behavior.
- Risk: backend detection could depend on validation/lowering side effects. Mitigation: use parser/IR classification where possible and keep runtime imports out.
- Risk: generated text may diverge from manually maintained tutorial drivers. Mitigation: after Phase 3, Phase 5 will regenerate/update checked-in examples intentionally.

### Dependencies

Depends on Phase 1 and Phase 2 helper public contracts.

### 6.3.1 Completion note — 2026-06-27

**Status:** completed.

**Files changed:**

- `scripts/experimentspec_generate_real_driver.py`
- `tests/test_experimentspec_generate_real_driver_script.py`
- `doc/pyxcybsim_external_driver_notebook_roadmap.md`

**Implementation summary:**

- Added `scripts/experimentspec_generate_real_driver.py`, a user-facing CLI that parses external `.experimentspec` files only far enough to classify the declared backend and infer the colocated scaffold module name.
- Generated deterministic, user-owned real-runtime driver text with robust relative import plus script fallback, backend marker, `RealExternalDriverOptions`, and `run_real()`, `run_report()`, `run()`, and `main(argv=None)` entry points delegated to `core.models_mo.external_real_driver`.
- Implemented `--dry-run`, `--overwrite`, `--output`, `--output-dir`, `--driver-name`, `--backend openmodelica|fmu|auto`, `--build-dataset true|false`, and `--build-exports true|false`.
- Added focused sandbox tests for OM/FMU backend classification, non-external rejection, no scaffold import during generation, overwrite protection, CLI dry-run/error behavior, and generated driver delegation through a stub scaffold.

**Contracts preserved:**

- Generated scaffolds, existing user-owned real drivers, tutorial `.experimentspec` sources, notebooks, and LaTeX sources were not edited.
- Generation parses declarations but does not lower to runtime execution, import generated scaffolds, execute fake runners, execute real OpenModelica/FMPy runtimes, build datasets, or build exports.
- External `.experimentspec` grammar, parser semantics, validation semantics, lowering semantics, native scenario execution semantics, units, time grids, datasets, exports, and metrics were not changed.

**Validation evidence:**

- Import-origin check: `conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"` — exit code `0`; no log file.
- Environment check: `conda run --no-capture-output -n om_env python tools/agent/env_check.py` — exit code `0`; no log file; `REQUIRED_FAILURES=0`.
- Initial focused sandbox tests: `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experimentspec_tooling_external.py tests/test_experimentspec_generate_real_driver_script.py` — exit code `1`; log `notes/agent-runs/2026-06-27/pytest_sandbox_tests_test_experimentspec_tooling_external.py_tests_test_experimentspec_generate_real_driver_sc_183338.log`; classified as an implementation/test expectation issue around non-external parse-error wording and fixed before final validation.
- Final focused sandbox tests: `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experimentspec_tooling_external.py tests/test_experimentspec_generate_real_driver_script.py` — exit code `0`; log `notes/agent-runs/2026-06-27/pytest_sandbox_tests_test_experimentspec_tooling_external.py_tests_test_experimentspec_generate_real_driver_sc_183430.log`.
- Direct OM dry-run smoke: `conda run --no-capture-output -n om_env python scripts/experimentspec_generate_real_driver.py experiments/tutorial/bicmpk/external_om_bicmpk_single_run.experimentspec --dry-run` — exit code `0`; no log file; no files written.
- FMU dry-run smoke: `conda run --no-capture-output -n om_env python scripts/experimentspec_generate_real_driver.py experiments/tutorial/ryu2022/external_fmu_ryu2022_single_run.experimentspec --dry-run` — exit code `0`; no log file; no files written.

**Validation type:** static/readback, sandbox tests, and dry-run smoke. No real OpenModelica/FMPy execution evidence is claimed.

**Next phase:** Phase 4 — External-real notebook generation mode.

---

## Phase 4 — External-real notebook generation mode

**Status:** completed
**Goal:** extend `scripts/experimentspec_py_to_notebook.py` so it can generate notebooks for external real-runtime drivers.

### Objective and rationale

Phase 4 gives the generated real driver a notebook-facing surface without forcing external results into the internal `ExperimentRunResult` layout. The generator remains static: it writes an editable notebook from a `.py` driver path but does not import that driver, run a simulation, validate the `.experimentspec`, or execute the notebook.

### Proposed command

```powershell
conda run --no-capture-output -n om_env python scripts/experimentspec_py_to_notebook.py `
  experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.py `
  --mode external-real `
  --overwrite
```

### Scope

In scope:

- add an explicit generation mode for external real-runtime drivers;
- preserve existing default internal notebook generation behavior;
- generate cells that call `runner.run_report()` when the notebook is executed;
- make skip status visible as a tutorial result rather than a notebook failure;
- inspect external result sections when present;
- add tests for mode selection, cell content, non-import behavior, dry-run behavior, and backward compatibility.

Out of scope:

- executing generated notebooks in the generator;
- importing target drivers during generation;
- adding real OpenModelica/FMPy requirements to notebook generator tests;
- changing `RealExternalRunReport` unless Phase 4 exposes a small missing notebook-facing field with tests;
- manually editing generated tutorial notebooks instead of improving the generator.

### Editable files

```text
scripts/experimentspec_py_to_notebook.py
tests/test_experimentspec_py_to_notebook_script.py
tests/test_experimentspec_tooling_external.py
doc/pyxcybsim_external_driver_notebook_roadmap.md
```

### Read-only context files

```text
experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.py
experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.py
core/models_mo/external_real_driver.py
scripts/experimentspec_generate_real_driver.py
scripts/experimentspec_generate.py
tools/agent/check_notebook_portability.py
```

### Implementation tasks

Add a mode such as:

```text
--mode internal       # existing default behavior
--mode external-real  # new external real-driver report/outcome behavior
```

External-real notebooks should:

- load the driver without executing it;
- call `runner.run_report()` when available;
- show pass/skip/fail status explicitly;
- display skip reason without treating it as a notebook execution failure;
- inspect `report.result` when present;
- inspect `result.outcome.t`, `result.outcome.values`, `result.dataset_artifact`, `result.export_artifacts`, `result.diagnostics`, and provenance;
- show result file and working directory when present;
- preserve source-first comments: `.experimentspec` remains the source of truth; the generated scaffold remains regenerable; the real driver is user-owned.

The generator itself must not import or execute the runner.

### Public/internal contracts

- `--mode internal` or omitted mode preserves the existing notebook shape and tests.
- `--mode external-real` uses the real-driver report/outcome layout.
- Notebook generation remains deterministic and output-only.
- Generated notebooks may execute `runner.run_report()` when the user runs the notebook, but generation never does.
- Skips are rendered as inspectable report state, not raised as notebook-generation errors.
- External result inspection must tolerate absent datasets, exports, diagnostics, and provenance.

### Validation

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py

conda run --no-capture-output -n om_env python tools/agent/run_tests.py `
  --scope sandbox `
  --paths tests/test_experimentspec_py_to_notebook_script.py tests/test_experimentspec_tooling_external.py
```

Notebook portability check on generated example:

```powershell
conda run --no-capture-output -n om_env python scripts/experimentspec_py_to_notebook.py `
  experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.py `
  --mode external-real `
  --output experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.ipynb `
  --overwrite

conda run --no-capture-output -n om_env python tools/agent/check_notebook_portability.py `
  experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.ipynb
```

### Acceptance criteria

- Existing internal notebook-generation tests still pass.
- External-real mode produces notebook cells for report status, skip reason, external outcome values, dataset/export artifacts, diagnostics, and provenance.
- Dry-run outlines distinguish internal versus external-real notebooks.
- Generation does not import or execute the runner.
- Portability check passes for at least one generated external-real notebook.
- The roadmap records commands, exit codes, logs, and a Phase 5 prompt.

### Risks and mitigations

- Risk: adding modes may break existing CLI behavior. Mitigation: keep default mode equivalent to current behavior and assert old cell order where appropriate.
- Risk: generated cells may assume too much about result shape. Mitigation: use `getattr`/presence checks and tolerate skips.
- Risk: notebook execution may require optional runtimes. Mitigation: Phase 4 validates generation and portability; real execution remains optional and preflight-gated.

### Dependencies

Depends on Phase 1 and Phase 2 report entry points, and is easier after Phase 3 defines generated driver shape.

### 6.4.1 Completion note - 2026-06-27

**Status:** completed.

**Files changed:**

- `scripts/experimentspec_py_to_notebook.py`
- `tests/test_experimentspec_py_to_notebook_script.py`
- `tests/test_experimentspec_tooling_external.py`
- `experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.ipynb` (generated by the reported generator command, not hand-edited)
- `doc/pyxcybsim_external_driver_notebook_roadmap.md`

**Implementation summary:**

- Added `--mode internal|external-real` to `scripts/experimentspec_py_to_notebook.py`; omitted mode remains the legacy internal notebook mode.
- Added an `external-real` notebook layout that resolves and loads the driver only when the notebook is executed, requires `runner.run_report()`, prints explicit report status and skip reason, and inspects optional result, outcome, dataset, export, diagnostics, provenance, result-file, and working-directory fields with defensive presence checks.
- Kept generation deterministic and output-only: the generator does not import the target driver, execute a simulation, validate `.experimentspec`, execute notebooks, or invoke OpenModelica/FMPy.
- Added focused tests for internal-mode compatibility, mode selection, external-real cell content, dry-run output, notebook-path portability hints, and non-import/non-execution behavior.

**Contracts preserved:**

- `.experimentspec` files remain source declarations.
- Generated scaffolds remain regenerable and were not edited in this phase.
- Existing user-owned real drivers were read-only references and were not edited.
- Internal notebook generation remains the default and keeps the existing tutorial shape.
- Notebook generation and notebook execution evidence remain separate; this phase validates generation, portability, dry-run behavior, and sandbox tests only.

**Validation evidence:**

```powershell
conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"
```

Exit code: `0`. Log path: none. Validation type: static import-origin check.

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py
```

Exit code: `0`. Log path: none; command completed with `REQUIRED_FAILURES=0`. Validation type: environment/static.

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experimentspec_py_to_notebook_script.py tests/test_experimentspec_tooling_external.py
```

Initial exit code: `1`. Log path: `notes/agent-runs/2026-06-27/pytest_sandbox_tests_test_experimentspec_py_to_notebook_script.py_tests_test_experimentspec_tooling_external.p_185042.log`. Cause: a new dry-run assertion expected a title string that was not part of the final outline; the implementation contract was still satisfied by `Notebook mode: external-real` and `runner.run_report()` markers.

Final exit code after focused test correction: `0`. Log path: `notes/agent-runs/2026-06-27/pytest_sandbox_tests_test_experimentspec_py_to_notebook_script.py_tests_test_experimentspec_tooling_external.p_185130.log`. Validation type: sandbox tests.

```powershell
conda run --no-capture-output -n om_env python scripts/experimentspec_py_to_notebook.py experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.py --mode external-real --output experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.ipynb --overwrite
```

Exit code: `0`. Log path: none. Validation type: notebook generation, not notebook execution.

```powershell
conda run --no-capture-output -n om_env python tools/agent/check_notebook_portability.py experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.ipynb
```

Exit code: `0`. Log path: none; scanned 1 notebook and found 0 portability findings. Validation type: notebook portability.

```powershell
conda run --no-capture-output -n om_env python scripts/experimentspec_py_to_notebook.py experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.py --mode external-real --dry-run
```

Exit code: `0`. Log path: none. Validation type: dry-run smoke for external-real mode.

```powershell
conda run --no-capture-output -n om_env python scripts/experimentspec_py_to_notebook.py experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.py --mode internal --dry-run
```

Exit code: `0`. Log path: none. Validation type: dry-run smoke for internal mode.

```powershell
git diff --check
```

Exit code: `0`. Log path: none. Validation type: static diff hygiene.

**Skipped checks and risks:**

- Generated notebooks were not executed in this phase.
- Real OpenModelica/FMPy runtime validation was not run in this phase.
- The generated notebook is a portable starting artifact; runtime outcomes remain preflight-gated for later phases.

**Next phase:** Phase 5 - Regenerate and validate external tutorial drivers and notebooks.

---

## Phase 5 — Regenerate and validate external tutorial drivers and notebooks

**Status:** completed
**Goal:** apply the new tooling to the real external tutorial examples and produce consistent tutorial artifacts.

### Objective and rationale

Phase 5 is the first phase that intentionally updates checked-in generated/tutorial artifacts. Its purpose is to prove the complete source-to-scaffold-to-driver-to-notebook chain on the two canonical external examples while recording which files are generated, which are user-owned, and which commands produced them.

### Candidate artifacts

```text
experiments/tutorial/ryu2022/external_fmu_ryu2022_single_run.experimentspec
experiments/tutorial/ryu2022/external_fmu_ryu2022_single_run.py
experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.py
experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.ipynb

experiments/tutorial/bicmpk/external_om_bicmpk_single_run.experimentspec
experiments/tutorial/bicmpk/external_om_bicmpk_single_run.py
experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.py
experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.ipynb
```

### Scope

In scope:

- regenerate external scaffolds from `.experimentspec` sources;
- intentionally update user-owned real drivers from the new generator if the generated template is now canonical for the tutorials;
- generate external-real notebooks from the real drivers;
- run notebook portability checks;
- run focused tutorial/example tests that do not require optional runtimes.

Out of scope:

- changing `.experimentspec` scientific declarations unless generation exposes a source defect;
- changing helper APIs except for small fixes required by generated examples;
- executing real-runtime notebooks without Modelica/FMU preflight;
- editing LaTeX chapters.

### Editable files

```text
experiments/tutorial/ryu2022/external_fmu_ryu2022_single_run.py
experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.py
experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.ipynb
experiments/tutorial/bicmpk/external_om_bicmpk_single_run.py
experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.py
experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.ipynb
tests/test_experimentspec_tutorial_examples.py
tests/test_experimentspec_tooling_external.py
doc/pyxcybsim_external_driver_notebook_roadmap.md
```

Only edit `.experimentspec` sources in this phase if static validation proves the declaration is the root cause and the roadmap is updated to record the accepted scope expansion.

### Read-only context files

```text
experiments/tutorial/ryu2022/external_fmu_ryu2022_single_run.experimentspec
experiments/tutorial/bicmpk/external_om_bicmpk_single_run.experimentspec
scripts/experimentspec_generate.py
scripts/experimentspec_generate_real_driver.py
scripts/experimentspec_py_to_notebook.py
core/models_mo/external_real_driver.py
tools/agent/check_notebook_portability.py
tools/agent/run_external_tutorials.py
```

### Implementation tasks

- Regenerate scaffolds from `.experimentspec` only.
- Generate or update real drivers from template only when explicitly requested by this phase.
- Do not overwrite user-owned drivers without recording that this is an intentional roadmap phase.
- Generate notebooks with `--mode external-real`.
- Keep notebooks as tutorial starting points, not as hidden sources of scientific semantics.
- Review diffs to confirm generated scaffolds only changed because the generator changed, not because of manual edits.
- Update focused tests only to reflect the intended new artifact shapes.

### Artifact contracts

- `.experimentspec` files remain the source declarations.
- `external_*_single_run.py` files are generated scaffolds and must be reproducible from `scripts/experimentspec_generate.py`.
- `external_*_real_demo.py` files are user-owned drivers; if overwritten from a template in this phase, the completion note must say so explicitly.
- `external_*_real_demo.ipynb` files are generated notebook starting points and must not encode scientific semantics absent from the source spec/driver.
- Local runtime outputs under `experiments/generated_outputs/` are derived artifacts and should not be required for static or sandbox validation.

### Validation

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py

conda run --no-capture-output -n om_env python scripts/experimentspec_generate.py `
  experiments/tutorial/ryu2022/external_fmu_ryu2022_single_run.experimentspec `
  --overwrite

conda run --no-capture-output -n om_env python scripts/experimentspec_generate.py `
  experiments/tutorial/bicmpk/external_om_bicmpk_single_run.experimentspec `
  --overwrite

conda run --no-capture-output -n om_env python scripts/experimentspec_py_to_notebook.py `
  experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.py `
  --mode external-real `
  --overwrite

conda run --no-capture-output -n om_env python scripts/experimentspec_py_to_notebook.py `
  experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.py `
  --mode external-real `
  --overwrite

conda run --no-capture-output -n om_env python tools/agent/check_notebook_portability.py `
  experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.ipynb `
  experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.ipynb
```

If notebook execution is required and runtimes are available:

```powershell
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu

conda run --no-capture-output -n om_env python tools/agent/run_notebook.py `
  experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.ipynb `
  --clear-first `
  --inplace

conda run --no-capture-output -n om_env python tools/agent/run_notebook.py `
  experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.ipynb `
  --clear-first `
  --inplace
```

Focused tests after artifact regeneration:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py `
  --scope sandbox `
  --paths tests/test_experimentspec_tutorial_examples.py tests/test_experimentspec_tooling_external.py tests/test_experimentspec_py_to_notebook_script.py
```

### Acceptance criteria

- The checked-in external scaffolds are reproducible from their `.experimentspec` sources.
- The checked-in real drivers match the helper/template architecture and still expose required entry points.
- The checked-in external-real notebooks are generated by `--mode external-real` and pass portability checks.
- No notebook execution is claimed unless `run_notebook.py` completes.
- Real-runtime execution, if attempted, is preflight-gated and evidence is labeled real-runtime.
- The roadmap records commands, exit codes, logs, and a Phase 6 prompt.

### Risks and mitigations

- Risk: generated artifacts may obscure source defects. Mitigation: inspect generation diffs and do not patch generated files to compensate for invalid specs.
- Risk: overwriting user-owned tutorial drivers may erase useful local narration. Mitigation: this phase must explicitly record any intentional overwrite and preserve tutorial-specific constants through template options.
- Risk: notebook outputs may become stale or large. Mitigation: generated notebooks should start clean; only execute with canonical wrapper if required.

### Dependencies

Depends on Phase 3 and Phase 4 tooling. Uses Phase 1 and Phase 2 helper contracts.

### 6.5.1 Completion note - 2026-06-27

**Status:** completed.

**Files changed:**

- `experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.ipynb` (generated by the reported `--mode external-real` command)
- `doc/pyxcybsim_external_driver_notebook_roadmap.md`

**Files regenerated with no resulting diff:**

- `experiments/tutorial/ryu2022/external_fmu_ryu2022_single_run.py`
- `experiments/tutorial/bicmpk/external_om_bicmpk_single_run.py`
- `experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.ipynb`

**User-owned drivers intentionally left unchanged:**

- `experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.py`
- `experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.py`

Dry-run comparison against `scripts/experimentspec_generate_real_driver.py` showed the current generator template would make `run()` delegate to `run_real()`, while the checked-in tutorial drivers deliberately keep `run()` as a notebook-friendly alias for `run_report()`. The drivers already expose `run_real()`, `run_report()`, `run()`, and `main()`, use `RealExternalDriverOptions`, and delegate runtime policy to `core.models_mo.external_real_driver`, so Phase 5 did not overwrite them.

**Implementation summary:**

- Regenerated the FMU and Direct OM external scaffolds from their `.experimentspec` sources.
- Generated the FMU external-real notebook from `external_fmu_ryu2022_real_demo.py`.
- Regenerated the OM external-real notebook from `external_om_bicmpk_real_demo.py`; it matched the existing checked-in artifact.
- Confirmed the generated notebooks include `runner.run_report()`, `REPORT_STATUS`, external outcome/result inspection, dataset/export artifact inspection, diagnostics, provenance, result-file, and working-directory cells.
- Left `.experimentspec` sources, parser/validator/lowering/execution semantics, helper APIs, tests, and LaTeX sources unchanged.

**Contracts preserved:**

- `.experimentspec` files remain source declarations.
- `external_*_single_run.py` files remain generated scaffolds reproducible from `scripts/experimentspec_generate.py`.
- `external_*_real_demo.py` files remain user-owned real-runtime drivers.
- `external_*_real_demo.ipynb` files are generated notebook starting points and do not encode new scientific semantics.
- Notebook generation evidence is separate from notebook execution and real-runtime evidence.

**Validation evidence:**

```powershell
conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"
```

Exit code: `0`. Log path: none. Validation type: static import-origin check.

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py
```

Exit code: `0`. Log path: none; command completed with `REQUIRED_FAILURES=0`. Validation type: environment/static.

```powershell
conda run --no-capture-output -n om_env python scripts/experimentspec_generate_real_driver.py experiments/tutorial/ryu2022/external_fmu_ryu2022_single_run.experimentspec --output experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.py --dry-run
```

Exit code: `0`. Log path: none. Validation type: dry-run comparison; no files written.

```powershell
conda run --no-capture-output -n om_env python scripts/experimentspec_generate_real_driver.py experiments/tutorial/bicmpk/external_om_bicmpk_single_run.experimentspec --output experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.py --dry-run
```

Exit code: `0`. Log path: none. Validation type: dry-run comparison; no files written.

```powershell
conda run --no-capture-output -n om_env python scripts/experimentspec_generate.py experiments/tutorial/ryu2022/external_fmu_ryu2022_single_run.experimentspec --overwrite
```

Exit code: `0`. Log path: none. Validation type: scaffold generation.

```powershell
conda run --no-capture-output -n om_env python scripts/experimentspec_generate.py experiments/tutorial/bicmpk/external_om_bicmpk_single_run.experimentspec --overwrite
```

Exit code: `0`. Log path: none. Validation type: scaffold generation.

```powershell
conda run --no-capture-output -n om_env python scripts/experimentspec_py_to_notebook.py experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.py --mode external-real --overwrite
```

Exit code: `0`. Log path: none. Validation type: notebook generation, not notebook execution.

```powershell
conda run --no-capture-output -n om_env python scripts/experimentspec_py_to_notebook.py experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.py --mode external-real --overwrite
```

Exit code: `0`. Log path: none. Validation type: notebook generation, not notebook execution.

```powershell
conda run --no-capture-output -n om_env python tools/agent/check_notebook_portability.py experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.ipynb experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.ipynb
```

Exit code: `0`. Log path: none; scanned 2 notebooks and found 0 portability findings. Validation type: notebook portability.

```powershell
conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.ipynb --errors --large-outputs
```

Exit code: `0`. Log path: none; 13 cells, 0 error cells, 0 large-output cells, 0 output bytes. Validation type: static notebook inspection. Non-blocking `MissingIDFieldWarning` from `nbformat` was observed.

```powershell
conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.ipynb --errors --large-outputs
```

Exit code: `0`. Log path: none; 13 cells, 0 error cells, 0 large-output cells, 0 output bytes. Validation type: static notebook inspection. Non-blocking `MissingIDFieldWarning` from `nbformat` was observed.

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experimentspec_tutorial_examples.py tests/test_experimentspec_tooling_external.py tests/test_experimentspec_py_to_notebook_script.py
```

Exit code: `0`. Log path: `notes/agent-runs/2026-06-27/pytest_sandbox_tests_test_experimentspec_tutorial_examples.py_tests_test_experimentspec_tooling_external.py_te_190751.log`. Validation type: sandbox tests.

```powershell
git diff --check
```

Exit code: `0`. Log path: none. Validation type: static diff hygiene.

**Skipped checks and risks:**

- Notebook execution was not run in this phase.
- Real OpenModelica/FMU runtime validation was not run in this phase.
- `run_external_tutorials.py --mode fake-first` is deferred to Phase 6, where the validation helper and tutorial inventory are the direct scope.

**Next phase:** Phase 6 - Update external tutorial validation tooling.

---

## Phase 6 — Update external tutorial validation tooling

**Status:** completed
**Goal:** ensure the canonical tutorial validation helper understands the new generated drivers and notebooks.

### Objective and rationale

Phase 6 makes the canonical validation path aware of the new real-driver and notebook artifacts. This phase should let later agents validate the external tutorial suite without remembering ad-hoc commands from earlier implementation phases.

### Scope

In scope:

- update tutorial command inventory for new or renamed real drivers and generated notebooks;
- keep fake-first and real-runtime plans separated;
- keep preflight behavior explicit and skip-safe;
- add `--only` entries for newly relevant tutorials if needed;
- update tests around plan construction, status detection, preflight skip behavior, and summary JSON schema.

Out of scope:

- changing tutorial scientific content;
- generating notebooks or scaffolds;
- making real-runtime skips fail by default;
- running optional runtimes without preflight.

### Editable files

```text
tools/agent/run_external_tutorials.py
tests/test_external_tutorial_validation_tool.py
tests/test_experimentspec_tutorial_examples.py
doc/pyxcybsim_external_driver_notebook_roadmap.md
```

Optional only if a notebook-specific validation test is added:

```text
tests/test_check_notebook_portability.py
```

### Read-only context files

```text
experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.py
experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.ipynb
experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.py
experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.ipynb
experiments/tutorial/fake_first/external_experimentspec_single_run_demo.py
experiments/tutorial/fake_first/external_expression_input_trajectory_wrapper_demo.py
tools/agent/preflight_runtime.py
tools/agent/run_notebook.py
```

### Implementation tasks

- Keep fake-first and real-runtime plans separated.
- Keep `--mode fake-first` runnable without OpenModelica/FMPy.
- Keep `--mode real-runtime` preflight-aware and skip-safe.
- Add new real-driver notebooks only if they are intended to be validated through the helper.
- Do not turn real-runtime skips into failures unless the user explicitly chooses a fail policy.
- Ensure the machine-readable summary records status, runtime class, exit code, log path, and skip reason.
- Preserve `RESULT=...` marker detection and support older tutorial outputs if still checked in.

### Public/internal contracts

- `--mode fake-first` must not preflight Modelica/FMU.
- `--mode real-runtime` must preflight by default or use an explicit documented override.
- `--preflight-fail-policy skip` remains the default for optional runtime tutorials.
- A failed real tutorial command is a failure; a failed preflight with skip policy is a skip.
- Summary JSON remains backward-compatible or receives a documented schema version bump.

### Validation

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py

conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode fake-first

conda run --no-capture-output -n om_env python tools/agent/run_tests.py `
  --scope sandbox `
  --paths tests/test_external_tutorial_validation_tool.py tests/test_experimentspec_tutorial_examples.py
```

Optional real-runtime:

```powershell
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode real-runtime
```

### Acceptance criteria

- Fake-first tutorial validation passes without optional runtimes.
- Real-runtime plan includes the intended real drivers and notebooks only when explicitly supported.
- Tests cover plan selection, status classification, preflight skip policy, and summary output.
- Logs and summary JSON paths are reported by the helper.
- The roadmap records commands, exit codes, logs, and a Phase 7 prompt.

### Risks and mitigations

- Risk: broadening the helper could make fake-first validation depend on real runtimes. Mitigation: test fake-first mode with no preflight.
- Risk: notebook validation could become expensive or fragile. Mitigation: add notebooks to the helper only when they are intentionally part of canonical validation and keep runtime preflight gates.
- Risk: status detection may treat absent markers as pass. Mitigation: preserve marker checks and add tests for skipped/failed output.

### Dependencies

Depends on Phase 5 artifacts and the stable helper CLI markers from Phases 1 and 2.

### Completion note - 2026-06-27

Phase 6 updated the canonical external tutorial validation helper without changing tutorial scientific sources, generated scaffolds, generated notebooks, user-owned real drivers, parser/lowering semantics, runtime helper semantics, datasets, exports, metrics, or LaTeX sources.

Files changed:

```text
tools/agent/run_external_tutorials.py
tests/test_external_tutorial_validation_tool.py
doc/pyxcybsim_external_driver_notebook_roadmap.md
```

Implementation evidence:

- `TutorialCommand` and `TutorialResult` now carry related `artifacts`.
- The real-runtime inventory records the generated notebooks associated with `external_fmu_ryu2022_real_demo.py` and `external_om_bicmpk_real_demo.py`.
- Notebook files are recorded as related artifacts only; Phase 6 did not add notebook execution entries to `run_external_tutorials.py`.
- Preflight-failed real-runtime skips now retain the preflight log path and related artifacts in the summary JSON.
- Human summary output includes related artifacts when present.
- Tests cover real-driver notebook artifact inventory, summary schema fields, fake-first no-preflight behavior, and preflight-failed real-runtime skip evidence.

Validation:

```powershell
conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"
```

Exit code: `0`. Log path: none. Validation type: static import-origin check. `core` resolved from this checkout.

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py
```

Exit code: `0`. Log path: none. Validation type: environment check.

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode fake-first
```

Exit code: `0`. Summary JSON: `notes/agent-runs/2026-06-27/external_tutorials_fake-first_summary_192128.json`. Validation type: fake-first tutorial execution. Tutorial logs:

```text
notes/agent-runs/2026-06-27/external_tutorial_external_experimentspec_single_run_demo_192121.log
notes/agent-runs/2026-06-27/external_tutorial_external_expression_input_trajectory_wrapper_demo_192125.log
```

Fake-first remained free of optional Modelica/FMU preflight.

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_external_tutorial_validation_tool.py
```

Exit code: `0`. Log path: `notes/agent-runs/2026-06-27/pytest_sandbox_tests_test_external_tutorial_validation_tool.py_192017.log`. Validation type: focused sandbox helper tests.

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_external_tutorial_validation_tool.py tests/test_experimentspec_tutorial_examples.py
```

Exit code: `0`. Log path: `notes/agent-runs/2026-06-27/pytest_sandbox_tests_test_external_tutorial_validation_tool.py_tests_test_experimentspec_tutorial_examples.py_192156.log`. Validation type: required sandbox tests.

Skipped checks and risks:

- Real-runtime validation was not run in this phase because it is optional and preflight-gated.
- Notebook execution was not run in this phase; generated notebooks remain related artifacts for later portability/book synchronization checks.
- Phase 6 provides fake-first and static/tooling evidence only; it does not claim real OpenModelica/FMU runtime evidence.

**Next phase:** Phase 7 - Tutorial artifacts for the book.

---

## Phase 7 — Tutorial artifacts for the book

**Status:** completed
**Goal:** update tutorial experiments, generated runners, real drivers, and notebooks used or referenced by the book.

### Objective and rationale

Phase 7 aligns the tutorial artifact inventory before documentation is edited. The goal is to ensure that every path, script, notebook, and source spec the book will cite already exists and has a reproducible generation or validation command.

### Scope

Review and synchronize:

```text
experiments/tutorial/*.experimentspec
experiments/tutorial/*.py
experiments/tutorial/*.ipynb
experiments/tutorial/fake_first/*.py
```

Focus especially on external-model tutorial artifacts:

```text
external_fmu_ryu2022_single_run.*
external_fmu_ryu2022_real_demo.*
external_om_bicmpk_single_run.*
external_om_bicmpk_real_demo.*
external_expression_input_trajectory_wrapper_demo.py
```

In scope:

- audit tutorial paths referenced by `DocSources/chapters/10_modelica_integration.tex` and `DocSources/chapters/11_experimentspec_dsl.tex`;
- ensure checked-in tutorial files match the source-to-generated-artifact workflow;
- update tutorial notebooks only via the generator or notebook-aware tooling;
- remove or document stale references in tests and tutorial inventory.

Out of scope:

- editing LaTeX prose or listings;
- changing scientific declarations unless source validation proves a mismatch;
- executing optional real runtimes without preflight;
- broad tutorial reorganization.

### Editable files

```text
experiments/tutorial/*.experimentspec
experiments/tutorial/*.py
experiments/tutorial/*.ipynb
experiments/tutorial/fake_first/*.py
experiments/tutorial/fake_first/*.ipynb
tests/test_experimentspec_tutorial_examples.py
tests/test_external_tutorial_validation_tool.py
doc/pyxcybsim_external_driver_notebook_roadmap.md
```

Only edit a tutorial `.experimentspec` if it is the true source of an artifact mismatch. Generated scaffold `.py` files should be regenerated by command, not patched by hand.

### Read-only context files

```text
DocSources/chapters/10_modelica_integration.tex
DocSources/chapters/11_experimentspec_dsl.tex
scripts/experimentspec_generate.py
scripts/experimentspec_generate_real_driver.py
scripts/experimentspec_py_to_notebook.py
tools/agent/run_external_tutorials.py
tools/agent/check_notebook_portability.py
```

### Implementation tasks

- Examples in the book must correspond to actual checked-in files.
- If a code listing is generated, regenerate it from its source rather than manually patching it.
- Notebook outputs must be either cleared or intentionally executed according to the project's notebook policy.
- Every tutorial path cited in LaTeX must exist.
- The source-to-scaffold-to-driver-to-notebook workflow must be reproducible from commands in the book.
- Produce a short artifact inventory inside the phase completion note: source specs, generated scaffolds, user-owned real drivers, generated notebooks, fake-first demos, and real-runtime demos.
- Classify validation evidence for each artifact as static, generated, fake-first, real-runtime, notebook portability, or notebook execution.

### Artifact contracts

- Book-facing tutorial paths must resolve to checked-in files.
- Listings sourced from generated scaffolds must be regenerated before documentation updates quote or reference them.
- Notebook outputs must be absent, static, or produced by canonical execution; stale live-kernel outputs are not evidence.
- Fake-first tutorials prove declarative/lowering/dataset/export contracts only; real-runtime tutorials prove local FMU/OpenModelica execution only when preflight and execution logs support that claim.

### Validation

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py

conda run --no-capture-output -n om_env python tools/agent/run_tests.py `
  --scope sandbox `
  --paths tests/test_experimentspec_tutorial_examples.py tests/test_external_tutorial_validation_tool.py

conda run --no-capture-output -n om_env python tools/agent/check_notebook_portability.py `
  experiments/tutorial
```

If notebooks are executed in this phase:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_notebook.py `
  experiments/tutorial/<NOTEBOOK>.ipynb `
  --clear-first `
  --inplace
```

Use runtime preflights for notebooks that require FMU/OpenModelica.

### Acceptance criteria

- Tutorial artifacts referenced by the book exist and are traceable to source or template generation.
- Generated scaffolds are reproducible from `.experimentspec` sources.
- User-owned real drivers are clearly identified and not silently overwritten.
- Notebook files are either clean generated scaffolds or validated executed notebooks with log evidence.
- Fake-first and real-runtime evidence are labeled separately.
- The roadmap records commands, exit codes, logs, and a Phase 8 prompt.

### Risks and mitigations

- Risk: manually edited generated artifacts may drift from generators. Mitigation: regenerate and inspect diffs; patch source/generator if behavior is wrong.
- Risk: book references may point to stale tutorial names. Mitigation: audit LaTeX references read-only before editing tutorials.
- Risk: optional runtime availability may vary by machine. Mitigation: keep real-runtime execution optional and preflight-gated; static and fake-first evidence remain acceptable for non-runtime contracts.

### Dependencies

Depends on Phase 5 generated artifacts and Phase 6 validation inventory.

### Completion note - 2026-06-27

Phase 7 synchronized the book-facing tutorial artifact inventory without editing LaTeX prose, generated scaffolds, generated notebooks, user-owned real drivers, scientific declarations, parser/lowering/runtime semantics, datasets, exports, or metrics.

Files changed:

```text
tests/test_experimentspec_tutorial_examples.py
doc/pyxcybsim_external_driver_notebook_roadmap.md
```

Implementation evidence:

- Added sandbox tests that audit `\filepath{experiments/tutorial/...}` references in `DocSources/chapters/10_modelica_integration.tex` and `DocSources/chapters/11_experimentspec_dsl.tex` as read-only inputs.
- Added an explicit book-facing tutorial inventory test for external FMU notebooks/scripts, Direct OpenModelica demos, fake-first demos, generated `.experimentspec` scaffolds, user-owned real drivers, and generated external-real notebooks.
- Added traceability checks for the two real declarative workflows:
  - `external_fmu_ryu2022_single_run.experimentspec` -> `external_fmu_ryu2022_single_run.py` -> `external_fmu_ryu2022_real_demo.py` -> `external_fmu_ryu2022_real_demo.ipynb`;
  - `external_om_bicmpk_single_run.experimentspec` -> `external_om_bicmpk_single_run.py` -> `external_om_bicmpk_real_demo.py` -> `external_om_bicmpk_real_demo.ipynb`.
- Added checks that external-real notebooks are clean generated `run_report()` scaffolds with no saved code-cell outputs.

Artifact inventory and evidence class:

```text
experiments/tutorial/specchap/01_lti_fixed_dose_datasets.experimentspec     static source-spec
experiments/tutorial/specchap/01_lti_fixed_dose_datasets.py                 generated scaffold
experiments/tutorial/specchap/01_lti_fixed_dose_datasets.ipynb              notebook artifact
experiments/tutorial/external_fmu_workflow_dataset_metrics_tutorial.ipynb   notebook portability
experiments/tutorial/external_fmu_roundtrip_demo.py                         real-runtime demo, not executed in this phase
experiments/tutorial/FMU_Inspect_and_Simulate_Demo.ipynb                    notebook portability
experiments/tutorial/external_openmodelica_fmu_control_tutorial.ipynb       notebook portability
experiments/tutorial/direct_om_bicmpk_dose_override_demo.py                 real-runtime demo, not executed in this phase
experiments/tutorial/direct_om_bicmpk_dose_override_demo.ipynb              notebook portability
experiments/tutorial/direct_om_combitimetable_wrapper_demo.py               real-runtime demo, not executed in this phase
experiments/tutorial/direct_om_combitimetable_wrapper_demo.ipynb            notebook portability
experiments/tutorial/fake_first/external_expression_input_trajectory_wrapper_demo.py    fake-first/static artifact
experiments/tutorial/fake_first/external_expression_input_trajectory_wrapper_demo.ipynb notebook portability
experiments/tutorial/direct_om_analytic_expression_wrapper_demo.py          real-runtime demo, not executed in this phase
experiments/tutorial/direct_om_reviewed_expression_wrapper_binding_demo.py  real-runtime demo, not executed in this phase
experiments/tutorial/external_experimentspec_single_run_example.experimentspec          static source-spec
experiments/tutorial/fake_first/external_experimentspec_single_run_demo.py              fake-first/static artifact
experiments/tutorial/fake_first/external_experimentspec_single_run_demo.ipynb           notebook portability
experiments/tutorial/ryu2022/external_fmu_ryu2022_single_run.experimentspec         static source-spec
experiments/tutorial/ryu2022/external_fmu_ryu2022_single_run.py                     generated scaffold
experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.py                      user-owned real driver
experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.ipynb                   generated external-real notebook
experiments/tutorial/bicmpk/external_om_bicmpk_single_run.experimentspec           static source-spec
experiments/tutorial/bicmpk/external_om_bicmpk_single_run.py                       generated scaffold
experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.py                        user-owned real driver
experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.ipynb                     generated external-real notebook
```

Validation:

```powershell
conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"
```

Exit code: `0`. Log path: none. Validation type: static import-origin check. `core` resolved from this checkout.

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py
```

Exit code: `0`. Log path: none. Validation type: environment check.

```powershell
conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py experiments/tutorial/fake_first/external_experimentspec_single_run_demo.ipynb --errors --large-outputs
```

Exit code: `0`. Log path: none. Validation type: static notebook inspection; 11 cells, 0 error cells, 0 large-output cells.

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experimentspec_tutorial_examples.py
```

Exit code: `0`. Log path: `notes/agent-runs/2026-06-27/pytest_sandbox_tests_test_experimentspec_tutorial_examples.py_193342.log`. Validation type: focused sandbox inventory tests.

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_external_tutorial_validation_tool.py tests/test_experimentspec_tutorial_examples.py
```

Exit code: `0`. Log path: `notes/agent-runs/2026-06-27/pytest_sandbox_tests_test_external_tutorial_validation_tool.py_tests_test_experimentspec_tutorial_examples.py_193447.log`. Validation type: required sandbox tests.

```powershell
conda run --no-capture-output -n om_env python tools/agent/check_notebook_portability.py experiments/tutorial
```

Exit code: `0`. Log path: none. Validation type: notebook portability; scanned 25 notebooks and found 0 portability findings.

Skipped checks and risks:

- Notebook execution was not run in this phase because the phase only synchronized artifact inventory and portability evidence.
- Real-runtime validation was not run in this phase because it requires explicit Modelica/FMU preflight and is not needed to prove static inventory or notebook portability.
- Phase 7 does not claim real OpenModelica/FMU runtime evidence.
- LaTeX chapter edits and book compilation are deferred to Phase 8.

**Next phase:** Phase 8 - Update LaTeX book chapters and compile the book.

---

## Phase 8 — Update LaTeX book chapters and compile the book

**Status:** completed
**Goal:** update the two final book chapters that discuss external models and `.experimentspec`, then compile the full book.

### Candidate documentation paths

The repository path discovered for this checkout is:

```text
DocSources/main.tex
DocSources/chapters/10_modelica_integration.tex
DocSources/chapters/11_experimentspec_dsl.tex
```

Before editing or compiling, the agent must still verify these paths from disk and read `.github/prompts/latex-operational-local.prompt.md` if it exists. If that local prompt is missing, follow `.github/prompts/latex-operational-bootstrap-windows.prompt.md` before substantive LaTeX work.

### Scope

In scope:

- update `DocSources/chapters/10_modelica_integration.tex` for runtime APIs, helper boundaries, fake-first versus real-runtime evidence, wrapper/table binding, and real-driver helper architecture;
- update `DocSources/chapters/11_experimentspec_dsl.tex` for generated scaffold versus runtime driver, user-owned generated driver templates, `.py -> .ipynb` external-real mode, and tutorial workflow;
- ensure every cited tutorial path exists;
- compile the book using the local LaTeX route and report logs.

Out of scope:

- changing tutorial artifacts except to fix a broken citation/path discovered during book validation;
- changing Python/runtime code;
- making unsupported claims about real-runtime evidence;
- broad book restructuring.

### Editable files

```text
DocSources/chapters/10_modelica_integration.tex
DocSources/chapters/11_experimentspec_dsl.tex
doc/pyxcybsim_external_driver_notebook_roadmap.md
```

Optional only if citations or shared macros must be updated:

```text
DocSources/references.bib
DocSources/macros.tex
```

### Read-only context files

```text
.github/prompts/latex-operational-local.prompt.md
.github/prompts/latex-operational-bootstrap-windows.prompt.md
DocSources/main.tex
DocSources/preamble.tex
experiments/tutorial/*
scripts/experimentspec_generate.py
scripts/experimentspec_generate_real_driver.py
scripts/experimentspec_py_to_notebook.py
tools/agent/run_external_tutorials.py
notes/agent-runs/YYYY-MM-DD/*
```

### Documentation contract

Update primarily:

1. The external Modelica/FMU chapter: runtime APIs, FMU/OpenModelica helper boundaries, fake-first versus real-runtime evidence, wrapper/table binding, and real-driver helper architecture.
2. The `.experimentspec` chapter: generated scaffold versus runtime driver, user-owned generated driver templates, `.py -> .ipynb` external-real mode, and the tutorial workflow.

LaTeX rules:

- preserve labels, cross-references, notation, listing environments, and style;
- use source-mode LaTeX environments such as `equation`, `align`, project listing environments, or existing macros;
- do not use `\[ ... \]` for display mathematics in book source;
- do not introduce undocumented files, commands, or APIs;
- do not claim real-runtime evidence unless supported by actual validation logs.

### Book validation and compilation

First verify the existing book build contract and local prompt:

```powershell
Get-ChildItem -Recurse -Filter main.tex .
Get-ChildItem -Recurse -Include Makefile,*.mk,build*.ps1,build*.py,latexmkrc .
Get-Content -Raw -LiteralPath .github/prompts/latex-operational-local.prompt.md
```

For this checkout, the local prompt currently records that `latexmk` is installed but not usable because Perl is missing. Unless that prompt is updated by a new probe, do not use `latexmk` as the primary route. Use direct MiKTeX CLI from `DocSources/`:

```powershell
Set-Location -LiteralPath "C:\DESARROLLOYDATOS\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\DocSources"
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\biber.exe" main
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
```

If MiKTeX requests package installation, stop and ask the user. If the local prompt changes and validates `latexmk`, the phase may use the newly documented local route instead, recording the reason.

Additional static checks:

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py

conda run --no-capture-output -n om_env python tools/agent/run_tests.py `
  --scope sandbox `
  --paths tests/test_experimentspec_tutorial_examples.py tests/test_external_tutorial_validation_tool.py
```

Acceptance requires:

- updated LaTeX chapters;
- every cited tutorial path exists;
- book compilation command reported with exit code;
- log path reported;
- warnings/errors summarized without hiding unresolved references or failed citations.

### Acceptance criteria

- The two chapters describe the implemented artifact chain accurately.
- Every command or file path in the chapters exists or is explicitly marked as future/optional.
- Claims about real-runtime evidence cite real-runtime logs; fake-first evidence is labeled fake-first.
- Full book compilation is attempted with the local route and reported with exit code and log paths.
- Any unresolved references, missing citations, minted errors, package-install prompts, or overfull warnings considered blocking are reported.
- The roadmap records commands, exit codes, logs, and a Phase 9 prompt.

### Risks and mitigations

- Risk: LaTeX tooling may require user-local MiKTeX package installation. Mitigation: use `--disable-installer`; stop and ask if packages are requested.
- Risk: chapter prose may drift from actual APIs. Mitigation: read implemented source and tests before editing text.
- Risk: duplicate `DocSources`/`Docsources` casing could confuse commands on Windows. Mitigation: verify `DocSources/main.tex` and use that spelling consistently.

### Dependencies

Depends on Phase 7 artifact inventory and validation evidence.

### Completion note - 2026-06-27

Phase 8 synchronized the book-facing documentation with the implemented external `.experimentspec` driver and notebook workflow.

Files changed:

- `DocSources/chapters/10_modelica_integration.tex`: documents the source-first external real-runtime chain, the user-owned FMU and Direct OpenModelica drivers, the external-real notebooks, and the shared `core.models_mo.external_real_driver` helper boundary.
- `DocSources/chapters/11_experimentspec_dsl.tex`: documents generated scaffold versus user-owned runtime driver ownership, `scripts/experimentspec_generate_real_driver.py`, `scripts/experimentspec_py_to_notebook.py --mode external-real`, the two real tutorial notebook paths, and the dry-run regeneration commands.
- `doc/pyxcybsim_external_driver_notebook_roadmap.md`: closes Phase 8 and installs the Phase 9 prompt.

Validation and evidence:

- Import-origin check:
  `conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"`
  Exit code: `0`. Evidence type: environment/static. `core` resolved to `C:\DESARROLLOYDATOS\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\core\__init__.py`.
- Environment check:
  `conda run --no-capture-output -n om_env python tools/agent/env_check.py`
  Exit code: `0`. Log path: none. Evidence type: environment/static.
- Focused sandbox tests:
  `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_external_tutorial_validation_tool.py tests/test_experimentspec_tutorial_examples.py`
  Exit code: `0`. Log path: `notes/agent-runs/2026-06-27/pytest_sandbox_tests_test_external_tutorial_validation_tool.py_tests_test_experimentspec_tutorial_examples.py_195115.log`. Evidence type: sandbox tests/static path and tutorial contract validation.
- Book compilation, local MiKTeX route from `DocSources/`:
  first `pdflatex --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex` attempt exited `1` with `DocSources/main.log`; root cause was a `minted` inline macro expanded inside a `tabularx` cell in chapter 11. The source was fixed by using non-`minted` inline forms in that table.
  Final route exited successfully: `pdflatex` exit `0`, `biber main` exit `0`, `pdflatex` exit `0`, `pdflatex` exit `0`. Log paths: `DocSources/main.log` and `DocSources/main.blg`. Output: `DocSources/main.pdf`, 329 pages, 2,579,858 bytes. Evidence type: book compilation.
- Final LaTeX log inspection after the successful route: errors `0`, fatal errors `0`, LaTeX warnings `0`, biblatex warnings `0`, undefined references `0`, unresolved citations `0`. Layout diagnostics remain non-blocking: `Overfull \hbox` count `10`, `Underfull \hbox` count `140`.
- Final whitespace check:
  `git diff --check`
  Exit code: `0`. Evidence type: static diff hygiene.

Skipped or deferred checks:

- Real-runtime OpenModelica/FMU execution was not run in Phase 8; this phase only needed source inspection, sandbox/tutorial contract validation, and book compilation. Real-runtime validation remains optional and preflight-gated in Phase 9.
- Notebook execution was not rerun in Phase 8; Phase 7 already recorded notebook portability/execution evidence, and Phase 8 changed book documentation only.

**Next phase:** Phase 9 - Final full-scope validation and handoff.

---

## Phase 9 — Final full-scope validation and handoff

**Status:** completed
**Goal:** run final cross-layer validation and prepare a completion report.

### Objective and rationale

Phase 9 closes the roadmap by validating the whole automation chain and producing a durable handoff. It must classify evidence by kind instead of collapsing everything into a single "passed" label.

### Scope

In scope:

- environment sanity;
- full sandbox test suite;
- external fake-first tutorial validation;
- optional real-runtime tutorial validation after preflight;
- notebook portability for tutorial notebooks;
- book compilation using the local LaTeX route;
- final artifact inventory and regeneration instructions.

Out of scope:

- new implementation work beyond fixing validation blockers discovered in this phase;
- new external runtime features;
- new tutorial or book content unless needed to correct a validation failure;
- claiming real-runtime success when the runtime was skipped or unavailable.

### Editable files

```text
doc/pyxcybsim_external_driver_notebook_roadmap.md
notes/session-compress/<handoff-note>.md
```

Only edit source, test, tutorial, notebook, or LaTeX files in this phase if validation exposes a concrete blocker. Any such edit must be recorded as a scope adjustment in the roadmap completion note.

### Read-only context files

```text
.github/copilot-instructions.md
.github/prompts/action-execute-roadmap-phases.prompt.md
.github/prompts/flow-sim-modelica.prompt.md
.github/prompts/latex-operational-local.prompt.md
tools/agent/env_check.py
tools/agent/run_tests.py
tools/agent/run_external_tutorials.py
tools/agent/check_notebook_portability.py
tools/agent/preflight_runtime.py
DocSources/main.tex
doc/pyxcybsim_external_driver_notebook_roadmap.md
```

### Required validation matrix

Base environment:

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py
```

Core safe tests:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox
```

External fake-first tutorials:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode fake-first
```

Real-runtime external tutorials, if runtime is available:

```powershell
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode real-runtime
```

Notebook portability:

```powershell
conda run --no-capture-output -n om_env python tools/agent/check_notebook_portability.py experiments/tutorial
```

Book compile:

```powershell
Set-Location -LiteralPath "C:\DESARROLLOYDATOS\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\DocSources"
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\biber.exe" main
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
```

Use the route documented in `.github/prompts/latex-operational-local.prompt.md`; the command above reflects the currently recorded local route. If the local prompt is updated by a new probe, follow the updated prompt and record the change.

### Final handoff report

The final report must include:

- changed files grouped by layer;
- generated versus user-owned artifacts clearly identified;
- commands, exit codes, and log paths;
- skips and their runtime/environment reasons;
- whether evidence is static, fake-first, real-runtime, notebook execution, or book compilation;
- unresolved risks or deferred work;
- instructions for regenerating scaffold, driver, and notebook artifacts.

### Acceptance criteria

- All required non-optional validation commands complete or failures are classified with exact command, exit code, and log path.
- Optional real-runtime validation is either completed after preflight or skipped with the preflight reason.
- Notebook portability status is reported separately from notebook execution.
- Book compilation status is reported separately from static LaTeX inspection.
- Final handoff note is saved under `notes/session-compress/` if the work is being transferred to another session.
- The roadmap status indicates completion or the exact blocker.

### Risks and mitigations

- Risk: broad validation may expose unrelated existing failures. Mitigation: classify failures and avoid changing unrelated layers without explicit scope adjustment.
- Risk: optional runtime failures may be confused with project regressions. Mitigation: preflight first and label skips.
- Risk: final handoff may omit reproducibility commands. Mitigation: include exact commands and regeneration instructions.

### Dependencies

Depends on successful or explicitly classified completion of Phases 1 through 8.

### Completion note - 2026-06-27

Phase 9 completed the final validation and handoff for the external `.experimentspec` automation roadmap.

Files changed:

- `doc/pyxcybsim_external_driver_notebook_roadmap.md`: marks Phase 9 completed, records final validation evidence, and replaces the active implementation prompt with a final status note.
- `notes/session-compress/2026-06-27_pyxcybsim_external_driver_notebook_phase9_handoff.md`: durable final handoff with commands, logs, artifact ownership, regeneration instructions, and residual risks.

No source, test, tutorial, notebook, LaTeX source, parser, validator, lowering, execution, dataset/export, metrics, or external-runtime code was modified in Phase 9.

Validation and evidence:

- Import-origin check:
  `conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"`
  Exit code: `0`. Evidence type: environment/static. `core` resolved to `C:\DESARROLLOYDATOS\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\core\__init__.py`.
- Environment check:
  `conda run --no-capture-output -n om_env python tools/agent/env_check.py`
  Exit code: `0`. Log path: none. Evidence type: environment/static. `REQUIRED_FAILURES=0`.
- Full sandbox tests:
  `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox`
  Exit code: `0`. Log path: `notes/agent-runs/2026-06-27/pytest_sandbox_all_testpaths_200810.log`. Evidence type: sandbox tests. Result: `1692 passed, 1 skipped, 26 deselected, 3 warnings`. The warnings are `PytestReturnNotNoneWarning` in `tests/test_sweeps.py`.
- External fake-first tutorials:
  `conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode fake-first`
  Exit code: `0`. Summary: `notes/agent-runs/2026-06-27/external_tutorials_fake-first_summary_201019.json`. Evidence type: fake-first runtime. Result: `2 passed, 0 skipped, 0 failed`. Tutorial logs: `notes/agent-runs/2026-06-27/external_tutorial_external_experimentspec_single_run_demo_201012.log`, `notes/agent-runs/2026-06-27/external_tutorial_external_expression_input_trajectory_wrapper_demo_201016.log`.
- Notebook portability:
  `conda run --no-capture-output -n om_env python tools/agent/check_notebook_portability.py experiments/tutorial`
  Exit code: `0`. Log path: none. Evidence type: notebook portability. Result: `25` notebooks scanned, `0` portability findings.
- Modelica/FMU preflight:
  `conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu`
  Exit code: `0`. Log path: none for the standalone preflight. Evidence type: real-runtime preflight. `OMPython` importable, `omc` reports `OpenModelica v1.28.0-dev-65-ga31662a52e (64-bit)`, and `fmpy` is `0.3.20`.
- External real-runtime tutorials:
  `conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode real-runtime`
  Exit code: `0`. Preflight log: `notes/agent-runs/2026-06-27/external_tutorials_preflight_modelica_fmu_201110.log`. Summary: `notes/agent-runs/2026-06-27/external_tutorials_real-runtime_summary_201156.json`. Evidence type: real-runtime. Result: `5 passed, 0 skipped, 0 failed`. Tutorial logs: `notes/agent-runs/2026-06-27/external_tutorial_external_fmu_ryu2022_real_demo_201111.log`, `notes/agent-runs/2026-06-27/external_tutorial_external_om_bicmpk_real_demo_201114.log`, `notes/agent-runs/2026-06-27/external_tutorial_external_expression_input_trajectory_runtime_smoke_201125.log`, `notes/agent-runs/2026-06-27/external_tutorial_direct_om_combitimetable_wrapper_demo_201134.log`, `notes/agent-runs/2026-06-27/external_tutorial_external_fmu_roundtrip_demo_201152.log`.
- Book compilation from `DocSources/`:
  `pdflatex --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex`, `biber main`, `pdflatex --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex`, `pdflatex --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex`
  Exit codes: `0`, `0`, `0`, `0`. Log paths: `DocSources/main.log`, `DocSources/main.blg`. Evidence type: book compilation. Output: `DocSources/main.pdf`, `329` pages, `2,579,858` bytes.
- Final LaTeX log inspection: errors `0`, fatal errors `0`, LaTeX warnings `0`, biblatex warnings `0`, undefined references `0`, unresolved citation warnings `0`, package-install prompts `0`. Non-blocking layout diagnostics: `Overfull \hbox` count `10`, `Underfull \hbox` count `140`.
- Final whitespace check:
  `git diff --check`
  Exit code: `0`. Evidence type: static diff hygiene.

Generated versus user-owned artifacts:

- Source declarations: `experiments/tutorial/ryu2022/external_fmu_ryu2022_single_run.experimentspec`, `experiments/tutorial/bicmpk/external_om_bicmpk_single_run.experimentspec`.
- Regenerable generated scaffolds: `experiments/tutorial/ryu2022/external_fmu_ryu2022_single_run.py`, `experiments/tutorial/bicmpk/external_om_bicmpk_single_run.py`.
- User-owned real-runtime drivers: `experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.py`, `experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.py`.
- External-real notebooks generated from the maintained drivers and then treated as editable tutorial artifacts: `experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.ipynb`, `experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.ipynb`.

Regeneration commands:

```powershell
conda run --no-capture-output -n om_env python scripts/experimentspec_generate.py experiments/tutorial/ryu2022/external_fmu_ryu2022_single_run.experimentspec --overwrite
conda run --no-capture-output -n om_env python scripts/experimentspec_generate.py experiments/tutorial/bicmpk/external_om_bicmpk_single_run.experimentspec --overwrite

conda run --no-capture-output -n om_env python scripts/experimentspec_generate_real_driver.py experiments/tutorial/ryu2022/external_fmu_ryu2022_single_run.experimentspec --output experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.py --dry-run
conda run --no-capture-output -n om_env python scripts/experimentspec_generate_real_driver.py experiments/tutorial/bicmpk/external_om_bicmpk_single_run.experimentspec --output experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.py --dry-run

conda run --no-capture-output -n om_env python scripts/experimentspec_py_to_notebook.py experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.py --mode external-real --overwrite
conda run --no-capture-output -n om_env python scripts/experimentspec_py_to_notebook.py experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.py --mode external-real --overwrite
```

Skipped or deferred checks:

- Full notebook execution was not run in Phase 9; notebook portability was validated separately and no notebook-execution success is claimed.
- No real-runtime checks were skipped: Modelica/FMU preflight passed and all five real-runtime tutorial commands passed.

Unresolved risks and deferred cleanup:

- `tests/test_sweeps.py` emits three non-failing `PytestReturnNotNoneWarning` warnings.
- The book compiles cleanly, but non-blocking box diagnostics remain (`10` overfull, `140` underfull).

**Roadmap final status:** completed. Future implementation should start from a new roadmap or a focused maintenance prompt rather than an invented Phase 10.

---

## 7. Roadmap live-update protocol

At the end of each phase, the agent must update this document:

1. Change phase status from `ready/planned` to `completed` or `blocked`.
2. Add a dated completion note under the phase.
3. Record exact validation commands, exit codes, and log paths.
4. State whether validation was static, sandbox, fake-first, real-runtime, notebook, or book compilation.
5. If a phase is blocked, state the blocking cause and do not silently advance the roadmap.
6. Move the next phase to `ready to implement`.
7. Replace the `Current implementation prompt` section with the prompt for the next phase.
8. Preserve the completed phase prompt in the phase completion note or an appendix if useful.

---

## 8. Roadmap execution handoff

Recommended executor prompt file:

```text
.github/prompts/action-execute-roadmap-phases.prompt.md
```

Default execution mode:

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
```

The first implementation phase prompt is the `Current implementation prompt — Phase 1` section below. The planning prompt `.github/prompts/action-plan-roadmap.prompt.md` must not be used as implementation authority and must not implement anything.

Recommended first implementation phase:

```text
Phase 1 — Direct OM reusable real-driver helper and biCmpPK driver refactor
```

Automatic continuation is allowed only when the user starts a later run with:

```text
ROADMAP_EXECUTION_MODE = auto_continue_until_blocked
```

and the run reads `.github/prompts/action-execute-roadmap-phases.prompt.md`, the latest version of this roadmap from disk, and the ready-to-use phase prompt recorded in this roadmap. Even in automatic mode, continuation must stop at any failed continuation gate recorded by the execution prompt.

---

## 9. Current implementation prompt — completed

There is no next implementation prompt for this roadmap. Phase 9 completed the final full-scope validation and handoff on 2026-06-27. Future implementation work should begin from a new roadmap or a focused maintenance prompt with fresh scope, editable files, and validation commands.

---

## 10. Notes for future prompts

Future prompts should keep this structure:

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase

Read and follow:
- .github/copilot-instructions.md
- .github/prompts/action-execute-roadmap-phases.prompt.md
- <artifact/workflow prompts relevant to the phase>
- doc/guia_operativa_agentes_pyxcybsim.md
- doc/pyxcybsim_external_driver_notebook_roadmap.md

Task:
Implement Phase N of doc/pyxcybsim_external_driver_notebook_roadmap.md.

Editable files:
- <explicit list>

Do not edit:
- <explicit generated or out-of-scope files>

Validation:
- <exact commands>

Completion requirements:
- update this roadmap with status, commands, exit codes, logs, and Phase N+1 prompt.
```
