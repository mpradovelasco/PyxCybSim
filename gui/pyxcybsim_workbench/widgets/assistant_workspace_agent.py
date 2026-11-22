"""An optional workspace agent page hosted by the existing Assistant."""

from __future__ import annotations

import json
from collections.abc import Callable
from contextlib import ExitStack
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from queue import Empty, Full, Queue
from threading import Event, Thread

from core.llm._codex_frames import ProtocolError
from core.llm._codex_workspace import FileChange, WorkspaceReview, review_path
from core.llm.codex_agent import WorkspaceGrant
from core.llm.contracts import Intent
from core.llm.prompts import PromptCatalog

from ..services.agent_workspace_changes import RecoveryConflict, read_pinned_revision, restore_change
from .assistant_authoring import _editor_text, _editors
from .source_editor import reload_clean_text_source


@dataclass(frozen=True)
class WorkspaceAgentBinding:
    grant: WorkspaceGrant
    paths: tuple[Path, ...]
    open_session: Callable
    prompt_families: tuple[str, ...] = ()


@dataclass(frozen=True)
class TurnResult:
    status: str
    changes: tuple[FileChange, ...]
    thread_id: str | None
    turn_id: str | None
    incomplete: tuple[Path, ...] = ()


class _Worker:
    """Keep the protocol controller in one worker and reuse its thread across turns."""

    def __init__(self, binding):
        self.binding = binding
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
                turn_id, incomplete = None, ()
                receipt_thread = thread_id
                if not self.cancelled.is_set():
                    review = None
                    try:
                        reader = partial(read_pinned_revision, grant=self.binding.grant)
                        review = WorkspaceReview(self.binding.grant, self.binding.paths, reader=reader)
                        if session is None:
                            session = connection.enter_context(self.binding.open_session(
                                self.binding.grant, lambda notice: self._progress(f"Approval declined: {notice.method}"),
                            ))
                            thread_id = session.start_thread(instructions=_instructions(self.binding.prompt_families))
                            receipt_thread = thread_id
                        if not self.cancelled.is_set():
                            turn_id = session.start_turn(request)
                            for event in session.turn_events(cancellation=self.cancelled):
                                self._event(event)
                                if event.method == "turn/completed":
                                    status = event.params["turn"]["status"]
                    except Exception:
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
                        except (OSError, ProtocolError, ValueError):
                            incomplete = review.paths
                self.result.put_nowait(TurnResult(status, changes, receipt_thread, turn_id, incomplete))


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
    from PySide6.QtCore import Qt, QTimer
    from PySide6.QtWidgets import (
        QHBoxLayout, QLabel, QListWidget, QPlainTextEdit, QPushButton, QVBoxLayout, QWidget,
    )

    class AgentPage(QWidget):
        def __init__(self):
            super().__init__(owner)
            self.setObjectName("assistant_workspace_agent")
            self.worker = None
            self.active = False
            self.revisions = []
            self.incomplete = ()
            self.conflicts = set()
            self.session_owner = None
            self.disconnecting = False
            self.cleanup_failed = False
            self.close_window = None
            layout = QVBoxLayout(self)
            scope = QLabel(f"{binding.grant.root}\nReviewed files: " + ", ".join(map(str, binding.paths)))
            scope.setTextFormat(Qt.TextFormat.PlainText)
            scope.setWordWrap(True)
            layout.addWidget(scope)
            self.status = QLabel("Offline workspace agent")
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
            for button in (self.run_button, self.cancel_button, self.restore_button, self.dismiss_button, self.disconnect_button):
                button.setAutoDefault(False)
                buttons.addWidget(button)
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
            self._update_buttons()

        def _update_buttons(self):
            self.run_button.setEnabled(not (self.active or self.revisions or self.incomplete or self.cleanup_failed
                                            or self.disconnecting) and self._in_scope())
            self.cancel_button.setEnabled(self.active and not self.disconnecting)
            row = self.files.currentRow()
            self.restore_button.setEnabled(self._owns_context() and not self.active and 0 <= row < len(self.revisions)
                                           and str(self.revisions[row].path) not in self.conflicts
                                           and binding.grant.writable)
            self.dismiss_button.setEnabled(not (self.active or self.disconnecting)
                                           and bool(self.revisions or self.incomplete))
            self.disconnect_button.setEnabled(self.worker is not None and not self.disconnecting)

        def _owns_context(self):
            return (self.session_owner == owner.conversation.conversation_id and self._in_scope())

        def sync_context(self):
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
                if not self._owns_context():
                    self.output.clear()
                self.session_owner = owner.conversation.conversation_id
                self.worker = _Worker(binding)
            self.active = True
            self._update_buttons()
            owner.update_secondary_actions()
            self.output.appendPlainText(request[:4096])
            self.status.setText("Agent running")
            self.worker.cancelled.clear()
            self.worker.requests.put_nowait(request)
            self.timer.start()

        def cancel(self):
            if self.active:
                self.worker.cancelled.set()
                self.status.setText("Cancellation requested")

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
                self.worker = None
                self.active = self.disconnecting = False
                self.timer.stop()
                if self.cleanup_failed:
                    self.status.setText("Agent cleanup failed.")
                elif self.incomplete and self._owns_context():
                    self.status.setText("Agent disconnected. Review incomplete: "
                                        + ", ".join(path.as_posix() for path in self.incomplete))
                else:
                    self.status.setText("Agent disconnected.")
                if self.close_window is not None:
                    close, self.close_window = self.close_window, None
                    if not self.cleanup_failed:
                        QTimer.singleShot(0, close)
                self.sync_context()
                owner.update_secondary_actions()
            elif not self.active and not self.disconnecting:
                self.timer.stop()

        def _receive_result(self, result):
            self.active = False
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
                    "unverified_paths": [path.as_posix() for path in self.incomplete],
                }, indent=2)),))
            self._update_buttons()
            owner.update_secondary_actions()

        def show_change(self, index):
            if index >= 0:
                self.diff.setPlainText(self.revisions[index].diff or "Content changed. A textual diff is unavailable.")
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
            if self.active or row < 0 or not self._owns_context():
                return
            change = self.revisions[row]
            if str(change.path) in self.conflicts:
                return
            try:
                path = review_path(binding.grant.directory(), change.path)
                if any(widget.property("document_dirty") for widget, _ in _editors(window, path)):
                    self.status.setText("Save or close the unsaved editor before undo.")
                    return
                backup = restore_change(binding.grant, change)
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
