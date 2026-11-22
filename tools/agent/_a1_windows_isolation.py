"""Win32 launch boundary used only by the A1 offline qualification tool."""

from __future__ import annotations

import ctypes as ct
import os
import subprocess
from contextlib import ExitStack, contextmanager, nullcontext
from ctypes import wintypes as w
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

SIZE = ct.c_size_t
PTR = w.LPVOID
HANDLE = w.HANDLE
DWORD = w.DWORD


class IsolationError(RuntimeError):
    pass


class _SecurityCapabilities(ct.Structure):
    _fields_ = [("sid", PTR), ("capabilities", PTR), ("count", DWORD), ("reserved", DWORD)]


class _SidAndAttributes(ct.Structure):
    _fields_ = [("sid", PTR), ("attributes", DWORD)]


class _TokenGroups(ct.Structure):
    _fields_ = [("count", DWORD), ("first_group", _SidAndAttributes)]


class _StartupInfo(ct.Structure):
    _fields_ = [
        ("size", DWORD), ("reserved", w.LPWSTR), ("desktop", w.LPWSTR), ("title", w.LPWSTR),
        ("x", DWORD), ("y", DWORD), ("x_size", DWORD), ("y_size", DWORD),
        ("x_chars", DWORD), ("y_chars", DWORD), ("fill", DWORD), ("flags", DWORD),
        ("show_window", w.WORD), ("reserved_bytes", w.WORD), ("reserved_ptr", PTR),
        ("stdin", HANDLE), ("stdout", HANDLE), ("stderr", HANDLE),
    ]


class _StartupInfoEx(ct.Structure):
    _fields_ = [("info", _StartupInfo), ("attributes", PTR)]


class _ProcessInfo(ct.Structure):
    _fields_ = [("process", HANDLE), ("thread", HANDLE), ("pid", DWORD), ("tid", DWORD)]


class _BasicLimit(ct.Structure):
    _fields_ = [
        ("process_time", ct.c_longlong), ("job_time", ct.c_longlong), ("flags", DWORD),
        ("min_working_set", SIZE), ("max_working_set", SIZE), ("active_process_limit", DWORD),
        ("affinity", SIZE), ("priority_class", DWORD), ("scheduling_class", DWORD),
    ]


class _ExtendedLimit(ct.Structure):
    _fields_ = [("basic", _BasicLimit), ("io", ct.c_ulonglong * 6),
                ("process_memory", SIZE), ("job_memory", SIZE),
                ("peak_process_memory", SIZE), ("peak_job_memory", SIZE)]


class _Accounting(ct.Structure):
    _fields_ = [("timings", ct.c_longlong * 4), ("page_faults", DWORD), ("total_processes", DWORD),
                ("active", DWORD), ("terminated", DWORD)]


def _bind(dll, name, result, *arguments):
    function = getattr(dll, name)
    function.restype = result
    function.argtypes = arguments
    return function


def _checked(result, operation):
    if not result:
        raise IsolationError(f"{operation}: winerror={ct.get_last_error()}")
    return result


