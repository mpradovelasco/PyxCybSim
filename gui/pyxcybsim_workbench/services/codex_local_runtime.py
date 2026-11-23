"""Explicit Windows launcher for the pinned Codex runtime and a local provider."""

from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from hashlib import file_digest
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from core.llm.codex_agent import CodexSession, WorkspaceGrant
from core.llm.state import StateLocations

from . import a1_windows_files as files


VERSION = "0.167.1"
EXECUTABLE_HASH = "c12aca02de615a9fcb76f955bf005a33f4b10b577f8a1730161953f57a1155b3"
RUNNER_HASH = "857ead038dc320e10d6aebbce5ca5b943f6c86ad3bb58a2b022c42da47f8b931"
PROFILE = "pyxcybsim-development"
LOOPBACK_MODEL = "gpt-6.2-sol"


def _check_identity(path, descriptor, digest):
    info = os.fstat(descriptor)
    if info.st_nlink != 1 or files._identity(info) != files._identity(path.lstat()):
        raise OSError("codex_runtime_path_changed")
    with os.fdopen(descriptor, "rb", closefd=False) as source:
        if file_digest(source, "sha256").hexdigest() != digest:
            raise ValueError(f"Codex {VERSION} runtime identity mismatch for {path.name}.")


@dataclass(frozen=True)
class LocalCodexRuntime:
    executable: Path
    port: int

    def binding(self, project, paths):
        from ..widgets.assistant_workspace_agent import WorkspaceAgentBinding
        from core.llm._codex_workspace import MAX_FILES, review_path

        if os.name != "nt" or type(self.port) is not int or not 1 <= self.port <= 65535:
            raise ValueError("Local Codex requires Windows and an explicit TCP port.")
        grant = WorkspaceGrant(project, writable=True)
        paths = tuple(dict.fromkeys(paths))
        if not paths or len(paths) > MAX_FILES:
            raise ValueError(f"Select between 1 and {MAX_FILES} paths to review.")
        for path in paths:
            review_path(grant.directory(), path)
        return WorkspaceAgentBinding(grant, paths, self.open,
            backend_label=f"Codex {VERSION} · MXC · local provider",
            direct_workspace=True, model_label=f"{LOOPBACK_MODEL} (configured)")

    @contextmanager
    def open(self, grant, on_approval):
        from .codex_windows_process import launch_job

        binary = self.executable.resolve(strict=True)
        runner = binary.with_name("codex-command-runner.exe")
        project = grant.directory()
        if binary.is_relative_to(project):
            raise ValueError("The pinned Codex installation must be outside the workspace.")
        with ExitStack() as pins, TemporaryDirectory(prefix="pyxcybsim-codex-") as path:
            pins.enter_context(files.pinned_directories(binary.parent))
            for target, digest in ((binary, EXECUTABLE_HASH), (runner, RUNNER_HASH)):
                _check_identity(target, pins.enter_context(files.open_revision(target)), digest)
            home = Path(path).resolve()
            if home.is_relative_to(project):
                raise ValueError("Codex private state must be outside the workspace.")
            config = home / "config.toml"
            config.write_text(self.configuration(project, home, binary.parent), encoding="utf-8")
            env = self.environment(home)

            def launch():
                return launch_job(binary, ["app-server", "--listen", "stdio://", "--strict-config"], project, env)

            with CodexSession.for_loopback(launch, grant, codex_home=home, port=self.port,
                                           mxc_profile=PROFILE, on_approval=on_approval) as session:
                yield session

    def configuration(self, project, home, runtime):
        quote = json.dumps
        user = Path(os.environ["USERPROFILE"])
        sensitive = {user / name for name in (".codex", ".ssh", ".aws", ".azure", ".git-credentials")}
        sensitive.add(StateLocations.resolve().user)
        if os.environ.get("APPDATA"):
            sensitive.add(Path(os.environ["APPDATA"]))
        protected = "\n".join(f"{quote(str(path))} = \"deny\"" for path in sorted(sensitive))
        return f'''approval_policy = "never"
default_permissions = "{PROFILE}"
model = "{LOOPBACK_MODEL}"
model_provider = "pyxcybsim_loopback"
cli_auth_credentials_store = "file"
web_search = "disabled"
allow_login_shell = false
check_for_update_on_startup = false
[analytics]
enabled = false
[otel]
exporter = "none"
trace_exporter = "none"
metrics_exporter = "none"
[features]
shell_tool = true
apps = false
[windows]
sandbox = "mxc"
[model_providers.pyxcybsim_loopback]
name = "PyxCybSim local provider"
base_url = "http://127.0.0.1:{self.port}/v1"
wire_api = "responses"
requires_openai_auth = false
supports_websockets = false
[projects.{quote(str(project))}]
trust_level = "untrusted"
[shell_environment_policy]
inherit = "core"
exclude = ["CODEX_HOME", "*TOKEN*", "*KEY*"]
[permissions.{PROFILE}]
extends = ":workspace"
[permissions.{PROFILE}.filesystem]
":tmpdir" = "deny"
":slash_tmp" = "deny"
{quote(str(home))} = "deny"
{quote(str(runtime))} = "read"
{protected}
[permissions.{PROFILE}.filesystem.":workspace_roots"]
".env" = "deny"
".codex" = "deny"
".pyxcybsim" = "deny"
"**/.env" = "deny"
"**/.env.*" = "deny"
"**/auth.json" = "deny"
"**/credentials.json" = "deny"
"**/*.pem" = "deny"
"**/*.key" = "deny"
"**/*.pfx" = "deny"
[permissions.{PROFILE}.network]
enabled = false
'''

    @staticmethod
    def environment(home):
        names = ("SystemDrive", "SystemRoot", "WINDIR", "USERPROFILE", "APPDATA", "LOCALAPPDATA",
                 "COMPUTERNAME", "TEMP", "TMP")
        env = {name: os.environ[name] for name in names if name in os.environ}
        system = Path(env["SystemRoot"]) / "System32"
        env.update(CODEX_HOME=str(home), COMSPEC=str(system / "cmd.exe"),
                   PATH=os.pathsep.join((str(system), str(system / "WindowsPowerShell/v1.0"))))
        return env
