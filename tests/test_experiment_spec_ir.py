from __future__ import annotations

import ast
import importlib
from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from core.scenarios.experiment_specs import (
    ArmDecl,
    CohortDecl,
    DatasetDecl,
    DiagnosticSeverity,
    DoseAssignmentDecl,
    DoseAssignmentKind,
    DoseEventDecl,
    DoseEventKind,
    ExecutionDecl,
    ExperimentEngine,
    ExpressionDecl,
    ExternalBackendKind,
    ExternalExperimentDecl,
    ExternalInputTrajectoryDecl,
    ExternalModelRefDecl,
    ExternalRuntimeDecl,
    ExternalVariableDecl,
    ExperimentSpec,
    ExperimentSpecDiagnostic,
    ExperimentSpecError,
    ExperimentSpecParseError,
    ExperimentSpecValidationError,
    GridDecl,
    InitialStateDecl,
    InputOptionsDecl,
    ModelRefDecl,
    OutputDecl,
    OutputSourceKind,
    ParameterOverrideDecl,
    RegimenDecl,
    SourceLocation,
    SourceSpan,
    StudyDecl,
    TimeGridDecl,
    TimeGridKind,
    UnitContextDecl,
    VariableOutputDecl,
)

pytestmark = pytest.mark.sandbox


EXPECTED_EXPORTS = {
    "ArmDecl",
    "BinaryExpr",
    "BoundExternalInputTrajectoryOMCase",
    "CallExpr",
    "CohortDecl",
    "CovariateDecl",
    "DatasetDecl",
    "DatasetSourceKind",
    "DatasetVariableDecl",
    "DiagnosticSeverity",
    "DistributionDecl",
    "DistributionKind",
    "DoseAssignmentDecl",
    "DoseAssignmentKind",
    "DoseEventDecl",
    "DoseEventKind",
    "DynamicInputDecl",
    "DynamicInfusionDecl",
    "DynamicInputKind",
    "DynamicStateJumpDecl",
    "DynamicRunOutcome",
    "ExecutionDecl",
    "ExecutionMode",
    "ExternalBackendKind",
    "ExternalDoseSourceDecl",
    "ExternalExperimentDecl",
    "ExternalExperimentDiagnostic",
    "ExternalExperimentRunResult",
    "ExternalInputTrajectoryDecl",
    "ExternalModelRefDecl",
    "ExternalPKExportDecl",
    "ExternalRuntimeDecl",
    "ExternalVariableDecl",
    "ExperimentEngine",
    "ExperimentDatasetArtifact",
    "ExperimentMetricArtifact",
    "ExperimentSummaryArtifact",
    "ExperimentSpec",
    "ExperimentSpecDiagnostic",
    "ExperimentSpecCaseMaterializationError",
    "ExperimentSpecDatasetError",
    "ExperimentSpecDynamicExecutionError",
    "ExperimentSpecError",
    "ExperimentSpecExecutionError",
    "ExperimentSpecExpressionError",
    "ExperimentSpecExternalExecutionError",
    "ExperimentSpecIOVExecutionError",
    "ExperimentSpecLoweringError",
    "ExperimentSpecMetricError",
    "ExperimentSpecSummaryError",
    "ExperimentSpecParseError",
    "ExperimentSpecValidationError",
    "ExpressionDecl",
    "ExprNode",
    "GridDecl",
    "InitialStateDecl",
    "InputOptionsDecl",
    "IOVDistributionDecl",
    "IOVDistributionKind",
    "IOVEffectDecl",
    "IOVTransformKind",
    "MetricDecl",
    "MetricKind",
    "MetricSourceDecl",
    "MetricSourceKind",
    "ModelKind",
    "NumberExpr",
    "ExperimentRunResult",
    "LoweredDatasetSpec",
    "LoweredDatasetVariableSpec",
    "LoweredDynamicInfusionSpec",
    "LoweredDynamicInputSpec",
    "LoweredDynamicRuntimeSpec",
    "LoweredDynamicStateJumpSpec",
    "LoweredExternalDoseSourceSpec",
    "LoweredExternalExperiment",
    "LoweredExternalInputTrajectorySpec",
    "LoweredExternalModelSpec",
    "LoweredExternalPKExportSpec",
    "LoweredExternalRuntimeSpec",
    "LoweredExternalVariableSpec",
    "LoweredExperiment",
    "LoweredIOVEffectSpec",
    "LoweredMetricSpec",
    "LoweredOccasionIntervalSpec",
    "LoweredOccasionSpec",
    "LoweredOutputSpec",
    "LoweredResidualErrorSpec",
    "LoweredSummarySpec",
    "MaterializedExperimentCase",
    "MaterializedExternalInputTrajectory",
    "ModelRefDecl",
    "ModelBindingReport",
    "OccasionDecl",
    "OccasionIntervalDecl",
    "OutputDecl",
    "OutputSourceKind",
    "ParameterOverrideDecl",
    "PopulationCovariateDecl",
    "PopulationDecl",
    "PopulationMaterialization",
    "PopulationMaterializationError",
    "PopulationParameterDecl",
    "PopulationSamplingDecl",
    "PopulationSubject",
    "QuantityExpr",
    "RandomEffectDecl",
    "RegimenDecl",
    "ResidualErrorDecl",
    "ResidualErrorKind",
    "ResidualErrorTargetDecl",
    "ResolvedModelContract",
    "SourceLocation",
    "SourceSpan",
    "StudyDecl",
    "SummaryDecl",
    "SummarySourceKind",
    "SummaryStatisticKind",
    "SymbolExpr",
    "TimeGridDecl",
    "TimeGridKind",
    "ThetaDecl",
    "UnitContextDecl",
    "UnaryExpr",
    "ValidationReport",
    "VariableOutputDecl",
    "build_experiment_datasets",
    "build_experiment_dataset_artifacts",
    "build_experiment_metric_artifacts",
    "build_experiment_metrics",
    "bind_materialized_external_input_trajectory_tables_to_om_case",
    "evaluate_scalar_expr",
    "execute_dynamic_experiment",
    "expr_to_source",
    "is_executable_dataset_metric",
    "is_executable_matrix_metric",
    "is_executable_moment_metric",
    "iter_symbols",
    "parse_experiment_spec",
    "parse_experiment_spec_file",
    "parse_expr",
    "prepare_experiment",
    "prepare_external_experiment",
    "lower_experiment_spec",
    "lower_external_experiment_spec",
    "materialize_experiment_cases",
    "materialize_external_input_trajectory_tables",
    "materialize_iov_occasion_cases",
    "materialize_population",
    "raise_for_invalid_experiment_spec_model_bound",
    "raise_for_invalid_experiment_spec",
    "resolve_model_contract",
    "run_experiment_spec",
    "run_experiment_spec_file",
    "run_external_experiment_spec",
    "run_external_experiment_spec_file",
    "require_supported_iov_execution",
    "unsupported_matrix_option_names",
    "unsupported_metric_names",
    "validate_experiment_spec",
    "validate_experiment_spec_model_bound",
}

