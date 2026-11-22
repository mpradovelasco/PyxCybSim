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
