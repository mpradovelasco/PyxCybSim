"""Human-readable presentation of the context already admitted to a request."""

from __future__ import annotations

import json
from itertools import groupby

from core.llm.assistance import PreparedQuestion
from core.llm.research import EVIDENCE_ROLE

EMPTY_CONTEXT_PREVIEW = (
    "No current prepared request. Write a question in Conversation and select any evidence you want "
    "to use. Use Sources to inspect selected results. For a PDF, extract the chosen pages and add their text to Conversation. "
    "Then choose Prepare / Review here to see the included text before sending. "
    "Previous messages are in Conversation. Check Review / Audit for previous execution details."
)

_ENTRY_TITLES = {
    "assistant": "Previous assistant message",
    "user": "Previous user message",
    "explicit_attachment": "Text attachment",
    "selected_source": "Selected project source",
    "scientific_result": "Scientific result",
    "scientific_result_file": "Scientific dataset",
    "scientific_result_record": "External result metadata",
    "scientific_working_memory": "Scientific Memory",
    "embedding_document": "Embedding input",
    "embedding_query": "Embedding query",
}


def _page_list(pages):
    if not pages:
        return "none"
    spans = []
    for _, group in groupby(enumerate(sorted(pages)), key=lambda pair: pair[1] - pair[0]):
        numbers = [page for _, page in group]
        spans.append(str(numbers[0]) if len(numbers) == 1 else f"{numbers[0]}–{numbers[-1]}")
    description = " and ".join((", ".join(spans[:-1]), spans[-1])) if len(spans) > 1 else spans[0]
    return f"{'page' if len(pages) == 1 else 'pages'} {description}"


def _append_pages(lines, label, pages):
    if pages:
        lines.append(f"{label}: {_page_list(pages)}")


def _pdf_block(review, evidence):
    first, last = review.first_page, review.last_page
    selected = set(range(first, last + 1))
    total = review.source.pdf_page_count
    prepared = {record["pdf_page"] for record in evidence}
    extracted = {page.page_number for page in review.pages if page.text}
    source = evidence[0]
    lines = [
        f"PDF · {source['title']}",
        f"{total} physical pages · Selected for extraction: {_page_list(selected)} of {total}",
        f"Extracted with readable text: {_page_list(extracted)}",
        f"Prepared for this request: {_page_list(prepared)}",
    ]
    _append_pages(lines, "Outside selected range", set(range(1, total + 1)) - selected)
    _append_pages(lines, "Extracted, excluded from request", extracted - prepared)
    _append_pages(lines, "No readable text", review.blank_pages)
    _append_pages(lines, "Omitted by extraction limits", review.omitted_pages)
    _append_pages(lines, "Shortened during extraction", tuple(page.page_number for page in review.pages if page.truncated))
    limits = {
        "pdf_page_limit_reached": "Extraction reached the page limit.",
        "pdf_character_limit_reached": "Extraction reached the total character limit.",
        "pdf_page_text_truncated": "Extraction reached the per-page character limit.",
    }
    lines.extend(limits[code] for code in review.omissions if code in limits)
    lines.extend((f"Source: {source['url']}", f"PDF SHA-256: {source['content_sha256']}",
                  f"Download receipt: {source['retrieval_receipt']}",
                  "Extracted from the embedded PDF text layer. Image-only text requires OCR elsewhere."))
    for record in evidence:
        lines.extend(("", f"Excerpt · page {record['pdf_page']} · {record['citation']}", record["excerpt"]))
    return "\n".join(lines)


def _research_block(record):
    lines = [f"{record['evidence'].capitalize()} · {record['title']}",
             f"Source: {record['url']}", f"Citation: {record['citation']}"]
    for label, key in (("Section", "section"), ("PMID", "pmid"), ("Indexed DOI", "doi_reported_by_index"),
                       ("Content SHA-256", "content_sha256"), ("License", "license")):
        if record.get(key):
            lines.append(f"{label}: {record[key]}")
    if record.get("limitations"):
        lines.append("Coverage: " + ", ".join(item.replace("_", " ") for item in record["limitations"]))
    lines.extend(("", record["excerpt"]))
    return "\n".join(lines)


def _text_block(item, text):
    title = _ENTRY_TITLES.get(item.role, item.role.replace("_", " ").capitalize())
    if item.handle == "explicit_context":
        title = "Pasted context"
    locator = item.locator
    if item.role in {"scientific_result", "scientific_result_file", "scientific_result_record"}:
        locator = locator.split("\n", 1)[0]
    if item.role == "scientific_result_record":
        text = ("Selected metadata excerpt included." if item.truncated else "Full selected metadata record included.")
        text += " Exact Preview shows the underlying record."
    locator += " · Shortened" if item.truncated else ""
    return f"{title} · {locator}\n\n{text}"


def prepared_context_text(prepared):
    """Project existing bodies and coverage; this performs no selection or I/O."""
    preview = prepared.preview
    sections = [f"Prepared request: {preview.request.request_id}\nPreview identity: {preview.preview_hash}"]
    if isinstance(prepared.shared, PreparedQuestion):
        pdf_evidence = {}
        blocks = []
        for entry in prepared.shared.composition.entries:
            if entry.role != EVIDENCE_ROLE:
                blocks.append(_text_block(entry, entry.text))
                continue
            record = json.loads(entry.text)
            if "pdf_selected_range" in record:
                pdf_evidence.setdefault(record["document_capture"], []).append(record)
            else:
                blocks.append(_research_block(record))
        sections.extend(_pdf_block(review, pdf_evidence[review.source.identity]) for review in prepared.pdf_reviews
                        if review.source.identity in pdf_evidence)
        sections.extend(blocks)
        selection = prepared.shared.conversation_selection
        if selection and selection.omitted_pairs:
            reason = "to fit the available context" if selection.enabled else "by the current request settings"
            sections.append(f"Previous conversation: {selection.omitted_pairs} exchanges excluded {reason}.")
    else:
        sections.append("Embedding stage. Generation evidence is held for a separate preparation.")
        # The serialized embedding preview is the exact staged text, including any recipe prefix.
        texts = json.loads(preview.serialized_messages)["texts"]
        sections.append("\n\n".join(f"Prepared embedding text {index}\n\n{text}"
                                    for index, text in enumerate(texts, 1)))
    if not preview.context.items:
        sections.append("This request has no included context sources.")
    if preview.context.omissions:
        sections.append("Coverage and budget details\n" + "\n".join(preview.context.omissions))
    return "\n\n".join(sections)
