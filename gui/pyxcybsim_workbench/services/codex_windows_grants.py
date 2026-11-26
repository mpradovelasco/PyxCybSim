"""Recover only the NTFS entries added for a reserved actor in Windows."""

from contextlib import ExitStack, contextmanager
import ctypes as ct
from ctypes import wintypes as wt
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import stat
from struct import Struct
from tempfile import NamedTemporaryFile
from time import monotonic, sleep

from core.llm.state import StateLocations

from . import a1_windows_files as files
from .codex_windows_process import _api, _checked
from .credential_host_windows import _SecurityAttributes, private_ipc_attributes


_ACCESS = 0x60000 | 0x80  # READ_CONTROL, WRITE_DAC and FILE_READ_ATTRIBUTES.
_DACL = 4
_FILE_OBJECT = 1
_ACL = Struct("<BBHHH")
_ACE = Struct("<BBHI")
_MODES = {
    "directory": (0, 3, 0x1301BF),  # Inheritable Modify.
    "dependency": (0, 0, 0x1200A9),  # Read and execute.
    "exclusion": (1, 0, 0x1F01FF),  # Deny file access.
    "inherited-directory": (0, 0x13, 0x1301BF),
    "inherited-file": (0, 0x10, 0x1301BF),
    "read-directory": (0, 3, 0x1200A9),
    "read-inherited-directory": (0, 0x13, 0x1200A9),
    "read-inherited-file": (0, 0x10, 0x1200A9),
}
_ROOTS = {"directory": "", "read-directory": "read-"}
_INHERITED = frozenset(f"{prefix}inherited-{kind}" for prefix in _ROOTS.values()
                       for kind in ("directory", "file"))
_DIRECTORIES = _MODES.keys() - {"dependency", "exclusion", "inherited-file", "read-inherited-file"}
_MAX_JOURNAL = 2 * 1024 * 1024
_SID = re.compile(r"S-1-5-21-(?:[0-9]{1,10}-){3}[0-9]{1,10}")
_OWNER_RIGHTS_SID = bytes.fromhex("01 01 00 00 00 00 00 03 04 00 00 00")  # S-1-3-4
_OWNER_METADATA = 0x00120000  # READ_CONTROL and SYNCHRONIZE.


def _check_owner_inheritance(entries):
    for ace in entries:
        kind, flags, _, mask = _ACE.unpack_from(ace)
        if (kind == 0 and flags & 3 and ace[_ACE.size:] == _OWNER_RIGHTS_SID
                and mask & ~_OWNER_METADATA):
            raise OSError("codex_project_acl_owner_relative_access")


def stamp(path, *, allow_links=False):
    info = path.lstat()
    if path.resolve(strict=True) != path:
        raise OSError("codex_project_scope_alias")
    identity = files._identity(info)
    if (stat.S_ISREG(info.st_mode) and (allow_links or info.st_nlink == 1)) or stat.S_ISDIR(info.st_mode):
        return path, *identity
    raise OSError("codex_project_scope_unsafe_entry")


@dataclass(frozen=True)
class GrantEntry:
    path: Path
    device: int
    file_id: int
    mode: str

    @classmethod
    def for_path(cls, path, mode):
        return cls(*stamp(path), mode)

    def record(self):
        return [str(self.path), self.device, self.file_id, self.mode]


class _FileNumber(ct.Union):
    _fields_ = [("ntfs", ct.c_int64), ("extended", ct.c_ubyte * 16)]


class _FileId(ct.Structure):
    _fields_ = [("size", wt.DWORD), ("kind", ct.c_int), ("number", _FileNumber)]


class _SecurityDescriptor(ct.Structure):
    _fields_ = [("revision", wt.BYTE), ("reserved", wt.BYTE), ("control", wt.WORD),
                ("owner", ct.c_void_p), ("group", ct.c_void_p), ("sacl", ct.c_void_p), ("dacl", ct.c_void_p)]


