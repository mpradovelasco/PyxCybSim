"""Discovery and Windows launch of the pinned, optional Codex runtime."""

from contextlib import ExitStack, contextmanager, nullcontext
from dataclasses import dataclass, field
from enum import IntEnum
from functools import partial
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
from re import fullmatch
from shutil import copyfileobj
from tempfile import TemporaryDirectory
from time import monotonic

from core.config.paths import installation_tree_root
from core.llm._codex_frames import ProtocolError
from core.llm.codex_agent import (
    CodexSession, LOCAL_TOOL_NETWORK_PROFILE, NATIVE_OFFLINE_PROVIDER, WorkspaceGrant, native_bootstrap_approval,
)
from core.llm.state import StateLocations

from . import a1_windows_files as files
from .codex_d1_pilot import D1Admission, D1Provision
from .codex_responses import disabled_responses_route, installed_responses_route, responses_route
from .codex_windows_egress import WindowsEgressBroker
from .codex_windows_scope import WindowsProjectScope


VERSION = "0.167.1"
EXECUTABLE_HASH = "c12aca02de615a9fcb76f955bf005a33f4b10b577f8a1730161953f57a1155b3"
RUNNER_HASH = "857ead038dc320e10d6aebbce5ca5b943f6c86ad3bb58a2b022c42da47f8b931"
SANDBOX_SETUP_HASH = "84ab20790942fcdeb6481779785dfdc746df61314a9d8ebd7389be94d0b8f7ae"
CODE_MODE_HOST_HASH = "04d0d08f2001b8a2cb6f08a3872fc51d15373303817972f35e21177dbed44d08"
PROFILE = "pyxcybsim-development"
LOOPBACK_MODEL = "gpt-6.2-sol"
_RUNTIME_ENTRY = "codex-x86_64-pc-windows-msvc.exe"
_AUXILIARIES = {
    "codex-command-runner.exe": RUNNER_HASH,
    "codex-windows-sandbox-setup.exe": SANDBOX_SETUP_HASH,
}
_OPTIONAL_AUXILIARIES = {
    "codex-code-mode-host.exe": CODE_MODE_HOST_HASH,
    "bin/codex-exec-server.exe": "37d38781c2151477ecd72afafa874e7e68e1cfda860e5489cbfc54c7b5463b09",
    "codex-path/rg.exe": "14231169855ec5205cf5a1b6f1db358ff4aed4247c86b69ce8aae647c77f6680",
}
_LAYOUT_MEMBERS = {
    "codex-package.json": "3c3e6de5455a501c9c6dda93c43bb9f240c60be9025c514860019e704400dc3b",
    "codex-resources/codex-command-runner.exe": RUNNER_HASH,
    "codex-resources/codex-windows-sandbox-setup.exe": SANDBOX_SETUP_HASH,
    "codex-resources/codex-code-mode-host.exe": CODE_MODE_HOST_HASH,
}
_MEMBER_SIZES = {
    EXECUTABLE_HASH: 369_078_064,
    RUNNER_HASH: 8_946_992,
    SANDBOX_SETUP_HASH: 19_564_336,
    CODE_MODE_HOST_HASH: 80_327_984,
    _OPTIONAL_AUXILIARIES["bin/codex-exec-server.exe"]: 79_322_928,
    _OPTIONAL_AUXILIARIES["codex-path/rg.exe"]: 4_218_880,
    _LAYOUT_MEMBERS["codex-package.json"]: 280,
}


def _check_identity(path, descriptor, digest):
    info = os.fstat(descriptor)
    if info.st_nlink != 1 or files._identity(info) != files._identity(path.lstat()):
        raise OSError("codex_runtime_path_changed")
    if digest in _MEMBER_SIZES and info.st_size != _MEMBER_SIZES[digest]:
        raise ValueError(f"Codex {VERSION} runtime identity mismatch for {path.name}.")
    with os.fdopen(descriptor, "rb", closefd=False) as source:
        if file_digest(source, "sha256").hexdigest() != digest:
            raise ValueError(f"Codex {VERSION} runtime identity mismatch for {path.name}.")


def managed_codex_directory():
    return StateLocations.resolve().user / "codex-runtimes" / VERSION


@contextmanager
def _verified_runtime(executable, *, complete=False):
    binary = Path(os.path.normpath(executable)) if complete else Path(executable).resolve(strict=True)
    if not binary.is_absolute() or (complete and len(binary.drive) != 2):
        raise ValueError("Choose the Codex executable on a local fixed drive.")
    with ExitStack() as pins:
        members = {"codex.exe": (binary, EXECUTABLE_HASH)}
        members.update((name, (binary.parent / name, digest)) for name, digest in _AUXILIARIES.items())
        if complete:
            pins.enter_context(files.pinned_directories(binary.parent))
            members.update((name, (binary.parent / name, digest)) for name, digest in _OPTIONAL_AUXILIARIES.items())
        for name, digest in {**_OPTIONAL_AUXILIARIES, **_LAYOUT_MEMBERS}.items():
            sidecar = binary.parent / name
            if name in members:
                continue
            if complete:
                try:
                    pins.enter_context(files.pinned_directories(sidecar.parent))
                    sidecar.lstat()
                except FileNotFoundError:
                    continue
            elif not sidecar.exists() and not sidecar.is_symlink():
                continue
            members[name] = sidecar, digest
        descriptors = {}
        for name, (path, digest) in members.items():
            pins.enter_context(files.pinned_directories(path.parent))
            descriptor = pins.enter_context(files.open_revision(path))
            _check_identity(path, descriptor, digest)
            descriptors[name] = descriptor
        yield binary, descriptors


class RuntimeStatus(IntEnum):
    COMPATIBLE = 0
    MISSING = 10
    UNVERIFIED = 11
    AMBIGUOUS = 12


@dataclass(frozen=True)
class RuntimeAvailability:
    status: RuntimeStatus
    executable: Path | None = None


def _discovery_paths():
    local = Path(os.environ.get("LOCALAPPDATA", ""))
    winget = local / "Microsoft" / "WinGet"
    package = winget / "Packages" / "OpenAI.Codex_Microsoft.Winget.Source_8wekyb3d8bbwe"
    if local.is_absolute():
        yield local / "PyxCybSim" / "llm" / "codex-runtimes" / VERSION / "codex.exe"
        yield package / _RUNTIME_ENTRY
    for folder in os.get_exec_path():
        path = Path(os.path.normpath(folder.strip('"')))
        if path.is_absolute() and path != winget / "Links":
            yield path / "codex.exe"
            yield path / _RUNTIME_ENTRY


