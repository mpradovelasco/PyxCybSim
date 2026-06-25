# Marked test package

Markers added by file:

- `core/llm/tests/test_local_provider_smoke.py`: llm, integration
- `tests/test_canonical_units_followups.py`: sandbox, integration
- `tests/test_direct_om_bicmpk_real_smoke.py`: integration, modelica
- `tests/test_direct_om_combitimetable_wrapper_smoke.py`: integration, modelica
- `tests/test_om_external_runner_process_isolated_real_smoke.py`: integration, modelica
- `tests/test_external_adapter.py`: sandbox
- `tests/test_external_batch_runner.py`: sandbox
- `tests/test_external_case_runner.py`: sandbox, integration, modelica
- `tests/test_external_dataset_bridge.py`: sandbox
- `tests/test_external_datasets.py`: sandbox
- `tests/test_external_exports.py`: sandbox
- `tests/test_external_experimentspec_tutorial_example.py`: sandbox
- `tests/test_experimentspec_tooling_external.py`: sandbox
- `tests/test_external_population.py`: sandbox
- `tests/test_external_pk_exports.py`: sandbox
- `tests/test_external_pknca_execution_real_smoke.py`: r
- `tests/test_external_reloads.py`: sandbox
- `tests/test_external_roundtrip_demo.py`: sandbox
- `tests/test_external_runner.py`: sandbox, integration, modelica
- `tests/test_external_study.py`: sandbox
- `tests/test_external_stochastic_population.py`: sandbox
- `tests/test_external_timeseries_metrics.py`: sandbox
- `tests/test_experiment_spec_external_execution.py`: sandbox
- `tests/test_experiment_spec_external_parser.py`: sandbox
- `tests/test_experiment_spec_external_validator.py`: sandbox
- `tests/test_fmu_interface.py`: sandbox, integration
- `tests/test_fmu_runtime.py`: sandbox
- `tests/test_fmu_run_smoke.py`: sandbox, integration, modelica
- `tests/test_grouping_regression.py`: sandbox, integration
- `tests/test_input_compiler_and_state_jumps.py`: sandbox, integration
- `tests/test_models_mo_config.py`: sandbox
- `tests/test_nl_dose_events_u_dim.py`: sandbox, integration
- `tests/test_om_external_runner.py`: sandbox
- `tests/test_om_input_trajectories.py`: sandbox
- `tests/test_om_runtime.py`: sandbox
- `tests/test_om_session.py`: sandbox
- `tests/test_pknca_units_resolution.py`: sandbox, integration
- `tests/test_pwconst_snap.py`: sandbox
- `tests/test_return_mats_regression.py`: sandbox
- `tests/test_runners.py`: sandbox, integration
- `tests/test_simulation_manager_overrides_none.py`: sandbox
- `tests/test_split_engine.py`: sandbox, integration
- `tests/test_state_jumps_uniform_dt_invariance.py`: sandbox, integration
- `tests/test_state_units_regression.py`: sandbox, integration
- `tests/test_sweeps.py`: sandbox
- `tests/test_sweeps_runners_validation.py`: sandbox, integration
- `tests/test_u_units_end_to_end_managers.py`: sandbox, integration
- `tests/test_u_units_regression.py`: sandbox, integration
- `tests/test_units_cross_layers.py`: sandbox, integration
- `tests/test_utils_r_system.py`: sandbox, integration

Phase 22F note:

- The direct OpenModelica real CybSim smoke is currently a guarded tutorial
  notebook section in
  `experiments/tutorial/external_openmodelica_fmu_control_tutorial.ipynb`.
  It skips when OMPython/OpenModelica, `CybSim/package.mo`, the target class,
  simulation execution, or `central.c[lvchems.MD]` extraction is unavailable.
- No new marked real-OpenModelica production test was added in Phase 22F.
  Optional marked real OM smoke belongs to the Phase 22H prototype after the
  Phase 22G metadata/result-extraction design.

Phase 22G note:

- Phase 22G is documentation/design only and adds no marked tests.
- `doc/pyxcybsim_direct_openmodelica_metadata_result_extraction_design.md`
  recommends optional marked real-OM smoke for Phase 22H, with explicit skips
  for unavailable OMPython/OpenModelica, missing `CybSim/package.mo`, missing
  target class, simulation failure, requested-variable failure, parser
  unavailability, or Windows result-file cleanup locks.
