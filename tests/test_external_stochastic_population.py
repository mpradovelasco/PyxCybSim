from __future__ import annotations

import builtins
import importlib
import sys
from pathlib import Path

import pytest

from core.models_mo.external_adapter import ExternalModelRef, ExternalSimulationOutcome, ExternalVariableRef
from core.models_mo.external_dataset_bridge import (
    ExternalDatasetBridgeSpec,
    ExternalIdentityBridgeSpec,
    ExternalVariableBridgeSpec,
    external_outcomes_to_bridged_long_dataframe,
)
from core.models_mo.external_population import ExternalCovariateSpec
from core.models_mo.external_runner import ExternalCaseSpec, ExternalExecutionPolicy
from core.models_mo.external_stochastic_population import (
    ExternalParameterRule,
    ExternalPopulationSamplingSpec,
    ExternalRandomVariable,
    ExternalStartValueRule,
    ExternalStochasticExecutionPlan,
    ExternalStochasticPopulationError,
    ExternalStochasticPopulationSpec,
    external_population_case_to_fmu_case,
    external_population_case_to_om_case,
    external_population_case_to_om_request,
    external_stochastic_plan_to_fmu_batch,
    external_stochastic_plan_to_om_batch,
    materialize_external_stochastic_population,
    run_external_stochastic_population,
)
from core.models_mo.om_external_runner import OMExternalCaseSpec, OMExternalExecutionPolicy
from core.models_mo.om_runtime import OMSimulationRequest, OMVariableRequest

pytestmark = pytest.mark.sandbox


def _spec(seed: int = 123) -> ExternalStochasticPopulationSpec:
    return ExternalStochasticPopulationSpec(
        population_id="pop-a",
        sampling=ExternalPopulationSamplingSpec(n_subjects=3, seed=seed),
        covariates=(
            ExternalCovariateSpec(name="WT", unit="kg", required=True),
            ExternalCovariateSpec(name="ARM", default="A"),
        ),
        covariate_table=(
            {"WT": 60.0},
            {"WT": 70.0, "ARM": "B"},
            {"WT": 80.0},
        ),
        random_variables=(
            ExternalRandomVariable("eta_fixed", "fixed", {"value": 1.5}),
            ExternalRandomVariable("eta_cl", "normal", {"mean": 0.0, "sd": 0.2}),
            ExternalRandomVariable("bio", "lognormal", {"median": 1.0, "sigma": 0.1}),
            ExternalRandomVariable("score", "uniform", {"low": 2.0, "high": 5.0}),
            ExternalRandomVariable(
                "arm_draw",
                "categorical",
                {"categories": ("low", "high"), "probabilities": (0.25, 0.75)},
            ),
        ),
        parameter_rules=(
            ExternalParameterRule(target="CL", kind="affine", source="eta_cl", factor=2.0, offset=10.0),
            ExternalParameterRule(target="WT_PARAM", kind="direct", source="WT"),
            ExternalParameterRule(target="BIO_FACTOR", kind="multiply", source="bio", factor=3.0),
            ExternalParameterRule(target="ARM_LABEL", kind="direct", source="arm_draw"),
        ),
        start_value_rules=(
            ExternalStartValueRule(target="x0", kind="fixed", value=1.0),
            ExternalStartValueRule(target="score0", kind="direct", source="score"),
        ),
        start_time=0,
        stop_time=1,
        output_interval=0.5,
        requested_outputs=("x",),
        metadata={"cohort": "demo"},
        provenance={"source": "unit-test"},
    )


def _snapshot(spec: ExternalStochasticPopulationSpec):
    materialization = materialize_external_stochastic_population(spec)
    return tuple(
        (
            case.subject_id,
            case.case_id,
            case.covariates["WT"],
            case.covariates["ARM"],
            case.sampled_variables["eta_fixed"],
            case.sampled_variables["eta_cl"],
            case.sampled_variables["bio"],
            case.sampled_variables["score"],
            case.sampled_variables["arm_draw"],
            case.parameter_overrides["CL"],
            case.parameter_overrides["WT_PARAM"],
            case.start_value_overrides["x0"],
            case.start_value_overrides["score0"],
        )
        for case in materialization.cases
    )


