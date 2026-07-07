# build_sources_bundles.py
#
# Uso básico:
#   python .\scripts\build_sources_bundles.py
#
# Opciones útiles:
#   python .\scripts\build_sources_bundles.py --include-llm
#   python .\scripts\build_sources_bundles.py --include-modelica
#   python .\scripts\build_sources_bundles.py --no-gui
#   python .\scripts\build_sources_bundles.py --no-tests
#
# El script producirá en artifacts/sources_bundles/:
#
# 01_core_models_and_foundations.txt
# 02_scenarios_experiments_execution.txt
# 03_metrics_r_export.txt
# 04_external_modelica_fmu_optional.txt si se solicita con --include-modelica
# 05_llm_and_tools_optional.txt si se solicita con --include-llm
# 06_gui_workbench.txt si procede
# 07_tests.txt si procede
# 99_unassigned.txt si procede
# manifest.json
# INDEX.md
#

from __future__ import annotations

import argparse
import json
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import Path


@dataclass(frozen=True)
class BundleSpec:
    """Declarative description of one source bundle.

    Parameters
    ----------
    name:
        Bundle file stem, without the ``.txt`` suffix.
    description:
        Human-readable description written to ``manifest.json`` and ``INDEX.md``.
    include_globs:
        Repository-root-relative glob patterns. Patterns are expanded with
        ``Path.glob`` and are therefore anchored at ``repo_root``.
    exclude_globs:
        Repository-root-relative glob patterns used as a final exclusion filter.
    source_suffixes:
        Optional suffix filter for this bundle. If ``None``, the global source
        suffix list passed to ``collect_files`` is used.
    allow_duplicates:
        When True, files may appear in this bundle even if a previous bundle
        already claimed them. Use only for cross-cutting contract surfaces.
    """

    name: str
    description: str
    include_globs: tuple[str, ...]
    exclude_globs: tuple[str, ...] = ()
    source_suffixes: tuple[str, ...] | None = None
    allow_duplicates: bool = False


DEFAULT_SOURCE_SUFFIXES = (
    ".py",
    ".modelspec",
    ".experimentspec",
    # Multi-part suffix used by the Workbench advanced no-code builder layer.
    # This is intentionally not equivalent to including every .json file.
    ".simulationbuilder.json",
)

DEFAULT_EXCLUDES = (
    # Python/runtime caches, both at repository root and nested.
    "__pycache__/**",
    "**/__pycache__/**",
    ".pytest_cache/**",
    "**/.pytest_cache/**",
    ".ruff_cache/**",
    "**/.ruff_cache/**",
    ".mypy_cache/**",
    "**/.mypy_cache/**",
    ".ipynb_checkpoints/**",
    "**/.ipynb_checkpoints/**",
    ".pytest_tmp/**",
    "**/.pytest_tmp/**",
    ".pytest_tmp_selection/**",
    "**/.pytest_tmp_selection/**",
    ".virtual_documents/**",
    "**/.virtual_documents/**",
    # VCS, build products, virtual environments and generated artifacts.
    ".git/**",
    "**/.git/**",
    ".aider*",
    ".aider*/**",
    "**/.aider*/**",
    ".codex/**",
    "**/.codex/**",
    ".agents/**",
    "**/.agents/**",
    ".venv/**",
    "**/.venv/**",
    "venv/**",
    "**/venv/**",
    "build/**",
    "**/build/**",
    "dist/**",
    "**/dist/**",
    "*.egg-info/**",
    "**/*.egg-info/**",
    "artifacts/**",
    "**/artifacts/**",
    "notes/agent-runs/**",
    "**/notes/agent-runs/**",
    "experiments/generated_outputs/**",
    "**/experiments/generated_outputs/**",
    "experiments/tests/*.py",
    "experiments/tests/**/*.py",
    "experiments/tutorial/direct_om_*.py",
    "experiments/tutorial/external_*.py",
    "normalize_notebooks.py",
    # Book/documentation sources and historical archives are intentionally not
    # part of the active implementation/test/tooling source bundles.
    "DocSources/**",
    "**/DocSources/**",
    "doc/**",
    "**/doc/**",
    "DocSources/_minted*/**",
    "**/DocSources/_minted*/**",
    "doc/archive/**",
    "**/doc/archive/**",
    "experiments/archive/**",
    "**/experiments/archive/**",
    "experiments/**/results/**",
    "**/experiments/**/results/**",
    "models/models_mo/fmu/**",
    "**/models/models_mo/fmu/**",
    # Large/generated binary and rendered artifacts.
    "*.ipynb",
    "**/*.ipynb",
    "*.pdf",
    "**/*.pdf",
    "*.png",
    "**/*.png",
    "*.jpg",
    "**/*.jpg",
    "*.jpeg",
    "**/*.jpeg",
    "*.svg",
    "**/*.svg",
    "*.xlsx",
    "**/*.xlsx",
    "*.fmu",
    "**/*.fmu",
)


