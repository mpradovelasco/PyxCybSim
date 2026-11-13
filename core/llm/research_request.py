"""Conservative, local interpretation of explicit English and Spanish requests."""
from __future__ import annotations

import re
from dataclasses import dataclass
from enum import StrEnum

from .research import Disclosure, ResearchChannel, ResearchError, ResearchOperation, ResearchSource

_SEARCH = re.compile(
    r"^(?:(?:search|find) (?:for )?(?:publications|papers|articles|literature) (?:about|on|for)"
    r"|(?:busca|buscar) (?:publicaciones|artículos|literatura) (?:sobre|acerca de)"
    r"|search (?:in )?(?:europe pmc|pubmed) for|busca en (?:europe pmc|pubmed)(?: por)?)\s+(.+)$", re.I)
_POLITE = re.compile(r"^(?:(?:please|por favor)[, ]+|(?:can|could|would) you(?: please)? +|"
                     r"¿?(?:puedes|podrías) +)", re.I)
_ACTION = re.compile(
    r"^(?:search|find|look up|get|retrieve|read|show|consult|explain|summari[sz]e|analy[sz]e|"
    r"busca|buscar|encuentra|encontrar|localiza|obtén|obtener|recupera|recuperar|lee|leer|muestra|mostrar|"
    r"consulta|consultar|explica|explicar|resume|resumir|analiza|analizar)\b", re.I)
_DISCOVER = re.compile(r"^(?:search|find|look up|busca|buscar|encuentra|encontrar)\b", re.I)
_RETRIEVAL = re.compile(
    r"^(?:get|retrieve|read|show|consult|summari[sz]e|obtén|obtener|recupera|recuperar|lee|leer|"
    r"muestra|mostrar|consulta|consultar|resume|resumir|localiza)\b", re.I)
_ABSTRACT = re.compile(r"\b(?:abstract|resumen)\b", re.I)
_FULL_TEXT = re.compile(r"\b(?:full (?:text|article|paper)|texto completo|artículo completo)\b", re.I)
_CONTENT_REFERENCE = re.compile(
    r"\b(?:abstract|resumen|full (?:text|article|paper)|texto completo|artículo completo)"
    r"(?: +only\b| +(?:of|for|de|del)\b|[.?!]?$)", re.I)
_ANSWER = re.compile(r"\b(?:explain|summari[sz]e|analy[sz]e|explica|explicar|resume|resumir|analiza|analizar)\b", re.I)
_RECORD = re.compile(r"\b(?:publications?|papers?|articles?|literature|publicaciones?|artículos?|literatura)\b", re.I)
_IDENTIFIER = re.compile(
    r"\bPMID[ \t]*[:#]?[ \t]*([0-9]+)\b|https://europepmc\.org/article/MED/([0-9]+)\b"
    r"|https://pubmed\.ncbi\.nlm\.nih\.gov/([0-9]+)\b", re.I)
_PRIVATE = re.compile(
    r"\b(?:(?:my|our|this|the|mi|nuestro|nuestra|este|esta)\s+(?:local\s+|private\s+)?"
    r"(?:project|repository|repo|notebook|attachment|file|dataset|data|results|model|proyecto|"
    r"repositorio|archivo|cuaderno|datos|resultados|modelo)|"
    r"(?:private|confidential|attached|patient records|workspace|confidencial|adjunt[oa]s?)|"
    r"(?:using|based on|from|with|usando|según|a partir de)\s+(?:our|my|above|earlier|nuestro|mis|lo anterior|"
    r"(?:the|this|estos|estas)\s+(?:local|attached|project|notebook|records|files|dataset|"
    r"proyecto|cuaderno|archivos|datos)))\b", re.I)
_CONSTRAINT = re.compile(
    r"\b(?:offline|local[- ]only|on[- ]device|air[- ]gapped|localmente|"
    r"without (?:sending|searching|browsing|accessing|connecting|network|internet|web|a network|"
    r"an internet connection|a connection|using europe pmc)|"
    r"(?:do not|don't) (?:send|search|browse|access|use)|"
    r"(?:no|zero) (?:network|internet|web|outbound|external) (?:access|requests?|calls?|traffic)|"
    r"sin (?:enviar|buscar|consultar|acceder|usar|conexión|red|internet|acceso)|"
    r"no (?:envíes|busques|consultes|uses)|"
    r"(?:and|then|y|luego) (?:send|upload|email|forward|open|envía|sube|reenvía|abre))\b", re.I)