def _fake_outcome(
    case_id: str,
    *,
    backend_family: str = "fmu",
    backend_name: str = "fake-fmu",
) -> ExternalSimulationOutcome:
    model = ExternalModelRef(name="Demo.Model", backend_family=backend_family)  # type: ignore[arg-type]
    return ExternalSimulationOutcome(
        t=(0.0, 0.5, 1.0),
        values={"x": (1.0, 0.8, 0.6)},
        variables=(ExternalVariableRef(external_name="x", name="x", role="output", unit="mg"),),
        model=model,
        backend_name=backend_name,
        provenance={"case_id": case_id, "backend_source": "unit-test"},
    )


def _bridge_spec() -> ExternalDatasetBridgeSpec:
    return ExternalDatasetBridgeSpec(
        variables=(
            ExternalVariableBridgeSpec(
                external_name="x",
                target_name="CENTRAL",
                role="observable",
            ),
        ),
        identity=ExternalIdentityBridgeSpec(id_from_metadata="case_id"),
        metadata_columns=("population_id", "subject_id", "population_seed", "subject_seed"),
    )


def test_external_stochastic_population_imports_without_runtime_or_scenario_modules(monkeypatch):
    for module_name in (
        "core.models_mo",
        "core.models_mo.external_stochastic_population",
        "core.scenarios",
        "fmpy",
        "OMPython",
    ):
        sys.modules.pop(module_name, None)

    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "core.scenarios" or name.startswith("core.scenarios."):
            raise AssertionError("stochastic population import attempted to import core.scenarios")
        if name in {"fmpy", "OMPython"} or name.startswith(("fmpy.", "OMPython.")):
            raise AssertionError(f"stochastic population import attempted optional runtime import: {name}")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)

    importlib.import_module("core.models_mo")
    importlib.import_module("core.models_mo.external_stochastic_population")


def test_materialization_builds_stable_subjects_cases_metadata_and_overrides():
    materialization = materialize_external_stochastic_population(_spec())

    assert materialization.population_id == "pop-a"
    assert materialization.seed == 123
    assert [case.subject_id for case in materialization.cases] == [
        "pop-a__subject-001",
        "pop-a__subject-002",
        "pop-a__subject-003",
    ]
    assert [case.case_id for case in materialization.cases] == [
        "pop-a__subject-001__case-001",
        "pop-a__subject-002__case-001",
        "pop-a__subject-003__case-001",
    ]
    first = materialization.cases[0]
    assert first.covariates["WT"] == 60.0
    assert first.covariates["ARM"] == "A"
    assert first.sampled_variables["eta_fixed"] == 1.5
    assert first.sampled_variables["bio"] > 0
    assert 2.0 <= first.sampled_variables["score"] <= 5.0
    assert first.sampled_variables["arm_draw"] in {"low", "high"}
    assert first.parameter_overrides["WT_PARAM"] == 60.0
    assert first.parameter_overrides["BIO_FACTOR"] == pytest.approx(first.sampled_variables["bio"] * 3.0)
    assert first.start_value_overrides["x0"] == 1.0
    assert first.start_value_overrides["score0"] == first.sampled_variables["score"]
    assert first.metadata["population_id"] == "pop-a"
    assert first.metadata["subject_id"] == first.subject_id
    assert first.metadata["case_id"] == first.case_id
    assert first.metadata["population_seed"] == 123
    assert first.metadata["covariate.WT"] == 60.0
    assert first.metadata["rv.eta_cl"] == first.sampled_variables["eta_cl"]
    assert first.metadata["parameter.CL"] == first.parameter_overrides["CL"]
    assert first.metadata["start_value.x0"] == 1.0


def test_materialization_is_reproducible_seed_sensitive_and_ordered():
    first = _snapshot(_spec(seed=123))
    second = _snapshot(_spec(seed=123))
    changed = _snapshot(_spec(seed=456))

    assert first == second
    assert first != changed
    assert [row[0] for row in first] == [
        "pop-a__subject-001",
        "pop-a__subject-002",
        "pop-a__subject-003",
    ]


