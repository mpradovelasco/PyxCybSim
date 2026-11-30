"""Project tree adapters for classified Workbench artifacts."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..app import require_qt_runtime
from ..services.artifact_registry import ArtifactKind, ArtifactRecord, ArtifactRegistry
from ..services.source_status import SourceStatus, SourceStatusInfo
from ..services.workbench_ui_config_service import (
    WorkbenchUiConfig,
    load_workbench_ui_config,
)

PROJECT_TREE_COLUMNS = ("Artifact", "Kind", "Status")

ARTIFACT_PATH_ROLE = 0x0100
ARTIFACT_KIND_ROLE = 0x0101
SOURCE_STATUS_ROLE = 0x0102
EDITABLE_SOURCE_ROLE = 0x0103
SOURCE_PATH_ROLE = 0x0104
NODE_KIND_ROLE = 0x0105
NODE_RELATIVE_PATH_ROLE = 0x0106

NODE_KIND_PROJECT = "project"
NODE_KIND_FOLDER = "folder"
NODE_KIND_ARTIFACT = "artifact"


_SOURCE_STATUS_LABELS = {
    SourceStatus.SOURCE: "source",
    SourceStatus.GENERATED: "generated",
    SourceStatus.STALE_GENERATED: "stale-generated",
    SourceStatus.DETACHED: "detached",
    SourceStatus.OUTPUT: "output",
    SourceStatus.EXTERNAL_ARTIFACT: "external",
    SourceStatus.UNKNOWN: "unknown",
}

_PROJECT_TREE_MODEL_CLASS: type[Any] | None = None


@dataclass(frozen=True)
class ProjectTreeRow:
    """Qt-independent row data for one project artifact."""

    path: Path
    relative_path: Path
    kind: ArtifactKind
    source_status: SourceStatusInfo
    status_label: str

    @property
    def editable(self) -> bool:
        """Whether the row points to an editable source artifact."""

        return self.source_status.is_editable_source


@dataclass(frozen=True)
class ProjectTreeNode:
    """Qt-independent project-tree node."""

    label: str
    node_kind: str
    relative_path: Path
    row: ProjectTreeRow | None = None
    children: tuple[ProjectTreeNode, ...] = ()

    @property
    def is_artifact(self) -> bool:
        """Whether this node represents an artifact leaf."""

        return self.node_kind == NODE_KIND_ARTIFACT


@dataclass
class _MutableTreeNode:
    label: str
    node_kind: str
    relative_path: Path
    row: ProjectTreeRow | None = None
    folders: dict[str, _MutableTreeNode] | None = None
    artifacts: list[ProjectTreeRow] | None = None

    def __post_init__(self) -> None:
        if self.folders is None:
            self.folders = {}
        if self.artifacts is None:
            self.artifacts = []


class _ProjectTreeModelItem:
    """Mutable item used internally by the Qt model."""

    def __init__(self, node: ProjectTreeNode, parent: _ProjectTreeModelItem | None = None) -> None:
        self.node = node
        self.parent = parent
        self.children: list[_ProjectTreeModelItem] = []
        self.children_loaded = False

    def row(self) -> int:
        if self.parent is None:
            return 0
        try:
            return self.parent.children.index(self)
        except ValueError:
            return 0

    def load_children(self) -> None:
        if self.children_loaded:
            return
        self.children = [_ProjectTreeModelItem(child, self) for child in self.node.children]
        self.children_loaded = True


def build_project_tree_rows(
    *,
    project_root: str | Path | None = None,
    records: tuple[ArtifactRecord, ...] | list[ArtifactRecord] | None = None,
    show_all: bool = False,
    ui_config: WorkbenchUiConfig | None = None,
    scan_scope: str = "fast",
) -> tuple[ProjectTreeRow, ...]:
    """Build stable tree rows from an artifact registry scan."""

    if records is None:
        if project_root is None:
            return ()
        records = ArtifactRegistry(Path(project_root), show_all=show_all).scan(
            scan_scope=scan_scope,
        )
    rows = []
    for record in records:
        if ui_config is not None:
            style = ui_config.style_for(
                suffix=record.path.suffix,
                artifact_kind=record.kind.value,
            )
            if not style.visible:
                continue
        rows.append(
            ProjectTreeRow(
                path=record.path,
                relative_path=record.relative_path,
                kind=record.kind,
                source_status=record.source_status,
                status_label=source_status_label(record.source_status),
            )
        )
    return tuple(sorted(rows, key=lambda row: row.relative_path.as_posix().lower()))


def build_project_tree_plan(
    *,
    project_root: str | Path | None = None,
    records: tuple[ArtifactRecord, ...] | list[ArtifactRecord] | None = None,
    show_all: bool = False,
    ui_config: WorkbenchUiConfig | None = None,
    scan_scope: str = "fast",
) -> ProjectTreeNode:
    """Build a root/folder/artifact tree plan from classified artifacts."""

    root_label = "Project" if project_root is None else Path(project_root).name
    root = _MutableTreeNode(root_label, NODE_KIND_PROJECT, Path(""))
    for row in build_project_tree_rows(
        project_root=project_root,
        records=records,
        show_all=show_all,
        ui_config=ui_config,
        scan_scope=scan_scope,
    ):
        parent = root
        parts = row.relative_path.parts
        for index, part in enumerate(parts[:-1], start=1):
            folders = parent.folders
            if folders is None:
                folders = {}
                parent.folders = folders
            parent = folders.setdefault(
                part,
                _MutableTreeNode(
                    label=part,
                    node_kind=NODE_KIND_FOLDER,
                    relative_path=Path(*parts[:index]),
                ),
            )
        artifacts = parent.artifacts
        if artifacts is None:
            artifacts = []
            parent.artifacts = artifacts
        artifacts.append(row)
    return _freeze_tree_node(root)


def source_status_label(info: SourceStatusInfo) -> str:
    """Return a stable user-visible label for a source-status value."""

    return _SOURCE_STATUS_LABELS.get(info.status, SourceStatus.UNKNOWN.value)


def count_project_tree_nodes(node: ProjectTreeNode) -> int:
    """Return the number of nodes in a Qt-independent tree plan."""

    return 1 + sum(count_project_tree_nodes(child) for child in node.children)


def _project_tree_model_class() -> type[Any]:
    """Return the native Qt project-tree model class, creating it lazily."""

    global _PROJECT_TREE_MODEL_CLASS
    if _PROJECT_TREE_MODEL_CLASS is not None:
        return _PROJECT_TREE_MODEL_CLASS

    require_qt_runtime()
    from PySide6.QtCore import QAbstractItemModel, QModelIndex, Qt
    from PySide6.QtGui import QColor
    from PySide6.QtWidgets import QApplication

    class ProjectTreeModel(QAbstractItemModel):
        """Native Qt model for Workbench project artifacts."""

        def __init__(self, root_node: ProjectTreeNode, *, ui_config: WorkbenchUiConfig) -> None:
            super().__init__()
            self.setObjectName("project_tree_model")
            self._root_item = _ProjectTreeModelItem(root_node)
            self._ui_config = ui_config
            self._incremental_update_count = 0
            self._reset_count = 0
            self.setProperty("project_tree_model_kind", "qabstract_item_model")
            self.setProperty("project_tree_model_lazy_loading", True)
            self.setProperty("project_tree_incremental_update_count", 0)
            self.setProperty("project_tree_model_reset_count", 0)
            self.setProperty("last_project_tree_model_update", "initial")

        def columnCount(self, parent: QModelIndex | None = None) -> int:  # noqa: N802 - Qt API
            return len(PROJECT_TREE_COLUMNS)

        def rowCount(self, parent: QModelIndex | None = None) -> int:  # noqa: N802 - Qt API
            parent = QModelIndex() if parent is None else parent
            if parent.isValid() and parent.column() > 0:
                return 0
            if not parent.isValid():
                return 1
            item = self._item_from_index(parent)
            return len(item.children) if item is not None and item.children_loaded else 0

        def index(  # noqa: N802 - Qt API
            self,
            row: int,
            column: int,
            parent: QModelIndex | None = None,
        ) -> QModelIndex:
            parent = QModelIndex() if parent is None else parent
            if row < 0 or column < 0 or column >= len(PROJECT_TREE_COLUMNS):
                return QModelIndex()
            if not parent.isValid():
                return self.createIndex(row, column, self._root_item) if row == 0 else QModelIndex()
            parent_item = self._item_from_index(parent)
            if parent_item is None:
                return QModelIndex()
            if row >= len(parent_item.children):
                return QModelIndex()
            return self.createIndex(row, column, parent_item.children[row])

        def parent(self, index: QModelIndex) -> QModelIndex:  # noqa: N802 - Qt API
            if not index.isValid():
                return QModelIndex()
            item = self._item_from_index(index)
            if item is None or item.parent is None:
                return QModelIndex()
            return self._index_for_item(item.parent)

        def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:  # noqa: N802 - Qt API
            if not index.isValid():
                return None
            item = self._item_from_index(index)
            if item is None:
                return None
            node = item.node
            column = index.column()
            if role == Qt.ItemDataRole.DisplayRole:
                return _node_display_text(node, column)
            if role == Qt.ItemDataRole.ToolTipRole:
                if column == 0:
                    return _tree_item_tooltip(node)
                return _node_display_text(node, column)
            if role == Qt.ItemDataRole.ForegroundRole and column == 0:
                return QColor(_style_for_node(node, self._ui_config).color)
            if role == Qt.ItemDataRole.DecorationRole and column == 0:
                return _standard_icon(_style_for_node(node, self._ui_config).icon_key, QApplication.style())
            if column != 0:
                return None
            return _node_role_data(node, role)

        def headerData(  # noqa: N802 - Qt API
            self,
            section: int,
            orientation: Qt.Orientation,
            role: int = Qt.ItemDataRole.DisplayRole,
        ) -> Any:
            if (
                orientation == Qt.Orientation.Horizontal
                and role == Qt.ItemDataRole.DisplayRole
                and 0 <= section < len(PROJECT_TREE_COLUMNS)
            ):
                return PROJECT_TREE_COLUMNS[section]
            return None

        def flags(self, index: QModelIndex) -> Qt.ItemFlag:  # noqa: N802 - Qt API
            if not index.isValid():
                return Qt.ItemFlag.NoItemFlags
            return Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable

        def hasChildren(self, parent: QModelIndex | None = None) -> bool:  # noqa: N802 - Qt API
            parent = QModelIndex() if parent is None else parent
            if not parent.isValid():
                return True
            item = self._item_from_index(parent)
            return bool(item is not None and item.node.children)

        def canFetchMore(self, parent: QModelIndex) -> bool:  # noqa: N802 - Qt API
            if not parent.isValid():
                return False
            item = self._item_from_index(parent)
            return bool(item is not None and not item.children_loaded and item.node.children)

        def fetchMore(self, parent: QModelIndex) -> None:  # noqa: N802 - Qt API
            item = self._item_from_index(parent)
            if item is None or item.children_loaded or not item.node.children:
                return
            self.beginInsertRows(parent, 0, len(item.node.children) - 1)
            item.load_children()
            self.endInsertRows()

        def update_root_node(self, root_node: ProjectTreeNode, *, ui_config: WorkbenchUiConfig) -> None:
            """Synchronize a new tree plan into the existing model."""

            self._ui_config = ui_config
            if _node_key(self._root_item.node) != _node_key(root_node):
                self.beginResetModel()
                self._root_item = _ProjectTreeModelItem(root_node)
                self.endResetModel()
                self._reset_count += 1
                self.setProperty("project_tree_model_reset_count", self._reset_count)
                self.setProperty("last_project_tree_model_update", "root_reset")
                return
            self._sync_item(self._root_item, root_node)
            self._incremental_update_count += 1
            self.setProperty("project_tree_incremental_update_count", self._incremental_update_count)
            self.setProperty("last_project_tree_model_update", "incremental_sync")

        def _item_from_index(self, index: QModelIndex) -> _ProjectTreeModelItem | None:
            if not index.isValid():
                return None
            item = index.internalPointer()
            return item if isinstance(item, _ProjectTreeModelItem) else None

        def _index_for_item(self, item: _ProjectTreeModelItem, column: int = 0) -> QModelIndex:
            return self.createIndex(item.row(), column, item)

        def _sync_item(self, item: _ProjectTreeModelItem, node: ProjectTreeNode) -> None:
            item.node = node
            self._emit_item_changed(item)
            if item.children_loaded:
                self._sync_children(item)

        def _sync_children(self, parent_item: _ProjectTreeModelItem) -> None:
            parent_index = self._index_for_item(parent_item)
            target_nodes = list(parent_item.node.children)
            target_keys = {_node_key(node) for node in target_nodes}
            for row in range(len(parent_item.children) - 1, -1, -1):
                if _node_key(parent_item.children[row].node) not in target_keys:
                    self.beginRemoveRows(parent_index, row, row)
                    del parent_item.children[row]
                    self.endRemoveRows()
            for target_row, target_node in enumerate(target_nodes):
                target_key = _node_key(target_node)
                if target_row < len(parent_item.children) and _node_key(parent_item.children[target_row].node) == target_key:
                    self._sync_item(parent_item.children[target_row], target_node)
                    continue
                existing_row = _find_child_row(parent_item.children, target_key, start=target_row + 1)
                if existing_row is not None:
                    self.beginMoveRows(parent_index, existing_row, existing_row, parent_index, target_row)
                    child = parent_item.children.pop(existing_row)
                    parent_item.children.insert(target_row, child)
                    self.endMoveRows()
                    self._sync_item(child, target_node)
                    continue
                self.beginInsertRows(parent_index, target_row, target_row)
                parent_item.children.insert(target_row, _ProjectTreeModelItem(target_node, parent_item))
                self.endInsertRows()

        def _emit_item_changed(self, item: _ProjectTreeModelItem) -> None:
            left = self._index_for_item(item, 0)
            right = self._index_for_item(item, len(PROJECT_TREE_COLUMNS) - 1)
            self.dataChanged.emit(left, right)

    _PROJECT_TREE_MODEL_CLASS = ProjectTreeModel
    return ProjectTreeModel


def _node_key(node: ProjectTreeNode) -> tuple[str, str]:
    return (node.node_kind, node.relative_path.as_posix())


def _find_child_row(
    children: list[_ProjectTreeModelItem],
    key: tuple[str, str],
    *,
    start: int,
) -> int | None:
    for row in range(start, len(children)):
        if _node_key(children[row].node) == key:
            return row
    return None


def _node_display_text(node: ProjectTreeNode, column: int) -> str:
    if column == 0:
        return node.label
    if node.row is None:
        return node.node_kind if column == 1 else ""
    if column == 1:
        return node.row.kind.value
    if column == 2:
        return node.row.status_label
    return ""


def _node_role_data(node: ProjectTreeNode, role: int) -> Any:
    if role == NODE_KIND_ROLE:
        return node.node_kind
    if role == NODE_RELATIVE_PATH_ROLE:
        return node.relative_path.as_posix()
    if node.row is None:
        return None
    row = node.row
    if role == ARTIFACT_PATH_ROLE:
        return str(row.path)
    if role == ARTIFACT_KIND_ROLE:
        return row.kind.value
    if role == SOURCE_STATUS_ROLE:
        return row.source_status.status.value
    if role == EDITABLE_SOURCE_ROLE:
        return row.editable
    if role == SOURCE_PATH_ROLE:
        return "" if row.source_status.source_path is None else str(row.source_status.source_path)
    return None


def _style_for_node(node: ProjectTreeNode, ui_config: WorkbenchUiConfig) -> Any:
    if node.row is None:
        return ui_config.style_for(suffix="", artifact_kind=node.node_kind)
    return ui_config.style_for(
        suffix=node.row.path.suffix,
        artifact_kind=node.row.kind.value,
    )


def node_kind_from_item(item: Any) -> str | None:
    """Return a tree item's node kind, if present."""

    if item is None:
        return None
    value = project_tree_item_data(item, NODE_KIND_ROLE)
    return value if isinstance(value, str) else None


