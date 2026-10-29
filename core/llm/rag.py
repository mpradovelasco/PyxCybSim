"""Explicit, bounded evidence ingestion and authorized L1 embedding stages.

No directory discovery, source execution, implicit provider calls or independent
configuration store. Hashes detect drift, not malicious replacement of code.
"""
from __future__ import annotations

import ast
import hashlib
import json
import math
import re
import time
from collections.abc import Callable
from dataclasses import dataclass, replace
from itertools import pairwise
from pathlib import Path

from . import contracts as c
from .cache import CacheRecord, DiskCache
from .client import CancellationToken, LLMClient, LLMExecutionError, serialized_payload
from .profiles import digest, reject_secrets
from .providers.base import validate_vectors

EXTRACTOR = "utf8-structural-v2"
CHUNKER = "whole-spans-context-v2"
MAX_SOURCE_BYTES = 512_000
MAX_COLLECTION_BYTES = 2_000_000
MAX_EMBEDDING_ITEMS = 128
MAX_CHUNKS = 2048


class EvidenceError(ValueError):
    """Safe diagnostic code; source/vendor/OS messages are not exposed."""


@dataclass(frozen=True, slots=True)
class SourceSelection(c._Value):
    project: str
    collection: str
    root: str
    logical_path: str
    approved_document: bool = False


@dataclass(frozen=True, slots=True)
class SourceIdentity(c._Value):
    selection: SourceSelection
    source_id: str
    resolved_location: str
    raw_hash: str
    normalized_hash: str
    format: str
    extractor: str
    losses: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class ExtractedSpan(c._Value):
    source: SourceIdentity
    start_line: int
    end_line: int
    kind: str
    section: str
    text: str


@dataclass(frozen=True, slots=True)
class Omission(c._Value):
    source_id: str
    start_line: int
    end_line: int
    reason: str


@dataclass(frozen=True, slots=True)
class Chunk(c._Value):
    spans: tuple[ExtractedSpan, ...]
    chunker: str
    policy_hash: str

    @property
    def text(self):
        return "".join(s.text for s in self.spans)

    @property
    def source(self):
        return self.spans[0].source

    @property
    def content_hash(self):
        return _sha(self.text.encode("utf-8"))

    @property
    def chunk_id(self):
        return c.contract_hash(self)

    @property
    def locator(self):
        return f"{self.source.selection.logical_path}:L{self.spans[0].start_line}-L{self.spans[-1].end_line}"

    @property
    def separated_context(self):
        """Bounded ranges of preceding source text absent from this chunk.

        Conservatively retain source-order relationships, not inferred meaning.
        One prefix plus gaps between spans avoids copying unselected evidence.
        """
        ranges, cursor = [], 1
        for span in self.spans:
            if cursor < span.start_line:
                ranges.append((cursor, span.start_line - 1))
            cursor = span.end_line + 1
        return tuple(ranges)


@dataclass(frozen=True, slots=True)
class ChunkPolicy(c._Value):
    max_chars: int = 4000
    overlap_chars: int = 256

    def __post_init__(self):
        super(ChunkPolicy, self).__post_init__()
        if not 64 <= self.max_chars <= 12_000 or not 0 <= self.overlap_chars < self.max_chars:
            raise EvidenceError("invalid_chunk_budget")


@dataclass(frozen=True, slots=True)
class Corpus(c._Value):
    sources: tuple[SourceIdentity, ...]
    chunks: tuple[Chunk, ...]
    omissions: tuple[Omission, ...]
    policy: ChunkPolicy

    @property
    def identity(self):
        return c.contract_hash(self)