class _FileAcl:
    def __init__(self, sid):
        advapi = ct.WinDLL("advapi32", use_last_error=True)
        kernel = ct.WinDLL("kernel32", use_last_error=True)
        p = ct.c_void_p
        self._read = _api(advapi, "GetSecurityInfo", wt.DWORD, wt.HANDLE, wt.DWORD, wt.DWORD,
                          p, p, ct.POINTER(p), p, ct.POINTER(p))
        self._write = _api(advapi, "SetSecurityInfo", wt.DWORD, wt.HANDLE, wt.DWORD, wt.DWORD, p, p, p, p)
        self._control = _api(advapi, "GetSecurityDescriptorControl", wt.BOOL, p,
                             ct.POINTER(wt.WORD), ct.POINTER(wt.DWORD))
        ntdll = ct.WinDLL("ntdll")
        self._write_single = _api(ntdll, "NtSetSecurityObject", wt.LONG, wt.HANDLE, wt.DWORD,
                                  ct.POINTER(_SecurityDescriptor))
        self._win_error = _api(ntdll, "RtlNtStatusToDosError", wt.DWORD, wt.LONG)
        self._valid = _api(advapi, "IsValidAcl", wt.BOOL, p)
        free = _api(kernel, "LocalFree", p, p)
        self._free = free
        to_sid = _api(advapi, "ConvertStringSidToSidW", wt.BOOL, wt.LPCWSTR, ct.POINTER(p))
        sid_length = _api(advapi, "GetLengthSid", wt.DWORD, p)
        value = p()
        _checked(to_sid(sid, ct.byref(value)))
        try:
            self._sid = ct.string_at(value, sid_length(value))
        finally:
            free(value)

    def rule(self, mode):
        kind, flags, mask = _MODES[mode]
        return _ACE.pack(kind, flags, _ACE.size + len(self._sid), mask) + self._sid

    def entries(self, handle):
        revision, entries, _ = self._snapshot(handle)
        return revision, entries

    def _snapshot(self, handle):
        acl, security = ct.c_void_p(), ct.c_void_p()
        error = self._read(handle, _FILE_OBJECT, _DACL, None, None, ct.byref(acl), None, ct.byref(security))
        if error:
            raise ct.WinError(error)
        try:
            if not acl or not self._valid(acl):
                raise OSError("codex_project_acl_invalid")
            control, descriptor_revision = wt.WORD(), wt.DWORD()
            _checked(self._control(security, ct.byref(control), ct.byref(descriptor_revision)))
            revision, _, size, count, _ = _ACL.unpack(ct.string_at(acl, _ACL.size))
            data = ct.string_at(acl, size)
        finally:
            self._free(security)
        entries, offset = [], _ACL.size
        for _ in range(count):
            _, _, length, _ = _ACE.unpack_from(data, offset)
            entries.append(data[offset:offset + length])
            offset += length
        return revision, entries, control.value

    def edit(self, handle, rule, *, add, inherited=False):
        revision, entries, control = self._snapshot(handle)
        count = entries.count(rule)
        if count > 1 or add and count:
            raise OSError("codex_project_acl_ambiguous")
        if add:
            # Put an explicit deny first. Insert an explicit allow before
            # inherited entries and retain the order of every existing ACE.
            index = next((i for i, entry in enumerate(entries) if entry[1] & 0x10), len(entries))
            entries.insert(0 if rule[0] == 1 else index, rule)
        elif count:
            entries.remove(rule)
        else:
            return
        body = b"".join(entries)
        if len(body) + _ACL.size > 65535:
            raise OSError("codex_project_acl_size")
        acl = ct.create_string_buffer(_ACL.pack(revision, 0, len(body) + _ACL.size, len(entries), 0) + body)
        if not self._valid(acl):
            raise OSError("codex_project_acl_invalid")
        if inherited:
            # SetSecurityInfo can replace other inherited entries with those
            # of the new parent. This object already has a complete DACL.
            descriptor = _SecurityDescriptor(revision=1, control=control & 0x140C,
                                             dacl=ct.cast(acl, ct.c_void_p))
            status = self._write_single(handle, _DACL, ct.byref(descriptor))
            if status < 0:
                raise ct.WinError(self._win_error(status))
        else:
            error = self._write(handle, _FILE_OBJECT, _DACL, None, None, acl, None)
            if error:
                raise ct.WinError(error)
        actual = self.entries(handle)[1]
        if (rule in actual) != add or inherited and actual != entries:
            raise OSError("codex_project_acl_edit_unverified")


