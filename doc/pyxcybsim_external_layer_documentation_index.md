# PyxCybSim External Layer Documentation Index

Pre-Phase 30 audit index, with Phase 32 final status update and external
layer vNext W7 update, for the external FMU/OpenModelica/CybSim documentation
under `doc/`. This index does not replace the source documents. It identifies
which documents are authoritative now, which are technical traceability
records, and which are historical or superseded for current external-layer
work.

## Audit Scope

Inspected external-layer and roadmap/status material includes:

- `doc/pyxcybsim_external_model_standalone_workflow_roadmap.md`
- `doc/pyxcybsim_external_model_api_status.md`
- `doc/pyxcybsim_cybsim_openmodelica_access_roadmap.md`
- `doc/pyxcybsim_direct_openmodelica_runtime_design.md`
- `doc/pyxcybsim_direct_openmodelica_metadata_result_extraction_design.md`
- `doc/pyxcybsim_direct_openmodelica_execution_options_inputs_batch_design.md`
- `doc/pyxcybsim_external_population_ensemble_design.md`
- `doc/pyxcybsim_external_stochastic_population_design.md`
- `doc/pyxcybsim_external_pknca_nonmem_export_design.md`
- `doc/pyxcybsim_external_experimentspec_integration_design.md`
- `doc/pyxcybsim_external_experimentspec_runner_semantics.md`
- `doc/pyxcybsim_external_dataset_bridge_design.md`
- `doc/pyxcybsim_external_timeseries_analysis_design.md`
- `doc/pyxcybsim_external_model_scenario_adapter_design.md`
- `doc/pyxcybsim_experimentspec_v1_0_handoff_report.md`
- `doc/pyxcybsim_experimentspec_v1_0_phase5i_strict_version_doc_cleanup_audit.md`
- `doc/archive/experimentspec_dev_notes/*.md`
- `MARKED_TESTS_MANIFEST.md`

Operational and unrelated documentation inspected for context:

- `doc/guia_operativa_agentes_pyxcybsim.md`
- `doc/guia_prompt_files_copilot_codex.md`
- `doc/pyxcybsim_sources_bundle_repo_wide_audit.md`
- `doc/pyxcybsim_book_v1_0_phase5l0_nomenclature_latex_audit.md`
- `doc/pyxcybsim_book_v1_0_phase5l5_final_compile_report.md`
- `doc/winedt-agent-brief.md`

## Current Authorities

| Topic | Path | Status | Phase coverage | Purpose and notes |
|---|---|---|---|---|
| Roadmap/status | `doc/pyxcybsim_external_model_standalone_workflow_roadmap.md` | current | Phases 14-32, with Phase 22F-31 complete and Phase 32 recommended next | Authoritative external-layer roadmap. It records the standalone external boundary, completed phases, deferred debt, the Phase 30 tutorial/example result, the Phase 30A direct OM sequential prototype, the Phase 31 book/debt documentation result, and the recommendation to continue to Phase 32. |
| Public API/status | `doc/pyxcybsim_external_model_api_status.md` | current | Phases 12-31 plus next phases | Authoritative API/status reference for intended-public external APIs and boundaries. It is a status reference, not an implementation spec. |
| Test marker status | `MARKED_TESTS_MANIFEST.md` | current | Phases 22F-31 | Authoritative marker/status manifest for sandbox versus optional external-runtime coverage. Confirms Phase 29-30A external tests are sandbox, Phase 31 adds no marked tests, and real FMU/OpenModelica/R/NONMEM execution remains out of normal CI. |
| Book integration handoff | `doc/pyxcybsim_external_layer_book_integration.md` | current | Phases 22F-31 plus vNext W7 | Current book/user-facing synthesis of implemented external-layer architecture, APIs, examples, limitations, vNext wrapper/expression-input example taxonomy, and future-book placement. |
| Future technical debt | `doc/pyxcybsim_external_layer_future_technical_debt.md` | current | Phase 31 and future versions plus vNext W7 | Canonical future-debt register after Phase W7. Records remaining external-layer debt, deferral rationale, risk, blocking status, validation strategy, and Phase 5 external export hardening as the next roadmap step. |
| Final external-layer handoff | `doc/pyxcybsim_external_layer_final_handoff_report.md` | current | Phases 22F-32 | Final engineering handoff for the completed external-layer development cycle. Summarizes implemented surfaces, tests, docs, limitations, future debt, validation commands, and recommended future version sequence. |

