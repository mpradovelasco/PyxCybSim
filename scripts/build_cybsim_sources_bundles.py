"""Build compact text bundles for the external CybSim Modelica library.

The generated artifacts are intended for LLM/code-review workflows. Each source
artifact is delimited by an explicit ``FILE:`` header so downstream tools can
reconstruct file boundaries without guessing.

Default output directory
------------------------
    artifacts/cybsim_sources_bundles/

Default source policy
---------------------
- Bundle Modelica source files (``*.mo``) and Modelica package-order metadata
  (``package.order`` / ``*.order``).
- Include ``CybSim/README.md`` in the root bundle when ``--include-docs`` is
  active, but do not treat documentation as general Modelica source.
- Do not write binary resources into text bundles; list them in ``manifest.json``
  instead.
- Exclude backup ``*.bak-mo`` files unless ``--include-backups`` is requested.
"""
# Basic Use:
#   python .\scripts\build_cybsim_sources_bundles.py

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import Path


@dataclass(frozen=True)
class BundleSpec:
    """Declarative description of one CybSim source bundle."""

    name: str
    description: str
    include_globs: tuple[str, ...]
    exclude_globs: tuple[str, ...] = ()
    source_suffixes: tuple[str, ...] | None = None
    allow_duplicates: bool = False


@dataclass(frozen=True)
class ModelicaClassDeclaration:
    """One class declaration found by the conservative package scanner."""

    restriction: str
    name: str
    depth: int
    line: int


@dataclass(frozen=True)
class PackageOrderAnalysis:
    """Static package.order diagnostics and per-entry resolution inventory."""

    diagnostics: tuple[dict[str, object], ...]
    resolutions: tuple[dict[str, object], ...]


@dataclass(frozen=True)
class _ModelicaToken:
    value: str
    line: int


DEFAULT_SOURCE_SUFFIXES = (".mo", ".order")
DOC_SOURCE_SUFFIXES = (".md",)
BACKUP_SOURCE_SUFFIXES = (".bak-mo",)
PROVENANCE_SCHEMA_VERSION = "cybsim-source-bundles-git-v1"

_MODELICA_CLASS_RESTRICTIONS = frozenset(
    {
        "package",
        "model",
        "block",
        "record",
        "connector",
        "function",
        "class",
        "type",
        "operator",
    }
)

DEFAULT_EXCLUDES = (
    # VCS, CI metadata and local tool state inside the external library.
    ".git/**",
    "**/.git/**",
    ".github/**",
    "**/.github/**",
    ".pytest_cache/**",
    "**/.pytest_cache/**",
    "__pycache__/**",
    "**/__pycache__/**",
    ".ipynb_checkpoints/**",
    "**/.ipynb_checkpoints/**",
    # Generated/runtime products and binary artifacts should not enter text bundles.
    "build/**",
    "**/build/**",
    "dist/**",
    "**/dist/**",
    "*.fmu",
    "**/*.fmu",
    "*.mat",
    "**/*.mat",
    "*.exe",
    "**/*.exe",
    "*.dll",
    "**/*.dll",
    "*.so",
    "**/*.so",
    "*.o",
    "**/*.o",
    "*.obj",
    "**/*.obj",
    "*.log",
    "**/*.log",
    "*.png",
    "**/*.png",
    "*.jpg",
    "**/*.jpg",
    "*.jpeg",
    "**/*.jpeg",
    "*.svg",
    "**/*.svg",
    # Backup Modelica files are excluded by default and can be enabled explicitly.
    "*.bak-mo",
    "**/*.bak-mo",
)

RESOURCE_GLOBS = (
    "Resources/**/*",
)


def collect_git_provenance(root: Path) -> dict[str, object]:
    """Return machine-verifiable Git identity for one source repository."""
    root = root.resolve()

    def git(*args: str, required: bool = True) -> str:
        command = ["git", "-c", f"safe.directory={root}", "-C", str(root), *args]
        proc = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
        )
        if proc.returncode != 0 and required:
            detail = proc.stderr.strip() or proc.stdout.strip() or f"exit code {proc.returncode}"
            raise RuntimeError(f"{' '.join(command)} failed: {detail}")
        return proc.stdout.strip()

    git_root = Path(git("rev-parse", "--show-toplevel")).resolve()
    branch = git("branch", "--show-current", required=False) or "HEAD"
    head = git("rev-parse", "HEAD")
    status_short = tuple(
        line
        for line in git("status", "--short", "--untracked-files=all", required=False).splitlines()
        if line.strip()
    )
    return {
        "root": str(git_root),
        "branch": branch,
        "head": head,
        "clean": not status_short,
        "status_short": list(status_short),
    }