_UNSELECTED_PROVIDER = re.compile(
    r"^(?:search|find|busca|buscar) (?:in |en )?"
    r"(?:google|brave|searxng|pubmed|duckduckgo|ddgs|marginalia|mwmbl)\b", re.I)
_NAMED_WEB_SEARCH = re.compile(
    r"^(?:search (?:in )?(marginalia|mwmbl) for|busca en (marginalia|mwmbl) (?:por|sobre))\s+(.+)$", re.I)
_WEB = re.compile(
    r"^(?:(?:search|find|look up) (?:the web|the internet) (?:for|about)"
    r"|(?:busca|buscar|encuentra) (?:en (?:internet|la web) (?:sobre|por)"
    r"|(?:documentación|información)(?: actual)? (?:sobre|acerca de))"
    r"|(?:find|look up|search for) (?:current )?(?:documentation|information) (?:about|on))\s+(.+)$", re.I)
_PAGE = re.compile(r"\b(?:web ?page|public page|this page|página(?: web)?|documento público)\b", re.I)
_PDF_OBJECT = re.compile(r"^\s+(?:(?:this|the|a|el|este|un)\s+)?(?:public\s+)?pdf\b", re.I)
_URL = re.compile(r"https?://[^\s<>\[\]\x22]+", re.I)
_SEARCH_AND_ABSTRACT = re.compile(
    r"\s+(?:and (?:analyse|analyze|summari[sz]e) (?:their|the) abstracts"
    r"|y (?:analiza|resume) (?:sus|los) (?:abstracts|resúmenes))[.?!]?$", re.I)


class ResearchIntent(StrEnum):
    SEARCH = "search"
    ABSTRACT = "abstract"
    FULL_TEXT = "full text"
    DOCUMENT = "public page"
    ANSWER_WITH_SOURCES = "answer with sources"


@dataclass(frozen=True, slots=True)
class ResearchRequest:
    operation: ResearchOperation
    target: str | None
    answer_question: str = ""
    channel: ResearchChannel = ResearchChannel.SCHOLARLY
    provider_id: str | None = None
    bare_pmid: str | None = None
    expect_pdf: bool = False

    @property
    def intent(self):
        if self.answer_question:
            return ResearchIntent.ANSWER_WITH_SOURCES
        return {
            ResearchOperation.SEARCH: ResearchIntent.SEARCH,
            ResearchOperation.RETRIEVE: ResearchIntent.ABSTRACT,
            ResearchOperation.FULL_TEXT: ResearchIntent.FULL_TEXT,
            ResearchOperation.DOCUMENT: ResearchIntent.DOCUMENT,
        }[self.operation]


def _check_public_input(text):
    terms = " ".join(text.split())
    if not text.isprintable() or _CONSTRAINT.search(terms):
        raise ResearchError("research_explicit_public_request_required")
    if _PRIVATE.search(terms):
        raise ResearchError("research_project_disclosure_required")


