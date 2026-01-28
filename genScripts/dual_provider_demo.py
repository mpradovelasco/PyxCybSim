from __future__ import annotations

"""
Example: RAG with OpenAI embeddings + answer generation with Groq.

Env vars:
  - OPENAI_API_KEY=...
  - GROQ_API_KEY=...

Install:
  pip install openai groq numpy
"""

from pathlib import Path
import numpy as np

from llm.config import LLMConfig
from llm.client import LLMClient
from llm.rag import build_rag_index_from_paths


def main() -> None:
    cfg = LLMConfig(
        # Route generation to Groq for speed
        generate_provider="groq",
        model="llama-3.1-70b-versatile",
        # Route embeddings to OpenAI for RAG
        embed_provider="openai",
        embedding_model="text-embedding-3-small",
        system="Be rigorous and concise. Use the provided context; if insufficient, say so.",
        max_output_tokens=400,
    )

    llm = LLMClient(cfg)

    repo_root = Path(__file__).resolve().parents[1]
    paths = [repo_root / "README.md", repo_root / "llm" / "client.py"]
    paths = [p for p in paths if p.exists()]

    rag = build_rag_index_from_paths(llm, paths)

    query = "What does LLMClient.ask() cache key include?"
    qv = np.array(llm.embed([query])[0], dtype=np.float64)
    top = rag.topk(qv, k=2)

    ctx = "\n\n".join([f"[{ch.source}]\n{ch.text}" for ch in top])
    prompt = (
        "Context:\n"
        f"{ctx}\n\n"
        "Question:\n"
        f"{query}\n\n"
        "Answer in <=8 lines."
    )

    ans = llm.ask(prompt)
    print("provider:", ans.provider, "model:", ans.model, "cached:", ans.cached)
    print(ans.text)


if __name__ == "__main__":
    main()
