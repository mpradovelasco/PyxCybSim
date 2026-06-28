# PyxCybSim External Layer Final Handoff Report

Status: final audit and handoff for the Phases 22F-32 external
CybSim/OpenModelica/FMU development cycle.

Active-planning note: this document closes the historical Phases 22F-32 cycle.
It is a final handoff/status reference, not the active vNext roadmap. For the
current external-layer roadmap, read
`doc/pyxcybsim_external_layer_documentation_index.md`,
`doc/pyxcybsim_external_layer_vnext_roadmap.md`,
`doc/pyxcybsim_external_layer_vnext_expression_inputs_plan.md`, and
`doc/pyxcybsim_external_layer_future_technical_debt.md`.

Phase 32 is an audit and cleanup phase. It does not add runtime behavior,
parser/IR syntax, execution semantics, notebook workflows, direct OM input
trajectories, direct OM parallel execution, real stochastic execution,
R/PKNCA execution, NONMEM execution/control/result parsing, PyFMI runtime
support, or new external runtime capabilities.

## 1. Implemented Capability Surfaces

The current external layer is implemented under `core.models_mo` and exposes
the following capability families:

- Direct OpenModelica runtime/tutorial migration:
  `om_runtime.py`, `_om_metadata.py`, and `_om_result_files.py`.
- Direct OpenModelica sequential options/case/batch prototype:
  `om_external_runner.py`.
- FMU/FMPy runtime path and external FMU runner support:
  `fmu_runtime.py` and `external_runner.py`.
- External normalized outcomes and variable/model references:
  `external_adapter.py`.
- External dataset bridge:
  `external_dataset_bridge.py`.
- External time-series metrics:
  `external_timeseries_metrics.py`.
- External CSV/JSON/manifest exports:
  `external_exports.py`.
- External stochastic population materialization:
  `external_stochastic_population.py`.
- External table-only PKNCA/NONMEM exports:
  `external_pk_exports.py`.

External `.experimentspec` integration is explicit and lives under
`core.scenarios.experiment_specs`:

- `VERSION: 1.1` external parser/IR/validation support;
- `prepare_external_experiment(...)`;
- `lower_external_experiment_spec(...)`;
- `run_external_experiment_spec(...)`;
- `run_external_experiment_spec_file(...)`.

The external `.experimentspec` path remains single-run oriented. It does not
expand parser/IR syntax for direct OM batch execution.

## 2. Public API and Export Surfaces

`core.models_mo.__init__` exports modules only. The new direct OM batch module
is intentionally exposed as `om_external_runner`, keeping import-time behavior
safe and avoiding eager OpenModelica session creation.

`core.scenarios.experiment_specs.__init__` exports the external declarations
and explicit external entry points alongside the existing internal
`.experimentspec` API. This is intentional: external declarations can be
parsed, validated, prepared, lowered, and executed only through the explicit
external functions.

The direct OM sequential prototype public names are:

- `OMExternalCaseSpec`;
- `OMExternalExecutionPolicy`;
- `OMExternalBatchSpec`;
- `OMExternalBatchDiagnostic`;
- `OMExternalFailedCase`;
- `OMExternalBatchResult`;
- `OMExternalRunnerError`;
- `OMExternalBackendOptionError`;
- `om_external_case_to_request(...)`;
- `run_om_external_case_spec(...)`;
- `run_om_external_batch(...)`.

The external `.experimentspec` execution public names are:

- `LoweredExternalExperiment`;
- `LoweredExternalModelSpec`;
- `LoweredExternalRuntimeSpec`;
- `LoweredExternalVariableSpec`;
- `LoweredExternalDoseSourceSpec`;
- `LoweredExternalPKExportSpec`;
- `ExternalExperimentRunResult`;
- `ExternalExperimentDiagnostic`;
- `ExperimentSpecExternalExecutionError`;
- `prepare_external_experiment(...)`;
- `lower_external_experiment_spec(...)`;
- `run_external_experiment_spec(...)`;
- `run_external_experiment_spec_file(...)`.

## 3. Architecture Boundary Findings

The external-layer rule remains:

```text
External execution remains external.
```

Audit findings:

- `core.models_mo` does not import internal scenario runtime objects or
  runners such as `SimResult`, `ResultCase`, `FailedCase`, `RunOutcome`,
  `StudyPlan`, `run_study`, `run_plan`, or `run_cases`.
- External failures use external records such as `ExternalFailedCase` and
  `OMExternalFailedCase`, not internal scenario failures.
- External outcomes are normalized as `ExternalSimulationOutcome`.
- Dataset bridge, metrics, and exports consume external outcomes and external
  batch shapes without converting them into internal scenario objects.
- Boundary mentions of internal scenario names are documentation or explicit
  non-conversion statements.

## 4. `.experimentspec` Separation Findings

The internal and external `.experimentspec` paths remain separated:

- `VERSION: 1.0` remains the internal experiment-spec contract.
- `VERSION: 1.1` is reserved for explicit external declarations.
- External blocks require `VERSION: 1.1`.
- Internal lowering through `lower_experiment_spec(...)` still rejects external
  specs.
- External execution uses `run_external_experiment_spec(...)` or
  `run_external_experiment_spec_file(...)`.
- External execution calls external FMU or direct OM entry points, or injected
  fake runners in tests/tutorials. It does not route through internal
  `run_study`, `run_plan`, or `run_cases`.

## 5. Tests and Tutorial Examples

Focused external-layer tests:

