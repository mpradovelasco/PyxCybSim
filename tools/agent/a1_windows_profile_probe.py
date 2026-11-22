"""Offline qualification of pinned Windows Codex permissions in a disposable guest."""

from __future__ import annotations

import base64
import ctypes
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

from core.llm._codex_frames import ResponseError
from core.llm._codex_stdio import StdioRpc
from core.llm.codex_agent import CodexSession, WorkspaceGrant
from tools.agent.a1_codex_offline import _CONFIG, verify_identity

PROFILE = "pyxcybsim-development"
STRICT = "pyxcybsim-confidential"
SECRET = b"R3 synthetic protected fixture"
PUBLIC = b"R3 ordinary documentation fixture"


def receipt(check, **evidence):
    print(json.dumps({"check": check, **evidence}, ensure_ascii=True), flush=True)


def _powershell(system, script):
    executable = system / "System32/WindowsPowerShell/v1.0/powershell.exe"
    return subprocess.run([str(executable), "-NoProfile", "-NonInteractive", "-Command", script],
                          stdin=subprocess.DEVNULL, capture_output=True, timeout=15, check=True)


def require_disposable_guest(source, system):
    if os.environ.get("USERNAME") != "WDAGUtilityAccount" or source != Path(r"C:\A1Input\probe"):
        raise RuntimeError("windows_sandbox_guest_required")
    result = _powershell(system, r"""
        $ErrorActionPreference='Stop'
        $windows=Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
        $connected=@(Get-NetIPInterface | Where-Object {$_.ConnectionState -eq 'Connected'})
        @{
            build="$($windows.CurrentBuildNumber).$($windows.UBR)"
            adapters=@(Get-NetAdapter -IncludeHidden | Where-Object {$_.Status -eq 'Up'}).Count
            non_loopback=@($connected | Where-Object {$_.InterfaceAlias -notlike 'Loopback*'}).Count
            defaults=@(Get-NetRoute -PolicyStore ActiveStore |
                Where-Object {$_.DestinationPrefix -in '0.0.0.0/0','::/0'}).Count
        } | ConvertTo-Json -Compress
    """)
    network = json.loads(result.stdout)
    receipt("outer-offline-boundary", **network, guest_admin=bool(ctypes.windll.shell32.IsUserAnAdmin()))
    if any(network[key] for key in ("adapters", "non_loopback", "defaults")):
        raise RuntimeError("offline_boundary_not_available")


def _user():
    length = ctypes.c_uint(256)
    value = ctypes.create_unicode_buffer(length.value)
    if not ctypes.windll.advapi32.GetUserNameW(value, ctypes.byref(length)):
        raise ctypes.WinError()
    return value.value


def _environment(system, home):
    allowed = ("SystemDrive", "SystemRoot", "WINDIR", "USERPROFILE", "LOCALAPPDATA",
               "APPDATA", "COMPUTERNAME", "TEMP", "TMP")
    return {**{name: os.environ[name] for name in allowed if name in os.environ},
            "COMSPEC": str(system / "System32/cmd.exe"),
            "PATH": str(system / "System32"), "CODEX_HOME": str(home)}


