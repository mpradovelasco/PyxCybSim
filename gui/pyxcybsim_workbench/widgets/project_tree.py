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

NODE_KIND_PROJECT = "project"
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


def build_project_tree_rows(
    *,
    project_root: str | Path | None = None,
    records: tuple[ArtifactRecord, ...] | list[ArtifactRecord] | None = None,
) -> tuple[ProjectTreeRow, ...]:
    """Build stable tree rows from an artifact registry scan."""

    if records is None:
        if project_root is None:
            return ()
        records = ArtifactRegistry(Path(project_root)).scan()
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


def source_status_label(info: SourceStatusInfo) -> str:
    """Return a stable user-visible label for a source-status value."""

    return _SOURCE_STATUS_LABELS.get(info.status, SourceStatus.UNKNOWN.value)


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
) -> Any:
    """Create a populated project tree when a project root is available."""

    require_qt_runtime()
    from PySide6.QtWidgets import QTreeWidget, QTreeWidgetItem

    tree = QTreeWidget()
    tree.setObjectName("project_tree")
    tree.setHeaderLabels(["Artifact", "Kind", "Status"])
    root_label = "Project" if project_root is None else Path(project_root).name
    root_item = QTreeWidgetItem([root_label, "project", ""])
    root_item.setData(0, NODE_KIND_ROLE, NODE_KIND_PROJECT)
    tree.addTopLevelItem(root_item)
    for row in build_project_tree_rows(project_root=project_root, records=records):
        item = QTreeWidgetItem([row.relative_path.as_posix(), row.kind.value, row.status_label])
        item.setData(0, NODE_KIND_ROLE, NODE_KIND_ARTIFACT)
        item.setData(0, ARTIFACT_PATH_ROLE, str(row.path))
        item.setData(0, ARTIFACT_KIND_ROLE, row.kind.value)
        item.setData(0, SOURCE_STATUS_ROLE, row.source_status.status.value)
        item.setData(0, EDITABLE_SOURCE_ROLE, row.editable)
        source_path = row.source_status.source_path
        item.setData(0, SOURCE_PATH_ROLE, "" if source_path is None else str(source_path))
        root_item.addChild(item)
    tree.expandItem(root_item)
    return tree
