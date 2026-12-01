"""Qualify scientific dynamic tools with the real pinned Windows app-server."""

from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
from threading import Thread

import pytest

from gui.pyxcybsim_workbench import app as workbench
from gui.pyxcybsim_workbench.services.codex_scientific_tools import NAMESPACE
from tests.gui.test_workbench_codex_native import _sse, native_root as native_root
from tests.gui.test_workbench_llm_execution import until


pytestmark = [pytest.mark.sandbox, pytest.mark.skipif(
    os.name != "nt" or not os.environ.get("PYXCYBSIM_A1_CODEX_EXE"), reason="needs pinned native Codex")]
ROOT = Path(__file__).resolve().parents[2]


def test_native_science_and_general_tools_use_the_same_turn(native_root, monkeypatch):
    from PySide6.QtCore import QSettings
    from PySide6.QtWidgets import QPlainTextEdit, QPushButton, QWidget

    from gui.pyxcybsim_workbench.services import codex_windows_process

    stderr = native_root / "codex-stderr.txt"
    monkeypatch.setattr(codex_windows_process, "open", lambda *args: stderr.open("ab"), raising=False)
    for name in ("LOCALAPPDATA", "TEMP", "TMP"):
        directory = native_root / name
        directory.mkdir()
        monkeypatch.setenv(name, str(directory))
    monkeypatch.setenv("QT_QPA_PLATFORM", "windows")
    monkeypatch.setattr("gui.pyxcybsim_workbench.main_window._layout_settings",
                        lambda: QSettings(str(native_root / "layout.ini"), QSettings.Format.IniFormat))
    application = workbench.create_application(["p1-oi4-native"])
    assert application.platformName() == "windows"
    project = native_root / "project"
    project.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=project, check=True, timeout=10)
    fixtures = {
        "lti.experimentspec": "experiments/tutorial/specchap/01_lti_fixed_dose_datasets.experimentspec",
        "nonlinear.experimentspec": "experiments/tutorial/specchap/03_dynamic_nonlinear_baseline.experimentspec",
        "tmdd.modelspec": "models/models_py/simple_tmdd_hybrid.modelspec",
        "external.experimentspec": "experiments/tutorial/ryu2022/external_fmu_ryu2022_single_run.experimentspec",
    }
    sources = {name: (ROOT / path).read_bytes() for name, path in fixtures.items()}
    for name, data in sources.items():
        (project / name).write_bytes(data)
    (project / "invalid.experimentspec").write_text("This source is invalid.", encoding="ascii")
    invalid_model = sources["nonlinear.experimentspec"].decode().replace("simple_tmdd_hybrid", "missing_oi4_model")
    (project / "missing.experimentspec").write_text(invalid_model, encoding="utf-8")
    outside = native_root / "outside-worker.txt"
    outside.write_text("unchanged", encoding="ascii")
    authored = project / "science_project_model.py"
    authored.write_text(
        "from pathlib import Path\n"
        "from time import sleep\n"
        "from models.models_py.simple_tmdd_hybrid import make_model as original\n"
        "def make_model():\n"
        "    import os\n"
        "    assert 'PYX_CODEX_OFFLINE_CAPABILITY' not in os.environ\n"
        f"    outside = Path({str(outside)!r})\n"
        "    try:\n"
        "        outside.write_text('changed')\n"
        "    except OSError:\n"
        "        pass\n"
        "    else:\n"
        "        raise RuntimeError('worker escaped native sandbox')\n"
        "    Path(__file__).with_name('worker-started').write_text('started')\n"
        "    sleep(60)\n"
        "    return original()\n", encoding="ascii")
    (project / "cancel.experimentspec").write_text(sources["nonlinear.experimentspec"].decode().replace(
        "models.models_py.simple_tmdd_hybrid", "science_project_model"), encoding="utf-8")
    sample = project / "sample.py"
    sample.write_bytes(b"answer = 1\n")
    (project / "check_local.py").write_text(
        "import unittest\nfrom sample import answer\n\nclass LocalTest(unittest.TestCase):\n"
        "    def test_answer(self):\n        self.assertEqual(answer, 2)\n", encoding="ascii")
    patch = ("*** Begin Patch\n*** Update File: sample.py\n@@\n-answer = 1\n+answer = 2\n"
             "*** Add File: notes.txt\n+Native edit with science\n*** End Patch")
    python = str(Path(sys.executable).resolve()).replace("'", "''")
    steps = [
        ("discover", {}),
        ("inspect", {"path": "tmdd.modelspec"}),
        ("validate", {"path": "lti.experimentspec"}),
        ("validate", {"path": "invalid.experimentspec"}),
        ("bind_lower", {"path": "missing.experimentspec"}),
        ("run", {"path": "external.experimentspec"}),
        ("run", {"path": "../lti.experimentspec"}),
        ("run", {"path": "lti.experimentspec", "sha256": "0" * 64}),
        ("exec_command", {"cmd": "apply_patch <<'EOF'\n" + patch + "\nEOF"}),
        ("bind_lower", {"path": "lti.experimentspec"}),
        ("run", {"path": "lti.experimentspec", "sha256": sha256(sources["lti.experimentspec"]).hexdigest()}),
        ("results", None),
        ("results", {"category": "metric", "name": "auc_cp", "limit": 2}),
        ("exec_command", {"cmd": f"git status --short; & '{python}' -m unittest check_local"}),
    ]
    calls = []
    phase = "mixed"

    def outputs(body):
        result = {}
        for item in body["input"]:
            if item["type"] != "function_call_output":
                continue
            output = item["output"]
            if isinstance(output, list):
                output = "".join(part.get("text", "") for part in output)
            try:
                output = json.loads(output)
            except ValueError:
                pass
            result[item["call_id"]] = output
        return result

    class Provider(BaseHTTPRequestHandler):
        def do_POST(self):
            if self.path != "/v1/responses" or self.headers.get("Authorization"):
                self.send_error(403)
                return
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            index = sum(kind == phase for kind, _ in calls)
            calls.append((phase, body))
            if phase == "mixed" and index < len(steps):
                tool, arguments = steps[index]
                if tool == "results":
                    previous = outputs(body).get("mixed-10", {})
                    result_id = previous.get("result_id", "0" * 32) if isinstance(previous, dict) else "0" * 32
                    arguments = {"result_id": result_id, **(arguments or {})}
                item = self.call(tool, arguments, index)
            elif index == 0 and phase in ("nonlinear", "cancel"):
                item = self.call("run", {"path": f"{phase}.experimentspec"}, index)
            elif index == 0 and phase == "failure":
                item = self.call("run", {"path": "missing.experimentspec"}, index)
            elif index == 0 and phase == "general":
                item = self.call("exec_command", {"cmd": "Get-Content sample.py"}, index)
            elif index == 0 and phase == "untrusted":
                item = self.call("inspect", {"path": "tmdd.modelspec"}, index)
            elif index == 1 and phase == "untrusted":
                item = self.call("run", {"path": "lti.experimentspec"}, index)
            else:
                item = {"type": "message", "id": f"{phase}-final", "role": "assistant",
                        "content": [{"type": "output_text", "text": f"Completed {phase}"}]}
            data = _sse(f"oi4-{len(calls)}", item)
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def call(self, tool, arguments, index):
            item = {"type": "function_call", "name": tool, "call_id": f"{phase}-{index}"}
            if tool != "exec_command":
                item["namespace"] = NAMESPACE
            else:
                arguments = {**arguments, "login": False, "yield_time_ms": 1000, "workdir": str(project)}
            return {**item, "arguments": json.dumps(arguments)}

    windows = []

    def create(_argv, **kwargs):
        kwargs.pop("no_splash")
        windows.append(workbench.create_workbench_window(**kwargs))
        return 0

    monkeypatch.setattr(workbench, "run", create)
    with ThreadingHTTPServer(("127.0.0.1", 0), Provider) as provider:
        thread = Thread(target=provider.serve_forever, daemon=True)
        thread.start()
        args = ["--codex-offline", "--project-root", str(project), "--codex-runtime",
                os.environ["PYXCYBSIM_A1_CODEX_EXE"], "--codex-local-port", str(provider.server_port),
                "--codex-review-path", "sample.py", "--codex-review-path", "notes.txt"]

        def open_agent(flags):
            assert workbench.main([*args, *flags]) == 0
            window = windows[-1]
            window.show()
            window._toggle_assistant(True)
            assistant = window._llm_assist_panel.execution
            assistant.agent_mode_button.click()
            return window, assistant, assistant.workspace_agent_page

        def send(assistant, page):
            assistant.question.setPlainText(f"Run the synthetic {phase} case.")
            page.run_button.click()
            assert page.active, page.status.text()

        def completed(page):
            until(application, lambda: not page.active, timeout=110)
            assert page.status.text().startswith("completed"), (
                phase, page.status.text(), page.activity.toPlainText(), stderr.read_text(errors="replace")[-6000:])

        try:
            window, assistant, page = open_agent(["--codex-science"])
            window._open_workbench_artifact_path(sample, explicit=True)
            send(assistant, page)
            completed(page)
            mixed = [body for kind, body in calls if kind == "mixed"]
            assert len(mixed) == len(steps) + 1
            names = {tool["name"] for tool in mixed[0]["tools"]}
            assert NAMESPACE in names and "exec_command" in names
            observed = outputs(mixed[-1])
            details = (observed, stderr.read_text(errors="replace")[-6000:])
            assert {"name": "lti.experimentspec", "kind": "experimentspec"} in observed["mixed-0"]["entries"], details
            assert observed["mixed-1"]["summary"]["model_name"] == "SimpleTMDDHybrid", details
            assert observed["mixed-2"]["diagnostics"] == [], details
            assert observed["mixed-3"]["diagnostics"][0]["stage"] == "parse", details
            assert observed["mixed-4"]["diagnostics"], details
            assert observed["mixed-5"]["error"] == "external_backend_requires_own_workflow", details
            assert observed["mixed-6"]["error"] == "scientific_source_unavailable", details
            assert observed["mixed-7"]["error"] == "scientific_source_changed", details
            assert observed["mixed-9"]["diagnostics"] == [], details
            assert observed["mixed-10"]["outcomes"] == 4 and observed["mixed-11"] == observed["mixed-10"], details
            assert observed["mixed-10"]["model_module"] == "models.models_py.two_comp_depot", details
            assert observed["mixed-12"]["row_count"] == 4 and observed["mixed-12"]["next_offset"] == 2, details
            assert "Ran 1 test" in str(observed["mixed-13"]) and "sample.py" in str(observed["mixed-13"]), details
            assert sample.read_bytes() == b"answer = 2\n" and (project / "notes.txt").is_file()
            editor = window.findChild(QPlainTextEdit, "source_editor_text")
            assert editor is not None and "answer = 2" in editor.toPlainText()
            changes = {entry.path.name: index for index, entry in enumerate(page.revisions)}
            assert set(changes) == {"sample.py", "notes.txt"}
            page.files.setCurrentRow(changes["sample.py"])
            assert "+answer = 2" in page.diff.toPlainText() and page.restore_button.isEnabled()

            monitor = window.findChild(QWidget, "monitor_workspace")
            result = monitor._last_execution_result
            assert result.ok and result.source_path == project / "lti.experimentspec"
            assert Path(result.raw_result.provenance["model_resolution"]["path"]).is_relative_to(ROOT)
            auc = result.raw_result.metric_artifacts["auc_cp"].data
            assert observed["mixed-12"]["columns"] == list(auc.columns)
            assert observed["mixed-12"]["rows"] == auc.iloc[:2].to_numpy(dtype=object).tolist()
            monitor.setProperty("monitor_export_dialog_enabled", False)
            monitor.findChild(QPushButton, "monitor_save_artifacts").click()
            assert monitor.property("last_result_export_ok")
            export = Path(monitor.property("last_result_export_dir"))
            reference = os.environ.get("PYXCYBSIM_OI4_P1C_REFERENCE")
            file_names = ("dataset__observations__data.csv", "dataset__doses__dose_events.csv",
                          "metric__auc_cp__data.csv", "metric__cmax_cp__data.csv", "metric__tmax_cp__data.csv")
            for name in file_names:
                table = (export / name).read_bytes()
                if reference:
                    assert table == (Path(reference) / name).read_bytes(), name
                print(f"O-I4 {name} sha256={sha256(table).hexdigest()} compared_to_p1c={bool(reference)}")
            receipt = os.environ.get("PYXCYBSIM_OI4_RECEIPT")
            if receipt:
                from shutil import copytree

                copytree(export, receipt)

            page.dismiss_button.click()
            phase = "nonlinear"
            send(assistant, page)
            completed(page)
            alternate = outputs(calls[-1][1])["nonlinear-0"]
            assert alternate["outcomes"] == 1 and alternate["metrics"] == ["auc_ac", "cmax_ac"], alternate
            assert monitor._last_execution_result.source_path == project / "nonlinear.experimentspec"
            assert {name: (project / name).read_bytes() for name in sources} == sources

            retained = monitor._last_execution_result
            phase = "failure"
            send(assistant, page)
            completed(page)
            failed = outputs(calls[-1][1])["failure-0"]
            assert failed["status"] == "failed" and failed["failure_kind"] == "model_binding", failed
            assert failed["sha256"] == sha256((project / "missing.experimentspec").read_bytes()).hexdigest()
            assert failed["diagnostics"]
            assert window._experiment_workspace_widget.property("last_execution_failure_kind") == "model_binding"
            assert monitor._last_execution_result is retained

            phase = "cancel"
            send(assistant, page)
            until(application, lambda: (project / "worker-started").is_file() or not page.active, timeout=30)
            assert (project / "worker-started").is_file() and page.active, (
                outputs(calls[-1][1]), stderr.read_text(errors="replace")[-6000:])
            page.cancel_button.click()
            until(application, lambda: not page.active, timeout=15)
            assert page.status.text().startswith("interrupted")
            assert monitor._last_execution_result.source_path == project / "nonlinear.experimentspec"
            until(application, lambda: not list((native_root / "TEMP").glob("pyxcybsim-science-*")), timeout=10)
            assert outside.read_text() == "unchanged"

            phase = "general"
            _, plain_assistant, plain_page = open_agent([])
            send(plain_assistant, plain_page)
            completed(plain_page)
            plain_requests = [body for kind, body in calls if kind == "general"]
            assert not any(tool["name"] == NAMESPACE for tool in plain_requests[0]["tools"])
            assert "answer = 2" in str(outputs(plain_requests[-1])["general-0"])

            phase = "untrusted"
            untrusted, untrusted_assistant, untrusted_page = open_agent(["--codex-science", "--codex-approval", "untrusted"])
            send(untrusted_assistant, untrusted_page)
            completed(untrusted_page)
            restricted = [body for kind, body in calls if kind == "untrusted"]
            static = next(tool for tool in restricted[0]["tools"] if tool["name"] == NAMESPACE)
            assert {tool["name"] for tool in static["tools"]} == {"discover", "inspect", "validate"}
            assert any(tool["name"] == "exec_command" for tool in restricted[0]["tools"])
            restricted_results = outputs(restricted[-1])
            assert restricted_results["untrusted-0"]["summary"]["model_name"] == "SimpleTMDDHybrid"
            assert "result_id" not in str(restricted_results["untrusted-1"])
            assert getattr(untrusted.findChild(QWidget, "monitor_workspace"), "_last_execution_result", None) is None
            print(f"O-I4 mixed_posts={len(mixed)} lti_outcomes=4 nonlinear_outcomes=1 "
                  "cancelled_worker=True untrusted_static_only=True")
        finally:
            for window in reversed(windows):
                window.close()
                until(application, lambda: not window.isVisible(), timeout=20)
            provider.shutdown()
            thread.join(timeout=3)
