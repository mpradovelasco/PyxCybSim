# Roadmap: Extending the PyxCybSim LaTeX Book for the External Model Layer

## Purpose

This document records the planned roadmap for extending the PyxCybSim LaTeX book under `DocSources/`.

The main documentation target is the new external model layer: OpenModelica direct execution, FMU execution, explicit wrappers for CybSim/OpenModelica models, external datasets, metrics, exports, and the current external `.experimentspec` route.

This roadmap is intentionally editable during execution. Each phase should be updated after completion with:

- files inspected;
- files modified;
- validation commands;
- exit status;
- log paths;
- unresolved risks;
- next recommended phase.

## Current Context and Assumptions

The LaTeX book lives in `DocSources/`. The main entry point is:

```text
DocSources/main.tex
```

The book currently includes chapters `00` through `11`:

```text
DocSources/chapters/00_introduction.tex
DocSources/chapters/01_mathematical_foundations.tex
DocSources/chapters/02_software_architecture.tex
DocSources/chapters/03_building_and_simulation_of_models.tex
DocSources/chapters/04_simulation_engines.tex
DocSources/chapters/05_parametric_and_mc_studies.tex
DocSources/chapters/06_dosing_events_and_datasets.tex
DocSources/chapters/07_study_api_standard_studies.tex
DocSources/chapters/08_pk_metrics.tex
DocSources/chapters/09_r_integration.tex
DocSources/chapters/10_modelica_integration.tex
DocSources/chapters/11_experimentspec_dsl.tex
```

The current `DocSources/chapters/10_modelica_integration.tex` is essentially empty and only contains:

```tex
\chapter{Connection with OpenModelica}
```

The current `DocSources/chapters/11_experimentspec_dsl.tex` is already substantial. It documents the declarative experiment specification layer, has a golden examples appendix, and has a grammar/reference appendix. However, it mainly documents the internal `VERSION: 1.0` contract and still describes some external integrations as deferred. The current codebase already supports external `.experimentspec` declarations through `VERSION: 1.1` and `VERSION: 1.2`, so chapter 11 must be updated.

The LaTeX preamble already defines appropriate minted environments:

```text
pkmPython
pkmPythonLines
pkmModelica
pkmModelicaLines
pkmTextListing
```

No preamble change is expected unless implementation later proves that an existing style is insufficient.

The local LaTeX route is direct MiKTeX CLI. The book uses `minted`, so full compilation requires `-shell-escape`. `latexmk` is not selected on this machine because Perl is unavailable.

## Target Capability

The final book update should provide a clear, precise, and readable English explanation of:

1. The external model layer under `core.models_mo`.
2. The common external-result contract: model references, variables, diagnostics, provenance, and `ExternalSimulationOutcome`.
3. The FMU route: FMU generation from PyxCybSim/CybSim Modelica classes, FMU discovery/inspection, `FMUSimulationRequest`, `FMPyRuntimeBackend`, FMU case runners, conversion to external outcomes, dataset bridge, metrics, and exports.
4. The direct OpenModelica route: `OMSimulationRequest`, `OMDirectRuntimeBackend`, `run_om_external`, `OMExternalCaseSpec`, `run_om_external_batch`, working directories, result-file provenance, and diagnostics.
5. Explicit wrappers for CybSim/OpenModelica models, including scalar override cases, table-backed input trajectories, `CombiTimeTable` wrappers, generated wrappers, reviewed analytic wrappers, and why automatic hidden binding should be avoided.
6. Tutorial/golden examples in `experiments/tutorial`, preferably with `.ipynb` entry points that call reusable `.py` scripts when appropriate.
7. The relationship between direct external APIs and external `.experimentspec` declarations.
8. The current external `.experimentspec` contract in chapter 11, including `VERSION: 1.1` and `VERSION: 1.2`.
9. The grammar/reference appendix updates required for external declarations.
10. A small forward-looking note that a future graphical layer may use the same explicit contracts, without designing or implementing the GUI now.

## Non-Goals

This roadmap does not plan to implement the graphical layer.

It does not plan to change solver semantics, time semantics, event semantics, input-trajectory semantics, state-jump semantics, unit semantics, dataset column semantics, metrics definitions, public APIs, or external runtime behavior.

It does not plan to move:

- `.experimentspec` parsing, validation, or lowering logic into `core.models_mo`;
- external adapter or runner logic into `core/scenarios/experiment_specs`;
- metrics logic into simulation orchestration;
- dataset/export semantics into metrics;
- model-definition semantics into experiment lowering.

It does not plan to edit generated artifacts, `_minted/`, LaTeX logs, PDFs, cached outputs, or external runtime byproducts as source.

## Affected Layers and Files

### Primary Artifact Layer

Documentation/book layer:

```text
DocSources/
```

### Secondary Context Layers

External model layer:

```text
core/models_mo/
```

Declarative experiment specification layer:

```text
core/scenarios/experiment_specs/
```

Tutorial and executable documentation layer:

```text
experiments/tutorial/
```

Tests and validation:

```text
tests/test_external_*.py
tests/test_om_*.py
tests/test_experiment_spec_external_*.py
tools/agent/
```

### Editable Files Planned

Likely documentation files:

```text
DocSources/chapters/10_modelica_integration.tex
DocSources/chapters/11_experimentspec_dsl.tex
```

Optional cross-reference updates:

```text
DocSources/chapters/00_introduction.tex
DocSources/chapters/02_software_architecture.tex
```

Likely tutorial/golden example files:

```text
experiments/tutorial/external_fmu_workflow_dataset_metrics_tutorial.ipynb
experiments/tutorial/external_fmu_roundtrip_demo.py
experiments/tutorial/direct_om_combitimetable_wrapper_demo.py
experiments/tutorial/direct_om_combitimetable_wrapper_demo.ipynb
experiments/tutorial/external_expression_input_trajectory_wrapper_demo.py
experiments/tutorial/external_expression_input_trajectory_wrapper_demo.ipynb
```

Possible external `.experimentspec` tutorial files:

```text
experiments/tutorial/external_experimentspec_single_run_example.experimentspec
experiments/tutorial/external_experimentspec_single_run_demo.py
experiments/tutorial/external_experimentspec_single_run_demo.ipynb
```

Optional helper tooling, only if Phase 1 or later confirms it is worthwhile:

```text
tools/agent/run_external_tutorials.py
tests/test_external_tutorial_validation_tool.py
```

### Read-Only Context Files

Core LaTeX structure:

```text
DocSources/main.tex
DocSources/preamble.tex
DocSources/macros.tex
DocSources/references.bib
```

External model implementation:

```text
core/models_mo/config.py
core/models_mo/external_adapter.py
core/models_mo/external_runner.py
core/models_mo/fmu_runtime.py
core/models_mo/fmu_tools.py
core/models_mo/om_runtime.py
core/models_mo/om_external_runner.py
core/models_mo/om_session.py
core/models_mo/om_wrapper_registry.py
core/models_mo/wrapper_generation.py
core/models_mo/expression_wrapper_generation.py
core/models_mo/expression_wrapper_equivalence.py
core/models_mo/expression_wrapper_binding.py
core/models_mo/external_datasets.py
core/models_mo/external_dataset_bridge.py
core/models_mo/external_timeseries_metrics.py
core/models_mo/external_exports.py
core/models_mo/external_pk_exports.py
core/models_mo/external_pknca_execution.py
core/models_mo/external_nonmem_execution.py
core/models_mo/wrappers/CombiTimeTableSmoke/package.mo
```

External `.experimentspec` implementation:

```text
core/scenarios/experiment_specs/parser.py
core/scenarios/experiment_specs/validator.py
core/scenarios/experiment_specs/external_execution.py
core/scenarios/experiment_specs/external_input_trajectories.py
```

Experiment-spec tooling:

```text
scripts/experimentspec_generate.py
scripts/experimentspec_py_to_notebook.py
```

Focused tests:

```text
tests/test_external_adapter.py
tests/test_external_runner.py
tests/test_external_dataset_bridge.py
tests/test_external_datasets.py
tests/test_external_timeseries_metrics.py
tests/test_external_exports.py
tests/test_fmu_runtime.py
tests/test_fmu_interface.py
tests/test_fmu_run_smoke.py
tests/test_om_runtime.py
tests/test_om_external_runner.py
tests/test_om_input_trajectories.py
tests/test_om_wrapper_registry.py
tests/test_om_wrapper_generation.py
tests/test_om_expression_wrapper_generation.py
tests/test_om_expression_wrapper_equivalence.py
tests/test_om_expression_wrapper_binding.py
tests/test_direct_om_bicmpk_real_smoke.py
tests/test_direct_om_combitimetable_wrapper_smoke.py
tests/test_experiment_spec_external_parser.py
tests/test_experiment_spec_external_validator.py
tests/test_experiment_spec_external_execution.py
tests/test_experiment_spec_external_input_trajectories.py
tests/test_experimentspec_tooling_external.py
tests/test_external_experimentspec_tutorial_example.py
```