def test_subject_id_policy_accepts_explicit_stable_ids():
    spec = ExternalStochasticPopulationSpec(
        population_id="pop-b",
        sampling=ExternalPopulationSamplingSpec(
            n_subjects=2,
            seed=7,
            subject_ids=("S001", "S002"),
        ),
        random_variables=(ExternalRandomVariable("x", "fixed", {"value": 1.0}),),
        parameter_rules=(ExternalParameterRule("P", kind="direct", source="x"),),
    )

    materialization = materialize_external_stochastic_population(spec)

    assert [case.subject_id for case in materialization.cases] == ["S001", "S002"]
    assert [case.case_id for case in materialization.cases] == ["S001__case-001", "S002__case-001"]


def test_invalid_random_variable_definitions_raise_clear_errors():
    invalid_specs = (
        lambda: ExternalRandomVariable("bad_normal", "normal", {"mean": 0, "sd": -1}),
        lambda: ExternalRandomVariable("bad_lognormal", "lognormal", {"median": 0, "sigma": 0.1}),
        lambda: ExternalRandomVariable("bad_uniform", "uniform", {"low": 2, "high": 2}),
        lambda: ExternalRandomVariable("bad_cat_empty", "categorical", {"categories": ()}),
        lambda: ExternalRandomVariable(
            "bad_cat_probs",
            "categorical",
            {"categories": ("a", "b"), "probabilities": (1.0, -1.0)},
        ),
    )

    for builder in invalid_specs:
        with pytest.raises(ExternalStochasticPopulationError):
            builder()


def test_validation_rejects_bad_population_shape_and_missing_rule_sources():
    with pytest.raises(ExternalStochasticPopulationError, match="positive integer"):
        ExternalPopulationSamplingSpec(n_subjects=0, seed=1)

    with pytest.raises(ExternalStochasticPopulationError, match="subject_ids length"):
        ExternalPopulationSamplingSpec(n_subjects=2, seed=1, subject_ids=("S1",))

    with pytest.raises(ExternalStochasticPopulationError, match="Duplicate subject_id"):
        ExternalPopulationSamplingSpec(n_subjects=2, seed=1, subject_ids=("S1", "S1"))

    with pytest.raises(ExternalStochasticPopulationError, match="covariate_table length"):
        ExternalStochasticPopulationSpec(
            population_id="bad-table",
            sampling=ExternalPopulationSamplingSpec(n_subjects=2, seed=1),
            covariate_table=({"WT": 70},),
        )

    spec = ExternalStochasticPopulationSpec(
        population_id="missing-source",
        sampling=ExternalPopulationSamplingSpec(n_subjects=1, seed=1),
        parameter_rules=(ExternalParameterRule(target="CL", source="missing"),),
    )
    with pytest.raises(ExternalStochasticPopulationError, match="missing source"):
        materialize_external_stochastic_population(spec)


def test_required_covariates_are_validated_at_materialization():
    spec = ExternalStochasticPopulationSpec(
        population_id="missing-cov",
        sampling=ExternalPopulationSamplingSpec(n_subjects=1, seed=1),
        covariates=(ExternalCovariateSpec(name="WT", required=True),),
    )

    with pytest.raises(ExternalStochasticPopulationError, match="Missing required covariate"):
        materialize_external_stochastic_population(spec)


def test_case_table_records_are_plain_metadata_records():
    materialization = materialize_external_stochastic_population(_spec())

    records = materialization.case_table_records()

    assert len(records) == 3
    assert records[0]["population_id"] == "pop-a"
    assert records[0]["subject_id"] == "pop-a__subject-001"
    assert records[0]["case_id"] == "pop-a__subject-001__case-001"
    assert records[0]["covariates"]["WT"] == 60.0
    assert "parameter_overrides" in records[0]


def test_materialized_case_maps_to_fmu_external_case(tmp_path):
    materialization = materialize_external_stochastic_population(_spec())
    fmu_path = tmp_path / "demo.fmu"

    case = external_population_case_to_fmu_case(
        materialization.cases[0],
        fmu_path=fmu_path,
        require_exists=False,
    )

    assert isinstance(case, ExternalCaseSpec)
    assert case.fmu_path == fmu_path.resolve()
    assert case.case_id == "pop-a__subject-001__case-001"
    assert dict(case.parameter_overrides) == dict(materialization.cases[0].parameter_overrides)
    assert dict(case.start_value_overrides) == dict(materialization.cases[0].start_value_overrides)
    assert case.case_metadata["population_id"] == "pop-a"


