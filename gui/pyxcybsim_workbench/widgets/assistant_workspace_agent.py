"""An optional workspace agent page hosted by the existing Assistant."""

from __future__ import annotations

import json
from collections.abc import Callable
from contextlib import ExitStack
from dataclasses import dataclass
from functools import partial
from hashlib import sha256
from pathlib import Path
from queue import Empty, Full, Queue
from re import fullmatch
from threading import Event, Thread

from core.llm._codex_frames import ProtocolError
from core.llm._codex_workspace import FileChange, WorkspaceReview, review_path
from core.llm.codex_agent import WorkspaceGrant
from core.llm.contracts import Intent
from core.llm.prompts import PromptCatalog
from core.llm.state import StateError, StateLocations

from ..services.agent_workspace_changes import RecoveryConflict, read_pinned_revision, restore_change
from .assistant_authoring import _editor_text, _editors
from .source_editor import reload_clean_text_source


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


@dataclass(frozen=True)
class TurnResult:
    status: str
    changes: tuple[FileChange, ...]
    thread_id: str | None
    turn_id: str | None
    incomplete: tuple[Path, ...] = ()
    edit_evidence: frozenset[Path] = frozenset()


class _Worker:
    """Keep the protocol controller in one worker and reuse its thread across turns."""

    def __init__(self, binding, *, remember_thread=None, resume_id=None):
        self.binding = binding
        self.remember_thread = remember_thread
        self.resume_id = resume_id
        self.progress = Queue(maxsize=128)
        self.result = Queue(maxsize=1)
        self.requests = Queue(maxsize=1)
        self.closing = Event()
        self.closed = Event()
        self.cleanup_failed = False
        self.cancelled = Event()
        Thread(target=self._run, name="workbench-workspace-agent", daemon=True).start()

    def _progress(self, line):
        try:
            self.progress.put_nowait(line[:4096])
        except Full:
            pass

    def _event(self, notice):
        params = notice.params or {}
        if notice.method == "item/agentMessage/delta":
            self._progress(params["delta"])
        elif notice.method in {"item/started", "item/completed"} and isinstance(params.get("item"), dict):
            kind = params["item"].get("type")
            self._progress(f'{notice.method}: {kind}')
        elif notice.method in {"item/commandExecution/outputDelta", "item/fileChange/outputDelta"}:
            delta = params.get("delta")
            if isinstance(delta, str):
                self._progress(delta)

    def close(self):
        self.cancelled.set()
        self.closing.set()

    def _run(self):
        try:
            self._serve()
        except Exception:
            self.cleanup_failed = True
        finally:
            self.closed.set()

    def _serve(self):
        with ExitStack() as connection:
            session = thread_id = None
            while not self.closing.is_set():
                try:
                    request = self.requests.get(timeout=0.1)
                except Empty:
                    continue
                status, changes = "cancelled", ()
                edit_evidence = frozenset()
                turn_id, incomplete = None, ()
                receipt_thread = thread_id
                deleting = request is _DELETE_RETAINED_THREAD
                if not self.cancelled.is_set():
                    review = None
                    try:
                        if not deleting:
                            reader = partial(read_pinned_revision, grant=self.binding.grant,
                                             inspect_undo_metadata=self.binding.verify_edit_evidence)
                            review = WorkspaceReview(self.binding.grant, self.binding.paths, reader=reader)
                        if session is None:
                            session = connection.enter_context(self.binding.open_session(
                                self.binding.grant, lambda notice: self._progress(f"Approval declined: {notice.method}"),
                            ))
                        if deleting:
                            if self.closing.is_set():
                                self.result.put_nowait(TurnResult("cancelled", (), None, None))
                                return
                            session.delete_retained_thread(self.resume_id)
                            self.result.put_nowait(TurnResult("retained_thread_deleted", (), None, None))
                            return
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
                        if not self.cancelled.is_set() and not self.closing.is_set():
                            turn_id = session.start_turn(request)
                            for event in session.turn_events(cancellation=self.cancelled):
                                self._event(event)
                                params = event.params or {}
                                item = params.get("item")
                                if (self.binding.verify_edit_evidence and event.method == "item/completed"
                                        and isinstance(item, dict) and item.get("type") == "fileChange"):
                                    review.record_patch(item)
                                if event.method == "turn/completed":
                                    status = event.params["turn"]["status"]
                    except Exception as error:
                        detail = str(error) if isinstance(error, ProtocolError) else ""
                        if not fullmatch(r"[a-zA-Z0-9_-]{1,80}", detail):
                            detail = type(error).__name__
                        self._progress(f"Agent failed ({detail}).")
                        status = "agent_failed"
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
                self.result.put_nowait(TurnResult(status, changes, receipt_thread, turn_id, incomplete, edit_evidence))
                if deleting:
                    return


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
                if (widget.property("document_dirty") or buffer is None or saved is None or change.before is None
                        or buffer.toPlainText() != _editor_text(change.before.decode("utf-8"))):
                    conflicts.append(str(change.path))
                    continue
                reload_clean_text_source(widget, buffer, saved.decode("utf-8"), reason="workspace agent change")
        except (OSError, UnicodeError, ValueError):
            conflicts.append(str(change.path))
    return conflicts