## Architectural Contract

The book should explain the external model layer as an explicit control and data-contract layer, not as a hidden extension of the internal simulation managers.

The direct external API path should be presented as:

```text
external model artifact or OpenModelica model
-> explicit runtime request
-> backend execution
-> ExternalSimulationOutcome
-> dataset bridge / metrics / exports
```

The external `.experimentspec` path should be presented as:

```text
.experimentspec VERSION 1.1 / 1.2
-> parser / typed IR
-> validation
-> external lowering
-> explicit injected runner or wrapper-bound execution
-> ExternalSimulationOutcome / declared artifacts
```

Chapter 10 should cover direct APIs, FMU access, direct OpenModelica access, wrappers, datasets, metrics, exports, and tutorial examples.

Chapter 11 should cover declarative external `.experimentspec` syntax, validation, lowering, execution hooks, external input trajectories, and grammar/reference updates.

Chapter 10 should refer readers to chapter 11 for declarative `.experimentspec` execution rather than duplicating the grammar.

Chapter 11 should refer back to chapter 10 for the direct external runtime and wrapper concepts.

## Golden Examples Plan

### Golden Example 1: FMU Workflow, Dataset Bridge, Metrics, and Export

Candidate sources:

```text
experiments/tutorial/external_fmu_workflow_dataset_metrics_tutorial.ipynb
experiments/tutorial/external_fmu_roundtrip_demo.py
```

Purpose:

- show the FMU route;
- inspect or select an FMU;
- execute a case when runtime resources exist, or use a deterministic synthetic/fake-first outcome where appropriate;
- convert to `ExternalSimulationOutcome`;
- create long/wide data;
- bridge into dataset artifacts;
- compute external time-series metrics;
- export and reload external outcomes.

Book placement:

- body of chapter 10 for the main FMU workflow;
- chapter 10 appendix as one golden example walkthrough;
- table of related examples for additional FMU scripts/notebooks.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py experiments/tutorial/external_fmu_workflow_dataset_metrics_tutorial.ipynb --errors --large-outputs
conda run --no-capture-output -n om_env python tools/agent/run_notebook.py experiments/tutorial/external_fmu_workflow_dataset_metrics_tutorial.ipynb --clear-first --inplace
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_external_roundtrip_demo.py tests/test_external_dataset_bridge.py tests/test_external_timeseries_metrics.py tests/test_external_exports.py
```

Optional real-runtime validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope modelica --paths tests/test_fmu_run_smoke.py
```

### Golden Example 2: Direct OpenModelica Wrapper and Input Trajectory

Candidate sources:

```text
experiments/tutorial/direct_om_combitimetable_wrapper_demo.py
experiments/tutorial/direct_om_combitimetable_wrapper_demo.ipynb
experiments/tutorial/external_expression_input_trajectory_wrapper_demo.py
experiments/tutorial/external_expression_input_trajectory_wrapper_demo.ipynb
core/models_mo/wrappers/CombiTimeTableSmoke/package.mo
```

Purpose:

- show direct OpenModelica execution;
- explain why explicit wrappers are needed;
- show table materialization for input trajectories;
- show `CombiTimeTable(tableOnFile=true)` wrapper binding;
- show parameter overrides such as table file and table name;
- show fake-first request inspection and optional real-runtime smoke;
- show that automatic hidden wrapper binding is intentionally avoided.

Book placement:

- body of chapter 10 for wrappers and direct OM execution;
- chapter 10 appendix as one golden example walkthrough;
- table of related examples for scalar override, analytic expression wrappers, and reviewed wrapper bindings.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py experiments/tutorial/external_expression_input_trajectory_wrapper_demo.ipynb --errors --large-outputs
conda run --no-capture-output -n om_env python tools/agent/run_notebook.py experiments/tutorial/external_expression_input_trajectory_wrapper_demo.ipynb --clear-first --inplace
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_input_trajectories.py tests/test_om_wrapper_registry.py tests/test_om_input_trajectories.py
```

Optional real-runtime validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope modelica --paths tests/test_direct_om_combitimetable_wrapper_smoke.py
```

### Golden Example 3: External `.experimentspec`

Candidate sources:

```text
experiments/tutorial/external_experimentspec_single_run_example.experimentspec
experiments/tutorial/external_experimentspec_single_run_demo.py
experiments/tutorial/external_expression_input_trajectory_wrapper_demo.py
```

Purpose:

- document `VERSION: 1.1` for basic external FMU/OpenModelica declarations;
- document `VERSION: 1.2` for `EXTERNAL_INPUT_TRAJECTORIES`;
- show parse/validate/prepare/lower/run;
- show explicit runner injection;
- show external scaffold generation and notebook generation;
- show fake-first execution for reliable tutorial validation.

Book placement:

