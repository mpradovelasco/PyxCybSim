from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts.experimentspec_py_to_notebook import (
    ExperimentSpecNotebookError,
    generate_notebook_document,
    main,
    write_notebook_from_runner,
)

pytestmark = pytest.mark.sandbox


RUNNER_TEXT = """\
raise RuntimeError("runner should not be imported during notebook generation")
"""


DIDACTIC_RUNNER_TEXT = """\
raise RuntimeError("didactic runner should not be imported during notebook generation")


def prepare():
    raise AssertionError("prepare should not be called during notebook generation")


def print_lowering_summary(lowered):
    raise AssertionError("print_lowering_summary should not be called during notebook generation")


def materialize_cases_preview(lowered, *, limit=5):
    raise AssertionError("materialize_cases_preview should not be called during notebook generation")
"""

EXTERNAL_REAL_DRIVER_TEXT = """\
raise RuntimeError("external real driver should not be imported during notebook generation")


def run_report():
    raise AssertionError("run_report should not be called during notebook generation")
"""


def _write_runner(
    tmp_path: Path,
    name: str = "example_runner.py",
    *,
    text: str = RUNNER_TEXT,
) -> Path:
    runner_path = tmp_path / name
    runner_path.write_text(text, encoding="utf-8")
    return runner_path


