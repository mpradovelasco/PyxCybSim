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

**Current publication, 2026-12-09.** Book Phase 11 is PASS / COMPLETE / AUTHOR APPROVED / PUBLISHED in both languages. See the [final acceptance and publication record](#2026-12-09--phase-11-final-acceptance-and-publication). The English and Castilian Spanish first editions are complete, author approved and published. See the [final Version 1 acceptance and publication](#2026-12-09--version-1-final-author-acceptance-and-publication).

**Historical publication, 2026-12-04.** P11-pre.A/B/C/D/E/E-R1 are PASS / COMPLETE / AUTHOR APPROVED / PUBLISHED. The maintained bilingual baseline is simulation_books@4a8288c695ce0691d235a6e5c9893e7ab0962b20. Phase 11 is ready for author execution authorization and has not started. Phase 12 has not started. See the acceptance and admission record at the end of this roadmap.

**Historical E-R1 handoff, 2026-12-04.** The author favorably reviewed the complete candidate and authorized the focused E-R1 revision. The locally committed book candidate is 8db2b45b471539bfefea7ae793495880e50a8bf6. E-R1 passed technical review and awaits final bilingual author acceptance. The final handoff below records the PDF identities, open findings and publication gate.

**Earlier C/D/E handoff, 2026-12-04.** The complete bilingual edition awaits the author's review. A/B were approved, C/D are implemented and validated, and E has completed the technical equivalence audit. The 498-page Spanish review copy is in simulation_books at 45a1f4d8c59ea799e222214db8c7ab6bd26a8269. The section on P11-pre below gives both PDF identities and the remaining decisions.

**Previous handoff, 2026-12-03.** The first Phase 10 candidate was `simulation_books@71ea6b4fb030ea2a45213223c49f1b20d41cbcce`, against published PyxCybSim 1.3.0. See the [Phase 10 audit, validation and review record](validation/book_phase10_editorial.md).

The opening inventory and external-layer targets below record the original
planning baseline, before completed Phases 1–6. They are historical context,
not a description of today's Chapter 10 or of an absent GUI. The live
2026-09-25 editorial continuation is Phases 7–12 below. Operational Readiness
is closed; P7R is PASS. The author explicitly approved the detailed Phase 7
plan and subsequently F2–F5 on 2026-09-25. **Phase 7 — PASS / COMPLETE.**
All five integrated Workbench figures are PASS / CURRENT / AUTHOR_APPROVED.
See the final closeout below. The author subsequently authorized **Phase 7L —
Publication Format and Layout Harmonization**, before Phase 8. Phase 7L is
PASS / COMPLETE / AUTHOR APPROVED, including F1–F5 and the requested placement
refinement. Phase 8 was subsequently authorized, consolidated after bounded
maintenance and completed: **PASS / COMPLETE**. Both canonical book builders
pass; whole-book v1 acceptance still requires the remaining author reviews and
Phases 10–12. **BOOK PHASE 9 — PASS / IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING**
(2026-10-05). **SF-PK-01 — IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING**.
Neither status declares author acceptance. Phase 10 has not started.
The independent Phase 9/SF-PK-01 review subsequently failed on exactly three
documentation defects. The bounded P9-R1 correction is now PASS / IMPLEMENTED
AND VALIDATED / AUTHOR REVIEW PENDING; see the R1 closeout below. Earlier
Phase 9 evidence remains historical and its 1018-test run was not repeated.
The Metrics code-readiness gate is satisfied by the author's explicit approval
of PyxCybSim main `354560ec4c3a25c8880db324c6267d2063b1b5a8`,
Complete Metrics M4 code-readiness closure: METRICS CODE-READINESS — AUTHOR APPROVED.
Earlier pending-gate statements below are historical execution evidence.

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

**Status: PASS — COMPLETE (2026-09-25).** Both chapters, selected examples and
approved figures are integrated and validated. The author explicitly approved
F2–F5 in their reviewed form and authorized closeout, commit and push. F1 remains
unchanged and approved. P7R and Operational Readiness remain closed. See the
final closeout for evidence and the separate Phase 8 global release blocker.

Objective:

Complete the early system user guide and detailed native Windows Workbench
chapter against the implemented GUI. Teach Standard as the normal guided,
DSL-first route and Advanced as access to the layered Python framework.

Rationale:

The book should eventually let a new user read the introduction and the system
guide first, then start working with PyxCybSim through the environment and GUI.
The detailed workbench chapter should appear near the end of the book and
describe the workbench architecture, functional areas, tooling access, and
artifact/provenance behavior after implementation evidence exists.

The author has explicitly selected the following teaching model:

```text
Standard: GUI -> .modelspec / .experimentspec
             -> creation, validation, lowering/generation
             -> internal execution -> artifact inspection

Standard external: GUI -> external .experimentspec
                      -> explicit external execution contract
                      -> separately invoked runner/runtime

Advanced: GUI/notebook/script -> explicit Python layers
Advanced external: GUI/notebook/script -> explicit Python FMU or Direct OM API
                                     -> ExternalSimulationOutcome
                                     -> datasets / metrics / exports
```

These are teaching routes, not claims that every step executes in the GUI.
The current GUI blocks external Execute Experiment; Advanced Run Selection
has a five-second limit, and D1/D2 do not ship Jupyter. Explain those boundaries
at the point of use. Neither DSL is mandatory for direct Python work.

Use several concise, source-grounded examples: a native Python model with a
simulation manager; a Python study/runner workflow; CybSim through FMU;
CybSim through Direct OpenModelica; and an outcome-to-dataset-to-metric/plot
chain. The detailed plan selects exact existing tutorials and APIs. Distinguish
the stable `core.api` facade from specialized modules such as
`core.scenarios.engines` and `core.models_mo`; not every layer is re-exported.
Crystallize earlier architecture through examples and cross-references, without
repeating Chapters 2–11 or expanding this into another architecture chapter.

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
book/figures/fixtures/
book/figures/capture-sheets/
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
- Standard/Advanced distinctions and all five representative direct-Python
  example purposes are explicit; both CybSim external routes are represented;
- Chapters 10 and 11 retain direct-runtime and experiment-DSL ownership;
- every included Workbench figure is technically current and explicitly author
  approved, with RAW/provenance preserved and publication-size visual QA;
- GUI descriptions preserve reproducibility and explicit contracts;
- LaTeX compiles without package installation.

Phase 7 acceptance requires development-build PASS, validated included examples
and figures, and a recorded release-build attempt. A blocker confined to a
later phase may yield **Phase 7 correct; whole-book release not ready**. It must
be named and assigned, never suppressed or counted as a release PASS.

Risks and mitigations:

Historical design documents contain future or superseded GUI claims. Resolve
them through current actions, services, packaged help and tests. Do not infer
functionality from a visible disabled control or a successful runtime probe.

Explicit exclusions:

No GUI implementation, scientific/runtime changes, broad tutorial rewrite,
metrics completion, LLM completion, whole-book figure repair or Preface work.

Dependencies:

Implemented GUI/workbench behavior and stable screenshots/examples. The P7R
closure below discharges the screenshot-production and unified-build readiness
gates. The 2026-09-25 author editorial decision expands the teaching scope as
recorded above; it does not reopen the completed phases or authorize execution.

### Phase 7L: Publication Format and Layout Harmonization

**Status: PASS / COMPLETE / AUTHOR APPROVED (2026-09-26).** Bounded editorial
implementation after completed Phase 7, using `stop_after_each_phase`.
Phase 7 remains PASS / COMPLETE; it is not reopened.

Objective and rationale: adopt the live CybSim 6 × 9 inch, 10 pt, binding-aware
twoside publication geometry and core typography before Phase 8 produces plots
and tables. Preserve PyxCybSim content, scientific notation, environments,
identity, immutable figures and historical approvals.

Scope: compare the two live preambles; migrate physical geometry, TrimBox,
running heads, line/table/code typography and URL breaking; audit the entire
compiled book's reflow; make local layout-only corrections. Compare each F1–F5
at portrait text width and in a rotated full-page presentation. Recalculate
publication widths/DPI and inspect the actual schema/fingerprint rules.

Editable authority: physical book main/preamble, macros and chapter/figure/table
integration only as required for layout; new book-owned layout evidence and
figure requests/manifests; this roadmap and the Workbench figure contract.
CybSim sources are read-only precedent. No runtime, GUI, scientific semantics,
tutorial-result enrichment, Metrics/LLM completion, Preface or Phase 11 review.

Validation: canonical physical `build.ps1 -Clean` must exit 0; inspect whole-book
PDF layout including frontmatter, code, equations, tables, figures, headers,
binding geometry and bibliography. Audit box/reference/citation warnings.
Attempt canonical `-Clean -Release`; only the known Phase 8 placeholder may
remain a global release blocker. No gate weakening or image upscaling.

Acceptance: correct publication geometry, acceptable reflow, readable F1–F5,
current width/DPI policy and valid approval bindings, successful development
build and visual QA, execution report and published commits. If new target
fingerprints require approval, prepare the rendered review package and STOP
before acceptance/publication until the author decides. Phase 8 remains closed.

Ready-to-use execution instruction: execute only this author-approved Phase 7L
from preserved live heads/diffs and the author's detailed scope. Retain original
capture evidence, use new identities for changed publication targets, and do
not transfer approvals. Report exact geometry, before/after pagination, local
reflow fixes, screenshot orientation/DPI/fingerprints, commands/exits, QA and
any review gate. Stop before Phase 8.

#### Phase 7L execution record — 2026-09-26 review gate (historical)

Fetched live baselines before editing: physical simulation_books HEAD and
origin/main `06ddb23766a69c0a82cb3de752e65262ffc6a486`; PyxCybSim HEAD and
origin/main `2673ddb8550a0ce38fe707e08abf2c344290ae3f`. Both were initially
clean. Phase 7 stays PASS / COMPLETE. No runtime, GUI, scientific semantics,
builder or figure-tool/schema changes were made.

Implemented the live CybSim physical model: 6 × 9 in, 10 pt, openany/twoside,
inner 0.62 in + binding 0.12 in, outer 0.52 in, top/bottom 0.58/0.62 in,
includehead/includefoot, headheight 14 pt, headsep 9 pt, footskip 18 pt,
heightrounded; TrimBox `[0 0 432 648]`. Compiled body is 342.56021 × 526 TeX pt
(120.396 × approximately 184.865 mm). PyxCybSim running heads, 1.02 line spread,
compact tables, xurl and 8 pt code with preserved four-space Python tabs.
Pagination changed from 352 A4 pages to 441 review pages.

Local reflow edits addressed fixed-width tables, API/path wrapping, long
equation chains, TikZ spacing/connectors, notation floats, technical headings
and TOC numbering. The 413 existing code blocks in all 15 chapters are
unchanged. Mathematical macros, bibliography and canonical builder are
unchanged. Whole-book reflow screening plus detailed final PDF checks found
no serious new clipping/overflow; existing Phase 11 figure defects are
explicitly retained as follow-ups, not represented as publication-ready.

F1–F5 were each compared at portrait width 4.74 in and landscape width 6.25 in.
Selected landscape for all five, with consistently rotated caption/page number
and normal 6 × 9 page trim. The 31.9% width gain materially improves full-IDE
legibility. Native RAW/derivative/provenance bytes are unchanged. New campaign
`p7l-workbench` binds 6.25 in and landscape intent; canonical prepare/build/
verify passed, including repeat deterministic derivation and equality with
the originals. New targets are PASS / CURRENT / author_review_required.
Original approvals remain unchanged and do not transfer: width/request changes
alter `content_fingerprint`, and `review_state()` requires an exact match.
Chapter/rotation integration is separately measured because v1 does not hash
the LaTeX and its legacy `NOT_INTEGRATED_PILOT` field is not an integration audit.

| ID | Printed page / PDF page | Pixels | Width × height (mm) | DPI |
|---|---|---|---|---|
| F1 | 12 / 32 | 1920 × 1080 | 158.75 × 89.297 | 307.20 |
| F2 | 15 / 35 | 1894 × 1084 | 158.75 × 90.858 | 303.04 |
| F3 | 403 / 423 | 1894 × 1084 | 158.75 × 90.858 | 303.04 |
| F4 | 409 / 429 | 1894 × 1084 | 158.75 × 90.858 | 303.04 |
| F5 | 411 / 431 | 1894 × 1084 | 158.75 × 90.858 | 303.04 |

Book-owned report: `pyxcybsim/figures/reports/p7l-layout/README.md`, with exact
file inventory, geometry delta, commands, review fingerprints and residual
Phase 11 items. `workbench-layout-review.pdf` provides five actual compiled
portrait/landscape page pairs; `final.pdf` is the complete development review
book. `integration-audit.json` binds final PDF SHA, original/new image hashes,
measured integration and new content fingerprints. No new author review records
have been created. The development integration exists solely for author review.

Validation from the physical book directory:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Clean
# exit 0; 441 pages; final-build-console.log, final-tex.log
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Clean -Release
# exit 1: only chapters/04_simulation_engines.tex:895 pendingfigure
```

Final log: zero overfull hboxes/vboxes, zero undefined references/citations;
102 underfull warnings reviewed as narrow technical text/TOC/table spacing.
All PDF page boxes are correct; no text escapes trim. Both `git diff --check`
commands pass. Figure recertification and book-owned static/PDF audits exit 0.
No unrelated runtime/notebook/scientific tests were repeated for layout-only
changes. The release preflight stops at the known Phase 8 placeholder before
release compilation, so whole-book release remains NOT READY independently.

**STOP: Phase 7L acceptance, commit and push await explicit author approval of
the five new landscape publication targets.** Existing image-content approvals
are preserved; approval of this editorial phase is not the required new image
target decision. After that decision, record fingerprint-bound reviews using
the canonical tool, verify PASS/CURRENT/AUTHOR_APPROVED and final integration,
perform proportionate closeout checks, mark accepted, commit/push and record
resulting SHAs. No commit/push has occurred at this gate. Phase 8 is NOT STARTED
and requires accepted Phase 7L plus separate author execution authorization.

#### Phase 7L final acceptance — 2026-09-26

**PASS / COMPLETE / AUTHOR APPROVED.** The author reviewed and approved the
figures and PDF, requesting only that Figures 14.1 and 14.3 move upward to
reduce the blank space above, then authorized phase acceptance/publication.
Both image/caption blocks now sit **8 mm higher**; the page numbers remain
fixed. Top gaps are approximately 16.774 mm and 18.746 mm respectively.
An optional `workbenchLandscape[8mm]` adjustment is used only for those two
figures; default placement and all other pages remain unchanged.

The canonical development build exits 0 with 441 pages. The final PDF has
identical text, page boxes and rotation to the reviewed PDF on all 441 pages;
only page content streams 423 and 431 differ. Measured widths/pixels/DPI and
the five manifest fingerprints remain unchanged. Corrected pages were rendered
and visually checked. Existing whole-book QA therefore remains applicable.
No new figure identity or recapture is needed for this authorized positional
refinement; v1 does not bind LaTeX coordinates, which are independently audited.

All five `p7l-workbench` targets now verify **PASS / CURRENT / AUTHOR_APPROVED**.
The new immutable review records quote the author's decision, document its
fulfilled placement condition, and bind the exact Phase 7L fingerprints and
final PDF SHA. Original acquisition/publication bytes and historical approvals
remain preserved. No approval was transferred or fabricated.

Closeout evidence in physical `simulation_books/pyxcybsim/`:

```text
figures/reports/p7l-layout/CLOSEOUT.md
figures/reports/p7l-layout/closeout-integration.json
figures/reports/p7l-layout/closeout-approved-figures.json
figures/reports/p7l-layout/closeout-build-console.log
figures/reports/p7l-layout/closeout-release-console.log
figures/reports/p7l-layout/closeout.pdf
build/book/pyxcybsim-book.pdf
```

Final PDF SHA-256:
`8f96f7b0afd6f3622f42fd1da31c84e14af0415e2842eeff1f6a207833bb7aeb`.
Development `build.ps1 -Clean`: exit 0. Release `build.ps1 -Clean -Release`:
exit 1 only at the known Phase 8 `04_simulation_engines.tex:895` placeholder.
Zero overfull boxes or unresolved references/citations; 102 previously reviewed
underfull warnings. PDF comparison and canonical figure verification exit 0;
both working-tree and staged authored-text diff checks pass. The unrestricted
book staged check exits 2 on preserved evidence CRLF/log trailing spaces, as
in Phase 7; immutable evidence was not reformatted and no rule was disabled.
No runtime/notebook tests were repeated.

Files changed by the overall phase: physical main/preamble/notation, local
layout edits in chapter sources 00/00a/03/04/05/06/08/09/10/11/12, current PDF,
new figure campaign/evidence/approval records, and this roadmap plus the figure
operations contract. The final author refinement touches only the shared
optional positioning control and the two Workbench integrations. The complete
file and validation record is in `CLOSEOUT.md`; intermediate QA renders remain
local in the book's ignored build tree. No scientific/runtime behavior changed.

The author authorized publication following Phase 7's main-branch policy.
The book publication commit is `9298526e7b3b104755ee0def32455e3cb2aeab90`,
pushed to `simulation_books/origin/main`. The orchestrator
publication carries this acceptance record and the full existing Phase 8
ready-to-use prompt. Whole-book release remains NOT READY for the separately
tracked later-phase work, including the known Phase 11 original figure issues.
**STOP before Phase 8; its execution requires a later explicit instruction.**

### Phase 8: Tutorial Outputs, Scientific Plots and Tables

**Status: PASS / COMPLETE — 2026-09-26.** Author execution/resume authorization
and accepted Phases 7 and 7L are recorded. See the Phase 8 execution record
below and the physical book's `figures/phase8/VALIDATION.md`.
Figures/tables use the final Phase 7L
publication geometry. Objective: choose and integrate the most explanatory
results from the tutorials/examples associated with the chapters. Rationale:
readers need interpreted evidence, not a quota of plots.

Scope and tasks:

1. Inventory each relevant example and its chapter, source, saved outputs,
   runtime class, environment and reproducible validation command.
2. Inspect executable/saved outputs; decide whether a reader-facing result adds
   value; record **plot / table / compact textual result / none**, with rationale.
3. Regenerate selected results reproducibly; explain their meaning and limits;
   integrate and inspect the compiled pages at publication size.
4. Cover candidate LTI/nonlinear/hybrid SimulationManager trajectories,
   population/subject trajectories, Study API comparisons, FMU/Direct OM,
   dataset/result plots and multiprocessing/backend measurements.
5. Resolve the confirmed `chapters/04_simulation_engines.tex:895`
   `fig:pending_linear_batch_execution` reader-facing `\pendingfigure`.
   Select the actual batch output and explain it; do not merely hide the marker.

Editable: affected physical book chapters, book-owned figure/table sources,
   generators and provenance, and this roadmap. Existing Pyx tutorials and
   scientific implementation are read-only by default; report any necessary
   correction as a separately bounded task before expanding scope. Derived
   assets must be regenerated from their authoritative source.

Contracts/exclusions: no mandatory plot per chapter/example; no new scientific
   claims from stale outputs; no changed solver, units, metrics or runtime
   semantics. A performance table may be preferable to a plot. Record elapsed
   time, cases/s and speedup with hardware, OS, versions, backend, worker/thread
   counts, workload, seeds and timing/warm-up method; never universalize one
   machine's measurements. Keep fake-first and real-runtime evidence distinct.

Validation: canonical `inspect_notebook.py` and `check_notebook_portability.py`,
   then selected `run_notebook.py --clear-first --no-inplace` executions;
   relevant preflight and `run_external_tutorials.py` modes; canonical book
   `build.ps1 -Clean` and release attempt; compiled-PDF visual QA. Exact commands
   and output locations follow the chosen examples, not a blanket runtime run.

Acceptance: a complete decision ledger for relevant examples, reproducible
   selected outputs with interpretation/provenance, resolved linear-batch
   placeholder, readable integrated results and explicit remaining blockers.
Risk mitigation: inspect before regenerating; preserve useful tables/text and
   reject redundant figures rather than manufacturing illustrative output.

### P9-pre: User Guide and Distribution Synchronization

**Status: PASS / COMPLETE / AUTHOR APPROVED — 2026-09-28, after software PM1 PASS.**

Author decision — 2026-09-28: both P9-pre and PM1 are formally AUTHOR APPROVED.
Reviewed book commit: `2a6f532d4e134d8d520b5ee2fedba0e6346213a0`;
reviewed software commit: `11c4c07d3bb041e6530ebf569219332057eb5e91`.
The unchanged approved PDF SHA-256 is
`09c0196df7bb80bd173a8d98ca031dab36248ee0684090d2e3417679b1f3e0cc`.
Approval covers the guide, diagram, terminology, five wide figures, page-layout
corrections and bounded metrics-chapter `acc.py` correction. The architecture
table warning and architecture `acc.py` / `vdis.py` inventory remain accepted,
deferred and nonblocking. Full provenance is in
`doc/pre_metrics_distribution_book_closeout.md` and the physical book's
`pyxcybsim/figures/reports/pre-phase9/closeout.md`.
Status-only approval commits and fast-forward-only promotion (book first) are
now authorized, superseding this phase's original review-only publication
boundary. No manuscript, figure or PDF change is part of that approval record;
no later phase is authorized.
Software authority: `doc/pyxcybsim_next_product_stage_roadmap.md`. This bounded
insertion does not renumber Phases 9–12 or satisfy their readiness gates.

Objective: align the User Guide with the validated portable/installed payload
and external-project contract, and correct shared wide-figure layout.
Rationale: readers must obtain and use the product without assuming a developer
checkout, Conda or om_env; figure handling must preserve portrait PDF navigation.

Scope/tasks: user/modeler route first, developer route second; explain independent
Standard/Advanced modes; shipped reference models/experiments versus external
user sources/results; add an editable book-native installation/project diagram;
remove internal distribution labels in all reader-facing TeX; audit every shared
landscape/rotation use; rotate content without PDF page rotation or resampling
screenshots; remove only unintended figure-transition blank pages. The author
additionally requested removal of the stale `acc.py` reference in the metrics
chapter; retain its pending-implementation statement, without beginning Phase 9.

Editable: physical `simulation_books/pyxcybsim/chapters/00a_pyxcybsim_user_guide.tex`,
`chapters/12_pyxcybsim_workbench.tex`, `preamble.tex`, source-native diagram and
narrow cross-references; `chapters/08_pk_metrics.tex` for the named stale reference
only; other TeX only where the terminology/rotation audit proves it necessary;
this roadmap and book validation evidence. Read-only: `main.tex` and build policy
unless a demonstrated layout cause requires a minimal change; approved screenshots,
scientific chapters/examples and software implementation/contracts.
Derived: PDFs, auxiliary files and QA renders, regenerated through canonical tools.

Invariants: scientific values/algorithms/units/events/order/solvers/DSLs unchanged;
no new metric claim; existing captions/labels/references preserved; no global
chapter-opening/parity change; no image resampling; no PDF `/Rotate 90` on affected
pages; no book editing through the software symlink as a separate authority.

Validation: first read `.github/prompts/latex-operational-local.prompt.md`.
From the physical book directory attempt BOTH:
`powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Clean` and
`powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Clean -Release`.
Use monitored execution with 300-second review intervals. Inspect development
and release output/logs; page-by-page PDF text/image/rotation inventory plus
visual inspection of the guide, diagram, every wide figure and adjacent pages;
check blank-page classification, continuity, captions/references and materially
harmful overfull content. Search all reader-facing TeX for D1/D2 and `acc.py`.
Run `git diff --check` in each repo and record exact commands/exits/logs/PDF
hash/page count/rotation and blank-page evidence. Never claim PASS from source
inspection or build invocation alone.

Acceptance: both builds pass; modeler-first introduction and diagram are readable;
no stale user-facing internal labels; all five current shared wide figures and
their neighbors pass visual/orientation QA; unintended layout blanks removed
without changing intentional structural pages; scientific contracts preserved.
Risks: changed pagination/caption fit and multi-page landscape transitions;
mitigate through one reusable macro and iterative compiled visual QA.
Dependencies: PM1 accepted distribution contract and existing Phase 8 PASS.
Exclusions: Book Phase 9/10 execution, metrics/LLM/DB implementation, whole-book
editorial rewrite, screenshot changes and main promotion.

Ready-to-use execution prompt: Read AGENTS/copilot instructions,
action-execute-roadmap-phases, latex-operational-local, this current roadmap and
the PM1 closeout in pyxcybsim_next_product_stage_roadmap. Confirm PM1 PASS, then
execute only P9-pre using the scope and validation above. Record closeout and
leave Phase 9 NOT STARTED with its existing full prompt and code-readiness gate.
Commit/push only the two current feature branches for author review. STOP before
future software campaigns or Book Phase 9.

#### P9-pre execution closeout — 2026-09-28

Files changed in the physical book repository: User Guide chapter 00a,
Workbench chapter 12, `preamble.tex`, new TikZ
`figures/installation-project.tex`, the author-requested stale-module sentence
in chapter 08, regenerated tracked `build/book/pyxcybsim-book.pdf` and curated
`figures/reports/pre-phase9/` evidence. `main.tex` and all screenshot bytes
unchanged. The complete report is `doc/pre_metrics_distribution_book_closeout.md`
in PyxCybSim and `figures/reports/pre-phase9/closeout.md` in the physical book.

Section 2.2.1 is modeler-first: obtain portable/installed products, select an
external project, copy shipped examples before edits/output, and use either
Workbench mode. Optional tools are separate; development/om_env follows.
Figure 2.1 (PDF page 31) distinguishes runtime/reference resources, editable
project material and generated results. Removed internal distribution labels
throughout reader-facing chapter TeX and `acc.py` from the metrics chapter.
No metric functionality or Phase 9 editorial campaign was started.

The shared macro rotates the five wide figures inside ordinary portrait pages
using `sidewaysfigure[p]`, preserving the native-image width cap and captions.
Removed pdflscape transitions, manual page numbering and obsolete 8-mm lifts.
No global chapter/parity change or image resampling. The baseline's nearly
empty pre-screenshot page flows normally; a three-line guide ending caught
in first-pass visual QA was condensed before final builds.

Exact required commands, from the physical book directory:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Clean
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Clean -Release
```

Both exit **0**, through canonical monitored execution. Software log root:
`notes/agent-runs/2026-09-28/`. Final development:
`pre_metrics_book_development_refined_134426.log`; release:
`pre_metrics_book_release_134601.log`. Read-only PDF inventories/renders:
`pre_metrics_book_development_final_qa_134601.log` and
`pre_metrics_book_release_qa_134733.log`, both exit 0. Integrated source/payload,
terminology, screenshot, diff and PDF checks:
`pre_metrics_integrated_static_135030.log`, exit 0. Curated copies of build/TeX
logs and both complete page inventories are committed with the book report.

Final development PDF: **450 pages**, SHA-256
`f6beb30c7a21f0203dbd7daee16f7b3adab5bc54a81462a3729daba65afe6f8d`.
Final release PDF: **450 pages**, SHA-256
`09c0196df7bb80bd173a8d98ca031dab36248ee0684090d2e3417679b1f3e0cc`.
Every MediaBox is 432 × 648 points; every page rotation is 0, replacing the
baseline's five `/Rotate 90` pages. Wide figures: physical pages 33, 36, 432,
438, 440; printed pages 13, 16, 412, 418, 420. All 450 development/release page
renders match. All pages reviewed in contact sheets; introduction, diagram,
five wide figures and neighbors inspected at higher resolution. No fully empty
pages or unintended blank figure transitions; captions/references resolve.
No final overfull boxes or unresolved citations/references.

Remaining editorial risks: the unchanged architecture table at source line 234
still produces the pre-existing 36.67894-pt float-height warning (also in Phase 8
logs), with a sparse lead-in/table at PDF 77–78. Older proposed metric-module
inventory in the architecture chapter remains future review context, not a new
implementation claim. These do not alter the bounded Workbench layout gate.

NEXT BOOK PHASE: **Phase 9 — Metrics Chapter v1 Completion — NOT STARTED**,
still subject to its author code-readiness gate below. No renumbering of 9–12.
NEXT SOFTWARE CAMPAIGN: Metrics development — PLANNED / DEFINITION PENDING — NOT STARTED,
requiring fresh consolidation/action-plan-roadmap. The original closeout did not
promote to main; the subsequent author decision above authorizes promotion only.

### Phase 9: Metrics Chapter v1 Completion

**Status: PASS / IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING — 2026-10-05.**
Phase 8 is complete and the author explicitly approved Metrics code readiness
at PyxCybSim main `354560ec4c3a25c8880db324c6267d2063b1b5a8`
(Complete Metrics M4 code-readiness closure). M0, M0C and M1–M4 are
PASS / COMPLETE / AUTHOR APPROVED. METRICS CODE-READINESS — AUTHOR APPROVED.
SF-PK-01 was activated as book work within Phase 9, not a new software phase.
It is now IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING; it is not marked
accepted/completed on the author's behalf. The execution closeout is below.
Execution mode: `stop_after_each_phase`; no Phase 10–12 execution, staging,
commit, push or publication is authorized. Author acceptance remains pending.

The author additionally authorizes `main.tex`, the new Scientific Foundations
appendix, required bibliography and narrow scientific cross-references.
Preserve the inherited `simulation_books/cybsim/latex/cybsim_book.prj` change
under the explicit exception: initial SHA-256
`f7676e703096cb769b1af27e323347f7e96fb1fbc50455982d22a2ac4c1ba4f5`.
Book main/origin/main baseline: `a5a5924734336e8bb4d9b159e30525ccfcdb00a3`.
Both repositories were fetched and synchronized; no other initial changes.

Objective/rationale: finish `chapters/08_pk_metrics.tex` against the then-current
`core/metrics`, focused tests and scientific contracts, with examples/results
needed for v1. Its current mixture of implemented and planned material needs a
code-grounded closure, not speculative API implementation.

Tasks/scope: audit the metric-by-metric API/status table; reconcile definitions,
units, observables, exact versus sampled/semi-NCA quantities and assumptions;
select validated examples and results; resolve reader-facing provisional prose.
Editable: that chapter, its book-owned example/figure/table assets, narrowly
necessary cross-references and this roadmap. Read-only: `core/metrics`,
`core/api.py`, relevant datasets, R bridge, tests, tutorials and scientific
contract sources. No production APIs or metrics are implemented to match prose.

Validation: discovered metric tests via `run_tests.py --scope sandbox --paths
<focused-metric-tests>`; chosen notebooks through `run_notebook.py`; R/PKNCA
preflight only when used; both canonical book build forms and visual PDF QA.
Acceptance: every v1 implementation claim maps to current API/test evidence,
worked results retain units/assumptions, and the author accepts the chapter.
Risks: unfinished code or unavailable scientific sources block dependent text;
record them, do not approximate. Excludes LLM completion and runtime redesign.

### Phase 10: LLM-Assisted Workflows v1 Completion

**Current status, 2026-12-04 — PASS / COMPLETE / AUTHOR APPROVED / PUBLISHED.** The author accepted the candidate including P10-R1. See the current editorial handoff and approval record.

**Admission, 2026-12-03 — ADMITTED for editorial implementation against released 1.3.0.** The author's Phase 10 instruction selects the public release and authorizes one phase. The October gate statements below are historical. The [November L7 decision](validation/l7_rc13_code_readiness_decision.md), [1.3.0 handoff](operations/pyxcybsim_1_3_consolidation.md) and [public release record](validation/pyxcybsim_1_3_public_release.md) establish the software prerequisite. The September and October manuscript decisions stand. Scope now includes the Introduction, first practical Guide workflow, architecture, Workbench, final Assistant chapter and contradictory external/DSL passages identified in the [consolidation audit and closeout](validation/book_phase10_editorial.md). The physical manuscript belongs to simulation_books. Author acceptance of this candidate is a separate decision.

**Status: PLANNED — NOT STARTED — AUTHOR CODE-READINESS CONFIRMATION REQUIRED.**
Depends on Phase 9 and explicit future author confirmation that relevant
LLM/tooling code is ready; this roadmap is not that confirmation.

Software prerequisite authority (2026-10-05):
[PyxCybSim LLM V1 roadmap, exact code-readiness gate](pyxcybsim_llm_v1_roadmap.md#11-validation-strategy-and-exact-llm-code-readiness-gate).
That document solely owns LLM software phases, contracts and qualification.
Its consolidation and **PLANNING-R1 are PASS / COMPLETE / AUTHOR APPROVED**
(2026-10-05), following independent focal review PASS; **PLANNING-R2 NOT REQUIRED**.
L0 is **READY FOR SEPARATE AUTHOR AUTHORIZATION / NOT STARTED**;
L0–L7 remain **PLANNED / NOT STARTED / NOT AUTHORIZED**, and
**LLM CODE-READINESS is NOT SATISFIED**. That gate now requires exact-artifact
licensing/distribution closure, D1 portable and D2 installed LLM acceptance,
payload equivalence and user-state lifecycle evidence; checkout tests alone
cannot satisfy it. Book Phase 10 remains **BLOCKED / NOT STARTED**.
Planning acceptance is not code readiness. This book roadmap retains sole
editorial authority and requires separate author authorization after
`LLM CODE-READINESS — AUTHOR APPROVED`. No book work is started by that plan.

Objective/rationale: finish `chapters/13_llm_support.tex` against then-current
`core/llm`, Workbench assistance, prompt system and operational layer, so readers
can distinguish usable assistance from seed infrastructure and future ideas.

Tasks/scope: audit provider/tool availability and assistance entry points;
document artifact/validation boundaries; validate concise workflows; clearly
label **implemented assistance / experimental or seed functionality / future
AI-model integration**. Editable: the chapter, its book-owned evidence/assets,
narrow cross-references and this roadmap. Read-only: `core/llm`, GUI assistance
services/widgets/tests, `.github/prompts/` and operational documentation.

Contracts/exclusions: assistance does not supply scientific truth, silently
execute code or become a simulation model; no speculative APIs, provider
integration, prompt-system rewrite or new AI component implementation.
Validation: static action/prompt/API audit; focused assistance tests through
`run_tests.py`; `preflight_runtime.py llm` before any relevant real-provider
scope, with skips explicit; both book build forms and visual PDF QA.
Acceptance: all current claims have implementation evidence, experimental and
future statements remain unambiguous, workflows reproducible, author accepted.
Risk mitigation: record unavailable providers separately from product defects;
never infer provider maturity from a successful smoke test.

### P11-pre — Spanish Edition and Bilingual Editorial Consolidation

**A/B author approved. C/D implemented and validated. E technically complete, author acceptance pending.** The accepted English manuscript remains the initial scientific authority. The modeler’s route, terminology, independent Spanish layout and localized diagrams are explicit author requirements.

| Work package | Deliverable and gate |
|---|---|
| A. Editorial architecture and terminology | Propose independently editable language sources, shared scientific resources, build conventions, a bilingual glossary and a lightweight equivalence record. Avoid paragraph-by-paragraph language switches. |
| B. Representative pilot | Translate introductory prose, mathematical foundations, a computational example and Assistant guidance. Obtain the author's review of scientific Castilian Spanish, terminology and style before starting the complete translation. |
| C. Complete manuscript | Translate headings, narrative, notation descriptions, tables and captions into natural scientific Spanish. Preserve equations, assumptions, derivations, quantities, units, executable code, declarative syntax, APIs, identifiers, paths and cross-references. |
| D. Localization and builds | Localize reader-facing graphical labels, tables and LaTeX elements. Retain genuine UI labels needed for navigation. Share data, examples, mathematics, figure generators, original captures, bibliography and validation evidence where appropriate. Bind localized derivatives to their originals. Build each edition with independent pagination. |
| E. Equivalence and acceptance | Map chapters, sections, labels, equations, figures and examples. Reconcile numerical and methodological evidence, render both PDFs and record deviations, language-specific pagination and explicit author acceptance. |

After acceptance, either edition may originate a correction. Apply scientific and editorial changes to both maintained editions and record the corresponding revisions, checks and any temporary discrepancy through resolution.

#### A/B evidence and author gate

The book candidate branches from the published English tree. The roadmap candidate branches from `PyxCybSim@5711351b8b6dcf2e3c3c426016024ac66d5f4332`. Both are local branches named `codex/p11-pre-ab`. In the book, `pyxcybsim/editorial/README.md`, `glossary.md`, `correspondence.tsv` and `pilot-review.md` specify the working conventions, paired source blobs, coverage and open issues. The review PDF is `pyxcybsim/build/es-pilot/pyxcybsim-piloto-es.pdf`, SHA-256 `80dc2c1882bb2634ce7d07cec8c16cd84157090025434c92f8c7478bd63f6a1e`.

The canonical clean pilot build and the default English Release build in a disposable input tree both exited 0. Requesting Release for the incomplete Spanish pilot exited 1 at the explicit guard. All three P10-R1 screenshots verified as current and author approved. The two native PK listings reproduced the accepted structural and sampled results. Source checks covered 15 displayed equations, the notation table, references and UI literals. All 22 pilot pages were rendered, with 29 valid internal PDF link destinations. Commands, exits, log names, visual findings and the three wording questions are in the book's review record. The original Phase 11 repairs below remain open.

#### C/D/E campaign authorized on 2026-12-04

Use the approved pilot as a style reference and the current paired Git blobs as the synchronization baseline. For C, translate one coherent chapter or pair at a time. Chapter numbers refer to the accepted book's table of contents, not its zero-based source filenames.

| Batch | Material | Batch-specific verification |
|---|---|---|
| C1 | Complete front matter and notation, carry the reviewed Introduction forward, translate Ch. 2 (first project) | Compare every symbol and unit, follow saved declaration → run → export, check UI labels and replace pilot-only EN references where destinations exist. |
| C2 | Chs. 3–4, mathematical foundations and architecture | Inventory definitions, propositions, equation labels, state dimensions and matrix orientation. Check shared diagram identities and read the complete derivations. |
| C3 | Chs. 5–6, model construction and simulation engines | Compare model and experiment identifiers, numerical coordinates, integration steps, solver choices, ZOH and jump side. Replay authoritative listings when their inputs change. |
| C4 | Chs. 7–9, parameter studies, dosing, datasets and study API | Track seed, cohort, arm, dose, time grids, output columns, units and export semantics from the same fixtures through examples. |
| C5 | Ch. 10 and scientific Appendix A together | Pair each reported quantity with its assumptions, route, observable, denominator, units and horizon. Check analytical and sampled examples, regional visit accounting and terminal-mode qualifications. |
| C6 | Chs. 11–13, R/PKNCA, Modelica/FMU and experiment DSL | Reuse the same exports, declarations and evidence. Identify static, fake-first and real external evidence for each example, preserving runtime boundaries. |
| C7 | Chs. 14–15, Workbench and Assistant | Walk the printed control names against genuine captures, separate prepared and executed operations, verify example IDs and cross-chapter links. Complete only the missing Spanish material in reviewed pilot spans. |

For each batch save its English and Spanish path, span, paired revision/blobs and status, glossary additions or exceptions, labels/figure/example IDs, validation commands and outputs, and open questions with an owner. Build the batch in an independently paginated Spanish development composition. Inspect every changed page, its neighbours and changed references. Carry unresolved discrepancies to the next review with an explicit status. C closes when every item in the published chapter/appendix/front-matter inventory has a translated counterpart and the author has the batch records.

**D — localization and complete builds.** Inventory every language-bearing figure and table. Establish the editable generator and data identity before generating a derivative, and record language strings, output hash, dimensions and print size. Preserve immutable acquisitions and apply current fingerprint-based decisions. Complete the Spanish master and its independent guarded Release target. Run clean development and Release for both editions, inspect captions, contents, bibliography, destinations, layout and outstanding graphics work. Compare both PDFs with their own recorded sizes and digests.

**E — equivalence and bilingual acceptance.** Reconcile each paired chapter and appendix with the final shared resource revisions. Verify equation/figure/example correspondence, check changed scientific statements against producers and qualifications, resolve outstanding editorial decisions bilaterally, and render both exact review copies. Obtain separate author acceptance of those two hashes and the proposed two-way maintenance policy. Phase 11 subsequently requires both editions and the four historic figure repairs. Phase 12 requires both accepted editions and reproducible closure. Both require separate authorization.

#### Complete candidate submitted for author review on 2026-12-04

The local book candidate is simulation_books at 45a1f4d8c59ea799e222214db8c7ab6bd26a8269 on codex/p11-pre-ab. Its complete review report is pyxcybsim/editorial/informe-final.md. The published English reference is the 467-page PDF of 7,672,415 bytes with SHA-256 0fef116d785a15a03140469c1874e856f3fee88297d47eaee10b8aa2f18e997e. The complete Castilian candidate is pyxcybsim/build/es/pyxcybsim-libro-es.pdf, 498 pages, 7,719,713 bytes, SHA-256 0a48acac32a03ecf78e49840f9403019d936bef0809c937a8e9c502a3a16cf18. Its independent LaTeX master is pyxcybsim/main-es.tex.

Clean Development and Release builds passed for both languages. The two English rebuilds match the published reference for page text, rendered images, boxes, rotation and annotation counts. The same comparisons agree across the complete Spanish builds. Both books retain 10 pt, two-sided 6 × 9 in composition. All five page boxes were checked on every page and every page has zero rotation. In Spanish, physical page 22 is the structural verso before the main matter. Page 484 is the scientific part title. The complete visual record identifies all 498 pages and includes enlarged figures and tables.

The audit paired 17 source units and 739 sections, inspected 221 displayed mathematical blocks, matched 419 source listings in sequence and verified the numbering and destinations of 261 semantic labels. The figure register identifies 30 figures and three subfigures, including eight original screenshots. Five historic Workbench manifests remain environment-sensitive on recreation. Their source and publication bytes, decoded pixels and author decisions were verified. See the candidate's editorial/cobertura.md, figuras.tsv, reconciliacion.md and evidencia/verificacion.zip for scientific and visual findings, source identities and check outcomes.

**Handoff after the author's decision.** Record the decision against the two exact PDF identities. If the author requests changes, identify the affected sources in the bilingual correspondence register, rebuild the affected edition and submit its new identity. After explicit bilingual acceptance and separate authorization for Phase 11, use R01–R18 as the starting register. Cover the dosing equation between boluses, positivity hypotheses, derivative versus transition map, compartmental diagonal sign and all subsequent findings. Audit both editions for the modeler and developer routes, the ready-to-use distributed products, Standard/Advanced modes and disclosure of environment-dependent operations. Retain all four historic figure repairs, check floats and portrait pages, and reconcile corrections in both languages. Phase 12 remains a separate reproducible release closure for both accepted editions.

### Phase 11: Whole-Book Editorial and Visual Review

**Status: PLANNED — NOT STARTED.** Depends on accepted Phases 7–10, accepted P11-pre and separate authorization. Review every reader-facing page in both maintained editions. Verify the four repairs below in both PDFs, cross-language scientific and editorial correspondence, localized figures and independent layout. Record findings by language, resolve discrepancies and obtain the author's approval of both complete editions.
The Phase 11 handoff also requires both language editions to resolve every bilingual reconciliation finding, including the three existing wording questions. Distinguish modeler and developer instructions from Standard and Advanced modes. Explain the ready-to-use products and their bundled runtime. Remove internal campaign nomenclature from reader-facing text. Inspect float-induced blank pages, retain portrait PDF pages with zero rotation, and reconcile scientific and editorial improvements in both languages before closure.

Objective/rationale: a genuine whole-book review of all reader-facing material,
broader than completed Phase 5's limited cross-chapter polish.

Scope/tasks: terminology, repetition, inconsistencies, references/citations,
captions, tables, equations/layout, screenshots, generated scientific plots,
imported figures, TikZ, floats and actual publication-size readability. Inspect
the compiled PDF page by page; source-only inspection is insufficient. Review
every figure for technical correctness, source/provenance correctness,
publication-size readability and editorial necessity.

Mandatory baseline repairs (verify fresh numbering and source identity first):

| Author identifier | Current saved-build mapping; source candidate | Required repair |
|---|---|---|
| Figure 1.1 | `fig:pkmetrics_workflow`, introduction; `figures/pkmetrics_workflow.png`, with SVG and `pkmetrics_workflow_figure.tex` candidates | Remove multiple overlaps; establish which editable source produces the intended asset before regenerating. |
| Figure 3.1 | `f:cmpConnStability`, mathematical foundations; `figures/cmp_conn_stability.svg` -> PNG | Increase font size. |
| Figure 4.1 | `f:pkmetricsArchitecture`, software architecture; `figures/pkmetrics_architecture.svg` -> PNG | Substantially improve font size and publication-size legibility. |
| Figure 7.2 | `fig:generate_cases_flow`, `chapters/05_parametric_and_mc_studies.tex`, inline TikZ using `\scriptsize` | Moderately increase fonts; rebalance geometry as needed. |

These identities come from current sources and existing `build/book/pyxcybsim-book.aux`,
not a fresh visual approval. Recheck the compiled PDF before editing; added text
and figures can change numbering. Search all other figures for comparable defects.

Editable: physical book chapters and canonical editable figure sources,
necessary layout/macros/preamble and this roadmap. Read-only: technical source
contracts, immutable RAWs, accepted evidence. Regenerate derived PNG/PDF assets;
never manually patch them when TikZ/SVG/generator/notebook sources exist.

Validation: both canonical book build forms, current figure verify/author review
for Workbench images, checks of references and labels, and compiled-PDF visual
QA at intended print size. Acceptance: all four baseline repairs verified,
every figure audited against the four criteria, no reader-facing placeholders,
and whole-book editorial review explicitly accepted. Excludes new scientific
features and Preface creation. Risks: source ambiguity requires provenance
resolution; figure changes invalidate affected evidence/approvals as applicable.

### Phase 12: Version 1 Release Closure

**Status: PASS / COMPLETE / AUTHOR APPROVED / PUBLISHED.**
The editorial roadmap is complete and the bilingual maintenance baseline is established. See the
[technical verification](#2026-12-09--phase-12-technical-release-closure) and
[final acceptance and publication](#2026-12-09--version-1-final-author-acceptance-and-publication).

Closure covers both maintained editions. Freeze the shared scientific inputs and both sets of localized sources. Run the canonical clean development and Release targets for each edition, preserving guards. Check both rendered PDFs, figure approvals, equivalence and synchronization records. Record separate page counts, sizes and SHA-256 digests, tool versions, logs and explicit author acceptance of both reproducible releases.

Objective/rationale: establish a reproducible final v1 artifact and acceptance
record, distinct from readiness to start chapter work.

Scope/tasks: freeze repository heads and source/figure identities; check every
reader-facing placeholder and reference/citation; verify every used Phase 7
Workbench figure has current technical validation and explicit author approval;
confirm accepted final editorial review; run from physical
`simulation_books/pyxcybsim/`:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Clean
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Clean -Release
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Clean -Target es
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Clean -Target es -Release
```

Perform final visual PDF QA after these builds. Retain command/exit/log/tool
versions and final PDF provenance. Editable: release/closure records, this
roadmap and builder-generated outputs; reopen a source defect only as an
explicit bounded correction with relevant revalidation. Source chapters,
figure authorities and `build.ps1` are otherwise read-only closure inputs.

Acceptance: all four commands exit 0; no placeholders or unresolved references or
citations; all required figures readable/current; all used Phase 7 Workbench
images technically current and author approved; final editorial acceptance and
visual QA recorded. No silent weakening of `build.ps1`, bypassed guards or
false PASS for a skipped runtime/build. Excludes distribution publication,
software feature work and Preface. Risk mitigation: any failed gate keeps v1
open and names its owning source/phase; never redefine success to close it.

### Deferred, Non-Blocking Preface

The Preface is intentionally deferred and is not a blocker for this first
version. Do not create an empty or placeholder Preface to reserve a slot.
When the author adds it later, place it naturally in frontmatter, outside the
numbered mainmatter. It is not a thirteenth mandatory release phase.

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

Next gated execution phase (not authorized by Phase 8 completion):

```text
Phase 9: Metrics Chapter v1 Completion — NOT STARTED
AUTHOR CODE-READINESS CONFIRMATION REQUIRED
```

All pre-GUI phases and Operational Readiness are complete. P7R-A, P7R-B and
P7R-C are PASS: the author approved the validated screenshot pilot/contract,
and the canonical build/release interface is established. The detailed Phase 7
plan and original F2–F5 images are AUTHOR APPROVED; Phase 7 is PASS / COMPLETE. The
historically named Phase 7 prompt below is retained as its execution record,
not a request to repeat completed work. The roadmap continues through Phases
7L then 8–12. Phase 7L and its revised publication targets are accepted;
Phase 8 is now PASS / COMPLETE. Its full prompt is retained below as the
executed definition. Do not repeat completed phases or begin Phase 9 without
the author's code-readiness confirmation and execution authorization.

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

The heading preserves the identifier cited by the author. Its plan-review gate
was satisfied by explicit author approval on 2026-09-25. This is now an archived
execution prompt: Phase 7 and the separate image-approval gate are complete.
Do not repeat planning, P7R or completed validation without a fresh reason.

````text
ROADMAP_EXECUTION_MODE = stop_after_each_phase

Read and follow:
- AGENTS.md
- .github/copilot-instructions.md
- .github/prompts/action-execute-roadmap-phases.prompt.md
- .github/prompts/latex-operational-local.prompt.md
- .github/prompts/flow-sim-modelica.prompt.md
- doc/docsource_extension_external_layer.md
- doc/pyxcybsim_book_figure_operations.md
- The live simulation_books/pyxcybsim/README.md and build.ps1

Task:
Execute Phase 7 only from doc/docsource_extension_external_layer.md:
User Guide and Workbench Chapters After GUI.

Execution gate:
P7R-A/B/C are PASS; the detailed Phase 7 implementation plan is AUTHOR APPROVED.
Implementation and final closeout completed on 2026-09-25. This retained prompt
records the approved scope; it does not reopen Phase 7. Approval of an
implementation plan does not approve new screenshot derivatives; the separate
F2–F5 approval was obtained and recorded for this completed campaign.
Execute the approved detailed plan recorded below; do not expand to Phase 8.
Re-read live repository evidence and figure freshness;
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
- Teach Standard as the normal guided DSL-first workflow and Advanced as an
  explicit Python-layer workflow. Use the selected native-model/manager,
  study/runner, CybSim FMU, CybSim Direct OM and downstream dataset/metric/plot
  examples in the detailed plan. DSLs are optional for direct Python usage.
  Distinguish core.api exports from specialized imports; never suggest every
  layer is re-exported. Use concise examples and cross-references, not a second
  architecture chapter.
- State current GUI limits: external Execute Experiment is blocked; longer
  Python work goes outside the five-second Run Selection action; D1/D2 do not
  ship Jupyter. Standard external declarations lead to an explicit external
  runner contract; they do not execute external simulations inside the GUI.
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
- Phase 7 acceptance separately from whole-book release readiness;
- Phase 8 as the next phase, with its complete next execution prompt written
  into this roadmap; Phases 9/10 retain author code-readiness gates.
STOP. Do not automatically continue to Phase 8 or close the roadmap at Phase 7.
````

## Detailed Phase 7 Implementation Plan — Author Approved

Date: 2026-09-25. The following P7.1–P7.8 text preserves the approved planning
baseline, including its original prospective wording and stop record. The
author subsequently authorized execution; current results are recorded below.
This baseline itself is a planning deliverable, not execution evidence.
Classification: Stage A documentation/roadmap maintenance; Stage B read-only
implementation planning. Primary layer: book/operational documentation.
Scientific layers supply read-only evidence. `action-plan-roadmap` governs
planning; `flow-sim-modelica` narrows external examples; the phase executor is
reserved for the later approved implementation. No knowledge bundles were used.

### P7.1 Live Baseline and Current-State Audit

Both repositories were clean on `main`, fetched from origin and matched
`origin/main`; no pull/merge was necessary:

| Repository | Head used | Physical location |
|---|---|---|
| `mpradovelasco/PyxCybSim` | `22829f07df99ccfe8f2094874f306d8d59498332` | `C:/DesarrolloyDatos/Areas/ProyectosNoFinanciados/SciSimulationIDE/PyxCybSim` |
| `mpradovelasco/simulation_books` | `5fd86c2fddc3b9d1718a237fa0057d426f84c815` | `C:/DESARROLLOYDATOS/Areas/PublicacionesYCharlas/Libros/Simulation` |

The latter's physical `pyxcybsim/` is the manuscript/build/figure authority.
Pyx's `book/` is a symlink to it. Fetch again before approved execution; inspect
relevant changes without repeating closed readiness campaigns absent regression.

**Manuscript audit.** `main.tex` already includes both target chapters. Preserve
their positions and existing chapter/section labels where the concept survives.
File stems are stable ownership identifiers, not current printed chapter numbers:
the early guide is numbered 2, Metrics 10, external integration 12, the experiment
DSL 13, Workbench 14 and LLM 15 in the current include sequence. Use `\ref`,
not new hard-coded chapter numbers, in manuscript cross-references.

| File | Current content and consequence |
|---|---|
| `00a_pyxcybsim_user_guide.tex` | Explicit future-GUI skeleton; seven sections: Purpose and Reader Path; Planned Environment Walkthrough; First Internal Simulation Workflow; Datasets, Metrics, and Reports; External Model Workflows; Workbench Preview; Completion Checklist. No worked GUI instructions, code listings or integrated Workbench figures. Replace prospective prose/checklist with usable reader guidance. |
| `12_pyxcybsim_workbench.tex` | Explicit future-GUI skeleton; five sections: Purpose and Scope; Planned User Workflows; Relationship to Command-Line Tooling; Relationship to External Model Integration; Future Architecture Notes. No implemented mode/action reference or captures. Replace future claims, retaining operational ownership. |
| `08_pk_metrics.tex` | Substantial definitions, exact structural and sampled/semi-NCA metrics, worked API snippets and summary table. MRT standalone, accumulation and bioavailability completion are explicitly deferred in its prose. Audit against future code in Phase 9; do not infer those APIs are ready today. |
| `13_llm_support.tex` | Substantial operational boundaries, seed `core.llm`, model/spec/notebook assistance, maintenance and future AI-model sections. Phase 10 reconciles it with then-current code and Workbench assistance. |
| `10_modelica_integration.tex`, `11_experimentspec_dsl.tex` | Already substantial direct-runtime/wrapper and external-DSL chapters, including real and fake-first tutorial routes. Reuse references rather than copying their contracts or grammar. |
| `04_simulation_engines.tex` | Line 895 still calls `\pendingfigure{fig:pending_linear_batch_execution}`. Phase 8 owns its resolution. Existing build metadata numbers it 6.3; the author's “Chapter 4” identifies the source file, not today's printed number. |

**Implemented GUI behavior.** Authority is the current `modes.py`,
`actions.py`, `main_window.py`, `services/action_policy.py`, execution,
generation, source-status and notebook services, plus their focused tests.

| Concern | Standard | Advanced / shared boundary |
|---|---|---|
| Entry | Default on a fresh configuration; declarative focus | Status-bar mode selector; saved per Windows user; no mode CLI flag |
| Tree | `experiments`, `models/models_py`, `.pyxcybsim` | Adds `core`, `models`, `scripts`, `tools`; Show All is a separate filter action |
| Model | New Model Spec; Validate; Lower; Generate Python Model | Same contracts; Open Generated Module reports the path, it does not itself open the module |
| Experiment | New Experiment Spec; Validate; Bind/Lower; internal Execute; Generate Runner/Notebook | Same saved-source operations; active workspace document, not arbitrary tree selection, supplies the action target |
| Generation | No overwrite; writes next to source; installation output refused | Calls shipped generation packages in every route; checkout scripts are thin CLIs |
| Source ownership | Specifications editable; generated/protected outputs read-only | Generated originals remain read-only; Detach creates an independently owned `__detached` copy |
| Python | Execution disabled; unclassified Python inspect-only | Editable Python, Run Selection (selection or whole file) in a subprocess using `sys.executable`; five-second timeout |
| Notebooks | Inspection/saved-output reading; execution controls disabled | Editable notebooks use Jupyter cell execution, preferred kernels `om_env`, then `python3`; Run All/Below/Above, cell/selected, restart/interrupt/clear/capture/split. Generated notebooks require a detached copy for editing/execution. |
| Results | Monitor Overview/Datasets/Metrics/Summaries/Plots/Provenance; in memory until Save Artifacts | Notebook captures add Notebook Outputs/Plots; tables display at most 500 rows; Save Artifacts writes tables/images/manifest |
| External | External specifications can be checked and scaffolded; Execute is blocked | External preflight dialog is implemented, on demand/background/cached; Refresh reprobes. Other External artifact/OMEdit menu actions are disabled. A probe is not a simulation. |
| Deferred UI | No Open Project dialog; launch with `--project-root` | Builder exposes Open Builder JSON, other menu entries inactive; Tools panel is a placeholder. Do not describe roadmap targets as available UI. |

`tests/gui/test_workbench_execution_service.py` explicitly rejects external
sources before internal execution. `test_workbench_detach_mode_policy.py`
pins mode switching and generated-file protection; `test_workbench_info_service.py`
pins help/action truthfulness and distribution limits. Historical future wording
in the GUI/operational roadmaps does not override these implementation records.

**Help inventory.** All 14 topics in
`gui/pyxcybsim_workbench/resources/help/index.json` matter: `start-here`,
`launch`, `project-layout`, `standard-workflow`, `modelspec`, `experimentspec`,
`internal-simulation`, `monitor`, `advanced-workflow`, `notebooks-scripts`,
`external-modelica-fmu`, `r-pknca`, `diagnostics-logs`, `command-reference`.
Use their action identifiers and actual labels. Packaged help is primary usage
help; the optional local book outline is only an appendix. The help command
table maps operations to equivalent services; it does not imply the GUI invokes
each CLI. In particular, interactive notebook execution uses a live kernel;
`run_notebook.py` is the separate saved-file reproducibility check.

**Launch/distribution.** Developer: `om_env`, editable install and
`pyxcybsim-workbench --project-root <existing-folder>`. D1: portable
`PyxCybSim-Workbench.cmd`; D2: installer/Start Menu or launcher with explicit
project root. The Start Menu working directory is the installation, not a user
project; no GUI project picker exists. Explicit `--project-root` marks an
existing external project without overwriting config. Generation and model
binding work on all routes; owning-project lookup uses the nearest config or
`pyproject.toml`, with collisions rejected rather than shadowed.

D1/D2 ship Python, Qt, OMPython/FMPy and FMU payloads; they do not ship Jupyter,
OpenModelica itself, R/PKNCA, rpy2 or LLM providers. A Python bridge's presence
does not establish toolchain availability. Existing FMU execution does not
require OpenModelica. R detection does not establish PKNCA computation readiness.
The built-in CombiTimeTable smoke wrapper is checkout-only; a distributed
real input-trajectory route needs the documented explicit package/working
directory/driver contract. Do not generalize that single registered wrapper.

**API surfaces.** `core/api.py` explicitly calls itself the first stable facade.
It exports model/system types; SimSpec/Job/Result families; RunnerSpec,
run_cases/run_plan; StudyPlan/RegimenSpec/ArmSpec/ExecutionPolicy/run_study;
selected events, dataset/export helpers and metrics. It does **not** export
SimulationManager or any `core.models_mo` symbols. Demonstrate
`core.scenarios.engines.simulation_manager.SimulationManager` explicitly
(the engines package also exposes it), and `models.models_py.straubeLTI.make_model`
as a concrete hand-written model factory. External request/backend/adapter,
case/batch, bridge and generic-metric APIs come from their exact specialized
modules. Do not promote underscore helpers copied from advanced notebook cells
into a recommended API or claim all module-local names have facade stability.

**Tutorial inventory.** The live tree contains native model-building notebooks
(`BuildingLTIStraube`, `BuildingNonLinStraube`), the three SimulationManager
notebooks, `Sweep_Runners`, `Hybrid_studyAPI`, `Hybrid_dataset`, two baseline
notebooks; `specchap/01`–`06` DSL examples; FMU inspection/control/workflow and
roundtrip examples; Direct OM scalar, table and analytic/reviewed wrapper demos;
`ryu2022/` and `bicmpk/` declarative real drivers; and two explicitly named
`fake_first/` tutorials. The Phase 7 selection below is deliberately small.
Serial/joblib timing, throughput and speedup code exists in
`SimulationManager_LinModel` and `Hybrid_studyAPI`; evaluating its book results
belongs to Phase 8. No saved timing is treated as a universal performance fact.

### P7.2 Proposed Chapter Structure

**Early User Guide — perform a first session, then choose a route.**

1. **Purpose and reader path** (`sec:userGuidePurpose`). Subsections: one
   framework/two workflows; a compact Standard/Advanced choice table and
   references to the technical chapters. State immediately that DSLs are optional.
2. **Environment and first project** (`sec:userGuideEnvironment`). Subsections:
   developer/D1/D2 route table; explicit project-root launch; window orientation,
   saved source and help. Integrate the approved P7R validation pilot here.
3. **First Standard internal experiment** (`sec:userGuideFirstSimulation`).
   Subsections: model create/open/validate/lower/generate; experiment
   validate/bind/execute; inspect the result. Use the two-compartment tutorial
   source below, not a new scientific model.
4. **Datasets, metrics and saved artifacts**
   (`sec:userGuideDatasetsMetricsReports`). Subsections: table/plot/provenance;
   explicit Save Artifacts and manifest. A small real Monitor capture supports
   navigation; explanations of metric mathematics stay in the metrics chapter.
5. **First direct-Python alternative** (new section/label).
   Subsections: E1 native model + manager, short complete code; open an editable
   notebook/script in Advanced or run outside the GUI. Link the four further
   direct-Python examples to the detailed Workbench chapter.
6. **External models: choose FMU or Direct OM** (`sec:userGuideExternalModels`).
   Subsections: Standard declaration/scaffold/handoff; Advanced direct APIs and
   optional runtime availability. Show the two explicit pipeline diagrams as
   text; refer to the external integration and experiment-DSL chapters.
7. **Continue and diagnose** (`sec:userGuideWorkbenchPreview`). Subsections:
   where diagnostics/logs live; help and canonical developer validation;
   references to the detailed Workbench chapter. Replace the development
   “Completion Checklist” with a short reader checkpoint, retaining its label
   only if useful for existing references.

**Detailed Workbench chapter — actions, ownership and Python access.**

1. **Purpose and scope** (`sec:workbenchPurpose`): UI/viewmodels/services over
   existing scientific APIs; source of truth versus runtime state.
2. **Projects, window and modes**: explicit project-root/config resolution;
   Model/Experiment/Monitor and feedback areas; Standard/Advanced action matrix;
   help navigation and genuinely unavailable controls.
3. **Standard model and experiment workflow** (`sec:workbenchUserWorkflows`):
   saved-file/active-document targeting; validation versus lowering versus
   generation versus execution; no-overwrite, stale generation and source links.
   Reference the User Guide walkthrough instead of repeating it.
4. **Advanced: direct Python layers**: E1 manager recap/link; E2 Study API and
   runner policy; E3 CybSim FMU; E4 CybSim Direct OM; E5 downstream bridge and
   metrics/plot. Each box states purpose, imports, authoritative source,
   invocation, result type and technical-chapter reference.
5. **Scripts, notebooks and artifact ownership**: five-second snippets versus
   longer terminal/kernel work; external editor; generated/detached lifecycle;
   kernel availability, save and saved-file validation; capture versus evidence.
6. **Monitor and reproducible outputs**: tables/plots/provenance, display limits,
   explicit export, notebooks' captured outputs and manifests.
7. **External runtimes and distributions** (`sec:workbenchExternalIntegration`):
   D1/D2 capability table; real preflight states; external execution boundary;
   Chapter 10/11 references and wrapper limitations.
8. **GUI actions as reproducible operations** (`sec:workbenchTooling`): compact
   GUI -> service/API -> developer wrapper/CLI -> result table. Explicitly mark
   UI-only actions and unequal export coverage.
9. **Architecture, diagnostics and limits** (`sec:workbenchArchitectureNotes`):
   one short ownership map, failure categories and log locations; distinguish
   current behavior from future Builder/Tools/LLM/database ambitions. Link LLM
   assistance context without attempting Phase 10 completion.

No derivation, DSL grammar, solver algorithm, full API catalogue, external
wrapper tutorial or repeated architecture chapter is added to these outlines.

### P7.3 Teaching Model and Selected Examples

For the Standard worked path, use
`models/models_py/two_comp_depot.modelspec` for model inspection/generation,
and `experiments/tutorial/specchap/01_lti_fixed_dose_datasets.experimentspec`
for the first executable experiment (IV/DEPOT, two dose values, datasets and
AUC/Cmax/Tmax). The initial run binds its existing shipped model. For a separate
generation demonstration, use a project-owned copy with a unique MODEL/module
name such as `p7_lab_depot`, changing identifiers only, and update the matching
MODEL reference explicitly. Do not put a same-named project model in front of
the shipped `two_comp_depot`; current binding correctly rejects that ambiguity.

| Reader operation | Standard / declaration route | Related Advanced / Python route |
|---|---|---|
| Model definition | `.modelspec` -> GUI validate/lower/generate | Native `make_model()` factory; direct model objects need no model DSL |
| One simulation | Internal `.experimentspec` -> Execute | E1 `SimulationManager` + `SimSpec` -> `SimResult` |
| Study | `.experimentspec` study/regimens/execution -> lowering | E2 Python `StudyPlan` + `RunnerSpec` -> `run_study`; same layered architecture, not a claim of identical example parameters |
| External run | External `.experimentspec` -> scaffold + explicit injected/real driver outside GUI | E3/E4 direct external APIs, with no experiment DSL |
| Results | Declared datasets/metrics -> Monitor -> Save Artifacts | E5 explicit bridge/metric objects and plot/export calls |
| Notebook/script | Generated runner/notebook is a protected derivative | User-owned direct notebook/script, or a deliberately detached copy; saving validates neither |

Proposed examples (all source paths below are Pyx-relative; no example executed
in this planning task):

| ID / purpose | Exact existing source and API | Layer / location / presentation | Validation after approval |
|---|---|---|---|
| **E1 Native model, no DSL** | `SimulationManager_LinModel.ipynb`, cells 3, 6, 8–9; `models.models_py.straubeLTI.make_model`; `core.api.SimSpec`, `ureg`; specialized `SimulationManager.run_one` | Hand-written native model -> manager -> result. User Guide short complete listing, Workbench cross-reference and Advanced notebook capture. Preserve extended state order, 150 mg depot, 0–30 day grid, ZOH and 0.05 day step from source; use a manager context for cleanup. Do not copy private helper imports. | Full saved tutorial via V2; short book-owned excerpt also executed via V3. Check shape, finite outputs and returned units; no invented numeric target. |
| **E2 Python study and runner** | `Hybrid_studyAPI.ipynb`, basic hierarchy setup and cells 8/13; `models.models_py.straubeNL.make_model_hybrid`; facade `StudyPlan`, `RegimenSpec`, `ArmSpec`, `ExecutionPolicy`, `RunnerSpec`, `cohort`, `subjects`, `arms`, `run_study`, `SplitSpec` | Explicit Python orchestration, not `.experimentspec`. Workbench concise invocation/outcome inspection box; full setup stays in existing notebook. Clearly name omitted setup and notebook helpers; do not present a context fragment as standalone code. Refer to Study/sweep chapters for compilation/grouping. | V2 on the complete saved notebook; inspect success/failure cases and seed/regimen metadata. No Phase 7 benchmark figure. |
| **E3 CybSim through FMU** | `external_openmodelica_fmu_control_tutorial.ipynb`, section 7/cell 18; `core.models_mo.fmu_runtime.FMUSimulationRequest`, `FMPyRuntimeBackend`; `external_adapter.DefaultExternalResultAdapter.from_fmu_result`, `ExternalSimulationSpec` | Workbench direct-Python FMU box; User Guide route pointer. Pin `models/models_mo/fmu/Ryu2022/CybSim_UseCases_Papers_PBPK_frmRyu2022_fullMod.fmu`, never “first available FMU”. XML inspected in planning identifies FMI 2.0 and `CybSim.UseCases.Papers.PBPK.frmRyu2022.fullMod`; `Arterial.m[lvchems.ALFNIL]` exists. Native adapter -> `ExternalSimulationOutcome`; no `.experimentspec`. | V4 FMPy preflight, source notebook run and explicit short book-owned script with assertion of real backend success. Record FMU hash/interface/output metadata. The `ryu2022/` declarative real driver is a related Standard comparison, not the evidence of DSL-free execution. |
| **E4 CybSim through Direct OM** | `direct_om_bicmpk_dose_override_demo.py`/`.ipynb`; `build_cases`, `run_demo`; `core.models_mo.om_external_runner.OMExternalCaseSpec`, `OMExternalExecutionPolicy`, `run_om_external_batch`; `om_runtime.OMDirectRuntimeBackend`, `OMVariableRequest` | Workbench short case/batch excerpt and script/notebook invocation. `CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK`, explicit CybSim path and per-case work directories. `desk.Dose.m` scalar overrides 1.0/0.5, not assignment to input `desk.Dose.miV`; not a table-input demo. Outputs are `ExternalSimulationOutcome` objects. | V4 direct demo under monitored runner and focused real-smoke test; inspect RESULT and runtime evidence, not exit 0 alone. Preserve requested `central.c[chemicals.MD]` versus legacy `central.c[lvchems.MD]` fallback provenance. |
| **E5 Outcome -> dataset -> metric/plot** | `external_fmu_workflow_dataset_metrics_tutorial.ipynb`, bridge section and cells 19/21; `core.models_mo.external_dataset_bridge.ExternalDatasetBridgeSpec`, `ExternalVariableBridgeSpec`, `external_batch_to_bridged_dataset_artifact`; `external_timeseries_metrics.ExternalTimeSeriesAnalysisSpec`, `compute_external_timeseries_metrics` | Workbench short downstream chain over the tutorial's explicitly synthetic outcome; show `long_dataframe`, selected variable and generic metric result/plot. Explain how E3/E4 real outcomes enter the corresponding `external_outcomes_to_bridged_dataset_artifact` route. Never label synthetic data a CybSim result or generic trapezoidal AUC a completed PK analysis. | V2 saved notebook plus V1 bridge/metric tests. Preserve declared variable/time units. For E3/E4 show a value-only summary/plot until time-unit evidence is established; do not copy the control tutorial's `time_unit="h"` into an unverified FMU clock. |

E1 is a concise complete early example; E2–E5 are operational boxes backed by
full sources. E3/E4 each show explicit runtime construction, rather than only
calling a high-level demo helper. A short standalone E3 script and E1 notebook
excerpt may be authored as book-owned fixtures after approval, with source
cell references and unchanged scientific values. Other tutorials remain read-only.
Scientific plots selected for general chapter enrichment remain Phase 8 work.

### P7.4 Screenshot Plan — No Campaign Started

Five figures are proposed, including the existing pilot. Produce them only after
the prose/state is settled, one figure at a time. New identifiers below are
proposals, not existing requests. All are genuine Workbench captures, primarily
from the verified developer route; captions must name the route and cannot
serve as D1/D2 binary-execution evidence.

| Figure / manuscript purpose | Exact proposed UI state, mode and dependencies | Visible / not implied / pilot reuse |
|---|---|---|
| **F1 `workbench-model-validation`**, User Guide environment | Existing P7R Standard state: fixture `figures/fixtures/p7r-workbench`; `models/models_py/two_comp_depot.modelspec` active in Model Workspace, selected tree node, Diagnostics tab after saved-file validation, Monitor Overview empty. | Show title, STANDARD, units/source and successful validation. No simulation/result/runtime probe implied. **Reuse legitimate** only unchanged at its existing target `sec:userGuideEnvironment`, `fig:workbench-model-validation`, 154-mm width, with fresh verify of fingerprint and existing approval. Do not revise pilot intent/RAW to fit another state. |
| **F2 `standard-internal-results`**, User Guide first result / artifacts | Proposed `figures/fixtures/p7-standard`; exact copy of `specchap/01_lti_fixed_dose_datasets.experimentspec` at `experiments/first_run.experimentspec`, shipped model binding. Standard; that experiment active, Execution feedback visible, Monitor Datasets selected on `observations` after successful Execute, before Save Artifacts. | Show source name, successful execution, dataset identity/column names, Monitor counters and Save Artifacts control. Caption says results are still in memory. Do not imply automatic persistence, all 500+ rows displayed, external execution or a newly implemented metric. P7R cannot represent this state. |
| **F3 `advanced-native-python`**, Workbench direct layers / User Guide cross-reference | Proposed `figures/fixtures/p7-python/experiments/native_lti.ipynb`, a user-owned concise E1 excerpt. Advanced; notebook active in Experiment workspace, kernel available on developer route; direct imports/model/SimSpec/run visible with a compact actual shape/units output; no DSL document required. | Show ADVANCED, editable source, kernel identity, direct manager call and actual saved output. Do not imply five-second snippets run long work, a captured output proves file-based validation, or Jupyter is packaged with D1/D2. No pilot reuse. |
| **F4 `advanced-generated-ownership`**, Workbench artifact ownership | Same Standard fixture, after Generate Runner/Notebook; Advanced with `experiments/first_run.ipynb` active as generated read-only, source link/status and enabled Detach visible, kernel execution not started. | Show generated original and Detach affordance; explain future detached filename and divergence in text. Do not show edits/runs of the protected original or claim Advanced removes protection. No pilot reuse. |
| **F5 `advanced-runtime-availability`**, Workbench external boundaries | Developer route on `p7-python`, Advanced; External > Preflight Modelica/FMU dialog settled after on-demand probe; all reported Modelica/FMPy/R/PKNCA rows and Refresh visible. Actual results determine caption. | Show Available/Not available/Could not be checked faithfully. No simulated success or external Execute action implied. Do not manufacture a missing-runtime row to illustrate a preferred lesson. No pilot reuse. |

New requests will declare relevant GUI/service/core/config/schema dependencies;
F2 also pins model/spec/execution/dataset/metric sources, F3 pins E1 model/engine
and notebook/kernel sources, F4 pins generation/provenance policies, F5 pins
runtime-check/probe/dialog sources. Freeze all fixture bytes before preparing
their final capture sheets; notebook outputs used by a fixture must first come
from canonical saved-file execution. Keep acquisition/session scratch writes
separate from pinned fixture dependencies, or explicitly include/reprepare them
before acquisition, so no silent state change invalidates evidence.

Use `doc/pyxcybsim_book_figure_operations.md` unchanged: request -> prepare ->
genuine immutable RAW -> observed provenance -> deterministic derivative ->
verify -> explicit fingerprint-bound author decision -> manuscript integration.
Probe actual desktop access only when implementation begins. If unavailable,
use AUTHOR_MANUAL with the exact prepared sheet. The present tool availability
does not establish future desktop capture capability.

Default inclusion width is 154 mm (6.062992125984252 in), requiring at least
1819 native horizontal pixels at 300 effective DPI and sufficient height for
the stated content. Readability must still pass at final book size. v1 recipes
are only `exact_copy` and `lossless_png`; no cropped composite, annotation,
upscale or manufactured UI is planned. If a whole-window view is illegible,
adjust the real layout/native acquisition or omit/replan the image; do not add
unsupported image-processing tooling in this phase. New capture revisions get
new identities; original RAWs and superseded evidence remain intact.

### P7.5 Files and Ownership

**Editable after approval:** physical book
`chapters/00a_pyxcybsim_user_guide.tex` and
`chapters/12_pyxcybsim_workbench.tex`; this roadmap. Only necessary navigation
or cross-reference corrections may touch `chapters/00_introduction.tex`,
`chapters/02_software_architecture.tex` or `main.tex`; the includes already exist,
so none is currently required. Report the exact need before expanding beyond
that bounded allowance. Preserve all earlier completed phase records.

Book-owned figure source/evidence: `figures/campaigns/<request>.json`,
`figures/fixtures/<fixture>/`, `figures/capture-sheets/`, `manual-input/`,
`provenance/`, `generated/`, `manifests/`, `reviews/`, `reports/` under `figures/`.
Requests and fixture source express intent; sheets/derivatives/manifests are
tool-generated; RAWs are immutable acquisitions; review files record only actual
author decisions. They are not all freely hand-editable. Keep P7R assets unchanged
for F1 reuse. Book-owned examples go in the corresponding fixture, not `core/`.

**Read-only context:** both repositories' instructions and named prompts;
book README/build/preamble/macros/references, all other chapters and existing
figure sources; Pyx `core/api.py`, native models/engines/study/runners/datasets,
`core/models_mo`, relevant metric APIs, experiment DSL and generation packages;
GUI actions/widgets/viewmodels/services and all packaged help; operational,
GUI and readiness roadmaps; tutorials and focused tests; figure tool/schema and
canonical `tools/agent/` wrappers. The book builder, scientific source, generated
models/scaffolds, FMUs, CybSim source and distribution payloads are not edited.

### P7.6 Validation Matrix and Execution Order

The commands in this subsection are **proposed for later approved execution**,
not results of the present planning task. Run Pyx wrappers from its root in
`om_env`; record exact command, source head/hash, exit, runtime status and durable
log. Verify interpreter/import origin first; use `install_editable.py --no-deps`
only if the checkout/import-origin rule requires it. Builds run from the
physical book root. Long commands use monitored wrappers, 300-second reviews
and appropriate hard limits; inspect progress rather than silently waiting.

**V0 — static documentation.** `git diff --check` in both repositories;
`conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py`.
Audit every new action/import/path/label against live source; search the two
chapters for future-GUI prose, placeholders and hard-coded chapter numbers.
Check the full diff preserves scientific values, time/units, ZOH/state-jump
semantics, observable mappings, dataset/export/metric and runtime contracts.

**V1 — focused contract verification, no new tests required:**

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_info_service.py tests/gui/test_workbench_detach_mode_policy.py tests/gui/test_workbench_execution_service.py tests/gui/test_workbench_python_execution_service.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_external_adapter.py tests/test_external_dataset_bridge.py tests/test_external_timeseries_metrics.py tests/test_external_runner.py tests/test_om_external_runner.py
```

These guard selected documentation claims; no broad readiness/D1/D2 campaign is
repeated. Report skipped Qt/runtime tests by category rather than treating them
as GUI evidence. Add a focused generation test only if the chosen example path
or live changes introduce a new unresolved concern.

**V2 — source notebooks.** For each used notebook (`SimulationManager_LinModel`,
`Hybrid_studyAPI`, `external_openmodelica_fmu_control_tutorial`,
`external_fmu_workflow_dataset_metrics_tutorial`, and the E4 companion if cited
as an executable reader route), run:

```powershell
conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py <exact-notebook.ipynb> --errors --large-outputs
conda run --no-capture-output -n om_env python tools/agent/check_notebook_portability.py <exact-notebook.ipynb>
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py jupyter
conda run --no-capture-output -n om_env python tools/agent/run_notebook.py <exact-notebook.ipynb> --clear-first --no-inplace --timeout 600 --command-timeout 3600
```

`--no-inplace` is supported and preserves tutorial source files; output defaults
to `notes/agent-runs/.../<stem>_executed.ipynb`. Inspect that saved output too.
Use Modelica/FMU preflight before external notebooks. Optional cells may catch
exceptions or fall back synthetically: notebook exit 0 is not proof that those
real-runtime cells succeeded. Record which route actually ran. If only a source
fragment is used, distinguish excerpt validation from a full tutorial run.

**V3 — book excerpts and Standard fixture.** Run the short saved E1/E3 fixtures
and a Standard fixture validation/execution script through:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --review-after 300 --hard-timeout 600 --label p7_book_example -- python <absolute-book-owned-example.py>
```

The Standard script uses `core.scenarios.experiment_specs.run_experiment_spec_file`
on the exact saved fixture and checks success, expected cases/dataset/metric
identities and source provenance. The E1 notebook fixture must also execute
top-to-bottom: `run_notebook.py` restricts paths to the repository, so stage an
exact-byte validation copy under Pyx `notes/agent-runs/<date>/p7/`, verify its
source hash, run the canonical notebook wrapper with `--no-inplace`, then retain
the executed derivative/provenance under the book-owned evidence. Do not change
the wrapper or treat the external `book/` symlink as an escape from its path rule.
Use the same approach for any new external book-owned notebook. These are
validation copies, not alternate manuscript authorities or module import hacks.

**V4 — external evidence:**

```powershell
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode fake-first
conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode real-runtime --only external_fmu_ryu2022_real_demo --only external_om_bicmpk_real_demo --only external_fmu_roundtrip_demo
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --review-after 300 --hard-timeout 3600 --label p7_direct_om -- python experiments/tutorial/direct_om_bicmpk_dose_override_demo.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope modelica --paths tests/test_direct_om_bicmpk_real_smoke.py
```

The selected helper runs cover related declarative/roundtrip routes, not the
entire E3/E4 direct-Python claim: V3's pinned FMU script and the direct OM demo
provide that evidence. The Direct OM demo is not in the helper's current list.
Inspect summaries and `RESULT=PASSED/SKIPPED`, `RUNTIME_EVIDENCE_STATUS`, requested
versus fallback variables, FMU hash and runtime versions. A passing smoke test
that allowed a skip is still skipped scientific evidence. If only FMU capability
is available, use a separate `preflight_runtime.py fmu` for independent FMU
work and mark OM blocked/skipped. No real-result figure is accepted without its
real-runtime evidence; a static optional route must be labelled as such.

**V5 — figures.** For each approved-plan request, from Pyx:

```powershell
conda run --no-capture-output -n om_env python tools/agent/pyxcybsim_book_figures.py prepare --request <absolute-request.json> --book-root <physical-book-root> --pyx-root .
conda run --no-capture-output -n om_env python tools/agent/pyxcybsim_book_figures.py build --request <absolute-request.json> --book-root <physical-book-root> --pyx-root .
conda run --no-capture-output -n om_env python tools/agent/pyxcybsim_book_figures.py verify --request <absolute-request.json> --book-root <physical-book-root> --pyx-root .
```

Capture occurs between prepare and build; record observed provenance before
build. Repeat build to demonstrate deterministic bytes, obtain explicit author
review, then verify PASS/CURRENT/AUTHOR_APPROVED before use. F1 reuse needs
verify, not regeneration/acquisition of the approved pilot. Check each actual
LaTeX path/label/width and compiled page, not just the request target.

**V6 — build and visual acceptance.** From physical book root:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Clean
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Clean -Release
```

Use monitored execution and retain native transcript/PDF/log evidence outside
the cleanable output before the release attempt. Configure only documented
process-local tool overrides if needed; install nothing and do not weaken the
builder. Visually inspect every new/changed chapter page plus affected contents,
cross-references and adjacent floats from the compiled PDF at publication size.
Record pages, clipping/overflow, code/table legibility, figure captions and
image readability. No current PDF QA is claimed by this source-only plan.

**Execution sequence and gates:**

1. Receive explicit author approval of this plan; recheck live heads/diffs.
2. Freeze chapter outline, selected excerpt sources and source/action ledger;
   create only necessary book-owned fixtures; run V0–V4 as applicable. Stop
   dependent work on a defect, preserving independent documentation progress.
3. Draft the two chapters and their concise action/API mapping; remove the
   obsolete “GUI not yet available” skeleton text. Run a development build to
   settle layout before preparing final figure requests.
4. Reuse F1 if current; acquire F2–F5 individually under V5. Request image
   decisions only after concrete technical validation and visual inspection.
5. Integrate approved images; run V0, V5, V6 and inspect rendered pages. No
   duplicate tests unless edits/failures create a new concern.
6. Record Phase 7 acceptance, exact evidence and any later-phase release
   blockers; write the full next Phase 8 prompt in this roadmap; STOP.

Phase 7 is acceptable when its chapters, examples and included figures meet
their scoped contracts and the development build/visual QA pass. The release
attempt must be reported truthfully. The known simulation-engines placeholder
can keep global release not ready pending Phase 8. Any new Phase 7 placeholder,
unapproved image, failed included example or unresolved reference is a Phase 7
failure and cannot be deferred as an unrelated release problem.

### P7.7 Risks, Conflicts and Explicit Exclusions

- **Scope/duplication:** operational instructions and five concise examples only;
  technical chapters retain derivations, grammar and runtime contracts. Phase 8
  owns systematic result enrichment; Phases 9/10 wait for code-readiness signals.
- **Invented GUI:** visible disabled menu items, historical builder ambitions
  and callable backend services do not prove a GUI path. No project picker,
  generic OMEdit launch or external Execute walkthrough is invented.
- **API status:** prefer verified facade exports where available; name specialized
  imports and exclude private helpers. Advanced is not synonymous with every
  lower-level API being stable or re-exported.
- **Two-route balance:** Standard is the guided default, not mandatory DSL use;
  Advanced adds explicit Python access without making Standard expose every
  low-level layer. “Declarative Study API” means Python objects, not necessarily
  an `.experimentspec` file.
- **Runtime evidence:** notebook catch-and-fallback cells and smoke tests can
  return success with skipped real execution. Separate static, fake-first,
  skipped and real-runtime evidence. Do not infer units from variable names or
  transplant the control tutorial's hour label onto an unverified FMU clock.
- **Deferred manuscript mismatch:** the current Metrics chapter imports
  `core.models_py.straubeLTI`, which is absent at this head; the live hand-written
  model is `models.models_py.straubeLTI`. Record this concrete import audit item
  for Phase 9 rather than copying it into Phase 7 or editing Chapter 8 now.
- **Distribution:** no Jupyter in D1/D2, no mandatory Conda for packaged users,
  no `tools/agent` in their payload, no bundled OM toolchain/R runtime; generation
  is shipped. Do not confuse direct notebook capability on the developer route
  with packaged notebook execution. Keep project outputs outside installation.
- **Capture authority:** no screenshot production in this task. P7R approval
  covers only its exact current image; future captures need their own decisions.
  No alteration of genuine RAWs or false acquisition/runtime metadata.
- **Sources/build:** generated modules/scaffolds/outputs are read-only sources;
  no handwritten manifest repair, FMU mutation or scientific/runtime change.
  Physical book README/build supersede the older local prompt's raw-MiKTeX
  suggestions. No local prompt rewrite or pointer change in another document is
  needed. The final v1 gate remains Phase 12, not Phase 7.
- **Figure-source ambiguity:** Figure 1.1 has SVG and standalone TikZ candidates;
  neither is assumed to be the current PNG's generator without checking. This
  is Phase 11 work, along with the other three known figure defects and a full
  compiled-PDF review.
- **Preface:** deferred, non-blocking, no visible empty slot; later frontmatter.

### P7.8 Planning Validation and Stop Record

Stage A passed `git diff --check` and
`conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py`
(exit 0) before the detailed plan was added. Read-only canonical
`inspect_notebook.py <path> --errors --large-outputs` returned exit 0 for all
four selected source notebooks E1, E2, E3 and E5: no saved error cells or large
outputs. E2 currently has zero saved output bytes, which is not execution proof.
No tutorial, simulation, external runtime, GUI, figure production or LaTeX build
was executed; closed readiness work was not repeated.

Final static closeout: `git diff --check` in both repositories and the canonical
lifecycle check passed (exit 0). A PowerShell comparison against `git show HEAD`
confirmed unchanged completed Phase 1–6 definitions/execution records and
historical Phase 1–6 prompts, and exactly one definition of each Phase 7–12.
The inspected physical book remained clean. Static validation transcript:
`notes/agent-runs/2026-09-25/book_roadmap_phase7_plan_static.log` (operational
evidence only). Notebook-inspection output summaries are recorded above; those
commands produce no separate log by default.

Only `doc/docsource_extension_external_layer.md` is edited. The physical book
repository remains unchanged. Current instructions/prompts, roadmap and figure
contract, GUI operational/architecture records, packaged help/actions/services/
tests, public/specialized API surfaces, tutorial sources, book chapters/build
and existing figure evidence were inspected as identified above. Validation is
static planning evidence, not implementation or fresh publication acceptance.

**STOP — await explicit author approval of this Phase 7 plan in a later message.**
No chapter or screenshot campaign may start from this planning record alone.

## Phase 7 Execution Record — 2026-09-25

**Authority:** explicit author approval of P7.1–P7.8 and the additional external
execution-handoff clarification. `ROADMAP_EXECUTION_MODE = stop_after_each_phase`.
No new planning phase, P7R campaign or completed phase was reopened.

**Heads fetched and inspected:** PyxCybSim/origin main
`22829f07df99ccfe8f2094874f306d8d59498332`; simulation_books/origin main
`5fd86c2fddc3b9d1718a237fa0057d426f84c815`. The existing local roadmap plan
was preserved. Physical book authority:
`C:/DESARROLLOYDATOS/Areas/PublicacionesYCharlas/Libros/Simulation/pyxcybsim`.

**Delivered text:** the early User Guide now provides seven practical sections:
reader routes; environment/project/orientation; Standard specifications and
internal execution; inspection/persistence; a complete native Python example;
external preparation/execution; diagnostics/continuation. The Workbench chapter
has nine sections covering its role and state/ownership distinctions, project
and modes, Standard actions, E1–E5, scripts/notebooks, Monitor, external runtime
handoff, reproducible actions and diagnostics, and unavailable controls.

**Examples:** E1 Straube LTI nominal `SimSpec -> SimulationManager -> SimResult`;
E2 the existing hybrid Study API's cohort/regimen/arms and serial runner;
E3 the explicitly selected Ryu2022 FMU with FMPy and external adapter;
E4 the explicit guarded biCmpPK Direct OM case/batch route;
E5 a labelled synthetic outcome through identity/unit-aware long/wide bridge
and generic trapezoidal metric (3.75 nmol h). Specialized modules are named;
neither DSL is presented as mandatory and `core.api` is not a universal facade.

**Live reconciliation:** external GUI Bind/Lower performs binding checks then
reaches an internal lowering function that refuses external declarations.
Execute Experiment also intentionally blocks external runs. Generate Runner
creates the external scaffold; Generate Notebook's normal GUI call uses its
default template and does not inject an external backend. Both chapters explain
the supported next step: generate the separate `*_real_demo.py` through the
shipped real-driver API/developer wrapper, execute it with the appropriate Python
and backend outside the GUI execution service, inspect its report and explicit
datasets/exports. An `external-real` notebook is a separately requested generation
mode. The scaffold's `prepare()`/`lower()` and explicit injected-runner route,
direct Advanced APIs, D1/D2 absence of Jupyter/OpenModelica and runtime versus
preflight distinction are all preserved.

**Figures:** F1 remains PASS / CURRENT / AUTHOR_APPROVED, fingerprint
`e22b249dd212af5ccdcc569a94667fa2a2400363e558664170e2626d0b7b903d`;
integrated unchanged at its approved User Guide target and 154-mm width.
F2–F5 have book-owned requests, prepared sheets and fixture dependencies. F2's
genuine native RAW was acquired at 1536x864; technical build exited 2 because
the contract requires at least 1819x900 at the requested width. The immutable
RAW and observed provenance are retained, with no publication derivative or
approval. F3–F5 remain prepared, not acquired. No unapproved images were inserted.
The author was asked about native-resolution/manual capture. A later read-only
display check reports 1920x1080 on the remote adapter (2560x1440 on the NVIDIA
adapter), while the acquisition API still supplies 1536x864. Changing display
resolution alone is therefore not an established remedy; use a compliant native
capture route. Acquisition resolution is not a P7R regression.

**Validation:** V0 source checks and Python syntax/label checks pass. V1 focused
GUI tests: 46 passed, 2 deselected; external contracts: 67 passed; generation
handoff: 17 passed (all command exits 0). E1/E2/E3/E5 and the Standard saved-source
fixture pass, including source provenance checks; E1/E2 saved notebook excerpts
pass. Full Study and two external tutorial notebooks exit 0; the full LTI
notebook exits 1 in a later, excluded state-jump units conversion. The native
book excerpt passes independently. Fake-first helper: 2 passed, exit 0. Selected
real helper: 2 FMU passes and 1 Direct OM failure, helper exit 1. Direct OM demo
exits 0 with SKIPPED, because the installed package lacks the selected class;
its smoke test passes the guarded-skip contract, not a real simulation. The
external control notebook uses a synthetic Direct OM fallback and skips FMU
generation; its existing-FMU cells run. These limits are explicit in the text.

**Build/QA:** canonical development build exits 0; target chapters, affected
contents and adjacent pages visually reviewed from the PDF. Canonical release
attempt exits 1 at `chapters/04_simulation_engines.tex:895`, the Phase 8
linear-batch placeholder. No builder or scientific/runtime source was changed.
The physical book report `figures/reports/p7-execution-report.md` and
`figures/reports/p7-qa/validation-ledger.json` retain exact commands, exits,
log hashes, PDF evidence, source and capture limitations.

**Initial checkpoint acceptance: PENDING, not PASS (superseded below).** Text/examples and development-build work are
delivered. The original acquisition gap is resolved by the continuation below;
F2–F5 image-specific author review and final integration remain.
Whole-book release is independently NOT READY. No Phase 8
work, Metrics/LLM completion, whole-book repair or Preface work was performed.

### Phase 7 TeamViewer Capture Continuation — 2026-09-25

Resumed the existing dirty workspace without restarting Phase 7. Both HEADs and
local origin/main refs remain the execution-record values above. The book-owned
`figures/reports/p7-teamviewer-review/workspace-before.json` records the complete
modified/untracked inventory and preserved chapter/rejected-RAW hashes. Existing
work and diffs were inspected before new capture work. No commit or push occurred.

Fresh probe in the TeamViewer session found primary DISPLAY1 2560×1440 and
secondary DISPLAY2 1920×1080 at Windows 100% scaling. The primary monitor supplied
genuine 1894×1084 native window captures, with process-local Qt rendering at 1.5
scale for legibility, clear of the remote-session overlay. No screenshot pixels
were upscaled, cropped, composed, annotated or reconstructed. F2's new identity
is `standard-internal-results-r2`; its earlier rejected RAW/provenance remain
unchanged. F3–F5 used their existing prepared requests and fixtures. All four
derivatives provide 312.387 effective DPI at the requested 154 mm width.

F2 shows actual four-case internal results before Save Artifacts. F3 shows the
user-owned native E1 notebook and fresh successful GUI Run All output with idle
`om_env` kernel, `SimResult (301, 4)` and day/milligram units. The complete cell
does not fit simultaneously in the native editor: visible imports/model call
and actual output supplement the full User Guide listing. F4 preserves the
generated notebook read-only, with Save disabled and Detach visible; it was not
edited, executed or detached. F5 shows the settled availability probe: actual
OpenModelica, FMPy, R/rpy2 and PKNCA Available statuses. This is no evidence of
real E4 execution; the selected missing-class skip remains truthful.

F2-r2 prepare, each initial/repeat build and each verify exited 0. Repeat output
hashes are identical; F2–F5 are **PASS / CURRENT / author_review_required**.
F1 read-only verify exited 0, still **PASS / CURRENT / AUTHOR_APPROVED** at its
unchanged fingerprint. The new canonical physical-book `build.ps1 -Clean` exited
0, 350 pages with references/citations resolved. Both chapter sources retain
their continuation-baseline hashes. No runtime/API changes or unrelated tests
were needed. The 130 previously passing focused tests remain the applicable
contract evidence; readiness and D1/D2 campaigns were not repeated. A new release
attempt is deferred until after image approval; the known Chapter 4 Phase 8
placeholder remains the recorded global blocker.

Publication-width proofs plus unchanged compiled context are in
`figures/reports/p7-teamviewer-review/author-review.pdf`; the complete canonical
PDF, rendered chapter pages, logs, fingerprints and detailed limitations are
beside it. This is a clearly marked review artifact, not manuscript integration.
Review found the main controls/outcomes discernible, with small secondary GUI
text, some clipped source-action labels and limited notebook cell viewport.
Author judgment on readability and necessity remains mandatory. Existing short
closing-page and listing-frame continuation refinements await final pagination.
The E4 wording already distinguishes implemented route/static evidence from
skipped real execution. The validated E1 excerpt remains independent of the
later excluded full-tutorial exercise failure, a separate maintenance item.

**Historical review checkpoint — subsequently closed below.** At this checkpoint,
F2–F5 had no author approval records and
are not integrated into the authoritative chapters. After explicit later
approval, bind decisions to the exact fingerprints, verify, integrate accepted
figures, build and perform final PDF QA/release attempt, and determine Phase 7
acceptance. Commit/push only after all Phase 7 acceptance conditions are met.
Do not execute Phase 8.

### Phase 7 Final Closeout — 2026-09-25

**Acceptance: PASS / COMPLETE. Whole-book release: NOT READY.** The author
explicitly approved F2, F3, F4 and F5 in their current reviewed form and
authorized final validation, roadmap update, commit and push. This closes the
separate figure-approval gate; it does not authorize Phase 8.

Both repositories were fetched and their dirty work inspected and preserved.
The live baseline remained PyxCybSim
`22829f07df99ccfe8f2094874f306d8d59498332` and simulation_books
`5fd86c2fddc3b9d1718a237fa0057d426f84c815`. No product source, API, scientific
semantics, runtime, build gate or immutable capture was changed. Only the two
target chapters, physical book figure/evidence tree, canonical development PDF
and this roadmap changed across Phase 7. The existing figure evidence Git
attributes additionally preserve archived log bytes on checkout.

The User Guide now covers reader routes, environments/project selection,
Standard model/specification execution, results and explicit persistence,
complete native E1 Python, external preparation/handoff and diagnostics.
The Workbench chapter covers layer/state boundaries, configuration and modes,
Standard workflows, E1–E5, scripts/notebooks, generated/detached ownership,
Monitor and exports, runtime preparation/handoff, reproducible commands and
unavailable controls. Chapter 10 retains external runtime ownership; Chapter 11
retains the DSL reference. Source chapter names and compiled chapter numbers
are distinct: the User Guide is printed Chapter 2; Workbench is Chapter 14.

External GUI execution remains intentionally blocked. Both chapters describe
the external scaffold, separate real driver, default versus external-real
notebooks, explicit backend outside the GUI execution service, and the direct
Advanced APIs. Neither an unchanged scaffold/default notebook nor runtime
preflight is represented as a real simulation. D1/D2 and OpenModelica/Jupyter
boundaries remain explicit. E4 has implemented/static API evidence but no
successful real biCmpPK execution in this campaign; the missing-class failure
and guarded skip remain recorded. E1's book-used excerpt passed independently
of a later, excluded full-LTI exercise failure, retained as maintenance work.

F1 was verified unchanged. F2-r2 and F3–F5 approvals bind to the exact reviewed
content fingerprints. All five verify **PASS / CURRENT / AUTHOR_APPROVED**,
and all are included at 154 mm. F2–F5 retain native 1894×1084 pixels (312.387 DPI);
the rejected 1536×864 F2 acquisition is preserved as historical evidence.
Final printed figure/page pairs: F1 2.1/9; F2 2.2/11; F3 14.1/323;
F4 14.2/327; F5 14.3/328. The separate integration audit records actual LaTeX
inclusion; v1 manifests' hardcoded `NOT_INTEGRATED_PILOT` field was not edited.

Validation retained the existing 130 passing focused tests and saved example/
notebook evidence; no unchanged runtime or readiness campaigns were repeated.
Fresh figure verification and book integration audit exited 0; lifecycle,
working-tree whitespace and staged authored-text checks passed. Unrestricted
staged whitespace checks exit 2 on preserved evidence CRLF and raw logs' trailing
spaces; those diagnostics are retained, without reformatting immutable evidence
or disabling whitespace rules. Canonical final `build.ps1 -Clean` exited 0:
352 pages, resolved references/citations. Compiled chapter/adjacent pages and
all five figures were visually reviewed at publication width. Two local
pagination fixes keep the short study listing and external handoff block
together; longer listings remain readable across normal page breaks.
Canonical `build.ps1 -Clean -Release` exited 1 solely at
`chapters/04_simulation_engines.tex:895`, the known Phase 8 linear-batch
placeholder. It was not repaired and the release gate was not weakened.

Exact commands, exits, approval records, integration results, final PDF and
rendered pages are in physical
`simulation_books/pyxcybsim/figures/reports/p7-closeout/README.md` and its sibling
evidence. The original execution and TeamViewer review reports remain historical
checkpoints with links to this final state. Minor secondary GUI text and finite
editor viewports are the approved capture limitations, not claims that complete
listings fit in a screenshot. Whole-book layout/figure refinement remains later
work. The full next-phase prompt follows; **STOP before Phase 8**.

Book publication commit: `06ddb23766a69c0a82cb3de752e65262ffc6a486`
(`Complete Phase 7 User Guide and Workbench with approved figures`). The
PyxCybSim closeout commit contains this roadmap and the book publication
pointer; final remote-head verification is reported with both commit IDs.

## Ready-to-Use Prompt for Phase 8 — Held for Later Author Authorization

Historical normative definition: subsequently authorized, paused for bounded
maintenance, resumed and completed on 2026-09-26. This prompt is retained for
traceability; it is no longer the next executable phase.

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase

Read live AGENTS.md, .github/copilot-instructions.md,
.github/prompts/action-execute-roadmap-phases.prompt.md,
.github/prompts/latex-operational-local.prompt.md,
doc/docsource_extension_external_layer.md and the physical
simulation_books/pyxcybsim/README.md and build.ps1. Use relevant scientific
flow prompts for the examples selected. Use live repositories, not bundles.

Gate: execute Phase 8 only after Phase 7 and Phase 7L acceptance is recorded and the author
explicitly authorizes Phase 8 in a later instruction. If either is absent,
STOP before edits. This saved prompt is not authorization. Do not repeat P7R
or completed phases. Reconcile current heads/diffs and preserve user changes.

Implement Phase 8 — Tutorial Outputs, Scientific Plots and Tables only.
Inventory relevant chapter-associated tutorials and their executable/saved
outputs. For each, record: example, source/API, evidence status, explanatory
question, chosen representation (plot/table/compact text/none), regeneration
command/environment, provenance, target chapter and validation result.
Do not require a plot per chapter/example. Prioritize explanatory value.

Consider SimulationManager LTI/nonlinear/hybrid trajectories, subject/population
trajectories, Study comparisons, FMU/Direct OM outputs, datasets/results and
multiprocessing/backend performance. Inspect current saved source before
execution. Reconcile the Phase 7 full-LTI state-jump failure and unavailable
biCmpPK class before using those results; do not label skips/fallbacks as real
simulation. Stop dependent work on a scientific/runtime defect and preserve
independent documentation progress. Product/runtime fixes require their own scope.

Resolve the reader-facing linear-batch pendingfigure in physical
chapters/04_simulation_engines.tex (verify its current location). Choose the
representation that best explains validated results. For performance, consider
a table of elapsed time, throughput and speedup; retain workload, environment,
backend/worker count, measurement method and provenance. Never universalize
machine-specific measurements. Avoid speculative Metrics/LLM APIs.

Use canonical editable sources/generators. Save reproducible figure/table
sources and evidence in the physical book tree. Explain results in prose,
caption units/identity/conditions, cross-reference deeper contracts and inspect
publication-size output. Use the accepted Phase 7L 6 x 9 inch geometry:
portrait linewidth 120.396 mm; use relative LaTeX widths and current DPI targets
from doc/pyxcybsim_book_figure_operations.md, not the historical 154 mm A4 width.
Any new Workbench screenshots still require the full
figure-operations contract, including native RAW and explicit author approval.
Do not patch derived assets when editable sources exist.

Validate selected saved examples/notebooks through tools/agent wrappers in
om_env; distinguish static, fake-first, skipped and real-runtime evidence.
Run focused checks only. From the physical book directory run:
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Clean
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Clean -Release
Perform compiled-PDF visual QA on changed/adjacent pages, tables and figures.
Do not weaken build gates or silently fix out-of-scope chapters.

Report both repository heads, inspected/changed files, output decisions,
regeneration/evidence, exact commands/exits/logs, development/release and visual
results, remaining blockers and Phase 8 acceptance. Update this roadmap and
STOP. Do not start Phase 9: it requires future author confirmation that metrics
code is ready, as well as phase authorization. Preface remains deferred.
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

Phases 7 and 7L are PASS / COMPLETE / AUTHOR APPROVED; Phase 8 is PASS / COMPLETE.
Phase 9 is NOT STARTED and requires explicit author metrics code-readiness
confirmation and execution authorization. Do not infer that gate from Phase 8.
The remaining sequence is 9 -> 10 -> 11 -> 12, with author code-readiness gates at
9 and 10, and the Preface deferred/non-blocking.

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
Phase 7 — PASS / COMPLETE; chapters, examples and approved figures integrated.
BOOK PHASE 7 — F1–F5 PASS / CURRENT / AUTHOR_APPROVED; final development build PASS.
Phase 7L — Publication Format and Layout Harmonization: PASS / COMPLETE / AUTHOR APPROVED.
Original Phase 7 approvals remain historical; changed publication targets need new review.
Phase 8 — Tutorial Outputs, Scientific Plots and Tables: PASS / COMPLETE.
Phase 9 — Metrics Chapter v1 Completion: NOT STARTED / AUTHOR CODE-READINESS CONFIRMATION REQUIRED.
Phase 10 — LLM-Assisted Workflows v1 Completion: PLANNED; author code-readiness gate.
Phase 11 — Whole-Book Editorial and Visual Review: PLANNED — NOT STARTED.
Phase 12 — Version 1 Release Closure: PLANNED — NOT STARTED.
Preface — DEFERRED; non-blocking for v1; no visible placeholder.
Canonical development and release builders — PASS, 449 pages; Chapter 4
linear-batch placeholder resolved. Whole-book v1 acceptance remains pending
Phases 9–12; builder success does not close their editorial/code-readiness gates.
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
Phase 7: User Guide and Workbench Chapters After GUI
Phase 7L: Publication Format and Layout Harmonization
Phase 8: Tutorial Outputs, Scientific Plots and Tables
```

Next phase:

```text
Phase 9: Metrics Chapter v1 Completion
NOT STARTED / AUTHOR CODE-READINESS CONFIRMATION REQUIRED.
Requires a future explicit author readiness statement and execution instruction.
Phases 7, 7L and 8 are complete; preserve the accepted 6 × 9 publication geometry.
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

## Author pause and bounded maintenance — 2026-09-26

Historical pause record. Superseded by the author resume and successful
Phase 8 execution record below; failure evidence is retained, not rewritten.

Phase 8 was authorized and its output audit began, then the author explicitly
paused execution. **Current status: PAUSED — NOT COMPLETE.** Do not resume book
output generation, manuscript integration or Phase 9 without author direction.
Phases 7 and 7L remain complete and approved.

The author authorized bounded LTI and Direct OM maintenance while paused.
The LTI unit-conversion fix and its evidence remain in the working tree.
For the biCmpPK source relocation, strengthened source checks, compiler failure,
rejected parameter-evaluation workaround and planned author OM update, see
[the maintenance record](bicmpk_direct_om_maintenance_2026-09-26.md).
This does not constitute Phase 8 acceptance or real Direct OM plot approval.

After the author's September 26 OM update, dev.955 is confirmed active. The
unflagged biCmpPK case/batch and declarative routes still fail in generated C;
direct `omc.exe` independently reproduces five missing record-array types.
See the revalidation section in the maintenance record for commands and logs.
Direct OM publication outputs remain pending; **Phase 8 stays PAUSED**.

## Phase 8 execution record — consolidated and completed 2026-09-26

**Phase 8 — PASS / COMPLETE.** `ROADMAP_EXECUTION_MODE = stop_after_each_phase`.
The author explicitly resumed the paused workspace after publication of the
CybSim repair. No restart, reset, clean, stash, branch switch or discarded
evidence. Phase 9 remains NOT STARTED / AUTHOR CODE-READINESS CONFIRMATION REQUIRED.

### Baseline and bounded maintenance

Fetched heads: PyxCybSim/main `85726c924ca85d4632ed6b1e5b1a81300569d683`,
simulation_books/main `9298526e7b3b104755ee0def32455e3cb2aeab90`, and
CybSim/workingMPV `3e67bbb3e67e18481764071c54ce62681668c39b`.
Both local book/product branches were already `main`. CybSim was clean and
already synchronized. The author's README change is preserved.

Paused work was classified before edits: A — book ledger/collector/four partial
CSVs, no chapter integration; B — LTI unit fix/tests; C — active OM identity
synchronization and maintenance probes/report; D — logs, executed notebooks,
temporary helpers and exports; E — no unrelated user changes. Complete initial
Git snapshots and archived partial outputs remain under
`notes/agent-runs/2026-09-26/phase8-resume/`; generated exports/helpers were
retained with hashes, not deleted. The physical book's evidence manifest
records those relocations.

- LTI state-jump unit-conversion bug: **resolved and validated in PyxCybSim**,
  separate commit `d510234306b01b0c932ee7a2af1a64d3b31b53ae`. Quantity `dt`
  normalization matches the split manager. Four regression tests and two
  input/state-jump tests pass; the complete LTI notebook now passes.
- CybSim/OpenModelica record-array blocker: **resolved in published CybSim**
  `3e67bbb3e67e18481764071c54ce62681668c39b`. No CybSim edit, generated-C patch
  or broad evaluation flags were introduced by Phase 8.
- Active biCmpPK catalog/tutorial/spec/test references use
  `CybSim.Test.PKmetricsOne.biCmpPK` and current source hash. Presence checks
  no longer silently pass a stale path in an installed checkout. Separate
  maintenance commit `309f41b99ac6d4cd17bf9a1785ddfd37bed4838b`;94 focused tests pass.
- Direct OM: **revalidated after promotion**. Exact direct-Python demo prints
  `RESULT=PASSED`; two scalar cases return complete101-point finite grids with
  a nonzero trajectory difference. The independently exercised declarative
  real driver passes (one passed, zero skipped). Model metadata confirms
  `desk.Dose.m` is changeable and central output has unit kg/m3. Requested-name
  fallback to `central.c[lvchems.MD]` remains explicit. Result-file/work-directory
  provenance is retained; no synthetic output is promoted.
- Upstream OpenModelica issues remain separate compiler matters, not Phase 8
  implementation. Full investigation history remains in
  [the maintenance report](bicmpk_direct_om_maintenance_2026-09-26.md).

### Decision ledger and delivery

The complete ledger, including rejected examples and freshness classifications,
is authoritative in physical
`simulation_books/pyxcybsim/figures/phase8/DECISION_LEDGER.md`.
Detailed commands, hashes, scientific assumptions, files and QA:
`figures/phase8/VALIDATION.md`, `evidence/` and `data/` in the same tree.

Selected: seven vector plots (one-state batch; LTI volume sweep; LTI depot
jump; matched NL/split; dataset samples; Study regimen arms; real Direct OM)
and two tables (measured serial/joblib throughput; pinned Ryu2022 FMU samples).
Compact text reports independent analytical errors, hybrid discrepancies,
120 dataset rows and terminal Study concentrations, without claiming NCA.
No plot quota: duplicate nominal/sweep/population illustrations and synthetic
external curves were rejected; LiverGut remains unselected and independently
blocked. Full selected native notebook hashes are unchanged since the audit.
LTI event evidence was refreshed after its fix; pre-fix OM failures superseded;
pinned FMU bytes were not invalidated by a separate source-tree repair.

The book collector's invalid `ResultCase.status` assumption was corrected
against the real result type. Selected source cells are run separately from
full notebook validation; output CSVs feed a deterministic publication renderer.
Every plot targets120.396mm portrait width, with embedded fonts and300-DPI
previews. Scientific units come from model/API or actual XML metadata. No
Workbench captures, approval records or publication targets changed.

Manuscript files changed: `04_simulation_engines.tex`,
`06_dosing_events_and_datasets.tex`, `07_study_api_standard_studies.tex`,
`10_modelica_integration.tex`, and only current E4 identity/evidence in
`12_pyxcybsim_workbench.tex`. The Chapter4 pendingfigure at former line895
is replaced by the real three-case infusion batch and analytical interpretation.
No metrics/LLM/runtime redesign, Preface or Phase11 repair.

### Validation and acceptance

Canonical wrappers in `om_env`: **100 focused tests passed**; five full
native notebooks passed (LTI freshly rerun; four independent successful runs
retained after source-hash verification); notebook inspection/portability pass.
Real OM demo and separately real declarative driver pass. FMU collection uses
FMPy with pinned bytes and a successful real outcome. Analytical/native,
serial/parallel equivalence, output finiteness, grids, units and hashes pass.
Exact commands/exits/logs are in the physical book validation record; no exit0
after a skip is counted as real simulation.

From the physical book directory:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Clean
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Clean -Release
```

Both exit0, `BUILD_STATUS=PASS`, **449 pages** versus441 at baseline.
No builder change. Final log:0 overfull hboxes/vboxes,0 undefined references
or citations;101 underfull notices. Compiled-PDF visual QA covers all seven
plots, both tables, changed passages and adjacent floats/pages. Final release
renders match the reviewed development renders; publication axes/legends and
captions are readable. Both repositories pass `git diff --check`.

Residual Phase11 items include existing figure defects, old citation-token
debris in the LTI appendix, inline-identifier/table polish and split listings.
The decimal-grid question from LTI investigation, LiverGut modeling issue and
upstream compiler reports remain separate maintenance, not hidden Phase8 defects.
The canonical release gate now passes; whole-book v1 acceptance still requires
Phases9–12. **STOP before Phase9.**

Publication: physical book commit
`197ee17730d7758d41c3ac71091624a470282311` contains the manuscript, seven plots,
two tables, raw numerical data, generators, validation evidence and final PDF.
The PyxCybSim orchestration commit records this closeout after the two separate
maintenance commits above. Remote heads and clean working trees must be
verified after push; resulting orchestration SHA is reported in the task handoff.

## Ready-to-Use Prompt for Phase 9 — Held for Author Code-Readiness Confirmation

Historical prompt preserved below. Its gate was satisfied by the explicit
2026-10-05 author authorization at Metrics M4 commit `354560ec`; the resulting
Phase 9 candidate is recorded in the closeout that follows.

```text
Read AGENTS.md, .github/copilot-instructions.md, the roadmap execution and
LaTeX operational prompts, and doc/docsource_extension_external_layer.md.
Use ROADMAP_EXECUTION_MODE = stop_after_each_phase.
Gate: require the author's explicit confirmation that the metrics code is
ready for v1 chapter completion, plus authorization to execute Phase 9.
Phase 8 completion is not that confirmation. If absent, do not begin.
Fetch both repositories and inspect their live heads/diffs; preserve user work.
Execute only Phase 9 as defined in this roadmap against then-current
core/metrics, tests and scientific contracts. The physical
simulation_books/pyxcybsim/ tree owns manuscript and publication assets.
Do not implement speculative APIs to satisfy prose or infer complete NCA from
generic time-series metrics. Preserve the accepted 6 x 9 format and provenance.
Validate selected examples with canonical wrappers, run both canonical book
builds and compiled-PDF QA, record evidence and unresolved dependencies.
Stop after Phase 9; do not start Phase 10 without its separate readiness gate.
```

## Book Phase 9 + SF-PK-01 execution closeout — 2026-10-05

**BOOK PHASE 9 — PASS / IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING**

**SF-PK-01 — IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING**

The author authorized the integrated editorial phase and separately permitted
the sole inherited unrelated `simulation_books/cybsim/latex/cybsim_book.prj`
modification. Both origins were fetched before editing. Software main and
origin/main remained at `354560ec4c3a25c8880db324c6267d2063b1b5a8`,
Complete Metrics M4 code-readiness closure, METRICS CODE-READINESS — AUTHOR
APPROVED. Book main and origin/main remained at
`a5a5924734336e8bb4d9b159e30525ccfcdb00a3`. No software production, tests,
model/experiment declarations or VdStudy evidence were modified.

Canonical detailed evidence:
[Phase 9 validation report](../book/figures/phase9/VALIDATION.md),
[machine-readable summary](../book/figures/phase9/evidence/validation-summary.json),
and [final derived PDF](../book/build/book/pyxcybsim-book.pdf).
The report lists exact inspected/changed files, commands, exits, copied logs,
independent oracles, warning classifications and all visually inspected pages.

Manuscript: reconciled `08_pk_metrics.tex` against current code/tests, preserving
exact versus sampled/semi-NCA semantics, distinct MRT quantities, regional
MTT/MRN/MRT, fixed-phase accumulation and conditional exposure bioavailability.
The new `appendix_pk_metrics_foundations.tex` owns the continuous-time and
column-oriented embedded-chain derivations, recirculation/first-hit distinction,
multistate boundary accounting and separation of computation, interpretation
and validation. `main.tex` adds a final Scientific Foundations appendix block
using native book conventions. Two actual scientific sources are cited in
`references.bib`. Introduction/architecture edits are limited to metric/MLMA
corrections, module descriptions and necessary references. No preamble or
reusable macro changes were required.

Validation: canonical `tools/agent/run_tests.py` over 12 focused current test
files passed **1018 tests**, exit 0. Book-owned `verify_examples.py` executed
all five saved chapter listings and independent algebra/geometric-count,
holding-time, refined ODE and quadrature checks through `run_monitored.py`,
exit 0. Notebook source was inspected; no notebook execution or external
R/PKNCA, OpenModelica/FMU or LLM runtime was used as evidence.

From the physical book directory both required commands passed, exit 0:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Clean
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Clean -Release
```

Raw final logs are `book/figures/phase9/evidence/development-transcript.log`,
`development-tex.log`, `release-transcript.log`, `release-tex.log` and
`release-biber.log`. Monitored command logs, superseded failed iterations and
tool versions are preserved alongside them. Release guards remain unchanged.
Final PDF: **451 pages, 6,832,502 bytes**, SHA-256
`96568974aad9a85ffbed757efa18106931c317c64fbce5144cbfb3fdc1849bfd`.
All pages are native 6 x 9 inches. Visual QA inspected 47 full publication-size
page renders, including every Metrics and appendix page, TOC, transitions,
cross-reference edits, Table 10.1, the revised architecture table row and
bibliography. Metrics prints as Chapter 10 (274–284); Scientific Foundations
starts at 419 and Appendix A occupies 420–429. Zero unresolved references or
citations, zero overfull boxes, and zero underfull warnings in Chapter 10 or
Appendix A.

Inherited whole-book underfull warnings, the unchanged architecture table
height warning (36.67894 pt, also in the accepted pre-Phase-9 log), historical
diagram crowding/module labels and unrelated typography are recorded for
Phase 11. No whole-book editorial campaign was undertaken. Biber's Windows
locale fallback was nonfatal; all citations resolved. No production defect
requiring a software phase was found.

Inherited project preservation is recorded before and after in
`book/figures/phase9/inherited-before.json` and `inherited-after.json`.
File SHA-256 remained
`f7676e703096cb769b1af27e323347f7e96fb1fbc50455982d22a2ac4c1ba4f5`;
full-index binary diff SHA-256 remained
`a6a2feac4575b4d2f1877cbf2e20aba2ec125f554ccef7d79daa4f212eed6261`.
The inherited change is not Phase 9 work. Both indexes remain empty. All
authorized changes are unstaged; there was no commit, push or publication.

This is an implemented and validated candidate awaiting author review, not
author acceptance of the phase or SF-PK-01. `ROADMAP_EXECUTION_MODE =
stop_after_each_phase`. **STOP. Phase 10 was not started.**

## P9-R1 — bounded review corrections — 2026-10-05

**P9-R1 — PASS / IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING**

**BOOK PHASE 9 — PASS / IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING**

**SF-PK-01 — IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING**

The author reported **BOOK PHASE 9 SCIENTIFIC / EDITORIAL REVIEW FAIL** and
**SF-PK-01 REVIEW FAIL**, with exactly three documentation blockers, and
authorized only P9-R1. This supersedes the earlier candidate's claims about
those passages; it does not rewrite historical validation or declare acceptance.

Corrections are confined to `book/chapters/08_pk_metrics.tex` and
`book/chapters/appendix_pk_metrics_foundations.tex`:

1. Survival and exit density are distinguished: `S=1^T A/s`,
   `S'=-ell^T A/s<=0`, `f_exit=-S'=ell^T A/s>=0`. Dimensions, normalization
   and the survival integral giving mean residence are explicit. The remaining
   appendix equations have correct signs and required no changes.
2. `detect_flipflop_matrix` documents all four returns: `is_flipflop`, `ka_num`,
   `lambda_min_num`, `depot_idx_out`. Classical mode returns None for the depot;
   extended mode returns its selected/forced 1-based index. Structural activity
   is distinguished from regimen information supplied by `active_depot_idxs`
   or `depot_idx`.
3. `core.metrics` is the wider public metrics namespace; `core.api` is a curated
   subset and does not export `CL_general_matrix`, `CLz_general_matrix` or
   `clearances_general_matrix`. No production export was changed.

Both repositories were fetched and remained synchronized at the original
approved main/origin/main baselines: PyxCybSim `354560ec4c3a25c8880db324c6267d2063b1b5a8`
and simulation_books `a5a5924734336e8bb4d9b159e30525ccfcdb00a3`.
All otherwise-reviewed manuscript/evidence content, the five examples and
the Phase 9 evidence architecture were preserved. No other reader-facing
source was edited by R1.

Fresh evidence: bounded static/API and numerical checks passed for classical,
extended structural, regimen-subset and forced-depot modes; independent
survival/density algebra and quadrature passed. All five unchanged saved
examples were re-executed through their existing verifier, exit 0. The original
1018/1018 tests (0 failed/skipped/deselected) remain retained historical evidence,
not a new R1 suite. No notebook or external runtime was executed.

Both exact canonical commands ran from the physical book directory and exited 0:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Clean
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Clean -Release
```

Final release: **452 pages, 6,835,977 bytes**, SHA-256
`3a437498b5362575e6653a8594ad25f4019d873cb34951fa54d5b69ef6157238`.
There are zero unresolved references/citations or overfull boxes, and zero
underfull warnings in the Metrics chapter and appendix. The whole-book 87
underfull warnings and inherited 36.67894 pt architecture-table warning remain.
Release guards were unchanged. Visual QA inspected all 32 selected full pages:
physical 10–12, 14–16, 293–305 and 440–452, including all three corrected
passages, every reflowed page, TOC and bibliography transition. No new layout
defect was found. Appendix A now spans printed 420–430; its placement is unchanged.

Current detailed authority:
[R1 validation report](../book/figures/phase9/r1/VALIDATION.md),
[R1 integrity/QA record](../book/figures/phase9/r1/after.json), and
[R1 evidence manifest](../book/figures/phase9/r1/files.json).
The report gives exact R1 files, commands, exits and raw logs. Earlier Phase 9
raw evidence remains unchanged under `book/figures/phase9/evidence/`.

Inherited `cybsim/latex/cybsim_book.prj` remains byte-identical, SHA-256
`f7676e703096cb769b1af27e323347f7e96fb1fbc50455982d22a2ac4c1ba4f5`, with unchanged
Git blob transition `1b11ec682461d853027e5340037d5ca75cce75b5` to
`3481d1ad381f8a44b8c4cdab66a8615164041af6`. Software production, tests,
models/specifications, experiments, VdStudy and CybSim scientific source were
not modified. Both indexes are empty; all Phase 9/R1 changes remain unstaged.
No commit, push or publication occurred. Author review remains pending.
`ROADMAP_EXECUTION_MODE = stop_after_each_phase`. **STOP. Do not start Phase 10.**

### Book Phase 9 / P9-R1 author approval and publication — 2026-10-05

This author-approved closeout supersedes the preceding pending-review states;
the original evidence and initial failed review remain historical records.

```text
Book Phase 9 — PASS / COMPLETE / AUTHOR APPROVED
P9-R1 — PASS / COMPLETE / AUTHOR APPROVED
SF-PK-01 — IMPLEMENTED / COMPLETE / AUTHOR APPROVED
METRICS CODE-READINESS — AUTHOR APPROVED
```

The independent scientific/editorial review initially reported Book Phase 9
and SF-PK-01 FAIL / P9-R1 REQUIRED. The bounded revision resolved all three
blockers: survival derivative versus positive exit density; the four-value
`detect_flipflop_matrix` return contract; and the wider `core.metrics`
namespace versus the curated `core.api` facade. Independent focal re-review
then reported P9-R1 SCIENTIFIC / EDITORIAL REVIEW PASS, BOOK PHASE 9 REVIEW
PASS, SF-PK-01 REVIEW PASS and P9-R2 NOT REQUIRED. The author explicitly
accepted these outcomes and authorized closeout/publication only.

Physical book publication completed first in
[simulation_books commit cad0f20f7825455d9ce9c659abf77ec6ca3a34f7](https://github.com/mpradovelasco/simulation_books/commit/cad0f20f7825455d9ce9c659abf77ec6ca3a34f7),
`Complete PyxCybSim Book Phase 9 metrics foundations`. Local and origin
`main` and `codex/pyxcybsim-book-phase9-closeout` all resolve to that commit,
fast-forwarded from `a5a5924734336e8bb4d9b159e30525ccfcdb00a3`.
The committed reviewed source/evidence bytes were preserved, including raw
log whitespace and existing source whitespace; no editorial cleanup or build
was performed during publication. The complete evidence manifests remain
`pyxcybsim/figures/phase9/evidence/files.json` and `r1/files.json`.

The author subsequently accepted the checkout-only CRLF materialization of
12 Phase 9 evidence text files on Windows. Git reports no modification for
those files; the published blobs match the accepted manifests and no semantic
content differs. Publication provenance uses the committed blobs at
`cad0f20f7825455d9ce9c659abf77ec6ca3a34f7`, not checkout byte hashes.
No normalization, repair or further book commit is required or performed.

Accepted PDF: **452 pages, 6,835,977 bytes**, SHA-256
`3a437498b5362575e6653a8594ad25f4019d873cb34951fa54d5b69ef6157238`.
Accepted historical evidence comprises 1018/1018 Metrics tests, five independent
examples with 32 numerical comparisons, bounded R1 API/scientific checks, both
canonical development/release builds exiting 0, and final visual QA of physical
pages 10–12, 14–16, 293–305 and 440–452. Final references/citations and overfull
boxes are clear; inherited whole-book warnings remain as recorded above.
These are retained Phase 9/R1 runs, not fresh publication tests or builds.

Publication verification checks manifests, exact staged scope, Git refs and PDF
identity. The inherited `cybsim/latex/cybsim_book.prj` is excluded from the
commit and retains its previously recorded SHA-256 and blob transition.
Software production code, tests, models, model/experiment specifications,
VdStudy and CybSim scientific source remain unchanged. The only software
publication paths are this roadmap and `pyxcybsim_next_product_stage_roadmap.md`.

Next gate: **Phase 10 — LLM-Assisted Workflows v1 Completion — PLANNED / NOT
STARTED / AUTHOR CODE-READINESS CONFIRMATION REQUIRED**. Phase 9 completion
does not satisfy that LLM/tooling gate or authorize Phase 10 execution.
`ROADMAP_EXECUTION_MODE = stop_after_each_phase`. **STOP after publication.**

## Phase 10 editorial closeout — 2026-12-03

The author admitted one editorial phase against the published PyxCybSim 1.3.0 release. The product reference is `ea0acc0e3a0767cd5c02a802cf72f9ed21d0ebfe` (tag `v1.3.0`). Software main `33638182cfb853437ec9e28ec2bd71a7abd26030` carries the subsequent acceptance and publication records. The accepted 452-page book at `cad0f20f7825455d9ce9c659abf77ec6ca3a34f7` is the parent of the local editorial candidate. Phase 7 and 7L remain accepted, Phase 8 remains complete, and P9-pre, Phase 9, SF-PK-01 and P9-R1 remain accepted.

The complete-manuscript audit identified changes in nine chapter sources. The Introduction and Guide now lead into a scientific question about the installed fixed-dose study. Architecture and Workbench explain the operational boundaries. Model construction, simulation engines, external models and ExperimentSpec now use the verified entry points and current contracts. Chapter 15 follows the same experiment from a saved declaration through a reviewed sampling change, native execution, a numerical cross-check and interpretation. Its local appendix covers optional provider/runtime configuration and restricted qualification. The new native workflow figure and table and the revised reading diagram require no new screenshot approval. Five historical Workbench images and the accepted scientific assets retain their provenance.

The book candidate is `codex/book-phase10` at `71ea6b4fb030ea2a45213223c49f1b20d41cbcce`. The two clean book builds exited 0, 78 focused tests passed, and the two saved native studies returned four outcomes each. The Release PDF contains 456 pages and 6,863,813 bytes, SHA-256 `60e2863cdf671c36eada05a1a81604e3eff7b197b938e931f425afb5679c76c5`. Geometry was checked on every page and visual review covered 192 selected pages. The [complete closeout](validation/book_phase10_editorial.md) identifies source files, exact commands, logs, warnings, scientific limits and Git scope. Author review of this book candidate is pending. The four mandatory Phase 11 repairs and the whole-book review retain their original scope.

### Historical Phase 11 prompt (superseded by the P11-pre insertion)

> Execute **Book Phase 11 — Whole-Book Editorial and Visual Review** only after locating the author's acceptance of the Phase 10 candidate and authorization to start Phase 11. Use `ROADMAP_EXECUTION_MODE = stop_after_each_phase` and `MAX_PHASES_PER_RUN = 1`. Read `AGENTS.md`, `.github/copilot-instructions.md`, `doc/guia_operativa_agentes_pyxcybsim.md`, `.github/prompts/action-execute-roadmap-phases.prompt.md`, `.github/prompts/latex-operational-local.prompt.md`, this roadmap's Phase 11 definition and mandatory repair table, `doc/pyxcybsim_book_figure_operations.md`, and `doc/validation/book_phase10_editorial.md`. Fetch and inspect both repositories, identify the accepted physical manuscript and PDF, and preserve the author's history and active worktrees.
>
> Review the complete compiled book page by page at publication size. Check terminology, coverage, repetition, citations, destinations, equations, tables, listings, captions, floats and transitions. Inventory every figure and assess technical correctness, editable source/provenance, print readability and editorial necessity. Resolve the generating source and overlaps of `fig:pkmetrics_workflow`; improve the text size of `f:cmpConnStability`, `f:pkmetricsArchitecture` and `fig:generate_cases_flow`. Verify identities on the accepted PDF. Edit the physical book's authoritative chapter/figure/layout sources, necessary derived book assets and evidence, and this roadmap. Preserve immutable acquisitions, accepted historical evidence, software and CybSim production contracts. Obtain any newly required fingerprint-bound figure approval through the figure operations procedure.
>
> Run both clean forms of the physical book builder (`powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Clean` and the same command with `-Release`). Use the applicable `tools/agent/pyxcybsim_book_figures.py verify` requests and `tools/agent/audit_book_pdf.py` for the final PDF. Record review coverage and findings, exact commands, exit codes, logs, PDF size/hash, before/after evidence for the four repairs, remaining gates and candidate Git state. Deliver for author review and stop. Leave the Preface, Phase 12 and publication/promotion for subsequent authorization.

## Handoff after P10-R1 (2026-12-04)

The author approved P10-R1, the three figures and the revised English PDF and authorized publication. The 3 h sampling comparison and first Phase 10 candidate remain part of the scientific and editorial history. The [revision record](validation/book_p10_r1.md) identifies the published candidate and approval evidence.

### Historical P11-pre prompt after Phase 10 publication

> Execute **P11-pre — Spanish Edition and Bilingual Editorial Consolidation** only. Confirm the author's Phase 10 acceptance and publication, both repository identities and separate authorization to start P11-pre. Use `ROADMAP_EXECUTION_MODE = stop_after_each_phase` and `MAX_PHASES_PER_RUN = 1`. Read AGENTS.md, the project operational guide, the roadmap execution and LaTeX prompts, the book figure operations contract, the current roadmap and the P10-R1 record. Use the published English book as the initial scientific authority. Preserve the existing English edition in the same physical book repository.
>
> Complete packages A–E above in order. Agree on a maintainable two-language architecture, a terminology glossary and a synchronization record. Submit the representative Castilian Spanish pilot for author review and obtain a decision before translating the full manuscript. Preserve mathematical, numerical, executable and declarative contracts. Localize reader-facing language and figures while retaining genuine UI labels and immutable scientific evidence. Run the clean guarded builds for both editions, inspect the independently paginated PDFs and audit scientific and editorial equivalence. Deliver sources, both PDFs, hashes, checks and unresolved decisions for explicit author acceptance. Stop before Phase 11, Phase 12 or publication.

### Historical C-only prompt superseded by the joint C/D/E authorization

> ROADMAP_EXECUTION_MODE = stop_after_each_phase
>
> MAX_PHASES_PER_RUN = 1
>
> Execute only P11-pre.C in `doc/docsource_extension_external_layer.md`, using its C1–C7 batches and the author's expressly authorized batch scope. First verify the dated pilot decision, approved candidate commit/PDF, any agreed glossary revisions, and current physical repository identities. Without the author decision and C authorization, retain AUTHOR REVIEW PENDING. Read `AGENTS.md`, `.github/copilot-instructions.md`, `doc/guia_operativa_agentes_pyxcybsim.md`, `.github/prompts/action-execute-roadmap-phases.prompt.md`, the local LaTeX operations prompt and `doc/pyxcybsim_book_figure_operations.md`. In the isolated physical book, read `editorial/README.md`, `editorial/pilot-review.md`, `editorial/glossary.md`, `editorial/correspondence.tsv` and the English and Spanish passages for the chosen batch.
>
> Edit the Spanish chapter and front-matter inputs, the minimum development composition for the authorized chapters, paired records, glossary and this roadmap. Use the accepted English manuscript, shared scientific assets, declarations, immutable acquisitions and production software as reference. Track any proposed change to scientific meaning for bilateral review. Use the canonical PowerShell builder for each Spanish development composition. Recheck the preserved pilot with `build.ps1 -Clean -Target es-pilot` and `python editorial/check_pilot.py --pyx-root <primary-checkout> --english-aux <fresh-English-aux>` in the matching environment. Use the project's monitored wrapper for logs and `tools/agent/audit_book_pdf.py` for newly rendered pages. Record source identities, affected examples and labels, findings, term decisions, evidence class and unresolved issues per batch. Stop at the authorized boundary and submit the result for author review. D/E, Phases 11 and 12 and publication require separate decisions.

### Historical C/D/E handoff for author review

Review the complete candidate identified in the P11-pre submission above, its glossary and its reconciliation register. Record acceptance or return a list of changes with chapter, section or semantic label. The current campaign ends at this decision. Phase 11, Phase 12 and publication each require subsequent authorization.

## P11-pre.E-R1 · Focused bilingual acceptance review · 2026-12-04

**PASS / COMPLETE · AUTHOR REVIEW PENDING.** A/B remain approved. C/D/E are implemented and validated. The author accepted the general translation approach, complete coverage, shared-resource architecture and print style, endorsed the independent scientific findings, and authorized E-R1 as a single bounded phase. The preceding review copy and its evidence remain at physical book 45a1f4d8c59ea799e222214db8c7ab6bd26a8269 and roadmap b5c49bd6425f967c1f7258ad9f6c007bbe4048df. The two candidate branches are codex/p11-pre-ab.

The revised complete book is **simulation_books@8db2b45b471539bfefea7ae793495880e50a8bf6**. Its pyxcybsim/editorial/revision-er1.md, reconciliacion.md, glossary.md and evidencia/er1/ record the passage review, scientific criteria, import inventory, screenshot provenance, physical page inspection and native build logs. The Spanish Release PDF is pyxcybsim/build/es/pyxcybsim-libro-es.pdf, 498 pages, 7,718,137 bytes, SHA-256 7486df4b0f7a78d2683dcbebae2951a67752fe65559256376bb54fa15c2d1c1d. The accepted English PDF remains 467 pages, 7,672,415 bytes, SHA-256 0fef116d785a15a03140469c1874e856f3fee88297d47eaee10b8aa2f18e997e. Both published main refs were fetched and confirmed at book 51b62e31c23919b1c3fe2b1fb9395f53776694d9 and software 5711351b8b6dcf2e3c3c426016024ac66d5f4332.

E-R1 corrected 90 Spanish passages in 62 paired sections across nine sources. Corrections include agreement, elastance, ODE/DAE terminology, piecewise smoothness and ZOH, execution versus dosing, overrides and output-unit precedence, Monte Carlo sampling and advanced customization. The accepted English scientific text and software were preserved. All four canonical clean builds passed, including both Release guards. Source and compiled audits retained 739 corresponding sections, 221 mathematical blocks, 419 shared listings and 261 numbered semantic labels. Both English rebuilds reproduce all accepted pages visually. Both Spanish builds agree on every page. All 498 Spanish pages have the five 432 × 648 pt page boxes and rotation zero. The only bodyless page is the intentional verso 22. Of the 498 pages, 111 differed from the previous candidate; all of these and the affected neighbors were inspected. No new clipping, overfull boxes or unresolved references or citations were found.

### Phase 11 handoff and acceptance gates

| Bilateral review | Acceptance evidence required |
|---|---|
| R01–R05 | Specify continuous evolution, finite inputs and exact dosing jumps; qualify positivity for forcing, ZOH, observables and balances; distinguish vector field and transition operator. Separate product users, scientific Python authors and contributors. Document reproducible user-facing instructions and justify internal labels. |
| R06–R12 | Retain the four mandatory figure repairs (1.1, 3.1, 4.1, 7.2), verify historical module names and fix the three illustrated dictionary quotes in 7.3. Reassess TOC, portrait rotation, blank pages and folios. The five 1.2.0 screenshots depict valid 1.3.0 operations. Historical approval, acquisition, pixels, derivative and manifest identities remain distinct. Any replacement requires the full approval lifecycle. |
| R13–R18 | Reconcile the two-panel depot/central caption, divided English word, relative study-chapter destination, sign of the outgoing diagonal, individual historical references and the four distinct file roles in each external declarative example. |
| R19–R21 · high | Map origin–destination parameter names to destination-row/origin-column matrix entries. Qualify terminal behavior by excitation, observation and continuing input. Replace the incomplete stability argument with the substochastic proof and test a dissipative disconnected network and a conservative trap. Coordinate with R07 and R16. |
| R22–R23 | Distinguish dimensional molar mass from dimensionless relative molecular mass; preserve the similarity transformation and literal software identifiers. Separate trajectory linearization, fixed equilibria, affine drift and the declared additive hybrid model. |
| R24 · high | Seven shared reader-facing listings use a historical import. The official 1.3.0 portable interpreter reproduces the failure and verifies core.api.ureg and day-to-hour conversion. Repair the manuscript source once per occurrence; run standalone and context-dependent examples with their documented prerequisites. |
| R25 | R25-A corrected in E-R1. R25-B remains open for natural Castilian scientific prose, terminology, headings and cross-language meaning in each chapter. |

Retain the historical layout obligations alongside the numbered register. The English architecture-table height warning, historical vdis/acc labels, visible escaped underscores, listing divisions, a sparsely occupied final bibliography page and inherited underfull warnings are documented. Confirm or dismiss LTI appendix citation-token residue with source and visual evidence. Reassess inline identifiers, chapter transitions and the TOC in both languages after repairs. The Spanish index spacing and the absence of the architecture-table overflow have bounded evidence in the present edition. The book report records each obligation using the agreed status categories.

The remaining decision is final author acceptance of the bilingual baseline with the disclosed scientific and reproducibility limitations. Publication and promotion require subsequent authorization. After acceptance, either language may originate a substantive improvement. Phase 11 must reconcile the corresponding passage, validate both editions and record the joint decision. Phase 12 also requires both editions. **Phase 11 — NOT STARTED. Phase 12 — NOT STARTED. STOP for author review.**


## P11-pre final acceptance and publication · 2026-12-04

The author approved P11-pre.A, B, C, D, E and E-R1 individually. The maintained bilingual baseline has been published by fast-forward at simulation_books@4a8288c695ce0691d235a6e5c9893e7ab0962b20, following review of book 8db2b45b471539bfefea7ae793495880e50a8bf6 and roadmap 6b28b208c3f6ab673cbc31825cb2f85947536263. The reviewed software remains v1.3.0 at ea0acc0e3a0767cd5c02a802cf72f9ed21d0ebfe. The historical approvals through P10-R1 and the subsequent review evidence remain in Git.

The binding record in the published book is pyxcybsim/editorial/aceptacion-p11-pre.md. It identifies the reviewed source tree, both PDF byte identities and both evidence archives. Default English and Spanish target builds each passed clean Development and Release checks on isolated full bilingual checkouts of the review commit. All rendered pages matched the author-approved English and Spanish PDFs. The structural checks retained 739 corresponding sections, 221 mathematical blocks, 419 listings and 261 semantic labels. Both languages may originate changes; scientific data and executable examples remain shared. Reconcile substantive changes in both editions, with independent localized prose, graphical derivatives and natural pagination.

**Phase 11 — READY FOR AUTHOR EXECUTION AUTHORIZATION / NOT STARTED.** The detailed historical E-R1 handoff and all R01–R25 findings remain operative. The five coordinated work areas are:

1. Scientific and mathematical reconciliation of R01–R03, R16 and R19–R23, plus findings established by the whole-book review.
2. Technical correctness and reproducibility. Address R24 early, distinguish executable examples from contextual fragments, and validate the seven shared listings in their actual contexts against the supported product.
3. Pedagogy and scientific language in both editions. Preserve distinct scientific-user and developer routes. R25-A is complete. R25-B now includes five verified printed-page observations (42, 50, 52, 77, 80), system-core realization and the right-hand side of differential equations.
4. Graphical repairs and bilingual localization, including Figures 1.1, 3.1, 4.1 and 7.2, Figure 7.3 dictionary syntax, current metric-module names and authentic screenshot provenance.
5. Whole-book visual review after substantive edits. Include architecture tables, equations, escaped underscores, historical citation tokens, long identifiers, listing divisions, float-induced blanks, contents, bibliography, inherited underfull warnings, page geometry and rotation. Spanish physical page 22 presently serves a structural purpose.

**Phase 12 — NOT STARTED.** Final acceptance of the first edition remains a separate future decision.

## Phase 11.A–E · Local editorial checkpoint · 2026-12-04

The author authorized Phase 11 on the published bilingual baseline. Both repositories use local `codex/book-phase11` branches. The starting book and roadmap commits are `4a8288c695ce0691d235a6e5c9893e7ab0962b20` and `e0c05c50bbcd2606d5a2e22c347e5d80a113cb45`. The maintained product reference is PyxCybSim 1.3.0 at `ea0acc0e3a0767cd5c02a802cf72f9ed21d0ebfe`.

The physical book candidate is `simulation_books@0ddfe4f700018291c31b14cbe45d6451421de155`. Both saved PDFs were built from the manuscript at `69e6cf9b583bac40dd8c96a4b59ee27ebf500b09`. Its working ledger, bilingual dispositions, chapter coverage, Spanish page guide and build report are in `pyxcybsim/editorial/phase11/`. The evidence archive SHA-256 is `4d327c287a01f77b125dfc12ff0503f5ecc86a2a9397b30f6bbf14f5aeda7f21`.

| Candidate Release | Pages | Bytes | SHA-256 |
|---|---:|---:|---|
| English | 467 | 7,537,335 | `112dc0ff94bd2ad234a466cbdd06c1ebec9831ea12014123239cfe1d541590a0` |
| Spanish | 499 | 7,714,864 | `d68c30f4b9d65db6df358bd3a383e2c243a7244763b9509a89381dee0f86201a` |

Both clean Development and Release builds passed. The two manuscripts have 739 corresponding sections, 222 mathematical blocks, 419 paired listings and 262 numbered semantic destinations. All 966 PDF pages passed the mechanical checks for geometry, rotation and internal link targets. Eight screenshot verifications reproduced the approved images in their applicable environments. The release Python and real system R/PKNCA ran the corrected validation examples. The candidate archives evidence for 36 distinct printed blocks and reports scope independently for each remaining block.

**Phase 11 — IN PROGRESS.** The chapter ledger records the work completed under 11.A–E. The sequential bilingual reading, remaining example and workflow verification, individual inspection of 934 pages, full correspondence sign-off and adversarial review remain open. The next work proceeds on the existing local candidate. Author review of a completed phase and publication await those checks. **Phase 12 — NOT STARTED.**

## Phase 11.A–E · Second local checkpoint · 2026-12-04

**Phase 11 remains in progress.** The candidate book is `simulation_books@2290ced33943e6fc5b37bd60f4ad0bbc4586bb37`. The English and Spanish PDFs were compiled from `49ff62e3c98b714ed2ef4051a74aa79e3642156e`. The page guide, test results and outstanding findings are in `pyxcybsim/editorial/phase11/continuacion-v2.md`. The accompanying archive `continuacion-v2.zip` has SHA-256 `b00d4df75b9c535561fd9b14cc9b3a5d6161c32a4f54f544aa08fe6ca3552321`.

| Candidate Release | Pages | Bytes | SHA-256 |
|---|---:|---:|---|
| English | 468 | 7,542,815 | `3d7c302208758777fd4318ab998654057dd0ff1f9f985d3c5d075f6c1095b461` |
| Spanish | 499 | 7,716,958 | `12b7ba4d563cf98ceefa06bbb218049aea64bd59747d69a6086bd933e71eacb7` |

Both manuscripts have had a consecutive reading of the notation and Chapter 1. Chapter 7 now explains the scope of local seeds and subject identifiers. The book's corrected sweep notebook ran from a fresh kernel. The system-R example in Chapter 11 passed with R 4.6.2 and PKNCA 0.12.1. Embedded R initialization timed out in rpy2 on Windows. The evidence identifies 72 executed printed blocks, 226 resolved named imports in 82 blocks, and 44 visually examined pages across both current PDFs. Each page carried over from a previous reading has an identical rendered image.

All four clean builds, both PDF audits, the bilingual source check and the check of 262 numbered destinations passed. The next sequential reading starts at Chapter 2. A further 347 blocks require appropriate checks, 923 pages await visual inspection, and 69 English and 54 Spanish underfull warnings await disposition. Whole-book reconciliation, R05/R25-B, final adversarial review and submission to the author remain pending. Phase 12 remains a later milestone.

## Phase 11.A–E · Third local checkpoint · 2026-12-04

**Phase 11 remains in progress.** The book candidate is `simulation_books@ade8e31387e3476960c2db4c3f95ff20cef6ee6a`. Both PDFs were built from `90fb9d82114c4278b90cdbd8ec258b78f91e779a`. The Spanish author guide in `pyxcybsim/editorial/phase11/continuacion-v3.md` locates each change in both editions. The accompanying 77-entry archive has SHA-256 `dc6f09dc30d8ea8101dc1cc4e13ada99606e2d7ce7473587e3dd0cef14b25698`.

| Candidate Release | Pages | Bytes | SHA-256 |
|---|---:|---:|---|
| English | 468 | 7,543,783 | `4f0fdee2ce07ffedc4feec5ed30edd826384634ff6a1c50a1b3b3f75f29048bb` |
| Spanish | 499 | 7,718,857 | `ef8924806e013134352f43b6c101b0a4b55db39e866ca278e3e42052e9f52f75` |

Consecutive reading now covers the notation and Chapters 1–3 in both editions. The released Python ran both Chapter 2 runner paths, and an external FMU driver was generated and imported. Independent analytic examples checked the Chapter 3 statements on algebraic constraints, unequal sampling intervals and unobserved rotation. Chapter 11 blocks 38, 40 and 41 ran with embedded R 4.6.2 through rpy2. The printed package check now preserves its string arguments in a single R cell. The spreadsheet used synthetic tables.

All four clean builds passed. The audits cover 17 bilingual units, 419 paired blocks, 262 numbered destinations and 967 PDF pages. Execution evidence covers 77 blocks. Individual visual evidence covers 19 English and 24 Spanish pages in this candidate after comparison of rendered page hashes. The next reading starts at Chapter 4. There are 342 blocks and 924 visual page inspections outstanding, alongside 69 English and 54 Spanish underfull warnings. The current layout splits the example in §11.8. The whole-book reconciliation, R05/R25-B and final adversarial review remain open. Phase 12 has not started.

### Phase 11 bilingual review, fourth local checkpoint, 5 December 2026

The book candidate is `simulation_books@0854f9ea9418cc1462093335e38f48a7fb55bcfd`. The two Release PDFs were built from `987f135a3e74d172ad3aba3ab289311638d16cae`. Consecutive reading reached the end of §5.2 in both languages. The fourth guide in `pyxcybsim/editorial/phase11/continuacion-v4.md` records inclusive source ranges, physical PDF pages, test scope and remaining issues. The accompanying 91-entry archive has SHA-256 `7ea8599bb3038412e8064704b32a2115407549e86d803c085577476f4317028e`.

| Candidate Release | Pages | Bytes | SHA-256 |
|---|---:|---:|---|
| English | 467 | 7,541,571 | `76a28552dfcb73e6008d0f017d2fd7ba17c03943cabe8b3d1efc13db98a01fdf` |
| Spanish | 499 | 7,717,129 | `9faba17f7232bb585c79322d138e9e9e0a4b24ab7450f54def2ff857f14d7bbe` |

The released Python verified all three model builders and reproduced the Chapter 9 grouping of 18 cases into 12 distinct compiled keys. The serial and joblib runs produced matching times and state trajectories for the same 96 case keys. FMPy executed the shipped Ryu2022 FMU. Other checks exercised synthetic external outcomes, notebook generation, the native sampling comparison and a simulated Assistant provider. The full notebook, direct OpenModelica and R were outside the runtime evidence of this checkpoint.

Four clean builds and the two PDF audits passed. The numbered destinations match across both books. Of 419 shared listings, 128 have evidence appropriate to their class. Of 966 pages, 58 have individual visual evidence, including 24 carried forward by identical page-image hash. Table 4.1 now repeats its header at the page break in both editions. The title and package cell in §11.7.3 stay together, and the complete §11.8 listing fits on one page per language. The next consecutive reading begins with §5.3. The checkpoint leaves 291 listings, 908 page inspections, 71 EN and 56 ES underfull warnings, R05/R25-B, whole-book reconciliation and final adversarial review open. The author review and publication follow completion of Phase 11.

### Bilingual review checkpoint v5 · 5 December 2026

The paired reading covers Chapter 5 through its three local appendices. It resumes at the opening of Chapter 6, physical pages 132 EN and 140 ES. The book candidate is `eb13b59ee482a3bd701553fb5d2e2a919ae8f49c`, with source and checker commit `383c4ebed207ac998a4fe6f707c7c949f8c4c216` and PDF commit `57a2521edf43448d333069d84f409b4819735072`. Product reference v1.3.0 remains `ea0acc0e3a0767cd5c02a802cf72f9ed21d0ebfe`. The book records the source ranges, commands, result classes and viewer pages in `pyxcybsim/editorial/phase11/continuacion-v5.md`.

The Chapter 5 checker reproduced both printed model declarations, the nonlinear scalar-input correction and the linear and nonlinear Straube examples on the distributed interpreter. The largest ODE/split discrepancy in the printed hybrid example was 0.00325096 mg. Two real FMPy entry points agreed on the shipped Ryu2022 arterial mass. A separate synthetic concentration profile gave an AUC of 5.95 mg·h/L and survived export and reload. The Chapter 14 direct OpenModelica example failed to extract its requested variable from both result files. The full tutorial retrieved the alternative variable and returned two 101-point series. The generated real driver ran the shipped FMU. The Assistant command exercised the real argument parser with a simulated managed session and GUI.

The four clean TeX builds, 17 bilingual unit checks, 262 compiled destinations and both PDF audits passed. The English PDF has 466 pages, SHA-256 `880ad31d03f63dce3adabfbdc03d9daa6bc2b955756a063a3f7ef693e8d879dd`. The Spanish PDF has 496 pages, SHA-256 `f1dd9a41392c3e65fd5bd2ae50b775d8627a08570d210f8ecbacfc6540c2e5c9`. The v5 evidence ZIP contains 73 entries and has SHA-256 `039639742c73628a7422cb2073ac72e4aa60ca8be181f0f41d25d664f332b2c5`.

The listing ledger accounts for 176/419 entries, including the reproduced OpenModelica extraction failure. The page ledger credits 16/466 EN and 23/496 ES on these exact renderings. It leaves 450 EN and 473 ES inspections open, alongside 72/57 underfull warnings, the English page break at 292–293, the remaining mathematical derivations in Appendix A, R05/R25-B, final reconciliation and adversarial review. Comparison with the published correspondence register still exits 1. Phase 11 is in progress. Author review, publication and Phase 12 remain pending.

### Bilingual review checkpoint v6 · 5 December 2026

The paired reading covers Chapter 6 and its three local notebook appendices. It resumes at the opening of Chapter 7, physical page 182 EN and 192 ES. The book candidate is `ac312f0c014de24fac588cd9f698a61d73f7febe`, the reviewed sources are `22e49bc5016f75a8d32a77206ff6cb71f094413a` and the candidate PDFs are `7122e4f989ba6cbabb5a4fdc5421a8e412384a05`. The source ranges, classifications, exact numerical results and reproduction commands are recorded in `pyxcybsim/editorial/phase11/continuacion-v6.md`.

The Chapter 6 checker compared the three numerical engines, serial and parallel trajectories, unit conversion, analytic infusions and state jumps using the distributed 1.3.0 interpreter. On the specified 321 reporting times, the 20 mg/day Straube infusion for 24 hours differed from the piecewise matrix exponential by 0.4980675 mg on the uniform grid and by about 3.02 × 10⁻¹⁴ mg with the switch explicitly included on the hybrid and exact grids. The nonlinear and hybrid engines returned pmol when the initial state was converted to pmol. Chapter 5's remaining templates and expanded VS Code command were verified against release sources.

OpenModelica exported three FMI 2.0 interface combinations and ran the single and batch biCmpPK examples with 101 samples per case. The compiler reported incompletely specified initial conditions. Two printed wrapper variants compiled and reproduced the table values against synthetic target models. The shipped FMU completed export and reload, the Workbench internal service blocked an external declaration, and a separately generated real driver ran the FMU. The expression integration gate used the fake backend. No complete notebook or R run was added at this checkpoint.

Both final clean development builds and both clean Release builds passed, along with checks of 17 source units and 262 numbered destinations. The English PDF has 466 pages, SHA-256 `06c1ff5592a4c9b9049523f2d2580712e25563b12a23240d0af4317bb0003eb9`. The Spanish PDF has 496 pages, SHA-256 `bb2df9107e97c52389dd15943bfe056be27a0303403e1d143f3e6fa617db79ab`. The evidence ZIP contains 160 entries, SHA-256 `e78754f18e7c8e342174a8e01174f58a4dff27808ff8318bdf1e0eb96efe413d`.

The listing ledger accounts for 270 of 419 blocks, including the previously documented extraction failure. The visual ledger credits 28 EN and 35 ES pages. The comparison call closes on EN 292 and the Spanish source table reads “Modelo” on ES 130. A closing parenthesis still opens ES 130 and EN 363. There are 438 EN and 461 ES pages pending, 72 EN and 58 ES underfull warnings, and 149 blocks pending. Comparison with the published correspondence register still exits 1. Appendix A, R05, R25-B, final reconciliation and adversarial review remain open. Author review and publication await completion of Phase 11. Phase 12 has not started.

## 2026-12-06 · Bilingual book review through Chapter 8

The Phase 11 candidate now includes a consecutive reading of Chapters 7 and 8 and their local notebook appendices in English and Spanish. Chapter 9 begins on physical pages EN 266 and ES 279. The book candidate is `21bae30c37537b4f00dc267a32263cd5c6519ddb`, the reviewed manuscripts are in `3c6b7c8bb92b6670b77989850de5c9e82952ea80` and the final PDF pair is in `c05856403e9f1013f79ccfb77855d0baf56c5f54`.

PyxCybSim 1.3.0 rejected the treatment arm when it was passed as a model parameter. The corrected examples retain it in the case metadata. The 24 trajectories were compared with an independent piecewise matrix exponential at 73 time points. The largest absolute difference was 2.84 × 10⁻¹⁴ mg. Joblib threads shared the model's Pint unit registry. Chapter 8 reproduced 120 saved values from three subjects and four observables, with a maximum absolute difference of 0 nM. NONMEM retained the notebook's event amount in mol and PKNCA converted the same dose to nmol. The CSV and Excel results were written and read back. The portable installation lacks openpyxl. The equipped environment built the analysis request using R 4.6.2, rpy2 3.5.11 and PKNCA 0.12.1. R issued locale warnings at startup. The full NCA run is documented at v3 and the OpenModelica and FMU exercises at v6.

Clean development and Release builds passed for both languages. The two PDF audits, 17 paired source units and 262 numbered destinations passed. The English PDF has 465 pages and SHA-256 `3070d5c89dccb4bdbd5c75d807eaa9c1164eaa1fa9539ab27881a0d7250d5fe6`. The Spanish PDF has 494 pages and SHA-256 `edf085859d247bede161ffd759ddf224446548c71d4e805083a21a8d9798d5c6`. The 156-entry evidence archive has SHA-256 `cc11761be43e439d65b365b2ca8d684a6d575c4b130a8bca7f247012376c9ad0`. It includes saved native build transcripts, page and listing ledgers, scientific checks and the diagnostic runs.

The ledger now accounts for 309 of 419 blocks, including the previously documented selector failure. There are 3 blocks pending in Chapter 2, 34 in Chapter 11 and 73 in Chapter 13. The visual ledger credits 48 English and 43 Spanish pages. The previous isolated closings on ES 130 and EN 363 have been corrected. Remaining work includes the other 417 English and 451 Spanish pages, Appendix A with its scientific reference and producer, R05, R25-B, final bilingual reconciliation and adversarial review. Comparison with the published correspondence register still exits 1. Author review and publication await Phase 11 closure. Phase 12 remains pending.

## 2026-12-06 · Bilingual book review through Chapter 10 and the PK metrics appendix

The consecutive reading now covers Chapters 9 and 10 in both editions, including the Chapter 9 notebook appendix. The general Appendix A was also read alongside Chapter 10, the original scientific reference, its M0 corrections and the two release metrics modules. The reviewed source commit is `316c056fa0928a3116daead2aef935ac5035b1dc`. The two Release PDFs are in `6c1a552e8b88253f03be9b68d638a7a8397f6cd6`. The book candidate and its editorial evidence are in `b650d0847b880538b3e188f3424484c61f7d25a1` on the local candidate branch.

The Study API examples reproduced all 23,040 stored central concentrations from twelve trajectories with a maximum absolute difference of 0 nM. Preprocessing, the grouped input matrices, the baseline receptor input and the exact depot bolus were checked against 1.3.0. All 23 code cells of the saved notebook executed, including the serial/joblib comparison. Eight focused metrics test files yielded 757 passes, six deselections and two warnings. The two Chapter 2 launchers were checked with GUI creation stubbed. The separate generated Chapter 2 driver ran the shipped Ryu2022 FMU using FMPy, returning eight samples. The previous R and OpenModelica runtime evidence remains at its original checkpoints.

The four clean builds, the 17-unit source audit, the audits of both PDFs and the matching of 262 destinations passed. The English PDF has 465 pages and SHA-256 `c5ce415fe0e6fe45a34700d35e99e7aff2d757736a5e07209387098ee05dd369`. The Spanish PDF has 493 pages and SHA-256 `0ba13561043ad27d7129526204ed0f6fab383bd13823a7d9d7406b37077fdff2`. The 95-entry evidence archive has SHA-256 `ee70c4569754a4f3970e5ecd51deea7bb5fbbcfc86e21a98cd583da04f927071`.

Of 419 listings, 312 have individual evidence appropriate to their class, including the historical selector failure. There are 34 pending in Chapter 11 and 73 in Chapter 13. The visual ledger credits 61 English and 56 Spanish pages. The two requested English page breaks have been inspected in the final layout. The Spanish workflow diagram on physical page 322 still has English labels. The published correspondence check exits 1. Resume at the opening of Chapter 11 on physical pages EN 304 and ES 321, printed pages 284 and 299. R05, R25-B, the remaining visual and bilingual checks, adversarial review and Phase 11 closure are pending. The checkpoint follows the continuation context rule. Phase 12 and publication await the applicable review gates.

## 2026-12-06 · Bilingual book review through Chapter 11

The consecutive reading reached the end of Chapter 11 in both languages. The revised manuscripts, glossary, bilingual checks, listing inventory and R verifier are in `7a1767ee1adaab3c193d548565fae1e967d6c6a9`. The two Release PDFs are in `d8050b422be47195775e5128da875ee0a76a48ab`. The candidate book and its editorial record are in `9e89ee5cbf94f3b9d41d4f8d4591070950603ac8` on the local candidate branch.

Real R 4.6.2, rpy2 3.5.11 and PKNCA 0.12.1 reproduced the nine first-day values through the embedded adapter, Rscript and IPython. Independent trapezoids and peak checks agreed. Three terminal extrapolations were unavailable because the peaks occurred at the final sample. The two-interval analysis retained six rows. Two paired IV and EV cases from the distributed workbook and the finite-window integral of a one-state model were checked separately. The 43 focused tests passed with two warnings. The notebook setup was used selectively to avoid invoking package installation. The product and distributed notebooks remain unchanged.

The four clean builds, 17 paired units, both PDF audits and 262 destination comparisons passed. The English PDF has 460 pages and SHA-256 `ded139a0692a2e716728720b22a28020c845d92d69353d912502c510049b6696`. The Spanish PDF has 485 pages and SHA-256 `fcf9bd416620ae0e7941b16dace7b3c89e946db3b6a556c8847e259b00e8846c`. The 95-entry evidence archive has SHA-256 `af0c987144bdc0c208e7f3834345eda81e51074b4319bd915539684307f03a55`.

All 42 Chapter 11 listings have evidence appropriate to their class. Of 419 listings, 346 have evidence and 73 in Chapter 13 remain pending. The visual record covers 61 English and 60 Spanish pages. The Spanish labels of (11.1) were checked on page 322. Revisit the last arrow of Figure 11.1, file names and split identifiers. Resume at line 1 of Chapter 12 on physical pages EN 341 and ES 357, folios 321 and 335. The published correspondence check exits 1 pending reconciliation. R05, R25-B, the remaining bilingual and visual reviews and the adversarial review remain open. This checkpoint follows the context rule. Phase 11 is in progress. Author review, publication and Phase 12 remain pending.

## 2026-12-06 · Bilingual book review through Chapter 12

The consecutive reading covers Chapter 12 and its local appendix in both editions. Chapter 11 received targeted layout corrections, including the final arrow in Figure 11.1. Sources and editorial checks are in `94b7fc60a42653c9d1d8a5c51337f2c4c4d2fba2`, the Release pair in `109468bb31124c3570a24f5577df18777a7e0e27` and the book evidence in `357886d07213cc1f2a8156b7e06bfc709a82c219`. Both main branches and the scientific product remain unchanged.

The 97 focused tests passed with two warnings. Two fake-first tutorials and two selected real-runtime tutorials passed. Real OpenModelica produced separate FMI 2.0 ME, CS and combined exports and ran the individual case, both 101-sample biCmpPK cases and the table-driven wrapper. At 1 and 3 seconds the wrapper returned the preceding levels in this run. The verified selector was `central.c[lvchems.MD]`. The historical figure retains its original CybSim revision. FMPy reproduced the arterial mass table and the two short entry points. The executed notebook contains a real FMU call and a separate synthetic batch with one intended failure. The synthetic unit mismatch was rejected and the trapezoidal area was 5.95 mg h/L. All 26 listings have evidence, including two unchanged templates verified in v6.

The four clean builds, 17 paired units, both PDF audits and 262 destination comparisons passed. The English PDF has 459 pages and SHA-256 `2605d93f416d89524cba46fac03fc09842feb537cf2251576025362873dc39fa`. The Spanish PDF has 485 pages and SHA-256 `1ccc02604ff4b9d54f88ca27ec1ba725ceff7d55ccb0f0a3aea40631cac0580c`. The 137-entry archive has SHA-256 `6cd93fda2658dcc8645f05d0ba969ba9b817f7d240004614759ba9194d2b76a7`. The visual ledger covers 72 English and 71 Spanish pages, including only exact image matches for transferred inspections.

Resume at line 1 of Chapter 13 in both editions, physical pages EN 366 and ES 384, folios 346 and 362. Of 419 listings, 346 have evidence and 73 remain in Chapter 13. The published correspondence check exits 1 pending reconciliation. R05, R25-B, remaining page inspections, figure checks, adversarial review and final validation remain open. This checkpoint follows the context rule. Phase 11 remains in progress. Author review, publication and Phase 12 are pending.

## 2026-12-07 · Bilingual book review through the Chapter 13 reference tutorials

The consecutive reading covers Sections 13.1–13.17 and the first local appendix in English and Spanish. The book candidate records the sources and checks in `9cc138cefc17da2c69044a01328a289e6e73bff1`, the Release pair in `c66906b42493393a32d0c3ae34de86eee9dca7d4` and the report and archive in `1f422c69eb700da9e9ea793d5b0f82c2d3020bd8`. The scientific reference remains v1.3.0. Neither main branch, the product declarations nor the distributed notebooks changed.

All 192 focused tests passed with two warnings. The six internal and two external notebook copies ran in full. The first OpenModelica notebook execution with adjacent modules returned exit code zero but reported failure. The managed retry and the FMPy notebook both reported success. The maintained drivers produced eight FMU records including four event records and 101 direct OpenModelica samples. Separate simulated runs checked the export inputs and the 25 hourly expression samples converted to table times in seconds. Independent matrix propagation verified four fixed-dose cases and their sampled metrics. Tutorial 05 exports central amount in mg under CONC. Identifiers and time units need reconciliation before analysis. This checkpoint tested the tables without running PKNCA or NONMEM.

The four clean builds, both PDF audits, 17 bilingual units and 262 destination comparisons passed. The English PDF has 457 pages and SHA-256 `1a407aaf1f440b116960a26969dd5abfaad8d2eb0c0ac291b8c69342953dfb24`. The Spanish PDF has 483 pages and SHA-256 `9e6aaceeeab2638f1a1e68244eb140cedc081740b780ac5c8ae3241e7305914d`. The 123-entry evidence archive has SHA-256 `ec33b73af7ed54372c26cde2542b673efe193df9e16f4e89edb5557ffcac02f4`. The visual ledger credits 83 English and 82 Spanish pages, including 71 and 70 exact image matches respectively.

Resume at the heading of the second local appendix of Chapter 13, line 1199 EN and 737 ES, physical pages 396 and 415, folios 376 and 393. Evidence covers 401 of 419 listings. Blocks 56–73 require review. The published correspondence check still exits 1 pending reconciliation. The context rule requires this checkpoint. R05, R25-B, the remaining reading and visual inspections, figure checks, adversarial review and final validation remain open. Phase 11 is in progress. Author review, publication and Phase 12 are pending.

## 2026-12-07 · Bilingual book review through the end of Chapter 13

The second local appendix now distinguishes accepted syntax, general validation, model binding and execution. The English and Spanish reading covers B.1–B.8. Book candidate commits `63722cb08ce6953a4d38dbb8c1d7e321ea838dd7`, `7ebcf3d46f063e86cdebd4f6e28672f12ba74b64` and `a7647ecc84d702927be873a768c8b0b88b203ffa` record the source changes and checks, Release PDFs and v12 evidence respectively. Both main branches and the scientific reference v1.3.0 are unchanged.

All 662 focused tests passed with two warnings. The editorial check verified listings 56–73 according to their roles. Independent matrix propagation and trapezoidal integration gave 0–4 h areas of 6.852476 and 22.841587 mg·h/L for the 30 and 100 mg IV cases. Model binding caught the omitted target_cmt in the dynamic export. Separate checks verified the residual error columns and the ten concentrations and two individual areas per occasion. FMU and OpenModelica checks used simulated runners. This checkpoint did not rerun real engines, notebooks, R, PKNCA or NONMEM. Evidence now covers 419 listings by class, including 401 retained by source identity and digest.

Both development builds, both Release builds, the PDF audits, 17 paired units and 262 destination comparisons passed. The English PDF has 458 pages and SHA-256 `56b487259ed8f592141b39c9e42437c2dcb8f01934408c2cf4860b1d340ec644`. The Spanish PDF has 483 pages and SHA-256 `70650f6177c01c73434ded1387922fe6f60937ffeee476c55132ddb1d6279ead`. The 88-entry v12 archive has SHA-256 `2211ab6873b865f418b3146e8d77ade936aa7ef6830b3795066248a82024d248`. Visual checks cover 97 English and 99 Spanish pages, including 71 and 73 identical images from v11.

The context checkpoint falls at the start of Chapter 14, line 1 of `12_pyxcybsim_workbench.tex` in both languages, physical pages 410 and 429, folios 390 and 407. The published correspondence check still exits 1 pending reconciliation. R05, R25-B, Chapters 14–15, figure review, visual inspection, adversarial review and final validation remain open. Phase 11 continues without author delivery, publication or Phase 12.

## 2026-12-07 · Bilingual book review through the end of Chapter 14

The review covered Chapter 14 in both languages and revisited the corresponding first steps in Chapter 2. Book candidate commits `8615355831ddf02f61f774707b50bed23b94c892`, `c07ad15b5c325a2c864d94184613c1095330c6a6` and `9648a2bf8f0d0a48eabd7d8179309214dfab3a04` contain the sources and checks, Release PDFs and v13 evidence respectively. Both main branches and the scientific reference v1.3.0 remain unchanged.

All 132 selected tests passed with two warnings and two deselections. Offscreen Qt controls from the portable distribution confirmed the roles of Diagnostics, Messages and Execution. After a failed run Monitor retained the previous successful result. A synthetic table exposed a peak in row 501 that appeared only in the complete CSV. A separate check exported the second of two synthetic notebook captures without starting a kernel. The external declaration passed binding and was blocked by the internal execution service.

The revised E4 listing successfully extracted central.c[lvchems.MD] for both real OpenModelica cases, each with 101 samples from 0 to 86,400 s. OpenModelica reported incompletely specified initial conditions in both runs. The historical extraction failure remains documented. Evidence covers all 419 listings by class, including 418 retained by identity and digest. This checkpoint did not repeat FMU simulations, notebook execution, R, PKNCA, NONMEM or provider calls.

Both development and Release builds, PDF audits, 17 paired units and 262 destination comparisons passed. The English PDF has 458 pages and SHA-256 `ff08d8ba60b59854fbafd680955ed97a7b70726f56b3afa0932ad5657937755e`. The Spanish PDF has 482 pages and SHA-256 `b20f6ab503d2ea658e08ff9bd010e0c515d65602c9f52d0274b1691130208424`. The 84-entry v13 archive has SHA-256 `eb24e0dce5752eaf9609a482fff785813d60dcd191df713816a18d9986647b3e`. Visual evidence covers 119 English and 123 Spanish pages, including 95 and 97 images identical to reviewed v12 pages.

Resume at the beginning of Chapter 15, line 1 of `13_llm_support.tex` in both languages, physical pages 427 and 448, folios 407 and 426. Only the layout of those opening pages was inspected. The published correspondence check still exits 1 pending reconciliation. R05, R25-B, the remaining reading, figures, visual inspection, adversarial review and final validation remain open. Phase 11 continues without author delivery, publication or Phase 12.

## 2026-12-07 · Chapter 15, bibliography and bilingual comparison

Both editions have now been read through Chapter 15, including their local appendices and the scientific appendix read with Chapter 10. The v14 book commits are `439d55861573a084210ca22fdfa605df40a74936` and `e4e70bbc4218a25c436bdaa5d6fc4259ad8bc2dd` for sources and checks, `544497d41e2174c0bf54987951974cccd5156346` for the Release PDFs and `c0787f3001972502543583126b4abf930cf524fd` for the report and evidence. Both main branches and the scientific reference v1.3.0 remain unchanged.

The portable distribution ran the original and revised native studies with four cases each. Adding a 3 h observation preserved all 56 original rows and dose events. Four of the eight new observations were concentrations. The 30 mg sampled AUC changed by −0.06432 mg h/L for IV and +0.03939 mg h/L for depot administration. The solver grid already contained 3 h. The check independently integrated all four profiles. The capture service included 64 or six rows depending on its budget. A synthetic session paged through 50 and 14 real observations. The five Chapter 15 checks used simulated GUI dispatch and one simulated generation where applicable. No live provider, authenticated agent, external runtime or notebook execution was repeated.

The final offscreen Qt run returned 1 with 173 passes and ten unresolved failures concerning palette, activation and geometry. The product and tests were left unchanged. Both development and Release builds and PDF audits passed. The 419 listing records include 414 retained by identity and digest. All 262 paired destinations agree in number. The eight references were checked and two entries corrected. The English PDF has 458 pages and SHA-256 `734b3a35ccc030b09f4caf3fca93254907c3decf5e508e18b43f301a00d4f434`. The Spanish PDF has 482 pages and SHA-256 `93a2ad0ec79be93f74faf1cbedb6218f67b238d23ce31833341f119676827957`. The 117-entry v14 archive has SHA-256 `287c8ec8a1aca153a8a04c4d488493a20498f2ef8f425b7a517a38239a24d23d`.

Visual inspection covers 130 English and 144 Spanish pages. Resume with the inline option dashes on English pages 441 and 444 and Spanish pages 464 and 467, and the word interrupted by Figure 15.4 on Spanish pages 464–466. Compare the 111 one-sided changes starting at notation item 6. The published register remains unchanged and its check returns 1. R05, R25-B, figure assessment, final visual inspection, adversarial review and final validation remain open. No author delivery, publication or Phase 12.

## 2026-12-07 · Phase 11 bilingual typesetting and event units, v15

The local book candidate records source and control changes in `0b8586084f1a4106544b589b64abfd9fa73590ca` and `c7b5f1392e5e20e414e9f05ddfeef82e3d0c9946`, Release PDFs in `f4a97114ee23a17613575d8a1a383f813be31988` and the report and evidence in `f62e91a2fb9d2bc2371aac9b5d968e9db2dd12d0`. Both main branches and the scientific reference v1.3.0 remain unchanged.

All 127 occurrences of 27 long options in each PDF now extract with two ASCII hyphens. The Spanish launcher option moved to physical page 463. Bind/Lower ends on 464, Figure 15.4 occupies 465 and Execution starts on 466. The empty verso on page 22 follows the explicit front matter break. Both clean development and Release builds and PDF audits passed. The 262 paired destinations agree in number. All 419 listings retain evidence by class. Five Chapter 15 checks were repeated with simulated GUI dispatch and generation where applicable.

The portable distribution confirmed that an unprocessed case produces a new case and a marked result retains its identity on a second pass. A labelled 0.025 g bolus at one day gave an exact 25 mg jump at 24 h, or 50 mg after a single twofold scaling. The same unlabelled inputs gave 0.025 mg at 1 h. All 28 focused tests passed. All 23,040 Figure 9.1 samples matched. The portable Excel check lacked openpyxl. The managed om_env run read back the CSV and Excel tables, matched 120 values and prepared a request with real R and PKNCA. No NCA, NONMEM, OpenModelica, FMU, authenticated agent, live provider or full notebook was run in this cut. The ten v14 Qt failures remain unresolved.

English has 458 pages and SHA-256 `e6fda08539f1d1311939ae5d82eb8e4bf1ca953697c536c5dc070f22eae7ce71`. Spanish has 482 pages and SHA-256 `044f3b3fda3a1e6287cb762d73f016b0a5923076e59a6ce510525d9a347e1272`. The 168-entry v15 archive has SHA-256 `fec6e8d883536280eeca6467028bfc73482deaf92432bf32d4e7a6319198884c`. Visual inspection covers 122 English and 138 Spanish pages, including 208 transferred by identical image digest. Each edition has 62 underfull boxes.

The first pass over one-sided differences leaves 109 one-sided and 331 two-sided changes among 739 positions. The published register remains unchanged and its check returns 1. Resume with the generated module contract and limitations at 03.28 and 03.30, the returned case at 05.74, and the paired changes starting at the masters and notation. R05, R25-B, figure assessment, visual and adversarial review and final checks remain open. Phase 11 continues with no author delivery, promotion, publication or Phase 12.

## 2026-12-07 · Phase 11 generated model contract and regimen cases, v16

The local book candidate records the source and control changes in `4c93ca2348540cc27dfbc99e576aecd0cdf90d0b` and `00e9c511e39fdbc89c443e3fbae9dbee5f27fac7`, both Release PDFs in `7914ed54a25f20d5fd222c31eb465772998e1d0e` and the report and evidence in `2b0c5518334142f7eb044f34ac92d4cded343fd9`. Both main branches and scientific reference v1.3.0 remain unchanged. Changes concern documentation and editorial validation only.

All 51 focused tests passed with two warnings. The portable distribution confirmed the distinction between a literal zero component and a dimensioned matrix entry. Doubling clearance in mL/h changed the first diagonal coefficient from −1/15 to −2/15 per day. The printed difference between the full derivative and the residual equals KA + Bu at the tested point. The six preprocessed cases in example 4 formed two groups of three and matched the piecewise matrix exponential. Each case carries its own two dose events. Evidence covers 419 blocks by class, including one reformatted block, and 275 imports in 93 blocks. Modelica, FMU and R/PKNCA checks were static in this cut. No external engine, full notebook or live provider was run.

English has 457 pages and SHA-256 `60d6bfa317eb5dc099f293840d5ea5ddc7d42eee35b61c35694b534ce76b144a`. Spanish has 482 pages and SHA-256 `0d7f4de3efe34f02432c5dfac37879a650653ba35cf247e244bbd4a1c6871bab`. The 179-entry v16 archive has SHA-256 `ca7f9edbba173950212759bcfdcb230eeae60ede743a55333ae12fb6f86e42f2`. Visual coverage is 61 English and 142 Spanish pages, including 157 identical image transfers. There are 54 and 51 underfull boxes respectively. The eight screen captures in each edition measure 303–410 ppi. Print legibility remains open.

Of 739 positions, 335 changed in both editions, 30 only in English and 75 only in Spanish. The paired review records 20 complete readings, 10 partial readings and 410 outstanding positions. The published register remains unchanged and its check returns 1. Continue with 03.27, 03.29, 05.73, 00.8 and 01.1. R05, R25-B, the ten v14 Qt failures, full reconciliation, figures, visual and adversarial review and final validation remain open. Phase 11 continues with no author delivery, promotion, publication or Phase 12.

## 2026-12-08 · Phase 11 bilingual review of initial amounts and state jumps, v17

The local book candidate contains the manuscript and editorial checks in `b99e1bade8cfd6fe137a784e6f17f714ad0ee58b` and `113fdbd3aa549ea455f53a145b53be4369c6b0cd`, both Release PDFs in `093e72c77de42ea5ff1fdd1cde79c83d97d0001e` and the report and evidence in `facae6054379248a81423f571c6411561a23b26d`. The product, both main branches and scientific reference v1.3.0 remain unchanged.

Six focused tests passed with two warnings. Example 3 starts with 50 mg in the central compartment and zero in the peripheral compartment after dosing. An initial jump from zero reproduced all six trajectories at 73 times. Adding the same jump to the printed initial state doubled the dose. Further checks covered the generated hybrid model, the order of the Lie steps, Straube models, dose scaling and the sampling copy. All 419 blocks retain their v16 digests, with renewed evidence for 16 and 275 imports checked across 93 blocks. Modelica, FMU and R/PKNCA evidence in this cut is static. No full notebook, external engine or live provider was run.

English has 457 pages and SHA-256 `55795c455910f86e48273d79a1bf31ad920b9fa270f45bcc66ca9878701903f4`. Spanish has 482 pages and SHA-256 `164d7bc021c463510863c0d2c147bd32231e1ae54dba251c20cbbaab8ac56eec`. The 231-entry v17 archive has SHA-256 `4ca1698a0318f13b8ecb2ab24361c9cbad7edb48668a71b9b28734c75482ff09`. Visual coverage includes 64 English and 138 Spanish pages, of which 29 were inspected individually and 173 matched earlier inspections by image identity. All 53 English and 49 Spanish underfull boxes have counterparts in v16.

Of 739 positions, 338 changed in both editions, 29 only in English and 76 only in Spanish. The comparison covers 48 complete pairs and seven fragments, with 388 positions still to examine. The published register remains unchanged and its check returns 1. Resume at 01.26, then review the example 4 page break and discussion on Spanish pages 230–231. R05, R25-B, the ten v14 Qt failures, reconciliation, figures, visual and adversarial review and final validation remain open. Phase 11 continues without author delivery, promotion, publication or Phase 12.

## 2026-12-08 · Phase 11 bilingual review of observability, model construction and dose grouping, v18

The local book candidate records the sources and checks in `0384fbc6d0b7120ce24f72e5ddcbd5ad46dd6f41`, the Release PDFs in `e7ecfbc1d790d8b78e3b2ae5f0bc732cf51d0517` and the report and archive in `ac53d9033adad975687db99d3fe16c012b4d7d93`. The product, the two main branches and scientific reference v1.3.0 remain unchanged.

The two-tissue example recovers both initial amounts from two totals when the known elimination rates differ. Equal rates reduce the observation matrix to rank one. A scalar example shows how exact linear and nonlinear substeps can yield different results in opposite orders. Equation 3.45 now distinguishes the state after a jump from the state before the next one. The review also covered population assumptions, the declaration and generation of models, three Straube constructions, the reading paths in Figure 1.2 and the two dosing groups in Example 4. The two lines of Example 3 stay together. The complete code of Example 4 fits on English page 218 and Spanish page 229.

Six focused tests passed with two warnings. All 419 blocks retained their digests, with renewed evidence for 52 by class and 275 imports checked in 93 blocks. Both development and Release builds passed for both languages. External Modelica, FMU and R/PKNCA evidence is static in this cut. No full notebook, external engine, live provider or authenticated agent was run.

English has 455 pages and SHA-256 `eef574f109cc2543b27d1a1c563f7a7b49a68e3412ee6989198fe467c09d387c`. Spanish has 479 pages and SHA-256 `cec4b1f7f6fb15741bea5120ee893288682dbc885081d1120cf6c5841d97c511`. The 204-entry archive has SHA-256 `2d09b002f1c89d17295963b3f25dee46397f15f3dbe550611b575c457cc72c0a`. Individual inspection covered 20 English and 21 Spanish pages. Identical images carried over another seven and ten, respectively. One of 53 English underfull boxes is new, on page 219. All 47 Spanish warnings match v17.

Of 739 positions, 341 changed in both languages, 29 only in English and 74 only in Spanish. The review covers 76 full pairs and seven fragments, with 361 positions outstanding. The published register remains unchanged and its check returns 1. Continue with 02.29 and the notebook path on English page 219 and Spanish page 230. R05, R25-B, ten earlier Qt failures, reconciliation, figure and print checks, adversarial review and final validation remain open. Phase 11 continues without author delivery, promotion, publication or Phase 12.

## 2026-12-08 · Phase 11 bilingual review of dose compilation, units and model construction, v19

The local book candidate records the sources and checks in `eab3ca86327fd479776e3ad19900bcfc5dead49c`, the Release PDFs in `967e1bf0882e7b89e2515e373653fe0386b0124a` and the report and archive in `2dfdd6e6b6df0e333a2f0bb1be57d028d5c5bf9f`. Both main branches and scientific reference v1.3.0 remain unchanged.

The text now follows a dose from two quantities through event compilation to grouping. A 100 mg bolus at one day and a 0.1 g bolus at 24 hours produced identical grouping keys. Changing either the target or the time changed the key. Six trajectories matched the exponential solution at 50 sample times. The review also covered tissue uptake, the assumptions behind terminal metrics and relative bioavailability, reuse of stored observations, parameter updates, Straube observation rows and the distinction between the nominal matrices and the generated module. The notebook path fits on English page 216 and Spanish page 230. Examples 3 and 4 retain their respective code blocks on single pages in each language.

The two focused suites passed 6 and 113 tests with two warnings each. All 419 listings retained their digests. The evidence ledger renewed 58 by class and recorded 275 imports in 93 listings. Both development and Release builds passed for both languages. Modelica, FMU and R/PKNCA evidence was static in this cut. No full notebook, external engine, live provider or authenticated agent was run.

English has 452 pages and SHA-256 `f5435562aff0b627154a94f453db0b9328ec2fd9c8496b24bda6a6e0dbb4ea97`. Spanish has 479 pages and SHA-256 `cad44137f306e3e40b79650f6493a29346757070da65442664a8f481a925b03a`. The 208-entry archive has SHA-256 `b08a7ad9bd07b457b10a294fe3d7ee1eb1a7970f1f08bf7314da434442fd2345`. Individual inspection covered 28 English and 26 Spanish pages. Identical images carried over 20 and 24, respectively. One of 53 English underfull boxes is new, on page 75. All 45 Spanish warnings match v18.

Of 739 positions, 365 changed in both languages, 26 only in English and 66 only in Spanish. The review covers 111 complete pairs and seven fragments, with 339 positions outstanding. The published register remains unchanged and its check returns 1. Continue with 03.24–26 and 03.31. Revisit the isolated function signature on English page 218 in 05.80. R05, R25-B, ten earlier Qt failures, reconciliation, figures and print checks, adversarial review and final validation remain open. Phase 11 continues without author delivery, promotion, publication or Phase 12.

## 2026-12-08 · Phase 11 bilingual review of hybrid generation, integration and sampling, v20

The local book candidate records the source revisions and checks through `179de0ad7b9be8885f3627197e03b8ff0465ab3b`, the Release PDFs in `d81d6670c465d88113ad15d5786c73cd7220aded` and the report and archive in `46008f8447802a816fd44ce2f77d11b0245d7c1c`. Both main branches and scientific reference v1.3.0 remain unchanged.

The review traced receptor synthesis and dissociation through the Straube decomposition and checked where the full and hybrid derivatives agree. For SimpleTMDDHybrid it checked the two aggregate balances and compared numerical trajectories at 41 times. The printed generation commands ran in a temporary directory. Replaying the VS Code task arguments showed that an empty output directory selects the working directory. Omitting the option selects the declaration's directory. The review also covered equilibrium, the left limit of a ZOH step, sampling after a jump, units, log clearance correlation and cohort medians. The whole group_map listing now fits on English page 217 and Spanish page 231.

The focused suites passed 25 and 6 tests. All 419 listings retained their digests, with evidence renewed by class for 68 blocks and 275 imports checked in 93 blocks. Both development and Release builds passed for both languages. Modelica, FMU and R/PKNCA evidence was static in this cut. No full notebook, external engine, VS Code UI, live provider or authenticated agent was run.

English has 450 pages and SHA-256 `e89ef1d17d9acac75633fa746850ae379b4b9c967a6f629cb2ddd1e82d087560`. Spanish has 477 pages and SHA-256 `7f94e6ecdef9c184017e73465c2dbe84915d2be43f9528892d687bd615ca0d4f`. The 362-entry archive has SHA-256 `890dcaa72d3501e47bfae246ab2d30d89f0dd2c24be0776d5be1fe28c7c59fab`. Individual inspection covered 29 English and 30 Spanish pages, including eight screenshots per edition at nominal digital scale. Identical images carried over 33 and 25 pages, respectively. Figure 15.4 requires magnification to read the interface. Its caption includes the diagnostic. All 52 English and 45 Spanish underfull warnings match v19. The warning on English page 75 is gone.

Of 739 positions, 369 changed in both languages, 26 only in English and 64 only in Spanish. The review covers 124 complete pairs and seven fragments, with 328 positions outstanding. The published register remains unchanged and its check returns 1. Continue with 03.50 after consulting 03.48–49. R05, R25-B, ten earlier Qt failures, reconciliation, figures and print checks, adversarial review and final validation remain open. Phase 11 continues without author delivery, promotion, publication or Phase 12.

## 2026-12-08 · Phase 11 bilingual review of direct simulation and Straube tutorials, v21

The book candidate records the two manuscript sources, listing inventory and direct-unit check in `30f1d0a002d8d289b0ace27baef535e7459f8bc6`, the Release PDFs in `c4e01e16efe092dc51ea0c4c31019a0e0d8a6d19` and the report, five indexes and evidence archive in `d2326d5e2bc2c28d74eac2f38dcf5f23fc7962c2`. Both main branches and scientific reference v1.3.0 remain unchanged.

The review covered 03.48–76. It checked the priority of state output units, the time grid returned in days and the one-state decay against its analytical solution. Linear propagation with a held input was distinguished from odeint and the hybrid splitting approximation. Two unnumbered appendices inherited the same subsection number. Named links now reach the intended notebooks on EN 115 and 118 and ES 124 and 128. For a finite pulse, an independent matrix exponential confirmed that 89.95157 mg remained in the depot after administration of 90 mg.

Thirty focused tests passed. Both Straube tutorials ran from cleared copies in om_env, with 12 and 8 code cells executed in order. Their cell sources matched the release tag and the portable distribution. The portable Python checks renewed evidence for 41 of 419 unchanged listings. Both development and Release builds passed for both languages after fixing a grouping error. No product code, original notebooks, declarations or approved acquisitions changed.

English has 447 pages and SHA-256 `eeba6fcd588609ab39f310fa940a6c12a969ec02973f7b30bb24acbbe3d13206`. Spanish has 473 pages and SHA-256 `6ade1ba1c9c3d29a088d6dd8b75da9094620cbcf4a5281385eb7d9431d82eacf`. The 242-entry archive has SHA-256 `93f587ed9644fb129c09a39a613b48b7dcfcb8599af118bbd5dffc6778136c1c`. Individual review covered EN 110–122 and ES 118–131. Identical images carried forward 47 and 42 previously inspected pages respectively. All 50 English and 41 Spanish underfull warnings matched v20.

Of 739 positions, 381 changed in both languages, 23 only in English and 61 only in Spanish. The review covers 149 complete pairs and seven fragments with 309 positions pending. The published register remains unchanged and its check returns 1. Continue with 04.2 in the simulation engines chapter. R05, R25-B, ten earlier Qt failures, global reconciliation, figures, print and visual checks, adversarial review and final validation remain open. Modelica, FMU and R/PKNCA evidence was static in this cut. No author delivery, promotion, publication or Phase 12.

## 2026-12-08 · Phase 11 bilingual review of simulation engines and linear batches, v22

The local book candidate records both manuscripts, the shared diagram, glossary, listing and figure inventories and numerical check in `e9c7135c2f40b7bc0fa234ea278ce8c5c7f97ec2`, the Release PDFs in `b0192cea52f33b5a0fa8b416ab674d189821e2e8` and the report, five indexes and evidence archive in `4dbef0464acb0e5deb61900b9815c3e40723b1d8`. Both main branches and scientific reference v1.3.0 remain unchanged.

The review covered 04.1–16 and the transition from Chapter 5. Figure 6.1 now identifies HybridLinNLModel and shows how the manager, specification and jobs enter execution. The text distinguishes the hybrid integration routine from a hybrid grid policy for a linear system. For the extended Straube model, a matrix exponential verified all four states at 25 output times for each of three volumes. At 24 h, increasing the central volume from 0.8 to 2 L increases the free central amount from 1.34 to 2.28 mg while its concentration falls from 1.68 to 1.14 mg/L. The manager preserves job order. Serial and two-worker results agreed.

Forty focused tests passed. The portable interpreter renewed evidence by class for 43 of 419 unchanged listings. Both languages passed clean development and Release builds. The checks verified 262 destinations, including the Chapter 5 and Figure 6.1 links, and 33 figure and subfigure records. No original notebook, product code, declaration or approved screenshot changed. Modelica, FMU and R/PKNCA evidence was static. No notebook or external service ran in this cut.

English has 446 pages and SHA-256 `a90c12b1ea6ce873b0b183a6d1b20148fc7d8bd888e8a15b64294ef228d88ad7`. Spanish has 471 pages and SHA-256 `c372e0b474f1f310d0c3d9c97c43cdd4980889ddf76556009627342b0e2be139`. The 217-entry archive has SHA-256 `9cf455afa8c9de188089580e77f847a1a71d56f9f9779a62927a8bbca37f09ad`. Individual inspection covered EN 121–128 and ES 130–137. Identical images carried forward 58 and 54 pages respectively. All 50 English and 41 Spanish underfull warnings matched v21.

Of 739 positions, 392 changed in both languages, 18 only in English and 61 only in Spanish. The review covers 165 complete pairs and seven fragments with 299 positions pending. The published register remains unchanged and its check returns 1. Continue with 04.17, SimulationManagerNL, followed by 04.18–24. R05, R25-B, ten earlier Qt failures, the portable openpyxl limitation, global reconciliation, figures, print and visual checks, adversarial review and final validation remain open. No author delivery, promotion, publication or Phase 12.


## 2026-12-08 · Phase 11 bilingual review of nonlinear integration, infusion batches and ZOH limits, v23

The local book candidate records both manuscripts, shared diagram and Spanish labels, glossary, listing and figure inventories and numerical checks in `9d5a37fb744e0021de91e17c29d5d69d5e528840`, both Release PDFs in `078c4200a93c43583c6d7248a92270f3be191022` and the report, five indexes and evidence archive in `46fcb83f1aadc360e0be8159a1f4cf52e1671b75`. Both main branches and scientific reference v1.3.0 remain unchanged.

R149–R154 cover 04.17–39 in both languages. In SimpleTMDD the largest difference between Strang splitting and LSODA was 7.66e-7 mg across three states and 41 samples. An independent numerical reconstruction used DOP853. Supplying the job to run_one retains the tag. The three infusion runs reproduced all 2,163 figure values, with a maximum absolute discrepancy of 2.41e-6 mg against the analytical solution. The separate jump example reports 168.46 mg after adding 50 mg at 12 hours. The formula distinguishes the one-sided limits.

All 47 focused tests passed. The portable interpreter renewed evidence by class for 43 of 419 unchanged listings. Both languages passed clean development and Release builds. The checks verified 262 destinations and 33 figure and subfigure records. No original notebook, product code, declaration or approved screenshot changed. Modelica, FMU and R/PKNCA evidence was static. No notebook or external service ran in this cut.

English has 444 pages and SHA-256 `663c5ca1aa9bb9f871ed32ff32bc0a9bd5245fe55ea630a465b784ae3512b42e`. Spanish has 470 pages and SHA-256 `0651e18eb9ab4c87bb1fab9efafbd02d255940133cd5223c25627a067ae43332`. The 284-entry archive has SHA-256 `978600d173a39c4f92f7f923f14774f7f9cf8989647b9fe3f1611b06923b716f`. Individual inspection covered EN 128–137 and ES 137–147. Identical images carried forward 65 and 61 pages respectively. The new English underfull warning on page 130 leaves the individual call readable on one line.

Of 739 positions, 409 changed in both languages, 14 only in English and 58 only in Spanish. The review covers 188 complete pairs and seven fragments with 286 positions pending. The published register remains unchanged and its check returns 1. Continue with 04.40–42 leading into 04.43. R05, R25-B, ten earlier Qt failures, the portable openpyxl limitation, global reconciliation, figures, print and visual checks, adversarial review and final validation remain open. No author delivery, promotion, publication or Phase 12.


## 2026-12-08 · Phase 11 bilingual review of ZOH grids and nonlinear substeps, v24

The local book candidate records both manuscripts, the shared figure and its vocabulary, glossary, listing and figure inventories and numerical checks in `558684ecf1ad1d97c6f70c62f91429b7317e32a8`, both Release PDFs in `2173f7bc6d417b15c99848a170edb140c9d3680b` and the report, five indexes and evidence in `0436f250b96413db8b9487d6288b4aef83af1bba`. The two main branches and scientific reference v1.3.0 remain unchanged.

R155–R160 cover 04.40–61. The two infusions reproduce the nine analytical samples using 96, 96 and 10 intervals. Omitting the change times leaves 44.45 mg in excess at six hours. Both editions distinguish the reported time from the actual node used by uniform linear ZOH. The three panels of Figure 6.4 have 21, 24 and 8 internal nodes. The printed Strang example took 80 linear steps and 640 elementary Heun substeps. The new specification defaults to Lie and took 40 steps with one RK4 correction per step. Clipping had no effect in this case.

All 47 focused tests passed. The portable product renewed evidence by class for 43 of 419 unchanged listings. Both languages passed clean development and Release builds with 262 verified destinations and 33 figure and subfigure records. Product code, declarations, approved images and notebooks remain unchanged. Modelica, FMU and R/PKNCA evidence was static. No notebook or external service ran in this cut.

English has 442 pages and SHA-256 `9092f967a2a021b63416588c2910f8a86505af5e79fa0bd7cc0d1969d83dfd1f`. Spanish has 467 pages and SHA-256 `163b1e265573fab863f6cbc9936ba44dfbac979f9aa06be052d806bbdf303454`. The 214-entry archive has SHA-256 `72c2d4845574c429feb75d2081a966f4da71297adb5aa8be3328b3a08d1f6ba2`. Individual inspection covered EN 137–145 and ES 147–155. Another 74 and 71 pages respectively retained identical images. The new Spanish underfull warning on page 149 leaves the call intact.

Of 739 positions, 424 changed in both languages, 12 only in English and 52 only in Spanish. The review covers 210 complete pairs and seven fragments with 271 pending. The published register remains unchanged and its check returns 1. Continue from 04.61 into 04.62 on EN 144 and ES 154. Check units, initial jumps and resource handling through 04.68. R05, R25-B, ten earlier Qt failures, the portable openpyxl limitation, global reconciliation, figures, print and visual checks, adversarial review and final validation remain open. No author delivery, promotion, publication or Phase 12.

## 2026-12-08 · Phase 11 bilingual review of units and the Straube linear appendix, v25

The local candidate records the two manuscripts, glossary, inventories and numerical checks in `e2a05ced115ea4e01cdda8183ea95ad249e323d3`, the Release PDFs in `0510f5f134cbac27fe6eaa08a95f6c82d7945436` and the report, five indexes and evidence in `a2ef40c594e3d9ce7bc0c1c240fd08c7fd46141a`. Both main branches and the v1.3.0 reference remain unchanged.

R161–R167 cover 04.62–83. The initial state determines the default output unit when it carries units. An initial jump of 100 mg plus the four-hour infusion leaves 141.30 mg in the single compartment. Closing the parallel context leaves the local caches intact. The linear appendix verifies eight volume curves, compares state and concentration units, and distinguishes 0.5 mg of extra input from a maximum state error of 0.4981 mg. On day five the depot rises from 31.84 to 81.84 mg while the central concentration remains 7.036 mg/L. The performance table was checked against its historical measurements.

All 47 focused tests passed. The portable product ran the six revised listings. Evidence was renewed by class for 55 of 419 blocks. Both languages passed clean development and Release builds with 262 verified destinations and 33 figure and subfigure records. No notebooks, external runtimes or services ran in this cut. Modelica, FMU and R/PKNCA evidence was static. Product code, declarations and approved captures are unchanged.

English has 440 pages and SHA-256 `355c63ca99fde23782329e5277c153f5bd3efb565818c108393ca7efefe64c75`. Spanish has 465 pages and SHA-256 `112274888b21135ad55782b28352a64610d5ead65ee4d39e10f8dd86833c534c`. The 274-entry archive has SHA-256 `6a34cd09f841f1cc8a970f57a54b0a0ff8133c194609f360b6f0525ae592309c`. Individual inspection covered EN 143–153 and ES 153–163. A further 80 and 77 pages retained identical images. All 48 English and 41 Spanish underfull warnings match v24.

Of 739 positions, 440 changed in both languages, 12 only in English and 49 only in Spanish. The review covers 232 complete pairs and seven fragments with 262 pending. The published register remains unchanged and its check returns 1. Resume at 04.83–84 on EN 153 and ES 163. Identify the prerequisites of the nonlinear walkthrough before reviewing 04.89–91. R05, R25-B, ten earlier Qt failures, the portable openpyxl limitation, global reconciliation, figures, print and visual checks, adversarial review and final validation remain open. No author delivery, promotion, publication or Phase 12.

## 2026-12-08 · Phase 11 bilingual review of the nonlinear and hybrid Straube appendices, v26

The local candidate records the two manuscripts, glossary, inventories and numerical checks in `ae376b339c2de082803dd228d0c1796728010a76`, the Release PDFs in `52c0fd8415aeac9c4846e7de10581275af954f07` and the report, five indexes and evidence in `a1134a217c1b82b7be8fe76ad44d662058c4874d`. Both main branches and the v1.3.0 reference remain unchanged.

R168–R175 cover 04.84–111. Both walkthroughs now run from fresh sessions. R170 remains open for product maintenance. When the day-five jump falls between outputs, the nonlinear manager omits 0.01 days of integration in the distributed example. At day 5.01 the original grid gives 49.102292 mg in the depot. Including day five and tightening the absolute tolerance gives the analytical 48.950336 mg. The hybrid comparison holds the volume and synthesis rate fixed to isolate the 30 mg increment. All six curves of Figure 6.7 were checked against 25,920 time and concentration pairs.

All 202 focused tests passed. The portable product ran the 18 printed blocks. The two distributed notebooks ran on copies in om_env with 35 code cells and no cell errors. The independent mass balance exposed R170. Both editions passed clean development and Release builds with 262 verified destinations and 33 figure and subfigure records. Evidence for Modelica, FMU and R/PKNCA was static. Product code, declarations, original notebooks and approved captures are unchanged.

English has 437 pages and SHA-256 `e0ff9df75af4a889a401528623d693cbcb4e3f9625fe36bf512da6da1edd7ea2`. Spanish has 463 pages and SHA-256 `0789eb7f55e0b9e35b2048f80631a82378d65920211458631664fcb1355d468e`. The 255-entry archive has SHA-256 `68c41efb789eaf9388af833171830cf6f356dceb040bd6bc3a1cfb1205cba809`. Individual inspection covered EN 153–162 and ES 163–173. A further 90 and 87 pages retained identical images. All 46 English and 40 Spanish underfull warnings match v25.

Of 739 positions, 463 changed in both languages, 11 only in English and 47 only in Spanish. The review covers 260 complete pairs and seven fragments with 254 pending. The published register remains unchanged and its check returns 1. Resume at 04.111–05.1 on EN 161–162 and ES 172–173. R05, R25-B, R170, ten earlier Qt failures, the portable openpyxl limitation, global reconciliation, figures, print and visual checks, adversarial review and final validation remain open. No author delivery, promotion, publication or Phase 12.

## 2026-12-08 · Phase 11 bilingual review of deterministic sweep designs, v27

The local candidate records the two manuscripts, Figure 7.1, glossary, inventories and controls in `e12991717e8cc669e1d354194d03c8745fc6d8c1`, the Release PDFs in `794ef2733bab8bc2fabdc9e50eb7ed5962a49e54` and the report, five indexes and evidence in `2f152d12db39ce19031d53e57bc54ccf711e7f9e`. Both main branches and the v1.3.0 reference remain unchanged.

R176–R182 cover the transition from 04.111 and the consecutive reading of 05.1–22. The text distinguishes generated keys, regimen inheritance, compiled input signatures and selected table columns. The preprocessor uses the dose_inheritance flag in _pyxcybsim_preprocessed. Sibling branches with three and two items yield five cases per parent item. Nesting yields six. The loading-dose example now requires the weight explicitly. In the last example group, weight and local index identify eight subjects across sixteen cases.

All 14 focused tests passed. Portable 1.3.0 ran the seven initial blocks, additional sweep examples and the contract checks. Two 438-row tables retained identical values under different identifier choices. No notebooks or external services ran. Modelica, FMU and R/PKNCA evidence was static. Both editions passed clean development and Release builds with 262 verified destinations and 33 figure and subfigure records.

English has 434 pages and SHA-256 `844d44afcad8900afb342e8ea6e05db1108833136bc945f3a6edacd439b5b773`. Spanish has 460 pages and SHA-256 `486e3465e21874823ce1b65068e5fc8c749716edeb5fdb3e179fef7c2cd6c1cb`. The 220-entry archive has SHA-256 `660165049a093603e5377b7d8efc42d430aa22f74a86f81b29e1d6653a08b208`. Individual inspection covered EN 161–171 and ES 172–182. A further 98 and 96 pages retained identical images. Two English and one Spanish underfull lines changed. Revisit spacing and the line break between 60 and kg on ES 178 at final composition.

Of 739 positions, 480 changed in both languages, 10 only in English and 45 only in Spanish. The review covers 282 complete pairs and seven fragments with 246 pending. The published register remains unchanged and its check returns 1. Resume at 05.22–23 on EN 171 and ES 182. Read 05.24–29 in sequence, including the empty-draw check, before the API overview and Figures 7.2 and 7.3. R05, R25-B, R170, ten earlier Qt failures, the portable openpyxl limitation, global reconciliation, figures, print and visual checks, adversarial review and final validation remain open. No author delivery, promotion, publication or Phase 12.

## 2026-12-08 · Phase 11 bilingual review of Monte Carlo designs, v28

The local book records the two manuscripts, Figures 7.2 and 7.3, glossary, inventories and controls in `a5008f0c8d1d66e3570fa5c690d6c4ccde1b87ee`, the placement of equation 7.7 and revised inventory in `1ac225ba19021d6f0b474ba806bfb2a4ffdaae2a`, the Release PDFs in `b48cf4be0bcb69ebc688025de9f28acebab731ab` and the report, five indexes and evidence in `153623f95fb5725dae91cb51ff8a36e70b29122b`. Both main branches and the v1.3.0 reference remain unchanged.

R183–R190 cover the transition from 05.22 and the consecutive reading of 05.23–46. The examples interpret CL and V in L/h and L for illustration. With unit log standard deviations, log correlations of 0.7 and 0.6 give population correlations of approximately 0.5900 and 0.4785 on the original scale. The empty-draw check precedes the addition of node metadata. Metadata alone or constant values can pass without parameter variation. The local index restarts in each cohort. With a fixed node seed and a sampler that ignores the group, the same draws recur across cohorts. Each subject draw is reused across its treatments. The last plan yields 360 cases from 60 draws.

All 14 focused tests passed. Portable 1.3.0 verified the examples and contracts. Evidence was renewed by class for blocks 8–26. No notebooks or external services ran. Modelica, FMU and R/PKNCA evidence was static. Both editions passed clean development and Release builds. The checks covered both master files separately, 262 destinations, 14 sweep links and 33 figure and subfigure records.

English has 431 pages and SHA-256 `6618476230ea37a6dba5e296832fb8eaa33341d7e290ffbded7d97cbe20c2c0e`. Spanish has 457 pages and SHA-256 `1a8f0f1ccde1582136aa85b8792e15c41ddddc3143bc085e59f7460260caeac4`. The 317-entry archive has SHA-256 `126eb9d0542217a42bbe472bc2ef88ff5cdaf851f2c53de9b51d08f8fadee032`. Individual inspection covered EN 171–183 and ES 178 and 182–195. Another 108 and 105 pages retained identical images. The 60 kg line break was fixed. Revisit spacing on EN 173 and ES 189 at final composition.

Of 739 positions, 492 changed in both languages, nine only in English and 41 only in Spanish. The review covers 306 complete pairs and seven fragments with 229 pending. The published register remains unchanged and its check returns 1. Resume at 05.46–47 on EN 183 and ES 195. Read the execution interfaces and preprocessing before the treatment and grouping examples. R05, R25-B, R170, ten earlier Qt failures, the portable openpyxl limitation, global reconciliation, figures, print and visual checks, adversarial review and final validation remain open. No author delivery, promotion, publication or Phase 12.

## 2026-12-08 · Phase 11 bilingual review of sweep execution, v29

The local book records the two chapters in both languages, Figures 7.4 and 7.5, glossary, inventories and runner checks in `b016df49c04f55eeb72d6d5844a613c4cdbc806a`, the candidate PDFs in `ca0c031400a43e896588d4ddeb4cd19e3a0fb1fa` and the report, five indexes and evidence in `511418d6d9552150cd5005a5ef98c0518bb8d063`. Both main branches and the v1.3.0 reference remain unchanged.

R191–R199 cover the transition from 05.46, the consecutive reading of 05.47–71 and the related unit and regimen passages 06.7–10. Fifteen of the 23 positions in 05.47–69 were absent from the previous difference list. The preprocessor received all six cases once and retained indices 4 and 1 in that order. The three managers take jobs and a specification. Five cases formed groups [0, 2], [1, 4] and [3], with results restored to submission order. Inheritance can erase an already complete regimen when no level supplies events. Both chapters now explain how to preserve it.

**R197 remains open in the product.** With an hourly model, the portable v1.3.0 short-infusion path converts the rate for a 60 mg bolus over six minutes to 600 mg/h but adds six hours to the start time. The resulting area is 3600 mg. Expressing both the event and duration in hours gives 60 mg over 0.1 h. The independent conservation check exited 1 in `book11_v29_duration_160810.log`. The separate runner check explicitly reproduces the defect and the aligned-unit control. Neither the compiler nor the scientific contracts were changed.

All 19 focused project tests passed. The portable checks renewed evidence for ten of the 419 classified listings. The eight-worker configuration was constructed only. Both editions passed clean development and Release builds. Checks covered the two master files separately, 262 destinations, 20 sweep links and 33 figure and subfigure records. No notebooks or external services ran. Modelica, FMU and R/PKNCA evidence was static.

English has 430 pages and SHA-256 `02becc318837f4b2c59859244ab982fe21e70a0da6056daff50d44d403446ba2`. Spanish has 455 pages and SHA-256 `199bdb8666c337b6155e45e3fd052a4539cc962798205c8a3d9bd6c2e4df240a`. The 292-entry archive has SHA-256 `abeb6d2b456c8d95cfe39b53f36d33abcf668b8ce1accbe2a7ba11436a77dc00`. Individual inspection covered EN 183–190 and 216–218 and ES 195–203 and 228–230. Another 120 and 119 page images matched earlier inspections in the respective language.

Of 739 positions, 513 changed in both languages, eight only in English and 37 only in Spanish. The review covers 335 complete pairs and seven fragments with 216 pending. The published register remains unchanged and its check returns 1. Resume at 05.71–72 on EN 190–191 and ES 203. Include positions absent from the difference list. R05, R25-B, R170, R197, ten earlier Qt failures, the portable openpyxl limitation, global reconciliation, figures, print and visual checks, adversarial review and final validation remain open. No author delivery, promotion, publication or Phase 12.

## 2026-12-08 · Phase 11 bilingual review of the sweep walkthrough and regimen inputs, v30

The local book records both chapter pairs, the adapted notebook, glossary, inventories and portable check in `108dea37ab6c7de72359ec1de9e25836e6b73d44`, both PDFs in `65945ee427f28bb7fc97d06a56cfd28f0fed10fb` and the report, five indexes and evidence in `3968c812a591069e3d7422b0a165e95aee75ea5b`. Both main branches, the scientific reference v1.3.0 and the published correspondence register remain unchanged.

R200–R207 cover the consecutive reading of 05.71–92 and 06.1–10. Seven positions were absent from the previous differences. Over 72 hours the two pump schedules deliver 480 and 240 mg. The study distinguishes the initial amount from a state jump, shared inputs from case-specific inputs and cache lifetime from the requested worker count. Three groups returned 18 trajectories in submission order. With zero background input, a functional event stored in other_events leaves the state at zero. Supplying the function directly gives 33.40588726 at time 5. R197 still reproduces 3600 mg instead of 60 mg when the short infusion mixes time units.

The original tutorial still raises UnknownOverrideKeysError for subject_id in cell 19, counted from zero. The book adaptation ran all 22 code cells before and after revision. Six successful outcomes per arm and six terminal means agree with the printed example. The original notebook and product were left intact. All 19 focused project tests passed. Evidence was renewed for 33 of 419 classified listings, with 289 imports checked across 94 blocks. Modelica, FMU and R/PKNCA evidence was static.

Both languages passed clean development and Release builds. Checks covered the two masters separately, 262 destinations, 28 sweep references and 33 figure and subfigure records. English has 430 pages and SHA-256 `7950971f89bd605abccbb994ac67119b61eefa5037d26473cb1c7856a96de1ab`. Spanish has 454 pages and SHA-256 `e27a17ed550d25ede10a3a0c9bbf516d4b6e38574624657139eb2c359ec50c8e`. The 277-entry archive has SHA-256 `022593f05fe69e9b3d3ecc4328912aa43fbaf42523710f7f3675005b40983cce`. Individual inspection covered EN 190–217 and ES 203–229. Another 127 pages per language match earlier inspections by image identity. A further 275 EN and 300 ES pages require review.

Of 739 positions, 525 changed in both languages, five only in English and 34 only in Spanish. The review covers 352 complete pairs and seven fragments with 205 pending. The published register check returns 1. Resume at 06.10–11 on EN 217–218 and ES 229–230, including unchanged positions through 06.18. R05, R25-B, R170, R197, earlier Qt and portable openpyxl limitations, global reconciliation, figures, print and visual checks, adversarial review and final validation remain open. No author delivery, promotion, publication or Phase 12.

## 2026-12-08 · Phase 11 bilingual review of regimen compilation and inheritance, v31

The local book records the two Chapter 8 sources, glossary, listing inventory and portable check in `f5db99209eb3553225002e6528a59155f116142e`, both PDFs in `5fb947c6f931fe3b1bbc05201e091b1bc737bdac` and the report, five indexes and evidence in `32d2eb1b25163aaf4274065186f8c7449d63625c`. The two main branches, product, declarations, approved captures and published correspondence register remain unchanged.

R208 remains open in 1.3.0. With an exact initial bolus and the first infusion scheduled for [24, 26), automatic linear grouping extends the first rate back to time zero. The channel integral is 3900 instead of 300 and 4290 instead of 330 after scaling. The independent onset check failed at 1 h. A direct channel starting at zero with a separate jump matched the bolus-only control through 24 h. The split path shares the assembly code. Numerical reproduction used the linear example. R197 was reproduced separately.

R209–R213 cover the compiled arrays, selective scaling, repeated dosing, segmentation and inheritance. Expanding twice gives nine doses instead of five. Native export tables were checked without running NONMEM or external NCA. The midpoint approximation gives 99.0119 with 24 intervals and 99.1357 with 48 against 99.1770 analytically. Nine focused tests passed. Evidence was renewed for six of 419 classified listings. Modelica, FMU and R/PKNCA remained static.

Both languages passed clean development and Release builds. English has 429 pages and SHA-256 `cfcb28cbe9096e4ccc8f99e9c636649387aba155a7ca2b7fa812935b1b3f0e76`. Spanish has 453 pages and SHA-256 `6ac8c7d426014f130aff0f0b0ea1897db5e53c610f40f7e7bf257bd36b03ec8e`. The 234-entry archive has SHA-256 `a09c465214ea7f2be9ca896ac746adb4a4fd3d7b1c74210fd77b2944c8ad4ca9`. Individual review covered both contents pages 9 and EN 217–223 and ES 229–235. Image identity carries forward 154 EN and 153 ES pages. Pending counts are 267 EN and 292 ES.

The two masters and 06.7–22 were checked against v30, including 12, 13 and 16. Positions 7–10 remain unchanged. Of 739 positions, 530 changed in both languages, five only in English and 32 only in Spanish. There are 358 complete pairs, seven fragments and 202 pending. The published register check returns 1. Resume at 06.22–23 on EN 223 and ES 235, then review 06.23–32 including 28, 29, 31 and 32. Revisit R208 in the account of automatic compilation. R05, R25-B, R170, R197, R208, earlier Qt and portable openpyxl limitations, global reconciliation, figures, print and visual checks, adversarial review and final validation remain open. No author delivery, promotion, publication or Phase 12.

## 2026-12-08 · Phase 11 bilingual review of compiled inputs and observation rows, v32

The local book records both chapter sources, glossary, listing inventory and portable check in `981eacc324f3bc4040b5a1d5b479e9025d06c0b9`, both PDFs in `e2fb662e75d16e1f3201c8ded493be64a9e45d2f` and the report, five indexes and evidence in `e214c2ad8038f98ca10ecd0e510271b36a91638f`. The two main branches, product, declarations, approved captures and published correspondence register remain unchanged.

R208 remains open. Removing the infusion at zero from the printed hybrid example leaves a dose at 120 h. Automatic split grouping already gives 368.41910524 nmol in the depot at 0.33341051 h. With an explicit zero initial rate in the first background channel, synthesis in the second and an empty event list, the depot stays empty through 120 h. The original two infusions have the correct active intervals. Independent linear onset testing still fails. Nonlinear grouping retains the background before the first event knot and combines simultaneous rates.

R214–R218 document the compiled representation, grouping by engine, hybrid control, extraction, interpolation and identifiers. Seven blocks were rechecked on portable 1.3.0. Nine focused tests passed. No full notebook execution or external runtime analysis. Both clean development and Release builds passed for both languages. English has 429 pages and SHA-256 `79f7b3e9a052814066012fdf353c2472ebcd7bb89c8792a6c998d428849aa9f2`. Spanish has 453 pages and SHA-256 `0ffad3191cd89fa5de40371508b6d37907bdf07de4af032fa994753517850de2`. The 230-entry archive has SHA-256 `d590fc222796768429b5956bfec28a2998f8cfe34b44b8f4c07091ec8c6ec2aa`. Review covered both contents pages 9 and EN 223–227 and ES 235–239. Image identity carries forward 160 EN and 159 ES pages. Pending counts are 263 EN and 288 ES.

Both masters and 06.22–32 were checked against v31. Only 06.23–32 changed. Of 739 positions, 538 differ in both languages, five only in English and 28 only in Spanish. There are 368 complete pairs, seven fragments and 196 pending. The published register check returns 1. Resume at 06.32–33 on EN 227 and ES 239, then review 06.33–41 including 33, 34 and 36. Check dose provenance, identifiers, functional inputs and export units. R05, R25-B, R170, R197, R208, earlier Qt and portable openpyxl limitations, global reconciliation, figures, print and visual checks, adversarial review and final validation remain open. No author delivery, promotion, publication or Phase 12.

## 2026-12-08 · Phase 11 bilingual review of native dose exports, v33

Local candidate only. The book records sources, glossary, listing inventory and native test in `0e838f435c672e79841e5fa5ac688ee892dea03e`, PDFs in `7f67b74e723107265e0eb5933a25d233718e796a` and the report, five indexes and archive in `479e35c2ec65a79aa61dccd4585f13becbdd50a8`. See pyxcybsim/editorial/phase11/continuacion-v33.md and continuacion-v33.zip. Both main branches, product, declarations, approved captures and published correspondence register remain unchanged.

R219–R225 cover dose provenance, the index-to-subject mapping, functional inputs, compact repeats and units. The sample window ends at 48 h. The native exports retain the second dose at 120 h. Direct input alone yields no dose rows. An export-only copy with its saved event restores one row without rerunning the solver. PKNCA requires explicit expansion to retain all five daily doses. Changing only dose times to days leaves observations in hours. The printed CSV and Excel calls round-tripped seven rows and two sheets of five and two rows in om_env. Portable 1.3.0 covered native tables and CSV. No full notebook or external analysis. Nine focused tests passed. R208 still fails its independent onset test.

Both clean development and Release builds passed for both languages. English has 428 pages and SHA-256 `a522d82f83a2034b960c4fb46080714aa7947fbc49d826341ce2b9e79630223f`. Spanish has 452 pages and SHA-256 `f1dce5f773300b21c7ef778e4ba2b8cc4e257aab7b988892692236c4e8ac9b1f`. The 189-entry ZIP has SHA-256 `56e07629209bc708a05012481c24a0087933fb5953b9cbc5e6db7c3de35c5d11`. Individual review covered contents pages 9 and 10 in both languages and EN 227–230 and ES 239–243. Including identical pages, 170 pages per edition are credited. Pending counts are 258 EN and 282 ES.

Only 06.33–41 changed against v32. Both masters and 06.32–41 were checked. Of 739 positions, 543 differ in both languages, five only in English and 26 only in Spanish. There are 377 complete pairs, seven fragments and 190 pending. The historical register check returns 1. Resume at 06.41–42 on EN 230–231 and ES 243. Read 06.42–50 including 42, 44, 45 and 49 against the distributed Hybrid_dataset notebook, the plotted samples and the actual export calls. R05, R25-B, R170, R197, R208, earlier Qt and portable openpyxl limitations, global reconciliation, figures, print and visual checks, adversarial review and final validation remain open. No author delivery, promotion, publication or Phase 12.

## 2026-12-09 · P11-R1 · Final typography and Phase 11 candidate

The author reviewed v45 and found the scientific, technical and editorial results satisfactory subject to the focused typography corrections. The digital checks of the revised pair are complete. The printed proof and final author acceptance remain pending.

The local book candidate on codex/book-phase11 is 2fbab43f611bb0725a41feb576f4a8a6b5770755. The source commit for its Release pair is 57d4ded72502556cc9b80e023de31791e59171c8. The reviewed starting book and register were 6020ce821cf7ebdde6894772ceffa766786029f7 and 6c4cfd2aa342925ec7a8f259be81895782752825. The main branches remain at 4a8288c695ce0691d235a6e5c9893e7ab0962b20 for the book and e0c05c50bbcd2606d5a2e22c347e5d80a113cb45 for the product. PyxCybSim 1.3.0 at ea0acc0e3a0767cd5c02a802cf72f9ed21d0ebfe remains the software reference.

The corrected figures are 1.1, 1.2, 2.1, 3.1, 4.1, 6.5–6.7, 8.1, 9.1 and 12.1. Figure 6.2 serves as the size reference. The manuscript uses smaller literal paths and selected identifiers, a sans-serif style for interface labels and breaks at existing path separators. The 419 listing fingerprints, 739 bilingual positions, 262 compiled destinations, plotted data and eight approved captures were checked. R170, R197, R208, R236, R249, the Qt failures and portable openpyxl limitation retain their recorded product dispositions. The checks reuse existing scientific and runtime evidence.

| Release | Pages | Bytes | SHA-256 |
|---|---:|---:|---|
| EN | 421 | 7390552 | 4492be5f3f40e2694d9b621c7074c7fd1ad5a4fc525d0d733d5af6703760386e |
| ES | 443 | 7530443 | d0a811ca045bca3db6ab2907d82b866b96c181f618ae4031ec536badcb18b609 |

The four clean builds finished with exit code 0. Both Release page renders match their development renders at 150 ppi. The editorial scope, before/after PDF pairs, point measurements, print selection and review records are indexed from pyxcybsim/editorial/phase11/informe-r1.md and guia-r1.md in the book worktree. Commands and native logs are stored under notes/P11/r1 and notes/agent-runs. The v45 evidence and source history remain available for the acceptance comparison.

**Phase 11.A–E · COMPLETE / VALIDATED. P11-R1 · COMPLETE / VALIDATED. Phase 11 · FINAL CANDIDATE READY / AUTHOR ACCEPTANCE PENDING. Phase 12 · NOT STARTED.** The next authorized step is to record the author's verdict on the two identified proofs. Publishing, promoting the candidate and starting Phase 12 each require subsequent authorization.

## 2026-12-09 · Phase 11 final acceptance and publication

**11.A–E: PASS / COMPLETE / VALIDATED. P11-R1 and final bounded corrections: PASS / COMPLETE / VALIDATED. Phase 11: PASS / COMPLETE / AUTHOR APPROVED / PUBLISHED.** The author accepted the reviewed bilingual candidate subject to the focused corrections and their verification, and authorized publication. The conditions have been met. Closure is based on the verified digital editions and the author's explicit decision. No physical print inspection is recorded and no separate editorial acceptance gate remains for Phase 11.

The published book is [simulation_books@`c1a1d93c30c6e6b73d7502e3cc8ef7250daecfd0`](https://github.com/mpradovelasco/simulation_books/tree/c1a1d93c30c6e6b73d7502e3cc8ef7250daecfd0/pyxcybsim). The final source correction is `bd275ec5ae21b1112530df8ed5f929f96fa571af`. The two P11-R1 starting candidates were `2fbab43f611bb0725a41feb576f4a8a6b5770755` (book) and `416a734c98499f4ea58fe1af3af8576737b45f57` (editorial records). The verified starting main commits were `4a8288c695ce0691d235a6e5c9893e7ab0962b20` and `e0c05c50bbcd2606d5a2e22c347e5d80a113cb45`, respectively. The reference product remains PyxCybSim v1.3.0 at `ea0acc0e3a0767cd5c02a802cf72f9ed21d0ebfe`.

| Release path in the book | Pages | Bytes | SHA-256 |
| --- | ---: | ---: | --- |
| `build/book/pyxcybsim-book.pdf` | 421 | 7 390 552 | `9faab6021f319b9e980a8b6c084beaa29bebed114304c36cf9bc8f3db5cd96a6` |
| `build/es/pyxcybsim-libro-es.pdf` | 443 | 7 530 454 | `c98243a0a446a19cea16bbd37071caa04e64b2b413015ddd1cba742b45c7cdd6` |

The five-stage architecture of Figure 4.1 (`f:pkmetricsArchitecture`) retains its geometry, relationships and bilingual labels. The headings and supporting text now measure 8.53 and 7.84 pt compared with 9.69 and 8.30 pt in P11-R1. Spanish §4.2.4 uses «núcleo reducido del sistema» for *reduced core system*. The four canonical clean builds returned 0, as did synchronization, bilingual structure, compiled destinations, figure register, listing inventory and PDF audits. All 419 listings and the eight approved screenshots retain their established identities. The page-render comparison carried forward 861 pages of visual coverage and the focused review covered EN 75–77 and ES 68–70 and 80–82. Development and Release renders match throughout. The [acceptance record and its evidence index](https://github.com/mpradovelasco/simulation_books/blob/c1a1d93c30c6e6b73d7502e3cc8ef7250daecfd0/pyxcybsim/editorial/phase11/aceptacion-cierre.md) link the native build logs, four-page comparison, PDF identities and final reconciliation dispositions. Earlier qualifications, including optional and environment-dependent workflows, retain their recorded scope.

The [product findings inventory](validation/book_phase11_software_findings.md) records the unresolved software issues and their classification, including R170, R197, R208, R236, R249, the ten v14 Qt failures and the v15 portable openpyxl limitation. The [evidence archive](validation/book_phase11_software_evidence.zip) contains 50 verified members, 1 087 105 bytes, SHA-256 `b417608db5b130672fd6087f704d291146f36b5c5e6f763d66971514dd11dc4f`. Its [per-entry manifest](validation/book_phase11_software_evidence.json) and the historical book records preserve the reproduction evidence.

**Phase 12: READY FOR SEPARATE AUTHORIZATION / NOT STARTED.** The cross-campaign [product roadmap](pyxcybsim_next_product_stage_roadmap.md#post-book-01--software-roadmap-consolidation-and-technical-debt-reconciliation) registers POST-BOOK-01 as planned after Book Phase 12, subject to separate authorization and with execution pending. The book remains the documentation of PyxCybSim 1.3.0.

## 2026-12-09 · Phase 12 technical release closure

**Historical record submitted for final author acceptance. REPRODUCIBLE RELEASE CLOSURE VALIDATED / FINAL AUTHOR ACCEPTANCE PENDING.** The English and Castilian Spanish first editions are verified and ready for the author's final release decision. Execution used `stop_after_each_phase` with `MAX_PHASES_PER_RUN = 1`.

The fetched publication heads were `simulation_books/main@c1a1d93c30c6e6b73d7502e3cc8ef7250daecfd0` and `PyxCybSim/main@0332e81d544090ddc48df28bf0e03dd47527fa25`. The book publication directly follows the frozen final manuscript correction `bd275ec5ae21b1112530df8ed5f929f96fa571af`. The software reference is PyxCybSim `v1.3.0` at `ea0acc0e3a0767cd5c02a802cf72f9ed21d0ebfe`. The two approved artifacts retain the paths and SHA-256 digests in the Phase 11 acceptance table above.

The four canonical clean builds exited 0 in a checkout of the frozen source with isolated outputs. The bilingual audits verified 739 corresponding positions, 419 shared listings and 262 semantic destinations. The figure register identifies 33 figures and subfigures, including eight screenshots with verified provenance and approval fingerprints. Figure 4.1 retained the measured 8.53 pt headings and 7.84 pt supporting text.

All 864 rendered pages and extracted page texts matched the approved editions. PDF geometry is 6 × 9 in, 432 × 648 pt, with zero rotation, 10 pt base type and two-sided composition. The original visual coverage carries forward through matching PNG hashes at 150 dpi. All bytes match after normalizing the PDF creation and modification dates and the trailer file identifier. The four newly compiled PDFs have distinct raw SHA-256 digests. The approved PDFs retain their original bytes. The inherited underfull-box disposition remains in force. Phase 11 digital acceptance stands, and the Preface remains deferred.

The local book commit `simulation_books@b83495b0359b34ddde89631579e4c36dcff7f634` adds only `pyxcybsim/editorial/phase12/README.md`, `manifiesto-release.json` and `validacion-cierre.zip`. The archive contains 73 verified entries, 1,404,378 bytes, SHA-256 `290b61a2afeffd1704d7a8bf13b9312dd8bc9c2cb06ef83b03d0863826bd5000`. It includes the isolated build commands and exit codes, native and monitored logs, checks, frozen Git inventory and page comparisons. The [software evidence archive](validation/book_phase11_software_evidence.zip) passed its published 50-entry manifest and its 24 referenced historical book files were located and verified. Existing scientific and runtime qualification and all software dispositions remain in force.

**Stop for final author acceptance of both editions.** Record the author's explicit decision against the two approved PDF identities when received. Phase 12 records are local pending that decision and any separately authorized publication. [POST-BOOK-01](pyxcybsim_next_product_stage_roadmap.md#post-book-01--software-roadmap-consolidation-and-technical-debt-reconciliation) remains planned and unstarted. It requires completed Book Phase 12 and separate author authorization.

## 2026-12-09 · Version 1 final author acceptance and publication

**Book Phase 12 · PASS / COMPLETE / AUTHOR APPROVED / PUBLISHED.**

**English and Castilian Spanish first editions · COMPLETE / AUTHOR APPROVED / PUBLISHED.**

On 2026-12-09 the author accepted the reviewed reproducible release closure and both exact first-edition PDFs in the Phase 11 acceptance table. The decision covers the complete scientific, technical, editorial, graphical and bilingual validation and the maintenance policy. The reviewed candidates were `simulation_books@b83495b0359b34ddde89631579e4c36dcff7f634` and `PyxCybSim@82918c8855da4c25d0f6e3494ac82f73ec241072`. The [final decision](https://github.com/mpradovelasco/simulation_books/blob/1ca06821c06279d54e9c2f0ae6a8f438dffe11b3/pyxcybsim/editorial/phase12/README.md), [release manifest](https://github.com/mpradovelasco/simulation_books/blob/1ca06821c06279d54e9c2f0ae6a8f438dffe11b3/pyxcybsim/editorial/phase12/manifiesto-release.json) and [validation archive](https://github.com/mpradovelasco/simulation_books/blob/1ca06821c06279d54e9c2f0ae6a8f438dffe11b3/pyxcybsim/editorial/phase12/validacion-cierre.zip) were published first at `simulation_books/main@1ca06821c06279d54e9c2f0ae6a8f438dffe11b3`.

The four clean builds and the text and raster comparisons for all 864 pages remain the technical evidence. The raw rebuild hashes differ. The bytes agree after normalizing only `/CreationDate`, `/ModDate` and the trailer `/ID`. The two approved artifacts retain their original bytes. The 30 Windows line-ending differences in the figure-register verification, the inherited underfull-box warnings, digital acceptance and the deferred Preface retain their documented dispositions. The manuscript correction `bd275ec5ae21b1112530df8ed5f929f96fa571af` and PyxCybSim software `v1.3.0` at `ea0acc0e3a0767cd5c02a802cf72f9ed21d0ebfe` retain their authority.

The [bilingual maintenance baseline](https://github.com/mpradovelasco/simulation_books/blob/1ca06821c06279d54e9c2f0ae6a8f438dffe11b3/pyxcybsim/editorial/edicion-completa.md) allows either language to originate a substantive correction, with reconciliation in both editions. The published software findings and historical reproduction evidence remain available. **Editorial roadmap complete.** [POST-BOOK-01](pyxcybsim_next_product_stage_roadmap.md#post-book-01--software-roadmap-consolidation-and-technical-debt-reconciliation) is ready for separate author authorization and has not started.