_DEFAULT_CHUNK_POLICY = ChunkPolicy()


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _read(selection, *, source_context=False, remaining_bytes=None, on_read=None):
    try:
        if remaining_bytes is not None:
            if type(remaining_bytes) is not int or remaining_bytes < 0:
                raise EvidenceError("invalid_source_read_budget")
            if remaining_bytes == 0:
                raise EvidenceError("source_collection_size_limit")
        if not selection.project.strip() or not selection.collection.strip():
            raise EvidenceError("explicit_project_collection_required")
        root, relative = Path(selection.root), Path(selection.logical_path)
        if (not root.is_absolute() or not Path(selection.project).is_absolute()
                or relative.is_absolute() or not relative.parts or ".." in relative.parts):
            raise EvidenceError("explicit_source_scope_required")
        root = root.resolve(strict=True)
        path = (root / relative).resolve(strict=True)
        if not root.is_dir() or not path.is_relative_to(root) or not path.is_file():
            raise EvidenceError("source_scope_escape_or_not_file")
        if source_context:
            # Sources uses the existing explicit-file selection contract, never
            # an implicit resolved-link grant. RAG ingestion remains unchanged.
            if relative.drive or any(":" in p for p in relative.parts):
                raise EvidenceError("explicit_source_scope_required")
            if root != Path(selection.project).resolve(strict=True):
                raise EvidenceError("source_project_scope_mismatch")
            cursor = root
            for part in relative.parts:
                cursor /= part
                if cursor.is_symlink() or cursor.is_junction():
                    raise EvidenceError("source_link_requires_explicit_resolved_selection")
        suffix = path.suffix.lower()
        if (suffix not in {".md", ".tex", ".py", ".modelspec", ".experimentspec"}
                and not (source_context and suffix == ".ipynb")
                and (suffix not in {".txt", ".json", ".csv", ".tsv"} or not selection.approved_document)):
            raise EvidenceError("unsupported_extraction_format_no_pdf_ocr")
        limit = min(MAX_SOURCE_BYTES + 1, remaining_bytes) if remaining_bytes is not None else MAX_SOURCE_BYTES + 1
        raw = bytearray()
        # Raw I/O prevents BufferedReader prefetch beyond the remaining budget.
        # Charge every returned block before decoding/validation or another read.
        with path.open("rb", buffering=0) as stream:
            while len(raw) < limit:
                block = stream.read(limit - len(raw))
                if not block:
                    break  # Actual EOF observed within the physical allowance.
                if on_read is not None:
                    on_read(len(block))
                raw.extend(block)
            else:
                # No spare byte to verify EOF: never acquire a partial prefix or
                # perform an extra probe outside the allowance, even at exact fit.
                raise EvidenceError("source_size_limit" if limit > MAX_SOURCE_BYTES else "source_collection_size_limit")
        raw = bytes(raw)
        text = raw.decode("utf-8-sig")
        if any(ord(ch) < 32 and ch not in "\r\n\t" for ch in text):
            raise EvidenceError("binary_or_control_content_unsupported")
        losses = []
        if raw.startswith(b"\xef\xbb\xbf"):
            losses.append("utf8_bom_removed")
        if "\r" in text:
            losses.append("line_endings_normalized")
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        if not text.strip():
            raise EvidenceError("empty_source")
        reject_secrets(text)
        reject_secrets((selection.project, selection.collection, str(path), selection.logical_path))
        source_id = digest([selection.project, selection.collection, str(root),
                            selection.logical_path, str(path)])
        identity = SourceIdentity(selection, source_id, str(path), _sha(raw),
            _sha(text.encode("utf-8")), suffix, EXTRACTOR, tuple(losses))
        return identity, text, len(raw)
    except EvidenceError:
        raise
    except (OSError, UnicodeError, ValueError, RuntimeError):
        raise EvidenceError("source_unavailable_invalid_or_sensitive") from None


