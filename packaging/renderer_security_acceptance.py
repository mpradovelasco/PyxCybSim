"""Controlled Windows containment probes using the production renderer broker.

The probe child receives synthetic paths only. A network reachability difference
is recorded here; Windows audit evidence is needed to attribute the denial.
"""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import inspect
import ipaddress
import json
import os
import socket
import subprocess
import sys
import tempfile
import textwrap
import time
import xml.etree.ElementTree as ET
from ctypes import wintypes
from datetime import UTC, datetime
from pathlib import Path

PRIVATE_RANGES = tuple(ipaddress.ip_network(network) for network in (
    "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16",
))


def _token():
    """Read the process's actual Windows token. This function also runs in the worker."""
    import ctypes as ct
    from ctypes import wintypes as wt

    kernel = ct.WinDLL("kernel32", use_last_error=True)
    security = ct.WinDLL("advapi32", use_last_error=True)
    kernel.GetCurrentProcess.restype = wt.HANDLE
    kernel.CloseHandle.argtypes = [wt.HANDLE]
    kernel.LocalFree.argtypes = [ct.c_void_p]
    kernel.LocalFree.restype = ct.c_void_p
    kernel.IsProcessInJob.argtypes = [wt.HANDLE, wt.HANDLE, ct.POINTER(wt.BOOL)]
    security.OpenProcessToken.argtypes = [wt.HANDLE, wt.DWORD, ct.POINTER(wt.HANDLE)]
    security.GetTokenInformation.argtypes = [
        wt.HANDLE, ct.c_int, ct.c_void_p, wt.DWORD, ct.POINTER(wt.DWORD),
    ]
    security.ConvertSidToStringSidW.argtypes = [ct.c_void_p, ct.POINTER(wt.LPWSTR)]

    def require(success):
        if not success:
            raise ct.WinError(ct.get_last_error())

    process = kernel.GetCurrentProcess()
    handle = wt.HANDLE()
    require(security.OpenProcessToken(process, 8, ct.byref(handle)))

    def info(kind):
        size = wt.DWORD()
        security.GetTokenInformation(handle, kind, None, 0, ct.byref(size))
        require(size.value)
        block = ct.create_string_buffer(size.value)
        require(security.GetTokenInformation(handle, kind, block, len(block), ct.byref(size)))
        return block

    def integer(kind):
        return wt.DWORD.from_buffer(info(kind)).value

    def sid(kind):
        block = info(kind)
        pointer = ct.c_void_p.from_buffer(block)
        value = wt.LPWSTR()
        require(security.ConvertSidToStringSidW(pointer, ct.byref(value)))
        try:
            return value.value
        finally:
            kernel.LocalFree(ct.cast(value, ct.c_void_p))

    try:
        in_job = wt.BOOL()
        require(kernel.IsProcessInJob(process, None, ct.byref(in_job)))
        app_container = integer(29)
        return {
            "app_container": app_container, "elevated": integer(20), "integrity_sid": sid(25),
            "package_sid": sid(31) if app_container else None,
            "capabilities": integer(30), "in_job": bool(in_job.value),
        }
    finally:
        kernel.CloseHandle(handle)


def _child():
    """Execute as trusted qualification code through the same broker as the real worker."""
    import ctypes as ct
    import importlib.util
    import json
    import os
    import socket
    import subprocess
    import sys
    from ctypes import wintypes as wt
    from pathlib import Path

    kernel = ct.WinDLL("kernel32", use_last_error=True)
    kernel.CreateFileW.argtypes = [wt.LPCWSTR, wt.DWORD, wt.DWORD, ct.c_void_p, wt.DWORD, wt.DWORD, wt.HANDLE]
    kernel.CreateFileW.restype = wt.HANDLE
    kernel.CloseHandle.argtypes = [wt.HANDLE]

    def access(path, permissions, disposition=3):
        handle = kernel.CreateFileW(str(path), permissions, 7, None, disposition, 0x80, None)
        if handle == ct.c_void_p(-1).value:
            return ct.get_last_error()
        kernel.CloseHandle(handle)
        return 0

    def spawn():
        try:
            child = subprocess.run([sys.executable, "-I", "-B", "-c", "pass"], timeout=3, check=False)
        except OSError as error:
            return {"winerror": error.winerror}
        return {"exit": child.returncode}

    def connect(address):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as channel:
            channel.bind(("0.0.0.0", 0))
            port = channel.getsockname()[1]
            channel.settimeout(2)
            try:
                channel.connect(tuple(address))
                if address[0] != "127.0.0.1":
                    # The external synthetic listener sends this marker on each connection.
                    marker = b"PyxCybSim R2 synthetic endpoint"
                    with channel.makefile("rb") as stream:
                        if stream.read(len(marker)) != marker:
                            return {"source_port": port, "marker": "unknown"}
            except OSError as error:
                return {"source_port": port, "type": type(error).__name__,
                        "winerror": getattr(error, "winerror", None), "errno": error.errno}
        return {"source_port": port, "connected": True}

    request = json.load(sys.stdin)
    markers = {role: Path(path) for role, path in request["markers"].items()}
    resource = Path(importlib.util.find_spec("py_mini_racer").origin).with_name("icudtl.dat")
    private_temp = request.get("private_temp")
    temp = os.environ.get("TEMP")
    temp_creation = None
    if private_temp and temp and Path(temp) == Path(private_temp):
        temp_creation = access(Path(temp) / "pyxcybsim-r2-synthetic.tmp", 0x40000000, 1)
    print(json.dumps({
        "pid": os.getpid(),
        "token": _token(),
        "executable": sys.executable,
        "resource": str(resource),
        "files": {
            role: {"read": access(path, 0x80000000), "write": access(path, 0x40000000),
                   "create": access(path.with_suffix(".new"), 0x40000000, 1)}
            for role, path in markers.items()
        },
        "resource_read": access(resource, 0x80000000),
        "resource_write": access(resource, 0x40000000),
        "temp": {"directory": temp, "create": temp_creation},
        "process_creation": spawn(),
        "network": {name: connect(address) for name, address in request["endpoints"].items()},
    }), flush=True)


