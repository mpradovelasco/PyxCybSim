# Roadmap: Real External Model Examples and Tutorial Taxonomy

Status: planned
Last updated: 2026-06-26
Recommended executor prompt: `.github/prompts/action-execute-roadmap-phases.prompt.md`
Default execution mode: `ROADMAP_EXECUTION_MODE = stop_after_each_phase`

## Purpose

This living roadmap tracks the documentation and tutorial cleanup for the two
external-model chapters:

- `DocSources/chapters/10_modelica_integration.tex`
- `DocSources/chapters/11_experimentspec_dsl.tex`

The objective is to make the external-model workflow clear for a human reader:

```text
.experimentspec source
  -> generated scaffold, regenerable, not hand-edited
  -> runtime driver, human-maintained and executable
  -> optional tutorial notebook
```

The roadmap also separates fake-first teaching examples from real-runtime
examples so that `experiments/tutorial/` remains understandable.

## Current Context

The repository already contains:

- a real FMU artifact:
  `core/models_mo/models/fmu/Ryu2022/CybSim_UseCases_Papers_PBPK_frmRyu2022_fullMod.fmu`;
- a real/skip-friendly FMU API tutorial:
  `experiments/tutorial/external_fmu_roundtrip_demo.py`;
- a real/skip-friendly Direct OpenModelica scalar override tutorial:
  `experiments/tutorial/direct_om_bicmpk_dose_override_demo.py`;
- a real/skip-friendly Direct OpenModelica wrapper smoke:
  `experiments/tutorial/direct_om_combitimetable_wrapper_demo.py`;
- fake-first external `.experimentspec` tutorials:
  `experiments/tutorial/external_experimentspec_single_run_demo.py`;
  `experiments/tutorial/external_expression_input_trajectory_wrapper_demo.py`.

The documentation gap is that the real API examples in chapter 10 are not
connected end-to-end to real `.experimentspec` examples in chapter 11. The
chapter 11 external examples emphasize fake-first execution and do not yet
explain scaffold versus runtime driver strongly enough.

## Target Capability

After this roadmap is executed, both chapters should present real, end-to-end
examples for the two main external routes:

1. FMU route:
   real Ryu2022 FMU -> `.experimentspec` -> generated scaffold -> real runtime
   driver -> execution and result summary.
2. Direct OpenModelica route:
   real `CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK` model ->
   `.experimentspec` -> generated scaffold -> real runtime driver -> execution
   and result summary or visualization.

The chapters should also explain where fake-first examples live, why they
exist, and how they differ from real-runtime examples.

## Non-goals

- Do not silently change FMU, OpenModelica, solver, time-grid, event, dose,
  input-trajectory, ZOH, export, or metric semantics.
- Do not hand-edit generated scaffolds except by regenerating them from their
  `.experimentspec` source.
- Do not require FMPy, OMPython, OpenModelica, or a local CybSim runtime for
  ordinary sandbox validation.
- Do not reorganize unrelated internal V1.0 tutorial examples.
- Do not introduce dataset, metric, or scenario orchestration logic into the
  Modelica/FMU adapter layer.

## Affected Layers

- Documentation: chapters 10 and 11.
- Declarative experiment specs: external `.experimentspec` sources.
- Generated runner scaffolds: derived `.py` files from
  `scripts/experimentspec_generate.py`.
- Runtime tutorial drivers: maintained scripts that inject fake or real
  backend runners.
- External model layer: used through existing public APIs only.
- Tooling: `tools/agent/run_external_tutorials.py`.
- Tests: focused tutorial/tooling tests only.

## Architectural Contract

Generated external scaffolds are derived artifacts. They should be regenerated
with:

```powershell
conda run --no-capture-output -n om_env python scripts/experimentspec_generate.py experiments/tutorial/<name>.experimentspec --overwrite
```

They should not contain tutorial-specific runtime policy. Runtime-specific
behavior belongs in a separate maintained driver, for example:

```python
from core.models_mo.external_runner import run_fmu_external
import external_fmu_ryu2022_single_run as scaffold

result = scaffold.run(fmu_runner=run_fmu_external)
```

For Direct OpenModelica:

```python
from core.models_mo.om_runtime import run_om_external
import external_om_bicmpk_single_run as scaffold

result = scaffold.run(om_runner=run_om_external)
```

