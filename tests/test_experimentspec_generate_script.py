from __future__ import annotations

import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts.experimentspec_generate import (
    ExperimentSpecGeneratorError,
    generate_experiment_runner_source,
    main,
    write_experiment_runner,
)

pytestmark = pytest.mark.sandbox


MINIMAL_SPEC_TEXT = """\
EXPERIMENT: GeneratedRunnerSmoke
VERSION: 1.0
"""


def _write_spec(tmp_path: Path, name: str = "example.experimentspec") -> Path:
    spec_path = tmp_path / name
    spec_path.write_text(MINIMAL_SPEC_TEXT, encoding="utf-8")
    return spec_path


def _import_generated(path: Path):
    spec = importlib.util.spec_from_file_location("generated_experiment_runner", path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_generates_default_runner_next_to_spec(tmp_path: Path) -> None:
    spec_path = _write_spec(tmp_path)

    output_path = write_experiment_runner(spec_path)

    assert output_path == tmp_path / "example.py"
    assert output_path.exists()
    source = output_path.read_text(encoding="utf-8")
    assert "run_experiment_spec_file" in source
    assert str(spec_path.resolve()) not in source
    assert 'Path("example.experimentspec")' in source


def test_generates_runner_under_output_dir(tmp_path: Path) -> None:
    spec_path = _write_spec(tmp_path)
    output_dir = tmp_path / "tutorial"

    output_path = write_experiment_runner(spec_path, output_dir=output_dir)

    assert output_path == output_dir / "example.py"
    assert output_path.exists()
    source = output_path.read_text(encoding="utf-8")
    assert str(spec_path.resolve()) not in source
    assert 'Path("../example.experimentspec")' in source


def test_dry_run_does_not_write_files_or_create_directories(tmp_path: Path) -> None:
    spec_path = _write_spec(tmp_path)
    output_dir = tmp_path / "missing" / "tutorial"

    output_path = write_experiment_runner(spec_path, output_dir=output_dir, dry_run=True)

    assert output_path == output_dir / "example.py"
    assert not output_path.exists()
    assert not output_dir.exists()


def test_existing_output_rejects_without_overwrite(tmp_path: Path) -> None:
    spec_path = _write_spec(tmp_path)
    output_path = tmp_path / "example.py"
    output_path.write_text("# existing\n", encoding="utf-8")

    with pytest.raises(ExperimentSpecGeneratorError, match="already exists"):
        write_experiment_runner(spec_path)

    assert output_path.read_text(encoding="utf-8") == "# existing\n"


def test_overwrite_replaces_existing_output(tmp_path: Path) -> None:
    spec_path = _write_spec(tmp_path)
    output_path = tmp_path / "example.py"
    output_path.write_text("# existing\n", encoding="utf-8")

    written_path = write_experiment_runner(spec_path, overwrite=True)

    assert written_path == output_path
    assert "run_experiment_spec_file" in output_path.read_text(encoding="utf-8")


def test_non_experimentspec_input_rejects(tmp_path: Path) -> None:
    spec_path = tmp_path / "example.txt"
    spec_path.write_text(MINIMAL_SPEC_TEXT, encoding="utf-8")

    with pytest.raises(ExperimentSpecGeneratorError, match=r"\.experimentspec"):
        write_experiment_runner(spec_path)


def test_missing_input_rejects(tmp_path: Path) -> None:
    with pytest.raises(ExperimentSpecGeneratorError, match="not found"):
        write_experiment_runner(tmp_path / "missing.experimentspec")


def test_generated_runner_import_does_not_execute_experiment(tmp_path: Path) -> None:
    spec_path = _write_spec(tmp_path)
    output_path = write_experiment_runner(spec_path)

    module = _import_generated(output_path)

    assert spec_path.resolve() == module.SPEC_PATH
    assert hasattr(module, "run")


def test_generated_runner_run_invokes_public_experiment_api(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    spec_path = _write_spec(tmp_path)
    output_path = write_experiment_runner(spec_path)
    module = _import_generated(output_path)
    calls: list[Path] = []
    fake_result = SimpleNamespace(
        outcomes={"nominal": object()},
        datasets={},
        dataset_artifacts=[],
        metric_artifacts={},
        summary_artifacts=None,
    )

    def fake_run(path: Path) -> object:
        calls.append(path)
        return fake_result

    module.run_experiment_spec_file = fake_run

    result = module.run()

    assert result is fake_result
    assert calls == [spec_path.resolve()]
    output = capsys.readouterr().out
    assert "outcomes: 1 item(s): nominal" in output
    assert "datasets: empty" in output
    assert "summary_artifacts: absent" in output


def test_generated_summary_tolerates_missing_empty_and_scalar_sections(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    spec_path = _write_spec(tmp_path)
    output_path = write_experiment_runner(spec_path)
    module = _import_generated(output_path)

    module.print_summary(SimpleNamespace(outcomes=None, datasets=[], dataset_artifacts=object()))

    output = capsys.readouterr().out
    assert "outcomes: absent" in output
    assert "datasets: empty" in output
    assert "dataset_artifacts: available" in output
    assert "metric_artifacts: absent" in output
    assert "summary_artifacts: absent" in output


def test_cli_main_returns_zero_on_success_and_nonzero_on_invalid_input(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    spec_path = _write_spec(tmp_path)

    assert main([str(spec_path)]) == 0
    assert (tmp_path / "example.py").exists()
    assert "Generated experiment runner" in capsys.readouterr().out

    assert main([str(tmp_path / "missing.experimentspec")]) != 0
    assert "not found" in capsys.readouterr().err


def test_cli_dry_run_prints_source_without_writing_or_creating_output_dir(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    spec_path = _write_spec(tmp_path)
    output_dir = tmp_path / "new" / "tutorial"

    assert main([str(spec_path), "--output-dir", str(output_dir), "--dry-run"]) == 0

    output = capsys.readouterr().out
    assert "Would generate experiment runner" in output
    assert "run_experiment_spec_file" in output
    assert not output_dir.exists()


def test_generated_source_contains_no_absolute_path_when_relative_is_possible(
    tmp_path: Path,
) -> None:
    spec_path = _write_spec(tmp_path)
    output_path = tmp_path / "example.py"

    source = generate_experiment_runner_source(spec_path, output_path=output_path)

    assert str(spec_path.resolve()) not in source
    assert str(output_path.resolve()) not in source
    assert "Generated by `scripts/experimentspec_generate.py`" in source
