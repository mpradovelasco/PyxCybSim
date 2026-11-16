"""Compile the reviewed owned verifier and collect OPC facts, never admit inputs.

The fixed OS .NET compiler builds only our reviewed C# source. The VSIX is read
as data; no acquired program, MSI, CAB, DLL or certificate is installed/executed.
The native verifier can retrieve public CA revocation/AIA data using Windows
chain APIs; unknown/offline revocation is reported as failure, never ignored.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys
import time
from urllib.parse import unquote
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from tools.agent._common import AgentToolError, make_log_path, run_monitored

SOURCE = Path(__file__).with_suffix(".cs")
FRAMEWORK_RELATIVE = "Microsoft.NET/Framework64/v4.0.30319"
REFERENCE_NAMES = ("mscorlib.dll", "System.dll", "System.Core.dll", "System.Xml.dll", "System.Security.dll")
MAX_PACKAGE_BYTES = 256 * 1024**2
MICROSOFT_ROOT_2010_SHA256 = "df545bf919a2439c36983b54cdfc903dfa4f37d3996d8d84b4c31eec6f3c163e"
ROOT_PIN_PRIMARY = "https://www.microsoft.com/pkiops/docs/Content/seals/Microsoft%20TRP%20WTNS%20Independent%20Accountant%27s%20Opinion%20Report%20and%20Management%20Assertion%20July%202025.pdf"
CODE_SIGNING = "1.3.6.1.5.5.7.3.3"
TIME_STAMPING = "1.3.6.1.5.5.7.3.8"
XMLDSIG_PROFILE = {
    "signature_method": "http://www.w3.org/2001/04/xmldsig-more#rsa-sha256",
    "digest_method": "http://www.w3.org/2001/04/xmlenc#sha256",
    "canonicalization": "http://www.w3.org/TR/2001/REC-xml-c14n-20010315",
}
EXPECTED_PACKAGE_IDS = frozenset((
    "Microsoft.Build", "Microsoft.Build.Dependencies", "Microsoft.VC.14.44.17.14.CRT.Headers.base",
    "Microsoft.VC.14.44.17.14.CRT.x64.Desktop.base", "Microsoft.VC.14.44.17.14.CRT.x64.Store.base",
    "Microsoft.VC.14.44.17.14.CRT.x86.Desktop.base", "Microsoft.VC.14.44.17.14.CRT.x86.Store.base",
    "Microsoft.VC.14.44.17.14.Props", "Microsoft.VC.14.44.17.14.Props.x64", "Microsoft.VC.14.44.17.14.Props.x86",
    "Microsoft.VC.14.44.17.14.Tools.Core.Props", "Microsoft.VC.14.44.17.14.Tools.HostX64.TargetX64.base",
    "Microsoft.VC.14.44.17.14.Tools.HostX64.TargetX86.base", "Microsoft.VisualCpp.DIA.SDK",
    "Microsoft.VisualCpp.Tools.Core.x86", "Microsoft.VisualStudio.VC.DevCmd", "Microsoft.VisualStudio.VC.MSBuild.v170.Base",
    "Microsoft.VisualStudio.VC.MSBuild.v170.Base.Resources", "Microsoft.VisualStudio.VC.MSBuild.v170.X64",
    "Microsoft.VisualStudio.VC.MSBuild.v170.X64.v143", "Microsoft.VisualStudio.VC.MSBuild.v170.X86",
    "Microsoft.VisualStudio.VC.MSBuild.v170.x86.v143", "Microsoft.VisualStudio.VC.vcvars",
    "Microsoft.VisualStudio.VsDevCmd.Core.DotNet", "Microsoft.VisualStudio.VsDevCmd.Core.WinSdk",
    "Microsoft.VisualStudio.VsDevCmd.Ext.NetFxSdk",
))


def unique_json_object(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key.")
        result[key] = value
    return result


def identity(path: Path) -> dict:
    before = path.stat()
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)
    after = path.stat()
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise AgentToolError("Input changed while hashing.")
    return {"bytes": after.st_size, "sha256": digest.hexdigest()}


def checked_path(path: Path) -> Path:
    absolute = Path(os.path.abspath(path))
    current = Path(absolute.anchor)
    for part in absolute.parts[1:]:
        current /= part
        info = current.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise AgentToolError("Input ancestors must not contain reparse points.")
    return absolute


def checked_file(path: Path) -> Path:
    absolute = checked_path(path)
    if not absolute.is_file():
        raise AgentToolError("A regular input file is required.")
    return absolute


def inspect_archive(path: Path) -> dict:
    if path.suffix.lower() != ".vsix" or path.stat().st_size > MAX_PACKAGE_BYTES:
        raise AgentToolError("A bounded VSIX input is required.")
    names: set[str] = set()
    consumed = []
    total = 0
    with ZipFile(path) as archive:
        for entry in archive.infolist():
            name = unquote(entry.filename)
            parts = PurePosixPath(name).parts
            if name.startswith("/") or "\\" in name or ":" in name or any(part in ("..", ".") for part in parts):
                raise AgentToolError("Unsafe OPC part name.")
            if name.casefold() in names:
                raise AgentToolError("OPC part names must be unique after URI decoding.")
            names.add(name.casefold())
            if entry.flag_bits & 1 or stat.S_IFMT(entry.external_attr >> 16) not in (0, stat.S_IFREG, stat.S_IFDIR):
                raise AgentToolError("Encrypted or nonregular OPC input.")
            total += entry.file_size
            if len(names) > 10000 or total > 1024**3:
                raise AgentToolError("OPC package exceeds inspection bounds.")
            if name.startswith("Contents/") and not entry.is_dir():
                consumed.append({"zip_entry": entry.filename, "decoded_relative": name, "bytes": entry.file_size})
        manifests = [entry for entry in archive.infolist() if entry.filename == "manifest.json"]
        if len(manifests) != 1 or manifests[0].file_size > 4 * 1024**2:
            raise AgentToolError("One bounded package identity manifest is required.")
        manifest_bytes = archive.read(manifests[0])
        manifest = json.loads(manifest_bytes.decode("utf-8-sig"), object_pairs_hook=unique_json_object)
        if type(manifest) is not dict:
            raise AgentToolError("The package identity manifest must be an object.")
    if not consumed or "manifest.json" not in names:
        raise AgentToolError("The expected payload/identity parts are missing.")
    return {"entry_count": len(names), "uncompressed_bytes": total, "consumable_parts": consumed,
            "manifest": {"sha256": hashlib.sha256(manifest_bytes).hexdigest(), "bytes": len(manifest_bytes),
                         "id": manifest.get("id"), "version": manifest.get("version"), "type": manifest.get("type")}}


def validate_review(csharp_sha256: str, wrapper_sha256: str) -> dict:
    expected = {"csharp": (SOURCE, csharp_sha256), "wrapper": (Path(__file__), wrapper_sha256)}
    records = {}
    for name, (path, digest) in expected.items():
        if not re.fullmatch(r"[a-f0-9]{64}", digest) or identity(path)["sha256"] != digest:
            raise AgentToolError("Reviewed verifier source identity differs; do not compile or run.")
        records[name] = identity(path)
    return records


def compile_command(compiler: Path, source: Path, executable: Path, references: list[Path]) -> list[str]:
    return [str(compiler), "/noconfig", "/nostdlib+", "/nologo", "/target:exe", "/platform:x64",
            "/langversion:5", "/optimize+", "/warnaserror+", "/out:" + str(executable),
            *["/reference:" + str(path) for path in references], str(source)]


def validate_facts(facts: dict, expected_sha256: str) -> None:
    if not isinstance(facts, dict) or facts.get("facts_only") is not True or facts.get("admission_performed") is not False:
        raise AgentToolError("Native result must remain facts-only with no admission.")
    if facts.get("strict_criteria_satisfied") is not False:
        raise AgentToolError("Unadjudicated root/policy criteria cannot qualify an input.")
    if "error_type" not in facts and facts.get("input_sha256") != expected_sha256:
        raise AgentToolError("Native observation refers to different input bytes.")


def parse_native_facts(log_text: str) -> dict:
    records = []
    for line in log_text.splitlines():
        if not line.startswith("{"):
            continue
        try:
            record = json.loads(line)
        except ValueError:
            continue
        if isinstance(record, dict) and record.get("facts_only") is True:
            records.append(record)
    if len(records) != 1:
        raise AgentToolError("Expected one owned native facts record.")
    return records[0]


def compare_consumed_parts(facts: dict, archive: dict) -> None:
    if "error_type" in facts:
        return
    expected = {item["decoded_relative"]: item["bytes"] for item in archive["consumable_parts"]}
    observed = {}
    for part in facts["parts"]:
        name = unquote(part["part_uri"]).removeprefix("/")
        if not name.startswith("Contents/"):
            continue
        if name in observed:
            raise AgentToolError("Native part inventory contains duplicates.")
        observed[name] = part["bytes"]
    if observed != expected:
        raise AgentToolError("Native package parts differ from the complete ZIP payload inventory.")


def _utc(value: str) -> datetime:
    if type(value) is not str:
        raise ValueError("A UTC date string is required.")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.utcoffset() is None:
        raise ValueError("An explicit UTC date is required.")
    return parsed.astimezone(timezone.utc)


def _zero(value: object) -> bool:
    return type(value) is str and re.fullmatch(r"0x[0-9a-f]{8}", value) is not None and int(value, 16) == 0


def _native_chain_ok(chain: dict, usage: str, at: datetime, *, ca: bool) -> bool:
    base = chain["base_policy"]
    return all((chain["api_returned_true"] is True, _zero(chain["trust_error"]),
                base["api_returned_true"] is True, _zero(base["dw_error"]),
                type(base["policy_flags"]) is int and base["policy_flags"] == 0,
                type(chain["ignore_flags"]) is int and chain["ignore_flags"] == 0,
                chain["chain_flags"] == "0x48000100", chain["automatic_root_update_disabled"] is True,
                chain["requested_usage_oid"] == usage, chain["certificate_is_ca"] is ca,
                chain["revocation_information_must_be_current"] is True,
                _utc(chain["verification_time_utc"]) == at, _utc(chain["revocation_evaluation_time_utc"]) == at,
                chain["root_der_sha256"] == MICROSOFT_ROOT_2010_SHA256))


def _native_revocation_ok(record: dict, subject: str, issuer: str, at: datetime) -> bool:
    return all((record["api_returned_true"] is True, _zero(record["dw_error"]),
                type(record["context_count"]) is int and record["context_count"] == 1,
                record["leaf_der_sha256"] == subject, record["issuer_der_sha256"] == issuer,
                _utc(record["evaluation_time_utc"]) == at, _utc(record["freshness_current_time_utc"]) == at,
                record["revocation_flags"] == "0x00000004", record["url_timeout_ms"] == 15000,
                record["ocsp_chain_flags"] == "0x48000100", record["automatic_root_update_disabled"] is True,
                type(record["ignore_flags"]) is int and record["ignore_flags"] == 0))


def evaluate_policy(facts: dict, archive: dict, expected_sha256: str, expected_id: str,
                    expected_version: str, *, now: datetime | None = None) -> dict:
    """Evaluate fresh owned-run facts; never a CLI for accepting receipt JSON."""
    checks: dict[str, bool] = {}
    try:
        validate_facts(facts, expected_sha256)
        compare_consumed_parts(facts, archive)
        checks["owned_input_identity"] = facts["input_sha256"] == expected_sha256
        checks["opc_signature"] = facts["opc_signature_valid"] is True and facts["opc_verify_result"] == "Success"
        checks["xmldsig_algorithms"] = facts["xmldsig_profile"] == XMLDSIG_PROFILE
        checks["all_payload_parts_signed"] = facts["all_consumable_parts_signed"] is True and all(part["signed_part"] is True for part in facts["parts"])
        checks["identity_part_signed"] = facts["manifest_identity_part_signed"] is True
        manifest_part = [part for part in facts["parts"] if part["part_uri"] == "/manifest.json"]
        manifest = archive["manifest"]
        checks["signed_manifest_bytes"] = len(manifest_part) == 1 and manifest_part[0]["sha256"] == manifest["sha256"] and manifest_part[0]["bytes"] == manifest["bytes"]
        checks["expected_signed_package_identity"] = bool(expected_id and expected_version) and manifest["id"] == expected_id and manifest["version"] == expected_version and manifest["type"] == "Vsix"
        checks["relationships"] = facts["all_consumable_relationships_covered"] is True and all(rel["covered"] is True and rel["internal"] is True for rel in facts["relationships"])
        publisher, timestamp = facts["publisher"], facts["timestamp"]
        tsa = timestamp["tsa"]
        checks["publisher_identity_eku"] = publisher["subject_cn"] == "Microsoft Corporation" and publisher["subject_o"] == "Microsoft Corporation" and publisher["required_eku_present"] is True and CODE_SIGNING in publisher["eku"]
        checks["tsa_identity_eku"] = tsa["subject_cn"] == "Microsoft Time-Stamp Service" and tsa["subject_o"] == "Microsoft Corporation" and tsa["eku"] == [TIME_STAMPING] and tsa["eku_critical"] is True and tsa["tsa_eku_exclusive_and_critical"] is True
        checks["rfc3161_signature_imprint"] = timestamp["api_signature_and_imprint_valid"] is True and type(timestamp["timestamp_version"]) is int and timestamp["timestamp_version"] == 1 and timestamp["hash_oid"] == "2.16.840.1.101.3.4.2.1"
        gen_time, current = _utc(timestamp["authenticated_time_utc"]), _utc(timestamp["current_chain_evaluation_time_utc"])
        evaluated_now = now or datetime.now(timezone.utc)
        checks["authenticated_time"] = timestamp["not_in_future"] is True and gen_time <= current <= evaluated_now and (evaluated_now - current).total_seconds() <= 180
        for role, certificate in (("publisher", publisher), ("tsa", tsa)):
            checks[role + "_leaf_time"] = timestamp[role + "_leaf_valid_at_timestamp"] is True and _utc(certificate["not_before_utc"]) <= gen_time <= _utc(certificate["not_after_utc"])
            usage = CODE_SIGNING if role == "publisher" else TIME_STAMPING
            historical = timestamp[role + "_chain"]
            current_root = historical["current_root_chain"]
            checks[role + "_historical_chain"] = _native_chain_ok(historical, usage, gen_time, ca=False)
            checks[role + "_current_root_chain"] = _native_chain_ok(current_root, usage, current, ca=True)
            historical_path = [part["der_sha256"] for part in historical["first_chain_elements"]]
            root_path = [part["der_sha256"] for part in current_root["first_chain_elements"]]
            checks[role + "_same_pinned_path"] = len(historical_path) >= 2 and historical_path[0] == certificate["der_sha256"] and historical_path[-1] == MICROSOFT_ROOT_2010_SHA256 and root_path == [historical_path[-1]]
            revocations = historical["current_path_revocations"]
            checks[role + "_current_path_revocations"] = type(revocations) is list and len(historical_path) >= 2 and len(revocations) == len(historical_path) - 1 and all(
                _native_revocation_ok(record, historical_path[index], historical_path[index + 1], current)
                for index, record in enumerate(revocations))
            checks[role + "_current_leaf_revocation"] = bool(revocations) and historical["current_leaf_revocation"] == revocations[0]
        # The token's policy OID is authenticated data. This policy does not
        # invent an external numeric allowlist or claim a CPS/service level.
        checks["authenticated_tsa_policy_identifier"] = type(timestamp["policy_oid"]) is str and re.fullmatch(r"[0-2](?:\.[0-9]+)+", timestamp["policy_oid"]) is not None
    except (KeyError, TypeError, ValueError, AgentToolError):
        checks["complete_consistent_facts"] = False
    return {"checks_satisfied": bool(checks) and all(checks.values()), "checks": checks,
            "root_der_sha256": MICROSOFT_ROOT_2010_SHA256, "root_pin_primary": ROOT_PIN_PRIMARY,
            "root_pin_primary_location": "July 2025, page 5, row 3; independent Microsoft PKI",
            "tsa_policy_oid_semantics": "Authenticated token value; not an anchor, request-policy match or service-level assertion",
            "algorithm_scope": "XMLDSig profile and RFC3161 message imprint; no separate CMS algorithm claim",
            "historical_trust_contract": "Complete path at genTime, current OS-trusted pinned root, current revocation of every non-root; CA-now validity is observation only",
            "authenticode_policies": "Observations only; OPC certificate policy uses BASE and RequestedUsage",
            "admission_performed": False}


def stage_native_input(source: Path, destination: Path, expected: dict) -> dict:
    """Create one bounded byte-identical input under the owned output root."""
    source = checked_file(source)
    destination = Path(os.path.abspath(destination))
    if destination.name != "input.vsix" or not destination.is_relative_to((ROOT / "dist").resolve()) or not checked_path(destination.parent).is_dir():
        raise AgentToolError("The native input copy requires the owned output directory.")
    if len(str(destination)) >= 260:
        raise AgentToolError("The owned native input path still exceeds the normal .NET path bound.")
    if not 0 < expected["bytes"] <= MAX_PACKAGE_BYTES or identity(source) != expected:
        raise AgentToolError("Original input identity changed before copying.")
    copied = 0
    with source.open("rb") as original, destination.open("xb") as target:
        while chunk := original.read(1024 * 1024):
            copied += len(chunk)
            if copied > expected["bytes"]:
                raise AgentToolError("Original input grew during the bounded copy.")
            target.write(chunk)
    observed = identity(destination)
    if copied != expected["bytes"] or observed != expected or identity(source) != expected:
        raise AgentToolError("Original and copied input identities must remain identical.")
    return {**observed, "relative_path": destination.relative_to(ROOT).as_posix()}


def execute(package: Path, output: Path, csharp_sha256: str, wrapper_sha256: str, timeout: int,
            expected_package_sha256: str, expected_id: str = "", expected_version: str = "") -> dict:
    reviewed = validate_review(csharp_sha256, wrapper_sha256)
    package = checked_file(package)
    if package.suffix.lower() != ".vsix" or package.stat().st_size > MAX_PACKAGE_BYTES:
        raise AgentToolError("A bounded VSIX input is required.")
    package_before = identity(package)
    # This pin scopes the requested observation; it is not vendor authenticity.
    if not re.fullmatch(r"[a-f0-9]{64}", expected_package_sha256) or package_before["sha256"] != expected_package_sha256:
        raise AgentToolError("Requested observation package identity differs.")
    archive = inspect_archive(package)
    if os.name != "nt" or sys.maxsize <= 2**32:
        raise AgentToolError("The inspected Windows x64 OS .NET compiler is required.")
    output = Path(os.path.abspath(output))
    if not output.is_relative_to((ROOT / "dist").resolve()) or output.exists():
        raise AgentToolError("Use a fresh worktree dist output directory.")
    if not checked_path(output.parent).is_dir():
        raise AgentToolError("Output parent must be an existing owned directory.")
    framework = Path(os.environ["SystemRoot"]) / FRAMEWORK_RELATIVE
    compiler = checked_file(framework / "csc.exe")
    references = [checked_file(framework / name) for name in REFERENCE_NAMES]
    references.append(checked_file(framework / "WPF/WindowsBase.dll"))
    tools = {path.name: identity(path) for path in [compiler, *references]}
    output.mkdir(parents=True, exist_ok=False)
    temporary = output / "temp"
    temporary.mkdir()
    source = output / "reviewed-verifier.cs"
    source.write_bytes(SOURCE.read_bytes())
    if identity(source) != reviewed["csharp"]:
        raise AgentToolError("Source changed before compilation.")
    (output / "reviewed-wrapper.py").write_bytes(Path(__file__).read_bytes())
    with (output / "REQUEST.json").open("x", encoding="utf-8") as stream:
        stream.write(json.dumps({"reviewed_sources": reviewed, "os_tools": tools, "input": package_before,
                                 "archive": archive, "expected_id": expected_id, "expected_version": expected_version,
                                 "admission_performed": False}, indent=2) + "\n")
    native_input = output / "input.vsix"
    native_copy = stage_native_input(package, native_input, package_before)
    with (output / "INPUT-COPY.json").open("x", encoding="utf-8") as stream:
        stream.write(json.dumps({"original_before_and_after_copy": package_before, "copy": native_copy}, indent=2) + "\n")
    executable = output / "verify_msvc_opc.exe"
    environment = {key: os.environ[key] for key in ("SystemRoot", "WINDIR", "COMSPEC") if key in os.environ}
    environment.update(TEMP=str(temporary), TMP=str(temporary), PATH=str(Path(os.environ["SystemRoot"]) / "System32"))
    commands = []
    for role, command, limit in (("compile", compile_command(compiler, source, executable, references), 60),
                                  ("inspect", [str(executable), str(native_input)], timeout)):
        log_key = hashlib.sha256(str(output.relative_to(ROOT)).encode()).hexdigest()[:12]
        log = make_log_path(ROOT, label="msvc_opc_" + log_key + "_" + role)
        result = run_monitored(command, cwd=ROOT, env=environment, log_path=log, review_after=60, hard_timeout=limit)
        commands.append({"role": role, "exit_code": result.returncode, "log": log.relative_to(ROOT).as_posix(),
                         "argv": [str(item) for item in command]})
        if role == "compile" and result.returncode:
            receipt = {"facts_only": True, "admission_performed": False, "strict_criteria_satisfied": False,
                       "reviewed_sources": reviewed, "os_tools": tools, "commands": commands, "compile_failed": True}
            (output / "OBSERVATION.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
            raise AgentToolError("Owned verifier compilation failed; receipt retained.")
    # _common's durable log includes wrapper headers/footers. Only the owned
    # verifier's one-line JSON result is parsed; no raw exception is exported.
    log_text = (ROOT / commands[-1]["log"]).read_text(encoding="utf-8", errors="replace")
    facts = parse_native_facts(log_text)
    validate_facts(facts, package_before["sha256"])
    compare_consumed_parts(facts, archive)
    if identity(package) != package_before or identity(native_input) != package_before or identity(SOURCE) != reviewed["csharp"] or identity(Path(__file__)) != reviewed["wrapper"]:
        raise AgentToolError("Input or reviewed source changed during inspection.")
    if {path.name: identity(path) for path in [compiler, *references]} != tools:
        raise AgentToolError("OS compiler or referenced assembly changed during inspection.")
    policy = evaluate_policy(facts, archive, package_before["sha256"], expected_id, expected_version)
    receipt = {"facts_only": True, "admission_performed": False, "strict_criteria_satisfied": policy["checks_satisfied"],
               "reviewed_sources": reviewed, "os_tools": tools, "owned_executable": identity(executable),
               "input": package_before, "archive": archive, "commands": commands, "native_facts": facts,
               "native_input_copy": {**native_copy, "original_and_copy_rechecked_after_run": True},
               "catalog_repin_performed": False, "policy": policy}
    (output / "OBSERVATION.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    return receipt


def load_batch_plan(path: Path, reviewed_sha256: str) -> tuple[Path, dict, tuple[dict, ...]]:
    source = checked_file(path)
    if source.stat().st_size > 4 * 1024**2:
        raise AgentToolError("A bounded batch plan is required.")
    observed = identity(source)
    if not re.fullmatch(r"[a-f0-9]{64}", reviewed_sha256) or observed["sha256"] != reviewed_sha256:
        raise AgentToolError("Reviewed batch plan identity differs; do not parse or run.")
    raw = source.read_bytes()
    if hashlib.sha256(raw).hexdigest() != reviewed_sha256:
        raise AgentToolError("Batch plan changed before parsing.")
    plan = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_json_object)
    if type(plan) is not dict or plan.get("schema") != "pyxcybsim.msvc-layout-plan.v1":
        raise AgentToolError("The reviewed package plan schema is required.")
    packages = plan.get("packages")
    if type(packages) is not list or len(packages) != 26:
        raise AgentToolError("Exactly 26 observed package roles are required.")
    result, seen_ids, seen_paths = [], set(), set()
    for record in packages:
        if type(record) is not dict or set(record) != {"package", "bytes", "sha256"}:
            raise AgentToolError("A complete observed package identity is required.")
        name = record["package"]
        if type(name) is not str or len(name) > 512 or re.fullmatch(r"[A-Za-z0-9_.=,-]+/payload\.vsix", name) is None:
            raise AgentToolError("An ordinary relative package path is required.")
        fields = name.split("/")[0].split(",")
        versions = [field.removeprefix("version=") for field in fields[1:] if field.startswith("version=")]
        if fields[0] not in EXPECTED_PACKAGE_IDS or fields[0] in seen_ids or name.casefold() in seen_paths or len(versions) != 1 or re.fullmatch(r"[0-9]+(?:\.[0-9]+)+", versions[0]) is None:
            raise AgentToolError("The observed package role/version is ambiguous.")
        if type(record["bytes"]) is not int or not 0 < record["bytes"] <= MAX_PACKAGE_BYTES or type(record["sha256"]) is not str or re.fullmatch(r"[a-f0-9]{64}", record["sha256"]) is None:
            raise AgentToolError("A bounded exact observed package identity is required.")
        seen_ids.add(fields[0]); seen_paths.add(name.casefold())
        result.append({**record, "id": fields[0], "version": versions[0]})
    if seen_ids != EXPECTED_PACKAGE_IDS or identity(source) != observed:
        raise AgentToolError("The reviewed scope or batch plan source changed.")
    # Revisit the expired-leaf Headers case first under the completed policy.
    result.sort(key=lambda item: (item["id"] != "Microsoft.VC.14.44.17.14.CRT.Headers.base", item["package"]))
    return source, observed, tuple(result)


def execute_batch(layout: Path, output: Path, csharp_sha256: str, wrapper_sha256: str,
                  timeout: int, global_timeout: int, reviewed_plan_sha256: str, plan_path: Path) -> dict:
    validate_review(csharp_sha256, wrapper_sha256)
    if not 30 <= timeout <= 60 or not 180 <= global_timeout <= 1200:
        raise AgentToolError("Batch native/global time budgets must remain bounded.")
    plan_source, plan_identity, packages = load_batch_plan(plan_path, reviewed_plan_sha256)
    layout = checked_path(layout)
    output = Path(os.path.abspath(output))
    if not output.is_relative_to((ROOT / "dist").resolve()) or output.exists() or not checked_path(output.parent).is_dir():
        raise AgentToolError("Use a fresh owned batch directory.")
    deadline = time.monotonic() + global_timeout
    output.mkdir(exist_ok=False)
    ledger = output / "PROGRESS.jsonl"
    ledger.touch(exist_ok=False)
    results = []
    stop_reason = None
    for index, record in enumerate(packages):
        name = record["package"]
        if deadline - time.monotonic() < timeout + 75:
            stop_reason = "GLOBAL_DEADLINE_MARGIN"
            break
        if identity(plan_source) != plan_identity:
            stop_reason = "PLAN_SOURCE_CHANGED"
            break
        try:
            package = checked_file(layout / name)
            if package.stat().st_size > MAX_PACKAGE_BYTES:
                raise AgentToolError("A bounded VSIX input is required.")
            package_identity = identity(package)
            if package_identity != {"bytes": record["bytes"], "sha256": record["sha256"]}:
                raise AgentToolError("Package bytes differ from the reviewed observation scope.")
            receipt = execute(package, output / ("package-" + str(index).zfill(3)), csharp_sha256,
                              wrapper_sha256, timeout, package_identity["sha256"], record["id"], record["version"])
            passed = receipt["strict_criteria_satisfied"] is True and receipt["commands"][-1]["exit_code"] == 0
            result = {"index": index, "package": name, "input": package_identity, "policy_checks_satisfied": passed,
                      "observation_relative": "package-" + str(index).zfill(3) + "/OBSERVATION.json",
                      "observation": identity(output / ("package-" + str(index).zfill(3)) / "OBSERVATION.json")}
        except (AgentToolError, OSError, ValueError) as error:
            result = {"index": index, "package": name, "policy_checks_satisfied": False, "error_type": type(error).__name__}
            passed = False
        results.append(result)
        with ledger.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(result) + "\n")
        print(json.dumps({"batch_completed": len(results), "batch_total": 26, "last_policy_checks_satisfied": passed}), flush=True)
        if not passed:
            stop_reason = "PACKAGE_CHECK_FAILED"
            break
    if identity(plan_source) != plan_identity:
        stop_reason = "PLAN_SOURCE_CHANGED"
    try:
        validate_review(csharp_sha256, wrapper_sha256)
    except AgentToolError:
        stop_reason = "VERIFIER_SOURCE_CHANGED"
    summary = {"admission_performed": False, "catalog_repin_performed": False, "packages_expected": 26,
               "packages_completed": len(results), "all_policy_checks_satisfied": stop_reason is None and len(results) == 26 and all(result["policy_checks_satisfied"] is True for result in results),
               "stop_reason": stop_reason, "plan_source": plan_identity, "global_timeout_seconds": global_timeout,
               "native_timeout_per_package_seconds": timeout, "results": results}
    with (output / "BATCH.json").open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(summary, indent=2) + "\n")
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--package", type=Path)
    modes.add_argument("--batch-layout", type=Path)
    parser.add_argument("--package-sha256", help="Scope the observation to these bytes; this is not an authenticity attestation.")
    parser.add_argument("--expected-id", default="")
    parser.add_argument("--expected-version", default="")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--reviewed-csharp-sha256", required=True)
    parser.add_argument("--reviewed-wrapper-sha256", required=True)
    parser.add_argument("--reviewed-plan-sha256", help="Required batch JSON hash, checked before parsing it.")
    parser.add_argument("--batch-plan", type=Path, help="Reviewed observed package JSON; never an admission authority.")
    parser.add_argument("--timeout", type=int, default=180, choices=range(30, 301))
    parser.add_argument("--global-timeout", type=int, default=1200, choices=range(180, 1201))
    args = parser.parse_args(argv)
    try:
        if args.batch_layout:
            if not args.reviewed_plan_sha256 or not args.batch_plan:
                raise AgentToolError("A reviewed batch plan source hash is required.")
            batch = execute_batch(args.batch_layout, args.out, args.reviewed_csharp_sha256, args.reviewed_wrapper_sha256,
                                  args.timeout, args.global_timeout, args.reviewed_plan_sha256, args.batch_plan)
            return 0 if batch["all_policy_checks_satisfied"] is True else 2
        if not args.package_sha256:
            raise AgentToolError("The requested observation package hash is required.")
        receipt = execute(args.package, args.out, args.reviewed_csharp_sha256, args.reviewed_wrapper_sha256, args.timeout,
                          args.package_sha256, args.expected_id, args.expected_version)
        print(json.dumps({"facts_only": True, "admission_performed": False, "strict_criteria_satisfied": receipt["strict_criteria_satisfied"],
                          "policy_checks_satisfied": receipt["strict_criteria_satisfied"], "observation": str(args.out / "OBSERVATION.json")}))
        return 0 if receipt["commands"][-1]["exit_code"] == 0 else 2
    except (AgentToolError, OSError, ValueError) as error:
        print(json.dumps({"facts_only": True, "admission_performed": False, "strict_criteria_satisfied": False,
                          "error_type": type(error).__name__}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