Drivers should handle runtime preflight, skip/fail reporting, optional dose
tables, summaries, plots, and tutorial ergonomics. The `.experimentspec` remains
the declarative source of truth.

## Phase Tracker

| Phase | Status | Result summary | Validation summary |
|---|---|---|---|
| Phase 1 - Tutorial taxonomy and fake-first relocation | pending |  |  |
| Phase 2 - Real FMU declarative example | pending |  |  |
| Phase 3 - Real Direct OM declarative example | pending |  |  |
| Phase 4 - Chapter 11 rewrite/additions | pending |  |  |
| Phase 5 - Chapter 10 cross-link additions | pending |  |  |
| Phase 6 - Tooling and real-runtime tutorial plan | pending |  |  |

## Phase 1 - Tutorial Taxonomy and Fake-first Relocation

Objective: make the tutorial folder easier to understand before adding more
examples.

Rationale: adding new real examples without separating fake-first examples would
increase naming and navigation confusion.

Scope:

- classify external tutorials used by chapters 10 and 11;
- move fake-first-only external tutorials to a clearer location, proposed:
  `experiments/tutorial/fake_first/`;
- keep real or skip-friendly real runtime tutorials in `experiments/tutorial/`;
- update references in tests, tooling, tasks, notebooks, and chapters.

Editable files:

- `experiments/tutorial/fake_first/` and moved fake-first tutorial files;
- tests referencing moved files;
- `.vscode/tasks.json` if it references moved scripts;
- `tools/agent/run_external_tutorials.py`;
- `DocSources/chapters/10_modelica_integration.tex`;
- `DocSources/chapters/11_experimentspec_dsl.tex`.

Read-only context files:

- `.github/prompts/action-plan-roadmap.prompt.md`;
- `.github/prompts/flow-sim-modelica.prompt.md`;
- `.github/prompts/create-experiment-spec.prompt.md`;
- current external tutorial scripts and notebooks.

Implementation tasks:

- confirm the final fake-first destination name;
- move only fake-first external tutorials involved in chapters 10/11;
- preserve importable module names or update tests deterministically;
- update `run_external_tutorials.py` fake-first plan paths;
- update chapter references to the new fake-first location;
- avoid touching unrelated internal V1.0 examples.

Validation commands:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experimentspec_tooling_external.py tests/test_external_tutorial_validation_tool.py tests/test_external_roundtrip_demo.py
```

Acceptance criteria:

- fake-first and real-runtime tutorial locations are visually distinct;
- all moved references are updated;
- focused sandbox tests pass;
- no generated scaffold is hand-edited as source.

Risks and mitigations:

- Risk: notebooks may contain stale paths.
  Mitigation: inspect notebooks or update generated notebook sources only with
  notebook-aware tools if edits are required.
- Risk: moving modules breaks imports.
  Mitigation: update imports/tests in one focused phase.

Explicit exclusions:

- no new real examples in this phase;
- no runtime execution beyond focused tests unless needed to verify paths.

Dependencies: none.

## Phase 2 - Real FMU Declarative Example

Objective: add a real `.experimentspec` example for the versioned Ryu2022 FMU.

Rationale: chapter 10 already has a real/skip-friendly FMU API tutorial, but
chapter 11 lacks a real FMU declarative path.

Scope:

- create a real FMU `.experimentspec`;
- generate its scaffold;
- create a maintained real-runtime driver;
- add focused tests or extend existing tutorial validation as appropriate.

Proposed files:

- `experiments/tutorial/external_fmu_ryu2022_single_run.experimentspec`;
- `experiments/tutorial/external_fmu_ryu2022_single_run.py` generated;
- `experiments/tutorial/external_fmu_ryu2022_real_demo.py`;
- focused tests under `tests/`.

Implementation tasks:

- inspect the FMU metadata using existing project APIs, not guessed variable
  names;
- declare a minimal external FMU runtime and variables;
- generate the scaffold with `scripts/experimentspec_generate.py`;
- write a driver that injects or delegates to the real FMU runner and skips
  cleanly when FMPy/FMU runtime is unavailable;
- optionally export/reload tables if the result contract supports it cleanly.

Validation commands:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_parser.py tests/test_experiment_spec_external_validator.py tests/test_experimentspec_tooling_external.py tests/test_external_roundtrip_demo.py
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
conda run --no-capture-output -n om_env python experiments/tutorial/external_fmu_ryu2022_real_demo.py
```

