"""Synthetic controls behind the installed-pilot admission gate."""

from hashlib import sha256
import os
from pathlib import Path
import socket
from types import SimpleNamespace

import pytest

from core.llm._codex_frames import ProtocolError
from gui.pyxcybsim_workbench.services import siwc_pilot_preflight as pilot


pytestmark = pytest.mark.sandbox


@pytest.mark.parametrize("admin", [False, True], ids=["standard", "deny-only-admin"])
def test_guest_identity_uses_effective_token_groups(monkeypatch, admin):
    monkeypatch.setattr(pilot, "_netbios_computer_name", lambda: "GUEST")

    def whoami(args):
        if "/user" in args:
            return '"GUEST\\PyxS4D1","S-1-5-21-1-2-3-1001"'
        rows = ['"Users","Alias","S-1-5-32-545","Enabled group"']
        if admin:
            rows.append('"Administrators","Alias","S-1-5-32-544","Group used for deny only"')
        return "\n".join(rows)

    monkeypatch.setattr(pilot, "_utility", whoami)
    if admin:
        with pytest.raises(ProtocolError, match="standard_local"):
            pilot._standard_identity("D1")
    else:
        pilot._standard_identity("D1")
    with pytest.raises(ProtocolError, match="standard_local"):
        pilot._standard_identity("D2")


@pytest.mark.parametrize("hostname", ["356ae007-bec4-4098-b096-76d60251bbcd", "synthetic.guest.example"])
def test_local_sam_identity_does_not_depend_on_dns_hostname(monkeypatch, hostname):
    monkeypatch.setattr(socket, "gethostname", lambda: hostname)
    monkeypatch.setattr(pilot, "_netbios_computer_name", lambda: "SYNTHETIC-GUEST")
    user = ["SYNTHETIC-GUEST"]

    def whoami(args):
        if "/user" in args:
            return f'"{user[0]}\\PyxS4D2","S-1-5-21-1-2-3-1001"'
        return '"Users","Alias","S-1-5-32-545","Enabled group"'

    monkeypatch.setattr(pilot, "_utility", whoami)
    pilot._standard_identity("D2")
    user[0] = "OTHER-DOMAIN"
    with pytest.raises(ProtocolError, match="standard_local"):
        pilot._standard_identity("D2")


@pytest.mark.skipif(os.name != "nt", reason="Native Windows file handles")
def test_pre_oauth_admission_pins_code_mode_host(monkeypatch, tmp_path):
    monkeypatch.setattr(pilot, "_ROOT", tmp_path)
    monkeypatch.setattr(pilot, "_standard_identity", lambda form: None)
    monkeypatch.setattr(pilot, "_marker_acl", lambda form: None)
    (tmp_path / "D1.pilot").write_bytes(b"D1")
    runtime = tmp_path / "runtime"
    runtime.mkdir()
    for name, constant in (("codex.exe", "EXECUTABLE_HASH"), ("codex-command-runner.exe", "RUNNER_HASH"),
                           ("codex-code-mode-host.exe", "CODE_MODE_HOST_HASH")):
        data = name.encode("ascii")
        (runtime / name).write_bytes(data)
        monkeypatch.setattr(pilot, constant, sha256(data).hexdigest())
    pilot.check_guest("D1", runtime / "codex.exe")
    (runtime / "codex-code-mode-host.exe").write_bytes(b"different")
    with pytest.raises(ProtocolError, match="runtime_unverified"):
        pilot.check_guest("D1", runtime / "codex.exe")


def test_preflight_rejects_untrusted_guest_before_any_probe(tmp_path):
    def observed(*_, **__):
        pytest.fail("A probe started outside the installed guest.")

    with pytest.raises(ProtocolError):
        pilot.preflight("D1", tmp_path / "codex.exe", None, observed)


def test_redirect_control_and_network_listener_positive():
    pilot._redirect_control()

    class Tool:
        def __init__(self, connect):
            self.connect = connect

        def command(self, args):
            if self.connect:
                with socket.create_connection(("127.0.0.1", int(args[-1])), timeout=2):
                    pass
            return SimpleNamespace(exit_code=0, stdout="timeout")

    assert pilot._tool_network(Tool(False), Path("python.exe")) == "timeout"
    with pytest.raises(ProtocolError, match="unauthorized_connection"):
        pilot._tool_network(Tool(True), Path("python.exe"))
