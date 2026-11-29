"""Start the Codex stdio server inside a Windows kill-on-close Job Object."""

from collections.abc import Callable
from contextlib import ExitStack, contextmanager
import ctypes as ct
from ctypes import wintypes as wt
from dataclasses import dataclass, field
import os
from pathlib import Path
import subprocess
from threading import Event, RLock, Thread
from time import monotonic, sleep
from types import SimpleNamespace


class _BasicLimits(ct.Structure):
    _fields_ = [("process_time", ct.c_int64), ("job_time", ct.c_int64), ("flags", wt.DWORD),
                ("minimum", ct.c_size_t), ("maximum", ct.c_size_t), ("active", wt.DWORD),
                ("affinity", ct.c_size_t), ("priority", wt.DWORD), ("scheduling", wt.DWORD)]


class _ExtendedLimits(ct.Structure):
    _fields_ = [("basic", _BasicLimits), ("io_counts", ct.c_uint64 * 6),
                ("memory_limits", ct.c_size_t * 4)]


class _Accounting(ct.Structure):
    _fields_ = [("times", ct.c_int64 * 4), ("faults", wt.DWORD), ("total", wt.DWORD),
                ("active", wt.DWORD), ("terminated", wt.DWORD)]


class _StartupInfo(ct.Structure):
    _fields_ = [
        ("size", wt.DWORD), ("reserved", wt.LPWSTR), ("desktop", wt.LPWSTR), ("title", wt.LPWSTR),
        ("position_and_size", wt.DWORD * 7), ("flags", wt.DWORD), ("show", wt.WORD),
        ("reserved_length", wt.WORD), ("reserved_data", ct.c_void_p),
        ("stdin", wt.HANDLE), ("stdout", wt.HANDLE), ("stderr", wt.HANDLE),
    ]


class _ProcessInfo(ct.Structure):
    _fields_ = [("process", wt.HANDLE), ("thread", wt.HANDLE), ("pid", wt.DWORD), ("tid", wt.DWORD)]


class _SidAndAttributes(ct.Structure):
    _fields_ = [("sid", ct.c_void_p), ("attributes", wt.DWORD)]


class _TokenGroups(ct.Structure):
    _fields_ = [("count", wt.DWORD), ("groups", _SidAndAttributes * 1)]


@dataclass(frozen=True)
class WindowsLogon:
    """Provisioned local account for offline composition. Supply a fresh, mutable UTF-16 password buffer."""

    username: str
    sid: str
    profile: Path
    password_buffer: Callable[[], ct.Array] = field(repr=False, compare=False)


def _api(kernel, name, result, *arguments):
    function = getattr(kernel, name)
    function.argtypes, function.restype = arguments, result
    return function


def _checked(value):
    if not value:
        raise ct.WinError(ct.get_last_error())
    return value


def _token_identity(kernel, process, profile=None, *, token_view=None):
    import _winapi

    advapi = ct.WinDLL("advapi32", use_last_error=True)
    open_token = _api(advapi, "OpenProcessToken", wt.BOOL, wt.HANDLE, wt.DWORD, ct.POINTER(wt.HANDLE))
    token_info = _api(advapi, "GetTokenInformation", wt.BOOL, wt.HANDLE, wt.DWORD, ct.c_void_p,
                      wt.DWORD, ct.POINTER(wt.DWORD))
    sid_string = _api(advapi, "ConvertSidToStringSidW", wt.BOOL, ct.c_void_p, ct.POINTER(wt.LPWSTR))
    free = _api(kernel, "LocalFree", ct.c_void_p, ct.c_void_p)

    def info(kind):
        size = wt.DWORD()
        token_info(token, kind, None, 0, ct.byref(size))
        _checked(size.value)
        buffer = ct.create_string_buffer(size.value)
        _checked(token_info(token, kind, buffer, size.value, ct.byref(size)))
        return buffer

    with ExitStack() as stack:
        token = wt.HANDLE(token_view)
        if token_view is None:
            _checked(open_token(process, 0x8, ct.byref(token)))  # TOKEN_QUERY
            stack.callback(_winapi.CloseHandle, token.value)
        user = info(1)  # TokenUser
        sid = wt.LPWSTR()
        _checked(sid_string(_SidAndAttributes.from_buffer(user).sid, ct.byref(sid)))
        stack.callback(free, ct.cast(sid, ct.c_void_p))
        if profile is not None:
            group_info = info(2)  # TokenGroups
            groups = (_SidAndAttributes * wt.DWORD.from_buffer(group_info).value).from_buffer(
                group_info, _TokenGroups.groups.offset)
            well_known = _api(advapi, "IsWellKnownSid", wt.BOOL, ct.c_void_p, ct.c_int)
            if any(well_known(group.sid, 26) for group in groups):  # WinBuiltinAdministratorsSid
                raise OSError("codex_logon_account_must_be_standard")
            userenv = ct.WinDLL("userenv", use_last_error=True)
            get_profile = _api(userenv, "GetUserProfileDirectoryW", wt.BOOL, wt.HANDLE,
                               wt.LPWSTR, ct.POINTER(wt.DWORD))
            length = wt.DWORD()
            get_profile(token, None, ct.byref(length))
            actual = ct.create_unicode_buffer(_checked(length.value))
            _checked(get_profile(token, actual, ct.byref(length)))
            if Path(actual.value) != profile:
                raise OSError("codex_logon_profile_mismatch")
        return sid.value