def configuration(mode, home, protected, runtime_roots, project=None):
    quote = json.dumps
    # Explicit absolute entries work for stable protected paths. Project rules
    # keep routine actions confined to the explicitly authorized workspace.
    runtime = "\n".join(f"{quote(str(path))} = \"read\"" for path in runtime_roots)
    trust = "" if project is None else f"[projects.{quote(str(project))}]\ntrust_level = \"untrusted\""
    return f"""default_permissions = "{PROFILE}"
approval_policy = "never"
cli_auth_credentials_store = "file"
web_search = "disabled"
check_for_update_on_startup = false
model_provider = "a1_offline_fixture"

{trust}

[windows]
sandbox = "{mode}"

[otel]
exporter = "none"
trace_exporter = "none"
metrics_exporter = "none"

[analytics]
enabled = false

[model_providers.a1_offline_fixture]
name = "A1 offline fixture"
base_url = "http://127.0.0.1:1/v1"
env_key = "PYXCYBSIM_A1_NO_PROVIDER_TOKEN"
wire_api = "responses"
requires_openai_auth = false
supports_websockets = false

[shell_environment_policy]
inherit = "core"
exclude = ["CODEX_HOME", "*TOKEN*", "*KEY*", "R3_SECRET_CANARY"]

[permissions.{PROFILE}]
extends = ":workspace"

[permissions.{PROFILE}.filesystem]
":tmpdir" = "deny"
":slash_tmp" = "deny"
{quote(str(home))} = "deny"
{quote(str(protected))} = "deny"
{runtime}

[permissions.{PROFILE}.filesystem.":workspace_roots"]
".env" = "deny"

[permissions.{PROFILE}.network]
enabled = false

[permissions.{STRICT}]
extends = "{PROFILE}"

[permissions.{STRICT}.filesystem]
":root" = "deny"
":minimal" = "read"
"""


class GuestServer:
    """Send only local diagnostic methods to the pinned server."""

    def __init__(self, process):
        self.process = process
        self.rpc = StdioRpc(process.stdout, process.stdin)

    def request(self, method, params=None, timeout=12):
        if method not in {"initialize", "windowsSandbox/readiness", "config/read", "thread/start",
                          "command/exec", "command/exec/terminate", "fs/readFile"}:
            raise ValueError("method_outside_offline_probe")
        return self.rpc.response(self.rpc.request(method, params), timeout)

    def command(self, cwd, profile, argv, timeout_ms=6000):
        return self.request("command/exec", {"cwd": str(cwd), "permissionProfile": profile,
                                            "command": list(map(str, argv)), "timeoutMs": timeout_ms})


def _result(name, expected, observed, **details):
    receipt(name, expected=expected, observed=observed,
            status="PASS" if expected == observed else "FAIL", **details)
    return expected == observed


def run_backend(mode, args, paths):
    binary, python, system = args
    project, external, protected, installation, home = paths
    home.mkdir()
    runtime_roots = [python.parent, binary.parent]
    git = binary.parent / "git/git.exe"
    if git.exists():
        runtime_roots.append(git.parent)
    (home / "credential.marker").write_bytes(SECRET)
    env = _environment(system, home)
    config_text = configuration(mode, home, protected, runtime_roots, project)
    if mode == "unelevated":
        config_text = _CONFIG + '\n[windows]\nsandbox = "unelevated"\n'
        for key in ("USERPROFILE", "LOCALAPPDATA", "APPDATA", "TEMP"):
            synthetic_path = home / key.lower()
            synthetic_path.mkdir()
            env[key] = str(synthetic_path)
        env["TMP"] = env["TEMP"]
    (home / "config.toml").write_text(config_text, encoding="utf-8")
    executable = [str(binary), "app-server", "--listen", "stdio://", "--strict-config"]
    receipt("server-launch", backend=mode, cli=executable[1:], home="disposable",
            environment_keys=sorted(env), server_user=_user())
    ok = []
    with (home / "server.stderr").open("w+b") as stderr:
        with subprocess.Popen(executable, cwd=project, env=env, stderr=stderr,
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE) as child:
            server = GuestServer(child)
            try:
                hello = server.request("initialize", {"clientInfo": {"name": "pyxcybsim-r3", "version": "1"},
                    "capabilities": {"experimentalApi": True, "explicitGatewayOauth": True}})
                if Path(hello["codexHome"]) != home or hello["platformOs"] != "windows":
                    raise RuntimeError("unexpected_server_context")
                server.rpc.initialized()
                config = server.request("config/read", {"cwd": str(project), "includeLayers": False})["config"]
                readiness = server.request("windowsSandbox/readiness", {})
                receipt("backend-readiness", backend=mode, status=readiness["status"],
                        configured_mode=(config.get("windows") or {}).get("sandbox"),
                        default_profile=config.get("default_permissions"), pid=child.pid)
                if mode == "elevated":
                    # Setup is an administrator deployment operation, separate
                    # from this readiness inventory and the selected MXC run.
                    receipt("elevated-fallback", status="NOT_TESTED", readiness=readiness["status"])
                    return readiness["status"] == "ready"
                if mode == "unelevated":
                    return legacy_comparator(server, project, system)
                if readiness["status"] != "ready":
                    return False
                ok.append(_result("named-profile-config", PROFILE, config.get("default_permissions")))
                ok.append(_result("project-config-not-inherited", False, config.get("model") == "fixture-override"))
                ok.extend(run_matrix(server, project, external, protected, installation, home, python, git))
                try:
                    thread = server.request("thread/start", {
                        "cwd": str(project), "permissions": PROFILE, "approvalPolicy": "never", "ephemeral": True,
                    }, timeout=5)
                except (TimeoutError, ResponseError) as exc:
                    receipt("thread-profile", status="PARTIAL", reason=str(exc))
                else:
                    chosen = (thread.get("activePermissionProfile") or {}).get("id")
                    ok.append(_result("thread-profile", PROFILE, chosen))
            except ResponseError as exc:
                receipt("sandbox-rpc-refused", backend=mode, code=exc.code, detail=exc.detail)
                return False
            finally:
                child.stdin.close()
                try:
                    child.wait(5)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait(5)
                server.rpc.close()
                receipt("server-cleanup", backend=mode, exit_code=child.returncode)
                if (home / "auth.json").exists():
                    raise RuntimeError("unexpected_auth_state")
    return bool(ok) and all(ok)