- chapter 11 body;
- chapter 11 golden examples appendix;
- chapter 11 grammar/reference appendix.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_parser.py tests/test_experiment_spec_external_validator.py tests/test_experiment_spec_external_execution.py tests/test_experiment_spec_external_input_trajectories.py tests/test_experimentspec_tooling_external.py tests/test_external_experimentspec_tutorial_example.py
```

## Related Examples to Catalogue in Tables

These examples may not all need full walkthroughs, but they should be classified in tables in the chapter 10 or 11 appendices:

```text
experiments/tutorial/FMU_Inspect_and_Simulate_Demo.ipynb
experiments/tutorial/external_openmodelica_fmu_control_tutorial.ipynb
experiments/tutorial/external_fmu_workflow_dataset_metrics_tutorial.ipynb
experiments/tutorial/external_fmu_roundtrip_demo.py
experiments/tutorial/external_expression_input_trajectory_wrapper_demo.py
experiments/tutorial/external_expression_input_trajectory_wrapper_demo.ipynb
experiments/tutorial/external_experimentspec_single_run_example.experimentspec
experiments/tutorial/external_experimentspec_single_run_demo.py
experiments/tutorial/direct_om_bicmpk_dose_override_demo.py
experiments/tutorial/direct_om_bicmpk_dose_override_demo.ipynb
experiments/tutorial/direct_om_combitimetable_wrapper_demo.py
experiments/tutorial/direct_om_combitimetable_wrapper_demo.ipynb
experiments/tutorial/direct_om_analytic_expression_wrapper_demo.py
experiments/tutorial/direct_om_reviewed_expression_wrapper_binding_demo.py
```

## Proposed Chapter 10 Title and Outline

Recommended title:

```tex
\chapter{External Model Integration with OpenModelica and FMUs}
```

Proposed outline:

1. Motivation and scope.
2. External integration architecture.
3. Common external simulation contract.
4. FMU route and FMU generation.
   - How PyxCybSim exports FMUs from loaded CybSim/OpenModelica classes through `core/models_mo/export_fmu.py`.
   - How the CLI loads `CybSim/package.mo`, lists candidate non-partial Modelica models, and calls `OpenModelica.Scripting.buildModelFMU`.
   - The supported FMU interface modes: Model Exchange (`--type me`), Co-Simulation (`--type cs`), and combined ME+CS (`--type me_cs`) where OpenModelica supports it.
   - The default FMI version (`--version 2.0`), output root (`core/models_mo/models/fmu`, overridable through `FMU_OUT_DIR`), and model selection through `--model` or `CYBSIM_MODEL`.
   - The VS Code task entry points in `.vscode/tasks.json`: `FMU: List models (prompt roots)`, `FMU: Export (prompt model, ME)`, `FMU: Export (prompt model, CS)`, and `FMU: Export (env CYBSIM_MODEL, ME)`.
   - The operational difference between generating an FMU artifact and executing it later through `FMUSimulationRequest`/`FMPyRuntimeBackend`.
5. Direct OpenModelica route.
6. Explicit wrappers for CybSim/OpenModelica models.
7. Input trajectories and table-backed wrappers.
8. External outcomes, dataset bridge, metrics, and exports.
9. Relationship to declarative `.experimentspec`.
10. Practical guidance and runtime diagnostics.
11. Summary.
12. Appendix: golden examples.
13. Appendix/table: external tutorial map.

Code examples should use:

```tex
\begin{pkmPython}
...
\end{pkmPython}
```

```tex
\begin{pkmModelica}
...
\end{pkmModelica}
```

```tex
\begin{pkmTextListing}
...
\end{pkmTextListing}
```

## Proposed Chapter 11 Update Areas

Chapter 11 should be extended in these areas:

1. Version policy:
   - `VERSION: 1.0`: internal PyxCybSim model/study contract.
   - `VERSION: 1.1`: external model declarations and explicit external runtime descriptors.
   - `VERSION: 1.2`: external input trajectories and wrapper-bound table materialization.
2. Syntax overview:
   - add `EXTERNAL_MODEL`;
   - add `EXTERNAL_RUNTIME`;
   - add `EXTERNAL_OUTPUTS`;
   - add `EXTERNAL_EXPORTS`;
   - add `EXTERNAL_INPUT_TRAJECTORIES`.
3. Workflow section:
   - internal `.experimentspec` runner generation;
   - external scaffold generation;
   - explicit injected runners;
   - fake-first tutorial route;
   - notebook generation from generated runner where appropriate.
4. Worked examples:
   - external FMU single-run declaration;
   - direct OM declaration;
   - external expression input trajectory declaration.
5. Limitations section:
   - remove or revise statements that external support is fully deferred;
   - distinguish supported external execution from still-deferred external R/PKNCA/NONMEM execution if those remain deferred.
6. Golden examples appendix:
   - add external examples;
   - distinguish internal, external FMU, direct OM, input trajectory, and generated notebook examples.
7. Grammar/reference appendix:
   - add block reference for external blocks;
   - add validation constraints;
   - add unsupported/deferred forms.

## Phase List

### Phase 1: Documentation and Example Audit

Objective:

Confirm the book structure, current examples, current APIs, and exact external `.experimentspec` contract before editing.

Rationale:

Chapter 10 is empty, while the external implementation is broad. This phase prevents writing a polished chapter around obsolete or incomplete assumptions.

Scope:

Read-only audit.

Editable files:

None by default. If the user explicitly requests a persisted audit update, this roadmap file may be updated.

Read-only context files:

```text
DocSources/main.tex
DocSources/preamble.tex
DocSources/macros.tex
DocSources/chapters/10_modelica_integration.tex
DocSources/chapters/11_experimentspec_dsl.tex
experiments/tutorial/direct_om_*
experiments/tutorial/external_*
core/models_mo/*.py
core/scenarios/experiment_specs/external_execution.py
core/scenarios/experiment_specs/external_input_trajectories.py
tests/test_external_*.py
tests/test_om_*.py
tests/test_experiment_spec_external_*.py
```

Implementation tasks:

- inspect chapter style and existing appendices;
- inspect current external examples;
- classify examples into golden, supporting, or table-only references;
- identify missing `.ipynb` wrappers where a `.py` script is the source of truth;
- confirm external `.experimentspec` version support;
- confirm validation commands for each selected example;
- update this roadmap if needed.

Public/internal contracts:

No source behavior changes.

Validation commands:

Static inspection only.

Acceptance criteria:

- proposed final title and section outline for chapter 10;
- exact chapter 11 sections/appendices needing updates;
- selected golden examples and backup examples;
- validation commands for each example;
- open risks and blockers recorded.

Risks and mitigations:

Some notebooks may contain stale outputs or absolute paths. Mitigate by requiring `tools/agent/run_notebook.py` validation in later phases.

Explicit exclusions:

No LaTeX edits, no notebook edits, no script edits, no tests, no compilation.

Dependencies:

None.

#### Phase 1 Execution Results

Execution date:

```text
2026-06-25
```

Execution mode:

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
```

Files inspected:

```text
.github/prompts/action-execute-roadmap-phases.prompt.md
.github/prompts/latex-operational-local.prompt.md
doc/docsource_extension_external_layer.md
DocSources/main.tex
DocSources/preamble.tex
DocSources/macros.tex
DocSources/chapters/10_modelica_integration.tex
DocSources/chapters/11_experimentspec_dsl.tex
experiments/tutorial/external_fmu_workflow_dataset_metrics_tutorial.ipynb
experiments/tutorial/external_openmodelica_fmu_control_tutorial.ipynb
experiments/tutorial/external_fmu_roundtrip_demo.py
experiments/tutorial/external_expression_input_trajectory_wrapper_demo.py
experiments/tutorial/external_expression_input_trajectory_wrapper_demo.ipynb
experiments/tutorial/external_experimentspec_single_run_example.experimentspec
experiments/tutorial/external_experimentspec_single_run_demo.py
experiments/tutorial/direct_om_combitimetable_wrapper_demo.py
experiments/tutorial/direct_om_combitimetable_wrapper_demo.ipynb
experiments/tutorial/direct_om_bicmpk_dose_override_demo.py
experiments/tutorial/direct_om_bicmpk_dose_override_demo.ipynb
core/models_mo/external_adapter.py
core/models_mo/external_runner.py
core/models_mo/fmu_runtime.py
core/models_mo/om_runtime.py
core/models_mo/om_external_runner.py
core/models_mo/om_wrapper_registry.py
core/models_mo/om_input_trajectories.py
core/models_mo/wrappers/CombiTimeTableSmoke/package.mo
core/scenarios/experiment_specs/parser.py
core/scenarios/experiment_specs/validator.py
core/scenarios/experiment_specs/external_execution.py
core/scenarios/experiment_specs/external_input_trajectories.py
tests/test_external_*.py
tests/test_om_*.py
tests/test_experiment_spec_external_*.py
tests/test_experimentspec_tooling_external.py
```

Additional FMU-generation context inspected after user approval:

```text
.vscode/tasks.json
core/models_mo/export_fmu.py
core/models_mo/om_session.py
tests/test_fmu_interface.py
tests/test_fmu_run_smoke.py
```

Files modified during Phase 1 closeout:

```text
doc/docsource_extension_external_layer.md
```

Execution summary:

- Confirmed chapter 10 is empty apart from `\chapter{Connection with OpenModelica}`.
- Confirmed chapter 11 is a substantial internal `VERSION: 1.0` chapter and must be extended for external `VERSION: 1.1` and `VERSION: 1.2`.
- Selected the final chapter 10 title: `External Model Integration with OpenModelica and FMUs`.
- Selected golden examples for FMU, direct OpenModelica wrapper/input trajectory, and external `.experimentspec`.
- Confirmed the existing minted environments are sufficient.
- Confirmed the book should now document FMU generation from PyxCybSim/CybSim Modelica classes, including ME, CS, and ME+CS export through `core/models_mo/export_fmu.py` and `.vscode/tasks.json`.

Validation performed:

```text
Static inspection only.
```

Representative inspection commands:

```powershell
git -C "C:\DESARROLLOYDATOS\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim" status --short
rg -n "\\input|\\chapter|addbibresource|minted|newenvironment|chapterappendix|chaptersubappendix" DocSources/main.tex DocSources/preamble.tex DocSources/macros.tex
rg --files experiments/tutorial | rg "(direct_om|external_|FMU)"
rg -n "FMU|fmu|export|ME|CS|buildModelFMU" .vscode/tasks.json core/models_mo/export_fmu.py core/models_mo/om_session.py
```

Exit status:

```text
All retained inspection commands exited 0.
One exploratory rg command using absolute Windows glob patterns exited 1 and was replaced by a portable rg --files pipeline.
```

Open risks carried to Phase 2:

- notebooks may contain stale outputs or absolute local paths;
- optional OpenModelica/FMPy runtime availability must remain isolated from fake-first validation;
- `external_experimentspec_single_run_demo.py` may need a generated `.ipynb` entry point;
- the chapter 10 FMU section must distinguish FMU generation from FMU execution.

### Phase 2: Stabilize Golden Examples

Objective:

Make the selected golden examples reproducible and suitable for documentation.

Rationale:

The book chapter should document examples that have been executed or that skip optional external runtimes cleanly.

Scope:

Minimal edits to selected tutorial scripts/notebooks only.

Editable files:

```text
experiments/tutorial/external_fmu_workflow_dataset_metrics_tutorial.ipynb
experiments/tutorial/external_fmu_roundtrip_demo.py
experiments/tutorial/direct_om_combitimetable_wrapper_demo.py
experiments/tutorial/direct_om_combitimetable_wrapper_demo.ipynb
experiments/tutorial/external_expression_input_trajectory_wrapper_demo.py
experiments/tutorial/external_expression_input_trajectory_wrapper_demo.ipynb
```

Possible additional editable files:

```text
experiments/tutorial/external_experimentspec_single_run_demo.ipynb
```

Read-only context files:

```text
core/models_mo/
core/scenarios/experiment_specs/
scripts/experimentspec_generate.py
scripts/experimentspec_py_to_notebook.py
tests/test_external_*.py
tests/test_om_*.py
tests/test_experiment_spec_external_*.py
```

Implementation tasks:

- ensure fake-first examples execute without real OpenModelica/FMU dependencies;
- ensure real-runtime examples skip clearly when dependencies are unavailable;
- generate or refresh notebook entry points from scripts if useful;
- keep notebooks executable top to bottom;
- preserve outputs only when explicitly desired by the implementation prompt.

Public/internal contracts:

No runtime API changes unless a real defect is found and explicitly approved.

Validation commands:

```powershell
conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py experiments/tutorial/external_fmu_workflow_dataset_metrics_tutorial.ipynb --errors --large-outputs
conda run --no-capture-output -n om_env python tools/agent/run_notebook.py experiments/tutorial/external_fmu_workflow_dataset_metrics_tutorial.ipynb --clear-first --inplace
conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py experiments/tutorial/external_expression_input_trajectory_wrapper_demo.ipynb --errors --large-outputs
conda run --no-capture-output -n om_env python tools/agent/run_notebook.py experiments/tutorial/external_expression_input_trajectory_wrapper_demo.ipynb --clear-first --inplace
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_external_roundtrip_demo.py tests/test_experiment_spec_external_input_trajectories.py
```

Optional real-runtime validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope modelica --paths tests/test_direct_om_combitimetable_wrapper_smoke.py tests/test_direct_om_bicmpk_real_smoke.py tests/test_fmu_run_smoke.py
```

Acceptance criteria:

- selected fake-first examples validate;
- optional real-runtime path is clearly isolated;
- tutorial notebooks are source-of-truth friendly and do not rely on live kernel state;
- chapter-ready snippets and output summaries are identified.

Risks and mitigations:

Optional external runtimes may be unavailable. Mitigate with fake-first validation and explicit skip reporting.

Explicit exclusions:

No broad refactor; no API redesign; no hidden environment hacks.

Dependencies:

Phase 1.

#### Phase 2 Execution Results

Execution date:

```text
2026-06-25
```

Execution mode:

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
```

Files inspected:

```text
experiments/tutorial/external_fmu_workflow_dataset_metrics_tutorial.ipynb
experiments/tutorial/external_fmu_roundtrip_demo.py
experiments/tutorial/external_expression_input_trajectory_wrapper_demo.py
experiments/tutorial/external_expression_input_trajectory_wrapper_demo.ipynb
experiments/tutorial/direct_om_combitimetable_wrapper_demo.py
experiments/tutorial/direct_om_combitimetable_wrapper_demo.ipynb
experiments/tutorial/external_experimentspec_single_run_example.experimentspec
experiments/tutorial/external_experimentspec_single_run_demo.py
scripts/experimentspec_py_to_notebook.py
tests/test_experimentspec_tooling_external.py
tools/agent/inspect_notebook.py
tools/agent/run_notebook.py
tools/agent/check_notebook_portability.py
tools/agent/run_tests.py
```

Files modified:

```text
doc/docsource_extension_external_layer.md
experiments/tutorial/direct_om_combitimetable_wrapper_demo.ipynb
experiments/tutorial/external_expression_input_trajectory_wrapper_demo.ipynb
experiments/tutorial/external_fmu_workflow_dataset_metrics_tutorial.ipynb
experiments/tutorial/external_experimentspec_single_run_demo.ipynb
```

Modification summary:

- Made `direct_om_combitimetable_wrapper_demo.ipynb` repository-root resolution portable by walking upward to `pyproject.toml` instead of treating `Path.cwd()` as the repository root.
- Generated `external_experimentspec_single_run_demo.ipynb` from `external_experimentspec_single_run_demo.py` using the canonical `scripts/experimentspec_py_to_notebook.py` generator.
- Re-executed selected notebooks in place through `tools/agent/run_notebook.py --clear-first --inplace`, refreshing outputs and normalizing generated notebook cell ids.
- Confirmed the direct OM CombiTimeTable notebook can run the real runtime smoke on this machine.
- Confirmed the external expression-input wrapper notebook remains fake-first and reports `fake_runner_backend=fake-om`.
- Confirmed the FMU workflow notebook can use the available real FMU runtime path while retaining fake/synthetic fallback logic.
- Confirmed the external `.experimentspec` notebook executes the fake-first tutorial runner.

Validation commands and results:

```powershell
conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py experiments/tutorial/external_fmu_workflow_dataset_metrics_tutorial.ipynb --errors --large-outputs
# exit 0; no error cells; no large outputs

conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py experiments/tutorial/external_expression_input_trajectory_wrapper_demo.ipynb --errors --large-outputs
# exit 0; no error cells; no large outputs

conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py experiments/tutorial/direct_om_combitimetable_wrapper_demo.ipynb --errors --large-outputs
# exit 0; no error cells; no large outputs

conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py experiments/tutorial/external_experimentspec_single_run_demo.ipynb --errors --large-outputs
# exit 0; no error cells; no large outputs

conda run --no-capture-output -n om_env python tools/agent/check_notebook_portability.py experiments/tutorial/external_fmu_workflow_dataset_metrics_tutorial.ipynb
conda run --no-capture-output -n om_env python tools/agent/check_notebook_portability.py experiments/tutorial/external_expression_input_trajectory_wrapper_demo.ipynb
conda run --no-capture-output -n om_env python tools/agent/check_notebook_portability.py experiments/tutorial/direct_om_combitimetable_wrapper_demo.ipynb
conda run --no-capture-output -n om_env python tools/agent/check_notebook_portability.py experiments/tutorial/external_experimentspec_single_run_demo.ipynb
# all exit 0; no portability findings after the direct OM notebook fix

conda run --no-capture-output -n om_env python tools/agent/run_notebook.py experiments/tutorial/external_fmu_workflow_dataset_metrics_tutorial.ipynb --clear-first --inplace
conda run --no-capture-output -n om_env python tools/agent/run_notebook.py experiments/tutorial/external_expression_input_trajectory_wrapper_demo.ipynb --clear-first --inplace
conda run --no-capture-output -n om_env python tools/agent/run_notebook.py experiments/tutorial/direct_om_combitimetable_wrapper_demo.ipynb --clear-first --inplace
conda run --no-capture-output -n om_env python tools/agent/run_notebook.py experiments/tutorial/external_experimentspec_single_run_demo.ipynb --clear-first --inplace
# all exit 0

conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_external_roundtrip_demo.py tests/test_experiment_spec_external_input_trajectories.py tests/test_om_wrapper_registry.py tests/test_om_input_trajectories.py tests/test_om_external_runner.py tests/test_experiment_spec_external_parser.py tests/test_experiment_spec_external_validator.py tests/test_experiment_spec_external_execution.py tests/test_experimentspec_tooling_external.py tests/test_external_experimentspec_tutorial_example.py
# exit 0; 175 passed

conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
# exit 0; OpenModelica/OMPython/FMPy available

conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope modelica --paths tests/test_direct_om_combitimetable_wrapper_smoke.py tests/test_direct_om_bicmpk_real_smoke.py tests/test_fmu_run_smoke.py
# exit 0; 3 passed, warnings from OMPython/pyparsing only
```

Notebook execution logs:

```text
notes/agent-runs/2026-06-25/nbconvert_experiments_tutorial_external_fmu_workflow_dataset_metrics_tutorial.ipynb_205346.log
notes/agent-runs/2026-06-25/nbconvert_experiments_tutorial_external_expression_input_trajectory_wrapper_demo.ipynb_205346.log
notes/agent-runs/2026-06-25/nbconvert_experiments_tutorial_direct_om_combitimetable_wrapper_demo.ipynb_205237.log
notes/agent-runs/2026-06-25/nbconvert_experiments_tutorial_external_experimentspec_single_run_demo.ipynb_205256.log
```

Test logs:

```text
notes/agent-runs/2026-06-25/pytest_sandbox_tests_test_external_roundtrip_demo.py_tests_test_experiment_spec_external_input_trajectories.py_205544.log
notes/agent-runs/2026-06-25/pytest_modelica_tests_test_direct_om_combitimetable_wrapper_smoke.py_tests_test_direct_om_bicmpk_real_smoke.py_205645.log
```

Validation outcome:

```text
passed
```

Residual risks:

- The real-runtime notebook outputs are machine-dependent; chapter prose should describe them as guarded runtime evidence, not as mandatory behavior on every installation.
- Re-executed notebook outputs contain local absolute paths in displayed runtime evidence; portability checks pass because source cells are portable, but the book should quote paths only abstractly.
- Git's local notebook diff driver is misconfigured on this machine (`git-nbdiffdriver.exe` resolves to a directory), so notebook diffs were reviewed through validation and targeted text inspection instead of the configured external diff driver.

Recommended next phase:

```text
Phase 3: Write Chapter 10
```

### Phase 3: Write Chapter 10

Objective:

Write the main external model integration chapter.

Rationale:

The book needs a coherent user-facing and architecture-facing chapter for the implemented external layer.

Scope:

Mainly documentation in `DocSources/chapters/10_modelica_integration.tex`.

Editable files:

```text
DocSources/chapters/10_modelica_integration.tex
```

Read-only context files:

```text
DocSources/preamble.tex
DocSources/chapters/09_r_integration.tex
DocSources/chapters/11_experimentspec_dsl.tex
core/models_mo/
experiments/tutorial/<selected-golden-examples>
```

Implementation tasks:

- rename chapter title to `External Model Integration with OpenModelica and FMUs`;
- write architecture overview;
- document common external contracts;
- document FMU route;
- document direct OpenModelica route;
- document explicit wrappers;
- document dataset bridge, metrics, exports;
- add code snippets using existing minted environments;
- add appendix with the two main golden examples;
- add table of related external examples;
- add cross-reference to chapter 11 for external `.experimentspec`.

Public/internal contracts:

Document stable public contracts and avoid over-documenting private helper details unless needed to explain behavior.

Validation commands:

No-install single LaTeX check:

```powershell
Set-Location -LiteralPath "C:\DESARROLLOYDATOS\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\DocSources"
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
```

Full book validation when citations/cross-references are ready:

```powershell
Set-Location -LiteralPath "C:\DESARROLLOYDATOS\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\DocSources"
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" -interaction=nonstopmode -halt-on-error -shell-escape main.tex
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\biber.exe" main
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" -interaction=nonstopmode -halt-on-error -shell-escape main.tex
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" -interaction=nonstopmode -halt-on-error -shell-escape main.tex
```

Acceptance criteria:

- chapter is written in clear English;
- examples are precise and executable in principle;
- direct API and declarative routes are not conflated;
- minted code compiles;
- no LaTeX hard errors.

Risks and mitigations:

Too much API detail may become brittle. Mitigate by focusing on stable request/result contracts and short snippets.

Explicit exclusions:

No chapter 11 grammar work in this phase except short cross-reference text.

Dependencies:

Phase 1 and preferably Phase 2.

### Phase 4: Update Chapter 11 for External `.experimentspec`

Objective:

Extend the declarative experiment specification chapter for external Modelica/FMU support.

Rationale:

The current implementation supports external declarations that the chapter does not yet fully document.

Scope:

Documentation update only unless a gap in examples requires a tutorial adjustment.

Editable files:

```text
DocSources/chapters/11_experimentspec_dsl.tex
```

Possible related tutorial files:

```text
experiments/tutorial/external_experimentspec_single_run_example.experimentspec
experiments/tutorial/external_experimentspec_single_run_demo.py
experiments/tutorial/external_experimentspec_single_run_demo.ipynb
```

Read-only context files:

```text
core/scenarios/experiment_specs/parser.py
core/scenarios/experiment_specs/validator.py
core/scenarios/experiment_specs/external_execution.py
core/scenarios/experiment_specs/external_input_trajectories.py
tests/test_experiment_spec_external_parser.py
tests/test_experiment_spec_external_validator.py
tests/test_experiment_spec_external_execution.py
tests/test_experiment_spec_external_input_trajectories.py
tests/test_experimentspec_tooling_external.py
```

Implementation tasks:

- update version policy;
- document `VERSION: 1.1` external declarations;
- document `VERSION: 1.2` external input trajectories;
- add external syntax examples;
- add external worked examples;
- document external tooling route from `.experimentspec` to `.py` and `.ipynb`;
- update limitations;
- update golden examples appendix;
- update grammar/reference appendix.

Public/internal contracts:

Preserve the distinction between internal `VERSION: 1.0` and external `VERSION: 1.1`/`1.2`.

Validation commands:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_parser.py tests/test_experiment_spec_external_validator.py tests/test_experiment_spec_external_execution.py tests/test_experiment_spec_external_input_trajectories.py tests/test_experimentspec_tooling_external.py
```

LaTeX validation:

```powershell
Set-Location -LiteralPath "C:\DESARROLLOYDATOS\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\DocSources"
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
```

Acceptance criteria:

- chapter no longer incorrectly treats implemented external support as deferred;
- grammar/reference appendix includes external blocks;
- examples match current parser/validator behavior;
- tests pass or skips are reported clearly.

Risks and mitigations:

The external contract has version-specific restrictions. Mitigate by grounding every grammar statement in tests or implementation.

Explicit exclusions:

No runtime implementation changes unless explicitly requested.

Dependencies:

Phase 1; Phase 2 if examples need stabilization.

### Phase 3 Execution Results: Write Chapter 10

Status:

```text
completed
```

Date:

```text
2026-06-26
```

Files inspected:

```text
AGENTS.md
.github/copilot-instructions.md
doc/guia_operativa_agentes_pyxcybsim.md
.github/prompts/action-execute-roadmap-phases.prompt.md
.github/prompts/flow-sim-modelica.prompt.md
.github/prompts/latex-operational-local.prompt.md
doc/docsource_extension_external_layer.md
DocSources/preamble.tex
DocSources/macros.tex
DocSources/chapters/09_r_integration.tex
DocSources/chapters/10_modelica_integration.tex
DocSources/chapters/11_experimentspec_dsl.tex
.vscode/tasks.json
core/models_mo/config.py
core/models_mo/export_fmu.py
core/models_mo/external_adapter.py
core/models_mo/external_runner.py
core/models_mo/fmu_runtime.py
core/models_mo/om_runtime.py
core/models_mo/om_external_runner.py
core/models_mo/om_wrapper_registry.py
core/models_mo/om_input_trajectories.py
core/models_mo/external_dataset_bridge.py
core/models_mo/external_timeseries_metrics.py
core/models_mo/external_exports.py
core/models_mo/wrappers/CombiTimeTableSmoke/package.mo
experiments/tutorial/external_fmu_roundtrip_demo.py
experiments/tutorial/external_expression_input_trajectory_wrapper_demo.py
experiments/tutorial/direct_om_combitimetable_wrapper_demo.py
```

Files modified:

```text
DocSources/chapters/10_modelica_integration.tex
doc/docsource_extension_external_layer.md
```

Implementation summary:

- Replaced the placeholder chapter title with `External Model Integration with OpenModelica and FMUs`.
- Added the external layer architecture and module responsibility table.
- Documented the common `ExternalSimulationOutcome` contract and its related model, variable, diagnostic, provenance, and unit behavior.
- Documented FMU generation through `core/models_mo/export_fmu.py`, including model listing, `--type me`, `--type cs`, `--type me_cs`, `--version 2.0`, `--out`, `FMU_OUT_DIR`, `CYBSIM_MODEL`, and the VS Code FMU tasks.
- Separated FMU artifact generation from FMU execution through `FMUSimulationRequest`, `FMPyRuntimeBackend`, `ExternalCaseSpec`, and `run_fmu_external_case`.
- Documented direct OpenModelica execution through `OMSimulationRequest`, `OMDirectRuntimeBackend`, `run_om_external`, `OMExternalCaseSpec`, and `run_om_external_batch`.
- Documented explicit wrapper contracts, including scalar overrides, explicit `CombiTimeTable` table-file wrappers, unsupported bindings, and the reviewed `CombiTimeTableSmoke.TableSignal` example.
- Documented table-first input trajectory materialization and wrapper-bound parameter overrides.
- Documented external dataset bridging, generic external time-series metrics, deterministic exports, and reload behavior.
- Added cross-reference text to Chapter 11 for declarative external `.experimentspec` support without duplicating grammar.
- Added a Chapter 10 appendix with two golden examples and a compact map of related external tutorials.

Contracts preserved:

- No runtime, parser, validator, dataset, metric, notebook, or tutorial implementation files were changed.
- Direct API and declarative `.experimentspec` routes remain distinct.
- External execution, dataset bridge, metrics, and export responsibilities remain in their own layers.
- No solver semantics, time semantics, input-trajectory semantics, unit semantics, or public APIs were changed.

Explicit exclusions:

- Chapter 11 external grammar and `VERSION: 1.1` / `VERSION: 1.2` documentation were not updated in this phase.
- No notebook, script, test, FMU artifact, generated table, PDF, `_minted`, or runtime artifact was intentionally edited as source.
- No package installation was requested or performed.

Validation commands and outcomes:

```powershell
Set-Location -LiteralPath "C:\DESARROLLOYDATOS\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\DocSources"
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
```

First attempt:

```text
Exit status: 124
Outcome: timed out after 120 seconds while processing minted/highlight output.
MiKTeX log: C:\Users\SILEX PRO\AppData\Local\MiKTeX\miktex\log\pdflatex.log
Diagnosis: no missing package request and no hard LaTeX source error was found in main.log; MiKTeX reported an Invalid argument after the agent timeout interrupted the run.
```

Second attempt with a longer timeout:

```text
Exit status: 0
Outcome: no-install LaTeX check passed; main.pdf written successfully.
Log: DocSources/main.log
Notes: single-pass warnings remained for undefined references / rerun required, which is expected after adding a chapter and cross-references. No package installation request occurred.
```

Repository-state note:

```text
DocSources/ is ignored by .gitignore, so DocSources/chapters/10_modelica_integration.tex exists on disk and was validated, but it is not reported by git status unless ignore rules are changed. The roadmap file is tracked and records this phase result.
```

Remaining risks:

- The chapter is source-validated by LaTeX, but visual layout polish was not performed in this phase.
- The long Chapter 10 title appears in running headers and may need a short-header polish pass in Phase 5.
- Some path-heavy table entries produce underfull boxes; this is a layout polish issue, not a hard compile failure.
- Chapter 11 has now been updated in Phase 4; residual cross-chapter wording and running-header/layout polish belong to Phase 5.

Recommended next phase:

```text
Phase 4: Update Chapter 11 for External `.experimentspec`
```

### Phase 4 Execution Results: Update Chapter 11 for External `.experimentspec`

Status:

```text
completed
```

Date:

```text
2026-06-26
```

Files inspected:

```text
AGENTS.md
.github/copilot-instructions.md
.github/prompts/action-execute-roadmap-phases.prompt.md
.github/prompts/flow-sim-modelica.prompt.md
.github/prompts/create-experiment-spec.prompt.md
.github/prompts/latex-operational-local.prompt.md
doc/docsource_extension_external_layer.md
DocSources/main.tex
DocSources/preamble.tex
DocSources/macros.tex
DocSources/chapters/10_modelica_integration.tex
DocSources/chapters/11_experimentspec_dsl.tex
core/scenarios/experiment_specs/ir.py
core/scenarios/experiment_specs/parser.py
core/scenarios/experiment_specs/validator.py
core/scenarios/experiment_specs/model_binding.py
core/scenarios/experiment_specs/external_execution.py
core/scenarios/experiment_specs/external_input_trajectories.py
scripts/experimentspec_generate.py
scripts/experimentspec_py_to_notebook.py
tests/test_experiment_spec_external_parser.py
tests/test_experiment_spec_external_validator.py
tests/test_experiment_spec_external_execution.py
tests/test_experiment_spec_external_input_trajectories.py
tests/test_experimentspec_tooling_external.py
tests/test_external_experimentspec_tutorial_example.py
experiments/tutorial/external_experimentspec_single_run_example.experimentspec
experiments/tutorial/external_experimentspec_single_run_demo.py
experiments/tutorial/external_experimentspec_single_run_demo.ipynb
experiments/tutorial/external_expression_input_trajectory_wrapper_demo.py
```

Files modified:

```text
DocSources/chapters/11_experimentspec_dsl.tex
doc/docsource_extension_external_layer.md
```

Implementation summary:

- Updated Chapter 11 scope, pipeline, and version policy to distinguish internal `VERSION: 1.0`, external `VERSION: 1.1`, and external-input `VERSION: 1.2`.
- Added an external model syntax overview for `EXTERNAL_MODEL`, `EXTERNAL_RUNTIME`, `EXTERNAL_VARIABLES`, `EXTERNAL_DOSE_SOURCES`, `EXTERNAL_EXPORTS`, and `EXTERNAL_INPUT_TRAJECTORIES`.
- Documented parser/validation/lowering boundaries and explicit FMU/OpenModelica runner injection through the external experiment-spec APIs.
- Added worked examples for the fake-first external FMU single-run declaration and the V1.2 expression input trajectory wrapper path.
- Updated limitations to stop treating implemented external support as fully deferred while keeping external R/PKNCA execution, external NONMEM execution, hidden wrapper generation, and `EXTERNAL_INPUTS` as unsupported/deferred.
- Extended the golden examples appendix with the external `.experimentspec` golden path and expression input trajectory wrapper demo.
- Updated the grammar/reference appendix with external versions, external block references, external export notes, validation constraints, and unsupported/deferred forms.
- Added a small LaTeX table layout correction for long external block names.

Contracts preserved:

- No parser, validator, lowering, runtime, dataset, metric, tutorial, notebook, or test code was changed.
- Internal `VERSION: 1.0` and external `VERSION: 1.1`/`VERSION: 1.2` contracts remain distinct.
- Direct external APIs remain documented in Chapter 10; Chapter 11 documents only the declarative `.experimentspec` route.
- No solver semantics, time semantics, input trajectory semantics, units, public APIs, or runtime behavior changed.

Explicit exclusions:

- No GUI implementation or GUI design was added.
- No runtime implementation changes were made.
- No notebook, generated runner, FMU artifact, generated table, PDF, `_minted`, or external runtime artifact was intentionally edited as source.
- No MiKTeX package installation was requested or performed.

Validation commands and outcomes:

Import-origin check:

```powershell
conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"
```

```text
Exit status: 0
Outcome: `core` resolved to the current repository checkout.
```

Focused external experiment-spec tests:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_parser.py tests/test_experiment_spec_external_validator.py tests/test_experiment_spec_external_execution.py tests/test_experiment_spec_external_input_trajectories.py tests/test_experimentspec_tooling_external.py tests/test_external_experimentspec_tutorial_example.py
```

```text
Exit status: 0
Outcome: passed.
Log: notes/agent-runs/2026-06-26/pytest_sandbox_tests_test_experiment_spec_external_parser.py_tests_test_experiment_spec_external_validator.py__100712.log
```

No-install LaTeX validation:

```powershell
Set-Location -LiteralPath "C:\DESARROLLOYDATOS\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\DocSources"
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
```

```text
Exit status: 0
Outcome: passed; main.pdf written successfully.
Log: DocSources/main.log
Notes: a second no-install pass was run after a small table layout correction; no package installation request occurred.
```

Repository-state note:

```text
DocSources/ is ignored by .gitignore, so DocSources/chapters/11_experimentspec_dsl.tex exists on disk and was validated, but it is not reported by git status unless ignore rules are changed. The roadmap file is tracked and records this phase result.
```

Remaining risks:

- Visual layout polish was not performed beyond fixing the new long-block-name table overflow.
- Existing underfull boxes remain in the book; they are layout polish, not hard compile failures.
- Cross-chapter terminology and future GUI framing still need a coherence pass in Phase 5.

Recommended next phase:

```text
Phase 5: Cross-Chapter Polish and Future GUI Hook
```

### Phase 5: Cross-Chapter Polish and Future GUI Hook

Objective:

Make the book read coherently after adding external model and external `.experimentspec` support.

Rationale:

Chapters 0, 2, 10, and 11 should not contradict each other, and the future GUI should be framed without premature design commitments.

Editable files:

```text
DocSources/chapters/00_introduction.tex
DocSources/chapters/02_software_architecture.tex
DocSources/chapters/10_modelica_integration.tex
DocSources/chapters/11_experimentspec_dsl.tex
```

Read-only context files:

```text
DocSources/main.tex
DocSources/preamble.tex
DocSources/macros.tex
```

Implementation tasks:

- update reading paths if needed;
- update architecture overview if it still describes `models_mo` too narrowly;
- add cross-references between chapters 10 and 11;
- add a restrained note that future GUI work can build on explicit requests, runners, outcomes, and declarative specs;
- check terminology consistency.

Validation commands:

Full LaTeX validation:

```powershell
Set-Location -LiteralPath "C:\DESARROLLOYDATOS\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\DocSources"
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" -interaction=nonstopmode -halt-on-error -shell-escape main.tex
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\biber.exe" main
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" -interaction=nonstopmode -halt-on-error -shell-escape main.tex
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" -interaction=nonstopmode -halt-on-error -shell-escape main.tex
```

Acceptance criteria:

- no contradictory statements across chapters;
- references compile;
- future GUI note is present but not over-specified.

Risks and mitigations:

Cross-reference edits can broaden scope. Mitigate by keeping updates minimal.

Explicit exclusions:

No GUI implementation or GUI roadmap.

Dependencies:

Phases 3 and 4.

### Phase 6: Optional Helper Tooling

Objective:

Add a canonical helper to validate the selected external tutorials, if repeated validation becomes cumbersome.

Rationale:

If the book depends on multiple golden examples, a single wrapper command may make future documentation maintenance safer.

Editable files:

```text
tools/agent/run_external_tutorials.py
tests/test_external_tutorial_validation_tool.py
```

Read-only context files:

```text
tools/agent/run_notebook.py
tools/agent/inspect_notebook.py
tools/agent/preflight_runtime.py
experiments/tutorial/
```

Implementation tasks:

- create a fake-first validation mode;
- optionally support a real-runtime mode gated by `preflight_runtime.py modelica fmu`;
- report commands, exit codes, and log paths consistently.

Validation commands:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_external_tutorial_validation_tool.py
conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode fake-first
```

Acceptance criteria:

- helper does not hide external-runtime failures;
- helper is optional and does not become required for ordinary book compilation;
- helper uses canonical wrappers or follows their logging discipline.

Risks and mitigations:

Adding tooling may distract from the documentation goal. Mitigate by doing this only if Phases 2-4 show repeated validation pain.

Explicit exclusions:

No broad validation framework rewrite.

Dependencies:

Phase 2.

## Requested / Next Phase

Requested next execution phase:

```text
Phase 5: Cross-Chapter Polish and Future GUI Hook
```

This is the recommended next phase because Chapters 10 and 11 now document the direct external APIs and the declarative external `.experimentspec` route, but the book still needs a coherence pass across the introduction, architecture chapter, external integration chapter, and experiment-spec chapter.

Phase 5 should edit only the documented cross-chapter polish files unless a minimal adjacent reference adjustment is explicitly needed. Runtime implementation changes, tutorial changes, parser changes, validator changes, and GUI implementation are out of scope.

## Ready-to-Use Prompt for Phase 1

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/action-execute-roadmap-phases.prompt.md
- .github/prompts/flow-sim-modelica.prompt.md
- .github/prompts/flow-study.prompt.md
- .github/prompts/create-experiment-spec.prompt.md
- .github/prompts/latex-operational-local.prompt.md

ROADMAP_EXECUTION_MODE = stop_after_each_phase

Task:
Execute Phase 1 only from doc/docsource_extension_external_layer.md:
Documentation and Example Audit.

Do not modify files unless explicitly asked after the audit.

Read-only context files:
- doc/docsource_extension_external_layer.md
- DocSources/main.tex
- DocSources/preamble.tex
- DocSources/macros.tex
- DocSources/chapters/10_modelica_integration.tex
- DocSources/chapters/11_experimentspec_dsl.tex
- experiments/tutorial/direct_om_*
- experiments/tutorial/external_*
- core/models_mo/*.py
- core/scenarios/experiment_specs/external_execution.py
- core/scenarios/experiment_specs/external_input_trajectories.py
- tests/test_external_*.py
- tests/test_om_*.py
- tests/test_experiment_spec_external_*.py

Output:
Produce a concise audit with:
- proposed final title and section outline for chapter 10;
- exact chapter 11 sections and appendices that need updates;
- selected golden examples and backup examples;
- validation commands for each example;
- risks, blockers, and open decisions;
- recommended updates to doc/docsource_extension_external_layer.md, but do not edit the file unless explicitly authorized in the same turn.

Constraints:
- Do not edit LaTeX, notebooks, scripts, tests, generated files, logs, PDFs, or _minted files.
- Preserve external model layer boundaries and .experimentspec boundaries.
- Treat OpenModelica/FMU runtime availability as optional until explicitly validated.
- Use repository wrappers under tools/agent/ for validation planning.
```

## Ready-to-Use Prompt for Phase 2

```text
Read and follow:
- AGENTS.md
- .github/copilot-instructions.md
- .github/prompts/action-execute-roadmap-phases.prompt.md
- .github/prompts/latex-operational-local.prompt.md
- doc/docsource_extension_external_layer.md

ROADMAP_EXECUTION_MODE = stop_after_each_phase

Task:
Execute Phase 2 only from doc/docsource_extension_external_layer.md:
Stabilize Golden Examples.

Use the Phase 1 audit decisions:
- FMU golden: experiments/tutorial/external_fmu_workflow_dataset_metrics_tutorial.ipynb with experiments/tutorial/external_fmu_roundtrip_demo.py.
- Direct OM wrapper golden: experiments/tutorial/external_expression_input_trajectory_wrapper_demo.py and .ipynb, plus core/models_mo/wrappers/CombiTimeTableSmoke/package.mo as wrapper source.
- Direct OM supporting runtime smoke: experiments/tutorial/direct_om_combitimetable_wrapper_demo.py and .ipynb.
- External .experimentspec golden: experiments/tutorial/external_experimentspec_single_run_example.experimentspec and experiments/tutorial/external_experimentspec_single_run_demo.py.

Implementation guidance:
- Keep edits minimal and compatible.
- Preserve public APIs and layer boundaries.
- Keep fake-first examples executable without OpenModelica/FMPy.
- Keep optional real-runtime paths guarded and clearly reported.
- Preserve notebook structure and outputs unless validation requires controlled refresh.
- Prefer repository wrappers under tools/agent for validation.
- Create or regenerate experiments/tutorial/external_experimentspec_single_run_demo.ipynb only if it improves documentation readiness and can be validated cleanly.

Validation:
- Inspect and run selected notebooks with tools/agent/inspect_notebook.py and tools/agent/run_notebook.py.
- Run focused tests with tools/agent/run_tests.py using the Phase 2 validation list.
- Report all commands, exit codes, modified files, skips, and remaining risks.

Stop after Phase 2 and update doc/docsource_extension_external_layer.md with:
- files inspected;
- files modified;
- validation commands and exit status;
- validation outcome;
- remaining risks;
- recommended next phase;
- ready-to-use prompt for Phase 3.
```

## Ready-to-Use Prompt for Phase 3

```text
Read and follow:
- AGENTS.md
- .github/copilot-instructions.md
- .github/prompts/action-execute-roadmap-phases.prompt.md
- .github/prompts/flow-sim-modelica.prompt.md
- .github/prompts/latex-operational-local.prompt.md
- doc/docsource_extension_external_layer.md

ROADMAP_EXECUTION_MODE = stop_after_each_phase

Task:
Execute Phase 3 only from doc/docsource_extension_external_layer.md:
Write Chapter 10.

Primary editable file:
- DocSources/chapters/10_modelica_integration.tex

Read-only context:
- DocSources/main.tex
- DocSources/preamble.tex
- DocSources/macros.tex
- DocSources/chapters/09_r_integration.tex
- DocSources/chapters/11_experimentspec_dsl.tex
- core/models_mo/config.py
- core/models_mo/export_fmu.py
- core/models_mo/external_adapter.py
- core/models_mo/external_runner.py
- core/models_mo/fmu_runtime.py
- core/models_mo/om_session.py
- core/models_mo/om_runtime.py
- core/models_mo/om_external_runner.py
- core/models_mo/om_wrapper_registry.py
- core/models_mo/om_input_trajectories.py
- core/models_mo/external_dataset_bridge.py
- core/models_mo/external_timeseries_metrics.py
- core/models_mo/external_exports.py
- experiments/tutorial/external_fmu_workflow_dataset_metrics_tutorial.ipynb
- experiments/tutorial/external_fmu_roundtrip_demo.py
- experiments/tutorial/external_expression_input_trajectory_wrapper_demo.py
- experiments/tutorial/external_expression_input_trajectory_wrapper_demo.ipynb
- experiments/tutorial/direct_om_combitimetable_wrapper_demo.py
- experiments/tutorial/direct_om_combitimetable_wrapper_demo.ipynb
- experiments/tutorial/external_experimentspec_single_run_demo.ipynb
- .vscode/tasks.json

Content requirements:
- Rename the chapter to `External Model Integration with OpenModelica and FMUs`.
- Write in clear, direct English, matching the rest of the book.
- Explain the external layer architecture and the common `ExternalSimulationOutcome` contract.
- Include an FMU route section that covers both generation and execution:
  - generating FMUs from CybSim/OpenModelica classes with `core/models_mo/export_fmu.py`;
  - listing candidate models;
  - `--type me`, `--type cs`, and `--type me_cs`;
  - `--version 2.0`, `--out`, `FMU_OUT_DIR`, `CYBSIM_MODEL`;
  - VS Code tasks for FMU list/export;
  - the difference between FMU artifact generation and later FMU execution through `FMUSimulationRequest`/`FMPyRuntimeBackend`.
- Explain the direct OpenModelica route and explicit wrapper route.
- Explain table-first input trajectory materialization and `CombiTimeTable` wrappers.
- Explain dataset bridge, metrics, and exports.
- Refer to chapter 11 for declarative `.experimentspec`; do not duplicate the grammar.
- Add an appendix with the two chapter 10 golden examples:
  - FMU workflow, dataset bridge, metrics, and export;
  - direct OM wrapper/input trajectory.
- Add a compact table of related examples.
- Use existing minted environments only: `pkmPython`, `pkmPythonLines`, `pkmModelica`, `pkmModelicaLines`, and `pkmTextListing`.

Validation:
- Run a no-install LaTeX check from `DocSources/` using direct MiKTeX CLI with `--disable-installer` and `-shell-escape`.
- If the no-install check fails due a missing package request, stop and ask the user before package installation.
- Report commands, exit codes, logs, modified files, and remaining risks.

Stop after Phase 3 and update doc/docsource_extension_external_layer.md with:
- files inspected;
- files modified;
- validation commands and exit status;
- validation outcome;
- remaining risks;
- recommended next phase;
- ready-to-use prompt for Phase 4.
```

## Ready-to-Use Prompt for Phase 4

```text
Read and follow:
- AGENTS.md
- .github/copilot-instructions.md
- .github/prompts/action-execute-roadmap-phases.prompt.md
- .github/prompts/flow-sim-modelica.prompt.md
- .github/prompts/create-experiment-spec.prompt.md
- .github/prompts/latex-operational-local.prompt.md
- doc/docsource_extension_external_layer.md

ROADMAP_EXECUTION_MODE = stop_after_each_phase

Task:
Execute Phase 4 only from doc/docsource_extension_external_layer.md:
Update Chapter 11 for External `.experimentspec`.

Primary editable file:
- DocSources/chapters/11_experimentspec_dsl.tex

Read-only context:
- DocSources/main.tex
- DocSources/preamble.tex
- DocSources/macros.tex
- DocSources/chapters/10_modelica_integration.tex
- core/scenarios/experiment_specs/parser.py
- core/scenarios/experiment_specs/validator.py
- core/scenarios/experiment_specs/external_execution.py
- core/scenarios/experiment_specs/external_input_trajectories.py
- scripts/experimentspec_generate.py
- scripts/experimentspec_py_to_notebook.py
- tests/test_experiment_spec_external_parser.py
- tests/test_experiment_spec_external_validator.py
- tests/test_experiment_spec_external_execution.py
- tests/test_experiment_spec_external_input_trajectories.py
- tests/test_experimentspec_tooling_external.py
- tests/test_external_experimentspec_tutorial_example.py
- experiments/tutorial/external_experimentspec_single_run_example.experimentspec
- experiments/tutorial/external_experimentspec_single_run_demo.py
- experiments/tutorial/external_experimentspec_single_run_demo.ipynb
- experiments/tutorial/external_expression_input_trajectory_wrapper_demo.py

Content requirements:
- Update the Chapter 11 version policy:
  - `VERSION: 1.0`: internal PyxCybSim model/study contract.
  - `VERSION: 1.1`: external FMU/OpenModelica declarations and explicit external runtime descriptors.
  - `VERSION: 1.2`: external input trajectories and wrapper-bound table materialization.
- Remove or revise statements that implemented external support is fully deferred.
- Add clear, direct English documentation for:
  - `EXTERNAL_MODEL`;
  - `EXTERNAL_RUNTIME`;
  - `EXTERNAL_VARIABLES` / external outputs as implemented;
  - external exports or artifacts currently supported by the code;
  - `EXTERNAL_INPUT_TRAJECTORIES`;
  - parser / validation / lowering / explicit runner injection;
  - fake-first tutorial execution and optional real-runtime execution.
- Add worked external examples grounded in the current tutorial files:
  - external FMU or fake-first single-run declaration from `external_experimentspec_single_run_example.experimentspec`;
  - direct OpenModelica declaration where supported;
  - expression input trajectory wrapper declaration from the external expression input tutorial.
- Update the golden examples appendix with the external `.experimentspec` golden path.
- Update the grammar/reference appendix with external blocks, validation constraints, and unsupported/deferred forms.
- Cross-reference Chapter 10 for direct external runtime, FMU, direct OpenModelica, wrapper, dataset bridge, metric, and export concepts.
- Preserve the distinction between direct external APIs and declarative `.experimentspec` execution.
- Use existing minted environments only: `pkmPython`, `pkmPythonLines`, `pkmModelica`, `pkmModelicaLines`, and `pkmTextListing`.

Validation:
- Run focused external experiment-spec tests:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_parser.py tests/test_experiment_spec_external_validator.py tests/test_experiment_spec_external_execution.py tests/test_experiment_spec_external_input_trajectories.py tests/test_experimentspec_tooling_external.py tests/test_external_experimentspec_tutorial_example.py
```

- Run a no-install LaTeX check from `DocSources/` using direct MiKTeX CLI with `--disable-installer` and `-shell-escape`:

```powershell
Set-Location -LiteralPath "C:\DESARROLLOYDATOS\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\DocSources"
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
```

- If the no-install check fails due a missing package request, stop and ask the user before package installation.
- Report commands, exit codes, logs, modified files, skips, and remaining risks.

Stop after Phase 4 and update doc/docsource_extension_external_layer.md with:
- files inspected;
- files modified;
- validation commands and exit status;
- validation outcome;
- remaining risks;
- recommended next phase;
- ready-to-use prompt for Phase 5.
```

## Ready-to-Use Prompt for Phase 5

```text
Read and follow:
- AGENTS.md
- .github/copilot-instructions.md
- .github/prompts/action-execute-roadmap-phases.prompt.md
- .github/prompts/flow-sim-modelica.prompt.md
- .github/prompts/create-experiment-spec.prompt.md
- .github/prompts/latex-operational-local.prompt.md
- doc/docsource_extension_external_layer.md

ROADMAP_EXECUTION_MODE = stop_after_each_phase

Task:
Execute Phase 5 only from doc/docsource_extension_external_layer.md:
Cross-Chapter Polish and Future GUI Hook.

Primary editable files:
- DocSources/chapters/00_introduction.tex
- DocSources/chapters/02_software_architecture.tex
- DocSources/chapters/10_modelica_integration.tex
- DocSources/chapters/11_experimentspec_dsl.tex

Read-only context:
- DocSources/main.tex
- DocSources/preamble.tex
- DocSources/macros.tex
- DocSources/references.bib
- DocSources/chapters/09_r_integration.tex
- doc/docsource_extension_external_layer.md
- core/models_mo/external_adapter.py
- core/models_mo/fmu_runtime.py
- core/models_mo/om_runtime.py
- core/models_mo/om_external_runner.py
- core/scenarios/experiment_specs/external_execution.py
- core/scenarios/experiment_specs/external_input_trajectories.py

Content requirements:
- Make the book read coherently after Phases 3 and 4.
- Update introduction and architecture overview only where they still describe `models_mo`, external model integration, or `.experimentspec` too narrowly.
- Ensure Chapter 10 and Chapter 11 cross-reference each other cleanly:
  - Chapter 10 owns direct external APIs, FMU generation/execution, direct OpenModelica execution, wrappers, dataset bridge, metrics, and exports.
  - Chapter 11 owns declarative external `.experimentspec` syntax, validation, lowering, runner injection, grammar/reference, and golden external spec examples.
- Add or refine a restrained note that the future GUI can build on explicit requests, runners, outcomes, wrappers, and declarative specs, without designing or implementing the GUI.
- Check terminology consistency for:
  - external model layer;
  - direct API route;
  - declarative `.experimentspec` route;
  - FMU route;
  - direct OpenModelica route;
  - explicit wrappers;
  - external outcomes, datasets, metrics, and exports;
  - `VERSION: 1.0`, `VERSION: 1.1`, and `VERSION: 1.2`.
- If needed, add short optional headers for long chapter titles or running-header polish using the existing LaTeX style.
- Preserve clear, direct English and the existing book tone.

Explicit exclusions:
- Do not implement or design the GUI.
- Do not modify Python runtime, parser, validator, tests, notebooks, tutorial scripts, generated artifacts, PDFs, `_minted`, or external runtime outputs.
- Do not add new tutorial examples.
- Do not change scientific semantics, solver semantics, time semantics, input-trajectory semantics, unit semantics, dataset column semantics, metric definitions, public APIs, or runtime behavior.
- Do not install LaTeX packages.

Validation:
- Run a no-install LaTeX check from `DocSources/` using direct MiKTeX CLI with `--disable-installer` and `-shell-escape`:

```powershell
Set-Location -LiteralPath "C:\DESARROLLOYDATOS\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\DocSources"
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
```

- If cross-reference polish requires bibliography/reference stabilization and the first no-install pass succeeds, optionally run the local full sequence without package installation:

```powershell
Set-Location -LiteralPath "C:\DESARROLLOYDATOS\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\DocSources"
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\biber.exe" main
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
```

- If MiKTeX requests package installation, stop and ask the user before package installation.
- Report commands, exit codes, logs, modified files, skips, and remaining risks.

Stop after Phase 5 and update doc/docsource_extension_external_layer.md with:
- files inspected;
- files modified;
- validation commands and exit status;
- validation outcome;
- remaining risks;
- recommended next phase;
- ready-to-use prompt for Phase 6 or a clear statement that the documentation roadmap can be closed if helper tooling is not needed.
```

## Roadmap Execution Handoff

Recommended executor prompt file:

```text
.github/prompts/action-execute-roadmap-phases.prompt.md
```

Default execution mode:

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
```

Next implementation phase prompt:

Use the prompt in `Ready-to-Use Prompt for Phase 5`.

This planning prompt and this roadmap document must not implement runtime behavior by themselves.

Automatic continuation requires:

```text
.github/prompts/action-execute-roadmap-phases.prompt.md
ROADMAP_EXECUTION_MODE = auto_continue_until_blocked
```

If automatic continuation is requested later, define a small maximum number of phases per run and stop on any validation failure, unclear phase boundary, unexpected Git state, runtime dependency failure, or scientific/architectural ambiguity.

## Validation Policy for This Roadmap

Because this document is a planning artifact, static inspection is sufficient when only this file changes.

When implementation begins, use the validation commands listed under each phase.

For LaTeX validation, use the direct MiKTeX CLI route from `DocSources/` and include `-shell-escape` because the book uses `minted`.

For no-install LaTeX checks, add:

```powershell
--disable-installer
```

If MiKTeX requests package installation, stop and ask the user. Do not install packages without explicit approval.

For external runtime validation, preflight first:

```powershell
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
```

If OpenModelica, OMPython, FMPy, or FMU tooling is unavailable, report the skip or blocker clearly. Do not weaken tests or change runtime contracts to hide the environment condition.

## Current Roadmap Status

Status:

```text
in progress
```

Completed phases:

```text
Phase 1: Documentation and Example Audit
Phase 2: Stabilize Golden Examples
Phase 3: Write Chapter 10
Phase 4: Update Chapter 11 for External `.experimentspec`
```

Next phase:

```text
Phase 5: Cross-Chapter Polish and Future GUI Hook
```

Files modified to create this roadmap:

```text
doc/docsource_extension_external_layer.md
```

Validation performed for this roadmap:

```text
Phase 1 static inspection; Phase 2 notebook and focused runtime validation passed; Phase 3 no-install LaTeX validation passed; Phase 4 focused external experiment-spec tests and no-install LaTeX validation passed
```
