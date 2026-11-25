"""Restrict the credential host's Windows objects before admitting its separate actor."""

from contextlib import ExitStack, contextmanager
import ctypes as ct
from ctypes import wintypes as wt
import os
import re

from .codex_windows_process import _api, _checked, _token_identity


_PTR = ct.c_void_p
_DACL = 4
_KERNEL_OBJECT = 6
_DENY_ACCESS = 3
# Standard and object-specific rights, including synchronization.
_OBJECT_ACCESS = 0x001FFFFF
_TOKEN_DEFAULT_DACL = 6
_TOKEN_QUERY_AND_ADJUST_DEFAULT = 0x0088
_READ_CONTROL_WRITE_DAC_QUERY = 0x00060800
_NO_MORE_FILES = 18
_THREAD_GONE = 87


class _Trustee(ct.Structure):
    _fields_ = [("multiple", _PTR), ("operation", ct.c_int), ("form", ct.c_int),
                ("kind", ct.c_int), ("name", _PTR)]


class _ExplicitAccess(ct.Structure):
    _fields_ = [("permissions", wt.DWORD), ("mode", ct.c_int), ("inheritance", wt.DWORD),
                ("trustee", _Trustee)]


class _ThreadEntry(ct.Structure):
    _fields_ = [("size", wt.DWORD), ("usage", wt.DWORD), ("tid", wt.DWORD), ("pid", wt.DWORD),
                ("priority", wt.LONG), ("delta", wt.LONG), ("flags", wt.DWORD)]


class _DefaultDacl(ct.Structure):
    _fields_ = [("acl", _PTR)]


class _SecurityAttributes(ct.Structure):
    _fields_ = [("length", wt.DWORD), ("descriptor", _PTR), ("inheritable", wt.BOOL)]


@contextmanager
def _security_attributes(dacl):
    kernel = ct.WinDLL("kernel32", use_last_error=True)
    advapi = ct.WinDLL("advapi32", use_last_error=True)
    convert = _api(advapi, "ConvertStringSecurityDescriptorToSecurityDescriptorW", wt.BOOL,
                   wt.LPCWSTR, wt.DWORD, ct.POINTER(_PTR), _PTR)
    free = _api(kernel, "LocalFree", _PTR, _PTR)
    descriptor = _PTR()
    _checked(convert(dacl, 1, ct.byref(descriptor), None))
    try:
        yield _SecurityAttributes(ct.sizeof(_SecurityAttributes), descriptor, False)
    finally:
        free(descriptor)


def _workbench_sid():
    kernel = ct.WinDLL("kernel32", use_last_error=True)
    return _token_identity(kernel, _api(kernel, "GetCurrentProcess", wt.HANDLE)())


@contextmanager
def private_ipc_attributes(*, inherit_files=False):
    """Allow Workbench and SYSTEM, optionally propagating rights to files."""
    flags = "OICI" if inherit_files else ""
    with _security_attributes(f"D:P(A;{flags};GA;;;SY)(A;{flags};GA;;;{_workbench_sid()})") as attributes:
        yield attributes


def create_private_project_directory(path):
    """Keep Workbench's rights on files subsequently created by another SID."""
    kernel = ct.WinDLL("kernel32", use_last_error=True)
    create = _api(kernel, "CreateDirectoryW", wt.BOOL, wt.LPCWSTR, ct.POINTER(_SecurityAttributes))
    # A limited OWNER RIGHTS ACE suppresses the owner's implicit WRITE_DAC.
    # The explicit Workbench SID keeps control when a tool replaces a file.
    dacl = f"D:P(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;OICI;FA;;;{_workbench_sid()})(A;OICI;RC;;;OW)"
    with _security_attributes(dacl) as attributes:
        _checked(create(str(path), ct.byref(attributes)))


def private_pipe():
    """Create two non-inheritable descriptors with the credential-host ACL."""
    import _winapi
    import msvcrt

    kernel = ct.WinDLL("kernel32", use_last_error=True)
    create = _api(kernel, "CreatePipe", wt.BOOL, ct.POINTER(wt.HANDLE), ct.POINTER(wt.HANDLE),
                  ct.POINTER(_SecurityAttributes), wt.DWORD)
    reader, writer = wt.HANDLE(), wt.HANDLE()
    with private_ipc_attributes() as attributes:
        _checked(create(ct.byref(reader), ct.byref(writer), ct.byref(attributes), 0))
    read_fd = None
    try:
        read_fd = msvcrt.open_osfhandle(reader.value, os.O_RDONLY | os.O_BINARY)
        write_fd = msvcrt.open_osfhandle(writer.value, os.O_WRONLY | os.O_BINARY)
    except OSError:
        if read_fd is None:
            _winapi.CloseHandle(reader.value)
        else:
            os.close(read_fd)
        _winapi.CloseHandle(writer.value)
        raise
    return read_fd, write_fd


def _success(code):
    if code:
        raise ct.WinError(code)