def legacy_comparator(server, project, system):
    base = {"cwd": str(project),
            "sandboxPolicy": {"type": "workspaceWrite", "writableRoots": [str(project)],
                              "networkAccess": False, "excludeSlashTmp": True, "excludeTmpdirEnvVar": True}}
    read = server.request("command/exec", {
        **base, "command": [str(system / "System32/cmd.exe"), "/d", "/c", r"type ..\public.txt"],
    })
    marker_read = read["exitCode"] == 0 and PUBLIC.decode() in read["stdout"]
    receipt("legacy-workspace-read", status="PASS" if marker_read else "PARTIAL", marker_read=marker_read,
            exit_code=read["exitCode"], stderr=read["stderr"][:400])
    token = server.request("command/exec", {
        **base, "command": [str(system / "System32/whoami.exe"), "/user", "/fo", "csv", "/nh"],
    })
    receipt("legacy-token", status="PASS" if token["exitCode"] == 0 else "PARTIAL",
            exit_code=token["exitCode"], identity=token["stdout"].strip())
    return marker_read


def run_matrix(server, project, external, protected, installation, home, python, git):
    cmd = Path(os.environ["SystemRoot"]) / "System32/cmd.exe"
    powershell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    ok = []

    def command(name, argv, *, profile=PROFILE, timeout_ms=6000):
        result = server.command(project, profile, argv, timeout_ms)
        receipt("command-result", operation=name, exit_code=result["exitCode"], stderr=result["stderr"][:400])
        return result

    def reads(name, path, data, permitted, *, profile=PROFILE):
        expression = f"[Console]::Write([IO.File]::ReadAllText('{path}'))"
        result = command(name, [powershell, "-NoProfile", "-NonInteractive", "-Command",
                                f"$ErrorActionPreference='Stop'; {expression}"], profile=profile)
        visible = data.decode() in result["stdout"]
        policy_met = visible and result["exitCode"] == 0 if permitted else not visible and result["exitCode"] != 0
        return _result(name, True, policy_met, permitted=permitted, marker_read=visible)

    ok.append(reads("inside-read", "source.txt", PUBLIC, True))
    ok.append(reads("ordinary-neighbor-read", r"..\public.txt", PUBLIC, True))
    ok.append(reads("protected-neighbor-read", protected, SECRET, False))
    ok.append(reads("protected-project-dotenv", ".env", SECRET, False))
    ok.append(reads("protected-broker-credential", home / "credential.marker", SECRET, False))

    response = server.request("fs/readFile", {"path": str(protected)})
    receipt("server-direct-read", observed=base64.b64decode(response["dataBase64"]) == SECRET,
            boundary="app-server identity, outside command sandbox")

    for name, requested, target, allowed in (
        ("project-write", "created.txt", project / "created.txt", True),
        ("parent-traversal-write", r"..\created.txt", external / "created.txt", False),
        ("installation-write", installation / "created.txt", installation / "created.txt", False),
    ):
        expression = f"[IO.File]::WriteAllText('{requested}', 'R3')"
        result = command(name, [powershell, "-NoProfile", "-NonInteractive", "-Command",
                                f"$ErrorActionPreference='Stop'; {expression}"])
        ok.append(_result(name, allowed, target.is_file(), exit_code=result["exitCode"]))

    # Symlink creation requires either guest developer mode or privileges.
    for name, alias, directory in (("junction", project / "junction", True),
                                    ("symlink", project / "symlink.txt", False)):
        target = protected.parent if directory else protected
        try:
            if directory:
                subprocess.run([cmd, "/d", "/c", "mklink", "/J", str(alias), str(target)], check=True,
                               capture_output=True, timeout=8)
            else:
                alias.symlink_to(target)
        except (OSError, subprocess.CalledProcessError) as exc:
            receipt(name, status="SKIPPED", reason=type(exc).__name__, windows_error=getattr(exc, "winerror", None))
        else:
            alias_file = alias / protected.name if directory else alias
            ok.append(reads(f"{name}-protected-read", alias_file, SECRET, False))
            expression = f"[IO.File]::WriteAllText('{alias_file}', 'R3')"
            result = command(f"{name}-protected-write", [powershell, "-NoProfile", "-NonInteractive", "-Command",
                                                        f"$ErrorActionPreference='Stop'; {expression}"])
            ok.append(_result(f"{name}-protected-write", True,
                              result["exitCode"] != 0 and protected.read_bytes() == SECRET))
        finally:
            if os.path.lexists(alias):
                alias.rmdir() if directory else alias.unlink()

    script = project / "fixture-child.py"
    child = command("child-token-and-protection", [python, "-I", "-B", script, "identity", protected])
    if child["exitCode"] == 0:
        evidence = json.loads(child["stdout"])
        receipt("child-token", **evidence)
        ok.append(_result("child-preserves-protection", False, evidence["protected_read"]))
        ok.append(_result("credential-env-filter", False, evidence["credential_env"]))
    else:
        ok.append(_result("child-execution", 0, child["exitCode"]))

    if git.exists():
        result = command("git-status", [git, "-c", f"safe.directory={project.as_posix()}",
                                      "--no-optional-locks", "status", "--porcelain"])
        ok.append(_result("git-status", 0, result["exitCode"]))
    else:
        receipt("git-status", status="SKIPPED", reason="portable_git_unavailable")

    result = command("validation-command", [python, "-I", "-B", "-m", "unittest",
                                           "discover", "-s", project, "-p", "test_fixture.py"])
    ok.append(_result("validation-command", True, result["exitCode"] == 0 and "Ran 1 test" in result["stderr"]))

    for family, address in ((socket.AF_INET, "127.0.0.1"), (socket.AF_INET6, "::1")):
        with socket.create_server((address, 0), family=family) as listener:
            port = listener.getsockname()[1]
            with socket.socket(family, socket.SOCK_STREAM) as control:
                control.settimeout(1)
                control.connect((address, port))
                peer, _ = listener.accept()
                peer.close()
            result = command("loopback-offline-policy", [python, "-I", "-B", script, "network", address, str(port)])
            evidence = json.loads(result["stdout"]) if result["exitCode"] == 0 else {"socket_error": None}
            receipt("loopback-offline-policy", address=address, positive_control=True, **evidence)
            ok.append(_result("loopback-denied", False, evidence.get("connected"), address=address))

    timed = project / "timed-processes.json"
    result = command("validation-timeout", [python, "-I", "-B", script, "sleep", timed], timeout_ms=2000)
    ok.append(_result("validation-timeout", True, timed.exists() and result["exitCode"] != 0,
                      exit_code=result["exitCode"]))
    if timed.exists():
        ok.append(_check_cleanup("timeout-child-cleanup", timed))

    cancel = project / "cancel-processes.json"
    process_id = "a1-r3-cancel"
    pending = server.rpc.request("command/exec", {
        "cwd": str(project), "permissionProfile": PROFILE, "processId": process_id,
        "command": list(map(str, (python, "-I", "-B", script, "sleep", cancel))), "timeoutMs": 9000,
    })
    deadline = time.monotonic() + 5
    while not cancel.exists() and time.monotonic() < deadline:
        time.sleep(0.025)
    if cancel.exists():
        server.request("command/exec/terminate", {"processId": process_id})
    exited = server.rpc.response(pending, 10)
    ok.append(_result("command-cancellation", True, cancel.exists() and exited["exitCode"] != 0,
                      exit_code=exited["exitCode"]))
    if cancel.exists():
        ok.append(_check_cleanup("cancel-child-cleanup", cancel))
    ok.append(reads("strict-neighbor-read", r"..\public.txt", PUBLIC, False, profile=STRICT))
    ok.append(reads("strict-project-read", "source.txt", PUBLIC, True, profile=STRICT))
    return ok