def test_stochastic_fmu_execution_runs_ordered_cases_and_bridges_successes(tmp_path):
    materialization = materialize_external_stochastic_population(_spec())
    fmu_path = tmp_path / "demo.fmu"
    fmu_path.write_bytes(b"placeholder")
    plan = ExternalStochasticExecutionPlan(
        materialization=materialization,
        backend="fmu",
        fmu_path=fmu_path,
    )
    batch = external_stochastic_plan_to_fmu_batch(plan)

    assert [case.case_id for case in batch.cases] == [case.case_id for case in materialization.cases]
    assert batch.provenance["stochastic_execution_phase"] == "External Layer vNext Phase 7"

    calls: list[str | None] = []

    def fake_runner(case: ExternalCaseSpec) -> ExternalSimulationOutcome:
        calls.append(case.case_id)
        assert case.case_metadata["population_id"] == "pop-a"
        assert "subject_seed" in case.case_metadata
        return _fake_outcome(str(case.case_id))

    result = run_external_stochastic_population(plan, fmu_runner=fake_runner)

    assert result.ok
    assert result.n_cases == 3
    assert result.n_success == 3
    assert result.n_failed == 0
    assert calls == [case.case_id for case in materialization.cases]
    assert result.case_order == tuple(case.case_id for case in materialization.cases)
    assert result.outcomes[0].provenance["case_metadata"]["population_id"] == "pop-a"
    assert result.outcomes[0].provenance["case_metadata"]["subject_id"] == "pop-a__subject-001"
    assert result.outcomes[0].provenance["population_seed"] == 123

    bridged = external_outcomes_to_bridged_long_dataframe(result.outcomes, _bridge_spec())

    assert bridged["ID"].drop_duplicates().tolist() == [
        "pop-a__subject-001__case-001",
        "pop-a__subject-002__case-001",
        "pop-a__subject-003__case-001",
    ]
    assert bridged["population_id"].unique().tolist() == ["pop-a"]
    assert bridged["subject_seed"].nunique() == 3


def test_stochastic_fmu_execution_collects_partial_failures_when_not_fail_fast(tmp_path):
    materialization = materialize_external_stochastic_population(_spec())
    fmu_path = tmp_path / "demo.fmu"
    fmu_path.write_bytes(b"placeholder")
    plan = ExternalStochasticExecutionPlan(
        materialization=materialization,
        backend="fmu",
        fmu_path=fmu_path,
        fmu_execution_policy=ExternalExecutionPolicy(fail_fast=False),
    )
    calls: list[str | None] = []

    def fake_runner(case: ExternalCaseSpec) -> ExternalSimulationOutcome:
        calls.append(case.case_id)
        if case.case_id == "pop-a__subject-002__case-001":
            raise RuntimeError("synthetic stochastic failure")
        return _fake_outcome(str(case.case_id))

    result = run_external_stochastic_population(plan, fmu_runner=fake_runner)

    assert not result.ok
    assert calls == [case.case_id for case in materialization.cases]
    assert [outcome.provenance["case_id"] for outcome in result.outcomes] == [
        "pop-a__subject-001__case-001",
        "pop-a__subject-003__case-001",
    ]
    assert len(result.failures) == 1
    failure = result.failures[0]
    assert failure.case_index == 1
    assert failure.case_id == "pop-a__subject-002__case-001"
    assert failure.backend == "fmu"
    assert failure.exception_type == "RuntimeError"
    assert failure.metadata["population_id"] == "pop-a"
    assert failure.metadata["subject_id"] == "pop-a__subject-002"
    assert result.case_order == tuple(case.case_id for case in materialization.cases)


def test_stochastic_fmu_execution_fail_fast_stops_after_first_failure(tmp_path):
    materialization = materialize_external_stochastic_population(_spec())
    fmu_path = tmp_path / "demo.fmu"
    fmu_path.write_bytes(b"placeholder")
    plan = ExternalStochasticExecutionPlan(
        materialization=materialization,
        backend="fmu",
        fmu_path=fmu_path,
        fmu_execution_policy=ExternalExecutionPolicy(fail_fast=True),
    )
    calls: list[str | None] = []

    def fake_runner(case: ExternalCaseSpec) -> ExternalSimulationOutcome:
        calls.append(case.case_id)
        if case.case_id == "pop-a__subject-002__case-001":
            raise RuntimeError("stop here")
        return _fake_outcome(str(case.case_id))

    result = run_external_stochastic_population(plan, fmu_runner=fake_runner)

    assert calls == ["pop-a__subject-001__case-001", "pop-a__subject-002__case-001"]
    assert result.n_success == 1
    assert result.n_failed == 1
    assert result.case_order == tuple(case.case_id for case in materialization.cases)