- Mandatory Phase 22H behavior should be covered by fake OM/session tests; real
  OpenModelica smoke should remain optional and skip-friendly.

Phase 22H note:

- Phase 22H adds no new marked real-OpenModelica test.
- The implemented metadata/result-file lifecycle prototype is covered by fake
  tests in `tests/test_om_runtime.py`.
- Optional real OpenModelica/CybSim smoke remains skip-friendly tutorial or
  future marked-test material, not a normal CI requirement.

Phase 22I note:

- Phase 22I is documentation/design only and adds no marked tests.
- `doc/pyxcybsim_direct_openmodelica_execution_options_inputs_batch_design.md`
  recommends keeping any future direct OM batch prototype fake-tested first,
  with optional marked real-OM smoke only after sequential execution,
  per-case working directories, result-file naming, cleanup diagnostics, and
  skip behavior are implemented.
- Normal CI should still not require real OpenModelica, OMPython, CybSim
  runtime resources, or FMU execution.

Phase 23 note:

- Phase 23 is documentation/design only and adds no marked tests.
- `doc/pyxcybsim_external_stochastic_population_design.md` recommends that
  the Phase 24 prototype be fake/request-level and materialization-first:
  random variables, deterministic covariates, parameter/start override
  materialization, stable subject/case tables, and reproducibility tests.
- Normal CI should still not require stochastic runtime execution, direct OM
  batch execution, direct OM input trajectories, PKNCA/NONMEM export,
  `.experimentspec` integration, PyFMI, or real OpenModelica/FMU resources.

Phase 24 note:

- Phase 24 adds `tests/test_external_stochastic_population.py` with the
  standard `sandbox` marker.
- The tests cover materialization-only stochastic population behavior:
  distribution validation, deterministic covariates, reproducibility, stable
  subject/case IDs, metadata/provenance, and fake/request-level FMU/direct OM
  mappings.
- No marked real-runtime smoke was added. Normal CI still should not require
  real FMU execution, real OpenModelica execution, direct OM batch execution,
  direct OM input trajectories, PKNCA/NONMEM export, `.experimentspec`
  integration, PyFMI, or direct CybSim resources.

Phase 25 note:

- Phase 25 is documentation/design only and adds no marked tests.
- `doc/pyxcybsim_external_pknca_nonmem_export_design.md` recommends that
  Phase 26 use fake table tests for table-only PKNCA/NONMEM export artifacts:
  explicit observation mappings, explicit dose/event inputs, unit diagnostics,
  population metadata propagation, CSV/JSON/manifest outputs, and no runtime
  execution.
- Normal CI still should not require R, PKNCA, NONMEM, real FMU execution,
  real OpenModelica execution, direct OM batch execution, direct OM input
  trajectories, real stochastic execution, `.experimentspec` integration,
  PyFMI, or direct CybSim resources.

Phase 26 note:

- Phase 26 adds `tests/test_external_pk_exports.py` with the standard
  `sandbox` marker.
- The tests cover table-only PKNCA/NONMEM export behavior: explicit
  observation mappings, explicit dose tables, unit metadata preservation and
  diagnostics, population/covariate metadata propagation, explicit CMT policy,
  deterministic column/file artifacts, and validation of non-finite values and
  missing sources.
- No marked real-runtime smoke was added. Normal CI still should not require
  R, PKNCA, NONMEM, real FMU execution, real OpenModelica execution, direct OM
  batch execution, direct OM input trajectories, real stochastic execution,
  `.experimentspec` integration, PyFMI, or direct CybSim resources.

Phase 27 note:

- Phase 27 is documentation/design only and adds no marked tests.
- `doc/pyxcybsim_external_experimentspec_integration_design.md` recommends
  that Phase 28 use fake parser/IR/validation tests for external
  `.experimentspec` declarations.
- Recommended Phase 28 tests should not require real FMU execution, real
  OpenModelica execution, R, PKNCA, NONMEM, direct OM batch execution, direct
  OM input trajectories, real stochastic execution, PyFMI, or direct CybSim
  resources.

Phase 28 note:

- Phase 28 adds `tests/test_experiment_spec_external_parser.py` and
  `tests/test_experiment_spec_external_validator.py` with the standard
  `sandbox` marker.