## Technical Design Documents

| Topic | Path | Status | Phase coverage | Purpose and notes |
|---|---|---|---|---|
| FMU runtime and early Modelica access | `doc/pyxcybsim_cybsim_openmodelica_access_roadmap.md` | historical phase design still useful for traceability | Early Phases 1-7 | High-level initial roadmap for CybSim/OpenModelica access. Superseded for current sequencing by the standalone workflow roadmap, but still useful for why the external layer stayed controlled and mockable. |
| Direct OpenModelica runtime | `doc/pyxcybsim_direct_openmodelica_runtime_design.md` | current technical design | Phase 22D with Phase 22E-22I notes | Design and traceability for `core.models_mo.om_runtime`. Current limitation notes remain valid: `val(...)` extraction is primary; result-file parsing, richer options, inputs, and batch execution remain deferred. |
| Direct OM metadata/result extraction | `doc/pyxcybsim_direct_openmodelica_metadata_result_extraction_design.md` | current technical design | Phase 22G with Phase 22H/22I notes | Authority for direct OM metadata/provenance design. Phase 22H implemented the conservative subset; result-file parsing remains secondary/deferred. |
| Direct OM options/input/batch design | `doc/pyxcybsim_direct_openmodelica_execution_options_inputs_batch_design.md` | current technical design | Phase 22I with Phase 30A implementation note | Design authority for direct OM safe options, case/batch semantics, result-file collision policy, timeout policy, input trajectories, and parallel safety. Phase 30A implemented the safe sequential case/batch subset in `core.models_mo.om_external_runner`; input trajectories, external tables, timeout enforcement, and parallel execution remain deferred. |
| External population/ensemble | `doc/pyxcybsim_external_population_ensemble_design.md` | historical phase design still useful for traceability | Phases 16-17 | Earlier deterministic population/ensemble design implemented by `core.models_mo.external_population`. Still useful background for Phase 24 stochastic population materialization. |
| External stochastic population | `doc/pyxcybsim_external_stochastic_population_design.md` | current technical design | Phases 23-24, with Phase 25/27 and vNext Phase 6/7 cross-references | Authority for materialization-first stochastic population contracts and real-execution design/prototype. Phase 24 materialization is complete; Phase 6 defines the execution/result/failure boundary; Phase 7 implements the fake-first Python API prototype while mandatory real backend validation remains deferred. |
| External PKNCA/NONMEM table-only export | `doc/pyxcybsim_external_pknca_nonmem_export_design.md` | current technical design | Phases 25-26, with Phase 27 and vNext Phase 5 cross-references | Authority for table-only PKNCA/NONMEM export. Phase 26 implemented table builders/writers; vNext Phase 5 added schema metadata, collision diagnostics, and deterministic export/dose-table ambiguity rejection. R/PKNCA execution, NONMEM control streams, NONMEM execution, and result parsing remain deferred. |
| External `.experimentspec` integration | `doc/pyxcybsim_external_experimentspec_integration_design.md` | current technical design | Phases 27-29 | Authority for the external `VERSION: 1.1` branch, parser/IR/validation prototype, and explicit single-run execution prototype. Confirms Phase 30 can demonstrate the explicit path without internal scenario conversion. |
| External dataset bridge | `doc/pyxcybsim_external_dataset_bridge_design.md` | current technical design | Phases 18-20, with Phase 21/22B notes | Authority for mapping external outcomes/batches into explicit long/wide tables and bridge artifacts. It is not a scenario-result converter. |
| External time-series metrics | `doc/pyxcybsim_external_timeseries_analysis_design.md` | current technical design | Phases 21-22B | Authority for generic external time-series metrics consuming bridged tables. PK-specific PKNCA/NONMEM metrics remain out of scope. |
| Scenario adapter boundary | `doc/pyxcybsim_external_model_scenario_adapter_design.md` | historical phase design still useful for traceability | Phase 4 with Phase 13/18 updates | Earlier scenario-adapter design. The explicit update at the top marks it as historical and states that external workflows should remain standalone by default. |