def node_relative_path_from_item(item: Any) -> Path | None:
    """Return a tree item's project-relative path, if present."""

    if item is None:
        return None
    path_text = project_tree_item_data(item, NODE_RELATIVE_PATH_ROLE)
    if path_text is None:
        return None
    return Path(str(path_text))


def artifact_path_from_item(item: Any) -> Path | None:
    """Return the artifact path for a leaf item, or ``None`` for non-artifact rows."""

    if item is None:
        return None
    if project_tree_item_data(item, NODE_KIND_ROLE) != NODE_KIND_ARTIFACT:
        return None
    path_text = project_tree_item_data(item, ARTIFACT_PATH_ROLE)
    if not path_text:
        return None
    return Path(path_text)


def project_tree_item_data(item: Any, role: int, *, column: int = 0) -> Any:
    """Read item/model-index data without exposing the Qt tree implementation."""

    if item is None:
        return None
    if _looks_like_model_index(item):
        if not item.isValid():
            return None
        index = _sibling_index(item, column)
        return index.data(role) if index.isValid() else None
    try:
        return item.data(column, role)
    except TypeError:
        return item.data(role)


def project_tree_item_text(item: Any, column: int = 0) -> str:
    """Return display text for a project-tree item or model index."""

    if item is None:
        return ""
    if _looks_like_model_index(item):
        if not item.isValid():
            return ""
        index = _sibling_index(item, column)
        value = index.data() if index.isValid() else ""
        return "" if value is None else str(value)
    return str(item.text(column))


