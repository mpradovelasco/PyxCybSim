"""Native Codex account, project consent and edit review dialogs."""

from difflib import unified_diff

from PySide6.QtCore import QCoreApplication, QLocale, Qt
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFormLayout, QLabel,
    QFrame, QMessageBox, QPlainTextEdit, QScrollArea, QTabWidget, QToolButton, QVBoxLayout, QWidget,
)

from ..services.codex_connection import DEFAULT_IDLE_MINUTES, MAX_IDLE_MINUTES, retry_policy_label
from .dialog_chrome import dialog_form_row, exec_dialog


def tr(english, spanish=None):
    """Prefer a Qt translation, then the supplied Spanish text, then English."""
    translated = QCoreApplication.translate("CodexConnection", english)
    if translated == english and spanish is not None and QLocale().language() == QLocale.Language.Spanish:
        return spanish
    return translated


def _retry_policy_text(policy):
    spanish = {
        "native": "Valores predeterminados de Codex",
        "finite": "Reintentos nativos limitados",
        "off": "Reintentos del proveedor desactivados",
    }
    return tr(retry_policy_label(policy), spanish.get(policy, "No disponible"))


def _thread_status_text(status):
    labels = {
        "idle": ("Idle", "Inactivo"),
        "notLoaded": ("Not loaded", "Sin cargar"),
        "active": ("Active", "Activo"),
        "systemError": ("System error", "Error del sistema"),
    }
    return tr(*labels.get(status, (status,)))


def account_outcome_text(outcome):
    labels = {
        "available": ("available", "disponible"),
        "signed out": ("signed out", "sesión cerrada"),
        "cancelled": ("cancelled", "operación cancelada"),
        "failed": ("failed", "operación fallida"),
        "blocked by Rehearsal": ("blocked by Rehearsal", "bloqueado por Rehearsal"),
    }
    return tr("Codex account · {result}", "Cuenta de Codex · {result}").format(
        result=tr(*labels.get(outcome, (outcome,))),
    )


def confirm_account_sign_out(parent, title, message):
    yes, cancel = QMessageBox.StandardButton.Yes, QMessageBox.StandardButton.Cancel
    dialog = QMessageBox(QMessageBox.Icon.Question, title, message, yes | cancel, parent)
    dialog.button(yes).setText(tr("&Yes", "&Sí"))
    dialog.button(cancel).setText(tr("Cancel", "Cancelar"))
    dialog.setDefaultButton(cancel)
    dialog.setEscapeButton(cancel)
    return exec_dialog(dialog) == yes.value


def duration_label(minutes):
    if minutes is None:
        return tr("Keep me signed in", "Mantener conectado")
    hours, remainder = divmod(minutes, 60)
    duration = " ".join(part for part in (f"{hours} h" if hours else "", f"{remainder} min" if remainder else "") if part)
    return tr("{duration} of inactivity", "{duration} de inactividad").format(duration=duration)


def _label(value, *, selectable=False):
    label = QLabel(value)
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setWordWrap(True)
    if selectable:
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    return label