## Tutorial and Book Candidates

| Topic | Path | Status | Phase coverage | Purpose and notes |
|---|---|---|---|---|
| External tutorial candidates | `experiments/tutorial/external_openmodelica_fmu_control_tutorial.ipynb`; `experiments/tutorial/external_fmu_workflow_dataset_metrics_tutorial.ipynb` | tutorial/book candidate | Phases 22B/22F and future Phase 31 | Candidate source material for later book synthesis. Phase 30 did not modify notebook cells. |
| External `.experimentspec` script tutorial | `experiments/tutorial/external_experimentspec_single_run_example.experimentspec`; `experiments/tutorial/external_experimentspec_single_run_demo.py` | current tutorial/book candidate | Phase 30 | Minimal fake-first external V1.1 tutorial. Demonstrates parse/validate, explicit external prepare/lower/run file entry point, default bridge artifact, and table-only PKNCA artifact from an explicit dose table. It intentionally does not require real FMU/OpenModelica, R/PKNCA, NONMEM, PyFMI, direct OM batch/input/parallel, or internal scenario conversion. |
| External layer book handoff | `doc/pyxcybsim_external_layer_book_integration.md` | current book synthesis source | Phase 31 plus vNext W5 | Coherent book/manual source material covering external architecture, FMU/FMPy, direct OM single-run and sequential batch, dataset bridge, metrics, exports, stochastic materialization, table-only PKNCA/NONMEM exports, external V1.1 `.experimentspec`, vNext wrapper/expression-input tutorial taxonomy, limitations, and future placement. |
| Experiment-spec V1.0 handoff | `doc/pyxcybsim_experimentspec_v1_0_handoff_report.md` | current API/status reference for internal `.experimentspec` V1.0, not external authority | Internal V1.0 handoff | Useful to distinguish internal V1.0 from external V1.1. It should not be treated as the authority for external FMU/direct OM declarations. |
| Strict version cleanup audit | `doc/pyxcybsim_experimentspec_v1_0_phase5i_strict_version_doc_cleanup_audit.md` | historical phase design still useful for traceability | Internal V1.0 cleanup | Useful background for source-version discipline. It predates external V1.1 and is not the external branch authority. |
| Book compile reports | `doc/pyxcybsim_book_v1_0_phase5l0_nomenclature_latex_audit.md`; `doc/pyxcybsim_book_v1_0_phase5l5_final_compile_report.md` | candidate for book synthesis | Book Phase 5L | Relevant only to future Phase 31 book integration. Not external-layer roadmap or API authority. |
| Source bundle audit | `doc/pyxcybsim_sources_bundle_repo_wide_audit.md` | unrelated to current external layer | Source-bundle audit | Mentions `.experimentspec`, PKNCA/NONMEM, and Modelica/FMUs as bundle categories, but is not an external-layer design/status authority. |

## Archived Experiment-Spec Development Notes

| Path pattern | Status | Phase coverage | Purpose and notes |
|---|---|---|---|
| `doc/archive/experimentspec_dev_notes/ExperimentSpec_Architecture_doc.md` | historical phase design still useful for traceability | early internal `.experimentspec` architecture | Archived internal DSL architecture, not external V1.1 authority. |
| `doc/archive/experimentspec_dev_notes/EXPERIMENTSPEC_V0_1_IMPLEMENTATION_PLAN.md` | superseded | V0.1 plan | Superseded by V1.0/V1.1 implementation. |
| `doc/archive/experimentspec_dev_notes/pyxcybsim_experimentspec_v0_*` | superseded | V0.1-V0.9.1 internal DSL work | Archived historical material. Some PKNCA/NONMEM table notes are useful traceability, but the current external table-only authority is `doc/pyxcybsim_external_pknca_nonmem_export_design.md`. |
| `doc/archive/experimentspec_dev_notes/pyxcybsim_experimentspec_v1_0_phase*` | historical phase design still useful for traceability | V1.0 internal DSL/book work | Useful for internal DSL/book traceability. Not current authority for external V1.1 FMU/direct OM declarations. |

## Current Deferred Debt

The following debt is documented and non-blocking after Phase 7:

- timeout policy;
- direct OM input trajectory real-backend hardening;
- broader external input tables;
- broader `CombiTimeTable` workflows;
- direct OM parallel safety;
- optional real stochastic backend smoke/declarative exposure;
- R/PKNCA execution;
- NONMEM control streams, execution, and result parsing;
- export hardening;
- broader external execution orchestration;
- optional real backend smoke coverage.

Phase 30A implemented the direct OM safe-options, case-wrapper, sequential
batch, deterministic per-case working-directory, deterministic result-file
stem, failure-isolation, and partial-result subset. External Layer vNext
Phase 2B later added a Modelica text-table writer and explicit wrapper
parameter override mapping for direct OM input trajectories. Phase 2C proved
real table-file consumption for `CombiTimeTableSmoke.TableSignal`. Phase W0
audited the boundary between scalar overrides, explicit wrappers, table
preparation, and unsupported dynamic targets. Phase W1 added the inert internal
wrapper registry/spec IR. Phase W2 made explicit wrapper specs first-class
Direct OM case/request targets. Phase 3 added the Direct OM parallel-safety
design, and Phase 4 added fake-first artifact-isolation diagnostics while
preserving sequential execution. Phase X1 designed external expression inputs,
Phase X2 added the inert parser/IR source gate, Phase X3 added static and
model-bound validation, Phase X4 added inert backend-neutral lowering, Phase X5
added expression evaluation/table materialization, and Phase X6 added explicit
wrapper request binding for those materialized tables. Phase X7 added
fake-first tutorial visibility, W4/X8 added generated wrapper artifacts, X9
added fake-first analytic-vs-table review, X10 added optional real runtime
smoke evidence, X11 added explicit reviewed analytic wrapper request
preparation, and X12 added optional runtime evidence through the X11 binding
path. Phase W5 added tutorial/book-ready wrapper example classification and
report-shape clarity. Phase W6 opened the fake-first `.experimentspec`
table-first integration gate with explicit artifact ownership. Phase W7 added
optional real-runtime evidence for that W6 table-first `.experimentspec` path.
Phase 6 documented how already materialized stochastic external populations
should execute later through explicit FMU or Direct OM runner primitives while
preserving case order, seed provenance, partial-failure diagnostics, and
dataset/export/metrics boundaries. Phase 7 implemented that fake-first Python
API prototype with FMU and Direct OM runner injection. The remaining direct OM
debt is timeout enforcement, broader external tables, and any future real
process-isolated parallel execution.

Primary debt references:

- direct OM debt: `doc/pyxcybsim_direct_openmodelica_execution_options_inputs_batch_design.md`
- roadmap placement: `doc/pyxcybsim_external_model_standalone_workflow_roadmap.md`
- API/status debt summary: `doc/pyxcybsim_external_model_api_status.md`
- future debt register: `doc/pyxcybsim_external_layer_future_technical_debt.md`
- test/CI runtime boundary: `MARKED_TESTS_MANIFEST.md`

## Audit Decision and Phase 30 Update

Pre-Phase 30 recommendation:

Recommendation A: Continue to Phase 30 — Tutorial Refresh and External
`.experimentspec` Example.

Rationale:

- roadmap/status documents are coherent enough for tutorial work after the
  small Phase 30A deferral note and API/status refresh;
- documentation contradictions that could mislead Phase 30 were limited to
  stale API/status omissions and older optional direct OM phase placement;
- deferred direct OM, stochastic, R/PKNCA, NONMEM, and export hardening debt is
  clearly tracked and non-blocking for a single-run tutorial/example;
- Phase 30 can proceed without consolidating all documentation into one file;
- no stale document requires deletion or large cleanup before tutorial
  generation.

Recommended next phase: Phase 30 — Tutorial Refresh and External .experimentspec Example.

Phase 30 completion update:

- the tutorial/example was added as
  `experiments/tutorial/external_experimentspec_single_run_example.experimentspec`
  and `experiments/tutorial/external_experimentspec_single_run_demo.py`;
- focused sandbox coverage was added in
  `tests/test_external_experimentspec_tutorial_example.py`;
- the example is fake-first, deterministic, single-run, and does not require
  real FMU/OpenModelica, R/PKNCA, NONMEM, PyFMI, direct OM batch/input/parallel,
  or internal scenario runtime-object conversion;