def project_tree_current_item(tree: Any) -> Any | None:
    """Return the current project-tree item/index."""

    if hasattr(tree, "currentIndex") and not hasattr(tree, "currentItem"):
        index = tree.currentIndex()
        return index if index.isValid() else None
    item = tree.currentItem()
    return item if item is not None else None


def set_project_tree_current_item(tree: Any, item: Any) -> None:
    """Set the current project-tree item/index."""

    if item is None:
        return
    if _looks_like_model_index(item):
        tree.setCurrentIndex(item)
    else:
        tree.setCurrentItem(item)


def project_tree_item_at(tree: Any, point: Any) -> Any | None:
    """Return the project-tree item/index at a viewport point."""

    if hasattr(tree, "indexAt") and not hasattr(tree, "itemAt"):
        index = tree.indexAt(point)
        return index if index.isValid() else None
    item = tree.itemAt(point)
    return item if item is not None else None


def project_tree_item_child_count(tree: Any, item: Any) -> int:
    """Return the child count for an item/index, loading the model branch if needed."""

    if item is None:
        return 0
    if _looks_like_model_index(item):
        _ensure_index_children_loaded(item)
        return item.model().rowCount(item)
    return int(item.childCount())


def project_tree_item_is_expanded(tree: Any, item: Any) -> bool:
    """Return whether an item/index is expanded."""

    if item is None:
        return False
    if _looks_like_model_index(item):
        return bool(tree.isExpanded(item))
    return bool(item.isExpanded())


