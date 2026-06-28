# PyxCybSim External Layer Documentation Map

Status: current navigation map after External Layer vNext Phase 16 final
closure audit and handoff.

This file is the first document to read when deciding which external-layer
document is authoritative. It does not replace the design documents; it
classifies them so the closed historical cycle, closed vNext planning,
technical traceability, implementation anchors, and pending work are not
confused. The compact active cross-topic summary lives in
`doc/design/pyxcybsim_active_design_notes.md`.

## Current Status Snapshot

- Closed historical cycle: Phases 22F-32.
- Closed vNext planning authorities:
  `doc/design/pyxcybsim_active_design_notes.md`,
  `doc/design/pyxcybsim_active_design_notes.md`,
  `doc/design/pyxcybsim_active_design_notes.md`, and this index.
- Current recommended next phase: none inside the closed expanded External
  Layer vNext block.
- Current expanded remaining roadmap: closed by Phase 16 final closure audit
  and handoff.
- Current out-of-scope items for this block: PyFMI productive backend support,
  automatic generated-wrapper binding, mandatory R/PKNCA, mandatory NONMEM
  real execution, Direct OM parallel as the default route, broad
  `EXTERNAL_INPUTS` syntax, and eventful/discontinuous expression helpers.
- Generated wrappers remain explicit, reviewable, provenance-tracked
  artifacts. They are not automatically registered, automatically selected, or
  used as default production bindings in this block.

## Status Vocabulary

| Term | Meaning |
| --- | --- |
| `fake-first prototype` | Mandatory sandbox path uses fake/injected runners or fixture artifacts. It proves contracts without external runtimes. |
| `optional real smoke` | Marked, preflighted, skip-friendly evidence when R, PKNCA, OpenModelica, FMU tooling, or other external runtimes are available. It is not normal CI. |
| `opt-in productive route` | A real route can be used only when explicitly requested/configured. It must preserve the documented default behavior. |
| `mandatory route` | Required for ordinary validation or default behavior. The current external-layer runtime integrations avoid making real R/PKNCA, NONMEM, FMU, OpenModelica, or PyFMI mandatory. |

## Inspected Scope

The current map covers the external-layer status, roadmap, design, tutorial,
and marker files under `doc/`, plus `MARKED_TESTS_MANIFEST.md`. The
2026-06-28 documentation cleanup archived closed reports and implemented
source roadmaps under `doc/archive/implemented_designs/2026-06-28/` and kept
active design notes under `doc/design/`.

## Closed-Cycle Authorities

These files describe the closed Phases 22F-32 cycle or implementation/API
state that came out of it. They remain useful, but they are not the active
planning authority for the current vNext block.

| Document | Classification | Use now |
| --- | --- | --- |
| `doc/archive/implemented_designs/2026-06-28/pyxcybsim_external_layer_final_handoff_report.md` | archived final handoff/status reference | Closure report for Phases 22F-32, implemented surfaces, validation history, and closed-cycle limitations. Its future sequence is superseded for active planning by the current vNext roadmap. |
| `doc/design/pyxcybsim_active_design_notes.md` | historical traceability plus broad implementation roadmap | Long-form history from early external-model phases through Phase 32 and vNext kickoff notes. Use for why APIs were shaped this way, not as the current next-phase source. |
| `doc/design/pyxcybsim_active_design_notes.md` | implementation/status reference | Intended-public external API inventory and dependency policy. It is a status reference, not the current roadmap. |
| `doc/archive/implemented_designs/2026-06-28/pyxcybsim_external_layer_book_integration.md` | archived tutorial/book synthesis source | User-facing synthesis of implemented architecture, examples, limitations, and future-book placement. Current reader-facing text is in `DocSources/chapters/10_modelica_integration.tex` and `DocSources/chapters/11_experimentspec_dsl.tex`. |
| `MARKED_TESTS_MANIFEST.md` | test marker/status reference | Marker and optional-runtime boundary record. It distinguishes sandbox validation from optional runtime smoke coverage. |

## Closed vNext Authorities

| Document | Classification | Use now |
| --- | --- | --- |
| `doc/design/pyxcybsim_active_design_notes.md` | closed vNext planning authority | Canonical phase ordering and Phase 16 closure classification for the expanded external-layer block. |
| `doc/design/pyxcybsim_active_design_notes.md` | closed vNext planning authority for W/X expression-input work | Canonical W0-W7 and X1-X12 status, Phase 16 post-closure handoff, and no-following-phase guard. |
| `doc/design/pyxcybsim_active_design_notes.md` | current future-debt authority | Canonical open-work register after Phase 16 closure; future work requires a new explicit roadmap or task. |
| `doc/design/pyxcybsim_active_design_notes.md` | current navigation authority | This file. It classifies which documents to read for closed-cycle status, vNext planning, implementation traceability, and pending work. |