- no documentation consolidation, document deletion, or book prose generation
  was performed in Phase 30.

Post-Phase 30 recommendation:

Recommendation B: Insert Phase 30A — Direct OM Sequential Options/Case/Batch
Prototype before Phase 31.

Recommended next phase: Phase 30A — Direct OM Sequential Options/Case/Batch Prototype.

Phase 30A completion update:

- direct OM sequential case/options/batch support was added in
  `core.models_mo.om_external_runner`;
- focused sandbox coverage was added in `tests/test_om_external_runner.py`;
- the implementation is fake-first and does not require real OpenModelica,
  OMPython, CybSim resources, notebooks, R/PKNCA, NONMEM, or PyFMI;
- no `.experimentspec` parser/IR expansion, internal scenario conversion,
  direct OM input trajectory support, external input table support, or parallel
  direct OM execution was added.

Post-Phase 30A recommendation:

Recommendation A: Continue to Phase 31 — Book Documentation Integration.

Recommended next phase: Phase 31 — Book Documentation Integration.

Phase 31 completion update:

- book/user-facing external-layer source material was added in
  `doc/pyxcybsim_external_layer_book_integration.md`;
- a canonical future technical debt register was added in
  `doc/pyxcybsim_external_layer_future_technical_debt.md`;
- no runtime, parser/IR, execution, notebook, direct OM input trajectory,
  direct OM parallel, real stochastic execution, R/PKNCA execution, NONMEM
  execution/control/result parsing, PyFMI production support, or new
  `.experimentspec` feature was added.

Post-Phase 31 recommendation:

Recommendation A: Continue to Phase 32 — Final External Layer Audit and Cleanup.

Recommended next phase: Phase 32 — Final External Layer Audit and Cleanup.

Phase 32 completion update:

- final external-layer handoff/status report added as
  `doc/pyxcybsim_external_layer_final_handoff_report.md`;
- implemented module/API surfaces, tests, tutorial/example files, docs,
  public exports, architecture boundaries, `.experimentspec` separation, and
  future debt register were audited;
- no new runtime, parser/IR, execution, direct OM input trajectory, direct OM
  parallel, real stochastic execution, R/PKNCA, NONMEM, PyFMI production, or
  `.experimentspec` syntax feature was added.

Current cycle status: closed after Phase 32. Future-version work should follow
the debt register and final handoff report rather than extending this phase.

## vNext Planning Authorities

