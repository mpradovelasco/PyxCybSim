"""Create the private Windows process that renders Assistant math."""
from __future__ import annotations

import _winapi
import ctypes as ct
import math
import msvcrt
import os
import shutil
import stat
import subprocess
import sys
import time
import uuid
from contextlib import ExitStack, contextmanager
from ctypes import wintypes as wt
from pathlib import Path

from .assistant_math_runtime import stage_runtime

PROCESS_BYTES = 512 * 1024 * 1024
_JOB_LIMITS = 0x2108  # KILL_ON_JOB_CLOSE, PROCESS_MEMORY, ACTIVE_PROCESS
_JOB_EXTENDED_LIMITS = 9
_TOKEN_QUERY = 8
_READ_CONTROL = 0x20000
_DACL_INFORMATION = 4
_PTR = ct.c_void_p


class WorkerCancelled(Exception):
    """The owner cancelled before the suspended process could run."""


class _StartupInfo(ct.Structure):
    _fields_ = [
        ("cb", wt.DWORD), ("reserved", wt.LPWSTR), ("desktop", wt.LPWSTR), ("title", wt.LPWSTR),
        *[(key, wt.DWORD) for key in (
            "x", "y", "width", "height", "columns", "lines", "fill", "flags",
        )],
        ("show", wt.WORD), ("reserved_size", wt.WORD), ("reserved_data", _PTR),
        ("stdin", wt.HANDLE), ("stdout", wt.HANDLE), ("stderr", wt.HANDLE), ("attributes", _PTR),
    ]


class _ProcessInfo(ct.Structure):
    _fields_ = [
        ("process", wt.HANDLE), ("thread", wt.HANDLE), ("pid", wt.DWORD), ("tid", wt.DWORD),
    ]


class _Capabilities(ct.Structure):
    _fields_ = [("sid", _PTR), ("capabilities", _PTR), ("count", wt.DWORD), ("reserved", wt.DWORD)]


class _SecurityAttributes(ct.Structure):
    _fields_ = [("size", wt.DWORD), ("descriptor", _PTR), ("inherit", wt.BOOL)]


class _BasicJobLimits(ct.Structure):
    _fields_ = [
        ("process_time", ct.c_int64), ("job_time", ct.c_int64), ("flags", wt.DWORD),
        ("min_ws", ct.c_size_t), ("max_ws", ct.c_size_t), ("active", wt.DWORD),
        ("affinity", ct.c_size_t), ("priority", wt.DWORD), ("scheduling", wt.DWORD),
    ]


class _JobLimits(ct.Structure):
    _fields_ = [
        ("basic", _BasicJobLimits), ("io", ct.c_uint64 * 6),
        ("process_memory", ct.c_size_t), ("job_memory", ct.c_size_t),
        ("peak_process", ct.c_size_t), ("peak_job", ct.c_size_t),
    ]


def _api(dll, name, result, *arguments):
    function = getattr(dll, name)
    function.restype = result
    function.argtypes = arguments
    return function


_kernel = ct.WinDLL("kernel32", use_last_error=True)
_adv = ct.WinDLL("advapi32", use_last_error=True)
_userenv = ct.WinDLL("userenv", use_last_error=True)
_shell = ct.WinDLL("shell32", use_last_error=True)
_ole = ct.WinDLL("ole32", use_last_error=True)
_create_profile = _api(_userenv, "CreateAppContainerProfile", ct.c_long, wt.LPCWSTR, wt.LPCWSTR,
                       wt.LPCWSTR, _PTR, wt.DWORD, ct.POINTER(_PTR))
_delete_profile = _api(_userenv, "DeleteAppContainerProfile", ct.c_long, wt.LPCWSTR)
_free_sid = _api(_adv, "FreeSid", _PTR, _PTR)
_local_free = _api(_kernel, "LocalFree", _PTR, _PTR)
_task_free = _api(_ole, "CoTaskMemFree", None, _PTR)
_to_string_sid = _api(_adv, "ConvertSidToStringSidW", wt.BOOL, _PTR, ct.POINTER(wt.LPWSTR))
_open_token = _api(_adv, "OpenProcessToken", wt.BOOL, wt.HANDLE, wt.DWORD, ct.POINTER(wt.HANDLE))
_token_info = _api(_adv, "GetTokenInformation", wt.BOOL, wt.HANDLE, ct.c_int, _PTR, wt.DWORD,
                   ct.POINTER(wt.DWORD))
