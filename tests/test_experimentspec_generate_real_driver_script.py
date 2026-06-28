from __future__ import annotations

import builtins
import importlib.util
from pathlib import Path

import pytest

from scripts.experimentspec_generate_real_driver import (
    RealDriverGeneratorError,
    classify_external_backend,
    generate_real_driver_source,
    main,
    write_real_driver,
)


pytestmark = pytest.mark.sandbox

ROOT = Path(__file__).resolve().parents[1]
OM_SPEC = ROOT / "experiments" / "tutorial" / "bicmpk" / "external_om_bicmpk_single_run.experimentspec"
FMU_SPEC = ROOT / "experiments" / "tutorial" / "ryu2022" / "external_fmu_ryu2022_single_run.experimentspec"


INTERNAL_SPEC_TEXT = """\
EXPERIMENT: InternalRealDriverSmoke
VERSION: 1.0
"""


def _write_internal_spec(tmp_path: Path) -> Path:
    spec_path = tmp_path / "internal.experimentspec"
    spec_path.write_text(INTERNAL_SPEC_TEXT, encoding="utf-8")
    return spec_path


def _load_module(path: Path, name: str):
    module_spec = importlib.util.spec_from_file_location(name, path)
    assert module_spec is not None
    assert module_spec.loader is not None
    module = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(module)
    return module


def test_classifies_external_real_driver_backends() -> None:
    assert classify_external_backend(OM_SPEC) == "openmodelica"
    assert classify_external_backend(FMU_SPEC) == "fmu"


def test_rejects_internal_specs_for_real_driver_generation(tmp_path: Path) -> None:
    internal_spec = _write_internal_spec(tmp_path)

    with pytest.raises(RealDriverGeneratorError, match="requires an external"):
        classify_external_backend(internal_spec)


def test_generated_source_is_user_owned_and_delegates_to_real_driver_helper(tmp_path: Path) -> None:
    source = generate_real_driver_source(
        OM_SPEC,
        output_path=tmp_path / "custom_om_driver.py",
        backend="openmodelica",
        build_dataset=False,
        build_exports=True,
    )

    assert "User-owned real-runtime driver" in source
    assert "safe to edit" in source
    assert "from core.models_mo.external_real_driver import" in source
    assert "RealExternalDriverOptions" in source
    assert "DECLARED_BACKEND = \"openmodelica\"" in source
    assert "from . import external_om_bicmpk_single_run as scaffold" in source
    assert "import external_om_bicmpk_single_run as scaffold" in source
    assert "run_real_from_scaffold(scaffold, options=OPTIONS)" in source
    assert "run_report_from_scaffold(scaffold, options=OPTIONS)" in source
    assert "main_from_scaffold(scaffold, options=OPTIONS, argv=argv)" in source
    assert "build_dataset=False" in source
    assert "build_exports=True" in source
    assert "run_external_experiment_spec_file" not in source
    assert "run_fmu_external" not in source
    assert "run_om_external" not in source
    assert "fake" not in source.lower()


def test_generation_does_not_import_colocated_scaffold(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    blocked_module = OM_SPEC.stem
    original_import = builtins.__import__

    def guarded_import(name, globals=None, locals=None, fromlist=(), level=0):  # type: ignore[no-untyped-def]
        if name.endswith(blocked_module):
            raise AssertionError("real-driver generation imported the generated scaffold")
        return original_import(name, globals, locals, fromlist, level)

    monkeypatch.setattr(builtins, "__import__", guarded_import)

    source = generate_real_driver_source(OM_SPEC, output_path=tmp_path / "driver.py")

    assert blocked_module in source


def test_write_uses_default_real_demo_name_and_refuses_overwrite(tmp_path: Path) -> None:
    output_path = write_real_driver(FMU_SPEC, output_dir=tmp_path)

    assert output_path == tmp_path / f"{FMU_SPEC.stem}_real_demo.py"
    assert output_path.read_text(encoding="utf-8").startswith('"""User-owned real-runtime driver')

    with pytest.raises(RealDriverGeneratorError, match="already exists"):
        write_real_driver(FMU_SPEC, output_path=output_path)


def test_overwrite_and_driver_name_options(tmp_path: Path) -> None:
    output_path = tmp_path / "fmu_driver.py"
    output_path.write_text("# user edits\n", encoding="utf-8")

    written = write_real_driver(
        FMU_SPEC,
        output_dir=tmp_path,
        driver_name="fmu_driver",
        overwrite=True,
        build_dataset=True,
        build_exports=False,
    )

    assert written == output_path
    source = output_path.read_text(encoding="utf-8")
    assert "DECLARED_BACKEND = \"fmu\"" in source
    assert "build_dataset=True" in source
    assert "build_exports=False" in source


def test_cli_dry_run_prints_source_without_writing(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert (
        main(
            [
                str(OM_SPEC),
                "--output-dir",
                str(tmp_path),
                "--driver-name",
                "real_driver.py",
                "--dry-run",
            ]
        )
        == 0
    )

    output = capsys.readouterr().out
    assert "Would generate real-runtime driver" in output
    assert "run_real_from_scaffold(scaffold, options=OPTIONS)" in output
    assert not (tmp_path / "real_driver.py").exists()


def test_cli_reports_backend_mismatch_as_classified_error(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert (
        main(
            [
                str(FMU_SPEC),
                "--output-dir",
                str(tmp_path),
                "--backend",
                "openmodelica",
                "--dry-run",
            ]
        )
        == 2
    )

    captured = capsys.readouterr()
    assert "does not match declared external backend" in captured.err
    assert not list(tmp_path.glob("*.py"))


def test_generated_driver_imports_stub_scaffold_and_delegates(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    (tmp_path / f"{OM_SPEC.stem}.py").write_text("MARKER = 'stub scaffold'\n", encoding="utf-8")
    output_path = write_real_driver(OM_SPEC, output_path=tmp_path / "generated_driver.py")
    monkeypatch.syspath_prepend(str(tmp_path))

    module = _load_module(output_path, "generated_real_driver")

    assert module.DECLARED_BACKEND == "openmodelica"
    assert module.OPTIONS.output_dir_name == "generated_driver"
    assert module.OPTIONS.result_prefix == OM_SPEC.stem

    def fake_run_real(scaffold, *, options):  # type: ignore[no-untyped-def]
        return ("real", scaffold.MARKER, options.output_dir_name)

    def fake_run_report(scaffold, *, options):  # type: ignore[no-untyped-def]
        return ("report", scaffold.MARKER, options.result_prefix)

    def fake_main(scaffold, *, options, argv=None):  # type: ignore[no-untyped-def]
        return 17 if argv == ["--sentinel"] and scaffold.MARKER and options else 1

    module.run_real_from_scaffold = fake_run_real
    module.run_report_from_scaffold = fake_run_report
    module.main_from_scaffold = fake_main

    assert module.run_real() == ("real", "stub scaffold", "generated_driver")
    assert module.run() == ("real", "stub scaffold", "generated_driver")
    assert module.run_report() == ("report", "stub scaffold", OM_SPEC.stem)
    assert module.main(["--sentinel"]) == 17