def normalize_suffixes(suffixes: Iterable[str]) -> tuple[str, ...]:
    """Normalize suffix filters to lower-case strings beginning with a dot."""
    out: list[str] = []
    for suffix in suffixes:
        suffix_norm = suffix.strip().lower()
        if not suffix_norm:
            continue
        if not suffix_norm.startswith("."):
            suffix_norm = f".{suffix_norm}"
        if suffix_norm not in out:
            out.append(suffix_norm)
    return tuple(out)


def matches_any(path: Path, patterns: Iterable[str], root: Path) -> bool:
    """Return True when ``path`` matches any repository-relative pattern."""
    rel = path.relative_to(root).as_posix()
    rel_path = Path(rel)
    for pattern in patterns:
        pattern_norm = pattern.replace("\\", "/")
        if rel_path.match(pattern_norm) or fnmatchcase(rel, pattern_norm):
            return True
    return False


def has_allowed_source_suffix(path: Path, suffixes: Sequence[str]) -> bool:
    """Return True when ``path`` ends with one of the configured suffixes.

    ``Path.suffix`` only returns the final suffix, so it cannot distinguish a
    Workbench builder source such as ``demo.simulationbuilder.json`` from an
    arbitrary JSON file. Matching against the full file name preserves that
    distinction while keeping the existing suffix-filter interface.
    """
    if not suffixes:
        return True
    name = path.name.lower()
    return any(name.endswith(suffix) for suffix in suffixes)


def collect_files(
    root: Path,
    include_globs: Iterable[str],
    exclude_globs: Iterable[str],
    *,
    source_suffixes: Iterable[str] = DEFAULT_SOURCE_SUFFIXES,
) -> list[Path]:
    """Collect text source files matching anchored include globs.

    ``Path.glob`` is used instead of filtering ``root.rglob('*.py')`` so that
    non-Python declarative sources, such as ``*.modelspec``, can be bundled and
    future layers can opt in by adding explicit include globs.
    """
    suffixes = normalize_suffixes(source_suffixes)
    seen: set[str] = set()
    files: list[Path] = []

    for pattern in include_globs:
        pattern_norm = pattern.replace("\\", "/")
        for file in root.glob(pattern_norm):
            if not file.is_file():
                continue
            if not has_allowed_source_suffix(file, suffixes):
                continue
            if matches_any(file, exclude_globs, root):
                continue
            rel = file.relative_to(root).as_posix()
            if rel in seen:
                continue
            seen.add(rel)
            files.append(file)

    return sorted(files, key=lambda p: p.relative_to(root).as_posix().lower())


