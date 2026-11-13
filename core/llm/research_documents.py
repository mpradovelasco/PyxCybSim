"""Read one deliberately selected public document as bounded, inert evidence."""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from html.parser import HTMLParser
from time import monotonic
from unicodedata import category
from urllib.parse import unquote, urlsplit

from .research import (
    ResearchError,
    ResearchLimits,
    ResearchOperation,
    ResearchRoute,
    ResearchSource,
    ResearchTarget,
    SourceStatus,
)
from .research_http import (
    HTTPPayload,
    RateLimit,
    approved_target,
    exchange,
    public_document_url,
    request_bytes,
)
from .research_pdf import PDF_BYTES, PDF_MEDIA, extract_pdf, inspect_pdf
from .research_settings import PDFLimits

_RATE = RateLimit()
_DEFAULT_PDF_LIMITS = PDFLimits()
_MEDIA = frozenset({"text/html", "text/plain", "text/markdown", "application/json", PDF_MEDIA})
_HIDDEN = {"script", "style", "template", "noscript", "svg", "iframe", "object", "textarea", "nav",
           "footer", "aside"}
_BLOCK = {"p", "br", "li", "div", "section", "main", "article", "pre", "blockquote", "tr", "td", "th"}
_HEADINGS = {"h1", "h2", "h3", "h4", "h5", "h6"}


def _clean(text):
    safe = "".join(char for char in text if category(char) not in {"Cf", "Cs"}
                   and (category(char) != "Cc" or char.isspace()))
    return " ".join(safe.split())


