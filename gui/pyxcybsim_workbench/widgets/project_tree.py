"""Project tree placeholder widget."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ..app import require_qt_runtime


def create_project_tree(*, project_root: str | Path | None = None) -> Any:
    """Create a placeholder project tree without scanning project artifacts."""

    require_qt_runtime()
    from PySide6.QtWidgets import QTreeWidget, QTreeWidgetItem

    tree = QTreeWidget()
    tree.setObjectName("project_tree")
    tree.setHeaderLabels(["Artifact", "Status"])
    root_label = "Project" if project_root is None else Path(project_root).name
    root_item = QTreeWidgetItem([root_label, "source"])
    tree.addTopLevelItem(root_item)
    tree.expandItem(root_item)
    return tree
