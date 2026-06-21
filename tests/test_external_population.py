from __future__ import annotations

import builtins
import importlib
import sys
from pathlib import Path

import pytest

from core.models_mo.external_population import (
    ExternalCovariateSpec,
    ExternalEnsembleMemberSpec,
    ExternalEnsembleSpec,
    ExternalPopulationBuildError,
    ExternalPopulationBuildPolicy,
    ExternalPopulationSpec,
    ExternalReplicateSpec,
    ExternalSubjectSpec,
    external_ensemble_to_batch,
    external_ensemble_to_case_definitions,
    external_ensemble_to_cases,
    external_population_to_batch,
    external_population_to_case_definitions,
    external_population_to_cases,
)
from core.models_mo.external_runner import ExternalBatchSpec, ExternalCaseSpec
from core.models_mo.external_study import ExternalCaseDefinition

pytestmark = pytest.mark.sandbox


def _fake_fmu(tmp_path: Path, name: str = "external.fmu") -> Path:
    return tmp_path / name


def test_external_population_module_imports_without_optional_backends(monkeypatch):
    for module_name in (
        "core.models_mo",
        "core.models_mo.external_population",
        "fmpy",
        "OMPython",
    ):
        sys.modules.pop(module_name, None)

    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "fmpy" or name.startswith("fmpy."):
            raise AssertionError("external population import attempted to import FMPy")
        if name == "OMPython" or name.startswith("OMPython."):
            raise AssertionError("external population import attempted to import OMPython")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)

    importlib.import_module("core.models_mo")
    importlib.import_module("core.models_mo.external_population")


def test_ensemble_members_expand_to_case_definitions_in_order(tmp_path):
    fmu_path = _fake_fmu(tmp_path)
    ensemble = ExternalEnsembleSpec(
        ensemble_id="ens-a",
        fmu_path=fmu_path,
        start_time=0,
        stop_time=2,
        output_interval=0.5,
        parameter_overrides={"shared": 1},
        requested_outputs=("x",),
        members=(
            ExternalEnsembleMemberSpec(member_id="m1", parameter_overrides={"k": 0.1}),
            ExternalEnsembleMemberSpec(member_id="m2", parameter_overrides={"k": 0.2}),
        ),
        metadata={"ensemble_meta": "E"},
        provenance={"ensemble_source": "unit-test"},
        require_exists=False,
    )

    definitions = external_ensemble_to_case_definitions(ensemble)

    assert [definition.case_id for definition in definitions] == [
        "ens-a__m1__case-001",
        "ens-a__m2__case-002",
    ]
    assert [dict(definition.parameter_overrides)["k"] for definition in definitions] == [0.1, 0.2]
    assert all(dict(definition.parameter_overrides)["shared"] == 1 for definition in definitions)
    assert all(definition.fmu_path == fmu_path for definition in definitions)
    assert all(definition.requested_outputs == ("x",) for definition in definitions)
    assert definitions[0].metadata["source_kind"] == "ensemble"
    assert definitions[0].metadata["ensemble_id"] == "ens-a"
    assert definitions[0].metadata["member_id"] == "m1"
    assert definitions[1].provenance["source_index"] == 2


def test_population_subjects_expand_with_covariates_and_member_identity(tmp_path):
    fmu_path = _fake_fmu(tmp_path)
    population = ExternalPopulationSpec(
        population_id="pop-a",
        fmu_path=fmu_path,
        subjects=(
            ExternalSubjectSpec(
                subject_id="s1",
                member_id="member-s1",
                covariates={"age": 45},
                parameter_overrides={"theta": 1.1},
            ),
            ExternalSubjectSpec(
                subject_id="s2",
                covariates={"age": 51},
                parameter_overrides={"theta": 1.2},
            ),
        ),
        covariates=(ExternalCovariateSpec(name="age", unit="year", required=True),),
        metadata={"population_meta": "P"},
        provenance={"population_source": "unit-test"},
        require_exists=False,
    )

    definitions = external_population_to_case_definitions(population)

    assert [definition.case_id for definition in definitions] == [
        "pop-a__s1__member-s1__case-001",
        "pop-a__s2__case-002",
    ]
    assert definitions[0].metadata["source_kind"] == "population"
    assert definitions[0].metadata["population_id"] == "pop-a"
    assert definitions[0].metadata["subject_id"] == "s1"
    assert definitions[0].metadata["member_id"] == "member-s1"
    assert definitions[0].metadata["covariates"] == {"age": 45}
    assert definitions[1].metadata["covariates"] == {"age": 51}
    assert definitions[1].provenance["subject_id"] == "s2"
    assert definitions[1].provenance["member_id"] == "s2"