def set_project_tree_item_expanded(tree: Any, item: Any, expanded: bool) -> None:
    """Expand or collapse an item/index."""

    if item is None:
        return
    if _looks_like_model_index(item):
        if expanded:
            _ensure_index_children_loaded(item)
        tree.setExpanded(item, expanded)
    else:
        item.setExpanded(expanded)


def set_project_tree_item_expanded_recursive(tree: Any, item: Any, expanded: bool) -> None:
    """Expand or collapse an item/index and all descendants."""

    if item is None:
        return
    set_project_tree_item_expanded(tree, item, expanded)
    if _looks_like_model_index(item):
        _ensure_index_children_loaded(item)
        model = item.model()
        for row in range(model.rowCount(item)):
            set_project_tree_item_expanded_recursive(tree, model.index(row, 0, item), expanded)
        return
    for index in range(item.childCount()):
        set_project_tree_item_expanded_recursive(tree, item.child(index), expanded)


def create_project_tree(
    *,
    project_root: str | Path | None = None,
    records: tuple[ArtifactRecord, ...] | list[ArtifactRecord] | None = None,
    show_all: bool = False,
    snapshot_cache: Any | None = None,
) -> Any:
    """Create a populated project tree when a project root is available."""

    require_qt_runtime()
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QAbstractItemView, QTreeView

    tree = QTreeView()
    tree.setObjectName("project_tree")
    tree.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    tree.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    tree.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    tree.setTextElideMode(Qt.TextElideMode.ElideMiddle)
    tree.setIndentation(16)
    tree.setUniformRowHeights(True)
    tree.setAnimated(False)
    tree.setItemsExpandable(True)
    tree.setExpandsOnDoubleClick(False)
    tree.setRootIsDecorated(True)
    tree.setMinimumWidth(170)
    tree.setAccessibleName("Project files")
    tree.setProperty("tree_column_policy", "interactive_elided")
    tree.setProperty("project_tree_model_type", "qabstract_item_model")
    tree.setProperty("project_tree_model_lazy_loading", True)
    tree.setProperty("project_tree_update_strategy", "snapshot_cache_incremental_sync")
    tree.setProperty("show_all_project_files", show_all)
    ui_config = load_workbench_ui_config(project_root)
    tree.setProperty("workbench_ui_filter_mode", "show_all" if show_all else "standard")
    tree.setProperty(
        "workbench_ui_config_path",
        "" if ui_config.config_path is None else str(ui_config.config_path),
    )
    tree.setProperty("workbench_ui_config_loaded", ui_config.loaded)
    tree.setProperty("workbench_ui_default_hidden_paths", tuple(ui_config.default_hidden_paths))
    tree.setProperty("workbench_ui_config_diagnostics", tuple(ui_config.diagnostics))
    tree.setToolTip(
        "Filter: "
        + ("Show All" if show_all else "Standard")
        + ". Config: "
        + (str(ui_config.config_path) if ui_config.config_path is not None else "built-in defaults")
    )
    initial_scan_scope = "full" if show_all else "standard"
    if snapshot_cache is not None and records is None:
        summary = snapshot_cache.refresh(
            show_all=show_all,
            scan_scope=initial_scan_scope,
            full_rescan=True,
            defer_expensive=False,
        )
        records = summary.records
        tree.setProperty("project_tree_cache_enabled", True)
        tree.setProperty("last_project_refresh_scope", summary.scan_scope)
        tree.setProperty("last_project_refresh_reused_count", summary.reused_count)
        tree.setProperty("last_project_refresh_added_count", summary.added_count)
        tree.setProperty("last_project_refresh_removed_count", summary.removed_count)
        tree.setProperty("last_project_refresh_deferred_count", summary.deferred_count)
        tree.setProperty("last_project_refresh_changed_count", summary.changed_count)
        tree.setProperty("last_project_refresh_cache_scope", summary.refresh_scope)
    else:
        tree.setProperty("project_tree_cache_enabled", False)
    populate_project_tree(
        tree,
        project_root=project_root,
        records=records,
        show_all=show_all,
        ui_config=ui_config,
        scan_scope=initial_scan_scope,
    )
    configure_project_tree_columns(tree)
    return tree