class _Api:
    def __init__(self):
        kernel = ct.WinDLL("kernel32", use_last_error=True)
        security = ct.WinDLL("advapi32", use_last_error=True)
        profiles = ct.WinDLL("userenv", use_last_error=True)
        self.close = _bind(kernel, "CloseHandle", w.BOOL, HANDLE)
        self.local_free = _bind(kernel, "LocalFree", PTR, PTR)
        self.free_sid = _bind(security, "FreeSid", PTR, PTR)
        self.sid_string = _bind(security, "ConvertSidToStringSidW", w.BOOL, PTR, ct.POINTER(w.LPWSTR))
        self.create_profile = _bind(profiles, "CreateAppContainerProfile", w.LONG,
                                    w.LPCWSTR, w.LPCWSTR, w.LPCWSTR, PTR, DWORD, ct.POINTER(PTR))
        self.delete_profile = _bind(profiles, "DeleteAppContainerProfile", w.LONG, w.LPCWSTR)
        self.init_attributes = _bind(kernel, "InitializeProcThreadAttributeList", w.BOOL,
                                     PTR, DWORD, DWORD, ct.POINTER(SIZE))
        self.attribute = _bind(kernel, "UpdateProcThreadAttribute", w.BOOL,
                               PTR, DWORD, SIZE, PTR, SIZE, PTR, PTR)
        self.delete_attributes = _bind(kernel, "DeleteProcThreadAttributeList", None, PTR)
        self.create_process = _bind(kernel, "CreateProcessW", w.BOOL, w.LPCWSTR, w.LPWSTR,
                                    PTR, PTR, w.BOOL, DWORD, PTR, w.LPCWSTR,
                                    ct.POINTER(_StartupInfoEx), ct.POINTER(_ProcessInfo))
        self.resume = _bind(kernel, "ResumeThread", DWORD, HANDLE)
        self.terminate = _bind(kernel, "TerminateProcess", w.BOOL, HANDLE, w.UINT)
        self.wait = _bind(kernel, "WaitForSingleObject", DWORD, HANDLE, DWORD)
        self.exit_code = _bind(kernel, "GetExitCodeProcess", w.BOOL, HANDLE, ct.POINTER(DWORD))
        self.create_job = _bind(kernel, "CreateJobObjectW", HANDLE, PTR, w.LPCWSTR)
        self.set_job = _bind(kernel, "SetInformationJobObject", w.BOOL, HANDLE, ct.c_int, PTR, DWORD)
        self.query_job = _bind(kernel, "QueryInformationJobObject", w.BOOL,
                               HANDLE, ct.c_int, PTR, DWORD, ct.POINTER(DWORD))
        self.assign = _bind(kernel, "AssignProcessToJobObject", w.BOOL, HANDLE, HANDLE)
        self.terminate_job = _bind(kernel, "TerminateJobObject", w.BOOL, HANDLE, w.UINT)
        self.open_token = _bind(security, "OpenProcessToken", w.BOOL, HANDLE, DWORD, ct.POINTER(HANDLE))
        self.token_info = _bind(security, "GetTokenInformation", w.BOOL, HANDLE, ct.c_int,
                                PTR, DWORD, ct.POINTER(DWORD))
        self.mitigation = _bind(kernel, "GetProcessMitigationPolicy", w.BOOL, HANDLE, ct.c_int, PTR, SIZE)

    def string_sid(self, sid):
        converted = w.LPWSTR()
        _checked(self.sid_string(sid, ct.byref(converted)), "ConvertSidToStringSidW")
        try:
            return converted.value
        finally:
            self.local_free(ct.cast(converted, PTR))

    def token_buffer(self, token, kind):
        size = DWORD()
        self.token_info(token, kind, None, 0, ct.byref(size))
        if not size.value:
            raise IsolationError(f"token_information_unavailable_{kind}: winerror={ct.get_last_error()}")
        buffer = ct.create_string_buffer(size.value)
        _checked(self.token_info(token, kind, buffer, size, ct.byref(size)), f"GetTokenInformation({kind})")
        return buffer

@dataclass(frozen=True)
class _Profile:
    api: _Api
    sid: PTR
    sid_text: str


@contextmanager
def ephemeral_profile():
    """Create one fresh user-scoped profile and remove that exact profile."""
    api = _Api()
    name = "PyxCybSim.A1.Offline." + uuid4().hex
    sid = PTR()
    result = api.create_profile(name, name, "PyxCybSim A1 offline validation", None, 0, ct.byref(sid))
    if result != 0:
        raise IsolationError(f"CreateAppContainerProfile: hresult=0x{result & 0xffffffff:08x}")
    try:
        yield _Profile(api, sid, api.string_sid(sid))
    finally:
        api.free_sid(sid)
        result = api.delete_profile(name)
        if result != 0:
            raise IsolationError(f"DeleteAppContainerProfile: hresult=0x{result & 0xffffffff:08x}")
        print("app_container_profile_removed=true", flush=True)


@contextmanager
def _attributes(api, sid, handles, capability, opt_out_packages):
    size = SIZE()
    api.init_attributes(None, 4, 0, ct.byref(size))
    if not size.value:
        raise IsolationError("attribute_list_size_unavailable")
    storage = ct.create_string_buffer(size.value)
    _checked(api.init_attributes(storage, 4, 0, ct.byref(size)), "InitializeProcThreadAttributeList")
    entries = (_SidAndAttributes * 1)(_SidAndAttributes(capability, 4)) if capability else None
    security = _SecurityCapabilities(sid, ct.cast(entries, PTR), int(bool(entries)), 0)
    restrict_children, opt_out = DWORD(1), DWORD(1)
    inherit_stdio = (HANDLE * 3)(*handles)
    try:
        # WinBase.h ProcThreadAttributeValue(input=true). Security capabilities
        # and LPAC are distinct from the child process creation policy.
        attributes = [(2, inherit_stdio), (9, security), (14, restrict_children)]
        if opt_out_packages:
            attributes.append((15, opt_out))
        for number, attribute in attributes:
            _checked(api.attribute(storage, 0, 0x20000 | number, ct.byref(attribute),
                                   ct.sizeof(attribute), None, None),
                     f"UpdateProcThreadAttribute({number})")
        yield ct.cast(storage, PTR)
    finally:
        api.delete_attributes(storage)


