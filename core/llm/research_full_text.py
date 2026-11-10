"""Parse a bounded Europe PMC JATS body without resolving external resources."""
from __future__ import annotations

import re
from unicodedata import category
from xml.etree.ElementTree import TreeBuilder
from xml.parsers import expat

from .research import DOI_PATTERN, ResearchError, ResearchSection

MAX_SECTIONS = 24
MAX_DEPTH = 48
MAX_ELEMENTS = 24_000
_XLINK = "{http://www.w3.org/1999/xlink}href"
_LICENSE = re.compile(
    r"https?://creativecommons\.org/(?:licenses/(?:by|by-sa)/(?:[1-4]\.0|2\.5)|publicdomain/zero/1\.0)/?")
_OPEN_ACCESS = {"open-access", "open access"}
_INERT_BLOCKS = {"p", "list", "disp-quote", "statement", "def-list"}
_SKIP = {"script", "style", "graphic", "inline-graphic", "media", "supplementary-material",
         "table-wrap", "fig", "alternatives", "inline-formula", "disp-formula"}


def _tree(raw: bytes, cancelled, *, expected_doctype="article", diagnostic="full_text"):
    builder = TreeBuilder()
    parser = expat.ParserCreate("UTF-8", namespace_separator="}")
    depth = elements = 0

    def start(tag, attrs):
        nonlocal depth, elements
        depth += 1
        elements += 1
        if depth > MAX_DEPTH or elements > MAX_ELEMENTS:
            raise ResearchError(f"research_{diagnostic}_structure_limit")
        # Retain qualified names. Only the JATS elements at expected locations count.
        builder.start(tag, {f"{{{key}" if "}" in key else key: val for key, val in attrs.items()})

    def end(tag):
        nonlocal depth
        builder.end(tag)
        depth -= 1

    def forbidden(*_):
        raise ResearchError(f"research_{diagnostic}_unsafe_xml")

    def doctype(name, _system_id, _public_id, internal):
        # Standard records may name an external DTD. Its identifier is inert.
        if name != expected_doctype or internal:
            forbidden()

    parser.StartElementHandler, parser.EndElementHandler = start, end
    parser.CharacterDataHandler = builder.data
    parser.StartDoctypeDeclHandler = doctype
    parser.EntityDeclHandler = parser.ExternalEntityRefHandler = parser.SkippedEntityHandler = forbidden
    parser.SetParamEntityParsing(expat.XML_PARAM_ENTITY_PARSING_NEVER)
    try:
        for offset in range(0, len(raw), 8192):
            if cancelled():
                raise ResearchError("research_cancelled")
            parser.Parse(raw[offset:offset + 8192], False)
        parser.Parse(b"", True)
        return builder.close()
    except ResearchError:
        raise
    except (expat.ExpatError, UnicodeError, ValueError):
        raise ResearchError(f"research_{diagnostic}_malformed") from None


def _parts(element):
    if element.tag not in _SKIP:
        yield element.text or ""
        for child in element:
            if child.tag in _INERT_BLOCKS or child.tag in {"list-item", "break", "def-item"}:
                yield " "
            yield from _parts(child)
            yield child.tail or ""


def _text(element):
    if element is None:
        return ""
    text = "".join(_parts(element))
    return " ".join("".join(char for char in text if category(char) not in {"Cf", "Cs"}
                            and (category(char) != "Cc" or char.isspace())).split())


def _sections(node, heading="Article body"):
    title = _text(node.find("title"))
    if title:
        heading = title if heading == "Article body" else f"{heading} / {title}"
    paragraphs = []
    for child in node:
        if child.tag == "sec":
            if paragraphs:
                yield heading, "\n\n".join(paragraphs)
                paragraphs = []
            yield from _sections(child, heading)
        elif child.tag in _INERT_BLOCKS:
            text = _text(child)
            if text:
                paragraphs.append(text)
    if paragraphs:
        yield heading, "\n\n".join(paragraphs)


def _license_url(metadata):
    licenses = set()
    for declaration in metadata.findall("permissions/license"):
        kind = declaration.get("license-type", "").strip().casefold()
        if kind and kind not in _OPEN_ACCESS:
            raise ResearchError("research_full_text_license_unconfirmed")
        if url := declaration.get(_XLINK):
            licenses.add(url)
        elif kind in _OPEN_ACCESS:
            # The nested URI is accepted only inside a declared OA license statement.
            urls = {link.get(_XLINK) for link in declaration.findall("license-p/ext-link") if link.get(_XLINK)}
            licenses.update(urls or {""})
        else:
            raise ResearchError("research_full_text_license_unconfirmed")
    if len(licenses) != 1 or not _LICENSE.fullmatch(url := next(iter(licenses))):
        raise ResearchError("research_full_text_license_unconfirmed")
    return url


def parse_full_text(raw, *, pmid, pmcid, excerpt_limit, cancelled):
    """Admit explicitly licensed prose after checking the indexed identifiers."""
    root = _tree(raw, cancelled)
    metadata = root.find("front/article-meta")
    if root.tag != "article" or metadata is None:
        raise ResearchError("research_full_text_malformed")
    ids = {}
    for item in metadata.findall("article-id"):
        key = item.get("pub-id-type")
        value = _text(item)
        if key in {"pmc", "pmcid"}:
            key = "pmcid"
            value = value if value.startswith("PMC") else f"PMC{value}"
        if key in {"pmid", "pmcid", "doi"}:
            if not value or (key in ids and ids[key] != value):
                raise ResearchError("research_record_identity_mismatch")
            ids[key] = value
    if ids.get("pmcid") != pmcid or ids.get("pmid", pmid) != pmid:
        raise ResearchError("research_record_identity_mismatch")
    if "doi" in ids and not DOI_PATTERN.fullmatch(ids["doi"]):
        raise ResearchError("research_record_identity_mismatch")
    license_url = _license_url(metadata)
    body = root.find("body")
    if body is None:
        raise ResearchError("research_full_text_unavailable")

    sections = []
    omissions = ["body_prose_only"]
    if "pmid" not in ids:
        omissions.append("pmid_from_index")
    for heading, text in _sections(body):
        if cancelled():
            raise ResearchError("research_cancelled")
        if len(sections) == MAX_SECTIONS:
            omissions.append("additional_sections_omitted")
            break
        if len(heading) > 160 and "section_headings_shortened" not in omissions:
            omissions.append("section_headings_shortened")
        sections.append(ResearchSection(heading[:160], text[:excerpt_limit], len(text) > excerpt_limit))
    if not sections:
        raise ResearchError("research_full_text_unavailable")
    return tuple(sections), license_url, ids.get("doi"), tuple(omissions)
