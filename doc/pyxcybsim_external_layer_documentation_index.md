# PyxCybSim External Layer Documentation Index

Pre-Phase 30 audit index, with Phase 30 status update, for the external
FMU/OpenModelica/CybSim documentation under `doc/`. This index does not replace
the source documents. It identifies which documents are authoritative now,
which are technical traceability records, and which are historical or
superseded for current external-layer work.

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
| Roadmap/status | `doc/pyxcybsim_external_model_standalone_workflow_roadmap.md` | current | Phases 14-32, with Phase 22F-30 complete and Phase 30A recommended next | Authoritative external-layer roadmap. It records the standalone external boundary, completed phases, deferred debt, the Phase 30 tutorial/example result, and the recommendation to insert Phase 30A before Phase 31. |
| Public API/status | `doc/pyxcybsim_external_model_api_status.md` | current | Phases 12-30 plus next phases | Authoritative API/status reference for intended-public external APIs and boundaries. It is a status reference, not an implementation spec. |
| Test marker status | `MARKED_TESTS_MANIFEST.md` | current | Phases 22F-30 | Authoritative marker/status manifest for sandbox versus optional external-runtime coverage. Confirms Phase 29 and Phase 30 external `.experimentspec` tests are sandbox and that real FMU/OpenModelica/R/NONMEM execution remains out of normal CI. |

## Technical Design Documents

| Topic | Path | Status | Phase coverage | Purpose and notes |
|---|---|---|---|---|
| FMU runtime and early Modelica access | `doc/pyxcybsim_cybsim_openmodelica_access_roadmap.md` | historical phase design still useful for traceability | Early Phases 1-7 | High-level initial roadmap for CybSim/OpenModelica access. Superseded for current sequencing by the standalone workflow roadmap, but still useful for why the external layer stayed controlled and mockable. |
| Direct OpenModelica runtime | `doc/pyxcybsim_direct_openmodelica_runtime_design.md` | current technical design | Phase 22D with Phase 22E-22I notes | Design and traceability for `core.models_mo.om_runtime`. Current limitation notes remain valid: `val(...)` extraction is primary; result-file parsing, richer options, inputs, and batch execution remain deferred. |
| Direct OM metadata/result extraction | `doc/pyxcybsim_direct_openmodelica_metadata_result_extraction_design.md` | current technical design | Phase 22G with Phase 22H/22I notes | Authority for direct OM metadata/provenance design. Phase 22H implemented the conservative subset; result-file parsing remains secondary/deferred. |
| Direct OM options/input/batch design | `doc/pyxcybsim_direct_openmodelica_execution_options_inputs_batch_design.md` | current technical design | Phase 22I | Design authority for deferred direct OM safe options, input trajectories, direct OM case/batch semantics, result-file collision policy, timeout policy, and parallel safety. No runtime implementation is approved here. |
| External population/ensemble | `doc/pyxcybsim_external_population_ensemble_design.md` | historical phase design still useful for traceability | Phases 16-17 | Earlier deterministic population/ensemble design implemented by `core.models_mo.external_population`. Still useful background for Phase 24 stochastic population materialization. |
| External stochastic population | `doc/pyxcybsim_external_stochastic_population_design.md` | current technical design | Phases 23-24, with Phase 25/27 cross-references | Authority for materialization-first stochastic population contracts. Phase 24 prototype is complete; real stochastic execution remains deferred. |
| External PKNCA/NONMEM table-only export | `doc/pyxcybsim_external_pknca_nonmem_export_design.md` | current technical design | Phases 25-26, with Phase 27 cross-reference | Authority for table-only PKNCA/NONMEM export. Phase 26 implemented table builders/writers; R/PKNCA execution, NONMEM control streams, NONMEM execution, and result parsing remain deferred. |
| External `.experimentspec` integration | `doc/pyxcybsim_external_experimentspec_integration_design.md` | current technical design | Phases 27-29 | Authority for the external `VERSION: 1.1` branch, parser/IR/validation prototype, and explicit single-run execution prototype. Confirms Phase 30 can demonstrate the explicit path without internal scenario conversion. |
| External dataset bridge | `doc/pyxcybsim_external_dataset_bridge_design.md` | current technical design | Phases 18-20, with Phase 21/22B notes | Authority for mapping external outcomes/batches into explicit long/wide tables and bridge artifacts. It is not a scenario-result converter. |
| External time-series metrics | `doc/pyxcybsim_external_timeseries_analysis_design.md` | current technical design | Phases 21-22B | Authority for generic external time-series metrics consuming bridged tables. PK-specific PKNCA/NONMEM metrics remain out of scope. |
| Scenario adapter boundary | `doc/pyxcybsim_external_model_scenario_adapter_design.md` | historical phase design still useful for traceability | Phase 4 with Phase 13/18 updates | Earlier scenario-adapter design. The explicit update at the top marks it as historical and states that external workflows should remain standalone by default. |

## Tutorial and Book Candidates

| Topic | Path | Status | Phase coverage | Purpose and notes |
|---|---|---|---|---|
| External tutorial candidates | `experiments/tutorial/external_openmodelica_fmu_control_tutorial.ipynb`; `experiments/tutorial/external_fmu_workflow_dataset_metrics_tutorial.ipynb` | tutorial/book candidate | Phases 22B/22F and future Phase 31 | Candidate source material for later book synthesis. Phase 30 did not modify notebook cells. |
| External `.experimentspec` script tutorial | `experiments/tutorial/external_experimentspec_single_run_example.experimentspec`; `experiments/tutorial/external_experimentspec_single_run_demo.py` | current tutorial/book candidate | Phase 30 | Minimal fake-first external V1.1 tutorial. Demonstrates parse/validate, explicit external prepare/lower/run file entry point, default bridge artifact, and table-only PKNCA artifact from an explicit dose table. It intentionally does not require real FMU/OpenModelica, R/PKNCA, NONMEM, PyFMI, direct OM batch/input/parallel, or internal scenario conversion. |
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

The following debt is documented and non-blocking for Phase 30 tutorial/example
work:

- direct OM safe options and case wrapper;
- direct OM sequential batch;
- result-file collision policy;
- timeout policy;
- direct OM input trajectories;
- direct OM parallel safety;
- real stochastic execution;
- R/PKNCA execution;
- NONMEM control streams, execution, and result parsing;
- export hardening;
- broader external execution orchestration;
- optional real backend smoke coverage.

Primary debt references:

- direct OM debt: `doc/pyxcybsim_direct_openmodelica_execution_options_inputs_batch_design.md`
- roadmap placement: `doc/pyxcybsim_external_model_standalone_workflow_roadmap.md`
- API/status debt summary: `doc/pyxcybsim_external_model_api_status.md`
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