def test_population_and_ensemble_convert_to_cases_and_batches(tmp_path):
    fmu_path = _fake_fmu(tmp_path)
    ensemble = ExternalEnsembleSpec(
        ensemble_id="ens-batch",
        label="Ensemble Batch",
        fmu_path=fmu_path,
        members=(ExternalEnsembleMemberSpec(member_id="m1"),),
        require_exists=False,
    )
    population = ExternalPopulationSpec(
        population_id="pop-batch",
        label="Population Batch",
        fmu_path=fmu_path,
        subjects=(ExternalSubjectSpec(subject_id="s1"),),
        require_exists=False,
    )

    ensemble_cases = external_ensemble_to_cases(ensemble)
    population_cases = external_population_to_cases(population)
    ensemble_batch = external_ensemble_to_batch(ensemble)
    population_batch = external_population_to_batch(population)

    assert isinstance(ensemble_cases[0], ExternalCaseSpec)
    assert isinstance(population_cases[0], ExternalCaseSpec)
    assert ensemble_cases[0].fmu_path == fmu_path.resolve()
    assert population_cases[0].fmu_path == fmu_path.resolve()
    assert isinstance(ensemble_batch, ExternalBatchSpec)
    assert isinstance(population_batch, ExternalBatchSpec)
    assert ensemble_batch.batch_id == "ens-batch"
    assert population_batch.batch_id == "pop-batch"
    assert [case.case_id for case in ensemble_batch.cases] == ["ens-batch__m1__case-001"]
    assert [case.case_id for case in population_batch.cases] == ["pop-batch__s1__case-001"]


def test_replicates_are_deterministic_and_preserve_sample_metadata(tmp_path):
    fmu_path = _fake_fmu(tmp_path)
    ensemble = ExternalEnsembleSpec(
        ensemble_id="ens-rep",
        fmu_path=fmu_path,
        members=(
            ExternalEnsembleMemberSpec(
                member_id="m1",
                replicates=(
                    ExternalReplicateSpec(
                        replicate_id="r1",
                        sample_id="sample-a",
                        parameter_overrides={"eta": 0.1},
                        metadata={"sample_meta": "A"},
                    ),
                    ExternalReplicateSpec(
                        replicate_id="r2",
                        sample_id="sample-b",
                        parameter_overrides={"eta": 0.2},
                        metadata={"sample_meta": "B"},
                    ),
                ),
            ),
        ),
        build_policy=ExternalPopulationBuildPolicy(mode="provided_samples", seed=123),
        require_exists=False,
    )

    definitions = external_ensemble_to_case_definitions(ensemble)

    assert [definition.case_id for definition in definitions] == [
        "ens-rep__m1__r1__sample-a",
        "ens-rep__m1__r2__sample-b",
    ]
    assert [dict(definition.parameter_overrides)["eta"] for definition in definitions] == [0.1, 0.2]
    assert definitions[0].metadata["sample_meta"] == "A"
    assert definitions[0].metadata["replicate_id"] == "r1"
    assert definitions[0].metadata["sample_id"] == "sample-a"
    assert definitions[0].provenance["build_seed"] == 123
    assert definitions[0].provenance["build_policy"] == "provided_samples"


def test_merge_precedence_defaults_member_replicate_and_explicit_case(tmp_path):
    fmu_path = _fake_fmu(tmp_path)
    explicit = ExternalCaseDefinition(
        case_id="explicit-case",
        label="Explicit Case",
        parameter_overrides={"k": 0.4, "explicit_only": 4},
        start_value_overrides={"x": 4.0, "explicit_start": 4},
        backend_options={"solver": "explicit"},
        metadata={"layer": "explicit", "explicit_meta": True},
        provenance={"source": "explicit", "explicit_provenance": True},
    )
    ensemble = ExternalEnsembleSpec(
        ensemble_id="precedence",
        fmu_path=fmu_path,
        parameter_overrides={"k": 0.1, "owner_only": 1},
        start_value_overrides={"x": 1.0, "owner_start": 1},
        backend_options={"solver": "owner", "tolerance": 1e-4},
        members=(
            ExternalEnsembleMemberSpec(
                member_id="m1",
                parameter_overrides={"k": 0.2, "member_only": 2},
                start_value_overrides={"x": 2.0, "member_start": 2},
                backend_options={"solver": "member"},
                metadata={"layer": "member", "member_meta": True},
                provenance={"source": "member", "member_provenance": True},
                replicates=(
                    ExternalReplicateSpec(
                        replicate_id="r1",
                        parameter_overrides={"k": 0.3, "replicate_only": 3},
                        start_value_overrides={"x": 3.0, "replicate_start": 3},
                        backend_options={"solver": "replicate"},
                        metadata={"layer": "replicate", "replicate_meta": True},
                        provenance={"source": "replicate", "replicate_provenance": True},
                        case_overrides=explicit,
                    ),
                ),
            ),
        ),
        metadata={"layer": "owner", "owner_meta": True},
        provenance={"source": "owner", "owner_provenance": True},
        require_exists=False,
    )

    definition = external_ensemble_to_case_definitions(ensemble)[0]

    assert definition.case_id == "explicit-case"
    assert definition.label == "Explicit Case"
    assert dict(definition.parameter_overrides) == {
        "k": 0.4,
        "owner_only": 1,
        "member_only": 2,
        "replicate_only": 3,
        "explicit_only": 4,
    }
    assert dict(definition.start_value_overrides) == {
        "x": 4.0,
        "owner_start": 1,
        "member_start": 2,
        "replicate_start": 3,
        "explicit_start": 4,
    }
    assert dict(definition.backend_options) == {"solver": "explicit", "tolerance": 1e-4}
    assert definition.metadata["layer"] == "explicit"
    assert definition.metadata["owner_meta"] is True
    assert definition.metadata["member_meta"] is True
    assert definition.metadata["replicate_meta"] is True
    assert definition.metadata["explicit_meta"] is True
    assert definition.metadata["source_kind"] == "ensemble"
    assert definition.metadata["replicate_id"] == "r1"
    assert definition.provenance["source"] == "explicit"
    assert definition.provenance["source_index"] == 1


