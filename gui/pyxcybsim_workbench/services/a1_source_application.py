"""Workbench authority for one explicitly owned LINEAR declaration."""

from __future__ import annotations

import os
import re
from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath
from threading import Lock
from uuid import uuid4

from core.config.paths import installation_tree_root
from core.llm import contracts as c
from core.llm.assistance import AssistanceError
from core.llm.authoring import FAMILY, MAX_SOURCE_BYTES, prepare_authoring, validate_linear_source
from core.llm.prompts import text_hash

from . import a1_windows_files as files
from .source_status import SourceStatus, classify_source_status


_PROTECTED = frozenset({"core", "gui", "tools", "tests", "doc", "packaging", "dist", "build",
                        "outputs", "generated", "results", "exports"})
_NAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_-]*\.modelspec", re.IGNORECASE)


def _target_path(project: Path, path: Path) -> Path:
    if not project.is_absolute() or not path.is_absolute() or not path.is_relative_to(project):
        raise AssistanceError("destination_outside_authorized_project")
    relative = path.relative_to(project)
    if (not _NAME.fullmatch(path.name) or any(
            part.startswith(".") or part.casefold() in _PROTECTED
            or part.endswith((" ", ".")) or ":" in part or PureWindowsPath(part).is_reserved()
            for part in relative.parts)):
        raise AssistanceError("unsupported_or_protected_destination")
    install = installation_tree_root()
    if install is not None and path.is_relative_to(install.resolve()):
        raise AssistanceError("installation_source_is_protected")
    # The source-checkout layout has bundled declarations below models/.
    for root in path.parents:
        if (root / "core" / "llm" / "assistance.py").is_file() and (
                root / "gui" / "pyxcybsim_workbench").is_dir():
            parts = path.relative_to(root).parts
            if parts[0].casefold() in _PROTECTED | {"models"}:
                raise AssistanceError("product_source_is_protected")
    if classify_source_status(path, project_root=project).status is not SourceStatus.SOURCE:
        raise AssistanceError("declarative_source_required")
    return relative


@dataclass(frozen=True)
class Destination:
    root: Path
    path: Path
    target: c.ArtifactTarget
    intent: c.Intent
    directory_ids: tuple
    file_id: tuple | None
    original: str | None
    revision: str | None


def _saved_revision(path, fd):
    file_id, source_bytes = files.read_revision(path, fd, MAX_SOURCE_BYTES)
    return file_id, source_bytes.decode("utf-8")


def capture_destination(project, path, intent, *, user_owned):
    """Selection authorizes inspection of one precisely named destination."""
    if user_owned is not True:
        raise AssistanceError("explicit_source_ownership_required")
    if intent not in (c.Intent.CREATE, c.Intent.REFINE):
        raise AssistanceError("create_or_refine_required")
    project, path = Path(project), Path(path)
    relative = _target_path(project, path)
    try:
        with files.pinned_directories(path.parent) as directory_ids:
            if project.resolve(strict=True) != project or path.resolve() != path:
                raise AssistanceError("destination_canonical_path_required")
            if intent is c.Intent.CREATE:
                _require_absent(path)
                file_id, source = None, None
            else:
                with files.open_revision(path) as fd:
                    file_id, source = _saved_revision(path, fd)
    except (OSError, UnicodeError):
        raise AssistanceError("destination_identity_or_read_failed") from None
    if source is not None and not _linear_passes(source):
        raise AssistanceError("existing_valid_linear_source_required")
    return Destination(project, path, c.ArtifactTarget(relative.as_posix(), c.ArtifactKind.MODELSPEC,
        c.ArtifactOwnership.DECLARATIVE), intent, directory_ids, file_id, source,
        None if source is None else text_hash(source))


def _require_absent(path):
    try:
        path.lstat()
    except FileNotFoundError:
        return
    raise AssistanceError("destination_occupied")


def check_destination_current(destination):
    current = capture_destination(destination.root, destination.path, destination.intent, user_owned=True)
    if current != destination:
        raise AssistanceError("destination_revision_changed")


def _linear_passes(source):
    return all(check.status is c.ValidationStatus.PASS for check in validate_linear_source(source))


@dataclass(frozen=True)
class ApplicationReceipt:
    turn_id: str
    request_hash: str
    backend: str
    profile_id: str
    project_id: str
    destination: str
    operation: str
    prompt_hashes: tuple[str, ...]
    before_hash: str | None
    candidate_hash: str | None
    applied_hash: str | None
    status: str
    validation: tuple[str, ...]
    backup_name: str | None = None
    staging_name: str | None = None
    authorization_id: str | None = None
    synchronization: str = "not_attempted"


@dataclass(frozen=True)
class ApplyAuthorization:
    nonce: str
    turn_id: str
    destination: Destination
    candidate_hash: str


