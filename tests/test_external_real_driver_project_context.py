"""Follow-up #4 (G2): relative external paths resolve against the owning project."""

from __future__ import annotations

import importlib
from pathlib import Path
from types import SimpleNamespace

import pytest

from core.config import paths as config_paths
from core.config.project_context import (
    ProjectContextError,
    project_context_for_source,
    resolve_declared_path,
)
from core.models_mo.config import CYBSIM_LIB_ENV, project_root
from core.models_mo.external_adapter import (
    ExternalModelRef,
    ExternalSimulationOutcome,
    ExternalVariableRef,
)
from core.models_mo.om_runtime import OMSimulationRequest
from core.scenarios.experiment_specs import external_execution

pytestmark = pytest.mark.sandbox

REPO_ROOT = Path(__file__).resolve().parents[1]
helper = importlib.import_module("core.models_mo.external_real_driver")


@pytest.fixture
def distributed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """A simulated distributed install plus a marked user project outside it."""

    install = (tmp_path / "install").resolve()
    install.mkdir()
    monkeypatch.setattr(config_paths, "installation_root", lambda: install)
    monkeypatch.setattr(config_paths, "PROJECT_ROOT", install)
    monkeypatch.delenv(CYBSIM_LIB_ENV, raising=False)
    project = (tmp_path / "user_project").resolve()
    (project / ".pyxcybsim").mkdir(parents=True)
    (project / ".pyxcybsim" / "config.json").write_text("{}\n", encoding="utf-8")
    spec = project / "experiments" / "external.experimentspec"
    spec.parent.mkdir()
    spec.write_text("EXPERIMENT: X\nVERSION: 1.1\n", encoding="utf-8")
    return SimpleNamespace(install=install, project=project, spec=spec)


def _outside(path: Path, install: Path) -> None:
    assert not Path(path).resolve().is_relative_to(install), path


def test_each_relative_path_class_resolves_into_the_user_project(distributed) -> None:
    context = project_context_for_source(distributed.spec)
    assert context is not None and context.root == distributed.project
    options = helper.RealExternalDriverOptions(output_dir_name="demo_driver")

    resolved = {
        "package": helper._resolve_package_path("CybSim/package.mo", context=context),
        "default package": helper._resolve_package_path(None, context=context),
        "fmu": helper._resolve_fmu_path("models/fmu/demo.fmu", context=context),
        "working directory": helper._resolve_working_directory(
            "om_runs/demo", options=options, context=context
        ),
        "default output": helper._resolve_working_directory(None, options=options, context=context),
    }

    project = distributed.project
    assert resolved == {
        "package": project / "CybSim" / "package.mo",
        "default package": project / "CybSim" / "package.mo",
        "fmu": project / "models" / "fmu" / "demo.fmu",
        "working directory": project / "om_runs" / "demo",
        "default output": project / "experiments" / "generated_outputs" / "direct_om"
        / "demo_driver" / "om_work",
    }
    for path in resolved.values():
        _outside(path, distributed.install)


def test_absolute_paths_and_cybsim_lib_are_kept(distributed, monkeypatch, tmp_path) -> None:
    context = project_context_for_source(distributed.spec)
    absolute = (tmp_path / "elsewhere" / "model.fmu").resolve()
    assert helper._resolve_fmu_path(absolute, context=context) == absolute
    library = (tmp_path / "cybsim_lib").resolve()
    monkeypatch.setenv(CYBSIM_LIB_ENV, str(library))
    assert helper._resolve_package_path(None, context=context) == library / "package.mo"


def test_a_sourceless_spec_never_resolves_relative_paths_into_the_install(distributed) -> None:
    with pytest.raises(ProjectContextError, match="installation is never used"):
        resolve_declared_path("models/demo.fmu", context=None, what="fmu_path")
    options = helper.RealExternalDriverOptions(output_dir_name="demo_driver")
    with pytest.raises(ProjectContextError):
        helper._resolve_working_directory(None, options=options, context=None)