def acquire_source(selection: SourceSelection, *, remaining_bytes: int | None = None,
                   on_read: Callable[[int], None] | None = None):
    """Consult one explicitly selected saved scientific source, without RAG.

    SourceSelection is the existing caller's explicit read request, not a stored
    permission or egress grant. OS access, inert UTF-8, secret checks and byte
    caps are shared with evidence ingestion. Saved notebooks are already a
    Workbench selected-artifact format; this adapter extracts saved cells only.
    No chunker, embedding, cache, provider, import or code execution is involved.
    remaining_bytes is the caller's existing aggregate allowance. on_read
    accounts actual raw bytes even when decoding/notebook validation later fails.
    Exhausting the allowance before observing EOF rejects the capture.
    """
    from .source_context import (
        CapturedRevision,
        ConsultationEvidence,
        Knowledge,
        SourceContent,
        SourceFact,
        SourceFragment,
        SourceState,
    )

    if type(selection) is not SourceSelection:
        raise EvidenceError("explicit_source_selection_required")
    if Path(selection.logical_path).suffix.lower() not in {
            ".py", ".modelspec", ".experimentspec", ".ipynb"}:
        raise EvidenceError("unsupported_scientific_source_format")
    identity, text, size = _read(selection, source_context=True,
                                 remaining_bytes=remaining_bytes, on_read=on_read)
    revision = CapturedRevision(identity.raw_hash, size, total_bytes=size)
    kind = {".py": c.ArtifactKind.PYTHON, ".modelspec": c.ArtifactKind.MODELSPEC,
            ".experimentspec": c.ArtifactKind.EXPERIMENTSPEC, ".ipynb": c.ArtifactKind.NOTEBOOK}[identity.format]
    owner = (c.ArtifactOwnership.DECLARATIVE if kind in {
        c.ArtifactKind.MODELSPEC, c.ArtifactKind.EXPERIMENTSPEC} else
        c.ArtifactOwnership.UNKNOWN if kind is c.ArtifactKind.PYTHON else c.ArtifactOwnership.USER)
    upstream = None
    limitations = ["saved_content_only_no_execution_or_scientific_validation"]
    if kind is c.ArtifactKind.PYTHON:
        limitations.append("saved_python_ownership_not_granted_by_read_selection")
        header = text[:4096]
        if re.search(r'(?im)^(?:\s*#\s*|""")(?:generated|auto-generated|autogenerated|do not edit)\b', header):
            owner = c.ArtifactOwnership.GENERATED
            match = re.search(r"(?m)^Source spec:\s*([^\n]+)", header)
            upstream = match[1].strip() if match else None
            if upstream == selection.logical_path:
                upstream = None
            limitations.append("generated_header_hint_upstream_not_consulted_freshness_unknown")
    transformations = identity.losses
    omissions = ()
    if kind is c.ArtifactKind.NOTEBOOK:
        try:
            saved = json.loads(text)
            reject_secrets(saved)
            if not isinstance(saved, dict):
                raise ValueError
            cells = saved["cells"]
            if saved["nbformat"] != 4 or not isinstance(cells, list):
                raise ValueError
            metadata = saved.get("metadata", {})
            if not isinstance(metadata, dict):
                raise ValueError
            language_info = metadata.get("language_info", {})
            if not isinstance(language_info, dict):
                raise ValueError
            language = language_info.get("name")
            if language is not None and not isinstance(language, str):
                raise ValueError
            fragments = []
            for index, cell in enumerate(cells):
                cell_kind = cell["cell_type"]
                body = cell["source"]
                if isinstance(body, list) and all(isinstance(s, str) for s in body):
                    body = "".join(body)
                if not isinstance(body, str):
                    raise ValueError
                body = body.replace("\r\n", "\n").replace("\r", "\n")
                fragments.append(SourceFragment(body, 0, len(body), index, cell.get("id"), cell_kind,
                    language if cell_kind == "code" and language == "python" else None))
            content = SourceContent(revision, tuple(fragments), "saved-notebook-cells-v1",
                (*transformations, "json_cell_source_extraction", "cell_newlines_to_lf"),
                ("notebook_outputs_attachments_and_metadata_omitted",), tuple(limitations))
        except (KeyError, TypeError, ValueError, RecursionError):
            raise EvidenceError("invalid_or_empty_saved_notebook") from None
    else:
        content = SourceContent(revision, (SourceFragment(text, 0, len(text)),),
                                EXTRACTOR, transformations, omissions, tuple(limitations))
    target = c.ArtifactTarget(selection.logical_path, kind, owner, upstream)
    return SourceFact(target, SourceState.CONSULTED, Knowledge.KNOWN, content,
        ConsultationEvidence("explicit-source-read:" + content.identity,
                             c.contract_hash(selection), content.identity))