def install_workspace_agent(owner, window, binding):
    from PySide6.QtCore import QLockFile, QSettings, Qt, QTimer
    from PySide6.QtWidgets import (
        QCheckBox, QHBoxLayout, QLabel, QListWidget, QMessageBox, QPlainTextEdit, QPushButton, QVBoxLayout, QWidget,
    )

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
            self.close_window = None
            layout = QVBoxLayout(self)
            access = "Direct editing in the authorized workspace. " if binding.direct_workspace else ""
            scope = QLabel(f"{binding.grant.root}\n{access}Diff and Undo scope: " + ", ".join(map(str, binding.paths)))
            scope.setTextFormat(Qt.TextFormat.PlainText)
            scope.setWordWrap(True)
            layout.addWidget(scope)
            self.status = QLabel(binding.backend_label)
            self.status.setTextFormat(Qt.TextFormat.PlainText)
            self.status.setWordWrap(True)
            layout.addWidget(self.status)
            buttons = QHBoxLayout()
            layout.addLayout(buttons)
            self.run_button = QPushButton("Run conversation draft")
            self.cancel_button = QPushButton("Cancel agent")
            self.restore_button = QPushButton("Undo selected change")
            self.dismiss_button = QPushButton("Dismiss review")
            self.disconnect_button = QPushButton("Disconnect agent")
            self.retain_thread = QCheckBox("Retain the agent thread in Codex")
            self.retain_thread.setToolTip("Keep one server-owned thread for this project and execution profile.")
            self.delete_thread = QPushButton("Delete retained thread…")
            self.forget_thread = QPushButton("Forget local reference…")
            self.attach_thread = QPushButton("Use retained thread here…")
            for button in (self.run_button, self.cancel_button, self.restore_button, self.dismiss_button, self.disconnect_button):
                button.setAutoDefault(False)
                buttons.addWidget(button)
            if binding.retention_scope is not None:
                retention = QHBoxLayout()
                retention.addWidget(self.retain_thread)
                retention.addWidget(self.attach_thread)
                retention.addWidget(self.delete_thread)
                retention.addWidget(self.forget_thread)
                layout.addLayout(retention)
                self.retain_thread.toggled.connect(self._update_buttons)
                self.delete_thread.clicked.connect(self.delete_retained)
                self.forget_thread.clicked.connect(self.forget_retained)
                self.attach_thread.clicked.connect(self.attach_retained)
            else:
                self.retain_thread.hide()
                self.delete_thread.hide()
                self.forget_thread.hide()
                self.attach_thread.hide()
            self.output = QPlainTextEdit(readOnly=True)
            self.output.document().setMaximumBlockCount(256)
            self.output.setAccessibleName("Agent activity")
            self.files = QListWidget()
            self.files.setAccessibleName("Agent changed files")
            self.diff = QPlainTextEdit(readOnly=True)
            self.diff.setAccessibleName("Actual file diff")
            for control in (self.output, self.files, self.diff):
                layout.addWidget(control)
            self.timer = QTimer(self, interval=25)
            self.timer.timeout.connect(self.poll)
            self.run_button.clicked.connect(self.run)
            self.cancel_button.clicked.connect(self.cancel)
            self.restore_button.clicked.connect(self.undo)
            self.dismiss_button.clicked.connect(self.dismiss)
            self.disconnect_button.clicked.connect(self.disconnect)
            self.files.currentRowChanged.connect(self.show_change)
            self.sync_context()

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
            self.run_button.setEnabled(not (self.active or self.revisions or self.incomplete or self.cleanup_failed
                                            or self.disconnecting) and self._in_scope())
            self.cancel_button.setEnabled(self.active and not (self.disconnecting or self.deleting))
            row = self.files.currentRow()
            self.restore_button.setEnabled(self._owns_context() and not self.active and 0 <= row < len(self.revisions)
                                           and str(self.revisions[row].path) not in self.conflicts
                                           and binding.grant.writable)
            self.dismiss_button.setEnabled(not (self.active or self.disconnecting)
                                           and bool(self.revisions or self.incomplete))
            self.disconnect_button.setEnabled(self.worker is not None and not self.disconnecting)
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

        def sync_context(self):
            key = self._retention_key()
            current = key, owner.conversation.conversation_id
            if current != self.displayed_retention_key:
                self.displayed_retention_key = current
                reference = self._stored_reference(key)
                self.retain_thread.setChecked(reference is not None and reference[1] == current[1])
            visible = self.session_owner is None or self._owns_context()
            for control in (self.output, self.files, self.diff):
                control.setVisible(visible)
            if not visible and self.worker is not None:
                self.disconnect()
            if not visible:
                self.status.setText("Agent activity belongs to its original conversation. "
                                    "Return there to review it or dismiss the retained review.")
            self._update_buttons()

        def _in_scope(self):
            try:
                return _same_project(window, owner, binding.grant)
            except (OSError, ProtocolError, TypeError, ValueError):
                return False

        def run(self):
            request = owner.question.toPlainText()
            if (self.active or self.revisions or self.incomplete or self.disconnecting or self.cleanup_failed
                    or (self.worker is not None and not self._owns_context())
                    or owner.secondary_busy() or not self._in_scope() or not request.strip()):
                self.status.setText("Open the bound project and enter a draft when the Assistant is idle.")
                return
            try:
                for relative in binding.paths:
                    path = review_path(binding.grant.directory(), relative)
                    if any(widget.property("document_dirty") for widget, _ in _editors(window, path)):
                        self.status.setText(f"Save or close the unsaved editor before running: {relative}")
                        return
            except (OSError, ProtocolError, ValueError):
                self.status.setText("The review scope changed.")
                return
            if self.worker is None:
                key = self._retention_key()
                retain = key is not None and self.retain_thread.isChecked()
                if retain and not self._reserve_retained_thread(key):
                    self.status.setText("The retained thread is busy or its local state is unavailable.")
                    return
                reference = self._stored_reference(key) if retain else None
                if reference is not None and reference[1] != owner.conversation.conversation_id:
                    self._release_retention()
                    self.retain_thread.setChecked(False)
                    self.status.setText("Choose whether to use the retained thread in this conversation first.")
                    return
                if not self._owns_context():
                    self.output.clear()
                self.session_owner = owner.conversation.conversation_id
                self.session_retention_key = key if retain else None
                remember = partial(remember_thread, key, self.session_owner) if retain else None
                self.worker = _Worker(binding, remember_thread=remember,
                                      resume_id=reference[0] if reference else None)
            self.active = True
            self.editor_saves.clear()
            self._update_buttons()
            owner.update_secondary_actions()
            self.output.appendPlainText(request[:4096])
            self.status.setText("Agent running")
            self.worker.cancelled.clear()
            self.worker.requests.put_nowait(request)
            self.timer.start()

        def cancel(self):
            if self.active and not self.deleting:
                self.worker.cancelled.set()
                self.status.setText("Cancellation requested")

        def note_editor_save(self, path):
            if not self.active and not self.revisions:
                return
            try:
                relative = Path(path).resolve().relative_to(binding.grant.directory())
            except (OSError, ProtocolError, ValueError):
                return
            if relative in binding.paths:
                self.editor_saves.add(relative)
                self.conflicts.add(str(relative))
                self.show_change(self.files.currentRow())

        def shutdown(self):
            if self.worker is not None:
                self.worker.close()

        def disconnect(self):
            if self.worker is not None and not self.disconnecting:
                self.disconnecting = True
                self.worker.close()
                self.status.setText("Disconnecting agent…")
                self._update_buttons()
                self.timer.start()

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
                return False
            self.close_window = close
            self.disconnect()
            return True

        def poll(self):
            while True:
                try:
                    self.output.appendPlainText(self.worker.progress.get_nowait())
                except Empty:
                    break
            try:
                result = self.worker.result.get_nowait()
            except Empty:
                result = None
            if result is not None:
                self._receive_result(result)
            if self.worker.closed.is_set():
                try:
                    final_result = self.worker.result.get_nowait()
                except Empty:
                    pass
                else:
                    self._receive_result(final_result)
                self.cleanup_failed = self.worker.cleanup_failed
                if self.retention_lock is not None and not self.cleanup_failed:
                    self._release_retention()
                self.worker = None
                self.active = self.disconnecting = False
                self.timer.stop()
                if self.cleanup_failed:
                    self.status.setText("Agent cleanup failed.")
                elif self.incomplete and self._owns_context():
                    self.status.setText("Agent disconnected. Review incomplete: "
                                        + ", ".join(path.as_posix() for path in self.incomplete))
                elif not self.deleting:
                    self.status.setText("Agent disconnected.")
                self.deleting = False
                if self.close_window is not None:
                    close, self.close_window = self.close_window, None
                    if not self.cleanup_failed:
                        QTimer.singleShot(0, close)
                self.sync_context()
                owner.update_secondary_actions()
            elif not self.active and not (self.disconnecting or self.deleting):
                self.timer.stop()

        def _receive_result(self, result):
            self.active = False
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
            suffix = "" if not conflicts else " / Preserved editor or disk conflict: " + ", ".join(conflicts)
            summary = f"{result.status} · {len(result.changes)} verified changes" if self.incomplete else (
                f"{result.status} · {len(result.changes)} changed files")
            if self.incomplete:
                summary += " / Review incomplete: " + ", ".join(path.as_posix() for path in self.incomplete)
            self.status.setText(summary + suffix if in_scope else "Agent activity belongs to its original conversation.")
            if in_scope:
                owner.add_card("Workspace agent", (("Local turn receipt", json.dumps({
                    "status": result.status,
                    "thread_id": result.thread_id,
                    "turn_id": result.turn_id,
                    "changed_paths": [change.path.as_posix() for change in result.changes],
                    "editor_conflicts": conflicts,
                    "review_only_paths": sorted(self.conflicts),
                    "unverified_paths": [path.as_posix() for path in self.incomplete],
                }, indent=2)),))
            self._update_buttons()
            owner.update_secondary_actions()

        def show_change(self, index):
            if 0 <= index < len(self.revisions):
                change = self.revisions[index]
                message = change.diff or "Content changed. A textual diff is unavailable."
                if str(change.path) in self.conflicts:
                    message = "Review only. Undo could overwrite another edit or restore incomplete metadata.\n\n" + message
                self.diff.setPlainText(message)
            else:
                self.diff.clear()
            self._update_buttons()

        def dismiss(self):
            if not (self.active or self.disconnecting):
                if not self._owns_context():
                    self.session_owner = None
                    self.output.clear()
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
            except RecoveryConflict as exc:
                names = ", ".join(path.name for path in (exc.backup, exc.staging) if path is not None)
                self.status.setText(f"Restore conflicted. Recovery files: {names}")
                return
            except (OSError, ProtocolError, ValueError):
                self.status.setText("Undo unavailable. The file revision or access changed.")
                return
            self.revisions.pop(row)
            self.files.takeItem(row)
            self.show_change(self.files.currentRow())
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
    index = owner.tabs.addTab(page, "Workspace agent")
    owner.more_menu.addAction("Workspace agent…", lambda: owner.navigate(index))
    page.destroyed.connect(lambda: page.shutdown())
    return page
