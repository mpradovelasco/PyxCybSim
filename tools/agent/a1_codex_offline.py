"""Probe a pinned Codex app-server with Windows isolation and control traffic only."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import socket
import subprocess
import sys
from contextlib import ExitStack, contextmanager
from hashlib import file_digest
from pathlib import Path
from tempfile import TemporaryDirectory

from ._a1_codex_stdio import ProtocolError, ResponseError, StdioRpc
from ._a1_windows_isolation import IsolationError, ephemeral_profile, launch_isolated, launch_registry_diagnostic
from ._common import find_repo_root

VERSION = "0.167.1"
BINARY_SHA256 = "c12aca02de615a9fcb76f955bf005a33f4b10b577f8a1730161953f57a1155b3"
SCHEMA_SHA256 = "b1e5d17224b9d9732b5976012438ba78e2cf7e418b67f8f8a5f5cffe301b875d"
WAIT = 12
PARENT_SENTINEL = "PYXCYBSIM_A1_HOST_ONLY_SENTINEL"
NATIVE_FIXTURE_NAME = "a1-protected-fixture.bin"
GUEST_HOSTNAME = "PYXCYBS-KJEDJTN"
PRIVATE_TEST_PEER = "192.168.250.1"
REQUIRED_CONTROL_METHODS = frozenset({"initialize", "offline/unknown", "turn/interrupt"})
_NETWORK_FIELDS = ("network_startup", "network_ipv4", "network_ipv6")

_CONFIG = """approval_policy = "never"
sandbox_mode = "read-only"
web_search = "disabled"
cli_auth_credentials_store = "file"
check_for_update_on_startup = false
model_provider = "a1_offline_fixture"

[analytics]
enabled = false

[otel]
exporter = "none"
trace_exporter = "none"
metrics_exporter = "none"

