from __future__ import annotations

import builtins
import importlib
import sys
from pathlib import Path

import pytest

from core.models_mo.external_adapter import (
    ExternalDiagnostic,
    ExternalModelRef,
    ExternalSimulationOutcome,
    ExternalSimulationSpec,
    ExternalVariableRef,
)
from core.models_mo.external_dataset_bridge import (
    ExternalDatasetBridgeError,
    ExternalDatasetBridgeSpec,
    ExternalIdentityBridgeSpec,
    ExternalTimeBridgeSpec,
    ExternalVariableBridgeSpec,
    external_batch_failures_to_diagnostics_dataframe,
    external_batch_to_bridged_dataset_artifact,
    external_batch_to_bridged_long_dataframe,
    external_batch_to_bridged_wide_dataframe,
    external_outcome_to_bridged_long_dataframe,
    external_outcome_to_bridged_wide_dataframe,
    external_outcomes_to_bridged_dataset_artifact,
    external_outcomes_to_bridged_long_dataframe,
    external_outcomes_to_bridged_wide_dataframe,
)
from core.models_mo.external_runner import (
    ExternalBatchResult,
    ExternalBatchSpec,
    ExternalCaseSpec,
    ExternalFailedCase,
)

pytestmark = pytest.mark.sandbox


def _outcome(
    *,
    case_id: str = "case-001",
    arm: str = "A",
    t: tuple[float, ...] = (0.0, 0.5, 1.0),
    x_unit: str | None = "mol",
    scale: float = 1.0,
) -> ExternalSimulationOutcome:
    fmu_path = Path(f"{case_id}.fmu")
    model = ExternalModelRef(
        name="Bridge.Model",
        backend_family="fmu",
        artifact_path=fmu_path,
        provenance={"model_source": "synthetic"},
    )
    spec = ExternalSimulationSpec(
        model=model,
        start_time=0.0,
        stop_time=1.0,
        requested_outputs=("x", "y"),
        provenance={
            "case_id": case_id,
            "case_metadata": {"ID": case_id, "arm": arm, "cohort": "C1"},
        },
    )
    return ExternalSimulationOutcome(
        t=t,
        values={
            "x": tuple((1.0 - idx * 0.2) * scale for idx, _ in enumerate(t)),
            "y": tuple((2.0 + idx) * scale for idx, _ in enumerate(t)),
        },
        variables=(
            ExternalVariableRef(
                external_name="x",
                name="x",
                role="output",
                unit=x_unit,
                description="synthetic amount",
            ),
            ExternalVariableRef(
                external_name="y",
                name="y",
                role="output",
                unit="mV",
                description="sensor signal",
            ),
        ),
        model=model,
        backend_name="fake",
        diagnostics=(ExternalDiagnostic(message="ok", severity="info", backend="fake"),),
        provenance={"spec": dict(spec.provenance), "backend": "fake"},
        spec=spec,
    )


def _bridge_spec(
    *variables: ExternalVariableBridgeSpec,
    id_from_metadata: str | None = "ID",
    allow_case_idx_fallback: bool = False,
    metadata_columns: tuple[str, ...] = ("arm",),
    required_metadata_columns: tuple[str, ...] = (),
    failure_policy: str = "exclude",
) -> ExternalDatasetBridgeSpec:
    return ExternalDatasetBridgeSpec(
        variables=variables
        or (
            ExternalVariableBridgeSpec(
                external_name="x",
                target_name="CENTRAL",
                role="observable",
                source_unit="mol",
                target_unit="mol",
                label="Central amount",
                description="Mapped central-like external variable",
            ),
        ),
        identity=ExternalIdentityBridgeSpec(
            id_from_metadata=id_from_metadata,
            allow_case_idx_fallback=allow_case_idx_fallback,
        ),
        metadata_columns=metadata_columns,
        required_metadata_columns=required_metadata_columns,
        failure_policy=failure_policy,  # type: ignore[arg-type]
        provenance={"bridge": "unit-test"},
    )


