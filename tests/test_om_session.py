from __future__ import annotations

import builtins
import importlib
import sys
from pathlib import Path

import pytest

from core.models_mo.om_session import (
    OMFMUExportRequest,
    OMSessionConfig,
    OMSessionController,
    quote_om_string,
)

pytestmark = pytest.mark.sandbox


class FakeOMSession:
    def __init__(self, responses: dict[str, object] | None = None):
        self.responses = dict(responses or {})
        self.calls: list[tuple[str, bool | None]] = []
        self.closed = False

    def sendExpression(self, expression: str, parsed: bool | None = None):
        self.calls.append((expression, parsed))
        response = self.responses.get(expression, True)
        if isinstance(response, Exception):
            raise response
        return response

    def close(self):
        self.closed = True


def test_om_session_module_imports_without_ompython(monkeypatch):
    for module_name in ("core.models_mo", "core.models_mo.om_session"):
        sys.modules.pop(module_name, None)

    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "OMPython" or name.startswith("OMPython."):
            raise AssertionError("import attempted to import OMPython")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)

    importlib.import_module("core.models_mo.om_session")


def test_real_session_creation_reports_missing_ompython_only_when_requested(monkeypatch):
    om_session = importlib.import_module("core.models_mo.om_session")
    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "OMPython" or name.startswith("OMPython."):
            raise ImportError("simulated missing OMPython")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)

    with pytest.raises(ModuleNotFoundError, match="OMPython is required"):
        om_session.create_ompython_session()


def test_send_returns_structured_success_and_exception_diagnostics():
    controller = OMSessionController(FakeOMSession({"getVersion()": "OpenModelica 1.x"}))

    result = controller.send("getVersion()")

    assert result.expression == "getVersion()"
    assert result.raw_response == "OpenModelica 1.x"
    assert result.success is None
    assert result.parsed_value == "OpenModelica 1.x"
    assert result.diagnostics == ()

    failing = OMSessionController(FakeOMSession({"bad()": RuntimeError("boom")})).send("bad()")
    assert failing.success is False
    assert failing.diagnostics[0].exception_type == "RuntimeError"
    assert failing.diagnostics[0].exception_message == "boom"


def test_false_results_can_be_normal_or_diagnostic():
    session = FakeOMSession({"isPartial(A)": False, "loadFile(\"missing.mo\")": False})
    controller = OMSessionController(session)

    normal = controller.send("isPartial(A)", false_is_error=False)
    assert normal.success is False
    assert normal.diagnostics == ()

    diagnostic = controller.send('loadFile("missing.mo")')
    assert diagnostic.success is False
    assert diagnostic.diagnostics
    assert diagnostic.diagnostics[0].expression == 'loadFile("missing.mo")'


def test_load_file_and_load_cybsim_use_package_mo_without_external_repo(tmp_path):
    package_mo = tmp_path / "package.mo"
    package_mo.write_text("package CybSim end CybSim;", encoding="utf-8")
    load_expr = f"loadFile({quote_om_string(package_mo.resolve())})"
    session = FakeOMSession({"loadModel(Modelica)": False, load_expr: True})
    controller = OMSessionController(
        session,
        config=OMSessionConfig(cybsim_package=package_mo, load_msl=True),
    )

    result = controller.load_cybsim()

    assert result.success is True
    assert result.expression == load_expr
    assert any(d.severity == "warning" for d in result.diagnostics)
    assert session.calls[0][0] == "loadModel(Modelica)"
    assert session.calls[1][0] == load_expr


def test_load_file_reports_missing_path_without_calling_session(tmp_path):
    session = FakeOMSession()
    result = OMSessionController(session).load_file(tmp_path / "missing.mo")

    assert result.success is False
    assert "not found" in result.diagnostics[0].message
    assert session.calls == []


def test_class_exists_uses_conservative_fallback_commands():
    session = FakeOMSession(
        {
            "existClass(CybSim.Example)": "unexpected",
            "checkModel(CybSim.Example)": "",
            "list(CybSim.Example)": "model CybSim.Example end CybSim.Example;",
        }
    )
    result = OMSessionController(session).class_exists("CybSim.Example")

    assert result.parsed_value is True
    assert [call[0] for call in session.calls] == [
        "existClass(CybSim.Example)",
        "checkModel(CybSim.Example)",
        "list(CybSim.Example)",
    ]


def test_list_candidate_models_filters_non_models_and_partials():
    session = FakeOMSession(
        {
            "getClassNames(CybSim.Test, recursive=true)": ["CybSim.Test.A", "CybSim.Test.B"],
            "isModel(CybSim.Test.A)": True,
            "isPartial(CybSim.Test.A)": False,
            "isModel(CybSim.Test.B)": True,
            "isPartial(CybSim.Test.B)": True,
        }
    )

    result = OMSessionController(session).list_candidate_models(("CybSim.Test",))

    assert result.parsed_value == ("CybSim.Test.A",)
    assert "list(" not in result.expression


def test_export_fmu_forms_command_and_restores_working_directory(tmp_path):
    out_dir = tmp_path / "fmu"
    expected = out_dir / "CybSim_Model__test.fmu"
    request = OMFMUExportRequest(
        model="CybSim.Model",
        out_dir=out_dir,
        suffix="test",
        fmu_type="cs",
        version="2.0",
        require_output_exists=False,
    )
    command = (
        'OpenModelica.Scripting.buildModelFMU(CybSim.Model, version="2.0", '
        'fmuType="cs", fileNamePrefix="CybSim_Model__test")'
    )
    session = FakeOMSession(
        {
            'OpenModelica.Scripting.cd("")': "C:/old",
            command: str(expected),
        }
    )

    result = OMSessionController(session).export_fmu(request)

    assert result.ok
    assert result.command == command
    assert result.expected_path == expected
    assert result.returned_path == expected
    assert result.produced_path == expected
    assert [call[0] for call in session.calls] == [
        'OpenModelica.Scripting.cd("")',
        f"OpenModelica.Scripting.cd({quote_om_string(out_dir.resolve())})",
        command,
        f"OpenModelica.Scripting.cd({quote_om_string(Path('C:/old'))})",
    ]


def test_close_releases_session_when_supported():
    session = FakeOMSession()
    OMSessionController(session).close()
    assert session.closed is True
