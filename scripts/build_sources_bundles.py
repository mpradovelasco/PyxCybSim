# build_sources_bundles.py
#
# Uso básico:
#   python .\scripts\build_sources_bundles.py
#
# Opciones útiles:
#   python .\scripts\build_sources_bundles.py --include-llm
#   python .\scripts\build_sources_bundles.py --include-modelica
#   python .\scripts\build_sources_bundles.py --no-tests
#
# El script producirá en artifacts/sources_bundles/:
#
# 01_foundations.txt
# 02_model_infrastructure.txt
# 02_declarative_model_specs.txt
# 02_domain_models.txt
# 03_scenarios_inputs.txt
# 04_declarative_experiment_specs.txt
# 04_declarative_experiment_tutorials.txt
# 04_declarative_experiment_tooling.txt
# 04_declarative_experiment_tests.txt
# 04_scenarios_execution.txt
# 05_datasets_export.txt
# 05_metrics_r.txt
# 06_modelica_fmu.txt
# 06_llm.txt
# 07_tests.txt si procede
# 08_agent_tooling.txt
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
    "core/models_mo/models/fmu/**",
    "**/core/models_mo/models/fmu/**",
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
) -> list[BundleSpec]:
    specs: list[BundleSpec] = [
        BundleSpec(
            name="01_foundations",
            description=(
                "API pública mínima, configuración, unidades y utilidades base compartidas."
            ),
            include_globs=(
                "core/__init__.py",
                "core/api.py",
                "core/config/*.py",
                "core/ownSetting/*.py",
                "core/utils/*.py",
                "core/modules_py/*.py",
            ),
            exclude_globs=DEFAULT_EXCLUDES,
        ),
        BundleSpec(
            name="02_model_infrastructure",
            description=(
                "Infraestructura de modelos Python: primitivas LTI, no lineales, "
                "híbridas y operadores lineales."
            ),
            include_globs=(
                "core/models_py/__init__.py",
                "core/models_py/linmodels.py",
                "core/models_py/nolinmodels.py",
                "core/models_py/hybridmodels.py",
                "core/models_py/linoperators.py",
                "core/models_py/lin2cmp.py",
                "core/models_py/lin3cmp.py",
            ),
            exclude_globs=DEFAULT_EXCLUDES,
        ),
        BundleSpec(
            name="02_declarative_model_specs",
            description=(
                "Capa declarativa de especificación de modelos: parser, IR, "
                "diagnósticos, validación, lowering, code generation y "
                "declaraciones .modelspec."
            ),
            include_globs=(
                "core/models_py/specs/*.py",
                "core/models_py/model_specs/*.modelspec",
                "scripts/modelspec_generate.py",
                "tools/agent/generate_model_from_spec.py",
                "tests/test_model_spec_*.py",
                "tests/test_modelspec_*.py",
            ),
            exclude_globs=DEFAULT_EXCLUDES,
        ),
        BundleSpec(
            name="02_domain_models",
            description=(
                "Modelos científicos concretos implementados o generados sobre "
                "la infraestructura base."
            ),
            include_globs=("core/models_py/models/*.py",),
            exclude_globs=DEFAULT_EXCLUDES,
        ),
        BundleSpec(
            name="03_scenarios_inputs",
            description=(
                "Pipeline de regimen y compilación de entradas: dose events, "
                "input options, preprocesado y agrupación por regimen."
            ),
            include_globs=(
                "core/scenarios/dose_events.py",
                "core/scenarios/input_options.py",
                "core/scenarios/input_compiler.py",
                "core/scenarios/preprocess.py",
                "core/scenarios/grouping.py",
            ),
            exclude_globs=DEFAULT_EXCLUDES,
        ),
        BundleSpec(
            name="04_declarative_experiment_specs",
            description=(
                "Implementación de la capa declarativa de especificación de "
                "experimentos in silico: IR, parser, validación, lowering, "
                "binding dinámico y contratos de ejecución declarativa."
            ),
            include_globs=(
                "core/scenarios/experiment_specs/*.py",
                "core/scenarios/experiment_specs/**/*.py",
                "core/scenarios/experiment_specs/*.experimentspec",
                "core/scenarios/experiment_specs/**/*.experimentspec",
            ),
            exclude_globs=DEFAULT_EXCLUDES
            + (
                "core/scenarios/experiment_specs/test_*.py",
                "core/scenarios/experiment_specs/**/test_*.py",
                "core/scenarios/experiment_specs/tests/*",
                "core/scenarios/experiment_specs/tests/**/*",
                "core/scenarios/experiment_specs/**/tests/*",
                "core/scenarios/experiment_specs/**/tests/**/*",
            ),
        ),
        BundleSpec(
            name="04_declarative_experiment_tutorials",
            description=(
                "Fuentes tutoriales activas de la DSL .experimentspec V1.0: "
                "declaraciones y runners Python generados/editables."
            ),
            include_globs=(
                "experiments/tutorial/*.experimentspec",
                "experiments/tutorial/*.py",
            ),
            exclude_globs=DEFAULT_EXCLUDES,
            source_suffixes=(".experimentspec", ".py"),
        ),
        BundleSpec(
            name="04_declarative_experiment_tooling",
            description=(
                "Herramientas de generación y empaquetado relacionadas con la DSL "
                ".experimentspec: runner Python y notebook tutorial."
            ),
            include_globs=(
                "scripts/experimentspec_generate.py",
                "scripts/experimentspec_py_to_notebook.py",
            ),
            exclude_globs=DEFAULT_EXCLUDES,
            source_suffixes=(".py",),
        ),
        BundleSpec(
            name="04_declarative_experiment_tests",
            description=(
                "Tests focales de la DSL .experimentspec: contratos de parser, "
                "validación, lowering, ejecución, IOV, exports, expresiones, "
                "generadores y regresión tutorial."
            ),
            include_globs=(
                "tests/test_experiment_spec_*.py",
                "tests/test_experimentspec_*.py",
            ),
            exclude_globs=DEFAULT_EXCLUDES,
            source_suffixes=(".py",),
        ),
        BundleSpec(
            name="04_scenarios_execution",
            description=(
                "Ejecución y orquestación de simulaciones: engines, runners, sweeps, "
                "study API y datasets."
            ),
            include_globs=(
                "core/scenarios/__init__.py",
                "core/scenarios/engines/*.py",
                "core/scenarios/runners.py",
                "core/scenarios/sweeps.py",
                "core/scenarios/study_api.py",
                "core/scenarios/study_compile.py",
                "core/scenarios/montecarlo.py",
            ),
            exclude_globs=DEFAULT_EXCLUDES,
        ),
        BundleSpec(
            name="05_datasets_export",
            description=(
                "Contratos de datasets y exports: tablas PyxCybSim, NONMEM, "
                "PKNCA y exports dinámicos."
            ),
            include_globs=(
                "core/scenarios/datasets.py",
                "core/scenarios/experiment_specs/datasets.py",
                "tests/test_experiment_spec_datasets.py",
                "tests/test_experiment_spec_dynamic_exports.py",
                "tests/test_pknca_units_resolution.py",
            ),
            exclude_globs=DEFAULT_EXCLUDES,
            source_suffixes=(".py",),
            allow_duplicates=True,
        ),
        BundleSpec(
            name="05_metrics_r",
            description=("Métricas PK/NCA y puente con R/PKNCA."),
            include_globs=(
                "core/metrics/*.py",
                "core/models_r/*.py",
                "experiments/tutorial/calculateNCA.r",
                "tests/test_ltimetrics_terminal_mode.py",
                "tests/test_moments_*.py",
                "tests/test_pknca_helpers.py",
                "tests/test_utils_r_system.py",
            ),
            exclude_globs=DEFAULT_EXCLUDES,
            source_suffixes=(".py", ".r"),
        ),
        BundleSpec(
            name="06_modelica_fmu",
            description=(
                "Integración Modelica/FMU: helpers Python y tests de interfaz/smoke "
                "sin artefactos FMU generados."
            ),
            include_globs=(
                "core/models_mo/*.py",
                "tests/test_fmu_*.py",
                "experiments/tests/SpiOMtest1.py",
                "scripts/example.py",
            ),
            exclude_globs=DEFAULT_EXCLUDES,
            source_suffixes=(".py",),
        ),
        BundleSpec(
            name="06_llm",
            description=("Infraestructura LLM opcional y sus tests focales."),
            include_globs=(
                "core/llm/*.py",
                "core/llm/providers/*.py",
                "core/llm/tests/*.py",
            ),
            exclude_globs=DEFAULT_EXCLUDES,
            source_suffixes=(".py",),
        ),
    ]

    if include_tests:
        specs.append(
            BundleSpec(
                name="07_tests",
                description=("Tests automáticos útiles como contrato funcional y regresión."),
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

    specs.append(
        BundleSpec(
            name="08_agent_tooling",
            description=(
                "Herramientas operativas para agentes: wrappers canónicos, prompts, "
                "instrucciones globales, tareas VS Code y metadatos de validación."
            ),
            include_globs=(
                "scripts/build_sources_bundles.py",
                "normalize_notebooks.py",
                "tools/__init__.py",
                "tools/agent/*.py",
                "tools/agent/README.md",
                ".github/copilot-instructions.md",
                ".github/prompts/*.prompt.md",
                ".github/prompts/README.md",
                "AGENTS.md",
                ".vscode/tasks.json",
                "pyproject.toml",
            ),
            exclude_globs=DEFAULT_EXCLUDES,
            source_suffixes=(".py", ".md", ".json", ".toml"),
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
        "--include-llm",
        action="store_true",
        help=(
            "Backward-compatible no-op: LLM sources are now emitted as the dedicated 06_llm bundle."
        ),
    )
    parser.add_argument(
        "--include-modelica",
        action="store_true",
        help=(
            "Backward-compatible no-op: Modelica/FMU sources are now emitted as "
            "the dedicated 06_modelica_fmu bundle."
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
) -> dict[str, object]:
    """Build all configured bundles and return the manifest dictionary."""
    repo_root = repo_root.resolve()
    out_dir = out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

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
        if suffixes and file.suffix.lower() not in suffixes:
            continue
        rel = file.relative_to(repo_root).as_posix()
        if rel in assigned:
            continue
        if matches_any(file, DEFAULT_EXCLUDES, repo_root):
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

    specs = make_bundle_specs(
        include_tests=not args.no_tests,
        include_llm=args.include_llm,
        include_models_mo=args.include_modelica,
    )

    manifest = build_bundles(
        repo_root=repo_root,
        out_dir=out_dir,
        specs=specs,
        source_suffixes=source_suffixes,
    )

    print(f"Bundles generados en: {out_dir}")
    print(f"Índice generado en: {out_dir / 'INDEX.md'}")
    print(f"Bundles: {len(manifest.get('bundles', []))}")


if __name__ == "__main__":
    main()