def build_bundle_text(root: Path, files: list[Path]) -> str:
    parts: list[str] = []
    for file in files:
        rel = file.relative_to(root).as_posix()
        header = "=" * 80 + f"\nFILE: {rel}\n" + "=" * 80 + "\n"
        try:
            content = file.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            content = file.read_text(encoding="utf-8-sig")
        parts.append(header + content.rstrip() + "\n")
    return "\n".join(parts)


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def make_bundle_specs(
    *,
    include_tests: bool = True,
    include_llm: bool = False,
    include_models_mo: bool = False,
    include_gui: bool = True,
) -> list[BundleSpec]:
    specs: list[BundleSpec] = [
        BundleSpec(
            name="01_core_models_and_foundations",
            description=(
                "Foundations and native Python runtime infrastructure: public API, "
                "configuration, units, model primitives, declarative .modelspec "
                "tooling, plus project-owned native model artifacts under "
                "models/models_py."
            ),
            include_globs=(
                "core/__init__.py",
                "core/api.py",
                "core/config/*.py",
                "core/ownSetting/*.py",
                "core/models_py/__init__.py",
                "core/models_py/linmodels.py",
                "core/models_py/nolinmodels.py",
                "core/models_py/hybridmodels.py",
                "core/models_py/linoperators.py",
                "core/models_py/lin2cmp.py",
                "core/models_py/lin3cmp.py",
                "models/models_py/*.modelspec",
                "core/models_py/specs/*.py",
                "models/models_py/*.py",
                "models/models_py/templates/*.py",
            ),
            exclude_globs=DEFAULT_EXCLUDES,
        ),
        BundleSpec(
            name="02_scenarios_experiments_execution",
            description=(
                "Scenario, experiment, execution, runner, sweep, study, dataset, "
                "and declarative .experimentspec implementation and active examples."
            ),
            include_globs=(
                "core/scenarios/*.py",
                "core/scenarios/engines/*.py",
                "core/scenarios/experiment_specs/*.py",
                "core/scenarios/experiment_specs/*.experimentspec",
                "core/scenarios/experiment_specs/**/*.experimentspec",
                "experiments/experiment_specs/tests/*.experimentspec",
                "experiments/tutorial/*.experimentspec",
                "experiments/tutorial/0[1-9]_*.py",
            ),
            exclude_globs=DEFAULT_EXCLUDES
            + (
                "core/scenarios/experiment_specs/test_*.py",
                "core/scenarios/experiment_specs/**/test_*.py",
                "core/scenarios/experiment_specs/tests/*.py",
                "core/scenarios/experiment_specs/tests/**/*.py",
            ),
        ),
        BundleSpec(
            name="03_metrics_r_export",
            description=(
                "PK/NCA metrics, moments, LTI matrix metrics, R integration, and "
                "PKNCA export/wrapper code."
            ),
            include_globs=(
                "core/metrics/*.py",
                "core/models_r/*.py",
            ),
            exclude_globs=DEFAULT_EXCLUDES,
        ),
    ]

    if include_models_mo:
        modelica_excludes = tuple(
            pattern
            for pattern in DEFAULT_EXCLUDES
            if "models/models_mo/fmu" not in pattern
        )
        specs.append(
            BundleSpec(
                name="04_external_modelica_fmu_optional",
                description=(
                    "Optional external Modelica/FMU runtime infrastructure under "
                    "core/models_mo and project-owned external model artifacts under "
                    "models/models_mo."
                ),
                include_globs=(
                    "core/models_mo/*.py",
                    "models/models_mo/**/*.json",
                    "models/models_mo/**/*.html",
                    "models/models_mo/**/*.log",
                    "models/models_mo/**/*.libs",
                    "models/models_mo/**/*.makefile",
                ),
                exclude_globs=modelica_excludes,
                source_suffixes=(".py", ".json", ".html", ".log", ".libs", ".makefile"),
            )
        )

    if include_llm:
        specs.append(
            BundleSpec(
                name="05_llm_and_tools_optional",
                description=(
                    "Optional LLM, operational tooling, scripts, and helper modules "
                    "useful for agent context but outside the scientific runtime core."
                ),
                include_globs=(
                    "core/llm/*.py",
                    "core/llm/providers/*.py",
                    "core/llm/tests/*.py",
                    "core/modules_py/*.py",
                    "tools/**/*.py",
                    "scripts/*.py",
                ),
                exclude_globs=DEFAULT_EXCLUDES,
                source_suffixes=(".py",),
            )
        )

    if include_gui:
        specs.append(
            BundleSpec(
                name="06_gui_workbench",
                description=(
                    "Optional PyxCybSim Workbench GUI layer: PySide6 shell, "
                    "Qt-independent services and viewmodels, widgets, source/artifact "
                    "services, simulation-builder support, and GUI resources."
                ),
                include_globs=(
                    "gui/**/*.py",
                    "gui/**/*.simulationbuilder.json",
                    "gui/**/*.md",
                    "experiments/**/*.simulationbuilder.json",
                ),
                exclude_globs=DEFAULT_EXCLUDES,
                source_suffixes=(".py", ".simulationbuilder.json", ".md"),
            )
        )

    if include_tests:
        specs.append(
            BundleSpec(
                name="07_tests",
                description=("Tests automáticos como contrato funcional y de regresión."),
                include_globs=(
                    "tests/*.py",
                    "tests/**/*.py",
                    "core/**/tests/*.py",
                    "core/**/tests/**/*.py",
                    "core/**/test_*.py",
                ),
                exclude_globs=DEFAULT_EXCLUDES,
            )
        )

    return specs


