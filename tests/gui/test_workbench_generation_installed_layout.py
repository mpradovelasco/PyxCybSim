"""Distributed-route contract for the Workbench generation services (follow-up #3).

The portable (D1) and installed (D2) Workbench ship `core`, `gui` and `models`
but neither `scripts/` nor `tools/`. These tests run the three generation
services with both trees blocked by an import finder, from a directory outside
the repository, against a simulated installation root, and check that:

- every artifact is written into the user's project, never into the install tree
  by default, while an explicit output location is still honoured;
- plan statuses, overwrite refusal, CURRENT/STALE/MISSING and the
  generated/read-only/Advanced-only-detach semantics are unchanged;
- the deferred project-local binding gap (G1) is not silently bypassed: no
  `sys.path` or `models.models_py.__path__` mutation happens during generation.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from gui.pyxcybsim_workbench.services.action_policy import (
    effective_can_detach,
    plan_artifact_action_policy,
)
from gui.pyxcybsim_workbench.services.artifact_registry import classify_artifact
from gui.pyxcybsim_workbench.services.experiment_generation_service import (
    classify_generated_experiment_artifact_status,
    generate_experiment_runner,
)
from gui.pyxcybsim_workbench.services.model_generation_service import (
    classify_generated_model_status,
    generate_model_from_spec,
    plan_model_generation,
)
from gui.pyxcybsim_workbench.services.notebook_generation_service import (
    generate_experiment_notebook,
)
from gui.pyxcybsim_workbench.services.source_status import SourceStatus, classify_source_status
from gui.pyxcybsim_workbench.viewmodels.experiment_generation import (
    ExperimentGenerationRequest,
    ExperimentNotebookGenerationRequest,
    GeneratedExperimentArtifactStatus,
)
from gui.pyxcybsim_workbench.viewmodels.model_generation import (
    GeneratedModelOutputStatus,
    ModelGenerationActionStatus,
    ModelGenerationRequest,
)

pytestmark = pytest.mark.sandbox

ROOT = Path(__file__).resolve().parents[2]
MODEL_SPEC = ROOT / "models" / "models_py" / "two_comp_depot.modelspec"

INTERNAL_SPEC = """\
EXPERIMENT: InstalledLayoutRunner
VERSION: 1.0

MODEL:
module: models.models_py.two_comp_depot
factory: make_model
variant: extended

UNITS:
time: h
amount: mg
input: mg/h
concentration: mg/L

TIME:
start = 0 h
end = 1 h
dt = 1 h

INITIAL:
Ac = 0 mg
Ap = 0 mg
Adep = 0 mg

INPUT_OPTIONS:
bolus_mode = state_jump

REGIMENS:
REGIMEN iv:
  bolus(time=0 h, cmt=Ac, amt=10 mg, tag=iv)

STUDY:
cohort nominal:
  arms:
    arm IV:
      regimen = iv

EXECUTION:
engine = lin
backend = serial
group_by = regimen
compile_inputs_from = dose_events
return_params = true
"""

EXTERNAL_SPEC = """\
EXPERIMENT: InstalledLayoutExternal
VERSION: 1.1

EXTERNAL_MODEL:
  backend = fmu
  model_id = ryu2022
  fmu_path = models/ryu2022.fmu

EXTERNAL_RUNTIME:
  start_time = 0
  stop_time = 24
  number_of_intervals = 24
  time_unit = h

EXTERNAL_VARIABLES:
variable central:
  source = central.c
  alias = central_concentration
  role = observable
  required = true