def _ranges(text, suffix):
    """Lossless line partitions; protected structures are never split to fit."""
    lines = text.splitlines(keepends=True)
    if suffix == ".py":
        try:
            tree = ast.parse(text)  # syntax only, never compile/import/execute
        except (SyntaxError, ValueError, RecursionError):
            raise EvidenceError("python_structure_unavailable") from None
        intervals = []
        for node in tree.body:
            start = min([node.lineno, *(d.lineno for d in getattr(node, "decorator_list", ()))]) - 1
            intervals.append((start, node.end_lineno, getattr(node, "name", "")))
        merged = []
        for start, end, name in sorted(intervals):
            if merged and start < merged[-1][1]:
                a, b, section = merged[-1]
                merged[-1] = (a, max(b, end), section if section == name else "")
            else:
                merged.append((start, end, name))
        cursor = 0
        for start, end, name in merged:
            if start > cursor:
                yield cursor, start, "python_gap", ""
            yield start, end, "python_structure", name
            cursor = end
        if cursor < len(lines):
            yield cursor, len(lines), "python_gap", ""
        return
    if suffix in {".modelspec", ".experimentspec"}:
        starts = [i for i, line in enumerate(lines) if re.match(r"^[A-Z][A-Z0-9_]*\s*:", line)]
        starts = sorted(set([0, *starts, len(lines)]))
        for a, b in pairwise(starts):
            yield a, b, "declaration", lines[a].strip()
        return
    if suffix == ".json":
        # Preserve JSON relationships as one structural unit; oversize is omitted.
        try:
            json.loads(text)
        except ValueError:
            raise EvidenceError("inventory_json_invalid") from None
        yield 0, len(lines), "inventory", ""
        return
    i, section = 0, ""
    while i < len(lines):
        a, line = i, lines[i]
        if suffix == ".md" and (line.startswith("    ") or line.startswith("\t")):
            # Indented Markdown code may contain blank lines; retain the unit.
            i += 1
            while i < len(lines) and (not lines[i].strip() or lines[i].startswith(("    ", "\t"))):
                i += 1
            yield a, i, "code", section
            continue
        heading = (re.match(r"^#{1,6}\s+", line) if suffix == ".md" else
                   re.match(r"^\s*\\(?:sub)*section\*?\{", line) if suffix == ".tex" else None)
        if heading:
            section = line.strip()
            i += 1
            yield a, i, "heading", section
            continue
        fence = re.match(r"^\s*(`{3,}|~{3,})", line) if suffix == ".md" else None
        env = re.search(r"\\begin\{([^}]+)\}", line) if suffix in {".md", ".tex"} else None
        if env and env[1] == "document":
            env = None  # document wrapper is not a scientific atomic block
        delimiter = "$$" if line.lstrip().startswith("$$") else "\\[" if line.lstrip().startswith("\\[") else None
        if fence or env or delimiter:
            closing = (None if fence else "\\end{" + env[1] + "}" if env else
                       "$$" if delimiter == "$$" else "\\]")
            # A complete single-line display/environment is kept whole too.
            same_line = not fence and (closing in line[(env.end() if env else line.index(delimiter) + len(delimiter)):])
            i += 1
            if not same_line:
                while i < len(lines):
                    candidate = lines[i]
                    i += 1
                    if (re.fullmatch(r"\s*" + re.escape(fence[1][0]) + "{" + str(len(fence[1])) + r",}\s*", candidate)
                            if fence else closing in candidate):
                        break
                else:
                    raise EvidenceError("unterminated_protected_structure")
            yield a, i, "code" if fence else "equation_or_environment", section
            continue
        # Paragraphs include blank-line separators, preserving all source bytes
        # after the declared newline/BOM normalization. CSV/TSV stay whole.
        i += 1
        if suffix in {".csv", ".tsv"}:
            i = len(lines)
        else:
            while i < len(lines) and lines[i].strip():
                if re.match(r"^\s*(?:#{1,6}\s|`{3,}|~{3,}|\$\$|\\\[|\\begin\{|\\(?:sub)*section\*?\{)", lines[i]):
                    break
                i += 1
        yield a, i, "paragraph", section


def extract(selection: SourceSelection) -> tuple[ExtractedSpan, ...]:
    identity, text, _ = _read(selection)
    lines = text.splitlines(keepends=True)
    return tuple(ExtractedSpan(identity, a + 1, b, kind, section, "".join(lines[a:b]))
                 for a, b, kind, section in _ranges(text, identity.format))