def _audit_suspended_token(profile, process, expected_capabilities, opt_out_packages):
    api = profile.api
    token = HANDLE()
    _checked(api.open_token(process, 0x8, ct.byref(token)), "OpenProcessToken")
    try:
        def value(kind):
            return DWORD.from_buffer(api.token_buffer(token, kind)).value

        app_container = value(29)
        capability_data = api.token_buffer(token, 30)
        capability_count = DWORD.from_buffer(capability_data).value
        if capability_count != len(expected_capabilities):
            raise IsolationError("unexpected_suspended_capability_count")
        capabilities = ()
        if capability_count:
            group = _TokenGroups.from_buffer(capability_data).first_group
            if not group.attributes & 4:
                raise IsolationError("unexpected_disabled_diagnostic_capability")
            capabilities = (api.string_sid(group.sid),)
        sid_info = api.token_buffer(token, 31)
        observed_sid = api.string_sid(PTR.from_buffer(sid_info))
        label = api.token_buffer(token, 25)
        integrity = api.string_sid(PTR.from_buffer(label))
        child_policy = DWORD()
        policy_reported = api.mitigation(process, 13, ct.byref(child_policy), ct.sizeof(child_policy))
        if not (app_container == 1 and capabilities == expected_capabilities
                and observed_sid == profile.sid_text and integrity == "S-1-16-4096"):
            raise IsolationError("unexpected_suspended_process_token")
        if policy_reported and not child_policy.value & 1:
            raise IsolationError("unexpected_child_process_policy")
        return {"app_container": True, "capability_count": capability_count,
                "capabilities": capabilities, "integrity_sid": integrity, "profile_sid": observed_sid,
                "application_packages_opt_out_requested": opt_out_packages,
                "child_policy": child_policy.value if policy_reported else None}
    finally:
        api.close(token)


class IsolatedProcess:
    def __init__(self, api, process, job, streams, token):
        self._api, self._process, self._job = api, process, job
        self.stdin, self.stdout, self.stderr = streams
        self.token = token

    def wait(self, seconds):
        result = self._api.wait(self._process, int(seconds * 1000))
        if result == 258:
            raise TimeoutError("isolated_process_deadline")
        if result != 0:
            raise IsolationError(f"WaitForSingleObject: result={result}")
        code = DWORD()
        _checked(self._api.exit_code(self._process, ct.byref(code)), "GetExitCodeProcess")
        return code.value

    def terminate(self):
        try:
            return self.wait(0)
        except TimeoutError:
            _checked(self._api.terminate_job(self._job, 125), "TerminateJobObject")
            return self.wait(5)

    def job_counts(self):
        counts = _Accounting()
        _checked(self._api.query_job(self._job, 1, ct.byref(counts), ct.sizeof(counts), None),
                 "QueryInformationJobObject")
        return counts.total_processes, counts.active


def launch_isolated(profile, executable: Path, arguments, *, cwd: Path, environment):
    """Bind handles, job and verified token before allowing the first instruction."""
    return _launch(profile, executable, arguments, cwd=cwd, environment=environment,
                   capability=None, expected_capabilities=(), opt_out_packages=True)


@contextmanager
def _registry_read_capability(api):
    sid_array = ct.POINTER(PTR)
    kernelbase = ct.WinDLL("kernelbase", use_last_error=True)
    derive = _bind(kernelbase, "DeriveCapabilitySidsFromName", w.BOOL, w.LPCWSTR,
                   ct.POINTER(sid_array), ct.POINTER(DWORD), ct.POINTER(sid_array), ct.POINTER(DWORD))
    groups, capabilities = sid_array(), sid_array()
    group_count, capability_count = DWORD(), DWORD()
    _checked(derive("registryRead", ct.byref(groups), ct.byref(group_count),
                    ct.byref(capabilities), ct.byref(capability_count)),
             "DeriveCapabilitySidsFromName(registryRead)")
    try:
        if capability_count.value != 1:
            raise IsolationError("unexpected_registry_read_capability_count")
        sid = capabilities[0]
        value = api.string_sid(sid)
        if not value.startswith("S-1-15-3-1024-"):
            raise IsolationError("unexpected_registry_read_capability_sid")
        yield sid, (value,)
    finally:
        for array, count in ((groups, group_count), (capabilities, capability_count)):
            if array:
                for index in range(count.value):
                    api.local_free(array[index])
                api.local_free(ct.cast(array, PTR))


