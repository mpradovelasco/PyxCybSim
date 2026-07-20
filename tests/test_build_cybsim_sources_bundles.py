from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from scripts.build_cybsim_sources_bundles import (
    DEFAULT_SOURCE_SUFFIXES,
    PROVENANCE_SCHEMA_VERSION,
    analyze_package_orders,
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
    _write(
        cybsim / "package.mo",
        "package CybSim\n  package UsersGuide\n  end UsersGuide;\nend CybSim;\n",
    )
    _write(
        cybsim / "package.order",
        "\n".join(
            [
                "UsersGuide",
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
    users_guide = next(
        item for item in written_manifest["package_order_resolutions"]
        if item["package_dir"] == "." and item["entry"] == "UsersGuide"
    )
    assert users_guide["resolution_kind"] == "inline_class"
    assert users_guide["class_restriction"] == "package"
    assert users_guide["source_path"] == "package.mo"
    index = (out_dir / "INDEX.md").read_text(encoding="utf-8")
    assert "## package.order resolution inventory" in index
    assert "`.:UsersGuide` — **inline_class** -> `package.mo` (package)" in index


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


def _single_package_fixture(
    tmp_path: Path,
    *,
    package_body: str,
    order: str,
) -> Path:
    cybsim = tmp_path / "CybSim"
    _write(cybsim / "package.mo", f"within;\npackage CybSim\n{package_body}\nend CybSim;\n")
    _write(cybsim / "package.order", order)
    return cybsim


def _resolution(cybsim: Path, entry: str) -> dict[str, object]:
    return next(item for item in analyze_package_orders(cybsim).resolutions if item["entry"] == entry)


def test_package_order_resolves_sibling_class_file_and_child_package(tmp_path: Path) -> None:
    cybsim = _single_package_fixture(tmp_path, package_body="", order="Sibling\nChild\n")
    _write(cybsim / "Sibling.mo", "within CybSim;\nmodel Sibling\nend Sibling;\n")
    _write(cybsim / "Child" / "package.mo", "within CybSim;\npackage Child\nend Child;\n")
    _write(cybsim / "Child" / "package.order", "")

    analysis = analyze_package_orders(cybsim)

    assert _resolution(cybsim, "Sibling")["resolution_kind"] == "sibling_class_file"
    assert _resolution(cybsim, "Child")["resolution_kind"] == "child_package"
    assert not any(item["code"] == "CYBSIM_PACKAGE_ORDER_ENTRY_MISSING_TARGET" for item in analysis.diagnostics)


def test_package_order_resolves_direct_inline_package(tmp_path: Path) -> None:
    cybsim = _single_package_fixture(
        tmp_path,
        package_body="  package UsersGuide\n  end UsersGuide;",
        order="UsersGuide\n",
    )

    analysis = analyze_package_orders(cybsim)
    resolution = _resolution(cybsim, "UsersGuide")

    assert resolution["resolution_kind"] == "inline_class"
    assert resolution["class_restriction"] == "package"
    assert resolution["declared_name"] == "UsersGuide"
    assert not analysis.diagnostics


def test_package_order_resolves_direct_inline_non_package_and_short_class(tmp_path: Path) -> None:
    cybsim = _single_package_fixture(
        tmp_path,
        package_body="  model DirectModel\n  end DirectModel;\n  type DirectType = Real;",
        order="DirectModel\nDirectType\n",
    )

    model = _resolution(cybsim, "DirectModel")
    short_type = _resolution(cybsim, "DirectType")

    assert (model["resolution_kind"], model["class_restriction"]) == ("inline_class", "model")
    assert (short_type["resolution_kind"], short_type["class_restriction"]) == ("inline_class", "type")


def test_nested_inline_declaration_does_not_resolve_parent_order(tmp_path: Path) -> None:
    cybsim = _single_package_fixture(
        tmp_path,
        package_body=(
            "  package UsersGuide\n"
            "    package Kernel\n"
            "    end Kernel;\n"
            "  end UsersGuide;"
        ),
        order="UsersGuide\nKernel\n",
    )

    analysis = analyze_package_orders(cybsim)

    assert _resolution(cybsim, "UsersGuide")["resolution_kind"] == "inline_class"
    assert _resolution(cybsim, "Kernel")["resolution_kind"] == "unresolved"
    assert any(
        item["code"] == "CYBSIM_PACKAGE_ORDER_ENTRY_MISSING_TARGET" and item.get("entry") == "Kernel"
        for item in analysis.diagnostics
    )


def test_declaration_like_text_in_comments_is_ignored(tmp_path: Path) -> None:
    cybsim = _single_package_fixture(
        tmp_path,
        package_body=(
            "  // package LineComment end LineComment;\n"
            "  /* model BlockComment\n"
            "     end BlockComment; */"
        ),
        order="LineComment\nBlockComment\n",
    )

    analysis = analyze_package_orders(cybsim)

    assert {item["entry"] for item in analysis.resolutions if item["resolution_kind"] == "unresolved"} == {
        "LineComment",
        "BlockComment",
    }
    assert sum(item["code"] == "CYBSIM_PACKAGE_ORDER_ENTRY_MISSING_TARGET" for item in analysis.diagnostics) == 2


def test_declaration_like_text_in_strings_documentation_and_annotations_is_ignored(
    tmp_path: Path,
) -> None:
    cybsim = _single_package_fixture(
        tmp_path,
        package_body=(
            "  String prose = \"model StringFake end StringFake;\";\n"
            "  annotation(Documentation(info=\"<html>package HtmlFake end HtmlFake;</html>\"),\n"
            "             __Vendor(redeclare model AnnotationFake = Base));"
        ),
        order="StringFake\nHtmlFake\nAnnotationFake\n",
    )

    analysis = analyze_package_orders(cybsim)

    assert all(item["resolution_kind"] == "unresolved" for item in analysis.resolutions)
    assert sum(item["code"] == "CYBSIM_PACKAGE_ORDER_ENTRY_MISSING_TARGET" for item in analysis.diagnostics) == 3


def test_package_order_matching_is_exact_case_sensitive(tmp_path: Path) -> None:
    cybsim = _single_package_fixture(
        tmp_path,
        package_body="  package UsersGuide\n  end UsersGuide;",
        order="usersguide\n",
    )

    analysis = analyze_package_orders(cybsim)
    resolution = _resolution(cybsim, "usersguide")

    assert resolution["resolution_kind"] == "unresolved"
    assert resolution["case_mismatch_targets"][0]["declared_name"] == "UsersGuide"
    assert any(item["code"] == "CYBSIM_PACKAGE_ORDER_ENTRY_CASE_MISMATCH" for item in analysis.diagnostics)


def test_genuinely_missing_package_order_target_remains_warning(tmp_path: Path) -> None:
    cybsim = _single_package_fixture(tmp_path, package_body="", order="Missing\n")

    analysis = analyze_package_orders(cybsim)

    assert _resolution(cybsim, "Missing")["resolution_kind"] == "unresolved"
    assert any(
        item["severity"] == "warning"
        and item["code"] == "CYBSIM_PACKAGE_ORDER_ENTRY_MISSING_TARGET"
        for item in analysis.diagnostics
    )


def test_duplicate_mapped_and_inline_target_is_diagnosed(tmp_path: Path) -> None:
    cybsim = _single_package_fixture(
        tmp_path,
        package_body="  model Duplicate\n  end Duplicate;",
        order="Duplicate\n",
    )
    _write(cybsim / "Duplicate.mo", "within CybSim;\nmodel Duplicate\nend Duplicate;\n")

    analysis = analyze_package_orders(cybsim)
    resolution = _resolution(cybsim, "Duplicate")

    assert resolution["resolution_kind"] == "unresolved"
    assert {item["resolution_kind"] for item in resolution["competing_targets"]} == {
        "sibling_class_file",
        "inline_class",
    }
    assert any(
        item["code"] == "CYBSIM_PACKAGE_ORDER_ENTRY_AMBIGUOUS_TARGET"
        for item in analysis.diagnostics
    )


def test_real_cybsim_root_usersguide_resolves_inline() -> None:
    cybsim = Path(__file__).resolve().parents[1] / "CybSim"
    if not (cybsim / "package.mo").is_file():
        pytest.skip("live CybSim root is unavailable")

    analysis = analyze_package_orders(cybsim)
    users_guide = next(
        item for item in analysis.resolutions
        if item["package_dir"] == "." and item["entry"] == "UsersGuide"
    )

    assert users_guide["resolution_kind"] == "inline_class"
    assert users_guide["class_restriction"] == "package"
    assert users_guide["source_path"] == "package.mo"
    assert not any(
        item["code"] == "CYBSIM_PACKAGE_ORDER_ENTRY_MISSING_TARGET"
        and item.get("entry") == "UsersGuide"
        for item in analysis.diagnostics
    )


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
