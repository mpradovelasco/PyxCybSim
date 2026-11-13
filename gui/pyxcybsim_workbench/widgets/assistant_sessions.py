"""Bounded RAM sessions projected through one existing Assistant surface.

The session keeps its own compaction and generation consent owners and Scientific Memory owner.
Prepared requests, per-operation authorization, workers and Qt documents expire.
"""
from dataclasses import fields, is_dataclass
from pathlib import Path
from sys import getsizeof

MAX_SESSIONS = 8
MAX_RESIDENT_BYTES = 32 * 1024 * 1024

PRIVATE_FIELDS = (
    "conversation", "_history_writes", "_history_selection", "_attachments", "_scientific_results",
    "_attachment_rejections", "_recoverable_draft", "_saving_result",
    "_history_error_operation", "_memory_owner", "_memory_required",
    "_memory_excluded", "_memory_optional", "_bound_selection", "_last_context_view",
    "_capacity_declarations",
    "_compactions", "_compaction_selection",
    "_continuity_summary", "_continuity_consent", "_continuity_recovery",
    "_continuity_failed", "_continuity_automatic", "_continuity_budget", "_continuity_text_bytes", "_continuity_state",
    "_last_continuity_diagnostic",
    "_generation_consent",
    "_output_override", "_ownership_target",
)
TEXT_CONTROLS = ("question", "context", "custom", "sources", "result")
LINE_CONTROLS = ("target", "windows", "document_prefix", "query_prefix", "document_task", "query_task")
COMBO_CONTROLS = ("intent", "family", "profile", "persona", "mode", "effort", "selection_envelope", "output_mode", "compaction_level")


def resident_bytes(values):
    """Count reachable retained data once, including expanded provenance tuples."""
    seen = set()

    def size(value):
        if id(value) in seen:
            return 0
        seen.add(id(value))
        total = getsizeof(value)
        if isinstance(value, dict):
            total += sum(size(k) + size(v) for k, v in value.items())
        elif isinstance(value, (tuple, list, set, frozenset)):
            total += sum(size(v) for v in value)
        elif is_dataclass(value) and not isinstance(value, type):
            total += sum(size(getattr(value, f.name)) for f in fields(value))
        elif hasattr(value, "snapshot"):
            total += size(value.snapshot())
        elif hasattr(value, "committed"):
            total += size(value.committed)
        return total

    return size(values)


