"""The runtime thread policy: bounded BLAS/OpenMP pools, explicit settings kept.

D2-P0 (2026-09-24) found that every interpreter of the distributed runtime
committed about 123 MiB per logical CPU at ``import numpy``: the shipped OpenBLAS
started one pool thread per CPU. Two such processes exhausted a clean 4 GB,
24-CPU guest. ``core/config/runtime_threads.py`` bounds the recognised thread
controls to one thread unless the user set them. The D1/D2 layout applies it
from its generated ``sitecustomize.py`` (``packaging/build_portable.py``) before
NumPy can load, and acceptance step 13 proves it on the artifact.

These tests cover the policy itself, the generated ``sitecustomize.py`` in
fresh interpreters (om_env's NumPy loads the same conda-forge OpenBLAS the
artifact ships), and the acceptance check -- including that it fails without the
policy.

``packaging`` has no ``__init__.py`` and must not shadow the PyPI distribution,
so its scripts are loaded by file path.
"""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import types
from pathlib import Path

import pytest

from core.config import runtime_threads

pytestmark = pytest.mark.sandbox

ROOT = Path(__file__).resolve().parents[1]
CONTROLS = runtime_threads.THREAD_CONTROLS


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


# ------------------------------------------------------------------ the policy


def test_the_recognised_thread_controls_are_covered() -> None:
    # The Simulation Manager guidance and the tutorial notebooks set exactly these.
    assert set(CONTROLS) == {
        "OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS",
    }
    assert runtime_threads.DEFAULT_THREADS == "1"


def test_every_unset_control_defaults_to_one_thread() -> None:
    env: dict[str, str] = {"UNRELATED": "kept"}

    applied = runtime_threads.apply_thread_policy(env)

    assert applied == {name: "1" for name in CONTROLS}
    assert env == {"UNRELATED": "kept", **applied}


@pytest.mark.parametrize("name", CONTROLS)
def test_an_explicit_setting_is_never_overwritten(name: str) -> None:
    env = {name: "8"}

    applied = runtime_threads.apply_thread_policy(env)

    assert env[name] == "8"
    assert name not in applied
    assert all(env[other] == "1" for other in CONTROLS if other != name)


def test_zero_is_an_explicit_request_for_the_library_default_and_is_kept() -> None:
    env = {"OPENBLAS_NUM_THREADS": "0"}

    runtime_threads.apply_thread_policy(env)

    assert env["OPENBLAS_NUM_THREADS"] == "0"


@pytest.mark.parametrize("blank", ["", " ", "\t"])
def test_a_blank_value_counts_as_unset(blank: str) -> None:
    # OpenBLAS reads a blank value as "no limit"; keeping it would keep the unbounded pool.
    env = {"OPENBLAS_NUM_THREADS": blank}

    applied = runtime_threads.apply_thread_policy(env)

    assert env["OPENBLAS_NUM_THREADS"] == "1"
    assert "OPENBLAS_NUM_THREADS" in applied


def test_applying_twice_changes_nothing_the_second_time() -> None:
    env: dict[str, str] = {}
    runtime_threads.apply_thread_policy(env)
    snapshot = dict(env)

    assert runtime_threads.apply_thread_policy(env) == {}
    assert env == snapshot


def test_the_default_target_is_the_process_environment(monkeypatch) -> None:
    fake: dict[str, str] = {"OMP_NUM_THREADS": "2"}
    monkeypatch.setattr(runtime_threads, "os", types.SimpleNamespace(environ=fake))

    runtime_threads.apply_thread_policy()

    assert fake["OMP_NUM_THREADS"] == "2"
    assert fake["OPENBLAS_NUM_THREADS"] == "1"


def test_the_policy_module_imports_only_the_standard_library() -> None:
    # It runs at interpreter startup, before NumPy may load; it must not load NumPy
    # (or anything of the product) itself.
    code = (
        "import importlib.util, json, sys\n"
        f"spec = importlib.util.spec_from_file_location('p', {str(ROOT / 'core/config/runtime_threads.py')!r})\n"
        "module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)\n"
        "print(json.dumps(sorted(m for m in sys.modules if m.split('.')[0] in "
        "('numpy', 'scipy', 'core', 'gui', 'models', 'threadpoolctl'))))\n"
    )
    completed = subprocess.run([sys.executable, "-S", "-c", code], capture_output=True,
                               text=True, timeout=120, check=False)

    assert completed.returncode == 0, completed.stderr
    assert json.loads(completed.stdout) == []


# ------------------------------------------- the generated sitecustomize.py


def _build_portable():
    return _load("build_portable_under_test", ROOT / "packaging" / "build_portable.py")


def _stage_app(tmp_path: Path) -> Path:
    """An app/ folder as the D1 build lays it out, reduced to what startup touches."""
    app = tmp_path / "artifact" / "app"
    (app / "core" / "config").mkdir(parents=True)
    (app / "sitecustomize.py").write_text(_build_portable().sitecustomize_source(),
                                          encoding="utf-8")
    shutil.copy2(ROOT / "core" / "config" / "runtime_threads.py",
                 app / "core" / "config" / "runtime_threads.py")
    return app


def _env(app: Path | None, **explicit: str) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k not in CONTROLS and k != "PYTHONPATH"}
    if app is not None:
        env["PYTHONPATH"] = str(app)  # om_env's site then imports app/sitecustomize.py
    env.update(explicit)
    return env


