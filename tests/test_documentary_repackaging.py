"""An allowlist cannot authorize changes to the accepted native payload."""
from pathlib import Path

import pytest

from tools.agent.repackage_portable import check_delta
from tools.agent import repackage_portable

pytestmark = pytest.mark.sandbox


def test_documentary_delta_preserves_every_other_file():
    before = {"app/qt.dll": {"sha256": "native"}, "notice.md": {"sha256": "old"}, "app/core.py": {"sha256": "core"}}
    after = {**before, "notice.md": {"sha256": "new"}}
    policy = {"added_files": [], "removed_files": [], "changed_files": ["notice.md"]}
    result = check_delta(before, after, policy)
    assert result["native_files_unchanged"] == 1
    assert result["all_other_files_unchanged"] == 2


@pytest.mark.parametrize("operation", ["native", "unexpected_python", "add", "remove"])
def test_overlay_rejects_unexpected_or_native_changes(operation):
    before = {"app/qt.dll": {"sha256": "native"}, "app/core.py": {"sha256": "core"}}
    after = dict(before)
    changed = []
    if operation == "native":
        after["app/qt.dll"] = {"sha256": "modified"}
        changed = ["app/qt.dll"]  # Even an explicit allowlist cannot waive native preservation.
    elif operation == "unexpected_python":
        after["app/core.py"] = {"sha256": "modified"}
    elif operation == "add":
        after["unknown"] = {"sha256": "new"}
    else:
        del after["app/core.py"]
    with pytest.raises(ValueError):
        check_delta(before, after, {"added_files": [], "removed_files": [], "changed_files": changed})


@pytest.mark.parametrize("target", ["out", "wheels", "cache", "overlap"])
def test_write_preflight_never_touches_base_or_overlapping_targets(tmp_path, monkeypatch, target):
    monkeypatch.setattr(repackage_portable, "ROOT", tmp_path)
    base = tmp_path / "dist/base"
    base.mkdir(parents=True)
    sentinel = base / "keep.txt"
    sentinel.write_text("immutable", encoding="utf-8")
    out, wheels, cache = (tmp_path / "dist" / name for name in ("out", "wheels", "cache"))
    if target == "out":
        out = base / "output"
    elif target == "wheels":
        wheels = base / "wheels"
    elif target == "cache":
        cache = base / "cache"
    else:
        wheels = out / "wheels"
    with pytest.raises(ValueError, match="overlap|separate"):
        repackage_portable.repackage(base, out, wheels, cache, tmp_path / "no-policy-read.json")
    assert sentinel.read_text(encoding="utf-8") == "immutable"
    assert list(base.iterdir()) == [sentinel]


def test_allowlist_cannot_add_a_native_dependency():
    before = {"app/original.dll": {"sha256": "original"}}
    after = {**before, "app/added.dll": {"sha256": "new"}}
    with pytest.raises(ValueError, match="Native payload"):
        check_delta(before, after, {"added_files": ["app/added.dll"], "removed_files": [], "changed_files": []})


def test_installer_compatibility_inventory_can_be_refreshed_after_app_overlay(tmp_path):
    builder = repackage_portable.build_portable
    original = Path("app") / "original.py"
    added = Path("app") / "workspace.py"
    (tmp_path / original).parent.mkdir()
    (tmp_path / original).touch()
    builder.write_d2_compatibility_inventory(tmp_path)
    inventory = tmp_path / builder.D2_COMPATIBILITY_INVENTORY
    (tmp_path / added).touch()
    (tmp_path / original).unlink()
    builder.write_d2_compatibility_inventory(tmp_path)
    assert inventory.read_text(encoding="utf-8-sig").splitlines() == sorted(
        ["BUILD-PROVENANCE.json", builder.D2_COMPATIBILITY_INVENTORY, str(added)]
    )