- The tests cover the V1.1 external branch gate, minimal FMU and direct OM
  declarations, requested-variable order/aliases/roles/required flags,
  parameter/start override parsing, explicit dose-source and table-only export
  declarations, static validation errors, and defensive rejection from the
  internal lowering path.
- No marked real-runtime smoke was added. Normal CI still should not require
  real FMU execution, real OpenModelica execution, R, PKNCA, NONMEM, direct OM
  batch execution, direct OM input trajectories, real stochastic execution,
  PyFMI, or direct CybSim resources.

Phase 29 note:

- Phase 29 adds `tests/test_experiment_spec_external_execution.py` with the
  standard `sandbox` marker.
- The tests cover explicit external preparation/lowering descriptors, fake FMU
  single-run execution mapping, fake direct OM single-run request mapping,
  variable alias/unit/role/required/unit_source preservation, default external
  bridge artifact construction, table-only PKNCA export construction from an
  explicit dose table, missing dose-table errors, and continued rejection from
  the internal lowering/execution path.
- No marked real-runtime smoke was added. Normal CI still should not require
  real FMU execution, real OpenModelica execution, R, PKNCA, NONMEM, direct OM
  batch execution, direct OM input trajectories, direct OM parallel execution,
  real stochastic execution, PyFMI, or direct CybSim resources.

Phase 30 note:

- Phase 30 adds `tests/test_external_experimentspec_tutorial_example.py` with
  the standard `sandbox` marker.
- The tests cover the minimal external `.experimentspec` tutorial source,
  parser/validator acceptance, explicit external preparation/lowering,
  fake-first single-run execution through the tutorial script, deterministic
  bridge output, table-only PKNCA artifact construction from an explicit dose
  table, and continued rejection from the internal lowering path.
- No marked real-runtime smoke was added. Normal CI still should not require
  real FMU execution, real OpenModelica execution, R, PKNCA, NONMEM, direct OM
  batch execution, direct OM input trajectories, direct OM parallel execution,
  real stochastic execution, PyFMI, or direct CybSim resources.

Phase 30A note:

- Phase 30A adds `tests/test_om_external_runner.py` with the standard
  `sandbox` marker.
- The tests cover direct OM external case construction, safe case-to-request
  mapping, requested variable metadata preservation, scalar parameter/start
  override mapping, safe backend-option allowlisting, unsupported option
  rejection, deterministic per-case working-directory/result-stem policy,
  sequential batch ordering, fail-fast and continue-on-error behavior,
  structured failures, cleanup warning diagnostics, and fake-runner success and
  failure behavior.
- No marked real-runtime smoke was added. Normal CI still should not require
  real OpenModelica execution, OMPython, CybSim resources, real FMU execution,
  R, PKNCA, NONMEM, direct OM input trajectories, external input tables,
  direct OM parallel execution, real stochastic execution, PyFMI, or direct
  CybSim edits.

Phase 31 note:

- Phase 31 is documentation-only and adds no new marked tests.
- It adds `doc/pyxcybsim_external_layer_book_integration.md` and
  `doc/pyxcybsim_external_layer_future_technical_debt.md` as book/user-facing
  documentation and future debt tracking.
- Normal CI still should not require real FMU execution, real OpenModelica
  execution, OMPython, CybSim resources, R, PKNCA, NONMEM, direct OM input
  trajectories, external input tables, direct OM parallel execution, real
  stochastic execution, PyFMI, or direct CybSim edits.

Phase 32 note:

- Phase 32 is audit/documentation cleanup only and adds no new marked tests.
- It adds `doc/pyxcybsim_external_layer_final_handoff_report.md` as the final
  handoff/status report for the current external-layer cycle.
- The focused sandbox tests for external OM, stochastic materialization,
  table-only PK exports, external `.experimentspec`, and tutorial behavior
  remain the required non-external-runtime validation group.
- Normal CI still should not require real FMU execution, real OpenModelica
  execution, OMPython, CybSim resources, R, PKNCA, NONMEM, direct OM input
  trajectories, external input tables, direct OM parallel execution, real
  stochastic execution, PyFMI, or direct CybSim edits.

External Layer vNext Phase 1A note:

- Phase 1A adds `tests/test_experimentspec_tooling_external.py` with the
  standard `sandbox` marker.
- The tests cover script/task alignment only: internal VERSION 1.0
  `.experimentspec` generation remains on the internal runner route, external
  VERSION 1.1 generation uses the explicit external scaffold route, generated
  external scaffolds require injected fake or guarded real runners, and
  `.vscode/tasks.json` remains valid JSON with an explicit external tutorial
  task.
