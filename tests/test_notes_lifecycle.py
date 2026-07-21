from __future__ import annotations

import datetime as dt
from pathlib import Path

import pytest

from tools.agent import check_notes_lifecycle as lifecycle

pytestmark = pytest.mark.sandbox


def _write(path: Path, text: str = "") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _metadata(*, created: str = "2026-01-01", review_by: str = "2026-03-01") -> str:
    return (
        "---\n"
        "status: investigation\n"
        f"created: {created}\n"
        f"review_by: {review_by}\n"
        "canonical_destination:\n"
        "---\n"
        "# Working note\n"
    )


def test_readme_is_the_only_direct_note_exception(tmp_path: Path) -> None:
    readme = _write(tmp_path / "notes" / "README.md", "# Operational notes\n")

    assert (
        lifecycle.check_repository(
            tmp_path,
            today=dt.date(2026, 1, 2),
            versionable_notes=[readme],
        )
        == []
    )


def test_direct_markdown_note_without_metadata_is_rejected(tmp_path: Path) -> None:
    note = _write(tmp_path / "notes" / "design.md", "# Design\n")

    codes = {
        finding.code
        for finding in lifecycle.check_repository(
            tmp_path,
            today=dt.date(2026, 1, 2),
            versionable_notes=[note],
        )
    }

    assert codes == {"DIRECT_NOTE_FILE", "MISSING_FRONT_MATTER"}


def test_valid_versioned_operational_note_passes(tmp_path: Path) -> None:
    note = _write(tmp_path / "notes" / "investigations" / "case.md", _metadata())

    assert (
        lifecycle.check_repository(
            tmp_path,
            today=dt.date(2026, 1, 2),
            versionable_notes=[note],
        )
        == []
    )


def test_review_deadline_and_interval_are_checked(tmp_path: Path) -> None:
    note = _write(
        tmp_path / "notes" / "investigations" / "case.md",
        _metadata(created="2025-01-01", review_by="2025-12-31"),
    )

    codes = {
        finding.code
        for finding in lifecycle.check_repository(
            tmp_path,
            today=dt.date(2026, 1, 2),
            max_review_days=90,
            versionable_notes=[note],
        )
    }

    assert codes == {"REVIEW_INTERVAL_TOO_LONG", "REVIEW_OVERDUE"}


def test_versionable_raw_artifact_is_rejected(tmp_path: Path) -> None:
    raw = _write(tmp_path / "notes" / "agent-runs" / "2026-01-01" / "run.log", "raw\n")

    findings = lifecycle.check_repository(
        tmp_path,
        today=dt.date(2026, 1, 2),
        versionable_notes=[raw],
    )

    assert [finding.code for finding in findings] == ["TRACKED_RAW_ARTIFACT"]


def test_active_doc_link_to_transient_handoff_is_rejected(tmp_path: Path) -> None:
    readme = _write(tmp_path / "notes" / "README.md", "# Notes\n")
    _write(
        tmp_path / "doc" / "guide.md",
        "[temporary handoff](../notes/session-compress/handoff.md)\n",
    )

    findings = lifecycle.check_repository(
        tmp_path,
        today=dt.date(2026, 1, 2),
        versionable_notes=[readme],
    )

    assert [finding.code for finding in findings] == ["CANONICAL_LINK_TO_TRANSIENT_NOTE"]


def test_current_repository_satisfies_lifecycle_policy() -> None:
    repo_root = Path(__file__).resolve().parents[1]

    assert lifecycle.check_repository(repo_root) == []
