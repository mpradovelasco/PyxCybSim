from __future__ import annotations

import builtins
import importlib
from pathlib import Path
import sys

import pytest

from core.models_mo.external_runner import ExternalBatchSpec, ExternalExecutionPolicy
from core.models_mo.external_study import (
    ExternalCaseDefinition,
    ExternalParameterSet,
    ExternalStartValueSet,
    ExternalStudyBuildError,
    ExternalStudyDefinition,
    external_case_definition_to_case,
    external_study_to_batch,
    external_study_to_cases,
)

pytestmark = pytest.mark.sandbox


def _fmu(tmp_path: Path, name: str = "study.fmu") -> Path:
    path = tmp_path / name
    path.write_bytes(b"placeholder")
    return path


def test_external_study_module_imports_without_optional_backends(monkeypatch):
    for module_name in (
        "core.models_mo",
        "core.models_mo.external_study",
        "fmpy",
        "OMPython",
    ):
        sys.modules.pop(module_name, None)

    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "fmpy" or name.startswith("fmpy."):
            raise AssertionError("external study import attempted to import FMPy")
        if name == "OMPython" or name.startswith("OMPython."):
            raise AssertionError("external study import attempted to import OMPython")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)

    importlib.import_module("core.models_mo")
    importlib.import_module("core.models_mo.external_study")


def test_single_case_definition_builds_external_case_spec(tmp_path):
    fmu_path = _fmu(tmp_path)
    definition = ExternalCaseDefinition(
        case_id="case-001",
        label="Case 001",
        fmu_path=fmu_path,
        start_time=0,
        stop_time=2,
        output_interval=0.5,
        parameter_overrides={"k": 0.2},
        start_value_overrides={"x": 1.0},
        requested_outputs=("x",),
        backend_options={"solver": "CVode"},
        metadata={"case_meta": "case"},
        provenance={"case_source": "unit-test"},
    )

    case = external_case_definition_to_case(definition)

    assert case.fmu_path == fmu_path.resolve()
    assert case.case_id == "case-001"
    assert case.label == "Case 001"
    assert case.start_time == 0.0
    assert case.stop_time == 2.0
    assert case.output_interval == 0.5
    assert case.requested_outputs == ("x",)
    assert dict(case.parameter_overrides) == {"k": 0.2}
    assert dict(case.start_value_overrides) == {"x": 1.0}
    assert dict(case.backend_options) == {"solver": "CVode"}
    assert dict(case.case_metadata) == {"case_meta": "case"}
    assert dict(case.provenance) == {"case_source": "unit-test"}


def test_external_study_enumerated_cases_are_deterministic(tmp_path):
    fmu_path = _fmu(tmp_path)
    study = ExternalStudyDefinition(
        study_id="study-a",
        label="Study A",
        fmu_path=fmu_path,
        start_time=0,
        stop_time=1,
        output_interval=0.25,
        requested_outputs=("x",),
        backend_options={"shared": True},
        case_definitions=(
            ExternalCaseDefinition(case_id="c1", parameter_overrides={"k": 0.1}),
            ExternalCaseDefinition(case_id="c2", parameter_overrides={"k": 0.2}),
        ),
        metadata={"study_meta": "study"},
        provenance={"study_source": "unit-test"},
        execution_policy=ExternalExecutionPolicy(fail_fast=True),
    )

    cases = external_study_to_cases(study)
    batch = external_study_to_batch(study)

    assert [case.case_id for case in cases] == ["c1", "c2"]
    assert [dict(case.parameter_overrides)["k"] for case in cases] == [0.1, 0.2]
    assert all(case.requested_outputs == ("x",) for case in cases)
    assert all(dict(case.backend_options) == {"shared": True} for case in cases)
    assert all(case.case_metadata["study_meta"] == "study" for case in cases)
    assert all(case.provenance["study_id"] == "study-a" for case in cases)

    assert isinstance(batch, ExternalBatchSpec)
    assert batch.batch_id == "study-a"
    assert batch.label == "Study A"
    assert batch.execution_policy.fail_fast is True
    assert [case.case_id for case in batch.cases] == ["c1", "c2"]


def test_parameter_and_start_value_sets_propagate_with_precedence(tmp_path):
    fmu_path = _fmu(tmp_path)
    study = ExternalStudyDefinition(
        study_id="precedence",
        fmu_path=fmu_path,
        parameter_overrides={"k": 0.05, "study_only": 1},
        start_value_overrides={"x": 0.5, "study_start": 2},
        backend_options={"solver": "shared", "tolerance": 1e-4},
        parameter_sets=(
            ExternalParameterSet(
                name="p-low",
                values={"k": 0.1, "p_only": 3},
                metadata={"parameter_meta": "low"},
                provenance={"parameter_source": "grid"},
            ),
        ),
        start_value_sets=(
            ExternalStartValueSet(
                name="s-high",
                values={"x": 1.0, "s_only": 4},
                metadata={"start_meta": "high"},
                provenance={"start_source": "grid"},
            ),
        ),
        case_definitions=(
            ExternalCaseDefinition(
                case_id="c1",
                parameter_set="p-low",
                start_value_set="s-high",
                parameter_overrides={"k": 0.2},
                start_value_overrides={"x": 2.0},
                backend_options={"solver": "case"},
                metadata={"case_meta": "case"},
                provenance={"case_source": "case"},
            ),
        ),
        metadata={"study_meta": "study"},
        provenance={"study_source": "study"},
    )

    case = external_study_to_cases(study)[0]

    assert dict(case.parameter_overrides) == {"k": 0.2, "study_only": 1, "p_only": 3}
    assert dict(case.start_value_overrides) == {"x": 2.0, "study_start": 2, "s_only": 4}
    assert dict(case.backend_options) == {"solver": "case", "tolerance": 1e-4}
    assert dict(case.case_metadata) == {
        "study_meta": "study",
        "parameter_meta": "low",
        "start_meta": "high",
        "case_meta": "case",
    }
    assert dict(case.provenance) == {
        "study_source": "study",
        "parameter_source": "grid",
        "start_source": "grid",
        "case_source": "case",
        "study_id": "precedence",
        "parameter_set": "p-low",
        "start_value_set": "s-high",
    }