def _create_with_logon(identity, executable, args, cwd, environment, handles):
    advapi = ct.WinDLL("advapi32", use_last_error=True)
    create = _api(advapi, "CreateProcessWithLogonW", wt.BOOL,
                  wt.LPCWSTR, wt.LPCWSTR, wt.LPWSTR, wt.DWORD, wt.LPCWSTR, wt.LPWSTR, wt.DWORD,
                  ct.c_void_p, wt.LPCWSTR, ct.POINTER(_StartupInfo), ct.POINTER(_ProcessInfo))
    startup = _StartupInfo(size=ct.sizeof(_StartupInfo), flags=subprocess.STARTF_USESTDHANDLES)
    startup.stdin, startup.stdout, startup.stderr = handles
    command = ct.create_unicode_buffer(subprocess.list2cmdline([str(executable), *args]))
    block = ct.create_unicode_buffer("\0".join(
        f"{key}={environment[key]}" for key in sorted(environment, key=str.casefold)) + "\0")
    password = identity.password_buffer()
    if not isinstance(password, ct.Array) or password._type_ is not ct.c_wchar:
        raise TypeError("codex_logon_password_buffer_required")
    try:
        if not password or password[-1] != "\0":
            raise ValueError("codex_logon_password_buffer_not_terminated")
        child = _ProcessInfo()
        flags = subprocess.CREATE_NO_WINDOW | 0x4 | 0x400  # Suspended, Unicode environment.
        _checked(create(identity.username, ".", password, 1, str(executable), command, flags,
                        block, str(cwd), ct.byref(startup), ct.byref(child)))  # LOGON_WITH_PROFILE
        return child.process, child.thread, child.pid
    finally:
        ct.memset(ct.addressof(password), 0, ct.sizeof(password))