def _read_notebook(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8"))


def _cells(document: dict[str, object]) -> list[dict[str, object]]:
    cells = document["cells"]
    assert isinstance(cells, list)
    return cells


def test_default_output_path_is_runner_stem_ipynb(tmp_path: Path) -> None:
    runner_path = _write_runner(tmp_path)

    output_path = write_notebook_from_runner(runner_path)

    assert output_path == tmp_path / "example_runner.ipynb"
    assert output_path.exists()


def test_output_writes_explicit_notebook_path(tmp_path: Path) -> None:
    runner_path = _write_runner(tmp_path)
    output_path = tmp_path / "notebooks" / "custom.ipynb"

    written_path = write_notebook_from_runner(runner_path, output_path=output_path)

    assert written_path == output_path
    assert output_path.exists()


def test_dry_run_writes_nothing_and_does_not_create_output_dirs(tmp_path: Path) -> None:
    runner_path = _write_runner(tmp_path)
    output_path = tmp_path / "missing" / "example.ipynb"

    planned_path = write_notebook_from_runner(
        runner_path,
        output_path=output_path,
        dry_run=True,
    )

    assert planned_path == output_path
    assert not output_path.exists()
    assert not output_path.parent.exists()


def test_existing_output_rejects_without_overwrite(tmp_path: Path) -> None:
    runner_path = _write_runner(tmp_path)
    output_path = tmp_path / "example_runner.ipynb"
    output_path.write_text('{"existing": true}\n', encoding="utf-8")

    with pytest.raises(ExperimentSpecNotebookError, match="already exists"):
        write_notebook_from_runner(runner_path)

    assert output_path.read_text(encoding="utf-8") == '{"existing": true}\n'


def test_overwrite_replaces_existing_output(tmp_path: Path) -> None:
    runner_path = _write_runner(tmp_path)
    output_path = tmp_path / "example_runner.ipynb"
    output_path.write_text('{"existing": true}\n', encoding="utf-8")

    written_path = write_notebook_from_runner(runner_path, overwrite=True)

    assert written_path == output_path
    assert _read_notebook(output_path)["nbformat"] == 4


def test_non_py_input_rejects(tmp_path: Path) -> None:
    runner_path = tmp_path / "example.txt"
    runner_path.write_text(RUNNER_TEXT, encoding="utf-8")

    with pytest.raises(ExperimentSpecNotebookError, match=r"\.py"):
        write_notebook_from_runner(runner_path)


def test_missing_input_rejects(tmp_path: Path) -> None:
    with pytest.raises(ExperimentSpecNotebookError, match="not found"):
        write_notebook_from_runner(tmp_path / "missing.py")


def test_output_must_be_ipynb(tmp_path: Path) -> None:
    runner_path = _write_runner(tmp_path)

    with pytest.raises(ExperimentSpecNotebookError, match=r"\.ipynb"):
        write_notebook_from_runner(runner_path, output_path=tmp_path / "bad.txt")


def test_ordinary_runner_generates_previous_generic_cell_order(tmp_path: Path) -> None:
    runner_path = _write_runner(tmp_path, name="01_lti_fixed_dose.py")
    output_path = write_notebook_from_runner(runner_path)
    document = _read_notebook(output_path)
    cells = _cells(document)

    assert document["nbformat"] == 4
    assert document["nbformat_minor"] == 5
    assert [cell["cell_type"] for cell in cells] == [
        "markdown",
        "markdown",
        "code",
        "code",
        "code",
        "code",
        "code",
        "code",
        "code",
        "code",
        "markdown",
    ]
    assert str(cells[0]["source"]).startswith("# 01 Lti Fixed Dose")
    assert "declarative PyxCybSim `.experimentspec` experiment" in str(cells[1]["source"])
    assert "def load_runner" in str(cells[2]["source"])
    assert "RUNNER_PATH" in str(cells[3]["source"])
    assert "result = runner.run()" in str(cells[4]["source"])
    assert "runner.prepare()" not in str(cells[4]["source"])
    assert "outcomes" in str(cells[5]["source"])
    assert "datasets" in str(cells[6]["source"])
    assert "dataset_artifacts" in str(cells[7]["source"])
    assert "metric_artifacts" in str(cells[8]["source"])
    assert "summary_artifacts" in str(cells[9]["source"])
    assert "source of truth" in str(cells[10]["source"])
    assert "Pre-execution lowering" not in "\n".join(str(cell["source"]) for cell in cells)


def test_explicit_internal_mode_preserves_generic_notebook_shape(tmp_path: Path) -> None:
    runner_path = _write_runner(tmp_path, name="internal_mode_runner.py")

    document = generate_notebook_document(
        runner_path,
        output_path=tmp_path / "internal_mode_runner.ipynb",
        mode="internal",
    )
    joined_source = "\n".join(str(cell["source"]) for cell in _cells(document))

    assert "result = runner.run()" in joined_source
    assert "runner.run_report()" not in joined_source
    assert "REPORT_STATUS" not in joined_source


def test_external_real_mode_generates_report_oriented_cells_without_importing_runner(tmp_path: Path) -> None:
    runner_path = _write_runner(
        tmp_path,
        name="external_real_driver.py",
        text=EXTERNAL_REAL_DRIVER_TEXT,
    )

    document = generate_notebook_document(
        runner_path,
        output_path=tmp_path / "external_real_driver.ipynb",
        mode="external-real",
    )
    cells = _cells(document)
    joined_source = "\n".join(str(cell["source"]) for cell in cells)

    assert document["nbformat"] == 4
    assert "External real-runtime tutorial notebook" in str(cells[0]["source"])
    assert "runner.run_report()" in joined_source
    assert "REPORT_STATUS" in joined_source
    assert "REASON=" in joined_source
    assert 'getattr(report, "result"' in joined_source
    assert 'getattr(result, "outcome"' in joined_source
    assert "dataset_artifact" in joined_source
    assert "export_artifacts" in joined_source
    assert "diagnostics" in joined_source
    assert "Result provenance" in joined_source
    assert "Outcome provenance" in joined_source
    assert "Result file" in joined_source
    assert "Working directory" in joined_source
    assert "runner.run()" not in joined_source


def test_external_real_mode_uses_notebook_and_repo_relative_runner_candidates(tmp_path: Path) -> None:
    repo_runner = (
        Path(__file__).resolve().parents[1]
        / "experiments"
        / "tutorial"
        / "bicmpk"
        / "external_om_bicmpk_real_demo.py"
    )
    output_path = repo_runner.with_suffix(".ipynb")

    document = generate_notebook_document(
        repo_runner,
        output_path=output_path,
        mode="external-real",
    )
    joined_source = "\n".join(str(cell["source"]) for cell in _cells(document))

    assert 'Path("external_om_bicmpk_real_demo.py")' in joined_source
    assert 'Path("experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.py")' in joined_source
    assert str(repo_runner.resolve()) not in joined_source


def test_didactic_runner_gets_lowering_cells_before_main_execution(tmp_path: Path) -> None:
    runner_path = _write_runner(tmp_path, text=DIDACTIC_RUNNER_TEXT)

    document = generate_notebook_document(
        runner_path,
        output_path=tmp_path / "example_runner.ipynb",
    )
    cells = _cells(document)
    sources = [str(cell["source"]) for cell in cells]

    assert [cell["cell_type"] for cell in cells] == [
        "markdown",
        "markdown",
        "code",
        "code",
        "markdown",
        "code",
        "markdown",
        "code",
        "code",
        "code",
        "code",
        "code",
        "code",
        "code",
        "markdown",
    ]
    assert sources[4].startswith("## Pre-execution lowering")
    assert "parse" in sources[4].lower()
    assert "validates" in sources[4]
    assert "model binding" in sources[4]
    assert "lowers" in sources[4]
    assert "does not run the solver" in sources[4]
    assert "spec, lowered = runner.prepare()" in sources[5]
    assert "runner.print_lowering_summary(lowered)" in sources[5]
    assert sources[6].startswith("## Materialized cases")
    assert "without running the simulation" in sources[6]
    assert "cases = runner.materialize_cases_preview(lowered, limit=5)" in sources[7]
    assert "result = runner.run()" in sources[8]


def test_didactic_generation_does_not_import_or_execute_runner(tmp_path: Path) -> None:
    runner_path = _write_runner(tmp_path, text=DIDACTIC_RUNNER_TEXT)

    output_path = write_notebook_from_runner(runner_path)

    assert output_path.exists()
    sources = [str(cell["source"]) for cell in _cells(_read_notebook(output_path))]
    assert any("runner.prepare()" in source for source in sources)


def test_generated_notebook_has_no_outputs_counts_or_widget_metadata(tmp_path: Path) -> None:
    for source_text in (RUNNER_TEXT, DIDACTIC_RUNNER_TEXT):
        runner_path = _write_runner(tmp_path, text=source_text)

        document = generate_notebook_document(
            runner_path,
            output_path=tmp_path / "example_runner.ipynb",
        )

        assert "widgets" not in document.get("metadata", {})
        for cell in _cells(document):
            assert cell.get("metadata") == {}
            if cell["cell_type"] == "code":
                assert cell["execution_count"] is None
                assert cell["outputs"] == []


def test_generated_notebook_uses_relative_runner_and_spec_paths_when_possible(
    tmp_path: Path,
) -> None:
    runner_path = _write_runner(tmp_path)
    output_path = tmp_path / "notebooks" / "example_runner.ipynb"

    document = generate_notebook_document(runner_path, output_path=output_path)
    joined_source = "\n".join(str(cell["source"]) for cell in _cells(document))

    assert str(runner_path.resolve()) not in joined_source
    assert str(output_path.resolve()) not in joined_source
    assert 'RUNNER_PATH = Path("../example_runner.py")' in joined_source
    assert 'SPEC_PATH = RUNNER_PATH.with_suffix(".experimentspec")' in joined_source
    assert "`../example_runner.experimentspec`" in joined_source


def test_generation_does_not_import_or_execute_runner(tmp_path: Path) -> None:
    runner_path = _write_runner(tmp_path)

    output_path = write_notebook_from_runner(runner_path)

    assert output_path.exists()
    assert _read_notebook(output_path)["nbformat"] == 4


def test_external_real_write_does_not_import_or_execute_runner(tmp_path: Path) -> None:
    runner_path = _write_runner(tmp_path, text=EXTERNAL_REAL_DRIVER_TEXT)

    output_path = write_notebook_from_runner(runner_path, mode="external-real")

    assert output_path.exists()
    sources = [str(cell["source"]) for cell in _cells(_read_notebook(output_path))]
    assert any("runner.run_report()" in source for source in sources)


def test_cli_main_returns_zero_on_success_and_nonzero_on_invalid_input(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    runner_path = _write_runner(tmp_path)

    assert main([str(runner_path)]) == 0
    assert (tmp_path / "example_runner.ipynb").exists()
    assert "Generated tutorial notebook" in capsys.readouterr().out

    assert main([str(tmp_path / "missing.py")]) != 0
    assert "not found" in capsys.readouterr().err


def test_cli_dry_run_prints_outline_without_writing_or_creating_output_dir(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    runner_path = _write_runner(tmp_path)
    output_path = tmp_path / "new" / "example.ipynb"

    assert main([str(runner_path), "--output", str(output_path), "--dry-run"]) == 0

    output = capsys.readouterr().out
    assert "Would generate tutorial notebook" in output
    assert "Notebook outline:" in output
    assert "1. markdown: # Example Runner" in output
    assert not output_path.exists()
    assert not output_path.parent.exists()


def test_cli_external_real_dry_run_prints_mode_and_external_outline(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    runner_path = _write_runner(tmp_path, text=EXTERNAL_REAL_DRIVER_TEXT)
    output_path = tmp_path / "new" / "external_real.ipynb"

    assert (
        main(
            [
                str(runner_path),
                "--mode",
                "external-real",
                "--output",
                str(output_path),
                "--dry-run",
            ]
        )
        == 0
    )

    output = capsys.readouterr().out
    assert "Notebook mode: external-real" in output
    assert "runner.run_report()" in output
    assert not output_path.exists()
    assert not output_path.parent.exists()