def test_external_dataset_bridge_imports_without_optional_backends(monkeypatch):
    for module_name in (
        "core.models_mo",
        "core.models_mo.external_dataset_bridge",
        "core.scenarios",
        "fmpy",
        "OMPython",
    ):
        sys.modules.pop(module_name, None)

    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "fmpy" or name.startswith("fmpy."):
            raise AssertionError("dataset bridge import attempted to import FMPy")
        if name == "OMPython" or name.startswith("OMPython."):
            raise AssertionError("dataset bridge import attempted to import OMPython")
        if name == "core.scenarios" or name.startswith("core.scenarios."):
            raise AssertionError("dataset bridge import attempted to import core.scenarios")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)

    importlib.import_module("core.models_mo")
    importlib.import_module("core.models_mo.external_dataset_bridge")


def test_single_outcome_to_bridged_long_dataframe_preserves_explicit_mapping():
    df = external_outcome_to_bridged_long_dataframe(_outcome(), _bridge_spec())

    assert list(df.columns) == [
        "CASE_IDX",
        "ID",
        "TIME",
        "VAR",
        "VALUE",
        "UNIT",
        "LABEL",
        "ROLE",
        "DESCRIPTION",
        "arm",
    ]
    assert df.shape == (3, 10)
    assert df["CASE_IDX"].tolist() == [0, 0, 0]
    assert df["ID"].tolist() == ["case-001", "case-001", "case-001"]
    assert df["TIME"].tolist() == [0.0, 0.5, 1.0]
    assert df["VAR"].tolist() == ["CENTRAL", "CENTRAL", "CENTRAL"]
    assert df["VALUE"].tolist() == [1.0, 0.8, 0.6]
    assert df["UNIT"].tolist() == ["mol", "mol", "mol"]
    assert df["LABEL"].unique().tolist() == ["Central amount"]
    assert df["ROLE"].unique().tolist() == ["observable"]
    assert df["arm"].unique().tolist() == ["A"]


def test_multiple_outcomes_are_bridged_in_deterministic_order():
    spec = _bridge_spec(
        ExternalVariableBridgeSpec(external_name="y", target_name="SENSOR", role="signal", label="Sensor"),
        ExternalVariableBridgeSpec(external_name="x", target_name="CENTRAL", role="observable", source_unit="mol"),
    )
    outcomes = (_outcome(case_id="case-001", arm="A"), _outcome(case_id="case-002", arm="B", scale=2.0))

    df = external_outcomes_to_bridged_long_dataframe(outcomes, spec)

    assert df["CASE_IDX"].tolist()[:6] == [0, 0, 0, 0, 0, 0]
    assert df["CASE_IDX"].tolist()[6:] == [1, 1, 1, 1, 1, 1]
    assert df["ID"].tolist()[0] == "case-001"
    assert df["ID"].tolist()[-1] == "case-002"
    assert df["VAR"].tolist()[:6] == ["SENSOR", "SENSOR", "SENSOR", "CENTRAL", "CENTRAL", "CENTRAL"]
    assert df.loc[(df["ID"] == "case-002") & (df["VAR"] == "CENTRAL"), "VALUE"].tolist() == [2.0, 1.6, 1.2]


def test_external_batch_result_successes_bridge_without_scenario_conversion(tmp_path):
    fmu_path = tmp_path / "case.fmu"
    fmu_path.write_bytes(b"placeholder")
    case = ExternalCaseSpec(fmu_path=fmu_path, case_id="case-001", require_exists=True)
    batch = ExternalBatchResult(
        batch=ExternalBatchSpec(cases=(case,), batch_id="batch-001"),
        outcomes=(_outcome(),),
        failures=(),
    )

    df = external_batch_to_bridged_long_dataframe(batch, _bridge_spec())

    assert df["ID"].unique().tolist() == ["case-001"]
    assert "FailedCase" not in repr(batch.failures)


