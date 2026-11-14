"""Inspect, update or verify the reviewed PyxCybSim prompt projection."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
from difflib import unified_diff
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[2]
if __name__ == "__main__":
    # Load source even after a same-second, same-size manifest or pin change.
    sys.dont_write_bytecode = True
    sys.pycache_prefix = str(Path(tempfile.gettempdir()) / f"pyxcybsim-{uuid4()}")
    sys.stdout.reconfigure(encoding="utf-8")
    sys.path.insert(0, str(ROOT))

from core.llm.generate_prompt_projection import (  # noqa: E402
    inspect_sources,
    markdown_sections,
    pin_bytes,
    render_projection,
    sha,
)

MANIFEST, PROJECTION, PIN = (
    "prompt_manifest.py", "prompt_projection.json", "_prompt_projection_pin.py",
)
LOCK = ".prompt_projection_update"
SOURCE_TABLES = ("SOURCES", "FLOW_SOURCES")


def _load_recipe(data: bytes, filename: str):
    """Read the reviewed recipe without running code during inspection."""
    tree = ast.parse(data, filename=filename)
    tables = (*SOURCE_TABLES, "FAMILIES")
    required = {*tables, "VERSION", "SOURCE_REVISION"}
    recipe, dictionaries = {}, {}
    for index, node in enumerate(tree.body):
        match node:
            case ast.Expr(value=ast.Constant(value=str())) if index == 0:
                continue  # Module docstring.
            case ast.ImportFrom(module="__future__", names=[ast.alias(name="annotations", asname=None)], level=0):
                continue
            case ast.Assign(targets=[ast.Name(id=name)], value=value) if name in required and name not in recipe:
                if name in tables:
                    if not isinstance(value, ast.Dict):
                        raise ValueError(f"invalid_manifest_table:{name}")
                    keys = [ast.literal_eval(key) for key in value.keys]
                    if any(not isinstance(key, str) for key in keys) or len(keys) != len(set(keys)):
                        raise ValueError(f"invalid_manifest_keys:{name}")
                    dictionaries[name] = dict(zip(keys, value.values, strict=True))
                recipe[name] = ast.literal_eval(value)
            case ast.Expr(value=ast.Call(
                func=ast.Attribute(value=ast.Name(id="FAMILIES"), attr="update"), args=[], keywords=keywords,
            )) if isinstance(recipe.get("FAMILIES"), dict):
                for binding in keywords:
                    if binding.arg is None or binding.arg in recipe["FAMILIES"]:
                        raise ValueError("invalid_manifest_keys:FAMILIES")
                    recipe["FAMILIES"][binding.arg] = ast.literal_eval(binding.value)
            case _:
                raise ValueError(f"unsupported_manifest_statement:{node.lineno}")
    if required - recipe.keys():
        raise ValueError(f"missing_manifest_fields:{','.join(sorted(required - recipe.keys()))}")
    return recipe, dictionaries


def _inspect(root: Path, data: bytes, *, strict: bool):
    manifest_path = str(root / "core/llm" / MANIFEST)
    recipe, dictionaries = _load_recipe(data, manifest_path)
    entries = inspect_sources(root, *(recipe[name] for name in (*SOURCE_TABLES, "FAMILIES")),
                              require_pins=strict)
    for family, labels in {
        "python": ("module_create_python", "module_extend_python", "module_review_python"),
        "notebook": ("notebook_edit",),
    }.items():
        if family in recipe["FAMILIES"]:
            for label in labels:
                if label not in entries:
                    raise ValueError(f"missing_intent_projection:{family}:{label}")
    generated = render_projection(entries, recipe["VERSION"], recipe["SOURCE_REVISION"])
    return recipe["FAMILIES"], dictionaries, entries, generated


def _repin(data: bytes, dictionaries, entries) -> bytes:
    """Replace only reviewed SHA literals, using UTF-8 byte offsets from the AST."""
    lines = data.splitlines(keepends=True)
    for table in SOURCE_TABLES:
        selected = dictionaries[table]
        for label, spec in selected.items():
            entry = entries[label]
            if entry.expected == entry.observed:
                continue
            if not isinstance(spec, ast.Tuple) or len(spec.elts) < 2:
                raise ValueError(f"invalid_manifest_hash_literal:{label}")
            token = spec.elts[1]
            if not isinstance(token, ast.Constant) or token.value != entry.expected:
                raise ValueError(f"invalid_manifest_hash_literal:{label}")
            line = lines[token.lineno - 1]
            start, end = token.col_offset, token.end_col_offset
            old = entry.expected.encode("ascii")
            if token.lineno != token.end_lineno or line[start:end] not in (b'"' + old + b'"', b"'" + old + b"'"):
                raise ValueError(f"invalid_manifest_hash_literal:{label}")
            lines[token.lineno - 1] = line[:start + 1] + entry.observed.encode("ascii") + line[end - 1:]
    return b"".join(lines)


def _read_installed(data: bytes, pin: bytes):
    # Verify the whole resource before using it as the reviewed diff baseline.
    if pin != pin_bytes(data):
        raise ValueError("projection_pin_mismatch:prompt_projection.json:_prompt_projection_pin.py")
    projection = json.loads(data)
    if (not isinstance(projection, dict) or set(projection) != {"version", "source_revision", "entries"}
            or not isinstance(projection["version"], str)
            or not isinstance(projection["source_revision"], str)
            or not re.fullmatch(r"[0-9a-f]{40}", projection["source_revision"])
            or not isinstance(projection["entries"], dict)
            or "project_contract" not in projection["entries"]):
        raise ValueError("invalid_installed_projection")
    for label, entry in projection["entries"].items():
        if (not isinstance(entry, dict) or set(entry) != {"path", "source_hash", "body_hash", "body"}
                or not all(isinstance(value, str) for value in entry.values())
                or not re.fullmatch(r"[0-9a-f]{64}", entry["source_hash"])):
            raise ValueError(f"invalid_installed_entry:{label}")
        if sha(entry["body"]) != entry["body_hash"]:
            raise ValueError(f"prompt_body_hash_mismatch:{label}")
    return projection


def _report(root: Path, entries, old, new, section_labels) -> bool:
    changed = False
    for label in sorted(old["entries"].keys() | entries.keys()):
        previous = old["entries"].get(label)
        current = entries.get(label)
        before = previous["body"] if previous else ""
        after = current.body if current else ""
        if current:
            print(f"{label} [{current.path}] expected={current.expected} observed={current.observed}")
        else:
            print(f"{label} [{previous['path']}] removed")
        if not previous or not current or before != after or previous["path"] != current.path:
            changed = True
            print("  PROJECTED CONTENT CHANGED — REVIEW REQUIRED")
            if label in section_labels or before.startswith("## "):
                old_sections = markdown_sections(before, label)
                new_sections = markdown_sections(after, label)
                for title in dict.fromkeys((*old_sections, *new_sections)):
                    if old_sections.get(title) != new_sections.get(title):
                        status = "added" if title not in old_sections else "removed" if title not in new_sections else "changed"
                        print(f"  {status}: {title}")
            else:
                print("  changed flow selection" if previous and current else "  added or removed flow selection")
            if previous and current and previous["path"] != current.path:
                print(f"  previous path: {previous['path']}")
            sys.stdout.writelines(unified_diff(before.splitlines(keepends=True),
                                               after.splitlines(keepends=True),
                                               f"installed/{label}", f"proposed/{label}"))
        elif current.expected != current.observed or previous["source_hash"] != current.observed:
            print("  SOURCE CHANGED / PROJECTED CONTENT UNCHANGED")
        else:
            print("  unchanged")
    for field in ("version", "source_revision"):
        if old[field] != new[field]:
            print(f"{field}: {old[field]} -> {new[field]}")
    registered = {entry.path for entry in entries.values()}
    for path in sorted((root / ".github/prompts").glob("*.prompt.md")):
        name = path.relative_to(root).as_posix()
        if name not in registered:
            print(f"Unregistered prompt (present only): {name}")
    return changed


def _check_catalog(root: Path, projection, families):
    from core.llm import contracts as c
    from core.llm import prompts

    if Path(prompts.__file__).resolve().parent != root / "core/llm":
        raise ValueError(f"unexpected_prompt_catalog_origin:{prompts.__file__}")
    catalog = prompts.PromptCatalog()
    if catalog.list_families() != tuple(families):
        raise ValueError("installed_prompt_family_inventory_mismatch")
    for artifact, supported in prompts._ARTIFACT_FAMILIES.items():
        for family in supported:
            if family not in families:
                raise ValueError(f"missing_artifact_prompt_family:{artifact}:{family}")
    persona = c.Persona("projection_check", "1", "Projection check", "Persona check",
                        tuple(c.Intent), "context", "output", c.Provenance("check", "", ""))
    for family, members in families.items():
        for intent in c.Intent:
            selected = catalog.select(family, intent)
            if family == "python":
                expected = ({c.Intent.CREATE: "module_create_python", c.Intent.REFINE: "module_extend_python"}
                            .get(intent, "module_review_python"),)
            elif family == "notebook" and intent is c.Intent.REFINE:
                expected = (*members, "notebook_edit")
            else:
                expected = members
            if tuple(item.label for item in selected) != ("project_contract", *expected):
                raise ValueError(f"installed_prompt_selection_mismatch:{family}:{intent}")
            value = prompts.compose(question="Projection check", persona=persona, custom_system="",
                                    prompts=selected)
            system = prompts.PRODUCT_POLICY + "\n" + "\n".join(
                f"PROJECT PROMPT {item.label} [{item.path}; {item.version}; {item.source_hash}]\n"
                f"{projection['entries'][item.label]['body']}" for item in selected)
            if not value.system.startswith(system + "\nPERSONA (") or len(value.prompt_hashes) != len(selected) + 3:
                raise ValueError(f"installed_prompt_composition_mismatch:{family}:{intent}")


def _verify_generated(root: Path, values):
    families, _, _, generated = _inspect(root, values[MANIFEST], strict=True)
    if values[PROJECTION] != generated:
        raise ValueError("projection_not_reproducible:prompt_projection.json")
    return families, _read_installed(generated, values[PIN])


def _install(root: Path, directory: Path, original, proposed) -> list[str]:
    modified = [name for name in proposed if proposed[name] != original[name]]
    if not modified:
        _verify_generated(root, original)
        return modified
    staging = directory / LOCK
    staging.mkdir()
    cleanup = True
    attempted = []
    try:
        for name in modified:
            for suffix, data in (("before", original[name]), ("after", proposed[name])):
                target = staging / f"{name}.{suffix}"
                target.write_bytes(data)
                shutil.copymode(directory / name, target)
        _verify_generated(root, proposed)
        for name, data in original.items():
            if (directory / name).read_bytes() != data:
                raise ValueError(f"concurrent_projection_change:{name}")
        for name in modified:
            if (directory / name).read_bytes() != original[name]:
                raise ValueError(f"concurrent_projection_change:{name}")
            attempted.append(name)
            os.replace(staging / f"{name}.after", directory / name)
        installed = {name: (directory / name).read_bytes() for name in proposed}
        for name, data in proposed.items():
            if installed[name] != data:
                raise ValueError(f"concurrent_projection_change:{name}")
        _verify_generated(root, installed)
    except BaseException as exc:
        conflicts = []
        for name in reversed(attempted):
            destination = directory / name
            try:
                data = destination.read_bytes()
                if data == original[name]:
                    continue
                if data != proposed[name]:
                    conflicts.append(name)
                    continue
                os.replace(staging / f"{name}.before", destination)
            except OSError:
                conflicts.append(name)
        if conflicts:
            # Preserve concurrent edits and keep the remaining backups for recovery.
            cleanup = False
            raise ValueError(f"prompt_projection_rollback_incomplete:{','.join(conflicts)}:{staging}") from exc
        raise
    finally:
        if cleanup:
            shutil.rmtree(staging)
    return modified


def main(argv: list[str] | None = None, *, root: Path = ROOT) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--report", action="store_true", help="Show source metadata and projected diff.")
    modes.add_argument("--update", action="store_true", help="Refresh registered pins and generated resources.")
    modes.add_argument("--check", action="store_true", help="Verify reproducibility and installed behavior.")
    parser.add_argument("--acknowledge", metavar="SHA256", help="Approve the exact candidate shown by --report.")
    args = parser.parse_args(argv)
    if args.acknowledge is not None and not args.update:
        parser.error("--acknowledge requires --update")
    try:
        root = root.resolve()
        directory = root / "core/llm"
        if directory.resolve() != directory or (directory / LOCK).exists():
            raise ValueError(f"unsafe_or_locked_projection_directory:{directory}")
        current = {}
        for name in (MANIFEST, PROJECTION, PIN):
            path = directory / name
            if path.resolve() != path:
                raise ValueError(f"unsafe_projection_file:{path}")
            current[name] = path.read_bytes()
        if args.check:
            families, projection = _verify_generated(root, current)
            _check_catalog(root, projection, families)
            print("prompt_projection: PASS")
            return 0

        old = _read_installed(current[PROJECTION], current[PIN])
        _, dictionaries, entries, generated = _inspect(root, current[MANIFEST], strict=False)
        changed = _report(root, entries, old, json.loads(generated), dictionaries["SOURCES"])
        token = hashlib.sha256(current[PROJECTION] + b"\0" + current[MANIFEST] + b"\0" + generated).hexdigest()
        if changed:
            print(f"Review SHA256: {token}")
        if args.report:
            return 0
        if changed and args.acknowledge != token:
            raise ValueError("review_required: rerun --report and pass its SHA256 to --update --acknowledge")
        proposed = {
            MANIFEST: _repin(current[MANIFEST], dictionaries, entries),
            PROJECTION: generated,
            PIN: pin_bytes(generated),
        }
        modified = _install(root, directory, current, proposed)
        for name in modified:
            print(f"Modified: core/llm/{name}")
        print("prompt_projection: UPDATED" if modified else "prompt_projection: UNCHANGED")
        return 0
    except (OSError, ValueError, KeyError, TypeError, SyntaxError) as exc:
        print(f"prompt_projection: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
