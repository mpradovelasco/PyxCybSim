# Sources bundles index

- **Repository root:** `C:\DESARROLLOYDATOS\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim`
- **Output directory:** `C:\DESARROLLOYDATOS\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\artifacts\sources_bundles_check_full`

## Summary

- **01_core_models_and_foundations** — 33 files
  - Foundations and native Python model layer: public API, configuration, units, model primitives, declarative .modelspec tooling, generated or domain model modules, and model templates.
- **02_scenarios_experiments_execution** — 48 files
  - Scenario, experiment, execution, runner, sweep, study, dataset, and declarative .experimentspec implementation and active examples.
- **03_metrics_r_export** — 8 files
  - PK/NCA metrics, moments, LTI matrix metrics, R integration, and PKNCA export/wrapper code.
- **04_external_modelica_fmu_optional** — 29 files
  - Optional external Modelica/FMU infrastructure kept separate from native Python simulation layers.
- **05_llm_and_tools_optional** — 33 files
  - Optional LLM, operational tooling, scripts, and helper modules useful for agent context but outside the scientific runtime core.
- **06_tests** — 115 files
  - Tests automáticos como contrato funcional y de regresión.

## 01_core_models_and_foundations

Foundations and native Python model layer: public API, configuration, units, model primitives, declarative .modelspec tooling, generated or domain model modules, and model templates.

- **Number of files:** 33
- **Bundle file:** `01_core_models_and_foundations.txt`

### Included files

- `core/__init__.py`
- `core/api.py`
- `core/config/paths.py`
- `core/models_py/__init__.py`
- `core/models_py/hybridmodels.py`
- `core/models_py/lin2cmp.py`
- `core/models_py/lin3cmp.py`
- `core/models_py/linmodels.py`
- `core/models_py/linoperators.py`
- `core/models_py/model_specs/simple_tmdd_hybrid.modelspec`
- `core/models_py/model_specs/two_comp_depot.modelspec`
- `core/models_py/models/__init__.py`
- `core/models_py/models/bjornssonLTI.py`
- `core/models_py/models/modelLTI.py`
- `core/models_py/models/modelLTI_mammillary.py`
- `core/models_py/models/modelLTI_pbpk_flt.py`
- `core/models_py/models/modelNL.py`
- `core/models_py/models/simple_tmdd_hybrid.py`
- `core/models_py/models/straubeLTI.py`
- `core/models_py/models/straubeLTI_lymph.py`
- `core/models_py/models/straubeNL.py`
- `core/models_py/models/two_comp_depot.py`
- `core/models_py/nolinmodels.py`
- `core/models_py/specs/__init__.py`
- `core/models_py/specs/codegen.py`
- `core/models_py/specs/diagnostics.py`
- `core/models_py/specs/expressions.py`
- `core/models_py/specs/ir.py`
- `core/models_py/specs/lowering.py`
- `core/models_py/specs/parser.py`
- `core/models_py/specs/validator.py`
- `core/ownSetting/__init__.py`
- `core/ownSetting/units.py`

## 02_scenarios_experiments_execution

Scenario, experiment, execution, runner, sweep, study, dataset, and declarative .experimentspec implementation and active examples.

- **Number of files:** 48
- **Bundle file:** `02_scenarios_experiments_execution.txt`

### Included files

