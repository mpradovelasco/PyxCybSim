from __future__ import annotations

import builtins
import importlib
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from core.models_mo.external_adapter import (
    ExternalModelRef,
    ExternalSimulationOutcome,
    ExternalVariableRef,
)
from core.models_mo.om_runtime import OMSimulationRequest


pytestmark = pytest.mark.sandbox


def test_external_real_driver_import_does_not_import_ompython(monkeypatch: pytest.MonkeyPatch) -> None:
    sys.modules.pop("core.models_mo.external_real_driver", None)
    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "OMPython" or name.startswith("OMPython."):
            raise AssertionError("external real driver import attempted to import OMPython")
        if name == "fmpy" or name.startswith("fmpy."):
            raise AssertionError("external real driver import attempted to import fmpy")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)

    helper = importlib.import_module("core.models_mo.external_real_driver")

    assert hasattr(helper, "RealExternalDriverOptions")
    assert hasattr(helper, "run_report_from_scaffold")


def test_run_report_skips_when_ompython_is_unavailable(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    helper = importlib.import_module("core.models_mo.external_real_driver")
    scaffold = _FakeScaffold(_write_package(tmp_path))
    monkeypatch.setattr(helper, "_module_available", lambda name: False if name == "OMPython" else True)

    report = helper.run_report_from_scaffold(scaffold, options=_options(tmp_path))

    assert report.status == "skipped"
    assert "OMPython is not importable" in str(report.reason)
    assert report.evidence["MODEL_CLASS"] == "Demo.Model"
    assert report.evidence["MODEL_KNOWLEDGE_ID"] == "demo.knowledge"
    assert scaffold.run_calls == []


def test_run_report_skips_when_package_is_missing(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    helper = importlib.import_module("core.models_mo.external_real_driver")
    scaffold = _FakeScaffold(tmp_path / "missing" / "package.mo")
    monkeypatch.setattr(helper, "_module_available", lambda name: True)

    report = helper.run_report_from_scaffold(scaffold, options=_options(tmp_path))

    assert report.status == "skipped"
    assert "package.mo was not found" in str(report.reason)
    assert "PACKAGE" in report.evidence
    assert scaffold.run_calls == []


def test_run_report_passes_with_monkeypatched_real_runner_without_ompython_import(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    helper = importlib.import_module("core.models_mo.external_real_driver")
    scaffold = _FakeScaffold(_write_package(tmp_path))
    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "OMPython" or name.startswith("OMPython."):
            raise AssertionError("fake real-driver path attempted to import OMPython")
        return real_import(name, *args, **kwargs)

    def fake_real_request(request, *, package_mo, options):
        assert isinstance(request, OMSimulationRequest)
        assert package_mo.is_file()
        assert options.build_dataset is True
        return _outcome()

    monkeypatch.setattr(builtins, "__import__", guarded_import)
    monkeypatch.setattr(helper, "_module_available", lambda name: True)
    monkeypatch.setattr(helper, "_run_real_om_request", fake_real_request)

    report = helper.run_report_from_scaffold(scaffold, options=_options(tmp_path))

    assert report.status == "passed"
    assert report.result is not None
    assert scaffold.run_calls == [{"build_dataset": True, "build_exports": False}]
    assert report.evidence["N_TIMES"] == 2
    assert report.evidence["FIRST_VALUE"] == 1.0
    assert report.evidence["LAST_VALUE"] == 2.0
    assert report.evidence["RESULT_FILE"] == "demo_res.mat"
    assert report.evidence["WORKING_DIRECTORY"] == "demo_work"


def test_unexpected_backend_error_reports_failed_status_and_cli_exit(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    helper = importlib.import_module("core.models_mo.external_real_driver")
    scaffold = _FakeScaffold(_write_package(tmp_path))
    options = _options(tmp_path)

    def fake_real_request(_request, *, package_mo, options):
        raise RuntimeError("backend exploded")

    monkeypatch.setattr(helper, "_module_available", lambda name: True)
    monkeypatch.setattr(helper, "_run_real_om_request", fake_real_request)

    report = helper.run_report_from_scaffold(scaffold, options=options)
    assert report.status == "failed"
    assert "RuntimeError: backend exploded" == report.reason

    assert helper.main_from_scaffold(scaffold, options=options) == 1
    output = capsys.readouterr().out
    assert "RESULT=FAILED" in output
    assert "ERROR=RuntimeError: backend exploded" in output


def test_fmu_run_report_skips_when_fmpy_is_unavailable(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    helper = importlib.import_module("core.models_mo.external_real_driver")
    scaffold = _FakeFmuScaffold(_write_fmu(tmp_path))
    monkeypatch.setattr(helper, "_module_available", lambda name: False if name == "fmpy" else True)

    report = helper.run_report_from_scaffold(scaffold, options=_options(tmp_path))

    assert report.status == "skipped"
    assert "FMPy is not importable" in str(report.reason)
    assert report.evidence["BACKEND"] == "fmu"
    assert report.evidence["FMU"].endswith("demo.fmu")
    assert scaffold.run_calls == []


def test_fmu_run_report_skips_when_fmu_file_is_missing(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    helper = importlib.import_module("core.models_mo.external_real_driver")
    scaffold = _FakeFmuScaffold(tmp_path / "missing" / "demo.fmu")
    monkeypatch.setattr(helper, "_module_available", lambda name: True)

    report = helper.run_report_from_scaffold(scaffold, options=_options(tmp_path))

    assert report.status == "skipped"
    assert "FMU file not found" in str(report.reason)
    assert "FMU" in report.evidence
    assert scaffold.run_calls == []


def test_fmu_run_report_passes_with_monkeypatched_real_runner_without_fmpy_import(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    helper = importlib.import_module("core.models_mo.external_real_driver")
    scaffold = _FakeFmuScaffold(_write_fmu(tmp_path))
    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "fmpy" or name.startswith("fmpy."):
            raise AssertionError("fake FMU real-driver path attempted to import fmpy")
        return real_import(name, *args, **kwargs)

    def fake_real_fmu_request(fmu_path, *, options, **kwargs):
        assert Path(fmu_path).is_file()
        assert options.build_dataset is True
        assert kwargs["start_time"] == 0.0
        assert kwargs["stop_time"] == 1.0
        return _fmu_outcome(Path(fmu_path))

    monkeypatch.setattr(builtins, "__import__", guarded_import)
    monkeypatch.setattr(helper, "_module_available", lambda name: True)
    monkeypatch.setattr(helper, "_run_real_fmu_request", fake_real_fmu_request)

    report = helper.run_report_from_scaffold(scaffold, options=_options(tmp_path))

    assert report.status == "passed"
    assert scaffold.run_calls == [{"build_dataset": True, "build_exports": False}]
    assert report.evidence["BACKEND"] == "fmu"
    assert report.evidence["BACKEND_NAME"] == "fake-fmpy"
    assert report.evidence["N_TIMES"] == 2
    assert report.evidence["FIRST_VALUE"] == 10.0
    assert report.evidence["LAST_VALUE"] == 20.0
    assert report.evidence["FMU"].endswith("demo.fmu")


def test_fmu_unexpected_backend_error_reports_failed_status_and_cli_exit(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    helper = importlib.import_module("core.models_mo.external_real_driver")
    scaffold = _FakeFmuScaffold(_write_fmu(tmp_path))
    options = _options(tmp_path)

    def fake_real_fmu_request(_fmu_path, *, options, **kwargs):
        raise RuntimeError("fmu backend exploded")

    monkeypatch.setattr(helper, "_module_available", lambda name: True)
    monkeypatch.setattr(helper, "_run_real_fmu_request", fake_real_fmu_request)

    report = helper.run_report_from_scaffold(scaffold, options=options)
    assert report.status == "failed"
    assert "RuntimeError: fmu backend exploded" == report.reason

    assert helper.main_from_scaffold(scaffold, options=options) == 1
    output = capsys.readouterr().out
    assert "RESULT=FAILED" in output
    assert "ERROR=RuntimeError: fmu backend exploded" in output


class _FakeScaffold:
    def __init__(self, package_path: Path):
        self.SPEC_PATH = package_path.parent / "demo.experimentspec"
        self.package_path = package_path
        self.run_calls: list[dict[str, object]] = []

    def prepare(self):
        lowered = SimpleNamespace(
            model=SimpleNamespace(
                backend=SimpleNamespace(value="openmodelica"),
                package_path=self.package_path,
                model_class="Demo.Model",
                model_knowledge_id="demo.knowledge",
                model_id="demo_model",
            ),
            runtime=SimpleNamespace(parameter_overrides={"demo.p": "1.0"}),
            variables=(
                SimpleNamespace(
                    source="central.c[drug]",
                    output_name="central_drug",
                ),
            ),
        )
        return SimpleNamespace(name="DemoSpec"), lowered

    def run(self, *, om_runner, build_dataset: bool, build_exports: bool):
        self.run_calls.append(
            {
                "build_dataset": build_dataset,
                "build_exports": build_exports,
            }
        )
        request = OMSimulationRequest(
            model_class="Demo.Model",
            variables=("central.c[drug]",),
            start_time=0.0,
            stop_time=1.0,
            number_of_intervals=1,
            cybsim_package=self.package_path,
            parameter_overrides={"demo.p": "1.0"},
            query_variable_metadata=True,
            label="demo_model",
        )
        return SimpleNamespace(outcome=om_runner(request))


class _FakeFmuScaffold:
    def __init__(self, fmu_path: Path):
        self.SPEC_PATH = fmu_path.parent / "demo_fmu.experimentspec"
        self.fmu_path = fmu_path
        self.run_calls: list[dict[str, object]] = []

    def prepare(self):
        lowered = SimpleNamespace(
            model=SimpleNamespace(
                backend=SimpleNamespace(value="fmu"),
                fmu_path=self.fmu_path,
                model_id="demo_fmu_model",
            ),
            runtime=SimpleNamespace(parameter_overrides={"demo.k": "2.0"}),
            variables=(
                SimpleNamespace(
                    source="arterial.mass",
                    output_name="arterial_mass",
                ),
            ),
        )
        return SimpleNamespace(name="DemoFmuSpec"), lowered

    def run(self, *, fmu_runner, build_dataset: bool, build_exports: bool):
        self.run_calls.append(
            {
                "build_dataset": build_dataset,
                "build_exports": build_exports,
            }
        )
        outcome = fmu_runner(
            self.fmu_path,
            start_time=0.0,
            stop_time=1.0,
            output_interval=1.0,
            requested_outputs=("arterial.mass",),
            parameter_overrides={"demo.k": "2.0"},
            start_value_overrides={},
            backend_options={},
            label="demo_fmu_model",
            provenance={"case_id": "DemoFmuSpec"},
        )
        return SimpleNamespace(outcome=outcome)


def _options(tmp_path: Path):
    helper = importlib.import_module("core.models_mo.external_real_driver")
    return helper.RealExternalDriverOptions(
        output_dir_name="external_real_driver_test",
        output_dir=tmp_path / "out",
        result_prefix="demo_result",
        build_dataset=True,
        build_exports=False,
    )


def _write_package(tmp_path: Path) -> Path:
    package = tmp_path / "CybSim" / "package.mo"
    package.parent.mkdir(parents=True, exist_ok=True)
    package.write_text("package CybSim\nend CybSim;\n", encoding="utf-8")
    return package


def _write_fmu(tmp_path: Path) -> Path:
    fmu_path = tmp_path / "demo.fmu"
    fmu_path.write_bytes(b"not a real fmu; tests monkeypatch execution")
    return fmu_path


def _outcome() -> ExternalSimulationOutcome:
    variable = ExternalVariableRef(
        external_name="central.c[drug]",
        name="central_drug",
        role="output",
    )
    return ExternalSimulationOutcome(
        t=(0.0, 1.0),
        values={"central_drug": (1.0, 2.0)},
        variables=(variable,),
        model=ExternalModelRef(name="Demo.Model", backend_family="openmodelica"),
        backend_name="fake-openmodelica",
        provenance={
            "result_file": "demo_res.mat",
            "working_directory": "demo_work",
        },
    )


def _fmu_outcome(fmu_path: Path) -> ExternalSimulationOutcome:
    variable = ExternalVariableRef(
        external_name="arterial.mass",
        name="arterial_mass",
        role="output",
    )
    return ExternalSimulationOutcome(
        t=(0.0, 1.0),
        values={"arterial_mass": (10.0, 20.0)},
        variables=(variable,),
        model=ExternalModelRef(
            name="demo_fmu_model",
            backend_family="fmu",
            artifact_path=fmu_path,
        ),
        backend_name="fake-fmpy",
        provenance={
            "backend": "fake-fmpy",
            "fmu_path": str(fmu_path),
        },
    )