def configure_project_tree_columns(tree: Any) -> None:
    """Configure tree columns for stable user-controlled sizing."""

    require_qt_runtime()
    from PySide6.QtWidgets import QHeaderView

    header = tree.header()
    header.setStretchLastSection(False)
    header.setSectionsMovable(False)
    header.setMinimumSectionSize(48)
    for column in range(_project_tree_column_count(tree)):
        header.setSectionResizeMode(column, QHeaderView.ResizeMode.Interactive)
    reset_project_tree_column_widths(tree)


def reset_project_tree_column_widths(tree: Any) -> None:
    """Restore stable default project-tree column widths."""

    widths = (230, 108, 96)
    for column, width in enumerate(widths):
        if column < _project_tree_column_count(tree):
            tree.setColumnWidth(column, width)


def populate_project_tree(
    tree: Any,
    *,
    project_root: str | Path | None = None,
    records: tuple[ArtifactRecord, ...] | list[ArtifactRecord] | None = None,
    root_node: ProjectTreeNode | None = None,
    show_all: bool = False,
    ui_config: WorkbenchUiConfig | None = None,
    scan_scope: str = "fast",
) -> Any:
    """Synchronize an existing project tree with the current project-tree plan."""

    require_qt_runtime()

    active_config = ui_config or load_workbench_ui_config(project_root)
    filter_mode = _filter_mode(show_all=show_all, scan_scope=scan_scope)
    tree.setProperty("show_all_project_files", show_all)
    tree.setProperty("workbench_ui_filter_mode", filter_mode)
    tree.setProperty(
        "workbench_ui_config_path",
        "" if active_config.config_path is None else str(active_config.config_path),
    )
    tree.setProperty("workbench_ui_config_loaded", active_config.loaded)
    tree.setProperty("workbench_ui_default_hidden_paths", tuple(active_config.default_hidden_paths))
    tree.setProperty("workbench_ui_config_diagnostics", tuple(active_config.diagnostics))
    tree.setToolTip(
        "Filter: "
        + _filter_label(filter_mode)
        + ". Config: "
        + (str(active_config.config_path) if active_config.config_path is not None else "built-in defaults")
    )
    if root_node is None:
        root_node = build_project_tree_plan(
            project_root=project_root,
            records=records,
            show_all=show_all,
            ui_config=active_config,
            scan_scope=scan_scope,
        )
    model_class = _project_tree_model_class()
    current_model = tree.model()
    if isinstance(current_model, model_class):
        current_model.update_root_node(root_node, ui_config=active_config)
        tree.setProperty("project_tree_last_model_update", current_model.property("last_project_tree_model_update"))
    else:
        current_model = model_class(root_node, ui_config=active_config)
        tree.setModel(current_model)
        tree.setProperty("project_tree_last_model_update", "initial")
    tree.setProperty("project_tree_model_type", "qabstract_item_model")
    tree.setProperty("project_tree_model_lazy_loading", True)
    tree.setProperty("project_tree_update_strategy", "snapshot_cache_incremental_sync")
    tree.setProperty(
        "project_tree_incremental_update_count",
        current_model.property("project_tree_incremental_update_count"),
    )
    tree.setProperty("project_tree_model_reset_count", current_model.property("project_tree_model_reset_count"))
    _expand_initial_project_tree_items(tree)
    return _project_tree_root_index(tree)