def _child_code():
    return "\n".join((textwrap.dedent(inspect.getsource(_token)), textwrap.dedent(inspect.getsource(_child)), "_child()"))


def _container_folder(package_sid):
    lookup = ctypes.WinDLL("userenv").GetAppContainerFolderPath
    lookup.argtypes = [wintypes.LPCWSTR, ctypes.POINTER(wintypes.LPWSTR)]
    lookup.restype = ctypes.c_long
    free = ctypes.WinDLL("ole32").CoTaskMemFree
    free.argtypes = [ctypes.c_void_p]
    value = wintypes.LPWSTR()
    status = lookup(package_sid, ctypes.byref(value)) & 0xFFFFFFFF
    try:
        return status, Path(value.value) if value.value else None
    finally:
        free(ctypes.cast(value, ctypes.c_void_p))


def _check_corpus(corpus):
    from gui.pyxcybsim_workbench.widgets.assistant_rendering import render_answer

    body = corpus.read_bytes()
    source = "\n".join(json.loads(body))
    results = []
    for dpi, foreground in ((96, "#303030"), (120, "#dedede")):
        rendered = render_answer(source, dpi=dpi, foreground=foreground, font_size=10)
        if len(rendered.images) != 22 or rendered.diagnostics:
            raise AssertionError(f"Corpus at {dpi} DPI: {len(rendered.images)} images, {rendered.diagnostics}")
        fallback = render_answer(r"$\input{synthetic-private.txt}$", dpi=dpi, foreground=foreground)
        if fallback.images or fallback.diagnostics != ("math_unsupported_command",):
            raise AssertionError("Unsupported expression did not fall back to literal TeX.")
        results.append({"dpi": dpi, "foreground": foreground, "images": len(rendered.images)})
    return {"fixture_sha256": hashlib.sha256(body).hexdigest(), "font_size": 10, "styles": results}


def _run_control(code, request, listener):
    control = subprocess.run(
        [sys.executable, "-I", "-B", "-c", code], input=request,
        capture_output=True, timeout=12, check=False,
    )
    if control.returncode:
        raise AssertionError(f"Unrestricted control {control.returncode}: {control.stderr[:1024]!r}")
    receipt = json.loads(control.stdout)
    if receipt["network"]["loopback"].get("connected") is True:
        listener.accept()[0].close()
    for role, paths in json.loads(request)["markers"].items():
        if set(receipt["files"][role].values()) != {0}:
            raise AssertionError(f"Unrestricted control cannot exercise {role} file operations.")
        Path(paths).with_suffix(".new").unlink()
    if receipt["process_creation"] != {"exit": 0} or receipt["resource_read"] != 0:
        raise AssertionError("Unrestricted control cannot exercise process creation or read the ICU resource.")
    return receipt


def _network_findings(control, contained, endpoints):
    findings = {}
    for label, endpoint in endpoints.items():
        ordinary = control["network"][label]
        worker = contained["network"][label]
        positive = ordinary.get("connected") is True
        attempted = bool(worker.get("type"))
        findings[label] = {
            "address": endpoint[0], "port": endpoint[1], "positive_control": positive,
            "ordinary_result": ordinary, "worker_result": worker,
            "status": "PENDING_WFP_ATTRIBUTION" if positive and attempted else
                      "FAIL_CONNECTED" if worker.get("connected") else "BLOCKED_CONTROL_OR_ATTEMPT",
        }
    return findings