def interpret_research(text: str) -> ResearchRequest | None:
    """Read the current draft only. Ambiguity blocks dispatch and model fallback."""
    text = text.strip()
    command = _POLITE.sub("", text, count=1)
    if not _ACTION.match(command):
        return None
    web = _WEB.fullmatch(command)
    if web is not None:
        _check_public_input(text)
        return ResearchRequest(ResearchOperation.SEARCH, web[1].strip(), channel=ResearchChannel.WEB)
    named_web = _NAMED_WEB_SEARCH.fullmatch(command)
    if named_web is not None:
        _check_public_input(text)
        return ResearchRequest(ResearchOperation.SEARCH, named_web[3].strip(),
                               channel=ResearchChannel.WEB, provider_id=(named_web[1] or named_web[2]).lower())
    urls = _URL.findall(command)
    retrieval = _RETRIEVAL.match(command)
    identifier = _IDENTIFIER.search(command)
    expect_pdf = retrieval is not None and _PDF_OBJECT.match(command[retrieval.end():]) is not None
    if (retrieval and (expect_pdf or not identifier)
            and (expect_pdf or _PAGE.search(command) or urls)):
        _check_public_input(text)
        if len(urls) > 1:
            raise ResearchError("research_choose_one_document")
        if expect_pdf and identifier and not urls:
            raise ResearchError("research_choose_one_document")
        url = urls[0] if urls else None
        return ResearchRequest(ResearchOperation.DOCUMENT, url,
                               text if _ANSWER.search(command) else "", ResearchChannel.WEB, expect_pdf=expect_pdf)
    search = _SEARCH.fullmatch(command)
    abstracts, full_text = _ABSTRACT.search(command), _FULL_TEXT.search(command)
    identifiers = _IDENTIFIER.findall(command)
    ids = {bare or epmc or pubmed for bare, epmc, pubmed in identifiers}
    explicit_providers = {provider for _, epmc, pubmed in identifiers for provider, value
                          in (("europe-pmc", epmc), ("pubmed", pubmed)) if value}
    if len(explicit_providers) > 1:
        raise ResearchError("research_choose_one_publication")
    provider = next(iter(explicit_providers), None)
    answer = _ANSWER.search(command) is not None
    record = _RECORD.search(command)
    if ((abstracts or full_text) and not ids and not search and not record
            and not _CONTENT_REFERENCE.search(command)):
        return None
    discover = _DISCOVER.match(command) is not None
    retrieve = _RETRIEVAL.match(command) is not None
    if not (search or abstracts or full_text or ids
            or (discover and record) or _UNSELECTED_PROVIDER.match(command)):
        return None
    if search is None and _UNSELECTED_PROVIDER.match(command):
        raise ResearchError("research_destination_not_permitted")
    _check_public_input(text)
    if abstracts and full_text and not search:
        raise ResearchError("research_content_choice_required")
    if len(ids) > 1 or any(not re.fullmatch(r"[1-9][0-9]{0,11}", pmid) for pmid in ids):
        raise ResearchError("research_choose_one_publication")
    pmid = next(iter(ids), None)
    if search is not None:
        explicit = re.match(r"^(?:search (?:in )?|busca en )(europe pmc|pubmed)\b", command, re.I)
        provider = explicit[1].lower().replace(" ", "-") if explicit else None
        synthesis = _SEARCH_AND_ABSTRACT.search(search[1])
        if synthesis:
            terms = search[1][:synthesis.start()].strip()
            return ResearchRequest(ResearchOperation.SEARCH, terms, f"Summarize the selected abstracts about {terms}.",
                                   provider_id=provider)
        return ResearchRequest(ResearchOperation.SEARCH, search[1].strip(), provider_id=provider)
    if not (abstracts or full_text):
        if retrieve and ids:
            raise ResearchError("research_content_choice_required")
        if not discover:
            return None
        if pmid is None:
            raise ResearchError("research_search_terms_required")
        return ResearchRequest(ResearchOperation.SEARCH, f"EXT_ID:{pmid} AND SRC:MED", provider_id=provider)
    operation = ResearchOperation.FULL_TEXT if full_text else ResearchOperation.RETRIEVE
    target = (None if pmid is None else f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/" if provider == "pubmed"
              else f"https://europepmc.org/article/MED/{pmid}")
    return ResearchRequest(operation, target, text if answer else "", provider_id=provider,
                           bare_pmid=pmid if provider is None else None)


def prepare_public_request(session, request: ResearchRequest, *, source: ResearchSource | None = None,
                           review_disabled=False):
    """Bind a typed query or deliberately selected record. This performs no I/O to the backend."""
    value = request.target
    publisher_pdf_source = None
    if (request.operation is ResearchOperation.DOCUMENT and request.expect_pdf
            and source is not None and source.pmid is not None
            and (value is None or value == source.publisher_pdf_url)):
        value = source.publisher_pdf_url
        publisher_pdf_source, source = source, None
    if source is not None and (value is None or value == source.canonical_url):
        value = source
    if value is None:
        raise ResearchError("research_choose_one_document" if request.operation is ResearchOperation.DOCUMENT
                            else "research_choose_one_publication")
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
    if isinstance(value, str) and request.bare_pmid is not None:
        value = request.bare_pmid
    return session.prepare(operation, value, disclosure=Disclosure.PUBLIC, channel=request.channel,
                           review_disabled=review_disabled, provider_id=request.provider_id,
                           expect_pdf=request.expect_pdf, publisher_pdf_source=publisher_pdf_source)