def _freeze_tree_node(node: _MutableTreeNode) -> ProjectTreeNode:
    folders = tuple(
        _freeze_tree_node(child)
        for child in sorted(
            (node.folders or {}).values(),
            key=lambda child: child.relative_path.as_posix().lower(),
        )
    )
    artifacts = tuple(
        ProjectTreeNode(
            label=row.relative_path.name,
            node_kind=NODE_KIND_ARTIFACT,
            relative_path=row.relative_path,
            row=row,
        )
        for row in sorted(
            node.artifacts or [],
            key=lambda row: row.relative_path.as_posix().lower(),
        )
    )
    return ProjectTreeNode(
        label=node.label,
        node_kind=node.node_kind,
        relative_path=node.relative_path,
        row=node.row,
        children=folders + artifacts,
    )


def _project_tree_column_count(tree: Any) -> int:
    model = tree.model() if hasattr(tree, "model") else None
    if model is not None:
        return int(model.columnCount())
    return int(tree.columnCount())


def _filter_mode(*, show_all: bool, scan_scope: str) -> str:
    if show_all:
        return "show_all"
    if scan_scope == "advanced":
        return "advanced"
    return "standard"


def _filter_label(mode: str) -> str:
    return {
        "advanced": "Advanced",
        "show_all": "Show All",
        "standard": "Standard",
    }.get(mode, "Standard")