@contextmanager
def _target(entry):
    import msvcrt

    inherited = entry.mode in _INHERITED
    directory = entry.mode in _DIRECTORIES
    path, device, file_id = stamp(entry.path, allow_links=inherited)
    if (device, file_id) != (entry.device, entry.file_id):
        raise OSError("codex_project_acl_identity_changed")
    parent = path if directory else path.parent
    with files.pinned_directories(parent), files._descriptor(
        path, _ACCESS, files._SHARE_READ | files._SHARE_WRITE, files._OPEN_EXISTING,
        files._OPEN_REPARSE_POINT | files._BACKUP_SEMANTICS, os.O_RDONLY
    ) as fd:
        info = os.fstat(fd)
        if (files._identity(info) != (device, file_id)
                or stat.S_ISDIR(info.st_mode) != directory
                or not (directory or inherited) and info.st_nlink != 1):
            raise OSError("codex_project_acl_identity_changed")
        yield msvcrt.get_osfhandle(fd)


def _inheriting_entries(root, *, prefix=""):
    """Inventory existing NTFS objects and reject aliases to outside the root."""
    def inaccessible(error):
        raise error

    entries, names = {}, {}
    for folder, children, leaves in os.walk(root, followlinks=False, onerror=inaccessible):
        for name in (*children, *leaves):
            path = Path(folder) / name
            info = path.lstat()
            identity = files._identity(info)  # Reject reparse points without following them.
            if stat.S_ISDIR(info.st_mode):
                mode = "inherited-directory"
            elif stat.S_ISREG(info.st_mode):
                mode = "inherited-file"
            else:
                raise OSError("codex_project_scope_unsafe_entry")
            entries.setdefault(identity, GrantEntry(path, *identity, prefix + mode))
            if mode == "inherited-file" and info.st_nlink > 1:
                seen, expected = names.get(identity, (0, info.st_nlink))
                if expected != info.st_nlink:
                    raise OSError("codex_project_acl_names_changed")
                names[identity] = (seen + 1, expected)
    if any(count != expected for count, expected in names.values()):
        raise OSError("codex_project_acl_link_outside_scope")
    return entries.values()


def _file_id(file_id):
    identity = _FileId(size=ct.sizeof(_FileId))
    if file_id < 1 << 64:
        identity.number.ntfs = ct.c_int64(file_id).value
    else:
        identity.kind = 2  # ExtendedFileIdType.
        identity.number.extended[:] = file_id.to_bytes(16, "little")
    return identity


def _retired_ntfs_id(kernel, open_id, volume_fd, identity, flags):
    """Confirm the observed NTFS response for a retired 64-bit identity."""
    import msvcrt

    if identity.kind != 0:
        return False
    hint = msvcrt.get_osfhandle(volume_fd)
    filesystem = ct.create_unicode_buffer(16)
    volume_info = _api(kernel, "GetVolumeInformationByHandleW", wt.BOOL, wt.HANDLE, wt.LPWSTR,
                       wt.DWORD, ct.c_void_p, ct.c_void_p, ct.c_void_p, wt.LPWSTR, wt.DWORD)
    if not volume_info(hint, None, 0, None, None, None, filesystem, len(filesystem)) or filesystem.value != "NTFS":
        return False
    sharing = files._SHARE_READ | files._SHARE_WRITE | 4  # FILE_SHARE_DELETE.
    expected = files._identity(os.fstat(volume_fd))
    control = _file_id(expected[1])
    if control.kind != identity.kind:
        return False
    missing = wt.HANDLE(-1).value
    handle = open_id(hint, ct.byref(control), 0, sharing, None, flags)
    if handle == missing:
        return False
    try:
        control_fd = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
    except OSError:
        kernel.CloseHandle(handle)
        raise
    try:
        if files._identity(os.fstat(control_fd)) != expected:
            return False
    finally:
        os.close(control_fd)
    handle = open_id(hint, ct.byref(identity), 0, sharing, None, flags)
    error = ct.get_last_error()
    if handle != missing:
        kernel.CloseHandle(handle)
        return False
    return error in (2, 87)  # FILE_NOT_FOUND or the observed invalid retired NTFS reference.