def inspect_codex_runtime(*, executable=None, project=None):
    """Report availability without launching Codex or reading credentials."""
    if os.name != "nt":
        return RuntimeAvailability(RuntimeStatus.MISSING)
    candidates = (Path(os.path.normpath(executable)),) if executable is not None else _discovery_paths()
    existing = []
    for candidate in dict.fromkeys(candidates):
        if (not candidate.is_absolute() or len(candidate.drive) != 2
                or (project is not None and candidate.is_relative_to(project))):
            if executable is not None:
                return RuntimeAvailability(RuntimeStatus.UNVERIFIED)
            continue
        try:
            with files.pinned_directories(candidate.parent):
                candidate.lstat()
        except (FileNotFoundError, NotADirectoryError):
            continue
        except OSError:
            if executable is not None:
                return RuntimeAvailability(RuntimeStatus.UNVERIFIED)
            continue
        existing.append(candidate)
    if not existing:
        return RuntimeAvailability(RuntimeStatus.MISSING)
    if len(existing) > 1:
        return RuntimeAvailability(RuntimeStatus.AMBIGUOUS)
    try:
        with _verified_runtime(existing[0], complete=True) as (binary, _):
            return RuntimeAvailability(RuntimeStatus.COMPATIBLE, binary)
    except (OSError, ValueError):
        return RuntimeAvailability(RuntimeStatus.UNVERIFIED)


def discover_codex_runtime(*, project=None):
    return inspect_codex_runtime(project=project).executable


def codex_runtime_summary(availability):
    match availability.status:
        case RuntimeStatus.COMPATIBLE:
            return f"Verified Codex {VERSION}:\n{availability.executable}"
        case RuntimeStatus.UNVERIFIED:
            return f"Could not verify access, identity or required files for Codex {VERSION} at the checked location."
        case RuntimeStatus.AMBIGUOUS:
            return "Multiple Codex locations were found. Choose an executable explicitly."
        case RuntimeStatus.MISSING:
            return f"Codex {VERSION} was not found at the checked location(s)."


def _check_installer_runtime():
    from ctypes import windll

    from ..app import _require_installed_workbench

    _require_installed_workbench()
    if windll.shell32.IsUserAnAdmin():
        return 2
    return inspect_codex_runtime().status


def provision_codex_runtime(executable):
    """Copy a selected verified runtime into a new per-user directory."""
    target = managed_codex_directory()
    target.parent.mkdir(parents=True, exist_ok=True)
    with files.pinned_directories(target.parent):
        if target.exists() or target.is_symlink():
            raise FileExistsError("The per-user Codex location is already occupied.")
        with _verified_runtime(executable) as (_, descriptors):
            with TemporaryDirectory(prefix="codex-stage-", dir=target.parent) as temporary:
                staged = Path(temporary) / "runtime"
                staged.mkdir()
                for name, descriptor in descriptors.items():
                    if name in _LAYOUT_MEMBERS:
                        continue  # The managed runtime uses the verified flat launcher layout.
                    destination = staged / name
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    with os.fdopen(descriptor, "rb", closefd=False) as source, destination.open("xb") as out:
                        source.seek(0)
                        copyfileobj(source, out)
                with _verified_runtime(staged / "codex.exe"):
                    pass
                staged.rename(target)
    return target / "codex.exe"


def _writable_project(grant):
    project = grant.directory()
    installed = installation_tree_root()
    if installed is not None:
        installed = installed.resolve()
        if project.is_relative_to(installed) or installed.is_relative_to(project):
            raise ValueError("Choose a Codex workspace outside the product installation tree.")
    return project


def _managed_permissions(sandbox, home):
    from core.llm.codex_managed import MANAGED_PERMISSION_PROFILE

    extends = ":workspace" if sandbox == "workspace-write" else ":read-only"
    permissions = (f'permissions={{ {MANAGED_PERMISSION_PROFILE} = {{ extends = "{extends}", '
                   f'filesystem = {{ {json.dumps(str(home), ensure_ascii=False)} = "deny" }} }} }}')
    return ["-c", f'default_permissions="{MANAGED_PERMISSION_PROFILE}"', "-c", permissions]


def _native_retry_args(policy):
    if policy == "native":
        return []
    args = ["-c", "features.unbounded_connection_retries=false"]
    if policy == "off":
        for option in ("request_max_retries", "stream_max_retries"):
            args.extend(("-c", f"model_providers.{NATIVE_OFFLINE_PROVIDER}.{option}=0"))
    return args


