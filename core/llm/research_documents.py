"""Read one deliberately selected public document as bounded, inert evidence."""
from __future__ import annotations

from hashlib import sha256
from html.parser import HTMLParser
from unicodedata import category
from urllib.parse import urlsplit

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

_RATE = RateLimit()
_MEDIA = frozenset({"text/html", "text/plain", "text/markdown", "application/json"})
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


def extract_document(payload, *, url, limits, cancelled):
    if type(payload) is not HTTPPayload or type(payload.body) is not bytes:
        raise ResearchError("research_invalid_backend_result")
    if len(payload.body) > limits.response_bytes:
        raise ResearchError("research_response_too_large")
    if payload.media_type == "application/pdf" or b"%PDF-" in payload.body[:1024]:
        raise ResearchError("research_pdf_extraction_unsupported")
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


class PublicDocument:
    """A one-URL backend. Even a same-host redirect requires a new selection."""
    def __init__(self, url, *, fixture=None, limits: ResearchLimits | None = None):
        self._url = public_document_url(url)
        self._fixture = fixture
        limits = ResearchLimits(results=1) if limits is None else limits
        if (type(limits) is not ResearchLimits or limits.requests != 1 or limits.redirects != 0
                or not 0 < limits.seconds <= 12 or not 0 < limits.response_bytes <= 512 * 1024
                or not limits.response_bytes <= limits.http_bytes <= 576 * 1024
                or not 0 < limits.excerpt_characters <= 4000 or limits.results != 1):
            raise ResearchError("research_invalid_document_limits")
        host = urlsplit(self._url).hostname
        self.route = ResearchRoute("public-document", "Public document", f"https://{host}",
            "inert-text-v1", (ResearchOperation.DOCUMENT,), fixture=fixture is not None, limits=limits,
            recipient_note="Read only URLs whose access rules permit retrieval. Redirects are blocked.")

    def target(self, operation, value, *, pmcid=None):
        if operation is not ResearchOperation.DOCUMENT:
            raise ResearchError("research_operation_unsupported")
        url = public_document_url(value)
        if url != self._url:
            raise ResearchError("research_destination_not_permitted")
        return ResearchTarget(url, url)

    def execute(self, preview, *, cancelled, before_send, on_response):
        target = approved_target(self, preview)
        limits = self.route.limits
        if self._fixture is None:
            url = urlsplit(target.outbound_url)
            request = request_bytes(url.hostname, url.path, ", ".join(sorted(_MEDIA)))
            payload = exchange(url.hostname, request, limits, cancelled=cancelled,
                               before_send=before_send, on_response=on_response, rate=_RATE, accepted=_MEDIA,
                               unsupported_media={"application/pdf": "research_pdf_extraction_unsupported"})
        else:
            payload = self._fixture.get(target.outbound_url, limits, cancelled=cancelled,
                                        before_send=before_send, on_response=on_response)
        return (extract_document(payload, url=target.value, limits=limits, cancelled=cancelled),)