def test_checkout_keeps_the_repository_root_as_the_base() -> None:
    spec = REPO_ROOT / "experiments" / "tutorial" / "bicmpk" / "external_om_bicmpk_single_run.experimentspec"
    context = project_context_for_source(spec)
    assert context is not None and context.root == REPO_ROOT == project_root()
    assert helper._resolve_package_path("CybSim/package.mo", context=context) == (
        project_root() / "CybSim" / "package.mo"
    ).resolve()
    # A source-less spec in a checkout keeps the pre-#4 repository-root base.
    assert resolve_declared_path("CybSim/package.mo", context=None, what="package") == (
        project_root() / "CybSim" / "package.mo"
    ).resolve()


class _Scaffold:
    """A scaffold whose spec file lives in the user project; paths are declared relative."""

    def __init__(self, spec_path: Path, *, backend: str):
        self.SPEC_PATH = spec_path
        self.backend = backend

    def prepare(self):
        model = SimpleNamespace(
            backend=SimpleNamespace(value=self.backend),
            package_path="CybSim/package.mo" if self.backend == "openmodelica" else None,
            fmu_path="models/fmu/demo.fmu" if self.backend == "fmu" else None,
            model_class="Demo.Model",
            model_knowledge_id=None,
            model_id="demo",
        )
        lowered = SimpleNamespace(
            model=model,
            runtime=SimpleNamespace(parameter_overrides={}),
            variables=(SimpleNamespace(source="x", output_name="x"),),
        )
        return SimpleNamespace(name="Demo", source_name=str(self.SPEC_PATH)), lowered

    def run(self, *, build_dataset, build_exports, om_runner=None, fmu_runner=None):
        if self.backend == "fmu":
            return SimpleNamespace(outcome=fmu_runner("models/fmu/demo.fmu", start_time=0.0))
        request = OMSimulationRequest(
            model_class="Demo.Model",
            variables=("x",),
            start_time=0.0,
            stop_time=1.0,
            number_of_intervals=1,
            label="demo",
        )
        return SimpleNamespace(outcome=om_runner(request))


def _outcome() -> ExternalSimulationOutcome:
    return ExternalSimulationOutcome(
        t=(0.0, 1.0),
        values={"x": (1.0, 2.0)},
        variables=(ExternalVariableRef(external_name="x", name="x", role="output"),),
        model=ExternalModelRef(name="Demo.Model", backend_family="openmodelica"),
        backend_name="fake",
        provenance={},
    )


def test_real_driver_om_route_uses_the_project_for_package_and_output(
    distributed, monkeypatch, capsys
) -> None:
    package = distributed.project / "CybSim" / "package.mo"
    package.parent.mkdir()
    package.write_text("package CybSim\nend CybSim;\n", encoding="utf-8")
    seen = {}

    def fake_request(request, *, package_mo, options):
        seen["package"] = package_mo
        seen["working_directory"] = Path(request.working_directory)
        return _outcome()

    monkeypatch.setattr(helper, "_module_available", lambda name: True)
    monkeypatch.setattr(helper, "_run_real_om_request", fake_request)
    options = helper.RealExternalDriverOptions(output_dir_name="demo_driver")
    report = helper.run_report_from_scaffold(_Scaffold(distributed.spec, backend="openmodelica"),
                                             options=options)

    assert report.status == "passed", report.reason
    assert seen["package"] == package.resolve()
    assert seen["working_directory"] == (
        distributed.project / "experiments" / "generated_outputs" / "direct_om" / "demo_driver"
        / "om_work"
    )
    for path in seen.values():
        _outside(path, distributed.install)
    assert report.evidence["PROJECT_ROOT"] == str(distributed.project)
    helper.print_report(report)
    assert f"PROJECT_ROOT={distributed.project}" in capsys.readouterr().out


