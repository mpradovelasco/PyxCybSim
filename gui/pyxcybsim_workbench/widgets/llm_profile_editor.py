"""Ordinary-user profile forms. Opening and editing are strictly offline."""
from __future__ import annotations

from PySide6.QtCore import QEvent, Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from core.llm import contracts as c
from core.llm.profiles import API_ENDPOINTS

from ..services.llm_profile_service import ProfileDraft, RouteDraft


def diagnostic_message(exc):
    """Whitelist codes only; form values and raw exceptions never enter feedback."""
    messages = {
        "profile_configuration_changed": "Settings changed elsewhere. Reload, review the current values and retry. Nothing was overwritten.",
        "profile_in_use": "This profile is in use by the current request, user default or project. Select another profile there before deleting it.",
        "state_storage_unavailable_or_locked": "Settings are busy or inaccessible. Close the other operation or check access, then Reload and retry. Project restrictions remain in force.",
        "state_storage_unavailable": "Settings could not be saved. Check storage access, then Reload before retrying.",
        "profile_name_required": "Enter a profile name.",
        "profile_name_in_use_or_rename": "Choose a new name. Existing profiles keep their identity; use Duplicate to create a renamed copy.",
        "runtime_declaration_required": "Review each destination and confirm its local/no-forwarding or remote/TLS declaration.",
        "credential_reference_required": "Choose an existing environment variable or a Windows credential reference for the cloud provider.",
        "invalid_profile_parameters": "Use positive time limits, temperature 0–2 and top-p greater than 0 and at most 1.",
        "hybrid_requires_local_and_remote_operations": "HYBRID needs one local and one remote operation. Configure generation and embeddings independently.",
        "cloud_requires_remote_operations": "CLOUD requires remote destinations for all enabled operations.",
        "local_only": "LOCAL cannot contain a remote route, including fallback.",
        "remote_egress_disabled": "Enable remote permission for this profile. User and project permissions still restrict execution.",
        "no_active_route": "Enable generation or embeddings and enter an explicit model.",
        "capability_unsupported": "This provider does not support the selected operation. Choose a compatible provider.",
        "capability_unknown": "Support for this operation is unknown. Choose a route with a supported adapter contract.",
    }
    return messages.get(str(exc), "Configuration is invalid or unavailable. Check the explicit model, provider endpoint, operation, credential reference and supported parameters; then retry. Nothing was sent.")


class RouteEditor(QGroupBox):
    def __init__(self, title, parent=None):
        super().__init__(title, parent)
        form = QFormLayout(self)
        self.enabled = QCheckBox("Enable this operation")
        self.adapter = QComboBox()
        self.adapter.addItems(["local", "openai", "gemini", "groq"])
        self.locality = QComboBox()
        self.locality.addItems(["local", "remote"])
        self.model = QLineEdit()
        self.endpoint = QLineEdit()
        self.attested = QCheckBox("I reviewed this destination and its declaration below")
        self.explanation = QLabel("Local: trusted server on loopback/private IP with no cloud forwarding. "
            "Remote: HTTPS/TLS destination. These are your declarations, not verified model capabilities.")
        self.explanation.setWordWrap(True)
        self.store = QComboBox()
        self.store.addItems(["environment", "os_store", "approved_store"])
        self.credential = QLineEdit()
        self.credential.setPlaceholderText("Lookup name only; never paste a key here")
        for label, control in (("", self.enabled), ("Provider", self.adapter), ("Execution", self.locality),
                ("Model (explicit)", self.model), ("Endpoint", self.endpoint), ("Credential source", self.store),
                ("Credential reference", self.credential), ("", self.explanation), ("", self.attested)):
            form.addRow(label, control)
            if label:
                control.setAccessibleName(title + ": " + label)
        self.adapter.currentTextChanged.connect(self.provider_changed)

    def provider_changed(self, adapter):
        if adapter in API_ENDPOINTS:
            self.endpoint.setText(API_ENDPOINTS[adapter])
            self.locality.setCurrentText("remote")
        self.attested.setChecked(False)

    def load(self, draft):
        self.adapter.setCurrentText(draft.adapter)
        self.enabled.setChecked(draft.enabled)
        self.locality.setCurrentText(draft.locality)
        self.model.setText(draft.model)
        self.endpoint.setText(draft.endpoint)
        self.store.setCurrentText(draft.credential_store)
        self.credential.setText(draft.credential_name)
        self.attested.setChecked(draft.attested)

    def draft(self):
        return RouteDraft(self.enabled.isChecked(), self.adapter.currentText(), self.model.text(),
            self.endpoint.text(), self.locality.currentText(), self.attested.isChecked(),
            self.store.currentText(), self.credential.text())