- Phase 1A adds no direct OM input trajectory prototype, direct OM parallel
  execution, real stochastic execution, R/PKNCA execution, NONMEM execution,
  PyFMI production support, or new `.experimentspec` syntax.

External Layer vNext Phase 1B note:

- Phase 1B is documentation/semantics planning only and adds no new marked
  tests.
- It adds `doc/pyxcybsim_external_experimentspec_runner_semantics.md` to
  clarify that external VERSION 1.1 runner injection executes the model,
  current `dose_tables` are post-simulation dose/event data for table-only
  PKNCA/NONMEM exports, and dynamic solver inputs remain future input
  trajectory work.
- Guarded real FMU/direct OM `.experimentspec` examples are planned but not
  implemented in Phase 1B. Normal CI still should not require real FMU
  execution, real OpenModelica execution, OMPython, CybSim resources, R,
  PKNCA, NONMEM, direct OM input trajectories, external input tables, direct
  OM parallel execution, real stochastic execution, PyFMI, or direct CybSim
  edits.

External Layer vNext Phase 2 note:

- Phase 2 adds `tests/test_om_input_trajectories.py` with the standard
  `sandbox` marker.
- The tests cover explicit scalar direct OM input trajectory contracts,
  validation diagnostics, deterministic per-case CSV table writing,
  prepared-only `OMExternalCaseSpec`/`OMSimulationRequest` metadata, sequential
  batch propagation through a fake runner, and write-failure case isolation.
- The tests do not require real OpenModelica execution, OMPython, CybSim
  resources, `.experimentspec` input-trajectory syntax, direct OM parallel
  execution, R, PKNCA, NONMEM, PyFMI, or internal scenario input compilation.

External Layer vNext Phase 2A note:

- Phase 2A is documentation/design only and adds no new marked tests.
- It adds `doc/pyxcybsim_direct_openmodelica_real_input_wrapper_design.md` to
  design the real direct OM wrapper/table-file consumption bridge missing from
  the Phase 2 prepared-only trajectory prototype.
- The recommended Phase 2B test strategy is fake-first, with optional marked
  real-OM smoke using a tiny wrapper fixture. Normal CI still should not
  require real OpenModelica execution, OMPython, CybSim resources,
  `.experimentspec` input-trajectory syntax, direct OM parallel execution, R,
  PKNCA, NONMEM, PyFMI, or internal scenario input compilation.

External Layer vNext Phase 2B note:

- Phase 2B extends `tests/test_om_input_trajectories.py` with the standard
  `sandbox` marker.
- The tests cover the Modelica text table writer, deterministic table name and
  file contents, preserved CSV audit/debug writer, explicit
  `table_file_parameter` binding metadata, generated wrapper parameter
  overrides for file path/table name, `OMExternalCaseSpec` request mapping,
  sequential fake-runner propagation, and collision/rejection paths.
- No marked real-OpenModelica smoke was added in Phase 2B. Normal CI still
  should not require real OpenModelica execution, OMPython, CybSim resources,
  `.experimentspec` input-trajectory syntax, direct OM parallel execution, R,
  PKNCA, NONMEM, PyFMI, FMU input trajectories, or internal scenario input
  compilation.
- The recommended follow-up is a Phase 2R hardening step with an optional
  marked `modelica` smoke or equivalent guarded tutorial-local real run.

External Layer vNext Phase 2R note:

- Phase 2R adds `tests/test_direct_om_bicmpk_real_smoke.py` with
  `integration` and `modelica` markers only. It is not part of normal sandbox
  validation.
- The optional test exercises the guarded tutorial script
  `experiments/tutorial/direct_om_bicmpk_dose_override_demo.py`, which returns
  either `RESULT=PASSED` or a documented `RESULT=SKIPPED`.
- The smoke is classified as a real direct OM scalar override smoke:
  `desk.Dose.miV` is varied as 375 and 750 on
  `CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK`, and
  `central.c[chemicals.MD]` is requested first. After Phase 2C, if that
  requested output is unavailable and `central.c[lvchems.MD]` returns data,
  the script plots `central.c[lvchems.MD]` with an explicit note.