_current_process = _api(_kernel, "GetCurrentProcess", wt.HANDLE)
_volume_path = _api(_kernel, "GetVolumePathNameW", wt.BOOL, wt.LPCWSTR, wt.LPWSTR, wt.DWORD)
_volume_type = _api(_kernel, "GetDriveTypeW", wt.UINT, wt.LPCWSTR)
_volume_information = _api(_kernel, "GetVolumeInformationW", wt.BOOL, wt.LPCWSTR, wt.LPWSTR,
                           wt.DWORD, _PTR, _PTR, ct.POINTER(wt.DWORD), wt.LPWSTR, wt.DWORD)
_known_folder = _api(_shell, "SHGetKnownFolderPath", ct.c_long, _PTR, wt.DWORD, wt.HANDLE,
                    ct.POINTER(wt.LPWSTR))
_sddl_to_descriptor = _api(_adv, "ConvertStringSecurityDescriptorToSecurityDescriptorW", wt.BOOL,
                           wt.LPCWSTR, wt.DWORD, ct.POINTER(_PTR), _PTR)
_descriptor_to_sddl = _api(_adv, "ConvertSecurityDescriptorToStringSecurityDescriptorW", wt.BOOL,
                           _PTR, wt.DWORD, wt.DWORD, ct.POINTER(wt.LPWSTR), _PTR)
_object_security = _api(_adv, "GetKernelObjectSecurity", wt.BOOL, wt.HANDLE, wt.DWORD,
                        _PTR, wt.DWORD, ct.POINTER(wt.DWORD))
_create_directory = _api(_kernel, "CreateDirectoryW", wt.BOOL, wt.LPCWSTR,
                         ct.POINTER(_SecurityAttributes))
_create_job = _api(_kernel, "CreateJobObjectW", wt.HANDLE, _PTR, wt.LPCWSTR)
_set_job = _api(_kernel, "SetInformationJobObject", wt.BOOL, wt.HANDLE, ct.c_int, _PTR, wt.DWORD)
_get_job = _api(_kernel, "QueryInformationJobObject", wt.BOOL, wt.HANDLE, ct.c_int, _PTR,
                wt.DWORD, _PTR)
_assign_job = _api(_kernel, "AssignProcessToJobObject", wt.BOOL, wt.HANDLE, wt.HANDLE)
_in_job = _api(_kernel, "IsProcessInJob", wt.BOOL, wt.HANDLE, wt.HANDLE, ct.POINTER(wt.BOOL))
_init_attrs = _api(_kernel, "InitializeProcThreadAttributeList", wt.BOOL, _PTR, wt.DWORD,
                   wt.DWORD, ct.POINTER(ct.c_size_t))
_set_attr = _api(_kernel, "UpdateProcThreadAttribute", wt.BOOL, _PTR, wt.DWORD, ct.c_size_t, _PTR,
                 ct.c_size_t, _PTR, _PTR)
_delete_attrs = _api(_kernel, "DeleteProcThreadAttributeList", None, _PTR)
_create_process = _api(_kernel, "CreateProcessW", wt.BOOL, wt.LPCWSTR, wt.LPWSTR, _PTR, _PTR,
                       wt.BOOL, wt.DWORD, _PTR, wt.LPCWSTR, ct.POINTER(_StartupInfo),
                       ct.POINTER(_ProcessInfo))
_resume_thread = _api(_kernel, "ResumeThread", wt.DWORD, wt.HANDLE)


def _require(value, operation):
    if not value:
        raise OSError(ct.get_last_error(), operation)
    return value


def _hresult(result, operation):
    if result != 0:
        raise OSError(result & 0xFFFFFFFF, operation)


def _sid_string(sid):
    result = wt.LPWSTR()
    _require(_to_string_sid(sid, ct.byref(result)), "ConvertSidToStringSidW")
    try:
        return result.value
    finally:
        _local_free(ct.cast(result, _PTR))


def _token_field(token, kind):
    size = wt.DWORD()
    _token_info(token, kind, None, 0, ct.byref(size))
    _require(size.value, "GetTokenInformation size")
    buffer = ct.create_string_buffer(size.value)
    _require(_token_info(token, kind, buffer, size, ct.byref(size)), "GetTokenInformation")
    return buffer


@contextmanager
def _process_token(process):
    token = wt.HANDLE()
    _require(_open_token(process, _TOKEN_QUERY, ct.byref(token)), "OpenProcessToken")
    try:
        yield token
    finally:
        _winapi.CloseHandle(token.value)


