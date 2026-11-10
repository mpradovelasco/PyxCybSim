"""Conservative, local interpretation of explicit English and Spanish requests."""
from __future__ import annotations

import re
from dataclasses import dataclass
from enum import StrEnum

from .research import Disclosure, ResearchError, ResearchOperation, ResearchSource

_SEARCH = re.compile(
    r"^(?:(?:search|find) (?:for )?(?:publications|papers|articles|literature) (?:about|on|for)"
    r"|(?:busca|buscar) (?:publicaciones|artículos|literatura) (?:sobre|acerca de)"
    r"|search (?:in )?europe pmc for|busca en europe pmc(?: por)?)\s+(.+)$", re.I)
_ACTION = re.compile(
    r"^(?:search|find|look up|get|retrieve|read|show|consult|explain|summari[sz]e|analy[sz]e|"
    r"busca|buscar|encuentra|obtén|recupera|lee|muestra|consulta|explica|resume|analiza)\b", re.I)
_DISCOVER = re.compile(r"^(?:search|find|look up|busca|buscar|encuentra)\b", re.I)
_ABSTRACT = re.compile(r"\b(?:abstract|resumen)\b", re.I)
_FULL_TEXT = re.compile(r"\b(?:full (?:text|article|paper)|texto completo|artículo completo)\b", re.I)
_ANSWER = re.compile(r"\b(?:explain|summari[sz]e|analy[sz]e|explica|resume|analiza)\b", re.I)
_RECORD = re.compile(r"\b(?:publications?|papers?|articles?|literature|publicaciones?|artículos?|literatura)\b", re.I)
_IDENTIFIER = re.compile(
    r"\bPMID[ \t]*[:#]?[ \t]*([0-9]+)\b|https://europepmc\.org/article/MED/([0-9]+)\b", re.I)
_PRIVATE = re.compile(
    r"\b(?:(?:my|our|this|the|mi|nuestro|nuestra|este|esta)\s+(?:local\s+|private\s+)?"
    r"(?:project|repository|repo|notebook|attachment|file|dataset|data|results|model|proyecto|"
    r"repositorio|archivo|cuaderno|datos|resultados|modelo)|"
    r"(?:private|confidential|attached|patient records|workspace|confidencial|adjunt[oa]s?)|"
    r"(?:using|based on|from|with|usando|según|a partir de)\s+(?:the|this|our|my|above|earlier|"
    r"estos|estas|nuestro|mis|lo anterior))\b", re.I)
_CONSTRAINT = re.compile(
    r"\b(?:without (?:sending|searching|browsing|accessing|using europe pmc)|"
    r"(?:do not|don't) (?:send|search|browse|access|use)|"
    r"offline only|sin (?:enviar|buscar|consultar|acceder|usar europe pmc)|no (?:envíes|busques|consultes|uses)|"
    r"(?:and|then|y|luego) (?:send|upload|email|forward|open|envía|sube|reenvía|abre))\b", re.I)
_WEB = re.compile(r"^(?:search|find|busca|buscar) (?:in |en )?(?:the web|the internet|internet|la web|"
                  r"google|brave|searxng|pubmed|google scholar)\b", re.I)


class ResearchIntent(StrEnum):
    SEARCH = "search"
    ABSTRACT = "abstract"
    FULL_TEXT = "full text"
    ANSWER_WITH_SOURCES = "answer with sources"


@dataclass(frozen=True, slots=True)
class ResearchRequest:
    operation: ResearchOperation
    target: str | None
    answer_question: str = ""

    @property
    def intent(self):
        if self.answer_question:
            return ResearchIntent.ANSWER_WITH_SOURCES
        return {
            ResearchOperation.SEARCH: ResearchIntent.SEARCH,
            ResearchOperation.RETRIEVE: ResearchIntent.ABSTRACT,
            ResearchOperation.FULL_TEXT: ResearchIntent.FULL_TEXT,
        }[self.operation]


def _check_public_input(text):
    if not text.isprintable() or _CONSTRAINT.search(text):
        raise ResearchError("research_explicit_public_request_required")
    if _PRIVATE.search(text):
        raise ResearchError("research_project_disclosure_required")


def interpret_research(text: str) -> ResearchRequest | None:
    """Read the current draft only. Ambiguity blocks dispatch and model fallback."""
    text = text.strip()
    action = _ACTION.match(text)
    if action is None:
        return None
    search = _SEARCH.fullmatch(text)
    abstracts, full_text = _ABSTRACT.search(text), _FULL_TEXT.search(text)
    ids = {left or right for left, right in _IDENTIFIER.findall(text)}
    answer = _ANSWER.search(text) is not None
    if answer and not ids and not full_text and abstracts and not re.search(
            r"\b(?:abstract (?:of|for)|resumen de|article|artículo)\b", text, re.I):
        return None
    discover = _DISCOVER.match(text) is not None
    if not (search or abstracts or full_text or ids or (discover and _RECORD.search(text)) or _WEB.match(text)):
        return None
    if _WEB.match(text):
        raise ResearchError("research_destination_not_permitted")
    _check_public_input(text)
    if abstracts and full_text and not search:
        raise ResearchError("research_content_choice_required")
    if len(ids) > 1 or any(not re.fullmatch(r"[1-9][0-9]{0,11}", pmid) for pmid in ids):
        raise ResearchError("research_choose_one_publication")
    pmid = next(iter(ids), None)
    if search is not None:
        return ResearchRequest(ResearchOperation.SEARCH, search[1].strip())
    if not (abstracts or full_text):
        if not discover:
            return None
        if pmid is None:
            raise ResearchError("research_search_terms_required")
        return ResearchRequest(ResearchOperation.SEARCH, f"EXT_ID:{pmid} AND SRC:MED")
    operation = ResearchOperation.FULL_TEXT if full_text else ResearchOperation.RETRIEVE
    return ResearchRequest(operation, None if pmid is None else f"https://europepmc.org/article/MED/{pmid}",
                           text if answer else "")


def prepare_public_request(session, request: ResearchRequest, *, source: ResearchSource | None = None):
    """Bind a typed query or deliberately selected record. This performs no I/O to the backend."""
    value = request.target
    if source is not None and (value is None or value == source.canonical_url):
        value = source
    if value is None:
        raise ResearchError("research_choose_one_publication")
    operation = request.operation
    if operation is ResearchOperation.SEARCH:
        if not isinstance(value, str) or not value:
            raise ResearchError("research_invalid_query")
        _check_public_input(value)
    if operation is ResearchOperation.FULL_TEXT:
        metadata = value.publication if isinstance(value, ResearchSource) else None
        if metadata is None or not metadata.full_text_eligible:
            if metadata is not None and (metadata.is_open_access is False or metadata.in_europe_pmc is False):
                raise ResearchError("research_full_text_unavailable")
            operation = ResearchOperation.FULL_TEXT_LOOKUP
    return session.prepare(operation, value, disclosure=Disclosure.PUBLIC)