def _size(dialog, width, height):
    available = dialog.screen().availableGeometry()
    dialog.resize(min(width, available.width() * 9 // 10), min(height, available.height() * 4 // 5))


def _buttons(dialog, allow, reject):
    buttons = QDialogButtonBox(dialog)
    affirmative = buttons.addButton(allow, QDialogButtonBox.ButtonRole.AcceptRole)
    negative = buttons.addButton(reject, QDialogButtonBox.ButtonRole.RejectRole)
    affirmative.setAutoDefault(False)
    negative.setDefault(True)
    negative.setFocus()
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    return buttons


def choose_native_model(parent, status, selection, configured_model, *, managed=False):
    dialog = QDialog(parent)
    dialog.setObjectName("codex_native_connection")
    dialog.setWindowTitle(tr("Codex connection and model", "Conexión y modelo de Codex"))
    layout = QVBoxLayout(dialog)
    content = QWidget(dialog)
    form = QFormLayout(content)
    scroller = QScrollArea(dialog)
    scroller.setFrameShape(QFrame.Shape.NoFrame)
    scroller.setWidgetResizable(True)
    scroller.setWidget(content)
    layout.addWidget(scroller, 1)
    form.addRow(tr("Provider", "Proveedor"), _label(status.provider or tr("Unverified", "Sin verificar")))
    if status.retry_policy is not None:
        form.addRow(tr("Effective retry policy", "Política efectiva de reintentos"),
                    _label(_retry_policy_text(status.retry_policy)))
    route = (tr("Managed by Codex", "Administrada por Codex") if managed else
             tr("Synthetic only. Codex-managed authentication and PyxCybSim SIWC are separate routes.",
                "Solo sintética. La autenticación de Codex y el SIWC de PyxCybSim son vías independientes."))
    form.addRow(tr("Authentication route", "Vía de autenticación"), _label(route))
    account = status.account
    if account is None:
        account_text = tr("Runtime status unavailable", "Estado del runtime no disponible")
    elif account.managed_available:
        account_text = tr("ChatGPT account available", "Cuenta ChatGPT disponible")
    elif account.kind is not None:
        account_text = tr("Account present. Identity is unverified for this route.",
                          "Hay una cuenta. Su identidad no está verificada para esta vía.")
    elif account.requires_authentication:
        account_text = tr("No account. The provider requires authentication.",
                          "No hay cuenta. El proveedor exige autenticación.")
    else:
        account_text = tr("No account. Synthetic provider available.", "Sin cuenta. Proveedor sintético disponible.")
    form.addRow(tr("Account at last check", "Cuenta en la última comprobación"), _label(account_text))
    if account is not None and account.display is not None:
        form.addRow(tr("Masked account", "Cuenta enmascarada"), _label(account.display.alias))
        if account.display.plan is not None:
            form.addRow(tr("Subscription plan", "Plan de suscripción"), _label(account.display.plan))
    form.addRow(tr("Launcher model for new threads", "Modelo del launcher para hilos nuevos"),
                _label(configured_model))
    if status.thread is not None:
        thread = status.thread
        form.addRow(tr("Native thread", "Hilo nativo"), _label(
            f"{_thread_status_text(thread.status)} · {thread.effort or '—'}"))
        form.addRow(tr("Session model", "Modelo de sesión"), _label(thread.model or tr("Unconfirmed", "Sin confirmar")))
    elif status.thread_unavailable:
        form.addRow(tr("Native thread", "Hilo nativo"), _label(
            tr("Saved thread unavailable or incompatible. The reference was kept.",
               "Hilo guardado no disponible o incompatible. Se conservó su referencia.")))
    if status.catalog_failed:
        form.addRow(tr("Catalog", "Catálogo"), _label(
            tr("Unavailable. The runtime configuration is separate.",
               "No disponible. La configuración del runtime es independiente.")))
    model, effort = QComboBox(dialog), QComboBox(dialog)
    model.setObjectName("codex_native_model")
    effort.setObjectName("codex_native_effort")
    model.addItem(tr("Keep thread model", "Mantener modelo del hilo"), None)
    for choice in status.models:
        model.addItem(choice.name, choice.name)
    models = {entry.name: entry for entry in status.models}
    if selection[0] is not None and selection[0] not in models:
        model.addItem(tr("Unavailable", "No disponible") + f" · {selection[0]}", selection[0])
    model.setCurrentIndex(max(0, model.findData(selection[0])))
    model.setToolTip(tr("Applies to new instructions. The displayed session model is separate.",
                        "Se aplica a instrucciones nuevas. El modelo de sesión se muestra por separado."))
    effort.setToolTip(tr("Choose an effort supported by the selected model.",
                         "Elige un esfuerzo admitido por el modelo seleccionado."))
    dialog_form_row(form, tr("Model for new instructions", "Modelo para nuevas instrucciones"), model)
    dialog_form_row(form, tr("Reasoning effort", "Esfuerzo de razonamiento"), effort)
    buttons = _buttons(dialog, tr("Use selection", "Usar selección"), tr("Close", "Cerrar"))
    layout.addWidget(buttons)
    apply_button = next(button for button in buttons.buttons()
                        if buttons.buttonRole(button) == QDialogButtonBox.ButtonRole.AcceptRole)

    def update_efforts():
        selected = model.currentData()
        choice = models.get(selected)
        effort.clear()
        effort.addItem(tr("Keep thread effort", "Mantener esfuerzo del hilo"), None)
        if choice:
            for option in choice.efforts:
                default = tr(" (catalog default)", " (predeterminado del catálogo)")
                effort.addItem(option + (default if option == choice.default_effort else ""), option)
        effort.setEnabled(choice is not None)
        apply_button.setEnabled(account is not None and account.available
                                and (selected is None or choice is not None))
        apply_button.setToolTip(
            tr("Use this selection for the next instruction.", "Usar esta selección para la siguiente instrucción.")
            if apply_button.isEnabled()
            else tr("Connect an account and select a model available in the catalog.",
                    "Conecta una cuenta y elige un modelo disponible en el catálogo.")
        )

    model.currentIndexChanged.connect(update_efforts)
    update_efforts()
    if selection[0] == model.currentData() and selection[1] is not None:
        effort.setCurrentIndex(max(0, effort.findData(selection[1])))
    _size(dialog, 615, min(480, content.sizeHint().height() + 75))
    if exec_dialog(dialog) == QDialog.DialogCode.Accepted:
        return model.currentData(), effort.currentData()
    return None


def choose_duration(parent, minutes):
    dialog = QDialog(parent)
    dialog.setObjectName("codex_connection_duration")
    dialog.setWindowTitle(tr("ChatGPT connection duration", "Duración de la conexión ChatGPT"))
    layout = QVBoxLayout(dialog)
    layout.addWidget(_label(tr(
        "Set how long ChatGPT stays connected while Codex is idle. An active turn can finish.",
        "Elige cuánto tiempo seguirá conectado ChatGPT mientras Codex esté inactivo. Un turno activo puede terminar.",
    )))
    keep = QCheckBox(tr("Keep me signed in", "Mantener conectado"), dialog)
    keep.setObjectName("codex_keep_connected")
    keep.setChecked(minutes is None)
    layout.addWidget(keep)
    form = QFormLayout()
    hours = QDoubleSpinBox(dialog)
    hours.setObjectName("codex_idle_hours")
    hours.setDecimals(1)
    hours.setRange(0.5, MAX_IDLE_MINUTES / 60)
    hours.setSingleStep(0.5)
    hours.setSuffix(" h")
    hours.setValue((DEFAULT_IDLE_MINUTES if minutes is None else minutes) / 60)
    form.addRow(tr("&Idle time (30-minute steps)", "&Inactividad (pasos de 30 minutos)"), hours)
    layout.addLayout(form)
    layout.addWidget(_label(tr(
        "Keeping your account connected can restore it after a restart if ChatGPT still grants access. "
        "Each new project session requires permission.",
        "Si ChatGPT sigue concediendo acceso, podrás recuperar tu cuenta al reiniciar. "
        "Cada sesión de proyecto nueva requiere permiso.",
    )))
    buttons = _buttons(dialog, tr("Save", "Guardar"), tr("Cancel", "Cancelar"))
    layout.addWidget(buttons)
    save = buttons.buttons()[0]

    def update():
        hours.setEnabled(not keep.isChecked())
        save.setEnabled(keep.isChecked() or (hours.value() * 2).is_integer())

    keep.toggled.connect(update)
    hours.valueChanged.connect(update)
    update()
    _size(dialog, 490, 265)
    if dialog.exec() != QDialog.DialogCode.Accepted:
        return False, minutes
    return True, None if keep.isChecked() else int(hours.value() * 60)


def authorize_project(parent, pilot, fixture):
    from ..services.codex_d1_pilot import DESTINATION, MODEL

    dialog = QDialog(parent)
    dialog.setObjectName("codex_d1_project_consent")
    dialog.setWindowTitle(tr("Authorize Codex for this project", "Autorizar Codex para este proyecto"))
    layout = QVBoxLayout(dialog)
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    scroll.setAccessibleName(tr("Project permissions and privacy", "Permisos y privacidad del proyecto"))
    scroll.setFrameShape(QScrollArea.Shape.NoFrame)
    scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    body = QWidget(scroll)
    content = QVBoxLayout(body)
    content.setContentsMargins(0, 0, 8, 3)
    scroll.setWidget(body)
    layout.addWidget(scroll)
    info = QFormLayout()
    info.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
    info.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
    for term, value in (
        (tr("Account", "Cuenta"), fixture.d1_account_label() or tr("Connected account", "Cuenta conectada")),
        (tr("Project", "Proyecto"), pilot.root.name),
        (tr("Provider", "Proveedor"), "OpenAI · ChatGPT"),
        (tr("Model", "Modelo"), f"{MODEL} · {fixture.d1_effort}"),
        (tr("Connection", "Conexión"), duration_label(fixture.connection.minutes)),
    ):
        info.addRow(term, _label(value))
    content.addLayout(info)
    content.addWidget(_label(tr(
        "Codex can read the model and experiment, validate and run the study, and run fixed Python and Git checks. "
        "It can send your instructions, Workbench guidance, these files and verified results to OpenAI.",
        "Codex puede leer el modelo y el experimento, validar y ejecutar el estudio y hacer comprobaciones fijas "
        "de Python y Git. Puede enviar a OpenAI tus instrucciones, las indicaciones de Workbench, esos archivos "
        "y los resultados verificados.",
    )))
    allow_edit = QCheckBox(tr("Allow one note at the end of README.md", "Permitir una nota al final de README.md"))
    allow_edit.setObjectName("codex_allow_readme_note")
    content.addWidget(allow_edit)
    replay = QCheckBox(tr("Allow sending encrypted reasoning back to OpenAI",
                         "Permitir devolver a OpenAI el razonamiento cifrado"))
    replay.setObjectName("codex_allow_reasoning_replay")
    replay_scope = tr(
        "Only encrypted reasoning already received from OpenAI can be sent back to continue the same turn. "
        "The permission is separate from tool access.",
        "Solo se puede devolver a OpenAI el razonamiento cifrado que ya envió para continuar el mismo turno. "
        "Este permiso es independiente del acceso a herramientas.",
    )
    replay.setAccessibleDescription(replay_scope)
    content.addWidget(replay)
    content.addWidget(_label(replay_scope))
    details = QToolButton(dialog)
    details.setObjectName("codex_project_privacy_details")
    details.setText(tr("Details and privacy", "Detalles y privacidad"))
    details.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
    details.setCheckable(True)
    details.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    content.addWidget(details, alignment=Qt.AlignmentFlag.AlignLeft)
    panel = QWidget(dialog)
    expanded = QVBoxLayout(panel)
    expanded.setContentsMargins(10, 0, 0, 0)
    expanded.addWidget(_label(tr("Project root\n{root}", "Raíz del proyecto\n{root}").format(root=pilot.root),
                              selectable=True))
    dependencies = fixture.read_dependencies
    expanded.addWidget(_label(tr("Read-only dependencies\n{paths}", "Dependencias de solo lectura\n{paths}").format(
        paths="\n".join(map(str, dependencies)) if dependencies else tr("No external dependencies", "Sin dependencias externas")
    ), selectable=True))
    expanded.addWidget(_label(tr(
        "Destination\n{destination}\nThe conversation starts empty. This permission covers only this project "
        "session while the account is connected. Use Session to revoke it.",
        "Destino\n{destination}\nLa conversación empieza vacía. El permiso cubre solo esta sesión del proyecto "
        "mientras la cuenta esté conectada. Puedes revocarlo desde Session.",
    ).format(destination=DESTINATION), selectable=True))
    expanded.addWidget(_label(tr(
        "Windows gives isolated processes limited access to local resources and to the shared desktop (WinSta0), "
        "which can expose screen or clipboard data. Outgoing content is limited to the scope above. "
        "The agent's network access is limited to the relay.",
        "Windows da a los procesos aislados acceso limitado a recursos locales y al escritorio compartido (WinSta0), "
        "lo que puede exponer datos de pantalla o del portapapeles. El contenido saliente se limita al ámbito "
        "descrito arriba. El acceso de red del agente se limita al relay.",
    )))
    review = QCheckBox(tr("Review each POST (diagnostics)", "Revisar cada POST (diagnóstico)"))
    review.setObjectName("codex_review_each_post")
    review.setToolTip(tr("Inspect each outbound request. Project checks still apply.",
                        "Inspecciona cada petición saliente. Se mantienen los controles del proyecto."))
    expanded.addWidget(review)
    content.addWidget(panel)
    content.addStretch()
    buttons = _buttons(dialog, tr("Authorize project", "Autorizar proyecto"), tr("Cancel", "Cancelar"))
    layout.addWidget(buttons)

    def show_details(visible):
        details.setArrowType(Qt.ArrowType.DownArrow if visible else Qt.ArrowType.RightArrow)
        panel.setVisible(visible)
        _size(dialog, 550, 640 if visible else 455)

    details.toggled.connect(show_details)
    show_details(False)
    accepted = dialog.exec() == QDialog.DialogCode.Accepted
    return accepted, review.isChecked(), allow_edit.isChecked(), replay.isChecked()


def readme_review(parent, proposal):
    dialog = QDialog(parent)
    dialog.setObjectName("codex_d1_scope_expansion")
    dialog.setWindowTitle(tr("Review a change to README.md", "Revisar un cambio en README.md"))
    layout = QVBoxLayout(dialog)
    layout.addWidget(_label(tr(
        "Codex requests permission to append the text below at the end of README.md. "
        "This permission covers this change to the displayed revision.",
        "Codex solicita permiso para añadir el texto de abajo al final de README.md. "
        "El permiso cubre este cambio sobre la revisión mostrada.",
    )))
    before, after = proposal.revisions
    diff = "\n".join(unified_diff(before.splitlines(), after.splitlines(),
                                  fromfile="README.md", tofile="README.md", lineterm=""))
    tabs = QTabWidget(dialog)
    for title, text in (
        (tr("Diff", "Diferencias"), diff),
        (tr("Text to append", "Texto que se añade"), proposal.text),
        (tr("Before", "Anterior"), before),
        (tr("Proposed", "Propuesto"), after),
    ):
        preview = QPlainTextEdit(readOnly=True)
        preview.setAccessibleName(title)
        preview.setPlainText(text)
        tabs.addTab(preview, title)
    layout.addWidget(tabs)
    layout.addWidget(_buttons(dialog, tr("Allow this change", "Permitir esta modificación"),
                              tr("Keep read-only", "Mantener solo lectura")))
    _size(dialog, 640, 405)
    return dialog