class ProfileEditor(QDialog):
    changed = Signal()
    use_profile = Signal(str)

    def __init__(self, service, parent=None):
        super().__init__(parent)
        self.service = service
        self.original = None
        self.copy_from = None
        self._loaded = None
        self.setObjectName("llm_profile_editor")
        self.setWindowTitle("LLM profiles")
        self.setWindowModality(Qt.WindowModality.WindowModal)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        layout = QVBoxLayout(self)
        intro = QLabel("Configure generation and embeddings separately. Editing never contacts a provider. "
            "Save applies your changes; Cancel closes without saving the current form.")
        intro.setWordWrap(True)
        layout.addWidget(intro)
        self.profiles = QListWidget()
        self.profiles.setAccessibleName("Saved user profiles")
        self.profiles.setMaximumHeight(100)
        layout.addWidget(self.profiles)
        actions = QHBoxLayout()
        for label, slot in (("New", self.new), ("Duplicate", self.duplicate),
                ("Use profile", self.select), ("Delete…", self.delete), ("Reload", self.reload)):
            button = QPushButton(label)
            button.setAutoDefault(False)
            button.clicked.connect(slot)
            actions.addWidget(button)
        layout.addLayout(actions)
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs, 1)
        body = QWidget()
        form = QFormLayout(body)
        self.name = QLineEdit()
        self.kind = QComboBox()
        self.kind.addItems(["LOCAL", "CLOUD", "HYBRID"])
        self.remote = QCheckBox("Allow remote operations for this profile")
        self.user_remote = QCheckBox("Allow remote operations in user settings")
        self.persistent = QCheckBox("Allow retained payloads for this profile")
        self.fallback = QCheckBox("Keep this profile's existing explicit fallback routes")
        self.generation = RouteEditor("Generation")
        self.embedding = RouteEditor("Embeddings")
        self.custom_parameters = QCheckBox("Use profile defaults for sampling and time limits")
        self.temperature, self.top_p = QLineEdit(), QLineEdit()
        self.timeout, self.deadline = QLineEdit(), QLineEdit()
        self.temperature.setPlaceholderText("Default / unknown model support")
        self.top_p.setPlaceholderText("Default / unknown model support")
        for label, control in (("Name", self.name), ("Profile kind", self.kind), ("", self.generation),
                ("", self.embedding), ("", self.remote), ("", self.user_remote), ("", self.persistent),
                ("", self.fallback), ("", self.custom_parameters), ("Temperature", self.temperature),
                ("Top-p", self.top_p), ("Request timeout (seconds)", self.timeout),
                ("Total deadline (seconds)", self.deadline)):
            form.addRow(label, control)
            if label:
                control.setAccessibleName(label)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(body)
        self.tabs.addTab(scroll, "Profile")
        self.details = QPlainTextEdit()
        self.details.setReadOnly(True)
        self.details.setAccessibleName("Inherited restrictions, effective permissions and capability evidence")
        self.tabs.addTab(self.details, "Privacy / capabilities")
        self.feedback = QLabel()
        self.feedback.setTextFormat(Qt.TextFormat.PlainText)
        self.feedback.setWordWrap(True)
        self.feedback.setAccessibleName("Profile configuration result and recovery")
        layout.addWidget(self.feedback)
        footer = QHBoxLayout()
        self.save_button = QPushButton("Save")
        self.save_button.setAutoDefault(False)
        self.save_button.clicked.connect(self.save)
        footer.addWidget(self.save_button)
        cancel = QPushButton("Cancel / close")
        cancel.setDefault(True)
        cancel.clicked.connect(self.reject)
        footer.addWidget(cancel)
        layout.addLayout(footer)
        self.profiles.currentTextChanged.connect(self.load)
        self.reload(discard=True)
        area = self.screen().availableGeometry()
        self.resize(min(660, int(area.width() * .9)), min(780, int(area.height() * .9)))

    def event(self, event):
        if event.type() == QEvent.Type.ShortcutOverride and event.key() in (Qt.Key.Key_Escape, Qt.Key.Key_F1):
            event.accept()
            if event.key() == Qt.Key.Key_F1:
                self.tabs.setCurrentIndex(1)
            return True
        return super().event(event)

    def draft(self):
        parameters = None
        if self.custom_parameters.isChecked():
            parameters = c.ProfileParameters(
                None if not self.temperature.text().strip() else float(self.temperature.text()),
                None if not self.top_p.text().strip() else float(self.top_p.text()),
                float(self.timeout.text()), float(self.deadline.text()))
        return ProfileDraft(self.name.text(), self.kind.currentText(), self.generation.draft(),
            self.embedding.draft(), self.remote.isChecked(), self.persistent.isChecked(),
            self.fallback.isChecked(), parameters, self.copy_from)

    def form_identity(self):
        return (self.name.text(), self.kind.currentText(), self.generation.draft(), self.embedding.draft(),
            self.remote.isChecked(), self.user_remote.isChecked(), self.persistent.isChecked(),
            self.fallback.isChecked(), self.custom_parameters.isChecked(), self.temperature.text(),
            self.top_p.text(), self.timeout.text(), self.deadline.text())

    def discard_allowed(self):
        return self._loaded is None or self.form_identity() == self._loaded or QMessageBox.question(self,
            "Unsaved profile", "Discard the unsaved form changes?", QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes

    def populate(self, draft, original):
        self.original = original
        self.copy_from = draft.copy_from
        self.name.setReadOnly(original is not None)
        self.name.setText(draft.name)
        self.kind.setCurrentText(draft.kind)
        self.generation.load(draft.generation)
        self.embedding.load(draft.embedding)
        self.remote.setChecked(draft.remote)
        self.user_remote.setChecked(self.service.snapshot[0]["privacy"]["allow_remote"])
        self.persistent.setChecked(draft.persistent)
        self.fallback.setChecked(draft.keep_fallback)
        params = draft.parameters or c.ProfileParameters()
        self.custom_parameters.setChecked(draft.parameters is not None)
        self.temperature.setText("" if params.temperature is None else str(params.temperature))
        self.top_p.setText("" if params.top_p is None else str(params.top_p))
        self.timeout.setText(str(params.timeout_s))
        self.deadline.setText(str(params.deadline_s))
        self.details.setPlainText(self.service.describe(original) if original else
            "New user profile. Project restrictions are inherited, never changed here. "
            "Capabilities start with adapter facts; model qualification is UNKNOWN. "
            "No fallback is added. Remote operations need user/project permission and per-operation consent. "
            "Payload retention also needs user/project permission; configure it in local content storage after saving.")
        self._loaded = self.form_identity()

    def load(self, name):
        if not name:
            return
        if not self.discard_allowed():
            self.profiles.blockSignals(True)
            self.profiles.setCurrentRow(self.service.names.index(self.original) if self.original in self.service.names else -1)
            self.profiles.blockSignals(False)
            return
        try:
            self.populate(self.service.draft(name), name)
        except Exception as exc:
            self.feedback.setText(diagnostic_message(exc))

    def new(self):
        if self.discard_allowed():
            self.populate(ProfileDraft("", "LOCAL", RouteDraft(enabled=True), RouteDraft()), None)
            self.name.setFocus()

    def duplicate(self):
        if self.original and self.discard_allowed():
            from dataclasses import replace
            self.populate(replace(self.service.draft(self.original), name="", copy_from=self.original), None)
            self.name.setFocus()

    def reload(self, *, discard=False, selected=None):
        if not discard and not self.discard_allowed():
            return
        try:
            self.service.refresh()
            self.profiles.blockSignals(True)
            self.profiles.clear()
            self.profiles.addItems(self.service.names)
            name = selected if selected in self.service.names else next(iter(self.service.names), None)
            self.profiles.setCurrentRow(self.service.names.index(name) if name else -1)
            self.profiles.blockSignals(False)
            if name:
                self.populate(self.service.draft(name), name)
            else:
                self.populate(ProfileDraft("", "LOCAL", RouteDraft(enabled=True), RouteDraft()), None)
        except Exception as exc:
            self.profiles.blockSignals(False)
            self.feedback.setText(diagnostic_message(exc))

    def save(self):
        try:
            value = self.service.save(self.draft(), original=self.original,
                allow_remote=self.user_remote.isChecked())
        except Exception as exc:
            self.feedback.setText(diagnostic_message(exc))
            return
        self.reload(discard=True, selected=value.profile_id)
        self.changed.emit()
        self.feedback.setText("Profile saved. Previous request preparation expired; Conversation and draft remain open.")

    def select(self):
        if not self.original or not self.discard_allowed():
            return
        try:
            self.service.select(self.original)
        except Exception as exc:
            self.feedback.setText(diagnostic_message(exc))
            return
        self.changed.emit()
        self.use_profile.emit(self.original)
        self.service.active_id = self.original
        self.populate(self.service.draft(self.original), self.original)
        self.feedback.setText("User default and next request selection updated. Project selection remains unchanged.")

    def delete(self):
        if not self.original:
            return
        if QMessageBox.question(self, "Delete profile", "Delete this user profile? External credentials and saved "
                "conversations remain. Other projects referencing it may need a new selection.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
            return
        try:
            self.service.delete(self.original, confirmed=True)
        except Exception as exc:
            self.feedback.setText(diagnostic_message(exc))
            return
        self.reload(discard=True)
        self.changed.emit()
        self.feedback.setText("Profile deleted. No credential or conversation was deleted.")
