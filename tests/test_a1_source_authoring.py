"""A1 end-to-end fake and native Windows filesystem regression evidence."""

import json
import os
import socket
import subprocess
from dataclasses import replace
from pathlib import Path

import pytest
from test_model_spec_parser_linear import COMPLETE_LINEAR_SPEC
from test_model_spec_parser_nonlinear import NONLINEAR_SPEC

from core.llm import contracts as c
from core.llm.assistance import AssistanceError
from core.llm.authoring import FakeAuthoringBackend, run_authoring
from core.llm.client import CancellationToken
from core.llm.codex_replay import CodexReplayBackend
from gui.pyxcybsim_workbench.services import a1_source_application as app

pytestmark = [pytest.mark.sandbox, pytest.mark.skipif(os.name != "nt", reason="Windows file authority")]
ORIGINAL = COMPLETE_LINEAR_SPEC
EDITED = ORIGINAL + "\n# User-supplied note.\n"


def replay_frames(source=EDITED, *, status="completed", thread_id="thread-1", turn_id="turn-1"):
    messages = (
        {"method": "item/completed", "params": {"threadId": thread_id, "turnId": turn_id,
            "completedAtMs": 7, "item": {"type": "agentMessage", "phase": "final_answer",
                                        "id": "item-1", "text": source}}},
        {"method": "turn/completed", "params": {"threadId": thread_id,
            "turn": {"id": turn_id, "status": status, "items": [], "error": None}}},
    )
    return tuple(json.dumps(message).encode() + b"\n" for message in messages)


def unchanged_scope():
    pass


def clean_editor(destination):
    pass


def create_turn(root, *, source=ORIGINAL, active=None, backend=None):
    path = root / "model.modelspec"
    if active is not None:
        path.write_bytes(active.encode("utf-8"))
    intent = c.Intent.CREATE if active is None else c.Intent.REFINE
    destination = app.capture_destination(root, path, intent, user_owned=True)
    turn = app.SourceAuthoring(destination, backend or FakeAuthoringBackend(), "fake", source)
    return path, turn


def review_turn(turn, token=None):
    review = run_authoring(turn.backend, turn.request, token or CancellationToken())
    turn.receive(review)
    return review


def apply_turn(turn, review, check_editor=clean_editor):
    permit = turn.authorize(review, explicit_action=True)
    receipt = turn.apply(permit, check_scope=unchanged_scope, check_editor=check_editor)
    with pytest.raises(AssistanceError, match="one_use"):
        turn.apply(permit, check_scope=unchanged_scope, check_editor=check_editor)
    assert receipt.authorization_id == permit.nonce
    return receipt


