from __future__ import annotations

from pathlib import Path
import numpy as np

from llm import LLMConfig, LLMClient, build_rag_index_from_paths

# --- Credenciales ---
# OpenAI: export OPENAI_API_KEY="..."
# Gemini: export GEMINI_API_KEY="..."

cfg = LLMConfig(
    provider="gemini",            # "openai" o "gemini"
    model="gemini-1.5-pro",       # para OpenAI: "gpt-4.1-mini"
    system="Responde riguroso y breve. Si falta contexto, dilo.",
    # embedding_model=None -> usa default por provider:
    #   OpenAI: text-embedding-3-small
    #   Gemini: text-embedding-004
)

llm = LLMClient(cfg)

# Ajusta estos paths a tu repo real una vez lo copies dentro de PKMetrics
repo_root = Path(__file__).resolve().parents[1]  # examples/ -> repo/
paths = [
    repo_root / "README.md",
    repo_root / "pkmetrics" / "vdis.py",
]
paths = [p for p in paths if p.exists()]

rag = build_rag_index_from_paths(llm, paths)

query = "Qué convención usa K_ij (kij = K[j,i] o K[i,j]) y dónde se menciona?"
qv = np.array(llm.embed([query])[0], dtype=np.float64)

top = rag.topk(qv, k=2)
ctx = "\n\n".join([f"[{ch.source}]\n{ch.text}" for ch in top])

prompt = (
    "Contexto (extractos del repo):\n"
    f"{ctx}\n\n"
    "Tarea:\n"
    f"{query}\n"
    "Responde en <=10 líneas y cita qué fichero apoya la convención."
)

ans = llm.ask(prompt)
print("provider:", ans.provider, "model:", ans.model, "cached:", ans.cached)
print(ans.text)
