"""Tests for the shipped `.experimentspec` scaffold generators (follow-up #3).

`core.scenarios.experiment_specs.scaffolds` is the single implementation behind
the runner, real-driver and notebook CLIs in `scripts/` and the Workbench. The
existing script tests keep covering template content through the CLI modules;
these tests pin the core API contract: output policy, the installation guard,
CLI parity, and that generation never binds, lowers, or executes.
"""

from __future__ import annotations

import contextlib
import io
import json
import subprocess
import sys
from pathlib import Path

import pytest

import core.config.paths as config_paths
from core.scenarios.experiment_specs import parse_experiment_spec_file
from core.scenarios.experiment_specs.scaffolds import notebook, real_driver, runner

pytestmark = pytest.mark.sandbox

ROOT = Path(__file__).resolve().parents[1]
INTERNAL_SPEC = ROOT / "experiments" / "tutorial" / "specchap" / "01_lti_fixed_dose_datasets.experimentspec"
FMU_SPEC = ROOT / "experiments" / "tutorial" / "ryu2022" / "external_fmu_ryu2022_single_run.experimentspec"
OM_SPEC = ROOT / "experiments" / "tutorial" / "bicmpk" / "external_om_bicmpk_single_run.experimentspec"
UNBOUND_MODULE = "tests.nonexistent_model_for_scaffold_generation"

RUNNER_THAT_MUST_NOT_RUN = 'raise RuntimeError("runner imported during notebook generation")\n'


def _copy(source: Path, directory: Path, name: str | None = None) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / (name or source.name)
    target.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
    return target


def _unbound_internal_spec(directory: Path) -> Path:
    text = INTERNAL_SPEC.read_text(encoding="utf-8")
    assert "models.models_py.two_comp_depot" in text
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / "unbound_case.experimentspec"
    target.write_text(text.replace("models.models_py.two_comp_depot", UNBOUND_MODULE), encoding="utf-8")
    return target


