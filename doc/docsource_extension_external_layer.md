# Roadmap: Extending the PyxCybSim LaTeX Book for the External Model Layer

## Purpose

This document records the planned roadmap for extending the PyxCybSim LaTeX book.
The authoritative source is `mpradovelasco/simulation_books/pyxcybsim/`;
`book/` paths in this roadmap denote the local link to that physical book tree.
PyxCybSim owns orchestration and readiness; the book repository owns manuscript,
figures, acquisition evidence and `build.ps1`. Verify both live repositories
before execution; a copied or junctioned tree is not an independent authority.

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

The LaTeX book lives in `book/`. The main entry point is:

```text
book/main.tex
```

The book currently includes chapters `00` through `11`:

```text
book/chapters/00_introduction.tex
book/chapters/01_mathematical_foundations.tex
book/chapters/02_software_architecture.tex
book/chapters/03_building_and_simulation_of_models.tex
book/chapters/04_simulation_engines.tex
book/chapters/05_parametric_and_mc_studies.tex
book/chapters/06_dosing_events_and_datasets.tex
book/chapters/07_study_api_standard_studies.tex
book/chapters/08_pk_metrics.tex
book/chapters/09_r_integration.tex
book/chapters/10_modelica_integration.tex
book/chapters/11_experimentspec_dsl.tex
```

The current `book/chapters/10_modelica_integration.tex` is essentially empty and only contains:

```tex
\chapter{Connection with OpenModelica}
```

The current `book/chapters/11_experimentspec_dsl.tex` is already substantial. It documents the declarative experiment specification layer, has a golden examples appendix, and has a grammar/reference appendix. However, it mainly documents the internal `VERSION: 1.0` contract and still describes some external integrations as deferred. The current codebase already supports external `.experimentspec` declarations through `VERSION: 1.1` and `VERSION: 1.2`, so chapter 11 must be updated.

The LaTeX preamble already defines appropriate minted environments:

```text
pkmPython
pkmPythonLines
pkmModelica
pkmModelicaLines
pkmTextListing
```

No preamble change is expected unless implementation later proves that an existing style is insufficient.

The canonical LaTeX interface is now the physical book's `build.ps1`: development
uses `-Clean`; final editorial acceptance uses `-Clean -Release`. It owns the
no-install pdfLaTeX/Biber sequence and shell escape for `minted`. Older direct
MiKTeX commands retained in completed-phase records are historical evidence,
not an independent Phase 7 acceptance route. See the P7R closure below.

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
book/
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
book/chapters/10_modelica_integration.tex
book/chapters/11_experimentspec_dsl.tex
```

Optional cross-reference updates:

```text
book/chapters/00_introduction.tex
book/chapters/02_software_architecture.tex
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
book/main.tex
book/preamble.tex
book/macros.tex
book/references.bib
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
   - The default FMI version (`--version 2.0`), output root (`models/models_mo/fmu`, overridable through `FMU_OUT_DIR`), and model selection through `--model` or `CYBSIM_MODEL`.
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
book/main.tex
book/preamble.tex
book/macros.tex
book/chapters/10_modelica_integration.tex
book/chapters/11_experimentspec_dsl.tex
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
book/main.tex
book/preamble.tex
book/macros.tex
book/chapters/10_modelica_integration.tex
book/chapters/11_experimentspec_dsl.tex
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
rg -n "\\input|\\chapter|addbibresource|minted|newenvironment|chapterappendix|chaptersubappendix" book/main.tex book/preamble.tex book/macros.tex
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

Mainly documentation in `book/chapters/10_modelica_integration.tex`.

Editable files:

```text
book/chapters/10_modelica_integration.tex
```

Read-only context files:

```text
book/preamble.tex
book/chapters/09_r_integration.tex
book/chapters/11_experimentspec_dsl.tex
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
Set-Location -LiteralPath "C:\DESARROLLOYDATOS\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\book"
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
```

Full book validation when citations/cross-references are ready:

```powershell
Set-Location -LiteralPath "C:\DESARROLLOYDATOS\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\book"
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
book/preamble.tex
book/macros.tex
book/chapters/09_r_integration.tex
book/chapters/10_modelica_integration.tex
book/chapters/11_experimentspec_dsl.tex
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
book/chapters/10_modelica_integration.tex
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
Set-Location -LiteralPath "C:\DESARROLLOYDATOS\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\book"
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
Log: book/main.log
Notes: single-pass warnings remained for undefined references / rerun required, which is expected after adding a chapter and cross-references. No package installation request occurred.
```

Repository-state note:

```text
book/ is ignored by .gitignore, so book/chapters/10_modelica_integration.tex exists on disk and was validated, but it is not reported by git status unless ignore rules are changed. The roadmap file is tracked and records this phase result.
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

### Phase 4: Update Chapter 11 for External `.experimentspec`

Objective:

Extend the declarative experiment specification chapter for external Modelica/FMU support.

Rationale:

The current implementation supports external declarations that the chapter did not yet fully document before Phase 4.

Scope:

Documentation update only unless a gap in examples requires a tutorial adjustment.

Editable files:

```text
book/chapters/11_experimentspec_dsl.tex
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
Set-Location -LiteralPath "C:\DESARROLLOYDATOS\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\book"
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
book/main.tex
book/preamble.tex
book/macros.tex
book/chapters/10_modelica_integration.tex
book/chapters/11_experimentspec_dsl.tex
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
book/chapters/11_experimentspec_dsl.tex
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
Set-Location -LiteralPath "C:\DESARROLLOYDATOS\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\book"
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
```

```text
Exit status: 0
Outcome: passed; main.pdf written successfully.
Log: book/main.log
Notes: a second no-install pass was run after a small table layout correction; no package installation request occurred.
```

Repository-state note:

```text
book/ is ignored by .gitignore, so book/chapters/11_experimentspec_dsl.tex exists on disk and was validated, but it is not reported by git status unless ignore rules are changed. The roadmap file is tracked and records this phase result.
```

Remaining risks:

- Visual layout polish was not performed beyond fixing the new long-block-name table overflow.
- Existing underfull boxes remain in the book; they are layout polish, not hard compile failures.
- Cross-chapter terminology and future GUI framing still need a coherence pass in Phase 5.

Recommended next phase:

```text
Phase 4b: Chapter 10 Editorial Deepening and Wrapper Guidance
```

### Phase 4b: Chapter 10 Editorial Deepening and Wrapper Guidance

Objective:

Improve Chapter 10 before the cross-chapter polish pass, focusing on clarity,
editorial quality, practical understanding, and explicit wrapper authoring.

Rationale:

Chapter 10 already documents the implemented external model layer, but it needs
one more targeted pass before global polish.  The chapter should make clear that
PyxCybSim can execute general OpenModelica models, while its primary design goal
is to support in-silico experiments over CybSim models written in
OpenModelica and to compare those external models with PyxCybSim's own Python
models.  The chapter also needs clearer FMU/direct-OM tradeoffs, a more
readable architecture table, a richer external outcome contract, a better
dataset-bridge explanation, and a practical explicit-wrapper authoring section.

Editable files:

```text
book/chapters/10_modelica_integration.tex
```

Optional editable files, only if strictly needed for clarity and validation:

```text
experiments/tutorial/external_fmu_workflow_dataset_metrics_tutorial.ipynb
experiments/tutorial/external_expression_input_trajectory_wrapper_demo.ipynb
experiments/tutorial/direct_om_combitimetable_wrapper_demo.ipynb
```

Notebook edits are optional and should be limited to markdown/commentary cells.
Prefer planning notebook improvements for a later dedicated notebook-polish
phase unless the Phase 4b implementation discovers a small, clearly beneficial,
low-risk markdown clarification.

Read-only context files:

```text
book/main.tex
book/preamble.tex
book/macros.tex
book/chapters/11_experimentspec_dsl.tex
doc/design/pyxcybsim_active_design_notes.md
core/models_mo/external_adapter.py
core/models_mo/fmu_runtime.py
core/models_mo/fmu_tools.py
core/models_mo/export_fmu.py
core/models_mo/om_runtime.py
core/models_mo/om_external_runner.py
core/models_mo/om_wrapper_registry.py
core/models_mo/om_input_trajectories.py
core/models_mo/external_dataset_bridge.py
core/models_mo/external_datasets.py
core/models_mo/external_timeseries_metrics.py
core/models_mo/external_exports.py
experiments/tutorial/external_fmu_workflow_dataset_metrics_tutorial.ipynb
experiments/tutorial/external_fmu_roundtrip_demo.py
experiments/tutorial/external_expression_input_trajectory_wrapper_demo.py
experiments/tutorial/external_expression_input_trajectory_wrapper_demo.ipynb
experiments/tutorial/direct_om_combitimetable_wrapper_demo.py
experiments/tutorial/direct_om_combitimetable_wrapper_demo.ipynb
```

Implementation tasks:

1. In motivation and scope, clarify that PyxCybSim can execute general
   OpenModelica models, but is designed mainly to facilitate in-silico
   experiments over CybSim models written in OpenModelica and to compare them
   with PyxCybSim's internal Python models.
2. Explain direct OpenModelica versus FMU execution:
   - direct OM advantages and drawbacks;
   - FMU advantages and drawbacks;
   - FMUs can come from OpenModelica or from other FMI-compatible tools,
     platforms, and languages.
3. Fix the Layer architecture table so long module-family names do not overlap,
   for example by using multiline module-family cells.
4. Expand the common external outcome contract:
   - explain main fields and accepted value shapes;
   - mark required and optional fields;
   - explain less obvious fields such as `provenance` and `backend_name`.
5. In the FMU route section, add a clear note that future GUI/workbench access
   should expose the same tooling from a native Windows workbench.
   Also record that detailed workbench architecture and functionality will be
   presented in a later workbench chapter, and that a new early user guide
   chapter will introduce the system with screenshots and examples once the GUI
   exists.
6. In the FMU route, explain FMI Model Exchange versus Co-Simulation at the
   level needed by this book:
   - ME provides model equations/states for a host solver;
   - CS packages a solver or simulation stepper inside the FMU;
   - what PyxCybSim can reasonably do with each route;
   - do not turn the chapter into an FMI infrastructure textbook.
7. Expand the wrapper explanation at the start of the explicit-wrapper section:
   - wrappers are not required for every direct OM run;
   - scalar parameter overrides can use the original class directly;
   - dynamic input trajectories, table-backed inputs, connector routing, or
     result aliasing often require an explicit wrapper;
   - the wrapper registry records known capabilities and prevents hidden source
     rewriting or unsafe automatic binding.
8. Clarify the dataset bridge section:
   - explain what a dataset bridge is in general;
   - distinguish raw external outcome tables, bridged long/wide tables,
     PyxCybSim-style datasets, metrics, and export artifacts;
   - make the path comprehensible to users rather than only module-oriented.
9. Add a practical section on programming and configuring explicit wrappers,
   grounded in `doc/design/pyxcybsim_active_design_notes.md`:
   - why wrappers exist;
   - what a wrapper must expose;
   - how table-file parameters, table names, columns, units, result mappings,
     and provenance should be documented;
   - why wrappers are explicit and reviewed rather than automatic.
10. Extend the Chapter 10 appendix:
   - explain the golden examples in fuller prose, especially the `.py` scripts;
   - organize external tutorials so the reader sees how they cover the chapter;
   - define terms such as `fake-first`, optional real-runtime smoke, dataset
     bridge, wrapper-bound request, and table-first materialization;
   - correct visible path rendering so file names show `_` rather than `\_`
     where the reader needs to identify real files.
11. Record in the Phase 5 handoff that the same editorial goals should be
    applied across the introduction, architecture, Chapter 11 appendix, and the
    new guide/workbench skeletons: comprehensiveness, clarity, direct style,
    precision, and editorial quality.

Public/internal contracts:

This phase is documentation-oriented.  It must not change external model
runtime behavior, wrapper registry behavior, solver semantics, time semantics,
input trajectory semantics, dataset column semantics, metrics, parser behavior,
or public APIs.

Validation commands:

No-install LaTeX validation:

```powershell
Set-Location -LiteralPath "C:\DESARROLLOYDATOS\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\book"
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
```

Optional notebook validation, only if notebook markdown is edited:

```powershell
conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py experiments/tutorial/external_fmu_workflow_dataset_metrics_tutorial.ipynb --errors --large-outputs
conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py experiments/tutorial/external_expression_input_trajectory_wrapper_demo.ipynb --errors --large-outputs
conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py experiments/tutorial/direct_om_combitimetable_wrapper_demo.ipynb --errors --large-outputs
```

Acceptance criteria:

- Chapter 10 clearly explains PyxCybSim's CybSim/OpenModelica purpose and its
  broader OpenModelica/FMU capability.
- FMU versus direct OM tradeoffs are understandable and precise.
- Layer architecture table compiles without horizontal overlap.
- External outcome contract fields are clear, including required/optional
  status and `provenance`/`backend_name`.
- Wrapper concepts and wrapper authoring guidance are understandable without
  reading the whole implementation.
- Dataset bridge section explains the user-facing concept, not only the module
  names.
- Appendix examples are less cryptic, better organized, and use readable file
  path text.
- LaTeX validation passes without package installation.

Risks and mitigations:

- The chapter may become too long.  Mitigate by keeping the main text concise
  and moving detailed walkthrough prose into the appendix.
- Wrapper authoring can drift into implementation design.  Mitigate by using
  `doc/design/pyxcybsim_active_design_notes.md` as source
  material and documenting current contracts only.
- Notebook markdown changes can create noisy diffs.  Mitigate by avoiding
  notebook edits unless a small clarification is clearly worth it.

Explicit exclusions:

- No runtime implementation changes.
- No GUI implementation.
- No new external tutorial implementation.
- No automatic generated-wrapper binding design.
- No LaTeX package installation.

Dependencies:

Phases 3 and 4.

### Phase 4b Execution Results

Status:

```text
completed
```

Files inspected:

```text
AGENTS.md
.github/copilot-instructions.md
.github/prompts/action-execute-roadmap-phases.prompt.md
.github/prompts/flow-sim-modelica.prompt.md
.github/prompts/latex-operational-local.prompt.md
doc/guia_operativa_agentes_pyxcybsim.md
doc/docsource_extension_external_layer.md
book/main.tex
book/preamble.tex
book/macros.tex
book/chapters/10_modelica_integration.tex
book/chapters/11_experimentspec_dsl.tex
doc/design/pyxcybsim_active_design_notes.md
core/models_mo/external_adapter.py
core/models_mo/fmu_runtime.py
core/models_mo/fmu_tools.py
core/models_mo/export_fmu.py
core/models_mo/om_runtime.py
core/models_mo/om_external_runner.py
core/models_mo/om_wrapper_registry.py
core/models_mo/om_input_trajectories.py
core/models_mo/external_dataset_bridge.py
core/models_mo/external_datasets.py
core/models_mo/external_timeseries_metrics.py
core/models_mo/external_exports.py
experiments/tutorial/external_fmu_workflow_dataset_metrics_tutorial.ipynb
experiments/tutorial/external_fmu_roundtrip_demo.py
experiments/tutorial/external_expression_input_trajectory_wrapper_demo.py
experiments/tutorial/external_expression_input_trajectory_wrapper_demo.ipynb
experiments/tutorial/direct_om_combitimetable_wrapper_demo.py
experiments/tutorial/direct_om_combitimetable_wrapper_demo.ipynb
```

Files modified:

```text
book/chapters/10_modelica_integration.tex
doc/docsource_extension_external_layer.md
```

Implementation summary:

- Expanded Chapter 10 motivation and scope to clarify that PyxCybSim can run
  general OpenModelica models, while its primary external-model design goal is
  in-silico work over CybSim/OpenModelica models and comparison with internal
  Python models.
- Added practical FMU versus direct OpenModelica tradeoffs, including that FMUs
  may come from non-OpenModelica FMI-compatible tools and languages.
- Reworked the layer architecture table with multiline module-family cells to
  avoid horizontal overlap.
- Expanded the `ExternalSimulationOutcome` contract with required/optional
  fields, accepted shapes, role values, `provenance`, and `backend_name`.
- Added practical FMI Model Exchange versus Co-Simulation guidance and noted
  that future GUI/workbench tooling should call the same command/API surface.
- Expanded wrapper explanation, wrapper registry purpose, and explicit wrapper
  authoring guidance based on
  `doc/design/pyxcybsim_active_design_notes.md`.
- Clarified the dataset bridge as the explicit conversion from external
  outcomes to analysis-ready long/wide PyxCybSim-facing tables.
- Expanded the Chapter 10 appendix with fuller golden-example prose, tutorial
  coverage organization, and definitions for fake-first, optional real-runtime
  smoke, table-first materialization, dataset bridge, and wrapper-bound request.
- Corrected visible path rendering in Chapter 10 so reader-facing file names use
  `_` rather than `\_` inside `\filepath{...}`.

Validation commands and outcomes:

```powershell
conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py experiments/tutorial/external_fmu_workflow_dataset_metrics_tutorial.ipynb --errors --large-outputs --cells
```

Exit status: `0`.

```powershell
conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py experiments/tutorial/external_expression_input_trajectory_wrapper_demo.ipynb --errors --large-outputs --cells
```

Exit status: `0`.

```powershell
conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py experiments/tutorial/direct_om_combitimetable_wrapper_demo.ipynb --errors --large-outputs --cells
```

Exit status: `0`.

```powershell
Set-Location -LiteralPath "C:\DESARROLLOYDATOS\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\book"
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
```

First pass exit status: `1`; the failure was caused by `minted` inline commands
inside a `tabularx` table in Chapter 10.  The table was adjusted to use
`\texttt{...}` inside the table while preserving minted-based code styles
outside tables.

Second pass exit status: `0`.  `main.pdf` was generated successfully without a
MiKTeX package installation request.  Remaining warnings are ordinary book
warnings for rerun/cross-reference stabilization and underfull/overfull layout
polish; these should be addressed, if needed, in Phase 5.

Explicit exclusions preserved:

- No runtime behavior changed.
- No parser, validator, tests, Python APIs, solver semantics, time semantics,
  input trajectory semantics, dataset column semantics, metric definitions,
  generated artifacts, PDFs, `_minted`, tutorial scripts, or GUI implementation
  were intentionally edited.
- Notebook files were inspected but not modified.

Remaining risks and Phase 5 handoff:

- Chapter 10 now compiles and is substantially clearer, but Phase 5 should still
  perform a global editorial pass for cross-chapter terminology, running-header
  and layout polish, and any remaining overfull boxes.
- In tables, prefer `\texttt{...}` for field names and compact identifiers
  instead of `\codepy{...}`/minted inline commands; minted inline is fine in
  normal prose and examples.
- Apply the same clarity pattern used in Chapter 10 to Chapter 11's appendix
  and tutorial map: explain what each example proves, distinguish fake-first
  from optional real-runtime smoke, and keep file paths readable.

Recommended next phase:

```text
Phase 5: Cross-Chapter Polish and Future GUI Hook
```

### Phase 5: Cross-Chapter Polish and Future GUI Hook

Objective:

Make the book read coherently after adding external model support, external
`.experimentspec` support, the Phase 4b Chapter 10 editorial pass, and the new
reserved user-guide/workbench chapters.

Rationale:

Chapters 0, 00a, 2, 10, 11, and 12 should not contradict each other.  The
future GUI should be framed clearly as a native Windows workbench and as a user
entry point, without premature implementation details.

Editable files:

```text
book/chapters/00_introduction.tex
book/chapters/00a_pyxcybsim_user_guide.tex
book/chapters/02_software_architecture.tex
book/chapters/10_modelica_integration.tex
book/chapters/11_experimentspec_dsl.tex
book/chapters/12_pyxcybsim_workbench.tex
```

Read-only context files:

```text
book/main.tex
book/preamble.tex
book/macros.tex
```

Implementation tasks:

- update reading paths if needed;
- update architecture overview if it still describes `models_mo` too narrowly;
- add cross-references between chapters 10 and 11, and between the new user
  guide/workbench skeletons and the existing technical chapters;
- apply the Phase 4b editorial goals across the book: comprehensiveness,
  clarity, direct style, precision, and high editorial quality;
- add restrained notes that future GUI work can expose tooling through explicit
  requests, runners, outcomes, wrappers, datasets, metrics, exports, and
  declarative specs;
- ensure the early user-guide chapter is positioned as the future practical
  entry point with screenshots and examples, while the final workbench chapter
  is positioned as the detailed GUI/workbench reference;
- check terminology consistency.

Validation commands:

Full LaTeX validation:

```powershell
Set-Location -LiteralPath "C:\DESARROLLOYDATOS\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\book"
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

