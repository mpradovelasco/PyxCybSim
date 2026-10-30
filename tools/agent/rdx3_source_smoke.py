"""S4 synthetic author-smoke fixture in the real Workbench, with fake egress only.

This is a qualification harness, never a production provider or alternate planner.
Run through run_monitored.py. All state and captured fake inputs stay in session_root.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from dataclasses import replace
from datetime import datetime
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from core.llm import contracts as c
from core.llm.assistance import AssistanceService
from core.llm.config import LLMConfig
from core.llm.providers.base import LLMResponse, capabilities
from core.llm.state import StateLocations, StateStore

MODEL = """MODEL: Synthetic
TYPE: nonlinear
VERSION: 0.1
UNITS:
time: h
amount: mg
input: mg/h
PARAMETERS:
k = 1 1/h
STATES:
A
INPUTS:
u
RHS:
d/dt A = -k*A + u
"""
EXPERIMENT = """EXPERIMENT: Synthetic
VERSION: 1.0
MODEL:
module: core.original
factory: make_model
UNITS:
time: h
amount: mg
input: mg/h
STUDY:
cohort nominal:
  arms:
    arm baseline:
      regimen = single
EXECUTION:
engine = lin
mode = metrics_only
METRICS:
metric auc:
  kind = auc
  source = model
"""


def create_fixture(session_root: Path) -> Path:
    """Create only missing synthetic files, preserving author edits on relaunch."""
    project = session_root / "project"
    sources = {
        "core/original.py": "import core.related\nimport unknown_s4_dependency\n# café α\nraise RuntimeError('DO NOT EXECUTE')\n",
        "core/related.py": "# RELATED_BODY_S4: acquired only after explicit selection\nvalue = 1\n",
        "models/source.modelspec": MODEL,
        "experiments/run.experimentspec": EXPERIMENT,
        "models/derived.py": '"""Generated LINEAR model module from PyxCybSim model spec v0.1.\nSource spec: models/source.modelspec\n"""\nraise RuntimeError("DO NOT EXECUTE")\n',
        "core/broken.py": "# Readable invalid Python\ndef broken(:\n",
        "core/unavailable.py": "# Rename this saved source after consultation\n",
        "core/target.py": "# Separate Explain/Review target\nx = 1\n",
        "experiments/saved.ipynb": json.dumps({"nbformat": 4, "nbformat_minor": 5,
            "metadata": {"language_info": {"name": "python"}}, "cells": [
                {"id": "narrative", "cell_type": "markdown", "metadata": {}, "source": "# Synthetic saved café"},
                {"id": "inert-code", "cell_type": "code", "metadata": {}, "execution_count": None,
                 "source": "raise RuntimeError('DO NOT EXECUTE')\n", "outputs": [
                     {"output_type": "stream", "name": "stdout", "text": "OMITTED_OUTPUT_S4"}]}]}),
    }
    for relative, text in sources.items():
        path = project / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            path.write_text(text, encoding="utf-8", newline="")
    return project


class SmokeProvider:
    """Record actual adapter arguments without HTTP, embeddings or execution."""

    def __init__(self, route, root):
        self.route_identity = route
        self.root = root

    def generate(self, **kwargs):
        self.root.mkdir(parents=True, exist_ok=True)
        path = self.root / (datetime.now().strftime("payload-%H%M%S-%f") + ".json")
        # These are fake adapter inputs, not a wire-body delivery receipt.
        record = {"evidence": "fake_adapter_input_only", "arguments": kwargs,
                  "user_sha256": hashlib.sha256(kwargs["user"].encode()).hexdigest()}
        path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
        print("FAKE_ADAPTER_INPUT=" + str(path), flush=True)
        answer = json.dumps({"answer": "S4 FAKE response; no network or scientific execution.",
            "candidate": None, "technical_findings": [], "scientific_findings": [],
            "assumptions": [], "scientific_questions": [], "unsupported_claims": [], "citations": []})
        return LLMResponse(answer, kwargs["model"], {})

    def embed(self, **kwargs):
        raise AssertionError("S4 smoke does not authorize embeddings")


def create_service(session_root: Path, project: Path) -> AssistanceService:
    """Use existing shared state/client contracts and an injected fake factory."""
    state = StateStore(StateLocations.resolve(user_root=session_root / "private-user",
        project_root=project, installation_root=session_root / "fixture-installation"))
    runtime = c.RuntimeIdentity("s4-fake-remote", "1", "https://fixture.invalid", c.Locality.REMOTE,
        "fixture", remote_tls_verified=True)
    route = c.RouteIdentity(c.Operation.GENERATION, c.ProviderIdentity("local", "1", "chat/completions"),
        runtime, c.ModelIdentity("s4-fake"), capabilities("local"))
    state.put(c.ResolvedProfile("s4-fake", "1", c.ProfileKind.CLOUD, route,
        replace(route, operation=c.Operation.EMBEDDING), allow_remote_egress=True, persistent_payloads=True))
    state.migrate(c.StateOwner.USER, target_version=3)
    user = state.read(c.StateOwner.USER)
    user["defaults"]["profile"] = "s4-fake"
    user["privacy"].update(allow_remote=True, persistent_payloads=True)
    state.save(c.StateOwner.USER, user)
    state.configure_history(project, enabled=True)
    return AssistanceService(state=state, config=LLMConfig(use_cache=True, max_retries=0),
        route_factory=lambda identity: SmokeProvider(identity, session_root / "fake-inputs"))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--session-root", type=Path, required=True)
    parser.add_argument("--launch", action="store_true")
    parser.add_argument("--seconds", type=int, default=900)
    args = parser.parse_args(argv)
    root = args.session_root.resolve()
    repo = Path(__file__).resolve().parents[2]
    if not root.is_relative_to(repo / "notes" / "agent-runs") or args.seconds < 1:
        parser.error("Use a private session under notes/agent-runs and a positive lifetime")
    project = create_fixture(root)
    print("SYNTHETIC_PROJECT=" + str(project), flush=True)
    if not args.launch:
        return 0
    os.environ["QT_QPA_PLATFORM"] = "windows"
    from PySide6.QtCore import QTimer

    from gui.pyxcybsim_workbench.app import create_application, create_workbench_window
    from gui.pyxcybsim_workbench.services import llm_assist_service
    from tools.agent._qt_settings import (
        install_private_layout,
        native_settings_snapshot,
        write_snapshot,
    )

    before = native_settings_snapshot()
    write_snapshot(root / "qsettings-before.json", before)
    install_private_layout(root / "private-layout.ini")
    service = create_service(root, project)
    original = llm_assist_service.create_assistance_service
    llm_assist_service.create_assistance_service = lambda project_root=None: service
    try:
        app = create_application(["S4 synthetic qualification"])
        assert app.platformName() == "windows"
        window = create_workbench_window(project_root=project)
        window.setWindowTitle("PyxCybSim Workbench — S4 SYNTHETIC / FAKE ONLY")
        window.show()
        QTimer.singleShot(args.seconds * 1000, window.close)
        print("QT_PLATFORM=windows; FAKE_ONLY; private state; close window to finish", flush=True)
        result = app.exec()
    finally:
        llm_assist_service.create_assistance_service = original
        after = native_settings_snapshot()
        write_snapshot(root / "qsettings-after.json", after)
    print("QT_SETTINGS_GUARD=" + ("UNCHANGED" if before == after else "FAIL"), flush=True)
    return int(result) if before == after else 1


if __name__ == "__main__":
    raise SystemExit(main())