def _token_sid(token, kind):
    data = _token_field(token, kind)
    return _sid_string(_PTR.from_buffer(data))


def _token_number(token, kind):
    return wt.DWORD.from_buffer_copy(_token_field(token, kind)).value


def _directory_acl(descriptor):
    result = wt.LPWSTR()
    _require(_descriptor_to_sddl(descriptor, 1, _DACL_INFORMATION, ct.byref(result), None),
             "ConvertSecurityDescriptorToStringSecurityDescriptorW")
    try:
        return result.value
    finally:
        _local_free(ct.cast(result, _PTR))


def _known_folder_path(identifier):
    folder = ct.create_string_buffer(uuid.UUID(identifier).bytes_le)
    result = wt.LPWSTR()
    _hresult(_known_folder(folder, 0, None, ct.byref(result)), "SHGetKnownFolderPath")
    try:
        return Path(result.value)
    finally:
        _task_free(ct.cast(result, _PTR))


def _local_appdata():
    # FOLDERID_LocalAppData from KnownFolders.h.
    local = _known_folder_path("F1B32785-6FBA-4FCF-9D55-7B8E7F157091")
    for directory in (local, *local.parents):
        if directory.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise OSError("renderer staging path contains a reparse point")
    volume = ct.create_unicode_buffer(32768)
    _require(_volume_path(str(local), volume, len(volume)), "renderer staging volume")
    attributes = wt.DWORD()
    _require(_volume_information(volume.value, None, 0, None, None, ct.byref(attributes), None, 0),
             "renderer staging volume information")
    if _volume_type(volume.value) != 3 or not attributes.value & 8:
        raise OSError("renderer staging requires a fixed volume with persistent ACLs")
    return local


def _protect_runtime(stack, directory, app_sid):
    with _process_token(_current_process()) as token:
        owner = _token_sid(token, 1)  # TokenUser
    # Explicit recipients only. Medium-integrity broker owns the directory; the
    # low-integrity package SID receives generic RX, inherited by its files.
    spec = f"D:P(A;OICI;FA;;;{owner})(A;OICI;FA;;;SY)(A;OICI;0x1200a9;;;{app_sid})"
    descriptor = _PTR()
    _require(_sddl_to_descriptor(spec, 1, ct.byref(descriptor), None), "renderer staging DACL")
    try:
        attributes = _SecurityAttributes(ct.sizeof(_SecurityAttributes), descriptor, False)
        _require(_create_directory(str(directory), ct.byref(attributes)), "renderer staging directory")
        stack.callback(shutil.rmtree, directory)
        handle = _winapi.CreateFile(str(directory), _READ_CONTROL, 3, 0, 3, 0x02200000, 0)
        stack.callback(_winapi.CloseHandle, handle)
        effective = _read_dacl(handle)
        # The file system can mark a newly assigned DACL as auto-inherited.
        if effective.replace("D:PAI", "D:P") != _directory_acl(descriptor):
            raise OSError("unexpected renderer staging DACL")
        return effective
    finally:
        _local_free(descriptor)


def _read_dacl(handle):
    size = wt.DWORD()
    _object_security(handle, _DACL_INFORMATION, None, 0, ct.byref(size))
    _require(size.value, "renderer staging DACL size")
    actual = ct.create_string_buffer(size.value)
    _require(_object_security(handle, _DACL_INFORMATION, actual, size, ct.byref(size)),
             "renderer staging DACL read")
    return _directory_acl(actual)


def _verify_runtime_permissions(root, root_acl, check):
    # Verify the inherited ACEs on the objects the loader will read. The root
    # DACL was verified at creation; no child process exists during staging.
    rules = root_acl.split("(", 1)[1].replace("OICI", "")
    for parent, directories, files in os.walk(root):
        for name in (*directories, *files):
            check()
            item = Path(parent) / name
            info = item.lstat()
            if (info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
                    or (stat.S_ISREG(info.st_mode) and info.st_nlink != 1)):
                raise OSError("unexpected renderer staging file")
            handle = _winapi.CreateFile(str(item), _READ_CONTROL, 3, 0, 3, 0x02200000, 0)
            try:
                acl = _read_dacl(handle)
                if (not acl.startswith(("D:(", "D:AI("))
                        or acl.split("(", 1)[1].replace("OICI", "").replace("ID", "") != rules):
                    raise OSError("unexpected inherited renderer staging DACL")
            finally:
                _winapi.CloseHandle(handle)