@contextmanager
def launch_job(executable, args, cwd, environment, *, identity=None, stop_signal=None, admission=None):
    import _winapi
    import msvcrt

    kernel = ct.WinDLL("kernel32", use_last_error=True)
    create = _api(kernel, "CreateJobObjectW", wt.HANDLE, ct.c_void_p, wt.LPCWSTR)
    configure = _api(kernel, "SetInformationJobObject", wt.BOOL, wt.HANDLE, ct.c_int, ct.c_void_p, wt.DWORD)
    assign = _api(kernel, "AssignProcessToJobObject", wt.BOOL, wt.HANDLE, wt.HANDLE)
    resume = _api(kernel, "ResumeThread", wt.DWORD, wt.HANDLE)
    terminate = _api(kernel, "TerminateJobObject", wt.BOOL, wt.HANDLE, wt.UINT)
    query = _api(kernel, "QueryInformationJobObject", wt.BOOL, wt.HANDLE, ct.c_int,
                 ct.c_void_p, wt.DWORD, ct.c_void_p)
    if identity is not None:
        from .credential_host_windows import private_pipe

        current = _api(kernel, "GetCurrentProcess", wt.HANDLE)()
        if _token_identity(kernel, current) == identity.sid:
            raise OSError("codex_logon_account_must_differ_from_workbench")
        create_pipe = private_pipe
    else:
        create_pipe = os.pipe

    # Admission outlives the Job. A network exception must never be released
    # while an admitted process can still execute during ordinary teardown.
    with ExitStack() as policy, ExitStack() as stack:
        job = _checked(create(None, None))
        job_open = True
        job_lock = RLock()

        def close_job():
            nonlocal job_open
            with job_lock:
                if job_open:
                    job_open = False
                    _winapi.CloseHandle(job)

        def terminate_job():
            with job_lock:
                if job_open and not terminate(job, 1):
                    close_job()  # Independent KILL_ON_JOB_CLOSE fallback.

        stack.callback(close_job)
        limits = _ExtendedLimits()
        limits.basic.flags = 0x2000  # KILL_ON_JOB_CLOSE, with breakaway disabled.
        _checked(configure(job, 9, ct.byref(limits), ct.sizeof(limits)))
        with ExitStack() as child_ends:
            def pipe(inbound):
                read, write = create_pipe()
                child, parent = (read, write) if inbound else (write, read)
                child_ends.callback(os.close, child)
                stream = stack.enter_context(os.fdopen(parent, "wb" if inbound else "rb"))
                os.set_inheritable(child, True)
                return stream, msvcrt.get_osfhandle(child)

            stdin, input_handle = pipe(True)
            stdout, output_handle = pipe(False)
            err = child_ends.enter_context(open(os.devnull, "wb"))
            os.set_inheritable(err.fileno(), True)
            error_handle = msvcrt.get_osfhandle(err.fileno())
            handles = [input_handle, output_handle, error_handle]
            if identity is None:
                startup = subprocess.STARTUPINFO(dwFlags=subprocess.STARTF_USESTDHANDLES,
                    hStdInput=input_handle, hStdOutput=output_handle, hStdError=error_handle,
                    lpAttributeList={"handle_list": handles})
                process, thread, pid, _ = _winapi.CreateProcess(
                    str(executable), subprocess.list2cmdline([str(executable), *args]), None, None, True,
                    subprocess.CREATE_NO_WINDOW | 0x4, environment, str(cwd), startup)
            else:
                process, thread, pid = _create_with_logon(identity, executable, args, cwd, environment, handles)
            stack.callback(_winapi.CloseHandle, process)
            # On any failure after CreateProcess, kill-on-close must precede
            # disposal of pipes that the transport threads may be using.
            stack.callback(close_job)
            child_ends.callback(_winapi.CloseHandle, thread)
            try:
                _checked(assign(job, process))
                # A broker-backed admission verifies the same suspended child
                # with its query-only token view before it commits the lease.
                if (identity is not None and admission is None
                        and _token_identity(kernel, process, identity.profile) != identity.sid):
                    raise OSError("codex_logon_account_sid_mismatch")
                healthy = policy.enter_context(admission(process, pid, job)) if admission is not None else None
                if stop_signal is not None and stop_signal.is_set():
                    raise OSError("codex_launch_revoked")
                if healthy is not None and not healthy():
                    raise OSError("codex_admission_lost")
                if resume(thread) != 1:
                    raise OSError("codex_process_resume_failed")
            except BaseException:
                _winapi.TerminateProcess(process, 1)
                _winapi.WaitForSingleObject(process, 5000)
                raise
        with _watch_job(stop_signal, healthy, terminate_job):
            try:
                def exit_code():
                    if _winapi.WaitForSingleObject(process, 5000) != 0:
                        raise OSError("codex_process_exit_unverified")
                    return _winapi.GetExitCodeProcess(process)

                yield SimpleNamespace(stdin=stdin, stdout=stdout, pid=pid, exit_code=exit_code)
            finally:
                # Terminate the job before closing pipes so a stuck writer cannot
                # prevent teardown. Wait for the entire population to reach zero.
                terminate_job()
                deadline = monotonic() + 5
                if _winapi.WaitForSingleObject(process, 5000) != 0:
                    raise OSError("codex_server_did_not_exit")
                accounting = _Accounting()
                while True:
                    with job_lock:
                        if not job_open:
                            raise OSError("codex_job_population_unverified")
                        _checked(query(job, 1, ct.byref(accounting), ct.sizeof(accounting), None))
                    if not accounting.active:
                        break
                    if monotonic() >= deadline:
                        raise OSError("codex_job_did_not_empty")
                    sleep(0.025)


@contextmanager
def _watch_job(stop_signal, healthy, terminate):
    if stop_signal is None and healthy is None:
        yield
        return

    finished = Event()

    def watch():
        while not finished.is_set():
            try:
                revoked = (stop_signal is not None and stop_signal.is_set()) or (
                    healthy is not None and not healthy())
            except OSError:
                revoked = True
            if revoked:
                if stop_signal is not None:
                    stop_signal.set()
                terminate()
                return
            finished.wait(0.05)

    thread = Thread(target=watch, name="Codex Job watchdog", daemon=True)
    thread.start()
    try:
        yield
    finally:
        finished.set()
        thread.join()
