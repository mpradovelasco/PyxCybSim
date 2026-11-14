"""Required release resources and immutable candidate receipts."""

import hashlib
import importlib.util
import json
import os
import zipfile
from pathlib import Path

import pytest

pytestmark = pytest.mark.sandbox
ROOT = Path(__file__).resolve().parents[1]


def load_tool(relative):
    spec = importlib.util.spec_from_file_location(Path(relative).stem, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_resources_are_checked_against_saved_wheel_and_portable_bytes(tmp_path, monkeypatch):
    builder = load_tool("packaging/build_portable.py")
    source = tmp_path / "source"
    app = tmp_path / "app"
    relative = Path("core/llm/prompt_projection.json")
    for root in (source, app):
        resource = root / relative
        resource.parent.mkdir(parents=True)
        resource.write_bytes(b"exact payload")
    monkeypatch.setattr(builder, "source_package_resources", lambda _: [relative])
    wheel = tmp_path / "project.whl"
    with zipfile.ZipFile(wheel, "w") as output:
        output.write(source / relative, relative.as_posix())
    resource = builder.verify_package_resources(source, wheel, app)[relative.as_posix()]
    assert resource["sha256"] == hashlib.sha256(b"exact payload").hexdigest()
    (app / relative).write_bytes(b"other payload")
    with pytest.raises(ValueError, match="Portable runtime resource"):
        builder.verify_package_resources(source, wheel, app)
    (source / relative).write_bytes(b"other payload")
    with pytest.raises(ValueError, match="Wheel resource"):
        builder.verify_package_resources(source, wheel)


@pytest.fixture
def freeze_tree(tmp_path, monkeypatch):
    tool = load_tool("tools/agent/freeze_portable_candidate.py")
    portable = tmp_path / "dist" / "portable"
    portable.mkdir(parents=True)
    (portable / "module.py").write_bytes(b"exact payload")
    (portable / "__pycache__").mkdir()
    (portable / "__pycache__" / "module.pyc").write_bytes(b"generated")
    source = {"head": "commit", "branch": "release", "status": ""}
    (portable / "BUILD-PROVENANCE.json").write_text(
        json.dumps({"source": source}), encoding="utf-8",
    )
    for name in ("packaging/build_portable.py", "pyproject.toml"):
        saved = tmp_path / name
        saved.parent.mkdir(parents=True, exist_ok=True)
        saved.touch()
    findings = dict(zip(("rev-parse", "branch", "status"), source.values(), strict=True))
    monkeypatch.setattr(tool, "git", lambda root, command, *args: findings[command])
    return tool, portable, tmp_path / "dist" / "candidate"


def test_freeze_preserves_exact_bytes_and_never_overwrites_receipts(tmp_path, freeze_tree):
    tool, portable, campaign = freeze_tree
    manifest = tool.freeze(tmp_path, portable, campaign, "explicit-candidate.zip")
    archive = campaign / "explicit-candidate.zip"
    with zipfile.ZipFile(archive) as payload:
        assert payload.namelist() == [
            "explicit-candidate/BUILD-PROVENANCE.json",
            "explicit-candidate/module.py",
        ]
        assert payload.read("explicit-candidate/module.py") == b"exact payload"
    assert tool.file_sha256(archive) == manifest["sha256"]
    assert (campaign / "expected_d1_sha256.txt").read_text().strip() == manifest["sha256"]
    with pytest.raises(FileExistsError, match="existing archive or receipt"):
        tool.freeze(tmp_path, portable, campaign, "different-candidate.zip")


def test_freeze_rejects_post_build_changes_without_partial_artifacts(tmp_path, freeze_tree):
    tool, portable, campaign = freeze_tree
    built = (portable / "BUILD-PROVENANCE.json").stat().st_mtime + 2
    os.utime(portable / "module.py", (built, built))
    with pytest.raises(ValueError, match="Post-build modification"):
        tool.freeze(tmp_path, portable, campaign, "explicit-candidate.zip")
    assert list(campaign.iterdir()) == []
