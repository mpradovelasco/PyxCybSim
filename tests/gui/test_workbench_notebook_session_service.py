from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def _write_notebook(path: Path) -> None:
    path.write_text(
        json.dumps(
            {
                "nbformat": 4,
                "metadata": {},
                "cells": [
                    {
                        "cell_type": "code",
                        "metadata": {},
                        "source": ["print(1)\n"],
                        "outputs": [],
                        "execution_count": None,
                    }
                ],
            }
        ),
        encoding="utf-8",
    )


class FakeKernelSession:
    created = 0

    def __init__(self, **kwargs: Any) -> None:
        self.kwargs = kwargs
        self.is_started = False
        self.start_count = 0
        self.shutdown_count = 0

    def start(self) -> Any:
        from gui.pyxcybsim_workbench.services.notebook_kernel_service import (
            NotebookKernelInfo,
            NotebookKernelStatus,
        )

        self.is_started = True
        self.start_count += 1
        return NotebookKernelInfo(
            status=NotebookKernelStatus.IDLE,
            kernel_name=str(self.kwargs.get("kernel_name") or "fake"),
            python_executable="fake-python",
            working_directory=Path(self.kwargs["cwd"]),
        )

    def info(self) -> Any:
        from gui.pyxcybsim_workbench.services.notebook_kernel_service import (
            NotebookKernelInfo,
            NotebookKernelStatus,
        )

        return NotebookKernelInfo(
            status=(
                NotebookKernelStatus.IDLE
                if self.is_started
                else NotebookKernelStatus.NOT_STARTED
            ),
            kernel_name=str(self.kwargs.get("kernel_name") or "fake"),
            python_executable="fake-python",
            working_directory=Path(self.kwargs["cwd"]),
        )

    def interrupt(self) -> Any:
        return self.start()

    def restart(self) -> Any:
        self.shutdown()
        return self.start()

    def shutdown(self) -> None:
        self.is_started = False
        self.shutdown_count += 1


def _fake_kernel_factory(**kwargs: Any) -> FakeKernelSession:
    FakeKernelSession.created += 1
    return FakeKernelSession(**kwargs)


def test_session_service_importable_without_qt() -> None:
    from gui.pyxcybsim_workbench.services.notebook_session_service import (
        NotebookSessionRegistry,
    )

    assert NotebookSessionRegistry is not None


def test_opening_same_notebook_reuses_one_session(tmp_path: Path) -> None:
    from gui.pyxcybsim_workbench.services.notebook_session_service import (
        NotebookSessionRegistry,
    )

    FakeKernelSession.created = 0
    notebook = tmp_path / "analysis.ipynb"
    _write_notebook(notebook)
    registry = NotebookSessionRegistry(kernel_factory=_fake_kernel_factory)

    first = registry.get_or_create_session(notebook)
    second = registry.get_or_create_session(notebook)

    assert second is first
    assert len(registry.active_sessions()) == 1
    assert first.document.path == notebook
    assert FakeKernelSession.created == 0


def test_session_dirty_and_outputs_survive_rebind_lookup(tmp_path: Path) -> None:
    from gui.pyxcybsim_workbench.services.monitor_capture_service import capture_notebook_outputs
    from gui.pyxcybsim_workbench.services.notebook_session_service import (
        NotebookSessionRegistry,
    )

    notebook = tmp_path / "analysis.ipynb"
    _write_notebook(notebook)
    registry = NotebookSessionRegistry(kernel_factory=_fake_kernel_factory)
    session = registry.get_or_create_session(notebook)

    session.update_cell_source(index=0, source="print(2)\n")
    session.update_cell_execution(
        index=0,
        outputs=[{"output_type": "stream", "name": "stdout", "text": "2\n"}],
        execution_count=4,
    )
    session.select_cell(0)

    rebound = registry.get_or_create_session(notebook)
    captures = capture_notebook_outputs(rebound.document)

    assert rebound is session
    assert rebound.dirty
    assert rebound.selected_cell_index == 0
    assert rebound.document.cells[0].source == "print(2)\n"
    assert rebound.document.cells[0].execution_count == 4
    assert captures[0].text == "2\n"


def test_kernel_not_started_on_session_creation_or_rebind(tmp_path: Path) -> None:
    from gui.pyxcybsim_workbench.services.notebook_session_service import (
        NotebookSessionRegistry,
    )

    FakeKernelSession.created = 0
    notebook = tmp_path / "analysis.ipynb"
    _write_notebook(notebook)
    registry = NotebookSessionRegistry(kernel_factory=_fake_kernel_factory)

    session = registry.get_or_create_session(notebook)
    registry.get_or_create_session(notebook)

    assert session.kernel_session is None
    assert FakeKernelSession.created == 0
    kernel = session.ensure_kernel_session(kernel_name="fake")
    assert FakeKernelSession.created == 1
    assert not kernel.is_started


def test_execution_in_progress_blocks_same_notebook_concurrency(tmp_path: Path) -> None:
    from gui.pyxcybsim_workbench.services.notebook_session_service import (
        NotebookSessionRegistry,
    )

    notebook = tmp_path / "analysis.ipynb"
    _write_notebook(notebook)
    session = NotebookSessionRegistry().get_or_create_session(notebook)

    assert session.begin_execution("Run Cell")
    assert not session.begin_execution("Run All")
    session.finish_execution("Run Cell complete")
    assert session.begin_execution("Run All")


def test_close_session_performs_controlled_kernel_shutdown(tmp_path: Path) -> None:
    from gui.pyxcybsim_workbench.services.notebook_session_service import (
        NotebookSessionRegistry,
    )

    notebook = tmp_path / "analysis.ipynb"
    _write_notebook(notebook)
    registry = NotebookSessionRegistry(kernel_factory=_fake_kernel_factory)
    session = registry.get_or_create_session(notebook)
    kernel = session.ensure_kernel_session(kernel_name="fake")

    closed = registry.close_session(notebook)

    assert closed is session
    assert kernel.shutdown_count == 1
    assert registry.get_session(notebook) is None


def test_generated_or_protected_policy_remains_enforced(tmp_path: Path) -> None:
    from gui.pyxcybsim_workbench.services.notebook_session_service import (
        NotebookSessionRegistry,
    )
    from gui.pyxcybsim_workbench.services.source_status import SourceStatus, SourceStatusInfo

    notebook = tmp_path / "generated.ipynb"
    _write_notebook(notebook)
    session = NotebookSessionRegistry().get_or_create_session(
        notebook,
        source_status=SourceStatusInfo(SourceStatus.GENERATED, reason="test"),
        editable_policy="protected",
    )

    assert not session.is_editable
    assert session.is_generated_or_protected
