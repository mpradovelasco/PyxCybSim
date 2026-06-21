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
from core.models_mo.external_datasets import (
    ExternalDatasetError,
    external_outcome_to_long_dataframe,
    external_outcome_to_wide_dataframe,
    external_outcomes_to_long_dataframe,
    external_outcomes_to_wide_dataframe,
)

pytestmark = pytest.mark.sandbox


def _outcome(
    *,
    case_id: str = "case-001",
    arm: str = "A",
    model_name: str = "Demo.Model",
    scale: float = 1.0,
) -> ExternalSimulationOutcome:
    fmu_path = Path(f"{case_id}.fmu")
    model = ExternalModelRef(
        name=model_name,
        backend_family="fmu",
        artifact_path=fmu_path,
        provenance={"model_source": "synthetic"},
    )
    spec = ExternalSimulationSpec(
        model=model,
        start_time=0.0,
        stop_time=1.0,
        requested_outputs=("x", "k"),
        backend_name="fake-fmpy",
        provenance={
            "case_id": case_id,
            "case_metadata": {"arm": arm, "cohort": "C1"},
            "case_source": "unit-test",
        },
    )
    return ExternalSimulationOutcome(
        t=(0.0, 0.5, 1.0),
        values={
            "x": (1.0 * scale, 0.8 * scale, 0.6 * scale),
            "k": (0.1, 0.1, 0.1),
        },
        variables=(
            ExternalVariableRef(
                external_name="x",
                name="x",
                role="output",
                unit="mol",
                description="amount",
            ),
            ExternalVariableRef(
                external_name="k",
                name="k",
                role="parameter",
                unit="1/s",
                description="rate constant",
            ),
        ),
        model=model,
        backend_name="fake-fmpy",
        diagnostics=(
            ExternalDiagnostic(message="synthetic warning", severity="warning", backend="fake"),
        ),
        provenance={
            "backend": "fake-fmpy",
            "fmu_path": str(fmu_path),
            "spec": dict(spec.provenance),
        },
        spec=spec,
    )


def test_external_dataset_module_imports_without_optional_backends(monkeypatch):
    for module_name in (
        "core.models_mo",
        "core.models_mo.external_datasets",
        "fmpy",
        "OMPython",
    ):
        sys.modules.pop(module_name, None)

    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "fmpy" or name.startswith("fmpy."):
            raise AssertionError("dataset helper import attempted to import FMPy")
        if name == "OMPython" or name.startswith("OMPython."):
            raise AssertionError("dataset helper import attempted to import OMPython")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)

    importlib.import_module("core.models_mo")
    importlib.import_module("core.models_mo.external_datasets")


def test_external_outcome_to_long_dataframe_preserves_values_and_metadata():
    df = external_outcome_to_long_dataframe(
        _outcome(),
        case_metadata=("arm",),
    )

    assert list(df.columns) == [
        "CASE_IDX",
        "ID",
        "TIME",
        "VAR",
        "VALUE",
        "UNIT",
        "ROLE",
        "DESCRIPTION",
        "BACKEND",
        "MODEL",
        "arm",
    ]
    assert df.shape == (6, 11)
    assert df["ID"].unique().tolist() == ["case-001"]
    assert df["VAR"].tolist() == ["x", "x", "x", "k", "k", "k"]
    assert df.loc[df["VAR"] == "x", "VALUE"].tolist() == [1.0, 0.8, 0.6]
    assert df.loc[df["VAR"] == "x", "UNIT"].unique().tolist() == ["mol"]
    assert df.loc[df["VAR"] == "k", "ROLE"].unique().tolist() == ["parameter"]
    assert df["arm"].unique().tolist() == ["A"]


def test_external_outcome_to_wide_dataframe_preserves_values_and_units():
    df = external_outcome_to_wide_dataframe(
        _outcome(),
        case_metadata=("arm",),
        include_units=True,
    )

    assert list(df.columns) == [
        "CASE_IDX",
        "ID",
        "TIME",
        "BACKEND",
        "MODEL",
        "x",
        "x_UNIT",
        "k",
        "k_UNIT",
        "arm",
    ]
    assert df.shape == (3, 10)
    assert df["TIME"].tolist() == [0.0, 0.5, 1.0]
    assert df["x"].tolist() == [1.0, 0.8, 0.6]
    assert df["x_UNIT"].unique().tolist() == ["mol"]
    assert df["k_UNIT"].unique().tolist() == ["1/s"]


