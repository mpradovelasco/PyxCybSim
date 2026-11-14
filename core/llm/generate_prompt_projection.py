"""Reproduce installed prompt resources from the reviewed authoring recipe."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class SourceProjection:
    path: str
    expected: str
    observed: str
    body: str


def _nonempty_text(value):
    return isinstance(value, str) and bool(value.strip())


def _source_file(root: Path, label: str, path: str) -> Path:
    if (path != ".github/copilot-instructions.md"
            and not re.fullmatch(r"\.github/prompts/[^/\\:<>|\"?*\x00-\x1f]+\.prompt\.md", path)):
        raise ValueError(f"invalid_source_path:{label}:{path}")
    candidate = root / path
    if PureWindowsPath(path).is_reserved() or candidate.resolve() != candidate:
        raise ValueError(f"invalid_source_path:{label}:{path}")
    if not candidate.is_file():
        raise ValueError(f"unreadable_authoring_source:{label}:{path}")
    return candidate


def markdown_sections(text: str, label: str) -> dict[str, str]:
    """Retain H2 sections with their nested headings and fenced examples."""
    sections, heading, lines, fence = {}, None, [], ""
    for line in text.splitlines(keepends=True):
        delimiter = re.match(r"^ {0,3}(`{3,}|~{3,})([^\n]*)", line)
        if delimiter:
            marker, rest = delimiter.groups()
            if not fence:
                fence = marker
            elif marker[0] == fence[0] and len(marker) >= len(fence) and not rest.strip():
                fence = ""
        match = re.fullmatch(r"## (.+)\n?", line) if not fence else None
        if match:
            if heading is not None:
                sections[heading] = "".join(lines).rstrip() + "\n"
            heading, lines = match[1], []
            if heading in sections:
                raise ValueError(f"ambiguous_projection_heading:{label}:{heading}")
        lines.append(line)
    if fence:
        raise ValueError(f"unclosed_projection_fence:{label}")
    if heading is not None:
        sections[heading] = "".join(lines).rstrip() + "\n"
    return sections


def inspect_sources(source_root: Path, sources: dict, flows: dict, families: dict, *,
                    require_pins: bool) -> dict[str, SourceProjection]:
    """Read each normalized source once and apply the canonical selections."""
    if (not all(isinstance(table, dict) for table in (sources, flows, families))
            or set(sources) & set(flows)):
        raise ValueError("invalid_manifest_source_tables")
    labels = sources.keys() | flows.keys()
    if "project_contract" not in sources or families.get("question") != ():
        raise ValueError("invalid_manifest_base_prompts")
    for family, members in families.items():
        if (not _nonempty_text(family) or not isinstance(members, tuple)
                or not all(_nonempty_text(member) and member in labels and member != "project_contract"
                           for member in members) or len(members) != len(set(members))):
            raise ValueError(f"invalid_manifest_family:{family}")
    root = source_root.resolve()
    entries, observed_sources = {}, {}
    for label, spec in (sources | flows).items():
        section_based = label in sources
        if (not _nonempty_text(label) or not isinstance(spec, tuple)
                or len(spec) != (3 if section_based else 4)
                or not all(_nonempty_text(value) for value in spec[:2])
                or not re.fullmatch(r"[0-9a-f]{64}", spec[1])):
            raise ValueError(f"invalid_manifest_source:{label}")
        path, expected, *selection = spec
        source = _source_file(root, label, path)
        if source not in observed_sources:
            try:
                text = source.read_text(encoding="utf-8")
            except (OSError, UnicodeError) as exc:
                raise ValueError(f"unreadable_authoring_source:{label}:{path}") from exc
            observed_sources[source] = text, sha(text), expected, path
        text, observed, previous_pin, previous_path = observed_sources[source]
        if expected != previous_pin or path != previous_path:
            raise ValueError(f"inconsistent_shared_source:{label}:{path}")
        if require_pins and observed != expected:
            raise ValueError(f"authoring_source_changed:{label}")
        if section_based:
            headings, = selection
            if (not isinstance(headings, tuple) or not headings
                    or not all(_nonempty_text(title) for title in headings)
                    or len(headings) != len(set(headings))):
                raise ValueError(f"invalid_manifest_headings:{label}")
            sections = markdown_sections(text, label)
            for title in headings:
                if title not in sections:
                    raise ValueError(f"missing_projection_heading:{label}:{title}")
            body = "\n".join(sections[name] for name in headings)
        else:
            start, end = selection
            if (not all(_nonempty_text(value) for value in selection)
                    or text.count(start) != 1 or text.count(end) != 1):
                raise ValueError(f"projection_delimiter_changed:{label}")
            first, last = text.index(start) + len(start), text.index(end)
            if first > last:
                raise ValueError(f"projection_delimiter_changed:{label}")
            body = start + text[first:last].rstrip() + "\n"
        entries[label] = SourceProjection(path, expected, observed, body)
    return entries


def render_projection(entries: dict[str, SourceProjection], version: str, revision: str) -> bytes:
    """Serialize a projection from inspected sources, using their observed identities."""
    if not _nonempty_text(version) or not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("invalid_manifest_version_or_revision")
    items = {label: dict(path=entry.path, source_hash=entry.observed,
                         body_hash=sha(entry.body), body=entry.body)
             for label, entry in entries.items()}
    return (json.dumps(dict(version=version, source_revision=revision, entries=items),
                       sort_keys=True, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def pin_bytes(data: bytes) -> bytes:
    return (f'# Generated by generate_prompt_projection.py; do not edit.\n'
            f'SHA256 = "{hashlib.sha256(data).hexdigest()}"\n').encode("ascii")


def project(source_root: Path) -> bytes:
    from .prompt_manifest import FAMILIES, FLOW_SOURCES, SOURCE_REVISION, SOURCES, VERSION

    entries = inspect_sources(source_root, SOURCES, FLOW_SOURCES, FAMILIES, require_pins=True)
    return render_projection(entries, VERSION, SOURCE_REVISION)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = project(args.source_root)
    output = Path(__file__).with_name("prompt_projection.json")
    pin = Path(__file__).with_name("_prompt_projection_pin.py")
    pin_data = pin_bytes(data)
    if args.check:
        if output.read_bytes() != data or pin.read_bytes() != pin_data:
            raise SystemExit("projection_not_reproducible")
    else:
        output.write_bytes(data)
        pin.write_bytes(pin_data)
    print("prompt_projection: PASS")


if __name__ == "__main__":
    main()
