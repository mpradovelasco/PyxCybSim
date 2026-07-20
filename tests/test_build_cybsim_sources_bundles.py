from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from scripts.build_cybsim_sources_bundles import (
    DEFAULT_SOURCE_SUFFIXES,
    PROVENANCE_SCHEMA_VERSION,
    build_cybsim_bundles,
    main,
    make_cybsim_bundle_specs,
    package_order_diagnostics,
)
from tools.agent import cybsim_sources_context_check

pytestmark = pytest.mark.sandbox


def _write(path: Path, text: str = "") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _git(root: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-c", f"safe.directory={root}", "-C", str(root), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )
    return proc.stdout.strip()


def _commit_all(root: Path, message: str) -> str:
    _git(root, "add", ".")
    _git(
        root,
        "-c",
        "user.name=Bundle Test",
        "-c",
        "user.email=bundle-test@example.invalid",
        "commit",
        "-m",
        message,
    )
    return _git(root, "rev-parse", "HEAD")


def _minimal_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    cybsim = repo / "CybSim"
    _write(repo / "pyproject.toml", "[project]\nname = 'demo'\n")
    _write(cybsim / "package.mo", "package CybSim\nend CybSim;\n")
    _write(
        cybsim / "package.order",
        "\n".join(
            [
                "Interfaces",
                "Units",
                "Algsystems",
                "Biosystems",
                "ModelBuilding",
                "UseCases",
                "Test",
                "User",
            ]
        ),
    )
    _write(cybsim / "Interfaces.mo", "within CybSim;\npackage Interfaces\nend Interfaces;\n")
    _write(cybsim / "Units.mo", "within CybSim;\npackage Units\nend Units;\n")
    _write(cybsim / "README.md", "# CybSim\n")
    _write(cybsim / "Algsystems" / "package.mo", "within CybSim;\npackage Algsystems\nend Algsystems;\n")
    _write(cybsim / "Algsystems" / "package.order", "PKmetrics\n")
    _write(cybsim / "Algsystems" / "PKmetrics.mo", "within CybSim.Algsystems;\nmodel PKmetrics\nend PKmetrics;\n")
    _write(cybsim / "Biosystems" / "package.mo", "within CybSim;\npackage Biosystems\nend Biosystems;\n")
    _write(cybsim / "Biosystems" / "package.order", "PBPK\n")
    _write(cybsim / "Biosystems" / "PBPK" / "package.mo", "within CybSim.Biosystems;\npackage PBPK\nend PBPK;\n")
    _write(cybsim / "Biosystems" / "PBPK" / "package.order", "Basic\n")
    _write(cybsim / "Biosystems" / "PBPK" / "Basic.mo", "within CybSim.Biosystems.PBPK;\nmodel Basic\nend Basic;\n")
    _write(cybsim / "ModelBuilding" / "package.mo", "within CybSim;\npackage ModelBuilding\nend ModelBuilding;\n")
    _write(cybsim / "ModelBuilding" / "package.order", "Templates\n")
    _write(cybsim / "ModelBuilding" / "Templates" / "package.mo", "within CybSim.ModelBuilding;\npackage Templates\nend Templates;\n")
    _write(cybsim / "ModelBuilding" / "Templates" / "package.order", "emptyPBPKframe\n")
    _write(cybsim / "ModelBuilding" / "Templates" / "emptyPBPKframe.mo", "within CybSim.ModelBuilding.Templates;\nmodel emptyPBPKframe\nend emptyPBPKframe;\n")
    _write(cybsim / "UseCases" / "package.mo", "within CybSim;\npackage UseCases\nend UseCases;\n")
    _write(cybsim / "UseCases" / "package.order", "Papers\n")
    _write(cybsim / "UseCases" / "Papers" / "package.mo", "within CybSim.UseCases;\npackage Papers\nend Papers;\n")
    _write(cybsim / "UseCases" / "Papers" / "package.order", "PBPK\n")
    _write(cybsim / "UseCases" / "Papers" / "PBPK" / "package.mo", "within CybSim.UseCases.Papers;\npackage PBPK\nend PBPK;\n")
    _write(cybsim / "UseCases" / "Papers" / "PBPK" / "package.order", "frmRyu2022\n")
    _write(cybsim / "UseCases" / "Papers" / "PBPK" / "frmRyu2022.mo", "within CybSim.UseCases.Papers.PBPK;\nmodel frmRyu2022\nend frmRyu2022;\n")
    _write(cybsim / "Test" / "package.mo", "within CybSim;\npackage Test\nend Test;\n")
    _write(cybsim / "Test" / "package.order", "Smoke\n")
    _write(cybsim / "Test" / "Smoke.mo", "within CybSim.Test;\nmodel Smoke\nend Smoke;\n")
    _write(cybsim / "User" / "package.mo", "within CybSim;\npackage User\nend User;\n")
    _write(cybsim / "User" / "package.order", "Methods\n")
    _write(cybsim / "User" / "Methods.mo", "within CybSim.User;\npackage Methods\nend Methods;\n")
    (cybsim / "Resources" / "Images").mkdir(parents=True, exist_ok=True)
    (cybsim / "Resources" / "Images" / "icon.png").write_bytes(b"fake-png")
    _git(cybsim, "init", "-b", "workingMPV")
    _commit_all(cybsim, "CybSim fixture")
    _write(repo / ".gitignore", "CybSim/\nartifacts/\n")
    _git(repo, "init", "-b", "main")
    _commit_all(repo, "PyxCybSim fixture")
    return repo


def test_build_cybsim_bundles_groups_modelica_sources_and_manifest_resources(tmp_path: Path) -> None:
    repo = _minimal_repo(tmp_path)
    out_dir = tmp_path / "out"

    manifest = build_cybsim_bundles(
        repo_root=repo,
        cybsim_root=repo / "CybSim",
        out_dir=out_dir,
        specs=make_cybsim_bundle_specs(include_docs=True),
        source_suffixes=DEFAULT_SOURCE_SUFFIXES,
    )

    bundle_names = [item["bundle"] for item in manifest["bundles"]]
    assert bundle_names == [
        "00_root_package_and_user_surface",
        "01_algorithmic_data_math_foundations",
        "02_biosystems_and_mechanisms",
        "03_artificial_systems_model_building_optimization",
        "04_usecases_and_tests",
    ]
    assert (out_dir / "manifest.json").is_file()
    assert (out_dir / "INDEX.md").is_file()

    root_bundle = (out_dir / "00_root_package_and_user_surface.txt").read_text(encoding="utf-8")
    assert "FILE: package.mo" in root_bundle
    assert "FILE: README.md" in root_bundle
    assert "FILE: User/Methods.mo" in root_bundle

    usecases_bundle = (out_dir / "04_usecases_and_tests.txt").read_text(encoding="utf-8")
    assert "FILE: UseCases/Papers/PBPK/frmRyu2022.mo" in usecases_bundle
    assert "FILE: Test/Smoke.mo" in usecases_bundle
    assert "fake-png" not in usecases_bundle

    written_manifest = json.loads((out_dir / "manifest.json").read_text(encoding="utf-8"))
    assert written_manifest["provenance_schema"] == PROVENANCE_SCHEMA_VERSION
    assert written_manifest["git"]["cybsim"]["head"] == _git(repo / "CybSim", "rev-parse", "HEAD")
    assert written_manifest["git"]["cybsim"]["branch"] == "workingMPV"
    assert written_manifest["git"]["cybsim"]["clean"] is True
    assert written_manifest["git"]["cybsim"]["status_short"] == []
    assert written_manifest["git"]["pyxcybsim"]["head"] == _git(repo, "rev-parse", "HEAD")
    assert written_manifest["resources"][0]["path"] == "Resources/Images/icon.png"
    assert written_manifest["resources"][0]["size_bytes"] == len(b"fake-png")


def test_package_order_diagnostics_report_missing_and_unlisted_targets(tmp_path: Path) -> None:
    repo = _minimal_repo(tmp_path)
    cybsim = repo / "CybSim"
    _write(cybsim / "Algsystems" / "Extra.mo", "within CybSim.Algsystems;\nmodel Extra\nend Extra;\n")
    _write(cybsim / "Algsystems" / "package.order", "PKmetrics\nMissing\n")

    diagnostics = package_order_diagnostics(cybsim)
    codes = {item["code"] for item in diagnostics}

    assert "CYBSIM_PACKAGE_ORDER_ENTRY_MISSING_TARGET" in codes
    assert "CYBSIM_PACKAGE_ORDER_CHILD_NOT_LISTED" in codes
    assert any(item.get("entry") == "Missing" for item in diagnostics)
    assert any(item.get("entry") == "Extra" for item in diagnostics)


def test_cli_writes_index_and_manifest(tmp_path: Path) -> None:
    repo = _minimal_repo(tmp_path)
    out_dir = tmp_path / "cli-out"

    main([
        "--repo-root",
        str(repo),
        "--cybsim-root",
        str(repo / "CybSim"),
        "--output-dir",
        str(out_dir),
    ])

    assert (out_dir / "INDEX.md").is_file()
    manifest = json.loads((out_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["cybsim_root"] == str((repo / "CybSim").resolve())
    assert len(manifest["bundles"]) == 5


def test_manifest_records_dirty_cybsim_worktree(tmp_path: Path) -> None:
    repo = _minimal_repo(tmp_path)
    cybsim = repo / "CybSim"
    _write(cybsim / "Test" / "Smoke.mo", "within CybSim.Test;\nmodel Smoke\n  Real x;\nend Smoke;\n")

    manifest = build_cybsim_bundles(
        repo_root=repo,
        cybsim_root=cybsim,
        out_dir=tmp_path / "dirty-out",
        specs=make_cybsim_bundle_specs(include_docs=True),
    )

    assert manifest["git"]["cybsim"]["clean"] is False
    assert manifest["git"]["cybsim"]["status_short"] == ["M Test/Smoke.mo"]

    exit_code, report = cybsim_sources_context_check.run_context_check(
        repo_root=repo,
        cybsim_root=cybsim,
        bundle_dir=tmp_path / "dirty-out",
        manifest=None,
        build_if_missing=False,
        require_current=True,
        run_id="generated-dirty",
        json_out=None,
    )
    assert exit_code == 2
    assert report["status"] == "SOURCE_ERROR"
    assert report["source_context_check"]["freshness"] == "UNVERIFIABLE"
    assert report["diagnostics"][-1]["code"] == "SOURCE_WORKTREE_DIRTY_UNVERIFIABLE"


def test_freshly_generated_manifest_is_accepted_and_head_mismatch_is_rejected(
    tmp_path: Path,
) -> None:
    repo = _minimal_repo(tmp_path)
    cybsim = repo / "CybSim"
    bundle_dir = repo / "artifacts" / "cybsim_sources_bundles"
    manifest = build_cybsim_bundles(
        repo_root=repo,
        cybsim_root=cybsim,
        out_dir=bundle_dir,
        specs=make_cybsim_bundle_specs(include_docs=True),
    )

    exit_code, report = cybsim_sources_context_check.run_context_check(
        repo_root=repo,
        cybsim_root=cybsim,
        bundle_dir=bundle_dir,
        manifest=None,
        build_if_missing=False,
        require_current=True,
        run_id="generated-current",
        json_out=None,
    )
    assert exit_code == 0
    assert report["status"] == "PASS"
    assert report["source_context_check"]["freshness"] == "CURRENT"

    manifest["git"]["cybsim"]["head"] = "0" * 40
    (bundle_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    exit_code, report = cybsim_sources_context_check.run_context_check(
        repo_root=repo,
        cybsim_root=cybsim,
        bundle_dir=bundle_dir,
        manifest=None,
        build_if_missing=False,
        require_current=True,
        run_id="generated-stale",
        json_out=None,
    )
    assert exit_code == 2
    assert report["status"] == "SOURCE_ERROR"
    assert report["source_context_check"]["freshness"] == "STALE"
