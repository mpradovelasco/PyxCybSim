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


def test_input_trajectory_root_uses_the_same_project_base(distributed) -> None:
    lowered = SimpleNamespace(
        spec=SimpleNamespace(source_name=str(distributed.spec)),
        runtime=SimpleNamespace(working_directory="om_runs/demo"),
    )
    root = external_execution._external_input_output_root(lowered, output_dir=None)
    assert root == distributed.project / "om_runs" / "demo" / "external_input_trajectories"
    _outside(root, distributed.install)
