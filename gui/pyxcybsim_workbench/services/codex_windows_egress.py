"""Connect the suspended Codex process to the installed Windows relay policy."""

from collections.abc import Callable
from contextlib import contextmanager
import ctypes as ct
from ctypes import wintypes as wt
from dataclasses import dataclass
from struct import Struct, pack
from threading import Event, Thread
from time import monotonic, sleep

from .codex_windows_process import _api, _checked


_PIPE = r"\\.\pipe\PyxCybSim.Wfp.v3"
_SCIENCE_PIPE = r"\\.\pipe\PyxCybSim.Wfp.Science.v3"
_HEARTBEAT_TIMEOUT = 2.0
_REPLY = Struct("<QIIII")
_ACTIVATED = Struct("<I")


@dataclass(frozen=True)
class _Admission:
    token: int
    activate: Callable[[], None]
    healthy: Callable[[], bool]
    direct_access: tuple[int, int]


@dataclass(frozen=True)
class WindowsEgressBroker:
    ipv6: bool = False

    @contextmanager
    def admit(self, process, pid, job, port=None):
        """Hold the broker connection while the Job can reach this relay."""
        import _winapi

        kernel = ct.WinDLL("kernel32", use_last_error=True)
        peek = _api(kernel, "PeekNamedPipe", wt.BOOL, wt.HANDLE, ct.c_void_p, wt.DWORD,
                    ct.c_void_p, ct.POINTER(wt.DWORD), ct.c_void_p)
        path, relay_port = (_SCIENCE_PIPE, 0) if port is None else (_PIPE, port)
        deadline = monotonic() + 3
        while True:
            try:
                pipe = _winapi.CreateFile(path, 0xC0020000, 0, 0, 3, 0x40110000, 0)
                break  # Read, write, READ_CONTROL, SECURITY_SQOS_PRESENT | SECURITY_IDENTIFICATION.
            except OSError as exc:
                if exc.winerror not in (2, 231) or monotonic() >= deadline:
                    raise OSError("codex_network_broker_unavailable") from exc
                sleep(0.025)
        try:
            _require_system_owner(kernel, pipe)
            def write(data):
                pending, _ = _winapi.WriteFile(pipe, data, True)
                if _finish_io(pending) != len(data):
                    raise OSError("codex_network_broker_short_write")

            write(pack("<IIIIQQ", 3, pid, relay_port, 6 if self.ipv6 else 4, process, job))

            def read_pending():
                count = wt.DWORD()
                _checked(peek(pipe, None, 0, None, ct.byref(count), None))
                if count.value > 256:
                    raise OSError("codex_network_broker_reply_size")
                if not count.value:
                    return b""
                pending, _ = _winapi.ReadFile(pipe, count.value, True)
                _finish_io(pending)
                return pending.getbuffer()

            def read_reply(size):
                deadline = monotonic() + 3
                data = bytearray()
                while len(data) < size:
                    data.extend(read_pending())
                    if len(data) >= size:
                        break
                    if monotonic() >= deadline:
                        raise OSError("codex_network_admission_timeout")
                    sleep(0.025)
                return data

            reply = read_reply(_REPLY.size)
            token, stage, error, direct_query, direct_duplicate = _REPLY.unpack_from(reply)
            if stage or error or not token:
                raise OSError(f"codex_broker_admission_stage_{stage}_winerror_{error}")
            finished, failed = Event(), Event()

            def watch():
                last = monotonic()
                try:
                    while not finished.wait(0.05):
                        reply = read_pending()
                        if reply.strip(b"H") or monotonic() - last >= _HEARTBEAT_TIMEOUT:
                            break
                        if reply:
                            last = monotonic()
                except OSError:
                    pass
                failed.set()

            try:
                if len(reply) != _REPLY.size:
                    raise OSError("codex_network_admission_invalid")
                _require_token_view(kernel, token)
                monitor = Thread(target=watch, name="Codex WFP heartbeat", daemon=True)

                def activate():
                    if monitor.ident is not None:
                        raise OSError("codex_network_lease_already_active")
                    write(b"C")
                    result = read_reply(_ACTIVATED.size)
                    (error,) = _ACTIVATED.unpack_from(result)
                    if error or result[_ACTIVATED.size:].strip(b"H"):
                        raise OSError(f"codex_network_activation_winerror_{error}")
                    monitor.start()

                try:
                    yield _Admission(token, activate, lambda: monitor.ident is not None and not failed.is_set(),
                                     (direct_query, direct_duplicate))
                finally:
                    finished.set()
                    if monitor.ident is not None:
                        monitor.join()
            finally:
                _winapi.CloseHandle(token)
        finally:
            _winapi.CloseHandle(pipe)


def _finish_io(pending):
    import _winapi

    if _winapi.WaitForSingleObject(pending.event, 500) != _winapi.WAIT_OBJECT_0:
        pending.cancel()
        pending.GetOverlappedResult(True)
        raise OSError("codex_network_broker_io_timeout")
    size, error = pending.GetOverlappedResult(False)
    if error:
        raise ct.WinError(error)
    return size


def _require_token_view(kernel, token):
    advapi = ct.WinDLL("advapi32", use_last_error=True)
    handle_info = _api(kernel, "GetHandleInformation", wt.BOOL, wt.HANDLE, ct.POINTER(wt.DWORD))
    token_info = _api(advapi, "GetTokenInformation", wt.BOOL, wt.HANDLE, wt.DWORD, ct.c_void_p,
                      wt.DWORD, ct.POINTER(wt.DWORD))
    flags = wt.DWORD()
    _checked(handle_info(token, ct.byref(flags)))
    if flags.value:
        raise OSError("codex_broker_token_handle_flags")
    for kind, expected in ((8, 2), (9, 1)):  # TokenImpersonation, SecurityIdentification.
        value, length = wt.DWORD(), wt.DWORD()
        _checked(token_info(token, kind, ct.byref(value), ct.sizeof(value), ct.byref(length)))
        if value.value != expected:
            raise OSError("codex_broker_token_scope")


def _require_system_owner(kernel, pipe):
    advapi = ct.WinDLL("advapi32", use_last_error=True)
    security = _api(advapi, "GetSecurityInfo", wt.DWORD, wt.HANDLE, wt.DWORD, wt.DWORD,
                    ct.POINTER(ct.c_void_p), ct.c_void_p, ct.c_void_p, ct.c_void_p,
                    ct.POINTER(ct.c_void_p))
    well_known = _api(advapi, "IsWellKnownSid", wt.BOOL, ct.c_void_p, ct.c_int)
    free = _api(kernel, "LocalFree", ct.c_void_p, ct.c_void_p)
    owner, descriptor = ct.c_void_p(), ct.c_void_p()
    error = security(pipe, 1, 1, ct.byref(owner), None, None, None, ct.byref(descriptor))
    if error:
        raise ct.WinError(error)
    try:
        if not well_known(owner, 22):  # WinLocalSystemSid
            raise OSError("codex_network_broker_identity_mismatch")
    finally:
        free(descriptor)