@dataclass(frozen=True)
class LocalCodexRuntime:
    executable: Path
    port: int | None
    network_broker: WindowsEgressBroker | None = field(default=None, kw_only=True)
    session_type = CodexSession
    installed_pilot = False
    ordinary_pilot = None

    def binding(self, project, paths):
        from ..widgets.assistant_workspace_agent import WorkspaceAgentBinding
        from core.llm._codex_workspace import MAX_FILES, review_path

        if os.name != "nt" or not self.installed_pilot and (type(self.port) is not int or not 1 <= self.port <= 65535):
            raise ValueError("Local Codex requires Windows and an explicit TCP port.")
        grant = WorkspaceGrant(project, writable=True)
        _writable_project(grant)
        paths = tuple(dict.fromkeys(paths))
        if not paths or len(paths) > MAX_FILES:
            raise ValueError(f"Select between 1 and {MAX_FILES} paths to review.")
        for path in paths:
            review_path(grant.directory(), path)
        return WorkspaceAgentBinding(grant, paths, self.open,
            backend_label=f"Codex {VERSION} · MXC · local provider",
            direct_workspace=True, model_label=f"{LOOPBACK_MODEL} (configured)")

    def native_offline_binding(self, project, paths=(), *, sandbox="workspace-write", approval="on-request",
                               science=False, retries="native"):
        """Compose the general agent with an explicitly selected synthetic transport."""
        from ..widgets.assistant_workspace_agent import WorkspaceAgentBinding
        from core.llm._codex_workspace import MAX_FILES, review_path

        if (os.name != "nt" or type(self.port) is not int or not 1 <= self.port <= 65535
                or self.installed_pilot or self.network_broker is not None
                or retries not in ("native", "finite", "off")):
            raise ValueError("Native offline Codex requires Windows and an explicit synthetic provider port.")
        grant = WorkspaceGrant(project, writable=sandbox == "workspace-write")
        _writable_project(grant)
        binary = self.executable.resolve(strict=True)
        if binary.is_relative_to(grant.root):
            raise ValueError("The verified Codex runtime must be outside the workspace.")
        paths = tuple(dict.fromkeys(paths))
        if len(paths) > MAX_FILES:
            raise ValueError(f"Review up to {MAX_FILES} explicitly selected paths.")
        for path in paths:
            review_path(grant.root, path)
        root_info = grant.root.stat()
        scope_parts = ["codex-native-offline/v1", str(grant.root), root_info.st_dev, root_info.st_ino,
             str(binary), EXECUTABLE_HASH, RUNNER_HASH, SANDBOX_SETUP_HASH,
             NATIVE_OFFLINE_PROVIDER, "127.0.0.1", self.port, "no-account", sandbox, approval]
        if science:
            scope_parts.append("scientific-tools/v1")
        if retries != "native":
            scope_parts.extend(("native-retries", retries))
        scope = sha256(json.dumps(scope_parts, ensure_ascii=True).encode("ascii")).hexdigest()
        return WorkspaceAgentBinding(grant, paths, partial(self._open_native_offline, sandbox=sandbox,
                                                           approval=approval, retention_scope=scope,
                                                           expected_binary=binary, science=science, retries=retries),
            backend_label=f"Codex {VERSION} · Windows MXC · {sandbox} · {approval}",
            inference_label="Synthetic provider · no account connected", direct_workspace=True,
            model_label=f"{LOOPBACK_MODEL} (configured)", native_offline=True, retention_scope=scope,
            native_science=science, retry_policy=retries)

    def managed_binding(self, project, paths=(), *, sandbox="workspace-write", approval="on-request",
                        science=True, rehearsal=False, retries="native"):
        from ..widgets.assistant_workspace_agent import WorkspaceAgentBinding
        from core.llm._codex_workspace import MAX_FILES, review_path

        if (os.name != "nt" or self.port is not None or self.installed_pilot or self.network_broker is not None
                or sandbox not in ("read-only", "workspace-write") or approval not in ("on-request", "untrusted", "never")):
            raise ValueError("Invalid Codex-managed workspace configuration.")
        if retries not in ("native", "finite"):
            raise ValueError("Codex 0.167.1 cannot disable all retries for built-in OpenAI.")
        grant = WorkspaceGrant(project, writable=sandbox == "workspace-write")
        project = _writable_project(grant)
        with _verified_runtime(self.executable, complete=True) as (binary, _):
            if binary.is_relative_to(project):
                raise ValueError("The verified Codex runtime must be outside the workspace.")
        paths = tuple(dict.fromkeys(paths))
        if len(paths) > MAX_FILES:
            raise ValueError(f"Review up to {MAX_FILES} explicitly selected paths.")
        for path in paths:
            review_path(project, path)
        info = project.stat()
        scope_parts = ["codex-managed/v1", str(project), info.st_dev, info.st_ino,
                       str(binary), EXECUTABLE_HASH, RUNNER_HASH, SANDBOX_SETUP_HASH,
                       "openai", sandbox, approval, science]
        if retries != "native":
            scope_parts.extend(("native-retries", retries))
        scope = sha256(json.dumps(scope_parts, ensure_ascii=True).encode("ascii")).hexdigest()
        return WorkspaceAgentBinding(
            grant, paths, partial(self._open_managed, binary=binary, sandbox=sandbox, approval=approval,
                                  scope=scope, science=science and not rehearsal, rehearsal=rehearsal, retries=retries),
            backend_label=f"Codex {VERSION} · {sandbox} · {approval}",
            direct_workspace=True, native_managed=True, native_rehearsal=rehearsal,
            inference_label="Codex-managed · inference unverified",
            retention_scope=None if rehearsal else scope, native_science=science and not rehearsal,
            retry_policy=retries)

    @contextmanager
    def _open_managed(self, grant, on_approval, *, binary, sandbox, approval, scope, science, rehearsal,
                      retained=False, publish_science=None, retries="native"):
        from PySide6.QtCore import QLockFile

        from core.llm.codex_managed import ManagedCodexSession, ThreadIdentityStore
        from .codex_windows_process import launch_job

        project = _writable_project(grant)
        if Path(os.path.normpath(self.executable)) != binary or binary.is_relative_to(project):
            raise ProtocolError("codex_native_runtime_changed")
        state = StateLocations.resolve().user
        profile = state / "codex-managed"
        if (profile.resolve() != profile or profile.is_relative_to(project) or project.is_relative_to(profile)):
            raise ProtocolError("codex_managed_unsafe_profile")
        with ExitStack() as stack:
            if rehearsal:
                home = Path(stack.enter_context(TemporaryDirectory(prefix="pyxcybsim-codex-rehearsal-"))).resolve()
            else:
                home = profile
                home.mkdir(parents=True, exist_ok=True)
            if home.is_relative_to(project) or project.is_relative_to(home):
                raise ProtocolError("codex_managed_unsafe_profile")
            stack.enter_context(files.pinned_directories(home))
            stack.enter_context(_verified_runtime(binary, complete=True))
            lock = QLockFile(str(home / "workbench-profile.lock"))
            lock.setStaleLockTime(0)
            if not lock.tryLock(0):
                raise ProtocolError("codex_managed_profile_in_use")
            stack.callback(lock.unlock)
            store = home / "workbench-thread-identities"
            store.mkdir(exist_ok=True)
            stack.enter_context(files.pinned_directories(store))
            config = home / "config.toml"
            # Configuration is supplied per connection. The protected baseline
            # contains no project-dependent data or alternate providers.
            source = b"""model_provider = "openai"
cli_auth_credentials_store = "keyring"
check_for_update_on_startup = false
web_search = "disabled"
[analytics]
enabled = false
[otel]
exporter = "none"
trace_exporter = "none"
metrics_exporter = "none"
[features]
respect_system_proxy = false
[windows]
sandbox = "mxc"
[shell_environment_policy]
inherit = "core"
exclude = ["CODEX_HOME", "*TOKEN*", "*KEY*"]
"""
            try:
                with config.open("xb") as stream:
                    stream.write(source)
            except FileExistsError:
                pass
            descriptor = stack.enter_context(files.open_revision(config))
            files.require_plain_file(descriptor)
            with os.fdopen(descriptor, "rb", closefd=False) as stream:
                if stream.read(len(source) + 1) != source:
                    raise ProtocolError("codex_managed_config_changed")
            args = [*_managed_permissions(sandbox, home), *_native_retry_args(retries),
                    "-c", f"approval_policy={json.dumps(native_bootstrap_approval(approval))}",
                    "-c", 'approvals_reviewer="user"',
                    "-c", f'projects={{ {json.dumps(str(project), ensure_ascii=False)} = {{ trust_level = "untrusted" }} }}',
                    "app-server", "--listen", "stdio://", "--strict-config"]
            env = self.environment(home)
            env["PATH"] = os.pathsep.join(filter(None, (env["PATH"], os.environ.get("PATH"))))
            for name in ("PATHEXT", "NUMBER_OF_PROCESSORS", "ProgramFiles", "ProgramData"):
                if name in os.environ:
                    env[name] = os.environ[name]
            tools = None
            if science and publish_science is not None:
                from .codex_scientific_tools import CodexScientificTools
                from .scientific_worker import ScientificExecutor

                scientific = None
                if approval != "untrusted":
                    launch_worker = partial(self._run_native_scientific_worker, binary, grant, sandbox,
                                            protected_home=home)
                    scientific = ScientificExecutor(grant, None, native_worker=launch_worker)
                tools = CodexScientificTools(grant, scientific, publish_science)
                stack.callback(tools.close)
            with ManagedCodexSession.connect(lambda: launch_job(binary, args, project, env), grant,
                                             codex_home=home, sandbox=sandbox, approval=approval,
                                             on_approval=on_approval, native_tools=tools,
                                             identity_store=ThreadIdentityStore(store), scope=scope,
                                             rehearsal=rehearsal, native_retry_policy=retries) as session:
                yield session

    @contextmanager
    def _open_native_offline(self, grant, on_approval, *, sandbox, approval, retention_scope, expected_binary,
                             retained=False, science=False, publish_science=None, retries="native"):
        from .codex_windows_process import launch_job

        project = _writable_project(grant)
        binary = self.executable.resolve(strict=True)
        if binary != expected_binary:
            raise ProtocolError("codex_native_runtime_changed")
        if binary.is_relative_to(project):
            raise ValueError("The verified Codex runtime must be outside the workspace.")
        quote = json.dumps
        with ExitStack() as pins:
            if retained:
                home = StateLocations.resolve().user / "codex-native-offline" / retention_scope
            else:
                home = Path(pins.enter_context(TemporaryDirectory(prefix="pyxcybsim-codex-native-"))).resolve()
            if home.resolve() != home or home.is_relative_to(project) or project.is_relative_to(home):
                raise ValueError("Codex private state must be outside the workspace.")
            if retained:
                home.mkdir(parents=True, exist_ok=True)
            pins.enter_context(files.pinned_directories(home))
            pins.enter_context(_verified_runtime(binary))
            port, capability = pins.enter_context(responses_route(self.port, None))
            env = self.environment(home)
            env["PATH"] = os.pathsep.join(filter(None, (env["PATH"], os.environ.get("PATH"))))
            for name in ("PATHEXT", "NUMBER_OF_PROCESSORS", "ProgramFiles", "ProgramData"):
                if name in os.environ:
                    env[name] = os.environ[name]
            env["PYX_CODEX_OFFLINE_CAPABILITY"] = capability
            config = home / "config.toml"
            source = f"""model = "{LOOPBACK_MODEL}"
model_provider = "{NATIVE_OFFLINE_PROVIDER}"
sandbox_mode = {quote(sandbox)}
approval_policy = {quote(native_bootstrap_approval(approval))}
approvals_reviewer = "user"
cli_auth_credentials_store = "ephemeral"
check_for_update_on_startup = false
web_search = "disabled"
[analytics]
enabled = false
[otel]
exporter = "none"
trace_exporter = "none"
metrics_exporter = "none"
[features]
respect_system_proxy = false
[windows]
sandbox = "mxc"
[projects.{quote(str(project))}]
trust_level = "untrusted"
[shell_environment_policy]
inherit = "core"
exclude = ["CODEX_HOME", "PYX_CODEX_OFFLINE_CAPABILITY", "*TOKEN*", "*KEY*"]
[model_providers.{NATIVE_OFFLINE_PROVIDER}]
name = "PyxCybSim synthetic provider"
base_url = "http://127.0.0.1:0/v1"
wire_api = "responses"
requires_openai_auth = false
supports_websockets = false
env_key = "PYX_CODEX_OFFLINE_CAPABILITY"
""".encode("utf-8")
            try:
                with config.open("xb") as stream:
                    stream.write(source)
            except FileExistsError:
                if not retained:
                    raise
            descriptor = pins.enter_context(files.open_revision(config))
            files.require_plain_file(descriptor)
            with os.fdopen(descriptor, "rb", closefd=False) as stream:
                if stream.read(len(source) + 1) != source:
                    raise ProtocolError("codex_native_offline_config_changed")
            endpoint = f'model_providers.{NATIVE_OFFLINE_PROVIDER}.base_url="http://127.0.0.1:{port}/v1"'
            args = ["-c", 'cli_auth_credentials_store="ephemeral"', "-c", endpoint, *_native_retry_args(retries),
                    "app-server", "--listen", "stdio://", "--strict-config"]
            tools = None
            if science and publish_science is not None:
                from .codex_scientific_tools import CodexScientificTools
                from .scientific_worker import ScientificExecutor

                scientific = None
                if approval != "untrusted":
                    launch_worker = partial(self._run_native_scientific_worker, binary, grant, sandbox)
                    scientific = ScientificExecutor(grant, None, native_worker=launch_worker)
                tools = CodexScientificTools(grant, scientific, publish_science)
                pins.callback(tools.close)
            with CodexSession.for_native_offline(lambda: launch_job(binary, args, project, env),
                                                grant, codex_home=home, port=port,
                                                sandbox=sandbox, approval=approval,
                                                on_approval=on_approval, native_tools=tools,
                                                native_retry_policy=retries) as session:
                yield session

    def _run_native_scientific_worker(self, binary, grant, sandbox, command, cancellation, *, protected_home=None):
        from .codex_windows_process import launch_job
        from .scientific_result_wire import MAX_REPLY

        project = grant.directory()
        with TemporaryDirectory(prefix="pyxcybsim-science-") as directory:
            home = Path(directory).resolve(strict=True)
            if home.is_relative_to(project) or project.is_relative_to(home):
                raise ValueError("Scientific process state must be outside the project.")
            env = self.environment(home)
            # Keep isolated Python extension dependencies available in om_env and
            # the embedded runtime, with no inherited account or provider variables.
            python_root = Path(command[0]).parent
            env["PATH"] = os.pathsep.join((env["PATH"], str(python_root), str(python_root / "Library/bin")))
            permissions = (_managed_permissions(sandbox, protected_home) if protected_home is not None else
                           ["-c", f"sandbox_mode={json.dumps(sandbox)}",
                            "-c", "sandbox_workspace_write.network_access=false"])
            args = ["-c", 'windows.sandbox="mxc"', *permissions,
                    "-c", f'projects.{json.dumps(str(project))}.trust_level="untrusted"',
                    "-c", 'cli_auth_credentials_store="ephemeral"', "sandbox", "--", *command]
            with launch_job(binary, args, project, env, stop_signal=cancellation) as worker:
                worker.stdin.close()
                output = worker.stdout.read(MAX_REPLY + 1)
                if cancellation.is_set():
                    raise InterruptedError("Scientific Worker cancelled.")
                return (0 if len(output) > MAX_REPLY else worker.exit_code()), output

    @contextmanager
    def open(self, grant, on_approval):
        with TemporaryDirectory(prefix="pyxcybsim-codex-") as path:
            with self._open(grant, on_approval, Path(path).resolve()) as session:
                yield session

    @contextmanager
    def open_siwc_fixture(self, grant, on_approval, *, home, token, protected_state=(), departure=nullcontext,
                          identity=None, stop_signal=None, scientific=False, project_scope=None,
                          git_metadata=False, relay_scope=False):
        if self.installed_pilot:
            raise ValueError("siwc_fixture_runtime_required")
        if not isinstance(token, str) or not fullmatch(r"fixture-[A-Za-z0-9._-]{1,240}", token):
            raise ValueError("siwc_fixture_token_required")
        with self._open(grant, on_approval, home, fixture_token=token, protected_state=protected_state,
                        departure=departure, identity=identity, stop_signal=stop_signal,
                        scientific=scientific, project_scope=project_scope, git_metadata=git_metadata,
                        relay_scope=relay_scope) as session:
            yield session

    def _responses(self, access, departure, *, stop_signal=None, ipv6=False, scoped=False):
        return responses_route(self.port, access, departure=departure, stop_signal=stop_signal, ipv6=ipv6, scoped=scoped)

    def run_local_network_tool(self, grant, operation, *, home, identity, project_scope, protected_state, stop_signal):
        """Use the official command endpoint with a local-only, single-operation lease."""
        def deny_provider():
            raise ProtocolError("codex_network_tool_has_no_provider_authority")

        with self._open(grant, None, home, fixture_token="fixture-local-network-tool", departure=deny_provider,
                        protected_state=protected_state, identity=identity, project_scope=project_scope,
                        stop_signal=stop_signal, tool=operation) as session:
            remaining = operation.until - monotonic()
            if remaining <= 0 or stop_signal.is_set():
                raise InterruptedError("codex_tool_network_revoked")
            return session.command(operation.argv, timeout=remaining, cancellation=stop_signal)

    @contextmanager
    def _open(self, grant, on_approval, home, *, fixture_token=None, protected_state=(), departure=nullcontext,
              identity=None, stop_signal=None, scientific=False,
              project_scope: WindowsProjectScope | None = None, git_metadata=False, tool=None, relay_scope=False,
              approve_body=None, preflight=False, local_check=False, renewal_root=None, worker_authority=None,
              turn_dispatch=None):
        import ctypes
        from .codex_windows_process import _token_identity, launch_job

        broker = self.network_broker
        pilot = self.ordinary_pilot
        if pilot is not None:
            expected_sid = pilot.scientific_sid if scientific else pilot.actor_sid
            if (preflight != (type(pilot) is D1Provision)
                    or not self.installed_pilot or broker is None or identity is None or identity.sid != expected_sid
                    or pilot.root != grant.directory() or project_scope is not pilot.scope or stop_signal is None
                    or fixture_token is None or tool is not None
                    or (turn_dispatch is not None if preflight or scientific else not callable(turn_dispatch))
                    or (not scientific and ((approve_body is None and not (preflight or local_check)) or not relay_scope
                                            or git_metadata != pilot.scope.git_metadata))):
                raise ValueError("siwc_d1_runtime_scope_mismatch")
            if scientific and not preflight:
                from .codex_siwc import _D1WorkerAuthority

                if type(worker_authority) is not _D1WorkerAuthority:
                    raise ProtocolError("siwc_d1_scientific_no_authority")
                owner = worker_authority.owner
                actor = owner._offline_actor
                if (owner._runtime is not self or owner.ordinary_pilot is not pilot
                        or owner._grant is not grant or owner._project_scope is not project_scope
                        or actor is None or actor.scientific_identity is not identity
                        or actor.protected_state != protected_state or worker_authority.stop_signal is not stop_signal
                        or local_check != (worker_authority.operation == "check")):
                    raise ProtocolError("siwc_d1_scientific_no_authority")
                with worker_authority.checked():
                    pass
        elif identity is not None and (self.installed_pilot or fixture_token is None):
            raise ValueError("codex_alternate_logon_requires_offline_fixture")
        if broker is not None and identity is None:
            raise ValueError("codex_network_broker_requires_alternate_logon")
        if git_metadata and (broker is None or scientific and not local_check):
            raise ValueError("codex_git_metadata_requires_agent_authority")
        if tool is not None and (broker is None or project_scope is None or stop_signal is None or scientific):
            raise ValueError("codex_tool_network_requires_managed_job")
        profile = PROFILE if tool is None else LOCAL_TOOL_NETWORK_PROFILE
        if broker is not None and stop_signal is None:
            from threading import Event

            stop_signal = Event()
        ipv6 = broker is not None and broker.ipv6 and not scientific
        binary = self.executable.resolve(strict=True)
        runner = binary.with_name("codex-command-runner.exe")
        project = _writable_project(grant)
        if project_scope is not None and (broker is None or project_scope.project != project):
            raise ValueError("codex_project_scope_requires_bound_broker")
        if project_scope is not None and any(Path(path).absolute() not in project_scope.excluded
                                             for path in protected_state):
            raise ValueError("codex_project_scope_requires_effective_protected_paths")
        if binary.is_relative_to(project):
            raise ValueError("The pinned Codex installation must be outside the workspace.")
        with ExitStack() as pins:
            if identity is not None:
                pins.enter_context(files.pinned_directories(project))
                grant.directory()
            pins.enter_context(files.pinned_directories(binary.parent))
            for target, digest in ((binary, EXECUTABLE_HASH), (runner, RUNNER_HASH)):
                _check_identity(target, pins.enter_context(files.open_revision(target)), digest)
            tool_lease = None
            if tool is not None:
                import msvcrt

                image = Path(tool.argv[0])
                if (image.resolve(strict=True) != image or image.is_relative_to(project)
                        or image.is_relative_to(home.parent) or image in (binary, runner)
                        or project_scope.authority() != tool.scope):
                    raise ValueError("codex_tool_network_image_or_scope")
                pins.enter_context(files.pinned_directories(image.parent))
                descriptor = pins.enter_context(files.open_revision(image))
                _check_identity(image, descriptor, tool.digest)
                tool_lease = tool.address, tool.port, msvcrt.get_osfhandle(descriptor), tool.until
            if home.is_relative_to(project) or identity is not None and project.is_relative_to(home):
                raise ValueError("Codex private state must be outside the workspace.")
            pins.enter_context(files.pinned_directories(home))
            actor_profile = None if identity is None else identity.profile
            config = home / "config.toml"
            source = self.configuration(project, home, binary.parent,
                                        siwc_fixture=fixture_token is not None,
                                        protected_state=protected_state,
                                        actor_profile=actor_profile,
                                        dependencies=() if project_scope is None
                                        else project_scope.dependencies,
                                        git_metadata=git_metadata, git_readonly=local_check,
                                        profile_id=profile).encode("utf-8")
            try:
                with config.open("xb") as stream:
                    stream.write(source)
            except FileExistsError:
                if fixture_token is None:
                    raise
            if fixture_token is not None:
                descriptor = pins.enter_context(files.open_revision(config))
                files.require_plain_file(descriptor)
                with os.fdopen(descriptor, "rb", closefd=False) as stream:
                    if stream.read(len(source) + 1) != source:
                        raise ValueError("siwc_fixture_config_changed")
            env = self.environment(home, actor_profile=actor_profile)
            installed = installation_tree_root()
            runtime_reads = (binary.parent,)
            if installed is not None and installed.resolve() != binary.parent:
                runtime_reads += (installed.resolve(),)
            if self.installed_pilot:
                code_host = binary.with_name("codex-code-mode-host.exe")
                _check_identity(code_host, pins.enter_context(files.open_revision(code_host)), CODE_MODE_HOST_HASH)
                env["CODEX_CODE_MODE_HOST_PATH"] = str(code_host)
            relay_options = {} if stop_signal is None else {"stop_signal": stop_signal}
            if ipv6:
                relay_options["ipv6"] = True
            if relay_scope:
                relay_options["scoped"] = True
            if pilot is not None and (scientific or preflight or local_check):
                route = disabled_responses_route(stop_signal=stop_signal, ipv6=ipv6)
            else:
                if approve_body is not None:
                    relay_options["approve_body"] = approve_body
                route = self._responses(fixture_token, departure, **relay_options)
            port, capability = pins.enter_context(route)
            env["ACCESS_TOKEN"] = capability
            provider = "pyxcybsim_loopback"
            connector = CodexSession.for_loopback
            if fixture_token is not None:
                provider = self.session_type.siwc_provider
                connector = self.session_type.for_siwc_fixture

            @contextmanager
            def admit(process, pid, job):
                with ExitStack() as leases:
                    options = {} if tool_lease is None else {"tool": tool_lease}
                    relay = None if scientific or local_check or tool is not None else port
                    admission = leases.enter_context(broker.admit(process, pid, job, relay, **options))
                    token = admission.token
                    if _token_identity(ctypes.WinDLL("kernel32", use_last_error=True), process, identity.profile,
                                       token_view=token) != identity.sid:
                        raise OSError("codex_logon_account_sid_mismatch")
                    if preflight and renewal_root is not None:
                        from .siwc_renewal_windows import require_private_ancestors

                        require_private_ancestors(process, token, renewal_root)
                    if project_scope is not None:
                        scope_options = {"readonly_project": True} if pilot is not None else {}
                        leases.enter_context(project_scope.admit(
                            process, home, scientific=scientific, token_view=token,
                            runtime_reads=runtime_reads, tool=tool is not None, **scope_options,
                        ))
                    if stop_signal is not None and stop_signal.is_set():
                        raise OSError("codex_launch_revoked")
                    admission.activate()
                    if worker_authority is None:
                        yield admission.healthy
                    else:
                        yield lambda: admission.healthy() and worker_authority.live()

            def launch():
                host = "[::1]" if ipv6 else "127.0.0.1"
                endpoint = f'model_providers.{provider}.base_url="http://{host}:{port}/v1"'
                args = ["-c", endpoint, "app-server", "--listen", "stdio://", "--strict-config"]
                if identity is None:
                    return launch_job(binary, args, project, env)
                # Secondary Logon validates its current directory before the
                # per-logon filesystem grants are installed.
                cwd = project if project_scope is None else binary.parent
                return launch_job(binary, args, cwd, env, identity=identity, stop_signal=stop_signal,
                                  admission=None if broker is None else admit)

            with connector(launch, grant, codex_home=home, port=port,
                           mxc_profile=profile, on_approval=on_approval,
                           **({"ipv6": True} if ipv6 else {})) as session:
                if pilot is not None:
                    session._restrict_d1_commands = True
                    session._worker_authority = worker_authority
                    session._turn_dispatch = turn_dispatch
                yield session

    def configuration(self, project, home, runtime, *, siwc_fixture=False, protected_state=(), actor_profile=None,
                      dependencies=(), git_metadata=False, git_readonly=False, profile_id=PROFILE):
        quote = json.dumps
        profile = Path(os.environ["USERPROFILE"]) if actor_profile is None else actor_profile
        sensitive = {profile / name for name in (".codex", ".ssh", ".aws", ".azure", ".git-credentials")}
        if actor_profile is None:
            sensitive.add(StateLocations.resolve().user)
            if os.environ.get("APPDATA"):
                sensitive.add(Path(os.environ["APPDATA"]))
        else:
            # MXC materializes missing deny paths under its own account. In this
            # fixture the other profile is protected by the guest's NTFS ACLs.
            sensitive.add(profile / "AppData/Roaming")
        sensitive.update(protected_state)
        protected = "\n".join(f"{quote(str(path))} = \"deny\"" for path in sorted(sensitive))
        dependency_access = "".join(f'{quote(str(path))} = "read"\n' for path in dependencies)
        metadata_access = f'".git" = "{"read" if git_readonly else "write"}"\n' if git_metadata else ""
        installed = installation_tree_root()
        installation_access = ""
        if installed is not None:
            installed = installed.resolve()
            if installed != Path(runtime).resolve() and not any(
                installed.is_relative_to(path.resolve()) for path in sensitive
            ):
                installation_access = f'{quote(str(installed))} = "read"\n'
        provider = self.session_type.siwc_provider if siwc_fixture else "pyxcybsim_loopback"
        model = "" if siwc_fixture else f'model = "{LOOPBACK_MODEL}"\n'
        fixture_features = ("multi_agent = false\nmulti_agent_v2 = false\nrespect_system_proxy = false\n"
                            if siwc_fixture else "")
        retries = "request_max_retries = 0\nstream_max_retries = 0\n" if self.installed_pilot else ""
        agents = ""
        if self.installed_pilot:
            mode = "true" if self.ordinary_pilot is None else "false"
            fixture_features += f"code_mode_host = {mode}\ncode_mode_only = {mode}\ntool_search = false\n"
            agents = "[agents]\nenabled = false\nmax_depth = 0\nmax_concurrent_threads_per_session = 1\n"
        shell_tool = "true" if self.ordinary_pilot is None else "false"
        tool_network = "true" if profile_id == LOCAL_TOOL_NETWORK_PROFILE else "false"
        return f'''approval_policy = "never"
default_permissions = "{profile_id}"
{model}model_provider = "{provider}"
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
shell_tool = {shell_tool}
apps = false
{fixture_features}{agents}[windows]
sandbox = "mxc"
[model_providers.{provider}]
name = "PyxCybSim local provider"
base_url = "http://127.0.0.1:0/v1"
wire_api = "responses"
requires_openai_auth = false
supports_websockets = false
{retries}env_key = "ACCESS_TOKEN"
[projects.{quote(str(project))}]
trust_level = "untrusted"
[shell_environment_policy]
inherit = "core"
exclude = ["CODEX_HOME", "ACCESS_TOKEN", "*TOKEN*", "*KEY*"]
[permissions.{profile_id}]
extends = ":workspace"
[permissions.{profile_id}.filesystem]
":tmpdir" = "deny"
":slash_tmp" = "deny"
{quote(str(home))} = "deny"
{quote(str(runtime))} = "read"
{protected}
{installation_access}{dependency_access}[permissions.{profile_id}.filesystem.":workspace_roots"]
{metadata_access}".env" = "deny"
".codex" = "deny"
".pyxcybsim" = "deny"
"**/.env" = "deny"
"**/.env.*" = "deny"
"**/auth.json" = "deny"
"**/credentials.json" = "deny"
"**/*.pem" = "deny"
"**/*.key" = "deny"
"**/*.pfx" = "deny"
[permissions.{profile_id}.network]
enabled = {tool_network}
'''

    @staticmethod
    def environment(home, *, actor_profile=None):
        names = ("SystemDrive", "SystemRoot", "WINDIR", "USERPROFILE", "APPDATA", "LOCALAPPDATA",
                 "COMPUTERNAME", "TEMP", "TMP")
        env = {name: os.environ[name] for name in names if name in os.environ}
        system = Path(env["SystemRoot"]) / "System32"
        env.update(CODEX_HOME=str(home), COMSPEC=str(system / "cmd.exe"),
                   PATH=os.pathsep.join((str(system), str(system / "WindowsPowerShell/v1.0"))))
        if actor_profile is not None:
            temporary = home / "tmp"
            temporary.mkdir(exist_ok=True)
            if temporary.resolve(strict=True) != temporary:
                raise ValueError("codex_alternate_logon_unsafe_temp")
            env.update(USERPROFILE=str(actor_profile), APPDATA=str(actor_profile / "AppData/Roaming"),
                       LOCALAPPDATA=str(actor_profile / "AppData/Local"), TEMP=str(temporary), TMP=str(temporary))
        return env


