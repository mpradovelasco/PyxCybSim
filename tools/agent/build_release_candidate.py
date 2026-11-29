"""Prepare local D1/D2 release candidates from a clean, committed Windows checkout."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import struct
import subprocess
import sys
import tempfile
import tomllib
from contextlib import contextmanager
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from tools.agent._common import AgentToolError, make_log_path, run_logged  # noqa: E402

CANDIDATE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}")
INSTALLER = Path("packaging/pyxcybsim_workbench.iss")


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, capture_output=True, text=True, check=True, timeout=30,
    ).stdout.strip()


def source_identity() -> dict[str, str]:
    return {
        "revision": git("rev-parse", "HEAD"),
        "branch": git("branch", "--show-current"),
        "status": git("status", "--porcelain", "--untracked-files=all"),
    }


def validate_name(parser: argparse.ArgumentParser, name: str) -> None:
    reserved = re.fullmatch(r"CON|PRN|AUX|NUL|COM[0-9]|LPT[0-9]", name.split(".")[0], re.I)
    if not CANDIDATE_NAME.fullmatch(name) or name.endswith(".") or reserved:
        parser.error("--candidate must be a valid, short Windows filename stem")


def extract_frozen(archive: Path, expected: str, staging: Path) -> Path:
    """Validate identity and Windows path layout before extracting the frozen ZIP."""
    with archive.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
            raise AgentToolError("D1 archive does not match the freezer receipt")
        stream.seek(0)
        with ZipFile(stream) as payload:
            roots = set()
            names = set()
            for entry in payload.infolist():
                name = entry.filename
                parts = PurePosixPath(name).parts
                literal_parts = name.rstrip("/").split("/")
                if (
                    not parts or tuple(literal_parts) != parts or "\\" in name or ":" in name
                    or any(
                        part in {".", ".."} or part.endswith((" ", "."))
                        or re.fullmatch(r"CON|PRN|AUX|NUL|COM[0-9]|LPT[0-9]", part.split(".")[0], re.I)
                        or re.search(r'[<>"|?*\x00-\x1f]', part)
                        for part in parts
                    )
                    or (len(parts) < 2 and not entry.is_dir())
                ):
                    raise AgentToolError(f"Unsafe D1 archive member: {name!r}")
                key = "/".join(parts).casefold()
                if key in names:
                    raise AgentToolError(f"Conflicting D1 archive member: {name!r}")
                names.add(key)
                roots.add(parts[0])
            if len(roots) != 1:
                raise AgentToolError("D1 archive must contain exactly one payload directory")
            staging.mkdir()
            payload.extractall(staging)
    return staging / roots.pop()


def artifact(path: Path) -> dict[str, str | int]:
    return {"file": path.name, "bytes": path.stat().st_size, "sha256": sha256(path)}


class Candidate:
    def __init__(self, name: str, output: Path, source: dict[str, str]) -> None:
        self.name = name
        self.output = output
        self.receipt = {
            "candidate": name, "source": source, "steps": [], "artifacts": {},
            "result": "INCOMPLETE",
        }

    def save(self) -> None:
        target = self.output / "release-candidate.json"
        temporary = target.with_suffix(".tmp")
        temporary.write_text(json.dumps(self.receipt, indent=2) + "\n", encoding="utf-8")
        temporary.replace(target)

    def step(
        self, label: str, command: list[str | Path], timeout: int, *,
        cwd: Path = ROOT, env: dict[str, str] | None = None, required: bool = True,
    ) -> int:
        log_path = make_log_path(ROOT, label=f"release_{self.name}_{label}")
        print(f"[release] {label} | log: {log_path}", flush=True)
        result = run_logged(command, cwd=cwd, log_path=log_path, timeout=timeout, env=env)
        self.receipt["steps"].append({
            "name": label, "command": list(result.cmd), "exit_code": result.returncode,
            "log": log_path.relative_to(ROOT).as_posix(),
        })
        self.save()
        if required and result.returncode:
            raise AgentToolError(f"{label}: exit {result.returncode}. See {log_path}")
        return result.returncode

    def finish(self) -> None:
        self.save()
        lines = [
            f"# {self.name}", "", f"Revisión: `{self.receipt['source']['revision']}`",
            f"Resultado automatizado: **{self.receipt['result']}**", "",
        ]
        for record in self.receipt["artifacts"].values():
            lines.append(f"- `{record['file']}` — SHA-256 `{record['sha256']}`")
        lines.extend(["", "## Comprobaciones ejecutadas", ""])
        for step in self.receipt["steps"]:
            lines.append(f"- {step['name']} — salida {step['exit_code']}, `{step['log']}`")
        if "error" in self.receipt:
            lines.extend(["", f"Detalle: {self.receipt['error']}"])
        lines.extend([
            "", "## Calificación pendiente de evidencia independiente", "",
        ])
        if self.receipt.get("forms") != ["D1"]:
            lines.extend(["- Instalación, equivalencia instalada, acceso desde Inicio, actualización y",
                          "  desinstalación de D2 en host limpio."])
        lines.extend([
            "- Comprobación completa de D1 en host limpio.",
            "- Rutas de proveedor real, licencias y avisos, contención y mantenimiento de",
            "  binarios nativos, y aceptación del autor para este candidato.",
            "- Los hashes identifican los artefactos generados en esta ejecución.",
            "  La identidad binaria entre builds independientes requiere una comparación.",
            "",
        ])
        (self.output / "qualification.md").write_text("\n".join(lines), encoding="utf-8")


def check_build_environment(prefix: Path) -> None:
    if sys.platform != "win32" or sys.version_info[:2] != (3, 12) or struct.calcsize("P") != 8:
        raise AgentToolError("The D1 build requires a Windows x64 Python 3.12 build environment")
    metadata = prefix / "conda-meta"
    for name in ("pyfmi", "assimulo"):
        if not any(metadata.glob(f"{name}-*.json")):
            raise AgentToolError(f"Missing {name} build metadata in {metadata}")


@contextmanager
def short_compiler_input(candidate: Candidate, payload: Path, *, stage: str = "inno"):
    """Expose the verified payload at a short path for Inno."""
    import ctypes

    windows = Path(os.environ.get("SYSTEMROOT", r"C:\Windows"))
    subst = windows / "System32" / "subst.exe"
    occupied = ctypes.windll.kernel32.GetLogicalDrives()
    if not occupied:
        raise AgentToolError("Could not inspect Windows drive assignments")
    drive = next(
        (f"{chr(65 + index)}:" for index in range(25, 3, -1) if not occupied & (1 << index)),
        None,
    )
    if drive is None:
        raise AgentToolError(f"{stage} needs one free temporary drive letter")
    alias = Path(drive + "\\")
    marker = "D2-PAYLOAD-PATHS.txt"
    mapped = False
    try:
        candidate.step(f"{stage}_short_input", [subst, drive, payload], 30)
        mapped = os.path.samefile(alias / marker, payload / marker)
        if not mapped:
            raise AgentToolError("The short input path does not resolve to the verified D1 payload")
        yield alias
    finally:
        # The assignment may have succeeded before saving its command receipt.
        if not mapped and (alias / marker).is_file():
            mapped = os.path.samefile(alias / marker, payload / marker)
        if mapped:
            candidate.step(f"{stage}_release_short_input", [subst, drive, "/D"], 30)


def build_candidate(candidate: Candidate, args: argparse.Namespace) -> int:
    output = candidate.output
    build_tree = output / "portable-build"
    receipts = output / "wheels"
    prefix = args.conda_prefix.resolve()
    iscc = None if args.d1_only else args.iscc.resolve()
    python = sys.executable
    if not args.repackage_from:
        check_build_environment(prefix)
    if not args.d1_only:
        iss_snapshot = output / INSTALLER.name
        iss_snapshot.write_bytes((ROOT / INSTALLER).read_bytes())
        candidate.receipt["installer_source_sha256"] = sha256(iss_snapshot)
    compiler = None
    if iscc is not None and iscc.is_file():
        compiler = candidate.step("inno_preflight", [iscc, "/?"], 60, required=False)
        preflight = ROOT / candidate.receipt["steps"][-1]["log"]
        recognized = "Inno Setup 6 Command-Line Compiler" in preflight.read_text(encoding="utf-8")
        candidate.receipt["steps"][-1]["status"] = (
            "PASS (help banner)" if compiler in (0, 1) and recognized else "FAIL"
        )
        compiler = 0 if compiler in (0, 1) and recognized else 1
    candidate.receipt["compiler"] = (
        {"path": str(iscc), "sha256": sha256(iscc)} if compiler == 0 else None
    )
    candidate.step("prompt_projection", [python, "tools/agent/manage_prompt_projection.py", "--check"], 180)
    builder = [
        python, "packaging/build_portable.py", "--out", build_tree, "--cache",
        args.cache.resolve(), "--conda-prefix", prefix, "--wheel-dir", receipts,
    ]
    if args.runtime_lock:
        builder.extend(["--runtime-lock", args.runtime_lock.resolve()])
    if args.math_native:
        builder.extend(["--math-native", args.math_native.resolve()])
    if args.lxml_native:
        builder.extend(["--lxml-native", args.lxml_native.resolve()])
    if args.repackage_from:
        if not args.overlay_policy:
            raise AgentToolError("--repackage-from requires --overlay-policy")
        builder = [python, "tools/agent/repackage_portable.py", "--base-candidate", args.repackage_from.resolve(),
                   "--out", build_tree, "--wheel-dir", receipts, "--cache", args.cache.resolve(),
                   "--policy", args.overlay_policy.resolve()]
        if args.p1_broker:
            builder.extend(["--p1-broker", args.p1_broker.resolve()])
    candidate.step("d1_build", builder, 3600)
    if source_identity() != candidate.receipt["source"]:
        raise AgentToolError("Source changed during the D1 build")

    zip_name = candidate.name + "-portable-win64.zip"
    candidate.step(
        "d1_freeze",
        [python, "tools/agent/freeze_portable_candidate.py", build_tree, output,
         "--archive-name", zip_name], 1800,
    )
    archive = output / zip_name
    expected = (output / "expected_d1_sha256.txt").read_text(encoding="ascii").strip()
    payload = extract_frozen(archive, expected, output / "installer-input")
    manifest = json.loads((output / "portable-manifest.json").read_text(encoding="utf-8"))
    if manifest["source_head"] != candidate.receipt["source"]["revision"] or manifest["source_status"]:
        raise AgentToolError("D1 freezer source receipt does not match the candidate")
    if manifest["sha256"] != expected:
        raise AgentToolError("D1 freezer archive receipts disagree")
    candidate.receipt["artifacts"]["D1"] = artifact(archive)
    verify = [python, "packaging/verify_payload_equivalence.py", archive, expected, payload]
    candidate.step("d1_staging_equivalence", verify, 1800)

    # Keep the input for Inno pristine. The probe must use the embedded interpreter
    # and does not write bytecode. It runs from an unrelated working directory.
    env = dict(os.environ)
    for key in tuple(env):
        if key.upper().startswith(("CONDA", "PYTHON", "QT_", "VIRTUAL_ENV")):
            env.pop(key)
    windows = Path(env.get("SystemRoot", r"C:\Windows"))
    env["PATH"] = os.pathsep.join(str(windows / item) for item in ("System32", ""))
    with tempfile.TemporaryDirectory(prefix="px-") as scratch:
        root = Path(scratch)
        probe = root / "p"
        extract_frozen(archive, expected, root / "s").rename(probe)
        working = root / "cwd"
        working.mkdir()
        probe_verify = [*verify[:-1], probe]
        candidate.step("d1_probe_equivalence", probe_verify, 600)
        smoke = candidate.step(
            "d1_product", [probe / "python" / "python.exe", "-I", "-B", ROOT / "packaging/installed_llm_acceptance.py",
                           "--report", output / "d1-product.json"],
            420, cwd=working, env=env, required=False,
        )
        candidate.step("d1_post_probe_equivalence", probe_verify, 600)
    candidate.step("d1_post_smoke_equivalence", verify, 1800)
    audit = candidate.step(
        "d1_exact_inventory", [python, "tools/agent/license_audit.py", "--portable", payload,
                                "--inventory", output / "shipped-dependencies.json"],
        600, required=False,
    )

    if args.d1_only:
        candidate.receipt["forms"] = ["D1"]
        if source_identity() != candidate.receipt["source"]:
            raise AgentToolError("Source changed while preparing the D1 candidate")
        if smoke or audit:
            raise AgentToolError(f"Candidate retained with open checks: D1 probe={smoke}, inventory={audit}")
        candidate.receipt["result"] = "CANDIDATE BUILT / INDEPENDENT ACCEPTANCE PENDING"
        return 0

    if compiler != 0:
        raise AgentToolError(f"Inno Setup 6 unavailable at {iscc}; D1 artifacts retained")
    if source_identity() != candidate.receipt["source"]:
        raise AgentToolError("Source changed before preparing the D2 installer")
    setup_name = candidate.name + "-installer-win64"
    notice_presentation = output / "installer-notices.txt"
    notice_presentation.write_bytes((payload / "THIRD_PARTY_NOTICES.md").read_bytes())
    candidate.receipt["installer_notice"] = artifact(notice_presentation)
    version = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    candidate.receipt["version"] = version
    with short_compiler_input(candidate, payload) as alias:
        candidate.step(
            "d2_compile", [iscc, f"/DPayloadDir={alias}", f"/DOutDir={output}",
                           f"/DAppVersion={version}", f"/DOutputBase={setup_name}",
                           f"/DThirdPartyNoticesFile={notice_presentation}", iss_snapshot],
            3600,
        )
        candidate.receipt["artifacts"]["D2"] = artifact(output / (setup_name + ".exe"))
        if args.upgrade_fixture_version:
            fixture = candidate.name + "-upgrade-fixture-win64"
            candidate.step(
                "d2_upgrade_fixture",
                [iscc, f"/DPayloadDir={alias}", f"/DOutDir={output}",
                 f"/DAppVersion={args.upgrade_fixture_version}", f"/DOutputBase={fixture}",
                 f"/DThirdPartyNoticesFile={notice_presentation}",
                 iss_snapshot],
                3600,
            )
            candidate.receipt["artifacts"]["D2_UPGRADE_FIXTURE"] = artifact(output / (fixture + ".exe"))
    candidate.step("d2_input_equivalence", verify, 1800)
    if source_identity() != candidate.receipt["source"]:
        raise AgentToolError("Source changed while preparing the release candidate")
    if smoke or audit:
        raise AgentToolError(f"Candidate retained with open checks: D1 probe={smoke}, inventory={audit}")
    candidate.receipt["result"] = "CANDIDATE BUILT / INDEPENDENT ACCEPTANCE PENDING"
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", required=True, help="Explicit, unused candidate name")
    parser.add_argument("--iscc", type=Path, help="Path to Inno Setup 6 ISCC.exe")
    parser.add_argument("--d1-only", action="store_true", help="Build and verify the portable D1 archive only")
    parser.add_argument("--conda-prefix", type=Path, default=os.environ.get("CONDA_PREFIX"))
    parser.add_argument("--cache", type=Path, default=ROOT / "dist/_build_cache")
    parser.add_argument("--runtime-lock", type=Path, help="Replay a saved runtime wheel receipt")
    parser.add_argument("--repackage-from", type=Path, help="Reuse a frozen candidate; build only the application wheel")
    parser.add_argument("--overlay-policy", type=Path, help="Reviewed exact delta allowlist for --repackage-from")
    parser.add_argument("--p1-broker", type=Path, help="Verified broker binary for the P1 integrated overlay")
    parser.add_argument("--math-native", type=Path,
                        help="Reviewed native renderer build matching the tracked runtime lock")
    parser.add_argument("--lxml-native", type=Path,
                        help="Reviewed native parser build matching the tracked runtime lock")
    parser.add_argument("--upgrade-fixture-version", help="Explicit older version for a test-only D2 fixture")
    args = parser.parse_args(argv)
    validate_name(parser, args.candidate)
    if args.d1_only:
        if args.iscc or args.upgrade_fixture_version:
            parser.error("--d1-only excludes installer inputs")
    elif args.iscc is None:
        parser.error("--iscc is required unless --d1-only is selected")
    if args.conda_prefix is None:
        parser.error("--conda-prefix is required outside a Conda build environment")
    if args.p1_broker and not args.repackage_from:
        parser.error("--p1-broker requires --repackage-from and the P1 integrated overlay")
    if args.upgrade_fixture_version:
        current = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
        if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", args.upgrade_fixture_version):
            parser.error("--upgrade-fixture-version must use numeric MAJOR.MINOR.PATCH")
        if tuple(map(int, args.upgrade_fixture_version.split("."))) >= tuple(map(int, current.split("."))):
            parser.error("--upgrade-fixture-version must be older than the product version")

    try:
        source = source_identity()
        if source["status"]:
            raise AgentToolError("Commit the approved source before preparing a release candidate")
        dist = ROOT / "dist"
        output = (dist / "candidates" / args.candidate).resolve()
        if not output.is_relative_to(dist.resolve()):
            raise AgentToolError("Candidate output must stay within dist/")
        output.mkdir(parents=True, exist_ok=False)
    except (AgentToolError, OSError, subprocess.SubprocessError) as exc:
        print(f"[release] {exc}", file=sys.stderr)
        return 2

    candidate = Candidate(args.candidate, output, source)
    try:
        return build_candidate(candidate, args)
    except (AgentToolError, OSError, KeyError, ValueError, subprocess.SubprocessError) as exc:
        candidate.receipt.update(result="PARTIAL / QUALIFICATION BLOCKED", error=str(exc))
        print(f"[release] {exc}", file=sys.stderr)
        return 1
    finally:
        candidate.finish()
        print(f"[release] receipts: {output}", flush=True)


if __name__ == "__main__":
    raise SystemExit(main())
