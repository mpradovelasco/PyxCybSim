"""Single-recipient adapters for NCBI PubMed and an explicitly configured SearXNG instance."""
from __future__ import annotations

import json
import re
from unicodedata import normalize
from urllib.parse import urlencode, urlsplit

from .research import (
    DOI_PATTERN,
    PublicationMetadata,
    ResearchError,
    ResearchLimits,
    ResearchOperation,
    ResearchRoute,
    ResearchSource,
    ResearchTarget,
    SourceStatus,
)
from .research_europe_pmc import _text as _html_text
from .research_europe_pmc import _unique_json_object, doi_link
from .research_full_text import _text as _xml_text
from .research_full_text import _tree
from .research_http import RateLimit, approved_target, exchange, public_document_url, request_bytes
from .research_settings import (
    MAX_SEARCH_RESULTS,
    searxng_engine_name,
    searxng_instance_url,
    searxng_search_language,
)

PUBMED_HOST = "eutils.ncbi.nlm.nih.gov"
PUBMED_DESTINATION = f"https://{PUBMED_HOST}"
PUBMED_API = f"{PUBMED_DESTINATION}/entrez/eutils"
PUBMED_RECORD = "https://pubmed.ncbi.nlm.nih.gov/"
_PMID = r"[1-9][0-9]{0,11}"
_PUBMED_URL = re.compile(re.escape(PUBMED_RECORD) + rf"({_PMID})/?")
_EPMC_EXACT = re.compile(rf"EXT_ID:({_PMID}) AND SRC:MED")
_JSON = frozenset({"application/json"})
_XML = frozenset({"application/xml", "text/xml"})
_PUBMED_RATE = RateLimit(requests=3, window_seconds=1)
_SEARXNG_RATE = RateLimit()


def _limits(results):
    if type(results) is not int or not 1 <= results <= MAX_SEARCH_RESULTS:
        raise ResearchError("research_invalid_result_limit")
    return ResearchLimits(results=results)


def _fetch(backend, preview, accepted, rate, *, cancelled, before_send, on_response):
    target = approved_target(backend, preview)
    limits = preview.route.limits_for(preview.operation)
    if backend._fixture is None:
        host = urlsplit(backend.route.destination).hostname
        if not target.outbound_url.startswith(backend.route.destination + "/"):
            raise ResearchError("research_forbidden_endpoint")
        request = request_bytes(host, target.outbound_url[len(backend.route.destination):],
                                ", ".join(sorted(accepted)))
        raw = exchange(host, request, limits, cancelled=cancelled, before_send=before_send,
                       on_response=on_response, rate=rate, accepted=accepted).body
    else:
        raw = backend._fixture.get(target.outbound_url, limits, cancelled=cancelled,
                                   before_send=before_send, on_response=on_response)
    if cancelled():
        raise ResearchError("research_cancelled")
    if type(raw) is not bytes or len(raw) > limits.response_bytes:
        raise ResearchError("research_response_too_large")
    return raw


def _json(raw):
    try:
        payload = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_json_object)
    except (ValueError, RecursionError):
        raise ResearchError("research_malformed_results") from None
    if type(payload) is not dict:
        raise ResearchError("research_malformed_results")
    return payload


def _pubmed_ids(raw, limit, expected_pmid):
    payload = _json(raw).get("esearchresult")
    if type(payload) is not dict or payload.get("errorlist") or payload.get("ERROR"):
        raise ResearchError("research_malformed_results")
    ids = payload.get("idlist")
    count = payload.get("count")
    if (type(ids) is not list or len(ids) > limit
            or any(type(pmid) is not str or not re.fullmatch(_PMID, pmid) for pmid in ids)
            or len(set(ids)) != len(ids)
            or type(count) is not str or not re.fullmatch(r"[0-9]{1,12}", count)
            or int(count) < len(ids)):
        raise ResearchError("research_malformed_results")
    if expected_pmid and (int(count) != len(ids) or any(pmid != expected_pmid for pmid in ids)):
        raise ResearchError("research_record_identity_mismatch")
    return tuple(ResearchSource(f"PubMed record · PMID {pmid}", PUBMED_RECORD + pmid + "/",
        SourceStatus.DISCOVERED, pmid=pmid, omissions=("index_identifiers_only",),
        publication=PublicationMetadata("MED", pmid)) for pmid in ids)