- `core/scenarios/__init__.py`
- `core/scenarios/datasets.py`
- `core/scenarios/dose_events.py`
- `core/scenarios/engines/__init__.py`
- `core/scenarios/engines/simulation_manager.py`
- `core/scenarios/engines/simulation_manager_nl.py`
- `core/scenarios/engines/simulation_manager_split.py`
- `core/scenarios/experiment_specs/__init__.py`
- `core/scenarios/experiment_specs/cases.py`
- `core/scenarios/experiment_specs/datasets.py`
- `core/scenarios/experiment_specs/diagnostics.py`
- `core/scenarios/experiment_specs/dynamic.py`
- `core/scenarios/experiment_specs/execution.py`
- `core/scenarios/experiment_specs/expressions.py`
- `core/scenarios/experiment_specs/external_execution.py`
- `core/scenarios/experiment_specs/external_input_trajectories.py`
- `core/scenarios/experiment_specs/iov.py`
- `core/scenarios/experiment_specs/ir.py`
- `core/scenarios/experiment_specs/lowering.py`
- `core/scenarios/experiment_specs/lti_cases.py`
- `core/scenarios/experiment_specs/metrics.py`
- `core/scenarios/experiment_specs/model_binding.py`
- `core/scenarios/experiment_specs/parser.py`
- `core/scenarios/experiment_specs/population.py`
- `core/scenarios/experiment_specs/summaries.py`
- `core/scenarios/experiment_specs/validator.py`
- `core/scenarios/grouping.py`
- `core/scenarios/input_compiler.py`
- `core/scenarios/input_options.py`
- `core/scenarios/montecarlo.py`
- `core/scenarios/preprocess.py`
- `core/scenarios/runners.py`
- `core/scenarios/study_api.py`
- `core/scenarios/study_compile.py`
- `core/scenarios/sweeps.py`
- `experiments/tutorial/01_lti_fixed_dose_datasets.experimentspec`
- `experiments/tutorial/01_lti_fixed_dose_datasets.py`
- `experiments/tutorial/02_lti_population_iov_summary.experimentspec`
- `experiments/tutorial/02_lti_population_iov_summary.py`
- `experiments/tutorial/03_dynamic_nonlinear_baseline.experimentspec`
- `experiments/tutorial/03_dynamic_nonlinear_baseline.py`
- `experiments/tutorial/04_dynamic_population_residual_summary.experimentspec`
- `experiments/tutorial/04_dynamic_population_residual_summary.py`
- `experiments/tutorial/05_dynamic_exports_pknca_nonmem.experimentspec`
- `experiments/tutorial/05_dynamic_exports_pknca_nonmem.py`
- `experiments/tutorial/06_safe_population_expressions.experimentspec`
- `experiments/tutorial/06_safe_population_expressions.py`
- `experiments/tutorial/external_experimentspec_single_run_example.experimentspec`

## 03_metrics_r_export

PK/NCA metrics, moments, LTI matrix metrics, R integration, and PKNCA export/wrapper code.

- **Number of files:** 8
- **Bundle file:** `03_metrics_r_export.txt`

### Included files

- `core/metrics/__init__.py`
- `core/metrics/ltimetrics.py`
- `core/metrics/moments.py`
- `core/models_r/__init__.py`
- `core/models_r/core.py`
- `core/models_r/pknca_wrapper.py`
- `core/models_r/utils.py`
- `core/models_r/utils_r_system.py`

## 04_external_modelica_fmu_optional

Optional external Modelica/FMU infrastructure kept separate from native Python simulation layers.

- **Number of files:** 29
- **Bundle file:** `04_external_modelica_fmu_optional.txt`

### Included files

- `core/models_mo/__init__.py`
- `core/models_mo/_om_metadata.py`
- `core/models_mo/_om_result_files.py`
- `core/models_mo/config.py`
- `core/models_mo/export_fmu.py`
- `core/models_mo/expression_wrapper_binding.py`
- `core/models_mo/expression_wrapper_equivalence.py`
- `core/models_mo/expression_wrapper_generation.py`
- `core/models_mo/external_adapter.py`
- `core/models_mo/external_dataset_bridge.py`
- `core/models_mo/external_datasets.py`
- `core/models_mo/external_exports.py`
- `core/models_mo/external_nonmem_execution.py`
- `core/models_mo/external_pk_exports.py`
- `core/models_mo/external_pknca_execution.py`
- `core/models_mo/external_population.py`
- `core/models_mo/external_runner.py`
- `core/models_mo/external_stochastic_population.py`
- `core/models_mo/external_study.py`
- `core/models_mo/external_timeseries_metrics.py`
- `core/models_mo/fmu_runtime.py`
- `core/models_mo/fmu_tools.py`
- `core/models_mo/om_external_runner.py`
- `core/models_mo/om_input_trajectories.py`
- `core/models_mo/om_model_knowledge.py`
- `core/models_mo/om_runtime.py`
- `core/models_mo/om_session.py`
- `core/models_mo/om_wrapper_registry.py`
- `core/models_mo/wrapper_generation.py`

