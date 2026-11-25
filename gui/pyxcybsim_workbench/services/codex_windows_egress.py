"""Connect the suspended Codex process to the installed Windows relay policy."""

from collections.abc import Callable
from contextlib import contextmanager
import ctypes as ct
from ctypes import wintypes as wt
from dataclasses import dataclass
from ipaddress import ip_address
from struct import Struct, pack
from threading import Event, Thread
from time import monotonic, sleep

from .codex_windows_process import _api, _checked


_PIPE = r"\\.\pipe\PyxCybSim.Wfp.v4"
_SCIENCE_PIPE = r"\\.\pipe\PyxCybSim.Wfp.Science.v4"
_HEARTBEAT_TIMEOUT = 2.0
_REPLY = Struct("<QIIII")
_ACTIVATED = Struct("<I")


def tool_destination(address, port):
    """Authorize one literal unicast TCP address and port."""
    if not isinstance(address, str) or "%" in address or type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("codex_tool_network_destination")
    address = ip_address(address)
    if (address.is_unspecified or address.is_multicast or address.is_link_local
            or getattr(address, "ipv4_mapped", None) is not None
            or address.version == 4 and not 0 < address.packed[0] < 224):
        raise ValueError("codex_tool_network_destination")
    return address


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
    def admit(self, process, pid, job, port=None, *, tool=None):
        """Hold the broker connection for a relay, an offline worker or one local tool."""
        import _winapi

        kernel = ct.WinDLL("kernel32", use_last_error=True)
        peek = _api(kernel, "PeekNamedPipe", wt.BOOL, wt.HANDLE, ct.c_void_p, wt.DWORD,
                    ct.c_void_p, ct.POINTER(wt.DWORD), ct.c_void_p)
        if tool is None:
            mode, address, image, ttl = (1 if port is None else 0), bytes(16), 0, 0
            family, endpoint = (6 if self.ipv6 else 4), (port or 0)
        else:
            if port is not None:
                raise ValueError("codex_tool_network_conflicts_with_relay")
            destination, endpoint, image, until = tool
            ttl = min(60000, int((until - monotonic()) * 1000))
            if ttl < 1:
                raise OSError("codex_tool_network_expired")
            mode, family, address = 2, destination.version, destination.packed.ljust(16, b"\0")
        path = _SCIENCE_PIPE if mode == 1 else _PIPE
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

            write(pack("<IIIIQQII16sQ", 4, pid, endpoint, family, process, job, mode, ttl, address, image))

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