def normalize_suffixes(suffixes: Iterable[str]) -> tuple[str, ...]:
    """Normalize suffix filters to lower-case values beginning with a dot."""
    out: list[str] = []
    for suffix in suffixes:
        text = str(suffix).strip().lower()
        if not text:
            continue
        if not text.startswith("."):
            text = f".{text}"
        if text not in out:
            out.append(text)
    return tuple(out)


def matches_any(path: Path, patterns: Iterable[str], root: Path) -> bool:
    """Return True when ``path`` matches any root-relative glob pattern."""
    rel = path.relative_to(root).as_posix()
    rel_path = Path(rel)
    for pattern in patterns:
        pattern_norm = pattern.replace("\\", "/")
        if rel_path.match(pattern_norm) or fnmatchcase(rel, pattern_norm):
            return True
    return False


def collect_files(
    root: Path,
    include_globs: Iterable[str],
    exclude_globs: Iterable[str],
    *,
    source_suffixes: Iterable[str] = DEFAULT_SOURCE_SUFFIXES,
) -> list[Path]:
    """Collect source files matching anchored include globs under ``root``."""
    root = root.resolve()
    suffixes = normalize_suffixes(source_suffixes)
    seen: set[str] = set()
    files: list[Path] = []

    for pattern in include_globs:
        pattern_norm = pattern.replace("\\", "/")
        for file in root.glob(pattern_norm):
            if not file.is_file():
                continue
            if suffixes and file.suffix.lower() not in suffixes:
                continue
            if matches_any(file, exclude_globs, root):
                continue
            rel = file.relative_to(root).as_posix()
            if rel in seen:
                continue
            seen.add(rel)
            files.append(file)

    return sorted(files, key=lambda p: p.relative_to(root).as_posix().lower())


def _read_source_text(path: Path) -> str:
    """Read a source file using UTF-8 with a UTF-8-SIG fallback."""
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return path.read_text(encoding="utf-8-sig")


def build_bundle_text(root: Path, files: Sequence[Path]) -> str:
    """Return one delimited text bundle from ``files``."""
    root = root.resolve()
    parts: list[str] = []
    for file in files:
        rel = file.relative_to(root).as_posix()
        header = "=" * 80 + f"\nFILE: {rel}\n" + "=" * 80 + "\n"
        content = _read_source_text(file)
        parts.append(header + content.rstrip() + "\n")
    return "\n".join(parts)


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def make_cybsim_bundle_specs(
    *,
    include_docs: bool = True,
    include_backups: bool = False,
) -> list[BundleSpec]:
    """Return the default small logical bundle set for the CybSim library."""
    root_suffixes = DEFAULT_SOURCE_SUFFIXES + (DOC_SOURCE_SUFFIXES if include_docs else ())
    base_excludes = tuple(
        pattern
        for pattern in DEFAULT_EXCLUDES
        if include_backups or not pattern.endswith("*.bak-mo")
    )

    specs: list[BundleSpec] = [
        BundleSpec(
            name="00_root_package_and_user_surface",
            description=(
                "Top-level CybSim package declarations, public units/interfaces, "
                "properties, README, and user-facing extension package."
            ),
            include_globs=(
                "package.mo",
                "package.order",
                "README.md",
                "Interfaces.mo",
                "Properties.mo",
                "Units.mo",
                "User/*.mo",
                "User/*.order",
            ),
            exclude_globs=base_excludes,
            source_suffixes=root_suffixes,
        ),
        BundleSpec(
            name="01_algorithmic_data_math_foundations",
            description=(
                "Algorithmic systems, pharmacometric components, data records, "
                "physicochemical/physiology data, and mathematical utilities."
            ),
            include_globs=(
                "Algsystems/**/*.mo",
                "Algsystems/**/*.order",
                "BioData/**/*.mo",
                "BioData/**/*.order",
                "Math/**/*.mo",
                "Math/**/*.order",
            ),
            exclude_globs=base_excludes,
        ),
        BundleSpec(
            name="02_biosystems_and_mechanisms",
            description=(
                "Physiological and biochemical systems plus boundary, tubular, "
                "and volumetric mechanism definitions."
            ),
            include_globs=(
                "Biosystems/**/*.mo",
                "Biosystems/**/*.order",
                "Mechanisms/**/*.mo",
                "Mechanisms/**/*.order",
            ),
            exclude_globs=base_excludes,
        ),
        BundleSpec(
            name="03_artificial_systems_model_building_optimization",
            description=(
                "Artificial systems, model-building templates, population/uncertainty "
                "helpers, optimization components, and qualified-model surface."
            ),
            include_globs=(
                "Artsystems/**/*.mo",
                "Artsystems/**/*.order",
                "ModelBuilding/**/*.mo",
                "ModelBuilding/**/*.order",
                "Optimization/**/*.mo",
                "Optimization/**/*.order",
                "QualifiedModels/**/*.mo",
                "QualifiedModels/**/*.order",
            ),
            exclude_globs=base_excludes,
        ),
        BundleSpec(
            name="04_usecases_and_tests",
            description=(
                "CybSim examples, paper use cases, internal examples, and test models."
            ),
            include_globs=(
                "UseCases/**/*.mo",
                "UseCases/**/*.order",
                "Test/**/*.mo",
                "Test/**/*.order",
            ),
            exclude_globs=base_excludes,
        ),
    ]

    if include_backups:
        specs.append(
            BundleSpec(
                name="98_backup_modelica_sources",
                description=(
                    "Backup or legacy Modelica-like files kept out of the active "
                    "bundles unless --include-backups is requested."
                ),
                include_globs=("**/*.bak-mo",),
                exclude_globs=tuple(
                    pattern for pattern in DEFAULT_EXCLUDES if not pattern.endswith("*.bak-mo")
                ),
                source_suffixes=BACKUP_SOURCE_SUFFIXES,
            )
        )

    return specs


