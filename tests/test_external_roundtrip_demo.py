from __future__ import annotations

import builtins
import importlib
import sys
from pathlib import Path

import pytest

from core.models_mo.external_adapter import (
    ExternalDiagnostic,
    ExternalModelRef,
    ExternalSimulationOutcome,
    ExternalSimulationSpec,
    ExternalVariableRef,
)

pytestmark = pytest.mark.sandbox


MODULE_NAME = "experiments.tutorial.external_fmu_roundtrip_demo"


def _demo_module():
    return importlib.import_module(MODULE_NAME)


def _outcome() -> ExternalSimulationOutcome:
    fmu_path = Path("synthetic-demo.fmu")
    model = ExternalModelRef(
        name="Synthetic.Demo",
        backend_family="fmu",
        artifact_path=fmu_path,
        provenance={"model_source": "synthetic"},
    )
    spec = ExternalSimulationSpec(
        model=model,
        start_time=0.0,
        stop_time=1.0,
        requested_outputs=("x", "k"),
        backend_name="fake-fmpy",
        provenance={
            "case_id": "synthetic-case",
            "case_metadata": {"arm": "A", "tutorial": "roundtrip"},
            "case_source": "unit-test",
        },
    )
    return ExternalSimulationOutcome(
        t=(0.0, 0.5, 1.0),
        values={
            "x": (1.0, 0.8, 0.6),
            "k": (0.1, 0.1, 0.1),
        },
        variables=(
            ExternalVariableRef(
                external_name="x",
                name="x",
                role="output",
                unit="mol",
                description="amount",
            ),
            ExternalVariableRef(
                external_name="k",
                name="k",
                role="parameter",
                unit="1/s",
                description="rate constant",
            ),
        ),
        model=model,
        backend_name="fake-fmpy",
        diagnostics=(
            ExternalDiagnostic(message="synthetic diagnostic", severity="warning", backend="fake"),
        ),
        provenance={
            "backend": "fake-fmpy",
            "fmu_path": str(fmu_path),
            "spec": dict(spec.provenance),
        },
        spec=spec,
    )


def test_roundtrip_demo_imports_without_optional_backends(monkeypatch):
    for module_name in (
        MODULE_NAME,
        "fmpy",
        "OMPython",
    ):
        sys.modules.pop(module_name, None)

    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "fmpy" or name.startswith("fmpy."):
            raise AssertionError("roundtrip demo import attempted to import FMPy")
        if name == "OMPython" or name.startswith("OMPython."):
            raise AssertionError("roundtrip demo import attempted to import OMPython")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)

    importlib.import_module(MODULE_NAME)


def test_roundtrip_demo_runs_with_synthetic_outcome(tmp_path):
    demo = _demo_module()

    summary, loaded = demo.run_roundtrip(
        outcome=_outcome(),
        output_dir=tmp_path,
        requested_outputs=("x",),
    )

    assert summary.output_dir == tmp_path
    assert summary.long_rows == 3
    assert summary.wide_rows == 3
    assert summary.variables == ("x",)
    assert summary.manifest_path == tmp_path / "external_manifest.json"
    assert (tmp_path / "external_long.csv").is_file()
    assert (tmp_path / "external_wide.csv").is_file()
    assert loaded.long_df is not None
    assert loaded.wide_df is not None
    assert loaded.long_df["VAR"].tolist() == ["x", "x", "x"]
    assert loaded.wide_df["x"].tolist() == [1.0, 0.8, 0.6]
    assert loaded.metadata["outcomes"][0]["case_id"] == "synthetic-case"
    assert loaded.diagnostics[0]["diagnostic"]["message"] == "synthetic diagnostic"


def test_roundtrip_demo_main_skips_when_runtime_unavailable(monkeypatch, capsys, tmp_path):
    demo = _demo_module()
    monkeypatch.setattr(demo, "_fmpy_available", lambda: False)

    exit_code = demo.main(["--output-dir", str(tmp_path)])

    assert exit_code == 0
    assert "SKIP: FMPy is not importable" in capsys.readouterr().out


def test_roundtrip_demo_main_skips_when_no_fmu_artifact(monkeypatch, capsys, tmp_path):
    demo = _demo_module()
    monkeypatch.setattr(demo, "_fmpy_available", lambda: True)
    monkeypatch.setattr(demo, "find_demo_fmu", lambda: None)

    exit_code = demo.main(["--output-dir", str(tmp_path)])

    assert exit_code == 0
    assert "SKIP: no local FMU artifacts" in capsys.readouterr().out
