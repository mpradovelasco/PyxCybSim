"""Logic of the D1/D2 acceptance generation checks (follow-up #3, phase 3.3).

`packaging/clean_host_acceptance.py` step 11 and the D2 installer's generation
check run against real artifacts only in a clean-host campaign. These tests run
the same functions against this checkout and simulated installation trees, so
the harness logic is proven before the next campaign uses it. Nothing here
builds, installs, or launches an artifact.
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.sandbox

ROOT = Path(__file__).resolve().parents[1]
CLEAN_HOST = ROOT / "packaging" / "clean_host_acceptance.py"
D2_CHECKS = ROOT / "packaging" / "d2_installer_checks.py"


def _run_child(code: str, cwd: Path) -> subprocess.CompletedProcess[str]:
    # The harness installs an import blocker, so it runs in its own interpreter.
    return subprocess.run(
        [sys.executable, "-c", code],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
        timeout=300,
    )


def _harness_prelude() -> str:
    return (
        "import importlib.util, sys\n"
        "from pathlib import Path\n"
        f"spec = importlib.util.spec_from_file_location('cha', {str(CLEAN_HOST)!r})\n"
        "cha = importlib.util.module_from_spec(spec)\n"
        "spec.loader.exec_module(cha)\n"
    )


def test_generation_check_passes_from_the_checkout_without_developer_trees(tmp_path: Path) -> None:
    install = tmp_path / "fake_install"
    install.mkdir()
    (install / "payload.txt").write_text("shipped\n", encoding="utf-8")
    code = _harness_prelude() + (
        f"print(cha.run_generation_checks(package_root=Path({str(ROOT)!r}), "
        f"install_root=Path({str(install)!r}), project=Path({str(tmp_path / 'project')!r}), "
        "expect_installation_guard=False))\n"
        "try:\n"
        "    import scripts.modelspec_generate\n"
        "except ImportError as exc:\n"
        "    print('BLOCKED', exc)\n"
    )

    completed = _run_child(code, tmp_path)

    assert completed.returncode == 0, completed.stdout + completed.stderr
    assert "8 artifacts generated" in completed.stdout
    assert "BLOCKED developer-only tree imported by the product" in completed.stdout
    project = tmp_path / "project"
    for relative in (
        "models/models_py/two_comp_depot.py",
        "models/models_py/simple_tmdd_hybrid.py",
        "explicit_models/two_comp_depot.py",
        "experiments/case.py",
        "experiments/external.py",
        "experiments/external_real_demo.py",
        "experiments/case.ipynb",
        "experiments/external_real_demo.ipynb",
    ):
        assert (project / relative).is_file(), relative
    assert sorted(p.name for p in install.iterdir()) == ["payload.txt"]


def test_generation_check_exercises_the_installation_guard(tmp_path: Path) -> None:
    # The shipped `models/` tree stands in for an installation: the guard must
    # refuse a default output beside its .modelspec, and nothing may be added.
    shipped = ROOT / "models"
    before = sorted(p.as_posix() for p in shipped.rglob("*") if "__pycache__" not in p.parts)
    code = _harness_prelude() + (
        "import core.config.paths as config_paths\n"
        f"config_paths.installation_root = lambda: Path({str(shipped)!r})\n"
        f"print(cha.run_generation_checks(package_root=Path({str(ROOT)!r}), "
        f"install_root=Path({str(shipped)!r}), project=Path({str(tmp_path / 'project')!r})))\n"
    )

    completed = _run_child(code, tmp_path)

    assert completed.returncode == 0, completed.stdout + completed.stderr
    assert "refused (blocked/protected_output)" in completed.stdout
    after = sorted(p.as_posix() for p in shipped.rglob("*") if "__pycache__" not in p.parts)
    assert after == before


def test_generation_check_rejects_a_project_inside_the_installation(tmp_path: Path) -> None:
    install = tmp_path / "install"
    install.mkdir()
    code = _harness_prelude() + (
        "try:\n"
        f"    cha.run_generation_checks(package_root=Path({str(ROOT)!r}), "
        f"install_root=Path({str(install)!r}), project=Path({str(install / 'project')!r}), "
        "expect_installation_guard=False)\n"
        "except AssertionError as exc:\n"
        "    print('REJECTED', exc)\n"
    )

    completed = _run_child(code, tmp_path)

    assert completed.returncode == 0, completed.stdout + completed.stderr
    assert "REJECTED the user project" in completed.stdout


def test_generation_check_rejects_code_loaded_from_elsewhere(tmp_path: Path) -> None:
    # package_root names a directory the product was NOT loaded from.
    code = _harness_prelude() + (
        "try:\n"
        f"    cha.run_generation_checks(package_root=Path({str(tmp_path / 'elsewhere')!r}), "
        f"install_root=Path({str(tmp_path / 'install')!r}), "
        f"project=Path({str(tmp_path / 'project')!r}), expect_installation_guard=False)\n"
        "except AssertionError as exc:\n"
        "    print('REJECTED', exc)\n"
    )
    (tmp_path / "install").mkdir()

    completed = _run_child(code, tmp_path)

    assert completed.returncode == 0, completed.stdout + completed.stderr
    assert "REJECTED models.models_py loaded from" in completed.stdout


def test_generation_check_refuses_a_non_empty_project_and_overwrites_nothing(
    tmp_path: Path,
) -> None:
    # PR #5 review: pointed at a real project, the check must not replace user sources.
    project = tmp_path / "project"
    user_spec = project / "models" / "models_py" / "two_comp_depot.modelspec"
    user_spec.parent.mkdir(parents=True)
    user_spec.write_text("user-owned source\n", encoding="utf-8")
    (tmp_path / "install").mkdir()
    code = _harness_prelude() + (
        "try:\n"
        f"    cha.run_generation_checks(package_root=Path({str(ROOT)!r}), "
        f"install_root=Path({str(tmp_path / 'install')!r}), project=Path({str(project)!r}), "
        "expect_installation_guard=False)\n"
        "except AssertionError as exc:\n"
        "    print('REJECTED', exc)\n"
    )

    completed = _run_child(code, tmp_path)

    assert completed.returncode == 0, completed.stdout + completed.stderr
    assert "must be new or empty" in completed.stdout
    assert user_spec.read_text(encoding="utf-8") == "user-owned source\n"
    assert [p.name for p in project.rglob("*") if p.is_file()] == ["two_comp_depot.modelspec"]


def _load_clean_host():
    spec = importlib.util.spec_from_file_location("cha_under_test", CLEAN_HOST)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_step_11_runs_in_a_new_subfolder_of_the_user_project(tmp_path: Path) -> None:
    module = _load_clean_host()
    install = tmp_path / "install"
    install.mkdir()
    user_project = tmp_path / "my_project"
    user_project.mkdir()
    (user_project / "case.experimentspec").write_text("mine\n", encoding="utf-8")

    first = module.fresh_generation_project(user_project, install_root=install)
    second = module.fresh_generation_project(user_project, install_root=install)

    assert first.parent == user_project and second.parent == user_project
    assert first != second
    assert list(first.iterdir()) == [] and list(second.iterdir()) == []
    assert (user_project / "case.experimentspec").read_text(encoding="utf-8") == "mine\n"


def test_step_11_refuses_a_user_project_inside_the_artifact_before_creating_anything(
    tmp_path: Path,
) -> None:
    # PR #5 review: a rejected run must not have created a folder in the artifact.
    module = _load_clean_host()
    install = tmp_path / "artifact"
    (install / "app").mkdir(parents=True)
    before = sorted(p.as_posix() for p in install.rglob("*"))

    with pytest.raises(AssertionError, match="is inside the installation"):
        module.fresh_generation_project(install / "app" / "project", install_root=install)

    assert sorted(p.as_posix() for p in install.rglob("*")) == before


def test_install_snapshot_reports_added_removed_and_modified_files(tmp_path: Path) -> None:
    # PR #5 review: an in-place overwrite or a deletion must fail the check too.
    module = _load_clean_host()
    (tmp_path / "keep.py").write_text("a\n", encoding="utf-8")
    (tmp_path / "edit.py").write_text("b\n", encoding="utf-8")
    (tmp_path / "gone.py").write_text("c\n", encoding="utf-8")
    before = module._install_snapshot(tmp_path)

    (tmp_path / "edit.py").write_text("b-changed\n", encoding="utf-8")
    (tmp_path / "gone.py").unlink()
    (tmp_path / "new.py").write_text("d\n", encoding="utf-8")
    (tmp_path / "__pycache__").mkdir()
    (tmp_path / "__pycache__" / "x.pyc").write_bytes(b"\0")

    assert module._snapshot_changes(before, module._install_snapshot(tmp_path)) == [
        "added new.py",
        "removed gone.py",
        "modified edit.py",
    ]


def test_clean_host_main_registers_the_generation_step() -> None:
    source = CLEAN_HOST.read_text(encoding="utf-8")

    assert 'step(11, "Workbench generation writes into a user project, never the artifact"' in source
    assert '"--user-project"' in source


def test_binding_check_passes_from_the_checkout(tmp_path: Path) -> None:
    """Follow-up #4: step 12 binds one project file on every route, and refuses a clash."""

    install = tmp_path / "fake_install"
    install.mkdir()
    (install / "payload.txt").write_text("shipped\n", encoding="utf-8")
    project = tmp_path / "project"
    code = _harness_prelude() + (
        f"print(cha.run_project_binding_checks(package_root=Path({str(ROOT)!r}), "
        f"install_root=Path({str(install)!r}), project=Path({str(project)!r})))\n"
    )

    completed = _run_child(code, tmp_path)

    assert completed.returncode == 0, completed.stdout + completed.stderr
    assert "project model models/models_py/acceptance_depot.py bound by the Workbench" in (
        completed.stdout
    )
    assert "refused as ambiguous" in completed.stdout
    for relative in ("models/models_py/acceptance_depot.py", "experiments/case.py",
                     "experiments/case.ipynb", ".pyxcybsim/config.json"):
        assert (project / relative).is_file(), relative
    assert sorted(p.name for p in install.iterdir()) == ["payload.txt"]