def build_manifest_entry(root: Path, bundle_name: str, description: str, files: Sequence[Path]) -> dict[str, object]:
    root = root.resolve()
    rel_files = [file.relative_to(root).as_posix() for file in files]
    return {
        "bundle": bundle_name,
        "description": description,
        "n_files": len(files),
        "total_bytes": sum(file.stat().st_size for file in files),
        "files": rel_files,
    }


def collect_resource_manifest(cybsim_root: Path) -> list[dict[str, object]]:
    """Return binary/non-source resources as manifest metadata only."""
    cybsim_root = cybsim_root.resolve()
    resources: list[dict[str, object]] = []
    for pattern in RESOURCE_GLOBS:
        for path in cybsim_root.glob(pattern):
            if not path.is_file():
                continue
            resources.append(
                {
                    "path": path.relative_to(cybsim_root).as_posix(),
                    "size_bytes": path.stat().st_size,
                    "sha256": file_sha256(path),
                }
            )
    return sorted(resources, key=lambda item: str(item["path"]).lower())


def _package_order_entries(package_order: Path) -> tuple[str, ...]:
    entries: list[str] = []
    for raw_line in package_order.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw_line.split("//", 1)[0].strip()
        if not line:
            continue
        entries.append(line)
    return tuple(entries)


def _tokenize_modelica(source: str) -> tuple[_ModelicaToken, ...]:
    """Tokenize only the Modelica structure needed for class containment.

    Comments and strings are discarded so declaration-like prose, HTML, and
    annotation documentation cannot become package.order targets. This is not
    intended to be a complete Modelica lexer.
    """
    tokens: list[_ModelicaToken] = []
    index = 0
    line = 1
    length = len(source)

    while index < length:
        char = source[index]
        if char.isspace():
            if char == "\n":
                line += 1
            index += 1
            continue

        if source.startswith("//", index):
            newline = source.find("\n", index + 2)
            if newline < 0:
                break
            index = newline
            continue

        if source.startswith("/*", index):
            comment_depth = 1
            index += 2
            while index < length and comment_depth:
                if source.startswith("/*", index):
                    comment_depth += 1
                    index += 2
                elif source.startswith("*/", index):
                    comment_depth -= 1
                    index += 2
                else:
                    if source[index] == "\n":
                        line += 1
                    index += 1
            if comment_depth:
                raise ValueError("unterminated Modelica block comment")
            continue

        if char == '"':
            index += 1
            while index < length:
                if source[index] == "\\":
                    index += 2
                    continue
                if source[index] == '"':
                    index += 1
                    break
                if source[index] == "\n":
                    line += 1
                index += 1
            else:
                raise ValueError("unterminated Modelica string")
            continue

        if char == "'":
            token_line = line
            index += 1
            value: list[str] = []
            while index < length:
                if source[index] == "\\" and index + 1 < length:
                    value.append(source[index + 1])
                    index += 2
                    continue
                if source[index] == "'":
                    index += 1
                    break
                if source[index] == "\n":
                    line += 1
                value.append(source[index])
                index += 1
            else:
                raise ValueError("unterminated Modelica quoted identifier")
            tokens.append(_ModelicaToken("".join(value), token_line))
            continue

        if char.isalpha() or char == "_":
            token_line = line
            start = index
            index += 1
            while index < length and (source[index].isalnum() or source[index] == "_"):
                index += 1
            tokens.append(_ModelicaToken(source[start:index], token_line))
            continue

        tokens.append(_ModelicaToken(char, line))
        index += 1

    return tuple(tokens)