def collect(sources: tuple[SourceSelection, ...], *, policy=_DEFAULT_CHUNK_POLICY) -> Corpus:
    """Read exactly the selected files. No globbing, recursion or provider work."""
    if not isinstance(sources, tuple) or not 1 <= len(sources) <= 64:
        raise EvidenceError("bounded_explicit_sources_required")
    if any(not isinstance(s, SourceSelection) for s in sources):
        raise EvidenceError("typed_source_selection_required")
    if len({(s.project, s.collection) for s in sources}) != 1:
        raise EvidenceError("single_project_collection_required")
    identities, chunks, omissions = [], [], []
    total = 0
    for selection in sources:
        identity, text, size = _read(selection)
        total += size
        if total > MAX_COLLECTION_BYTES:
            raise EvidenceError("collection_size_limit")
        if identity.source_id in {s.source_id for s in identities}:
            raise EvidenceError("duplicate_source_selection")
        identities.append(identity)
        lines = text.splitlines(keepends=True)
        spans = tuple(ExtractedSpan(identity, a + 1, b, kind, section, "".join(lines[a:b]))
                      for a, b, kind, section in _ranges(text, identity.format))
        current = []
        for span in spans:
            if len(span.text) > policy.max_chars:
                if current:
                    chunks.append(Chunk(tuple(current), CHUNKER, c.contract_hash(policy)))
                    current = []
                omissions.append(Omission(identity.source_id, span.start_line, span.end_line,
                                          "structural_span_exceeds_chunk_budget"))
                continue
            if current and (span.kind == "heading" or sum(len(s.text) for s in current) + len(span.text) > policy.max_chars):
                chunks.append(Chunk(tuple(current), CHUNKER, c.contract_hash(policy)))
                overlap, size = [], 0
                if span.kind != "heading":
                    for previous in reversed(current):
                        size += len(previous.text)
                        if size > min(policy.overlap_chars, policy.max_chars - len(span.text)):
                            break
                        overlap.insert(0, previous)
                current = overlap
            current.append(span)
        if current and any(s.text.strip() for s in current):
            chunks.append(Chunk(tuple(current), CHUNKER, c.contract_hash(policy)))
        if len(chunks) > MAX_CHUNKS:
            raise EvidenceError("collection_chunk_limit")
    return Corpus(tuple(identities), tuple(chunks), tuple(omissions), policy)


def ensure_fresh(corpus):
    if collect(tuple(s.selection for s in corpus.sources), policy=corpus.policy) != corpus:
        raise EvidenceError("stale_evidence_rebuild_required")


@dataclass(frozen=True, slots=True)
class EmbeddingRecipe(c._Value):
    """Explicit paired document/query preprocessing; no model-name inference."""
    dimension: int
    document_prefix: str = ""
    query_prefix: str = ""
    document_task: str | None = None
    query_task: str | None = None
    preprocessing: str = "identity-v1"
    normalization: str = "none"

    def __post_init__(self):
        super(EmbeddingRecipe, self).__post_init__()
        if self.dimension <= 0 or self.preprocessing != "identity-v1" or self.normalization != "none":
            raise EvidenceError("unsupported_embedding_recipe")


@dataclass(frozen=True, slots=True)
class EmbeddingIdentity(c._Value):
    route: c.RouteIdentity
    recipe: EmbeddingRecipe
    role: str
    ordered_content_hashes: tuple[str, ...]
    vector_hash: str


@dataclass(frozen=True, slots=True)
class RAGIndex(c._Value):
    corpus: Corpus
    embedding: EmbeddingIdentity
    vectors: tuple[tuple[float, ...], ...]
    created_at: float

    @property
    def identity(self):
        # Creation time is provenance, not semantic identity.
        return digest([self.corpus.identity, c.contract_hash(self.embedding)])

    def topk(self, query: EmbeddedQuery, k=5):
        return retrieve(self, query, k=k)


@dataclass(frozen=True, slots=True)
class EmbeddedQuery(c._Value):
    index_id: str
    question_hash: str
    embedding: EmbeddingIdentity
    vector: tuple[float, ...]


@dataclass(frozen=True, slots=True)
class RetrievalHit(c._Value):
    rank: int
    score: float
    chunk: Chunk


@dataclass(frozen=True, slots=True)
class RetrievalResult(c._Value):
    index: RAGIndex
    query: EmbeddedQuery
    hits: tuple[RetrievalHit, ...]
    retrieved_at: float
    method: str = "cosine-v1"
    freshness: str = "checked"

    @property
    def identity(self):
        return c.contract_hash(self)


def _vector_hash(vectors):
    return digest(vectors)


def validate_index(index):
    ensure_fresh(index.corpus)
    vectors = validate_vectors(index.vectors, len(index.corpus.chunks), index.embedding.recipe.dimension)
    if (index.embedding.role != "document" or index.embedding.route.operation is not c.Operation.EMBEDDING
            or index.embedding.ordered_content_hashes != tuple(ch.content_hash for ch in index.corpus.chunks)
            or index.embedding.vector_hash != _vector_hash(vectors)):
        raise EvidenceError("index_integrity_invalid")
    if any(math.hypot(*v) == 0 or not math.isfinite(math.hypot(*v)) for v in vectors):
        raise EvidenceError("cosine_requires_finite_nonzero_norm")


