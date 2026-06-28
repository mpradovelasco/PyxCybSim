"""Workbench mode policy primitives."""

from __future__ import annotations

from enum import StrEnum


class WorkbenchMode(StrEnum):
    """Supported Workbench interaction modes."""

    STANDARD = "standard"
    ADVANCED = "advanced"

    @classmethod
    def parse(cls, value: str | "WorkbenchMode") -> "WorkbenchMode":
        """Return a mode from a string or mode value."""

        if isinstance(value, cls):
            return value
        normalized = value.strip().lower()
        try:
            return cls(normalized)
        except ValueError as exc:
            valid = ", ".join(mode.value for mode in cls)
            raise ValueError(f"Unknown Workbench mode {value!r}; expected one of: {valid}") from exc

    @property
    def can_detach_generated_artifacts(self) -> bool:
        """Whether generated artifacts may be detached into user-owned files."""

        return self is WorkbenchMode.ADVANCED

    @property
    def can_edit_generated_artifacts(self) -> bool:
        """Generated artifacts are never edited in-place by policy."""

        return False

