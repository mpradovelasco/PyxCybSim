# build_sources_bundles.py
#
# python .\scripts\build_sources_bundles.py
#
# El script producirá en artifacts/sources_bundles/:
#
# 01_foundations.txt
# 02_domain_models.txt
# 03_scenarios_inputs.txt
# 04_scenarios_execution.txt
# 05_metrics_r.txt
# 07_tests.txt
# 99_unassigned.txt si procede
# manifest.json
# INDEX.md
#

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class BundleSpec:
    name: str
    description: str
    include_globs: tuple[str, ...]
    exclude_globs: tuple[str, ...] = ()


DEFAULT_EXCLUDES = (
    "**/__pycache__/**",
    "**/.ipynb_checkpoints/**",
    "**/.pytest_cache/**",
    "**/.ruff_cache/**",
    "**/.git/**",
    "**/.venv/**",
    "**/venv/**",
    "**/artifacts/**",
)


def matches_any(path: Path, patterns: Iterable[str], root: Path) -> bool:
    rel = path.relative_to(root).as_posix()
    for pattern in patterns:
        if Path(rel).match(pattern):
            return True
    return False


def collect_files(
    root: Path,
    include_globs: Iterable[str],
    exclude_globs: Iterable[str],
) -> list[Path]:
    files: list[Path] = []
    for file in root.rglob("*.py"):
        if not file.is_file():
            continue
        if matches_any(file, exclude_globs, root):
            continue
        if matches_any(file, include_globs, root):
            files.append(file)
    return sorted(files, key=lambda p: p.relative_to(root).as_posix().lower())


def build_bundle_text(root: Path, files: list[Path]) -> str:
    parts: list[str] = []
    for file in files:
        rel = file.relative_to(root).as_posix()
        header = (
            "=" * 80 + "\n"
            f"FILE: {rel}\n"
            + "=" * 80 + "\n"
        )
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
                "Abstracciones y utilidades base: API pública mínima, unidades, "
                "infraestructura LTI/NL/híbrida y utilidades matemáticas de modelos."
            ),
            include_globs=(
                "core/__init__.py",
                "core/api.py",
                "core/ownSetting/*.py",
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
            name="02_domain_models",
            description=(
                "Modelos científicos concretos implementados sobre la infraestructura base."
            ),
            include_globs=(
                "core/models_py/models/*.py",
            ),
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
            name="04_scenarios_execution",
            description=(
                "Ejecución y orquestación de simulaciones: engines, runners, sweeps, "
                "study API, datasets y compilación declarativa."
            ),
            include_globs=(
                "core/scenarios/__init__.py",
                "core/scenarios/engines/*.py",
                "core/scenarios/runners.py",
                "core/scenarios/sweeps.py",
                "core/scenarios/study_api.py",
                "core/scenarios/study_compile.py",
                "core/scenarios/montecarlo.py",
                "core/scenarios/datasets.py",
            ),
            exclude_globs=DEFAULT_EXCLUDES,
        ),
        BundleSpec(
            name="05_metrics_r",
            description=(
                "Métricas PK/NCA y puente con R/PKNCA."
            ),
            include_globs=(
                "core/metrics/*.py",
                "core/models_r/*.py",
            ),
            exclude_globs=DEFAULT_EXCLUDES,
        ),
    ]

    if include_llm or include_models_mo:
        include: list[str] = []
        desc_parts: list[str] = []

        if include_llm:
            include.extend(
                [
                    "core/llm/*.py",
                    "core/llm/providers/*.py",
                    "core/llm/tests/*.py",
                ]
            )
            desc_parts.append("infraestructura LLM")

        if include_models_mo:
            include.extend(
                [
                    "core/models_mo/*.py",
                ]
            )
            desc_parts.append("integración Modelica/FMU")

        specs.append(
            BundleSpec(
                name="06_optional_llm_modelica",
                description="Componentes opcionales: " + " y ".join(desc_parts) + ".",
                include_globs=tuple(include),
                exclude_globs=DEFAULT_EXCLUDES,
            )
        )

    if include_tests:
        specs.append(
            BundleSpec(
                name="07_tests",
                description=(
                    "Tests automáticos útiles como contrato funcional y regresión."
                ),
                include_globs=("tests/*.py",),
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


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    out_dir = repo_root / "artifacts" / "sources_bundles"
    out_dir.mkdir(parents=True, exist_ok=True)

    specs = make_bundle_specs(
        include_tests=True,
        include_llm=False,
        include_models_mo=False,
    )

    manifest: dict[str, object] = {
        "repo_root": str(repo_root),
        "output_dir": str(out_dir),
        "bundles": [],
    }

    assigned: set[str] = set()

    for spec in specs:
        files = collect_files(
            root=repo_root,
            include_globs=spec.include_globs,
            exclude_globs=spec.exclude_globs,
        )

        unique_files: list[Path] = []
        for file in files:
            rel = file.relative_to(repo_root).as_posix()
            if rel not in assigned:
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

    remaining = []
    for file in sorted(repo_root.rglob("*.py")):
        if not file.is_file():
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
            "Archivos Python no asignados a los bundles principales; revisar si deben "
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

    print(f"Bundles generados en: {out_dir}")
    print(f"Índice generado en: {out_dir / 'INDEX.md'}")


if __name__ == "__main__":
    main()