class SourceAuthoring:
    """One turn, one review and at most one attempt to apply its exact bytes."""

    def __init__(self, destination, backend, profile_id, question):
        self.destination = destination
        self.backend = backend
        self.capabilities = backend.capabilities()
        if (not self.capabilities.connected or self.capabilities.remote
                or self.capabilities.family != FAMILY):
            raise AssistanceError("offline_authoring_backend_required")
        root_identity = destination.directory_ids[len(destination.root.parts) - 1]
        project_id = text_hash(str(destination.root).casefold() + repr(root_identity))
        session = backend.open_session(project_id, profile_id)
        try:
            if session.project_id != project_id or session.profile_id != profile_id:
                raise AssistanceError("authoring_session_scope_mismatch")
            self.request = prepare_authoring(session, destination.target, destination.intent,
                destination.revision, destination.original, question)
        except Exception:
            backend.close_session(session)
            raise
        self._lock = Lock()
        self._review = self._permission = None
        self._finished = False

    def receive(self, review):
        with self._lock:
            if self._finished or self._review is not None or review.request is not self.request:
                raise AssistanceError("late_or_inconsistent_review")
            self._review = review

    def _receipt(self, status, *, backup=None, staging=None, applied=None, authorization=None):
        review = self._review
        checks = () if review is None else tuple(
            f"{check.status.value}: {check.api}" for check in review.validation)
        return ApplicationReceipt(self.request.turn_id, self.request.identity,
            f"{self.capabilities.route}/{self.capabilities.version}", self.request.session.profile_id,
            self.request.session.project_id,
            self.destination.target.handle, self.destination.intent.value, self.request.composition.prompt_hashes,
            self.destination.revision, None if review is None else review.candidate_hash, applied, status, checks,
            None if backup is None else backup.name, None if staging is None else staging.name,
            None if authorization is None else authorization.nonce)

    def reject(self, status="declined"):
        with self._lock:
            if self._finished:
                raise AssistanceError("authoring_turn_already_closed")
            self._finished = True
            self._permission = None
            return self._receipt(status)

    def authorize(self, review, *, explicit_action):
        with self._lock:
            if (explicit_action is not True or self._finished or self._permission is not None
                    or review is not self._review or review is None or not review.applicable):
                raise AssistanceError("reviewed_candidate_approval_required")
            self._permission = ApplyAuthorization(uuid4().hex, self.request.turn_id,
                self.destination, review.candidate_hash)
            return self._permission

    def apply(self, authorization, *, check_scope, check_editor):
        with self._lock:
            if self._finished or authorization is None or authorization is not self._permission:
                raise AssistanceError("current_one_use_apply_authorization_required")
            self._finished = True
            self._permission = None
            candidate = self._review.candidate
        try:
            if (candidate.target != self.destination.target or text_hash(candidate.text) != authorization.candidate_hash
                    or not _linear_passes(candidate.text)):
                raise AssistanceError("candidate_validation_failed_at_apply")
            check_scope()
            check_editor(self.destination)
            status, backup, staging = _publish(self.destination, candidate.text.encode("utf-8"))
        except AssistanceError as exc:
            return self._receipt(exc.code, authorization=authorization)
        except OSError:
            return self._receipt("file_operation_failed", authorization=authorization)
        return self._receipt(status, backup=backup, staging=staging, authorization=authorization,
                             applied=authorization.candidate_hash if status == "applied" else None)


def _publish(destination, data):
    path = destination.path
    _target_path(destination.root, path)
    with files.pinned_directories(path.parent) as directory_ids, ExitStack() as handles:
        if directory_ids != destination.directory_ids or path.resolve() != path:
            raise AssistanceError("destination_identity_changed")
        original_fd = None
        if destination.intent is c.Intent.CREATE:
            _require_absent(path)
        else:
            try:
                original_fd = handles.enter_context(files.open_revision(path, movable=True))
                file_id, source = _saved_revision(path, original_fd)
            except FileNotFoundError:
                raise AssistanceError("destination_revision_changed") from None
            except UnicodeError:
                raise AssistanceError("destination_revision_changed") from None
            if (file_id, source) != (destination.file_id, destination.original):
                raise AssistanceError("destination_revision_changed")

        nonce = uuid4().hex
        staging = path.with_name(f".a1-{nonce}.pending")
        backup = path.with_name(f".a1-{nonce}-{path.name}.backup") if original_fd is not None else None
        stage_fd = handles.enter_context(files.open_staging(staging))
        moved_original = published = False
        retained_staging = None
        try:
            if original_fd is not None:
                files.copy_dacl(original_fd, stage_fd)
            with os.fdopen(stage_fd, "r+b", closefd=False) as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
                stream.seek(0)
                if stream.read() != data:
                    raise OSError("staging_verification_failed")
            if original_fd is not None:
                # The Windows rename primitive has no compare/exchange by file ID.
                # Move the verified handle to recovery, then publish exclusively.
                files.move_exclusive(original_fd, backup)
                moved_original = True
            files.move_exclusive(stage_fd, path)
            published = True
            status = "applied"
        except OSError as exc:
            if moved_original:
                try:
                    files.move_exclusive(original_fd, path)
                except OSError:
                    status = "publication_conflict_backup_retained"
                else:
                    moved_original = False
                    status = "file_operation_rolled_back"
            elif isinstance(exc, FileExistsError) or getattr(exc, "winerror", None) in (80, 183):
                status = "destination_occupied"
            else:
                status = "file_operation_failed"
        finally:
            if not published:
                try:
                    files.discard_staging(stage_fd)
                except OSError:
                    retained_staging = staging
        return status, backup if moved_original else None, retained_staging
