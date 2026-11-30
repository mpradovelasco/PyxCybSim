"""An optional workspace agent page hosted by the existing Assistant."""

from __future__ import annotations

import json
import sys
from collections.abc import Callable
from concurrent.futures import InvalidStateError
from contextlib import ExitStack
from dataclasses import dataclass
from functools import partial
from hashlib import sha256
from io import StringIO
from pathlib import Path
from queue import Empty, Full, Queue
from re import fullmatch
from threading import Event, Lock, Thread

from core.llm._codex_frames import ProtocolError
from core.llm._codex_workspace import FileChange, WorkspaceReview, review_path
from core.llm._codex_stdio import MAX_PENDING
from core.llm.codex_agent import NativeApproval, WorkspaceGrant, turn_error_facts
from core.llm.contracts import Intent
from core.llm.prompts import PromptCatalog
from core.llm.state import StateError, StateLocations

from ..services.agent_workspace_changes import RecoveryConflict, RevisionConflict, read_pinned_revision, restore_change
from ..services.codex_connection import NativeConnectionStatus, read_native_connection
from ..services.source_persistence import editor_text
from .assistant_authoring import _editors
from .source_editor import reload_clean_text_source, source_buffer_text


def _turn_motion_enabled():
    if sys.platform != "win32":
        return False
    from ctypes import WinDLL, byref
    from ctypes.wintypes import BOOL

    enabled = BOOL()
    try:
        # SPI_GETCLIENTAREAANIMATION is the Windows visual effects preference.
        queried = WinDLL("user32").SystemParametersInfoW(0x1042, 0, byref(enabled), 0)
    except (AttributeError, OSError):
        return False
    return bool(queried and enabled.value)


@dataclass(frozen=True)
class WorkspaceAgentBinding:
    grant: WorkspaceGrant
    paths: tuple[Path, ...]
    open_session: Callable
    prompt_families: tuple[str, ...] = ()
    # Launcher-provisioned digest of the user identity, Codex home, runtime
    # and execution profile. Only a provisioned private home may retain threads.
    retention_scope: str | None = None
    backend_label: str = "Offline workspace agent"
    verify_edit_evidence: bool = True
    direct_workspace: bool = False
    model_label: str | None = None
    inference_label: str = "Local provider · inference unverified"
    siwc_fixture: object | None = None
    model_choices: tuple = ()
    scientific_executor: object | None = None
    project_binding: Callable[[Path], WorkspaceAgentBinding | None] | None = None
    native_offline: bool = False
    native_science: bool = False
    native_managed: bool = False
    native_rehearsal: bool = False
    retry_policy: str | None = None

    @property
    def native_session(self):
        return self.native_offline or self.native_managed

    def __post_init__(self):
        if self.retention_scope is not None and not fullmatch(r"[0-9a-f]{64}", self.retention_scope):
            raise ValueError("invalid_workspace_agent_retention_scope")

    def retention_key(self):
        if self.retention_scope is None:
            return None
        root = self.grant.directory()
        info = root.stat()
        scope = [str(root), info.st_dev, info.st_ino, self.grant.writable, self.retention_scope]
        digest = sha256(json.dumps(scope, ensure_ascii=True).encode("ascii")).hexdigest()
        return digest


_DELETE_RETAINED_THREAD = object()
_READ_NATIVE_CONNECTION = object()
_SIGN_IN_NATIVE = object()
_SIGN_OUT_NATIVE = object()


@dataclass(frozen=True)
class _NativeTurnRequest:
    text: str
    model: str | None
    effort: str | None


@dataclass(frozen=True)
class _NetworkToolRequest:
    approval: object


@dataclass(frozen=True)
class TurnResult:
    status: str
    changes: tuple[FileChange, ...]
    thread_id: str | None
    turn_id: str | None
    incomplete: tuple[Path, ...] = ()
    edit_evidence: frozenset[Path] = frozenset()
    inference: dict | None = None


class _TurnText:
    """Hold the current turn independently of the presentation queue."""

    MAX_BYTES = 2 * 1024 * 1024
    MAX_ITEMS = 64

    def __init__(self, *, rolling=False):
        self._lock = Lock()
        self._rolling = rolling
        self.reset()

    def reset(self):
        with self._lock:
            self._items = {}
            self._bytes = self._peak_bytes = self._updates = self._finalized = self._snapshots = 0
            self._dirty = False
            self._elided = False

    def accept(self, identity, text, *, final=False):
        if not all(isinstance(part, str) and part for part in identity):
            raise ProtocolError("invalid_codex_agent_message")
        try:
            size = len(text.encode("utf-8"))
            identity_size = sum(len(part.encode("utf-8")) for part in identity)
        except UnicodeError:
            raise ProtocolError("invalid_codex_agent_message") from None
        with self._lock:
            previous = self._items.get(identity)
            growth = size + (identity_size if previous is None else -previous[1] if final else 0)
            if self._rolling and self._bytes + growth > self.MAX_BYTES:
                for old in tuple(self._items):
                    if self._bytes + growth <= self.MAX_BYTES:
                        break
                    _, retained, done = self._items[old]
                    if old != identity and done:
                        del self._items[old]
                        self._bytes -= retained + sum(len(part.encode("utf-8")) for part in old)
                        self._elided = True
            if previous is None:
                if ((not self._rolling and len(self._items) >= self.MAX_ITEMS)
                        or self._bytes + identity_size + size > self.MAX_BYTES):
                    raise ProtocolError("workbench_turn_text_limit")
                self._bytes += identity_size
                previous = StringIO(), 0, False
            body, previous_size, completed = previous
            if completed:
                if final and body.getvalue() == text:
                    return
                raise ProtocolError("workbench_turn_text_after_completion")
            total = self._bytes + size - (previous_size if final else 0)
            if total > self.MAX_BYTES:
                raise ProtocolError("workbench_turn_text_limit")
            if final:
                body = StringIO()
                previous_size = 0
                self._finalized += 1
            body.write(text)
            self._items[identity] = body, previous_size + size, final
            self._bytes = total
            self._peak_bytes = max(self._peak_bytes, total)
            self._updates += 1
            self._dirty = True

    def snapshot(self):
        with self._lock:
            if not self._dirty:
                return None
            self._dirty = False
            self._snapshots += 1
            parts = (body.getvalue() for body, _, _ in self._items.values())
            earlier = "\n[Earlier Codex output omitted from this view]" if self._elided else ""
            return earlier + "".join("\nCodex\n" + text for text in parts if text)

    def require_final(self):
        with self._lock:
            if any(not completed for _, _, completed in self._items.values()):
                raise ProtocolError("workbench_turn_text_unconfirmed")

    def metrics(self):
        with self._lock:
            return dict(items=len(self._items), peak_bytes=self._peak_bytes, updates=self._updates,
                        finalized=self._finalized, snapshots=self._snapshots)