def _rank(index, query, k):
    if (query.index_id != index.identity or query.embedding.route != index.embedding.route
            or query.embedding.recipe != index.embedding.recipe or query.embedding.role != "query"
            or query.embedding.ordered_content_hashes != (query.question_hash,)
            or query.embedding.vector_hash != _vector_hash((query.vector,))):
        raise EvidenceError("query_index_embedding_incompatible")
    validate_vectors((query.vector,), 1, index.embedding.recipe.dimension)
    norm = math.hypot(*query.vector)
    if not math.isfinite(norm) or norm == 0:
        raise EvidenceError("cosine_requires_finite_nonzero_norm")
    q = tuple(x / norm for x in query.vector)
    ranked = []
    for chunk, vector in zip(index.corpus.chunks, index.vectors, strict=True):
        vnorm = math.hypot(*vector)
        score = math.fsum(a * (b / vnorm) for a, b in zip(q, vector, strict=True))
        ranked.append((max(-1.0, min(1.0, score)), chunk))
    ranked.sort(key=lambda x: (-x[0], x[1].chunk_id))
    return tuple(RetrievalHit(i + 1, score, chunk) for i, (score, chunk) in enumerate(ranked[:k]))


def retrieve(index, query, *, k=5):
    if type(k) is not int or k <= 0:
        raise EvidenceError("positive_retrieval_limit_required")
    validate_index(index)
    return RetrievalResult(index, query, _rank(index, query, k), time.time())


def validate_retrieval(result, request):
    validate_index(result.index)
    if (result.method != "cosine-v1" or result.freshness != "checked" or not result.hits
            or result.hits != _rank(result.index, result.query, len(result.hits))
            or result.query.question_hash != _sha(request.question.encode("utf-8"))
            or any(s.selection.project != request.project for s in result.index.corpus.sources)
            or request.profile.embedding != result.index.embedding.route):
        raise EvidenceError("retrieval_request_or_route_mismatch")


@dataclass(frozen=True, slots=True)
class PreparedEmbedding(c._Value):
    preview: c.PreparedAssistance
    corpus: Corpus
    recipe: EmbeddingRecipe
    index: RAGIndex | None = None
    persist_index_metadata: bool = False


@dataclass(frozen=True, slots=True)
class EmbeddingOutcome(c._Value):
    status: c.CompletionStatus
    index: RAGIndex | None = None
    query: EmbeddedQuery | None = None
    provenance: c.RouteProvenance = c.RouteProvenance()
    usage: c.Usage = c.Usage()
    cached: bool | None = None
    diagnostics: tuple[str, ...] = ()


def _texts(corpus):
    # Share vector work only; chunks retain their distinct physical locators.
    return tuple(dict.fromkeys(ch.text for ch in corpus.chunks))


