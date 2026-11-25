"""Measured NTFS grants for an alternate logon in an explicitly provisioned tree."""

from contextlib import ExitStack, contextmanager
import ctypes as ct
from ctypes import wintypes as wt
from pathlib import Path
import os
import stat
import subprocess
from threading import Lock

from core.llm._codex_frames import ProtocolError

from . import a1_windows_files as files
from .codex_windows_process import _api, _checked, _SidAndAttributes, _TokenGroups


class _Mapping(ct.Structure):
    _fields_ = [(name, wt.DWORD) for name in ("read", "write", "execute", "all")]


_READ_DATA = 0x1
_WRITE_DATA = 0x2
_MUTATE = 0x000D0156  # Write/append, extended attributes, delete child, attributes, delete, DACL and owner.
_MAXIMUM_ALLOWED = 0x02000000


@contextmanager
def _effective_access(process, *, token_view=None):
    import _winapi

    advapi = ct.WinDLL("advapi32", use_last_error=True)
    kernel = ct.WinDLL("kernel32", use_last_error=True)
    open_token = _api(advapi, "OpenProcessToken", wt.BOOL, wt.HANDLE, wt.DWORD, ct.POINTER(wt.HANDLE))
    duplicate = _api(advapi, "DuplicateToken", wt.BOOL, wt.HANDLE, ct.c_int, ct.POINTER(wt.HANDLE))
    info = _api(advapi, "GetTokenInformation", wt.BOOL, wt.HANDLE, ct.c_int, ct.c_void_p,
                wt.DWORD, ct.POINTER(wt.DWORD))
    stringify = _api(advapi, "ConvertSidToStringSidW", wt.BOOL, ct.c_void_p, ct.POINTER(wt.LPWSTR))
    descriptor = _api(advapi, "GetNamedSecurityInfoW", wt.DWORD, wt.LPCWSTR, ct.c_int, wt.DWORD,
                      ct.c_void_p, ct.c_void_p, ct.c_void_p, ct.c_void_p, ct.POINTER(ct.c_void_p))
    check = _api(advapi, "AccessCheck", wt.BOOL, ct.c_void_p, wt.HANDLE, wt.DWORD, ct.POINTER(_Mapping),
                 ct.c_void_p, ct.POINTER(wt.DWORD), ct.POINTER(wt.DWORD), ct.POINTER(wt.BOOL))
    release = _api(kernel, "LocalFree", ct.c_void_p, ct.c_void_p)
    token, impersonation = wt.HANDLE(), wt.HANDLE()
    with ExitStack() as stack:
        if token_view is None:
            _checked(open_token(process, 0xA, ct.byref(token)))  # TOKEN_QUERY | TOKEN_DUPLICATE
            stack.callback(_winapi.CloseHandle, token.value)
            _checked(duplicate(token, 2, ct.byref(impersonation)))  # SecurityImpersonation
            stack.callback(_winapi.CloseHandle, impersonation.value)
        else:
            token = impersonation = wt.HANDLE(token_view)
        def token_value(kind):
            count = wt.DWORD()
            info(token, kind, None, 0, ct.byref(count))
            data = ct.create_string_buffer(_checked(count.value))
            _checked(info(token, kind, data, count.value, ct.byref(count)))
            return data

        def sid_string(pointer):
            sid = wt.LPWSTR()
            _checked(stringify(pointer, ct.byref(sid)))
            try:
                return sid.value
            finally:
                release(ct.cast(sid, ct.c_void_p))

        user = token_value(1)  # TokenUser
        user_sid = sid_string(_SidAndAttributes.from_buffer(user).sid)
        group = token_value(28)  # TokenLogonSid
        entry = _SidAndAttributes.from_buffer(group, _TokenGroups.groups.offset)
        if wt.DWORD.from_buffer(group).value != 1 or entry.attributes & 0xC0000000 != 0xC0000000:
            raise OSError("codex_project_logon_sid_missing")
        logon_sid = sid_string(entry.sid)

        def rights(path):
            security = ct.c_void_p()
            error = descriptor(str(path), 1, 7, None, None, None, None, ct.byref(security))
            if error:
                raise ct.WinError(error)
            try:
                mapping = _Mapping(0x120089, 0x120116, 0x1200A0, 0x1F01FF)
                privileges = ct.create_string_buffer(1024)
                size, granted, status = wt.DWORD(len(privileges)), wt.DWORD(), wt.BOOL()
                _checked(check(security, impersonation, _MAXIMUM_ALLOWED, ct.byref(mapping), privileges,
                               ct.byref(size), ct.byref(granted), ct.byref(status)))
                return granted.value if status.value else 0
            finally:
                release(security)

        yield user_sid, logon_sid, rights


def _stamp(path):
    info = path.lstat()
    if path.resolve(strict=True) != path:
        raise OSError("codex_project_scope_alias")
    identity = files._identity(info)
    if stat.S_ISREG(info.st_mode) and info.st_nlink == 1 or stat.S_ISDIR(info.st_mode):
        return path, *identity
    raise OSError("codex_project_scope_unsafe_entry")


