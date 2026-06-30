"""Project tree adapters for classified Workbench artifacts."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..app import require_qt_runtime
from ..services.artifact_registry import ArtifactKind, ArtifactRecord, ArtifactRegistry
from ..services.source_status import SourceStatus, SourceStatusInfo
from ..services.workbench_ui_config_service import WorkbenchUiConfig, load_workbench_ui_config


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
    children: tuple["ProjectTreeNode", ...] = ()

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
    folders: dict[str, "_MutableTreeNode"] | None = None
    artifacts: list[ProjectTreeRow] | None = None

    def __post_init__(self) -> None:
        if self.folders is None:
            self.folders = {}
        if self.artifacts is None:
            self.artifacts = []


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


def node_kind_from_item(item: Any) -> str | None:
    """Return a tree item's node kind, if present."""

    if item is None:
        return None
    value = item.data(0, NODE_KIND_ROLE)
    return value if isinstance(value, str) else None


def node_relative_path_from_item(item: Any) -> Path | None:
    """Return a tree item's project-relative path, if present."""

    if item is None:
        return None
    path_text = item.data(0, NODE_RELATIVE_PATH_ROLE)
    if path_text is None:
        return None
    return Path(str(path_text))


def artifact_path_from_item(item: Any) -> Path | None:
    """Return the artifact path for a leaf item, or ``None`` for non-artifact rows."""

    if item is None:
        return None
    if item.data(0, NODE_KIND_ROLE) != NODE_KIND_ARTIFACT:
        return None
    path_text = item.data(0, ARTIFACT_PATH_ROLE)
    if not path_text:
        return None
    return Path(path_text)


def create_project_tree(
    *,
    project_root: str | Path | None = None,
    records: tuple[ArtifactRecord, ...] | list[ArtifactRecord] | None = None,
    show_all: bool = False,
) -> Any:
    """Create a populated project tree when a project root is available."""

    require_qt_runtime()
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QHeaderView
    from PySide6.QtWidgets import QTreeWidget

    tree = QTreeWidget()
    tree.setObjectName("project_tree")
    tree.setHeaderLabels(["Artifact", "Kind", "Status"])
    tree.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    tree.setTextElideMode(Qt.TextElideMode.ElideMiddle)
    tree.setIndentation(16)
    tree.setUniformRowHeights(True)
    tree.setAnimated(False)
    tree.setMinimumWidth(220)
    tree.setProperty("tree_column_policy", "interactive_elided")
    configure_project_tree_columns(tree)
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
    populate_project_tree(
        tree,
        project_root=project_root,
        records=records,
        show_all=show_all,
        ui_config=ui_config,
        scan_scope="full" if show_all else "standard",
    )
    tree.itemDoubleClicked.connect(lambda item, _column: _toggle_expandable_item(item))
    return tree


def configure_project_tree_columns(tree: Any) -> None:
    """Configure tree columns for stable user-controlled sizing."""

    require_qt_runtime()
    from PySide6.QtWidgets import QHeaderView

    header = tree.header()
    header.setStretchLastSection(False)
    header.setSectionsMovable(False)
    header.setMinimumSectionSize(48)
    for column in range(tree.columnCount()):
        header.setSectionResizeMode(column, QHeaderView.ResizeMode.Interactive)
    reset_project_tree_column_widths(tree)


def reset_project_tree_column_widths(tree: Any) -> None:
    """Restore stable default project-tree column widths."""

    widths = (230, 108, 96)
    for column, width in enumerate(widths):
        if column < tree.columnCount():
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
    """Populate an existing QTreeWidget with the current project-tree plan."""

    require_qt_runtime()

    active_config = ui_config or load_workbench_ui_config(project_root)
    tree.setProperty("show_all_project_files", show_all)
    tree.setProperty("workbench_ui_filter_mode", "show_all" if show_all else "standard")
    tree.setProperty(
        "workbench_ui_config_path",
        "" if active_config.config_path is None else str(active_config.config_path),
    )
    tree.setProperty("workbench_ui_config_loaded", active_config.loaded)
    tree.setProperty("workbench_ui_default_hidden_paths", tuple(active_config.default_hidden_paths))
    tree.setProperty("workbench_ui_config_diagnostics", tuple(active_config.diagnostics))
    tree.setToolTip(
        "Filter: "
        + ("Show All" if show_all else "Standard")
        + ". Config: "
        + (str(active_config.config_path) if active_config.config_path is not None else "built-in defaults")
    )
    tree.clear()
    if root_node is None:
        root_node = build_project_tree_plan(
            project_root=project_root,
            records=records,
            show_all=show_all,
            ui_config=active_config,
            scan_scope=scan_scope,
        )
    root_item = _create_tree_item(root_node, ui_config=active_config)
    tree.addTopLevelItem(root_item)
    tree.expandItem(root_item)
    for index in range(root_item.childCount()):
        child = root_item.child(index)
        if child.data(0, NODE_KIND_ROLE) == NODE_KIND_FOLDER:
            tree.expandItem(child)
    return root_item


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