No GUI implementation.  Do not design detailed GUI architecture beyond the
book-level placeholders and cross-references already planned.

Dependencies:

Phases 3, 4, and 4b.

### Phase 5 Execution Results

Status:

```text
completed
```

Files inspected:

```text
AGENTS.md
.github/copilot-instructions.md
.github/prompts/action-execute-roadmap-phases.prompt.md
.github/prompts/flow-sim-modelica.prompt.md
.github/prompts/create-experiment-spec.prompt.md
.github/prompts/latex-operational-local.prompt.md
doc/guia_operativa_agentes_pyxcybsim.md
doc/docsource_extension_external_layer.md
book/main.tex
book/preamble.tex
book/macros.tex
book/references.bib
book/chapters/00_introduction.tex
book/chapters/00a_pyxcybsim_user_guide.tex
book/chapters/02_software_architecture.tex
book/chapters/09_r_integration.tex
book/chapters/10_modelica_integration.tex
book/chapters/11_experimentspec_dsl.tex
book/chapters/12_pyxcybsim_workbench.tex
core/models_mo/external_adapter.py
core/models_mo/fmu_runtime.py
core/models_mo/om_runtime.py
core/models_mo/om_external_runner.py
core/scenarios/experiment_specs/external_execution.py
core/scenarios/experiment_specs/external_input_trajectories.py
```

Files modified:

```text
book/chapters/00_introduction.tex
book/chapters/00a_pyxcybsim_user_guide.tex
book/chapters/02_software_architecture.tex
book/chapters/11_experimentspec_dsl.tex
book/chapters/12_pyxcybsim_workbench.tex
doc/docsource_extension_external_layer.md
```

Main changes:

- Updated the introduction so the reading path reflects the reserved early
  system guide, the external model chapter, the declarative `.experimentspec`
  chapter, R/PKNCA integration, and the future native Windows workbench.
- Updated the introduction's status/scope text to include the current
  declarative experiment layer and the external model layer.
- Refined the reading-path diagram by adding the system guide and replacing the
  stale "Modelica and R Integration" node with an external-models/R/specs node.
- Expanded the user-guide skeleton so it is clearly a future practical entry
  point with screenshots, examples, environment walkthroughs, internal
  workflows, external workflows, and a pointer to the detailed workbench chapter.
- Updated the architecture chapter so `models_mo` is no longer presented as only
  a narrow future Modelica access package.  It now names FMUs, direct
  OpenModelica, explicit wrappers, outcomes, bridges, metrics, and exports, and
  positions `.experimentspec` external lowering as part of `scenarios` without
  moving runtime responsibilities there.
- Clarified the Chapter 10 / Chapter 11 boundary in Chapter 11: Chapter 10 owns
  direct APIs and runtime contracts; Chapter 11 owns source syntax, validation,
  lowering, runner injection, and grammar/reference material.
- Improved the Chapter 11 golden examples appendix by grouping examples into
  internal V1.0, external V1.1 fake-first, and external V1.2 wrapper-bound input
  trajectory paths, and by clarifying fake-first semantics.
- Expanded the workbench skeleton so it is framed as an operational GUI surface
  over explicit PyxCybSim contracts, with possible future reuse of structured
  helper-tool output.

Validation commands and exit status:

```powershell
Set-Location -LiteralPath "C:\DESARROLLOYDATOS\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\book"
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
# exit status: 0

Set-Location -LiteralPath "C:\DESARROLLOYDATOS\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\book"
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
# exit status: 0
```

Validation outcome:

```text
Passed.  The first pdflatex pass completed but requested a rerun for changed
cross-references.  The second no-install pdflatex pass completed successfully.
No package installation was requested.
```

Remaining risks and notes:

- The LaTeX run still reports pre-existing underfull hbox warnings in dense
  tables and long monospaced identifiers.  These are layout-quality warnings, not
  compilation failures.
- `book/` is ignored by Git in this repository, so Git status does not
  show the chapter edits even though they are present in the workspace.
- Phase 6 is optional.  It should be executed only if a canonical helper for
  external tutorial validation is still desired before closing the current
  documentation roadmap.

Recommended next phase:

```text
Phase 6: Optional Helper Tooling
```

### Phase 6: Optional Helper Tooling

Objective:

Add a canonical helper to validate the selected external tutorials and expose a
stable tooling surface that can later be called from the GUI/workbench.

Rationale:

If the book depends on multiple golden examples, a single wrapper command may
make future documentation maintenance safer.  The same helper can also become a
clear command-line counterpart for future workbench actions such as "validate
external tutorials", "run fake-first examples", or "run optional real-runtime
smokes".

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
- provide stable, machine-readable result summaries that a GUI can display
  without parsing raw pytest or nbconvert logs;
- distinguish command-line use from future GUI/workbench invocation;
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
- helper output is structured enough to be reused by a future workbench without
  changing scientific behavior.

Risks and mitigations:

Adding tooling may distract from the documentation goal. Mitigate by doing this only if Phases 2-4 show repeated validation pain.

Explicit exclusions:

No broad validation framework rewrite.  No GUI implementation.

Dependencies:

Phase 2.

### Phase 6 Execution Results

Status:

```text
completed
```

Files inspected:

```text
AGENTS.md
.github/copilot-instructions.md
.github/prompts/action-execute-roadmap-phases.prompt.md
.github/prompts/flow-sim-modelica.prompt.md
.github/prompts/create-experiment-spec.prompt.md
doc/guia_operativa_agentes_pyxcybsim.md
doc/docsource_extension_external_layer.md
tools/agent/_common.py
tools/agent/run_tests.py
tools/agent/run_notebook.py
tools/agent/preflight_runtime.py
experiments/tutorial/external_fmu_roundtrip_demo.py
experiments/tutorial/external_experimentspec_single_run_demo.py
experiments/tutorial/external_expression_input_trajectory_wrapper_demo.py
experiments/tutorial/direct_om_combitimetable_wrapper_demo.py
tests/test_external_roundtrip_demo.py
tests/test_experimentspec_tooling_external.py
tests/test_experimentspec_tutorial_examples.py
```

Files modified:

```text
tools/agent/run_external_tutorials.py
tests/test_external_tutorial_validation_tool.py
doc/docsource_extension_external_layer.md
```

Main changes:

- Added `tools/agent/run_external_tutorials.py`, a canonical optional helper
  for selected external tutorials.
- Added `--mode fake-first`, which runs:
  - `external_experimentspec_single_run_demo.py`;
  - `external_expression_input_trajectory_wrapper_demo.py`;
  - `external_fmu_roundtrip_demo.py` as a skip-friendly FMU round-trip command.
- Added `--mode real-runtime`, gated by Modelica/FMU preflight inside the
  helper, which runs optional real OpenModelica/FMUs tutorial smokes when the
  environment supports them.
- Added structured JSON summaries under `notes/agent-runs/YYYY-MM-DD/` with:
  command, status, exit code, log path, elapsed time, skip reason, runtime class,
  and description.
- Added focused sandbox tests for the helper plan, status detection, structured
  summary generation, and log-backed command execution.

Validation commands and exit status:

```powershell
conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"
# exit status: 0

conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_external_tutorial_validation_tool.py
# exit status: 0
# logs: notes/agent-runs/2026-06-26/pytest_sandbox_tests_test_external_tutorial_validation_tool.py_124738.log
#       notes/agent-runs/2026-06-26/pytest_sandbox_tests_test_external_tutorial_validation_tool.py_125301.log

conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode fake-first
# exit status: 0
# summary: notes/agent-runs/2026-06-26/external_tutorials_fake-first_summary_124820.json

conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
# exit status: 0

conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode real-runtime
# exit status: 0
# summary: notes/agent-runs/2026-06-26/external_tutorials_real-runtime_summary_124957.json
```

