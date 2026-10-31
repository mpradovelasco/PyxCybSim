"""Lazy credential resolution. No enumeration, file store, logging or SDK dependency."""
from __future__ import annotations

import ctypes
import os
import sys
from ctypes import wintypes

from . import contracts as c
from .providers.base import ProviderDiagnostic

PREFIX = "PyxCybSim/LLM/"
MAX_BLOB = 2560  # CRED_MAX_CREDENTIAL_BLOB_SIZE, wincred.h


class CredentialError(ValueError):
    """Only fixed safe diagnostics cross the native boundary."""


class _Credential(ctypes.Structure):
    _fields_ = [("Flags", wintypes.DWORD), ("Type", wintypes.DWORD),
        ("TargetName", wintypes.LPWSTR), ("Comment", wintypes.LPWSTR),
        ("LastWritten", wintypes.FILETIME), ("CredentialBlobSize", wintypes.DWORD),
        ("CredentialBlob", ctypes.POINTER(ctypes.c_ubyte)), ("Persist", wintypes.DWORD),
        ("AttributeCount", wintypes.DWORD), ("Attributes", ctypes.c_void_p),
        ("TargetAlias", wintypes.LPWSTR), ("UserName", wintypes.LPWSTR)]


class WindowsCredentialStore:
    """Generic credentials for this app/user, local-machine persistence (not roaming).

    Read only at authorized execution. Mutable native buffers are cleared/freed;
    Python/SDK immutable copies have normal process lifetime, not guaranteed erasure.
    """

    def __init__(self):
        if sys.platform != "win32":
            raise CredentialError("credential_store_unavailable")
        try:
            self._api = ctypes.WinDLL("Advapi32.dll", use_last_error=True)
            self._api.CredWriteW.argtypes = [ctypes.POINTER(_Credential), wintypes.DWORD]
            self._api.CredWriteW.restype = wintypes.BOOL
            self._api.CredReadW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                ctypes.POINTER(ctypes.POINTER(_Credential))]
            self._api.CredReadW.restype = wintypes.BOOL
            self._api.CredFree.argtypes = [ctypes.c_void_p]
            self._api.CredFree.restype = None
            self._api.CredDeleteW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD]
            self._api.CredDeleteW.restype = wintypes.BOOL
        except (OSError, AttributeError):
            raise CredentialError("credential_store_unavailable") from None

    @staticmethod
    def target(reference):
        if (not isinstance(reference, c.CredentialReference) or reference.store is not c.CredentialStore.OS_STORE
                or len(reference.name) > 160):
            raise CredentialError("credential_reference_invalid")
        return PREFIX + reference.name

    def write(self, reference, secret):
        target = self.target(reference)
        if not isinstance(secret, str) or not secret or "\x00" in secret:
            raise CredentialError("credential_value_invalid")
        raw = bytearray(secret, "utf-8")
        try:
            if len(raw) > MAX_BLOB:
                raise CredentialError("credential_value_too_large")
            buffer = (ctypes.c_ubyte * len(raw)).from_buffer(raw)
            entry = _Credential(Type=1, TargetName=target, CredentialBlobSize=len(raw),
                CredentialBlob=buffer, Persist=2, UserName="PyxCybSim")
            if not self._api.CredWriteW(ctypes.byref(entry), 0):
                raise CredentialError("credential_store_write_failed")
        finally:
            raw[:] = b"\x00" * len(raw)

    def read(self, reference):
        target = self.target(reference)
        entry = ctypes.POINTER(_Credential)()
        if not self._api.CredReadW(target, 1, 0, ctypes.byref(entry)):
            raise CredentialError("credential_missing" if ctypes.get_last_error() == 1168 else "credential_store_read_failed")
        try:
            size = entry.contents.CredentialBlobSize
            if not entry.contents.CredentialBlob or not 0 < size <= MAX_BLOB:
                raise CredentialError("credential_value_invalid")
            try:
                return ctypes.string_at(entry.contents.CredentialBlob, size).decode("utf-8")
            except UnicodeError:
                raise CredentialError("credential_value_invalid") from None
        finally:
            if entry:
                size = entry.contents.CredentialBlobSize
                if entry.contents.CredentialBlob and 0 < size <= MAX_BLOB:
                    ctypes.memset(entry.contents.CredentialBlob, 0, size)
                self._api.CredFree(entry)

    def delete(self, reference, *, confirmed_name):
        """Exact external deletion, separate from removing a profile/reference."""
        target = self.target(reference)
        if confirmed_name != reference.name:
            raise CredentialError("credential_deletion_confirmation_required")
        if not self._api.CredDeleteW(target, 1, 0) and ctypes.get_last_error() != 1168:
            raise CredentialError("credential_store_delete_failed")


def credential_availability(reference):
    """Metadata only. Never read a credential to open or refresh a form."""
    if reference is None:
        return "No credential reference"
    if reference.store is c.CredentialStore.ENVIRONMENT:
        return "Environment name present; value checked only on execution" if reference.name in os.environ else "Environment name missing in this process; set it externally and restart Workbench"
    if reference.store is c.CredentialStore.OS_STORE:
        return "Windows store; presence unknown until authorized use" if sys.platform == "win32" else "OS store unavailable on this platform"
    return "Approved store needs an application-supplied resolver; not configured by Workbench"


def resolve_credential(reference):
    """Existing LLMClient resolver boundary, invoked after its execution guard."""
    try:
        if reference.store is c.CredentialStore.ENVIRONMENT:
            result = os.environ.get(reference.name)
        elif reference.store is c.CredentialStore.OS_STORE:
            result = WindowsCredentialStore().read(reference)
        else:
            raise ProviderDiagnostic("provider_configuration_invalid")
    except CredentialError:
        raise ProviderDiagnostic("credential_missing") from None
    if not result:
        raise ProviderDiagnostic("credential_missing")
    return result