def prepare_embedding(service, request, *, corpus=None, index=None, recipe=None,
                      persist_index_metadata=False):
    from .context import BudgetError, assess_budget, assess_embedding, selection_budget
    from .prompts import compose
    from .providers.base import effective_capabilities

    if not request.rag_requested:
        raise EvidenceError("explicit_rag_request_required")
    project = service.state.locations.project
    if project is None or request.project != str(project.parent.parent):
        raise EvidenceError("explicit_project_required_for_rag")
    if index is not None:
        validate_index(index)
        corpus, recipe = index.corpus, index.embedding.recipe
    if not isinstance(corpus, Corpus) or not isinstance(recipe, EmbeddingRecipe):
        raise EvidenceError("explicit_corpus_and_recipe_required")
    if any(s.selection.project != request.project for s in corpus.sources):
        raise EvidenceError("source_project_mismatch")
    ensure_fresh(corpus)
    cfg, effective = service._config(request)
    # Only a mandatory lower-bound check is possible when this stage has handles
    # rather than selected generation text. Final generation still checks all
    # sources and retrieval metadata; this probe is never sent or authorized.
    if effective.profile.generation is not None:
        generation_routes = (effective.profile.generation, *(r for r in effective.profile.fallback_routes
                                                            if r.operation is c.Operation.GENERATION))
        generation_capabilities = tuple(item for candidate in generation_routes
                                        for item in effective_capabilities(candidate, cfg))
        floor = compose(question=request.question, persona=request.persona,
            custom_system=request.custom_system, prompts=(), budget=selection_budget(request.budget_policy, service.budget))
        try:
            assess_budget(floor.system, floor.user, generation_capabilities,
                policy=request.budget_policy, ceiling=request.max_output_tokens, intent=request.intent)
        except BudgetError as exc:
            raise EvidenceError(str(exc)) from None
    route = effective.profile.embedding
    if route is None:
        raise EvidenceError("embedding_route_required")
    if index is not None and route != index.embedding.route:
        raise EvidenceError("embedding_route_changed_rebuild_required")
    if persist_index_metadata and (index is not None or not effective.profile.persistent_payloads):
        raise EvidenceError("index_retention_not_authorized")
    texts = _texts(corpus) if index is None else (request.question,)
    if not 1 <= len(texts) <= MAX_EMBEDDING_ITEMS:
        raise EvidenceError("embedding_batch_limit_or_empty_evidence")
    prefix = recipe.document_prefix if index is None else recipe.query_prefix
    task = recipe.document_task if index is None else recipe.query_task
    caching = bool(cfg.use_embed_cache and effective.profile.persistent_payloads)
    payload = dict(texts=[prefix + t for t in texts], model=route.model.requested,
        task_type=task, prefix=prefix, dimension=recipe.dimension, normalization=recipe.normalization,
        preprocessing=recipe.preprocessing, cache=caching)
    if sum(len(t.encode("utf-8")) for t in payload["texts"]) > MAX_COLLECTION_BYTES:
        raise EvidenceError("embedding_payload_size_limit")
    reject_secrets(payload)
    routes = (route, *(r for r in effective.profile.fallback_routes if r.operation is c.Operation.EMBEDDING))
    capabilities = tuple(item for candidate in routes for item in effective_capabilities(candidate, cfg))
    serialized = serialized_payload(c.Operation.EMBEDDING, payload)
    try:
        assessment = assess_embedding(payload["texts"], capabilities, serialized)
    except BudgetError as exc:
        raise EvidenceError(str(exc)) from None
    client = LLMClient(cfg, state_locations=service.state.locations)
    index_plan = None
    if persist_index_metadata:
        store = _metadata_cache(service, cfg)
        index_plan = dict(path=str(store.path), schema=DiskCache.SCHEMA, ttl=cfg.cache_ttl_s,
                          quota=cfg.cache_quota_bytes, retention="hashes-only-no-source-text")
    manifest = c.ContextManifest(tuple(c.ContextItem(ch.chunk_id, ch.content_hash, ch.locator,
        "embedding_document") for ch in corpus.chunks) if index is None else
        (c.ContextItem("query", _sha(request.question.encode("utf-8")), "explicit question", "embedding_query"),),
        digest([corpus.identity, c.contract_hash(recipe), None if index is None else index.identity, index_plan]),
        tuple(f"{o.source_id}:L{o.start_line}-L{o.end_line}:{o.reason}" for o in corpus.omissions))
    preview = c.PreparedAssistance(effective, serialized, manifest,
        (), routes, c.Action.BUILD_INDEX if index is None else c.Action.QUERY_EMBEDDING,
        digest(service._state_snapshot()), client.cache_plan(c.Operation.EMBEDDING, caching),
        effective_capabilities=capabilities, budget_assessment=assessment)
    return PreparedEmbedding(preview, corpus, recipe, index, persist_index_metadata)


def _metadata_cache(service, cfg):
    return DiskCache(service.state.cache_root(c.StateOwner.PROJECT), scope="index",
                     ttl_s=cfg.cache_ttl_s, quota_bytes=cfg.cache_quota_bytes)


