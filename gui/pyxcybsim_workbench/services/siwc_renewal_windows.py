"""A private, process-exclusive DPAPI grant directory for Workbench."""

from contextlib import contextmanager
import ctypes as ct
from ctypes import wintypes as wt
import os
import stat

from . import a1_windows_files as files
from .codex_windows_grants import _ACE, _FileAcl, _lock
from .codex_windows_process import _api
from .codex_windows_scope import _effective_access
from .credential_host_windows import _SecurityAttributes, _workbench_sid, private_ipc_attributes


def require_private_ancestors(process, token, root):
    """Deny the actor the ability to replace an ancestor when the host is closed."""
    delete = 0x00010000
    control_or_delete_child = 0x000C0040  # WRITE_DAC, WRITE_OWNER, FILE_DELETE_CHILD
    with _effective_access(process, token_view=token) as (_, _, rights):
        for path in (root, *root.parents):
            # The volume root has no directory entry that can be removed or renamed.
            forbidden = control_or_delete_child if path == path.parent else control_or_delete_child | delete
            if rights(path) & forbidden:
                raise PermissionError("siwc_renewal_parent_replaceable")
        if rights(root) & 0x0006 or rights(root.parent) & 0x0004:
            raise PermissionError("siwc_renewal_parent_writable")


@contextmanager
def renewable_store(state):
    """Keep a single credential host per profile, including during rotation."""
    root = state / "private-renewal"
    kernel = ct.WinDLL("kernel32", use_last_error=True)
    create = _api(kernel, "CreateDirectoryW", wt.BOOL, wt.LPCWSTR, ct.POINTER(_SecurityAttributes))
    host = _FileAcl(_workbench_sid())
    allowed = {host._sid, _FileAcl("S-1-5-18")._sid}
    advapi = ct.WinDLL("advapi32", use_last_error=True)
    pointer = ct.c_void_p
    security_info = _api(advapi, "GetSecurityInfo", wt.DWORD, wt.HANDLE, wt.DWORD, wt.DWORD,
                         ct.POINTER(pointer), pointer, pointer, pointer, ct.POINTER(pointer))
    sid_length = _api(advapi, "GetLengthSid", wt.DWORD, pointer)

    def check(path):
        import msvcrt

        directory = path == root
        flags = files._OPEN_REPARSE_POINT | (files._BACKUP_SEMANTICS if directory else 0)
        sharing = files._SHARE_READ | files._SHARE_WRITE
        with files._descriptor(path, 0x20000, sharing, files._OPEN_EXISTING, flags, os.O_RDONLY) as fd:
            info = os.fstat(fd)
            if (files._identity(info) != files._identity(path.lstat())
                    or (not stat.S_ISDIR(info.st_mode) if directory else
                        not stat.S_ISREG(info.st_mode) or info.st_nlink != 1)):
                raise OSError("siwc_renewal_path_unsafe")
            handle = msvcrt.get_osfhandle(fd)
            owner, descriptor = pointer(), pointer()
            code = security_info(handle, 1, 1, ct.byref(owner), None, None, None, ct.byref(descriptor))
            if code:
                raise ct.WinError(code)
            try:
                if not owner or ct.string_at(owner, sid_length(owner)) not in allowed:
                    raise OSError("siwc_renewal_owner_unsafe")
            finally:
                host._free(descriptor)
            _, entries, control = host._snapshot(handle)
            if (directory and not control & 0x1000 or len(entries) != 2
                    or {ace[_ACE.size:] for ace in entries} != allowed
                    or any(_ACE.unpack_from(ace)[0] != 0 for ace in entries)
                    or directory and any(_ACE.unpack_from(ace)[1] != 3 for ace in entries)):
                raise OSError("siwc_renewal_acl_unsafe")

    with files.pinned_directories(state), private_ipc_attributes(inherit_files=True) as attributes:
        if not create(str(root), ct.byref(attributes)) and ct.get_last_error() != 183:
            raise ct.WinError(ct.get_last_error())
        with files.pinned_directories(root):
            check(root)
            with _lock(root / "connection.lock", wait=0, expect_private=check):
                canary = root / "boundary.canary"
                try:
                    with canary.open("xb"):
                        pass
                except FileExistsError:
                    pass
                for item in root.iterdir():
                    if item.name not in {"connection.lock", "boundary.canary", "grant.sqlite", "grant.sqlite-journal"}:
                        raise OSError("siwc_renewal_unexpected_file")
                    check(item)
                yield root / "grant.sqlite"
