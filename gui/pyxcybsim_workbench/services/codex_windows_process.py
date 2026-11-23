"""Start a stdio broker inside a Windows kill-on-close Job Object."""

from contextlib import ExitStack, contextmanager
import ctypes as ct
from ctypes import wintypes as wt
import os
import subprocess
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


def _api(kernel, name, result, *arguments):
    function = getattr(kernel, name)
    function.argtypes, function.restype = arguments, result
    return function


def _checked(value):
    if not value:
        raise ct.WinError(ct.get_last_error())
    return value


@contextmanager
def launch_job(executable, args, cwd, environment):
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

    with ExitStack() as stack:
        job = _checked(create(None, None))
        job_open = True

        def close_job():
            nonlocal job_open
            if job_open:
                job_open = False
                _winapi.CloseHandle(job)

        stack.callback(close_job)
        limits = _ExtendedLimits()
        limits.basic.flags = 0x2000  # KILL_ON_JOB_CLOSE, with breakaway disabled.
        _checked(configure(job, 9, ct.byref(limits), ct.sizeof(limits)))
        with ExitStack() as child_ends:
            def pipe(inbound):
                read, write = os.pipe()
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
            startup = subprocess.STARTUPINFO(dwFlags=subprocess.STARTF_USESTDHANDLES,
                hStdInput=input_handle, hStdOutput=output_handle, hStdError=error_handle,
                lpAttributeList={"handle_list": [input_handle, output_handle, error_handle]})
            process, thread, pid, _ = _winapi.CreateProcess(
                str(executable), subprocess.list2cmdline([str(executable), *args]), None, None, True,
                subprocess.CREATE_NO_WINDOW | 0x4, environment, str(cwd), startup)
            stack.callback(_winapi.CloseHandle, process)
            # On any failure after CreateProcess, kill-on-close must precede
            # disposal of pipes that the transport threads may be using.
            stack.callback(close_job)
            child_ends.callback(_winapi.CloseHandle, thread)
            try:
                _checked(assign(job, process))
                if resume(thread) != 1:
                    raise OSError("codex_process_resume_failed")
            except BaseException:
                _winapi.TerminateProcess(process, 1)
                _winapi.WaitForSingleObject(process, 5000)
                raise
        try:
            yield SimpleNamespace(stdin=stdin, stdout=stdout, pid=pid)
        finally:
            # Terminate the job before closing pipes so a stuck writer cannot
            # prevent teardown. Wait for the entire population to reach zero.
            _checked(terminate(job, 1))
            deadline = monotonic() + 5
            if _winapi.WaitForSingleObject(process, 5000) != 0:
                raise OSError("codex_server_did_not_exit")
            accounting = _Accounting()
            while True:
                _checked(query(job, 1, ct.byref(accounting), ct.sizeof(accounting), None))
                if not accounting.active:
                    break
                if monotonic() >= deadline:
                    raise OSError("codex_job_did_not_empty")
                sleep(0.025)