| Topic | Path | Status | Phase coverage | Purpose and notes |
| --- | --- | --- | --- | --- |
| vNext roadmap | `doc/pyxcybsim_external_layer_vnext_roadmap.md` | current vNext planning | External Layer vNext Phases 1-13 | Defines the next external-layer sequence after the closed Phases 22F-32 cycle. Distinguishes blocking and non-blocking debt, design and prototype phases, optional runtime phases, backend-specific phases, and declarative `.experimentspec` phases. |
| External expression inputs roadmap | `doc/pyxcybsim_external_layer_vnext_expression_inputs_plan.md` | current vNext planning | External Layer vNext W0-W7 and X1-X12 decisions | Defines how external expression inputs must lower through scalar overrides, explicit wrappers, generated wrapper artifacts, reviewed binding, or unsupported diagnostics. Records `VERSION: 1.2` with `EXTERNAL_INPUT_TRAJECTORIES`, table-first lowering, no direct `DYNAMIC_INPUT` reuse, optional X8 analytic wrapper generation, X9 fake-first equivalence review, X10 guarded runtime-smoke evidence, X11 reviewed-binding request preparation, X12 guarded reviewed-binding runtime smoke evidence, W5 tutorial/book-ready wrapper example consolidation, W6 optional `.experimentspec` integration gate, W7 optional runtime evidence for that gate, and Phase 5 as the recommended following prompt in section 9. |
| External expression inputs design | `doc/pyxcybsim_external_model_expression_inputs_design.md` | current design contract | External Layer vNext Phase X1 | Records the future external expression-input source contract: `VERSION: 1.2`, canonical `EXTERNAL_INPUT_TRAJECTORIES`, reserved `EXTERNAL_INPUTS`, external `DYNAMIC_INPUT` rejection, inert PyxCybSim expression AST boundary, validation sequence, table-first lowering, explicit Modelica wrapper binding, provenance, diagnostics, and X2-X6 test matrix. It adds no parser/runtime behavior. |
| Direct OM input trajectories | `doc/pyxcybsim_direct_openmodelica_input_trajectory_design.md` | current technical design | External Layer vNext Phase 1 | Designs direct OpenModelica input trajectories without implementation. Defines candidate Modelica mechanisms, first safe trajectory subset, model requirements, file and working-directory policy, units/time policy, batch interaction, diagnostics, Phase 2 prototype scope, and future `.experimentspec` relationship. |
| Direct OM input trajectory prototype | `core/models_mo/om_input_trajectories.py`; `tests/test_om_input_trajectories.py` | current fake-tested prototype plus real wrapper proof | External Layer vNext Phases 2, 2B, and 2C | Implements explicit scalar direct OM trajectory contracts, deterministic per-case CSV table writing, Modelica text table writing, explicit wrapper parameter override mapping through `OMExternalCaseSpec`/`OMSimulationRequest`, and one real explicit `CombiTimeTable` wrapper smoke. It does not modify arbitrary Modelica source, generate wrappers for arbitrary models, add `.experimentspec` syntax, or route through internal scenario input compilation. |
| Direct OM real input wrapper design | `doc/pyxcybsim_direct_openmodelica_real_input_wrapper_design.md` | current technical design and proof record | External Layer vNext Phases 2A, 2C, W0, W1, W2, W4, W5, W6, W7, X8, X9, X10, X11, and X12 | Designs the real-consumption bridge after the prepared-only Phase 2 prototype, records the Phase 2C explicit wrapper proof using `Modelica.Blocks.Sources.CombiTimeTable`, `tableOnFile=true`, and path/table-name parameter overrides, records the W0 scalar-override versus wrapper/table audit, records the W1 wrapper registry/spec IR, records the W2 first-class Direct OM wrapper target binding, records W4 deterministic generated-wrapper artifact policy, records X8 optional analytic wrapper artifacts as review-only, records X9 fake-first analytic-vs-table review reports, records X10 optional real-runtime smoke evidence for one reviewed generated analytic wrapper, records X11 fake-first reviewed analytic wrapper binding metadata, records X12 optional reviewed-binding runtime evidence, records W5 tutorial/book-ready example classification, records W6 `.experimentspec` table-first integration, and records W7 optional real-runtime evidence for that W6 path. |
| Direct OM wrapper registry and binding | `core/models_mo/om_wrapper_registry.py`; `core/models_mo/om_external_runner.py`; `core/scenarios/experiment_specs/external_input_trajectories.py`; `tests/test_om_wrapper_registry.py`; `tests/test_om_input_trajectories.py`; `tests/test_experiment_spec_external_input_trajectories.py` | internal registry plus fake-tested request binding | External Layer vNext Phases W1, W2, and X6 | Adds frozen specs for scalar parameter overrides, explicit table-file wrappers, unsupported dynamic targets, result mappings, and a default registry entry for `CombiTimeTableSmoke.TableSignal`. W2 allows `OMExternalCaseSpec.wrapper_spec` / `wrapper_spec_id` to drive Direct OM request preparation for explicit wrapper cases. X6 adds caller-owned `OMExternalCaseSpec.input_trajectory_files` and binds Phase X5 materialized expression-input tables to explicit wrapper requests through `bind_materialized_external_input_trajectory_tables_to_om_case(...)`. It performs no OpenModelica execution in sandbox tests, wrapper generation, `.experimentspec` automatic runtime execution, or internal scenario input compilation. |
| Direct OM wrapper generation | `core/models_mo/wrapper_generation.py`; `tests/test_om_wrapper_generation.py` | internal opt-in generated artifact helper | External Layer vNext Phase W4 | Renders one approved `CombiTimeTable`-style generated wrapper package from structured data, writes `package.mo` and `package.manifest.json` only below a caller-supplied controlled output root, and records generator version, source-spec metadata, checksum, generated files, generated-wrapper flags, and provenance. It does not register generated wrappers automatically, execute OpenModelica, translate analytic expressions, modify CybSim/user packages, or change `.experimentspec` runtime behavior. |
| Direct OM analytic expression wrapper generation | `core/models_mo/expression_wrapper_generation.py`; `tests/test_om_expression_wrapper_generation.py` | internal opt-in generated analytic artifact helper | External Layer vNext Phase X8 | Renders a trusted inert expression AST subset to deterministic generated Modelica wrapper source, with explicit time-unit conversion and unit-normalization metadata. It composes with W4 artifact writing and does not register, bind, execute, modify user/CybSim Modelica packages, or change `.experimentspec` runtime behavior. |
| Direct OM analytic expression wrapper equivalence review | `core/models_mo/expression_wrapper_equivalence.py`; `tests/test_om_expression_wrapper_equivalence.py` | internal fake-first review helper | External Layer vNext Phase X9 | Compares approved X8 analytic wrapper semantics against the trusted X5 table-materialization evaluator on explicit deterministic sample grids, recording time/unit metadata, tolerances, max absolute/relative differences, pass/fail status, and validation-only provenance. It does not write, register, bind, or execute generated wrappers and does not change `.experimentspec` runtime behavior. |
| Direct OM analytic expression wrapper runtime smoke | `experiments/tutorial/direct_om_analytic_expression_wrapper_demo.py`; `tests/test_om_expression_wrapper_real_smoke.py` | guarded optional runtime demo/test | External Layer vNext Phase X10 | Generates one X8 analytic wrapper artifact under a caller/test-controlled output root, writes the X9 equivalence report, optionally loads the generated package into real OpenModelica, compares runtime `y` values against the X9 deterministic samples, and records pass/fail/skip evidence in `x10_runtime_smoke_report.json`. It does not register or bind generated wrappers automatically and does not change `.experimentspec` runtime behavior. |
| Direct OM analytic expression wrapper reviewed binding | `core/models_mo/expression_wrapper_binding.py`; `tests/test_om_expression_wrapper_binding.py` | internal fake-first binding helper | External Layer vNext Phase X11 | Validates caller-owned X8 artifact metadata, a passing X9 review report, and optional X10 pass/skip evidence before preparing inspectable `OMExternalCaseSpec`/`OMSimulationRequest` metadata for the reviewed generated wrapper. It preserves artifact/review/smoke provenance, loads the generated package only through explicit request metadata, and does not execute OpenModelica, register generated wrappers, or change `.experimentspec` runtime behavior. |
| Direct OM reviewed analytic expression wrapper binding runtime smoke | `experiments/tutorial/direct_om_reviewed_expression_wrapper_binding_demo.py`; `tests/test_om_expression_wrapper_binding_real_smoke.py` | guarded optional runtime demo/test | External Layer vNext Phase X12 | Generates one X8 analytic wrapper artifact under a caller/test-controlled output root, writes the X9 equivalence report, prepares the X11 reviewed binding, optionally simulates the X11-prepared `OMSimulationRequest` in real OpenModelica, compares runtime `y` values against the X9 deterministic samples, and records pass/fail/skip evidence in `x12_reviewed_binding_runtime_smoke_report.json`. It does not register or automatically bind generated wrappers and does not change `.experimentspec` runtime behavior. |
| External expression-input wrapper tutorial | `experiments/tutorial/external_expression_input_trajectory_wrapper_demo.py`; `experiments/tutorial/external_expression_input_trajectory_wrapper_demo.ipynb`; `tests/test_experiment_spec_external_input_runtime_smoke.py` | current fake-first tutorial plus optional runtime smoke | External Layer vNext Phases X7, W5, W6, and W7 | Demonstrates the X5/X6/W6 path: external `VERSION: 1.2` expression-input validation/lowering, deterministic `modelica_text` table materialization, explicit `CombiTimeTableSmoke.TableSignal` wrapper binding, request-visible `inputFileName`/`inputTableName` overrides through a fake Direct OM runner, and the W6 `run_external_experiment_spec(...)` integration gate with explicit artifact ownership. W7 adds `--runtime-smoke` and optional marked real OpenModelica evidence in `w7_experimentspec_table_first_runtime_smoke_report.json`. It does not generate wrappers or add broad `.experimentspec` runtime execution. |
| vNext wrapper example taxonomy | `experiments/tutorial/direct_om_bicmpk_dose_override_demo.py`; `experiments/tutorial/direct_om_combitimetable_wrapper_demo.py`; `experiments/tutorial/external_expression_input_trajectory_wrapper_demo.py`; `experiments/tutorial/direct_om_analytic_expression_wrapper_demo.py`; `experiments/tutorial/direct_om_reviewed_expression_wrapper_binding_demo.py` | current tutorial/book synthesis | External Layer vNext Phase W5/W6/W7 | Classifies scalar override, explicit wrapper/table dynamic input, table-first expression input, generated analytic wrapper artifact, X9 review, X10 runtime evidence, X11 reviewed binding, X12 runtime evidence, and W7 `.experimentspec` table-first runtime evidence paths. The table-first expression-input example exercises the W6 fake-first `run_external_experiment_spec(...)` gate and optionally the W7 real smoke without adding mandatory OpenModelica execution or generated-wrapper defaults. |
| Direct OM parallel-safety design/prototype | `doc/pyxcybsim_direct_openmodelica_parallel_safety_design.md`; `core/models_mo/om_external_runner.py`; `tests/test_om_external_runner.py` | current technical design plus fake-first prototype | External Layer vNext Phases 3 and 4 | Defines the conservative Direct OM concurrency contract and records the Phase 4 implementation: stable default remains sequential, no thread/shared-session real OpenModelica parallelism, `process_isolated_prototype` is validation-only, shared real OM backend/session objects are rejected, duplicate working directories/result prefixes/table ownership diagnostics are fake-tested, and real process-parallel OpenModelica execution is still unsupported. |
| Direct OM scalar override real smoke | `experiments/tutorial/direct_om_bicmpk_dose_override_demo.py`; `experiments/tutorial/direct_om_bicmpk_dose_override_demo.ipynb`; `tests/test_direct_om_bicmpk_real_smoke.py` | guarded optional runtime demo/test | External Layer vNext Phase 2R, updated in 2C/W0 | Adds a skip-friendly real direct OM scalar override smoke for `CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK`. W0 records `desk.Dose.miV` as diagnostic input-side context and `desk.Dose.m` as the effective scalar override target. It first tries `central.c[chemicals.MD]`; when unavailable and `central.c[lvchems.MD]` returns data, it plots that legacy variable with an explicit note. This is not table-file input trajectory consumption and does not use `dose_tables`, source rewriting, `.experimentspec` syntax, or direct OM parallel execution. |
| Direct OM CombiTimeTable wrapper smoke | `core/models_mo/wrappers/CombiTimeTableSmoke/package.mo`; `experiments/tutorial/direct_om_combitimetable_wrapper_demo.py`; `experiments/tutorial/direct_om_combitimetable_wrapper_demo.ipynb`; `tests/test_direct_om_combitimetable_wrapper_smoke.py` | guarded optional runtime demo/test | External Layer vNext Phase 2C | Adds a tiny explicit wrapper under `core/models_mo/wrappers/CombiTimeTableSmoke/`, writes generated `modelica_text` trajectory tables, maps `inputFileName`/`inputTableName` through safe parameter overrides, and proves real OpenModelica `CombiTimeTable(tableOnFile=true)` consumption when the optional runtime is available. |
| External `.experimentspec` tooling alignment | `scripts/experimentspec_generate.py`; `scripts/experimentspec_py_to_notebook.py`; `.vscode/tasks.json`; `tests/test_experimentspec_tooling_external.py` | current tooling alignment | External Layer vNext Phase 1A | Keeps internal VERSION 1.0 runner generation on `run_experiment_spec_file(...)`, generates safe external VERSION 1.1 scaffolds through `run_external_experiment_spec_file(...)`, and adds VS Code tasks for the current fake-first external tutorial path. These tools must be revisited when a newer external `.experimentspec` version or expanded VERSION 1.1+ input/execution syntax exists. |
| External `.experimentspec` runner semantics | `doc/pyxcybsim_external_experimentspec_runner_semantics.md` | current semantic planning | External Layer vNext Phase 1B | Clarifies that external VERSION 1.1 runner injection executes the model, current `dose_tables` are post-simulation dose/event data for table-only PKNCA/NONMEM exports, and future input trajectories are the planned dynamic solver input mechanism. Defines guarded real FMU and direct OM example strategies without adding runtime behavior or new syntax. |
