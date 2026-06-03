"""Minimal diagnostics for declarative model specification parsing.

The parser only needs compact source context: one-based line/column positions,
optional spans, and a domain-specific exception that preserves message, line,
and section fields. This module deliberately avoids a large diagnostics tree so
parse and structural failures stay easy to inspect in tests and agent logs.

Diagnostics here describe text-level and IR-structure errors only. They do not
encode dimensional validation, numerical feasibility, solver semantics, or any
future code-generation stage.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SourceLocation:
    """One-based source position in a model specification."""

    line: int
    column: int = 1


@dataclass(frozen=True)
class SourceSpan:
    """Source range for diagnostics that can preserve exact origin."""

    start: SourceLocation
    end: SourceLocation | None = None


class ModelSpecParseError(ValueError):
    """Parse or structural error in a declarative model specification."""

    def __init__(
        self,
        message: str,
        *,
        line: int | None = None,
        section: str | None = None,
    ) -> None:
        self.message = message
        self.line = line
        self.section = section
        super().__init__(str(self))

    def __str__(self) -> str:
        parts: list[str] = []
        if self.line is not None:
            parts.append(f"Line {self.line}")
        if self.section is not None:
            parts.append(f"section {self.section}")
        if parts:
            return f"{', '.join(parts)}: {self.message}"
        return self.message