def build_manifest_entry(
    root: Path,
    bundle_name: str,
    description: str,
    files: list[Path],
) -> dict:
    return {
        "bundle": bundle_name,
        "description": description,
        "n_files": len(files),
        "files": [f.relative_to(root).as_posix() for f in files],
    }


def build_index_markdown(
    *,
    repo_root: Path,
    output_dir: Path,
    manifest: dict,
) -> str:
    lines: list[str] = []

    lines.append("# Sources bundles index")
    lines.append("")
    lines.append(f"- **Repository root:** `{repo_root}`")
    lines.append(f"- **Output directory:** `{output_dir}`")
    lines.append("")

    bundles = manifest.get("bundles", [])
    lines.append("## Summary")
    lines.append("")
    for bundle in bundles:
        name = bundle["bundle"]
        n_files = bundle["n_files"]
        description = bundle.get("description", "")
        lines.append(f"- **{name}** — {n_files} files")
        if description:
            lines.append(f"  - {description}")
    lines.append("")

    for bundle in bundles:
        name = bundle["bundle"]
        n_files = bundle["n_files"]
        description = bundle.get("description", "")
        files = bundle.get("files", [])

        lines.append(f"## {name}")
        lines.append("")
        if description:
            lines.append(description)
            lines.append("")
        lines.append(f"- **Number of files:** {n_files}")
        lines.append(f"- **Bundle file:** `{name}.txt`")
        lines.append("")

        lines.append("### Included files")
        lines.append("")
        for rel in files:
            lines.append(f"- `{rel}`")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Build text bundles from repository source files, preserving explicit "
            "FILE boundaries for LLM/code-review workflows."
        )
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=None,
        help="Repository root. Defaults to the parent of the script directory.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Output directory. Defaults to <repo-root>/artifacts/sources_bundles.",
    )
    parser.add_argument(
        "--no-tests",
        action="store_true",
        help="Do not generate the tests bundle.",
    )
    parser.add_argument(
        "--no-gui",
        action="store_true",
        help="Do not generate the Workbench GUI source bundle.",
    )
    parser.add_argument(
        "--include-llm",
        action="store_true",
        help=(
            "Include optional LLM, tools, and scripts in 05_llm_and_tools_optional."
        ),
    )
    parser.add_argument(
        "--include-llm-tools",
        action="store_true",
        help="Alias for --include-llm.",
    )
    parser.add_argument(
        "--include-modelica",
        action="store_true",
        help=(
            "Include optional Modelica/FMU sources in 04_external_modelica_fmu_optional."
        ),
    )
    parser.add_argument(
        "--source-suffix",
        action="append",
        default=None,
        help=(
            "Source suffix to consider for bundles and 99_unassigned. "
            "May be repeated. Defaults to .py, .modelspec and .experimentspec."
        ),
    )
    return parser.parse_args(argv)


