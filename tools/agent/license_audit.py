"""Enumerate licences for every distribution PyxCybSim would redistribute.

The audit resolves the transitive closure of each dependency set declared in
``pyproject.toml`` by walking ``Requires-Dist`` with environment-marker
evaluation, then reads each distribution's licence metadata. ``conda-meta`` is
consulted only as a fallback, because Conda builds may install ``dist-info``
directories that carry no licence metadata at all.

The tool reads installed metadata. It installs nothing, contacts no network,
and modifies no project file.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tomllib
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass, field
from importlib import metadata as importlib_metadata
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.agent._common import AgentToolError, find_repo_root, print_kv
else:  # pragma: no cover
    from ._common import AgentToolError, find_repo_root, print_kv


# Verdicts ordered from least to most restrictive, so "worst" is well defined
# and the report is deterministic. Public-domain dedications rank below
# permissive licences because they impose strictly fewer obligations.
VERDICT_ORDER = (
    "PUBLIC_DOMAIN",
    "PERMISSIVE",
    "FILE_COPYLEFT",
    "WEAK_COPYLEFT",
    "STRONG_COPYLEFT",
    "NETWORK_COPYLEFT",
    "OTHER_REVIEW",
    "UNRESOLVED",
)

# Verdicts that do not identify a licence well enough to act on.
_INCONCLUSIVE = frozenset({"UNRESOLVED", "OTHER_REVIEW"})

# Ordered most specific first: "lgpl" must win over "gpl", and "agpl" over both.
#
# Every pattern is anchored on a word boundary. Naive substring matching is
# actively wrong here, because some distributions put the entire licence *body*
# in the ``License`` field: "exemplary" in the BSD text contains "mpl", and
# "permitted" contains "mit", so an unanchored match classifies a BSD licence as
# Mozilla or vice versa. Acronyms that take a version suffix ("GPLv2+") are
# matched on a leading boundary only.
_LICENSE_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"\bagpl", "NETWORK_COPYLEFT"),
    (r"\baffero\b", "NETWORK_COPYLEFT"),
    (r"\blgpl", "WEAK_COPYLEFT"),
    (r"\blesser general public\b", "WEAK_COPYLEFT"),
    (r"\bgpl", "STRONG_COPYLEFT"),
    # "Lesser/Affero General Public License" contains "General Public License".
    # Since the most restrictive match wins, the strong-copyleft phrase must not
    # fire on a weaker or stronger variant that was already matched above.
    (r"(?<!lesser )(?<!affero )\bgeneral public license\b", "STRONG_COPYLEFT"),
    (r"\bmpl\b", "FILE_COPYLEFT"),
    (r"\bmozilla public\b", "FILE_COPYLEFT"),
    (r"\bepl\b", "FILE_COPYLEFT"),
    (r"\beclipse public\b", "FILE_COPYLEFT"),
    (r"\bcddl\b", "FILE_COPYLEFT"),
    (r"\bunlicense\b", "PUBLIC_DOMAIN"),
    (r"\bpublic domain\b", "PUBLIC_DOMAIN"),
    (r"\bcc0\b", "PUBLIC_DOMAIN"),
    (r"\bmit\b", "PERMISSIVE"),
    (r"\bbsd\b", "PERMISSIVE"),
    (r"\bapache\b", "PERMISSIVE"),
    (r"\bisc\b", "PERMISSIVE"),
    (r"\bpsf\b", "PERMISSIVE"),
    (r"\bpython software foundation\b", "PERMISSIVE"),
    (r"\bzlib\b", "PERMISSIVE"),
    (r"\bzpl\b", "PERMISSIVE"),
    (r"\bhistorical permission notice\b", "PERMISSIVE"),
)

_COMPILED_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = tuple(
    (re.compile(pattern), verdict) for pattern, verdict in _LICENSE_PATTERNS
)

# A ``License`` value longer than this, or containing a newline, is treated as a
# licence body whose first line carries the identifier.
_BODY_HINT_LENGTH = 120

# A licence field longer than this is a licence *body*, not an identifier. Such
# fields are kept for the report but truncated so the console output stays
# readable.
_MAX_LICENSE_FIELD = 200

_DIST_INFO_LICENSE_KEYWORDS = ("license", "licence", "copying", "notice")


@dataclass(frozen=True)
class LicenseRecord:
    """Licence evidence for one installed distribution."""

    name: str
    version: str = ""
    installed: bool = True
    license_field: str = ""
    license_expression: str = ""
    license_classifiers: tuple[str, ...] = ()
    license_file_metadata: tuple[str, ...] = ()
    license_files_on_disk: tuple[str, ...] = ()
    conda_license: str = ""
    source: str = ""
    verdict: str = "UNRESOLVED"

    @property
    def resolved(self) -> bool:
        return self.verdict != "UNRESOLVED"


@dataclass(frozen=True)
class SetReport:
    """Closure and licence findings for one declared dependency set."""

    name: str
    roots: tuple[str, ...]
    members: tuple[str, ...]
    records: tuple[LicenseRecord, ...] = ()
    missing: tuple[str, ...] = ()

    @property
    def unresolved(self) -> tuple[LicenseRecord, ...]:
        return tuple(r for r in self.records if not r.resolved)

    @property
    def worst_verdict(self) -> str:
        if not self.records:
            return "PERMISSIVE"
        return max(
            (r.verdict for r in self.records),
            key=lambda v: VERDICT_ORDER.index(v) if v in VERDICT_ORDER else len(VERDICT_ORDER),
        )


@dataclass(frozen=True)
class AuditResult:
    """Full audit outcome."""

    sets: tuple[SetReport, ...] = ()
    allowed_unresolved: tuple[str, ...] = ()
    blocking: tuple[str, ...] = field(default=())


# --------------------------------------------------------------------------
# Pure logic. Everything below this line is unit-testable without the live
# environment: callers pass plain mappings instead of Distribution objects.
# --------------------------------------------------------------------------


def canonical_name(name: str) -> str:
    """Return a PEP 503 normalized distribution name."""

    out = []
    prev_dash = False
    for ch in name.strip().lower():
        if ch in "-_.":
            if not prev_dash:
                out.append("-")
            prev_dash = True
        else:
            out.append(ch)
            prev_dash = False
    return "".join(out).strip("-")


def dependency_sets_from_pyproject(data: Mapping[str, object]) -> dict[str, tuple[str, ...]]:
    """Return every declared dependency set: ``base`` plus each optional extra.

    ``bridges`` is added as a synthetic set because the distribution ships the
    Python bridges to external toolchains even though they are declared only
    inside optional extras.
    """

    project = data.get("project")
    if not isinstance(project, Mapping):
        raise AgentToolError("pyproject.toml has no [project] table.")

    sets: dict[str, tuple[str, ...]] = {}
    base = project.get("dependencies")
    sets["base"] = tuple(str(x) for x in base) if isinstance(base, Sequence) else ()

    extras = project.get("optional-dependencies")
    if isinstance(extras, Mapping):
        for extra_name, reqs in sorted(extras.items()):
            if isinstance(reqs, Sequence) and not isinstance(reqs, (str, bytes)):
                sets[str(extra_name)] = tuple(str(x) for x in reqs)
    return sets


def resolve_closure(
    roots: Sequence[str],
    requires_of: Mapping[str, Sequence[str]],
    *,
    environment: Mapping[str, str] | None = None,
) -> tuple[str, ...]:
    """Return the sorted transitive closure of ``roots``.

    ``requires_of`` maps a canonical distribution name to its raw
    ``Requires-Dist`` strings. Markers are evaluated against ``environment``;
    a requirement guarded by ``extra == "x"`` is followed only when ``x`` was
    requested for that distribution.
    """

    from packaging.requirements import Requirement

    seen: set[str] = set()
    stack: list[tuple[str, frozenset[str]]] = []

    for raw in roots:
        try:
            req = Requirement(str(raw))
        except Exception:
            continue
        stack.append((canonical_name(req.name), frozenset(req.extras)))

    while stack:
        name, extras = stack.pop()
        if name in seen:
            continue
        seen.add(name)
        for raw_req in requires_of.get(name, ()):
            try:
                req = Requirement(str(raw_req))
            except Exception:
                continue
            if not _marker_applies(req, extras, environment):
                continue
            stack.append((canonical_name(req.name), frozenset(req.extras)))

    return tuple(sorted(seen))


def _marker_applies(
    req: object,
    extras: frozenset[str],
    environment: Mapping[str, str] | None,
) -> bool:
    marker = getattr(req, "marker", None)
    if marker is None:
        return True
    env = dict(environment) if environment else {}
    try:
        if not extras:
            return bool(marker.evaluate(env) if env else marker.evaluate())
        for extra in sorted(extras):
            scoped = {**env, "extra": extra}
            if marker.evaluate(scoped):
                return True
        return False
    except Exception:
        # An unevaluable marker is followed rather than dropped, so the audit
        # errs towards reporting more components than fewer.
        return True


def classify_license(text: str) -> str:
    """Return a verdict for a licence identifier, expression, or classifier blob.

    When the value is a full licence body rather than an identifier, the first
    non-empty line is classified first, because that is where the licence name
    appears. Only if the heading is inconclusive is the whole body scanned.
    """

    blob = (text or "").strip().lower()
    if not blob:
        return "UNRESOLVED"

    if "\n" in blob or len(blob) > _BODY_HINT_LENGTH:
        for line in blob.splitlines():
            heading = line.strip()
            if not heading:
                continue
            verdict = _match_patterns(heading)
            if verdict is not None:
                return verdict
            break

    verdict = _match_patterns(blob)
    return verdict if verdict is not None else "OTHER_REVIEW"


def _match_patterns(blob: str) -> str | None:
    """Return the most restrictive verdict among every pattern that matches.

    A compound expression such as ``BSD-3-Clause AND MIT AND CC0-1.0`` must
    resolve to its most restrictive term, not to whichever pattern happens to
    be checked first. A multi-option ("OR") licence is therefore reported
    conservatively at its most restrictive option; the option the project
    actually elects is recorded in the audit document, not inferred here.
    """

    matched = [verdict for pattern, verdict in _COMPILED_PATTERNS if pattern.search(blob)]
    if not matched:
        return None
    return max(matched, key=_restrictiveness)


def _restrictiveness(verdict: str) -> int:
    try:
        return VERDICT_ORDER.index(verdict)
    except ValueError:  # pragma: no cover - defensive
        return len(VERDICT_ORDER)


def select_license_evidence(
    *,
    license_field: str = "",
    license_expression: str = "",
    classifiers: Sequence[str] = (),
    conda_license: str = "",
) -> tuple[str, str, str]:
    """Return ``(verdict, source, text)`` using a fixed precedence.

    Precedence is ``License-Expression`` (a declared SPDX expression), then the
    ``License`` field, then ``License ::`` classifiers, then ``conda-meta``.
    conda-meta is last because it describes the Conda build rather than the
    upstream artifact a wheel-based distribution would vendor.

    A source that yields only an inconclusive verdict does not stop the search.
    Several distributions put an entire licence body in the ``License`` field,
    and some of those bodies (notably BSD-3-Clause) never name the licence at
    all, while the same distribution declares a precise ``License ::``
    classifier. The classifier must win in that case. An inconclusive result is
    returned only when no later source does better.
    """

    candidates = (
        ("license-expression", license_expression),
        ("license-field", license_field),
        ("classifier", " ".join(classifiers)),
        ("conda-meta", conda_license),
    )
    fallback: tuple[str, str, str] | None = None
    for source, text in candidates:
        verdict = classify_license(text)
        if verdict not in _INCONCLUSIVE:
            return verdict, source, (text or "").strip()
        if verdict == "OTHER_REVIEW" and fallback is None:
            fallback = (verdict, source, (text or "").strip())
    if fallback is not None:
        return fallback
    return "UNRESOLVED", "none", ""


def blocking_unresolved(
    sets: Sequence[SetReport],
    *,
    allowed: Sequence[str] = (),
) -> tuple[str, ...]:
    """Return canonical names that are unresolved and not explicitly allowed."""

    allow = {canonical_name(a) for a in allowed}
    names = {
        canonical_name(record.name)
        for report in sets
        for record in report.unresolved
        if canonical_name(record.name) not in allow
    }
    return tuple(sorted(names))


# --------------------------------------------------------------------------
# Environment access.
# --------------------------------------------------------------------------


def build_distribution_index() -> dict[str, importlib_metadata.Distribution]:
    """Map canonical distribution name to its installed Distribution."""

    index: dict[str, importlib_metadata.Distribution] = {}
    for dist in importlib_metadata.distributions():
        try:
            raw_name = dist.metadata["Name"]
        except Exception:
            continue
        if not raw_name:
            continue
        index.setdefault(canonical_name(raw_name), dist)
    return index


def build_requires_index(
    index: Mapping[str, importlib_metadata.Distribution],
) -> dict[str, tuple[str, ...]]:
    """Map canonical distribution name to its raw Requires-Dist strings."""

    return {name: tuple(dist.requires or ()) for name, dist in index.items()}


def load_conda_licenses(prefix: Path | None = None) -> dict[str, str]:
    """Map canonical package name to the licence declared in ``conda-meta``."""

    root = Path(prefix or sys.prefix) / "conda-meta"
    if not root.is_dir():
        return {}
    licenses: dict[str, str] = {}
    for path in sorted(root.glob("*.json")):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError, UnicodeError):
            continue
        name = payload.get("name")
        license_value = payload.get("license")
        if isinstance(name, str) and isinstance(license_value, str) and license_value.strip():
            licenses.setdefault(canonical_name(name), license_value.strip())
    return licenses


def build_record(
    name: str,
    dist: importlib_metadata.Distribution | None,
    *,
    conda_licenses: Mapping[str, str],
) -> LicenseRecord:
    """Read licence evidence for one distribution."""

    conda_license = conda_licenses.get(canonical_name(name), "")
    if dist is None:
        verdict, source, _ = select_license_evidence(conda_license=conda_license)
        return LicenseRecord(
            name=name,
            installed=False,
            conda_license=conda_license,
            source=source if verdict != "UNRESOLVED" else "not-installed",
            verdict=verdict,
        )

    meta = dist.metadata
    license_field = (meta.get("License") or "").strip()
    license_expression = (meta.get("License-Expression") or "").strip()
    classifiers = tuple(
        sorted(c for c in (meta.get_all("Classifier") or []) if c.startswith("License"))
    )
    license_files = tuple(sorted(meta.get_all("License-File") or []))

    on_disk: list[str] = []
    try:
        for entry in dist.files or ():
            text = str(entry)
            lowered = text.lower()
            if ".dist-info" in lowered and any(
                key in lowered for key in _DIST_INFO_LICENSE_KEYWORDS
            ):
                on_disk.append(text)
    except Exception:
        pass

    verdict, source, _ = select_license_evidence(
        license_field=license_field,
        license_expression=license_expression,
        classifiers=classifiers,
        conda_license=conda_license,
    )
    if len(license_field) > _MAX_LICENSE_FIELD:
        license_field = license_field[:_MAX_LICENSE_FIELD] + " ...<truncated>"

    return LicenseRecord(
        name=meta.get("Name") or name,
        version=(meta.get("Version") or "").strip(),
        installed=True,
        license_field=license_field,
        license_expression=license_expression,
        license_classifiers=classifiers,
        license_file_metadata=license_files,
        license_files_on_disk=tuple(sorted(on_disk)[:8]),
        conda_license=conda_license,
        source=source,
        verdict=verdict,
    )


def portable_native_file(path: Path) -> bool:
    return path.suffix.lower() in {".dll", ".pyd", ".exe", ".lib", ".so", ".fmu", ".dat"}


def portable_notice_file(path: Path) -> bool:
    name = path.name.lower()
    return (any(name.startswith(word) for word in _DIST_INFO_LICENSE_KEYWORDS)
            or "license" in name or "notice" in name or "licenses" in path.parts
            or name.endswith(("-ofl.txt", ".spdx")))


def portable_inventory(root: Path) -> dict:
    """Read distribution, native-binary and notice evidence from the exact D1 tree."""
    root = root.resolve()
    app = root / "app"
    provenance = json.loads((root / "BUILD-PROVENANCE.json").read_text(encoding="utf-8"))
    conda = provenance["conda_forge_vendored"]["packages"]
    conda_licenses = {
        canonical_name(item["package"]): item.get("license") or "" for item in conda
    }

    def file_record(path: Path) -> dict:
        with path.open("rb") as stream:
            return {
                "path": path.relative_to(root).as_posix(),
                "bytes": path.stat().st_size,
                "sha256": hashlib.file_digest(stream, "sha256").hexdigest(),
            }

    native = []
    notices = []
    issues = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if portable_native_file(path):
            native.append(file_record(path))
        if path.suffix.lower() in {".gguf", ".safetensors", ".onnx"}:
            issues.append(f"Unexpected model payload: {path.relative_to(root).as_posix()}")
        if portable_notice_file(path.relative_to(root)):
            notices.append(file_record(path))

    distributions = []
    missing = {"pyxcybsim", "pyside6-essentials", "shiboken6", "mini-racer", "ipython", "httpx",
               "pip", "pypdf", "pypdfium2", "fmpy", "ompython", "numpy", "scipy"}
    excluded = {"rpy2", "rpy2-rinterface", "rpy2-robjects", "jupyter-ai", "jupyter-ai-magics",
                "openai", "groq", "google-genai", "pyside6-addons", "openai-agents", "codex"}
    names = set()
    license_review = []
    for dist in sorted(importlib_metadata.distributions(path=[str(app)]),
                       key=lambda item: canonical_name(item.metadata.get("Name") or "")):
        name = canonical_name(dist.metadata.get("Name") or "")
        if not name or name in names:
            issues.append(f"Missing or duplicate distribution identity: {name}")
        names.add(name)
        record = build_record(name, dist, conda_licenses=conda_licenses)
        distributions.append({
            **asdict(record), "requires": sorted(dist.requires or []),
        })
        if record.verdict != "PERMISSIVE" or not record.license_files_on_disk:
            license_review.append(name)

    issues.extend(f"Missing selected distribution: {name}" for name in sorted(missing - names))
    issues.extend(f"Excluded distribution present: {name}" for name in sorted(excluded & names))
    if not native or not notices:
        issues.append("The native inventory or license/notice inventory is empty")
    return {
        "scope": "Exact D1 payload tree. D2 correspondence requires installed verification.",
        "distributions": distributions, "native_files": native, "license_notice_files": notices,
        "input_provenance": provenance, "inventory_issues": issues,
        "metadata_or_license_review": sorted(set(license_review)),
        "legal_clearance": "Requires artifact-specific review",
    }


def audit(
    repo_root: Path,
    *,
    extra_sets: Mapping[str, Sequence[str]] | None = None,
    allowed_unresolved: Sequence[str] = (),
) -> AuditResult:
    """Run the full audit against the active environment."""

    from packaging.markers import default_environment

    pyproject = repo_root / "pyproject.toml"
    if not pyproject.is_file():
        raise AgentToolError(f"pyproject.toml not found at {pyproject}")
    data = tomllib.loads(pyproject.read_text(encoding="utf-8"))

    declared = dependency_sets_from_pyproject(data)
    if extra_sets:
        for name, roots in extra_sets.items():
            declared[name] = tuple(str(r) for r in roots)

    index = build_distribution_index()
    requires = build_requires_index(index)
    conda_licenses = load_conda_licenses()
    environment = default_environment()

    reports: list[SetReport] = []
    for set_name in sorted(declared):
        roots = declared[set_name]
        members = resolve_closure(roots, requires, environment=environment)
        records = tuple(
            build_record(name, index.get(name), conda_licenses=conda_licenses)
            for name in members
        )
        missing = tuple(r.name for r in records if not r.installed)
        reports.append(
            SetReport(
                name=set_name,
                roots=tuple(roots),
                members=members,
                records=records,
                missing=missing,
            )
        )

    sets = tuple(reports)
    return AuditResult(
        sets=sets,
        allowed_unresolved=tuple(sorted(canonical_name(a) for a in allowed_unresolved)),
        blocking=blocking_unresolved(sets, allowed=allowed_unresolved),
    )


# --------------------------------------------------------------------------
# Reporting.
# --------------------------------------------------------------------------


def render_markdown(result: AuditResult) -> str:
    """Render a release-attachable attribution report.

    The output is deterministic: no timestamps, no paths outside the report,
    and every collection sorted.
    """

    lines: list[str] = [
        "# PyxCybSim third-party licence audit",
        "",
        "Generated by `tools/agent/license_audit.py` from installed distribution",
        "metadata. This is an engineering report, not legal advice.",
        "",
        "## Summary",
        "",
        "| Dependency set | Components | Worst verdict | Unresolved |",
        "|---|---:|---|---:|",
    ]
    for report in result.sets:
        lines.append(
            f"| `{report.name}` | {len(report.records)} | {report.worst_verdict} "
            f"| {len(report.unresolved)} |"
        )
    lines.extend(["", "## Components by set", ""])
    for report in result.sets:
        lines.extend([f"### `{report.name}`", ""])
        if not report.records:
            lines.extend(["_No components._", ""])
            continue
        lines.extend(
            [
                "| Component | Version | Verdict | Evidence source | Licence |",
                "|---|---|---|---|---|",
            ]
        )
        for record in report.records:
            licence = (
                record.license_expression
                or record.license_field
                or "; ".join(record.license_classifiers)
                or record.conda_license
                or "(none declared)"
            )
            licence = licence.replace("|", "\\|").replace("\n", " ")
            lines.append(
                f"| {record.name} | {record.version or '-'} | {record.verdict} "
                f"| {record.source} | {licence} |"
            )
        lines.append("")
    if result.blocking:
        lines.extend(
            [
                "## Unresolved licences",
                "",
                "These components declare no licence metadata this tool can read and were",
                "not explicitly allow-listed. Each must be resolved from upstream before",
                "redistribution.",
                "",
            ]
        )
        lines.extend(f"- `{name}`" for name in result.blocking)
        lines.append("")
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Enumerate licences for every distribution in each declared dependency "
            "set. Reads installed metadata only; installs nothing."
        )
    )
    parser.add_argument("--repo-root", type=Path, default=None)
    parser.add_argument(
        "--set",
        action="append",
        dest="selected_sets",
        default=[],
        metavar="NAME",
        help="Restrict output to this dependency set. Can be repeated.",
    )
    parser.add_argument(
        "--allow-unresolved",
        action="append",
        default=[],
        metavar="NAME",
        help=(
            "Treat this component's unresolved licence as accepted. Can be repeated. "
            "Without it, any unresolved licence makes the command exit non-zero."
        ),
    )
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON.")
    parser.add_argument("--portable", type=Path, help="Inventory the exact extracted D1 payload.")
    parser.add_argument("--inventory", type=Path, help="Write portable inventory JSON to a new file.")
    parser.add_argument(
        "--report",
        type=Path,
        default=None,
        metavar="PATH",
        help="Write a release-attachable Markdown attribution report to PATH.",
    )
    args = parser.parse_args(argv)

    if args.portable is not None:
        if args.inventory is None or args.selected_sets or args.allow_unresolved or args.report or args.json:
            parser.error("--portable requires --inventory and uses its own artifact-specific scope")
        try:
            inventory = portable_inventory(args.portable)
            with args.inventory.open("x", encoding="utf-8") as output:
                json.dump(inventory, output, indent=2)
                output.write("\n")
        except (OSError, KeyError, ValueError) as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 2
        print_kv("INVENTORY", args.inventory)
        print_kv("DISTRIBUTIONS", len(inventory["distributions"]))
        print_kv("NATIVE_FILES", len(inventory["native_files"]))
        print_kv("LICENSE_NOTICE_FILES", len(inventory["license_notice_files"]))
        print_kv("METADATA_OR_LICENSE_REVIEW", ",".join(inventory["metadata_or_license_review"]))
        for issue in inventory["inventory_issues"]:
            print(f"INVENTORY_ERROR: {issue}", file=sys.stderr)
        return int(bool(inventory["inventory_issues"]))
    if args.inventory is not None:
        parser.error("--inventory requires --portable")

    try:
        repo_root = (args.repo_root or find_repo_root()).resolve()
        result = audit(repo_root, allowed_unresolved=args.allow_unresolved)
    except AgentToolError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    if args.selected_sets:
        wanted = {s.strip() for s in args.selected_sets}
        unknown = wanted - {r.name for r in result.sets}
        if unknown:
            print(f"ERROR: unknown dependency set(s): {', '.join(sorted(unknown))}", file=sys.stderr)
            return 2
        result = AuditResult(
            sets=tuple(r for r in result.sets if r.name in wanted),
            allowed_unresolved=result.allowed_unresolved,
            blocking=blocking_unresolved(
                tuple(r for r in result.sets if r.name in wanted),
                allowed=args.allow_unresolved,
            ),
        )

    if args.report is not None:
        try:
            args.report.parent.mkdir(parents=True, exist_ok=True)
            args.report.write_text(render_markdown(result), encoding="utf-8")
        except OSError as exc:
            print(f"ERROR: could not write report: {exc}", file=sys.stderr)
            return 2

    if args.json:
        print(
            json.dumps(
                {
                    "repo_root": str(repo_root),
                    "allowed_unresolved": list(result.allowed_unresolved),
                    "blocking_unresolved": list(result.blocking),
                    "sets": [
                        {
                            "name": r.name,
                            "roots": list(r.roots),
                            "worst_verdict": r.worst_verdict,
                            "missing": list(r.missing),
                            "records": [asdict(rec) for rec in r.records],
                        }
                        for r in result.sets
                    ],
                },
                indent=2,
                sort_keys=True,
            )
        )
    else:
        print_kv("REPO_ROOT", repo_root)
        print_kv("PYTHON", sys.executable)
        print_kv("SETS", len(result.sets))
        print_kv("BLOCKING_UNRESOLVED", len(result.blocking))
        for report in result.sets:
            print(
                f"[{report.worst_verdict}] set:{report.name} :: "
                f"{len(report.records)} component(s), "
                f"{len(report.unresolved)} unresolved"
            )
            for record in report.records:
                if record.verdict == "PERMISSIVE":
                    continue
                status = "FAIL" if record.verdict == "UNRESOLVED" else "WARN"
                licence = (
                    record.license_expression
                    or record.license_field
                    or "; ".join(record.license_classifiers)
                    or record.conda_license
                    or "(none declared)"
                )
                print(
                    f"  [{status}] {record.name} {record.version} :: {record.verdict} "
                    f"({record.source}) :: {licence}"
                )
        if args.report is not None:
            print_kv("REPORT", args.report)

    if result.blocking:
        for name in result.blocking:
            print(
                f"UNRESOLVED_LICENSE: {name}: no readable licence metadata; "
                "resolve upstream or pass --allow-unresolved",
                file=sys.stderr,
            )
        print(f"FAIL: {len(result.blocking)} unresolved licence(s)")
        return 1
    print("PASS: every enumerated component declares a readable licence")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
