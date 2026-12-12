"""CLI regression tests for scripts/modelspec_generate.py.

These tests exercise the user-facing .modelspec generation command. They avoid
writing into models/models_py by using a temporary output directory.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "modelspec_generate.py"
LINEAR_SPEC = ROOT / "models" / "models_py" / "two_comp_depot.modelspec"
NONLINEAR_SPEC = ROOT / "models" / "models_py" / "simple_tmdd_hybrid.modelspec"


def _run_cli(*args: object) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *(str(arg) for arg in args)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )


def test_modelspec_generate_linear_dry_run_does_not_write(tmp_path: Path) -> None:
    assert SCRIPT.is_file()
    assert LINEAR_SPEC.is_file()

    output_dir = tmp_path / "generated"
    proc = _run_cli(
        LINEAR_SPEC,
        "--output-dir",
        output_dir,
        "--dry-run",
        "true",
    )

    assert proc.returncode == 0, proc.stderr
    assert "OK: dry run completed; model module was not written" in proc.stdout
    assert "type: linear" in proc.stdout
    assert "model: TwoCompDepot" in proc.stdout
    assert not (output_dir / "two_comp_depot.py").exists()
    assert not list(tmp_path.iterdir())


def test_modelspec_generate_nonlinear_dry_run_does_not_write(tmp_path: Path) -> None:
    assert SCRIPT.is_file()
    assert NONLINEAR_SPEC.is_file()

    output_dir = tmp_path / "generated"
    proc = _run_cli(
        NONLINEAR_SPEC,
        "--output-dir",
        output_dir,
        "--dry-run",
        "true",
    )

    assert proc.returncode == 0, proc.stderr
    assert "OK: dry run completed; model module was not written" in proc.stdout
    assert "type: nonlinear" in proc.stdout
    assert "model: SimpleTMDDHybrid" in proc.stdout
    assert not (output_dir / "simple_tmdd_hybrid.py").exists()
    assert not list(tmp_path.iterdir())


def test_modelspec_generate_linear_write_to_output_dir(tmp_path: Path) -> None:
    assert SCRIPT.is_file()
    assert LINEAR_SPEC.is_file()

    proc = _run_cli(
        LINEAR_SPEC,
        "--output-dir",
        tmp_path,
        "--overwrite",
        "false",
    )

    assert proc.returncode == 0, proc.stderr
    assert "OK: generated model module" in proc.stdout
    assert "type: linear" in proc.stdout
    assert "model: TwoCompDepot" in proc.stdout
    assert (tmp_path / "two_comp_depot.py").is_file()


def test_modelspec_generate_refuses_overwrite_by_default(tmp_path: Path) -> None:
    assert SCRIPT.is_file()
    assert LINEAR_SPEC.is_file()

    first = _run_cli(LINEAR_SPEC, "--output-dir", tmp_path)
    assert first.returncode == 0, first.stderr

    second = _run_cli(LINEAR_SPEC, "--output-dir", tmp_path)

    assert second.returncode == 1
    assert "ERROR: model module generation failed" in second.stderr
    assert "stage: write" in second.stderr
    assert "refusing to overwrite existing module" in second.stderr


def test_modelspec_generate_missing_file_reports_file_stage(tmp_path: Path) -> None:
    missing = tmp_path / "missing.modelspec"

    proc = _run_cli(missing)

    assert proc.returncode == 1
    assert "stage: file" in proc.stderr
    assert "Model spec file not found" in proc.stderr


def test_modelspec_generate_parse_error_reports_parse_stage(tmp_path: Path) -> None:
    assert LINEAR_SPEC.is_file()
    bad = tmp_path / "bad.modelspec"
    text = LINEAR_SPEC.read_text(encoding="utf-8")
    text = text.replace("time: h", "time h", 1)
    bad.write_text(text, encoding="utf-8")

    proc = _run_cli(bad, "--dry-run", "true")

    assert proc.returncode == 1
    assert "ERROR: model specification parse failed" in proc.stderr
    assert "stage: parse" in proc.stderr
    assert "section UNITS" in proc.stderr
    assert "expected unit key: value" in proc.stderr


def test_modelspec_generate_validation_error_reports_issue_code(tmp_path: Path) -> None:
    assert LINEAR_SPEC.is_file()
    bad = tmp_path / "bad_units.modelspec"
    text = LINEAR_SPEC.read_text(encoding="utf-8")
    text = text.replace("B[Ac,u_c] = 1", "B[Ac,u_c] = CL", 1)
    bad.write_text(text, encoding="utf-8")

    proc = _run_cli(bad, "--dry-run", "true")

    assert proc.returncode == 1
    assert "ERROR: model specification validation failed" in proc.stderr
    assert "stage: validation" in proc.stderr
    assert "[E_" in proc.stderr


@pytest.mark.parametrize("option", ["--overwrite", "--dry-run", "--show-traceback"])
def test_modelspec_generate_rejects_invalid_boolean(option: str) -> None:
    assert SCRIPT.is_file()
    assert LINEAR_SPEC.is_file()

    proc = _run_cli(LINEAR_SPEC, option, "maybe")

    assert proc.returncode == 1
    assert "stage: cli" in proc.stderr
    assert option in proc.stderr