def _skip_annotation(tokens: Sequence[_ModelicaToken], start: int) -> int:
    """Return the first token after an annotation expression."""
    if start + 1 >= len(tokens) or tokens[start + 1].value != "(":
        return start + 1
    depth = 0
    index = start + 1
    while index < len(tokens):
        value = tokens[index].value
        if value == "(":
            depth += 1
        elif value == ")":
            depth -= 1
            if depth == 0:
                index += 1
                if index < len(tokens) and tokens[index].value == ";":
                    index += 1
                return index
        index += 1
    raise ValueError("unterminated Modelica annotation")


def scan_modelica_class_declarations(package_mo: Path) -> tuple[ModelicaClassDeclaration, ...]:
    """Return structural class declarations with their class-nesting depth.

    Depth zero is the outer class in a normal ``package.mo``. Short class
    definitions are recorded without opening a class body. Long definitions
    are closed only by an exact ``end <Name>`` token pair, so ``end if`` and
    similar equation syntax cannot affect containment.
    """
    tokens = _tokenize_modelica(_read_source_text(package_mo))
    declarations: list[ModelicaClassDeclaration] = []
    class_stack: list[str] = []
    delimiter_depth = 0
    index = 0

    while index < len(tokens):
        value = tokens[index].value
        if delimiter_depth == 0 and value == "annotation":
            index = _skip_annotation(tokens, index)
            continue

        if value in {"(", "[", "{"}:
            delimiter_depth += 1
            index += 1
            continue
        if value in {")", "]", "}"}:
            delimiter_depth = max(0, delimiter_depth - 1)
            index += 1
            continue
        if delimiter_depth:
            index += 1
            continue

        if (
            value == "end"
            and class_stack
            and index + 1 < len(tokens)
            and tokens[index + 1].value == class_stack[-1]
        ):
            class_stack.pop()
            index += 2
            continue

        restriction: str | None = None
        name_index = index + 1
        if value == "operator" and index + 1 < len(tokens):
            compound = tokens[index + 1].value
            if compound in {"record", "function"}:
                restriction = f"operator {compound}"
                name_index = index + 2
            else:
                restriction = "operator"
        elif value in _MODELICA_CLASS_RESTRICTIONS:
            if index > 0 and tokens[index - 1].value == "operator" and value in {"record", "function"}:
                index += 1
                continue
            restriction = value

        if restriction is None or name_index >= len(tokens):
            index += 1
            continue

        name_token = tokens[name_index]
        if not name_token.value or not (name_token.value[0].isalpha() or name_token.value[0] == "_"):
            index += 1
            continue

        declaration = ModelicaClassDeclaration(
            restriction=restriction,
            name=name_token.value,
            depth=len(class_stack),
            line=tokens[index].line,
        )
        declarations.append(declaration)
        is_short_class = (
            name_index + 1 < len(tokens) and tokens[name_index + 1].value == "="
        )
        if not is_short_class:
            class_stack.append(name_token.value)
        index = name_index + 1

    return tuple(declarations)


def directly_contained_class_declarations(
    package_mo: Path,
) -> tuple[ModelicaClassDeclaration, ...]:
    """Return classes declared directly inside the package.mo outer class."""
    declarations = scan_modelica_class_declarations(package_mo)
    outer = next(
        (item for item in declarations if item.depth == 0 and item.restriction == "package"),
        None,
    )
    if outer is None:
        raise ValueError(f"no enclosing package declaration found in {package_mo}")
    return tuple(item for item in declarations if item.depth == outer.depth + 1)


def _resolution_target(
    *,
    resolution_kind: str,
    class_restriction: str | None,
    source_path: str,
    declared_name: str,
    line: int | None = None,
) -> dict[str, object]:
    target: dict[str, object] = {
        "resolution_kind": resolution_kind,
        "class_restriction": class_restriction,
        "source_path": source_path,
        "declared_name": declared_name,
    }
    if line is not None:
        target["declaration_line"] = line
    return target