def _expand_initial_project_tree_items(tree: Any) -> None:
    root_index = _project_tree_root_index(tree)
    if not _looks_like_model_index(root_index) or not root_index.isValid():
        return
    set_project_tree_item_expanded(tree, root_index, True)
    model = root_index.model()
    for row in range(model.rowCount(root_index)):
        child = model.index(row, 0, root_index)
        if project_tree_item_data(child, NODE_KIND_ROLE) == NODE_KIND_FOLDER:
            set_project_tree_item_expanded(tree, child, True)


def _project_tree_root_index(tree: Any) -> Any:
    model = tree.model() if hasattr(tree, "model") else None
    if model is None:
        return None
    try:
        from PySide6.QtCore import QModelIndex

        return model.index(0, 0, QModelIndex())
    except (ImportError, RuntimeError):  # pragma: no cover - defensive Qt boundary
        return None


def expanded_relative_paths(tree: Any) -> tuple[str, ...]:
    """Return project-relative paths for expanded nodes."""

    if hasattr(tree, "model") and not hasattr(tree, "topLevelItem"):
        root = _project_tree_root_index(tree)
        if not _looks_like_model_index(root) or not root.isValid():
            return ()
        values: list[str] = []

        def walk(index: Any) -> None:
            if tree.isExpanded(index):
                relative_path = project_tree_item_data(index, NODE_RELATIVE_PATH_ROLE)
                values.append("" if relative_path is None else str(relative_path))
                _ensure_index_children_loaded(index)
                model = index.model()
                for row in range(model.rowCount(index)):
                    walk(model.index(row, 0, index))

        walk(root)
        return tuple(values)

    root = tree.topLevelItem(0)
    if root is None:
        return ()
    values: list[str] = []
    for item in _walk_items(root):
        if item.isExpanded():
            relative_path = project_tree_item_data(item, NODE_RELATIVE_PATH_ROLE)
            values.append("" if relative_path is None else str(relative_path))
    return tuple(values)