"""

# Runs in a child interpreter: `scripts`/`tools` blocked, cwd outside the
# repository, installation root patched to a directory under the temp tree.
_CHILD = r'''
import json
import sys
from pathlib import Path


class BlockDeveloperTooling:
    def find_spec(self, name, path=None, target=None):
        if name.split(".")[0] in {"scripts", "tools"}:
            raise ImportError(f"developer tooling is not shipped: {name}")
        return None


sys.meta_path.insert(0, BlockDeveloperTooling())

base = Path(sys.argv[1])
install = base / "install" / "app"
project = base / "project"

import core.config.paths as config_paths

config_paths.installation_root = lambda: install.resolve()

import models.models_py
from gui.pyxcybsim_workbench.services.experiment_generation_service import (
    generate_experiment_runner,
)
from gui.pyxcybsim_workbench.services.model_generation_service import (
    generate_model_from_spec,
    plan_model_generation,
)
from gui.pyxcybsim_workbench.services.notebook_generation_service import (
    generate_experiment_notebook,
    plan_experiment_notebook_generation,
)
from gui.pyxcybsim_workbench.viewmodels.experiment_generation import (
    ExperimentGenerationRequest,
    ExperimentNotebookGenerationRequest,
    ExperimentNotebookMode,
    ExperimentRunnerKind,
)
from gui.pyxcybsim_workbench.viewmodels.model_generation import ModelGenerationRequest

sys_path_before = list(sys.path)
models_path_before = list(models.models_py.__path__)


def status(result):
    return {
        "status": result.status.value,
        "failure_kind": result.failure_kind.value,
        "path": None
        if result.plan is None or result.plan.generated_path is None
        else str(result.plan.generated_path),
        "message": result.message,
    }


out = {}
model_spec = project / "models" / "models_py" / "two_comp_depot.modelspec"
out["model"] = status(
    generate_model_from_spec(ModelGenerationRequest(path=model_spec, project_root=project))
)
internal = project / "experiments" / "case.experimentspec"
out["runner"] = status(generate_experiment_runner(ExperimentGenerationRequest(path=internal)))
external = project / "experiments" / "external.experimentspec"
out["scaffold"] = status(generate_experiment_runner(ExperimentGenerationRequest(path=external)))
out["driver"] = status(
    generate_experiment_runner(
        ExperimentGenerationRequest(
            path=external, runner_kind=ExperimentRunnerKind.EXTERNAL_REAL_DRIVER
        )
    )
)
out["notebook"] = status(
    generate_experiment_notebook(
        ExperimentNotebookGenerationRequest(runner_path=project / "experiments" / "case.py")
    )
)
out["notebook_external_real"] = status(
    generate_experiment_notebook(
        ExperimentNotebookGenerationRequest(
            runner_path=project / "experiments" / "external_real_demo.py",
            output_path=project / "notebooks" / "external_real.ipynb",
            mode=ExperimentNotebookMode.EXTERNAL_REAL,
        )
    )
)

installed_spec = install / "models" / "models_py" / "two_comp_depot.modelspec"
out["model_default_in_install"] = status(
    plan_model_generation(ModelGenerationRequest(path=installed_spec))
)
installed_experiment = install / "experiments" / "case.experimentspec"
out["runner_default_in_install"] = status(
    generate_experiment_runner(ExperimentGenerationRequest(path=installed_experiment))
)
installed_runner = install / "experiments" / "shipped_runner.py"
out["notebook_default_in_install"] = status(
    plan_experiment_notebook_generation(
        ExperimentNotebookGenerationRequest(runner_path=installed_runner)
    )
)
out["model_explicit_in_install"] = status(
    generate_model_from_spec(
        ModelGenerationRequest(path=installed_spec, output_dir=installed_spec.parent)
    )
)

out["developer_modules_loaded"] = sorted(
    name for name in sys.modules if name.split(".")[0] in {"scripts", "tools"}
)
out["sys_path_unchanged"] = sys.path == sys_path_before
out["models_path_unchanged"] = list(models.models_py.__path__) == models_path_before
out["install_files"] = sorted(
    p.relative_to(install).as_posix() for p in install.rglob("*") if p.is_file()
)
print(json.dumps(out))
'''


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _build_layout(base: Path) -> None:
    project = base / "project"
    install = base / "install" / "app"
    model_text = MODEL_SPEC.read_text(encoding="utf-8")
    _write(project / "models" / "models_py" / "two_comp_depot.modelspec", model_text)
    _write(project / "experiments" / "case.experimentspec", INTERNAL_SPEC)
    _write(project / "experiments" / "external.experimentspec", EXTERNAL_SPEC)
    _write(install / "models" / "models_py" / "two_comp_depot.modelspec", model_text)
    _write(install / "experiments" / "case.experimentspec", INTERNAL_SPEC)
    _write(install / "experiments" / "shipped_runner.py", '"""Generated runner."""\n')


def test_services_generate_into_the_project_without_scripts_or_tools(tmp_path: Path) -> None:
    _build_layout(tmp_path)
    child = _write(tmp_path / "child_probe.py", _CHILD)
    workdir = tmp_path / "elsewhere"
    workdir.mkdir()
    env = {key: value for key, value in os.environ.items() if key != "PYTHONPATH"}

    completed = subprocess.run(
        [sys.executable, str(child), str(tmp_path)],
        cwd=workdir,
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=240,
    )

    assert completed.returncode == 0, completed.stdout + completed.stderr
    out = json.loads(completed.stdout.strip().splitlines()[-1])
    project = tmp_path / "project"

    expected_written = {
        "model": project / "models" / "models_py" / "two_comp_depot.py",
        "runner": project / "experiments" / "case.py",
        "scaffold": project / "experiments" / "external.py",
        "driver": project / "experiments" / "external_real_demo.py",
        "notebook": project / "experiments" / "case.ipynb",
        "notebook_external_real": project / "notebooks" / "external_real.ipynb",
    }
    for key, path in expected_written.items():
        assert out[key]["status"] == "written", (key, out[key])
        assert Path(out[key]["path"]) == path, key
        assert path.is_file(), key

    scaffold = expected_written["scaffold"].read_text(encoding="utf-8")
    assert "run_external_experiment_spec_file" in scaffold
    driver = expected_written["driver"].read_text(encoding="utf-8")
    assert "import external as scaffold" in driver

    for key in ("model_default_in_install", "runner_default_in_install", "notebook_default_in_install"):
        assert out[key]["status"] == "blocked", (key, out[key])
        assert out[key]["failure_kind"] == "protected_output", key
        assert "inside the PyxCybSim installation" in out[key]["message"], key
    assert out["model_explicit_in_install"]["status"] == "written"

    assert out["install_files"] == [
        "experiments/case.experimentspec",
        "experiments/shipped_runner.py",
        "models/models_py/two_comp_depot.modelspec",
        "models/models_py/two_comp_depot.py",
    ]
    assert out["developer_modules_loaded"] == []
    assert out["sys_path_unchanged"] is True
    assert out["models_path_unchanged"] is True


def test_real_driver_generation_does_not_execute_the_scaffold(tmp_path: Path) -> None:
    spec = _write(tmp_path / "external.experimentspec", EXTERNAL_SPEC)
    _write(tmp_path / "external.py", 'raise RuntimeError("scaffold executed")\n')
    from gui.pyxcybsim_workbench.viewmodels.experiment_generation import ExperimentRunnerKind

    result = generate_experiment_runner(
        ExperimentGenerationRequest(path=spec, runner_kind=ExperimentRunnerKind.EXTERNAL_REAL_DRIVER)
    )

    assert result.ok, result.message
    assert "external" not in sys.modules
    assert result.plan is not None
    assert result.plan.generated_path == tmp_path / "external_real_demo.py"


def test_model_header_paths_are_relative_to_the_project_root(tmp_path: Path) -> None:
    project = tmp_path / "project"
    spec = _write(project / "models" / "models_py" / "two_comp_depot.modelspec", MODEL_SPEC.read_text(encoding="utf-8"))

    result = generate_model_from_spec(ModelGenerationRequest(path=spec, project_root=project))

    assert result.status is ModelGenerationActionStatus.WRITTEN
    assert result.plan is not None and result.plan.generated_path is not None
    header = result.plan.generated_path.read_text(encoding="utf-8")
    assert "Source spec: models/models_py/two_comp_depot.modelspec" in header
    assert "Destination module: models/models_py/two_comp_depot.py" in header
    assert str(tmp_path) not in header


def test_service_provenance_names_core_api_and_cli_equivalent(tmp_path: Path) -> None:
    project = tmp_path / "project"
    spec = _write(project / "models" / "models_py" / "two_comp_depot.modelspec", MODEL_SPEC.read_text(encoding="utf-8"))
    experiment = _write(project / "experiments" / "case.experimentspec", INTERNAL_SPEC)

    model = generate_model_from_spec(ModelGenerationRequest(path=spec))
    runner = generate_experiment_runner(ExperimentGenerationRequest(path=experiment))
    assert runner.plan is not None and runner.plan.generated_path is not None
    notebook = generate_experiment_notebook(
        ExperimentNotebookGenerationRequest(runner_path=runner.plan.generated_path)
    )

    expected = {
        "model": (
            model,
            "core.models_py.specs.generation.generate_model_module",
            "scripts/modelspec_generate.py",
        ),
        "runner": (
            runner,
            "core.scenarios.experiment_specs.scaffolds.runner.write_experiment_runner",
            "scripts/experimentspec_generate.py",
        ),
        "notebook": (
            notebook,
            "core.scenarios.experiment_specs.scaffolds.notebook.write_notebook_from_runner",
            "scripts/experimentspec_py_to_notebook.py",
        ),
    }
    for key, (result, tool, cli) in expected.items():
        assert result.plan is not None, key
        provenance = dict(result.plan.provenance)
        assert provenance["tool"] == tool, key
        assert provenance["cli_equivalent"] == cli, key
    runner_source = runner.plan.generated_path.read_text(encoding="utf-8")
    assert "Generated by `scripts/experimentspec_generate.py`." in runner_source


def test_current_stale_missing_classification_is_unchanged(tmp_path: Path) -> None:
    project = tmp_path / "project"
    spec = _write(project / "models" / "models_py" / "two_comp_depot.modelspec", MODEL_SPEC.read_text(encoding="utf-8"))
    experiment = _write(project / "experiments" / "case.experimentspec", INTERNAL_SPEC)
    module = spec.parent / "two_comp_depot.py"
    runner_path = experiment.with_suffix(".py")

    assert classify_generated_model_status(spec, module) is GeneratedModelOutputStatus.MISSING
    assert (
        classify_generated_experiment_artifact_status(experiment, runner_path)
        is GeneratedExperimentArtifactStatus.MISSING
    )

    generate_model_from_spec(ModelGenerationRequest(path=spec))
    generate_experiment_runner(ExperimentGenerationRequest(path=experiment))
    for source in (spec, experiment):
        stamp = source.stat().st_mtime - 10
        os.utime(source, (stamp, stamp))
    assert classify_generated_model_status(spec, module) is GeneratedModelOutputStatus.CURRENT
    assert (
        classify_generated_experiment_artifact_status(experiment, runner_path)
        is GeneratedExperimentArtifactStatus.CURRENT
    )

    for source, output in ((spec, module), (experiment, runner_path)):
        stamp = output.stat().st_mtime + 10
        os.utime(source, (stamp, stamp))
    assert classify_generated_model_status(spec, module) is GeneratedModelOutputStatus.STALE
    assert (
        classify_generated_experiment_artifact_status(experiment, runner_path)
        is GeneratedExperimentArtifactStatus.STALE
    )

    replan = plan_model_generation(ModelGenerationRequest(path=spec))
    assert replan.plan is not None
    assert replan.plan.output_status is GeneratedModelOutputStatus.OVERWRITE_REQUIRED


def test_generated_outputs_stay_read_only_and_detach_stays_advanced_only(tmp_path: Path) -> None:
    project = tmp_path / "project"
    spec = _write(project / "models" / "models_py" / "two_comp_depot.modelspec", MODEL_SPEC.read_text(encoding="utf-8"))
    experiment = _write(project / "experiments" / "case.experimentspec", INTERNAL_SPEC)
    for path in (spec, experiment):
        stamp = path.stat().st_mtime - 10
        os.utime(path, (stamp, stamp))

    generate_model_from_spec(ModelGenerationRequest(path=spec, project_root=project))
    generate_experiment_runner(ExperimentGenerationRequest(path=experiment))
    generate_experiment_notebook(
        ExperimentNotebookGenerationRequest(runner_path=experiment.with_suffix(".py"))
    )

    generated = {
        spec.parent / "two_comp_depot.py": spec,
        experiment.with_suffix(".py"): experiment,
        experiment.with_suffix(".ipynb"): experiment.with_suffix(".py"),
    }
    for path, source in generated.items():
        info = classify_source_status(path, project_root=project)
        assert info.status is SourceStatus.GENERATED, (path, info)
        assert info.source_path == source, path
        assert not info.is_editable_source, path
        policy = plan_artifact_action_policy(
            node_kind="artifact",
            artifact_kind=classify_artifact(path, project_root=project),
            source_status=info.status,
            path=path,
            authoritative_source_path=info.source_path,
        )
        assert policy.can_detach, path
        assert effective_can_detach(policy, "standard") is False, path
        assert effective_can_detach(policy, "advanced") is True, path


def test_explicit_output_overrides_are_still_honoured(tmp_path: Path) -> None:
    spec = _write(tmp_path / "src" / "two_comp_depot.modelspec", MODEL_SPEC.read_text(encoding="utf-8"))
    experiment = _write(tmp_path / "src" / "case.experimentspec", INTERNAL_SPEC)

    model = generate_model_from_spec(ModelGenerationRequest(path=spec, output_dir=tmp_path / "gen"))
    runner = generate_experiment_runner(
        ExperimentGenerationRequest(path=experiment, output_dir=tmp_path / "runners")
    )
    assert runner.plan is not None and runner.plan.generated_path is not None
    notebook = generate_experiment_notebook(
        ExperimentNotebookGenerationRequest(
            runner_path=runner.plan.generated_path,
            output_path=tmp_path / "nb" / "case.ipynb",
        )
    )

    assert model.plan is not None and model.plan.generated_path == tmp_path / "gen" / "two_comp_depot.py"
    assert runner.plan.generated_path == tmp_path / "runners" / "case.py"
    assert notebook.plan is not None and notebook.plan.generated_path == tmp_path / "nb" / "case.ipynb"
    assert not (spec.parent / "two_comp_depot.py").exists()
    assert not experiment.with_suffix(".py").exists()
    document = json.loads((tmp_path / "nb" / "case.ipynb").read_text(encoding="utf-8"))
    sources = "".join(cell["source"] for cell in document["cells"])
    assert 'RUNNER_PATH = Path("../runners/case.py")' in sources
