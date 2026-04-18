from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import numpy as np

from .client import LLMClient


@dataclass(frozen=True)
class Chunk:
    source: str
    text: str
    vector: np.ndarray  # shape (d,)


@dataclass
class RAGIndex:
    chunks: list[Chunk]

    def topk(self, query_vec: np.ndarray, k: int = 5) -> list[Chunk]:
        q = query_vec.astype(np.float64)
        qn = np.linalg.norm(q) + 1e-12

        sims = np.empty(len(self.chunks), dtype=np.float64)
        for i, ch in enumerate(self.chunks):
            v = ch.vector.astype(np.float64)
            sims[i] = (v @ q) / ((np.linalg.norm(v) + 1e-12) * qn)

        idx = np.argsort(-sims)[:k]
        return [self.chunks[int(i)] for i in idx]


def _load_text_file(p: Path, *, max_chars: int) -> str:
    # Read as UTF-8 and ignore errors to avoid binary/encoding issues.
    s = p.read_text(encoding="utf-8", errors="ignore")
    # Hard cap to avoid oversized embedding inputs.
    return s if len(s) <= max_chars else s[:max_chars]


def build_rag_index_from_paths(
    llm: LLMClient,
    paths: Iterable[Path],
    *,
    max_chars_per_file: int = 30_000,
    batch_size: int = 8,
) -> RAGIndex:
    """
    Build a simple RAG index by embedding each file's (truncated) text.

    Defensive behavior:
    - Filters to existing regular files.
    - Reads with UTF-8 errors ignored.
    - Strips NUL bytes (\x00) and whitespace.
    - Skips empty texts.
    - Embeds in small batches to avoid request-size constraints.
    """
    paths = [p for p in paths if p.exists() and p.is_file()]

    pairs: list[tuple[str, str]] = []
    for p in paths:
        t = _load_text_file(p, max_chars=max_chars_per_file)
        t = t.replace("\x00", "").strip()
        if not t:
            continue
        pairs.append((str(p), t))

    if not pairs:
        return RAGIndex(chunks=[])

    sources = [s for s, _ in pairs]
    texts = [t for _, t in pairs]

    E: list[list[float]] = []
    bs = max(1, int(batch_size))
    for j in range(0, len(texts), bs):
        E.extend(llm.embed(texts[j : j + bs]))

    n = min(len(texts), len(E))
    chunks = [
        Chunk(source=sources[i], text=texts[i], vector=np.array(E[i], dtype=np.float64))
        for i in range(n)
    ]
    return RAGIndex(chunks=chunks)