def test_external_batch_failures_are_external_and_policy_controlled(tmp_path):
    fmu_path = tmp_path / "case.fmu"
    fmu_path.write_bytes(b"placeholder")
    case = ExternalCaseSpec(fmu_path=fmu_path, case_id="bad", require_exists=True)
    failure = ExternalFailedCase(
        case_index=0,
        case_id="bad",
        case=case,
        exception_type="RuntimeError",
        error_message="boom",
    )
    batch = ExternalBatchResult(
        batch=ExternalBatchSpec(cases=(case,), batch_id="batch-failed"),
        outcomes=(_outcome(),),
        failures=(failure,),
    )

    df = external_batch_to_bridged_long_dataframe(batch, _bridge_spec(failure_policy="exclude"))
    assert df.shape[0] == 3

    with pytest.raises(ExternalDatasetBridgeError, match="failed case"):
        external_batch_to_bridged_long_dataframe(batch, _bridge_spec(failure_policy="error"))


def test_unmapped_variables_are_not_implicitly_included_and_empty_mapping_is_rejected():
    df = external_outcome_to_bridged_long_dataframe(_outcome(), _bridge_spec())

    assert df["VAR"].unique().tolist() == ["CENTRAL"]
    assert "y" not in df["VAR"].tolist()

    with pytest.raises(ExternalDatasetBridgeError, match="At least one explicit variable"):
        ExternalDatasetBridgeSpec(variables=())


def test_missing_required_variable_duplicate_targets_and_optional_missing_variable():
    with pytest.raises(ExternalDatasetBridgeError, match="Missing required external variable"):
        external_outcome_to_bridged_long_dataframe(
            _outcome(),
            _bridge_spec(ExternalVariableBridgeSpec(external_name="missing", target_name="MISSING", role="signal")),
        )

    with pytest.raises(ExternalDatasetBridgeError, match="Duplicate target variable"):
        ExternalDatasetBridgeSpec(
            variables=(
                ExternalVariableBridgeSpec(external_name="x", target_name="A", role="signal"),
                ExternalVariableBridgeSpec(external_name="y", target_name="A", role="signal"),
            )
        )

    df = external_outcome_to_bridged_long_dataframe(
        _outcome(),
        _bridge_spec(
            ExternalVariableBridgeSpec(
                external_name="missing",
                target_name="MISSING",
                role="signal",
                required=False,
            )
        ),
    )
    assert df.empty


def test_time_validation_rejects_missing_non_finite_and_non_monotone_time_vectors():
    with pytest.raises(ExternalDatasetBridgeError, match="missing a time vector"):
        external_outcome_to_bridged_long_dataframe(_outcome(t=()), _bridge_spec())

    with pytest.raises(ExternalDatasetBridgeError, match="non-finite"):
        external_outcome_to_bridged_long_dataframe(_outcome(t=(0.0, float("nan"))), _bridge_spec())

    with pytest.raises(ExternalDatasetBridgeError, match="non-decreasing"):
        external_outcome_to_bridged_long_dataframe(_outcome(t=(0.0, 1.0, 0.5)), _bridge_spec())

    repeated = external_outcome_to_bridged_long_dataframe(_outcome(t=(0.0, 0.0, 1.0)), _bridge_spec())
    assert repeated["TIME"].tolist() == [0.0, 0.0, 1.0]

    with pytest.raises(ExternalDatasetBridgeError, match="repeated times"):
        external_outcome_to_bridged_long_dataframe(
            _outcome(t=(0.0, 0.0, 1.0)),
            ExternalDatasetBridgeSpec(
                variables=_bridge_spec().variables,
                time=ExternalTimeBridgeSpec(allow_repeated_times=False),
                identity=ExternalIdentityBridgeSpec(id_from_metadata="ID"),
            ),
        )


def test_identity_from_metadata_case_idx_fallback_and_missing_identity_rejection():
    df = external_outcome_to_bridged_long_dataframe(_outcome(), _bridge_spec(id_from_metadata="ID"))
    assert df["ID"].unique().tolist() == ["case-001"]

    fallback = external_outcome_to_bridged_long_dataframe(
        _outcome(),
        _bridge_spec(id_from_metadata=None, allow_case_idx_fallback=True),
        case_idx=7,
    )
    assert fallback["ID"].unique().tolist() == [7]

    with pytest.raises(ExternalDatasetBridgeError, match="Missing bridged case identity"):
        external_outcome_to_bridged_long_dataframe(_outcome(), _bridge_spec(id_from_metadata=None))