class _DocumentHTML(HTMLParser):
    """Only characters and paragraph boundaries are captured, never page resources."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.hidden = []
        self.in_head = False
        self.in_title = False
        self.heading_tag = None
        self.title = []
        self.heading = []
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in _HIDDEN:
            self.hidden.append(tag)
        elif not self.hidden:
            if tag == "head":
                self.in_head = True
            elif tag == "title":
                self.in_title = True
            elif tag in _HEADINGS and not self.heading:
                self.heading_tag = tag
            if tag in _BLOCK or tag in _HEADINGS:
                self.parts.append("\n")

    def handle_endtag(self, tag):
        if self.hidden:
            if self.hidden[-1] == tag:
                self.hidden.pop()
            return
        if tag == "head":
            self.in_head = self.in_title = False
        elif tag == "title":
            self.in_title = False
        elif tag == self.heading_tag:
            self.heading_tag = None
        if tag in _BLOCK or tag in _HEADINGS:
            self.parts.append("\n")

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_data(self, data):
        if self.hidden:
            return
        if self.in_title:
            self.title.append(data)
        elif not self.in_head:
            self.parts.append(data)
            if self.heading_tag is not None:
                self.heading.append(data)


def extract_document(payload, *, url, limits, cancelled, deadline=None, expect_pdf=False):
    if type(payload) is not HTTPPayload or type(payload.body) is not bytes:
        raise ResearchError("research_invalid_backend_result")
    if len(payload.body) > limits.response_bytes:
        raise ResearchError("research_response_too_large")
    if expect_pdf and payload.media_type != PDF_MEDIA:
        raise ResearchError("research_pdf_expected")
    if payload.media_type == PDF_MEDIA:
        sections, omissions = extract_pdf(
            payload.body, excerpt_limit=limits.excerpt_characters, cancelled=cancelled,
            deadline=monotonic() + limits.seconds if deadline is None else deadline,
        )
        filename = _clean(unquote(urlsplit(url).path.rsplit("/", 1)[-1])) or url
        return ResearchSource(
            filename[:320], url, SourceStatus.DOCUMENT, omissions=omissions, final_url=url,
            sections=sections, content_type=PDF_MEDIA, content_sha256=sha256(payload.body).hexdigest(),
            content_bytes=len(payload.body),
        )
    if b"%PDF-" in payload.body[:1024]:
        raise ResearchError("research_pdf_mime_mismatch")
    if payload.media_type not in _MEDIA:
        raise ResearchError("research_content_type_unsupported")
    if cancelled():
        raise ResearchError("research_cancelled")
    try:
        decoded = payload.body.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ResearchError("research_document_invalid_encoding") from None

    title, heading, omissions = url, None, ("partial_document_capture",)
    if payload.media_type == "text/html":
        parser = _DocumentHTML()
        try:
            for offset in range(0, len(decoded), 8192):
                if cancelled():
                    raise ResearchError("research_cancelled")
                parser.feed(decoded[offset:offset + 8192])
            parser.close()
        except (ValueError, AssertionError) as exc:
            if isinstance(exc, ResearchError):
                raise
            raise ResearchError("research_document_malformed") from None
        title = _clean("".join(parser.title)) or url
        heading = _clean("".join(parser.heading))[:160] or None
        decoded = "".join(parser.parts)
        omissions += ("html_text_only",)
    elif payload.media_type in {"text/markdown", "application/json"}:
        omissions += ("structured_text_not_interpreted",)
    if cancelled():
        raise ResearchError("research_cancelled")
    excerpt = "\n".join(line for raw in decoded.splitlines() if (line := _clean(raw)))
    if not excerpt:
        raise ResearchError("research_document_no_readable_text")
    if len(excerpt) > limits.excerpt_characters:
        omissions += ("excerpt_truncated",)
    if len(title) > 320:
        omissions += ("title_truncated",)
    return ResearchSource(title[:320], url, SourceStatus.DOCUMENT,
        excerpt=excerpt[:limits.excerpt_characters], omissions=omissions, final_url=url,
        section_heading=heading, content_type=payload.media_type, content_sha256=sha256(payload.body).hexdigest(),
        content_bytes=len(payload.body))


@dataclass(frozen=True, slots=True)
class _DownloadedPDF:
    source: ResearchSource
    body: bytes


class PublicDocument:
    """A one-URL backend. Even a same-host redirect requires a new selection."""
    def __init__(self, url, *, fixture=None, limits: ResearchLimits | None = None,
                 defer_pdf=False, pdf_limits: PDFLimits = _DEFAULT_PDF_LIMITS):
        self._url = public_document_url(url)
        self._fixture = fixture
        limits = ResearchLimits(results=1, response_bytes=PDF_BYTES,
                                http_bytes=PDF_BYTES + 64 * 1024) if limits is None else limits
        if (type(limits) is not ResearchLimits or limits.requests != 1 or limits.redirects != 0
                or not 0 < limits.seconds <= 12 or not 0 < limits.response_bytes <= PDF_BYTES
                or not limits.response_bytes <= limits.http_bytes <= PDF_BYTES + 64 * 1024
                or not 0 < limits.excerpt_characters <= 4000 or limits.results != 1):
            raise ResearchError("research_invalid_document_limits")
        self._defer_pdf = defer_pdf is True
        if type(pdf_limits) is not PDFLimits:
            raise ResearchError("research_invalid_document_limits")
        self._pdf_limits = pdf_limits
        host = urlsplit(self._url).hostname
        note = ("Download the PDF first. Open and select pages before extracting text."
                if self._defer_pdf else "PDF text extraction is limited to the first 12 pages and 4 seconds.")
        self.route = ResearchRoute("public-document", "Public document", f"https://{host}",
            "inert-document-v3" if self._defer_pdf else "inert-document-v2",
            (ResearchOperation.DOCUMENT,), fixture=fixture is not None, limits=limits,
            recipient_note="Read only URLs whose access rules permit retrieval. Redirects are blocked. " + note,
            pdf_download_limits=(ResearchLimits(results=1, response_bytes=pdf_limits.download_bytes,
                http_bytes=pdf_limits.download_bytes + 64 * 1024) if self._defer_pdf else None))

    def target(self, operation, value, *, pmcid=None):
        if operation is not ResearchOperation.DOCUMENT:
            raise ResearchError("research_operation_unsupported")
        url = public_document_url(value)
        if url != self._url:
            raise ResearchError("research_destination_not_permitted")
        return ResearchTarget(url, url)

    def execute(self, preview, *, cancelled, before_send, on_response):
        target = approved_target(self, preview)
        limits = self.route.limits_for(preview.operation, expect_pdf=preview.expect_pdf)
        unsupported_media = (None if not self._defer_pdf or preview.expect_pdf else
                             {PDF_MEDIA: "research_pdf_explicit_download_required"})
        deadline = monotonic() + limits.seconds
        if self._fixture is None:
            url = urlsplit(target.outbound_url)
            request = request_bytes(url.hostname, url.path, ", ".join(sorted(_MEDIA)))
            payload = exchange(url.hostname, request, limits, cancelled=cancelled,
                               before_send=before_send, on_response=on_response, rate=_RATE, accepted=_MEDIA,
                               rejected={401: "research_document_access_restricted",
                                         403: "research_document_access_restricted"},
                               unsupported_media=unsupported_media)
        else:
            payload = self._fixture.get(target.outbound_url, limits, cancelled=cancelled,
                                        before_send=before_send, on_response=on_response)
        if self._defer_pdf and type(payload) is HTTPPayload and payload.media_type == PDF_MEDIA:
            if unsupported_media is not None:
                raise ResearchError(unsupported_media[PDF_MEDIA])
            if type(payload.body) is not bytes:
                raise ResearchError("research_invalid_backend_result")
            if len(payload.body) > limits.response_bytes:
                raise ResearchError("research_response_too_large")
            total = inspect_pdf(payload.body, limits=self._pdf_limits, cancelled=cancelled, deadline=deadline)
            filename = _clean(unquote(urlsplit(target.value).path.rsplit("/", 1)[-1])) or target.value
            source = ResearchSource(filename[:320], target.value, SourceStatus.DOCUMENT, final_url=target.value,
                content_type=PDF_MEDIA, content_sha256=sha256(payload.body).hexdigest(),
                content_bytes=len(payload.body), pdf_page_count=total)
            return _DownloadedPDF(source, payload.body)
        return (extract_document(payload, url=target.value, limits=limits, cancelled=cancelled,
                                 deadline=deadline, expect_pdf=preview.expect_pdf),)