## Current Technical Design Authorities

These documents are implementation/design authorities for their specific
contracts. They can contain historical phase notes, but their contract sections
remain useful traceability.

| Area | Document | Classification | Current reading rule |
| --- | --- | --- | --- |
| Direct OpenModelica runtime | `doc/design/pyxcybsim_active_design_notes.md` | implementation/technical design authority | Direct OM execution remains explicit and external. Result extraction is conservative. |
| Direct OM metadata/result files | `doc/design/pyxcybsim_active_design_notes.md` | implementation/technical design authority | Metadata/result-file extraction remains conservative and fake-tested first. |
| Direct OM options/case/batch | `doc/design/pyxcybsim_active_design_notes.md` | implementation/technical design authority | Sequential case/batch behavior is implemented and remains the stable default; Phase 11O adds explicit optional process-isolated real parallel execution. |
| Direct OM input trajectories | `doc/design/pyxcybsim_active_design_notes.md` | current vNext technical design authority | Table/input trajectories require explicit wrappers and do not imply arbitrary model input support. |
| Direct OM wrappers and generated wrapper evidence | `doc/design/pyxcybsim_active_design_notes.md` | current technical design and proof record | W0-W7/X8-X12 wrapper, generated-artifact, review, and smoke evidence. Generated wrappers are not auto-registered or auto-bound. |
| Explicit Modelica wrapper authoring | `doc/design/pyxcybsim_active_design_notes.md` | expert-facing documentation and book-source guide | Phase 15W guide for safe explicit wrapper control routes, wrapper capability metadata, diagnostics, anti-patterns, process-isolated Direct OM considerations, `.experimentspec` relationship, and future-only automatic generated-wrapper binding prerequisites. |
| Direct OM parallel safety | `doc/design/pyxcybsim_active_design_notes.md` | current technical design authority | Sequential default is stable. The implemented real parallel route is opt-in and process-isolated; thread/shared-session parallelism remains rejected. |
| CybSim/OpenModelica model knowledge | `doc/design/pyxcybsim_active_design_notes.md` | current vNext technical design authority | Phase 12 design plus Phase 13 implementation status for inert model knowledge/capability descriptors. `CybSim/` is the primary read-only source repository; model knowledge, wrapper capability, and wrapper binding remain separate. |
| External `.experimentspec` expansion | `doc/design/pyxcybsim_active_design_notes.md` | current vNext technical design authority | Phase 14 design for optional model-knowledge references, model-bound diagnostics, explicit wrapper-spec use, table-only export preservation, and reserved generated-wrapper binding routes. It authorizes no parser/runtime behavior by itself. |
| External expression inputs | `doc/design/pyxcybsim_active_design_notes.md` | current design contract | `VERSION: 1.2`, `EXTERNAL_INPUT_TRAJECTORIES`, no external `DYNAMIC_INPUT`, no raw Modelica, no Python callables. |
| External dataset bridge | `doc/design/pyxcybsim_active_design_notes.md` | implementation/technical design authority | External outcomes become explicit bridged tables; they are not internal scenario results. |
| External time-series metrics | `doc/design/pyxcybsim_active_design_notes.md` | implementation/technical design authority | Generic metrics consume bridged tables. PK-specific PKNCA/NONMEM metrics remain separate. |
| External stochastic populations | `doc/design/pyxcybsim_active_design_notes.md` | current technical design authority | Materialization-first contracts plus vNext fake-first execution prototype. |
| External PKNCA/NONMEM export and R/PKNCA bridge | `doc/design/pyxcybsim_active_design_notes.md` | current technical design authority | Table-only exports, Phase 9 fake-first R/PKNCA bridge, Phase 10 NONMEM workflow design, and Phase 11 fake-first NONMEM prototype. Real NONMEM execution remains pending. |
| External `.experimentspec` V1.1 | `doc/design/pyxcybsim_active_design_notes.md` | implementation/technical design authority | Current V1.1 external branch, parser/IR/validation/lowering/execution boundary. It is not the future Phase 14/15 expansion design. |
| External `.experimentspec` runner semantics | `doc/design/pyxcybsim_active_design_notes.md` | current semantic planning note | Clarifies runner injection, `dose_tables`, and why dose tables are exports, not solver inputs. |
| External population/ensemble | `doc/design/pyxcybsim_active_design_notes.md` | historical design, implemented traceability | Earlier deterministic external population/ensemble design. |
| External scenario adapter boundary | `doc/design/pyxcybsim_active_design_notes.md` | historical traceability | Useful for why external workflows remain standalone by default. |
| Early CybSim/OpenModelica access | `doc/design/pyxcybsim_active_design_notes.md` | historical traceability | Early access roadmap, superseded for current sequencing by the vNext roadmap. |