def _pubmed_article(raw, pmid, excerpt_limit, cancelled):
    root = _tree(raw, cancelled, expected_doctype="PubmedArticleSet", diagnostic="pubmed")
    if root.tag != "PubmedArticleSet":
        raise ResearchError("research_pubmed_malformed")
    if len(root) == 0:
        return ()
    if len(root) != 1 or root[0].tag != "PubmedArticle":
        raise ResearchError("research_unsupported_publication_type")
    entry = root[0]
    records = entry.findall("MedlineCitation")
    if len(records) != 1:
        raise ResearchError("research_pubmed_malformed")
    medline = records[0]
    ids = medline.findall("PMID")
    if len(ids) != 1 or _xml_text(ids[0]) != pmid:
        raise ResearchError("research_record_identity_mismatch")
    articles = medline.findall("Article")
    if len(articles) != 1:
        raise ResearchError("research_pubmed_malformed")
    article = articles[0]
    title = _xml_text(article.find("ArticleTitle"))
    if not title:
        raise ResearchError("research_pubmed_malformed")
    omissions = []
    if len(title) > 320:
        omissions.append("title_truncated")
    identifiers = entry.findall("PubmedData/ArticleIdList/ArticleId")
    doi_values = {_xml_text(node) for node in identifiers if node.get("IdType") == "doi"}
    doi = next(iter(doi_values)) if len(doi_values) == 1 else None
    if doi_values and (doi is None or not DOI_PATTERN.fullmatch(doi)):
        omissions.append("doi_unverified")
        doi = None
    pmc_values = {_xml_text(node) for node in identifiers if node.get("IdType") == "pmc"}
    pmcid = next(iter(pmc_values)) if len(pmc_values) == 1 else None
    if pmc_values and (pmcid is None or not re.fullmatch("PMC" + _PMID, pmcid)):
        omissions.append("pmcid_unverified")
        pmcid = None

    def bounded(value, name, maximum):
        if len(value) > maximum:
            omissions.append(f"{name}_truncated")
        return value[:maximum] or None

    abstract = []
    for part in article.findall("Abstract/AbstractText"):
        text = _xml_text(part)
        label = " ".join(part.get("Label", "").split())
        if text:
            abstract.append(f"{label} — {text}" if label else text)
    excerpt = "\n\n".join(abstract)
    omissions.append("abstract_only" if excerpt else "abstract_unavailable")
    authors = []
    for author in article.findall("AuthorList/Author"):
        name = _xml_text(author.find("CollectiveName")) or " ".join(filter(None, (
            _xml_text(author.find("ForeName")), _xml_text(author.find("LastName")))))
        if name:
            authors.append(name)
    year = _xml_text(article.find("Journal/JournalIssue/PubDate/Year"))
    publication = PublicationMetadata("MED", pmid, pmcid=pmcid,
        authors=bounded(", ".join(authors), "authors", 512),
        journal=bounded(_xml_text(article.find("Journal/Title")), "journal", 192),
        publication_date=year if re.fullmatch(r"[1-9][0-9]{3}", year) else None,
        volume=bounded(_xml_text(article.find("Journal/JournalIssue/Volume")), "volume", 48),
        issue=bounded(_xml_text(article.find("Journal/JournalIssue/Issue")), "issue", 48),
        pages=bounded(_xml_text(article.find("Pagination/MedlinePgn")), "pages", 80))
    status = SourceStatus.ABSTRACT if excerpt else SourceStatus.MISSING
    return (ResearchSource(title[:320], PUBMED_RECORD + pmid + "/", status, doi, pmid,
        bounded(excerpt, "excerpt", excerpt_limit) or "", tuple(omissions), publication=publication,
        publisher_url=doi_link(doi)),)


