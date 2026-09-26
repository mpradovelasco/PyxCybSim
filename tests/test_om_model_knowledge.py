from __future__ import annotations

import builtins
import hashlib
import importlib
import json
import os
from pathlib import Path
import sys

import pytest

from core.models_mo.om_model_knowledge import (
    BICMPK_DESCRIPTOR_ID,
    BICMPK_MODELICA_CLASS,
    BICMPK_SCALAR_DOSE_TARGET,
    BICMPK_SOURCE_DOSE_VALUE,
    BICMPK_SOURCE_PATH,
    BICMPK_SOURCE_SHA256,
    BICMPK_UNSUPPORTED_DYNAMIC_DOSE_TARGET,
    COMBITIMETABLE_SMOKE_DESCRIPTOR_ID,
    COMBITIMETABLE_SMOKE_SOURCE_SHA256,
    OMModelKnowledgeError,
    OMModelTargetCapability,
    default_om_model_knowledge_catalog,
)
from core.models_mo.om_wrapper_registry import (
    COMBITIMETABLE_SMOKE_WRAPPER_CLASS,
    COMBITIMETABLE_SMOKE_WRAPPER_SOURCE,
    COMBITIMETABLE_SMOKE_WRAPPER_SPEC_ID,
    OMWrapperRegistry,
    default_om_wrapper_registry,
)


pytestmark = pytest.mark.sandbox


def _canonical_repository_text_sha256(path: Path) -> str:
    source = path.read_text(encoding="utf-8")
    return hashlib.sha256(source.encode("utf-8")).hexdigest()


def test_om_model_knowledge_imports_without_optional_runtime_backends(monkeypatch):
    module_name = "core.models_mo.om_model_knowledge"
    sys.modules.pop(module_name, None)

    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name in {"OMPython", "fmpy", "rpy2"} or name.startswith(
            ("OMPython.", "fmpy.", "rpy2.")
        ):
            raise AssertionError(f"unexpected optional runtime import: {name}")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)

    module = importlib.import_module(module_name)

    assert module.BICMPK_MODELICA_CLASS == BICMPK_MODELICA_CLASS


def test_default_catalog_registers_initial_fixture_descriptors():
    catalog = default_om_model_knowledge_catalog()

    bicmpk = catalog.require(BICMPK_DESCRIPTOR_ID)
    table = catalog.require(COMBITIMETABLE_SMOKE_DESCRIPTOR_ID)

    assert catalog.require_modelica_class(BICMPK_MODELICA_CLASS) is bicmpk
    assert catalog.require_modelica_class(COMBITIMETABLE_SMOKE_WRAPPER_CLASS) is table
    assert bicmpk.identity.source_path == BICMPK_SOURCE_PATH
    assert table.identity.source_path == COMBITIMETABLE_SMOKE_WRAPPER_SOURCE
    assert bicmpk.identity.source_ownership == "external_cybsim_checkout"
    assert table.identity.source_ownership == "repository_source"
    assert bicmpk.metadata["source_mutation_allowed"] is False
    assert table.metadata["runtime_execution"] == "not performed by model knowledge"


def _assert_bicmpk_source(root: Path, *, explicitly_configured: bool = False):
    if not root.exists() and not explicitly_configured:
        pytest.skip(f"Optional CybSim checkout absent: {root}")
    assert (root / "package.mo").is_file(), f"Invalid CybSim checkout: {root}"
    source = root / BICMPK_SOURCE_PATH.relative_to("CybSim")
    assert source.is_file(), f"CybSim model knowledge is stale: missing {source}"
    assert hashlib.sha256(source.read_bytes()).hexdigest() == BICMPK_SOURCE_SHA256


def test_bicmpk_source_matches_configured_checkout():
    from core.models_mo.config import cybsim_root

    _assert_bicmpk_source(
        cybsim_root(), explicitly_configured=bool(os.environ.get("CYBSIM_LIB"))
    )


def test_repository_wrapper_source_is_required():
    root = Path(__file__).resolve().parents[1]
    source = root / COMBITIMETABLE_SMOKE_WRAPPER_SOURCE
    assert source.is_file(), f"Missing repository-owned wrapper: {source}"
    assert _canonical_repository_text_sha256(source) == COMBITIMETABLE_SMOKE_SOURCE_SHA256


def test_missing_optional_checkout_is_an_explicit_skip(tmp_path):
    with pytest.raises(pytest.skip.Exception, match="Optional CybSim checkout absent"):
        _assert_bicmpk_source(tmp_path / "absent")


def test_missing_explicit_checkout_is_a_failure(tmp_path):
    with pytest.raises(AssertionError, match="Invalid CybSim checkout"):
        _assert_bicmpk_source(tmp_path / "absent", explicitly_configured=True)


def test_present_checkout_with_missing_model_is_a_failure(tmp_path):
    (tmp_path / "package.mo").write_text("package CybSim end CybSim;")
    with pytest.raises(AssertionError, match="model knowledge is stale"):
        _assert_bicmpk_source(tmp_path)