FORBIDDEN_IMPORT_ROOTS = {
    "numpy",
    "pandas",
    "pint",
    "scipy",
}

FORBIDDEN_PROJECT_IMPORT_PREFIXES = (
    "core.models_py.specs",
    "core.scenarios.datasets",
    "core.scenarios.engines",
    "core.scenarios.metrics",
    "core.scenarios.runners",
)


def _minimal_spec() -> ExperimentSpec:
    event = DoseEventDecl(
        kind=DoseEventKind.BOLUS,
        time="0 h",
        target="Ac",
        amount="100 mg",
        metadata={"route": "iv"},
    )
    regimen = RegimenDecl(name="iv", events=(event,))
    arm = ArmDecl(
        name="IV",
        regimen="iv",
        scales={"iv": "D"},
        dose_assignments=(DoseAssignmentDecl("depot", "D", DoseAssignmentKind.SET_AMOUNT),),
    )
    cohort = CohortDecl(
        name="nominal",
        overrides=(ParameterOverrideDecl("CL", "1.2 L/h"),),
        grids=(GridDecl("dose", "D", ("30 mg", "100 mg")),),
        arms=(arm,),
    )
    outputs = OutputDecl(
        variables=(
            VariableOutputDecl(
                name="Cp",
                source_kind=OutputSourceKind.OBSERVABLE,
                source_name="Cp",
                unit="mg/L",
            ),
        )
    )
    return ExperimentSpec(
        name="DoseGrid",
        version="1.0",
        model=ModelRefDecl("example.model", "make_model", "extended"),
        units=UnitContextDecl(time="h", amount="mg", input="mg/h", concentration="mg/L"),
        time=TimeGridDecl(
            kind=TimeGridKind.RANGE,
            start=0,
            end=72,
            dt=0.25,
            unit="h",
        ),
        initial=InitialStateDecl({"Ac": "0 mg"}),
        input_options=InputOptionsDecl("state_jump"),
        regimens=(regimen,),
        study=StudyDecl(cohorts=(cohort,)),
        execution=ExecutionDecl(engine=ExperimentEngine.LIN, group_by="regimen"),
        outputs=outputs,
        datasets=(DatasetDecl("long", variables=("Cp",), include_dose_events=True),),
        meta={"purpose": "test"},
        source_name="dose_grid.experimentspec",
    )


def test_diagnostics_and_exception_hierarchy() -> None:
    start = SourceLocation(line=4, column=3, source_name="study.experimentspec")
    diagnostic = ExperimentSpecDiagnostic(
        severity=DiagnosticSeverity.ERROR,
        message="Unknown state.",
        span=SourceSpan(start=start),
        section="INITIAL",
        hint="Use a state declared by the selected model variant.",
    )

    assert diagnostic.span is not None
    assert diagnostic.span.start == start
    assert issubclass(ExperimentSpecParseError, ExperimentSpecError)
    assert issubclass(ExperimentSpecValidationError, ExperimentSpecError)