def _verify_process(process, job, app_sid):
    with _process_token(process) as token:
        if (_token_number(token, 29) != 1 or _token_number(token, 20)
                or _token_number(token, 30) or _token_sid(token, 31) != app_sid
                or _token_sid(token, 25) != "S-1-16-4096"):
            raise OSError("unexpected renderer process token")
    membership = wt.BOOL()
    _require(_in_job(process, job, ct.byref(membership)), "IsProcessInJob")
    limits = _JobLimits()
    _require(_get_job(job, _JOB_EXTENDED_LIMITS, ct.byref(limits), ct.sizeof(limits), None),
             "QueryInformationJobObject")
    if (not membership.value or limits.basic.flags != _JOB_LIMITS or limits.basic.active != 1
            or limits.process_memory != PROCESS_BYTES):
        raise OSError("unexpected renderer job limits")


def _check_time(deadline, cancellation):
    if cancellation is not None and cancellation.cancelled:
        raise WorkerCancelled()
    if time.monotonic() >= deadline:
        raise TimeoutError("renderer startup deadline")


def _worker_environment(executable, local):
    # CreateProcess rewrites these profile paths for the AppContainer. The
    # caller's environment, provider settings and PATH are never inherited.
    system = os.environ["SYSTEMROOT"]
    # FOLDERID_Profile; build and alternate launchers can omit USERPROFILE.
    profile = str(_known_folder_path("5E6C858F-0E22-4760-9AFE-EA3317B67173"))
    temp = str(local / "Temp")
    values = {"SYSTEMROOT": system, "WINDIR": system, "USERPROFILE": profile, "LOCALAPPDATA": str(local),
              "TEMP": temp, "TMP": temp, "PATH": str(executable.parent) + os.pathsep + system + r"\System32"}
    return ct.create_unicode_buffer("\0".join(f"{key}={values[key]}" for key in sorted(values)) + "\0\0")


class _Worker:
    def __init__(self, child, root, sid, stdin, stdout):
        self._handle = child.process
        self.pid = child.pid
        self.runtime_root = root
        self.package_sid = sid
        self.stdin = stdin
        self.stdout = stdout
        self.returncode = None

    def wait(self, timeout=None):
        if self.returncode is None:
            interval = 0xFFFFFFFF if timeout is None else math.ceil(timeout * 1000)
            if _winapi.WaitForSingleObject(self._handle, interval) == _winapi.WAIT_TIMEOUT:
                raise subprocess.TimeoutExpired("math worker", timeout)
            self.returncode = _winapi.GetExitCodeProcess(self._handle)
        return self.returncode

    def poll(self):
        try:
            return self.wait(0)
        except subprocess.TimeoutExpired:
            return None

    def kill(self):
        try:
            _winapi.TerminateProcess(self._handle, 1)
        except PermissionError:
            if self.poll() is None:
                raise


def _reap_process(process):
    try:
        if _winapi.WaitForSingleObject(process, 0) == _winapi.WAIT_TIMEOUT:
            try:
                _winapi.TerminateProcess(process, 1)
            except PermissionError:
                if _winapi.WaitForSingleObject(process, 0) == _winapi.WAIT_TIMEOUT:
                    raise
            if _winapi.WaitForSingleObject(process, 5000) == _winapi.WAIT_TIMEOUT:
                raise OSError("renderer process could not be reaped")
    finally:
        _winapi.CloseHandle(process)


def _pipe_stream(stack, handle, write=False):
    flags = os.O_BINARY | (os.O_WRONLY if write else os.O_RDONLY)
    try:
        fd = msvcrt.open_osfhandle(handle, flags)
    except OSError:
        _winapi.CloseHandle(handle)
        raise
    stream = os.fdopen(fd, "wb" if write else "rb")
    return stack.enter_context(stream)


