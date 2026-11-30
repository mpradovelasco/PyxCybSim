"""Verify Source publication on ordinary fixed NTFS files."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from gui.pyxcybsim_workbench.services import a1_windows_files as files
from gui.pyxcybsim_workbench.services import source_persistence as source

pytestmark = [pytest.mark.sandbox, pytest.mark.skipif(sys.platform != "win32", reason="Windows handle sharing")]

ORIGINAL = b"MODEL baseline\n"
EXTERNAL = b"MODEL external\n"
DRAFT = "MODEL workbench\n"


@pytest.fixture
def target(tmp_path):
    path = tmp_path / "source.modelspec"
    path.write_bytes(ORIGINAL)
    return path, source.read_source_revision(path)


def _replace(path, content):
    incoming = path.with_name("external.pending")
    incoming.write_bytes(content)
    os.replace(incoming, path)


@pytest.mark.parametrize("operation", ["write", "delete", "replace"])
def test_original_is_protected_during_staging(target, monkeypatch, operation):
    path, revision = target
    stage = files.write_verified_staging
    attempted = []

    def stage_with_competing_action(handle, data):
        attempted.append(operation)
        with pytest.raises(OSError):
            if operation == "write":
                path.write_bytes(EXTERNAL)
            elif operation == "delete":
                path.unlink()
            else:
                _replace(path, EXTERNAL)
        stage(handle, data)

    monkeypatch.setattr(files, "write_verified_staging", stage_with_competing_action)
    saved, backup = source.save_source_text(path, revision, DRAFT)
    assert attempted == [operation]
    assert saved == source.read_source_revision(path)
    assert path.read_bytes() == DRAFT.encode()
    assert backup is None


@pytest.mark.parametrize("content", [ORIGINAL, EXTERNAL])
def test_external_replacement_is_a_new_identity_even_with_same_bytes(target, content):
    path, revision = target
    _replace(path, content)
    with pytest.raises(source.SourceConflict) as conflict:
        source.save_source_text(path, revision, DRAFT)
    assert conflict.value.current.identity != revision.identity
    assert path.read_bytes() == content


def test_missing_revision_is_not_recreated(target):
    path, revision = target
    path.unlink()
    with pytest.raises(FileNotFoundError):
        source.save_source_text(path, revision, DRAFT)
    assert not list(path.parent.iterdir())


@pytest.mark.parametrize("retain_pending", [False, True])
def test_partial_stage_leaves_original_intact(target, monkeypatch, retain_pending):
    path, revision = target

    def partial_write(handle, data):
        with os.fdopen(handle, "r+b", closefd=False) as stream:
            stream.write(data[:4])
        raise OSError("injected partial write")

    def cleanup_failure(_handle):
        raise OSError("injected cleanup failure")

    monkeypatch.setattr(files, "write_verified_staging", partial_write)
    if retain_pending:
        monkeypatch.setattr(files, "discard_staging", cleanup_failure)
    with pytest.raises(source.SourcePublicationError, match="partial write") as error:
        source.save_source_text(path, revision, DRAFT)
    assert path.read_bytes() == ORIGINAL
    assert not list(path.parent.glob(".source-*.backup"))
    pending = list(path.parent.glob(".source-*.pending"))
    if retain_pending:
        assert len(pending) == 1
        assert pending[0].read_bytes() == DRAFT.encode()[:4]
        assert str(pending[0]) in str(error.value)
    else:
        assert not pending


def test_competing_creation_during_publication_retains_both_recovery_files(target, monkeypatch):
    path, revision = target
    move = files.move_exclusive

    def create_after_original_moves(handle, dest):
        move(handle, dest)
        if dest.suffix == ".backup":
            path.write_bytes(EXTERNAL)

    monkeypatch.setattr(files, "move_exclusive", create_after_original_moves)
    with pytest.raises(source.SourcePublicationError, match="Inspect the destination") as error:
        source.save_source_text(path, revision, DRAFT)
    backup, = path.parent.glob(".source-*.backup")
    pending, = path.parent.glob(".source-*.pending")
    assert path.read_bytes() == EXTERNAL
    assert backup.read_bytes() == ORIGINAL
    assert pending.read_bytes() == DRAFT.encode()
    assert str(backup) in str(error.value) and str(pending) in str(error.value)


def test_when_publication_fails_original_is_restored_exclusively(target, monkeypatch):
    path, revision = target
    move = files.move_exclusive
    destination_calls = []

    def fail_first_publication(handle, dest):
        if dest == path:
            destination_calls.append(dest)
            if len(destination_calls) == 1:
                raise OSError("injected publication failure")
        move(handle, dest)

    monkeypatch.setattr(files, "move_exclusive", fail_first_publication)
    with pytest.raises(source.SourcePublicationError, match="original was restored"):
        source.save_source_text(path, revision, DRAFT)
    assert len(destination_calls) == 2
    assert source.read_source_revision(path) == revision
    assert list(path.parent.iterdir()) == [path]


def test_cleanup_after_success_reports_retained_backup(target, monkeypatch):
    path, revision = target

    def deny_cleanup(_handle):
        raise OSError("injected cleanup failure")

    monkeypatch.setattr(files, "discard_staging", deny_cleanup)
    saved, backup = source.save_source_text(path, revision, DRAFT)
    assert saved == source.read_source_revision(path)
    assert backup.read_bytes() == ORIGINAL
    assert not list(path.parent.glob(".source-*.pending"))


@pytest.mark.parametrize("point", ["partial-stage", "verified-stage", "vacant", "published"])
def test_process_exit_leaves_recovery_state(target, point):
    path, _ = target
    child = subprocess.run(
        [sys.executable, "-I", str(Path(__file__).resolve()), str(path), point],
        capture_output=True, timeout=20,
    )
    assert child.returncode == 83, child.stderr.decode(errors="replace")
    backups = list(path.parent.glob(".source-*.backup"))
    pending = list(path.parent.glob(".source-*.pending"))
    assert set(source.recovery_files(path)) == set(backups + pending)
    if point in {"partial-stage", "verified-stage"}:
        assert path.read_bytes() == ORIGINAL and not backups
        staged_bytes = DRAFT.encode()[:4] if point == "partial-stage" else DRAFT.encode()
        assert pending[0].read_bytes() == staged_bytes
    elif point == "vacant":
        assert not path.exists()
        assert pending[0].read_bytes() == DRAFT.encode()
        assert backups[0].read_bytes() == ORIGINAL
        path.write_bytes(EXTERNAL)
        with files.open_revision(backups[0], movable=True) as original:
            with pytest.raises(OSError):
                files.move_exclusive(original, path)
            assert path.read_bytes() == EXTERNAL
            path.unlink()
            files.move_exclusive(original, path)
        assert path.read_bytes() == ORIGINAL
    else:
        assert path.read_bytes() == DRAFT.encode() and not pending
        assert backups[0].read_bytes() == ORIGINAL


def test_source_rejects_hardlinks_and_unsupported_metadata(target):
    path, revision = target
    linked = path.with_name("hardlink.modelspec")
    os.link(path, linked)
    with pytest.raises(OSError, match="unsafe_source_identity"):
        source.save_source_text(path, revision, DRAFT)
    assert linked.read_bytes() == ORIGINAL
    linked.unlink()
    stream = Path(f"{path}:extra")
    stream.write_bytes(b"metadata")
    with pytest.raises(OSError, match="named_stream"):
        source.save_source_text(path, revision, DRAFT)
    assert path.read_bytes() == ORIGINAL and stream.read_bytes() == b"metadata"


def _interrupt_save(path, point):
    move = files.move_exclusive
    stage = files.write_verified_staging

    def stage_then_exit(handle, data):
        if point == "partial-stage":
            with os.fdopen(handle, "r+b", closefd=False) as stream:
                stream.write(data[:4])
            os._exit(83)
        stage(handle, data)
        if point == "verified-stage":
            os._exit(83)

    def move_then_exit(handle, dest):
        move(handle, dest)
        if (point == "vacant" and dest.suffix == ".backup") or (point == "published" and dest == path):
            os._exit(83)

    files.write_verified_staging = stage_then_exit
    files.move_exclusive = move_then_exit
    source.save_source_text(path, source.read_source_revision(path), DRAFT)


if __name__ == "__main__":
    _interrupt_save(Path(sys.argv[1]), sys.argv[2])
