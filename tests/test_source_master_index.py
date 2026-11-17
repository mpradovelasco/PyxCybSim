"""Missing build/relink information cannot produce a successful source index."""
import json
from pathlib import Path

import pytest

from tools.agent.generate_source_master_index import lgpl_binary_paths, producer_recipes
from tools.agent.prepare_repackaged_compliance import validate_post_build_paths

pytestmark = pytest.mark.sandbox


@pytest.fixture
def recipes():
    fixture = Path(__file__).parent / "fixtures/licensing/producer_recipe_paths.json"
    return json.loads(fixture.read_bytes())["files"]


def test_index_requires_both_producer_builds_and_their_patches(recipes):
    assert len(producer_recipes(recipes)) == 9


def test_qt_group_excludes_both_actual_vccorlib_copies_from_lgpl_sources():
    # Paths observed in the frozen RC10 manifest: accompanying Microsoft
    # binaries retain their proprietary terms rather than Qt's LGPL group.
    payload = {name: {} for name in (
        "app/PySide6/Qt6Core.dll", "app/PySide6/vccorlib140.dll",
        "app/shiboken6/vccorlib140.dll", "app/PySide6/msvcp140.dll",
    )}
    assert lgpl_binary_paths(payload, ("app/PySide6/", "app/shiboken6/")) == ["app/PySide6/Qt6Core.dll"]


@pytest.mark.parametrize(("family", "file"), [("pyfmi-", "static.patch"), ("assimulo-", "bld.bat")])
def test_index_refuses_missing_recipe_material(recipes, family, file):
    matches = [name for name in recipes if "/" + family in name and name.endswith("/recipe/" + file)]
    assert len(matches) == 1
    del recipes[matches[0]]
    with pytest.raises(ValueError, match="Missing producer recipe"):
        producer_recipes(recipes)


def test_post_build_revision_only_updates_external_documentary_tools():
    validate_post_build_paths({"tools/agent/generate_source_master_index.py", "doc/validation/l7_lc_rc10_qualification.md"})


@pytest.mark.parametrize("path", ["gui/pyxcybsim_workbench/main_window.py", "core/llm/client.py",
    "THIRD_PARTY_NOTICES.md", "packaging/math_native_runtime.json", "doc/legal/LicYDist.md"])
def test_post_build_revision_cannot_relabel_changed_runtime_or_opinion(path):
    with pytest.raises(ValueError, match="outside external documentary"):
        validate_post_build_paths({path})
