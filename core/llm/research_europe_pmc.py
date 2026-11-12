"""Europe PMC discovery and fixed-host abstract and open-access XML retrieval."""
from __future__ import annotations

import json
import re
import socket
import ssl
from dataclasses import replace
from datetime import date
from html.parser import HTMLParser
from unicodedata import category
from urllib.parse import quote, urlencode, urlsplit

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
from .research_full_text import parse_full_text
from .research_http import RateLimit as _RateLimit
from .research_http import (
    approved_target,
    exchange,
    numeric_address,
    public_document_url,
    request_bytes,
)

HOST = "www.ebi.ac.uk"
DESTINATION = f"https://{HOST}"
REST_PATH = "/europepmc/webservices/rest"
PATH = REST_PATH + "/search"
ENDPOINT = DESTINATION + PATH
ARTICLE = "https://europepmc.org/article/"
_PMID = r"[1-9][0-9]{0,11}"
_MED_URL = re.compile(r"(?i:https://europepmc\.org)/article/MED/(" + _PMID + r")")
_EXACT_MED_QUERY = re.compile(r"EXT_ID:(" + _PMID + r") AND SRC:MED")
_FULL_TEXT_PATH = re.compile(REST_PATH + r"/PMC" + _PMID + r"/fullTextXML")
_ROUTE = ResearchRoute("europe-pmc", "Europe PMC · biomedical literature", DESTINATION, "rest-v4",
                       (ResearchOperation.SEARCH, ResearchOperation.RETRIEVE,
                        ResearchOperation.FULL_TEXT_LOOKUP, ResearchOperation.FULL_TEXT),
                       full_text_limits=ResearchLimits(
                           response_bytes=2 * 1024 * 1024, http_bytes=2112 * 1024, results=1))


_RATE = _RateLimit()


def _numeric_address(resolver):
    return numeric_address(HOST, resolver, socket)


def _request_bytes(url):
    parsed = urlsplit(url)
    if (parsed.path == PATH and parsed.query and parsed.query.isascii()
            and not re.search(r"[^A-Za-z0-9&=+%_.~*-]", parsed.query)):
        target, accept = f"{PATH}?{parsed.query}", "application/json"
    elif _FULL_TEXT_PATH.fullmatch(parsed.path):
        target, accept = parsed.path, "application/xml"
    else:
        raise ResearchError("research_forbidden_endpoint")
    if url != f"{DESTINATION}{target}":
        raise ResearchError("research_forbidden_endpoint")
    return request_bytes(HOST, target, accept)


class _HTTPS:
    """Fixed Europe PMC endpoint and content policy."""
    def get(self, url, limits, *, cancelled, before_send, on_response):
        request = _request_bytes(url)
        xml = bool(_FULL_TEXT_PATH.fullmatch(urlsplit(url).path))
        accepted = {"application/xml", "text/xml"} if xml else {"application/json"}
        rejected = dict.fromkeys((403, 404, 410), "research_full_text_unavailable") if xml else None
        return exchange(HOST, request, limits, cancelled=cancelled, before_send=before_send,
                        on_response=on_response, rate=_RATE, accepted=accepted, rejected=rejected,
                        sockets=socket, tls_api=ssl).body