class ConversationSessions:
    """UI mixin; one coordinator, explicit cancel before switching busy work."""

    def session_snapshot(self):
        return dict(private={key: getattr(self, key) for key in PRIVATE_FIELDS},
            text={key: getattr(self, key).toPlainText() for key in TEXT_CONTROLS},
            line={key: getattr(self, key).text() for key in LINE_CONTROLS},
            combo={key: getattr(self, key).currentText() for key in COMBO_CONTROLS},
            flags={key: getattr(self, key).isChecked() for key in ("rag", "user_owned", "include_previous_action")},
            output=self.output.value(), output_preset=self.output_preset.currentIndex(),
            dimension=self.dimension.value(), model=self.selected_model_id(),
            sources=self.sources_page.session_snapshot() if hasattr(self, "sources_page") else None,
            research_attribution={turn.identity: turn.research_attribution
                                  for turn in self.session.model.turns if turn.research_attribution},
            audit=tuple(self._audit_records), status=self.status.text(), notice=self.notice.text())

    def session_transition_allowed(self, *, adding=False):
        if not self.local_action_allowed():
            return False
        if adding and len(self._sessions) >= MAX_SESSIONS:
            self.status.setText(f"The {MAX_SESSIONS}-conversation limit is reached. Close a conversation first.")
            return False
        others = [v for key, v in self._sessions.items() if key != self.conversation.conversation_id and v]
        if resident_bytes((*others, self.session_snapshot())) > MAX_RESIDENT_BYTES:
            self.status.setText("The 32 MiB session residence limit is reached. Save or close a conversation before switching. Current work is preserved.")
            return False
        return True

    def refresh_session_selector(self):
        from PySide6.QtCore import QSignalBlocker, Qt
        # Callers may restore an explicit Conversation DTO before projecting it.
        self._sessions = {k: v for k, v in self._sessions.items()
                          if v is not None or k == self.conversation.conversation_id}
        self._sessions.setdefault(self.conversation.conversation_id, None)
        self._session_history_owner.publish((self.conversation, *(v["private"]["conversation"]
            for v in self._sessions.values() if v)))
        with QSignalBlocker(self.session_selector):
            self.session_selector.clear()
            for ordinal, (key, snapshot) in enumerate(self._sessions.items(), 1):
                record = self.conversation if key == self.conversation.conversation_id else snapshot["private"]["conversation"]
                writes = self._history_writes if key == self.conversation.conversation_id else snapshot["private"]["_history_writes"]
                label = f"{ordinal}. " + ("unsaved" if writes.committed != record else "saved") + f" · {record.title}"
                self.session_selector.addItem(label, key)
                for role in (Qt.ItemDataRole.ToolTipRole, Qt.ItemDataRole.AccessibleTextRole):
                    self.session_selector.setItemData(self.session_selector.count() - 1,
                        label + "\nProject: " + (record.project or "No project"), role)
            self.session_selector.setCurrentIndex(self.session_selector.findData(self.conversation.conversation_id))
        self.conversations_label.setText(f"&Conversations ({len(self._sessions)})")
        self.session_selector.setAccessibleName(f"Switch conversation; {len(self._sessions)} active; {self.session_selector.currentText()}")
        self.session_selector.setToolTip(self.session_selector.currentText() + "\n"
            + ("Finish or Cancel the pending operation before switching.\n" if self.secondary_busy() else "")
            + f"Project: {self.conversation.project or 'No project'}\n"
            "Up to 8 conversations / 32 MiB. Unsaved work lasts until closed or the Assistant exits.")

    def clear_session(self, checked=False, *, confirmed=False):
        # New preserves the former session; confirmation belongs to Close only.
        if not self.session_transition_allowed(adding=True):
            return False
        self._sessions[self.conversation.conversation_id] = self.session_snapshot()
        self._reset_active_session(confirmed=True)
        self._sessions[self.conversation.conversation_id] = None
        self.refresh_session_selector()
        return True

    def switch_session(self, index):
        from PySide6.QtCore import QSignalBlocker
        key = self.session_selector.itemData(index)
        if not key or key == self.conversation.conversation_id:
            return
        if not getattr(self, "_closing_session", False) and not self.session_transition_allowed():
            self.refresh_session_selector()
            return
        snapshot = self._sessions[key]
        self._sessions[self.conversation.conversation_id] = self.session_snapshot()
        self._reset_active_session(confirmed=True)
        record = snapshot["private"]["conversation"]
        with QSignalBlocker(self.project):
            self.project.setText(record.project or "")
        self.project_edit.setText(record.project or "")
        self.project_label.setText(Path(record.project).name if record.project else "No project")
        for name, value in snapshot["private"].items():
            setattr(self, name, value)
        for category, setter in (("text", "setPlainText"), ("line", "setText"), ("combo", "setCurrentText"), ("flags", "setChecked")):
            for name, value in snapshot[category].items():
                control = getattr(self, name)
                with QSignalBlocker(control):
                    if category == "combo" and control.findText(value) < 0:
                        control.addItem(value)  # Missing configuration remains explicit, never another index's route.
                    getattr(control, setter)(value)
        # Presentation is independent of the numeric ceiling (Custom may equal a preset).
        with QSignalBlocker(self.output_preset):
            self.output_preset.setCurrentIndex(snapshot["output_preset"])
        with QSignalBlocker(self.output):
            self.output.setValue(snapshot["output"])
        if self._output_override:
            self.output_ceiling_changed(snapshot["output"])
        self.dimension.setValue(snapshot["dimension"])
        self.refresh_models()
        if snapshot["model"]:
            with QSignalBlocker(self.model):
                self.model.setEditText(snapshot["model"])
            self.refresh_capability_controls()
        if snapshot["sources"] is not None:
            self.sources_page.restore_session(snapshot["sources"])
        attribution = snapshot["research_attribution"]
        for turn in record.turns:
            self.session.append_turn(turn.turn_id, turn.role, turn.text,
                                     research_attribution=attribution.get(turn.turn_id, ""))
        for title, sections, workflow in snapshot["audit"]:
            self.add_card(title, sections, workflow=workflow)
        self.restore_draft_button.setVisible(bool(self._recoverable_draft))
        self.notice.setText(snapshot["notice"])
        self.notice.setVisible(bool(snapshot["notice"]))
        self._sessions[key] = None
        self._history_records = ()
        self.history_list.clear()
        self._history_page = 0
        self.update_memory_presentation()
        self.update_context_status()
        self.refresh_generation_permission()
        self.refresh_source_controls()
        self.refresh_ownership_control()
        self.refresh_session_selector()
        self.navigate(0)
        self.status.setText(snapshot["status"] + " · Session restored; prepare again before sending.")
        if self._context_rejection:
            self.refresh_attachment_rejections()

    def close_session(self, checked=False, *, confirmed=False):
        if not self.local_action_allowed() or (not confirmed and not self.confirm_replace()):
            return False
        key = self.conversation.conversation_id
        self._continuity_consent.revoke()
        self._generation_consent.revoke()
        del self._sessions[key]
        if self._sessions:
            # Close must remain possible even above the admission limit.
            replacement = next(iter(self._sessions))
            self._reset_active_session(confirmed=True)
            temporary = self.conversation.conversation_id
            self._sessions[temporary] = None
            self.refresh_session_selector()
            self._closing_session = True
            self.switch_session(self.session_selector.findData(replacement))
            self._closing_session = False
            self._sessions.pop(temporary, None)
        else:
            self._reset_active_session(confirmed=True)
            self._sessions[self.conversation.conversation_id] = None
        self.refresh_session_selector()
        return True
