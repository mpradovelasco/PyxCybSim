"""Check 4 of the D1 active-Conda coexistence harness, against simulated artifacts.

`packaging/active_conda_compatibility.py` runs against a real artifact only with
its own interpreter. These tests prove check 4's logic -- the expected NumPy and
SciPy versions come from the artifact's single conda metadata directory each, and
the imported modules must be the artifact's own trees -- on artifact layouts
built in a temporary directory. Nothing here builds or launches an artifact.
"""

from __future__ import annotations

import importlib.util
import os
import shutil
import subprocess
import sys
import types
from pathlib import Path

import pytest

pytestmark = pytest.mark.sandbox

ROOT = Path(__file__).resolve().parents[1]
HARNESS = ROOT / "packaging" / "active_conda_compatibility.py"

#: What the D1 accepted on the final source freeze `8b8286d` ships.
SHIPPED = {"numpy": "2.5.3", "scipy": "1.18.1"}


@pytest.fixture
def acc():
    if sys.platform != "win32":
        pytest.skip("the active-Conda harness is Windows-only (ctypes.wintypes, psapi)")
    spec = importlib.util.spec_from_file_location("active_conda_under_test", HARNESS)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _make_artifact(root: Path, versions: dict[str, str] = SHIPPED) -> Path:
    """An artifact `app/` holding a package tree and conda metadata per distribution."""
    app = root / "artifact" / "app"
    for name, version in versions.items():
        _make_package(app / name, version)
        dist = app / f"{name}-{version}.dist-info"
        dist.mkdir()
        (dist / "METADATA").write_text(
            f"Metadata-Version: 2.4\nName: {name}\nVersion: {version}\n", encoding="utf-8"
        )
        (dist / "INSTALLER").write_text("conda\n", encoding="utf-8")
    return app


def _make_package(package: Path, version: str) -> Path:
    package.mkdir(parents=True)
    init = package / "__init__.py"
    init.write_text(f'__version__ = "{version}"\n', encoding="utf-8")
    return init


def _module(name: str, init: Path, version: str) -> types.ModuleType:
    module = types.ModuleType(name)
    module.__file__ = str(init)
    module.__version__ = version
    return module


def _own(app: Path, name: str) -> types.ModuleType:
    return _module(name, app / name / "__init__.py", SHIPPED[name])


@pytest.mark.parametrize(
    "versions",
    [SHIPPED, {"numpy": "9.1.0", "scipy": "2.0.0rc1"}],
    ids=["accepted-d1", "any-version"],
)
def test_the_artifacts_own_modules_pass_at_the_version_it_ships(
    acc, tmp_path: Path, versions: dict[str, str]
) -> None:
    app = _make_artifact(tmp_path, versions)

    for name, version in versions.items():
        detail = acc._require_shipped_distribution(
            _module(name, app / name / "__init__.py", version), app
        )
        assert detail.startswith(f"{name} {version} (conda, {name}-{version}.dist-info) from ")


def test_check_4_passes_when_the_artifacts_trees_are_the_ones_imported(tmp_path: Path) -> None:
    # End to end: a child interpreter really imports numpy and scipy from the
    # simulated artifact, as the portable interpreter imports them from app/.
    if sys.platform != "win32":
        pytest.skip("the active-Conda harness is Windows-only (ctypes.wintypes, psapi)")
    app = _make_artifact(tmp_path)
    code = (
        "import importlib.util\n"
        "from pathlib import Path\n"
        f"spec = importlib.util.spec_from_file_location('acc', {str(HARNESS)!r})\n"
        "acc = importlib.util.module_from_spec(spec)\n"
        "spec.loader.exec_module(acc)\n"
        f"print(acc.c4_numpy_scipy_are_portable(app_dir=Path({str(app)!r})))\n"
    )

    completed = subprocess.run(
        [sys.executable, "-B", "-c", code],
        cwd=tmp_path,
        env={**os.environ, "PYTHONPATH": str(app)},
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )

    assert completed.returncode == 0, completed.stdout + completed.stderr
    assert "numpy 2.5.3 (conda, numpy-2.5.3.dist-info)" in completed.stdout
    assert "scipy 1.18.1 (conda, scipy-1.18.1.dist-info)" in completed.stdout


def test_check_4_fails_when_the_imported_modules_are_not_the_artifacts(
    acc, tmp_path: Path
) -> None:
    # This interpreter's real numpy, wherever it lives, is not the simulated artifact's.
    app = _make_artifact(tmp_path)

    with pytest.raises(AssertionError, match="numpy (resolves into a Conda environment|was imported from)"):
        acc.c4_numpy_scipy_are_portable(app_dir=app)