Validation outcome:

```text
Passed.  The focused test suite passed.  The fake-first helper mode passed with
3 passed, 0 skipped, and 0 failed tutorial commands.  The Modelica/FMU preflight
passed: OMPython importable, omc available, and FMPy importable.  The optional
real-runtime helper mode also passed with 3 passed, 0 skipped, and 0 failed
tutorial commands.
```

Generated/ignored validation artifacts:

```text
notes/agent-runs/2026-06-26/
experiments/generated_outputs/
```

These paths are ignored by `.gitignore` and are validation outputs, not source.

Remaining risks and notes:

- The helper intentionally validates selected tutorials, not every tutorial in
  `experiments/tutorial/`.
- Real-runtime success depends on the local OpenModelica/FMPy/FMUs environment.
  The helper preserves that condition through preflight and skip/failure status;
  it does not convert runtime absence into success.
- The helper is optional and is not required for ordinary LaTeX book
  compilation.

Pre-GUI roadmap state:

```text
All pre-GUI phases in this roadmap are complete.  The only remaining planned
phase is Phase 7, which is intentionally deferred until the native Windows GUI /
Workbench layer exists and stable screenshots/examples are available.
```

Recommended next phase:

```text
Phase 7: User Guide and Workbench Chapters After GUI
```

### Phase 7: User Guide and Workbench Chapters After GUI

Objective:

Write the two newly reserved GUI-facing chapters once the graphical layer exists:
the early system user guide and the final native Windows workbench chapter.

Rationale:

The book should eventually let a new user read the introduction and the system
guide first, then start working with PyxCybSim through the environment and GUI.
The detailed workbench chapter should appear near the end of the book and
describe the workbench architecture, functional areas, tooling access, and
artifact/provenance behavior after implementation evidence exists.

Current structural files:

```text
book/chapters/00a_pyxcybsim_user_guide.tex
book/chapters/12_pyxcybsim_workbench.tex
```

Current include points:

```text
book/main.tex
```

The user guide is inserted after `book/chapters/00_introduction.tex`.
The workbench chapter is inserted after
`book/chapters/11_experimentspec_dsl.tex`.

Editable files when this phase is executed:

```text
book/chapters/00a_pyxcybsim_user_guide.tex
book/chapters/12_pyxcybsim_workbench.tex
book/chapters/00_introduction.tex
book/chapters/02_software_architecture.tex
book/main.tex
```

Book-owned figure assets and acquisition evidence:

```text
book/figures/campaigns/
book/figures/manual-input/
book/figures/generated/
book/figures/provenance/
book/figures/manifests/
book/figures/reviews/
```

Use `doc/pyxcybsim_book_figure_operations.md` for real captures, exact state,
book-owned fixtures/capture sheets, immutable RAWs, deterministic derivatives,
freshness/technical validation and explicit author approval. The approved P7R
pilot proves the route; each additional figure requires its own current evidence
and author decision. No screenshots may be fabricated or reconstructed.

Implementation tasks:

- write a practical system guide with screenshots, basic and intermediate
  examples, environment orientation, project layout, notebooks, scripts,
  `.modelspec`, `.experimentspec`, datasets, metrics, external runtimes, and
  validation tooling;
- write a final workbench chapter describing native Windows GUI workflows,
  project state, command execution boundaries, diagnostics, provenance, and how
  GUI actions map back to reproducible commands;
- show how GUI access to tooling complements command-line and notebook routes;
- cross-reference Chapters 10 and 11 for external models and declarative specs;
- keep scientific semantics in the existing PyxCybSim layers rather than in the
  GUI narrative.