class _Worker:
    """Keep the protocol controller in one worker and reuse its thread across turns."""

    def __init__(self, binding, *, remember_thread=None, resume_id=None, local_network=False):
        self.binding = binding
        self.remember_thread = remember_thread
        self.resume_id = resume_id
        self.local_network = local_network
        self.progress = Queue(maxsize=128)
        self.control = Queue(maxsize=64)
        self.approvals = Queue(maxsize=MAX_PENDING)
        self.native_status = Queue(maxsize=1)
        self.native_account_result = Queue(maxsize=1)
        self.native_browser = Queue(maxsize=1)
        self.usage_enabled = binding.native_managed and not binding.native_rehearsal
        self.usage_updates = Queue(maxsize=1)
        self.usage_refresh = Event()
        self.reply_text = _TurnText(rolling=binding.native_session)
        self.control_failed = Event()
        self.presentation_dropped = 0
        self.science_results = Queue(maxsize=4)
        self.native_science_results = Queue(maxsize=4)
        self.native_science_turn = None
        self.pending_native_science = None
        self.result = Queue(maxsize=1)
        self.turn_status = None  # Latest presentation fact, independent of the event queues.
        self.requests = Queue(maxsize=1)
        self.closing = Event()
        self.closed = Event()
        self.cleanup_failed = False
        self.cancelled = Event()
        Thread(target=self._run, name="workbench-workspace-agent", daemon=True).start()

    def _progress(self, line, kind="log"):
        presentation = kind in ("log", "progress")
        try:
            target = self.progress if presentation else self.control
            target.put_nowait((kind, line[:4096] if presentation else line))
        except Full:
            if presentation:
                self.presentation_dropped += 1
            else:
                self.control_failed.set()
                self.cancelled.set()

    def _approval(self, notice):
        if isinstance(notice, NativeApproval):
            try:
                self.approvals.put_nowait(notice)
            except Full:
                raise ProtocolError("workbench_approval_queue_overflow") from None
            return
        line = f"Tool approval declined: {notice.method}"
        self._progress(line, "approval")

    def _blocked_d1_post(self, reason):
        if reason.startswith("siwc_d1_content_"):
            detail = "A continuation requested content or tools outside the verified project scope."
        elif reason == "siwc_d1_review_deadline":
            detail = "Review expired before the request was sent."
        elif reason in {"siwc_d1_post_cancelled", "siwc_d1_post_declined"}:
            detail = "The request was stopped during review."
        else:
            detail = "Project authorization could not be verified."
        self._progress(detail, "scope_error")

    def _event(self, notice):
        params = notice.params or {}
        if notice.method == "item/agentMessage/delta" and isinstance(params.get("delta"), str):
            self.reply_text.accept((params.get("threadId"), params.get("turnId"), params.get("itemId")),
                                   params["delta"])
        elif notice.method in {"item/started", "item/completed"} and isinstance(params.get("item"), dict):
            item = params["item"]
            kind = item.get("type")
            self._progress(f'{notice.method}: {kind}')
            if not isinstance(kind, str):
                return
            label = {"commandExecution": "Running a command", "fileChange": "Editing files",
                     "agentMessage": "Responding"}.get(kind)
            if self.binding.native_science and kind == "dynamicToolCall":
                label = "Running a scientific tool"
            if label and notice.method == "item/started":
                self._progress(label, "progress")
                if kind == "agentMessage":
                    self.reply_text.accept((params.get("threadId"), params.get("turnId"), item.get("id")), "")
            if kind == "agentMessage" and notice.method == "item/completed":
                self._final_message(params.get("threadId"), params.get("turnId"), item)
        elif notice.method == "turn/completed" and params["turn"]["status"] == "completed":
            turn = params["turn"]
            items = turn.get("items", [])
            if not isinstance(items, list) or any(not isinstance(item, dict) for item in items):
                raise ProtocolError("invalid_codex_agent_message")
            for item in items:
                if item.get("type") == "agentMessage":
                    self._final_message(params.get("threadId"), turn["id"], item)
            self.reply_text.require_final()
        elif notice.method in {"item/commandExecution/outputDelta", "item/fileChange/outputDelta"}:
            if getattr(self.binding.siwc_fixture, "ordinary_pilot", None) is not None:
                return
            delta = params.get("delta")
            if isinstance(delta, str):
                self._progress(delta)
        elif notice.method == "model/rerouted" and isinstance(params.get("toModel"), str):
            self._progress(params["toModel"], "reroute")

    def _final_message(self, thread_id, turn_id, item):
        if not isinstance(item.get("text"), str):
            raise ProtocolError("invalid_codex_agent_message")
        self.reply_text.accept((thread_id, turn_id, item.get("id")), item["text"], final=True)

    def close(self):
        self.cancelled.set()
        self.closing.set()

    def _d1_diagnostic(self, event, **facts):
        if getattr(self.binding.siwc_fixture, "ordinary_pilot", None) is not None:
            self.binding.siwc_fixture.d1_diagnostic(event, **facts)

    def _run(self):
        try:
            self._serve()
        except Exception as exc:
            self.cleanup_failed = True
            if getattr(self.binding.siwc_fixture, "ordinary_pilot", None) is not None:
                from ..services.codex_siwc import _d1_failure

                self._d1_diagnostic("d1-agent-worker-error", reason=_d1_failure(exc))
        finally:
            self.closed.set()
            self._d1_diagnostic("d1-agent-worker-closed", cleanup_failed=self.cleanup_failed)

    def _review(self):
        if self.binding.native_session and not self.binding.paths:
            return None
        reader = partial(read_pinned_revision, grant=self.binding.grant,
                         inspect_undo_metadata=self.binding.verify_edit_evidence)
        return WorkspaceReview(self.binding.grant, self.binding.paths, reader=reader)

    def _run_local_network_tool(self, request):
        status, changes, incomplete = "cancelled", (), ()
        review = None
        if not self.cancelled.is_set():
            try:
                review = self._review()
                reply = self.binding.siwc_fixture.run_local_network_tool(request.approval)
                self._progress(reply.stdout)
                self._progress(reply.stderr)
                if not self.cancelled.is_set():
                    status = "Local network tool completed" if not reply.exit_code else f"Local tool exit {reply.exit_code}"
            except Exception as error:
                status = "cancelled" if self.cancelled.is_set() else "Local network tool failed"
                detail = str(error) if isinstance(error, ProtocolError) else type(error).__name__
                self._progress(detail, "error")
        if review is not None:
            try:
                changes, incomplete = review.inspect_changes()
            except (OSError, ProtocolError, ValueError):
                incomplete = review.paths
        self.result.put_nowait(TurnResult(status, changes, None, None, incomplete))

    def _serve(self):
        with ExitStack() as connection:
            session = thread_id = None
            while not self.closing.is_set():
                try:
                    request = self.requests.get(timeout=0.1)
                except Empty:
                    if self.closing.is_set():
                        return
                    if self.usage_enabled and (session is not None or self.usage_refresh.is_set()):
                        try:
                            if session is None:
                                session = self._open_session(connection)
                            self._service_usage(session, idle=True)
                        except (OSError, ProtocolError, TimeoutError, ValueError):
                            self.closing.set()
                            return
                    if (self.binding.siwc_fixture is not None and session is not None
                            and not session.usable_while_idle()):
                        self.closing.set()
                        return
                    continue
                if isinstance(request, _NetworkToolRequest):
                    self._run_local_network_tool(request)
                    return
                if request is _READ_NATIVE_CONNECTION:
                    try:
                        if session is None:
                            session = self._open_session(connection)
                        status = read_native_connection(session, self.resume_id)
                    except (OSError, ProtocolError, ValueError):
                        status = NativeConnectionStatus()
                    self.native_status.put_nowait(status)
                    continue
                if request is _SIGN_IN_NATIVE or request is _SIGN_OUT_NATIVE:
                    try:
                        if session is None:
                            session = self._open_session(connection)
                        if request is _SIGN_IN_NATIVE:
                            outcome = session.sign_in(self.native_browser.put_nowait, self.cancelled)
                        else:
                            session.sign_out()
                            outcome = "signed out"
                    except (OSError, ProtocolError, ValueError) as error:
                        outcome = ("blocked by Rehearsal" if type(error) is ProtocolError
                                   and str(error) == "codex_rehearsal_no_dispatch" else "failed")
                    self.closing.set()
                    self.native_account_result.put_nowait(outcome)
                    return  # Reopen in a new runtime connection after account transitions.
                status, changes = "cancelled", ()
                edit_evidence = frozenset()
                turn_id, incomplete = None, ()
                receipt_thread = thread_id
                inference = {"mode": self.binding.inference_label, "configured_model": self.binding.model_label,
                             "effort": None, "session_model": None, "reported_reroute": None,
                             "effective_inference_model": None}
                deleting = request is _DELETE_RETAINED_THREAD
                if not self.cancelled.is_set():
                    review = None
                    try:
                        if not deleting:
                            try:
                                review = self._review()
                            except (OSError, ProtocolError, ValueError):
                                if not self.binding.native_session:
                                    raise
                                incomplete = self.binding.paths
                        if session is None:
                            session = self._open_session(connection)
                            if getattr(self.binding.siwc_fixture, "ordinary_pilot", None) is not None:
                                session.on_science_result = self.science_results.put_nowait
                                session.on_post_denied = self._blocked_d1_post
                        if deleting:
                            if self.closing.is_set():
                                self.result.put_nowait(TurnResult("cancelled", (), None, None))
                                return
                            session.delete_retained_thread(self.resume_id)
                            self.result.put_nowait(TurnResult("retained_thread_deleted", (), None, None))
                            return
                        if self.binding.siwc_fixture is not None:
                            session.prepare(request, cancellation=self.cancelled)
                            inference["configured_model"] = request.model
                            inference["effort"] = session.effort
                        native = request if isinstance(request, _NativeTurnRequest) else None
                        if native is not None:
                            initial_model = self.binding.model_label if thread_id is None and self.resume_id is None else None
                            inference["configured_model"] = native.model or initial_model
                            inference["effort"] = native.effort
                        if thread_id is None:
                            instructions = _instructions(self.binding.prompt_families)
                            if self.resume_id is None:
                                thread_id = session.start_thread(instructions=instructions,
                                                                 ephemeral=self.remember_thread is None)
                                if self.remember_thread is not None:
                                    session.inspect_retained_thread(thread_id)
                                    self.remember_thread(thread_id)
                                    self.resume_id = thread_id
                            else:
                                thread_id = session.open_retained_thread(self.resume_id, instructions=instructions)
                                self._progress("Resumed retained agent thread.")
                            receipt_thread = thread_id
                            self._progress(thread_id, "thread")
                        if getattr(session, "session_model", None):
                            self._progress(session.session_model, "session_model")
                            inference["session_model"] = session.session_model[:128]
                        if not self.cancelled.is_set() and not self.closing.is_set():
                            if native is not None:
                                self.native_science_turn = None
                                turn_id = session.start_turn(native.text, model=native.model, effort=native.effort,
                                                             cancellation=self.cancelled)
                                self.native_science_turn = thread_id, turn_id
                            else:
                                turn_id = session.start_turn(request)
                            self.turn_status = "running"
                            polling = ({"on_poll": partial(self._service_usage, session)}
                                       if self.usage_enabled else {})
                            for event in session.turn_events(cancellation=self.cancelled, **polling):
                                self._event(event)
                                params = event.params or {}
                                item = params.get("item")
                                if (self.binding.siwc_fixture is not None and event.method == "item/completed"
                                        and isinstance(item, dict)):
                                    self.binding.siwc_fixture.record_tool(item)
                                if event.method == "model/rerouted":
                                    inference["reported_reroute"] = params["toModel"][:128]
                                if (review is not None and self.binding.verify_edit_evidence
                                        and event.method == "item/completed"
                                        and isinstance(item, dict) and item.get("type") == "fileChange"):
                                    review.record_patch(item)
                                if event.method == "turn/completed":
                                    status = event.params["turn"]["status"]
                                    self.turn_status = status
                                    if self.usage_enabled:
                                        session.usage.refresh()
                                    if status == "failed":
                                        facts = turn_error_facts(event.params["turn"].get("error"))
                                        self._progress(f"Codex turn failed ({facts['codex_error']}).", "error")
                                    if self.binding.siwc_fixture is not None:
                                        inference["effective_inference_model"] = (
                                            self.binding.siwc_fixture.effective_model if status == "completed" else None)
                    except InterruptedError:
                        status = "cancelled"
                    except Exception as error:
                        detail = str(error) if isinstance(error, ProtocolError) else ""
                        if not fullmatch(r"[a-zA-Z0-9_-]{1,80}", detail):
                            detail = type(error).__name__
                        self._progress(f"Agent failed ({detail}).", "error")
                        status = "agent_failed"
                        self.turn_status = status
                        try:
                            connection.close()
                        except (OSError, ProtocolError):
                            status = "agent_shutdown_failed"
                            self.cleanup_failed = True
                            self.closing.set()
                        session = thread_id = None
                    if review is not None:
                        try:
                            changes, incomplete = review.inspect_changes()
                            if status == "completed":
                                edit_evidence = review.verified_changes(changes)
                        except (OSError, ProtocolError, ValueError):
                            incomplete = review.paths
                if self.control_failed.is_set():
                    status = "agent_failed"
                    self.closing.set()
                self._d1_diagnostic("d1-workbench-output", **self.reply_text.metrics(),
                                    presentation_dropped=self.presentation_dropped,
                                    control_limit=self.control_failed.is_set())
                self.result.put_nowait(TurnResult(status, changes, receipt_thread, turn_id, incomplete,
                                                  edit_evidence, inference))
                if deleting or getattr(self.binding.siwc_fixture, "ordinary_pilot", None) is not None:
                    return

    def _open_session(self, connection):
        options = {}
        if self.binding.native_offline and self.binding.retention_scope is not None:
            options["retained"] = self.remember_thread is not None or self.resume_id is not None
        if self.binding.native_science:
            options["publish_science"] = self._publish_science
        session = connection.enter_context(self.binding.open_session(self.binding.grant, self._approval, **options))
        if self.usage_enabled:
            session.enable_usage(self._publish_usage)
            connection.callback(lambda: self._publish_usage(session.usage.observation.old()))
        return session

    def _publish_usage(self, observation):
        try:
            self.usage_updates.get_nowait()
        except Empty:
            pass
        self.usage_updates.put_nowait(observation)

    def _service_usage(self, session, *, idle=False):
        if self.closing.is_set():
            return
        manual = self.usage_refresh.is_set()
        if manual:
            self.usage_refresh.clear()
            if session.usage.identity is None:
                session.usage.needs_account = True
        if idle:
            session.poll_account_notifications()
        if self.closing.is_set():
            return
        if manual:
            session.usage.refresh(details=True)
        session.usage.tick()

    def _publish_science(self, call, reply, operation, result):
        if self.cancelled.is_set() or self.closing.is_set():
            raise InterruptedError("Scientific result arrived after cancellation.")
        self.native_science_results.put_nowait((call, reply, operation, result))


def _instructions(families):
    resources = {}
    catalog = PromptCatalog()
    for family in families:
        for resource in catalog.select(family, Intent.REFINE):
            resources[resource.label] = resource.body
    if not resources:
        return None
    return "\n\n".join(resources.values())


def _same_project(window, owner, grant):
    project = owner.project.text().strip()
    return (bool(project) and Path(project).is_absolute() and Path(project).resolve() == grant.directory()
            and Path(window.property("project_root")).resolve() == grant.root)


def _synchronize(window, grant, changes):
    if not changes:
        return []
    conflicts = []
    window._refresh_project_tree(full_rescan=False, dirty_paths=tuple({
        (grant.root / change.path).parent for change in changes
    }))
    for change in changes:
        try:
            path = review_path(grant.directory(), change.path)
            saved, revision = read_pinned_revision(path, grant=grant)
            if saved != change.after or (change.after_revision is not None and revision != change.after_revision):
                conflicts.append(str(change.path))
                continue
            for widget, buffer in _editors(window, path):
                if (widget.property("document_dirty") or buffer is None or saved is None or revision is None
                        or change.before is None
                        or source_buffer_text(buffer) != editor_text(change.before)):
                    conflicts.append(str(change.path))
                    continue
                reload_clean_text_source(
                    widget, buffer, saved.decode("utf-8"), expected_identity=revision[:2], reason="workspace agent change",
                )
        except (OSError, UnicodeError, ValueError):
            conflicts.append(str(change.path))
    return conflicts


