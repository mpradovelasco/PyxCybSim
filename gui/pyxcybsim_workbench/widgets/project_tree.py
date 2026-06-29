"""Project tree adapters for classified Workbench artifacts."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..app import require_qt_runtime
from ..services.artifact_registry import ArtifactKind, ArtifactRecord, ArtifactRegistry
from ..services.source_status import SourceStatus, SourceStatusInfo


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
) -> tuple[ProjectTreeRow, ...]:
    """Build stable tree rows from an artifact registry scan."""

    if records is None:
        if project_root is None:
            return ()
        records = ArtifactRegistry(Path(project_root), show_all=show_all).scan()
    rows = [
        ProjectTreeRow(
            path=record.path,
            relative_path=record.relative_path,
            kind=record.kind,
            source_status=record.source_status,
            status_label=source_status_label(record.source_status),
        )
        for record in records
    ]
    return tuple(sorted(rows, key=lambda row: row.relative_path.as_posix().lower()))


def build_project_tree_plan(
    *,
    project_root: str | Path | None = None,
    records: tuple[ArtifactRecord, ...] | list[ArtifactRecord] | None = None,
    show_all: bool = False,
) -> ProjectTreeNode:
    """Build a root/folder/artifact tree plan from classified artifacts."""

    root_label = "Project" if project_root is None else Path(project_root).name
    root = _MutableTreeNode(root_label, NODE_KIND_PROJECT, Path(""))
    for row in build_project_tree_rows(
        project_root=project_root,
        records=records,
        show_all=show_all,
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
    from PySide6.QtWidgets import QTreeWidget

    tree = QTreeWidget()
    tree.setObjectName("project_tree")
    tree.setHeaderLabels(["Artifact", "Kind", "Status"])
    tree.setProperty("show_all_project_files", show_all)
    populate_project_tree(
        tree,
        project_root=project_root,
        records=records,
        show_all=show_all,
    )
    tree.itemDoubleClicked.connect(lambda item, _column: _toggle_expandable_item(item))
    return tree


def populate_project_tree(
    tree: Any,
    *,
    project_root: str | Path | None = None,
    records: tuple[ArtifactRecord, ...] | list[ArtifactRecord] | None = None,
    show_all: bool = False,
) -> Any:
    """Populate an existing QTreeWidget with the current project-tree plan."""

    require_qt_runtime()

    tree.clear()
    root_node = build_project_tree_plan(
        project_root=project_root,
        records=records,
        show_all=show_all,
    )
    root_item = _create_tree_item(root_node)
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


def _create_tree_item(node: ProjectTreeNode) -> Any:
    from PySide6.QtWidgets import QTreeWidgetItem

    if node.row is None:
        item = QTreeWidgetItem([node.label, node.node_kind, ""])
        item.setData(0, NODE_KIND_ROLE, node.node_kind)
        item.setData(0, NODE_RELATIVE_PATH_ROLE, node.relative_path.as_posix())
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
    for child_node in node.children:
        item.addChild(_create_tree_item(child_node))
    return item


def _toggle_expandable_item(item: Any) -> None:
    if node_kind_from_item(item) not in {NODE_KIND_PROJECT, NODE_KIND_FOLDER}:
        return
    item.setExpanded(not item.isExpanded())
