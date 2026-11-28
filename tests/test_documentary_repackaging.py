"""An allowlist cannot authorize changes to the accepted native payload."""
import json
from pathlib import Path, PureWindowsPath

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


def test_integrated_overlay_admits_only_the_pinned_broker():
    broker = "native/pyxcybsim/p1_windows_egress.exe"
    native = {"bytes": 10, "sha256": "original"}
    pinned = {"bytes": 12, "sha256": "approved"}
    before = {"app/original.dll": native}
    after = {**before, broker: pinned}
    policy = {"schema": "pyxcybsim-p1-integrated-overlay-v1", "p1_broker": pinned,
              "added_files": [broker], "removed_files": [], "changed_files": []}
    assert check_delta(before, after, policy)["native_files_unchanged"] == 1
    with pytest.raises(ValueError, match="P1 broker inventory"):
        check_delta(before, {**after, broker: {**pinned, "sha256": "other"}}, policy)
    with pytest.raises(ValueError, match="Native payload"):
        check_delta(before, {**after, "app/original.dll": pinned}, {**policy, "changed_files": list(before)})
    with pytest.raises(ValueError, match="Native payload"):
        check_delta(before, {**after, "app/unrelated.exe": pinned},
                    {**policy, "added_files": [broker, "app/unrelated.exe"]})


def test_installer_compatibility_inventory_can_be_refreshed_after_app_overlay(tmp_path):
    builder = repackage_portable.build_portable
    original = Path("app") / "original.py"
    added = Path("app") / "workspace.py"
    (tmp_path / original).parent.mkdir()
    (tmp_path / original).touch()
    inventory = tmp_path / builder.D2_COMPATIBILITY_INVENTORY
    (tmp_path / "BUILD-PROVENANCE.json").touch()
    cache = tmp_path / "app" / "__pycache__"
    cache.mkdir()
    (cache / "original.pyc").touch()
    builder.write_d2_compatibility_inventory(tmp_path)
    (tmp_path / added).touch()
    (tmp_path / original).unlink()
    builder.write_d2_compatibility_inventory(tmp_path)
    listed = inventory.read_text(encoding="utf-8-sig").splitlines()
    installed = {
        PureWindowsPath(path.relative_to(tmp_path)).as_posix().casefold()
        for path in tmp_path.rglob("*")
        if path.is_file() and "__pycache__" not in path.relative_to(tmp_path).parts
    }
    assert len(listed) == len(installed)
    assert {PureWindowsPath(path).as_posix().casefold() for path in listed} == installed


@pytest.mark.parametrize("unexpected_delta", ["app/core/llm/_codex_stdio.py", "THIRD_PARTY_NOTICES.md"])
def test_d2_jsonl_overlay_rejects_non_inventory_payload_delta(unexpected_delta):
    policy_path = repackage_portable.ROOT / "packaging/p1_d2_jsonl_overlay.json"
    policy = json.loads(policy_path.read_bytes())
    allowed = ("BUILD-PROVENANCE.json", "D2-PAYLOAD-PATHS.txt")
    before = {path: {"sha256": "original"} for path in (*allowed, unexpected_delta, "native/broker.exe")}
    after = {**before, **{path: {"sha256": "regenerated"} for path in allowed}}
    assert check_delta(before, after, policy)["changed"] == list(allowed)
    after[unexpected_delta] = {"sha256": "different"}
    with pytest.raises(ValueError, match="Unexpected overlay delta"):
        check_delta(before, after, policy)
