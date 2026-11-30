"""Guarded local Windows file operations for supervised source application."""

from __future__ import annotations

import ctypes
import os
import stat
from contextlib import ExitStack, contextmanager
from ctypes import wintypes


_READ = 0x80000000
_WRITE = 0x40000000
_DELETE = 0x00010000
_WRITE_DAC = 0x00040000
_LIST = 1
_SHARE_READ = 1
_SHARE_WRITE = 2
_EXCLUSIVE_CREATE = 1
_OPEN_EXISTING = 3
_OPEN_REPARSE_POINT = 0x00200000
_BACKUP_SEMANTICS = 0x02000000
_RENAME_INFO = 3
_DISPOSITION_INFO = 4


class _Rename(ctypes.Structure):
    _fields_ = [("replace", wintypes.DWORD), ("directory", wintypes.HANDLE),
                ("name_bytes", wintypes.DWORD), ("name", wintypes.WCHAR * 1)]


def _kernel():
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                                 wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    kernel.CreateFileW.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.CloseHandle.restype = wintypes.BOOL
    kernel.SetFileInformationByHandle.argtypes = [
        wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD]
    kernel.SetFileInformationByHandle.restype = wintypes.BOOL
    kernel.GetDriveTypeW.argtypes = [wintypes.LPCWSTR]
    kernel.GetDriveTypeW.restype = wintypes.UINT
    return kernel


@contextmanager
def _descriptor(path, access, sharing, disposition, flags, fd_flags):
    import msvcrt

    kernel = _kernel()
    handle = kernel.CreateFileW(str(path), access, sharing, None, disposition, flags, None)
    if handle == wintypes.HANDLE(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        fd = msvcrt.open_osfhandle(handle, fd_flags | os.O_BINARY)
    except OSError:
        kernel.CloseHandle(handle)
        raise
    try:
        yield fd
    finally:
        os.close(fd)


def _identity(info):
    if not info.st_ino or info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise OSError("unsafe_file_identity")
    return info.st_dev, info.st_ino


@contextmanager
def pinned_directories(parent):
    """Hold normal rename/delete access off every component during the operation."""
    if os.name != "nt" or _kernel().GetDriveTypeW(parent.anchor) != 3:
        raise OSError("local_fixed_windows_volume_required")
    directory_ids = []
    with ExitStack() as stack:
        for path in (*reversed(parent.parents), parent):
            expected = path.lstat()
            if not stat.S_ISDIR(expected.st_mode):
                raise OSError("unsafe_directory_identity")
            expected_id = _identity(expected)
            if path == parent.anchor or str(path) == parent.anchor:
                directory_ids.append(expected_id)
                continue
            fd = stack.enter_context(_descriptor(path, _LIST, _SHARE_READ | _SHARE_WRITE,
                _OPEN_EXISTING, _OPEN_REPARSE_POINT | _BACKUP_SEMANTICS, os.O_RDONLY))
            opened = os.fstat(fd)
            if not stat.S_ISDIR(opened.st_mode) or _identity(opened) != expected_id:
                raise OSError("changed_directory_identity")
            directory_ids.append(expected_id)
        yield tuple(directory_ids)


def open_revision(path, *, movable=False):
    """Exclude ordinary competing writers/deleters while inspecting the revision."""
    return _descriptor(path, _READ | (_WRITE | _DELETE if movable else 0), _SHARE_READ,
                       _OPEN_EXISTING, _OPEN_REPARSE_POINT, os.O_RDONLY)


def open_staging(path):
    return _descriptor(path, _READ | _WRITE | _DELETE | _WRITE_DAC, 0, _EXCLUSIVE_CREATE,
                       _OPEN_REPARSE_POINT, os.O_RDWR)


def require_ntfs(fd):
    """Qualify the volume using the actual open file."""
    import msvcrt

    volume = _kernel().GetVolumeInformationByHandleW
    volume.argtypes = [wintypes.HANDLE, wintypes.LPWSTR, wintypes.DWORD, wintypes.LPDWORD,
                       wintypes.LPDWORD, wintypes.LPDWORD, wintypes.LPWSTR, wintypes.DWORD]
    volume.restype = wintypes.BOOL
    filesystem = ctypes.create_unicode_buffer(32)
    if not volume(msvcrt.get_osfhandle(fd), None, 0, None, None, None, filesystem, len(filesystem)):
        raise ctypes.WinError(ctypes.get_last_error())
    if filesystem.value != "NTFS":
        raise OSError("Safe saving requires a local fixed NTFS volume.")


def read_revision(path, fd, maximum):
    info = os.fstat(fd)
    if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
            or _identity(info) != _identity(path.lstat())):
        raise OSError("unsafe_source_identity")
    with os.fdopen(fd, "rb", closefd=False) as stream:
        stream.seek(0)
        data = stream.read(maximum + 1)
    if len(data) > maximum:
        raise OSError("source_size_limit")
    return (_identity(info), info.st_mtime_ns), data


def require_plain_file(fd):
    """Reject attributes or data streams that byte-based recovery would discard."""
    import msvcrt

    attributes = os.fstat(fd).st_file_attributes
    if attributes & ~(stat.FILE_ATTRIBUTE_ARCHIVE | stat.FILE_ATTRIBUTE_NORMAL):
        raise OSError("undo_unsupported_file_attributes")
    query = _kernel().GetFileInformationByHandleEx
    query.argtypes = (wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD)
    query.restype = wintypes.BOOL
    # FILE_STREAM_INFO starts with two DWORDs and two LARGE_INTEGERs.
    buffer = (ctypes.c_uint64 * 64)()
    if not query(msvcrt.get_osfhandle(fd), 7, ctypes.byref(buffer), ctypes.sizeof(buffer)):
        raise ctypes.WinError(ctypes.get_last_error())
    data = bytes(buffer)
    length = int.from_bytes(data[4:8], "little")
    if data[:4] != b"\0" * 4 or data[24:24 + length] != "::$DATA".encode("utf-16-le"):
        raise OSError("undo_named_stream_or_unknown_metadata")