## 05_llm_and_tools_optional

Optional LLM, operational tooling, scripts, and helper modules useful for agent context but outside the scientific runtime core.

- **Number of files:** 33
- **Bundle file:** `05_llm_and_tools_optional.txt`

### Included files

- `core/llm/__init__.py`
- `core/llm/ai_helper.py`
- `core/llm/cache.py`
- `core/llm/client.py`
- `core/llm/config.py`
- `core/llm/providers/__init__.py`
- `core/llm/providers/base.py`
- `core/llm/providers/gemini_provider.py`
- `core/llm/providers/groq_provider.py`
- `core/llm/providers/local_http_provider.py`
- `core/llm/providers/openai_provider.py`
- `core/llm/rag.py`
- `core/llm/tests/test_local_provider_smoke.py`
- `core/modules_py/__init__.py`
- `core/modules_py/benchmarks.py`
- `core/modules_py/clean.py`
- `scripts/build_sources_bundles.py`
- `scripts/example.py`
- `scripts/experimentspec_generate.py`
- `scripts/experimentspec_py_to_notebook.py`
- `scripts/modelspec_generate.py`
- `tools/__init__.py`
- `tools/agent/__init__.py`
- `tools/agent/_common.py`
- `tools/agent/check_notebook_portability.py`
- `tools/agent/env_check.py`
- `tools/agent/generate_model_from_spec.py`
- `tools/agent/inspect_notebook.py`
- `tools/agent/install_editable.py`
- `tools/agent/preflight_runtime.py`
- `tools/agent/run_external_tutorials.py`
- `tools/agent/run_notebook.py`
- `tools/agent/run_tests.py`

## 06_tests

Tests automáticos como contrato funcional y de regresión.

- **Number of files:** 115
- **Bundle file:** `06_tests.txt`

### Included files

