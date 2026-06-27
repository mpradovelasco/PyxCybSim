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


class _FakeScaffold:
    def __init__(self, package_path: Path):
        self.SPEC_PATH = package_path.parent / "demo.experimentspec"
        self.package_path = package_path
        self.run_calls: list[dict[str, object]] = []

    def prepare(self):
        lowered = SimpleNamespace(
            model=SimpleNamespace(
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
