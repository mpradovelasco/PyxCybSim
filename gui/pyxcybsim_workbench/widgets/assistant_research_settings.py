"""Local provider preferences and session permission controls for Assistant Research."""
from __future__ import annotations

from dataclasses import replace

from core.llm.research_settings import (
    GENERAL_BACKENDS,
    MAX_SEARCH_RESULTS,
    SCHOLARLY_BACKENDS,
)
from core.llm.state import StateError

_SAVE_ERRORS = {
    "invalid_searxng_instance": "Enter an HTTPS instance address such as https://search.example.org.",
    "invalid_searxng_engine": "Enter one named SearXNG engine in lowercase, such as duckduckgo.",
    "invalid_research_language": "Use all, a language such as en, or a locale such as en-US.",
    "research_settings_changed": "Research settings changed elsewhere. Reopen this panel to review them.",
}


def show_research_settings(parent, store, *, permission_summary, revoke, saved):
    """Open an editor for the existing USER settings without contacting providers."""
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import (
        QCheckBox,
        QDialog,
        QDialogButtonBox,
        QFormLayout,
        QLabel,
        QLineEdit,
        QPushButton,
        QVBoxLayout,
    )

    from .assistant_guidance import follow_checkbox_palette
    from .safe_wheel import form_control_classes

    Combo, Spin = form_control_classes()
    dialog = QDialog(parent)
    dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
    dialog.setWindowTitle("Research Settings")
    dialog.setObjectName("assistant_research_settings")
    dialog.resize(470, 390)
    layout = QVBoxLayout(dialog)

    def note(text):
        label = QLabel(text)
        label.setTextFormat(Qt.TextFormat.PlainText)
        label.setWordWrap(True)
        layout.addWidget(label)
        return label

    note("Choose where Assistant searches. Preferences apply to your account on this computer. "
         "The active project can restrict research access.")
    form = QFormLayout()
    form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
    layout.addLayout(form)

    def chooser(values, name):
        widget = Combo()
        widget.setObjectName(name)
        for value, label in values.items():
            widget.addItem(label, value)
        return widget

    general = chooser(GENERAL_BACKENDS, "research_general_backend")
    scholarly = chooser(SCHOLARLY_BACKENDS, "research_scientific_portal")
    instance = QLineEdit()
    instance.setObjectName("research_searxng_instance")
    instance.setPlaceholderText("https://search.example.org")
    engine = QLineEdit()
    engine.setObjectName("research_searxng_engine")
    engine.setPlaceholderText("duckduckgo")
    language = QLineEdit("all")
    language.setObjectName("research_search_language")
    language.setToolTip("Enter all for any language, a language such as en, or a locale such as en-US.")
    results = Spin()
    results.setObjectName("research_max_results")
    results.setRange(1, MAX_SEARCH_RESULTS)
    form.addRow("&Scientific portal", scholarly)
    form.addRow("&General search", general)
    form.addRow("SearXNG &instance", instance)
    form.addRow("SearXNG &engine", engine)
    form.addRow("SearXNG &language", language)
    form.addRow("Maximum &results", results)
    forwarding = note("Choose an instance you trust. Its operator receives your search terms and may "
                      "forward them to upstream search engines. The instance must support JSON results.")
    marginalia_status = note("Marginalia Web index · English (provider default). "
                            "Non-commercial public test access with a shared quota. "
                            "Repeated live checks hit the shared quota. A refused search stops here.")
    marginalia_status.setObjectName("research_marginalia_availability")
    marginalia_status.setAccessibleName("Marginalia engine and availability")
    mwmbl_status = note("Mwmbl offers anonymous search with a quota per IP address. It may forward query text "
                        "to sources such as Wikipedia and index results with matching keywords. "
                        "Search result metadata is licensed CC BY-NC-SA 4.0.")
    mwmbl_status.setObjectName("research_mwmbl_availability")
    mwmbl_status.setAccessibleName("Mwmbl access and license")
    permission = note(permission_summary())
    permission.setAccessibleName("Current research permission")
    revoke_button = QPushButton("Revoke research permission")
    revoke_button.setAutoDefault(False)
    layout.addWidget(revoke_button)

    def revoke_now():
        revoke()
        permission.setText(permission_summary())

    revoke_button.clicked.connect(revoke_now)
    advanced = QCheckBox("Advanced details")
    layout.addWidget(advanced)
    follow_checkbox_palette(advanced, instance)
    details = note("Europe PMC and PubMed use their own literature APIs. SearXNG asks the configured "
                   "instance for one engine. Its operator controls upstream routing. "
                   "Saving choices grants no research permission.")
    details.hide()
    advanced.toggled.connect(details.setVisible)
    status = note("")
    status.setAccessibleName("Research Settings status")
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
    layout.addWidget(buttons)

    def show_general_fields():
        selected = general.currentData()
        show = selected == "searxng"
        for widget in (instance, engine, language):
            form.labelForField(widget).setVisible(show)
            widget.setVisible(show)
        forwarding.setVisible(show)
        marginalia_status.setVisible(selected == "marginalia")
        mwmbl_status.setVisible(selected == "mwmbl")

    general.currentIndexChanged.connect(show_general_fields)
    show_general_fields()
    configuration = None
    try:
        configuration = store.research_configuration()
        current, _ = configuration
        general.setCurrentIndex(general.findData(current.general_backend))
        scholarly.setCurrentIndex(scholarly.findData(current.scholarly_backend))
        instance.setText(current.searxng_instance)
        engine.setText(current.searxng_engine)
        language.setText(current.search_language)
        results.setValue(current.max_results)
    except (StateError, ValueError, TypeError):
        status.setText("Research settings are unavailable. Check the USER settings location.")
        buttons.button(QDialogButtonBox.StandardButton.Save).setEnabled(False)

    def save():
        if configuration is None:
            return
        try:
            preferences = replace(configuration[0],
                general_backend=general.currentData(), scholarly_backend=scholarly.currentData(),
                searxng_instance=instance.text().strip(), searxng_engine=engine.text().strip(),
                search_language=language.text().strip(), max_results=results.value(),
            )
            changed = store.set_research_settings(preferences, expected=configuration)
        except (StateError, ValueError, TypeError) as exc:
            status.setText(_SAVE_ERRORS.get(str(exc), "Research settings could not be saved."))
            return
        if changed:
            saved()
        dialog.accept()

    buttons.accepted.connect(save)
    buttons.rejected.connect(dialog.reject)
    dialog.show()
    return dialog
