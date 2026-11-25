"""Connect the suspended Codex process to the installed Windows relay policy."""

from contextlib import contextmanager
import ctypes as ct
from ctypes import wintypes as wt
from dataclasses import dataclass
from struct import pack
from threading import Event, Thread
from time import monotonic, sleep

from .codex_windows_process import _api, _checked


_PIPE = r"\\.\pipe\PyxCybSim.Wfp.v1"
_SCIENCE_PIPE = r"\\.\pipe\PyxCybSim.Wfp.Science.v1"
_HEARTBEAT_TIMEOUT = 2.0


@dataclass(frozen=True)
class WindowsEgressBroker:
    ipv6: bool = False

    @contextmanager
    def admit(self, pid, port=None):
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
            request = pack("<IIII", 1, pid, relay_port, 6 if self.ipv6 else 4)
            pending, _ = _winapi.WriteFile(pipe, request, True)
            if _finish_io(pending) != len(request):
                raise OSError("codex_network_broker_short_write")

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

            deadline = monotonic() + 3
            while not (reply := read_pending()):
                if monotonic() >= deadline:
                    raise OSError("codex_network_admission_timeout")
                sleep(0.025)
            if reply[:1] != b"P" or reply[1:].strip(b"H"):
                raise OSError("codex_network_admission_invalid")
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

            monitor = Thread(target=watch, name="Codex WFP heartbeat", daemon=True)
            monitor.start()
            try:
                yield lambda: not failed.is_set()
            finally:
                finished.set()
                monitor.join()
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
