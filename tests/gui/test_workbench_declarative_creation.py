from __future__ import annotations

import pytest

from gui.pyxcybsim_workbench.services.declarative_creation_service import (
    draft_experiment_spec,
    draft_model_spec,
    write_declarative_source,
)
from gui.pyxcybsim_workbench.services.source_status import (
    SourceStatus,
    classify_source_status,
)
from gui.pyxcybsim_workbench.widgets.source_editor import plan_source_editor

pytestmark = pytest.mark.sandbox


def test_write_modelspec_save_as_creates_authoritative_source(tmp_path) -> None:
    draft = draft_model_spec()
    target = tmp_path / "nested" / draft.suggested_filename

    with pytest.raises(FileNotFoundError):
        write_declarative_source(draft, target)

    result = write_declarative_source(draft, target, create_parents=True)

    assert result.path == target
    assert not result.overwritten
    assert target.read_text(encoding="utf-8") == draft.text
    assert classify_source_status(target).status is SourceStatus.SOURCE
    assert plan_source_editor(target).editable


def test_write_refuses_overwrite_unless_explicit(tmp_path) -> None:
    draft = draft_experiment_spec()
    target = tmp_path / draft.suggested_filename

    write_declarative_source(draft, target)

    with pytest.raises(FileExistsError):
        write_declarative_source(draft, target)

    result = write_declarative_source(draft, target, overwrite=True)

    assert result.overwritten


def test_write_rejects_wrong_suffix(tmp_path) -> None:
    with pytest.raises(ValueError, match=r"\.modelspec"):
        write_declarative_source(draft_model_spec(), tmp_path / "bad.experimentspec")

    with pytest.raises(ValueError, match=r"\.experimentspec"):
        write_declarative_source(draft_experiment_spec(), tmp_path / "bad.modelspec")
