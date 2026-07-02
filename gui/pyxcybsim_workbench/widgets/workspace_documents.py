"""Per-workspace document presentation hosts for tabs and MDI subwindows."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from ..app import require_qt_runtime

DocumentCloseCallback = Callable[[Any], bool]
DocumentActiveCallback = Callable[[Any | None], None]


@dataclass
class DocumentRecord:
    """One logical Workbench document and its current presentation wrapper."""

    document_id: str
    title: str
    widget: Any
    subwindow: Any | None = None


class DocumentHost:
    """Own tabs/subwindow presentation for one workspace document area."""

    def __init__(
        self,
        *,
        workspace: Any,
        role: str,
        container: Any,
        tabs: Any,
        mdi_area: Any,
        close_callback: DocumentCloseCallback | None = None,
        active_callback: DocumentActiveCallback | None = None,
    ) -> None:
        self.workspace = workspace
        self.role = role
        self.container = container
        self.tabs = tabs
        self.mdi_area = mdi_area
        self._close_callback = close_callback
        self._active_callbacks: list[DocumentActiveCallback] = []
        if active_callback is not None:
            self._active_callbacks.append(active_callback)
        self._records: dict[str, DocumentRecord] = {}
        self._order: list[str] = []
        self._mode = "tabs"
        self._moving_between_modes = False
        self._active_document_id = ""
        workspace._document_host = self
        tabs._document_host = self
        mdi_area._document_host = self
        tabs.currentChanged.connect(lambda _index: self._on_tab_active_changed())
        tabs.tabCloseRequested.connect(lambda index: self.close_document_at_tab(index))
        mdi_area.subWindowActivated.connect(lambda subwindow: self._on_subwindow_activated(subwindow))
        self.set_presentation_mode("tabs")

    @property
    def presentation_mode(self) -> str:
        return self._mode

    def on_active_document_changed(self, callback: DocumentActiveCallback) -> None:
        self._active_callbacks.append(callback)

    def add_document(
        self,
        widget: Any,
        title: str,
        *,
        document_id: str | None = None,
        activate: bool = True,
    ) -> Any:
        doc_id = document_id or _document_id_for_widget(widget, fallback_title=title)
        existing = self._records.get(doc_id)
        if existing is not None:
            if activate:
                self.activate_document(doc_id)
            return existing.widget
        widget.setProperty("document_host_id", doc_id)
        widget.setProperty("document_title", title)
        widget.setProperty("document_presentation_mode", self._mode)
        record = DocumentRecord(doc_id, title, widget)
        self._records[doc_id] = record
        self._order.append(doc_id)
        if self._mode == "subwindows":
            self._add_mdi_record(record)
        else:
            self._add_tab_record(record)
        if activate:
            self.activate_document(doc_id)
        return widget

    def document_for_source_path(self, path_text: str) -> Any | None:
        for record in self.documents():
            if str(record.widget.property("source_path") or "") == path_text:
                return record.widget
        return None

    def active_document(self) -> Any | None:
        if self._mode == "subwindows":
            subwindow = self.mdi_area.activeSubWindow()
            if subwindow is not None:
                widget = subwindow.widget()
                if widget is not None:
                    return widget
        current = self.tabs.currentWidget()
        if current is not None:
            return current
        if self._active_document_id:
            record = self._records.get(self._active_document_id)
            if record is not None:
                return record.widget
        return None

    def documents(self) -> tuple[DocumentRecord, ...]:
        return tuple(self._records[doc_id] for doc_id in self._order if doc_id in self._records)

    def source_paths(self) -> tuple[str, ...]:
        values: list[str] = []
        for record in self.documents():
            path_text = record.widget.property("source_path")
            if path_text:
                values.append(str(path_text))
        return tuple(values)

    def activate_document(self, document_id: str) -> None:
        record = self._records.get(document_id)
        if record is None:
            return
        self._active_document_id = document_id
        if self._mode == "subwindows":
            if record.subwindow is None:
                self._add_mdi_record(record)
            self.mdi_area.setActiveSubWindow(record.subwindow)
            self._show_mdi_record(record)
        else:
            index = self.tabs.indexOf(record.widget)
            if index >= 0:
                self.tabs.setCurrentIndex(index)
        self._emit_active_document_changed(record.widget)

    def close_document_at_tab(self, index: int) -> bool:
        widget = self.tabs.widget(index)
        if widget is None:
            return True
        doc_id = str(widget.property("document_host_id") or "")
        return self.close_document(doc_id)

    def close_document(self, document_id: str) -> bool:
        record = self._records.get(document_id)
        if record is None:
            return True
        if not self._confirm_close(record.widget):
            return False
        self._finalize_close_record(record, delete_widget=True, confirm=False)
        return True

    def close_all_documents(self) -> bool:
        for record in list(self.documents()):
            if record.widget.property("placeholder_tab"):
                continue
            if not self.close_document(record.document_id):
                return False
        return True

    def remove_document(
        self,
        document_id: str,
        *,
        delete_widget: bool = True,
        confirm: bool = False,
    ) -> None:
        record = self._records.get(document_id)
        if record is not None:
            self._finalize_close_record(record, delete_widget=delete_widget, confirm=confirm)

    def clear_documents(self, *, delete_widgets: bool = True) -> None:
        for record in list(self.documents()):
            self._finalize_close_record(record, delete_widget=delete_widgets, confirm=False)

    def set_presentation_mode(self, mode: str) -> None:
        active_mode = "subwindows" if mode == "subwindows" else "tabs"
        if active_mode == self._mode and self.container.currentWidget() is not None:
            self.workspace.setProperty("document_presentation_mode", active_mode)
            self.workspace.setProperty("document_subwindow_mode_available", True)
            self._sync_mode_controls()
            return
        active_id = self._active_document_id
        self._moving_between_modes = True
        try:
            if active_mode == "subwindows":
                self.container.setCurrentWidget(self.mdi_area)
                for record in self.documents():
                    index = self.tabs.indexOf(record.widget)
                    if index >= 0:
                        self.tabs.removeTab(index)
                    self._add_mdi_record(record)
                if len(self.mdi_area.subWindowList()) > 1:
                    self.mdi_area.tileSubWindows()
                for record in self.documents():
                    self._show_mdi_record(record)
            else:
                for record in self.documents():
                    self._detach_mdi_record(record)
                    if self.tabs.indexOf(record.widget) < 0:
                        self._add_tab_record(record)
                self.container.setCurrentWidget(self.tabs)
        finally:
            self._moving_between_modes = False
        self._mode = active_mode
        self.workspace.setProperty("document_presentation_mode", active_mode)
        self.workspace.setProperty("document_subwindow_mode_available", True)
        for record in self.documents():
            record.widget.setProperty("document_presentation_mode", active_mode)
        self._sync_mode_controls()
        if active_id and active_id in self._records:
            self.activate_document(active_id)
        else:
            active = self.active_document()
            self._emit_active_document_changed(active)

    def save_layout_state(self) -> dict[str, Any]:
        windows: dict[str, tuple[int, int, int, int]] = {}
        for record in self.documents():
            subwindow = record.subwindow
            if subwindow is None:
                continue
            geometry = subwindow.geometry()
            windows[record.document_id] = (
                geometry.x(),
                geometry.y(),
                geometry.width(),
                geometry.height(),
            )
        return {
            "mode": self._mode,
            "active_document_id": self._active_document_id,
            "subwindows": windows,
        }

    def restore_layout_state(self, state: dict[str, Any] | None) -> None:
        if not isinstance(state, dict):
            return
        mode = str(state.get("mode") or "tabs")
        self.set_presentation_mode(mode)
        windows = state.get("subwindows")
        if isinstance(windows, dict):
            for record in self.documents():
                geometry = windows.get(record.document_id)
                if record.subwindow is not None and isinstance(geometry, (list, tuple)) and len(geometry) == 4:
                    record.subwindow.setGeometry(*(int(value) for value in geometry))
        active_id = str(state.get("active_document_id") or "")
        if active_id:
            self.activate_document(active_id)

    def _add_tab_record(self, record: DocumentRecord) -> None:
        self.tabs.addTab(record.widget, _display_title(record))

    def _add_mdi_record(self, record: DocumentRecord) -> None:
        if record.subwindow is not None:
            return
        subwindow = _create_document_subwindow(self, record)
        subwindow.setWindowTitle(_display_title(record))
        subwindow.setObjectName(f"{self.role}_document_subwindow")
        subwindow.setProperty("document_host_id", record.document_id)
        record.widget.setParent(None)
        subwindow.setWidget(record.widget)
        self.mdi_area.addSubWindow(subwindow)
        record.subwindow = subwindow
        self._show_mdi_record(record)

    def _detach_mdi_record(self, record: DocumentRecord) -> None:
        subwindow = record.subwindow
        if subwindow is None:
            return
        widget = record.widget
        self.mdi_area.removeSubWindow(subwindow)
        subwindow.hide()
        widget.setParent(None)
        subwindow.deleteLater()
        record.subwindow = None

    def _show_mdi_record(self, record: DocumentRecord) -> None:
        subwindow = record.subwindow
        if subwindow is None:
            return
        _ensure_subwindow_geometry(self.mdi_area, subwindow)
        record.widget.show()
        subwindow.showNormal()
        subwindow.show()
        subwindow.raise_()

    def _confirm_close(self, widget: Any) -> bool:
        if self._close_callback is None:
            return True
        return bool(self._close_callback(widget))

    def _finalize_close_record(
        self,
        record: DocumentRecord,
        *,
        delete_widget: bool,
        confirm: bool = True,
    ) -> None:
        if confirm and not self._confirm_close(record.widget):
            return
        self._records.pop(record.document_id, None)
        self._order = [doc_id for doc_id in self._order if doc_id != record.document_id]
        tab_index = self.tabs.indexOf(record.widget)
        if tab_index >= 0:
            self.tabs.removeTab(tab_index)
        if record.subwindow is not None:
            if not self._moving_between_modes:
                record.subwindow.setWidget(None)
            self.mdi_area.removeSubWindow(record.subwindow)
            record.subwindow.hide()
            record.subwindow.deleteLater()
            record.subwindow = None
        if delete_widget:
            _block_widget_tree_signals(record.widget)
            record.widget.deleteLater()
        active = self.active_document()
        if active is None:
            self._active_document_id = ""
        self._emit_active_document_changed(active)

    def _close_from_subwindow(self, document_id: str) -> bool:
        record = self._records.get(document_id)
        if record is None:
            return True
        if not self._confirm_close(record.widget):
            return False
        self._records.pop(record.document_id, None)
        self._order = [doc_id for doc_id in self._order if doc_id != record.document_id]
        _block_widget_tree_signals(record.widget)
        record.widget.deleteLater()
        record.subwindow = None
        active = self.active_document()
        if active is None:
            self._active_document_id = ""
        self._emit_active_document_changed(active)
        return True

    def _on_tab_active_changed(self) -> None:
        if self._mode != "tabs":
            return
        widget = self.tabs.currentWidget()
        if widget is not None:
            self._active_document_id = str(widget.property("document_host_id") or "")
        self._emit_active_document_changed(widget)

    def _on_subwindow_activated(self, subwindow: Any) -> None:
        if self._mode != "subwindows" or subwindow is None:
            return
        self._active_document_id = str(subwindow.property("document_host_id") or "")
        self._emit_active_document_changed(subwindow.widget())

    def _emit_active_document_changed(self, widget: Any | None) -> None:
        for callback in tuple(self._active_callbacks):
            callback(widget)

    def _sync_mode_controls(self) -> None:
        from PySide6.QtWidgets import QAbstractButton

        for mode, object_name in (
            ("tabs", f"{self.role}_document_mode_tabs"),
            ("subwindows", f"{self.role}_document_mode_subwindows"),
        ):
            button = self.workspace.findChild(QAbstractButton, object_name)
            if button is None:
                continue
            button.setCheckable(True)
            button.setChecked(self._mode == mode)
            button.setProperty("document_presentation_mode", self._mode)


def create_document_host(
    *,
    workspace: Any,
    role: str,
    tab_object_name: str,
    mdi_object_name: str,
    close_callback: DocumentCloseCallback | None = None,
    active_callback: DocumentActiveCallback | None = None,
) -> DocumentHost:
    """Create a per-workspace host preserving the legacy tab widget name."""

    require_qt_runtime()
    from PySide6.QtWidgets import QMdiArea, QStackedWidget, QTabWidget

    container = QStackedWidget()
    container.setObjectName(f"{role}_document_host")
    tabs = QTabWidget()
    tabs.setObjectName(tab_object_name)
    tabs.setTabsClosable(True)
    tabs.setDocumentMode(True)
    mdi_area = QMdiArea()
    mdi_area.setObjectName(mdi_object_name)
    mdi_area.setViewMode(QMdiArea.ViewMode.SubWindowView)
    container.addWidget(tabs)
    container.addWidget(mdi_area)
    return DocumentHost(
        workspace=workspace,
        role=role,
        container=container,
        tabs=tabs,
        mdi_area=mdi_area,
        close_callback=close_callback,
        active_callback=active_callback,
    )


def document_host_for_workspace(workspace: Any) -> DocumentHost | None:
    return getattr(workspace, "_document_host", None)


def document_host_for_tabs(tabs: Any) -> DocumentHost | None:
    return getattr(tabs, "_document_host", None)


def set_workspace_document_mode(workspace: Any, mode: str) -> None:
    host = document_host_for_workspace(workspace)
    if host is not None:
        host.set_presentation_mode(mode)


def _create_document_subwindow(host: DocumentHost, record: DocumentRecord) -> Any:
    from PySide6.QtWidgets import QMdiSubWindow

    class DocumentMdiSubWindow(QMdiSubWindow):
        def closeEvent(self, event: Any) -> None:  # noqa: N802 - Qt API
            if host._moving_between_modes:
                event.accept()
                return
            if host._close_from_subwindow(record.document_id):
                event.accept()
                self.deleteLater()
                return
            event.ignore()

    return DocumentMdiSubWindow()


def _ensure_subwindow_geometry(mdi_area: Any, subwindow: Any) -> None:
    size = mdi_area.viewport().size()
    available_width = int(size.width())
    available_height = int(size.height())
    if available_width <= 80 or available_height <= 80:
        return
    geometry = subwindow.geometry()
    if int(geometry.width()) >= 120 and int(geometry.height()) >= 90:
        return
    margin = 12
    width = max(320, available_width - margin * 2)
    height = max(220, available_height - margin * 2)
    subwindow.setGeometry(margin, margin, width, height)


def _document_id_for_widget(widget: Any, *, fallback_title: str) -> str:
    for property_name in ("source_path", "monitor_document_key"):
        value = widget.property(property_name)
        if value:
            return str(value)
    return f"{fallback_title}:{id(widget)}"


def _display_title(record: DocumentRecord) -> str:
    title = record.title
    clean = title[1:] if title.startswith("*") else title
    return f"*{clean}" if bool(record.widget.property("document_dirty")) else clean


def _block_widget_tree_signals(widget: Any) -> None:
    try:
        from PySide6.QtCore import QObject

        widget.blockSignals(True)
        for child in widget.findChildren(QObject):
            child.blockSignals(True)
    except RuntimeError:
        pass