def test_real_driver_fmu_route_uses_the_project_for_the_fmu(distributed, monkeypatch) -> None:
    fmu = distributed.project / "models" / "fmu" / "demo.fmu"
    fmu.parent.mkdir(parents=True)
    fmu.write_bytes(b"fake")
    seen = {}

    def fake_fmu_request(fmu_path, *, options, **kwargs):
        seen["fmu"] = Path(fmu_path)
        return _outcome()

    monkeypatch.setattr(helper, "_module_available", lambda name: True)
    monkeypatch.setattr(helper, "_run_real_fmu_request", fake_fmu_request)
    report = helper.run_report_from_scaffold(
        _Scaffold(distributed.spec, backend="fmu"),
        options=helper.RealExternalDriverOptions(output_dir_name="demo_driver"),
    )

    assert report.status == "passed", report.reason
    assert seen["fmu"] == fmu.resolve()
    assert report.evidence["FMU"] == str(fmu.resolve())


FMU_SPEC = """\
EXPERIMENT: DefaultRunnerFmu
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


def _om_spec_text() -> str:
    text = (REPO_ROOT / "experiments" / "tutorial" / "bicmpk"
            / "external_om_bicmpk_single_run.experimentspec").read_text(encoding="utf-8")
    assert "  package_path = CybSim/package.mo\n" in text
    return text.replace(
        "  query_variable_metadata = false\n",
        "  query_variable_metadata = false\n  working_directory = om_runs/demo\n",
    )


def _fake_outcome(variables) -> ExternalSimulationOutcome:
    return ExternalSimulationOutcome(
        t=(0.0, 1.0),
        values={variable.name: (1.0, 2.0) for variable in variables},
        variables=tuple(variables),
        model=ExternalModelRef(name="Demo", backend_family="external"),
        backend_name="fake",
        provenance={},
    )


def test_default_fmu_runner_gets_the_project_path_not_the_cwd(
    distributed, monkeypatch, tmp_path
) -> None:
    """Review round 1: the default (non-injected) runner route resolves in the project too."""

    spec = distributed.spec.with_name("fmu.experimentspec")
    spec.write_text(FMU_SPEC, encoding="utf-8")
    seen = {}

    def fake_run_fmu_external(fmu_path, **kwargs):
        seen["fmu"] = Path(fmu_path)
        return _fake_outcome(kwargs["requested_outputs"])

    monkeypatch.setattr(external_execution, "run_fmu_external", fake_run_fmu_external)
    monkeypatch.chdir(tmp_path)
    external_execution.run_external_experiment_spec_file(
        spec, build_dataset=False, build_exports=False
    )
    assert seen["fmu"] == distributed.project / "models" / "ryu2022.fmu"
    _outside(seen["fmu"], distributed.install)


def test_default_om_runner_gets_project_package_and_working_directory(
    distributed, monkeypatch, tmp_path
) -> None:
    spec = distributed.spec.with_name("om.experimentspec")
    spec.write_text(_om_spec_text(), encoding="utf-8")
    seen = {}

    def fake_run_om_external(request):
        seen["package"] = Path(request.cybsim_package)
        seen["working_directory"] = Path(request.working_directory)
        variables = [
            ExternalVariableRef(external_name=v.name, name=v.output_name, role="output")
            for v in request.variables
        ]
        return _fake_outcome(variables)

    monkeypatch.setattr(external_execution, "run_om_external", fake_run_om_external)
    monkeypatch.chdir(tmp_path)
    external_execution.run_external_experiment_spec_file(
        spec, build_dataset=False, build_exports=False
    )
    assert seen == {
        "package": distributed.project / "CybSim" / "package.mo",
        "working_directory": distributed.project / "om_runs" / "demo",
    }


def test_an_injected_runner_still_receives_the_declaration_as_written(distributed) -> None:
    spec = distributed.spec.with_name("fmu.experimentspec")
    spec.write_text(FMU_SPEC, encoding="utf-8")
    seen = {}

    def injected(fmu_path, **kwargs):
        seen["fmu"] = fmu_path
        return _fake_outcome(kwargs["requested_outputs"])

    external_execution.run_external_experiment_spec_file(
        spec, fmu_runner=injected, build_dataset=False, build_exports=False
    )
    assert seen["fmu"] == "models/ryu2022.fmu"


def test_a_source_label_that_is_not_a_file_has_no_project(distributed, monkeypatch) -> None:
    """Review round 1: a bare label never derives a project from the cwd."""

    monkeypatch.chdir(distributed.project)
    assert project_context_for_source("inline") is None
    assert project_context_for_source("<buffer>") is None
    relative = Path("experiments") / distributed.spec.name
    context = project_context_for_source(relative)
    assert context is not None and context.root == distributed.project


def test_replacing_request_fields_keeps_a_non_uniform_output_grid() -> None:
    """Review round 2: replacing a path must never change the simulation time grid."""

    from core.models_mo.om_runtime import replace_om_request

    grid = (0.0, 0.1, 0.5, 2.0)
    request = OMSimulationRequest(
        model_class="Demo.Model", variables=("x",), start_time=0.0, stop_time=2.0,
        output_times=grid, label="demo",
    )
    replaced = replace_om_request(request, working_directory="elsewhere")
    assert tuple(replaced.output_times) == grid
    assert replaced.working_directory == Path("elsewhere")

    uniform = OMSimulationRequest(
        model_class="Demo.Model", variables=("x",), start_time=0.0, stop_time=2.0,
        number_of_intervals=4, label="demo",
    )
    kept = replace_om_request(uniform, working_directory="elsewhere")
    assert tuple(kept.output_times) == tuple(uniform.output_times)
    assert kept.number_of_intervals == uniform.number_of_intervals == 4


TRAJECTORY_SPEC = """\
EXPERIMENT: ExternalExpressionInput
VERSION: 1.2