def test_binding_check_refuses_a_non_empty_project(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    (project / "mine.txt").write_text("user file\n", encoding="utf-8")
    code = _harness_prelude() + (
        f"cha.run_project_binding_checks(package_root=Path({str(ROOT)!r}), "
        f"install_root=Path({str(tmp_path / 'install')!r}), project=Path({str(project)!r}))\n"
    )

    completed = _run_child(code, tmp_path)

    assert completed.returncode != 0
    assert "must be new or empty" in completed.stderr
    assert sorted(p.name for p in project.iterdir()) == ["mine.txt"]


def _load_clean_host():
    spec = importlib.util.spec_from_file_location("cha_under_test", CLEAN_HOST)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_store_alias_is_recognised_only_as_the_real_windows_alias(d2_checks, tmp_path: Path) -> None:
    """Harness-only (D2-P1 guest): the stock WindowsApps alias is not an external Python.

    A plain zero-length file in a WindowsApps folder is not a reparse point, and a real
    interpreter is not zero-length, so neither is excused.
    """

    cha = _load_clean_host()
    fake = tmp_path / "Microsoft" / "WindowsApps" / "python.exe"
    fake.parent.mkdir(parents=True)
    fake.write_bytes(b"")
    elsewhere = tmp_path / "python.exe"
    elsewhere.write_bytes(b"")
    for module in (cha, d2_checks):
        assert not module.is_store_alias(fake)
        assert not module.is_store_alias(elsewhere)
        assert not module.is_store_alias(sys.executable)
        assert not module.is_store_alias(tmp_path / "Microsoft" / "WindowsApps" / "missing.exe")

    aliases = sorted((Path.home() / "AppData" / "Local" / "Microsoft" / "WindowsApps").glob("*.exe"))
    real = [p for p in aliases if p.stat(follow_symlinks=False).st_size == 0]
    if not real:
        pytest.skip("no Windows app-execution alias on this host")
    assert cha.is_store_alias(real[0]) and d2_checks.is_store_alias(real[0])


def test_clean_host_main_registers_the_binding_step() -> None:
    source = CLEAN_HOST.read_text(encoding="utf-8")

    assert 'step(12, "A project-generated model binds to the same file on every route"' in source
    assert "s12_project_model_binding(args.user_project)" in source


@pytest.fixture
def d2_checks():
    if sys.platform != "win32":
        pytest.skip("the D2 installer checks use winreg")
    spec = importlib.util.spec_from_file_location("d2_installer_checks_under_test", D2_CHECKS)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_d2_generation_check_writes_into_the_user_project_and_survives(
    d2_checks, tmp_path: Path
) -> None:
    install = tmp_path / "install"
    install.mkdir()
    (install / "payload.txt").write_text("shipped\n", encoding="utf-8")
    user_project = tmp_path / "user_project"
    user_project.mkdir()

    detail = d2_checks.pre_generation_into_user_project(
        install, user_project, python=Path(sys.executable)
    )

    assert "3 files generated" in detail
    generated = user_project / d2_checks.GENERATED_DIR
    manifest = json.loads(
        (user_project / d2_checks.GENERATED_MANIFEST).read_text(encoding="utf-8")
    )
    assert sorted(manifest) == [
        "experiments/case.ipynb",
        "experiments/case.py",
        "models/models_py/two_comp_depot.py",
    ]
    assert sorted(p.name for p in install.iterdir()) == ["payload.txt"]
    assert "3 generated project files untouched" in d2_checks.post_generated_files_preserved(
        user_project
    )

    (generated / "experiments" / "case.py").write_text("# edited\n", encoding="utf-8")
    with pytest.raises(AssertionError, match="was modified"):
        d2_checks.post_generated_files_preserved(user_project)
    (generated / "experiments" / "case.py").unlink()
    with pytest.raises(AssertionError, match="DESTROYED A GENERATED PROJECT FILE"):
        d2_checks.post_generated_files_preserved(user_project)


def test_d2_post_uninstall_requires_the_pre_uninstall_manifest(d2_checks, tmp_path: Path) -> None:
    with pytest.raises(AssertionError, match="run the pre-uninstall phase first"):
        d2_checks.post_generated_files_preserved(tmp_path)


def test_d2_post_uninstall_reports_a_destroyed_generated_folder(d2_checks, tmp_path: Path) -> None:
    # The manifest lives outside the folder it protects, so losing the folder is
    # reported as destroyed user state, not as a missing pre-uninstall phase.
    (tmp_path / d2_checks.GENERATED_MANIFEST).write_text('{"a.py": "0"}', encoding="utf-8")

    with pytest.raises(AssertionError, match="DESTROYED THE GENERATED PROJECT FOLDER"):
        d2_checks.post_generated_files_preserved(tmp_path)


def test_d2_generation_check_refuses_layouts_that_could_overwrite_anything(
    d2_checks, tmp_path: Path
) -> None:
    # PR #5 review: every refusal happens before the probe starts. The bogus
    # interpreter path would make any launch fail with a different message.
    install = tmp_path / "install"
    install.mkdir()
    (install / "payload.txt").write_text("shipped\n", encoding="utf-8")
    bogus = tmp_path / "no_such_python.exe"

    with pytest.raises(AssertionError, match="is inside the installation"):
        d2_checks.pre_generation_into_user_project(install, install / "project", python=bogus)

    user_project = tmp_path / "user_project"
    user_project.mkdir()
    manifest = user_project / d2_checks.GENERATED_MANIFEST
    manifest.write_text("user-owned\n", encoding="utf-8")
    with pytest.raises(AssertionError, match="already exists; refusing to overwrite it"):
        d2_checks.pre_generation_into_user_project(install, user_project, python=bogus)
    assert manifest.read_text(encoding="utf-8") == "user-owned\n"

    manifest.unlink()
    existing = user_project / d2_checks.GENERATED_DIR / "models" / "models_py" / "two_comp_depot.modelspec"
    existing.parent.mkdir(parents=True)
    existing.write_text("user-owned spec\n", encoding="utf-8")
    with pytest.raises(AssertionError, match="already has content; refusing to overwrite it"):
        d2_checks.pre_generation_into_user_project(install, user_project, python=bogus)
    assert existing.read_text(encoding="utf-8") == "user-owned spec\n"
    assert sorted(p.name for p in install.iterdir()) == ["payload.txt"]


def test_d2_generation_check_accepts_relative_paths(
    d2_checks, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # PR #5 review: the probe runs with cwd=user_project, so a relative
    # --user-project must not be resolved a second time by the child.
    (tmp_path / "install").mkdir()
    (tmp_path / "user_project").mkdir()
    monkeypatch.chdir(tmp_path)

    detail = d2_checks.pre_generation_into_user_project(
        Path("install"), Path("user_project"), python=Path(sys.executable)
    )

    assert "3 files generated" in detail
    generated = tmp_path / "user_project" / d2_checks.GENERATED_DIR
    assert (generated / "models" / "models_py" / "two_comp_depot.py").is_file()
    assert not (tmp_path / "user_project" / "user_project").exists()
    assert "3 generated project files untouched" in d2_checks.post_generated_files_preserved(
        Path("user_project")
    )


def test_d2_generation_check_refuses_a_linked_probe_folder(d2_checks, tmp_path: Path) -> None:
    # PR #5 review: a junction (no privilege needed, unlike a symlink) from the
    # probe folder into an empty folder of the installation must be refused
    # before anything is written through it.
    _winapi = pytest.importorskip("_winapi")
    install = tmp_path / "install"
    (install / "empty").mkdir(parents=True)
    user_project = tmp_path / "user_project"
    user_project.mkdir()
    _winapi.CreateJunction(str(install / "empty"), str(user_project / d2_checks.GENERATED_DIR))

    with pytest.raises(AssertionError, match="is a link; refusing to write through it"):
        d2_checks.pre_generation_into_user_project(
            install, user_project, python=tmp_path / "no_such_python.exe"
        )

    assert list((install / "empty").iterdir()) == []


def test_d2_install_snapshot_reports_modified_and_removed_files(d2_checks, tmp_path: Path) -> None:
    (tmp_path / "edit.py").write_text("b\n", encoding="utf-8")
    (tmp_path / "gone.py").write_text("c\n", encoding="utf-8")
    before = d2_checks._install_files(tmp_path)

    (tmp_path / "edit.py").write_text("b-changed\n", encoding="utf-8")
    (tmp_path / "gone.py").unlink()

    assert d2_checks._install_changes(before, d2_checks._install_files(tmp_path)) == [
        "removed gone.py",
        "modified edit.py",
    ]


def test_d2_generation_probe_has_a_hard_timeout(
    d2_checks, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(d2_checks, "_GENERATION_PROBE", "import time; time.sleep(30)")
    monkeypatch.setattr(d2_checks, "GENERATION_PROBE_TIMEOUT_SECONDS", 1)
    (tmp_path / "install").mkdir()

    with pytest.raises(AssertionError, match="did not finish within 1 s"):
        d2_checks.pre_generation_into_user_project(
            tmp_path / "install", tmp_path, python=Path(sys.executable)
        )


def test_d2_phases_register_the_generation_checks() -> None:
    source = D2_CHECKS.read_text(encoding="utf-8")

    assert "pre_generation_into_user_project(install_dir, user_project)" in source
    assert "post_generated_files_preserved(user_project)" in source