def analyze_package_orders(cybsim_root: Path) -> PackageOrderAnalysis:
    """Resolve package.order entries and report conservative static diagnostics."""
    cybsim_root = cybsim_root.resolve()
    diagnostics: list[dict[str, object]] = []
    resolutions: list[dict[str, object]] = []
    package_dirs = sorted(
        (path.parent for path in cybsim_root.rglob("package.mo")),
        key=lambda path: path.as_posix().lower(),
    )

    for package_dir in package_dirs:
        package_mo = package_dir / "package.mo"
        order_path = package_dir / "package.order"
        rel_dir = package_dir.relative_to(cybsim_root).as_posix() or "."
        package_mo_rel = package_mo.relative_to(cybsim_root).as_posix()
        order_rel = order_path.relative_to(cybsim_root).as_posix()
        try:
            inline_declarations = directly_contained_class_declarations(package_mo)
        except ValueError as exc:
            inline_declarations = ()
            diagnostics.append(
                {
                    "severity": "warning",
                    "code": "CYBSIM_PACKAGE_MO_DECLARATION_SCAN_FAILED",
                    "package_dir": rel_dir,
                    "source_path": package_mo_rel,
                    "message": f"Could not scan direct declarations in {package_mo_rel}: {exc}",
                }
            )

        if not order_path.is_file():
            diagnostics.append(
                {
                    "severity": "warning",
                    "code": "CYBSIM_PACKAGE_ORDER_MISSING",
                    "package_dir": rel_dir,
                    "message": f"Package directory {rel_dir} has package.mo but no package.order.",
                }
            )
            continue

        entries = _package_order_entries(order_path)
        entry_set = set(entries)
        sibling_files = {
            child.name: child
            for child in package_dir.iterdir()
            if child.is_file() and child.suffix == ".mo" and child.name != "package.mo"
        }
        child_packages = {
            child.name: child / "package.mo"
            for child in package_dir.iterdir()
            if child.is_dir() and (child / "package.mo").is_file()
        }
        inline_by_name: dict[str, list[ModelicaClassDeclaration]] = {}
        for declaration in inline_declarations:
            inline_by_name.setdefault(declaration.name, []).append(declaration)

        for entry in entries:
            targets: list[dict[str, object]] = []
            sibling_name = f"{entry}.mo"
            if sibling_name in sibling_files:
                sibling = sibling_files[sibling_name]
                targets.append(
                    _resolution_target(
                        resolution_kind="sibling_class_file",
                        class_restriction=None,
                        source_path=sibling.relative_to(cybsim_root).as_posix(),
                        declared_name=entry,
                    )
                )
            if entry in child_packages:
                child_package = child_packages[entry]
                targets.append(
                    _resolution_target(
                        resolution_kind="child_package",
                        class_restriction="package",
                        source_path=child_package.relative_to(cybsim_root).as_posix(),
                        declared_name=entry,
                    )
                )
            for declaration in inline_by_name.get(entry, []):
                targets.append(
                    _resolution_target(
                        resolution_kind="inline_class",
                        class_restriction=declaration.restriction,
                        source_path=package_mo_rel,
                        declared_name=declaration.name,
                        line=declaration.line,
                    )
                )

            resolution: dict[str, object] = {
                "package_dir": rel_dir,
                "package_order_path": order_rel,
                "entry": entry,
            }
            if len(targets) == 1:
                resolution.update(targets[0])
            elif len(targets) > 1:
                resolution.update(
                    {
                        "resolution_kind": "unresolved",
                        "class_restriction": None,
                        "source_path": None,
                        "declared_name": None,
                        "competing_targets": targets,
                    }
                )
                diagnostics.append(
                    {
                        "severity": "warning",
                        "code": "CYBSIM_PACKAGE_ORDER_ENTRY_AMBIGUOUS_TARGET",
                        "package_dir": rel_dir,
                        "entry": entry,
                        "competing_targets": targets,
                        "message": (
                            f"package.order entry {entry!r} in {rel_dir} has "
                            f"{len(targets)} directly contained targets."
                        ),
                    }
                )
            else:
                case_candidates: list[dict[str, object]] = []
                expected_casefold = sibling_name.casefold()
                for name, path in sibling_files.items():
                    if name.casefold() == expected_casefold:
                        case_candidates.append(
                            _resolution_target(
                                resolution_kind="sibling_class_file",
                                class_restriction=None,
                                source_path=path.relative_to(cybsim_root).as_posix(),
                                declared_name=path.stem,
                            )
                        )
                for name, path in child_packages.items():
                    if name.casefold() == entry.casefold():
                        case_candidates.append(
                            _resolution_target(
                                resolution_kind="child_package",
                                class_restriction="package",
                                source_path=path.relative_to(cybsim_root).as_posix(),
                                declared_name=name,
                            )
                        )
                for name, declarations in inline_by_name.items():
                    if name.casefold() == entry.casefold():
                        for declaration in declarations:
                            case_candidates.append(
                                _resolution_target(
                                    resolution_kind="inline_class",
                                    class_restriction=declaration.restriction,
                                    source_path=package_mo_rel,
                                    declared_name=declaration.name,
                                    line=declaration.line,
                                )
                            )
                resolution.update(
                    {
                        "resolution_kind": "unresolved",
                        "class_restriction": None,
                        "source_path": None,
                        "declared_name": None,
                    }
                )
                if case_candidates:
                    resolution["case_mismatch_targets"] = case_candidates
                    diagnostics.append(
                        {
                            "severity": "warning",
                            "code": "CYBSIM_PACKAGE_ORDER_ENTRY_CASE_MISMATCH",
                            "package_dir": rel_dir,
                            "entry": entry,
                            "case_mismatch_targets": case_candidates,
                            "message": (
                                f"package.order entry {entry!r} in {rel_dir} differs in case "
                                "from a directly contained target."
                            ),
                        }
                    )
                else:
                    diagnostics.append(
                        {
                            "severity": "warning",
                            "code": "CYBSIM_PACKAGE_ORDER_ENTRY_MISSING_TARGET",
                            "package_dir": rel_dir,
                            "entry": entry,
                            "message": (
                                f"package.order entry {entry!r} in {rel_dir} does not match "
                                "a sibling .mo file, child package, or direct inline class."
                            ),
                        }
                    )
            resolutions.append(resolution)

        child_names = {path.stem for path in sibling_files.values()}
        child_names.update(child_packages)
        child_names.update(inline_by_name)
        for child_name in sorted(child_names - entry_set):
            diagnostics.append(
                {
                    "severity": "info",
                    "code": "CYBSIM_PACKAGE_ORDER_CHILD_NOT_LISTED",
                    "package_dir": rel_dir,
                    "entry": child_name,
                    "message": (
                        f"Class or child package {child_name!r} under {rel_dir} is not "
                        "listed in package.order."
                    ),
                }
            )

    return PackageOrderAnalysis(tuple(diagnostics), tuple(resolutions))


