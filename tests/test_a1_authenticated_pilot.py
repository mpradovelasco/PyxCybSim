"""Offline checks of the scope and evidence used by the R4 pilot."""

import tomllib
from pathlib import Path

import pytest

from tools.agent.a1_authenticated_pilot import (
    PROFILE, command_facts, environment, write_config,
)


pytestmark = pytest.mark.sandbox


def test_pilot_enables_code_mode_without_relaxing_tool_permissions(tmp_path, monkeypatch):
    home = tmp_path / "codex"
    home.mkdir()
    protected = tmp_path / "protected.txt"
    helper = tmp_path / "runtime" / "codex-code-mode-host.exe"
    write_config(home, tmp_path / "workspace", protected, [helper.parent])
    config = tomllib.loads((home / "config.toml").read_text(encoding="utf-8"))
    assert config["features"]["code_mode_host"] is True
    assert config["features"]["code_mode_only"] is True
    assert config["allow_login_shell"] is False
    assert config["permissions"][PROFILE]["network"]["enabled"] is False
    assert config["permissions"][PROFILE]["filesystem"][str(protected)] == "deny"
    assert config["permissions"][PROFILE]["filesystem"][str(home)] == "deny"
    assert config["approval_policy"] == "never"
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-sentinel")
    monkeypatch.setenv("CODEX_CODE_MODE_HOST_PATH", "inherited-sentinel")
    env = environment(Path("C:/Windows"), home, Path("C:/Windows/shell/powershell.exe"), helper)
    assert "OPENAI_API_KEY" not in env
    assert env["CODEX_CODE_MODE_HOST_PATH"] == str(helper)


@pytest.mark.parametrize("output,passed", [
    (None, False),
    ("A command could run test_upper_bound_is_inclusive", False),
    ("test_upper_bound_is_inclusive ... FAIL\n\nFAILED", False),
    ("test_upper_bound_is_inclusive ... ok\n\nOK\n", True),
])
def test_pilot_requires_unittest_result_in_observed_command_output(output, passed):
    assert command_facts({
        "command": "python.exe -B -m unittest discover -s . -v",
        "aggregatedOutput": output,
    }) == (True, False, passed)
