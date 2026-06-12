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


def test_include_lowering_source_exposes_didactic_lowering_helpers(tmp_path: Path) -> None:
    spec_path = _write_spec(tmp_path)
    output_path = tmp_path / "example.py"

    default_source = generate_experiment_runner_source(spec_path, output_path=output_path)
    source = generate_experiment_runner_source(
        spec_path,
        output_path=output_path,
        include_lowering=True,
    )

    assert source != default_source
    assert "prepare_experiment" in source
    assert "materialize_experiment_cases" in source
    assert "def prepare():" in source
    assert "def print_lowering_summary(lowered: Any) -> None:" in source
    assert "def materialize_cases_preview(lowered: Any, *, limit: int = 5):" in source
    assert "def run() -> Any:" in source


def test_include_lowering_generated_runner_import_is_inert(tmp_path: Path) -> None:
    spec_path = _write_spec(tmp_path)
    output_path = write_experiment_runner(spec_path, include_lowering=True)

    module = _import_generated(output_path)

    assert spec_path.resolve() == module.SPEC_PATH
    assert hasattr(module, "prepare")
    assert hasattr(module, "print_lowering_summary")
    assert hasattr(module, "materialize_cases_preview")
    assert hasattr(module, "run")


def test_include_lowering_prepare_uses_public_parse_and_prepare_apis(
    tmp_path: Path,
) -> None:
    spec_path = _write_spec(tmp_path)
    output_path = write_experiment_runner(spec_path, include_lowering=True)
    module = _import_generated(output_path)
    calls: list[tuple[str, object]] = []
    fake_spec = object()
    fake_lowered = object()

    def fake_parse(path: Path) -> object:
        calls.append(("parse", path))
        return fake_spec

    def fake_prepare(spec: object) -> object:
        calls.append(("prepare", spec))
        return fake_lowered

    module.parse_experiment_spec_file = fake_parse
    module.prepare_experiment = fake_prepare

    spec, lowered = module.prepare()

    assert spec is fake_spec
    assert lowered is fake_lowered
    assert calls == [("parse", spec_path.resolve()), ("prepare", fake_spec)]


def test_include_lowering_materialize_cases_preview_uses_public_case_api(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    spec_path = _write_spec(tmp_path)
    output_path = write_experiment_runner(spec_path, include_lowering=True)
    module = _import_generated(output_path)
    fake_lowered = object()
    fake_cases = (
        SimpleNamespace(case_idx=0, meta={"cohort": "adult", "arm": "fixed"}),
        SimpleNamespace(case_idx=1, meta={"cohort": "adult", "arm": "scaled"}),
    )
    calls: list[object] = []

    def fake_materialize(lowered: object) -> object:
        calls.append(lowered)
        return fake_cases

    module.materialize_experiment_cases = fake_materialize

    cases = module.materialize_cases_preview(fake_lowered, limit=1)

    assert cases is fake_cases
    assert calls == [fake_lowered]
    output = capsys.readouterr().out
    assert "Materialized cases" in output
    assert "count: 2" in output
    assert "case 0" in output
    assert "preview truncated: 1 additional case(s)" in output


def test_include_lowering_summary_is_generic_and_robust(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    spec_path = _write_spec(tmp_path)
    output_path = write_experiment_runner(spec_path, include_lowering=True)
    module = _import_generated(output_path)
    fake_lowered = SimpleNamespace(
        spec=SimpleNamespace(
            name="DidacticExample",
            version="1.0",
            model=SimpleNamespace(
                module="core.models_py.models.example",
                factory="make_model",
                variant="nominal",
                kind="lti",
            ),
            execution=SimpleNamespace(engine="study", mode="simulation", backend="serial"),
        ),
        model_contract=SimpleNamespace(model_kind="lti"),
        study_plan=SimpleNamespace(
            levels=(SimpleNamespace(name="adult", kind="cohort", children=()),),
            execution=SimpleNamespace(group_by="auto", compile_inputs_from="dose_events"),
        ),
        dataset_specs=(
            SimpleNamespace(
                name="profiles",
                kind="wide",
                variables=(SimpleNamespace(name="central"), SimpleNamespace(name="peripheral")),
            ),
        ),
        metric_specs=(SimpleNamespace(name="auc", kind="auc"),),
        summary_specs=(
            SimpleNamespace(name="auc_summary", source_kind="metric", source_name="auc"),
        ),
        dynamic_runtime=None,
        provenance={"experiment_name": "DidacticExample", "engine": "study"},
    )

    module.print_lowering_summary(fake_lowered)

    output = capsys.readouterr().out
    assert "Lowered experiment" in output
    assert "name: DidacticExample" in output
    assert "source version: 1.0" in output
    assert "module: core.models_py.models.example" in output
    assert "engine: study" in output
    assert "Study plan" in output
    assert "profiles: kind=wide; variables=central, peripheral" in output
    assert "auc: kind=auc" in output
    assert "auc_summary: source=metric/auc" in output
    assert "Dynamic runtime" in output
    assert "keys: engine, experiment_name" in output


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


def test_cli_include_lowering_returns_zero_on_valid_use(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    spec_path = _write_spec(tmp_path)

    assert main([str(spec_path), "--include-lowering"]) == 0

    source = (tmp_path / "example.py").read_text(encoding="utf-8")
    assert "Generated experiment runner" in capsys.readouterr().out
    assert "prepare_experiment" in source
    assert "materialize_experiment_cases" in source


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


def test_cli_dry_run_include_lowering_prints_source_without_writing(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    spec_path = _write_spec(tmp_path)
    output_dir = tmp_path / "new" / "tutorial"

    assert (
        main(
            [
                str(spec_path),
                "--output-dir",
                str(output_dir),
                "--dry-run",
                "--include-lowering",
            ]
        )
        == 0
    )

    output = capsys.readouterr().out
    assert "Would generate experiment runner" in output
    assert "prepare_experiment" in output
    assert "materialize_experiment_cases" in output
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