- `tests/test_om_runtime.py`;
- `tests/test_om_external_runner.py`;
- `tests/test_external_stochastic_population.py`;
- `tests/test_external_pk_exports.py`;
- `tests/test_experiment_spec_external_parser.py`;
- `tests/test_experiment_spec_external_validator.py`;
- `tests/test_experiment_spec_external_execution.py`;
- `tests/test_external_experimentspec_tutorial_example.py`.

Tutorial/example files:

- `experiments/tutorial/external_experimentspec_single_run_example.experimentspec`;
- `experiments/tutorial/external_experimentspec_single_run_demo.py`.

The tutorial is fake-first and deterministic. It parses and validates the
external `VERSION: 1.1` source, prepares/lowers it through the explicit
external path, executes with an injected fake FMU runner, builds the default
external bridge artifact, and constructs a table-only PKNCA artifact from an
explicit dose table.

The tutorial does not require a real FMU, OpenModelica, R, PKNCA, NONMEM, or
PyFMI runtime.

## 6. Documentation Authorities

Closed-cycle authorities after Phase 32:

- Roadmap/status:
  `doc/pyxcybsim_external_model_standalone_workflow_roadmap.md`.
- API/status:
  `doc/pyxcybsim_external_model_api_status.md`.
- Documentation index:
  `doc/pyxcybsim_external_layer_documentation_index.md`.
- Book/user-facing synthesis:
  `doc/pyxcybsim_external_layer_book_integration.md`.
- Future technical debt register:
  `doc/pyxcybsim_external_layer_future_technical_debt.md`.
- Final handoff/status report:
  `doc/pyxcybsim_external_layer_final_handoff_report.md`.
- Test marker/runtime boundary:
  `MARKED_TESTS_MANIFEST.md`.

Historical design documents remain useful traceability artifacts and should
not be deleted or merged into one file.

For active vNext planning after Phase 9, use
`doc/pyxcybsim_external_layer_vnext_roadmap.md` and
`doc/pyxcybsim_external_layer_vnext_expression_inputs_plan.md`. The current
recommended next phase is Phase 10 - Optional NONMEM Workflow Design.

## 7. Current Limitations

The current external layer does not implement:

- direct OM input trajectories;
- external input tables;
- `CombiTimeTable` workflows;
- direct OM parallel execution;
- hardened timeout enforcement around real OM sessions;
- real stochastic execution;
- R/PKNCA execution;
- NONMEM execution;
- NONMEM control streams;
- NONMEM result parsing;
- PyFMI production runtime support;
- future `.experimentspec` syntax beyond the current `VERSION: 1.1` subset.

PyFMI may appear in `om_env.yml` and `pyproject.toml` as optional environment
availability. It is not a supported production backend in the external layer.

## 8. Future Technical Debt

The canonical debt register is
`doc/pyxcybsim_external_layer_future_technical_debt.md`.

Historical future version sequence recorded at Phase 32 closure:

This sequence is preserved for traceability. Later vNext work has already
implemented or refined parts of it. The active remaining sequence is maintained
in `doc/pyxcybsim_external_layer_vnext_roadmap.md`.

1. Direct OM input trajectories design, covering external input tables and
   `CombiTimeTable` semantics before implementation.
2. Direct OM input trajectories prototype, fake-tested first with optional
   marked real OM smoke.
3. Direct OM parallel-safety design/prototype, only after sequential behavior
   and result-file isolation remain stable.
4. Export hardening for table-only PKNCA/NONMEM artifacts.
5. Real stochastic external execution design/prototype.
6. Optional R/PKNCA execution integration, guarded by runtime preflight.
7. Optional NONMEM control/execution/result parsing integration, guarded by
   licensing/environment availability.
8. External `.experimentspec` expansion only after the corresponding runtime
   capabilities exist.

None of these items blocks closure of the current external-layer development
cycle.

## 9. Validation Command Set

Final focused validation should use the repository wrappers:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_runtime.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_external_runner.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_external_stochastic_population.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_external_pk_exports.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_parser.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_validator.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_execution.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_external_experimentspec_tutorial_example.py
conda run --no-capture-output -n om_env python experiments/tutorial/external_experimentspec_single_run_demo.py
conda run --no-capture-output -n om_env python -c "import core.models_mo; print('ok')"
conda run --no-capture-output -n om_env python -c "import core.scenarios.experiment_specs; print('ok')"
```

Search checks should cover PyFMI, PKNCA/NONMEM executor coupling, internal
scenario runtime-object coupling, and deferred input trajectory/external table
terms.

## 10. Closure

The current external layer is ready to close the Phases 22F-32 development
cycle. The implemented surfaces are documented, fake-first tests cover the
non-external-runtime behavior, tutorial material is deterministic, and
future-version debt is explicitly tracked.

## 11. vNext Tooling Alignment Note

External Layer vNext Phase 1A aligns developer tooling with the current
`.experimentspec` split:

- internal VERSION 1.0 specs continue to use `run_experiment_spec_file(...)`
  and the internal lowering/materialization route;
- external VERSION 1.1 specs with `EXTERNAL_*` blocks must use
  `prepare_external_experiment(...)`, `lower_external_experiment_spec(...)`,
  and `run_external_experiment_spec_file(...)`;
- VS Code tasks should name internal generation separately from external
  tutorial/scaffold tasks;
- generated external scaffolds must fail clearly unless the caller supplies
  explicit fake or guarded real backend runners and required dose tables.

This tooling note does not reopen the closed Phases 22F-32 cycle and does not
add external runtime features. The scripts and tasks must be revisited again
after a newer external `.experimentspec` version is introduced or VERSION 1.1+
syntax is expanded for input trajectories or real execution.