def move_exclusive(fd, target):
    """Rename the exact open object. Windows must reject an occupied name."""
    import msvcrt

    encoded = str(target).encode("utf-16-le")
    buffer = ctypes.create_string_buffer(ctypes.sizeof(_Rename) + len(encoded))
    info = _Rename.from_buffer(buffer)
    info.name_bytes = len(encoded)
    ctypes.memmove(ctypes.addressof(buffer) + _Rename.name.offset, encoded, len(encoded))
    if not _kernel().SetFileInformationByHandle(msvcrt.get_osfhandle(fd), _RENAME_INFO,
                                               buffer, len(buffer)):
        raise ctypes.WinError(ctypes.get_last_error())


class PublishError(OSError):
    """Publishing failed after moving the original to its recovery name."""

    def __init__(self, backup):
        super().__init__("publication_failed_after_moving_original")
        self.backup = backup


def publish_staging(staged, target, *, original=None, backup=None, verify_original=False):
    """Publish without replacing either a competing destination or a backup."""
    if original is None:
        move_exclusive(staged, target)
        return
    move_exclusive(original, backup)
    try:
        if verify_original:
            require_plain_file(original)
        move_exclusive(staged, target)
    except OSError as error:
        try:
            move_exclusive(original, target)
        except OSError:
            raise PublishError(backup) from error
        raise PublishError(None) from error


def write_verified_staging(fd, data):
    with os.fdopen(fd, "r+b", closefd=False) as stream:
        if stream.write(data) != len(data):
            raise OSError("incomplete_staging_write")
        stream.flush()
        os.fsync(stream.fileno())
        stream.seek(0)
        if stream.read() != data:
            raise OSError("staging_verification_failed")


def copy_dacl(original_fd, staged_fd, *, require_same_owner=False):
    """Preserve the previous file's access restrictions before writing any bytes."""
    import msvcrt

    security = ctypes.WinDLL("advapi32", use_last_error=True)
    pointer = wintypes.LPVOID
    security.GetSecurityInfo.argtypes = [wintypes.HANDLE, ctypes.c_int, wintypes.DWORD,
        pointer, pointer, ctypes.POINTER(pointer), pointer, ctypes.POINTER(pointer)]
    security.GetSecurityInfo.restype = wintypes.DWORD
    security.GetSecurityDescriptorControl.argtypes = [
        pointer, ctypes.POINTER(wintypes.WORD), ctypes.POINTER(wintypes.DWORD)]
    security.GetSecurityDescriptorControl.restype = wintypes.BOOL
    security.SetSecurityInfo.argtypes = [wintypes.HANDLE, ctypes.c_int, wintypes.DWORD,
                                        pointer, pointer, pointer, pointer]
    security.SetSecurityInfo.restype = wintypes.DWORD
    kernel = _kernel()
    kernel.LocalFree.argtypes = [pointer]
    kernel.LocalFree.restype = pointer
    file_object, dacl_information = 1, 4
    owner_information = 1
    owner, dacl, descriptor = pointer(), pointer(), pointer()
    code = security.GetSecurityInfo(msvcrt.get_osfhandle(original_fd), file_object,
        dacl_information | (owner_information if require_same_owner else 0),
        ctypes.byref(owner) if require_same_owner else None, None,
        ctypes.byref(dacl), None, ctypes.byref(descriptor))
    if code:
        raise ctypes.WinError(code)
    try:
        if require_same_owner:
            staged_owner, staged_descriptor = pointer(), pointer()
            code = security.GetSecurityInfo(msvcrt.get_osfhandle(staged_fd), file_object,
                owner_information, ctypes.byref(staged_owner), None, None, None,
                ctypes.byref(staged_descriptor))
            if code:
                raise ctypes.WinError(code)
            try:
                security.EqualSid.argtypes = [pointer, pointer]
                security.EqualSid.restype = wintypes.BOOL
                if not owner.value or not staged_owner.value or not security.EqualSid(owner, staged_owner):
                    raise OSError("The source owner cannot be preserved.")
            finally:
                kernel.LocalFree(staged_descriptor)
        control, revision = wintypes.WORD(), wintypes.DWORD()
        if not security.GetSecurityDescriptorControl(descriptor, ctypes.byref(control), ctypes.byref(revision)):
            raise ctypes.WinError(ctypes.get_last_error())
        if not dacl.value:
            raise OSError("explicit_file_dacl_required")
        protection = 0x80000000 if control.value & 0x1000 else 0x20000000
        code = security.SetSecurityInfo(msvcrt.get_osfhandle(staged_fd), file_object,
            dacl_information | protection, None, None, dacl, None)
        if code:
            raise ctypes.WinError(code)
    finally:
        kernel.LocalFree(descriptor)


def discard_staging(fd):
    import msvcrt

    delete = ctypes.c_ubyte(1)
    if not _kernel().SetFileInformationByHandle(msvcrt.get_osfhandle(fd), _DISPOSITION_INFO,
                                               ctypes.byref(delete), ctypes.sizeof(delete)):
        raise ctypes.WinError(ctypes.get_last_error())
