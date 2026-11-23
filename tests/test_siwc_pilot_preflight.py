"""Synthetic controls behind the installed-pilot admission gate."""

from pathlib import Path
import socket
from types import SimpleNamespace

import pytest

from core.llm._codex_frames import ProtocolError
from gui.pyxcybsim_workbench.services import siwc_pilot_preflight as pilot


pytestmark = pytest.mark.sandbox


@pytest.mark.parametrize("admin", [False, True], ids=["standard", "deny-only-admin"])
def test_guest_identity_uses_effective_token_groups(monkeypatch, admin):
    monkeypatch.setattr(socket, "gethostname", lambda: "GUEST")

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