## Implementation Anchors

The following code/test paths are listed only to orient readers. This index
does not authorize edits to runtime code.

| Capability | Anchors |
| --- | --- |
| Direct OM runtime, sequential case/batch, and opt-in process-isolated batch | `core/models_mo/om_runtime.py`, `core/models_mo/om_external_runner.py`, `tests/test_om_runtime.py`, `tests/test_om_external_runner.py`, `tests/test_om_external_runner_process_isolated_real_smoke.py` |
| Direct OM input trajectories and wrapper specs | `core/models_mo/om_input_trajectories.py`, `core/models_mo/om_wrapper_registry.py`, `tests/test_om_input_trajectories.py`, `tests/test_om_wrapper_registry.py` |
| CybSim/OpenModelica model knowledge catalog | `core/models_mo/om_model_knowledge.py`, `tests/test_om_model_knowledge.py` |
| Generated wrapper artifacts and review/evidence helpers | `core/models_mo/wrapper_generation.py`, `core/models_mo/expression_wrapper_generation.py`, `core/models_mo/expression_wrapper_equivalence.py`, `core/models_mo/expression_wrapper_binding.py` |
| External outcomes, datasets, exports, and metrics | `core/models_mo/external_adapter.py`, `core/models_mo/external_dataset_bridge.py`, `core/models_mo/external_exports.py`, `core/models_mo/external_timeseries_metrics.py` |
| External stochastic execution prototype | `core/models_mo/external_stochastic_population.py`, `tests/test_external_stochastic_population.py` |
| Table-only PK exports and optional PKNCA/NONMEM execution bridges | `core/models_mo/external_pk_exports.py`, `core/models_mo/external_pknca_execution.py`, `core/models_mo/external_nonmem_execution.py`, `tests/test_external_pk_exports.py`, `tests/test_external_pknca_execution.py`, `tests/test_external_pknca_execution_real_smoke.py`, `tests/test_external_nonmem_execution.py` |
| External `.experimentspec` V1.1 and W6/W7 expression-input path | `core/scenarios/experiment_specs/external_execution.py`, `core/scenarios/experiment_specs/external_input_trajectories.py`, `tests/test_experiment_spec_external_execution.py`, `tests/test_experiment_spec_external_input_trajectories.py` |

## Tutorial And Book Sources

| Source | Classification | Use now |
| --- | --- | --- |
| `experiments/tutorial/external_experimentspec_single_run_example.experimentspec` and `experiments/tutorial/external_experimentspec_single_run_demo.py` | tutorial/book synthesis source | Minimal fake-first external V1.1 example. |
| `experiments/tutorial/external_expression_input_trajectory_wrapper_demo.py` and `.ipynb` | tutorial/book synthesis source | W6 table-first expression-input `.experimentspec` path, with W7 optional runtime smoke. |
| `experiments/tutorial/direct_om_bicmpk_dose_override_demo.py` and `.ipynb` | optional real smoke/tutorial source | Scalar override smoke, not table-file input trajectory proof. |
| `experiments/tutorial/direct_om_combitimetable_wrapper_demo.py` and `.ipynb` | optional real smoke/tutorial source | Explicit `CombiTimeTable` wrapper proof when real OpenModelica is available. |
| `experiments/tutorial/direct_om_analytic_expression_wrapper_demo.py` | optional real smoke/tutorial source | X10 generated analytic wrapper runtime evidence. |
| `experiments/tutorial/direct_om_reviewed_expression_wrapper_binding_demo.py` | optional real smoke/tutorial source | X12 reviewed-binding runtime evidence. |
| `doc/archive/implemented_designs/2026-06-28/pyxcybsim_external_layer_book_integration.md` | archived tutorial/book synthesis source | Coherent user-facing source for the book/manual integration pass. Current reader-facing text is in the book chapters. |
| `doc/design/pyxcybsim_active_design_notes.md` | expert/book synthesis source | Phase 15W source material for a future explicit Modelica wrapper authoring chapter. |

## Historical Or Superseded Documents