EXTERNAL_MODEL:
  backend = openmodelica
  model_class = CombiTimeTableSmoke.TableSignal
  package_path = core/models_mo/wrappers/CombiTimeTableSmoke/package.mo

EXTERNAL_RUNTIME:
  start_time = 0 h
  stop_time = 24 h
  number_of_intervals = 24
  time_unit = h

EXTERNAL_VARIABLES:
variable y:
  source = y
  alias = y
  role = observable
  required = true

EXTERNAL_INPUT_TRAJECTORIES:
kind = expression
sample = simulation_grid
interpolation = piecewise_constant
extrapolation = hold
wrapper_spec_id = combitimetable_smoke.table_signal
unit = mg/h
values:
  u_in = 10 mg/h * (1 + 0.5 * sin(time / 1 h))
"""


@pytest.mark.parametrize("declared_package", [
    "Models with spaces/package.mo",
    "core/models_mo/wrappers/CombiTimeTableSmoke/package.mo",
])
def test_input_trajectory_default_runner_honors_the_declared_project_package(
    distributed, monkeypatch, tmp_path, declared_package
) -> None:
    spec = distributed.spec.with_name("trajectory.experimentspec")
    spec.write_text(
        TRAJECTORY_SPEC.replace(
            "core/models_mo/wrappers/CombiTimeTableSmoke/package.mo", declared_package
        ),
        encoding="utf-8",
    )
    package = distributed.project / declared_package
    package.parent.mkdir(parents=True)
    package.touch()
    seen = {}

    def fake_run_om_external(request, **_kwargs):
        seen["package"] = Path(request.cybsim_package)
        assert request.model_class == "CombiTimeTableSmoke.TableSignal"
        assert request.provenance["cybsim_package"] == str(package)
        variables = [
            ExternalVariableRef(external_name=v.name, name=v.output_name, role="output")
            for v in request.variables
        ]
        return ExternalSimulationOutcome(
            t=request.output_times,
            values={v.name: tuple(0.0 for _ in request.output_times) for v in variables},
            variables=tuple(variables),
            model=ExternalModelRef(name=request.model_class, backend_family="openmodelica"),
            backend_name="fake",
            provenance={},
        )

    monkeypatch.setattr(external_execution, "run_om_external", fake_run_om_external)
    monkeypatch.chdir(tmp_path)
    external_execution.run_external_experiment_spec_file(
        spec, external_input_output_dir=tmp_path / "trajectories",
        build_dataset=False, build_exports=False,
    )
    assert seen["package"] == package
    _outside(seen["package"], distributed.install)


def test_missing_declared_trajectory_package_does_not_fall_back_to_registered_source(
    distributed, monkeypatch, tmp_path
) -> None:
    spec = distributed.spec.with_name("trajectory.experimentspec")
    spec.write_text(TRAJECTORY_SPEC, encoding="utf-8")
    relative = Path("core/models_mo/wrappers/CombiTimeTableSmoke/package.mo")
    registered = distributed.install / relative
    registered.parent.mkdir(parents=True)
    registered.touch()

    def missing_om_package(request):
        assert request.cybsim_package == distributed.project / relative
        raise FileNotFoundError(request.cybsim_package)

    monkeypatch.setattr(external_execution, "run_om_external", missing_om_package)
    with pytest.raises(FileNotFoundError, match="package.mo"):
        external_execution.run_external_experiment_spec_file(
            spec, external_input_output_dir=tmp_path / "trajectories"
        )


def test_distributed_trajectory_without_declared_package_requires_wrapper_file(distributed, tmp_path) -> None:
    spec = distributed.spec.with_name("trajectory.experimentspec")
    spec.write_text(
        TRAJECTORY_SPEC.replace("  package_path = core/models_mo/wrappers/CombiTimeTableSmoke/package.mo\n", ""),
        encoding="utf-8",
    )

    with pytest.raises(external_execution.ExperimentSpecExternalExecutionError,
                       match="Registered Modelica wrapper is unavailable.*EXTERNAL_MODEL package_path"):
        external_execution.run_external_experiment_spec_file(
            spec, external_input_output_dir=tmp_path / "trajectories"
        )


def test_a_declared_package_with_the_wrapper_spelling_stays_in_the_project(
    distributed, monkeypatch, tmp_path
) -> None:
    """Review round 3: only a registered wrapper binding may point at the distribution."""

    spec = distributed.spec.with_name("om_custom.experimentspec")
    spec.write_text(
        _om_spec_text().replace(
            "package_path = CybSim/package.mo",
            "package_path = core/models_mo/wrappers/custom/package.mo",
        ),
        encoding="utf-8",
    )
    seen = {}

    def fake_run_om_external(request):
        seen["package"] = Path(request.cybsim_package)
        variables = [
            ExternalVariableRef(external_name=v.name, name=v.output_name, role="output")
            for v in request.variables
        ]
        return _fake_outcome(variables)

    monkeypatch.setattr(external_execution, "run_om_external", fake_run_om_external)
    monkeypatch.chdir(tmp_path)
    external_execution.run_external_experiment_spec_file(
        spec, build_dataset=False, build_exports=False
    )
    assert seen["package"] == (
        distributed.project / "core" / "models_mo" / "wrappers" / "custom" / "package.mo"
    )


def test_input_trajectory_root_uses_the_same_project_base(distributed) -> None:
    lowered = SimpleNamespace(
        spec=SimpleNamespace(source_name=str(distributed.spec)),
        runtime=SimpleNamespace(working_directory="om_runs/demo"),
    )
    root = external_execution._external_input_output_root(lowered, output_dir=None)
    assert root == distributed.project / "om_runs" / "demo" / "external_input_trajectories"
    _outside(root, distributed.install)
