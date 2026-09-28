"""Portable reference payload comes from tracked sources, not directory contents."""

import importlib.util
import subprocess
from pathlib import Path

import pytest

pytestmark = pytest.mark.sandbox
ROOT = Path(__file__).resolve().parents[1]


def builder():
    spec = importlib.util.spec_from_file_location("portable_builder", ROOT / "packaging/build_portable.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_tracked_payload_preserves_bytes_and_excludes_untracked_outputs(tmp_path):
    repo = tmp_path / "source"
    repo.mkdir()
    subprocess.run(["git", "init", str(repo)], check=True, capture_output=True)
    tracked = ["tutorial/specchap/example.experimentspec", "tutorial/ryu2022/demo.py",
               "tutorial/bicmpk/demo.ipynb", "study/results/reference.xlsx"]
    for name in tracked:
        file = repo / "experiments" / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(b"reference\x00\xff\r\n")
    subprocess.run(["git", "-C", str(repo), "add", "experiments"], check=True)
    (repo / ".gitignore").write_text("experiments/generated/\n")
    generated = repo / "experiments/generated"
    generated.mkdir()
    (generated / "runtime.log").write_text("must not ship")
    (repo / "experiments/untracked.txt").write_text("must not ship")
    app = tmp_path / "app"
    result = builder().copy_tracked_experiments(repo, app)
    assert result["file_count"] == 4
    assert result["bytes"] == 4 * len(b"reference\x00\xff\r\n")
    assert [item["path"] for item in result["files"]] == sorted("experiments/" + p for p in tracked)
    assert len(list((app / "experiments").rglob("*.*"))) == 4
    for name in tracked:
        assert (app / "experiments" / name).read_bytes() == (repo / "experiments" / name).read_bytes()
    with pytest.raises(ValueError, match="start empty"):
        builder().copy_tracked_experiments(repo, app)
    (repo / "experiments" / tracked[0]).unlink()
    with pytest.raises(ValueError, match="Missing or linked"):
        builder().copy_tracked_experiments(repo, tmp_path / "second")


def test_current_tracked_tree_contains_representative_sources():
    listing = subprocess.run(["git", "ls-files", "experiments/"], cwd=ROOT,
                             check=True, capture_output=True, text=True).stdout.splitlines()
    for family in ("specchap", "ryu2022", "bicmpk"):
        assert any(path.startswith(f"experiments/tutorial/{family}/") for path in listing)
    metadata = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'include = ["core*", "gui*", "models*"]' in metadata
