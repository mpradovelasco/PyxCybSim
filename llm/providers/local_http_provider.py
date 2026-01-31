from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Sequence

import httpx

from .base import LLMResponse


_DEFAULT_STOP_TOKENS: tuple[str, ...] = (
    # ChatML (complete + truncated variants observed in your server output)
    "<|im_end|>", "<|im_start|>", "<|im_end", "<|im_start|",
    # Llama 3 (sometimes appears depending on template)
    "<|eot_id|>",
    # Gemma-style
    "<end_of_turn>", "<start_of_turn>",
    # Common EOS
    "</s>",
    # Some servers/templates may emit these literal role markers
    "\nuser\n", "\nassistant\n", "\nUser:\n", "\nAssistant:\n",
)

_TEMPLATE_TOKENS_TO_STRIP: tuple[str, ...] = tuple(
    t for t in _DEFAULT_STOP_TOKENS
    if ("\n" not in t) and (t.startswith("<") or t == "</s>")
)

_ROLE_ONLY_LINES = {"system", "user", "assistant", "system:", "user:", "assistant:"}



def _extract_text_from_chat_completions(data: dict[str, Any]) -> str:
    choices = data.get("choices")
    if isinstance(choices, list) and choices:
        c0 = choices[0]
        if isinstance(c0, dict):
            msg = c0.get("message")
            if isinstance(msg, dict) and isinstance(msg.get("content"), str):
                return msg["content"]
            if isinstance(c0.get("text"), str):
                return c0["text"]
    raise ValueError("Unable to extract text from /chat/completions response")


def _extract_text_from_completions(data: dict[str, Any]) -> str:
    choices = data.get("choices")
    if isinstance(choices, list) and choices:
        c0 = choices[0]
        if isinstance(c0, dict) and isinstance(c0.get("text"), str):
            return c0["text"]
    raise ValueError("Unable to extract text from /completions response")


def _format_prompt(*, system: str, user: str) -> str:
    # Minimal, broadly compatible prompt format.
    s = (system or "").strip()
    u = (user or "").strip()
    if s:
        return f"{s}\n\nUser: {u}\nAssistant:"
    return f"User: {u}\nAssistant:"


def _extract_text_from_responses(data: dict[str, Any]) -> str:
    if isinstance(data.get("output_text"), str):
        return data["output_text"]

    output = data.get("output")
    if isinstance(output, list):
        for item in output:
            if not isinstance(item, dict):
                continue
            content = item.get("content")
            if isinstance(content, list):
                for part in content:
                    if isinstance(part, dict) and isinstance(part.get("text"), str):
                        return part["text"]
            if isinstance(item.get("text"), str):
                return item["text"]

    raise ValueError("Unable to extract text from /responses response")
    

def _clean_local_text(text: str) -> str:
    """Conservative cleanup of local model outputs.

    Removes known template tokens and standalone role marker lines.
    Does NOT attempt to reconstruct multi-turn dialogues (avoid regressions).
    """
    if not text:
        return ""
    s = text.replace("\r\n", "\n").strip()

    # Remove common template tokens (including truncated variants)
    for tok in _TEMPLATE_TOKENS_TO_STRIP:
        s = s.replace(tok, "")

    # Drop standalone role lines
    out_lines: list[str] = []
    for ln in s.splitlines():
        t = ln.strip()
        if not t:
            continue
        if t.lower() in _ROLE_ONLY_LINES:
            continue
        out_lines.append(ln)

    return "\n".join(out_lines).strip()


def _merge_stops(user_stops: Sequence[str] | None) -> list[str]:
    stops: list[str] = []
    if user_stops:
        for s in user_stops:
            if s and s not in stops:
                stops.append(s)
    for s in _DEFAULT_STOP_TOKENS:
        if s not in stops:
            stops.append(s)
    return stops


@dataclass(frozen=True)
class LocalHTTPConfig:
    """Connection settings for an OpenAI-compatible local HTTP server."""

    base_url: str
    api_key: str | None
    use_responses: bool
    chat_completions_path: str
    completions_path: str
    responses_path: str
    embeddings_path: str

