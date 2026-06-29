from pathlib import Path

import pytest

from gui.pyxcybsim_workbench.services.external_editor_service import (
    build_external_editor_artifact_request,
    build_external_editor_request,
)
from gui.pyxcybsim_workbench.services.source_status import SourceStatus
from gui.pyxcybsim_workbench.settings import WorkbenchSettings

pytestmark = pytest.mark.sandbox


def test_external_editor_service_builds_vscode_compatible_request(tmp_path: Path) -> None:
    source = tmp_path / "case.experimentspec"
    notebook = tmp_path / "case.ipynb"
    settings = WorkbenchSettings.create(external_editor_command=("code", "--reuse-window"))

    request = build_external_editor_request((source, notebook), settings=settings)

    assert request.command == ("code", "--reuse-window")
    assert request.paths == (source, notebook)
    assert request.argv == ("code", "--reuse-window", str(source), str(notebook))


def test_external_editor_artifact_request_marks_generated_artifact_read_only(
    tmp_path: Path,
) -> None:
    spec = tmp_path / "case.experimentspec"
    runner = tmp_path / "case.py"
    spec.write_text("EXPERIMENT case\n", encoding="utf-8")
    runner.write_text("# generated runner\n", encoding="utf-8")

    request = build_external_editor_artifact_request(
        runner,
        settings=WorkbenchSettings.create(external_editor_command=("code", "--reuse-window")),
    )

    assert request.argv == ("code", "--reuse-window", str(runner))
    assert request.source_status.status in {
        SourceStatus.GENERATED,
        SourceStatus.STALE_GENERATED,
    }
    assert request.source_status.source_path == spec
    assert request.read_only_recommended


def test_external_editor_artifact_request_allows_detached_artifact(tmp_path: Path) -> None:
    detached = tmp_path / "case__detached.py"
    detached.write_text("# user-owned copy\n", encoding="utf-8")

    request = build_external_editor_artifact_request(detached)

    assert request.source_status.status is SourceStatus.DETACHED
    assert not request.read_only_recommended


def test_external_editor_artifact_request_marks_outputs_read_only(tmp_path: Path) -> None:
    output = tmp_path / "outputs" / "dataset_long.csv"
    output.parent.mkdir()
    output.write_text("time,value\n", encoding="utf-8")

    request = build_external_editor_artifact_request(output)

    assert request.paths == (output,)
    assert request.source_status.status is SourceStatus.OUTPUT
    assert request.read_only_recommended


def test_external_editor_artifact_request_marks_external_artifacts_read_only(
    tmp_path: Path,
) -> None:
    fmu = tmp_path / "model.fmu"
    modelica = tmp_path / "package.mo"
    fmu.write_text("", encoding="utf-8")
    modelica.write_text("", encoding="utf-8")

    fmu_request = build_external_editor_artifact_request(fmu)
    modelica_request = build_external_editor_artifact_request(modelica)

    assert fmu_request.source_status.status is SourceStatus.EXTERNAL_ARTIFACT
    assert fmu_request.read_only_recommended
    assert modelica_request.source_status.status is SourceStatus.EXTERNAL_ARTIFACT
    assert modelica_request.read_only_recommended