def test_grid_expansion_is_cartesian_and_deterministic(tmp_path):
    fmu_path = _fmu(tmp_path)
    study = ExternalStudyDefinition(
        study_id="grid",
        fmu_path=fmu_path,
        parameter_sets=(
            ExternalParameterSet(name="p1", values={"k": 0.1}),
            ExternalParameterSet(name="p2", values={"k": 0.2}),
        ),
        start_value_sets=(
            ExternalStartValueSet(name="s1", values={"x": 1.0}),
            ExternalStartValueSet(name="s2", values={"x": 2.0}),
        ),
        requested_outputs=("x",),
        require_exists=True,
    )

    cases = external_study_to_cases(study)

    assert [case.case_id for case in cases] == [
        "grid__p1__s1",
        "grid__p1__s2",
        "grid__p2__s1",
        "grid__p2__s2",
    ]
    assert [dict(case.parameter_overrides)["k"] for case in cases] == [0.1, 0.1, 0.2, 0.2]
    assert [dict(case.start_value_overrides)["x"] for case in cases] == [1.0, 2.0, 1.0, 2.0]
    assert all(case.requested_outputs == ("x",) for case in cases)


def test_duplicate_case_ids_and_unknown_sets_raise_clear_errors(tmp_path):
    fmu_path = _fmu(tmp_path)
    duplicate_study = ExternalStudyDefinition(
        fmu_path=fmu_path,
        case_definitions=(
            ExternalCaseDefinition(case_id="dup"),
            ExternalCaseDefinition(case_id="dup"),
        ),
    )
    with pytest.raises(ExternalStudyBuildError, match="Duplicate external case id"):
        external_study_to_cases(duplicate_study)

    unknown_study = ExternalStudyDefinition(
        fmu_path=fmu_path,
        case_definitions=(ExternalCaseDefinition(case_id="c1", parameter_set="missing"),),
    )
    with pytest.raises(ExternalStudyBuildError, match="Unknown external parameter set"):
        external_study_to_cases(unknown_study)

    with pytest.raises(ExternalStudyBuildError, match="Duplicate external parameter set"):
        ExternalStudyDefinition(
            fmu_path=fmu_path,
            parameter_sets=(
                ExternalParameterSet(name="p", values={"k": 0.1}),
                ExternalParameterSet(name="p", values={"k": 0.2}),
            ),
        )


def test_invalid_inputs_raise_clear_errors(tmp_path):
    fmu_path = _fmu(tmp_path)
    with pytest.raises(ExternalStudyBuildError, match="stop_time"):
        ExternalStudyDefinition(fmu_path=fmu_path, start_time=2, stop_time=1)

    with pytest.raises(ExternalStudyBuildError, match="output_interval or output_times"):
        ExternalCaseDefinition(output_interval=0.1, output_times=(0.0, 1.0))

    with pytest.raises(ExternalStudyBuildError, match="requested_outputs"):
        ExternalStudyDefinition(fmu_path=fmu_path, requested_outputs="x")

    with pytest.raises(ExternalStudyBuildError, match="FMU path is required"):
        external_case_definition_to_case(ExternalCaseDefinition(case_id="missing-path"))


def test_external_study_definitions_are_not_mutated(tmp_path):
    fmu_path = _fmu(tmp_path)
    parameter_values = {"k": 0.1}
    case_overrides = {"k": 0.2}
    metadata = {"study_meta": "study"}
    study = ExternalStudyDefinition(
        fmu_path=fmu_path,
        parameter_sets=(ExternalParameterSet(name="p", values=parameter_values),),
        case_definitions=(
            ExternalCaseDefinition(
                case_id="c1",
                parameter_set="p",
                parameter_overrides=case_overrides,
            ),
        ),
        metadata=metadata,
    )

    parameter_values["k"] = 99
    case_overrides["k"] = 88
    metadata["study_meta"] = "mutated"
    case = external_study_to_cases(study)[0]

    assert dict(study.parameter_sets[0].values) == {"k": 0.1}
    assert dict(study.case_definitions[0].parameter_overrides) == {"k": 0.2}
    assert dict(study.metadata) == {"study_meta": "study"}
    assert dict(case.parameter_overrides) == {"k": 0.2}
    assert dict(case.case_metadata) == {"study_meta": "study"}