class PubMed:
    """Keyless NCBI E-utilities discovery and exact-PMID abstract lookup."""
    def __init__(self, *, fixture=None, results=8):
        self._fixture = fixture
        self.route = ResearchRoute("pubmed", "PubMed · biomedical literature", PUBMED_DESTINATION,
            "eutils-v1", (ResearchOperation.SEARCH, ResearchOperation.RETRIEVE),
            fixture=fixture is not None, limits=_limits(results))

    def target(self, operation, value, *, pmcid=None):
        if operation is ResearchOperation.SEARCH:
            match = _EPMC_EXACT.fullmatch(value)
            term = f"{match[1]}[uid]" if match else value
            params = urlencode(dict(db="pubmed", term=term, retmode="json", retmax=self.route.limits.results))
            return ResearchTarget(value, f"{PUBMED_API}/esearch.fcgi?{params}", effective_query=term)
        if operation is not ResearchOperation.RETRIEVE:
            raise ResearchError("research_operation_unsupported")
        match = _PUBMED_URL.fullmatch(value)
        pmid = match[1] if match else value
        if not re.fullmatch(_PMID, pmid):
            raise ResearchError("research_unsupported_retrieval_url")
        params = urlencode(dict(db="pubmed", id=pmid, retmode="xml"))
        return ResearchTarget(PUBMED_RECORD + pmid + "/", f"{PUBMED_API}/efetch.fcgi?{params}")

    def execute(self, preview, *, cancelled, before_send, on_response):
        search = preview.operation is ResearchOperation.SEARCH
        raw = _fetch(self, preview, _JSON if search else _XML, _PUBMED_RATE, cancelled=cancelled,
                     before_send=before_send, on_response=on_response)
        if search:
            match = _EPMC_EXACT.fullmatch(preview.target.value)
            return _pubmed_ids(raw, self.route.limits.results, match[1] if match else None)
        pmid = preview.target.value.rstrip("/").rsplit("/", 1)[-1]
        return _pubmed_article(raw, pmid, self.route.limits.excerpt_characters, cancelled)


def _web_hits(raw, engine, limit):
    payload = _json(raw)
    rows = payload.get("results")
    if type(rows) is not list:
        raise ResearchError("research_searxng_json_unavailable")
    unresponsive = payload.get("unresponsive_engines", [])
    if (type(unresponsive) is not list or any(
            type(item) is not list or len(item) != 2 or item[0] != engine for item in unresponsive)):
        raise ResearchError("research_searxng_engine_mismatch")
    if not rows and unresponsive:
        raise ResearchError("research_searxng_engine_unavailable")
    sources = {}
    for row in rows:
        if type(row) is not dict or row.get("engine") != engine or row.get("engines") != [engine]:
            # A configured server can make additional requests. Reject reported other engines.
            raise ResearchError("research_searxng_engine_mismatch")
        try:
            url = public_document_url(row.get("url"))
        except ResearchError:
            continue
        title = row.get("title")
        if type(title) is not str or not (title := _html_text(title)):
            continue
        snippet = row.get("content")
        snippet = _html_text(snippet) if type(snippet) is str else ""
        omissions = ("search_snippet_only", "document_not_retrieved") if snippet else ("metadata_only",)
        if len(title) > 320:
            omissions += ("title_truncated",)
        if len(snippet) > 512:
            omissions += ("snippet_truncated",)
        if len(sources) < limit:
            sources.setdefault(url, ResearchSource(title[:320], url, SourceStatus.DISCOVERED,
                                                   excerpt=snippet[:512], omissions=omissions))
    return tuple(sources.values())


class SearXNG:
    """Search one configured HTTPS instance and one explicit engine, without fallback."""
    def __init__(self, instance, engine, *, fixture=None, results=8, language="all"):
        try:
            instance = searxng_instance_url(instance)
            self._engine = searxng_engine_name(engine)
            self._language = searxng_search_language(language)
        except ValueError:
            raise ResearchError("research_searxng_configuration_required") from None
        if not instance or not self._engine:
            raise ResearchError("research_searxng_configuration_required")
        instance = public_document_url(instance).rstrip("/")
        self._fixture = fixture
        self.route = ResearchRoute("searxng", f"SearXNG · {self._engine}", instance,
            f"json-v1:{self._engine}:{self._language}", (ResearchOperation.SEARCH,),
            fixture=fixture is not None, limits=_limits(results),
            recipient_note=(f"The configured SearXNG operator may forward the query to its search engines. "
                            f"PyxCybSim requests only the {self._engine} engine and does not fall back. "
                            "The operator's upstream behavior is outside PyxCybSim's control."))

    def target(self, operation, value, *, pmcid=None):
        if operation is not ResearchOperation.SEARCH:
            raise ResearchError("research_operation_unsupported")
        if "!" in normalize("NFKC", value):
            raise ResearchError("research_searxng_query_control_unsupported")
        params = urlencode(dict(q=value, format="json", engines=self._engine, language=self._language))
        return ResearchTarget(value, f"{self.route.destination}/search?{params}", effective_query=value)

    def execute(self, preview, *, cancelled, before_send, on_response):
        try:
            raw = _fetch(self, preview, _JSON, _SEARXNG_RATE, cancelled=cancelled,
                         before_send=before_send, on_response=on_response)
        except ResearchError as exc:
            if exc.code in {"research_http_rejected", "research_content_type_unsupported"}:
                raise ResearchError("research_searxng_json_unavailable") from None
            raise
        return _web_hits(raw, self._engine, self.route.limits.results)
