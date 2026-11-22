"""Static checks of the profile sent to the pinned app-server."""

import tomllib
from pathlib import Path

import pytest

from core.llm.codex_agent import CodexSession
from tools.agent.a1_windows_profile_probe import PROFILE, STRICT, configuration

pytestmark = pytest.mark.sandbox


@pytest.mark.parametrize("backend", ["mxc", "elevated"])
def test_profile_preserves_development_and_protects_exact_roots(backend):
    home = Path(r"C:\Synthetic profile\codex")
    protected = Path(r"C:\Synthetic profile\credentials.txt")
    tool = Path(r"C:\Synthetic runtime\tools")
    config = tomllib.loads(configuration(backend, home, protected, [tool]))
    assert config["windows"]["sandbox"] == backend
    assert config["default_permissions"] == PROFILE
    assert config["approval_policy"] == "never"
    provider = config["model_providers"][config["model_provider"]]
    assert provider["requires_openai_auth"] is False
    assert provider["base_url"] == "http://127.0.0.1:1/v1"
    assert "sandbox_mode" not in config
    development = config["permissions"][PROFILE]
    assert development["extends"] == ":workspace"
    assert development["filesystem"][str(home)] == "deny"
    assert development["filesystem"][str(protected)] == "deny"
    assert development["filesystem"][str(tool)] == "read"
    assert development["filesystem"][":workspace_roots"][".env"] == "deny"
    assert development["network"]["enabled"] is False
    assert "CODEX_HOME" in config["shell_environment_policy"]["exclude"]
    assert config["permissions"][STRICT] == {
        "extends": PROFILE,
        "filesystem": {":root": "deny", ":minimal": "read"},
    }


@pytest.mark.parametrize("method", ["fs/readFile", "config/write", "account/login/start", "turn/start"])
def test_production_adapter_never_forwards_broker_or_provider_methods(method):
    from core.llm._codex_frames import ProtocolError

    session = object.__new__(CodexSession)
    session._fixture = False
    session._mxc_profile = PROFILE
    with pytest.raises(ProtocolError, match="codex_method_not_enabled"):
        session._request(method, {"path": r"C:\Synthetic profile\credentials.txt"})


def test_pilot_consumes_its_only_turn_before_io_and_preserves_named_profile(tmp_path, monkeypatch):
    from core.llm.codex_agent import WorkspaceGrant
    from tools.agent import a1_authenticated_pilot as pilot

    monkeypatch.setattr(pilot, "record", lambda *_a, **_k: None)
    spent = tmp_path / "turn-spent"
    requests = []

    class ExpectedTransport:
        def request(self, method, params):
            assert spent.read_text(encoding="ascii") == "1"
            requests.append((method, params))
            return 1

        def response(self, request, timeout):
            raise TimeoutError("synthetic lost response")

    session = object.__new__(pilot.PilotSession)
    session._mxc_profile, session._thread_id = PROFILE, "bound-thread"
    session.model = pilot.PILOT_MODEL
    session.grant = WorkspaceGrant(tmp_path, writable=True)
    session._rpc = ExpectedTransport()
    with pytest.raises(TimeoutError):
        session.run_single_turn("synthetic test", spent)
    with pytest.raises(FileExistsError):
        session.run_single_turn("synthetic test", spent)
    assert len(requests) == 1
    assert requests[0][0] == "turn/start"
    assert requests[0][1]["permissions"] == PROFILE
    assert requests[0][1]["approvalPolicy"] == "never"
    assert requests[0][1]["model"] == pilot.PILOT_MODEL
    assert requests[0][1]["environments"] == [{"environmentId": "local", "cwd": str(tmp_path.resolve())}]
    assert "sandboxPolicy" not in requests[0][1]