- `tests/conftest.py`
- `tests/test_canonical_units_followups.py`
- `tests/test_check_notebook_portability.py`
- `tests/test_direct_om_bicmpk_real_smoke.py`
- `tests/test_direct_om_combitimetable_wrapper_smoke.py`
- `tests/test_experiment_spec_datasets.py`
- `tests/test_experiment_spec_dose_grid.py`
- `tests/test_experiment_spec_dynamic_exports.py`
- `tests/test_experiment_spec_execution.py`
- `tests/test_experiment_spec_expressions.py`
- `tests/test_experiment_spec_external_execution.py`
- `tests/test_experiment_spec_external_input_runtime_smoke.py`
- `tests/test_experiment_spec_external_input_trajectories.py`
- `tests/test_experiment_spec_external_parser.py`
- `tests/test_experiment_spec_external_validator.py`
- `tests/test_experiment_spec_iov_execution.py`
- `tests/test_experiment_spec_iov_lti_execution.py`
- `tests/test_experiment_spec_ir.py`
- `tests/test_experiment_spec_lowering.py`
- `tests/test_experiment_spec_metrics.py`
- `tests/test_experiment_spec_model_binding.py`
- `tests/test_experiment_spec_nonlinear_hybrid.py`
- `tests/test_experiment_spec_parser.py`
- `tests/test_experiment_spec_population.py`
- `tests/test_experiment_spec_population_execution.py`
- `tests/test_experiment_spec_population_materialization.py`
- `tests/test_experiment_spec_v0_1_smoke.py`
- `tests/test_experiment_spec_validator.py`
- `tests/test_experimentspec_generate_script.py`
- `tests/test_experimentspec_py_to_notebook_script.py`
- `tests/test_experimentspec_tooling_external.py`
- `tests/test_experimentspec_tutorial_examples.py`
- `tests/test_external_adapter.py`
- `tests/test_external_batch_runner.py`
- `tests/test_external_case_runner.py`
- `tests/test_external_dataset_bridge.py`
- `tests/test_external_datasets.py`
- `tests/test_external_experimentspec_tutorial_example.py`
- `tests/test_external_exports.py`
- `tests/test_external_nonmem_execution.py`
- `tests/test_external_pk_exports.py`
- `tests/test_external_pknca_execution.py`
- `tests/test_external_pknca_execution_real_smoke.py`
- `tests/test_external_population.py`
- `tests/test_external_reloads.py`
- `tests/test_external_roundtrip_demo.py`
- `tests/test_external_runner.py`
- `tests/test_external_stochastic_population.py`
- `tests/test_external_study.py`
- `tests/test_external_timeseries_metrics.py`
- `tests/test_external_tutorial_validation_tool.py`
- `tests/test_fmu_interface.py`
- `tests/test_fmu_run_smoke.py`
- `tests/test_fmu_runtime.py`
- `tests/test_grouping_regression.py`
- `tests/test_input_compiler_and_state_jumps.py`
- `tests/test_ltimetrics_terminal_mode.py`
- `tests/test_model_spec_codegen.py`
- `tests/test_model_spec_codegen_contract.py`
- `tests/test_model_spec_codegen_hybrid.py`
- `tests/test_model_spec_codegen_hybrid_contract.py`
- `tests/test_model_spec_codegen_nonlinear.py`
- `tests/test_model_spec_codegen_nonlinear_contract.py`
- `tests/test_model_spec_consolidation_contract.py`
- `tests/test_model_spec_lowering.py`
- `tests/test_model_spec_lowering_contract.py`
- `tests/test_model_spec_lowering_hybrid.py`
- `tests/test_model_spec_lowering_nonlinear.py`
- `tests/test_model_spec_lowering_nonlinear_contract.py`
- `tests/test_model_spec_parser_errors.py`
- `tests/test_model_spec_parser_hybrid.py`
- `tests/test_model_spec_parser_linear.py`
- `tests/test_model_spec_parser_nonlinear.py`
- `tests/test_model_spec_parser_nonlinear_contract.py`
- `tests/test_model_spec_parser_nonlinear_errors.py`
- `tests/test_model_spec_pipeline_contract.py`
- `tests/test_model_spec_validator_contract.py`
- `tests/test_model_spec_validator_hybrid_units.py`
- `tests/test_model_spec_validator_nonlinear_contract.py`
- `tests/test_model_spec_validator_nonlinear_units.py`
- `tests/test_model_spec_validator_units.py`
- `tests/test_models_mo_config.py`
- `tests/test_modelspec_generate_cli.py`
- `tests/test_moments_adaptive_tail.py`
- `tests/test_moments_extended.py`
- `tests/test_moments_iv_bolus.py`
- `tests/test_nl_dose_events_u_dim.py`
- `tests/test_om_expression_wrapper_binding.py`
- `tests/test_om_expression_wrapper_binding_real_smoke.py`
- `tests/test_om_expression_wrapper_equivalence.py`
- `tests/test_om_expression_wrapper_generation.py`
- `tests/test_om_expression_wrapper_real_smoke.py`
- `tests/test_om_external_runner.py`
- `tests/test_om_external_runner_process_isolated_real_smoke.py`
- `tests/test_om_input_trajectories.py`
- `tests/test_om_model_knowledge.py`
- `tests/test_om_runtime.py`
- `tests/test_om_session.py`
- `tests/test_om_wrapper_generation.py`
- `tests/test_om_wrapper_registry.py`
- `tests/test_pknca_helpers.py`
- `tests/test_pknca_units_resolution.py`
- `tests/test_pwconst_snap.py`
- `tests/test_return_mats_regression.py`
- `tests/test_runners.py`
- `tests/test_simulation_manager_overrides_none.py`
- `tests/test_split_engine.py`
- `tests/test_state_jumps_uniform_dt_invariance.py`
- `tests/test_state_units_regression.py`
- `tests/test_sweeps.py`
- `tests/test_sweeps_runners_validation.py`
- `tests/test_u_units_end_to_end_managers.py`
- `tests/test_u_units_regression.py`
- `tests/test_units_cross_layers.py`
- `tests/test_utils_r_system.py`