def _create_tree_item(node: ProjectTreeNode, *, ui_config: WorkbenchUiConfig) -> Any:
    from PySide6.QtGui import QColor
    from PySide6.QtWidgets import QApplication
    from PySide6.QtWidgets import QTreeWidgetItem

    if node.row is None:
        item = QTreeWidgetItem([node.label, node.node_kind, ""])
        item.setData(0, NODE_KIND_ROLE, node.node_kind)
        item.setData(0, NODE_RELATIVE_PATH_ROLE, node.relative_path.as_posix())
        style = ui_config.style_for(suffix="", artifact_kind=node.node_kind)
    else:
        row = node.row
        item = QTreeWidgetItem([node.label, row.kind.value, row.status_label])
        item.setData(0, NODE_KIND_ROLE, NODE_KIND_ARTIFACT)
        item.setData(0, NODE_RELATIVE_PATH_ROLE, row.relative_path.as_posix())
        item.setData(0, ARTIFACT_PATH_ROLE, str(row.path))
        item.setData(0, ARTIFACT_KIND_ROLE, row.kind.value)
        item.setData(0, SOURCE_STATUS_ROLE, row.source_status.status.value)
        item.setData(0, EDITABLE_SOURCE_ROLE, row.editable)
        source_path = row.source_status.source_path
        item.setData(0, SOURCE_PATH_ROLE, "" if source_path is None else str(source_path))
        style = ui_config.style_for(
            suffix=row.path.suffix,
            artifact_kind=row.kind.value,
        )
    item.setToolTip(0, _tree_item_tooltip(node))
    item.setToolTip(1, item.text(1))
    item.setToolTip(2, item.text(2))
    item.setForeground(0, QColor(style.color))
    item.setIcon(0, _standard_icon(style.icon_key, QApplication.style()))
    for child_node in node.children:
        item.addChild(_create_tree_item(child_node, ui_config=ui_config))
    return item


def _toggle_expandable_item(item: Any) -> None:
    if node_kind_from_item(item) not in {NODE_KIND_PROJECT, NODE_KIND_FOLDER}:
        return
    item.setExpanded(not item.isExpanded())


def expanded_relative_paths(tree: Any) -> tuple[str, ...]:
    """Return project-relative paths for expanded nodes."""

    root = tree.topLevelItem(0)
    if root is None:
        return ()
    values: list[str] = []
    for item in _walk_items(root):
        if item.isExpanded():
            relative_path = item.data(0, NODE_RELATIVE_PATH_ROLE)
            values.append("" if relative_path is None else str(relative_path))
    return tuple(values)


def restore_expanded_relative_paths(tree: Any, values: tuple[str, ...] | list[str]) -> None:
    """Restore expanded nodes by project-relative path."""

    wanted = set(values)
    root = tree.topLevelItem(0)
    if root is None:
        return
    for item in _walk_items(root):
        relative_path = item.data(0, NODE_RELATIVE_PATH_ROLE)
        key = "" if relative_path is None else str(relative_path)
        item.setExpanded(key in wanted)


def select_relative_path(tree: Any, relative_path: str | Path | None) -> bool:
    """Select a node by project-relative path."""

    if relative_path is None:
        return False
    target = Path(relative_path).as_posix()
    root = tree.topLevelItem(0)
    if root is None:
        return False
    for item in _walk_items(root):
        value = item.data(0, NODE_RELATIVE_PATH_ROLE)
        if value is not None and Path(str(value)).as_posix() == target:
            tree.setCurrentItem(item)
            return True
    return False


def _walk_items(item: Any):
    yield item
    for index in range(item.childCount()):
        yield from _walk_items(item.child(index))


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