@contextmanager
def _recovery_target(entry):
    """Find the original object on its volume if its name changed during a crash."""
    import msvcrt

    name_changed = False
    try:
        current = stamp(entry.path, allow_links=entry.mode in _INHERITED)
    except FileNotFoundError:
        current = None
        name_changed = True
    except OSError:
        current = None
    else:
        name_changed = current[1] == entry.device and current[2] != entry.file_id
    if current == (entry.path, entry.device, entry.file_id):
        with _target(entry) as handle:
            yield handle
        return
    kernel = files._kernel()
    volume = Path(entry.path.anchor)
    if kernel.GetDriveTypeW(str(volume)) != 3 or volume.stat().st_dev != entry.device:
        raise OSError("codex_project_acl_volume_changed")
    open_id = _api(kernel, "OpenFileById", wt.HANDLE, wt.HANDLE, ct.POINTER(_FileId),
                   wt.DWORD, wt.DWORD, ct.c_void_p, wt.DWORD)
    identity = _file_id(entry.file_id)
    sharing = files._SHARE_READ | files._SHARE_WRITE
    flags = files._OPEN_REPARSE_POINT | files._BACKUP_SEMANTICS
    with files._descriptor(volume, 0x80, sharing | 4, files._OPEN_EXISTING, flags, os.O_RDONLY) as fd:
        if files._identity(os.fstat(fd))[0] != entry.device:
            raise OSError("codex_project_acl_volume_changed")
        handle = open_id(msvcrt.get_osfhandle(fd), ct.byref(identity), _ACCESS, sharing, None, flags)
        error = ct.get_last_error()
        retired = (handle == wt.HANDLE(-1).value and error == 87 and name_changed
                   and entry.mode in _INHERITED - _DIRECTORIES
                   and _retired_ntfs_id(kernel, open_id, fd, identity, flags))
    if handle == wt.HANDLE(-1).value:
        if error == 2 or retired:
            yield None  # The ID no longer exists on the confirmed volume.
            return
        raise ct.WinError(error)
    try:
        fd = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
    except OSError:
        kernel.CloseHandle(handle)
        raise
    try:
        info = os.fstat(fd)
        if (files._identity(info) != (entry.device, entry.file_id)
                or stat.S_ISDIR(info.st_mode) != (entry.mode in _DIRECTORIES)):
            raise OSError("codex_project_acl_recovery_identity")
        yield handle
    finally:
        os.close(fd)


@contextmanager
def _lock(path, *, wait, expect_private):
    import msvcrt

    with files._descriptor(path, files._READ | files._WRITE, files._SHARE_READ | files._SHARE_WRITE,
                           4, files._OPEN_REPARSE_POINT, os.O_RDWR) as fd:  # OPEN_ALWAYS
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or files._identity(info) != files._identity(path.lstat()):
            raise OSError("codex_project_acl_unsafe_lock")
        expect_private(path)
        deadline = monotonic() + wait
        while True:
            try:
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                break
            except OSError as exc:
                if not wait or monotonic() >= deadline:
                    raise OSError("codex_project_acl_lease_busy") from exc
                sleep(0.025)
        try:
            yield
        finally:
            msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)


