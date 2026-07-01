from pathlib import Path
import json

import pytest

from gui.pyxcybsim_workbench.services.external_editor_service import (
    build_external_editor_artifact_request,
    build_external_editor_request,
    create_detached_copy,
    detached_copy_path,
    launch_external_editor_request,
    resolve_external_editor_command,
)
from gui.pyxcybsim_workbench.services.file_operation_service import (
    build_reveal_in_file_manager_request,
    copy_path_text,
    delete_file,
    launch_file_manager_request,
    rename_file,
)
from gui.pyxcybsim_workbench.services.source_status import SourceStatus
from gui.pyxcybsim_workbench.settings import WorkbenchSettings
from gui.pyxcybsim_workbench.services.notebook_document_service import (
    detach_notebook_copy,
    load_notebook_document,
    save_notebook_document,
    update_notebook_cell_source,
)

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


def test_external_editor_launch_reports_missing_file(tmp_path: Path) -> None:
    source = tmp_path / "missing.experimentspec"
    request = build_external_editor_request(
        (source,),
        settings=WorkbenchSettings.create(external_editor_command=("code",)),
    )

    result = launch_external_editor_request(request, launcher=lambda _argv: None)

    assert not result.ok
    assert "missing" in result.message.lower()
    assert result.argv == ("code", str(source))


def test_detached_copy_path_and_creation_do_not_mutate_source(tmp_path: Path) -> None:
    generated = tmp_path / "case.ipynb"
    generated.write_text('{"cells": []}', encoding="utf-8")

    assert detached_copy_path(generated) == tmp_path / "case__detached.ipynb"

    result = create_detached_copy(generated)

    assert result.ok
    assert result.detached_path == tmp_path / "case__detached.ipynb"
    assert generated.read_text(encoding="utf-8") == '{"cells": []}'
    detached_text = result.detached_path.read_text(encoding="utf-8")
    assert '"detached": true' in detached_text
    assert '"detached_from":' in detached_text


def test_notebook_document_service_edits_cell_source_and_saves(tmp_path: Path) -> None:
    notebook = tmp_path / "analysis.ipynb"
    notebook.write_text(
        '{"nbformat": 4, "metadata": {}, "cells": [{"cell_type": "code", "source": ["print(1)\\n"]}]}',
        encoding="utf-8",
    )

    document = load_notebook_document(notebook)
    updated = update_notebook_cell_source(document, index=0, source="print(2)\n")
    save_notebook_document(updated)
    reloaded = load_notebook_document(notebook)

    assert reloaded.cells[0].source == "print(2)\n"


def test_detach_notebook_copy_records_authoritative_source_metadata(tmp_path: Path) -> None:
    notebook = tmp_path / "case.ipynb"
    source = tmp_path / "case.py"
    notebook.write_text('{"nbformat": 4, "metadata": {}, "cells": []}', encoding="utf-8")
    source.write_text("# runner\n", encoding="utf-8")

    result = detach_notebook_copy(notebook, authoritative_source=source)

    assert result.ok
    assert result.detached_path == tmp_path / "case__detached.ipynb"
    data = json.loads(result.detached_path.read_text(encoding="utf-8"))
    metadata = data["metadata"]["pyxcybsim_workbench"]
    assert metadata["authoritative_source"] == str(source)
    assert metadata["policy"] == "user_owned_detached_copy"


def test_file_operation_service_renames_deletes_and_copies_path(tmp_path: Path) -> None:
    source = tmp_path / "old_name.py"
    source.write_text("print('hello')\n", encoding="utf-8")

    rename_result = rename_file(source, "new_name.py")

    assert rename_result.ok
    assert rename_result.target_path == tmp_path / "new_name.py"
    assert not source.exists()
    assert rename_result.target_path.exists()
    assert copy_path_text(rename_result.target_path) == str(rename_result.target_path)

    delete_result = delete_file(rename_result.target_path)

    assert delete_result.ok
    assert not rename_result.target_path.exists()


def test_file_manager_reveal_uses_injected_launcher(tmp_path: Path) -> None:
    source = tmp_path / "case.experimentspec"
    source.write_text("EXPERIMENT case\n", encoding="utf-8")
    request = build_reveal_in_file_manager_request(source)
    launched: list[tuple[str, ...]] = []

    result = launch_file_manager_request(
        request,
        launcher=lambda argv: launched.append(tuple(argv)),
    )

    assert result.ok
    assert launched == [request.argv]


def test_file_manager_reveal_folder_opens_folder_directly(tmp_path: Path) -> None:
    request = build_reveal_in_file_manager_request(tmp_path)

    if request.argv[0].lower() == "explorer.exe":
        assert request.argv == ("explorer.exe", str(tmp_path))
    else:
        assert str(tmp_path) in request.argv