def install_workspace_agent(owner, window, binding):
    from PySide6.QtCore import QEvent, QLockFile, QRectF, QSettings, Qt, QTimer
    from PySide6.QtGui import QAccessible, QPainter, QPen, QShortcut, QTextCursor
    from PySide6.QtWidgets import (
        QComboBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
        QListWidget, QMenu, QMessageBox, QPlainTextEdit, QPushButton, QTabWidget,
        QSizePolicy, QStyle, QToolButton, QVBoxLayout, QWidget,
    )
    from ..services.codex_connection import load_duration, save_duration
    from .codex_connection_dialogs import (
        account_outcome_text, authorize_project, choose_duration, choose_native_model,
        confirm_account_sign_out, duration_label, readme_review, tr,
    )
    try:
        from PySide6.QtGui import QAccessibleAnnouncementEvent
    except ImportError:
        QAccessibleAnnouncementEvent = None

    def retained_path(key, extension):
        root = StateLocations.resolve().user / "workspace-agent-threads"
        path = root / f"{key}.{extension}"
        if path.resolve() != path:
            raise StateError("linked_agent_state_path")
        return path

    def retained_settings(key):
        return QSettings(str(retained_path(key, "ini")), QSettings.Format.IniFormat)

    def remember_thread(key, conversation_id, thread_id):
        settings = retained_settings(key)
        if settings.contains("thread"):
            raise StateError("retained_thread_reference_already_exists")
        settings.setValue("conversation", conversation_id)
        settings.setValue("thread", thread_id)
        settings.sync()
        if settings.status() != QSettings.Status.NoError:
            raise StateError("retained_thread_reference_not_saved")

    class TurnIndicator(QLabel):
        states = {
            "disconnected": ("⊘", "Disconnected", "Codex is disconnected from this project and conversation."),
            "ready": ("○", "Ready", "There is no active Codex turn."),
            "preparing": ("◉", "Preparing turn", "Waiting for Codex to confirm the new turn."),
            "running": ("", "Running", "Codex has started the turn. Partial replies may still arrive."),
            "approval": ("◇", "Awaiting approval", "A Codex approval is waiting for your decision."),
            "interrupting": ("▣", "Interruption requested", "Waiting for the outcome of the active turn."),
            "completed": ("✓", "Completed", "Codex reported that the turn completed. Review any local changes."),
            "failed": ("!", "Failed", "Codex reported that the turn failed. Check Activity for details."),
            "agent_failed": ("!", "Failed", "Workbench could not start or finish the turn. Check Activity."),
            "agent_shutdown_failed": ("!", "Failed", "Workbench could not close the agent cleanly."),
            "interrupted": ("■", "Interrupted", "Codex confirmed the interruption. Previous results are retained."),
        }

        def __init__(self, parent):
            super().__init__(parent, objectName="codex_turn_indicator")
            self.setIndent(22)
            self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
            self.state = None
            self.angle = 0
            self.motion = QTimer(self, interval=80)
            self.motion.timeout.connect(self.advance)

        def advance(self):
            self.angle = (self.angle + 30) % 360
            self.update(0, 0, 20, self.height())

        def show_state(self, state):
            if self.state != state:
                self.state = state
                self.angle = 0
                _, name, tooltip = self.states[state]
                self.setText(name)
                self.setAccessibleName(f"Codex turn: {name}")
                self.setAccessibleDescription(tooltip)
                self.setToolTip(tooltip)
                self.setWhatsThis(tooltip)
                self.update_motion()
                if self.isVisible() and QAccessibleAnnouncementEvent is not None:
                    QAccessible.updateAccessibility(QAccessibleAnnouncementEvent(self, self.accessibleName()))

        def update_motion(self):
            if self.state == "running" and self.isVisible() and _turn_motion_enabled():
                if not self.motion.isActive():
                    self.motion.start()
            elif self.motion.isActive():
                self.motion.stop()

        def showEvent(self, event):
            super().showEvent(event)
            self.update_motion()

        def hideEvent(self, event):
            self.motion.stop()
            super().hideEvent(event)

        def paintEvent(self, event):
            super().paintEvent(event)
            if self.state is None:
                return
            painter = QPainter(self)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            color = self.palette().color(self.foregroundRole())
            if self.state == "running":
                pen = QPen(color, 2)
                pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                painter.setPen(pen)
                painter.drawArc(QRectF(4, self.height() / 2 - 5, 10, 10), (90 - self.angle) * 16, 245 * 16)
            else:
                painter.setPen(color)
                painter.drawText(QRectF(0, 0, 18, self.height()), Qt.AlignmentFlag.AlignCenter,
                                 self.states[self.state][0])

    class TurnDetail(QLabel):
        def setText(self, text):
            super().setText(text)
            self.setVisible(bool(text) and text != "Ready")

    class AgentPage(QWidget):
        def __init__(self):
            super().__init__(owner)
            self.setObjectName("assistant_workspace_agent")
            self.worker = None
            self.active = False
            self.revisions = []
            self.incomplete = ()
            self.conflicts = set()
            self.editor_saves = set()
            self.session_owner = None
            self.session_retention_key = None
            self.displayed_retention_key = None
            self.retention_lock = None
            self.disconnecting = False
            self.deleting = False
            self.cleanup_failed = False
            self.fixture_logout_pending = self.fixture_logged_out = False
            self.connection = getattr(binding.siwc_fixture, "connection", None)
            self.account_expired = False
            self.logout_results = None
            self.duration_results = None
            self.network_tool_action = None
            self.close_window = None
            self.post_dialog = None
            self.native_approval = None
            self.native_loading = False
            self.native_auth_pending = False
            self.native_auth_outcome = None
            self.native_probe_only = False
            self.native_selection = (None, None)
            self.thread_id = None
            self.reply_position = 0
            self.resting_turn_status = "ready"
            layout = QVBoxLayout(self)

            header = QHBoxLayout()
            self.project = self.label()
            self.project.setStyleSheet("font-weight: 600;")
            header.addWidget(self.project, 1)
            header.addWidget(self.create_session_menu())
            layout.addLayout(header)
            identity = binding.inference_label
            if binding.native_session:
                identity += f" · {binding.backend_label}"
                if binding.retry_policy is not None:
                    from ..services.codex_connection import retry_policy_label

                    identity += f" · Retry selection: {retry_policy_label(binding.retry_policy)}"
            self.identity = self.label(identity)
            if self.connection is not None:
                self.account_label = binding.siwc_fixture.d1_account_label()
                self.update_connection_label()
            self.backend_model = None
            self.rerouted_model = None
            self.last_turn_inference = None, {}
            layout.addWidget(self.identity)
            self.turn_indicator = TurnIndicator(self)
            self.status = TurnDetail(wordWrap=True)
            self.status.setTextFormat(Qt.TextFormat.PlainText)
            self.status.setText("Ready")
            status_row = QHBoxLayout()
            status_row.addWidget(self.turn_indicator, 1)
            self.usage_button = None
            if binding.native_managed and not binding.native_rehearsal:
                from .codex_usage import CodexUsageButton

                self.usage_button = CodexUsageButton(self, self.refresh_usage)
                status_row.addWidget(self.usage_button)
            layout.addLayout(status_row)
            layout.addWidget(self.status)
            self.approval = self.label()
            self.approval.setStyleSheet("font-weight: 600;")
            self.approval.setAccessibleName("Codex errors and tool approval notices")
            self.approval.hide()
            layout.addWidget(self.approval)
            self.assistant_pending = self.label("The Assistant has a pending request. Return there to review or cancel it.")
            self.assistant_pending.hide()
            layout.addWidget(self.assistant_pending)

            self.output = QPlainTextEdit(readOnly=True)
            self.output.setUndoRedoEnabled(False)
            self.output.setAccessibleName("Codex conversation")
            self.output.setPlaceholderText("Your instructions and Codex replies appear here.")
            transcript_size = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Ignored)
            transcript_size.setRetainSizeWhenHidden(True)  # Keep the status in place when the transcript belongs elsewhere.
            self.output.setSizePolicy(transcript_size)
            layout.addWidget(self.output, 3)
            self.activity = QPlainTextEdit(readOnly=True)
            self.activity.document().setMaximumBlockCount(256)
            self.activity.setAccessibleName("Detailed Codex activity")
            self.activity.setMaximumHeight(120)
            self.activity.hide()
            layout.addWidget(self.activity)
            self.review = QWidget()
            review_layout = QVBoxLayout(self.review)
            review_layout.setContentsMargins(0, 0, 0, 0)
            review_header = QHBoxLayout()
            self.review_toggle = self.disclosure("Changed files")
            self.dismiss_button = self.button("Dismiss review", self.dismiss)
            self.dismiss_button.setToolTip("Close this review and keep the current files")
            review_header.addWidget(self.review_toggle)
            review_header.addStretch()
            review_header.addWidget(self.dismiss_button)
            review_layout.addLayout(review_header)
            self.review_details = QWidget()
            review_details = QVBoxLayout(self.review_details)
            review_details.setContentsMargins(0, 0, 0, 0)
            review_layout.addWidget(self.review_details, 1)
            self.files = QListWidget()
            self.files.setAccessibleName("Agent changed files")
            self.files.setMaximumHeight(64)
            review_details.addWidget(self.files)
            self.diff = QPlainTextEdit(readOnly=True)
            self.diff.setAccessibleName("Actual file diff")
            self.diff.setToolTip("Changes in the selected file. Undo is available only for verified, unchanged revisions.")
            self.diff.setMinimumHeight(105)
            self.diff.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
            review_details.addWidget(self.diff, 1)
            review_actions = QHBoxLayout()
            self.undo_warning = self.button("Review only", self.show_undo_warning)
            self.undo_warning.setAccessibleName("Review only. Explain why automatic Undo is unavailable")
            self.undo_warning.setToolTip("Explain why this change cannot be undone safely")
            self.undo_warning.hide()
            review_actions.addWidget(self.undo_warning)
            self.restore_button = self.button("Undo selected change", self.undo)
            review_actions.addWidget(self.restore_button)
            review_actions.addStretch()
            review_details.addLayout(review_actions)
            layout.addWidget(self.review)
            self.review_toggle.toggled.connect(self.update_sections)
            self.activity_toggle = self.disclosure("Activity")
            self.activity_toggle.setToolTip("Show detailed tool events and output")
            self.activity_toggle.toggled.connect(self.update_sections)
            self.composer = QVBoxLayout()
            layout.addLayout(self.composer)
            self.model = self.effort = None
            if binding.siwc_fixture is not None:
                options = QHBoxLayout()
                self.model, self.effort = QComboBox(), QComboBox()
                self.model.setPlaceholderText("No compatible models")
                self.model.setAccessibleName("Codex model for the next instruction")
                self.effort.setAccessibleName("Codex reasoning effort for the next instruction")
                self.model.setToolTip("Available in the selected account and Codex runtime")
                self.effort.setToolTip("Reasoning effort supported by the selected model")
                for model in binding.model_choices:
                    self.model.addItem(model.title, model.slug)
                preferred = next((i for i, item in enumerate(binding.model_choices) if item.preferred), None)
                if preferred is not None:
                    self.model.setCurrentIndex(preferred)
                options.addWidget(self.model, 1)
                options.addWidget(self.effort)
                layout.addLayout(options)
                self.model.currentIndexChanged.connect(self.update_efforts)
                self.update_efforts()
                if not binding.model_choices:
                    self.status.setText("No compatible models in the selected account and runtime.")
            actions = QHBoxLayout()
            layout.addLayout(actions)
            self.run_button = self.button("Run instruction", self.run)
            self.run_button.setObjectName("agent_run_instruction")
            self.run_button.setToolTip("Run the current instruction in the authorized project (Ctrl+Enter)")
            self.cancel_button = self.button("Interrupt", self.cancel)
            self.cancel_button.setToolTip("Interrupt the active Codex turn")
            actions.addWidget(self.run_button)
            actions.addWidget(self.cancel_button)
            actions.addStretch()
            actions.addWidget(self.activity_toggle)
            self.run_shortcut = QShortcut("Ctrl+Return", self, context=Qt.ShortcutContext.WidgetWithChildrenShortcut)
            self.run_shortcut.activated.connect(self.run_button.click)
            self.timer = QTimer(self, interval=25)
            self.timer.timeout.connect(self.poll)
            if self.connection is not None:
                self.connection_timer = QTimer(self, interval=500)
                self.connection_timer.timeout.connect(self.check_connection)
                self.connection_timer.start()
                owner.question.installEventFilter(self)
                self.duration_setting = self.button(duration_label(self.connection.minutes), self.change_duration)
                owner.settings_form.addRow(tr("ChatGPT connection duration", "Duración de la conexión ChatGPT"),
                                           self.duration_setting)
            self.files.currentRowChanged.connect(self.show_change)
            self.sync_context()

        def update_efforts(self):
            self.effort.clear()
            index = self.model.currentIndex()
            if index >= 0:
                model = binding.model_choices[index]
                self.effort.addItem(f"Default ({model.default})" if model.default else "Default", None)
                for effort in model.efforts:
                    self.effort.addItem(effort, effort)

        def label(self, text=""):
            control = QLabel(text)
            control.setTextFormat(Qt.TextFormat.PlainText)
            control.setWordWrap(True)
            return control

        def button(self, text, callback):
            control = QPushButton(text)
            control.setAutoDefault(False)
            control.setAccessibleName(text)
            control.clicked.connect(callback)
            return control

        def disclosure(self, title):
            control = QToolButton()
            control.setText(title)
            control.setAccessibleName(title)
            control.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
            control.setCheckable(True)
            control.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            return control

        def create_session_menu(self):
            control = QToolButton()
            control.setText("Session")
            control.setAccessibleName("Codex session options")
            control.setToolTip("Conversations, agent connection and session details")
            control.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            control.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
            control.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_FileDialogDetailedView))
            control.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
            menu = QMenu(control)
            if self.connection is not None:
                menu.aboutToShow.connect(self.connection.touch)
            control.setMenu(menu)
            menu.addSection("Conversation")
            self.new_conversation = menu.addAction("New conversation", lambda: self.change_conversation(owner.clear_session))
            self.switch_conversation = menu.addMenu("Switch conversation")
            self.switch_conversation.aboutToShow.connect(self.populate_conversations)
            self.history_action = menu.addAction("Assistant history…", lambda: owner.navigate(4))
            menu.addSection("Connection and session")
            menu.addAction("Session details…", self.show_session_details)
            self.native_status_action = (
                menu.addAction(tr("Connection and model…", "Conexión y modelo…"), self.inspect_native)
                if binding.native_session else None
            )
            self.native_account_actions = ()
            if binding.native_managed:
                self.native_account_actions = (
                    menu.addAction(tr("Sign in with Codex…", "Iniciar sesión con Codex…"),
                                   lambda: self.change_native_account(_SIGN_IN_NATIVE)),
                    menu.addAction(tr("Sign out of Codex…", "Cerrar sesión de Codex…"), self.confirm_native_sign_out),
                )
                self.native_account_actions[0].setObjectName("codex_managed_sign_in")
                self.native_account_actions[1].setObjectName("codex_managed_sign_out")
                if not binding.native_rehearsal:
                    menu.addAction("Retry policy for new windows…", self.choose_retry_policy)
            if binding.siwc_fixture is not None:
                live = binding.siwc_fixture.installed_pilot
                pilot = getattr(binding.siwc_fixture, "ordinary_pilot", None)
                label = (tr("Authorize project for this session…", "Autorizar el proyecto para esta sesión…")
                         if pilot is not None else
                         "Allow synthetic pilot turn" if live else "Allow simulated turn in this conversation")
                self.fixture_consent = menu.addAction(label)
                self.fixture_consent.setCheckable(True)
                self.fixture_consent.triggered.connect(self.toggle_consent)
                if self.connection is not None:
                    self.duration_action = menu.addAction(
                        tr("ChatGPT connection duration…", "Duración de la conexión ChatGPT…"), self.change_duration)
                if getattr(binding.siwc_fixture, "has_managed_scope", False) and pilot is None:
                    self.network_tool_action = menu.addAction("Run local network tool…", self.local_network_tool)
                sign_out_label = (
                    self.connection_text("Sign out of ChatGPT…", "Cerrar sesión de ChatGPT…")
                    if live else "Sign out of simulated account…"
                )
                self.sign_out_action = menu.addAction(sign_out_label, self.sign_out_fixture)
                if live:
                    from PySide6.QtCore import QUrl
                    from PySide6.QtGui import QDesktopServices
                    menu.addAction("Manage usage", lambda: QDesktopServices.openUrl(
                        QUrl("https://chatgpt.com/settings/usage")))
                self.consent_conversation = owner.conversation.conversation_id
            disconnect_label = (
                tr("Disconnect Codex from this project", "Desconectar Codex de este proyecto")
                if self.connection is not None else self.connection_text("Disconnect agent", "Desconectar el agente")
            )
            self.disconnect_action = menu.addAction(disconnect_label, self.disconnect)
            self.disconnect_action.setToolTip(self.connection_text(
                "Close the connection for this project without signing out of the account",
                "Cierra la conexión de este proyecto sin cerrar la sesión de la cuenta",
            ))
            menu.addSection("Retained thread")
            self.retain_thread = menu.addAction("Retain Codex thread")
            self.retain_thread.setCheckable(True)
            self.retain_thread.setToolTip("Keep one server-owned thread for this project and execution profile.")
            self.retain_thread.toggled.connect(self._update_buttons)
            self.attach_thread = menu.addAction("Use retained thread here…", self.attach_retained)
            self.forget_thread = menu.addAction("Forget local reference…", self.forget_retained)
            self.delete_thread = menu.addAction("Delete retained thread…", self.delete_retained)
            for action in (self.retain_thread, self.attach_thread, self.forget_thread, self.delete_thread):
                action.setVisible(binding.retention_scope is not None)
            return control

        def connection_text(self, english, spanish):
            return tr(english, spanish) if binding.native_session or self.connection is not None else english

        def toggle_consent(self, checked):
            pilot = getattr(binding.siwc_fixture, "ordinary_pilot", None)
            review_posts = edit_readme = replay_reasoning = False
            if checked:
                if pilot is not None:
                    if not self.connection.touch():
                        self.fixture_consent.setChecked(False)
                        return
                    checked, review_posts, edit_readme, replay_reasoning = authorize_project(
                        self, pilot, binding.siwc_fixture,
                    )
                    checked = checked and self.connection.touch()
                elif binding.siwc_fixture.installed_pilot:
                    title = "Use your ChatGPT plan?"
                    message = ("Send this synthetic project's instructions, files, tool output and thread context "
                               "to OpenAI for one pilot turn. Your ChatGPT plan usage limits apply.")
                else:
                    title = "Allow simulated turn?"
                    message = ("The local test provider receives instructions, readable files, tool output and "
                               "the current conversation's Codex context.")
                    message += "\n\nProject\n" + str(binding.grant.root)
                    if dependencies := binding.siwc_fixture.read_dependencies:
                        message += "\n\nRead-only dependencies\n" + "\n".join(map(str, dependencies))
                    if getattr(binding.siwc_fixture, "has_managed_scope", False):
                        message += ("\n\nThe project and Codex session state are writable. Installed resources "
                                    "and other resources readable by the dedicated Windows account may enter the "
                                    "context. Screen and clipboard contents may be exposed on the shared desktop. "
                                    "History is limited to the live Codex thread authorized for this conversation.")
                if pilot is None:
                    checked = QMessageBox.question(self, title, message) == QMessageBox.StandardButton.Yes
            self.fixture_consent.setChecked(checked)
            if checked:
                try:
                    options = {} if pilot is None else {"model": self.model.currentData(),
                                                       "effort": self.effort.currentData(),
                                                       "review_posts": review_posts, "edit_readme": edit_readme,
                                                       "replay_reasoning": replay_reasoning}
                    binding.siwc_fixture.consent(owner.conversation.conversation_id, True, **options)
                except (OSError, ProtocolError) as exc:
                    self.fixture_consent.setChecked(False)
                    self.status.setText(str(exc))
            elif self.worker is not None and self.worker.local_network:
                binding.siwc_fixture.consent("", False)
            else:
                self.disconnect()
            self._update_buttons()

        def update_connection_label(self):
            if self.fixture_logged_out or self.fixture_logout_pending:
                self.identity.setText(tr("ChatGPT disconnected", "ChatGPT desconectado"))
                self.identity.setToolTip("")
                return
            plan = tr("ChatGPT plan", "Plan ChatGPT")
            self.identity.setText(f"{self.account_label} · {plan}" if self.account_label else plan)
            self.identity.setToolTip(duration_label(self.connection.minutes))

        def change_duration(self):
            self.connection.touch()
            accepted, minutes = choose_duration(self, load_duration())
            if not accepted:
                return
            try:
                save_duration(minutes)
            except OSError:
                self.status.setText(tr("Could not save the connection preference.",
                                       "No se pudo guardar la preferencia de conexión."))
                return
            self.duration_action.setEnabled(False)
            self.duration_setting.setEnabled(False)
            pending = self.duration_results = Queue(1)

            def configure():
                try:
                    binding.siwc_fixture.configure_connection(minutes)
                except (ValueError, OSError):
                    pending.put_nowait((minutes, False))
                else:
                    pending.put_nowait((minutes, True))

            Thread(target=configure, daemon=True).start()

        def eventFilter(self, watched, event):
            if (watched is owner.question and self.isVisible() and event.spontaneous()
                    and event.type() in (QEvent.Type.KeyPress, QEvent.Type.MouseButtonPress, QEvent.Type.InputMethod)):
                self.connection.touch()
            return super().eventFilter(watched, event)

        def check_connection(self):
            if self.duration_results is not None:
                try:
                    minutes, applied = self.duration_results.get_nowait()
                except Empty:
                    pass
                else:
                    self.duration_results = None
                    self.duration_action.setEnabled(True)
                    self.duration_setting.setEnabled(True)
                    self.duration_setting.setText(duration_label(minutes))
                    self.update_connection_label()
                    if not applied:
                        self.approval.setText(tr(
                            "The preference was saved. The current connection could not update its protected storage.",
                            "Se guardó la preferencia. La conexión actual no pudo actualizar su almacenamiento protegido.",
                        ))
                        self.update_sections()
                        if minutes is not None and not (self.fixture_logout_pending or self.fixture_logged_out):
                            self.request_account_close()
            if self.connection.idle_closed and not (self.fixture_logout_pending or self.fixture_logged_out):
                self.account_expired = True
                self.request_account_close()
            if self.logout_results is not None:
                try:
                    revoked = self.logout_results.get_nowait()
                except Empty:
                    return
                self.logout_results = None
                self.show_logout_result(revoked)
            if (self.close_window is not None and self.worker is None and self.duration_results is None
                    and not self.cleanup_failed):
                close, self.close_window = self.close_window, None
                QTimer.singleShot(0, close)

        def local_network_tool(self):
            if not self.network_tool_action.isEnabled():
                return
            dialog = QDialog(self)
            dialog.setObjectName("agent_local_network_tool_dialog")
            dialog.setWindowTitle("Local network tool")
            layout = QFormLayout(dialog)
            fields = {}
            for key, label in (("purpose", "Purpose"), ("executable", "Executable path"),
                               ("address", "Destination IP"), ("port", "TCP port")):
                fields[key] = QLineEdit(dialog, objectName=f"agent_network_{key}")
                layout.addRow(label, fields[key])
            arguments = QPlainTextEdit(dialog, objectName="agent_network_arguments")
            arguments.setMaximumHeight(95)
            layout.addRow("Arguments (one per line)", arguments)
            layout.addRow(self.label("This approval covers one destination and one run. Output stays in local Activity."))
            buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
            buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Authorize and run")
            buttons.accepted.connect(dialog.accept)
            buttons.rejected.connect(dialog.reject)
            layout.addRow(buttons)
            if dialog.exec() != QDialog.DialogCode.Accepted or not self._in_scope() or self.worker is not None:
                return
            if not self._review_scope_ready():
                return
            try:
                argv = [fields["executable"].text().strip(), *arguments.toPlainText().splitlines()]
                approval = binding.siwc_fixture.approve_local_network_tool(
                    argv, address=fields["address"].text().strip(), port=int(fields["port"].text()),
                    purpose=fields["purpose"].text(),
                )
            except (OSError, ValueError, ProtocolError):
                self.status.setText("The executable, project or destination could not be authorized.")
                return
            self.session_owner = owner.conversation.conversation_id
            self.editor_saves.clear()
            self.approval.clear()
            self.worker = _Worker(binding, local_network=True)
            self.active = True
            self.status.setText("Running authorized local network tool…")
            self.activity_toggle.setChecked(True)
            self.worker.requests.put_nowait(_NetworkToolRequest(approval))
            self._update_buttons()
            owner.update_secondary_actions()
            self.timer.start()

        def sign_out_fixture(self):
            if self.fixture_logged_out or self.fixture_logout_pending:
                return
            live = binding.siwc_fixture.installed_pilot
            if self.connection is not None:
                confirmed = confirm_account_sign_out(
                    self, tr("Sign out of ChatGPT?", "¿Cerrar sesión de ChatGPT?"),
                    tr("Stop this agent and clear its local session credentials.",
                       "Detiene este agente y elimina sus credenciales locales de sesión."),
                )
            else:
                confirmed = QMessageBox.question(
                    self, "Sign out of ChatGPT?" if live else "Sign out of simulated account?",
                    "Stop this agent and clear its local session credentials.",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
                    QMessageBox.StandardButton.Cancel,
                ) == QMessageBox.StandardButton.Yes
            if confirmed:
                self.request_account_close()

        def request_account_close(self):
            if self.connection is not None:
                self.connection.disconnect()
            binding.siwc_fixture.revoke()
            self.fixture_consent.setChecked(False)
            self.fixture_consent.setEnabled(False)
            self.fixture_logout_pending = True
            if self.connection is not None:
                self.update_connection_label()
            if self.worker is not None:
                self.disconnect()
            else:
                self.finish_fixture_logout()

        def finish_fixture_logout(self):
            def sign_out():
                try:
                    return binding.siwc_fixture.sign_out()
                except (ValueError, OSError):
                    return None

            if self.connection is not None:
                pending = self.logout_results = Queue(1)
                Thread(target=lambda: pending.put_nowait(sign_out()), daemon=True).start()
                self.status.setText(tr("Disconnecting ChatGPT…", "Desconectando ChatGPT…"))
                self._update_buttons()
                return
            self.show_logout_result(sign_out())

        def show_logout_result(self, revoked):
            self.fixture_logout_pending = False
            cleanup = self.connection_text("Agent cleanup failed.", "Falló la limpieza del agente.")
            self.fixture_logged_out = True
            self.sign_out_action.setEnabled(False)
            if self.connection is not None:
                self.update_connection_label()
            signed_out = (self.connection_text("Account signed out.", "Se cerró la sesión de la cuenta.")
                          if binding.siwc_fixture.installed_pilot else "Simulated account signed out.")
            if self.account_expired:
                signed_out = tr("ChatGPT disconnected after inactivity.", "ChatGPT se desconectó por inactividad.")
            if revoked is None:
                signed_out = tr("Codex stopped. The saved connection could not be cleared.",
                                "Codex se detuvo. No se pudo eliminar la conexión guardada.")
            elif not revoked:
                signed_out = tr("ChatGPT disconnected locally. Provider revocation could not be confirmed.",
                                "ChatGPT se desconectó en este equipo. El proveedor no confirmó la revocación.")
            self.status.setText(f"{cleanup} {signed_out}" if self.cleanup_failed else signed_out)
            self._update_buttons()

        def populate_conversations(self):
            self.switch_conversation.clear()
            selector = owner.session_selector
            for index in range(selector.count()):
                action = self.switch_conversation.addAction(
                    selector.itemText(index),
                    lambda checked=False, row=index: self.change_conversation(partial(owner.switch_session, row)))
                action.setCheckable(True)
                action.setChecked(index == selector.currentIndex())
                action.setEnabled(index != selector.currentIndex())

        def change_conversation(self, change):
            previous = owner.conversation.conversation_id
            change()
            if owner.conversation.conversation_id != previous:
                owner.navigate(owner.tabs.indexOf(self))
            else:
                self.status.setText(owner.status.text())

        def show_session_details(self):
            access = "Direct editing" if binding.direct_workspace else "Workspace tools"
            owns = self._owns_context()
            thread = self.thread_id if owns and self.worker is not None else None
            dialog = QMessageBox(self)
            dialog.setWindowTitle("Codex session details")
            dialog.setTextFormat(Qt.TextFormat.PlainText)
            configured = self.model.currentData() if self.model is not None else binding.model_label
            if binding.native_session:
                selected_model, selected_effort = self.native_selection
                configured = (f"{selected_model} · {selected_effort or 'keep thread effort'}" if selected_model
                              else "Keep thread settings")
            route = ("Codex-managed" if binding.native_managed else "PyxCybSim SIWC"
                     if binding.siwc_fixture is not None else binding.backend_label)
            lines = [f"Conversation: {owner.conversation.title}", f"Connection route: {route}",
                     "Thread connected" if thread else "No connected thread",
                     f"Model for next instruction: {configured or 'Unavailable'}"]
            inference_owner, inference = self.last_turn_inference
            if not owns or inference_owner != owner.conversation.conversation_id:
                inference = {}
            if thread:
                lines.append(f"Session model: {self.backend_model or 'Unconfirmed'}")
            elif session_model := inference.get("session_model"):
                lines.append(f"Last reported session model: {session_model}")
            if requested := inference.get("configured_model"):
                lines.append(f"Last requested model: {requested}")
            reroute = self.rerouted_model if thread else inference.get("reported_reroute")
            if reroute:
                lines.append(f"Backend reroute: {reroute}")
            lines.append(f"Last verified inference model: {inference.get('effective_inference_model') or 'Unconfirmed'}")
            dialog.setText("\n".join(lines))
            details = [f"Authorized workspace: {binding.grant.root}", binding.backend_label, access,
                       f"Thread: {thread or 'Unavailable'}", "Diff and Undo scope:",
                       *(str(path) for path in binding.paths)]
            dialog.setDetailedText("\n".join(details))
            dialog.exec()

        def update_sections(self):
            owns = self.session_owner is None or self._owns_context()
            self.output.setVisible(owns)
            self.activity.setVisible(owns and self.activity_toggle.isChecked())
            self.approval.setVisible(owns and bool(self.approval.text()))
            self.review.setVisible(bool(self.revisions or self.incomplete))
            label = "Changes in selected paths" if binding.native_session else "Changed files"
            self.review_toggle.setText(f"{label} ({len(self.revisions)})")
            self.review_toggle.setAccessibleName(self.review_toggle.text())
            self.review_toggle.setEnabled(owns and bool(self.revisions))
            expanded = owns and self.review_toggle.isChecked() and bool(self.revisions)
            self.review_details.setVisible(expanded)
            self.layout().setStretchFactor(self.review, 2 if expanded else 0)
            self.dismiss_button.setVisible(bool(self.revisions or self.incomplete))
            for toggle in (self.review_toggle, self.activity_toggle):
                toggle.setArrowType(Qt.ArrowType.DownArrow if toggle.isChecked() else Qt.ArrowType.RightArrow)

        def _retention_key(self):
            try:
                if self._in_scope():
                    return binding.retention_key()
            except (OSError, ProtocolError, ValueError):
                return None
            return None

        @staticmethod
        def _stored_reference(key):
            if key is None:
                return None
            try:
                settings = retained_settings(key)
                thread_id = settings.value("thread", "", type=str)
                if thread_id:
                    return thread_id, settings.value("conversation", "", type=str)
            except (OSError, StateError):
                return None

        def _reserve_retained_thread(self, key):
            try:
                path = retained_path(key, "lock")
                path.parent.mkdir(parents=True, exist_ok=True)
                lock = QLockFile(str(path))
                lock.setStaleLockTime(0)
                if not lock.tryLock(0):
                    return False
            except (OSError, StateError):
                return False
            self.retention_lock = lock
            return True

        def _update_buttons(self):
            busy = owner.secondary_busy()
            assistant_pending = not self.active and busy
            self.assistant_pending.setVisible(assistant_pending)
            self.run_button.setEnabled(not (self.active or self.native_loading or self.native_auth_pending
                                            or binding.native_rehearsal or self.revisions
                                            or self.incomplete or self.cleanup_failed
                                            or self.disconnecting or assistant_pending or self.fixture_logged_out
                                            or self.fixture_logout_pending
                                            or self.connection is not None and
                                            (not self.connection.available or binding.siwc_fixture.d1_turn_spent)
                                            or self.model is not None and self.model.currentIndex() < 0)
                                       and self._in_scope())
            if self.native_status_action is not None:
                self.native_status_action.setEnabled(not (self.active or self.native_loading or self.native_auth_pending
                                                          or self.disconnecting
                                                          or self.cleanup_failed or busy) and self._in_scope())
                for action in self.native_account_actions:
                    action.setEnabled(self.native_status_action.isEnabled())
            cancelling = self.worker is not None and self.worker.cancelled.is_set()
            if self.native_auth_pending:
                cancel_label = tr("Cancel account operation", "Cancelar la operación de cuenta")
                cancel_tooltip = tr("Cancel the Codex account operation", "Cancela la operación de la cuenta de Codex")
            else:
                cancel_label, cancel_tooltip = "Interrupt", "Interrupt the active Codex turn"
            if self.cancel_button.text() != cancel_label:
                self.cancel_button.setText(cancel_label)
                self.cancel_button.setAccessibleName(cancel_label)
                self.cancel_button.setToolTip(cancel_tooltip)
            self.cancel_button.setEnabled((self.active or self.native_auth_pending)
                                          and not (self.disconnecting or self.deleting or cancelling))
            self.cancel_button.setVisible((self.active or self.native_auth_pending) and not self.deleting)
            row = self.files.currentRow()
            self.restore_button.setEnabled(self._owns_context() and not self.active and 0 <= row < len(self.revisions)
                                           and str(self.revisions[row].path) not in self.conflicts
                                           and binding.grant.writable)
            self.dismiss_button.setEnabled(not (self.active or self.disconnecting)
                                           and bool(self.revisions or self.incomplete))
            project_allowed = self.connection is not None and self.fixture_consent.isChecked()
            self.disconnect_action.setEnabled((self.worker is not None or project_allowed) and not self.disconnecting)
            if self.network_tool_action is not None:
                self.network_tool_action.setEnabled(self.worker is None and not busy and not self.active
                                                    and not (self.cleanup_failed or self.revisions or self.incomplete)
                                                    and self._in_scope())
            self.new_conversation.setEnabled(not busy)
            self.switch_conversation.setEnabled(not busy and owner.session_selector.count() > 1)
            key = self._retention_key()
            reference = self._stored_reference(key)
            owns_reference = reference is None or reference[1] == owner.conversation.conversation_id
            self.retain_thread.setEnabled(self.worker is None and key is not None and owns_reference)
            can_manage = (self.worker is None and not self.cleanup_failed
                          and not (self.revisions or self.incomplete) and reference is not None)
            self.delete_thread.setEnabled(can_manage)
            self.forget_thread.setEnabled(can_manage)
            self.attach_thread.setEnabled(can_manage and not owns_reference)

        def _owns_context(self):
            return (self.session_owner == owner.conversation.conversation_id and self._in_scope())

        def _update_turn_indicator(self):
            state = self.resting_turn_status
            visible_context = self._in_scope() if self.session_owner is None else self._owns_context()
            if not visible_context or self.fixture_logged_out:
                state = "disconnected"
            elif self.active and not self.deleting and not self.worker.local_network:
                state = self.worker.turn_status
                if state is None or state == "running":
                    if self.disconnecting or self.worker.cancelled.is_set():
                        state = "interrupting"
                    elif ((self.native_approval is not None and not self.native_approval[0].reply.done())
                          or (self.post_dialog is not None and not self.post_dialog[0].decision.done())):
                        state = "approval"
                    else:
                        state = state or "preparing"
            self.turn_indicator.show_state(state)

        def sync_context(self):
            project = owner.project.text()
            title = owner.conversation.title
            if binding.siwc_fixture is not None and self.consent_conversation != owner.conversation.conversation_id:
                self.consent_conversation = owner.conversation.conversation_id
                binding.siwc_fixture.revoke()
                self.fixture_consent.setChecked(False)
            self.project.setText(f"{Path(project).name if project else 'No project'} · {title}")
            self.project.setToolTip(f"Project: {project or 'No project'}\nConversation: {title}")
            key = self._retention_key()
            current = key, owner.conversation.conversation_id
            if current != self.displayed_retention_key:
                self.displayed_retention_key = current
                reference = self._stored_reference(key)
                self.retain_thread.setChecked(reference is not None and reference[1] == current[1])
            visible = self.session_owner is None or self._owns_context()
            if not visible and self.usage_button is not None:
                self.usage_button.clear_usage()
            if not visible and self.worker is not None:
                self.disconnect()
            if not visible:
                self.status.setText("Agent activity belongs to its original conversation. "
                                    "Return there to review it or dismiss the retained review.")
            elif not self._in_scope():
                self.status.setText("Select the authorized project before running Codex.")
            elif self.status.text() == "Select the authorized project before running Codex.":
                self.status.setText("Ready")
            self._update_turn_indicator()
            self.update_sections()
            self._update_buttons()

        def _in_scope(self):
            try:
                return _same_project(window, owner, binding.grant)
            except (OSError, ProtocolError, TypeError, ValueError):
                return False

        def _review_scope_ready(self):
            if binding.native_session:
                return True
            try:
                for relative in binding.paths:
                    path = review_path(binding.grant.directory(), relative)
                    if any(widget.property("document_dirty") for widget, _ in _editors(window, path)):
                        self.status.setText(f"Save or close the unsaved editor before running: {relative}")
                        return False
            except (OSError, ProtocolError, ValueError):
                self.status.setText("The review scope changed.")
                return False
            return True

        def run(self):
            request = owner.question.toPlainText()
            if (self.active or self.native_loading or self.native_auth_pending or binding.native_rehearsal
                    or self.revisions or self.incomplete or self.disconnecting
                    or self.cleanup_failed
                    or (self.worker is not None and not self._owns_context())
                    or owner.secondary_busy() or self.fixture_logged_out or self.fixture_logout_pending
                    or not self._in_scope() or not request.strip()):
                self.status.setText("Open the bound project and enter a draft when the Assistant is idle.")
                return
            if not self._review_scope_ready():
                return
            if self.connection is not None and (binding.siwc_fixture.d1_turn_spent or not self.connection.touch()):
                self._update_buttons()
                return
            payload = request
            if binding.native_session:
                payload = _NativeTurnRequest(request, *self.native_selection)
            if binding.siwc_fixture is not None:
                try:
                    payload = binding.siwc_fixture.instruction(owner.conversation.conversation_id,
                        request, self.model.currentData(), self.effort.currentData())
                except ProtocolError:
                    self.fixture_consent.setChecked(False)
                    self.status.setText("Review and allow this turn in the Session menu.")
                    return
            if not self._start_worker():
                return
            self.active = True
            self.editor_saves.clear()
            self.approval.clear()
            self.worker.reply_text.reset()
            self.worker.turn_status = None
            self.worker.cancelled.clear()
            self.rerouted_model = None
            self.last_turn_inference = None, {}
            self._update_buttons()
            owner.update_secondary_actions()
            if self.output.document().characterCount() > 256 * 1024:
                self.output.setPlainText(self.output.toPlainText()[-256 * 1024:])
            separator = "" if self.output.document().isEmpty() else "\n"
            self.output.appendPlainText(f"{separator}You\n{request[:4096]}")
            self.reply_position = self.output.document().characterCount() - 1
            self.status.setText("")
            self._update_turn_indicator()
            self.worker.requests.put_nowait(payload)
            self.timer.start(25)

        def _start_worker(self):
            if self.worker is None:
                key = self._retention_key()
                retain = key is not None and self.retain_thread.isChecked()
                if retain and not self._reserve_retained_thread(key):
                    self.status.setText("The retained thread is busy or its local state is unavailable.")
                    return False
                reference = self._stored_reference(key) if retain else None
                if reference is not None and reference[1] != owner.conversation.conversation_id:
                    self._release_retention()
                    self.retain_thread.setChecked(False)
                    self.status.setText("Choose whether to use the retained thread in this conversation first.")
                    return False
                if not self._owns_context():
                    self.output.clear()
                    self.activity.clear()
                    self.last_turn_inference = None, {}
                    self.resting_turn_status = "ready"
                self.session_owner = owner.conversation.conversation_id
                self.session_retention_key = key if retain else None
                remember = partial(remember_thread, key, self.session_owner) if retain else None
                self.worker = _Worker(binding, remember_thread=remember,
                                      resume_id=reference[0] if reference else None)
            return self._owns_context()

        def inspect_native(self):
            if self.native_status_action is None or not self.native_status_action.isEnabled():
                return
            probe_only = self.worker is None
            if not self._start_worker():
                return
            self.native_loading = True
            self.native_probe_only = probe_only
            self.worker.cancelled.clear()
            self.worker.requests.put_nowait(_READ_NATIVE_CONNECTION)
            self._update_buttons()
            self.timer.start(25)

        def refresh_usage(self):
            if (self.usage_button is None or self.disconnecting or self.native_auth_pending
                    or not self._in_scope() or not self._start_worker()):
                return
            self.worker.usage_refresh.set()
            if not self.timer.isActive():
                self.timer.start(25)

        def choose_retry_policy(self):
            from PySide6.QtWidgets import QInputDialog
            from ..services.codex_connection import load_managed_retries, retry_policy_label, save_managed_retries

            policies = ("native", "finite")
            labels = [retry_policy_label(policy) for policy in policies]
            selected, ok = QInputDialog.getItem(
                self, "Codex retries for new windows",
                "Built-in OpenAI in Codex 0.167.1 supports native defaults or finite retries. "
                "It cannot disable all retries. This window keeps its current policy.",
                labels, policies.index(load_managed_retries()), False)
            if ok:
                try:
                    save_managed_retries(policies[labels.index(selected)])
                except OSError:
                    QMessageBox.warning(self, "Codex retries", "Could not save this preference.")

        def confirm_native_sign_out(self):
            if confirm_account_sign_out(
                self, tr("Sign out of Codex?", "¿Cerrar sesión de Codex?"),
                tr("Codex will sign out of the current profile. Sign in again to use that account.",
                   "Codex cerrará la sesión del perfil actual. Vuelve a iniciarla para usar esa cuenta."),
            ):
                self.change_native_account(_SIGN_OUT_NATIVE)

        def change_native_account(self, request):
            if not self.native_account_actions or not self.native_account_actions[0].isEnabled():
                return
            if not self._start_worker():
                return
            self.native_auth_pending = True
            self.native_auth_outcome = None
            if self.usage_button is not None:
                self.usage_button.clear_usage()
            self.worker.cancelled.clear()
            self.worker.requests.put_nowait(request)
            self.status.setText(tr("Signing in with Codex…", "Iniciando sesión con Codex…")
                                if request is _SIGN_IN_NATIVE else
                                tr("Signing out of Codex…", "Cerrando sesión de Codex…"))
            self._update_buttons()
            self.timer.start(25)

        def cancel(self):
            if self.native_auth_pending and self.worker is not None:
                self.worker.cancelled.set()
                self.status.setText(tr("Cancelling Codex account operation…",
                                       "Cancelando la operación de la cuenta de Codex…"))
                self._update_buttons()
                return
            if self.active and not self.deleting:
                if self.connection is not None:
                    self.connection.touch()
                self.worker._d1_diagnostic("d1-cancel-requested", from_ui="cancel")
                self.worker.cancelled.set()
                if self.worker.local_network:
                    binding.siwc_fixture.revoke_local_network_tool()
                self.status.setText("Interruption requested" if self.worker.local_network else "")
                self._update_turn_indicator()
                self._update_buttons()

        def editor_save_review_path(self, path):
            if not self.active and not self.revisions:
                return None
            try:
                relative = Path(path).resolve().relative_to(binding.grant.directory())
            except (OSError, ProtocolError, ValueError):
                return None
            return relative if relative in binding.paths else None

        def note_editor_save(self, path):
            """Record a Source save after its independent publication has succeeded."""
            relative = self.editor_save_review_path(path)
            if relative is not None:
                self.editor_saves.add(relative)
                self.conflicts.add(str(relative))
                self.show_change(self.files.currentRow())

        def shutdown(self):
            if binding.siwc_fixture is not None:
                binding.siwc_fixture.revoke()
            if self.worker is not None:
                self.worker.close()

        def disconnect(self):
            if binding.siwc_fixture is not None:
                binding.siwc_fixture.revoke()
                self.fixture_consent.setChecked(False)
            if self.worker is not None and not self.disconnecting:
                self.disconnecting = True
                if self.usage_button is not None:
                    self.usage_button.mark_previous()
                self.worker._d1_diagnostic("d1-cancel-requested", from_ui="disconnect")
                self.worker.close()
                self.status.setText(self.connection_text("Disconnecting agent…", "Desconectando el agente…"))
                if not self.active and self._owns_context():
                    self.resting_turn_status = "disconnected"
                self._update_turn_indicator()
                self.timer.start()
            self._update_buttons()

        def delete_retained(self):
            confirmed = self._confirm_retained_action(self.delete_thread, "Delete agent thread",
                "Delete the saved Codex conversation and its retained child threads?")
            if confirmed is None:
                return
            key, reference = confirmed
            if not self._owns_context():
                self.output.clear()
            self.session_owner = owner.conversation.conversation_id
            self.session_retention_key = key
            self.worker = _Worker(binding, resume_id=reference[0])
            self.active = self.deleting = True
            self.status.setText("Deleting retained thread…")
            self.worker.requests.put_nowait(_DELETE_RETAINED_THREAD)
            self._update_buttons()
            owner.update_secondary_actions()
            self.timer.start()

        def forget_retained(self):
            confirmed = self._confirm_retained_action(self.forget_thread, "Forget local thread reference",
                "Remove this Workbench reference? The saved conversation may still exist in Codex.")
            if confirmed is None:
                return
            key, _ = confirmed
            try:
                self.status.setText("Local thread reference removed." if self._forget_reference(key)
                                    else "The local thread reference could not be cleared.")
            finally:
                self._release_retention()
                self._update_buttons()

        def attach_retained(self):
            current = owner.conversation.conversation_id
            confirmed = self._confirm_retained_action(self.attach_thread, "Use retained agent thread",
                "Continue the saved Codex thread for this project in the current Assistant conversation?")
            if confirmed is None:
                return
            key, _ = confirmed
            try:
                settings = retained_settings(key)
                settings.setValue("conversation", current)
                settings.sync()
                if settings.status() != QSettings.Status.NoError:
                    self.status.setText("The thread association could not be saved.")
                    return
                self.retain_thread.setChecked(True)
                self.status.setText("The next agent task will resume the retained Codex thread.")
            except (OSError, StateError):
                self.status.setText("The thread association could not be saved.")
            finally:
                self._release_retention()
                self._update_buttons()

        def _confirm_retained_action(self, control, title, message):
            key = self._retention_key()
            reference = self._stored_reference(key)
            current = owner.conversation.conversation_id
            if not control.isEnabled() or reference is None:
                return None
            if QMessageBox.question(self, title, message,
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
                    QMessageBox.StandardButton.Cancel) != QMessageBox.StandardButton.Yes:
                return None
            if not control.isEnabled() or key != self._retention_key() or current != owner.conversation.conversation_id:
                return None
            if not self._reserve_retained_thread(key):
                self.status.setText("The retained thread is busy or its local state is unavailable.")
                return None
            if reference != self._stored_reference(key):
                self._release_retention()
                self.status.setText("The retained thread reference changed.")
                return None
            return key, reference

        def _release_retention(self):
            self.retention_lock.unlock()
            self.retention_lock = None

        def _forget_reference(self, key):
            try:
                settings = retained_settings(key)
                settings.remove("thread")
                settings.remove("conversation")
                settings.sync()
                if settings.status() != QSettings.Status.NoError:
                    return False
            except (OSError, StateError):
                return False
            if key == self._retention_key():
                self.retain_thread.setChecked(False)
            return True

        def defer_window_close(self, close):
            if self.worker is None:
                if self.logout_results is not None or self.duration_results is not None:
                    self.close_window = close
                    return True
                return False
            self.close_window = close
            self.disconnect()
            return True

        def poll(self):
            self.poll_post_review()
            if self.usage_button is not None:
                try:
                    observation = self.worker.usage_updates.get_nowait()
                except Empty:
                    pass
                else:
                    if self._owns_context() and not (self.native_auth_pending or self.disconnecting):
                        self.usage_button.show_usage(observation)
            if self.native_auth_pending:
                self.poll_native_account()
            if self.native_loading:
                try:
                    status = self.worker.native_status.get_nowait()
                except Empty:
                    pass
                else:
                    worker = self.worker
                    if not self.disconnecting and self._owns_context() and not worker.closed.is_set():
                        self.timer.stop()
                        options = {"managed": True} if binding.native_managed else {}
                        selection = choose_native_model(self, status, self.native_selection, binding.model_label, **options)
                        if self.worker is not worker:
                            return
                        if selection is not None and self._owns_context() and not self.disconnecting:
                            self.native_selection = selection
                        self.timer.start()
                    self.native_loading = False
                    if self.native_probe_only and not (self.usage_button is not None and status.account is not None
                                                       and status.account.managed_available):
                        self.disconnect()
                    self.native_probe_only = False
                    self._update_buttons()
            if self.native_approval is not None and self.native_approval[0].reply.done():
                self.native_approval[1].done(0)
            if self.native_approval is None:
                try:
                    approval = self.worker.approvals.get_nowait()
                except Empty:
                    pass
                else:
                    self.show_native_approval(approval)
            self.poll_scientific_results()
            self._show_reply_text()
            for _ in range(64):
                try:
                    kind, text = self.worker.control.get_nowait()
                except Empty:
                    try:
                        kind, text = self.worker.progress.get_nowait()
                    except Empty:
                        break
                if kind == "thread":
                    self.thread_id = text
                elif kind == "session_model":
                    self.backend_model = text
                elif kind == "reroute":
                    self.rerouted_model = text
                elif kind == "progress":
                    if self.active and not (self.worker.cancelled.is_set() or self.disconnecting):
                        self.status.setText(text)
                elif kind in ("log", "error", "scope_error"):
                    self.activity.appendPlainText(text)
                    if kind in ("error", "scope_error") and self._owns_context():
                        self.approval.setText(text)
                elif kind == "approval":
                    self.activity.appendPlainText(text)
                    self.approval.setText(text)
            if self.worker.control_failed.is_set() and self._owns_context():
                self.approval.setText("Agent event limit reached.")
            self._update_turn_indicator()
            self.update_sections()
            closed = self.worker.closed.is_set()
            try:
                result = self.worker.result.get_nowait()
            except Empty:
                result = None
            if not self.worker.control.empty():
                if result is not None:
                    self.worker.result.put_nowait(result)
                return
            if result is not None:
                self._show_reply_text()
                self._receive_result(result)
            if closed:
                local_network = self.worker.local_network
                self.cleanup_failed = self.worker.cleanup_failed
                if self.active and not (self.deleting or local_network):
                    self.resting_turn_status = "agent_failed"
                if self.retention_lock is not None and not self.cleanup_failed:
                    self._release_retention()
                self.worker = None
                self.thread_id = None
                self.backend_model = self.rerouted_model = None
                self.active = self.disconnecting = False
                self.native_loading = self.native_probe_only = False
                self.native_auth_pending = False
                self.timer.stop()
                if self.usage_button is not None:
                    self.usage_button.mark_previous()

                if self.cleanup_failed:
                    self.status.setText(self.connection_text("Agent cleanup failed.", "Falló la limpieza del agente."))
                elif self.incomplete and self._owns_context():
                    self.status.setText(self.connection_text("Agent disconnected. Review incomplete: ",
                                                             "Agente desconectado. Revisión incompleta: ")
                                        + ", ".join(path.as_posix() for path in self.incomplete))
                elif self.native_auth_outcome is not None:
                    self.status.setText(account_outcome_text(self.native_auth_outcome))
                    if self._owns_context() and self.native_auth_outcome in ("available", "signed out"):
                        self.resting_turn_status = "ready" if self.native_auth_outcome == "available" else "disconnected"
                    if self.usage_button is not None:
                        self.usage_button.clear_usage()
                        if self.native_auth_outcome == "available":
                            QTimer.singleShot(0, self.refresh_usage)
                    self.native_auth_outcome = None
                elif not (self.deleting or local_network or getattr(binding.siwc_fixture, "ordinary_pilot", None)):
                    self.status.setText(self.connection_text("Agent disconnected.", "Agente desconectado."))
                self.deleting = False
                if self.fixture_logout_pending:
                    self.finish_fixture_logout()
                if self.close_window is not None and self.logout_results is None and self.duration_results is None:
                    close, self.close_window = self.close_window, None
                    if not self.cleanup_failed:
                        QTimer.singleShot(0, close)
                self.sync_context()
                owner.update_secondary_actions()
            elif (not self.active and not (self.native_loading or self.native_auth_pending or self.disconnecting
                                           or self.deleting or self.worker.local_network
                                           or self.worker.closing.is_set())
                  and getattr(binding.siwc_fixture, "ordinary_pilot", None) is None):
                # Reusable agents can stay idle. A D1 worker always exits after
                # its result, so keep polling until its cleanup is visible.
                if self.usage_button is not None:
                    if self.timer.interval() != 250:
                        self.timer.setInterval(250)
                else:
                    self.timer.stop()

        def poll_native_account(self):
            from PySide6.QtCore import QUrl
            from PySide6.QtGui import QDesktopServices

            try:
                url = self.worker.native_browser.get_nowait()
            except Empty:
                pass
            else:
                if (not self.disconnecting and not self.worker.cancelled.is_set()
                        and not QDesktopServices.openUrl(QUrl(url))):
                    self.worker.cancelled.set()
            try:
                self.native_auth_outcome = self.worker.native_account_result.get_nowait()
            except Empty:
                return
            self.native_auth_pending = False
            if self.native_auth_outcome in ("signed out", "available"):
                self.native_selection = (None, None)

        def show_native_approval(self, request):
            if request.reply.done():
                return
            worker = self.worker
            if worker.cancelled.is_set() or not self._owns_context():
                worker.cancelled.set()
                return
            box = QMessageBox(self)
            box.setObjectName("codex_native_approval")
            box.setWindowTitle("Codex approval")
            box.setTextFormat(Qt.TextFormat.PlainText)
            title = {
                "item/commandExecution/requestApproval": "Run a command?",
                "item/fileChange/requestApproval": "Change project files?",
                "item/permissions/requestApproval": "Grant additional permissions?",
            }.get(request.method, request.method.split("/")[1])
            box.setText(title)
            details = {key: request.details[key] for key in (
                "kind", "reason", "command", "cwd", "grantRoot", "permissions", "networkApprovalContext",
                "additionalPermissions", "proposedExecpolicyAmendment", "proposedNetworkPolicyAmendments",
                "changes")
                if request.details.get(key) is not None}
            box.setDetailedText(json.dumps(details, ensure_ascii=False, indent=2))
            summary = [str(details[key]) for key in ("command", "cwd", "reason", "grantRoot") if key in details]
            if request.method == "item/fileChange/requestApproval" and "changes" not in details:
                summary.append("Codex has not supplied a patch preview for this request.")
            box.setInformativeText("\n".join(summary))
            choices = {}
            for label, decision in request.choices:
                negative = decision.get("decision") in ("decline", "cancel") or decision.get("permissions") == {}
                role = QMessageBox.ButtonRole.RejectRole if negative else QMessageBox.ButtonRole.ActionRole
                button = box.addButton(label, role)
                choices[button] = decision
                button.setAutoDefault(False)
                if negative:
                    box.setEscapeButton(button)
                    box.setDefaultButton(button)
                    button.setFocus()

            def finished(_result):
                self.native_approval = None
                choice = choices.get(box.clickedButton())
                if (choice is None or self.worker is not worker or worker.cancelled.is_set()
                        or not self._owns_context()):
                    choice = next((value for value in choices.values()
                                   if value.get("decision") in ("cancel", "decline")
                                   or value.get("permissions") == {}), None)
                if choice is None:
                    if self.worker is worker and not request.reply.done():
                        worker.cancelled.set()
                else:
                    try:
                        request.reply.set_result(choice)
                    except InvalidStateError:
                        pass
                box.deleteLater()

            self.native_approval = request, box
            self._update_turn_indicator()
            box.finished.connect(finished)
            box.show()

        def _show_reply_text(self):
            text = self.worker.reply_text.snapshot()
            if text is not None:
                cursor = self.output.textCursor()
                cursor.setPosition(self.reply_position)
                cursor.movePosition(QTextCursor.MoveOperation.End, QTextCursor.MoveMode.KeepAnchor)
                cursor.insertText(text)
                self.output.setTextCursor(cursor)
                self.output.ensureCursorVisible()

        def poll_scientific_results(self):
            if binding.native_science:
                from .experiment_workspace import _show_bind_result, _show_execution_result

                while True:
                    entry = self.worker.pending_native_science
                    if entry is None:
                        try:
                            entry = self.worker.native_science_results.get_nowait()
                        except Empty:
                            return
                    self.worker.pending_native_science = None
                    call, reply, operation, result = entry
                    if reply.cancelled() or not self.active or self.disconnecting:
                        continue
                    if self.worker.cancelled.is_set() and not reply.done():
                        continue
                    if not reply.done() or self.worker.native_science_turn is None:
                        self.worker.pending_native_science = entry
                        return
                    if self._owns_context() and self.worker.native_science_turn == (call.thread_id, call.turn_id):
                        workspace = window._experiment_workspace_widget
                        if operation == "bind":
                            workspace.setProperty("last_bind_lower_ok", result.ok)
                            _show_bind_result(workspace, result)
                        else:
                            _show_execution_result(workspace, result)
            if getattr(binding.siwc_fixture, "ordinary_pilot", None) is None:
                return
            from .experiment_workspace import _show_bind_result, _show_execution_result

            while True:
                try:
                    consent, operation, result = self.worker.science_results.get_nowait()
                except Empty:
                    return
                if (not self.active or not self._owns_context() or self.disconnecting
                        or self.worker.cancelled.is_set()):
                    continue
                try:
                    binding.siwc_fixture.check(consent)
                except (OSError, ProtocolError):
                    continue
                workspace = window._experiment_workspace_widget
                workspace.setProperty("last_isolated_terminal", "succeeded" if result.ok else "failed")
                if operation == "bind":
                    workspace.setProperty("last_bind_lower_ok", result.ok)
                    _show_bind_result(workspace, result)
                else:
                    _show_execution_result(workspace, result)

        def poll_post_review(self):
            pilot = getattr(binding.siwc_fixture, "ordinary_pilot", None)
            if pilot is None:
                return
            eligible = (self.worker is not None and self.active and self._owns_context() and not self.disconnecting
                        and not self.worker.cancelled.is_set())
            if self.post_dialog is not None:
                proposal, dialog = self.post_dialog
                if not eligible or proposal.decision.done():
                    dialog.reject()
                return
            try:
                proposal = pilot.reviews.get_nowait()
            except Empty:
                return
            if not eligible or proposal.decision.done():
                proposal.resolve(False)
                return
            if proposal.kind == "readme":
                dialog = readme_review(self, proposal)
            else:
                dialog = QDialog(self)
                dialog.setObjectName("codex_d1_post_review")
                dialog.setWindowTitle("Review D1 Responses POST")
                dialog.resize(940, 620)
                layout = QVBoxLayout(dialog)
                layout.addWidget(self.label(
                    f"SHA-256 {proposal.digest}\nApprove only if every field and tool result falls within the consented scope."
                ))
                tabs = QTabWidget(dialog)
                raw_tab = "Exact UTF-8 body"
                if proposal.redacted_reasoning:
                    layout.addWidget(self.label(tr(
                        "The preview hides the encrypted reasoning covered by project consent. "
                        "The SHA-256 identifies the exact request.",
                        "La vista oculta el razonamiento cifrado cubierto por el consentimiento del proyecto. "
                        "El SHA-256 identifica la petición exacta.",
                    )))
                    raw_tab = tr("Redacted UTF-8 preview", "Vista UTF-8 censurada")
                for name, body in (("Content", json.dumps(json.loads(proposal.text), ensure_ascii=False, indent=2)),
                                   (raw_tab, proposal.text)):
                    view = QPlainTextEdit(readOnly=True)
                    view.setPlainText(body)
                    tabs.addTab(view, name)
                layout.addWidget(tabs)
                buttons = QDialogButtonBox(dialog)
                approve = buttons.addButton("Authorize this POST", QDialogButtonBox.ButtonRole.AcceptRole)
                stop = buttons.addButton("Stop turn", QDialogButtonBox.ButtonRole.RejectRole)
                approve.setAutoDefault(False)
                stop.setDefault(True)
                buttons.accepted.connect(dialog.accept)
                buttons.rejected.connect(dialog.reject)
                layout.addWidget(buttons)

            def finished(result):
                self.post_dialog = None
                if result == QDialog.DialogCode.Accepted:
                    self.connection.touch()
                proposal.resolve(result == QDialog.DialogCode.Accepted and self.worker is not None
                                 and self.active and self._owns_context()
                                 and not self.disconnecting and not self.worker.cancelled.is_set())
                dialog.deleteLater()

            self.post_dialog = proposal, dialog
            dialog.finished.connect(finished)
            dialog.open()

        def _receive_result(self, result):
            was_turn = self.active and not (self.deleting or self.worker.local_network)
            self.active = False
            if was_turn:
                if result.status == "cancelled":
                    self.resting_turn_status = "disconnected" if self.disconnecting else "ready"
                else:
                    self.resting_turn_status = result.status
                self._update_turn_indicator()
            if getattr(binding.siwc_fixture, "ordinary_pilot", None) is not None:
                binding.siwc_fixture.d1_diagnostic("d1-ui-turn-result", status=result.status,
                                                  changed_files=len(result.changes))
            if result.status == "retained_thread_deleted":
                self.status.setText("Retained agent thread deleted." if self._forget_reference(self.session_retention_key)
                                    else "Retained agent thread deleted. The local reference could not be cleared.")
                return
            if self.deleting:
                self.status.setText("Codex did not confirm deletion. The local reference was kept.")
                return
            conflicts = []
            in_scope = self._owns_context()
            if result.changes and in_scope:
                try:
                    conflicts = _synchronize(window, binding.grant, result.changes)
                except (OSError, RuntimeError):
                    conflicts = ["project refresh"]
            self.revisions.extend(result.changes)
            self.incomplete = result.incomplete
            self.conflicts = set(conflicts)
            self.conflicts.update(str(change.path) for change in result.changes if change.path in self.editor_saves)
            if binding.verify_edit_evidence:
                self.conflicts.update(str(change.path) for change in result.changes
                                      if change.path not in result.edit_evidence)
            for change in result.changes:
                self.files.addItem(str(change.path))
            if result.changes:
                self.files.setCurrentRow(len(self.revisions) - 1)
                self.review_toggle.setChecked(True)
            suffix = "" if not conflicts else " / Preserved editor or disk conflict: " + ", ".join(conflicts)
            count = len(result.changes)
            summary = f"{result.status} · {count} verified changes" if self.incomplete else (
                f"{result.status} · {count} changed {'file' if count == 1 else 'files'}")
            if binding.native_session:
                summary = (f"{result.status} · {count} changes in selected review paths" if binding.paths else
                           f"{result.status} · File review not configured")
            if self.incomplete:
                summary += " / Review incomplete: " + ", ".join(path.as_posix() for path in self.incomplete)
            self.status.setText(summary + suffix if in_scope else "Agent activity belongs to its original conversation.")
            if in_scope:
                if was_turn:
                    self.last_turn_inference = self.session_owner, result.inference or {}
                owner.add_card("Workspace agent", (("Local turn receipt", json.dumps({
                    "status": result.status,
                    "thread_id": result.thread_id,
                    "turn_id": result.turn_id,
                    "changed_paths": [change.path.as_posix() for change in result.changes],
                    "editor_conflicts": conflicts,
                    "review_only_paths": sorted(self.conflicts),
                    "unverified_paths": [path.as_posix() for path in self.incomplete],
                    "inference": result.inference,
                }, indent=2)),))
            self._update_buttons()
            owner.update_secondary_actions()

        def show_change(self, index):
            blocked = False
            if 0 <= index < len(self.revisions):
                change = self.revisions[index]
                message = change.diff or "Content changed. A textual diff is unavailable."
                blocked = str(change.path) in self.conflicts
                self.diff.setPlainText(message)
            else:
                self.diff.clear()
            self.undo_warning.setVisible(blocked)
            self._update_buttons()

        def show_undo_warning(self):
            QMessageBox.warning(self, "Review only",
                "Automatic Undo is unavailable. The revision or attribution could not be verified. "
                "Another editor or process may have changed the file, or recovery metadata may be incomplete. "
                "Undo could overwrite a concurrent edit. The current file is preserved.")

        def dismiss(self):
            if not (self.active or self.disconnecting):
                if not self._owns_context():
                    self.session_owner = None
                    self.resting_turn_status = "ready"
                    self.output.clear()
                    self.activity.clear()
                    self.approval.clear()
                self.revisions.clear()
                self.incomplete = ()
                self.conflicts.clear()
                self.files.clear()
                self.show_change(-1)
                self.sync_context()
                self.status.setText("Review dismissed.")

        def undo(self):
            row = self.files.currentRow()
            if self.active or not 0 <= row < len(self.revisions) or not self._owns_context():
                return
            change = self.revisions[row]
            if str(change.path) in self.conflicts:
                return
            try:
                path = review_path(binding.grant.directory(), change.path)
                if any(widget.property("document_dirty") for widget, _ in _editors(window, path)):
                    self.status.setText("Save or close the unsaved editor before undo.")
                    return
                backup = restore_change(binding.grant, change, require_plain=binding.verify_edit_evidence)
            except (RecoveryConflict, RevisionConflict) as exc:
                self.conflicts.add(str(change.path))
                self.show_change(row)
                if isinstance(exc, RecoveryConflict):
                    names = ", ".join(path.name for path in (exc.backup, exc.staging) if path is not None)
                    self.status.setText(f"Restore conflicted. Recovery files: {names}")
                else:
                    self.status.setText("Undo unavailable. The file revision changed.")
                return
            except (OSError, ProtocolError, ValueError):
                self.status.setText("Undo unavailable. The file revision or access changed.")
                return
            self.revisions.pop(row)
            self.files.takeItem(row)
            self.show_change(self.files.currentRow())
            self.update_sections()
            try:
                conflicts = _synchronize(
                    window, binding.grant, [FileChange(change.path, change.after, change.before, None)],
                )
            except (OSError, RuntimeError):
                conflicts = ["project refresh"]
            suffix = "" if not conflicts else " / Review the preserved editor."
            self.status.setText(f"Restored {change.path}." + suffix
                                + ("" if backup is None else f" Recovery file: {backup.name}"))
            owner.add_card("Workspace agent", (("Local recovery receipt", json.dumps({
                "path": change.path.as_posix(),
                "status": "restored",
                "editor_conflicts": conflicts,
                "retained_backup": None if backup is None else backup.name,
            }, indent=2)),))

    page = AgentPage()
    owner.tabs.addTab(page, "Workspace agent")
    page.destroyed.connect(lambda: page.shutdown())
    return page
