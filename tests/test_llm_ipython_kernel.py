"""Exercise the saved native Assistant smoke through real Jupyter messages."""
import json
import os
import re
import sys
from hashlib import sha256
from pathlib import Path

import pytest

pytestmark = pytest.mark.notebook
ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def execute_cell(tmp_path):
    pytest.importorskip("ipykernel")
    from jupyter_client import KernelManager
    from jupyter_client.kernelspec import KernelSpecManager

    kernel_dir = tmp_path / "kernels" / "pyx-native-smoke"
    kernel_dir.mkdir(parents=True)
    (kernel_dir / "kernel.json").write_text(json.dumps({
        "argv": [sys.executable, "-I", "-B", "-X", "utf8", "-m", "ipykernel_launcher", "-f", "{connection_file}"],
        "display_name": "Private native smoke kernel",
        "language": "python",
    }), encoding="utf-8")
    manager = KernelManager(
        kernel_name=kernel_dir.name,
        kernel_spec_manager=KernelSpecManager(kernel_dirs=[str(kernel_dir.parent)], ensure_native_kernel=False),
        connection_file=str(tmp_path / "connection.json"),
    )
    env = dict(os.environ, JUPYTER_NO_CONFIG="1", PYTHONIOENCODING="utf-8")
    for variable in ("IPYTHONDIR", "JUPYTER_CONFIG_DIR", "JUPYTER_DATA_DIR", "JUPYTER_RUNTIME_DIR"):
        env[variable] = str(tmp_path / variable)
    manager.start_kernel(cwd=str(tmp_path), env=env)
    client = manager.client()
    client.start_channels()

    def execute(source, *, expected_error=None):
        messages = []
        reply = client.execute_interactive(
            source, timeout=25, output_hook=messages.append, store_history=False, allow_stdin=False,
        )["content"]
        output = "".join(msg["content"]["text"] for msg in messages if msg["msg_type"] == "stream")
        errors = [msg["content"] for msg in messages if msg["msg_type"] == "error"]
        assert not any(msg["msg_type"] in {"display_data", "execute_result"} for msg in messages)
        if expected_error:
            assert reply["status"] == "error" and reply["ename"] == "UsageError", reply
            assert reply["traceback"] == [] and not errors
            assert expected_error in output and "Traceback" not in output
        else:
            assert reply["status"] == "ok" and not errors, (source, reply, output)
        assert "\x1b" not in output
        return output

    try:
        client.wait_for_ready(timeout=30)
        yield execute
    finally:
        client.stop_channels()
        manager.shutdown_kernel(now=True)


def test_saved_assistant_smoke_and_explicit_fake_send(execute_cell):
    run = execute_cell
    identity = run(f"""
import sys
from importlib.metadata import version
from importlib.util import find_spec
from pathlib import Path
from unittest.mock import patch
import core
from core.llm import ipython as extension

root = Path({str(ROOT)!r})
assert Path(core.__file__).resolve() == root / "core" / "__init__.py"
assert Path(extension.__file__).resolve() == root / "core" / "llm" / "ipython.py"
http_guard = patch("httpx.Client.send", side_effect=AssertionError("Unexpected HTTP transport"))
blocked_http = http_guard.start()
print("KERNEL", sys.executable, sys.version, type(get_ipython()).__name__)
print("VERSIONS", version("ipython"), version("ipykernel"), version("jupyter-client"))
print("SOURCE", core.__file__, extension.__file__)
print("JUPYTER_AI_INSTALLED", find_spec("jupyter_ai") is not None)
""")
    print(identity, end="")
    assert "ZMQInteractiveShell" in identity
    notebook = ROOT / "experiments/tests/native_ipython_assistant_smoke.ipynb"
    cells = json.loads(notebook.read_text(encoding="utf-8"))["cells"]
    outputs = {}
    for cell in cells:
        if cell["cell_type"] != "code":
            continue
        assert cell["outputs"] == [] and cell["execution_count"] is None
        cell_id = cell["id"]
        source = "".join(cell["source"])
        expected = {"empty": "[empty_magic_cell_body]", "stale": "[native_stale_preparation]"}.get(cell_id)
        outputs[cell_id] = run(source, expected_error=expected)
        if cell_id == "prepare":
            digest = run("""
from hashlib import sha256
print(sha256(assistant.pending.preview.serialized_messages.encode("utf-8")).hexdigest())
""").strip()
        if cell_id == "stale":
            run("assert assistant.pending is None and not calls")
    assert "question prepared" in outputs["prepare"] and "No request has been sent." in outputs["prepare"]
    assert "Destination: Local (offline fixture)" in outputs["prepare"]
    assert "review prepared request" in outputs["preview"]
    assert "Use λ and dC/dt" in outputs["preview"]
    assert "Exact serialized payload" not in outputs["prepare"] + outputs["preview"]
    audit = outputs["audit"].split("Exact serialized payload (JSON-escaped): ", 1)[1]
    assert sha256(json.loads(audit).encode("utf-8")).hexdigest() == digest
    assert "This cell is empty" in outputs["empty"]
    assert "No prepared request is available" in outputs["stale"]
    assert "No fake provider calls were made." in outputs["no-dispatch"]

    def send_from(review):
        return re.search(r"^  (%pyxllm send [0-9a-f]{64}(?: --confirm-remote)?)$", review, re.MULTILINE)[1]

    obsolete = send_from(outputs["preview"])
    current = send_from(outputs["new-preview"])
    assert obsolete != current and obsolete.split()[-1] in outputs["audit"]
    assert "changed or was discarded" in run(obsolete, expected_error="[native_stale_preparation]")
    run("assert not calls")
    assert "Fixture answer: λ represents a rate constant." in run(current)
    assert "Fixture answer: λ represents a rate constant." in run("%pyxllm result")
    run("assert calls == ['fake-pk-model']")

    run("""
from dataclasses import replace
remote_route = replace(route, runtime=replace(route.runtime, runtime="remote fixture",
    endpoint="https://fixture.invalid", locality=c.Locality.REMOTE, remote_tls_verified=True))
state.put(replace(profile, profile_id="offline-remote", kind=c.ProfileKind.CLOUD,
    generation=remote_route, allow_remote_egress=True))
user = state.read(c.StateOwner.USER)
user["privacy"]["allow_remote"] = True
state.save(c.StateOwner.USER, user)
""")
    run("%pyxllm prepare --profile offline-remote A public fixture question?")
    review = run("%pyxllm preview")
    remote_send = send_from(review)
    assert "Remote (remote fixture)" in review and remote_send.endswith(" --confirm-remote")
    assert "requires explicit confirmation" in run(
        remote_send.removesuffix(" --confirm-remote"), expected_error="[authorization_rejected]",
    )
    run("assert calls == ['fake-pk-model']")
    assert "Fixture answer:" in run(remote_send)
    run("""
assert calls == ["fake-pk-model", "fake-pk-model"]
assert not blocked_http.called
assert not any(name.startswith(("jupyter_ai", "PySide6", "gui.")) for name in sys.modules)
""")
    run("%unload_ext core.llm.ipython")
    run("assert get_ipython().find_line_magic('pyxllm') is None and assistant.pending is None")
    print("SAVED_SMOKE=PASS AUDIT_BYTES_MATCH=True EXPECTED_TRACEBACKS=0 FAKE_SENDS=2")
