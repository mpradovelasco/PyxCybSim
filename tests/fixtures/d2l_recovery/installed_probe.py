"""Run the frozen D2-L sequence through installed Qt and a scripted loopback."""

from hashlib import file_digest, sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
from threading import Thread
from time import monotonic, sleep
from zipfile import ZipFile

from PySide6.QtWidgets import QMessageBox

from core import models_py
from gui.pyxcybsim_workbench import app as workbench
from gui.pyxcybsim_workbench.services.codex_local_runtime import LocalCodexRuntime
from gui.pyxcybsim_workbench.services.codex_scientific_tools import NAMESPACE

BASE = Path("C:/D2L")
PROJECT = BASE / "project"
PRODUCT = BASE / "Product"
PYTHON = PRODUCT / "python/python.exe"
GIT = BASE / "tools/git/git.exe"


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def run(binary, *args, check=True):
    return subprocess.run([binary, *args], cwd=PROJECT, check=check, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=30)


def responses(response_id, item):
    events = (
        {"type": "response.created", "response": {"id": response_id}},
        {"type": "response.output_item.done", "item": item},
        {"type": "response.completed", "response": {"id": response_id, "usage": {
            "input_tokens": 0, "input_tokens_details": None, "output_tokens": 0,
            "output_tokens_details": None, "total_tokens": 0}}},
    )
    return "".join(f"event: {event['type']}\ndata: {json.dumps(event)}\n\n" for event in events).encode("ascii")


def outputs(body):
    return {item["call_id"]: (
        item["output"] if isinstance(item["output"], str)
        else "".join(part.get("text", "") for part in item["output"]))
        for item in body["input"] if item["type"] == "function_call_output"}


def exercise(application, runtime, task, receipt):
    edit = ("$p = 'README.md'; $text = [IO.File]::ReadAllText($p); "
            "if (!$text.Contains('Qualification state: PENDING')) { exit 1 }; "
            "[IO.File]::WriteAllText($p, $text.Replace('Qualification state: PENDING', "
            "'Qualification state: PREPARED'), [Text.UTF8Encoding]::new($false))")
    test = "& 'C:/D2L/Product/python/python.exe' -B -m unittest discover -s . -p test_pilot.py -v"
    assert f"`{test}`" in task
    commands = [edit, test, "git diff -- README.md"]
    calls = []
    final = "D2-L recovery synthetic sequence complete."

    class Provider(BaseHTTPRequestHandler):
        def do_POST(self):
            if self.path != "/v1/responses" or self.headers.get("Authorization"):
                self.send_error(403)
                return
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            index = len(calls)
            calls.append(body)
            if index < len(commands):
                arguments = {"cmd": commands[index], "login": False, "yield_time_ms": 1000,
                             "workdir": str(PROJECT)}
                item = {"type": "function_call", "name": "exec_command", "call_id": f"step-{index}",
                        "arguments": json.dumps(arguments)}
            elif index == len(commands) and "Ran 1 test" in outputs(body).get("step-1", ""):
                item = {"type": "function_call", "namespace": NAMESPACE, "name": "bind_lower",
                        "call_id": "step-3", "arguments": '{"path":"fixture.experimentspec"}'}
            else:
                item = {"type": "message", "id": "terminal", "role": "assistant", "content": [
                    {"type": "output_text", "text": final, "annotations": []}]}
            payload = responses(f"synthetic-{index}", item)
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

    with ThreadingHTTPServer(("127.0.0.1", 0), Provider) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        runtime = LocalCodexRuntime(runtime.executable, server.server_port)
        binding = runtime.native_offline_binding(PROJECT, (Path("README.md"),), science=True)
        window = workbench.create_workbench_window(project_root=PROJECT, explicit_project_root=True,
                                                   workspace_agent_binding=binding)
        window.show()
        window._toggle_assistant(True)
        assistant = window._llm_assist_panel.execution
        assistant.agent_mode_button.click()
        page = assistant.workspace_agent_page
        approvals = []
        try:
            assistant.question.setPlainText(task)
            page.run_button.click()
            assert page.active
            deadline = monotonic() + 120
            while page.active and monotonic() < deadline:
                application.processEvents()
                dialog = application.activeModalWidget()
                if isinstance(dialog, QMessageBox) and dialog.objectName() == "codex_native_approval":
                    details = json.loads(dialog.detailedText())
                    assert details["command"] in commands and Path(details["cwd"]) == PROJECT
                    allow = next(button for button in dialog.buttons() if button.text() == "Allow once")
                    approvals.append(details["command"])
                    allow.click()
                sleep(0.01)
            assert not page.active and page.status.text().startswith("completed"), (
                page.status.text(), page.activity.toPlainText())
            assert final in page.output.toPlainText()
            assert len(calls) == 5
            initial = calls[0]["input"]
            user = [item for item in initial if item.get("role") == "user"]
            assert any(part.get("text") == task for item in user for part in item.get("content", []))
            details = outputs(calls[-1])
            assert "Ran 1 test" in details["step-1"] and "OK" in details["step-1"], details
            assert "+Qualification state: PREPARED" in details["step-2"], details
            bound = json.loads(details["step-3"])
            assert bound["diagnostics"] == [] and bound["path"] == "fixture.experimentspec", bound
            assert bound["sha256"] == digest(PROJECT / bound["path"])
            assert [entry.path.as_posix() for entry in page.revisions] == ["README.md"]
            receipt.update(synthetic_posts=len(calls), terminal="completed", final_text_observed=True,
                           test_passed=True, git_diff_observed=True, bind_lower=bound,
                           qt_reviewed_paths=["README.md"], native_approvals=len(approvals))
        finally:
            window.close()
            deadline = monotonic() + 18
            while window.isVisible() and monotonic() < deadline:
                application.processEvents()
                sleep(0.01)
            server.shutdown()
            thread.join(5)
            assert not window.isVisible() and not thread.is_alive()