def test_unit_preservation_exact_match_and_unsafe_conversion_rejection():
    preserved = external_outcome_to_bridged_long_dataframe(
        _outcome(),
        _bridge_spec(ExternalVariableBridgeSpec(external_name="x", target_name="X", role="signal")),
    )
    assert preserved["UNIT"].unique().tolist() == ["mol"]

    exact = external_outcome_to_bridged_long_dataframe(
        _outcome(),
        _bridge_spec(
            ExternalVariableBridgeSpec(
                external_name="x",
                target_name="X",
                role="signal",
                source_unit="mol",
                target_unit="mol",
                unit_policy="require_exact",
            )
        ),
    )
    assert exact["UNIT"].unique().tolist() == ["mol"]

    with pytest.raises(ExternalDatasetBridgeError, match="expected 'kg'"):
        external_outcome_to_bridged_long_dataframe(
            _outcome(),
            _bridge_spec(
                ExternalVariableBridgeSpec(
                    external_name="x",
                    target_name="X",
                    role="signal",
                    source_unit="kg",
                    unit_policy="require_exact",
                )
            ),
        )

    converted = external_outcome_to_bridged_long_dataframe(
        _outcome(),
        _bridge_spec(
            ExternalVariableBridgeSpec(
                external_name="x",
                target_name="X_NMOL",
                role="signal",
                source_unit="mol",
                target_unit="nmol",
                unit_policy="convert",
            )
        ),
    )
    assert converted["UNIT"].unique().tolist() == ["nmol"]
    assert converted["VALUE"].tolist() == pytest.approx([1e9, 8e8, 6e8])

    with pytest.raises(ExternalDatasetBridgeError, match="Cannot convert"):
        external_outcome_to_bridged_long_dataframe(
            _outcome(),
            _bridge_spec(
                ExternalVariableBridgeSpec(
                    external_name="x",
                    target_name="X",
                    role="signal",
                    source_unit="mol",
                    target_unit="kg",
                )
            ),
        )

    with pytest.raises(ExternalDatasetBridgeError, match="unknown source unit"):
        external_outcome_to_bridged_long_dataframe(
            _outcome(x_unit=None),
            _bridge_spec(
                ExternalVariableBridgeSpec(
                    external_name="x",
                    target_name="X",
                    role="signal",
                    unit_policy="require_exact",
                )
            ),
        )

    with pytest.raises(ExternalDatasetBridgeError, match="requires target_unit"):
        external_outcome_to_bridged_long_dataframe(
            _outcome(),
            _bridge_spec(
                ExternalVariableBridgeSpec(
                    external_name="x",
                    target_name="X",
                    role="signal",
                    unit_policy="convert",
                )
            ),
        )


def test_bridged_wide_dataframe_single_and_multiple_outcomes_are_deterministic():
    spec = _bridge_spec(
        ExternalVariableBridgeSpec(
            external_name="x",
            target_name="CENTRAL",
            role="observable",
            source_unit="mol",
            target_unit="nmol",
            unit_policy="convert",
        ),
        ExternalVariableBridgeSpec(external_name="y", target_name="SENSOR", role="signal"),
        metadata_columns=("arm",),
    )

    single = external_outcome_to_bridged_wide_dataframe(_outcome(), spec)
    assert list(single.columns) == [
        "CASE_IDX",
        "ID",
        "TIME",
        "CENTRAL",
        "CENTRAL_UNIT",
        "SENSOR",
        "SENSOR_UNIT",
        "arm",
    ]
    assert single["CENTRAL"].tolist() == pytest.approx([1e9, 8e8, 6e8])
    assert single["CENTRAL_UNIT"].unique().tolist() == ["nmol"]
    assert single["SENSOR_UNIT"].unique().tolist() == ["mV"]

    multiple = external_outcomes_to_bridged_wide_dataframe(
        (_outcome(case_id="case-001", arm="A"), _outcome(case_id="case-002", arm="B", scale=2.0)),
        spec,
    )
    assert multiple["CASE_IDX"].tolist() == [0, 0, 0, 1, 1, 1]
    assert multiple["ID"].tolist() == [
        "case-001",
        "case-001",
        "case-001",
        "case-002",
        "case-002",
        "case-002",
    ]
    assert multiple.loc[multiple["ID"] == "case-002", "CENTRAL"].tolist() == pytest.approx([2e9, 1.6e9, 1.2e9])

    without_units = external_outcome_to_bridged_wide_dataframe(_outcome(), spec, include_units=False)
    assert list(without_units.columns) == ["CASE_IDX", "ID", "TIME", "CENTRAL", "SENSOR", "arm"]


