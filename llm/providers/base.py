from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol, Sequence


@dataclass(frozen=True)
class LLMResponse:
    text: str
    model: str
    meta: dict[str, Any]


class Provider(Protocol):
    name: str

    def default_embedding_model(self) -> str:
        ...

    def generate(
        self,
        *,
        model: str,
        system: str,
        user: str,
        max_output_tokens: int,
        temperature: float | None,
        timeout_s: float,
    ) -> LLMResponse:
        ...

    def embed(
        self,
        *,
        model: str,
        texts: Sequence[str],
        timeout_s: float,
    ) -> list[list[float]]:
        ...
