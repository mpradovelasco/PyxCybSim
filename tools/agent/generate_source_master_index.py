"""Generate the readable SOURCE root index from exact candidate/material records."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import quote


def lgpl_binary_paths(payload: dict, prefixes: tuple[str, ...]) -> list[str]:
    """Separate the delivered LGPL libraries from accompanying proprietary CRTs."""
    return [name for name in sorted(payload) if any(name.startswith(prefix) for prefix in prefixes)
            and Path(name).suffix.lower() in {".dll", ".pyd", ".exe", ".lib", ".so"}
            and not re.match(r"(?:msvcp|vcruntime|vccorlib|concrt|vcamp|vcomp|api-ms-win|ucrtbase)", Path(name).name, re.I)]


def producer_recipes(files: dict) -> list[str]:
    selected = []
    for family, required_files in (
        ("pyfmi-2.22.0-", ("recipe.yaml", "rendered_recipe.yaml", "build.bat", "static.patch", "no_distutils.patch")),
        ("assimulo-3.6.0-", ("meta.yaml", "bld.bat", "link.patch", "no_distutils.patch")),
    ):
        prefix = "dist/l7-r2-native-source-evidence/conda-recipes/" + family
        names = [name for name in sorted(files) if name.startswith(prefix)]
        for required in required_files:
            if not any(name.endswith("/recipe/" + required) for name in names):
                raise ValueError(f"Missing producer recipe {family}{required}")
        selected.extend(names)
    return selected


def generate(candidate_dir: Path, recipe_file: Path, output: Path) -> dict:
    candidate = json.loads((candidate_dir / "release-candidate.json").read_bytes())
    manifest = json.loads((candidate_dir / "portable-manifest.json").read_bytes())
    recipe = json.loads(recipe_file.read_bytes())
    if recipe["candidate"] != candidate["candidate"] or recipe["artifacts"] != {
        role: candidate["artifacts"][role] for role in ("D1", "D2")
    }:
        raise ValueError("Source recipe belongs to a different candidate")
    files = recipe["files"]
    recipes = producer_recipes(files)
    payload = {entry["path"]: entry for entry in manifest["files"]}
    groups = (
        ("Qt / PySide6 / Shiboken 6.11.3 · LGPL-3.0", ("app/PySide6/", "app/shiboken6/"), (
            "dist/l7-r2-native-source-evidence/qt-everywhere-src-6.11.3.tar.xz",
            "dist/l7-r2-native-source-evidence/pyside-setup-everywhere-src-6.11.3.tar.xz",
            "licenses/qt/LGPL-3.0-only.txt", "REPLACING-QT.md",
            "doc/validation/l7_r4_native_materials.md")),
        ("PyFMI 2.22.0 · LGPL-3.0", ("app/pyfmi/",), (
            "dist/l7-r2-native-source-evidence/PyFMI-2.22.0.tar.gz", "app/pyfmi/LICENSE",
            "tools/agent/build_release_candidate.py", "packaging/build_portable.py",
            "packaging/patches/fmilib-3.0.4-minizip-zip64.patch", "doc/validation/l7_r4_native_materials.md")),
        ("Assimulo 3.6.0, DASP3 LGPL-3.0 y GLIMDA LGPL-2.1-or-later (opción LGPL-3.0)", ("app/assimulo/",), (
            "dist/l7-r2-native-source-evidence/Assimulo-3.6.0.tar.gz", "app/assimulo/LICENSE",
            "app/assimulo/thirdparty/dasp3/LICENSE_DASP3", "app/assimulo/thirdparty/glimda/LICENSE_GLIMDA",
            "doc/validation/l7_r4_native_materials.md")),
        ("GNU libiconv/libcharset 1.17.1 (base GNU 1.17) · LGPL-2.1-or-later · Section 6.a", (
            "app/lxml/etree.cp312-win_amd64.pyd", "app/lxml/objectify.cp312-win_amd64.pyd"), (
            "dist/l7-r4-lxml-correspondence/sources/GNU-libiconv-1.17.1-880a1fa8.zip",
            "dist/l7-r4-lxml-correspondence/sources/lxml-6.1.3-source-f9e4999.zip",
            "dist/l7-r4-lxml-correspondence/sources/winlibs-producer-2026.05.17-4e8ae01.zip",
            "dist/l7-r4-lxml-build-inputs/sources/libxml2-2.11.9-c8797dc3.zip",
            "dist/l7-r4-lxml-correspondence/sources/libxslt-1.1.45-c0076eaa.zip",
            "dist/l7-r4-lxml-correspondence/sources/zlib-1.3.2-0089522e.zip",
            "dist/l7-r4-lxml-build-inputs/preparation-materials/producer-libiconv-RAW.patch",
            "packaging/patches/libxslt-1.1.45-security.patch", "packaging/patches/zlib-1.3.2-gzwrite.patch",
            "tools/agent/build_lxml_native.py", "packaging/lxml_native_runtime.json",
            "app/lxml/includes/libxslt/xsltInternals.h", "app/lxml/NATIVE-BUILD.json",
            "app/lxml/licenses/libiconv/source/COPYING.LIB",
            "app/lxml/licenses/libiconv/source/libcharset/COPYING.LIB", "REPLACING-LXML.md",
            "notes/agent-runs/2026-11-17/l7-r4-lxml-relink-runtime.json")),
    )
    lines = ["# MANIFEST — Fuentes, licencias y reconstrucción", "",
        f"Candidato: **{candidate['candidate']}**. Fuente de presentación/empaquetado: `{candidate['source']['revision']}`.", "",
        "Este índice acompaña a D1/D2. Las identidades nativas RC9 se conservan; las recetas y recibos históricos",
        "identifican sus fuentes y toolchains originales, no una compilación nativa nueva del candidato.", "",
        "`candidate.json` fija los hashes de D1/D2; `shipped-inventory.json` enumera los componentes entregados;",
        "`source-index.json` fija cada material por path, tamaño, hash, origen y función. Los paths binarios",
        "de abajo son rutas en D1/D2; sus fuentes y documentación enlazadas sí están dentro de este ZIP.", "",
        "## Condiciones y alcance", "",
        "La vía elegida para libiconv/libcharset estáticas es **LGPL-2.1 Sección 6.a**. Se entregan fuentes",
        "completas, cambios efectivos, headers, herramientas propias e información de reconstrucción/relink;",
        "el relink real está documentado. Compiladores/SDK propietarios se obtienen por separado.",
        "El wheel lxml de referencia es un input binario del receptor, no fuente ni runtime corregido:",
        "antes de usar la rueda derivada se sustituyen el par PYD, header y avisos siguiendo REPLACING-LXML.md.",
        "Los términos Microsoft no restringen los derechos de modificación, depuración, reemplazo o relink",
        "que LGPL y la ley aplicable permiten. El lanzador no exige hashes/firma del productor para esas bibliotecas.", ""]
    if recipe.get("post_build_tools_revision"):
        lines.extend(["Exportador/documentación corregidos después del build: `" + recipe["post_build_tools_revision"] + "`.",
                      "El índice registra esa procedencia separada. No cambia la fuente GUI ni los binarios del candidato.", ""])
    linked = set()
    mapped = {}
    for title, prefixes, materials in groups:
        binaries = lgpl_binary_paths(payload, prefixes)
        if not binaries:
            raise ValueError(f"No delivered libraries for {title}")
        lines.extend(["## " + title, "", "### Bibliotecas entregadas (rutas D1/D2)", ""])
        for name in binaries:
            lines.append(f"- `{name}` — SHA-256 `{payload[name]['sha256']}`")
        lines.extend(["", "### Fuentes, modificaciones, recetas, licencia y reemplazo", ""])
        for name in materials:
            if name not in files:
                raise ValueError(f"Missing corresponding material: {name}")
            linked.add(name)
            lines.append(f"- [{name}](materials/{quote(name, safe='/')}) — SHA-256 `{files[name]['sha256']}`")
        mapped[title] = binaries
        lines.append("")
    # Producer recipes are part of the deliverable, not just upstream homepages.
    lines.extend(["## Recetas y patches completos PyFMI/Assimulo", ""])
    for name in recipes:
        linked.add(name)
        lines.append(f"- [{name}](materials/{quote(name, safe='/')}) — `{files[name]['sha256']}`")
    lines.extend(["", "## Microsoft y otros componentes", "",
        "Los DLL Microsoft discretos y CRT/UCRT estáticos no se presentan como software LGPL ni se ofrece",
        "su código fuente propietario. THIRD_PARTY_NOTICES.md y el registro jurídico separan atribución,",
        "origen y condiciones del receptor. El inventario y los recibos nativos identifican cada copia.", ""])
    for name in ("THIRD_PARTY_NOTICES.md", "LICENSE", "doc/legal/LicYDist.md",
                 "doc/legal/rc9_licensing_compliance_decision.md"):
        if name not in files:
            raise ValueError(f"Missing delivery record: {name}")
        linked.add(name)
        lines.append(f"- [{name}](materials/{quote(name, safe='/')}) — `{files[name]['sha256']}`")
    lines.extend(["", "Las fuentes completas Qt/Assimulo pueden incluir material no seleccionado como binario.",
        "Los recibos históricos preservan su ámbito; no implican que cada módulo de sus árboles se entregue.",
        "El inventario machine-readable conserva el resto de fuentes/avisos sin duplicarlos aquí.",
        "El cierre de calificación y el recibo SHA-256 de este ZIP se conservan por separado, para evitar autorreferencias de hash.", ""])
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write("\n".join(lines))
    return {"status": "PASS", "component_groups": mapped, "material_links": len(linked),
            "sha256": hashlib.sha256(output.read_bytes()).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate-dir", type=Path, required=True)
    parser.add_argument("--recipe", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(generate(args.candidate_dir, args.recipe, args.out)))


if __name__ == "__main__":
    main()
