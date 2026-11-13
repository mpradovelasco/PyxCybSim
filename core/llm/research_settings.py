"""Versioned USER-owned research preferences. Parsing is local and performs no I/O."""
from __future__ import annotations

import re
from dataclasses import dataclass, fields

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

    def __post_init__(self):
        if type(self.schema_version) is not int or self.schema_version != 1:
            raise ResearchSettingsError("unknown_research_settings_schema")
        if not isinstance(self.general_backend, str) or self.general_backend not in GENERAL_BACKENDS:
            raise ResearchSettingsError("unknown_general_research_backend")
        if not isinstance(self.scholarly_backend, str) or self.scholarly_backend not in SCHOLARLY_BACKENDS:
            raise ResearchSettingsError("unknown_scholarly_research_backend")
        if type(self.max_results) is not int or not 1 <= self.max_results <= MAX_SEARCH_RESULTS:
            raise ResearchSettingsError("invalid_research_result_limit")
        searxng_search_language(self.search_language)
        if self.general_backend == "searxng" or self.searxng_instance != "":
            object.__setattr__(self, "searxng_instance", searxng_instance_url(self.searxng_instance))
        if self.general_backend == "searxng" or self.searxng_engine != "":
            searxng_engine_name(self.searxng_engine)

    @classmethod
    def from_settings(cls, data: dict) -> tuple[ResearchSettings, int]:
        """Read the optional USER block. Legacy state has the local defaults."""
        if "research" not in data:
            return cls(), 0
        block = data["research"]
        if not isinstance(block, dict) or set(block) != {"revision", "preferences"}:
            raise ResearchSettingsError("invalid_research_settings")
        revision, preferences = block["revision"], block["preferences"]
        if (type(revision) is not int or revision < 1 or not isinstance(preferences, dict)
                or set(preferences) != {field.name for field in fields(cls)}):
            raise ResearchSettingsError("invalid_research_settings")
        return cls(**preferences), revision