def test_experiment_spec_preserves_ordered_declarations_as_tuples() -> None:
    spec = _minimal_spec()

    assert isinstance(spec.regimens, tuple)
    assert isinstance(spec.regimens[0].events, tuple)
    assert isinstance(spec.study.cohorts, tuple)
    assert isinstance(spec.study.cohorts[0].overrides, tuple)
    assert isinstance(spec.study.cohorts[0].grids, tuple)
    assert isinstance(spec.study.cohorts[0].arms, tuple)
    assert spec.study.cohorts[0].grids[0].values == ("30 mg", "100 mg")
    assert isinstance(spec.outputs.variables, tuple)
    assert isinstance(spec.datasets, tuple)


def test_ir_is_frozen_and_mapping_inputs_are_snapshotted() -> None:
    original = {"Ac": "0 mg"}
    event_source = [DoseEventDecl(DoseEventKind.BOLUS, time=0)]
    initial = InitialStateDecl(original)
    regimen = RegimenDecl("iv", event_source)  # type: ignore[arg-type]
    original["Ac"] = "10 mg"
    event_source.append(DoseEventDecl(DoseEventKind.INFUSION, time=1))

    assert initial.values["Ac"] == "0 mg"
    assert len(regimen.events) == 1
    assert isinstance(regimen.events, tuple)
    with pytest.raises(TypeError):
        initial.values["Ac"] = "20 mg"  # type: ignore[index]
    with pytest.raises(FrozenInstanceError):
        initial.missing_state_policy = "zero"  # type: ignore[misc]


def test_mutable_defaults_are_not_shared() -> None:
    first = ExperimentSpecDiagnostic(DiagnosticSeverity.INFO, "first")
    second = ExperimentSpecDiagnostic(DiagnosticSeverity.INFO, "second")
    initial_a = InitialStateDecl()
    initial_b = InitialStateDecl()
    event_a = DoseEventDecl(DoseEventKind.BOLUS, time=0)
    event_b = DoseEventDecl(DoseEventKind.BOLUS, time=0)

    assert first is not second
    assert initial_a.values is not initial_b.values
    assert event_a.metadata is not event_b.metadata


def test_external_input_trajectory_ir_is_inert_and_snapshotted() -> None:
    metadata = {"source": "parser"}
    trajectory = ExternalInputTrajectoryDecl(
        target="u_in",
        expression=ExpressionDecl(
            source="2 * time",
            referenced_names=("time",),
        ),
        kind="expression",
        sample="simulation_grid",
        interpolation="piecewise_constant",
        extrapolation="hold",
        wrapper_spec_id="combitimetable_smoke.table_signal",
        source_unit="mg/h",
        metadata=metadata,
    )
    metadata["source"] = "changed"
    experiment = ExternalExperimentDecl(
        model=ExternalModelRefDecl(
            backend=ExternalBackendKind.OPENMODELICA,
            model_class="CombiTimeTableSmoke.TableSignal",
        ),
        runtime=ExternalRuntimeDecl(),
        variables=(ExternalVariableDecl(name="y", source="y"),),
        input_trajectories=[trajectory],  # type: ignore[arg-type]
    )

    assert trajectory.metadata["source"] == "parser"
    assert trajectory.expression.source == "2 * time"
    assert trajectory.expression.referenced_names == ("time",)
    assert experiment.input_trajectories == (trajectory,)
    with pytest.raises(TypeError):
        trajectory.metadata["source"] = "mutated"  # type: ignore[index]


def test_package_exports_current_experimentspec_symbols() -> None:
    package = importlib.import_module("core.scenarios.experiment_specs")

    assert set(package.__all__) == EXPECTED_EXPORTS
    assert hasattr(package, "lower_experiment_spec")
    assert hasattr(package, "run_experiment_spec")


def test_package_exports_expression_api_without_private_parser_internals() -> None:
    package = importlib.import_module("core.scenarios.experiment_specs")

    for name in {
        "BinaryExpr",
        "CallExpr",
        "ExperimentSpecExpressionError",
        "ExprNode",
        "NumberExpr",
        "QuantityExpr",
        "SymbolExpr",
        "UnaryExpr",
        "evaluate_scalar_expr",
        "expr_to_source",
        "iter_symbols",
        "parse_expr",
    }:
        assert name in package.__all__
        assert hasattr(package, name)

    assert "_ExpressionParser" not in package.__all__
    assert "_Token" not in package.__all__


def test_experiment_spec_modules_do_not_import_runtime_or_model_spec_layers() -> None:
    package_dir = Path(__file__).parents[1] / "core" / "scenarios" / "experiment_specs"
    imported_modules: set[str] = set()

    for path in package_dir.glob("*.py"):
        if path.name == "external_execution.py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported_modules.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module is not None:
                imported_modules.add(node.module)

    assert not {name.split(".", 1)[0] for name in imported_modules} & FORBIDDEN_IMPORT_ROOTS
    assert not any(
        name.startswith(prefix)
        for name in imported_modules
        for prefix in FORBIDDEN_PROJECT_IMPORT_PREFIXES
    )
