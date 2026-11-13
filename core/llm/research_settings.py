"""Versioned USER-owned research preferences. Parsing is local and performs no I/O."""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass, fields
from types import MappingProxyType

MAX_SEARCH_RESULTS = 8
GENERAL_BACKENDS = {
    "disabled": "Disabled",
    "marginalia": "Marginalia (public API)",
    "mwmbl": "Mwmbl (public API)",
    "searxng": "SearXNG",
}
SCHOLARLY_BACKENDS = {"europe-pmc": "Europe PMC", "pubmed": "PubMed"}
_LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
_ORIGIN = re.compile(rf"https://(({_LABEL}\.)+[a-z](?:[a-z0-9-]{{0,61}}[a-z0-9])?)/?", re.ASCII)


class ResearchSettingsError(ValueError):
    """Invalid or unsupported persisted research configuration."""


PDF_LIMIT_BOUNDS = MappingProxyType({
    "download_bytes": (64 * 1024, 8 * 1024 * 1024),
    "max_pages": (1, 96),
    "max_characters": (1000, 256_000),
    "extraction_seconds": (1, 8),
    "max_evidence_characters": (1000, 24_000),
})


@dataclass(frozen=True, slots=True)
class PDFLimits:
    """USER operating limits within fixed document and parser ceilings."""

    download_bytes: int = 2 * 1024 * 1024
    max_pages: int = 24
    max_characters: int = 48_000
    extraction_seconds: int = 4
    max_evidence_characters: int = 12_000

    def __post_init__(self):
        for name, (minimum, maximum) in PDF_LIMIT_BOUNDS.items():
            value = getattr(self, name)
            if type(value) is not int or not minimum <= value <= maximum:
                raise ResearchSettingsError("invalid_pdf_" + name)


def searxng_instance_url(value: str) -> str:
    """Admit one HTTPS DNS origin. The transport must still check resolved addresses."""
    match = (_ORIGIN.fullmatch(value.lower())
             if isinstance(value, str) and len(value) <= 262 and value.isascii() else None)
    if not match or len(match[1]) > 253:
        raise ResearchSettingsError("invalid_searxng_instance")
    host = match[1]
    if host.endswith((".localhost", ".local", ".internal", ".lan", ".home", ".onion")):
        raise ResearchSettingsError("invalid_searxng_instance")
    if host == "home.arpa" or host.endswith(".home.arpa"):
        raise ResearchSettingsError("invalid_searxng_instance")
    return f"https://{host}"


def searxng_engine_name(value: str) -> str:
    if (not isinstance(value, str) or len(value) > 48
            or not re.fullmatch(r"[a-z0-9][a-z0-9_-]*(?: [a-z0-9_-]+)*", value) or value == "auto"):
        raise ResearchSettingsError("invalid_searxng_engine")
    return value


def searxng_search_language(value: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"all|[a-z]{2}(?:-[A-Z]{2})?", value):
        raise ResearchSettingsError("invalid_research_language")
    return value


@dataclass(frozen=True, slots=True)
class ResearchSettings:
    schema_version: int = 1
    general_backend: str = "disabled"
    scholarly_backend: str = "europe-pmc"
    searxng_instance: str = ""
    searxng_engine: str = ""
    search_language: str = "all"
    max_results: int = MAX_SEARCH_RESULTS
    pdf_limits: PDFLimits = PDFLimits()

    def __post_init__(self):
        if type(self.schema_version) is not int or self.schema_version != 1:
            raise ResearchSettingsError("unknown_research_settings_schema")
        if not isinstance(self.general_backend, str) or self.general_backend not in GENERAL_BACKENDS:
            raise ResearchSettingsError("unknown_general_research_backend")
        if not isinstance(self.scholarly_backend, str) or self.scholarly_backend not in SCHOLARLY_BACKENDS:
            raise ResearchSettingsError("unknown_scholarly_research_backend")
        if type(self.max_results) is not int or not 1 <= self.max_results <= MAX_SEARCH_RESULTS:
            raise ResearchSettingsError("invalid_research_result_limit")
        if type(self.pdf_limits) is not PDFLimits:
            raise ResearchSettingsError("invalid_pdf_limits")
        searxng_search_language(self.search_language)
        if self.general_backend == "searxng" or self.searxng_instance != "":
            object.__setattr__(self, "searxng_instance", searxng_instance_url(self.searxng_instance))
        if self.general_backend == "searxng" or self.searxng_engine != "":
            searxng_engine_name(self.searxng_engine)

    def preferences(self) -> dict:
        preferences = asdict(self)
        if self.pdf_limits == PDFLimits():
            preferences.pop("pdf_limits")
        return preferences

    @classmethod
    def from_settings(cls, data: dict) -> tuple[ResearchSettings, int]:
        """Read the optional USER block. Legacy state has the local defaults."""
        if "research" not in data:
            return cls(), 0
        block = data["research"]
        if not isinstance(block, dict) or set(block) - {"pdf_revision"} != {"revision", "preferences"}:
            raise ResearchSettingsError("invalid_research_settings")
        revision, preferences = block["revision"], block["preferences"]
        names = {field.name for field in fields(cls)} - {"pdf_limits"}
        if (type(revision) is not int or revision < 1 or not isinstance(preferences, dict)
                or set(preferences) - {"pdf_limits"} != names):
            raise ResearchSettingsError("invalid_research_settings")
        pdf_revision = block.get("pdf_revision", 0)
        if type(pdf_revision) is not int or not 0 <= pdf_revision <= revision:
            raise ResearchSettingsError("invalid_pdf_revision")
        if "pdf_limits" in preferences:
            limits = preferences["pdf_limits"]
            if not isinstance(limits, dict) or set(limits) != set(PDF_LIMIT_BOUNDS):
                raise ResearchSettingsError("invalid_pdf_limits")
            preferences = dict(preferences, pdf_limits=PDFLimits(**limits))
        return cls(**preferences), revision