def test_multiple_outcomes_combine_deterministically():
    outcomes = (_outcome(case_id="case-001", arm="A"), _outcome(case_id="case-002", arm="B", scale=2.0))

    long_df = external_outcomes_to_long_dataframe(outcomes, variables=("k", "x"), case_metadata=("arm",))
    wide_df = external_outcomes_to_wide_dataframe(outcomes, variables=("x",), case_metadata=("arm",))

    assert long_df["CASE_IDX"].tolist()[:6] == [0, 0, 0, 0, 0, 0]
    assert long_df["CASE_IDX"].tolist()[6:] == [1, 1, 1, 1, 1, 1]
    assert long_df["VAR"].tolist()[:6] == ["k", "k", "k", "x", "x", "x"]
    assert wide_df["ID"].tolist() == ["case-001", "case-001", "case-001", "case-002", "case-002", "case-002"]
    assert wide_df["x"].tolist() == [1.0, 0.8, 0.6, 2.0, 1.6, 1.2]


def test_variable_filtering_preserves_requested_order_and_aliases():
    outcome = _outcome()
    requested = (
        ExternalVariableRef(external_name="x", name="CENTRAL_AMOUNT", role="state", unit="mol"),
        "k",
    )

    df = external_outcome_to_long_dataframe(outcome, variables=requested)

    assert df["VAR"].tolist() == ["x", "x", "x", "k", "k", "k"]


def test_missing_variable_and_empty_selection_are_explicit():
    with pytest.raises(ExternalDatasetError, match="Missing external outcome variable"):
        external_outcome_to_long_dataframe(_outcome(), variables=("missing",))

    empty = external_outcome_to_long_dataframe(_outcome(), variables=())
    assert empty.empty
    assert list(empty.columns)[:5] == ["CASE_IDX", "ID", "TIME", "VAR", "VALUE"]


def test_provenance_and_diagnostics_are_preserved_when_requested():
    df = external_outcome_to_long_dataframe(
        _outcome(),
        variables=("x",),
        case_metadata=True,
        include_provenance=True,
        include_diagnostics=True,
    )

    assert "arm" in df.columns
    assert "cohort" in df.columns
    assert df.loc[0, "PROVENANCE"]["spec"]["case_id"] == "case-001"
    assert df.loc[0, "MODEL_PROVENANCE"] == {"model_source": "synthetic"}
    assert df.loc[0, "DIAGNOSTICS"][0]["message"] == "synthetic warning"


def test_case_ids_override_and_case_id_length_validation():
    outcomes = (_outcome(case_id="case-001"), _outcome(case_id="case-002"))

    df = external_outcomes_to_wide_dataframe(outcomes, variables=("x",), case_ids=("A", "B"))

    assert df["ID"].tolist() == ["A", "A", "A", "B", "B", "B"]

    with pytest.raises(ExternalDatasetError, match="case_ids length"):
        external_outcomes_to_long_dataframe(outcomes, case_ids=("only-one",))


def test_inconsistent_trajectory_lengths_raise_clear_error():
    outcome = _outcome()
    object.__setattr__(outcome, "values", {"x": (1.0,), "k": (0.1, 0.1, 0.1)})

    with pytest.raises(ExternalDatasetError, match="expected 3"):
        external_outcome_to_long_dataframe(outcome)


def test_case_metadata_cannot_clobber_reserved_columns():
    outcome = _outcome()
    bad_spec_provenance = dict(outcome.provenance["spec"])
    bad_spec_provenance["case_metadata"] = {"TIME": "not-time"}
    object.__setattr__(
        outcome,
        "provenance",
        {**dict(outcome.provenance), "spec": bad_spec_provenance},
    )

    with pytest.raises(ExternalDatasetError, match="reserved external dataset columns"):
        external_outcome_to_long_dataframe(outcome, case_metadata=True)
