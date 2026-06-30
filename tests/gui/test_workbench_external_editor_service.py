from pathlib import Path

import pytest

from gui.pyxcybsim_workbench.services.external_editor_service import (
    build_external_editor_artifact_request,
    build_external_editor_request,
    create_detached_copy,
    detached_copy_path,
    launch_external_editor_request,
    resolve_external_editor_command,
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


def test_external_editor_artifact_request_allows_user_owned_notebooks(
    tmp_path: Path,
) -> None:
    notebook = tmp_path / "analysis.ipynb"
    detached_notebook = tmp_path / "analysis__detached.ipynb"
    notebook.write_text("{}", encoding="utf-8")
    detached_notebook.write_text("{}", encoding="utf-8")

    notebook_request = build_external_editor_artifact_request(notebook)
    detached_request = build_external_editor_artifact_request(detached_notebook)

    assert not notebook_request.read_only_recommended
    assert detached_request.source_status.status is SourceStatus.DETACHED
    assert not detached_request.read_only_recommended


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


def test_external_editor_command_resolution_supports_existing_executable(
    tmp_path: Path,
) -> None:
    executable = tmp_path / "editor.exe"
    executable.write_text("", encoding="utf-8")

    assert resolve_external_editor_command((str(executable), "--reuse-window")) == (
        str(executable),
        "--reuse-window",
    )


def test_external_editor_launch_uses_controlled_launcher(tmp_path: Path) -> None:
    source = tmp_path / "case.experimentspec"
    editor = tmp_path / "editor.exe"
    source.write_text("EXPERIMENT case\n", encoding="utf-8")
    editor.write_text("", encoding="utf-8")
    request = build_external_editor_request(
        (source,),
        settings=WorkbenchSettings.create(
            external_editor_command=(str(editor), "--reuse-window"),
        ),
    )
    launched: list[tuple[str, ...]] = []

    result = launch_external_editor_request(
        request,
        launcher=lambda argv: launched.append(tuple(argv)),
    )

    assert result.ok
    assert launched == [(str(editor), "--reuse-window", str(source))]
    assert result.argv == launched[0]


def test_external_editor_launch_reports_missing_command(tmp_path: Path) -> None:
    source = tmp_path / "case.experimentspec"
    source.write_text("EXPERIMENT case\n", encoding="utf-8")
    request = build_external_editor_request(
        (source,),
        settings=WorkbenchSettings.create(external_editor_command=("missing-pyxcybsim-editor",)),
    )

    result = launch_external_editor_request(request, launcher=lambda _argv: None)

    assert not result.ok
    assert "not found" in result.message
    assert result.argv == ("missing-pyxcybsim-editor", str(source))


def test_detached_copy_path_and_creation_do_not_mutate_source(tmp_path: Path) -> None:
    generated = tmp_path / "case.ipynb"
    generated.write_text('{"cells": []}', encoding="utf-8")

    assert detached_copy_path(generated) == tmp_path / "case__detached.ipynb"

    result = create_detached_copy(generated)

    assert result.ok
    assert result.detached_path == tmp_path / "case__detached.ipynb"
    assert generated.read_text(encoding="utf-8") == '{"cells": []}'
    assert result.detached_path.read_text(encoding="utf-8") == '{"cells": []}'
