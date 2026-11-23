"""Windows CNG and user-scoped DPAPI for the SIWC integration."""

import ctypes as ct
from ctypes import wintypes as wt
from hashlib import sha256
import os
from struct import pack


def _library(name):
    if os.name != "nt":
        raise OSError("siwc_windows_security_unavailable")
    return ct.WinDLL(name, use_last_error=True)


def _api(library, name, result, *args):
    function = getattr(library, name)
    function.restype = result
    function.argtypes = args
    return function


class _Blob(ct.Structure):
    _fields_ = [("length", wt.DWORD), ("data", ct.c_void_p)]


def protect(data: bytes, *, decrypt: bool = False, entropy: bytes = b"") -> bytes:
    """Apply DPAPI using the caller's Windows user identity and no UI."""
    source = ct.create_string_buffer(data)
    incoming = _Blob(len(data), ct.addressof(source))
    secret = ct.create_string_buffer(entropy)
    extra = _Blob(len(entropy), ct.addressof(secret))
    outgoing = _Blob()
    routine = _api(_library("crypt32"), "CryptUnprotectData" if decrypt else "CryptProtectData",
                   wt.BOOL, ct.POINTER(_Blob), ct.c_void_p, ct.c_void_p, ct.c_void_p,
                   ct.c_void_p, wt.DWORD, ct.POINTER(_Blob))
    free = _api(_library("kernel32"), "LocalFree", ct.c_void_p, ct.c_void_p)
    try:
        if not routine(ct.byref(incoming), None, ct.byref(extra) if entropy else None,
                       None, None, 1, ct.byref(outgoing)):
            raise OSError("siwc_dpapi_failed")
        return ct.string_at(outgoing.data, outgoing.length)
    finally:
        ct.memset(source, 0, len(data))
        ct.memset(secret, 0, len(entropy))
        if outgoing.data:
            ct.memset(outgoing.data, 0, outgoing.length)
            free(outgoing.data)


class _Padding(ct.Structure):
    _fields_ = [("algorithm", wt.LPCWSTR)]


def verify_rs256(modulus: bytes, exponent: bytes, data: bytes, signature: bytes) -> bool:
    """Verify a pinned RS256 JWS using the Windows RSA primitive."""
    bcrypt = _library("bcrypt")
    pointer = ct.c_void_p
    handle = ct.POINTER(pointer)
    status = wt.LONG
    open_provider = _api(bcrypt, "BCryptOpenAlgorithmProvider", status, handle, wt.LPCWSTR, wt.LPCWSTR, wt.ULONG)
    close_provider = _api(bcrypt, "BCryptCloseAlgorithmProvider", status, pointer, wt.ULONG)
    import_key = _api(bcrypt, "BCryptImportKeyPair", status, pointer, pointer, wt.LPCWSTR,
                      handle, ct.c_char_p, wt.ULONG, wt.ULONG)
    destroy_key = _api(bcrypt, "BCryptDestroyKey", status, pointer)
    verify = _api(bcrypt, "BCryptVerifySignature", status, pointer, ct.POINTER(_Padding),
                  ct.c_char_p, wt.ULONG, ct.c_char_p, wt.ULONG, wt.ULONG)
    provider, key = pointer(), pointer()
    if open_provider(ct.byref(provider), "RSA", None, 0) != 0:
        raise OSError("siwc_rsa_unavailable")
    try:
        blob = pack("<6I", 0x31415352, len(modulus) * 8, len(exponent), len(modulus), 0, 0)
        blob += exponent + modulus
        if import_key(provider, None, "RSAPUBLICBLOB", ct.byref(key), blob, len(blob), 0) != 0:
            return False
        digest = sha256(data).digest()
        return verify(key, ct.byref(_Padding("SHA256")), digest, len(digest), signature, len(signature), 2) == 0
    finally:
        if key:
            destroy_key(key)
        close_provider(provider, 0)