def _change_grant(path, sid, mode=None, *, deny=False):
    icacls = Path(os.environ["SystemRoot"]) / "System32/icacls.exe"
    if mode is None:
        values = ("/remove:d" if deny else "/remove:g", f"*{sid}")
    else:
        values = ("/deny" if deny else "/grant", f"*{sid}:{mode}")
    result = subprocess.run([str(icacls), str(path), *values, "/L", "/Q"], stdin=subprocess.DEVNULL,
                            capture_output=True, timeout=20, creationflags=subprocess.CREATE_NO_WINDOW)
    if result.returncode:
        raise OSError(f"codex_project_acl_exit_{result.returncode}")


class WindowsProjectScope:
    """Lease a project and nominated entries to a reserved, dedicated Windows account."""

    def __init__(self, project, *, dependencies=(), excluded=(), git_metadata=False):
        self._project = Path(project).absolute()
        self._dependencies = tuple(Path(path).absolute() for path in dependencies)
        self._excluded = tuple(Path(path).absolute() for path in excluded)
        self._git_metadata = git_metadata
        roots = (self._project, *self._dependencies)
        for index, path in enumerate(roots):
            if path == path.parent or any(path.is_relative_to(other) or other.is_relative_to(path)
                                          for other in roots[:index]):
                raise OSError("codex_project_scope_overlaps")
        for path in self._excluded:
            if any(root.is_relative_to(path) for root in roots):
                raise OSError("codex_project_scope_exclusion_contains_grant")
        self._nested_exclusions = tuple(path for path in self._excluded if any(
            path.is_relative_to(root) for root in roots))
        if any(path.is_dir() for path in (*self._dependencies, *self._excluded)):
            raise OSError("codex_project_scope_requires_file_entries")
        self._stamps = tuple(map(_stamp, (*roots, *self._excluded)))
        self._lock = Lock()
        self._acl_lock = Lock()
        self._relay_verify = None

    @property
    def project(self):
        return self._project

    @property
    def dependencies(self):
        return self._dependencies

    @property
    def excluded(self):
        return self._excluded

    @property
    def git_metadata(self):
        return self._git_metadata

    def authority(self):
        try:
            observed = tuple(_stamp(path) for path, *_ in self._stamps)
        except OSError as exc:
            raise ProtocolError("codex_project_scope_unavailable") from exc
        if observed != self._stamps:
            raise ProtocolError("codex_project_scope_changed")
        return self._stamps, self._git_metadata

    def verify_relay(self):
        with self._lock:
            if self._relay_verify is None:
                raise ProtocolError("codex_project_scope_inactive")
            self._relay_verify()

    @contextmanager
    def admit(self, process, home, *, scientific, token_view=None):
        self.authority()
        grants = ((self.project, True), *((path, False) for path in self.dependencies), (home, True))
        if any(home.is_relative_to(path) or path.is_relative_to(home) for path, *_ in self._stamps):
            raise OSError("codex_project_scope_state_overlaps")
        with ExitStack() as stack:
            for path in (*(path for path, _ in grants), *self._nested_exclusions):
                parent = path if path.is_dir() else path.parent
                stack.enter_context(files.pinned_directories(parent))
                expected = _stamp(path)
                if path != parent:
                    fd = stack.enter_context(files._descriptor(path, files._READ, files._SHARE_READ | files._SHARE_WRITE,
                                                               files._OPEN_EXISTING, files._OPEN_REPARSE_POINT,
                                                               os.O_RDONLY))
                    if files._identity(os.fstat(fd)) != expected[1:]:
                        raise ProtocolError("codex_project_scope_changed")
            # Secondary Logon shares the desktop's logon SID. The dedicated
            # account SID differentiates rights between these reserved roles.
            sid, _, rights = stack.enter_context(_effective_access(process, token_view=token_view))

            def excluded():
                for path in self.excluded:
                    if rights(path) & (_READ_DATA | _MUTATE):
                        raise ProtocolError("codex_project_scope_exclusion_accessible")

            def verify():
                self.authority()
                excluded()
                for path, writable in grants:
                    current = rights(path)
                    if (not current & _READ_DATA or bool(current & _WRITE_DATA) != writable
                            or not writable and current & _MUTATE):
                        raise ProtocolError("codex_project_scope_rights_mismatch")

            excluded()
            def withdraw(path, *, deny=False):
                with self._acl_lock:
                    _change_grant(path, sid, deny=deny)
                    if rights(path) & (_READ_DATA | _MUTATE):
                        raise ProtocolError("codex_project_scope_revocation_unverified")

            with self._acl_lock:
                for path in self._nested_exclusions:
                    stack.callback(withdraw, path, deny=True)
                    _change_grant(path, sid, "(OI)(CI)F" if path.is_dir() else "F", deny=True)
                for path, writable in grants:
                    if rights(path) & (_READ_DATA | _MUTATE):
                        raise ProtocolError("codex_project_scope_has_ambient_access")
                    access = "M" if writable else "RX"
                    if path.is_dir():
                        access = "(OI)(CI)" + access
                    stack.callback(withdraw, path)
                    _change_grant(path, sid, access)
                verify()
            if not scientific:
                with self._lock:
                    if self._relay_verify is not None:
                        raise ProtocolError("codex_project_scope_already_active")
                    self._relay_verify = verify
            try:
                yield
            finally:
                if not scientific:
                    with self._lock:
                        self._relay_verify = None