def test_codex_replay_candidate_only_reaches_disk_after_host_apply(tmp_path, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("replay opened a process or network channel")

    monkeypatch.setattr(subprocess, "Popen", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    path, turn = create_turn(tmp_path, active=ORIGINAL, backend=CodexReplayBackend())
    turn.backend.stage(turn.request, thread_id="thread-1", turn_id="turn-1", frames=replay_frames())
    review = review_turn(turn)
    assert review.applicable and review.candidate.text == EDITED
    assert "User-supplied note." in review.diff
    assert path.read_bytes() == ORIGINAL.encode()
    with pytest.raises(AssistanceError, match="approval_required"):
        turn.authorize(review, explicit_action=False)
    receipt = apply_turn(turn, review)
    assert receipt.status == "applied"
    assert path.read_bytes() == EDITED.encode()


@pytest.mark.parametrize(("frames", "status"), [
    (replay_frames(thread_id="other"), "backend_failed"),
    (replay_frames(turn_id="late"), "backend_failed"),
    (replay_frames() + (b'{}\n',), "backend_failed"),
    ((b'{"method":"item/commandExecution/requestApproval","id":2}\n',), "backend_failed"),
    (replay_frames()[:1], "backend_failed"),
    (replay_frames(status="interrupted"), "cancelled"),
    (replay_frames(status="failed"), "backend_failed"),
    (replay_frames(source="not a LINEAR model"), "reviewable"),
])
def test_codex_replay_rejects_inconsistent_or_invalid_proposals(tmp_path, frames, status):
    path, turn = create_turn(tmp_path, backend=CodexReplayBackend())
    turn.backend.stage(turn.request, thread_id="thread-1", turn_id="turn-1", frames=frames)
    review = review_turn(turn)
    assert review.status == status and not review.applicable
    with pytest.raises(AssistanceError, match="approval_required"):
        turn.authorize(review, explicit_action=True)
    assert not path.exists()


def test_codex_replay_cancellation_discards_staged_frames(tmp_path):
    path, turn = create_turn(tmp_path, backend=CodexReplayBackend())
    turn.backend.stage(turn.request, thread_id="thread-1", turn_id="turn-1", frames=replay_frames())
    token = CancellationToken()
    token.cancel()
    assert review_turn(turn, token).status == "cancelled"
    assert not path.exists()


def test_codex_replay_is_bound_to_the_frozen_request_instance(tmp_path):
    _, turn = create_turn(tmp_path, backend=CodexReplayBackend())
    turn.backend.stage(turn.request, thread_id="thread-1", turn_id="turn-1", frames=replay_frames())
    stale = replace(turn.request, identity="different")
    result = run_authoring(turn.backend, stale, CancellationToken())
    assert result.status == "backend_failed"


@pytest.mark.parametrize("active", [None, ORIGINAL.replace("\n", "\r\n")])
def test_fake_apply_exact_source_with_recovery(tmp_path, monkeypatch, active):
    from core.models_py.specs import codegen, lowering

    def forbidden(*args, **kwargs):
        pytest.fail("authoring crossed an external or executable boundary")

    monkeypatch.setattr(subprocess, "Popen", forbidden)
    monkeypatch.setattr(socket, "create_connection", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(lowering, "lower_linear_model_spec", forbidden)
    monkeypatch.setattr(codegen, "generate_linear_model_source", forbidden)
    path, turn = create_turn(tmp_path, active=active, source=EDITED)
    review = review_turn(turn)
    assert review.applicable and review.candidate.text == EDITED
    assert "User-supplied note." in review.diff
    assert turn.request.composition.prompts
    if active is not None:
        assert r"\r\n" in review.diff
        assert path.read_bytes() == active.encode()
    else:
        assert not path.exists()
    with pytest.raises(AssistanceError, match="approval_required"):
        turn.authorize(review, explicit_action=False)
    receipt = apply_turn(turn, review)
    assert receipt.status == "applied"
    assert receipt.applied_hash == review.candidate_hash
    assert path.read_bytes() == EDITED.encode()
    if active is not None:
        assert (tmp_path / receipt.backup_name).read_bytes() == active.encode()
    else:
        assert receipt.backup_name is None
    assert not list(tmp_path.glob("*.pending"))


@pytest.mark.parametrize("status", ["declined", "cancelled"])
def test_rejection_never_loses_source(tmp_path, status):
    path, turn = create_turn(tmp_path, active=ORIGINAL, source=EDITED)
    review = review_turn(turn)
    assert turn.reject(status).status == status
    with pytest.raises(AssistanceError, match="approval_required"):
        turn.authorize(review, explicit_action=True)
    assert path.read_bytes() == ORIGINAL.encode()


@pytest.mark.parametrize("source", ["import os\nos.system('untrusted')", NONLINEAR_SPEC, "x\x00"])
def test_invalid_or_out_of_scope_candidate_is_review_only(tmp_path, source):
    path, turn = create_turn(tmp_path, source=source)
    review = review_turn(turn)
    assert not review.applicable
    with pytest.raises(AssistanceError, match="approval_required"):
        turn.authorize(review, explicit_action=True)
    assert not path.exists()


def test_changed_revision_and_dirty_editor(tmp_path):
    path, turn = create_turn(tmp_path, active=ORIGINAL, source=EDITED)
    review = review_turn(turn)
    path.write_bytes(b"external edit")
    assert apply_turn(turn, review).status == "destination_revision_changed"
    assert path.read_bytes() == b"external edit"
    path, turn = create_turn(tmp_path, active=ORIGINAL, source=EDITED)
    review = review_turn(turn)

    def dirty(destination):
        raise AssistanceError("dirty_editor_buffer")

    assert apply_turn(turn, review, dirty).status == "dirty_editor_buffer"
    assert path.read_bytes() == ORIGINAL.encode()


def test_same_bytes_with_different_file_identity_are_stale(tmp_path):
    path, turn = create_turn(tmp_path, active=ORIGINAL, source=EDITED)
    review = review_turn(turn)
    incoming = tmp_path / "same_bytes"
    incoming.write_bytes(path.read_bytes())
    incoming.replace(path)
    assert apply_turn(turn, review).status == "destination_revision_changed"
    assert path.read_bytes() == ORIGINAL.encode()


def test_exclusive_publication_rejects_creation_during_staging(tmp_path, monkeypatch):
    path, turn = create_turn(tmp_path)
    review = review_turn(turn)
    move_exclusive = app.files.move_exclusive

    def competing_creation(fd, target):
        target.write_bytes(b"other writer")
        move_exclusive(fd, target)

    monkeypatch.setattr(app.files, "move_exclusive", competing_creation)
    assert apply_turn(turn, review).status == "destination_occupied"
    assert path.read_bytes() == b"other writer"
    assert not list(tmp_path.glob("*.pending"))


def test_apply_authorization_does_not_transfer_between_turns(tmp_path):
    path, first = create_turn(tmp_path)
    _, second = create_turn(tmp_path)
    first_permit = first.authorize(review_turn(first), explicit_action=True)
    review_turn(second)
    with pytest.raises(AssistanceError, match="one_use"):
        second.apply(first_permit, check_scope=unchanged_scope, check_editor=clean_editor)
    assert not path.exists()


def test_occupied_creation_and_path_scope(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    path, turn = create_turn(root)
    review = review_turn(turn)
    path.write_bytes(b"other owner")
    assert apply_turn(turn, review).status == "destination_occupied"
    assert path.read_bytes() == b"other owner"
    with pytest.raises(AssistanceError, match="occupied"):
        app.capture_destination(root, path, c.Intent.CREATE, user_owned=True)
    for invalid in (tmp_path / "foreign.modelspec", root / ".." / "foreign.modelspec",
                    root / "generated.py", root / "core" / "bad.modelspec", root / "CON.modelspec"):
        with pytest.raises(AssistanceError, match="outside|protected"):
            app.capture_destination(root, invalid, c.Intent.CREATE, user_owned=True)
    with pytest.raises(AssistanceError, match="ownership"):
        app.capture_destination(root, path, c.Intent.REFINE, user_owned=False)
    internal = Path(app.__file__).resolve().parents[3] / "models"
    with pytest.raises(AssistanceError, match="product_source"):
        app.capture_destination(internal, internal / "bundled.modelspec", c.Intent.CREATE, user_owned=True)


def test_hardlink_and_windows_junction_cannot_identify_target(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    original = outside / "actual.modelspec"
    original.write_bytes(ORIGINAL.encode())
    root = tmp_path / "project"
    root.mkdir()
    link = root / "hard.modelspec"
    os.link(original, link)
    with pytest.raises(AssistanceError, match="identity"):
        app.capture_destination(root, link, c.Intent.REFINE, user_owned=True)
    junction = root / "junction"
    try:
        subprocess.run(["cmd.exe", "/d", "/c", "mklink", "/J", str(junction), str(outside)],
                       check=True, capture_output=True)
        with pytest.raises(AssistanceError, match="identity"):
            app.capture_destination(root, junction / original.name, c.Intent.REFINE, user_owned=True)
    finally:
        if junction.is_junction():
            junction.rmdir()
    assert original.read_bytes() == ORIGINAL.encode()


@pytest.mark.parametrize("conflict", [False, True])
def test_publish_error_rolls_back_or_retains_exact_backup(tmp_path, monkeypatch, conflict):
    path, turn = create_turn(tmp_path, active=ORIGINAL, source=EDITED)
    review = review_turn(turn)
    real_move = app.files.move_exclusive
    calls = []

    def fail_publish(fd, target):
        calls.append(target)
        if len(calls) == 2:
            if conflict:
                target.write_bytes(b"another writer")
            raise PermissionError("injected commit error")
        real_move(fd, target)

    monkeypatch.setattr(app.files, "move_exclusive", fail_publish)
    receipt = apply_turn(turn, review)
    if conflict:
        assert receipt.status == "publication_conflict_backup_retained"
        assert path.read_bytes() == b"another writer"
        assert (tmp_path / receipt.backup_name).read_bytes() == ORIGINAL.encode()
    else:
        assert receipt.status == "file_operation_rolled_back"
        assert path.read_bytes() == ORIGINAL.encode()
    assert not list(tmp_path.glob("*.pending"))


@pytest.mark.parametrize("case,expected", [
    ("exception", "backend_failed"), ("wrong_turn", "inconsistent_result"),
    ("duplicate", "inconsistent_result"), ("after_cancel", "cancelled"),
])
def test_backend_failure_and_late_or_inconsistent_events(tmp_path, case, expected):
    class Script(FakeAuthoringBackend):
        def events(self, request, cancellation):
            progress, proposal = super().events(request, cancellation)
            yield progress
            if case == "exception":
                raise RuntimeError("secret backend diagnostic")
            if case == "wrong_turn":
                yield replace(proposal, turn_id="other")
            elif case == "duplicate":
                yield proposal
                yield proposal
            else:
                cancellation.cancel()
                yield proposal

    path, turn = create_turn(tmp_path, backend=Script())
    review = review_turn(turn)
    assert review.status == expected and review.candidate is None
    assert turn.reject(review.status).status == expected
    with pytest.raises(AssistanceError, match="late_or_inconsistent"):
        turn.receive(review)
    assert not path.exists()
