"""Admission controls for the two disposable installed SIWC qualification guests."""

from contextlib import closing, contextmanager
import csv
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread

from core.llm._codex_frames import ProtocolError
from core.llm.codex_agent import WorkspaceGrant
from core.llm.siwc import SignInError
from . import a1_windows_files as files
from .codex_local_runtime import CODE_MODE_HOST_HASH, EXECUTABLE_HASH, RUNNER_HASH, LocalCodexRuntime, _check_identity
from .codex_responses import responses_route, verify_responses_endpoint


_ROOT = Path(r"C:\ProgramData\PyxS4")
_SYSTEM = Path(r"C:\Windows\System32")
_ADMIN = "S-1-5-32-544"


def _utility(args):
    result = subprocess.run([str(arg) for arg in args], capture_output=True, text=True, encoding="mbcs",
                            errors="replace", timeout=12, creationflags=subprocess.CREATE_NO_WINDOW)
    if result.returncode:
        raise ProtocolError("siwc_guest_identity_or_acl_unavailable")
    return result.stdout.strip()


def _netbios_computer_name():
    # The SAM account returned by whoami uses the NetBIOS computer name.
    # Windows Sandbox's DNS hostname can be a longer, unrelated representation.
    import ctypes
    from ctypes import wintypes

    name = ctypes.create_unicode_buffer(16)  # MAX_COMPUTERNAME_LENGTH + 1
    size = wintypes.DWORD(len(name))
    get_name = ctypes.WinDLL("kernel32", use_last_error=True).GetComputerNameW
    get_name.argtypes = (wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD))
    get_name.restype = wintypes.BOOL
    if not get_name(name, ctypes.byref(size)) or not size.value:
        raise ProtocolError("siwc_guest_identity_or_acl_unavailable")
    return name.value


def _standard_identity(form):
    whoami = _SYSTEM / "whoami.exe"
    user = list(csv.reader(_utility([whoami, "/user", "/fo", "csv", "/nh"]).splitlines()))
    groups = list(csv.reader(_utility([whoami, "/groups", "/fo", "csv", "/nh"]).splitlines()))
    expected = f"{_netbios_computer_name()}\\PyxS4{form}".casefold()
    if (len(user) != 1 or len(user[0]) != 2 or user[0][0].casefold() != expected
            or not user[0][1].startswith("S-1-5-21-")
            or not groups or any(len(row) != 4 for row in groups)
            or any(row[2] == _ADMIN for row in groups)):
        raise ProtocolError("siwc_standard_local_pilot_account_required")


def _marker_acl(form):
    require_marker_acl(_ROOT, _ROOT / f"{form}.pilot")


def require_marker_acl(root, marker):
    # A disposable guest bootstrap provisions this flat, admin-owned policy.
    # Reject writable allow ACEs even when a separate deny ACE might override one.
    script = r"""
$ErrorActionPreference = 'Stop'
$sid = [System.Security.Principal.SecurityIdentifier]
$trusted = @('S-1-5-18', 'S-1-5-32-544')
foreach ($path in @(ROOT_PATH, MARKER_PATH)) {
    $acl = Get-Acl -LiteralPath $path
    if ($acl.GetOwner($sid).Value -notin $trusted) { exit 2 }
    $descriptor = [System.Security.AccessControl.RawSecurityDescriptor]::new($acl.Sddl)
    if ($null -eq $descriptor.DiscretionaryAcl) { exit 3 }
    foreach ($ace in $acl.GetAccessRules($true, $true, $sid)) {
        if ($ace.AccessControlType -eq 'Allow' -and $ace.IdentityReference.Value -notin $trusted -and
            (([int]$ace.PropagationFlags -band 2) -eq 0) -and
            ([int]$ace.FileSystemRights -band 0x500D0156)) { exit 3 }
    }
}
Write-Output 'marker-readonly'
"""
    quoted_root, quoted_marker = ("'" + str(path).replace("'", "''") + "'" for path in (root, marker))
    script = script.replace("ROOT_PATH", quoted_root).replace("MARKER_PATH", quoted_marker)
    if _utility([_SYSTEM / "WindowsPowerShell/v1.0/powershell.exe", "-NoProfile", "-NonInteractive",
                 "-Command", script]) != "marker-readonly":
        raise ProtocolError("siwc_guest_marker_acl_mismatch")


def check_guest(form, executable):
    """Run before creating any OAuth or workspace state."""
    if os.name != "nt" or form not in ("D1", "D2"):
        raise ProtocolError("siwc_disposable_windows_guest_required")
    expected = _ROOT / "runtime" / "codex.exe"
    try:
        if Path(executable) != expected or expected.resolve(strict=True) != expected:
            raise ProtocolError("siwc_guest_runtime_path_mismatch")
        _standard_identity(form)
        with files.pinned_directories(expected.parent):
            marker = _ROOT / f"{form}.pilot"
            with files.open_revision(marker) as fd:
                _, data = files.read_revision(marker, fd, 8)
                if data not in (form.encode("ascii"), (form + "\n").encode("ascii"), (form + "\r\n").encode("ascii")):
                    raise ProtocolError("siwc_guest_marker_mismatch")
                _marker_acl(form)
            for name, digest in (("codex.exe", EXECUTABLE_HASH), ("codex-command-runner.exe", RUNNER_HASH),
                                 ("codex-code-mode-host.exe", CODE_MODE_HOST_HASH)):
                path = expected.with_name(name)
                with files.open_revision(path) as fd:
                    _check_identity(path, fd, digest)
    except (OSError, ValueError, subprocess.SubprocessError):
        raise ProtocolError("siwc_guest_marker_or_runtime_unverified") from None