Validation commands from physical `simulation_books/pyxcybsim/`:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Clean
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Clean -Release
```

The first command validates development; the second is the final editorial
release gate. Also verify figure hashes, freshness, approval and rendered
LaTeX path/label/width through the figure contract. Report an out-of-scope
manuscript release blocker rather than silently expanding Phase 7's editable set.

Acceptance criteria:

- new chapters are useful to a first-time user and consistent with the GUI
  actually implemented;
- screenshots and examples match the real workbench behavior;
- GUI descriptions preserve reproducibility and explicit contracts;
- LaTeX compiles without package installation.

Risks and mitigations:

Writing these chapters before GUI implementation would invent behavior.  Keep
them as skeletons until the GUI layer is ready and validated.

Explicit exclusions:

No GUI implementation in this documentation phase.

Dependencies:

Implemented GUI/workbench behavior and stable screenshots/examples. The P7R
closure below discharges the screenshot-production and unified-build readiness
gates; the chapter-writing scope above remains unchanged.

## Roadmap Maintenance Update: Phase 4b Insertion and New Chapter Slots

Date:

```text
2026-06-26
```

Status:

```text
completed
```

Changes made:

- Reorganized the roadmap so Phase 3 and Phase 4 execution results now appear
  after their corresponding phase definitions.
- Inserted Phase 4b before Phase 5 for a targeted Chapter 10 editorial pass.
- Preserved and improved the Ready-to-Use Prompt for Phase 5 so it can be
  executed after Phase 4b.
- Expanded Phase 6 so optional helper tooling can later provide a stable
  command-line surface for GUI/workbench actions.
- Added Phase 7 for writing the user-guide and workbench chapters after the GUI
  layer exists.
- Created the reserved user-guide chapter skeleton after the introduction:
  `book/chapters/00a_pyxcybsim_user_guide.tex`.
- Created the reserved workbench chapter skeleton after the current final
  chapter: `book/chapters/12_pyxcybsim_workbench.tex`.
- Updated `book/main.tex` to include both new chapter skeletons.

Validation:

```text
No-install LaTeX validation passed after the roadmap maintenance update and
new chapter skeleton insertion.  `main.pdf` was generated successfully; no
MiKTeX package installation request occurred.
```

## Roadmap Maintenance Update: GUI/Workbench Existence and Phase 7 Gate Reassessment

Date:

```text
2026-09-14
```

Status:

```text
completed (documentation-only status correction)
```

Changes made:

- Corrected the stale "waiting for GUI/workbench implementation" status.
  Verified against the repository:
  - `doc/pyxcybsim_gui_workbench_meta_roadmap.md` reports Workbench
    implementation Phases 1 through 17 completed, with Phase 18 as the next
    phase.
  - `doc/pyxcybsim_workbench_ux_stabilization_backlog.md` is marked completed
    on 2026-07-03, with all recorded stabilization phases through its Phase 7
    implemented, validated, and manually accepted.
  - `gui/pyxcybsim_workbench/` contains an implemented PySide6 shell
    (`app.py`, `main_window.py`, `docking.py`, `actions.py`, `modes.py`,
    `settings.py`, plus `services/`, `viewmodels/`, and `widgets/`), and
    focused tests exist under `tests/gui/`.
  - `pyproject.toml` declares the console script
    `pyxcybsim-workbench = "gui.pyxcybsim_workbench.app:main"` and the
    optional `gui = ["PySide6>=6.6"]` extra.
- Did not set Phase 7 to ready-to-implement. The Phase 7 execution gate in
  this roadmap requires stable behavior, screenshots, commands, validation
  flows, and example outputs for this book. Only the behavioral part is
  satisfied; the operational and evidential part is not, for three reasons
  confirmed in the repository:
  - No documented launch route beyond the console script exists yet. Step 5
    of section 3, "Launch-Without-Python Plan for Windows / `om_env`", in
    `doc/pyxcybsim_workbench_ux_stabilization_backlog.md` proposed
    repository-local launchers under `scripts/` or `tools/launchers/`, and
    neither path exists in the repository.
  - No screenshot production contract is confirmed for this book.
    `doc/cybsim_book_figure_operations.md` defines a capture and provenance
    contract, but it is written for the CybSim book; its applicability to
    the PyxCybSim book has not been confirmed.
  - Validation-route divergence: the Ready-to-Use Prompt for Phase 7 in this
    roadmap validates with a direct MiKTeX `pdflatex` invocation from
    `book/`, while `book/build.ps1` now provides a release guard that blocks
    on reader-facing `\pendingfigure`/`\placeholderbox` placeholders and on
    unresolved citations or cross-references. These two validation routes
    must be reconciled before Phase 7 is executed.
- Recorded that a separate operational-readiness roadmap (not created,
  referenced by filename, or pre-empted here) will deliver the
  configuration, launcher, and functional-help work, and that its final
  phase will update this roadmap again once that evidence exists.
- No phase definition, acceptance criterion, or ready-to-use prompt already
  recorded in this roadmap was changed. Phase 7 was not marked started, in
  progress, or complete.

Validation:

```text
Static inspection only, per this roadmap's own validation policy: only this
planning document changed.
```

## Roadmap Maintenance Update: Operational Readiness Phase 6 Synchronization

Date:

```text
2026-09-25
```

Status:

```text
Operational Readiness Phase 6 completed (documentation-only synchronization).
Operational Readiness is closed; no further phase exists in that roadmap.
Book-extension Phase 7 remains deferred / not ready to implement; not started.
```

Changes made:

- Re-read the live repository after fetching `origin`: `main == origin/main`
  at `b07d23d3fccfe0b1a7c899383326ffe2a67cc4a3`, with a clean working tree.
  Applied §6 Phase 6 and §8 of
  [the Operational Readiness roadmap](pyxcybsim_operational_readiness_roadmap.md).
  Its dated 2026-09-23 prompt context is historical; the later execution
  records govern the follow-up and distribution status recorded here.
- Corrected the actual drift in **Current Roadmap Status**: it already
  acknowledged the GUI, but still said commands, validation flows and example
  outputs were unavailable. Launch, configuration, functional-help and
  operational-evidence gaps have now been discharged. The 2026-09-14
  maintenance note above remains historical. The Workbench meta-roadmap
  still records Phases 1-17 completed, with Phase 18 next; the UX stabilization
  backlog remains closed since 2026-07-03. Neither is reopened here.
- Recorded the three delivered launch routes, as documented in packaged
  `resources/help/launch.md`: the developer checkout uses
  `conda run --no-capture-output -n om_env pyxcybsim-workbench` after the
  canonical editable install; D1 runs `PyxCybSim-Workbench.cmd` with its own
  Python and no Conda dependency; D2 installs the same payload per user and
  supplies a Start Menu shortcut. Choose a user project with `--project-root`;
  the shipped shortcut starts in the installation and passes no project
  argument. **File > Open Project is not yet available.** Separate developer
  convenience launchers were deliberately not retained, not left unfinished.
- Recorded local configuration ownership from the
  [operational-layer contract](pyxcybsim_workbench_operational_layer.md)
  §9.6.1-§9.6.2: `.pyxcybsim/config.json` is user/project-owned and untracked,
  with built-in defaults and diagnostics/fallback on invalid configuration.
  **G4 — PASS — AUTHOR APPROVED:** explicit `--project-root` (including `.`)
  marks an existing user folder at startup if its config is absent. Startup
  never overwrites an existing config, creates a missing project folder, or
  marks the installation tree; omitting the argument never marks an unknown
  cwd. Explicit appearance/theme saves are a separate, unchanged action.
- Recorded functional in-product help: packaged Markdown topics, an ordered
  index and GUI-action command mappings work without a `book/` checkout.
  §12.1 of the operational-layer contract and the current packaged help are
  the behavior references; the optional book-outline appendix is not usage
  help. `tools/agent/` commands remain developer-checkout validation routes;
  portable/installed commands use the shipped Python and APIs.
- Recorded the express **BSD-3-Clause** project licence in `LICENSE` and
  `pyproject.toml`, plus `THIRD_PARTY_NOTICES.md`, `REPLACING-QT.md` and
  `INSTALL-TOOLCHAINS.md` shipped by the packaging layer. The Workbench is now
  a distributable product, with the component obligations documented in
  [licensing and distribution](pyxcybsim_licensing_and_distribution.md).
- Reconciled all Phase 5 follow-ups against the merged repository and the
  definitive campaign, rather than repeating the dated prompt:
  **#1 resolved** — generated-artifact detach requires Advanced mode;
  **#2 merged** (PR #4) — Advanced > External > Preflight Modelica/FMU reports
  OpenModelica, FMPy, the R/rpy2 state and, when R is found, PKNCA availability,
  on demand with Refresh; **#3 resolved and merged** (PR #5) — model, runner
  and notebook generation uses shipped `core` APIs on D1/D2, without
  repository-only `scripts/`; **#4 resolved and merged** (PR #6) — the
  specification's owning project supplies model/path context on every route.
  That root is the nearest ancestor (including the spec's folder) marked by
  `.pyxcybsim/config.json` or `pyproject.toml`, otherwise the spec's folder;
  a distributed installation is not a project. Project-local model modules
  bind consistently, ambiguous/shadowed models are refused, and relative
  external paths/default driver outputs use that project context.
- Recorded the definitive distribution acceptance from the Operational
  Readiness §6 campaign record: **DISTRIBUTION ACCEPTANCE COMPLETE / READY
  FOR PHASE 6** at this phase's start. Final accepted source freeze:
  `8b8286d002956a05f3fc7ae5750eaf80b7b53edd`.
  **D1-P0 PASS / D1 ACCEPTED**, **D4a PASS**, **D2-P0 PASS**, and
  **D2-P1 PASS** (persistent Hyper-V, 26 PASS / 0 FAIL). The accepted D1 archive
  SHA-256 is `373e9785df8e7fdfe1e1c6b7e6deade80d0b6b73f7e49791cbb617e3966a7f17`;
  D2 is `b685d499bb9597999e5374543ac8152f22d9cfbeda43684ccdba7f43ec50dc18`.
  This is recorded real-runtime/clean-host evidence, not a new campaign run
  by Phase 6. The later NumPy/SciPy active-Conda harness fix did not rebuild
  or alter those accepted artifacts; its full harness was not re-run.
  PyFMI's hard-coded check-5 version remains only a non-blocking future
  harness-maintenance item, not an acceptance or book-production blocker.
- Preserved these accepted D1/D2 boundaries for future book work: generation
  writes into user projects and refuses installation defaults; generated
  artifacts remain read-only until detached. Notebook generation does not
  imply notebook execution: D1/D2 do not ship Jupyter. External specifications
  validate and generate, but **Execute Experiment** does not execute them in
  the GUI. OMPython, FMPy, PyFMI and the licence-clean FMU payload ship;
  OpenModelica, R and R packages do not. rpy2 is an optional post-install
  component: R/PKNCA detection is distinct from in-process computation.
  The accepted runtime bounds native BLAS/OpenMP pools by default while
  retaining supported user thread settings, as described in launch help.
- Preserved the accepted input-trajectory boundary (Option A): parsing,
  validation, lowering and fake/injected execution are available in D1/D2;
  the development `CombiTimeTableSmoke/package.mo` fixture is not shipped.
  Real OpenModelica use requires the separate toolchain and a user-supplied
  compatible package for the registered `combitimetable_smoke.table_signal`
  wrapper, explicit `package_path` and `working_directory`, and the generated
  real-runtime driver. A custom injected runner must select the package
  itself. See packaged `external-modelica-fmu.md` for the exact interface.
- Confirmed the two remaining **book-production gates** by static inspection:
  **screenshot production** still needs a confirmed route for real PyxCybSim
  Workbench captures, provenance and author acceptance. The generic campaign
  support in `doc/cybsim_book_figure_operations.md` provides CybSim/OMEdit and
  book-native figure machinery; it does not establish this book's Workbench
  screenshot contract or supply its final captures. **Unified LaTeX
  validation** still needs reconciliation: the unchanged Phase 7 prompt
  invokes direct MiKTeX `pdflatex`, while `book/README.md` documents
  `build.ps1 -Clean -Release`. The script uses the no-install
  pdfLaTeX/Biber/pdfLaTeX/pdfLaTeX sequence; `-Release` rejects reader-facing
  `\pendingfigure`/`\placeholderbox` calls, and post-build checks reject
  unresolved citations/cross-references. An agreed Phase 7 validation and
  release-build contract remains necessary; no build was run here.
- Wrote this Operational Readiness Phase 6 execution record only in this
  file, as required by its single-file contract. The readiness roadmap
  remains read-only, so its historical "READY FOR PHASE 6" handoff is closed
  by this note. No further Operational Readiness phase exists. No book phase
  definition, acceptance criterion or ready-to-use prompt changed; no
  scientific, runtime, generated-artifact or public API contract changed.
  Phase 7 was not started and requires both gates above to be discharged
  and separate user authorization before execution.

Validation:

```text
Static inspection and explicit read-only self-review of the complete Phase 6
diff: PASS, no findings. All phase definitions/acceptance criteria and all
ready-to-use prompts were compared with the starting revision and are unchanged.
Only doc/docsource_extension_external_layer.md changed (documentation layer).
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
Exit 0: PASS: notes lifecycle policy satisfied. Output captured in the task;
the command emitted no log path.
git status --short
Exit 0: only M doc/docsource_extension_external_layer.md; no pre-existing
untracked local by-products were present or included.
No tests, notebooks, external-runtime campaign, screenshots or LaTeX build
were run in this documentation-only phase.
```

## Roadmap Maintenance Update: Phase 7 Readiness Closure (P7R)

Date: 2026-09-25.

**PHASE 7 READINESS CLOSURE — PASS**

**BOOK PHASE 7 — READY TO EXECUTE**

This separate coordination phase closes the two book-production gates retained
by Operational Readiness Phase 6. It does not reopen Operational Readiness and
does not execute book Phase 7. The dated deferred states above are historical.

Authority and baseline:

- PyxCybSim owns actual Workbench/D1/D2 behavior, operational contracts and
  this readiness state. P7R implementation started at
  `27bbf24deaec63a8aef57e4978b427d34010fe00`; the approval/P7R-C continuation
  started at `236700b020d762fc1fe030780faf474bee697747`.
- Physical `mpradovelasco/simulation_books/pyxcybsim/` owns manuscript,
  figures, capture evidence and `build.ps1`. P7R started at
  `2ed1c9b17e0c035fc370b92679c8c894e4b9bbe9`; P7R-C started at
  `1af6dd324aed1ff1f687431fa32eb00127492c7f`. Both continuation baselines
  were clean and verified equal to live `origin/main` before editing.
- CybSim `workingMPV` at `4955da55448b6703d80d4014e7b0afa7ff4ee936` was
  read-only precedent; its Modelica semantics and figure contract are unchanged.

Gate disposition:

- **P7R-A — PASS — AUTHOR APPROVED.**
  `doc/pyxcybsim_book_figure_operations.md` defines the Workbench-specific
  contract: figure intent, exact application state, genuine immutable RAW,
  structured provenance, deterministic publication derivative, technical
  validation, then separately bound author approval. Actual Computer Use
  probing succeeded; author-manual capture remains a first-class alternative.
  The book-owned `p7r-workbench-pilot / workbench-model-validation` captures
  Workbench 1.2.0 in Standard mode from developer source
  `27bbf24deaec63a8aef57e4978b427d34010fe00`. It shows saved model source,
  successful model validation and empty Monitor, not simulation results.
  Native RAW and PNG derivative are 1920 by 1080, with identical decoded
  pixels and 316.6753 DPI at the 154-mm intended book width.
  RAW SHA-256: `19a3832c07da1d0788d4d5f8e9e81ee1b7064fa4af4273b49e83046f14e84a11`.
  Output SHA-256: `70d93d9b228f744e51f3d0f7710482cc63fc35f806014a129ca8c4be76d0460d`.
  On 2026-09-25 the author explicitly approved both the pilot and contract.
  Book `figures/reviews/p7r-workbench-pilot__workbench-model-validation.json`
  binds AUTHOR_APPROVED to manifest fingerprint
  `e22b249dd212af5ccdcc569a94667fa2a2400363e558664170e2626d0b7b903d`.
  Canonical verify returned PASS / CURRENT / AUTHOR_APPROVED, exit 0.
  RAW, derivative, provenance and generated manifest were not changed to
  record approval. Integration into a chapter remains Phase 7 work; future
  figures are not approved by this pilot decision.
- **P7R-B — PASS, preserved.** The sole canonical book build interface is
  physical `simulation_books/pyxcybsim/build.ps1`. Development uses
  `build.ps1 -Clean`; final editorial acceptance uses `build.ps1 -Clean -Release`.
  The builder owns pdfLaTeX/Biber/pdfLaTeX/pdfLaTeX, `--disable-installer`,
  shell escape, isolated output, transcript/tool versions and unresolved
  reference/citation blocking. P7R development validation passed (exit 0,
  337 pages); release validation correctly stopped (exit 1) at the existing
  `chapters/04_simulation_engines.tex:895` pending linear-batch figure.
  **Build contract VALID; current manuscript EXPECTEDLY NOT RELEASE-READY.**
  That existing editorial placeholder does not reopen P7R-B. No package was
  installed and no manuscript or builder semantics were changed.
- **P7R-C — PASS.** This roadmap's current state, Phase 7 validation route
  and ready-to-use prompt now reference the approved screenshot contract and
  authoritative builder. Phase 7 content scope, chapter division, scientific
  boundaries and acceptance intent are preserved. No Phase 7 text is written.

The book-owned report `figures/reports/p7r-workbench-pilot/README.md` retains
acquisition history, exact evidence, build results and review decisions.
Initial tooling passed 35 focused tests; independent review's capture-sheet
binding finding was fixed before approval. Scoped Git attributes preserve
hashed fixture/evidence bytes. P7R-C changes only roadmap/contract status and
book-owned approval/report/fixture documentation, not code or bound captures.

P7R-C validation (2026-09-25):

- `conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py`:
  exit 0, PASS.
- Canonical `pyxcybsim_book_figures.py verify` with the book-owned pilot request,
  physical book root and `--pyx-root .`: exit 0, PASS / CURRENT / AUTHOR_APPROVED,
  with the original fingerprint above.
- `git diff --check` and `git status --short` in both repositories: no whitespace
  errors or unrelated changes; only the five approval/coordination documents.
- Fresh canonical `build.ps1 -Clean`: exit 0, 337 pages. Fresh
  `build.ps1 -Clean -Release`: expected exit 1 at the unchanged placeholder
  above. Monitored logs in Pyx `notes/agent-runs/2026-09-25/`:
  `p7rc_book_nonrelease_182208.log`, `p7rc_book_release_guard_182323.log`.
  PDF/transcript/log evidence is retained in `p7rc-book-build/` beneath that
  directory; the tracked book PDF was restored to its original bytes.
- No code/tool/schema changed, so the prior 35 focused tests remain applicable;
  no tests, notebooks or external-runtime campaigns were rerun for P7R-C.
- Complete-diff adversarial self-review and a second independent read-only
  agent review passed with no findings; independent figure verify also returned
  PASS / CURRENT / AUTHOR_APPROVED. No bound evidence or Phase 7 content changed.

There are no remaining P7R gates before Phase 7 may begin. This is readiness,
not manuscript release acceptance. Execution requires a separate author request;
the current task stops after P7R-C. Operational Readiness remains fully closed.

## Requested / Next Phase

Requested next execution phase:

```text
Phase 7: User Guide and Workbench Chapters After GUI
```

All pre-GUI phases and Operational Readiness are complete. P7R-A, P7R-B and
P7R-C are PASS: the author approved the validated screenshot pilot/contract,
and the canonical build/release interface is established. **Phase 7 — READY**;
not started. Use `Ready-to-Use Prompt for Phase 7 (Ready; Not Started)` only
when the author separately requests execution of that phase.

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
- book/main.tex
- book/preamble.tex
- book/macros.tex
- book/chapters/10_modelica_integration.tex
- book/chapters/11_experimentspec_dsl.tex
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
- book/chapters/10_modelica_integration.tex

Read-only context:
- book/main.tex
- book/preamble.tex
- book/macros.tex
- book/chapters/09_r_integration.tex
- book/chapters/11_experimentspec_dsl.tex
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
- Run a no-install LaTeX check from `book/` using direct MiKTeX CLI with `--disable-installer` and `-shell-escape`.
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
- book/chapters/11_experimentspec_dsl.tex

Read-only context:
- book/main.tex
- book/preamble.tex
- book/macros.tex
- book/chapters/10_modelica_integration.tex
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

- Run a no-install LaTeX check from `book/` using direct MiKTeX CLI with `--disable-installer` and `-shell-escape`:

```powershell
Set-Location -LiteralPath "C:\DESARROLLOYDATOS\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\book"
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