def test_batch_wide_dataframe_and_failure_diagnostics_are_external(tmp_path):
    fmu_path = tmp_path / "case.fmu"
    fmu_path.write_bytes(b"placeholder")
    ok_case = ExternalCaseSpec(fmu_path=fmu_path, case_id="ok", require_exists=True)
    bad_case = ExternalCaseSpec(
        fmu_path=fmu_path,
        case_id="bad",
        case_metadata={"arm": "B", "ID": "bad-id"},
        backend_options={"backend": "fake"},
        require_exists=True,
    )
    failure = ExternalFailedCase(
        case_index=1,
        case_id="bad",
        case=bad_case,
        exception_type="RuntimeError",
        error_message="boom",
        metadata={"cohort": "C2"},
        provenance={"source": "failure-test"},
    )
    batch = ExternalBatchResult(
        batch=ExternalBatchSpec(cases=(ok_case, bad_case), batch_id="batch-diagnostics"),
        outcomes=(_outcome(case_id="ok", arm="A"),),
        failures=(failure,),
    )
    spec = _bridge_spec(metadata_columns=("arm",), failure_policy="diagnostics")

    wide = external_batch_to_bridged_wide_dataframe(batch, spec)
    failures = external_batch_failures_to_diagnostics_dataframe(batch, spec)
    artifact = external_batch_to_bridged_dataset_artifact(batch, spec)

    assert wide["ID"].unique().tolist() == ["ok"]
    assert list(failures.columns) == [
        "CASE_IDX",
        "ID",
        "ERROR_TYPE",
        "ERROR_MESSAGE",
        "MODEL",
        "BACKEND",
        "arm",
    ]
    assert failures.iloc[0]["ID"] == "bad-id"
    assert failures.iloc[0]["ERROR_TYPE"] == "RuntimeError"
    assert failures.iloc[0]["BACKEND"] == "fake"
    assert artifact.long_dataframe.shape[0] == 3
    assert artifact.wide_dataframe is not None
    assert artifact.failures_dataframe is not None
    assert artifact.failures_dataframe.iloc[0]["ERROR_MESSAGE"] == "boom"
    assert artifact.failure_count == 1
    assert artifact.metadata["failure_policy"] == "diagnostics"
    assert "FailedCase" not in repr(artifact.failures_dataframe)


def test_metadata_columns_are_explicit_required_and_reserved_names_rejected():
    spec = _bridge_spec(metadata_columns=("arm", "cohort"), required_metadata_columns=("cohort",))
    df = external_outcome_to_bridged_long_dataframe(_outcome(), spec)

    assert df["arm"].unique().tolist() == ["A"]
    assert df["cohort"].unique().tolist() == ["C1"]

    with pytest.raises(ExternalDatasetBridgeError, match="Missing required metadata"):
        external_outcome_to_bridged_long_dataframe(
            _outcome(),
            _bridge_spec(required_metadata_columns=("missing_meta",)),
        )

    with pytest.raises(ExternalDatasetBridgeError, match="reserved bridged dataset columns"):
        ExternalDatasetBridgeSpec(
            variables=_bridge_spec().variables,
            metadata_columns=("TIME",),
        )


def test_artifact_wrapper_preserves_diagnostics_without_reconstructing_scenario_results():
    artifact = external_outcomes_to_bridged_dataset_artifact((_outcome(),), _bridge_spec())

    assert artifact.long_dataframe.shape[0] == 3
    assert artifact.outcome_count == 1
    assert artifact.failure_count == 0
    assert artifact.diagnostics[0].message == "ok"
    assert artifact.provenance["bridge"] == "unit-test"
    assert "RunOutcome" not in repr(artifact)
