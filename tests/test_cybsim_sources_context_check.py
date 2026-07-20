from __future__ import annotations

import builtins
import datetime as dt
import importlib
import json
import sys
from pathlib import Path

import pytest

from tools.agent import _cybsim_common as common
from tools.agent import cybsim_sources_context_check as tool
from tools.agent._common import AgentToolError


pytestmark = pytest.mark.sandbox


def _write(path: Path, text: str = "") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _write_minimal_roots(tmp_path: Path) -> tuple[Path, Path]:
    repo_root = tmp_path / "PyxCybSim"
    cybsim_root = tmp_path / "ExternalCybSim"
    repo_root.mkdir()
    cybsim_root.mkdir()
    _write(repo_root / "pyproject.toml", "[project]\nname='demo'\n")
    _write(cybsim_root / "package.mo", "within;\npackage CybSim end CybSim;\n")
    return repo_root, cybsim_root


def _fake_git_collector(
    repo_root: Path,
    cybsim_root: Path,
    *,
    cybsim_status_short: tuple[str, ...] = (),
):
    repo_resolved = repo_root.resolve(strict=False)
    cybsim_resolved = cybsim_root.resolve(strict=False)

    def collect(path: Path):
        resolved = path.resolve(strict=False)
        root = repo_resolved if resolved == repo_resolved else cybsim_resolved
        return common.GitIdentity(
            root=root,
            branch="main" if root == repo_resolved else "workingMPV",
            head="abc123" if root == repo_resolved else "def456",
            status_short=cybsim_status_short if root == cybsim_resolved else (),
        )

    return collect


def _write_current_manifest(
    bundle_dir: Path,
    *,
    cybsim_root: Path,
    head: str = "def456",
    include_head: bool = True,
) -> Path:
    _write(bundle_dir / "unit_bundle.txt", "FILE: package.mo\npackage CybSim\nend CybSim;\n")
    _write(bundle_dir / "INDEX.md", "# Index\n")
    manifest = {
        "repo_root": str(bundle_dir.parent.parent),
        "cybsim_root": str(cybsim_root.resolve(strict=False)),
        "output_dir": str(bundle_dir.resolve(strict=False)),
        "bundles": [
            {
                "bundle": "unit_bundle",
                "description": "Unit bundle.",
                "n_files": 1,
                "files": ["package.mo"],
            }
        ],
    }
    if include_head:
        manifest["git"] = {
            "cybsim": {
                "root": str(cybsim_root.resolve(strict=False)),
                "branch": "workingMPV",
                "head": head,
                "clean": True,
                "status_short": [],
            }
        }
    _write(bundle_dir / "manifest.json", json.dumps(manifest, indent=2))
    return bundle_dir / "manifest.json"


def test_context_check_module_imports_without_ompython(monkeypatch: pytest.MonkeyPatch) -> None:
    sys.modules.pop("tools.agent.cybsim_sources_context_check", None)
    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "OMPython" or name.startswith("OMPython."):
            raise AssertionError("import attempted to import OMPython")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)

    importlib.import_module("tools.agent.cybsim_sources_context_check")