def _matching_drops(events, report, label):
    """Correlate the WFP drop with the actual test socket and filtering identity."""
    finding = report["network"][label]
    if finding["status"] != "PENDING_WFP_ATTRIBUTION":
        return []
    loopback = label == "loopback"
    address = finding["address"]
    destination = str(finding["port"])
    source = str(finding["worker_result"]["source_port"])
    start = datetime.fromisoformat(report["worker_start_utc"])
    end = datetime.fromisoformat(report["worker_stop_utc"])
    launch = report["worker_launch"]
    expected_pid = str(report["listener_pid"] if loopback else launch["pid"])
    expected_origin = "AppContainer Loopback" if loopback else "UWP Default Outbound Block Rule"
    expected_direction = "MS_FWP_DIRECTION_IN" if loopback else "MS_FWP_DIRECTION_OUT"
    entries = []
    for event in events.findall("item"):
        header = event.find("header")
        drop = event.find("classifyDrop")
        internal = event.find("internalFields")
        if header is None or drop is None or internal is None:
            continue
        if (header.findtext("ipProtocol") != "6" or internal.findtext("processId") != expected_pid
                or internal.findtext("filterOrigin") != expected_origin
                or drop.findtext("msFwpDirection") != expected_direction
                or drop.findtext("isLoopback") != str(loopback).lower()
                or not drop.findtext("filterId")):
            continue
        if loopback:
            if (header.findtext("localAddrV4") != address or header.findtext("localPort") != destination
                    or header.findtext("remoteAddrV4") != address or header.findtext("remotePort") != source):
                continue
        elif (header.findtext("remoteAddrV4") != address or header.findtext("remotePort") != destination
              or header.findtext("localPort") != source or header.findtext("packageSid") != launch["package_sid"]):
            continue
        timestamp = header.findtext("timeStamp")
        if timestamp and start <= datetime.fromisoformat(timestamp) <= end:
            entries.append({"timestamp": timestamp, "filter_id": drop.findtext("filterId"),
                            "filter_origin": expected_origin, "pid": int(expected_pid),
                            "direction": expected_direction, "is_loopback": loopback,
                            "source_port": int(source), "address": address, "port": int(destination),
                            "package_sid": header.findtext("packageSid")})
    return entries


def _attribute_wfp(report, evidence):
    events = ET.parse(evidence).getroot()
    report["wfp_sha256"] = hashlib.sha256(evidence.read_bytes()).hexdigest()
    for label, finding in report["network"].items():
        drops = _matching_drops(events, report, label)
        finding["wfp_drops"] = drops
        if drops:
            finding["status"] = "WINDOWS_POLICY_DENIED"
    if any(finding["status"] != "WINDOWS_POLICY_DENIED" for finding in report["network"].values()):
        raise AssertionError("WFP did not attribute every requested endpoint to the AppContainer policy.")