- This is not proof of Phase 2B table-file input trajectory consumption.
  Normal CI still should not require real OpenModelica execution, OMPython,
  CybSim resources, `.experimentspec` input-trajectory syntax, direct OM
  parallel execution, R, PKNCA, NONMEM, PyFMI, FMU input trajectories, or
  internal scenario input compilation.

External Layer vNext Phase 2C note:

- Phase 2C adds `tests/test_direct_om_combitimetable_wrapper_smoke.py` with
  `integration` and `modelica` markers only. It is not part of normal sandbox
  validation.
- The optional test exercises
  `experiments/tutorial/direct_om_combitimetable_wrapper_demo.py`, which
  returns either `RESULT=PASSED` or a documented `RESULT=SKIPPED`.
- The smoke is classified as a real direct OM `CombiTimeTable` input
  trajectory smoke. It writes generated `modelica_text` tables, passes
  `inputFileName` and `inputTableName` through explicit wrapper parameter
  overrides, runs `CombiTimeTableSmoke.TableSignal`, and requires
  `OUTPUT_CHANGED=true` when the real runtime passes.
- Normal CI still should not require real OpenModelica execution, OMPython,
  CybSim resources, `.experimentspec` input-trajectory syntax, direct OM
  parallel execution, R, PKNCA, NONMEM, PyFMI, FMU input trajectories, or
  internal scenario input compilation.

External Layer vNext Phase 3 note:

- Phase 3 is documentation/design only and adds no new marked tests.
- It adds `doc/pyxcybsim_direct_openmodelica_parallel_safety_design.md`.
- The design keeps Direct OM sequential as the stable supported policy and
  requires any future true parallel prototype to be process-isolated,
  fake-first, and explicit about per-case working directories, result prefixes,
  runtime-active table files, W2 wrapper metadata, timeout boundaries, and
  cleanup diagnostics.
- Any future real Direct OM parallel smoke must be optional and marked
  `integration` and `modelica`; normal CI still should not require real
  OpenModelica execution, OMPython, CybSim resources, `.experimentspec`
  input-trajectory syntax, direct OM parallel execution, R, PKNCA, NONMEM,
  PyFMI, FMU input trajectories, or internal scenario input compilation.

External Layer vNext Phase 4 note:

- Phase 4 adds sandbox-only fake-first Direct OM parallel-safety diagnostics
  and no new marked tests.
- `parallel_mode="process_isolated_prototype"` is validation-only; real
  process-parallel OpenModelica execution remains unsupported.
- The new sandbox coverage checks duplicate working-directory/result-prefix
  diagnostics, deterministic input-trajectory table ownership diagnostics,
  and rejection of shared real OM backend/session objects in prototype mode.
- Any future real Direct OM parallel smoke must remain optional and marked
  `integration` and `modelica`.

External Layer vNext Phase 11R note:

- Phase 11R adds `tests/test_external_pknca_execution_real_smoke.py` with the
  `r` marker only. It is not part of normal sandbox validation.
- The optional test builds a tiny table-only `ExternalPKNCAExportArtifact`
  using existing export helpers, then exercises the guarded
  `ExternalPKNCARuntimeSpec(backend="pknca_client", allow_real_execution=True)`
  path when R, rpy2, and PKNCA pass preflight.
- The smoke writes separate external PKNCA execution artifacts and verifies
  that the input export metadata is not mutated. Missing runtime support
  remains a skip/preflight condition, not a project-code regression.
- Normal CI still should not require R, rpy2, PKNCA, NONMEM, real
  OpenModelica execution, OMPython, FMU execution, direct OM parallel
  execution, PyFMI, or direct CybSim resources.

External Layer vNext Phase 11O note:

- Phase 11O adds
  `tests/test_om_external_runner_process_isolated_real_smoke.py` with
  `integration` and `modelica` markers only. It is not part of normal sandbox
  validation.
- The optional test exercises
  `run_om_external_batch(..., parallel_mode="process_isolated")` without a
  shared backend/session. Each worker process loads the tiny
  `CombiTimeTableSmoke` wrapper package, owns its generated table files and
  result prefix under a per-case working directory, and returns provenance
  showing real process-isolated Direct OpenModelica execution.
- Missing OpenModelica/OMPython remains a preflight skip condition. Normal CI
  still should not require real OpenModelica execution, OMPython, FMU
  execution, R, rpy2, PKNCA, NONMEM, PyFMI, or direct CybSim resources.