def test_population_rejects_duplicates_missing_covariates_and_malformed_replicates(tmp_path):
    fmu_path = _fake_fmu(tmp_path)
    with pytest.raises(ExternalPopulationBuildError, match="Duplicate external ensemble member"):
        ExternalEnsembleSpec(
            fmu_path=fmu_path,
            members=(
                ExternalEnsembleMemberSpec(member_id="dup"),
                ExternalEnsembleMemberSpec(member_id="dup"),
            ),
            require_exists=False,
        )

    population = ExternalPopulationSpec(
        population_id="pop-missing",
        fmu_path=fmu_path,
        subjects=(ExternalSubjectSpec(subject_id="s1"),),
        covariates=(ExternalCovariateSpec(name="age", required=True),),
        require_exists=False,
    )
    with pytest.raises(ExternalPopulationBuildError, match="Missing required covariate"):
        external_population_to_case_definitions(population)

    with pytest.raises(ExternalPopulationBuildError, match="Duplicate replicate"):
        ExternalEnsembleMemberSpec(
            member_id="m1",
            replicates=(
                ExternalReplicateSpec(replicate_id="r1"),
                ExternalReplicateSpec(replicate_id="r1"),
            ),
        )


def test_population_definitions_are_not_mutated(tmp_path):
    fmu_path = _fake_fmu(tmp_path)
    owner_parameters = {"k": 0.1}
    member_parameters = {"k": 0.2}
    replicate_parameters = {"k": 0.3}
    metadata = {"owner_meta": "owner"}
    ensemble = ExternalEnsembleSpec(
        fmu_path=fmu_path,
        parameter_overrides=owner_parameters,
        metadata=metadata,
        members=(
            ExternalEnsembleMemberSpec(
                member_id="m1",
                parameter_overrides=member_parameters,
                replicates=(ExternalReplicateSpec(replicate_id="r1", parameter_overrides=replicate_parameters),),
            ),
        ),
        require_exists=False,
    )

    owner_parameters["k"] = 99
    member_parameters["k"] = 88
    replicate_parameters["k"] = 77
    metadata["owner_meta"] = "mutated"

    definition = external_ensemble_to_case_definitions(ensemble)[0]

    assert dict(ensemble.parameter_overrides) == {"k": 0.1}
    assert dict(ensemble.members[0].parameter_overrides) == {"k": 0.2}
    assert dict(ensemble.members[0].replicates[0].parameter_overrides) == {"k": 0.3}
    assert dict(ensemble.metadata) == {"owner_meta": "owner"}
    assert dict(definition.parameter_overrides) == {"k": 0.3}
    assert definition.metadata["owner_meta"] == "owner"


def test_population_batch_creation_does_not_execute(monkeypatch, tmp_path):
    fmu_path = _fake_fmu(tmp_path)
    population = ExternalPopulationSpec(
        population_id="pop-no-run",
        fmu_path=fmu_path,
        subjects=(ExternalSubjectSpec(subject_id="s1"),),
        require_exists=False,
    )

    def forbidden(*args, **kwargs):  # pragma: no cover - should never be called
        raise AssertionError("population expansion attempted execution")

    monkeypatch.setattr("core.models_mo.external_runner.run_fmu_external_case", forbidden)

    batch = external_population_to_batch(population)

    assert isinstance(batch, ExternalBatchSpec)
    assert batch.batch_id == "pop-no-run"
    assert batch.cases[0].case_id == "pop-no-run__s1__case-001"