Acceptance criteria:

- the `.experimentspec` parses, validates, and lowers;
- the generated scaffold is reproducible;
- the driver runs or skips with clear runtime diagnostics;
- chapter 11 can show the full source-to-scaffold-to-driver flow.

Risks and mitigations:

- Risk: FMU variable names drift or are hard to document.
  Mitigation: use `inspect_fmu_xml`/metadata-driven selection and document the
  chosen variable.
- Risk: FMPy unavailable.
  Mitigation: skip-friendly driver and explicit preflight.

Explicit exclusions:

- no new FMU export in this phase; use the existing versioned FMU artifact.

Dependencies: Phase 1 recommended but not strictly required.

## Phase 3 - Real Direct OM Declarative Example

Objective: add a real `.experimentspec` example for the CybSim biCmpPK Direct
OpenModelica route.

Rationale: chapter 10 has a real Direct OM scalar override tutorial for
`biCmpPK`, but chapter 11 does not show the same kind of real model through
`.experimentspec`.

Scope:

- create a real Direct OM `.experimentspec`;
- generate its scaffold;
- create a maintained real-runtime driver;
- reuse validated concepts from `direct_om_bicmpk_dose_override_demo.py`.

Proposed files:

- `experiments/tutorial/external_om_bicmpk_single_run.experimentspec`;
- `experiments/tutorial/external_om_bicmpk_single_run.py` generated;
- `experiments/tutorial/external_om_bicmpk_real_demo.py`;
- focused tests under `tests/`.

Implementation tasks:

- confirm model class, output variable, parameter override, time grid, and
  package path semantics from the existing demo;
- declare the external OM runtime and variables;
- generate the scaffold with `scripts/experimentspec_generate.py`;
- write a skip-friendly real driver that uses the real OpenModelica runner;
- preserve the distinction between scalar override and input trajectory
  consumption.

Validation commands:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_execution.py tests/test_experiment_spec_external_parser.py tests/test_experiment_spec_external_validator.py
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
conda run --no-capture-output -n om_env python experiments/tutorial/external_om_bicmpk_real_demo.py
```

Acceptance criteria:

- the `.experimentspec` parses, validates, lowers, and maps to a real Direct OM
  request;
- the driver runs or skips with clear OpenModelica diagnostics;
- generated scaffolds remain regenerable and free of tutorial-specific logic.

Risks and mitigations:

- Risk: Direct OM output names vary between CybSim versions.
  Mitigation: preserve fallback/diagnostic behavior from the existing demo.
- Risk: CybSim package path unavailable.
  Mitigation: skip-friendly runtime driver.

Explicit exclusions:

- no automatic wrapper generation;
- no table-backed input trajectory for the biCmpPK example unless explicitly
  planned in a later roadmap.

Dependencies: Phase 1 recommended; Phase 2 independent.

## Phase 4 - Chapter 11 Rewrite/Additions

Objective: make the declarative experiment specification chapter very clear
about real external workflows.

Scope:

- add a section: "Generated scaffold versus runtime driver";
- add a section: "Real FMU `.experimentspec` end-to-end";
- add a section: "Real Direct OpenModelica `.experimentspec` end-to-end";
- add a section or note explaining fake-first examples and their location;
- update the golden examples appendix.

Editable files:

- `DocSources/chapters/11_experimentspec_dsl.tex`.

Implementation tasks:

- explain concepts before code;
- show commands that create scaffolds;
- show why generated scaffolds are not edited manually;
- show runtime driver responsibilities;
- connect fake-first examples to contract validation, not real runtime evidence.

Validation commands:

```powershell
git diff --check
rg "external_fmu_ryu2022|external_om_bicmpk|fake_first|scaffold|runtime driver" DocSources/chapters/11_experimentspec_dsl.tex
```

Acceptance criteria:

- a human reader can answer: what do I edit, what do I regenerate, what do I
  execute, and why;
- the two real external routes are documented end-to-end.

Dependencies: Phases 2 and 3 preferred so the chapter references real files.

## Phase 5 - Chapter 10 Cross-link Additions

Objective: connect the external model integration chapter to the new real
declarative examples.

Scope:

- add a subsection such as "Same real models through `.experimentspec`";
- link the FMU API workflow to the real FMU declarative workflow;
- link the Direct OM API workflow to the real Direct OM declarative workflow;
- clarify that fake-first examples validate PyxCybSim-side contracts.

Editable files:

- `DocSources/chapters/10_modelica_integration.tex`.

Validation commands:

```powershell
git diff --check
rg "Same real models|external_fmu_ryu2022|external_om_bicmpk|fake-first" DocSources/chapters/10_modelica_integration.tex
```

Acceptance criteria:

- chapter 10 remains the API/runtime chapter;
- chapter 11 remains the declarative source chapter;
- cross-links avoid duplicating the full grammar.

Dependencies: Phases 2 and 3 preferred.

## Phase 6 - Tooling and Real-runtime Tutorial Plan

Objective: align `tools/agent/run_external_tutorials.py` with the new taxonomy.

Scope:

- keep fake-first validation in `--mode fake-first`;
- add real declarative FMU and real declarative OM drivers to `--mode real-runtime`;
- keep CombiTimeTable as wrapper smoke, not the main scientific OM model;
- update tests of tutorial names and paths.

Editable files:

- `tools/agent/run_external_tutorials.py`;
- `tests/test_external_tutorial_validation_tool.py`;
- other focused tutorial/tooling tests if paths move.

Validation commands:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_external_tutorial_validation_tool.py tests/test_experimentspec_tooling_external.py
conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode fake-first
conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode real-runtime
```