## Ready-to-Use Prompt for Phase 4b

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
Execute Phase 4b only from doc/docsource_extension_external_layer.md:
Chapter 10 Editorial Deepening and Wrapper Guidance.

Primary editable file:
- book/chapters/10_modelica_integration.tex

Optional editable files, only if a small markdown/commentary clarification is clearly necessary:
- experiments/tutorial/external_fmu_workflow_dataset_metrics_tutorial.ipynb
- experiments/tutorial/external_expression_input_trajectory_wrapper_demo.ipynb
- experiments/tutorial/direct_om_combitimetable_wrapper_demo.ipynb

Read-only context:
- book/main.tex
- book/preamble.tex
- book/macros.tex
- book/chapters/11_experimentspec_dsl.tex
- doc/design/pyxcybsim_active_design_notes.md
- core/models_mo/external_adapter.py
- core/models_mo/fmu_runtime.py
- core/models_mo/fmu_tools.py
- core/models_mo/export_fmu.py
- core/models_mo/om_runtime.py
- core/models_mo/om_external_runner.py
- core/models_mo/om_wrapper_registry.py
- core/models_mo/om_input_trajectories.py
- core/models_mo/external_dataset_bridge.py
- core/models_mo/external_datasets.py
- core/models_mo/external_timeseries_metrics.py
- core/models_mo/external_exports.py
- experiments/tutorial/external_fmu_workflow_dataset_metrics_tutorial.ipynb
- experiments/tutorial/external_fmu_roundtrip_demo.py
- experiments/tutorial/external_expression_input_trajectory_wrapper_demo.py
- experiments/tutorial/external_expression_input_trajectory_wrapper_demo.ipynb
- experiments/tutorial/direct_om_combitimetable_wrapper_demo.py
- experiments/tutorial/direct_om_combitimetable_wrapper_demo.ipynb

Content requirements:
- In Motivation and scope, clarify that PyxCybSim can execute general OpenModelica models, but is designed mainly to facilitate in-silico experiments over CybSim models written in OpenModelica and to compare them with PyxCybSim's internal Python models.
- Explain direct OpenModelica versus FMU execution, including advantages, drawbacks, and the fact that FMUs may come from OpenModelica or from other FMI-compatible tools, platforms, and languages.
- Fix the Layer architecture table so long module-family names do not overlap; multiline module-family cells are acceptable.
- Expand the common `ExternalSimulationOutcome` contract:
  - explain main fields and accepted value shapes;
  - mark required and optional fields;
  - explain less obvious fields such as `provenance` and `backend_name`.
- In the FMU route, add a clear note that future GUI/workbench access should expose the same tooling from a native Windows workbench. Also note that detailed workbench architecture and functionality will be presented in the later workbench chapter, and that the new early user-guide chapter will introduce the system with screenshots and examples once the GUI exists.
- Explain FMI Model Exchange versus Co-Simulation at a practical level:
  - ME provides model equations/states for a host solver;
  - CS packages a solver or simulation stepper inside the FMU;
  - what PyxCybSim can reasonably do with each route;
  - do not turn the chapter into an FMI infrastructure textbook.
- Expand the wrapper explanation:
  - wrappers are not required for every direct OM run;
  - scalar parameter overrides can use the original class directly;
  - dynamic input trajectories, table-backed inputs, connector routing, or result aliasing often require an explicit wrapper;
  - the wrapper registry records known capabilities and prevents hidden source rewriting or unsafe automatic binding.
- Clarify the dataset bridge section:
  - explain what a dataset bridge is in general;
  - distinguish raw external outcome tables, bridged long/wide tables, PyxCybSim-style datasets, metrics, and export artifacts;
  - make the path comprehensible to users rather than only module-oriented.