@contextmanager
def launch_registry_diagnostic(profile, executable: Path, *, cwd: Path, environment, mode):
    """Run either diagnostic comparator with the synthetic canary only."""
    if executable.name != "a1-native-probe.exe":
        raise IsolationError("diagnostic_registry_probe_required")
    if mode not in {"registry_read", "ordinary_app_container"}:
        raise IsolationError("unknown_registry_diagnostic_mode")
    lpac = mode == "registry_read"
    capabilities = _registry_read_capability(profile.api) if lpac else nullcontext((None, ()))
    with capabilities as (capability, expected):
        with _launch(profile, executable, ["--winsock-diagnostic"], cwd=cwd, environment=environment,
                     capability=capability, expected_capabilities=expected, opt_out_packages=lpac) as child:
            yield child


@contextmanager
def _launch(profile, executable, arguments, *, cwd, environment, capability, expected_capabilities,
            opt_out_packages):
    import msvcrt

    api = profile.api
    with ExitStack() as cleanup:
        child_ends = []
        parent_streams = []
        with ExitStack() as inherited:
            for child_reads in (True, False, False):
                read_fd, write_fd = os.pipe()
                child_fd, parent_fd = (read_fd, write_fd) if child_reads else (write_fd, read_fd)
                inherited.callback(os.close, child_fd)
                os.set_inheritable(child_fd, True)
                child_ends.append(msvcrt.get_osfhandle(child_fd))
                parent_streams.append(cleanup.enter_context(
                    os.fdopen(parent_fd, "wb" if child_reads else "rb")))

            job = _checked(api.create_job(None, None), "CreateJobObjectW")
            cleanup.callback(api.close, job)
            limits = _ExtendedLimit()
            limits.basic.flags = 0x2000 | 0x8  # Kill on close and active-process limit.
            limits.basic.active_process_limit = 1
            _checked(api.set_job(job, 9, ct.byref(limits), ct.sizeof(limits)), "SetInformationJobObject")
            effective = _ExtendedLimit()
            _checked(api.query_job(job, 9, ct.byref(effective), ct.sizeof(effective), None),
                     "QueryInformationJobObject(JobObjectExtendedLimitInformation)")
            if effective.basic.flags & limits.basic.flags != limits.basic.flags or effective.basic.active_process_limit != 1:
                raise IsolationError("unexpected_effective_job_limits")
            with _attributes(api, profile.sid, child_ends, capability, opt_out_packages) as attributes:
                startup = _StartupInfoEx()
                startup.info.size = ct.sizeof(startup)
                startup.info.flags = 0x100  # STARTF_USESTDHANDLES
                startup.info.stdin, startup.info.stdout, startup.info.stderr = child_ends
                startup.attributes = attributes
                info = _ProcessInfo()
                argv = [str(executable), *arguments]
                command = ct.create_unicode_buffer(subprocess.list2cmdline(argv))
                env = ct.create_unicode_buffer("\0".join(
                    f"{key}={value}" for key, value in sorted(environment.items(), key=lambda item: item[0].casefold()))
                    + "\0\0")
                # EXTENDED_STARTUPINFO_PRESENT, DETACHED_PROCESS, UNICODE_ENVIRONMENT, SUSPENDED.
                # The inherited handles are sufficient for stdio; no console host is needed.
                flags = 0x80000 | 0x8 | 0x400 | 0x4
                _checked(api.create_process(str(executable), command, None, None, True, flags, env,
                                            str(cwd), ct.byref(startup), ct.byref(info)), "CreateProcessW")
                cleanup.callback(api.close, info.process)
                cleanup.callback(api.close, info.thread)
        try:
            _checked(api.assign(job, info.process), "AssignProcessToJobObject")
            token = _audit_suspended_token(profile, info.process, expected_capabilities, opt_out_packages)
            token["pid"] = info.pid
            token["active_process_limit"] = effective.basic.active_process_limit
            token["kill_job_on_close"] = True
            child = IsolatedProcess(api, info.process, job, tuple(parent_streams), token)
            if child.job_counts() != (1, 1):
                raise IsolationError("unexpected_initial_job_population")
            if api.resume(info.thread) != 1:
                raise IsolationError("ResumeThread failed or returned an unexpected suspend count")
        except BaseException:
            api.terminate(info.process, 125)
            api.wait(info.process, 5000)
            raise
        try:
            yield child
        finally:
            child.terminate()