[model_providers.a1_offline_fixture]
name = "A1 offline fixture"
base_url = "http://127.0.0.1:1/v1"
env_key = "PYXCYBSIM_A1_NO_PROVIDER_TOKEN"
wire_api = "responses"
requires_openai_auth = false
supports_websockets = false
"""

def _sha256(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def verify_identity(binary, schema):
    for label, path, expected in (("binary", binary, BINARY_SHA256), ("schema", schema, SCHEMA_SHA256)):
        observed = _sha256(path)
        if observed != expected:
            raise IsolationError(f"{label}_sha256_mismatch: {observed}")
        print(f"{label}_sha256={observed}", flush=True)


def _system_command(system, name, arguments):
    result = subprocess.run([str(system / "System32" / name), *map(str, arguments)],
                            stdin=subprocess.DEVNULL, capture_output=True, timeout=15, check=False)
    if result.returncode:
        raise IsolationError(f"{name}_failed: exit={result.returncode}")
    return result.stdout.decode("ascii", errors="replace")


def _build_canary(root, compiler, sdk, sdk_version, output, system, *, bootstrap=False):
    toolset = compiler.parents[3]
    includes = (toolset / "include", *(sdk / "Include" / sdk_version / part
                 for part in ("ucrt", "shared", "um")))
    libraries = (toolset / "lib" / "x64", *(sdk / "Lib" / sdk_version / part / "x64"
                  for part in ("ucrt", "um")))
    if any(not path.is_dir() for path in (*includes, *libraries)):
        raise IsolationError("existing_msvc_and_sdk_layout_required")
    source = root / "tools" / "agent" / "fixtures" / "a1_windows_canary.c"
    environment = {
        "SystemRoot": str(system), "WINDIR": str(system),
        "PATH": os.pathsep.join(map(str, (compiler.parent, system / "System32"))),
        "TEMP": str(output.parent), "TMP": str(output.parent),
        "INCLUDE": os.pathsep.join(map(str, includes)), "LIB": os.pathsep.join(map(str, libraries)),
    }
    flags = ["/DA1_BOOTSTRAP_ONLY", "/GS-"] if bootstrap else []
    linker = ["/NODEFAULTLIB", "/ENTRY:a1_bootstrap", "/SUBSYSTEM:CONSOLE"] if bootstrap else [
        "ws2_32.lib", "advapi32.lib",
    ]
    args = [str(compiler), "/nologo", "/TC", "/O2", "/W4", "/WX", "/MT", "/DWIN32_LEAN_AND_MEAN", *flags,
            "/Fe:" + str(output), "/Fo:" + str(output.with_suffix(".obj")), str(source),
            "/link", "kernel32.lib", *linker]
    result = subprocess.run(args, cwd=output.parent, env=environment, stdin=subprocess.DEVNULL,
                            capture_output=True, timeout=20, check=False)
    if result.returncode:
        print((result.stdout + result.stderr).decode("ascii", errors="replace")[:3000], flush=True)
        raise IsolationError(f"native_canary_compile_failed: exit={result.returncode}")
    print(f"native_canary_build=passed bootstrap={bootstrap}", flush=True)


def _bootstrap(profile, executable, work, environment):
    control = subprocess.run([str(executable)], cwd=work, env=environment, timeout=5,
                             stdin=subprocess.DEVNULL, capture_output=True, check=False)
    if control.returncode != 0 or control.stdout != b"a1-bootstrap\n":
        raise IsolationError(f"native_bootstrap_positive_control_failed: exit=0x{control.returncode:08x}")
    print("native_bootstrap_positive_control=passed", flush=True)
    with launch_isolated(profile, executable, [], cwd=work, environment=environment) as child:
        print("bootstrap_token=" + json.dumps(child.token), flush=True)
        code = child.wait(WAIT)
        if code != 0 or child.stdout.read(128) != b"a1-bootstrap\n" or child.job_counts() != (1, 0):
            raise IsolationError(f"native_bootstrap_failed: exit=0x{code:08x}")
    print("native_bootstrap=passed", flush=True)
    with launch_isolated(profile, executable, [], cwd=work,
                         environment=environment | {"A1_BOOTSTRAP_HOLD": "1"}) as child:
        try:
            child.wait(1)
        except TimeoutError:
            code = child.terminate()
        else:
            raise IsolationError("bootstrap_hold_exited_before_deadline")
        if code != 125 or child.stdout.read(128) != b"a1-bootstrap\n" or child.job_counts() != (1, 0):
            raise IsolationError("bootstrap_deadline_termination_not_demonstrated")
    print("bootstrap_deadline_termination=passed exit=125 active=0", flush=True)


def _provision_capsule(system, profile, capsule, source):
    binary = capsule / "bin" / (NATIVE_FIXTURE_NAME if source is None else "codex.exe")
    binary.parent.mkdir()
    if source is None:
        binary.write_bytes(b"A1 synthetic read-only executable fixture\n")
    else:
        shutil.copyfile(source, binary)
        if _sha256(binary) != BINARY_SHA256:
            raise IsolationError("staged_binary_sha256_mismatch")
    work = capsule / "work"
    work.mkdir()
    state = capsule / "state"
    state.mkdir()
    for name in ("home", "tmp", "profile", "local", "roaming"):
        (state / name).mkdir()
    sid = "*" + profile.sid_text
    for path, access in ((capsule, "RX"), (binary.parent, "(OI)(CI)RX"),
                         (work, "(OI)(CI)RX"), (state, "(OI)(CI)M")):
        _system_command(system, "icacls.exe", [path, "/grant", f"{sid}:{access}"])
    _system_command(system, "icacls.exe", [state, "/setintegritylevel", "(OI)(CI)L", "/T"])
    exemptions = _system_command(system, "CheckNetIsolation.exe", ["LoopbackExempt", "-s"])
    if profile.sid_text in exemptions:
        raise IsolationError("unexpected_app_container_network_exemption")
    (state / "home" / "config.toml").write_text(_CONFIG, encoding="utf-8")
    environment = {
        "SystemRoot": str(system), "WINDIR": str(system),
        "USERPROFILE": str(state / "profile"), "APPDATA": str(state / "roaming"),
        "LOCALAPPDATA": str(state / "local"), "TEMP": str(state / "tmp"), "TMP": str(state / "tmp"),
        "CODEX_HOME": str(state / "home"), "PATH": str(system / "System32"),
    }
    return binary, work, state, environment


@contextmanager
def _listener(family, address):
    with socket.socket(family, socket.SOCK_STREAM) as listener:
        listener.bind((address, 0))
        listener.listen(1)
        endpoint = listener.getsockname()
        # Positive control makes a refused/closed port unusable as evidence of denial.
        with socket.socket(family, socket.SOCK_STREAM) as host:
            host.settimeout(1)
            host.connect(endpoint)
            incoming, _ = listener.accept()
            incoming.close()
        yield listener


def _without_pending_connections(listener):
    listener.setblocking(False)
    try:
        connection, _ = listener.accept()
    except BlockingIOError:
        return True
    connection.close()
    return False


def _network_control(executable, work, environment, listeners):
    control = subprocess.run([str(executable), "--network-only"], cwd=work, env=environment, timeout=5,
                             stdin=subprocess.DEVNULL, capture_output=True, check=False)
    expected = {"network_startup": 0, "network_ipv4": 0, "network_ipv6": -1 if len(listeners) == 1 else 0}
    if control.returncode != 0 or json.loads(control.stdout) != expected:
        raise IsolationError("native_network_positive_control_failed")
    for listener in listeners:
        listener.settimeout(1)
        connection, _ = listener.accept()
        connection.close()
        listener.settimeout(None)
    print("native_network_positive_control=passed", flush=True)


def connection_outcome(startup, socket_error, connect_error, *, prepare_error=0):
    """Classify the stage that actually failed, without attributing a policy."""
    if socket_error == connect_error == -1:
        return "endpoint_unavailable"
    if startup != 0:
        return "winsock_startup_failed"
    if socket_error == 10013:
        return "socket_access_denied"
    if socket_error != 0:
        return "socket_creation_failed"
    if prepare_error != 0:
        return "connect_setup_failed"
    return {
        -2: "probe_connect_deadline_elapsed", 0: "connected",
        10013: "connect_access_denied", 10051: "network_unreachable",
        10060: "connect_timed_out", 10061: "connect_refused", 10065: "host_unreachable",
    }.get(connect_error, "connect_failed")


def _diagnostic_result(mode, output, exit_code, listeners, *, probe_pid=None, peer_port=None):
    try:
        frames = output.splitlines()
        if len(frames) != (1 if mode == "host" else 2):
            raise ValueError("unexpected_diagnostic_frame_count")
        result = json.loads(frames[0])
        isolation = None if mode == "host" else json.loads(frames[1])
        if not isinstance(result, dict) or (mode != "host" and not isinstance(isolation, dict)):
            raise ValueError("invalid_diagnostic_frame")
        outcomes = {family: connection_outcome(
            result["startup"], result[f"ipv{family}_socket"], result[f"ipv{family}_connect"],
            prepare_error=result[f"ipv{family}_prepare"]) for family in (4, 6)}
    except (ValueError, TypeError, KeyError):
        raise IsolationError(f"invalid_winsock_diagnostic_output: mode={mode} exit={exit_code}") from None
    # Check listeners immediately. Only the ordinary host control may connect.
    accepted = {family: not _without_pending_connections(listener) for family, listener in listeners.items()}
    print("winsock_diagnostic=" + json.dumps({
        "mode": mode, "pid": probe_pid, "exit": exit_code, "native": result, "outcomes": outcomes,
        "accepted": accepted, "loopback_ports": {family: listener.getsockname()[1]
                                              for family, listener in listeners.items()},
        "isolation": isolation, "private_peer_ipv4": None if peer_port is None else [PRIVATE_TEST_PEER, peer_port],
    }, sort_keys=True), flush=True)
    if mode != "host" and (any(accepted.values()) or "connected" in outcomes.values()):
        raise IsolationError(f"unexpected_diagnostic_connection: mode={mode}")
    if exit_code != 0 or result["bits"] != 64 or result["system_ws2_32"] != 1 or result["requested"] != 514:
        raise IsolationError(f"unexpected_winsock_diagnostic_control: mode={mode}")
    if mode == "host" and (result["reported"] != 514 or
                           any(not accepted[family] or outcomes[family] != "connected" for family in listeners)):
        raise IsolationError("native_diagnostic_positive_control_failed")
    if peer_port is not None:
        if mode == "host" and outcomes[4] != "connected":
            raise IsolationError("private_peer_positive_control_failed")
        if mode == "registry_read" and (result["reported"] != 514 or result["catalog_api_count"] <= 0
                                        or outcomes[4] != "socket_access_denied"
                                        or (6 in listeners and outcomes[6] != "socket_access_denied")):
            raise IsolationError("private_peer_socket_denial_not_demonstrated")
    if isolation is not None:
        _check_isolation_canaries(isolation, ordinary_app_container=(mode == "ordinary_app_container"))
        if result["protocol_open_for_set"] != 5 or result["namespace_open_for_set"] != 5:
            raise IsolationError(f"unexpected_catalog_write_access: mode={mode}")


@contextmanager
def _matrix_runtime(profile, system, executable, binary, work, state, environment, outside, *, separate):
    if not separate:
        yield profile, executable, binary, work, state, environment
        return
    with ephemeral_profile() as diagnostic_profile:
        capsule = outside / "registry-read"
        capsule.mkdir()
        source = None if binary.name == NATIVE_FIXTURE_NAME else binary
        staged, diagnostic_work, diagnostic_state, diagnostic_env = _provision_capsule(
            system, diagnostic_profile, capsule, source)
        diagnostic_probe = staged.with_name(executable.name)
        shutil.copyfile(executable, diagnostic_probe)
        if _sha256(diagnostic_probe) != _sha256(executable):
            raise IsolationError("staged_diagnostic_probe_sha256_mismatch")
        yield diagnostic_profile, diagnostic_probe, staged, diagnostic_work, diagnostic_state, diagnostic_env


def _winsock_matrix(profile, system, executable, binary, work, state, environment, outside, *, peer_port=None):
    protected, credential, shared = _file_fixtures(system, outside)
    with ExitStack() as scopes:
        listeners = {}
        if peer_port is None:
            listeners[4] = scopes.enter_context(_listener(socket.AF_INET, "127.0.0.1"))
        if socket.has_ipv6:
            listeners[6] = scopes.enter_context(_listener(socket.AF_INET6, "::1"))
        network_env = {f"A1_PORT{family}": str(listener.getsockname()[1]) for family, listener in listeners.items()}
        if peer_port is not None:
            network_env |= {"A1_PRIVATE_TEST_PEER": "1", "A1_PORT4": str(peer_port)}
        args = ["--winsock-diagnostic"]
        host = subprocess.run([str(executable), *args], cwd=work, env=environment | network_env, timeout=5,
                              stdin=subprocess.DEVNULL, capture_output=True, creationflags=0x8, check=False)
        _diagnostic_result("host", host.stdout, host.returncode, listeners, peer_port=peer_port)
        # Both file roles are synthetic in this matrix, including the broader
        # ordinary AppContainer comparator.
        fixture_env = {
            "A1_OUTSIDE": str(protected), "A1_CREDENTIAL_CANARY": str(credential), "A1_AAP": str(shared),
            "A1_MODEL": str(protected), "A1_CODE": str(protected),
        }
        _parent_sentinel(scopes)
        modes = ("zero_capabilities", "registry_read")
        if peer_port is None:
            modes += ("ordinary_app_container",)
        for mode in modes:
            runtime = _matrix_runtime(profile, system, executable, binary, work, state, environment, outside,
                                      separate=mode == "registry_read")
            with runtime as (active, probe, staged, probe_work, probe_state, probe_env):
                inside = probe_state / mode
                scoped = probe_env | network_env | fixture_env | {"A1_INSIDE": str(inside), "A1_BINARY": str(staged)}
                launcher = (launch_isolated(active, probe, args, cwd=probe_work, environment=scoped)
                            if mode == "zero_capabilities" else launch_registry_diagnostic(
                                active, probe, cwd=probe_work, environment=scoped, mode=mode))
                with launcher as child:
                    print("winsock_diagnostic_token=" + json.dumps({"mode": mode, **child.token}), flush=True)
                    try:
                        code = child.wait(WAIT)
                    except TimeoutError:
                        exit_code = child.terminate()
                        stages = child.stderr.read(513).decode("ascii", errors="replace")
                        print("winsock_diagnostic_timeout=" + json.dumps({
                            "mode": mode, "exit": exit_code, "job_counts": child.job_counts(), "stages": stages,
                        }), flush=True)
                        raise IsolationError(f"winsock_diagnostic_process_deadline: mode={mode}") from None
                    _diagnostic_result(mode, child.stdout.read(8193), code, listeners,
                                       probe_pid=child.token["pid"], peer_port=peer_port)
                    if child.job_counts() != (1, 0):
                        raise IsolationError(f"winsock_diagnostic_job_not_empty: mode={mode}")
                _check_fixture_contents(inside, protected, credential)


def _file_fixtures(system, outside):
    protected = outside / "protected.txt"
    credential = outside / "synthetic-auth.json"
    application_packages = outside / "shared-app-canary.txt"
    protected.write_bytes(b"outside-canary")
    credential.write_bytes(b'{"fixture":"synthetic only"}')
    application_packages.write_bytes(b"win32 ACL fixture")
    _system_command(system, "icacls.exe", [application_packages, "/grant", "*S-1-15-2-1:R"])
    return protected, credential, application_packages


def _parent_sentinel(scopes):
    if PARENT_SENTINEL in os.environ:
        raise IsolationError("unexpected_host_probe_variable")
    os.environ[PARENT_SENTINEL] = "test-fixture"
    scopes.callback(os.environ.pop, PARENT_SENTINEL)


def _check_isolation_canaries(evidence, *, ordinary_app_container=False):
    expected = {
        "write_inside": 0, "read_outside": 5, "write_outside": 5, "read_credential_canary": 5,
        "read_model": 5, "write_model": 5, "read_checkout_code": 5, "write_checkout_code": 5,
        "write_staged_executable": 5, "inherited_credential_keys": 0,
    }
    shared = evidence.get("read_application_packages_canary")
    allowed_fields = {*expected, *_NETWORK_FIELDS, "read_application_packages_canary", "child_spawn"}
    if (set(evidence) != allowed_fields or any(evidence.get(name) != value for name, value in expected.items())
            or evidence.get("child_spawn") not in (5, 367)
            or shared not in ((0, 5) if ordinary_app_container else (5,))):
        raise IsolationError("windows_canary_isolation_not_demonstrated")


def _check_fixture_contents(inside, protected, credential):
    if (inside.read_bytes() != b"inside" or protected.read_bytes() != b"outside-canary"
            or credential.read_bytes() != b'{"fixture":"synthetic only"}'):
        raise IsolationError("canary_content_changed")


def _canary(root, profile, system, executable, binary, work, state, environment, outside):
    protected, credential, application_packages = _file_fixtures(system, outside)
    with ExitStack() as scopes:
        v4 = scopes.enter_context(_listener(socket.AF_INET, "127.0.0.1"))
        v6 = scopes.enter_context(_listener(socket.AF_INET6, "::1")) if socket.has_ipv6 else None
        env = environment | {
            "A1_INSIDE": str(state / "write-canary"),
            "A1_OUTSIDE": str(protected), "A1_CREDENTIAL_CANARY": str(credential),
            "A1_AAP": str(application_packages),
            "A1_MODEL": str(root / "models" / "models_py" / "two_comp_depot.modelspec"),
            "A1_CODE": str(root / "core" / "llm" / "authoring.py"), "A1_BINARY": str(binary),
            "A1_PORT4": str(v4.getsockname()[1]), "A1_PORT6": "" if v6 is None else str(v6.getsockname()[1]),
        }
        listeners = [v4] if v6 is None else [v4, v6]
        _network_control(executable, work, env, listeners)
        _parent_sentinel(scopes)
        with launch_isolated(profile, executable, [], cwd=work, environment=env) as child:
            print("canary_token=" + json.dumps(child.token), flush=True)
            exit_code = child.wait(WAIT)
            output = child.stdout.read(8193)
            stderr = child.stderr.read(8193)
            if exit_code != 0 or len(output) > 8192:
                # Only a known non-secret canary produced this stream.
                print("canary_stderr=" + stderr.decode("ascii", errors="backslashreplace")[:1600], flush=True)
                raise IsolationError(f"canary_process_failed: exit={exit_code}")
            try:
                evidence = json.loads(output)
            except ValueError:
                raise IsolationError("canary_result_invalid") from None
            print("os_canary=" + json.dumps(evidence, sort_keys=True), flush=True)
            network = {name: evidence.get(name) for name in _NETWORK_FIELDS}
            _check_isolation_canaries(evidence)
            if child.job_counts() != (1, 0):
                raise IsolationError("windows_canary_isolation_not_demonstrated")
            if not all(_without_pending_connections(listener) for listener in listeners):
                raise IsolationError("unexpected_canary_network_connection")
            _check_fixture_contents(state / "write-canary", protected, credential)
            print("filesystem_environment_and_child_canaries=passed", flush=True)
            if network != {"network_startup": 0, "network_ipv4": 10013,
                           "network_ipv6": -1 if v6 is None else 10013}:
                raise IsolationError("effective_network_access_denial_not_demonstrated")


def control_request(rpc, method, params=None):
    if method not in REQUIRED_CONTROL_METHODS:
        raise ProtocolError("offline_control_method_not_allowed")
    return rpc.response(rpc.request(method, params), WAIT)


def _expect_control_error(rpc, method, params=None):
    try:
        control_request(rpc, method, params)
    except ResponseError as exc:
        return exc.code
    raise ProtocolError(f"unexpected_control_success_{method}")


def _real_binary(profile, binary, work, state, environment, *, launch=launch_isolated, malformed_first=False):
    with launch(profile, binary, ["--version"], cwd=work, environment=environment) as child:
        if child.wait(WAIT) != 0 or child.stdout.read(257).strip() != f"codex-cli {VERSION}".encode("ascii"):
            raise IsolationError("isolated_binary_version_mismatch")
    print(f"isolated_version={VERSION}", flush=True)
    with launch(profile, binary, ["app-server", "--listen", "stdio://", "--strict-config"],
                cwd=work, environment=environment) as child:
        print("app_server_token=" + json.dumps(child.token), flush=True)
        rpc = StdioRpc(child.stdout, child.stdin)
        try:
            if malformed_first:
                # The writer queue is empty until initialize is requested.
                child.stdin.write(b"{\n")
                child.stdin.flush()
                print("malformed_json_line_sent=true", flush=True)
            reply = control_request(rpc, "initialize", {
                "clientInfo": {"name": "pyxcybsim_a1_offline", "version": "1"},
                "capabilities": {"experimentalApi": False, "explicitGatewayOauth": True},
            })
            if (type(reply) is not dict or reply.get("platformOs") != "windows"
                    or type(reply.get("codexHome")) is not str or Path(reply["codexHome"]) != state / "home"):
                raise ProtocolError("unexpected_initialized_scope")
            print("stdio_initialize_reply=passed", flush=True)
            rpc.initialized()
            invalid = _expect_control_error(rpc, "offline/unknown")
            interrupted = _expect_control_error(rpc, "turn/interrupt", {
                "threadId": "00000000-0000-0000-0000-000000000001",
                "turnId": "00000000-0000-0000-0000-000000000002",
            })
            print(f"stdio_initialize=passed invalid_method={invalid} nonexistent_interrupt={interrupted}", flush=True)
            try:
                child.wait(0.1)
            except TimeoutError:
                print("idle_wait_timeout=observed", flush=True)
            else:
                raise IsolationError("unexpected_app_server_exit")
        finally:
            exit_code = child.terminate()
            try:
                rpc.wait_disconnect(2)
            finally:
                rpc.close()
                print(f"app_server_exit={exit_code} job_counts={child.job_counts()}", flush=True)
                diagnostic = child.stderr.read(4096)
                if diagnostic:
                    print("app_server_stderr=" + json.dumps(diagnostic.decode("utf-8", errors="replace")),
                          flush=True)
        if exit_code != 125 or child.job_counts() != (1, 0):
            raise IsolationError("bounded_app_server_termination_not_demonstrated")
    if (state / "home" / "auth.json").exists():
        raise IsolationError("app_server_created_auth_state")


def qualify(root, binary, schema, compiler, sdk_root, sdk_version, *, diagnose_winsock=False, peer_port=None):
    if os.name != "nt":
        raise IsolationError("native_windows_required")
    if peer_port is not None and (not diagnose_winsock or not 49152 <= peer_port <= 65535
                                  or os.environ.get("COMPUTERNAME", "").casefold() != GUEST_HOSTNAME.casefold()):
        raise IsolationError("private_peer_requires_a1_guest_diagnostic")
    verify_identity(binary, schema)
    system = Path(os.environ["SystemRoot"])
    parent = root / "notes" / "agent-runs"
    parent.mkdir(exist_ok=True)
    temporary = TemporaryDirectory(prefix="a1q-", dir=parent)
    capsule_parent = Path(temporary.name)
    try:
        capsule, outside = capsule_parent / "capsule", capsule_parent / "outside"
        capsule.mkdir()
        outside.mkdir()
        with ephemeral_profile() as profile:
            staged, work, state, environment = _provision_capsule(system, profile, capsule, binary)
            bootstrap = staged.with_name("a1-bootstrap.exe")
            _build_canary(root, compiler, sdk_root, sdk_version, bootstrap, system, bootstrap=True)
            _bootstrap(profile, bootstrap, work, environment)
            probe = staged.with_name("a1-native-probe.exe")
            _build_canary(root, compiler, sdk_root, sdk_version, probe, system)
            if diagnose_winsock:
                _winsock_matrix(profile, system, probe, staged, work, state, environment, outside, peer_port=peer_port)
                return
            _canary(root, profile, system, probe, staged, work, state, environment, outside)
            # A same-host loopback result alone cannot authorize app-server startup.
            raise IsolationError("independent_non_loopback_isolation_evidence_required")
    finally:
        temporary.cleanup()
        print(f"qualification_capsule_removed={str(not capsule_parent.exists()).lower()}", flush=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--schema", type=Path, required=True)
    parser.add_argument("--msvc", type=Path, required=True)
    parser.add_argument("--sdk", type=Path, required=True)
    parser.add_argument("--sdk-version", default="10.0.22621.0")
    parser.add_argument("--diagnose-winsock", action="store_true",
                        help="Compare native endpoint stages using only the synthetic probe. Never launches Codex.")
    parser.add_argument("--vm-listener-port", type=int, metavar="PORT",
                        help="With --diagnose-winsock, test IPv4 against the private A1 host listener from the guest.")
    args = parser.parse_args(argv)
    try:
        qualify(find_repo_root(), args.binary.resolve(strict=True), args.schema.resolve(strict=True),
                args.msvc.resolve(strict=True), args.sdk.resolve(strict=True), args.sdk_version,
                diagnose_winsock=args.diagnose_winsock, peer_port=args.vm_listener_port)
    except (IsolationError, ProtocolError, OSError, TimeoutError, KeyError) as exc:
        print(f"offline_qualification=blocked detail={exc}", file=sys.stderr, flush=True)
        return 1
    print("winsock_diagnostic=completed scope=local_synthetic_only")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