- Add a practical section on programming and configuring explicit wrappers, grounded in `doc/design/pyxcybsim_active_design_notes.md`.
- Extend the Chapter 10 appendix:
  - explain the golden examples in fuller prose, especially the `.py` scripts;
  - organize external tutorials so the reader sees how they cover the chapter;
  - define terms such as `fake-first`, optional real-runtime smoke, dataset bridge, wrapper-bound request, and table-first materialization;
  - correct visible path rendering so file names show `_` rather than `\_` where the reader needs to identify real files.
- Record in the roadmap handoff for Phase 5 that the same editorial goals should be applied across the introduction, architecture, Chapter 11 appendix, and the new guide/workbench skeletons: comprehensiveness, clarity, direct style, precision, and editorial quality.

Explicit exclusions:
- Do not change runtime behavior.
- Do not change parser, validator, tests, Python APIs, solver semantics, time semantics, input trajectory semantics, dataset column semantics, metric definitions, generated artifacts, PDFs, `_minted`, or GUI implementation.
- Do not add automatic generated-wrapper binding design.
- Do not install LaTeX packages.

Validation:
- Run a no-install LaTeX check from `book/` using direct MiKTeX CLI with `--disable-installer` and `-shell-escape`:

```powershell
Set-Location -LiteralPath "C:\DESARROLLOYDATOS\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\book"
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
```

- If notebook markdown is edited, inspect the changed notebooks with canonical wrappers:

```powershell
conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py experiments/tutorial/external_fmu_workflow_dataset_metrics_tutorial.ipynb --errors --large-outputs
conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py experiments/tutorial/external_expression_input_trajectory_wrapper_demo.ipynb --errors --large-outputs
conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py experiments/tutorial/direct_om_combitimetable_wrapper_demo.ipynb --errors --large-outputs
```

- If MiKTeX requests package installation, stop and ask the user before package installation.
- Report commands, exit codes, logs, modified files, skips, and remaining risks.

Stop after Phase 4b and update doc/docsource_extension_external_layer.md with:
- files inspected;
- files modified;
- validation commands and exit status;
- validation outcome;
- remaining risks;
- recommended next phase;
- ready-to-use prompt for Phase 5, improved if Phase 4b discovers useful follow-up polish requirements.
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
- book/chapters/00_introduction.tex
- book/chapters/00a_pyxcybsim_user_guide.tex
- book/chapters/02_software_architecture.tex
- book/chapters/10_modelica_integration.tex
- book/chapters/11_experimentspec_dsl.tex
- book/chapters/12_pyxcybsim_workbench.tex

Read-only context:
- book/main.tex
- book/preamble.tex
- book/macros.tex
- book/references.bib
- book/chapters/09_r_integration.tex
- doc/docsource_extension_external_layer.md
- core/models_mo/external_adapter.py
- core/models_mo/fmu_runtime.py
- core/models_mo/om_runtime.py
- core/models_mo/om_external_runner.py
- core/scenarios/experiment_specs/external_execution.py
- core/scenarios/experiment_specs/external_input_trajectories.py

Content requirements:
- Make the book read coherently after Phases 3, 4, and 4b, including the new user-guide and workbench skeleton chapters.
- Update introduction and architecture overview only where they still describe `models_mo`, external model integration, or `.experimentspec` too narrowly.
- Apply the Phase 4b editorial goals across the book: comprehensiveness, clarity, direct style, precision, and high editorial quality.
- Ensure Chapter 10 and Chapter 11 cross-reference each other cleanly:
  - Chapter 10 owns direct external APIs, FMU generation/execution, direct OpenModelica execution, wrappers, dataset bridge, metrics, and exports.
  - Chapter 11 owns declarative external `.experimentspec` syntax, validation, lowering, runner injection, grammar/reference, and golden external spec examples.
- Ensure the new early user-guide chapter is framed as the future practical entry point with screenshots and examples once the GUI exists.
- Ensure the new final workbench chapter is framed as the later detailed native Windows GUI/workbench reference.
- Add or refine restrained notes that the future GUI can expose tooling through explicit requests, runners, outcomes, wrappers, datasets, metrics, exports, and declarative specs, without designing or implementing the GUI.
- Check terminology consistency for:
  - external model layer;
  - direct API route;
  - declarative `.experimentspec` route;
  - FMU route;
  - direct OpenModelica route;
  - explicit wrappers;
  - external outcomes, datasets, metrics, and exports;
  - dataset bridge;
  - fake-first and optional real-runtime smoke;
  - native Windows workbench;
  - `VERSION: 1.0`, `VERSION: 1.1`, and `VERSION: 1.2`.
- Improve Chapter 11 appendix organization if it can benefit from the same tutorial-map clarity applied in Chapter 10.
- Apply the Phase 4b LaTeX lesson during table polish: use `\texttt{...}` for compact field names inside tables instead of minted inline commands such as `\codepy{...}`.
- Check reader-facing file paths in edited chapters; inside `\filepath{...}`, write real `_` characters rather than escaped `\_`.
- If Chapter 10 is touched again, preserve its clarified separation between FMU route, direct OpenModelica route, explicit wrappers, dataset bridge, metrics, exports, and declarative `.experimentspec` handoff.
- If needed, add short optional headers for long chapter titles or running-header polish using the existing LaTeX style.
- Preserve clear, direct English and the existing book tone.

Explicit exclusions:
- Do not implement or design the GUI.
- Do not modify Python runtime, parser, validator, tests, notebooks, tutorial scripts, generated artifacts, PDFs, `_minted`, or external runtime outputs.
- Do not add new tutorial examples.
- Do not change scientific semantics, solver semantics, time semantics, input-trajectory semantics, unit semantics, dataset column semantics, metric definitions, public APIs, or runtime behavior.
- Do not install LaTeX packages.

Validation:
- Run a no-install LaTeX check from `book/` using direct MiKTeX CLI with `--disable-installer` and `-shell-escape`:

```powershell
Set-Location -LiteralPath "C:\DESARROLLOYDATOS\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\book"
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
```

- If cross-reference polish requires bibliography/reference stabilization and the first no-install pass succeeds, optionally run the local full sequence without package installation:

```powershell
Set-Location -LiteralPath "C:\DESARROLLOYDATOS\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\book"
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

## Ready-to-Use Prompt for Phase 6

```text
Read and follow:
- AGENTS.md
- .github/copilot-instructions.md
- .github/prompts/action-execute-roadmap-phases.prompt.md
- .github/prompts/flow-sim-modelica.prompt.md
- .github/prompts/create-experiment-spec.prompt.md
- doc/docsource_extension_external_layer.md

ROADMAP_EXECUTION_MODE = stop_after_each_phase

Task:
Execute Phase 6 only from doc/docsource_extension_external_layer.md:
Optional Helper Tooling.

Purpose:
Add a small canonical helper, only if still appropriate after reading the
current repository state, to validate the selected external tutorials and expose
a stable command-line surface that a future native Windows workbench can call or
mirror.  The helper must not change scientific semantics or hide runtime
failures.

Primary editable files:
- tools/agent/run_external_tutorials.py
- tests/test_external_tutorial_validation_tool.py
- doc/docsource_extension_external_layer.md

Read-only context:
- tools/agent/run_tests.py
- tools/agent/run_notebook.py
- tools/agent/inspect_notebook.py
- tools/agent/preflight_runtime.py
- experiments/tutorial/
- experiments/tutorial/external_fmu_roundtrip_demo.py
- experiments/tutorial/external_expression_input_trajectory_wrapper_demo.py
- experiments/tutorial/direct_om_combitimetable_wrapper_demo.py
- book/chapters/10_modelica_integration.tex
- book/chapters/11_experimentspec_dsl.tex
- book/chapters/12_pyxcybsim_workbench.tex
- core/models_mo/
- core/scenarios/experiment_specs/

Content and implementation requirements:
- First inspect existing tooling under `tools/agent/` and follow its CLI,
  logging, exit-code, and reporting style.
- Provide a fake-first validation mode that can run without mandatory
  OpenModelica/FMPy availability.
- If adding real-runtime validation, gate it behind explicit mode/options and
  preflight checks.  Report unavailable OpenModelica, OMPython, FMPy, or FMU
  inputs as skips or environment blockers, never as silent success.
- Prefer running existing tutorial scripts/notebook wrappers instead of
  duplicating their scientific logic.
- Produce structured, machine-readable summary output suitable for future
  workbench display: command, status, skip reason, elapsed time if available,
  and log/output path if produced.
- Keep the helper optional.  It must not become required for ordinary LaTeX
  book compilation.
- Preserve PyxCybSim layer boundaries:
  inputs -> compilation -> simulation -> datasets -> metrics.
- Do not alter solver semantics, time semantics, input-trajectory semantics,
  wrapper semantics, dataset/export semantics, metric definitions, public APIs,
  tutorial source declarations, or notebooks unless an extremely small notebook
  metadata/reference adjustment is unavoidable and explicitly justified.
- Do not implement or design the GUI/workbench.

Validation:
- Use canonical wrappers under `tools/agent/`, not raw pytest unless the wrapper
  is impossible to use.
- Preferred focused validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_external_tutorial_validation_tool.py
conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode fake-first
```

- If the helper includes an optional real-runtime mode, run preflight before it:

```powershell
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
```

- Run the optional real-runtime mode only when the environment preflight passes
  or when the helper is explicitly expected to report skips.
- If validation commands hit Windows access-denied or Conda execution issues,
  retry with Codex managed escalation before treating the failure as a code
  problem.

Stop after Phase 6 and update doc/docsource_extension_external_layer.md with:
- files inspected;
- files modified;
- validation commands and exit status;
- validation outcome;
- skips or environment blockers;
- remaining risks;
- whether the roadmap can be closed or what follow-up remains.
```