| Document set | Classification | Current reading rule |
| --- | --- | --- |
| `doc/archive/experimentspec_dev_notes/*.md` | archived historical traceability or superseded | Internal DSL development notes. Not external V1.1 or vNext authority. |
| `doc/archive/implemented_designs/2026-06-28/pyxcybsim_experimentspec_v1_0_handoff_report.md` | archived final/status reference for internal `.experimentspec` V1.0 | Useful to distinguish internal V1.0 from external V1.1. |
| `doc/archive/implemented_designs/2026-06-28/pyxcybsim_experimentspec_v1_0_phase5i_strict_version_doc_cleanup_audit.md` | archived historical traceability | Version-discipline background only. |
| `doc/archive/implemented_designs/2026-06-28/pyxcybsim_book_v1_0_phase5l0_nomenclature_latex_audit.md` and `doc/archive/implemented_designs/2026-06-28/pyxcybsim_book_v1_0_phase5l5_final_compile_report.md` | archived book compilation traceability | Not external-layer roadmap authorities. |
| `doc/archive/implemented_designs/2026-06-28/pyxcybsim_sources_bundle_repo_wide_audit.md` | archived unrelated status/audit reference | Mentions categories such as Modelica, PKNCA, and NONMEM, but is not an external-layer design authority. |

## Current Deferred Debt Snapshot

Pending inside the expanded current block:

- None. Phase 16 closed the expanded External Layer vNext block.

Intentionally outside the current block unless a later roadmap approves them:

- PyFMI productive backend support.
- Automatic generated-wrapper binding.
- Mandatory R/PKNCA execution.
- Mandatory or default NONMEM real execution.
- Direct OM parallel execution as the default route.
- `EXTERNAL_INPUTS` umbrella syntax.
- Eventful/discontinuous expression helpers.
- Silent unit conversion or treating export dose tables as solver inputs.

## Clarified Current Claims

- The Phases 22F-32 external-layer cycle is closed.
- Phase 10 NONMEM workflow design is complete as documentation-only design.
- Phase 11 NONMEM workflow prototype is complete as a fake-first Python API.
- Phase 11R optional real R/PKNCA smoke is complete as marked, preflighted
  runtime evidence over the guarded Phase 9 `PKNCAClient` backend.
- Phase 11O optional real Direct OM process-isolated parallel execution is
  complete as an explicit opt-in API plus marked, preflighted runtime smoke.
- Phase 12 CybSim/OpenModelica model knowledge design is complete as
  documentation-only design.
- Phase 13 CybSim/OpenModelica model knowledge prototype is complete as an
  import-safe inert descriptor/catalog module plus sandbox tests.
- Phase 14 external `.experimentspec` expansion design is complete as a
  documentation-only design.
- Phase 15 external `.experimentspec` expansion prototype is complete as a
  fake-first parser/IR/model-bound validation/lowering provenance slice.
- Phase 15W explicit Modelica wrapper authoring guide is complete as
  documentation/book-source material.
- Phase 16 final closure audit and handoff is complete. No further phase is
  currently recommended inside this expanded vNext block.
- W6/W7 do not make OpenModelica mandatory and do not broaden runtime
  behavior beyond the narrow table-first expression-input path.
- Direct OM real parallel execution is implemented only as an opt-in
  process-isolated route. Sequential execution remains the stable default.
- PyFMI is out of the current block as a productive backend.
- Automatic generated-wrapper binding is not implemented. Phase 13 records
  generated-wrapper eligibility as non-binding metadata only.
- R/PKNCA real execution is optional smoke evidence, not mandatory validation.
- NONMEM has a fake-first workflow prototype. Real execution and licensing
  constraints remain future-only.
- External `.experimentspec` V1.1 exists. Phase 14 designs broader external
  expansion, and Phase 15 prototypes only the accepted fake-first subset
  using model knowledge/capability evidence without turning it into automatic
  runtime binding.

## Recommended Future Documentation Consolidation

No files were archived, moved, or deleted in this cleanup. Future cleanup could
reduce fragmentation safely by:

- keeping this index as the single navigation entry point;
- adding short supersession notices to any old phase document with a stale
  "recommended next phase" section;
- moving only clearly obsolete planning notes into `doc/archive/` after all
  references are updated;
- consolidating repeated active roadmap prose into
  `doc/design/pyxcybsim_active_design_notes.md` and linking to it instead of
  repeating the same phase order in multiple documents;
- leaving detailed technical design documents in place as traceability records,
  because they contain implementation rationale that should not be flattened
  into the roadmap.