def package_order_diagnostics(cybsim_root: Path) -> list[dict[str, object]]:
    """Return non-fatal diagnostics for Modelica package/order consistency.

    The check uses a deliberately limited structural scanner and does not
    invoke OpenModelica or attempt full Modelica semantic analysis.
    """
    return list(analyze_package_orders(cybsim_root).diagnostics)


def build_index_markdown(
    *,
    repo_root: Path,
    cybsim_root: Path,
    output_dir: Path,
    manifest: dict[str, object],
) -> str:
    lines: list[str] = []
    lines.append("# CybSim Modelica source bundles index")
    lines.append("")
    lines.append(f"- **Repository root:** `{repo_root}`")
    lines.append(f"- **CybSim root:** `{cybsim_root}`")
    lines.append(f"- **Output directory:** `{output_dir}`")
    lines.append("")

    bundles = manifest.get("bundles", [])
    assert isinstance(bundles, list)
    lines.append("## Summary")
    lines.append("")
    for bundle in bundles:
        assert isinstance(bundle, dict)
        lines.append(f"- **{bundle['bundle']}** — {bundle['n_files']} files")
        description = bundle.get("description")
        if description:
            lines.append(f"  - {description}")
    resources = manifest.get("resources", [])
    if isinstance(resources, list) and resources:
        lines.append(f"- **Resources manifest** — {len(resources)} non-bundled resource file(s)")
    lines.append("")

    for bundle in bundles:
        assert isinstance(bundle, dict)
        name = str(bundle["bundle"])
        files = bundle.get("files", [])
        assert isinstance(files, list)
        lines.append(f"## {name}")
        lines.append("")
        description = bundle.get("description")
        if description:
            lines.append(str(description))
            lines.append("")
        lines.append(f"- **Number of files:** {bundle['n_files']}")
        lines.append(f"- **Bundle file:** `{name}.txt`")
        lines.append("")
        lines.append("### Included files")
        lines.append("")
        for rel in files:
            lines.append(f"- `{rel}`")
        lines.append("")

    resolutions = manifest.get("package_order_resolutions", [])
    if isinstance(resolutions, list) and resolutions:
        lines.append("## package.order resolution inventory")
        lines.append("")
        for resolution in resolutions:
            assert isinstance(resolution, dict)
            package_dir = resolution.get("package_dir", ".")
            entry = resolution.get("entry", "")
            kind = resolution.get("resolution_kind", "unresolved")
            source_path = resolution.get("source_path")
            restriction = resolution.get("class_restriction")
            detail = f" -> `{source_path}`" if source_path else ""
            if restriction:
                detail += f" ({restriction})"
            lines.append(f"- `{package_dir}:{entry}` — **{kind}**{detail}")
        lines.append("")

    diagnostics = manifest.get("diagnostics", [])
    if isinstance(diagnostics, list) and diagnostics:
        lines.append("## Static diagnostics")
        lines.append("")
        for diagnostic in diagnostics:
            assert isinstance(diagnostic, dict)
            severity = diagnostic.get("severity", "info")
            code = diagnostic.get("code", "diagnostic")
            message = diagnostic.get("message", "")
            lines.append(f"- **{severity} {code}:** {message}")
        lines.append("")

    if isinstance(resources, list) and resources:
        lines.append("## Resources manifest")
        lines.append("")
        lines.append("Resources are listed for provenance but are not embedded in text bundles.")
        lines.append("")
        for item in resources:
            assert isinstance(item, dict)
            lines.append(f"- `{item['path']}` ({item['size_bytes']} bytes)")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def build_cybsim_bundles(
    *,
    repo_root: Path,
    cybsim_root: Path,
    out_dir: Path,
    specs: Sequence[BundleSpec],
    source_suffixes: Iterable[str] = DEFAULT_SOURCE_SUFFIXES,
    include_resources_manifest: bool = True,
) -> dict[str, object]:
    """Build configured CybSim bundles and return the manifest dictionary."""
    repo_root = repo_root.resolve()
    cybsim_root = cybsim_root.resolve()
    out_dir = out_dir.resolve()

    if not cybsim_root.is_dir():
        raise FileNotFoundError(f"CybSim root does not exist: {cybsim_root}")
    if not (cybsim_root / "package.mo").is_file():
        raise FileNotFoundError(f"CybSim package.mo not found: {cybsim_root / 'package.mo'}")

    out_dir.mkdir(parents=True, exist_ok=True)
    for stale_bundle in out_dir.glob("*.txt"):
        stale_bundle.unlink()
    for stale_file in (out_dir / "manifest.json", out_dir / "INDEX.md"):
        if stale_file.exists():
            stale_file.unlink()

    suffixes = normalize_suffixes(source_suffixes)
    pyx_git = collect_git_provenance(repo_root)
    cybsim_git = collect_git_provenance(cybsim_root)
    if Path(str(pyx_git["root"])).resolve() == Path(str(cybsim_git["root"])).resolve():
        raise RuntimeError("PyxCybSim and CybSim must resolve to independent Git repositories.")
    package_order_analysis = analyze_package_orders(cybsim_root)
    manifest: dict[str, object] = {
        "repo_root": str(repo_root),
        "cybsim_root": str(cybsim_root),
        "output_dir": str(out_dir),
        "provenance_schema": PROVENANCE_SCHEMA_VERSION,
        "git": {
            "pyxcybsim": pyx_git,
            "cybsim": cybsim_git,
        },
        "source_suffixes": list(suffixes),
        "bundle_policy": (
            "Modelica source and package-order metadata are bundled as text. "
            "Binary resources are manifest-only."
        ),
        "bundles": [],
        "resources": collect_resource_manifest(cybsim_root) if include_resources_manifest else [],
        "diagnostics": list(package_order_analysis.diagnostics),
        "package_order_resolutions": list(package_order_analysis.resolutions),
    }

    assigned: set[str] = set()
    manifest_bundles: list[dict[str, object]] = []

    for spec in specs:
        files = collect_files(
            root=cybsim_root,
            include_globs=spec.include_globs,
            exclude_globs=spec.exclude_globs,
            source_suffixes=spec.source_suffixes or suffixes,
        )
        unique_files: list[Path] = []
        for file in files:
            rel = file.relative_to(cybsim_root).as_posix()
            if spec.allow_duplicates or rel not in assigned:
                unique_files.append(file)
                assigned.add(rel)
        if not unique_files:
            continue
        bundle_path = out_dir / f"{spec.name}.txt"
        write_text(bundle_path, build_bundle_text(cybsim_root, unique_files))
        manifest_bundles.append(
            build_manifest_entry(cybsim_root, spec.name, spec.description, unique_files)
        )

    remaining: list[Path] = []
    for file in sorted(cybsim_root.rglob("*"), key=lambda p: p.relative_to(cybsim_root).as_posix().lower()):
        if not file.is_file():
            continue
        if suffixes and file.suffix.lower() not in suffixes:
            continue
        rel = file.relative_to(cybsim_root).as_posix()
        if rel in assigned:
            continue
        if matches_any(file, DEFAULT_EXCLUDES, cybsim_root):
            continue
        remaining.append(file)

    if remaining:
        bundle_name = "99_unassigned_modelica_sources"
        description = (
            "CybSim text sources matching the suffix policy but not assigned to "
            "the main logical bundles. Review whether they need a dedicated bundle."
        )
        write_text(out_dir / f"{bundle_name}.txt", build_bundle_text(cybsim_root, remaining))
        manifest_bundles.append(
            build_manifest_entry(cybsim_root, bundle_name, description, remaining)
        )

    manifest["bundles"] = manifest_bundles
    write_text(out_dir / "manifest.json", json.dumps(manifest, indent=2, ensure_ascii=False))
    write_text(
        out_dir / "INDEX.md",
        build_index_markdown(
            repo_root=repo_root,
            cybsim_root=cybsim_root,
            output_dir=out_dir,
            manifest=manifest,
        ),
    )
    return manifest


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Build compact text bundles for the external CybSim Modelica library, "
            "preserving explicit FILE boundaries for LLM/code-review workflows."
        )
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=None,
        help="PyxCybSim repository root. Defaults to the parent of scripts/.",
    )
    parser.add_argument(
        "--cybsim-root",
        type=Path,
        default=None,
        help="CybSim library root. Defaults to <repo-root>/CybSim.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Output directory. Defaults to <repo-root>/artifacts/cybsim_sources_bundles.",
    )
    parser.add_argument(
        "--source-suffix",
        action="append",
        default=None,
        help="Source suffix to consider for unassigned scanning. May be repeated.",
    )
    parser.add_argument(
        "--include-docs",
        action="store_true",
        default=True,
        help="Include root README.md in the root bundle. Default: enabled.",
    )
    parser.add_argument(
        "--no-docs",
        action="store_true",
        help="Do not include README/documentation files in bundles.",
    )
    parser.add_argument(
        "--include-backups",
        action="store_true",
        help="Also include *.bak-mo files in a dedicated backup bundle.",
    )
    parser.add_argument(
        "--no-resources-manifest",
        action="store_true",
        help="Do not list CybSim/Resources files in manifest.json.",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> None:
    args = parse_args(argv)
    repo_root = args.repo_root.resolve() if args.repo_root is not None else Path(__file__).resolve().parents[1]
    cybsim_root = args.cybsim_root.resolve() if args.cybsim_root is not None else repo_root / "CybSim"
    out_dir = (
        args.output_dir.resolve()
        if args.output_dir is not None
        else repo_root / "artifacts" / "cybsim_sources_bundles"
    )
    include_docs = bool(args.include_docs and not args.no_docs)

    if args.source_suffix:
        source_suffixes = normalize_suffixes(args.source_suffix)
    else:
        source_suffixes = DEFAULT_SOURCE_SUFFIXES + (BACKUP_SOURCE_SUFFIXES if args.include_backups else ())

    specs = make_cybsim_bundle_specs(
        include_docs=include_docs,
        include_backups=bool(args.include_backups),
    )
    manifest = build_cybsim_bundles(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        out_dir=out_dir,
        specs=specs,
        source_suffixes=source_suffixes,
        include_resources_manifest=not args.no_resources_manifest,
    )
    print(f"CybSim bundles generated in: {out_dir}")
    print(f"Index generated in: {out_dir / 'INDEX.md'}")
    print(f"Bundles: {len(manifest.get('bundles', []))}")
    print(f"Resources listed: {len(manifest.get('resources', []))}")
    print(f"Diagnostics: {len(manifest.get('diagnostics', []))}")


if __name__ == "__main__":
    main()