class GrantJournal:
    """Write ahead of ACL changes and replay under the same account reservation."""

    @staticmethod
    def directory():
        return StateLocations.resolve().user / "codex-ntfs-leases"

    def __init__(self, sid, rights, protected_mask):
        if not _SID.fullmatch(sid):
            raise OSError("codex_project_acl_reserved_sid")
        self.root = self.directory()
        self.path = self.root / f"{sid}.json"
        self.sid = sid
        self._acl = _FileAcl(sid)
        self._rights = rights
        self._protected_mask = protected_mask

    @contextmanager
    def reserve(self):
        self.root.parent.mkdir(parents=True, exist_ok=True)
        with files.pinned_directories(self.root.parent):
            if self._rights(self.root.parent) & 0x000D0156:  # Actor cannot replace the private directory.
                raise OSError("codex_project_acl_state_writable")
            kernel = ct.WinDLL("kernel32", use_last_error=True)
            create = _api(kernel, "CreateDirectoryW", wt.BOOL, wt.LPCWSTR, ct.POINTER(_SecurityAttributes))
            with private_ipc_attributes(inherit_files=True) as attributes:
                if not create(str(self.root), ct.byref(attributes)) and ct.get_last_error() != 183:
                    raise ct.WinError(ct.get_last_error())
            with files.pinned_directories(self.root):
                self._expect_private(self.root)
                with _lock(self.path.with_suffix(".lock"), wait=0, expect_private=self._expect_private):
                    self.recover()
                    yield self

    def _expect_private(self, path):
        if self._rights(path) & self._protected_mask:
            raise OSError("codex_project_acl_journal_accessible")

    def _load(self):
        try:
            source = files.open_revision(self.path)
            with source as fd:
                self._expect_private(self.path)
                _, data = files.read_revision(self.path, fd, _MAX_JOURNAL)
        except FileNotFoundError:
            return None
        try:
            value = json.loads(data)
            if type(value) is not dict or set(value) != {"schema", "sid", "entries"}:
                raise ValueError
            if value["schema"] != 1 or value["sid"] != self.sid or type(value["entries"]) is not list:
                raise ValueError
            entries = []
            for path, device, file_id, mode in value["entries"]:
                if (type(path) is not str or not Path(path).is_absolute()
                        or type(device) is not int or device < 0 or type(file_id) is not int
                        or not 0 < file_id < 1 << 128
                        or mode not in _MODES):
                    raise ValueError
                entries.append(GrantEntry(Path(path), device, file_id, mode))
            return entries
        except (TypeError, ValueError) as exc:
            raise OSError("codex_project_acl_journal_invalid") from exc

    def _save(self, entries):
        data = json.dumps({"schema": 1, "sid": self.sid, "entries": [entry.record() for entry in entries]},
                          ensure_ascii=True, separators=(",", ":")).encode("ascii")
        if len(data) > _MAX_JOURNAL:
            raise OSError("codex_project_acl_journal_size")
        with NamedTemporaryFile(dir=self.root, prefix=".pending-", delete=False) as stream:
            pending = Path(stream.name)
            try:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            except BaseException:
                stream.close()
                pending.unlink(missing_ok=True)
                raise
        try:
            # A fully published record precedes every ACE change.
            os.replace(pending, self.path)
        finally:
            pending.unlink(missing_ok=True)

    def apply(self, entries, *, check_owner_inheritance=False):
        with _lock(self.root / "writer.lock", wait=5, expect_private=self._expect_private), ExitStack() as stack:
            inherited, planned = {}, []
            for entry in entries:
                handle = stack.enter_context(_target(entry))
                rule = self._acl.rule(entry.mode)
                current = self._acl.entries(handle)[1]
                if rule in current:
                    continue
                if entry.mode in _ROOTS:
                    if check_owner_inheritance:
                        _check_owner_inheritance(current)
                    for child in _inheriting_entries(entry.path, prefix=_ROOTS[entry.mode]):
                        with _target(child) as child_handle:
                            current = self._acl.entries(child_handle)[1]
                            if check_owner_inheritance and child.mode in _DIRECTORIES:
                                _check_owner_inheritance(current)
                            if self._acl.rule(child.mode) not in current:
                                inherited[child.device, child.file_id] = child
                planned.append((entry, handle, rule))
            # Undo direct entries first. A child moved from the tree can still
            # carry the inherited ACE after Windows updates the original tree.
            self._save([*inherited.values(), *(entry for entry, _, _ in planned)])
            for _, handle, rule in planned:
                self._acl.edit(handle, rule, add=True)

    def recover(self):
        with _lock(self.root / "writer.lock", wait=5, expect_private=self._expect_private):
            entries = self._load()
            if entries is None:
                return
            failures = []
            for entry in reversed(entries):
                try:
                    with _recovery_target(entry) as handle:
                        if handle is not None:
                            self._acl.edit(handle, self._acl.rule(entry.mode), add=False,
                                           inherited=entry.mode in _INHERITED)
                except OSError as error:
                    failures.append((entry, error))
            if failures:
                self._save([entry for entry, _ in reversed(failures)])
                raise OSError("codex_project_acl_recovery_pending") from failures[0][1]
            self.path.unlink()
