"""Ordinary-user profile forms. Opening and editing are strictly offline."""
from __future__ import annotations

from PySide6.QtCore import QEvent, Qt, QTimer, Signal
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
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from core.llm import contracts as c
from core.llm.profiles import API_ENDPOINTS, model_identifier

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
        "invalid_profile_parameters": "Use output 1–100,000 (or legacy default), positive time limits, temperature 0–2 and top-p greater than 0 and at most 1.",
        "hybrid_requires_local_and_remote_operations": "HYBRID needs one local and one remote operation. Configure generation and embeddings independently.",
        "cloud_requires_remote_operations": "CLOUD requires remote destinations for all enabled operations.",
        "local_only": "LOCAL cannot contain a remote route, including fallback.",
        "remote_egress_disabled": "Enable remote permission for this profile. User and project permissions still restrict execution.",
        "no_active_route": "Enable generation or embeddings and enter an explicit model.",
        "capability_unsupported": "This provider does not support the selected operation. Choose a compatible provider.",
        "capability_unknown": "Support for this operation is unknown. Choose a route with a supported adapter contract.",
        "credential_store_unavailable": "Windows Credential Manager is unavailable on this platform or logon session. Use an existing environment reference; no file fallback is used.",
        "credential_store_write_failed": "Windows could not store the credential. Check the current Windows sign-in and credential-store access, then retry.",
        "credential_value_too_large": "This credential exceeds the Windows store limit of 2,560 UTF-8 bytes.",
        "credential_value_invalid": "Enter a nonempty credential without NUL characters. The value will remain hidden.",
        "stale_preparation": "Configuration changed after review. Close this test and prepare a new connection preview; nothing else is authorized.",
        "authorization_rejected": "Connection test not authorized. Review the destinations and explicitly confirm remote transmission if applicable.",
        "invalid_model_shortlist": "Choose at most 32 distinct favorites for each route (at most 16 routes per profile). Nothing was overwritten.",
        "invalid_model_shortlists": "This profile already retains 16 route shortlists. Review its saved destinations before adding another.",
        "invalid_model_identifier": "Enter a model identifier of at most 256 allowed characters, without URLs, spaces or credentials.",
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
        for control, help_text in (
            (self.enabled, "Enable this route for the named operation. Generation and embeddings are independent; changing this does not contact a provider."),
            (self.adapter, "Choose the installed provider adapter. Its supported operation and parameter contracts constrain execution; model support alone is insufficient."),
            (self.locality, "Declare local or remote execution. Remote transmission still requires effective permissions and explicit consent for each operation."),
            (self.model, "Explicit default model identifier for this route. Saving does not verify availability or download a model."),
            (self.endpoint, "Destination used by this route. Review local/no-forwarding or remote/TLS declarations again after a change. No connection is made while editing."),
            (self.store, "Choose where the existing credential reference is resolved at authorized use. This is a lookup mechanism, not the secret value."),
            (self.credential, "Lookup name only. The secret is resolved at authorized use; never paste a key here. Saving a profile does not validate credentials."),
            (self.attested, "Confirm your destination declaration. This does not qualify the model, verify connectivity or authorize transmission.")):
            control.setToolTip(help_text)
        for label, control in (("", self.enabled), ("Provider", self.adapter), ("Execution", self.locality),
                ("Model (explicit)", self.model), ("Endpoint", self.endpoint), ("Credential source", self.store),
                ("Credential reference", self.credential), ("", self.explanation), ("", self.attested)):
            form.addRow(label, control)
            if label:
                control.setAccessibleName(title + ": " + label)
        self.adapter.currentTextChanged.connect(self.provider_changed)
        self.endpoint.textEdited.connect(lambda *_: self.attested.setChecked(False))
        self.locality.currentTextChanged.connect(lambda *_: self.attested.setChecked(False))
        self._syncing_palette = False
        self._palette_timer = QTimer(self)
        self._palette_timer.setSingleShot(True)
        self._palette_timer.timeout.connect(self.sync_route_palette)

    def provider_changed(self, adapter):
        if adapter in API_ENDPOINTS:
            self.endpoint.setText(API_ENDPOINTS[adapter])
            self.locality.setCurrentText("remote")
        self.attested.setChecked(False)

    def sync_route_palette(self):
        from PySide6.QtGui import QPalette

        if self._syncing_palette:
            return
        self._palette_timer.stop()
        self.model.ensurePolished()
        reference = self.model.palette()
        palette = self.palette()
        for group in (QPalette.ColorGroup.Active, QPalette.ColorGroup.Inactive, QPalette.ColorGroup.Disabled):
            palette.setColor(group, QPalette.ColorRole.WindowText, reference.color(group, QPalette.ColorRole.Text))
        self._syncing_palette = True
        try:
            # Keep the native indicator/focus painting and inherit Workbench's
            # effective text colors for each enabled/disabled Qt palette group.
            for control in (self, self.enabled, self.attested):
                control.setPalette(palette)
        finally:
            self._syncing_palette = False

    def changeEvent(self, event):  # noqa: N802
        super().changeEvent(event)
        if (event.type() in (QEvent.Type.StyleChange, QEvent.Type.PaletteChange, QEvent.Type.ApplicationPaletteChange)
                and hasattr(self, "_palette_timer") and not self._syncing_palette):
            # Coalesce theme changes after the child form controls are polished.
            self._palette_timer.start(0)

    def showEvent(self, event):  # noqa: N802
        self.sync_route_palette()
        super().showEvent(event)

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
        self._worker = None
        self._listing_delivery = None
        self.test_dialog = None
        self._timer = QTimer(self)
        self._timer.setInterval(30)
        self._timer.timeout.connect(self.poll_test)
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
        self.custom_parameters = QCheckBox("Use profile parameter defaults (output, sampling and time limits)")
        from .safe_wheel import form_control_classes
        _, ProfileSpinBox = form_control_classes()
        self.output_default = ProfileSpinBox()
        from core.llm.context import PRODUCT_OUTPUT_LIMIT
        self.output_default.setRange(0, PRODUCT_OUTPUT_LIMIT)
        self.output_default.setSpecialValueText("Legacy default · 800")
        self.output_default.setAccessibleName("Profile default total output ceiling, including reasoning")
        self.output_default.setEnabled(False)
        self.custom_parameters.toggled.connect(self.output_default.setEnabled)
        self.output_default.setToolTip(f"Zero preserves the legacy 800-token request default. Otherwise 1–{PRODUCT_OUTPUT_LIMIT:,} total output tokens, "
            "including reasoning when counted by the provider. Conversation overrides take precedence; preparation determines the effective budget. "
            "This is not guaranteed visible answer length or verified model capacity. Enable profile parameter defaults to save this value.")
        self.temperature, self.top_p = QLineEdit(), QLineEdit()
        self.timeout, self.deadline = QLineEdit(), QLineEdit()
        self.temperature.setPlaceholderText("Default / unknown model support")
        self.top_p.setPlaceholderText("Default / unknown model support")
        self.temperature.setToolTip("Sampling temperature default when profile parameters are enabled. Leave blank for the inherited/default setting. Higher values generally vary responses more; accepted ranges and compatibility depend on the adapter/model. Explicit sampling defaults can conflict with Reasoning Effort; preparation validates all routes and never silently drops parameters.")
        self.top_p.setToolTip("Nucleus sampling default when profile parameters are enabled (greater than 0 and at most 1). Leave blank for the inherited/default setting. Restricts the probability mass considered during generation. Support and Reasoning Effort compatibility depend on the adapter/model; preparation rejects incompatible combinations.")
        self.timeout.setToolTip("Per-request transport timeout in seconds when profile parameters are enabled. Shorter values can fail slow responses; this is separate from the total operation deadline and grants no retries or extra calls.")
        self.deadline.setToolTip("Total operation deadline in seconds when profile parameters are enabled. Bounds the shared execution lifecycle across permitted attempts; cancellation and transport cooperation still affect when resources finish closing.")
        for label, control in (("Name", self.name), ("Profile kind", self.kind), ("", self.generation),
                ("", self.embedding), ("", self.remote), ("", self.user_remote), ("", self.persistent),
                ("", self.fallback), ("", self.custom_parameters), ("Default output ceiling (total tokens)", self.output_default), ("Temperature", self.temperature),
                ("Top-p", self.top_p), ("Request timeout (seconds)", self.timeout),
                ("Total deadline (seconds)", self.deadline)):
            form.addRow(label, control)
            if label:
                control.setAccessibleName(label)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(body)
        self.tabs.addTab(scroll, "Profile")
        self.favorites_box = QWidget()
        favorites_layout = QVBoxLayout(self.favorites_box)
        self.favorite_default = QLabel()
        self.favorite_default.setTextFormat(Qt.TextFormat.PlainText)
        self.favorite_default.setWordWrap(True)
        favorites_layout.addWidget(self.favorite_default)
        self.favorite_status = QLabel("Save the generation route before managing favorites. Listing requires explicit Refresh.")
        self.favorite_status.setTextFormat(Qt.TextFormat.PlainText)
        self.favorite_status.setWordWrap(True)
        favorites_layout.addWidget(self.favorite_status)
        self.favorite_list = QListWidget()
        self.favorite_list.setAccessibleName("Favorite models for this profile generation route; Space toggles a model")
        favorites_layout.addWidget(self.favorite_list, 1)
        self.favorite_manual = QLineEdit()
        self.favorite_manual.setAccessibleName("Manual favorite model identifier")
        self.favorite_manual.setPlaceholderText("Model identifier; availability remains unverified")
        favorites_layout.addWidget(self.favorite_manual)
        add = QPushButton("Add manual favorite")
        add.setAutoDefault(False)
        add.clicked.connect(self.add_favorite)
        favorites_layout.addWidget(add)
        self.favorite_refresh = QPushButton("Refresh available models…")
        self.favorite_refresh.setAutoDefault(False)
        self.favorite_refresh.clicked.connect(self.refresh_favorites)
        favorites_layout.addWidget(self.favorite_refresh)
        self.tabs.addTab(self.favorites_box, "Models / favorites")
        self._favorites_route = None
        for control in (self.generation.adapter, self.generation.locality, self.generation.store):
            control.currentTextChanged.connect(self.favorite_route_changed)
        for control in (self.generation.endpoint, self.generation.credential, self.generation.model):
            control.textChanged.connect(self.favorite_route_changed)
        self.generation.attested.toggled.connect(self.favorite_route_changed)
        self.generation.enabled.toggled.connect(self.favorite_route_changed)
        self.details = QPlainTextEdit()
        self.details.setReadOnly(True)
        self.details.setAccessibleName("Inherited restrictions, effective permissions and capability evidence")
        self.tabs.addTab(self.details, "Privacy / capabilities")
        credential_page = QWidget()
        credential_layout = QVBoxLayout(credential_page)
        credential_help = QLabel("References contain lookup names only. Existing environment variables are set outside "
            "Workbench. On Windows, Save credential writes to this Windows user's Credential Manager under "
            "PyxCybSim/LLM/<name>. No credential is read here. Removing a profile never deletes an external credential. "
            "Saving a credential is separate from saving this profile; Cancel does not undo a completed store write.")
        credential_help.setWordWrap(True)
        credential_layout.addWidget(credential_help)
        for title, route in (("generation", self.generation), ("embeddings", self.embedding)):
            button = QPushButton("Save / update Windows credential for " + title + "…")
            button.setAutoDefault(False)
            button.clicked.connect(lambda _=False, route=route: self.store_credential(route))
            credential_layout.addWidget(button)
        self.credential_status = QLabel("Presence is unknown until authorized use, or known only from a successful write in this dialog.")
        self.credential_status.setWordWrap(True)
        credential_layout.addWidget(self.credential_status)
        credential_layout.addStretch()
        self.tabs.addTab(credential_page, "Credentials")
        from pathlib import Path

        help_text = QPlainTextEdit()
        help_text.setReadOnly(True)
        help_text.setAccessibleName("LLM profile setup and recovery help")
        try:
            help_text.setPlainText((Path(__file__).parent.parent / "resources" / "help" / "assistant-profiles.md").read_text(encoding="utf-8"))
        except OSError:
            help_text.setPlainText("Open Workbench Help → LLM profiles for configuration and recovery guidance.")
        self.tabs.addTab(help_text, "Help (F1)")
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
        self.test_operation = QComboBox()
        self.test_operation.addItems(["generation", "embedding"])
        self.test_operation.setAccessibleName("Operation to test independently")
        footer.addWidget(self.test_operation)
        self.test_button = QPushButton("Test connection…")
        self.test_button.setAutoDefault(False)
        self.test_button.clicked.connect(self.test_connection)
        footer.addWidget(self.test_button)
        cancel = QPushButton("Cancel / close")
        cancel.setDefault(True)
        cancel.clicked.connect(self.reject)
        footer.addWidget(cancel)
        layout.addLayout(footer)
        self.profiles.currentTextChanged.connect(self.load)
        self.reload(discard=True)
        area = self.screen().availableGeometry()
        self.resize(min(660, int(area.width() * .9)), min(780, int(area.height() * .9)))
        # A destroyed parent must cancel a probe without emitting to deleted Qt objects.
        lifetime = {"worker": None}
        self._lifetime = lifetime
        self.destroyed.connect(lambda *_: lifetime["worker"].cancel() if lifetime["worker"] else None)
        from .assistant_guidance import install_assistant_tooltips
        install_assistant_tooltips(self)

    def reject(self):
        if self._worker is not None:
            self._worker.cancel()
            self._worker = self._lifetime["worker"] = None
        self._timer.stop()
        self._listing_delivery = None
        super().reject()

    def favorite_route_changed(self, *_):
        from dataclasses import replace
        current = replace(self.generation.draft(), model="")
        valid = self.original is not None and current.enabled and current == self._favorites_route
        for control in (self.favorite_list, self.favorite_manual, self.favorite_refresh):
            control.setEnabled(valid)
        self.favorite_default.setText("Profile default: " + (self.generation.model.text().strip() or "not set")
            + ". Favorites do not change it. Save applies checked choices; Cancel discards them."
            + (" Save the changed route first; favorites from other destinations are preserved." if not valid else ""))

    def favorite_models(self):
        return tuple(self.favorite_list.item(i).data(Qt.ItemDataRole.UserRole)
            for i in range(self.favorite_list.count())
            if self.favorite_list.item(i).checkState() == Qt.CheckState.Checked)

    def populate_favorites(self, selected, listed=()):
        self.favorite_list.clear()
        for model in dict.fromkeys((*selected, *listed)):
            status = "listed now; capabilities unverified" if model in listed else "availability unknown / not in this page"
            row = QListWidgetItem(model + (" · profile default" if model == self.generation.model.text().strip() else "") + " · " + status)
            row.setData(Qt.ItemDataRole.UserRole, model)
            row.setFlags(row.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            row.setCheckState(Qt.CheckState.Checked if model in selected else Qt.CheckState.Unchecked)
            self.favorite_list.addItem(row)

    def add_favorite(self):
        if not self.favorite_list.isEnabled():
            self.feedback.setText("Save the generation route first; no favorite was changed.")
            return
        try:
            model = model_identifier(self.favorite_manual.text().strip())
            selected = tuple(dict.fromkeys((*self.favorite_models(), model)))
            if len(selected) > 32:
                raise ValueError("invalid_model_shortlist")
        except ValueError as exc:
            self.feedback.setText(diagnostic_message(exc))
            return
        listed = tuple(self.favorite_list.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.favorite_list.count()))
        # Manual addition never claims listed availability.
        self.populate_favorites(selected, ())
        for value in listed:
            if value not in selected:
                row = QListWidgetItem(value + " · availability unknown")
                row.setData(Qt.ItemDataRole.UserRole, value)
                row.setFlags(row.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                row.setCheckState(Qt.CheckState.Unchecked)
                self.favorite_list.addItem(row)
        self.favorite_manual.clear()

    def refresh_favorites(self):
        if self._worker is not None:
            return
        if self.original is None or self._loaded != self.form_identity():
            self.feedback.setText("Save or discard form changes before refreshing the saved route. Favorites remain selected.")
            return
        assistance = self.service.assistance
        try:
            prepared = assistance.prepare_model_listing(self.original)
            route = prepared.preview.routes[0]
            remote = route.runtime.locality is c.Locality.REMOTE
            if remote:
                import json
                endpoint = json.loads(prepared.preview.serialized_messages)["endpoint"]
                if QMessageBox.question(self, "Refresh models from this account?",
                        f"Contact {route.provider.adapter} at {endpoint}?\nOnly a model-list GET and configured authentication. "
                        "No question, files, History, generation, download or fallback. Current favorites are preserved.",
                        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                        QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
                    self.feedback.setText("Refresh cancelled; favorites preserved. Nothing sent.")
                    return
            authorization = assistance.authorize(prepared, explicit_action=True, remote_egress_confirmed=remote)
        except Exception as exc:
            self.feedback.setText(diagnostic_message(exc))
            return
        identity = self.form_identity()
        def delivered(ok, value):
            if identity != self.form_identity():
                self.feedback.setText("Form changed during listing; result discarded. Refresh after saving. Favorites preserved.")
                return
            if not ok:
                from .assistant_guidance import model_listing_feedback
                self.feedback.setText(model_listing_feedback(value))
                return
            self.populate_favorites(self.favorite_models(), value.models)
            self.favorite_status.setText(f"{len(value.models)} models listed at {value.fetched_at[:19]} UTC. "
                + ("First bounded page only; enter other identifiers manually. " if value.more_available else "")
                + "Missing catalog entries do not remove favorites; checked choices apply only on Save. Listing does not verify capabilities.")
        from .llm_execution_worker import LlmExecutionWorker
        self._listing_delivery = delivered
        worker = LlmExecutionWorker(lambda token: assistance.execute_model_listing(prepared, authorization, cancellation=token))
        self._worker = self._lifetime["worker"] = worker
        self.feedback.setText("Refreshing explicitly authorized model list… Cancel / close discards late results.")
        worker.start()
        self._timer.start()

    def store_credential(self, route):
        from core.llm.credentials import WindowsCredentialStore
        from core.llm.profiles import reject_secrets

        try:
            if route.store.currentText() != "os_store":
                self.feedback.setText("Choose os_store and enter a symbolic credential reference in the route first.")
                return
            reference = c.CredentialReference(c.CredentialStore.OS_STORE, route.credential.text().strip())
            reject_secrets(reference.name)
            store = WindowsCredentialStore()
            target = store.target(reference)
        except Exception as exc:
            self.feedback.setText(diagnostic_message(exc))
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("Save Windows credential")
        layout = QVBoxLayout(dialog)
        label = QLabel("Save or replace the credential at " + target + ". This does not save the profile.")
        label.setTextFormat(Qt.TextFormat.PlainText)
        label.setWordWrap(True)
        layout.addWidget(label)
        secret_input = QLineEdit()
        secret_input.setEchoMode(QLineEdit.EchoMode.Password)
        secret_input.setAccessibleName("Credential value (hidden)")
        secret_input.setMaxLength(2560)
        layout.addWidget(secret_input)
        save = QPushButton("Save credential")
        save.setAutoDefault(False)
        save.clicked.connect(dialog.accept)
        layout.addWidget(save)
        cancel = QPushButton("Cancel")
        cancel.setDefault(True)
        cancel.clicked.connect(dialog.reject)
        layout.addWidget(cancel)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            secret_input.clear()
            return
        secret = secret_input.text()
        secret_input.clear()
        try:
            store.write(reference, secret)
        except Exception as exc:
            self.feedback.setText(diagnostic_message(exc))
        else:
            self.credential_status.setText("Credential stored successfully for this reference. Its value is hidden and was not read back.")
        finally:
            del secret

    def test_connection(self):
        if self._worker is not None:
            return
        if self.original is None or self._loaded != self.form_identity():
            self.feedback.setText("Save or discard the form changes before testing the saved profile.")
            return
        assistance = self.service.assistance
        try:
            prepared = assistance.prepare_connection(self.original, self.test_operation.currentText())
        except Exception as exc:
            self.feedback.setText(diagnostic_message(exc))
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("Review connection test")
        dialog.setWindowModality(Qt.WindowModality.WindowModal)
        layout = QVBoxLayout(dialog)
        remote = any(r.runtime.locality is c.Locality.REMOTE for r in prepared.preview.routes)
        summary = QLabel("This test sends fixed synthetic input to check connectivity. Your draft and sources stay local."
                         + (" Remote requests may incur charges." if remote else ""))
        summary.setWordWrap(True)
        layout.addWidget(summary)

        destinations = QPlainTextEdit()
        destinations.setObjectName("llm_connection_destinations")
        destinations.setAccessibleName("Connection test destinations")
        destinations.setReadOnly(True)
        destinations.setFixedHeight(3 * destinations.fontMetrics().lineSpacing() + 16)
        destinations.setPlainText("\n".join(
            f"{'Primary' if index == 0 else 'Fallback'}: {route.operation.value} / "
            f"{route.provider.adapter} / {route.model.requested} / "
            f"{route.runtime.endpoint} ({route.runtime.locality.value})"
            for index, route in enumerate(prepared.preview.routes)
        ))
        layout.addWidget(destinations)

        show_exact = QCheckBox("Show exact payload")
        show_exact.setObjectName("llm_connection_show_payload")
        layout.addWidget(show_exact)
        exact = QPlainTextEdit()
        exact.setObjectName("llm_connection_payload")
        exact.setAccessibleName("Exact synthetic connection test payload")
        exact.setReadOnly(True)
        exact.setPlainText(prepared.preview.serialized_messages)
        exact.hide()
        show_exact.toggled.connect(exact.setVisible)
        layout.addWidget(exact)

        consent = QCheckBox("I authorize this test's remote destinations and synthetic payload")
        consent.setVisible(remote)
        layout.addWidget(consent)
        result = QLabel("Ready. Nothing has been sent.")
        result.setWordWrap(True)
        layout.addWidget(result)
        run = QPushButton("Run connection test")
        run.setAutoDefault(False)
        run.setEnabled(not remote)
        consent.toggled.connect(run.setEnabled)
        layout.addWidget(run)
        cancel = QPushButton("Cancel / close")
        cancel.setDefault(True)
        layout.addWidget(cancel)
        self.test_dialog = dialog
        self.test_result = result
        self.test_run = run
        self.test_consent = consent
        self.test_cancel = cancel
        self._test_prepared = prepared
        def start():
            from .llm_execution_worker import LlmExecutionWorker
            try:
                auth = assistance.authorize(prepared, explicit_action=True, remote_egress_confirmed=consent.isChecked())
            except Exception as exc:
                result.setText(diagnostic_message(exc))
                return
            worker = LlmExecutionWorker(lambda token: assistance.execute_connection(prepared, auth, cancellation=token))
            self._worker = self._lifetime["worker"] = worker
            run.setEnabled(False)
            consent.setEnabled(False)
            result.setText("Testing connection… Cancel discards a late response; a request already sent cannot be recalled.")
            worker.start()
            self._timer.start()
        def close():
            if self._worker is not None:
                self._worker.cancel()
                self._worker = self._lifetime["worker"] = None
                self.feedback.setText("Connection test cancelled. No response or capability evidence retained; already sent requests cannot be recalled.")
            self._timer.stop()
            self.test_dialog = None
        run.clicked.connect(start)
        cancel.clicked.connect(dialog.reject)
        dialog.finished.connect(close)
        dialog.resize(min(620, self.width()), dialog.sizeHint().height())
        dialog.show()

    def poll_test(self):
        if self._worker is None:
            self._timer.stop()
            return
        result = self._worker.poll()
        if result is None:
            return
        self._worker = self._lifetime["worker"] = None
        self._timer.stop()
        ok, value = result
        if self._listing_delivery is not None:
            delivery, self._listing_delivery = self._listing_delivery, None
            delivery(ok, value)
        elif self.test_dialog is not None:
            self.test_result.setText(value if ok else diagnostic_message(value))

    def event(self, event):
        if event.type() == QEvent.Type.ShortcutOverride and event.key() in (Qt.Key.Key_Escape, Qt.Key.Key_F1):
            event.accept()
            if event.key() == Qt.Key.Key_F1:
                from PySide6.QtWidgets import QApplication
                focused = QApplication.focusWidget()
                self.tabs.setCurrentIndex(self.tabs.count() - 1)
                if focused is not None and focused.toolTip():
                    help_page = self.tabs.widget(self.tabs.count() - 1)
                    help_page.appendPlainText("\nFocused control:\n" + focused.toolTip())
            return True
        return super().event(event)

    def draft(self):
        parameters = None
        if self.custom_parameters.isChecked():
            parameters = c.ProfileParameters(
                None if not self.temperature.text().strip() else float(self.temperature.text()),
                None if not self.top_p.text().strip() else float(self.top_p.text()),
                float(self.timeout.text()), float(self.deadline.text()), self.output_default.value() or None)
        return ProfileDraft(self.name.text(), self.kind.currentText(), self.generation.draft(),
            self.embedding.draft(), self.remote.isChecked(), self.persistent.isChecked(),
            self.fallback.isChecked(), parameters, self.copy_from,
            self.favorite_models() if self.favorite_list.isEnabled() else None)

    def form_identity(self):
        return (self.name.text(), self.kind.currentText(), self.generation.draft(), self.embedding.draft(),
            self.remote.isChecked(), self.user_remote.isChecked(), self.persistent.isChecked(),
            self.fallback.isChecked(), self.custom_parameters.isChecked(), self.temperature.text(),
            self.top_p.text(), self.timeout.text(), self.deadline.text(), self.output_default.value(), self.favorite_models())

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
        from dataclasses import replace
        self._favorites_route = replace(draft.generation, model="") if original else None
        self.populate_favorites(draft.favorites or ())
        self.favorite_status.setText("Availability unknown until explicit Refresh. Saved favorites survive missing/empty listings; capabilities remain separate.")
        self.favorite_route_changed()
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
        self.output_default.setValue(params.max_output_tokens or 0)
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