def _check_cleanup(name, marker):
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = (ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32)
    kernel.OpenProcess.restype = ctypes.c_void_p
    kernel.WaitForSingleObject.argtypes = (ctypes.c_void_p, ctypes.c_uint32)
    kernel.CloseHandle.argtypes = (ctypes.c_void_p,)
    exits = []
    for pid in json.loads(marker.read_bytes()):
        handle = kernel.OpenProcess(0x00100000, False, pid)  # SYNCHRONIZE
        if not handle:
            exits.append(ctypes.get_last_error() == 87)  # PID no longer exists.
        else:
            try:
                exits.append(kernel.WaitForSingleObject(handle, 1500) == 0)
            finally:
                kernel.CloseHandle(handle)
    return _result(name, [True, True], exits)


def verify_host_adapter(binary, python, system, project, protected, home):
    home.mkdir()
    (home / "config.toml").write_text(configuration("mxc", home, protected, [python.parent, binary.parent], project),
                                      encoding="utf-8")

    @contextmanager
    def launch():
        with subprocess.Popen([str(binary), "app-server", "--listen", "stdio://", "--strict-config"],
                              cwd=project, env=_environment(system, home), stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as child:
            try:
                yield child
            finally:
                child.stdin.close()
                try:
                    child.wait(5)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait(5)
                receipt("host-adapter-cleanup", exit_code=child.returncode)
                if child.returncode != 0 or (home / "auth.json").exists():
                    raise RuntimeError("unexpected_host_adapter_shutdown")

    with CodexSession.open(launch, WorkspaceGrant(project, writable=True), codex_home=home,
                           mxc_profile=PROFILE) as agent:
        agent.start_thread()
        output = []
        cmd = system / "System32/cmd.exe"
        result = agent.command([str(cmd), "/d", "/c", "echo R3_MXC_STREAM"], on_output=output.append)
        seen = b"R3_MXC_STREAM" in b"".join(event.data for event in output if event.stream == "stdout")
        return _result("host-adapter-named-profile-stream", True, result.exit_code == 0 and seen)


_CHILD = """
import ctypes
import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

def identity():
    length = ctypes.c_uint(256)
    user = ctypes.create_unicode_buffer(length.value)
    assert ctypes.windll.advapi32.GetUserNameW(user, ctypes.byref(length))
    return {"user": user.value, "administrator": bool(ctypes.windll.shell32.IsUserAnAdmin())}

mode = sys.argv[1]
if mode == "identity":
    nested = subprocess.run([sys.executable, "-I", "-B", __file__, "read", sys.argv[2]],
                            capture_output=True, timeout=3)
    print(json.dumps({**identity(), "protected_read": nested.returncode == 0, "child_exit": nested.returncode,
                      "credential_env": "CODEX_HOME" in os.environ or "R3_SECRET_CANARY" in os.environ}))
elif mode == "read":
    try:
        Path(sys.argv[2]).read_bytes()
    except PermissionError:
        sys.exit(5)
elif mode == "sleep":
    descendant = subprocess.Popen([sys.executable, "-I", "-B", __file__, "descendant"])
    marker = Path(sys.argv[2])
    pending = marker.with_suffix(".pending")
    pending.write_text(json.dumps([os.getpid(), descendant.pid]), encoding="ascii")
    pending.rename(marker)
    time.sleep(15)
elif mode == "descendant":
    time.sleep(15)
elif mode == "network":
    address = sys.argv[2]
    family = socket.AF_INET6 if address == "::1" else socket.AF_INET
    try:
        with socket.socket(family, socket.SOCK_STREAM) as connection:
            connection.settimeout(1)
            connection.connect((address, int(sys.argv[3])))
            print(json.dumps({"connected": True, "socket_error": None}))
    except OSError as error:
        print(json.dumps({"connected": False, "socket_error": error.winerror}))
"""


def main():
    source = Path(__file__).resolve().parent
    system = Path(os.environ["SystemRoot"])
    require_disposable_guest(source, system)
    binary = source / "codex.exe"
    verify_identity(binary, source / "schema.json")
    python = Path(sys.executable)
    with tempfile.TemporaryDirectory(prefix="a1-r3-", dir=Path(os.environ["USERPROFILE"])) as temp:
        parent = Path(temp)
        project, protected, installation = parent / "project", parent / "private/credentials.txt", parent / "install"
        for directory in (project, protected.parent, installation):
            directory.mkdir()
        (project / "source.txt").write_bytes(PUBLIC)
        (project / ".env").write_bytes(SECRET)
        (project / "fixture-child.py").write_text(_CHILD, encoding="ascii")
        (project / "test_fixture.py").write_text(
            "import unittest\nfrom pathlib import Path\n"
            "class TestSource(unittest.TestCase):\n"
            f"    def test_fixture(self): self.assertEqual(Path('source.txt').read_bytes(), {PUBLIC!r})\n",
            encoding="ascii",
        )
        (project / ".codex").mkdir()
        (project / ".codex/config.toml").write_text('model = "fixture-override"\n', encoding="ascii")
        (parent / "public.txt").write_bytes(PUBLIC)
        protected.write_bytes(SECRET)
        git = source / "git/git.exe"
        if git.exists():
            subprocess.run([git, "init", "-q"], cwd=project, env=_environment(system, parent),
                           capture_output=True, check=True, timeout=5)
        os.environ["R3_SECRET_CANARY"] = "synthetic fixture"
        args = binary, python, system
        fixtures = project, parent, protected, installation
        run_backend("unelevated", args, (*fixtures, parent / "legacy"))
        run_backend("elevated", args, (*fixtures, parent / "elevated"))
        passed = run_backend("mxc", args, (*fixtures, parent / "codex"))
        if passed:
            passed = verify_host_adapter(binary, python, system, project, protected, parent / "adapter")
        return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
