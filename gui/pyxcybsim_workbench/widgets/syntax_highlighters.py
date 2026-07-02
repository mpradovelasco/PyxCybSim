"""Lightweight syntax highlighting for Workbench source previews."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from ..app import require_qt_runtime


PYTHON_KEYWORDS = (
    "and",
    "as",
    "assert",
    "break",
    "class",
    "continue",
    "def",
    "elif",
    "else",
    "except",
    "False",
    "finally",
    "for",
    "from",
    "if",
    "import",
    "in",
    "is",
    "lambda",
    "None",
    "not",
    "or",
    "pass",
    "raise",
    "return",
    "True",
    "try",
    "while",
    "with",
    "yield",
)

SPEC_KEYWORDS = (
    "MODEL",
    "EXPERIMENT",
    "PARAM",
    "STATE",
    "INPUT",
    "OUTPUT",
    "OBSERVABLE",
    "REGIMEN",
    "COHORT",
    "ARM",
    "DATASET",
    "METRIC",
    "SUMMARY",
    "EXECUTION",
    "MODEL_BINDING",
)


def apply_syntax_highlighting(editor: Any, path: str | Path) -> str:
    """Attach a lightweight highlighter to a QPlainTextEdit document."""

    require_qt_runtime()
    from PySide6.QtCore import QRegularExpression
    from PySide6.QtGui import QColor, QFont, QSyntaxHighlighter, QTextCharFormat

    class PatternHighlighter(QSyntaxHighlighter):
        def __init__(self, document: Any, rules: list[tuple[QRegularExpression, QTextCharFormat]]) -> None:
            super().__init__(document)
            self._rules = rules

        def highlightBlock(self, text: str) -> None:  # noqa: N802 - Qt API
            for expression, fmt in self._rules:
                match = expression.globalMatch(text)
                while match.hasNext():
                    item = match.next()
                    self.setFormat(item.capturedStart(), item.capturedLength(), fmt)

    kind = _syntax_kind(path)
    rules = _rules_for_kind(kind, QRegularExpression, QTextCharFormat, QColor, QFont)
    if not rules:
        editor.setProperty("syntax_highlighting", kind)
        return kind
    highlighter = PatternHighlighter(editor.document(), rules)
    editor._workbench_syntax_highlighter = highlighter
    editor.destroyed.connect(lambda *_args, target=highlighter: target.setDocument(None))
    editor.setProperty("syntax_highlighting", kind)
    return kind


def _syntax_kind(path: str | Path) -> str:
    path = Path(path)
    name = path.name.lower()
    suffix = path.suffix.lower()
    if suffix == ".py":
        return "python"
    if suffix in {".modelspec", ".experimentspec"}:
        return "spec"
    if suffix == ".ipynb":
        return "notebook_summary"
    if suffix == ".json" or name.endswith(".simulationbuilder.json"):
        return "json"
    return "text"


def _rules_for_kind(kind: str, qre: Any, fmt_cls: Any, color_cls: Any, font_cls: Any) -> list[tuple[Any, Any]]:
    if kind == "python":
        rules = [(_format_keyword(qre, fmt_cls, color_cls, font_cls, word), _keyword_format(fmt_cls, color_cls, font_cls)) for word in PYTHON_KEYWORDS]
        rules.extend(
            [
                (qre(r"^\s*@\w+.*$"), _format(fmt_cls, color_cls, "#7c3aed", bold=True)),
                (qre(r"\b(def|class)\s+([A-Za-z_][A-Za-z0-9_]*)"), _format(fmt_cls, color_cls, "#0f766e", bold=True)),
                (qre(r"\b[A-Za-z_][A-Za-z0-9_]*(?=\()"), _format(fmt_cls, color_cls, "#0369a1")),
                (qre(r"\b(self|cls)\b"), _format(fmt_cls, color_cls, "#9333ea", bold=True)),
                (qre(r"\b[0-9]+(\.[0-9]+)?\b"), _format(fmt_cls, color_cls, "#b45309")),
                (qre(r"#.*$"), _format(fmt_cls, color_cls, "#64748b")),
                (qre(r'"[^"\\]*(\\.[^"\\]*)*"'), _format(fmt_cls, color_cls, "#15803d")),
                (qre(r"'[^'\\]*(\\.[^'\\]*)*'"), _format(fmt_cls, color_cls, "#15803d")),
            ]
        )
        return rules
    if kind == "spec":
        keyword_format = _keyword_format(fmt_cls, color_cls, font_cls)
        rules = [(_format_keyword(qre, fmt_cls, color_cls, font_cls, word), keyword_format) for word in SPEC_KEYWORDS]
        rules.extend(
            [
                (qre(r"#.*$"), _format(fmt_cls, color_cls, "#64748b")),
                (qre(r"\b[0-9]+(\.[0-9]+)?\b"), _format(fmt_cls, color_cls, "#b45309")),
            ]
        )
        return rules
    if kind == "json":
        return [
            (qre(r'"[^"\\]*(\\.[^"\\]*)*"(?=\s*:)'), _format(fmt_cls, color_cls, "#7c3aed", bold=True)),
            (qre(r':\s*"[^"\\]*(\\.[^"\\]*)*"'), _format(fmt_cls, color_cls, "#15803d")),
            (qre(r"\b(true|false|null)\b"), _format(fmt_cls, color_cls, "#b45309")),
            (qre(r"\b-?[0-9]+(\.[0-9]+)?\b"), _format(fmt_cls, color_cls, "#0369a1")),
        ]
    if kind == "notebook_summary":
        return [
            (qre(r"^Notebook preview.*$"), _format(fmt_cls, color_cls, "#c2410c", bold=True)),
            (qre(r"^(Path|Format|Kernel|Language|Cells):"), _format(fmt_cls, color_cls, "#334155", bold=True)),
        ]
    return []


def _format_keyword(qre: Any, _fmt_cls: Any, _color_cls: Any, _font_cls: Any, word: str) -> Any:
    return qre(rf"\b{re.escape(word)}\b")


def _keyword_format(fmt_cls: Any, color_cls: Any, font_cls: Any) -> Any:
    return _format(fmt_cls, color_cls, "#1d4ed8", bold=True)


def _format(fmt_cls: Any, color_cls: Any, color: str, *, bold: bool = False) -> Any:
    fmt = fmt_cls()
    fmt.setForeground(color_cls(color))
    if bold:
        fmt.setFontWeight(700)
    return fmt