class LocalHTTPProvider:
    """OpenAI-compatible provider over raw HTTP (no SDK).

    Supports three OpenAI-compatible API flavors:
      - /v1/chat/completions (widely supported)
      - /v1/completions (legacy prompt API; useful for models expecting a single prompt)
      - /v1/responses (OpenAI Responses API; not always implemented by local servers)

    Embeddings are attempted via /v1/embeddings. If the server does not expose that
    endpoint (or returns a 404/501), embed() raises NotImplementedError.
    """

    name = "local"

    def __init__(self, cfg: LocalHTTPConfig) -> None:
        self._cfg = cfg
        headers: dict[str, str] = {"Content-Type": "application/json"}
        if cfg.api_key:
            headers["Authorization"] = f"Bearer {cfg.api_key}"
        # Keep a single client for connection pooling.
        self._client = httpx.Client(base_url=cfg.base_url.rstrip("/"), headers=headers)

    def default_embedding_model(self) -> str:
        """Return a best-effort default embedding model id.
    
        Local OpenAI-compatible servers often expose model ids that differ from
        OpenAI-hosted defaults (sometimes even full filesystem paths). To avoid
        hard-coding a value that is wrong for most setups, this method performs a
        lightweight discovery:
    
        1) GET /v1/models and look for a likely embeddings-capable model id
           (preferring "nomic-embed*" when present).
        2) If discovery fails, fall back to a conservative placeholder.
        """
        try:
            r = self._client.get("/v1/models", timeout=5.0)
            r.raise_for_status()
            data = r.json()
            models = data.get("data", [])
            if isinstance(models, list):
                ids: list[str] = []
                for m in models:
                    if isinstance(m, dict) and isinstance(m.get("id"), str):
                        ids.append(m["id"])
                # Prefer Nomic embedding models if present.
                for pat in ("nomic-embed", "nomic", "embed-text", "embedding"):
                    for mid in ids:
                        if pat.lower() in mid.lower():
                            return mid
        except Exception:
            # Any failure: keep going with placeholder.
            pass
    
        # Placeholder (won't be used if caller provides embedding_model explicitly).
        return "text-embedding-3-small"

    def _post_json(self, path: str, payload: dict[str, Any], *, timeout_s: float) -> dict[str, Any]:
        r = self._client.post(path, json=payload, timeout=timeout_s)
        r.raise_for_status()
        data = r.json()
        if not isinstance(data, dict):
            raise TypeError(f"Expected JSON object from local server, got {type(data)!r}")
        return data

    def generate(
        self,
        *,
        model: str,
        system: str | None,
        user: str,
        max_output_tokens: int,
        temperature: float,
        top_p: float,
        stop_sequences: Sequence[str] | None,
        timeout_s: float,
    ) -> LLMResponse:
        """Generate text via an OpenAI-compatible local server.
    
        Notes
        -----
        - Do not include a system message when system is None/empty (some servers 500).
        - Add default stop tokens to prevent template spill (ChatML/Gemma/Llama3).
        - Prefer /v1/chat/completions; only fall back to /v1/completions if chat endpoint
          is not implemented (404/501). Some local servers return 500 for /v1/completions.
        """
        # Build messages safely (avoid content=None)
        messages: list[dict[str, str]] = []
        if system is not None and str(system).strip():
            messages.append({"role": "system", "content": str(system)})
        messages.append({"role": "user", "content": str(user)})
    
        merged_stops = _merge_stops(stop_sequences)
        timeout = float(timeout_s)
    
        # ---- 1) /v1/responses (optional) ----
        if getattr(self._cfg, "use_responses", False):
            try:
                resp_payload: dict[str, Any] = {
                    "model": model,
                    "input": messages,
                    "max_output_tokens": max_output_tokens,
                    "temperature": temperature,
                    "top_p": top_p,
                    "stop": merged_stops,
                }
                data = self._post_json(self._cfg.responses_path, resp_payload, timeout_s=timeout)
                text = _clean_local_text(_extract_text_from_responses(data))
                return LLMResponse(model = model, text=text, meta={"raw_provider": "responses", "id": data.get("id")})
            except Exception:
                pass
    
        # ---- 2) /v1/chat/completions ----
        try:
            chat_payload: dict[str, Any] = {
                "model": model,
                "messages": messages,
                "max_tokens": max_output_tokens,
                "temperature": temperature,
                "top_p": top_p,
                "stop": merged_stops,
            }
            data = self._post_json(self._cfg.chat_completions_path, chat_payload, timeout_s=timeout)
            text = _clean_local_text(_extract_text_from_chat_completions(data))
            return LLMResponse(model = model, text=text, meta={"raw_provider": "chat_completions", "id": data.get("id")})
        except httpx.HTTPStatusError as e:
            # Only fall back if endpoint is not implemented
            if e.response.status_code not in {404, 501}:
                raise
        except Exception as e:
            # Non-HTTP errors: propagate (no reliable fallback decision)
            raise
    
        # ---- 3) /v1/completions fallback (only for 404/501) ----
        prompt_parts: list[str] = []
        if system is not None and str(system).strip():
            prompt_parts.append(str(system).strip())
        prompt_parts.append(str(user).strip())
        prompt = "\n\n".join(prompt_parts)
    
        comp_payload: dict[str, Any] = {
            "model": model,
            "prompt": prompt,
            "max_tokens": max_output_tokens,
            "temperature": temperature,
            "top_p": top_p,
            "stop": merged_stops,
            "echo": False,
            "stream": False,
        }
        data = self._post_json(self._cfg.completions_path, comp_payload, timeout_s=timeout)
        text = _clean_local_text(_extract_text_from_completions(data))
        return LLMResponse(model=model, text=text, meta={"raw_provider": "completions", "id": data.get("id")})

    

    def embed(self, *, model: str, texts: Sequence[str], timeout_s: float) -> list[list[float]]:
        payload: dict[str, Any] = {"model": model, "input": list(texts)}
        try:
            data = self._post_json(self._cfg.embeddings_path, payload, timeout_s=timeout_s)
        except httpx.HTTPStatusError as e:
            if e.response.status_code in {404, 501}:
                raise NotImplementedError("Local server does not implement /v1/embeddings") from e
            raise

        d = data.get("data")
        if not isinstance(d, list):
            raise TypeError("Invalid embeddings response: missing 'data' list")
        out: list[list[float]] = []
        for item in d:
            if not isinstance(item, dict) or "embedding" not in item:
                raise TypeError("Invalid embeddings response: expected objects with 'embedding'")
            emb = item["embedding"]
            if not isinstance(emb, list):
                raise TypeError("Invalid embedding: expected list")
            out.append([float(x) for x in emb])
        return out