class _PilotSession(CodexSession):
    siwc_provider = "pyxcybsim_siwc"

    def _thread_params(self, instructions):
        return {**super()._thread_params(instructions), "allowProviderModelFallback": False}


class _D1PilotSession(_PilotSession):
    """Expose bounded v2 dynamic tools on the admitted stdio thread."""

    _operations = {"pyxcybsim_bind": "bind", "pyxcybsim_run": "run"}
    _scientific_call = None
    _project_call = None
    _restrict_d1_commands = False
    _worker_authority = None
    _turn_dispatch = None

    def command(self, argv, *, dispatch=nullcontext, **options):
        if self._restrict_d1_commands:
            if self._worker_authority is None or dispatch is not nullcontext or options.get("cwd") is not None:
                raise ProtocolError("siwc_d1_scientific_no_authority")
            if type(argv) not in (list, tuple):
                raise ValueError("invalid_codex_command")
            argv = tuple(argv)
            if any(type(arg) is not str for arg in argv):
                raise ValueError("invalid_codex_command")
            dispatch = partial(self._worker_authority.command, argv)
        return super().command(argv, dispatch=dispatch, **options)

    def _turn_dispatch_context(self, dispatch, params):
        if not self._restrict_d1_commands:
            return super()._turn_dispatch_context(dispatch, params)
        if self._turn_dispatch is None or dispatch is not self._turn_dispatch:
            raise ProtocolError("siwc_d1_turn_dispatch_mismatch")
        thread = params["threadId"]
        return dispatch(thread, params["input"][0]["text"], params.get("model"), params.get("effort"),
                        self._threads.get(thread))

    def set_scientific_call(self, handler):
        self._scientific_call = handler
        self._scientific_calls = set()
        self._scientific_requests = set()

    def set_project_call(self, handler):
        self.set_scientific_call(None)
        self._project_call = handler

    def _thread_params(self, instructions):
        params = super()._thread_params(instructions)
        if self._project_call is not None:
            from .codex_d1_content import BASE, OPERATIONS, schema

            params["baseInstructions"] = BASE
            params["dynamicTools"] = [
                {"type": "function", "name": name, "description": description, "inputSchema": schema(properties),
                 "deferLoading": False}
                for name, (_, description, properties) in OPERATIONS.items()
            ]
        if self._scientific_call is not None:
            descriptions = {
                "bind": "Validate, bind and lower the designated PyxCybSim LTI experiment.",
                "run": "Run the designated LTI experiment and return structured scientific results.",
            }
            params["dynamicTools"] = [{
                "type": "function", "name": name, "description": descriptions[operation],
                "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
                "deferLoading": False,
            } for name, operation in self._operations.items()]
        return params

    def _deny_request(self, request):
        if request.method != "item/tool/call":
            return super()._deny_request(request)
        params = request.params or {}
        if (self._scientific_call is None and self._project_call is None or self._turn_id is None
                or params.get("threadId") != self._thread_id or params.get("turnId") != self._turn_id
                or params.get("namespace") is not None or type(params.get("arguments")) is not dict
                or set(params) - {"threadId", "turnId", "tool", "callId", "namespace", "arguments"}):
            return None
        tool, call = params.get("tool"), params.get("callId")
        if (not isinstance(tool, str) or not isinstance(call, str)
                or not fullmatch(r"[a-zA-Z0-9_-]{1,128}", call) or call in self._scientific_calls
                or request.request_id in self._scientific_requests or len(self._scientific_calls) >= 12
                or self._project_call is None and (tool not in self._operations or params["arguments"])):
            return None
        self._scientific_calls.add(call)
        self._scientific_requests.add(request.request_id)
        if self._project_call is not None:
            return self._project_call(tool, call, params["arguments"], self._thread_id, self._turn_id)
        return self._scientific_call(self._operations[tool], self._thread_id, self._turn_id)