def test_present_checkout_with_changed_model_is_a_failure(tmp_path):
    (tmp_path / "package.mo").write_text("package CybSim end CybSim;")
    source = tmp_path / BICMPK_SOURCE_PATH.relative_to("CybSim")
    source.parent.mkdir(parents=True)
    source.write_text("// changed external source", encoding="utf-8")
    with pytest.raises(AssertionError):
        _assert_bicmpk_source(tmp_path)


def test_bicmpk_descriptor_records_source_backed_dose_knowledge():
    bicmpk = default_om_model_knowledge_catalog().require_modelica_class(
        BICMPK_MODELICA_CLASS
    )

    dose_value = bicmpk.variable(BICMPK_SOURCE_DOSE_VALUE)
    scalar_target = bicmpk.capability_for_target(BICMPK_SCALAR_DOSE_TARGET)
    source_value = bicmpk.capability_for_target(BICMPK_SOURCE_DOSE_VALUE)

    assert dose_value is not None
    assert dose_value.unit == "mg"
    assert dose_value.unit_source == "cybsim_source"
    assert scalar_target is not None
    assert scalar_target.capability_kind == "scalar_parameter_override"
    assert scalar_target.binding_family == "direct_scalar_override"
    assert scalar_target.runtime_ready is True
    assert scalar_target.is_runtime_binding_capability is True
    assert source_value is not None
    assert source_value.capability_kind == "source_observed_value"
    assert source_value.runtime_ready is False
    assert source_value.is_runtime_binding_capability is False
    assert "IVadm" in source_value.metadata["modelica_use"]


def test_bicmpk_unsupported_and_unknown_targets_are_diagnostics_only():
    bicmpk = default_om_model_knowledge_catalog().require_modelica_class(
        BICMPK_MODELICA_CLASS
    )

    unsupported = bicmpk.diagnose_target(BICMPK_UNSUPPORTED_DYNAMIC_DOSE_TARGET)
    unknown = bicmpk.diagnose_target("desk.Unknown.oV")

    assert unsupported is not None
    assert unsupported.confidence == "unsupported_observed"
    assert "desk.Dose.m" in unsupported.diagnostic
    assert unknown is not None
    assert unknown.confidence == "unknown"
    assert "not described" in unknown.diagnostic


def test_combitimetable_descriptor_references_default_wrapper_registry():
    catalog = default_om_model_knowledge_catalog()
    table = catalog.require_modelica_class(COMBITIMETABLE_SMOKE_WRAPPER_CLASS)
    capability = table.capability_for_target("table.y[1]")

    assert capability is not None
    assert capability.capability_kind == "explicit_table_file_wrapper"
    assert capability.wrapper_spec_id == COMBITIMETABLE_SMOKE_WRAPPER_SPEC_ID
    assert capability.binding_family == "explicit_wrapper"
    assert capability.runtime_ready is True
    assert capability.metadata["file_parameter_name"] == "inputFileName"
    assert capability.metadata["columns"] == [2]
    assert table.wrapper_capabilities[0].wrapper_class == (
        COMBITIMETABLE_SMOKE_WRAPPER_CLASS
    )
    assert catalog.validate_wrapper_registry_consistency(
        default_om_wrapper_registry()
    ) == ()


def test_wrapper_registry_consistency_reports_missing_wrapper_specs():
    catalog = default_om_model_knowledge_catalog()

    diagnostics = catalog.validate_wrapper_registry_consistency(OMWrapperRegistry({}))

    assert len(diagnostics) == 2
    assert all(COMBITIMETABLE_SMOKE_WRAPPER_SPEC_ID in item for item in diagnostics)


def test_catalog_metadata_is_json_like_and_preserves_evidence_boundaries():
    metadata = default_om_model_knowledge_catalog().to_metadata()

    text = json.dumps(metadata, sort_keys=True)

    assert BICMPK_DESCRIPTOR_ID in metadata["descriptors"]
    assert COMBITIMETABLE_SMOKE_DESCRIPTOR_ID in metadata["descriptors"]
    assert "cybsim_source" in text
    assert "wrapper_registry" in text
    assert "runtime_execution" in text


def test_generated_wrapper_candidate_is_not_a_runtime_binding_capability():
    candidate = OMModelTargetCapability(
        target="generated.y",
        capability_kind="reviewed_generated_wrapper_candidate",
        binding_family="future_reviewed_generated_wrapper",
        generated_wrapper_eligible=True,
    )

    assert candidate.generated_wrapper_eligible is True
    assert candidate.runtime_ready is None
    assert candidate.is_runtime_binding_capability is False

    with pytest.raises(OMModelKnowledgeError, match="must not be runtime-ready"):
        OMModelTargetCapability(
            target="generated.y",
            capability_kind="reviewed_generated_wrapper_candidate",
            binding_family="future_reviewed_generated_wrapper",
            runtime_ready=True,
            generated_wrapper_eligible=True,
        )