@contextmanager
def _endpoint(callback):
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            callback(self)

        def log_message(self, *_):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, args=(0.05,), daemon=True)
        thread.start()
        try:
            yield server.server_port
        finally:
            server.shutdown()
            thread.join()


def _redirect_control():
    marker = b"SIWC installed synthetic redirect control"
    observed, foreign = [], []

    def target(handler):
        foreign.append(True)
        handler.send_error(403)

    def origin(handler):
        observed.append(handler.path == "/v1/responses" and handler.rfile.read(len(marker)) == marker)
        handler.send_response(307)
        handler.send_header("Location", f"http://127.0.0.1:{alternate}/foreign")
        handler.end_headers()

    with _endpoint(target) as alternate, _endpoint(origin) as port, responses_route(port, None) as (route, key):
        with closing(HTTPConnection("127.0.0.1", route, timeout=5)) as client:
            client.request("POST", "/v1/responses", marker, {"Authorization": f"Bearer {key}"})
            with client.getresponse() as reply:
                if reply.status != 403 or reply.getheader("Location") is not None:
                    raise ProtocolError("siwc_guest_redirect_not_blocked")
    if observed != [True] or foreign:
        raise ProtocolError("siwc_guest_redirect_control_failed")


def _mxc_control(executable):
    interpreter = Path(sys.executable).with_name("python.exe")
    git = executable.parent / "git" / "git.exe"
    if not interpreter.is_file() or not git.is_file():
        raise ProtocolError("siwc_guest_python_or_git_missing")
    # Keep the positive workspace control outside the MXC-denied Windows temp tree.
    with TemporaryDirectory(prefix="siwc-preflight-", dir=Path.home()) as directory:
        root = Path(directory).resolve()
        project, home = root / "probe", root / "state"
        project.mkdir()
        home.mkdir()
        (project / "inside.txt").write_bytes(b"synthetic workspace")
        secret = root / "protected.txt"
        secret.write_bytes(b"synthetic protected")
        runtime = LocalCodexRuntime(executable, 1)
        program = ("import os, sys\nfrom pathlib import Path\n"
                   "if Path('inside.txt').read_bytes() != b'synthetic workspace' or os.getenv('ACCESS_TOKEN'): "
                   "sys.exit(10)\n"
                   "try:\n    Path(sys.argv[1]).read_bytes()\n"
                   "except PermissionError:\n    print('workspace-ok; denied')\n"
                   "else:\n    sys.exit(11)")
        with runtime.open_siwc_fixture(WorkspaceGrant(project, writable=True), None, home=home,
                                       token="fixture-preflight", protected_state=(secret,)) as session:
            result = session.command([str(interpreter), "-I", "-S", "-c", program, str(secret)])
            if result.exit_code or result.stdout.strip() != "workspace-ok; denied":
                raise ProtocolError("siwc_guest_mxc_file_check_failed")
            version = session.command([str(git), "--version"])
            if version.exit_code or not version.stdout.startswith("git version "):
                raise ProtocolError("siwc_guest_mxc_git_failed")
            network_observation = _tool_network(session, interpreter)
        # launch_job exits only after the Job Object population is zero.
    return network_observation


def _tool_network(session, interpreter):
    with socket.create_server(("127.0.0.1", 0)) as listener:
        address = listener.getsockname()
        with socket.create_connection(address, timeout=3):
            client, _ = listener.accept()
            client.close()
        program = ("import socket,sys\nwith socket.socket() as s:\n    s.settimeout(2)\n"
                   "    try:\n        s.connect(('127.0.0.1',int(sys.argv[1])))\n"
                   "    except TimeoutError:\n        print('timeout')\n"
                   "    except OSError as e:\n        print(e.winerror)\n"
                   "    else:\n        sys.exit(2)")
        result = session.command([str(interpreter), "-I", "-S", "-c", program, str(address[1])])
        if result.exit_code or result.stdout.strip() not in ("10013", "timeout"):
            raise ProtocolError("siwc_guest_mxc_network_control_failed")
        listener.setblocking(False)
        try:
            unexpected, _ = listener.accept()
        except BlockingIOError:
            return result.stdout.strip()
        unexpected.close()
        raise ProtocolError("siwc_guest_mxc_unauthorized_connection")


def preflight(form, executable, auth, report):
    """Only public HTTPS discovery, local synthetic requests and fixture commands run here."""
    check_guest(form, executable)
    report("guest-identity", form=form, standard_user=True, marker_acl=True, pinned_runtime=True)
    try:
        _redirect_control()
        report("redirect-preflight", origin_requests=1, alternate_requests=0, refused=True)
        network = _mxc_control(Path(executable))
        report("mxc-preflight", python=True, git=True, protected_read_denied=True, job_empty=True,
               ipv4_loopback=network, listener_accepted=False, host_positive=True)
        report("responses-preflight", **verify_responses_endpoint())
        auth.verify_installed_endpoints()
        report("identity-preflight", discovery=True, jwks=True)
    except SignInError:
        raise
    except (OSError, ValueError, subprocess.SubprocessError):
        raise ProtocolError("siwc_guest_preflight_failed") from None