def test_a_module_from_a_conda_environment_is_contamination(acc, tmp_path: Path) -> None:
    app = _make_artifact(tmp_path)
    init = _make_package(tmp_path / "om_env" / "Lib" / "site-packages" / "scipy", "1.18.1")

    with pytest.raises(AssertionError, match="scipy resolves into a Conda environment"):
        acc._require_shipped_distribution(_module("scipy", init, "1.18.1"), app)


@pytest.mark.parametrize(
    "location",
    [("elsewhere", "numpy"), ("artifact", "app", "vendored", "numpy")],
    ids=["outside-the-artifact", "inside-but-not-the-shipped-tree"],
)
def test_a_module_at_the_right_version_but_the_wrong_place_fails(
    acc, tmp_path: Path, location: tuple[str, ...]
) -> None:
    app = _make_artifact(tmp_path)
    init = _make_package(tmp_path.joinpath(*location), "2.5.3")

    with pytest.raises(AssertionError, match="numpy was imported from .*, not the artifact's"):
        acc._require_shipped_distribution(_module("numpy", init, "2.5.3"), app)


def test_a_runtime_version_that_disagrees_with_the_metadata_fails(acc, tmp_path: Path) -> None:
    app = _make_artifact(tmp_path)

    with pytest.raises(AssertionError, match=r"scipy reports 1\.18\.0, but the artifact's "
                                             r"scipy-1\.18\.1\.dist-info says 1\.18\.1"):
        acc._require_shipped_distribution(
            _module("scipy", app / "scipy" / "__init__.py", "1.18.0"), app
        )


def test_missing_metadata_fails(acc, tmp_path: Path) -> None:
    app = _make_artifact(tmp_path)
    shutil.rmtree(app / "scipy-1.18.1.dist-info")

    with pytest.raises(AssertionError, match=r"exactly one scipy-\*\.dist-info .* found 0"):
        acc._require_shipped_distribution(_own(app, "scipy"), app)


def test_duplicated_metadata_fails(acc, tmp_path: Path) -> None:
    # A second metadata directory, such as a pip wheel's left beside conda's,
    # leaves the shipped version ambiguous.
    app = _make_artifact(tmp_path)
    shutil.copytree(app / "numpy-2.5.3.dist-info", app / "numpy-2.4.0.dist-info")

    with pytest.raises(AssertionError, match=r"exactly one numpy-\*\.dist-info .* found 2"):
        acc._require_shipped_distribution(_own(app, "numpy"), app)


@pytest.mark.parametrize("installer", ["pip\n", None], ids=["pip", "missing"])
def test_metadata_not_installed_by_conda_fails(
    acc, tmp_path: Path, installer: str | None
) -> None:
    app = _make_artifact(tmp_path)
    installer_file = app / "numpy-2.5.3.dist-info" / "INSTALLER"
    if installer is None:
        installer_file.unlink()
    else:
        installer_file.write_text(installer, encoding="utf-8")

    with pytest.raises(AssertionError, match="numpy-2.5.3.dist-info was installed by .*, not conda"):
        acc._require_shipped_distribution(_own(app, "numpy"), app)


@pytest.mark.parametrize(
    ("metadata", "message"),
    [
        (None, "has no METADATA"),
        ("Metadata-Version: 2.4\nName: numpy\n", "version None, not numpy"),
        ("Metadata-Version: 2.4\nName: numpy-stub\nVersion: 2.5.3\n", "names 'numpy-stub'"),
        ("Metadata-Version: 2.4\nName: numpy\nVersion: 2.5.4\n",
         "disagrees with its METADATA version 2.5.4"),
    ],
    ids=["no-metadata", "no-version", "other-name", "renamed-directory"],
)
def test_unusable_metadata_fails(
    acc, tmp_path: Path, metadata: str | None, message: str
) -> None:
    app = _make_artifact(tmp_path)
    metadata_file = app / "numpy-2.5.3.dist-info" / "METADATA"
    if metadata is None:
        metadata_file.unlink()
    else:
        metadata_file.write_text(metadata, encoding="utf-8")

    with pytest.raises(AssertionError, match=message):
        acc._require_shipped_distribution(_own(app, "numpy"), app)


def test_main_registers_check_4_without_a_hard_coded_version() -> None:
    source = HARNESS.read_text(encoding="utf-8")

    assert ('check(4, "NumPy and SciPy are the portable versions", '
            "c4_numpy_scipy_are_portable)") in source
    assert '"1.18.0"' not in source and '"2.5.3"' not in source