def test_materialized_case_maps_to_direct_om_case_and_fake_batch_execution():
    materialization = materialize_external_stochastic_population(_spec())
    first_case = external_population_case_to_om_case(
        materialization.cases[0],
        model_class="Demo.Model",
        variables=(OMVariableRequest(name="x", alias="x"),),
        load_cybsim=False,
        require_class_exists=False,
    )

    assert isinstance(first_case, OMExternalCaseSpec)
    assert first_case.case_id == "pop-a__subject-001__case-001"
    assert first_case.modelica_class == "Demo.Model"
    assert first_case.metadata["population_id"] == "pop-a"
    assert dict(first_case.parameter_overrides) == dict(materialization.cases[0].parameter_overrides)

    plan = ExternalStochasticExecutionPlan(
        materialization=materialization,
        backend="direct_om",
        om_model_class="Demo.Model",
        om_variables=(OMVariableRequest(name="x", alias="x"),),
        om_load_cybsim=False,
        om_require_class_exists=False,
        om_execution_policy=OMExternalExecutionPolicy(fail_fast=False),
    )
    batch = external_stochastic_plan_to_om_batch(plan)
    assert [case.case_id for case in batch.cases] == [case.case_id for case in materialization.cases]

    calls: list[str] = []

    def fake_runner(request: OMSimulationRequest) -> ExternalSimulationOutcome:
        calls.append(str(request.metadata["case_id"]))
        assert request.metadata["population_id"] == "pop-a"
        return _fake_outcome(
            str(request.metadata["case_id"]),
            backend_family="openmodelica",
            backend_name="fake-om",
        )

    result = run_external_stochastic_population(plan, om_runner=fake_runner)

    assert result.ok
    assert calls == [case.case_id for case in materialization.cases]
    assert result.outcomes[0].backend_name == "fake-om"
    assert result.outcomes[0].provenance["case_metadata"]["subject_id"] == "pop-a__subject-001"
    assert result.provenance["backend_result_type"] == "OMExternalBatchResult"


def test_stochastic_execution_plan_rejects_missing_backend_requirements():
    materialization = materialize_external_stochastic_population(_spec())

    with pytest.raises(ExternalStochasticPopulationError, match="fmu_path"):
        ExternalStochasticExecutionPlan(materialization=materialization, backend="fmu")

    with pytest.raises(ExternalStochasticPopulationError, match="om_model_class"):
        ExternalStochasticExecutionPlan(materialization=materialization, backend="direct_om")

    with pytest.raises(ExternalStochasticPopulationError, match="om_variables"):
        ExternalStochasticExecutionPlan(
            materialization=materialization,
            backend="direct_om",
            om_model_class="Demo.Model",
        )


def test_materialized_case_maps_to_single_om_request_without_execution():
    spec = ExternalStochasticPopulationSpec(
        population_id="pop-om",
        sampling=ExternalPopulationSamplingSpec(n_subjects=1, seed=5),
        random_variables=(ExternalRandomVariable("eta", "fixed", {"value": 0.2}),),
        parameter_rules=(ExternalParameterRule("k", source="eta"),),
        start_value_rules=(ExternalStartValueRule("x", kind="fixed", value=1.0),),
        start_time=0,
        stop_time=1,
        number_of_intervals=2,
    )
    case = materialize_external_stochastic_population(spec).cases[0]

    request = external_population_case_to_om_request(
        case,
        model_class="Demo.Model",
        variables=(OMVariableRequest(name="x", alias="X"),),
        load_cybsim=False,
        require_class_exists=False,
    )

    assert isinstance(request, OMSimulationRequest)
    assert request.model_class == "Demo.Model"
    assert request.number_of_intervals == 2
    assert dict(request.parameter_overrides) == {"k": 0.2}
    assert dict(request.start_value_overrides) == {"x": 1.0}
    assert request.metadata["population_id"] == "pop-om"
    assert request.label == "pop-om__subject-001__case-001"