def build_bundles(
    *,
    repo_root: Path,
    out_dir: Path,
    specs: list[BundleSpec],
    source_suffixes: Iterable[str] = DEFAULT_SOURCE_SUFFIXES,
    unassigned_exclude_globs: Iterable[str] = (),
) -> dict[str, object]:
    """Build all configured bundles and return the manifest dictionary."""
    repo_root = repo_root.resolve()
    out_dir = out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    for stale_bundle in out_dir.glob("*.txt"):
        stale_bundle.unlink()
    for stale_index in (out_dir / "manifest.json", out_dir / "INDEX.md"):
        if stale_index.exists():
            stale_index.unlink()

    manifest: dict[str, object] = {
        "repo_root": str(repo_root),
        "output_dir": str(out_dir),
        "source_suffixes": list(normalize_suffixes(source_suffixes)),
        "bundles": [],
    }

    assigned: set[str] = set()

    for spec in specs:
        files = collect_files(
            root=repo_root,
            include_globs=spec.include_globs,
            exclude_globs=spec.exclude_globs,
            source_suffixes=spec.source_suffixes or source_suffixes,
        )

        unique_files: list[Path] = []
        for file in files:
            rel = file.relative_to(repo_root).as_posix()
            if spec.allow_duplicates or rel not in assigned:
                unique_files.append(file)
                assigned.add(rel)

        if not unique_files:
            continue

        bundle_text = build_bundle_text(repo_root, unique_files)
        bundle_path = out_dir / f"{spec.name}.txt"
        write_text(bundle_path, bundle_text)

        manifest["bundles"].append(
            build_manifest_entry(
                repo_root,
                spec.name,
                spec.description,
                unique_files,
            )
        )

    suffixes = normalize_suffixes(source_suffixes)
    remaining: list[Path] = []
    for file in sorted(repo_root.rglob("*")):
        if not file.is_file():
            continue
        if not has_allowed_source_suffix(file, suffixes):
            continue
        rel = file.relative_to(repo_root).as_posix()
        if rel in assigned:
            continue
        if matches_any(file, DEFAULT_EXCLUDES, repo_root):
            continue
        if matches_any(file, unassigned_exclude_globs, repo_root):
            continue
        remaining.append(file)

    if remaining:
        bundle_name = "99_unassigned"
        description = (
            "Archivos fuente no asignados a los bundles principales; revisar si deben "
            "reubicarse o si conviene crear un bundle temático adicional."
        )
        bundle_text = build_bundle_text(repo_root, remaining)
        bundle_path = out_dir / f"{bundle_name}.txt"
        write_text(bundle_path, bundle_text)

        manifest["bundles"].append(
            build_manifest_entry(
                repo_root,
                bundle_name,
                description,
                remaining,
            )
        )

    manifest_path = out_dir / "manifest.json"
    write_text(manifest_path, json.dumps(manifest, indent=2, ensure_ascii=False))

    index_md = build_index_markdown(
        repo_root=repo_root,
        output_dir=out_dir,
        manifest=manifest,
    )
    write_text(out_dir / "INDEX.md", index_md)

    return manifest


def main(argv: Sequence[str] | None = None) -> None:
    args = parse_args(argv)

    repo_root = (
        args.repo_root.resolve()
        if args.repo_root is not None
        else Path(__file__).resolve().parents[1]
    )
    out_dir = (
        args.output_dir.resolve()
        if args.output_dir is not None
        else repo_root / "artifacts" / "sources_bundles"
    )
    source_suffixes = normalize_suffixes(args.source_suffix or DEFAULT_SOURCE_SUFFIXES)

    include_llm_tools = args.include_llm or args.include_llm_tools
    specs = make_bundle_specs(
        include_tests=not args.no_tests,
        include_llm=include_llm_tools,
        include_models_mo=args.include_modelica,
        include_gui=not args.no_gui,
    )
    unassigned_excludes: list[str] = []
    if not args.include_modelica:
        unassigned_excludes.append("core/models_mo/**")
    if not include_llm_tools:
        unassigned_excludes.extend(
            (
                "core/llm/**",
                "core/modules_py/**",
                "tools/**",
                "scripts/**",
            )
        )
    if args.no_gui:
        unassigned_excludes.append("gui/**")
        unassigned_excludes.append("experiments/**/*.simulationbuilder.json")

    manifest = build_bundles(
        repo_root=repo_root,
        out_dir=out_dir,
        specs=specs,
        source_suffixes=source_suffixes,
        unassigned_exclude_globs=unassigned_excludes,
    )

    print(f"Bundles generados en: {out_dir}")
    print(f"Índice generado en: {out_dir / 'INDEX.md'}")
    print(f"Bundles: {len(manifest.get('bundles', []))}")


if __name__ == "__main__":
    main()
