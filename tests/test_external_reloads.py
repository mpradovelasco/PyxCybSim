from __future__ import annotations

import builtins
import importlib
import json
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
from core.models_mo.external_exports import (
    ExternalLoadedExport,
    ExternalReloadError,
    export_external_outcomes,
    load_external_export,
    load_external_export_manifest,
    load_external_export_tables,
    validate_external_export,
)

pytestmark = pytest.mark.sandbox


def _outcome(
    *,
    case_id: str = "case-001",
    arm: str = "A",
    scale: float = 1.0,
) -> ExternalSimulationOutcome:
    fmu_path = Path(f"{case_id}.fmu")
    model = ExternalModelRef(
        name="Demo.Model",
        backend_family="fmu",
        artifact_path=fmu_path,
        provenance={"model_source": "synthetic", "artifact": fmu_path},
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
            "path_value": fmu_path,
        },
        spec=spec,
    )


def _manifest_payload(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_manifest_payload(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def test_external_reload_module_imports_without_optional_backends(monkeypatch):
    for module_name in (
        "core.models_mo",
        "core.models_mo.external_exports",
        "fmpy",
        "OMPython",
    ):
        sys.modules.pop(module_name, None)

    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "fmpy" or name.startswith("fmpy."):
            raise AssertionError("reload helper import attempted to import FMPy")
        if name == "OMPython" or name.startswith("OMPython."):
            raise AssertionError("reload helper import attempted to import OMPython")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)

    importlib.import_module("core.models_mo")
    importlib.import_module("core.models_mo.external_exports")


def test_phase9_export_can_be_reloaded_from_directory(tmp_path):
    export_external_outcomes(
        (_outcome(case_id="case-001"), _outcome(case_id="case-002", arm="B", scale=2.0)),
        tmp_path,
        variables=("k", "x"),
        case_metadata=True,
        include_wide=True,
        provenance={"export_label": "roundtrip"},
    )

    loaded = load_external_export(tmp_path)

    assert isinstance(loaded, ExternalLoadedExport)
    assert loaded.manifest.outcome_count == 2
    assert loaded.manifest.variables == ("k", "x")
    assert [artifact.logical_name for artifact in loaded.manifest.artifacts] == [
        "long",
        "wide",
        "metadata",
        "diagnostics",
        "manifest",
    ]
    assert loaded.long_df is not None
    assert loaded.wide_df is not None
    assert loaded.long_df["VAR"].tolist()[:6] == ["k", "k", "k", "x", "x", "x"]
    assert loaded.wide_df["x"].tolist() == [1.0, 0.8, 0.6, 2.0, 1.6, 1.2]
    assert loaded.metadata["outcomes"][0]["case_id"] == "case-001"
    assert loaded.metadata["outcomes"][0]["variables"][0]["unit"] == "mol"
    assert loaded.diagnostics[0]["diagnostic"]["message"] == "synthetic warning"
    assert loaded.provenance["export_label"] == "roundtrip"
    assert loaded.loaded_paths["long"] == tmp_path / "external_long.csv"
    assert loaded.reconstruction_notes


def test_load_external_export_manifest_and_tables_helpers(tmp_path):
    export_external_outcomes((_outcome(),), tmp_path, variables=("x",), include_wide=True)

    manifest = load_external_export_manifest(tmp_path / "external_manifest.json")
    tables = load_external_export_tables(tmp_path)
    validated = validate_external_export(tmp_path)

    assert manifest.output_dir == tmp_path
    assert manifest.variables == ("x",)
    assert list(tables) == ["long", "wide"]
    assert tables["long"].shape[0] == 3
    assert validated.manifest.variables == ("x",)


def test_missing_manifest_raises_clear_error(tmp_path):
    with pytest.raises(ExternalReloadError, match="manifest not found"):
        load_external_export(tmp_path)


def test_missing_manifest_listed_artifact_raises_in_strict_mode(tmp_path):
    export_external_outcomes((_outcome(),), tmp_path, include_wide=True)
    (tmp_path / "external_wide.csv").unlink()

    with pytest.raises(ExternalReloadError, match="artifact is missing"):
        load_external_export(tmp_path, strict=True)


def test_missing_optional_artifact_warns_in_non_strict_mode(tmp_path):
    export_external_outcomes((_outcome(),), tmp_path, include_wide=True)
    missing = tmp_path / "external_wide.csv"
    missing.unlink()

    loaded = load_external_export(tmp_path, strict=False)

    assert loaded.wide_df is None
    assert loaded.warnings == (f"Manifest-listed external export artifact is missing: {missing}",)
    assert loaded.long_df is not None


def test_missing_required_long_artifact_fails_even_in_non_strict_mode(tmp_path):
    export_external_outcomes((_outcome(),), tmp_path)
    (tmp_path / "external_long.csv").unlink()

    with pytest.raises(ExternalReloadError, match="artifact is missing"):
        load_external_export(tmp_path, strict=False)


def test_malformed_json_raises_localized_error(tmp_path):
    export_external_outcomes((_outcome(),), tmp_path)
    (tmp_path / "external_metadata.json").write_text("{not json", encoding="utf-8")

    with pytest.raises(ExternalReloadError, match="Malformed external export metadata JSON"):
        load_external_export(tmp_path)


def test_malformed_manifest_raises_localized_error(tmp_path):
    (tmp_path / "external_manifest.json").write_text("{not json", encoding="utf-8")

    with pytest.raises(ExternalReloadError, match="Malformed external export manifest JSON"):
        load_external_export_manifest(tmp_path)


def test_unsupported_artifact_format_raises_clear_error(tmp_path):
    export_external_outcomes((_outcome(),), tmp_path)
    manifest_path = tmp_path / "external_manifest.json"
    payload = _manifest_payload(manifest_path)
    payload["artifacts"][0]["kind"] = "xlsx"
    _write_manifest_payload(manifest_path, payload)

    with pytest.raises(ExternalReloadError, match="Unsupported external export artifact format"):
        load_external_export(tmp_path)


def test_table_schema_mismatch_raises_clear_error(tmp_path):
    export_external_outcomes((_outcome(),), tmp_path, variables=("x",))
    long_path = tmp_path / "external_long.csv"
    text = long_path.read_text(encoding="utf-8")
    long_path.write_text(text.replace("VALUE", "BROKEN_VALUE", 1), encoding="utf-8")

    with pytest.raises(ExternalReloadError, match="column mismatch"):
        load_external_export(tmp_path)


def test_reload_does_not_reconstruct_external_outcomes_silently(tmp_path):
    export_external_outcomes((_outcome(),), tmp_path)

    loaded = load_external_export(tmp_path)

    assert not isinstance(loaded, ExternalSimulationOutcome)
    assert loaded.long_df is not None
    assert loaded.reconstruction_notes[0].startswith("ExternalSimulationOutcome reconstruction is not performed")