@pytest.fixture
def fake_installation(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    install = tmp_path / "install" / "app"
    install.mkdir(parents=True)
    monkeypatch.setattr(config_paths, "installation_root", lambda: install.resolve())
    return install


def test_runner_default_is_beside_the_spec_with_a_relative_reference(tmp_path: Path) -> None:
    spec = _copy(INTERNAL_SPEC, tmp_path / "project" / "experiments")

    written = runner.write_experiment_runner(spec)

    assert written == spec.with_suffix(".py")
    source = written.read_text(encoding="utf-8")
    assert f'Path("{spec.name}")' in source
    assert str(tmp_path) not in source


def test_runner_explicit_output_dir_uses_a_relative_reference(tmp_path: Path) -> None:
    spec = _copy(INTERNAL_SPEC, tmp_path / "project" / "experiments")

    written = runner.write_experiment_runner(spec, output_dir=tmp_path / "project" / "runners")

    assert written == tmp_path / "project" / "runners" / f"{spec.stem}.py"
    assert f'Path("../experiments/{spec.name}")' in written.read_text(encoding="utf-8")


def test_runner_generation_does_not_bind_or_execute(tmp_path: Path) -> None:
    spec = _unbound_internal_spec(tmp_path)
    assert parse_experiment_spec_file(spec).model.module == UNBOUND_MODULE

    default = runner.write_experiment_runner(spec)
    didactic = runner.write_experiment_runner(
        spec, output_dir=tmp_path / "didactic", include_lowering=True
    )

    assert UNBOUND_MODULE not in sys.modules
    assert "def prepare()" in didactic.read_text(encoding="utf-8")
    assert "run_experiment_spec_file" in default.read_text(encoding="utf-8")


def test_runner_refuses_overwrite_unless_asked(tmp_path: Path) -> None:
    spec = _copy(INTERNAL_SPEC, tmp_path)
    existing = spec.with_suffix(".py")
    existing.write_text("# existing\n", encoding="utf-8")

    with pytest.raises(runner.ExperimentSpecGeneratorError, match="already exists"):
        runner.write_experiment_runner(spec)
    assert existing.read_text(encoding="utf-8") == "# existing\n"

    runner.write_experiment_runner(spec, overwrite=True)
    assert "Generated runner" in existing.read_text(encoding="utf-8")


def test_external_spec_gets_the_external_scaffold(tmp_path: Path) -> None:
    written = runner.write_experiment_runner(FMU_SPEC, output_dir=tmp_path)

    source = written.read_text(encoding="utf-8")
    assert runner.classify_experiment_spec(FMU_SPEC) == "external"
    assert "result = run_external_experiment_spec_file(" in source
    assert "import run_experiment_spec_file" not in source
    assert "result = run_experiment_spec_file(" not in source


def test_real_driver_defaults_beside_its_scaffold(tmp_path: Path) -> None:
    spec = _copy(OM_SPEC, tmp_path)

    driver = real_driver.write_real_driver(spec)

    assert driver == tmp_path / f"{spec.stem}_real_demo.py"
    source = driver.read_text(encoding="utf-8")
    assert f"import {spec.stem} as scaffold" in source
    assert 'DECLARED_BACKEND = "openmodelica"' in source


def test_real_driver_rejects_internal_specs_and_backend_mismatch(tmp_path: Path) -> None:
    with pytest.raises(real_driver.RealDriverGeneratorError, match="requires an external"):
        real_driver.write_real_driver(INTERNAL_SPEC, output_dir=tmp_path, dry_run=True)
    with pytest.raises(real_driver.RealDriverGeneratorError, match="does not match"):
        real_driver.write_real_driver(FMU_SPEC, output_dir=tmp_path, backend="openmodelica")
    assert list(tmp_path.iterdir()) == []


def test_notebook_generation_never_imports_the_runner(tmp_path: Path) -> None:
    runner_path = tmp_path / "case.py"
    runner_path.write_text(RUNNER_THAT_MUST_NOT_RUN, encoding="utf-8")

    internal = notebook.write_notebook_from_runner(runner_path)
    external = notebook.write_notebook_from_runner(
        runner_path, output_path=tmp_path / "nb" / "real.ipynb", mode="external-real"
    )

    assert internal == tmp_path / "case.ipynb"
    internal_doc = json.loads(internal.read_text(encoding="utf-8"))
    assert 'RUNNER_PATH = Path("case.py")' in "".join(c["source"] for c in internal_doc["cells"])
    external_doc = json.loads(external.read_text(encoding="utf-8"))
    assert 'Path("../case.py")' in "".join(c["source"] for c in external_doc["cells"])


def test_notebook_refuses_overwrite_unless_asked(tmp_path: Path) -> None:
    runner_path = tmp_path / "case.py"
    runner_path.write_text(RUNNER_THAT_MUST_NOT_RUN, encoding="utf-8")
    existing = tmp_path / "case.ipynb"
    existing.write_text("{}\n", encoding="utf-8")

    with pytest.raises(notebook.ExperimentSpecNotebookError, match="already exists"):
        notebook.write_notebook_from_runner(runner_path)
    assert existing.read_text(encoding="utf-8") == "{}\n"

    notebook.write_notebook_from_runner(runner_path, overwrite=True)
    assert json.loads(existing.read_text(encoding="utf-8"))["nbformat"] == 4


def test_defaults_inside_installation_are_refused(fake_installation: Path) -> None:
    spec = _copy(OM_SPEC, fake_installation / "experiments")
    runner_path = fake_installation / "experiments" / "case.py"
    runner_path.write_text(RUNNER_THAT_MUST_NOT_RUN, encoding="utf-8")

    with pytest.raises(runner.ExperimentSpecGeneratorError, match="inside the PyxCybSim installation"):
        runner.write_experiment_runner(spec, dry_run=True)
    with pytest.raises(real_driver.RealDriverGeneratorError, match="inside the PyxCybSim installation"):
        real_driver.write_real_driver(spec, dry_run=True)
    with pytest.raises(notebook.ExperimentSpecNotebookError, match="inside the PyxCybSim installation"):
        notebook.write_notebook_from_runner(runner_path, dry_run=True)


def test_explicit_outputs_inside_installation_are_honoured(fake_installation: Path) -> None:
    spec = _copy(OM_SPEC, fake_installation / "experiments")

    written_runner = runner.write_experiment_runner(spec, output_dir=spec.parent)
    written_driver = real_driver.write_real_driver(spec, output_dir=spec.parent)
    written_notebook = notebook.write_notebook_from_runner(
        written_runner, output_path=written_runner.with_suffix(".ipynb")
    )

    assert written_runner.is_file()
    assert written_driver.is_file()
    assert written_notebook.is_file()


def _run_main(main, argv: list[str]) -> tuple[int, str]:
    stdout = io.StringIO()
    with contextlib.redirect_stdout(stdout):
        code = main(argv)
    return code, stdout.getvalue()


def test_cli_dry_runs_print_the_core_generated_source(tmp_path: Path) -> None:
    from scripts import experimentspec_generate, experimentspec_generate_real_driver

    output = tmp_path / f"{OM_SPEC.stem}.py"
    code, stdout = _run_main(
        experimentspec_generate.main, [str(OM_SPEC), "--output-dir", str(tmp_path), "--dry-run"]
    )
    assert code == 0
    assert stdout == (
        f"Would generate experiment runner: {output}\n"
        + runner.generate_experiment_runner_source(OM_SPEC, output_path=output)
    )

    driver = tmp_path / f"{OM_SPEC.stem}_real_demo.py"
    code, stdout = _run_main(
        experimentspec_generate_real_driver.main,
        [str(OM_SPEC), "--output-dir", str(tmp_path), "--dry-run"],
    )
    assert code == 0
    assert stdout == (
        f"Would generate real-runtime driver: {driver}\n"
        + real_driver.generate_real_driver_source(OM_SPEC, output_path=driver)
    )
    assert list(tmp_path.iterdir()) == []


def test_cli_notebook_writes_the_core_document(tmp_path: Path) -> None:
    from scripts import experimentspec_py_to_notebook

    runner_path = tmp_path / "case.py"
    runner_path.write_text(RUNNER_THAT_MUST_NOT_RUN, encoding="utf-8")

    code, _stdout = _run_main(experimentspec_py_to_notebook.main, [str(runner_path)])

    assert code == 0
    expected = notebook.generate_notebook_document(
        runner_path, output_path=tmp_path / "case.ipynb"
    )
    written = (tmp_path / "case.ipynb").read_text(encoding="utf-8")
    assert written == json.dumps(expected, indent=2, ensure_ascii=False) + "\n"


def test_scripts_reexport_the_core_implementation() -> None:
    from scripts import (
        experimentspec_generate,
        experimentspec_generate_real_driver,
        experimentspec_py_to_notebook,
    )

    assert experimentspec_generate.write_experiment_runner is runner.write_experiment_runner
    assert (
        experimentspec_generate.generate_experiment_runner_source
        is runner.generate_experiment_runner_source
    )
    assert experimentspec_generate_real_driver.write_real_driver is real_driver.write_real_driver
    assert (
        experimentspec_py_to_notebook.write_notebook_from_runner
        is notebook.write_notebook_from_runner
    )


@pytest.mark.parametrize(
    "script", ["modelspec_generate.py", "experimentspec_py_to_notebook.py"]
)
def test_cli_with_a_historical_standalone_route_runs_without_editable_install(
    script: str, tmp_path: Path
) -> None:
    # On main both ran as `python scripts/<cli>.py` from a checkout with no
    # editable install. `-S` skips the editable-install .pth; PYTHONPATH still
    # provides the third-party dependencies.
    import os
    import sysconfig

    env = {**os.environ, "PYTHONPATH": sysconfig.get_paths()["purelib"]}
    completed = subprocess.run(
        [sys.executable, "-S", str(ROOT / "scripts" / script), "--help"],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )

    assert completed.returncode == 0, completed.stderr


def test_scaffold_modules_import_without_developer_tooling(tmp_path: Path) -> None:
    code = (
        "import sys\n"
        "class Block:\n"
        "    def find_spec(self, name, path=None, target=None):\n"
        "        if name.split('.')[0] in {'scripts', 'tools'}:\n"
        "            raise ImportError(name)\n"
        "        return None\n"
        "sys.meta_path.insert(0, Block())\n"
        "import core.scenarios.experiment_specs.scaffolds.runner\n"
        "import core.scenarios.experiment_specs.scaffolds.real_driver\n"
        "import core.scenarios.experiment_specs.scaffolds.notebook\n"
        "assert not [m for m in sys.modules if m.split('.')[0] in {'scripts', 'tools'}]\n"
    )
    completed = subprocess.run(
        [sys.executable, "-c", code], cwd=tmp_path, capture_output=True, text=True, check=False
    )

    assert completed.returncode == 0, completed.stderr