def _child(code: str, env: dict[str, str], cwd: Path) -> dict:
    completed = subprocess.run([sys.executable, "-B", "-c", code], env=env, cwd=cwd,
                               capture_output=True, text=True, timeout=300, check=False)
    assert completed.returncode == 0, completed.stdout + completed.stderr
    assert "Error in sitecustomize" not in completed.stderr, completed.stderr
    return json.loads(completed.stdout.strip().splitlines()[-1])


_REPORT = (
    "import json, os, sys\n"
    f"env = {{n: os.environ.get(n) for n in {list(CONTROLS)!r}}}\n"
    "loaded_numpy = 'numpy' in sys.modules\n"
)


def test_the_generated_sitecustomize_bounds_every_control_before_numpy(tmp_path: Path) -> None:
    app = _stage_app(tmp_path)

    seen = _child(_REPORT + "print(json.dumps({'env': env, 'numpy': loaded_numpy}))",
                  _env(app), tmp_path)

    assert seen["env"] == {name: "1" for name in CONTROLS}
    assert seen["numpy"] is False


def test_the_generated_sitecustomize_keeps_explicit_settings(tmp_path: Path) -> None:
    app = _stage_app(tmp_path)
    explicit = {name: str(index + 2) for index, name in enumerate(CONTROLS)}

    seen = _child(_REPORT + "print(json.dumps({'env': env}))", _env(app, **explicit), tmp_path)

    assert seen["env"] == explicit


def _openblas_threads(app: Path | None, tmp_path: Path, **explicit: str) -> list[int]:
    seen = _child(
        "import json, numpy, threadpoolctl\n"
        "print(json.dumps([i['num_threads'] for i in threadpoolctl.threadpool_info() "
        "if i.get('internal_api') == 'openblas']))",
        _env(app, **explicit), tmp_path,
    )
    if not seen:
        pytest.skip("this interpreter's NumPy does not load OpenBLAS")
    return seen


def test_the_real_openblas_pool_is_bounded_and_an_override_is_honoured(tmp_path: Path) -> None:
    app = _stage_app(tmp_path)
    cpus = os.cpu_count() or 1

    assert set(_openblas_threads(app, tmp_path)) == {1}
    assert set(_openblas_threads(app, tmp_path, OPENBLAS_NUM_THREADS="3")) == {min(3, cpus)}
    if cpus > 1:
        # Without the policy the pool is not bounded: the defect this guards against.
        assert set(_openblas_threads(None, tmp_path)) == {cpus}


def test_a_user_core_package_cannot_shadow_the_policy(tmp_path: Path) -> None:
    app = _stage_app(tmp_path)
    user = tmp_path / "user_project"
    (user / "core" / "config").mkdir(parents=True)
    (user / "core" / "__init__.py").write_text("raise RuntimeError('user core imported')\n",
                                               encoding="utf-8")
    (user / "core" / "config" / "runtime_threads.py").write_text(
        "raise RuntimeError('user policy imported')\n", encoding="utf-8")
    script = user / "report.py"
    script.write_text(_REPORT + "print(json.dumps({'env': env}))\n", encoding="utf-8")

    completed = subprocess.run([sys.executable, "-B", str(script)], env=_env(app), cwd=user,
                               capture_output=True, text=True, timeout=120, check=False)

    assert completed.returncode == 0, completed.stdout + completed.stderr
    assert "Error in sitecustomize" not in completed.stderr, completed.stderr
    assert json.loads(completed.stdout)["env"] == {name: "1" for name in CONTROLS}


def test_the_generated_sitecustomize_still_registers_native_dlls_first() -> None:
    source = _build_portable().sitecustomize_source()

    compile(source, "sitecustomize.py", "exec")
    assert "os.add_dll_directory(str(_native))" in source
    assert source.index("add_dll_directory") < source.index("apply_thread_policy()")
    assert "core\" / \"config\" / \"runtime_threads.py\"" in source
    assert "from core" not in source and "import core" not in source


def test_the_build_writes_the_generated_sitecustomize() -> None:
    build_source = (ROOT / "packaging" / "build_portable.py").read_text(encoding="utf-8")

    assert '(app_dir / "sitecustomize.py").write_text(sitecustomize_source()' in build_source


# ------------------------------------------------ acceptance step 13


def _clean_host():
    return _load("cha_thread_policy_under_test", ROOT / "packaging" / "clean_host_acceptance.py")


@pytest.mark.skipif(sys.platform != "win32", reason="the probe reads Windows process counters")
def test_the_acceptance_check_passes_with_the_policy(tmp_path: Path) -> None:
    app = _stage_app(tmp_path)

    detail = _clean_host().run_thread_policy_checks(python=sys.executable, package_root=ROOT,
                                                     base_env=_env(app))

    assert "default to 1 before NumPy loads" in detail
    assert "same in a spawned worker" in detail
    assert "explicit values kept and honoured" in detail


@pytest.mark.skipif(sys.platform != "win32", reason="the probe reads Windows process counters")
def test_the_acceptance_check_fails_without_the_policy(tmp_path: Path) -> None:
    with pytest.raises(AssertionError, match="startup left the thread controls"):
        _clean_host().run_thread_policy_checks(python=sys.executable, package_root=ROOT,
                                               base_env=_env(None))


def test_clean_host_main_registers_the_thread_policy_step() -> None:
    source = (ROOT / "packaging" / "clean_host_acceptance.py").read_text(encoding="utf-8")

    assert ('step(13, "Native thread pools are bounded before NumPy loads; explicit settings '
            'are kept"') in source
    assert "s13_thread_policy)" in source
