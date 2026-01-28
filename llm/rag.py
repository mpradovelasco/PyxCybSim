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
    s = p.read_text(encoding="utf-8", errors="ignore")
    return s if len(s) <= max_chars else s[:max_chars]


def build_rag_index_from_paths(
    llm: LLMClient,
    paths: Iterable[Path],
    *,
    max_chars_per_file: int = 30_000,
) -> RAGIndex:
    paths = [p for p in paths if p.exists() and p.is_file()]
    sources = [str(p) for p in paths]
    texts = [_load_text_file(p, max_chars=max_chars_per_file) for p in paths]

    E = llm.embed(texts)
    chunks = [
        Chunk(source=sources[i], text=texts[i], vector=np.array(E[i], dtype=np.float64))
        for i in range(len(texts))
    ]
    return RAGIndex(chunks=chunks)