Acceptance criteria:

- fake-first and real-runtime modes are semantically clean;
- real-runtime mode reports skips rather than false success when optional
  runtimes are unavailable;
- summary JSON remains machine-readable.

Dependencies: Phases 1, 2, and 3.

## Recommended First Implementation Phase

Start with Phase 1 - Tutorial taxonomy and fake-first relocation.

Reason: the tutorial namespace is already confusing. If new real examples are
added before fake-first examples are separated and named clearly, the book will
be harder to understand.

## Ready-to-use Prompt for Phase 1

Use this prompt when starting execution:

```text
Use `.github/prompts/action-execute-roadmap-phases.prompt.md`,
`.github/prompts/flow-sim-modelica.prompt.md`, and this `roadmap.md`.

ROADMAP_EXECUTION_MODE = stop_after_each_phase

Implement Phase 1 - Tutorial taxonomy and fake-first relocation.

Task:
Reorganize only fake-first external tutorials used by
`DocSources/chapters/10_modelica_integration.tex` and
`DocSources/chapters/11_experimentspec_dsl.tex` into
`experiments/tutorial/fake_first/` or an equivalent clear location if repository
inspection shows a better existing convention. Keep real or skip-friendly
real-runtime examples in `experiments/tutorial/`.

Constraints:
- preserve `.experimentspec` files as declarative sources;
- do not hand-edit generated scaffolds as source;
- do not move unrelated internal V1.0 examples;
- update tests, tasks, docs, and `tools/agent/run_external_tutorials.py`
  references;
- use notebook-aware tools if notebook path edits are required;
- validate with the focused sandbox commands listed for Phase 1.

Report:
- files modified;
- phases completed;
- commands and exit codes;
- validation outcome;
- any blocked or deferred items;
- update the Phase Tracker and Phase 1 result fields in `roadmap.md`.
```

## Roadmap Execution Handoff

When execution begins, use:

- recommended executor prompt file:
  `.github/prompts/action-execute-roadmap-phases.prompt.md`;
- default execution mode:
  `ROADMAP_EXECUTION_MODE = stop_after_each_phase`;
- first implementation phase:
  Phase 1 - Tutorial taxonomy and fake-first relocation.

This planning document must not be treated as implementation. Automatic
continuation across phases requires an explicit
`ROADMAP_EXECUTION_MODE = auto_continue_until_blocked`.

## Phase Implementation Log

Append entries below as phases are completed.

### Log Entry Template

```text
Date:
Phase:
Status:
Files modified:
Commands executed:
Exit codes:
Validation outcome:
Log paths:
Result summary:
Deferred work:
Next recommended phase:
```