def main(inputs, result):
    assert Path(sys.executable).resolve() == PYTHON
    assert Path(models_py.__file__).is_relative_to(PRODUCT) and Path(workbench.__file__).is_relative_to(PRODUCT)
    fixture = json.loads((inputs / "fixture-manifest.json").read_bytes())
    archive = inputs / "d2l-recovery-project.zip"
    assert digest(archive) == fixture["project_zip_sha256"]
    assert digest(inputs / "task.txt") == fixture["task_sha256"]
    PROJECT.mkdir()
    with ZipFile(archive) as package:
        assert sorted(package.namelist()) == sorted(fixture["project_sha256"])
        package.extractall(PROJECT)
    os.environ.update(PATH=f"{GIT.parent}{os.pathsep}{os.environ['PATH']}", GIT_CONFIG_GLOBAL="NUL",
                      GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0", QT_QPA_PLATFORM="windows")
    run(GIT, "init", "--quiet", "--template=")
    run(GIT, "config", "core.autocrlf", "false")
    run(GIT, "add", "--", *fixture["project_sha256"])
    run(GIT, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
        "-c", "commit.gpgSign=false", "commit", "-qm", "Synthetic baseline")
    assert not run(GIT, "status", "--porcelain").stdout and not run(GIT, "remote").stdout
    assert {name: digest(PROJECT / name) for name in fixture["project_sha256"]} == fixture["project_sha256"]
    env = run(PYTHON, "-B", "-c", "import json,sys; from pathlib import Path; print(json.dumps("
              "[bool(sys.flags.isolated), bool(sys.flags.safe_path),"
              "Path.cwd() in [Path(part).resolve() for part in sys.path]]))")
    pth = [line for line in (PYTHON.parent / "python312._pth").read_text().splitlines()
           if line.strip() and not line.lstrip().startswith("#")]
    assert json.loads(env.stdout) == [True, True, False] and pth == [
        "python312.zip", ".", "..\\app", "import site"], (env.stdout, pth)
    old = run(PYTHON, "-B", "-m", "unittest", "-v", "test_pilot.py", check=False)
    assert old.returncode == 1 and "No module named 'test_pilot'" in old.stderr
    direct = run(PYTHON, "-B", "-m", "unittest", "discover", "-s", ".", "-p", "test_pilot.py", "-v")
    assert direct.returncode == 0 and "Ran 1 test" in direct.stderr
    runtime = LocalCodexRuntime(BASE / "Codex/codex.exe", None)
    assert run(runtime.executable, "--version").stdout.strip() == "codex-cli 0.167.1"
    application = workbench.create_application(["d2l-recovery"])
    assert application.platformName() == "windows"
    rehearsal = runtime.managed_binding(PROJECT, (Path("README.md"),), rehearsal=True)
    with rehearsal.open_session(rehearsal.grant, lambda _: None) as session:
        account = session.native_account()
        assert account.kind is None and account.requires_authentication
    receipt = {"task_sha256": fixture["task_sha256"], "old_unittest_exit": old.returncode,
               "discovery_unittest_exit": direct.returncode, "rehearsal_no_dispatch": True,
               "embedded_python": str(PYTHON), "codex_version": "0.167.1"}
    exercise(application, runtime, (inputs / "task.txt").read_text(encoding="utf-8"), receipt)
    assert run(GIT, "status", "--porcelain", "--untracked-files=all").stdout.splitlines() == [" M README.md"]
    assert not run(GIT, "remote").stdout
    assert digest(PROJECT / "README.md") == fixture["expected_readme_sha256"]
    assert {name: digest(PROJECT / name) for name in fixture["project_sha256"] if name != "README.md"} == {
        name: value for name, value in fixture["project_sha256"].items() if name != "README.md"}
    result.write_text(json.dumps(receipt, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main(*(Path(arg).resolve() for arg in sys.argv[1:]))