## Ready-to-Use Prompt for Phase 7 (Ready; Not Started)

````text
ROADMAP_EXECUTION_MODE = stop_after_each_phase

Read and follow:
- AGENTS.md
- .github/copilot-instructions.md
- .github/prompts/action-execute-roadmap-phases.prompt.md
- .github/prompts/latex-operational-local.prompt.md
- doc/docsource_extension_external_layer.md
- doc/pyxcybsim_book_figure_operations.md
- The live simulation_books/pyxcybsim/README.md and build.ps1

Task:
Execute Phase 7 only from doc/docsource_extension_external_layer.md:
User Guide and Workbench Chapters After GUI.

Execution gate:
P7R-A/B/C are PASS and Book Phase 7 is READY, not started. Execute only on a
separate author request. Re-read live repository evidence and figure freshness;
do not treat historical waiting-for-GUI statements as the current gate.
PyxCybSim owns product behavior, accepted D1/D2 boundaries and orchestration.
The physical simulation_books/pyxcybsim/ tree owns manuscript, figures, evidence
and build.ps1; resolve book/ below to that live authority, not a copied tree.
Preserve the accepted D1/D2 behavior summarized in the Operational Readiness
Phase 6 synchronization above; developer-only wrappers are not packaged launch
or generation dependencies. Operational Readiness remains closed.

Primary editable files:
- book/chapters/00a_pyxcybsim_user_guide.tex
- book/chapters/12_pyxcybsim_workbench.tex
- book/chapters/00_introduction.tex
- book/chapters/02_software_architecture.tex
- book/main.tex
- Book-owned Phase 7 figure requests, fixtures, capture sheets, RAWs, generated
  derivatives, provenance, manifests and reviews under book/figures/, following
  doc/pyxcybsim_book_figure_operations.md
- doc/docsource_extension_external_layer.md

Read-only context:
- book/preamble.tex
- book/macros.tex
- book/chapters/10_modelica_integration.tex
- book/chapters/11_experimentspec_dsl.tex
- tools/agent/run_external_tutorials.py
- tools/agent/run_tests.py
- tools/agent/run_notebook.py
- tools/agent/preflight_runtime.py
- GUI/workbench source, packaged help, operational contracts and release notes
- book/README.md and book/build.ps1
- Book-owned P7R pilot manifest, author decision and report under book/figures/

Content requirements:
- Write the early system guide as the practical entry point for new users after
  the introduction.
- Use real screenshots and examples from the implemented GUI/workbench under
  doc/pyxcybsim_book_figure_operations.md. Preserve genuine RAWs and structured
  provenance, generate deterministic derivatives, verify technical freshness,
  and obtain explicit author approval bound to each final image. The approved
  P7R pilot may be reused only while its evidence remains current. Do not invent
  screens, actions, menus, commands, or behavior; never fabricate screenshots.
- Explain basic and intermediate workflows: opening the environment, selecting
  projects, running internal simulations, inspecting datasets/metrics, using
  external OpenModelica/FMU workflows, validating tutorials, and locating
  outputs/logs.
- Write the final workbench chapter as the detailed native Windows GUI reference:
  architecture, command execution boundary, project state, artifact ownership,
  diagnostics, provenance, and mapping from GUI actions to reproducible commands.
- Preserve the established division:
  - Chapter 10 owns direct external APIs and runtime contracts.
  - Chapter 11 owns declarative `.experimentspec` syntax, validation, lowering,
    runner injection, grammar/reference, and golden external spec examples.
  - The workbench chapter owns the GUI surface over those explicit contracts.
- Document how GUI tooling access relates to `tools/agent/run_external_tutorials.py`
  and other canonical wrappers without making GUI use mandatory for reproducible
  command-line validation.
- Keep English clear, direct, precise, and consistent with the rest of the book.

Explicit exclusions:
- Do not implement GUI behavior in this documentation phase.
- Do not change scientific semantics, solver semantics, time semantics,
  input-trajectory semantics, wrapper semantics, unit semantics, dataset/export
  semantics, metric definitions, public APIs, or runtime behavior.
- Do not edit generated artifacts, PDFs, `_minted`, or runtime output as source.
- Do not use placeholder screenshots as if they were final behavior.

Validation:
- Use the live book builder from physical simulation_books/pyxcybsim/:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Clean
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Clean -Release
```

- Development uses the first command; final editorial acceptance requires the
  second plus visual QA. Do not substitute an independent raw-pdflatex sequence.
  The builder owns Biber, no-install flags, shell escape, isolated output,
  transcripts, unresolved-reference checks and the release placeholder guard.
  Report an existing out-of-scope manuscript release blocker; do not silently
  broaden the editable chapter set or weaken build.ps1 to obtain a pass.
- Run canonical figure verify for each included request through om_env and
  tools/agent/pyxcybsim_book_figures.py; require PASS/CURRENT/AUTHOR_APPROVED.
  Check actual LaTeX paths, labels, inclusion width and rendered legibility.
- If screenshots or GUI-driven examples are generated by helper commands, also
  validate the corresponding command-line route or `tools/agent/` wrapper.
- If MiKTeX requests package installation, stop and ask the user before package
  installation.

Stop after Phase 7 and update doc/docsource_extension_external_layer.md with:
- files inspected;
- files modified;
- validation commands and exit status;
- validation outcome;
- screenshots/examples used;
- remaining risks;
- whether the roadmap is complete.
````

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

Use the prompt in `Ready-to-Use Prompt for Phase 7 (Ready; Not Started)` on a
separate author execution request. P7R does not itself authorize chapter writing.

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

For current book validation, use the authoritative builder from physical
`simulation_books/pyxcybsim/`; `book/` is only a local link. The builder owns
MiKTeX/Biber invocation and no-install/shell-escape flags:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Clean
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Clean -Release
```

The release command is the final editorial gate. Direct MiKTeX commands in
earlier completed-phase records are historical, not Phase 7's normative route.

If MiKTeX requests package installation, stop and ask the user. Do not install packages without explicit approval.

For external runtime validation, preflight first:

```powershell
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
```

If OpenModelica, OMPython, FMPy, or FMU tooling is unavailable, report the skip or blocker clearly. Do not weaken tests or change runtime contracts to hide the environment condition.

## Current Roadmap Status

Status:

```text
GUI/Workbench layer now exists (Workbench implementation Phases 1-17 completed
per doc/pyxcybsim_gui_workbench_meta_roadmap.md, Phase 18 next there; UX
stabilization backlog in doc/pyxcybsim_workbench_ux_stabilization_backlog.md
completed on 2026-07-03 with all recorded phases through its Phase 7
implemented, validated, and manually accepted). Operational Readiness Phases
1-6 are complete; the 2026-09-25 maintenance note above is the Phase 6 closure
record. Developer, Conda-free D1 and installed D2 launch routes, local
configuration, functional help, reproducible commands and operational
validation/example evidence are delivered. The definitive D1/D2 campaign
passed D1-P0, D4a, D2-P0 and D2-P1 on accepted freeze
8b8286d002956a05f3fc7ae5750eaf80b7b53edd. Follow-ups #1-#4 are resolved and
merged; G4 is PASS — AUTHOR APPROVED.
The two separate book-production gates are now closed by P7R:
P7R-A — PASS — AUTHOR APPROVED (genuine pilot and figure-production contract).
P7R-B — PASS (canonical simulation_books/pyxcybsim/build.ps1 contract).
P7R-C — PASS (roadmap/prompt synchronization; no chapter writing).
PHASE 7 READINESS CLOSURE — PASS.
Phase 7 — READY; not started.
BOOK PHASE 7 — READY TO EXECUTE, on separate author instruction.
Current manuscript release readiness remains subject to the canonical release
build and editorial gates; it is distinct from readiness to begin Phase 7.
```

Completed phases:

```text
Phase 1: Documentation and Example Audit
Phase 2: Stabilize Golden Examples
Phase 3: Write Chapter 10
Phase 4: Update Chapter 11 for External `.experimentspec`
Phase 4b: Chapter 10 Editorial Deepening and Wrapper Guidance
Phase 5: Cross-Chapter Polish and Future GUI Hook
Phase 6: Optional Helper Tooling
```

Next phase:

```text
Phase 7: User Guide and Workbench Chapters After GUI
READY — no remaining P7R blockers; separate user authorization is required
to begin. Phase 7 has not started.
```

Files modified to create this roadmap:

```text
doc/docsource_extension_external_layer.md
book/main.tex
book/chapters/00a_pyxcybsim_user_guide.tex
book/chapters/02_software_architecture.tex
book/chapters/12_pyxcybsim_workbench.tex
book/chapters/10_modelica_integration.tex
book/chapters/11_experimentspec_dsl.tex
tools/agent/run_external_tutorials.py
tests/test_external_tutorial_validation_tool.py
```

Validation performed for this roadmap:

```text
Phase 1 static inspection; Phase 2 notebook and focused runtime validation passed; Phase 3 no-install LaTeX validation passed; Phase 4 focused external experiment-spec tests and no-install LaTeX validation passed; Phase 4b notebook inspection passed and no-install LaTeX validation passed after a table-level minted-inline fix; Phase 5 no-install LaTeX validation passed after a second pdflatex pass for changed cross-references; Phase 6 helper tests passed, fake-first external tutorial helper passed, Modelica/FMU preflight passed, and optional real-runtime helper mode passed
```