def _threads(kernel, pid):
    import _winapi

    snapshot = _api(kernel, "CreateToolhelp32Snapshot", wt.HANDLE, wt.DWORD, wt.DWORD)(4, 0)
    if snapshot == wt.HANDLE(-1).value:
        raise ct.WinError(ct.get_last_error())
    try:
        first = _api(kernel, "Thread32First", wt.BOOL, wt.HANDLE, ct.POINTER(_ThreadEntry))
        next_entry = _api(kernel, "Thread32Next", wt.BOOL, wt.HANDLE, ct.POINTER(_ThreadEntry))
        entry = _ThreadEntry(size=ct.sizeof(_ThreadEntry))
        found = first(snapshot, ct.byref(entry))
        while found:
            if entry.pid == pid:
                yield entry.tid
            entry.size = ct.sizeof(_ThreadEntry)
            found = next_entry(snapshot, ct.byref(entry))
        if ct.get_last_error() != _NO_MORE_FILES:
            raise ct.WinError(ct.get_last_error())
    finally:
        _winapi.CloseHandle(snapshot)


def protect_credential_host(actor_sid):
    """Install a deny for one dedicated actor and preserve existing principals."""
    if os.name != "nt" or not re.fullmatch(r"S-1-5-21-(?:[0-9]+-){3}[0-9]+", actor_sid):
        raise ValueError("Invalid Windows credential-boundary actor SID.")
    import _winapi

    kernel = ct.WinDLL("kernel32", use_last_error=True)
    advapi = ct.WinDLL("advapi32", use_last_error=True)
    free = _api(kernel, "LocalFree", _PTR, _PTR)
    convert = _api(advapi, "ConvertStringSidToSidW", wt.BOOL, wt.LPCWSTR, ct.POINTER(_PTR))
    entries = _api(advapi, "SetEntriesInAclW", wt.DWORD, wt.ULONG, ct.POINTER(_ExplicitAccess),
                   _PTR, ct.POINTER(_PTR))
    get_security = _api(advapi, "GetSecurityInfo", wt.DWORD, wt.HANDLE, ct.c_int, wt.DWORD,
                        _PTR, _PTR, ct.POINTER(_PTR), _PTR, ct.POINTER(_PTR))
    set_security = _api(advapi, "SetSecurityInfo", wt.DWORD, wt.HANDLE, ct.c_int, wt.DWORD,
                        _PTR, _PTR, _PTR, _PTR)
    open_token = _api(advapi, "OpenProcessToken", wt.BOOL, wt.HANDLE, wt.DWORD, ct.POINTER(wt.HANDLE))
    read_token = _api(advapi, "GetTokenInformation", wt.BOOL, wt.HANDLE, ct.c_int, _PTR,
                      wt.DWORD, ct.POINTER(wt.DWORD))
    write_token = _api(advapi, "SetTokenInformation", wt.BOOL, wt.HANDLE, ct.c_int, _PTR, wt.DWORD)
    open_thread = _api(kernel, "OpenThread", wt.HANDLE, wt.DWORD, wt.BOOL, wt.DWORD)
    thread_pid = _api(kernel, "GetProcessIdOfThread", wt.DWORD, wt.HANDLE)
    process = _api(kernel, "GetCurrentProcess", wt.HANDLE)()
    if _token_identity(kernel, process) == actor_sid:
        raise ValueError("The credential host must differ from its actor.")

    with ExitStack() as stack:
        sid = _PTR()
        _checked(convert(actor_sid, ct.byref(sid)))
        stack.callback(free, sid)
        entry = _ExplicitAccess(permissions=_OBJECT_ACCESS, mode=_DENY_ACCESS, trustee=_Trustee(name=sid))

        @contextmanager
        def denied_acl(old):
            if not old:
                raise OSError("The credential host object has no DACL.")
            acl = _PTR()
            _success(entries(1, ct.byref(entry), old, ct.byref(acl)))
            try:
                yield acl
            finally:
                free(acl)

        def protect_object(handle):
            acl, descriptor = _PTR(), _PTR()
            _success(get_security(handle, _KERNEL_OBJECT, _DACL, None, None, ct.byref(acl), None,
                                  ct.byref(descriptor)))
            try:
                with denied_acl(acl) as protected:
                    _success(set_security(handle, _KERNEL_OBJECT, _DACL, None, None, protected, None))
            finally:
                free(descriptor)

        token = wt.HANDLE()
        _checked(open_token(process, _TOKEN_QUERY_AND_ADJUST_DEFAULT, ct.byref(token)))
        stack.callback(_winapi.CloseHandle, token.value)
        size = wt.DWORD()
        read_token(token, _TOKEN_DEFAULT_DACL, None, 0, ct.byref(size))
        descriptor = ct.create_string_buffer(_checked(size.value))
        _checked(read_token(token, _TOKEN_DEFAULT_DACL, descriptor, size.value, ct.byref(size)))
        default = _DefaultDacl.from_buffer(descriptor)
        with denied_acl(default.acl) as protected:
            replacement = _DefaultDacl(protected)
            _checked(write_token(token, _TOKEN_DEFAULT_DACL, ct.byref(replacement), ct.sizeof(replacement)))

        protect_object(process)
        pid = os.getpid()
        # Threads created with the primary token's default DACL during this
        # pass inherit the restriction. An exited thread needs no update.
        for tid in _threads(kernel, pid):
            handle = open_thread(_READ_CONTROL_WRITE_DAC_QUERY, False, tid)
            if not handle and ct.get_last_error() == _THREAD_GONE:
                continue
            _checked(handle)
            try:
                if _checked(thread_pid(handle)) == pid:
                    protect_object(handle)
            finally:
                _winapi.CloseHandle(handle)