def test_current_manifest_passes_with_git_head_provenance(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    bundle_dir = repo_root / "artifacts" / "cybsim_sources_bundles"
    _write_current_manifest(bundle_dir, cybsim_root=cybsim_root)
    monkeypatch.setattr(tool, "collect_git_identity", _fake_git_collector(repo_root, cybsim_root))

    exit_code, report = tool.run_context_check(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        bundle_dir=bundle_dir,
        manifest=None,
        build_if_missing=False,
        require_current=False,
        run_id="current",
        json_out=None,
        now=dt.datetime(2026, 1, 2, 3, 4, 5),
    )

    assert exit_code == 0
    assert report["status"] == "PASS"
    assert report["source_context_check"]["freshness"] == "CURRENT"
    assert report["source_context_check"]["context_source"] == "current_bundle"
    assert report["source_context_check"]["provenance"]["cybsim_head_matches"] is True
    assert not common.is_path_inside(Path(report["roots"]["output_dir"]), cybsim_root)
    assert Path(report["artifacts"]["json_report"]).is_file()
    assert Path(report["artifacts"]["log"]).is_file()


def test_stale_manifest_returns_source_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    bundle_dir = repo_root / "artifacts" / "cybsim_sources_bundles"
    _write_current_manifest(bundle_dir, cybsim_root=cybsim_root, head="older")
    monkeypatch.setattr(tool, "collect_git_identity", _fake_git_collector(repo_root, cybsim_root))

    exit_code, report = tool.run_context_check(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        bundle_dir=bundle_dir,
        manifest=None,
        build_if_missing=False,
        require_current=False,
        run_id="stale",
        json_out=None,
        now=dt.datetime(2026, 1, 2, 3, 4, 5),
    )

    assert exit_code == 2
    assert report["status"] == "SOURCE_ERROR"
    assert report["source_context_check"]["freshness"] == "STALE"
    assert report["diagnostics"][-1]["code"] == "BUNDLE_SOURCE_HEAD_STALE"


def test_matching_head_with_dirty_worktree_is_unverifiable(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    bundle_dir = repo_root / "artifacts" / "cybsim_sources_bundles"
    manifest_path = _write_current_manifest(bundle_dir, cybsim_root=cybsim_root)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["git"]["cybsim"]["clean"] = False
    manifest["git"]["cybsim"]["status_short"] = [" M Units.mo"]
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    monkeypatch.setattr(
        tool,
        "collect_git_identity",
        _fake_git_collector(
            repo_root,
            cybsim_root,
            cybsim_status_short=(" M Units.mo",),
        ),
    )

    exit_code, report = tool.run_context_check(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        bundle_dir=bundle_dir,
        manifest=None,
        build_if_missing=False,
        require_current=True,
        run_id="dirty",
        json_out=None,
        now=dt.datetime(2026, 1, 2, 3, 4, 5),
    )

    assert exit_code == 2
    assert report["status"] == "SOURCE_ERROR"
    assert report["source_context_check"]["freshness"] == "UNVERIFIABLE"
    assert report["source_context_check"]["context_source"] == "unverifiable_dirty_worktree"
    assert report["diagnostics"][-1]["code"] == "SOURCE_WORKTREE_DIRTY_UNVERIFIABLE"


def test_legacy_manifest_without_head_is_unverifiable(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    bundle_dir = repo_root / "artifacts" / "cybsim_sources_bundles"
    _write_current_manifest(bundle_dir, cybsim_root=cybsim_root, include_head=False)
    monkeypatch.setattr(tool, "collect_git_identity", _fake_git_collector(repo_root, cybsim_root))

    exit_code, report = tool.run_context_check(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        bundle_dir=bundle_dir,
        manifest=None,
        build_if_missing=False,
        require_current=False,
        run_id="legacy",
        json_out=None,
        now=dt.datetime(2026, 1, 2, 3, 4, 5),
    )

    assert exit_code == 0
    assert report["status"] == "SKIP_UNAVAILABLE"
    assert report["source_context_check"]["freshness"] == "UNVERIFIABLE"
    assert report["diagnostics"][-1]["code"] == "SOURCE_PROVENANCE_UNVERIFIABLE"


def test_missing_manifest_reports_missing_or_required_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    bundle_dir = repo_root / "artifacts" / "cybsim_sources_bundles"
    monkeypatch.setattr(tool, "collect_git_identity", _fake_git_collector(repo_root, cybsim_root))

    exit_code, report = tool.run_context_check(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        bundle_dir=bundle_dir,
        manifest=None,
        build_if_missing=False,
        require_current=False,
        run_id="missing",
        json_out=None,
        now=dt.datetime(2026, 1, 2, 3, 4, 5),
    )
    assert exit_code == 0
    assert report["status"] == "SKIP_UNAVAILABLE"
    assert report["source_context_check"]["freshness"] == "MISSING"

    exit_code, report = tool.run_context_check(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        bundle_dir=bundle_dir,
        manifest=None,
        build_if_missing=False,
        require_current=True,
        run_id="missing-required",
        json_out=None,
        now=dt.datetime(2026, 1, 2, 3, 4, 5),
    )
    assert exit_code == 2
    assert report["status"] == "SOURCE_ERROR"


def test_build_if_missing_uses_supported_builder_runner(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    bundle_dir = repo_root / "artifacts" / "cybsim_sources_bundles"
    calls: list[Path] = []
    monkeypatch.setattr(tool, "collect_git_identity", _fake_git_collector(repo_root, cybsim_root))

    def builder_runner(**kwargs):
        calls.append(kwargs["bundle_dir"])
        _write_current_manifest(kwargs["bundle_dir"], cybsim_root=kwargs["cybsim_root"])
        return 0, "built", ""

    exit_code, report = tool.run_context_check(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        bundle_dir=bundle_dir,
        manifest=None,
        build_if_missing=True,
        require_current=False,
        run_id="build",
        json_out=None,
        builder_runner=builder_runner,
        now=dt.datetime(2026, 1, 2, 3, 4, 5),
    )

    assert exit_code == 0
    assert calls == [bundle_dir.resolve(strict=False)]
    assert report["source_context_check"]["freshness"] == "CURRENT"
    assert report["commands"][0]["exit_code"] == 0


def test_rejects_manifest_inside_cybsim(tmp_path: Path) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)

    with pytest.raises(AgentToolError, match="inside the independent CybSim"):
        tool.run_context_check(
            repo_root=repo_root,
            cybsim_root=cybsim_root,
            bundle_dir=None,
            manifest=cybsim_root / "manifest.json",
            build_if_missing=False,
            require_current=False,
            run_id="unsafe",
            json_out=None,
        )


def test_invalid_manifest_reports_tool_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    bundle_dir = repo_root / "artifacts" / "cybsim_sources_bundles"
    _write(bundle_dir / "manifest.json", "{not json")
    monkeypatch.setattr(tool, "collect_git_identity", _fake_git_collector(repo_root, cybsim_root))

    exit_code, report = tool.run_context_check(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        bundle_dir=bundle_dir,
        manifest=None,
        build_if_missing=False,
        require_current=False,
        run_id="invalid",
        json_out=None,
        now=dt.datetime(2026, 1, 2, 3, 4, 5),
    )

    assert exit_code == 3
    assert report["status"] == "TOOL_ERROR"
    assert report["source_context_check"]["freshness"] == "UNVERIFIABLE"
    assert report["diagnostics"][-1]["code"] == "BUNDLE_MANIFEST_INVALID"


def test_main_emits_status_paths_and_freshness(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    bundle_dir = repo_root / "artifacts" / "cybsim_sources_bundles"
    _write_current_manifest(bundle_dir, cybsim_root=cybsim_root)
    monkeypatch.setattr(tool, "find_repo_root", lambda: repo_root)
    monkeypatch.setattr(tool, "collect_git_identity", _fake_git_collector(repo_root, cybsim_root))

    code = tool.main(
        [
            "--cybsim-root",
            str(cybsim_root),
            "--bundle-dir",
            str(bundle_dir),
            "--run-id",
            "cli",
        ]
    )

    output = capsys.readouterr().out
    assert code == 0
    assert "STATUS=PASS" in output
    assert "FRESHNESS=CURRENT" in output
    assert "CONTEXT_SOURCE=current_bundle" in output
    assert "JSON_REPORT=" in output