@dataclass(frozen=True)
class InstalledSiwcRuntime(LocalCodexRuntime):
    """Only composed by the disposable, single-turn installed qualification."""
    report: object
    budget: Path
    installed_pilot = True
    ordinary_pilot: D1Provision | D1Admission | None = field(default=None, kw_only=True)
    connection: object | None = field(default=None, kw_only=True, repr=False)
    codex_catalog: tuple = field(default=(), kw_only=True, repr=False)

    @property
    def session_type(self):
        return _PilotSession if self.ordinary_pilot is None else _D1PilotSession

    def __post_init__(self):
        if self.ordinary_pilot is not None and (
            type(self.ordinary_pilot) not in (D1Provision, D1Admission)
            or not isinstance(self.network_broker, WindowsEgressBroker)
            or self.port is not None
        ):
            raise ValueError("siwc_d1_installed_broker_required")

    def _responses(self, access, departure, *, stop_signal=None, ipv6=False, scoped=False, approve_body=None):
        if self.ordinary_pilot is None:
            return installed_responses_route(access, departure=departure, report=self.report)
        if type(self.ordinary_pilot) is not D1Admission:
            raise ValueError("siwc_d1_authentication_required")
        if not scoped or approve_body is None:
            raise ValueError("siwc_d1_post_approval_required")
        return installed_responses_route(access, departure=departure, report=self.report, stop_signal=stop_signal,
                                         ipv6=ipv6, approve_body=approve_body, require_d1_post=True)

    def open_siwc_pilot(self, grant, on_approval, *, home, token, departure, **managed):
        if managed and type(self.ordinary_pilot) is not D1Admission:
            raise ValueError("siwc_d1_managed_admission_required")
        return self._open(grant, on_approval, home, fixture_token=token, departure=departure, **managed)

    def open_d1_preflight(self, grant, *, home, identity, project_scope, protected_state, stop_signal, scientific,
                          renewal_root):
        if type(self.ordinary_pilot) is not D1Provision:
            raise ValueError("siwc_d1_preflight_requires_pending_authority")
        return self._open(grant, None, home, fixture_token="fixture-d1-preflight", preflight=True,
                          identity=identity, project_scope=project_scope, protected_state=protected_state,
                          stop_signal=stop_signal, scientific=scientific, relay_scope=not scientific,
                          git_metadata=not scientific and project_scope.git_metadata, renewal_root=renewal_root)

    def open_d1_science(self, grant, *, home, identity, project_scope, protected_state, stop_signal, authority=None):
        if type(self.ordinary_pilot) is not D1Admission:
            raise ValueError("siwc_d1_managed_admission_required")
        return self._open(grant, None, home, fixture_token="fixture-local-scientific-operation", scientific=True,
                          identity=identity, protected_state=protected_state, project_scope=project_scope,
                          stop_signal=stop_signal, worker_authority=authority)

    def open_d1_local_check(self, grant, *, home, identity, project_scope, protected_state, stop_signal, authority=None):
        if type(self.ordinary_pilot) is not D1Admission:
            raise ValueError("siwc_d1_managed_admission_required")
        return self._open(grant, None, home, fixture_token="fixture-local-d1-check", local_check=True, scientific=True,
                          identity=identity, project_scope=project_scope, protected_state=protected_state,
                          stop_signal=stop_signal, relay_scope=True, git_metadata=project_scope.git_metadata,
                          worker_authority=authority)

    def reserve_turn(self):
        if type(self.ordinary_pilot) is D1Provision:
            raise ProtocolError("siwc_d1_authentication_required")
        try:
            with self.budget.open("x", encoding="ascii") as marker:
                marker.write("1\n")
        except FileExistsError:
            raise ProtocolError("siwc_pilot_turn_spent") from None
        self.report("turn-reserved", count=1)


if __name__ == "__main__":
    raise SystemExit(_check_installer_runtime())