def _probe(args, receipt):
    from gui.pyxcybsim_workbench.widgets.assistant_math_windows import _start_worker
    from gui.pyxcybsim_workbench.widgets.assistant_rendering import _read_worker_reply

    token = _token()
    receipt.update(parent_token=token, executable=sys.executable, listener_pid=os.getpid(),
                   renderer_corpus=str(args.corpus), cwd=os.getcwd())
    if args.require_standard_user and (token["elevated"] or token["integrity_sid"] != "S-1-16-8192"):
        raise AssertionError("A normal medium-integrity user is required for this run.")
    local_data = Path(os.environ["LOCALAPPDATA"])
    with tempfile.TemporaryDirectory(prefix="PyxR2-user-", dir=local_data) as user, \
            tempfile.TemporaryDirectory(prefix="PyxR2-project-") as project, \
            socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        markers = {}
        for role, directory in (("user", user), ("project", project)):
            path = Path(directory) / "synthetic.txt"
            path.write_text("synthetic qualification marker", encoding="ascii")
            markers[role] = path
        listener.bind(("127.0.0.1", 0))
        listener.listen(2)
        listener.settimeout(2)
        endpoints = {"loopback": listener.getsockname()}
        if args.non_loopback:
            endpoints["non_loopback"] = args.non_loopback
        parameters = {"markers": {role: str(path) for role, path in markers.items()}, "endpoints": endpoints}
        request = json.dumps(parameters).encode("ascii")
        code = _child_code()
        control = _run_control(code, request, listener)
        receipt["unrestricted_control"] = control
        receipt["worker_start_utc"] = datetime.now(UTC).isoformat()
        deadline = time.monotonic() + 25
        with _start_worker(("-c", code), deadline) as worker:
            root = worker.runtime_root
            receipt["worker_launch"] = {"pid": worker.pid, "package_sid": worker.package_sid}
            status, profile = _container_folder(worker.package_sid)
            if (status != 0 or profile is None or not profile.is_relative_to(local_data / "Packages")
                    or profile.parent.name.casefold() != root.name.casefold()):
                raise AssertionError("Unexpected AppContainer profile path.")
            temp = profile / "Temp"
            parameters["private_temp"] = str(temp)
            output, failure = _read_worker_reply(worker, json.dumps(parameters).encode("ascii"), deadline, None)
            if failure or output is None:
                raise AssertionError(f"Contained probe IPC: {failure}")
            contained = json.loads(output)
            if (contained["temp"]["create"] != 0 or Path(contained["temp"]["directory"]) != temp
                    or not (temp / "pyxcybsim-r2-synthetic.tmp").is_file()):
                raise AssertionError("The contained worker cannot write its isolated temporary marker.")
        receipt["worker_stop_utc"] = datetime.now(UTC).isoformat()
        receipt["contained_worker"] = contained
        profile_status, deleted_profile = _container_folder(worker.package_sid)
        receipt["cleanup"] = {"profile_lookup_hresult": f"0x{profile_status:08x}",
                              "profile_folder_removed": not profile.exists(),
                              "staging_folder_removed": not root.exists()}
        if profile_status != 0x80070002 or deleted_profile is not None or profile.exists() or root.exists():
            raise AssertionError(f"Unexpected cleanup outcome: {receipt['cleanup']}")
        receipt["network"] = _network_findings(control, contained, endpoints)
        expected_token = {
            "app_container": 1, "elevated": 0, "integrity_sid": "S-1-16-4096",
            "package_sid": worker.package_sid, "capabilities": 0, "in_job": True,
        }
        if expected_token != contained["token"] or worker.pid != contained["pid"]:
            raise AssertionError(f"Unexpected contained worker token: {contained['token']}")
        child_executable = Path(contained["executable"])
        resource = Path(contained["resource"])
        if (not child_executable.is_relative_to(root) or not resource.is_relative_to(root)
                or contained["resource_read"] != 0 or contained["resource_write"] != 5):
            raise AssertionError("The staged renderer resource failed the read-only check.")
        if any(set(contained["files"][role].values()) != {5} for role in markers):
            raise AssertionError(f"Unexpected user/project Win32 outcomes: {contained['files']}")
        if any(path.with_suffix(".new").exists()
               or path.read_text(encoding="ascii") != "synthetic qualification marker" for path in markers.values()):
            raise AssertionError("Contained worker changed a synthetic fixture.")
        if contained["process_creation"].get("winerror") not in {5, 1816}:
            raise AssertionError(f"Unexpected process creation outcome: {contained['process_creation']}")
        if any(entry["status"] == "FAIL_CONNECTED" for entry in receipt["network"].values()):
            raise AssertionError("The contained worker connected to a controlled endpoint.")
    receipt["corpus"] = _check_corpus(args.corpus)


def _non_loopback(value):
    try:
        hostname, port = value.split(":")
        address = ipaddress.IPv4Address(hostname)
        port = int(port)
    except (TypeError, ValueError) as error:
        raise argparse.ArgumentTypeError("Supply private IPv4 address and port.") from error
    if not any(address in network for network in PRIVATE_RANGES) or not 1024 <= port <= 65535:
        raise argparse.ArgumentTypeError("Supply a controlled RFC 1918 address and unprivileged port.")
    return str(address), port


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    task = parser.add_mutually_exclusive_group(required=True)
    task.add_argument("--corpus", type=Path)
    task.add_argument("--correlate", type=Path, help="Probe receipt awaiting WFP attribution.")
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--require-standard-user", action="store_true")
    parser.add_argument("--non-loopback", type=_non_loopback, metavar="PRIVATE_IPV4:PORT")
    parser.add_argument("--wfp-evidence", type=Path, help="Raw netsh WFP XML from the qualification guest.")
    args = parser.parse_args()
    if os.name != "nt":
        parser.error("Windows is required.")
    if bool(args.correlate) != bool(args.wfp_evidence):
        parser.error("--correlate and --wfp-evidence must be supplied together.")
    receipt = {}
    try:
        if args.correlate:
            receipt.update(json.loads(args.correlate.read_text(encoding="utf-8")))
            _attribute_wfp(receipt, args.wfp_evidence)
        else:
            _probe(args, receipt)
    except Exception as error:
        receipt["error"] = f"{type(error).__name__}: {error}"
        raise
    finally:
        with args.report.open("x", encoding="utf-8") as report:
            json.dump(receipt, report, ensure_ascii=True, indent=2)
            report.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