def execute_embedding(service, prepared, authorization, *, cancellation=None):
    token = cancellation or CancellationToken()
    start = time.monotonic()
    provenance, usage = c.RouteProvenance(), c.Usage()
    try:
        if not c.authorization_policy(prepared.preview, authorization).allowed:
            raise EvidenceError("authorization_rejected")
        current = prepare_embedding(service, prepared.preview.request, corpus=prepared.corpus,
            index=prepared.index, recipe=prepared.recipe, persist_index_metadata=prepared.persist_index_metadata)
        if current != prepared:
            raise EvidenceError("stale_embedding_preparation")
        cfg, _ = service._config(prepared.preview.request)
        def guard():
            if token.cancelled:
                raise LLMExecutionError("cancelled", provenance)
            if time.monotonic() - start >= cfg.deadline_s:
                raise LLMExecutionError("total_deadline_exceeded", provenance)
        guard()
        payload = json.loads(prepared.preview.serialized_messages)
        texts = _texts(prepared.corpus) if prepared.index is None else (prepared.preview.request.question,)
        client = LLMClient(cfg, state_locations=service.state.locations,
            route_factory=service._route_factory, credential_resolver=service._credential_resolver)
        try:
            vectors = client.embed(texts, model=payload["model"], cache=payload["cache"],
                task_type=payload["task_type"], prefix=payload["prefix"], dimension=payload["dimension"],
                normalization=payload["normalization"], preview=prepared.preview,
                authorization=authorization, cancellation=token)
        finally:
            if not client._closed:
                client.close()
        meta = client.last_embed_meta
        provenance = meta["provenance"]
        usage = c.Usage(**{key: meta.get(key) for key in
            ("wall_seconds", "attempt_seconds", "lookup_seconds", "input_tokens", "output_tokens", "cost")})
        guard()
        ensure_fresh(prepared.corpus)
        if prepare_embedding(service, prepared.preview.request, corpus=prepared.corpus,
                index=prepared.index, recipe=prepared.recipe,
                persist_index_metadata=prepared.persist_index_metadata) != prepared:
            raise EvidenceError("stale_embedding_preparation")
        result_index, query = None, None
        if prepared.index is None:
            by_text = dict(zip(texts, vectors, strict=True))
            ordered = tuple(tuple(by_text[ch.text]) for ch in prepared.corpus.chunks)
            embedding = EmbeddingIdentity(provenance.actual, prepared.recipe, "document",
                tuple(ch.content_hash for ch in prepared.corpus.chunks), _vector_hash(ordered))
            result_index = RAGIndex(prepared.corpus, embedding, ordered, time.time())
            validate_index(result_index)
        else:
            question_hash = _sha(texts[0].encode("utf-8"))
            embedding = EmbeddingIdentity(provenance.actual, prepared.recipe, "query",
                (question_hash,), _vector_hash(vectors))
            query = EmbeddedQuery(prepared.index.identity, question_hash, embedding, tuple(vectors[0]))
            _rank(prepared.index, query, 1)  # fallback cannot silently mix embedding spaces
        diagnostics, store, write = (), None, None
        if prepared.persist_index_metadata:
            store = _metadata_cache(service, cfg)
            def storage_guard():
                guard()
                ensure_fresh(prepared.corpus)
                if digest(service._state_snapshot()) != prepared.preview.authorization_epoch:
                    raise EvidenceError("stale_embedding_preparation")
            record = CacheRecord("rag", "index-manifest-v1", json.dumps(dict(
                index_id=result_index.identity, corpus_id=result_index.corpus.identity,
                embedding_id=c.contract_hash(result_index.embedding), created_at=result_index.created_at,
                project_hash=digest(prepared.preview.request.project),
                source_ids=[s.source_id for s in prepared.corpus.sources],
                chunk_ids=[ch.chunk_id for ch in prepared.corpus.chunks])), {})
            try:
                write = store.set(result_index.identity, record, before_commit=storage_guard,
                    remaining_s=lambda: cfg.deadline_s - (time.monotonic() - start), defer_completion=True)
            finally:
                try:
                    storage_guard()
                except (LLMExecutionError, EvidenceError):
                    if write:
                        store.discard_write(write)
                    raise
        guard()  # terminal success; optional publication cannot revoke it
        if write:
            store.complete_write(write, remaining_s=lambda: cfg.deadline_s - (time.monotonic() - start))
        if store is not None:
            diagnostics = tuple(store.diagnostics)
        return EmbeddingOutcome(c.CompletionStatus.COMPLETED, result_index, query, provenance,
            replace(usage, wall_seconds=time.monotonic() - start), bool(meta["cached"]), diagnostics)
    except LLMExecutionError as exc:
        usage = c.Usage(**{key: exc.meta.get(key) for key in
                          ("wall_seconds", "attempt_seconds", "lookup_seconds")})
        return EmbeddingOutcome(c.CompletionStatus.CANCELLED if exc.code == "cancelled" else c.CompletionStatus.FAILED,
            provenance=exc.provenance, usage=replace(usage, wall_seconds=time.monotonic() - start), diagnostics=(exc.code,))
    except EvidenceError as exc:
        return EmbeddingOutcome(c.CompletionStatus.FAILED, provenance=provenance, diagnostics=(str(exc),))
    except Exception:
        return EmbeddingOutcome(c.CompletionStatus.FAILED, provenance=provenance, diagnostics=("evidence_execution_failed",))


def build_rag_index_from_paths(*args, **kwargs):
    """Fail closed for the obsolete implicit-embedding API; no I/O is performed.

    Use collect -> AssistanceService.prepare_index -> authorize -> execute_evidence.
    The legacy call has no project, preprocessing or authorization contract.
    """
    raise EvidenceError("legacy_rag_requires_explicit_selection_preview_authorization")
