"""Missing build/relink information cannot produce a successful source index."""
import pytest

from tools.agent.generate_source_master_index import producer_recipes

pytestmark = pytest.mark.sandbox


@pytest.fixture
def recipes():
    names = {}
    for family, patches in (("pyfmi-2.22.0-build", ("static.patch", "no_distutils.patch")),
                            ("assimulo-3.6.0-build", ("link.patch", "no_distutils.patch"))):
        for file in ("meta.yaml", "bld.bat", *patches):
            names[f"dist/l7-r2-native-source-evidence/conda-recipes/{family}/recipe/{file}"] = {}
    return names


def test_index_requires_both_producer_builds_and_their_patches(recipes):
    assert len(producer_recipes(recipes)) == 8


@pytest.mark.parametrize("missing", ["pyfmi-2.22.0-build/recipe/static.patch",
                                    "assimulo-3.6.0-build/recipe/bld.bat"])
def test_index_refuses_missing_recipe_material(recipes, missing):
    del recipes["dist/l7-r2-native-source-evidence/conda-recipes/" + missing]
    with pytest.raises(ValueError, match="Missing producer recipe"):
        producer_recipes(recipes)