def restore_expanded_relative_paths(tree: Any, values: tuple[str, ...] | list[str]) -> None:
    """Restore expanded nodes by project-relative path."""

    wanted = set(values)
    if hasattr(tree, "model") and not hasattr(tree, "topLevelItem"):
        root = _project_tree_root_index(tree)
        if not _looks_like_model_index(root) or not root.isValid():
            return

        def walk(index: Any) -> None:
            relative_path = project_tree_item_data(index, NODE_RELATIVE_PATH_ROLE)
            key = "" if relative_path is None else str(relative_path)
            should_expand = key in wanted
            set_project_tree_item_expanded(tree, index, should_expand)
            if should_expand:
                model = index.model()
                for row in range(model.rowCount(index)):
                    walk(model.index(row, 0, index))

        walk(root)
        return

    root = tree.topLevelItem(0)
    if root is None:
        return
    for item in _walk_items(root):
        relative_path = project_tree_item_data(item, NODE_RELATIVE_PATH_ROLE)
        key = "" if relative_path is None else str(relative_path)
        item.setExpanded(key in wanted)


def select_relative_path(tree: Any, relative_path: str | Path | None) -> bool:
    """Select a node by project-relative path."""

    if relative_path is None:
        return False
    target = Path(relative_path).as_posix()
    if hasattr(tree, "model") and not hasattr(tree, "topLevelItem"):
        root = _project_tree_root_index(tree)
        if not _looks_like_model_index(root) or not root.isValid():
            return False

        def walk(index: Any) -> bool:
            value = project_tree_item_data(index, NODE_RELATIVE_PATH_ROLE)
            if value is not None and Path(str(value)).as_posix() == target:
                tree.setCurrentIndex(index)
                return True
            _ensure_index_children_loaded(index)
            model = index.model()
            return any(walk(model.index(row, 0, index)) for row in range(model.rowCount(index)))

        return walk(root)

    root = tree.topLevelItem(0)
    if root is None:
        return False
    for item in _walk_items(root):
        value = project_tree_item_data(item, NODE_RELATIVE_PATH_ROLE)
        if value is not None and Path(str(value)).as_posix() == target:
            tree.setCurrentItem(item)
            return True
    return False


def _walk_items(item: Any):
    yield item
    for index in range(item.childCount()):
        yield from _walk_items(item.child(index))


def _looks_like_model_index(item: Any) -> bool:
    return bool(
        item is not None
        and hasattr(item, "isValid")
        and hasattr(item, "model")
        and callable(item.model)
    )


def _sibling_index(index: Any, column: int) -> Any:
    if hasattr(index, "siblingAtColumn"):
        return index.siblingAtColumn(column)
    return index.model().index(index.row(), column, index.parent())


def _ensure_index_children_loaded(index: Any) -> None:
    if not _looks_like_model_index(index) or not index.isValid():
        return
    model = index.model()
    while model.canFetchMore(index):
        model.fetchMore(index)


def _tree_item_tooltip(node: ProjectTreeNode) -> str:
    if node.row is None:
        path = node.relative_path.as_posix() or node.label
        return f"{node.node_kind}: {path}\nDouble-click to expand/collapse; right-click for refresh/filter actions."
    row = node.row
    lines = [
        row.relative_path.as_posix(),
        f"type: {row.kind.value}",
        f"status: {row.status_label}",
    ]
    if row.source_status.source_path is not None:
        lines.append(f"source: {row.source_status.source_path}")
    return "\n".join(lines)


def _standard_icon(icon_key: str, style: Any) -> Any:
    from PySide6.QtWidgets import QStyle

    icon_map = {
        "builder": QStyle.StandardPixmap.SP_FileDialogDetailedView,
        "external": QStyle.StandardPixmap.SP_DriveNetIcon,
        "file": QStyle.StandardPixmap.SP_FileIcon,
        "folder": QStyle.StandardPixmap.SP_DirIcon,
        "generated": QStyle.StandardPixmap.SP_FileLinkIcon,
        "json": QStyle.StandardPixmap.SP_FileDialogInfoView,
        "model": QStyle.StandardPixmap.SP_ComputerIcon,
        "notebook": QStyle.StandardPixmap.SP_FileDialogContentsView,
        "project": QStyle.StandardPixmap.SP_DirHomeIcon,
        "python": QStyle.StandardPixmap.SP_FileIcon,
        "table": QStyle.StandardPixmap.SP_FileDialogListView,
    }
    return style.standardIcon(icon_map.get(icon_key, QStyle.StandardPixmap.SP_FileIcon))