class _InertText(HTMLParser):
    """Extract text from API fields without interpreting URLs or loading resources."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.hidden = []

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "template", "noscript"}:
            self.hidden.append(tag)
        elif tag in {"p", "br", "li", "div", "section"} and not self.hidden:
            self.parts.append(" ")

    def handle_endtag(self, tag):
        if self.hidden and self.hidden[-1] == tag:
            self.hidden.pop()
        elif tag in {"p", "li", "div", "section"} and not self.hidden:
            self.parts.append(" ")

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def _text(value):
    if type(value) is not str:
        raise ResearchError("research_malformed_results")
    parser = _InertText()
    parser.feed(value)
    parser.close()
    return " ".join("".join(char for char in "".join(parser.parts)
                            if category(char) not in {"Cf", "Cs"} and
                            (category(char) != "Cc" or char.isspace())).split())


def _optional_text(value, field, limit, omissions):
    if value is None or value == "":
        return None
    if type(value) is not str:
        omissions.append(f"{field}_unverified")
        return None
    value = _text(value)
    if len(value) > limit:
        omissions.append(f"{field}_truncated")
    return value[:limit] or None


def _publication_date(value, omissions):
    stamp = value.get("firstPublicationDate")
    if stamp is not None and stamp != "":
        if type(stamp) is str and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", stamp):
            try:
                return date.fromisoformat(stamp).isoformat()
            except ValueError:
                pass
        omissions.append("publication_date_unverified")
    year = value.get("pubYear")
    if year is None or year == "":
        return None
    if type(year) is str and re.fullmatch(r"[1-9][0-9]{3}", year):
        return year
    omissions.append("publication_year_unverified")
    return None


def _publication(value, source, identity, omissions):
    pmcid = value.get("pmcid")
    if type(pmcid) is not str or not re.fullmatch("PMC" + _PMID, pmcid):
        if pmcid is not None and pmcid != "":
            omissions.append("pmcid_unverified")
        pmcid = None
    journal_info = value.get("journalInfo")
    if type(journal_info) is not dict:
        if journal_info is not None:
            omissions.append("journal_metadata_unverified")
        journal_info = {}
    journal = journal_info.get("journal")
    journal_title = journal.get("title") if type(journal) is dict else None
    if journal is not None and type(journal) is not dict:
        omissions.append("journal_unverified")
    return PublicationMetadata(source, identity, pmcid=pmcid,
        authors=_optional_text(value.get("authorString"), "authors", 512, omissions),
        journal=(_optional_text(journal_title, "journal", 192, omissions)
                 or _optional_text(value.get("journalTitle"), "journal", 192, omissions)),
        publication_date=_publication_date(value, omissions),
        volume=_optional_text(journal_info.get("volume"), "volume", 48, omissions),
        issue=_optional_text(journal_info.get("issue"), "issue", 48, omissions),
        pages=_optional_text(value.get("pageInfo"), "pages", 80, omissions),
        is_open_access={"Y": True, "N": False}.get(str(value.get("isOpenAccess"))),
        in_europe_pmc={"Y": True, "N": False}.get(str(value.get("inEPMC"))))


def _public_pdf_link(record, omissions):
    """Retain one explicit public PDF link reported by the index."""
    links = record.get("fullTextUrlList")
    if type(links) is not dict or type(rows := links.get("fullTextUrl")) is not list:
        return None
    if len(rows) > 32:
        omissions.append("indexed_pdf_link_unverified")
        return None
    candidates = set()
    for row in rows:
        if type(row) is not dict or str(row.get("documentStyle")).casefold() != "pdf":
            continue
        if str(row.get("availability")).casefold() not in {"free", "open access", "openaccess"}:
            continue
        try:
            candidates.add(public_document_url(row.get("url")))
        except ResearchError:
            omissions.append("indexed_pdf_link_unverified")
    if len(candidates) == 1:
        omissions.append("indexed_pdf_link_not_retrieved")
        return next(iter(candidates))
    if candidates:
        omissions.append("multiple_indexed_pdf_links")
    return None


def _record(value, *, expected_pmid, retrieve, excerpt_limit):
    if type(value) is not dict:
        raise ResearchError("research_malformed_results")
    source, identity = value.get("source"), value.get("id")
    if (type(source) is not str or not re.fullmatch(r"[A-Z]{2,5}", source)
            or type(identity) is not str or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", identity)):
        raise ResearchError("research_malformed_results")
    pmid = identity if source == "MED" and re.fullmatch(_PMID, identity) else None
    reported_pmid = value.get("pmid")
    if ((source == "MED" and (pmid is None or reported_pmid not in (None, "", pmid)))
            or (expected_pmid is not None and pmid != expected_pmid)):
        raise ResearchError("research_record_identity_mismatch")
    title = _text(value.get("title"))
    if not title:
        raise ResearchError("research_malformed_results")
    omissions = []
    if len(title) > 320:
        omissions.append("title_truncated")
    doi = value.get("doi")
    if type(doi) is not str or not DOI_PATTERN.fullmatch(doi):
        if doi is not None and doi != "":
            omissions.append("doi_unverified")
        doi = None
    publication = _publication(value, source, identity, omissions)

    excerpt = ""
    status = SourceStatus.DISCOVERED
    if not retrieve:
        omissions.append("metadata_only")
        if pmid is None:
            omissions.append("retrieval_unsupported_for_record")
    else:
        abstract = value.get("abstractText")
        excerpt = "" if abstract is None else _text(abstract)
        status = SourceStatus.ABSTRACT if excerpt else SourceStatus.MISSING
        omissions.append("abstract_only" if excerpt else "abstract_unavailable")
        if len(excerpt) > excerpt_limit:
            omissions.append("excerpt_truncated")
    pdf = _public_pdf_link(value, omissions)
    return ResearchSource(title[:320], f"{ARTICLE}{source}/{identity}", status, doi,
                          pmid, excerpt[:excerpt_limit], tuple(omissions), publication=publication,
                          publisher_url=doi_link(doi), publisher_pdf_url=pdf)


def doi_link(doi):
    """A syntactically verified DOI resolver link. Publisher access is still unknown."""
    return f"https://doi.org/{quote(doi, safe='/')}" if doi else None


def _unique_json_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate JSON key")
    return result


class EuropePMC:
    """Bounded Europe PMC REST route. A trusted host can supply an offline fixture."""
    def __init__(self, *, fixture=None, results=8):
        if type(results) is not int or not 1 <= results <= 8:
            raise ResearchError("research_invalid_result_limit")
        self._http = _HTTPS() if fixture is None else fixture
        self._route = replace(_ROUTE, fixture=fixture is not None, limits=replace(_ROUTE.limits, results=results))

    @property
    def route(self):
        return self._route

    def target(self, operation, value, *, pmcid=None):
        if operation is ResearchOperation.SEARCH:
            query, kind, size = value, "lite", self.route.limits.results
        elif operation in {ResearchOperation.RETRIEVE, ResearchOperation.FULL_TEXT_LOOKUP, ResearchOperation.FULL_TEXT}:
            match = _MED_URL.fullmatch(value)
            if not match:
                raise ResearchError("research_unsupported_retrieval_url")
            pmid = match[1]
            value = f"{ARTICLE}MED/{pmid}"
            if operation is ResearchOperation.FULL_TEXT:
                if not isinstance(pmcid, str) or not re.fullmatch("PMC" + _PMID, pmcid):
                    raise ResearchError("research_full_text_unavailable")
                return ResearchTarget(value, f"{DESTINATION}{REST_PATH}/{pmcid}/fullTextXML", pmcid=pmcid)
            query, kind, size = f"EXT_ID:{pmid} AND SRC:MED", "core", 1
        else:
            raise ResearchError("research_operation_unsupported")
        params = urlencode(dict(query=query, format="json", resultType=kind, pageSize=size))
        return ResearchTarget(value, f"{ENDPOINT}?{params}", effective_query=query)

    def execute(self, preview, *, cancelled, before_send, on_response):
        target = approved_target(self, preview)
        limits = preview.route.limits_for(preview.operation)
        raw = self._http.get(target.outbound_url, limits, cancelled=cancelled,
                             before_send=before_send, on_response=on_response)
        if type(raw) is not bytes or len(raw) > limits.response_bytes:
            raise ResearchError("research_response_too_large")
        if preview.operation is ResearchOperation.FULL_TEXT:
            pmid = target.value.rsplit("/", 1)[-1]
            sections, license_url, doi, omissions = parse_full_text(
                raw, pmid=pmid, pmcid=target.pmcid, excerpt_limit=limits.excerpt_characters, cancelled=cancelled)
            return (ResearchSource("Europe PMC full text", target.value, SourceStatus.FULL_TEXT,
                doi, pmid, omissions=omissions, publication=PublicationMetadata("MED", pmid, target.pmcid),
                license_url=license_url, sections=sections),)
        retrieve = preview.operation is ResearchOperation.RETRIEVE
        exact_query = _EXACT_MED_QUERY.fullmatch(target.value)
        pmid = (exact_query[1] if exact_query else None) if preview.operation is ResearchOperation.SEARCH else (
            target.value.rsplit("/", 1)[-1])
        try:
            payload = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_json_object)
            results = payload["resultList"]["result"]
            if type(results) is not list or len(results) > preview.route.limits.results:
                raise ValueError
            # A page capped at one row cannot establish uniqueness on its own.
            hit_count = payload.get("hitCount", len(results) if pmid is None else None)
            if type(hit_count) is not int or hit_count < len(results):
                raise ValueError
        except (ValueError, TypeError, KeyError, RecursionError):
            raise ResearchError("research_malformed_results") from None
        if pmid is not None:
            if hit_count > 1:
                raise ResearchError("research_ambiguous_publication")
            if hit_count != len(results):
                raise ResearchError("research_malformed_results")
        sources = tuple(_record(item, expected_pmid=pmid, retrieve=retrieve,
                        excerpt_limit=preview.route.limits.excerpt_characters) for item in results)
        if len({source.canonical_url for source in sources}) != len(sources):
            raise ResearchError("research_ambiguous_publication")
        return sources