def _spawn(stack, executable, arguments, environment, sid, app_sid, job):
    with ExitStack() as child_handles:
        stdin_read, stdin_write = _winapi.CreatePipe(None, 0)
        child_handles.callback(_winapi.CloseHandle, stdin_read)
        stdin = _pipe_stream(stack, stdin_write, write=True)
        stdout_read, stdout_write = _winapi.CreatePipe(None, 0)
        child_handles.callback(_winapi.CloseHandle, stdout_write)
        stdout = _pipe_stream(stack, stdout_read)
        error = child_handles.enter_context(open(os.devnull, "wb"))
        stderr = msvcrt.get_osfhandle(error.fileno())
        handles = (wt.HANDLE * 3)(stdin_read, stdout_write, stderr)
        for handle in handles:
            os.set_handle_inheritable(handle, True)
        # PROC_THREAD_ATTRIBUTE_HANDLE_LIST, SECURITY_CAPABILITIES and JOB_LIST.
        attributes = {0x20002: handles, 0x20009: _Capabilities(sid, None, 0, 0),
                      0x2000D: (wt.HANDLE * 1)(job)}
        size = ct.c_size_t()
        _init_attrs(None, len(attributes), 0, ct.byref(size))
        _require(size.value, "InitializeProcThreadAttributeList size")
        storage = ct.create_string_buffer(size.value)
        _require(_init_attrs(storage, len(attributes), 0, ct.byref(size)),
                 "InitializeProcThreadAttributeList")
        child_handles.callback(_delete_attrs, storage)
        for key, value in attributes.items():
            _require(_set_attr(storage, 0, key, ct.byref(value), ct.sizeof(value), None, None),
                     "UpdateProcThreadAttribute")
        startup = _StartupInfo(cb=ct.sizeof(_StartupInfo), flags=0x100, stdin=stdin_read,
                               stdout=stdout_write, stderr=stderr, attributes=ct.cast(storage, _PTR))
        child = _ProcessInfo()
        command = ct.create_unicode_buffer(subprocess.list2cmdline([str(executable), "-I", "-B", *arguments]))
        flags = subprocess.CREATE_NO_WINDOW | 0x80000 | 0x400 | 0x4
        sys.audit("pyxcybsim.assistant.math_worker", str(executable), tuple(arguments), app_sid)
        _require(_create_process(str(executable), command, None, None, True, flags, environment,
                                 str(executable.parent), ct.byref(startup), ct.byref(child)), "CreateProcessW")
        stack.callback(_reap_process, child.process)
        stack.callback(_winapi.CloseHandle, child.thread)
        return child, stdin, stdout


def _prepare_job():
    job = _require(_create_job(None, None), "CreateJobObjectW")
    limits = _JobLimits()
    limits.basic.flags = _JOB_LIMITS
    limits.basic.active = 1
    limits.process_memory = PROCESS_BYTES
    if not _set_job(job, _JOB_EXTENDED_LIMITS, ct.byref(limits), ct.sizeof(limits)):
        failure = ct.get_last_error()
        _winapi.CloseHandle(job)
        raise OSError(failure, "SetInformationJobObject")
    return job


def limit_prototype_process():
    """Resource budget for legacy isolated development experiments only."""
    job = _prepare_job()
    if not _assign_job(job, _current_process()):
        failure = ct.get_last_error()
        _winapi.CloseHandle(job)
        raise OSError(failure, "AssignProcessToJobObject")
    return job


@contextmanager
def _start_worker(command_args, deadline, cancellation=None):
    """Trusted launcher. The acceptance harness can substitute its own probe."""
    _check_time(deadline, cancellation)
    local = _local_appdata()
    name = "PyxCybSim.Math." + uuid.uuid4().hex
    root = local / name
    with ExitStack() as stack:
        sid = _PTR()
        _hresult(_create_profile(name, name, name, None, 0, ct.byref(sid)), "CreateAppContainerProfile")
        stack.callback(lambda: _hresult(_delete_profile(name), "DeleteAppContainerProfile"))
        stack.callback(_free_sid, sid)
        app_sid = _sid_string(sid)
        def check():
            _check_time(deadline, cancellation)

        root_acl = _protect_runtime(stack, root, app_sid)
        executable = stage_runtime(root, check)
        _verify_runtime_permissions(root, root_acl, check)
        job = _prepare_job()
        stack.callback(_winapi.CloseHandle, job)
        _check_time(deadline, cancellation)
        environment = _worker_environment(executable, local)
        child, stdin, stdout = _spawn(stack, executable, command_args, environment, sid, app_sid, job)
        _verify_process(child.process, job, app_sid)
        _check_time(deadline, cancellation)
        if _resume_thread(child.thread) != 1:
            raise OSError("unexpected math worker suspension state")
        yield _Worker(child, root, app_sid, stdin, stdout)


def start_worker(deadline, cancellation=None):
    return _start_worker(("-m", "gui.pyxcybsim_workbench.widgets.assistant_rendering", "--math-child"),
                         deadline, cancellation)
