"""The runtime thread policy: bounded BLAS/OpenMP pools, a user's choice kept.

D2-P0 (2026-09-24) found that every interpreter of the distributed runtime
committed about 123 MiB per logical CPU at ``import numpy``: the shipped OpenBLAS
started one pool thread per CPU. Two such processes exhausted a clean 4 GB,
24-CPU guest. ``core/config/runtime_threads.py`` bounds the recognised thread
controls to one thread unless the user chose a thread count. The D1/D2 layout
applies it from its generated ``sitecustomize.py`` (``packaging/build_portable.py``)
before NumPy can load, and acceptance step 13 proves it on the artifact.

These tests cover the policy itself, the generated ``sitecustomize.py`` in
fresh interpreters, and the acceptance check -- including that it fails without
the policy. om_env's NumPy loads the same conda-forge OpenBLAS the artifact
ships, and its assimulo loads the same MSVC OpenMP runtime (vcomp), so the live
pools are checked, not only the environment: a value that survives in the
environment but is ignored by the library is not a kept choice.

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
# Every variable the policy or the libraries read, so a test starts from a user
# who set nothing, whatever the shell running pytest has set.
ALL_THREAD_VARS = (*CONTROLS, "GOTO_NUM_THREADS")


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
    assert set(runtime_threads.FALLBACKS) == set(CONTROLS)


@pytest.mark.parametrize(("value", "expected"), [
    ("1", True), ("8", True), (" 4 ", True),
    (None, False), ("", False), (" ", False), ("0", False), ("-2", False), ("abc", False),
    ("2.5", False),
])
def test_only_a_positive_whole_number_is_a_thread_count(value, expected) -> None:
    assert runtime_threads.is_thread_count(value) is expected


def test_every_unset_control_defaults_to_one_thread() -> None:
    env: dict[str, str] = {"UNRELATED": "kept"}

    applied = runtime_threads.apply_thread_policy(env)

    # All four, including the two whose fallback (OMP) the call itself set.
    assert applied == {name: "1" for name in CONTROLS}
    assert env == {"UNRELATED": "kept", **applied}


@pytest.mark.parametrize("name", CONTROLS)
def test_a_users_thread_count_is_never_overwritten(name: str) -> None:
    env = {name: "8"}

    applied = runtime_threads.apply_thread_policy(env)

    assert env[name] == "8"
    assert name not in applied


def test_a_users_omp_setting_is_left_to_the_libraries_that_fall_back_to_it() -> None:
    env = {"OMP_NUM_THREADS": "3"}

    applied = runtime_threads.apply_thread_policy(env)

    # OpenBLAS, MKL and NumExpr read OMP_NUM_THREADS when their own control is unset.
    assert applied == {}
    assert env == {"OMP_NUM_THREADS": "3"}


def test_a_users_goto_setting_is_left_to_openblas() -> None:
    env = {"GOTO_NUM_THREADS": "3"}

    applied = runtime_threads.apply_thread_policy(env)

    assert "OPENBLAS_NUM_THREADS" not in env
    assert applied == {"OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1", "NUMEXPR_NUM_THREADS": "1"}


@pytest.mark.parametrize("value", ["", " ", "\t", "0", "-1", "abc"])
def test_a_value_the_libraries_ignore_counts_as_unset(value: str) -> None:
    # OpenBLAS reads these as "not set" and falls back to one thread per CPU.
    env = {"OPENBLAS_NUM_THREADS": value, "OMP_NUM_THREADS": value}

    runtime_threads.apply_thread_policy(env)

    assert env["OPENBLAS_NUM_THREADS"] == "1"
    assert env["OMP_NUM_THREADS"] == "1"


def test_applying_twice_changes_nothing_the_second_time() -> None:
    env: dict[str, str] = {}
    runtime_threads.apply_thread_policy(env)
    snapshot = dict(env)

    assert runtime_threads.apply_thread_policy(env) == {}
    assert env == snapshot


def test_the_default_target_is_the_process_environment(monkeypatch) -> None:
    fake: dict[str, str] = {"MKL_NUM_THREADS": "2"}
    monkeypatch.setattr(runtime_threads, "os", types.SimpleNamespace(environ=fake))

    runtime_threads.apply_thread_policy()

    assert fake["MKL_NUM_THREADS"] == "2"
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


def _stage_app(tmp_path: Path, *, policy: bool = True) -> Path:
    """An app/ folder as the D1 build lays it out, reduced to what startup touches."""
    app = tmp_path / "artifact" / "app"
    (app / "core" / "config").mkdir(parents=True)
    (app / "sitecustomize.py").write_text(_build_portable().sitecustomize_source(),
                                          encoding="utf-8")
    if policy:
        shutil.copy2(ROOT / "core" / "config" / "runtime_threads.py",
                     app / "core" / "config" / "runtime_threads.py")
    return app


def _env(app: Path | None, **chosen: str) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k not in ALL_THREAD_VARS and k != "PYTHONPATH"}
    if app is not None:
        env["PYTHONPATH"] = str(app)  # om_env's site then imports app/sitecustomize.py
    env.update(chosen)
    return env


def _run(code: str, env: dict[str, str], cwd: Path) -> subprocess.CompletedProcess:
    completed = subprocess.run([sys.executable, "-B", "-c", code], env=env, cwd=cwd,
                               capture_output=True, text=True, timeout=300, check=False)
    assert completed.returncode == 0, completed.stdout + completed.stderr
    return completed


def _child(code: str, env: dict[str, str], cwd: Path) -> dict:
    completed = _run(code, env, cwd)
    assert "Error in sitecustomize" not in completed.stderr, completed.stderr
    assert "thread policy was not applied" not in completed.stderr, completed.stderr
    return json.loads(completed.stdout.strip().splitlines()[-1])


_REPORT = (
    "import json, os, sys\n"
    f"env = {{n: os.environ.get(n) for n in {list(ALL_THREAD_VARS)!r}}}\n"
    "loaded = sorted(m for m in ('numpy', 'core') if m in sys.modules)\n"
)


def test_the_generated_sitecustomize_bounds_every_control_before_numpy(tmp_path: Path) -> None:
    app = _stage_app(tmp_path)

    seen = _child(_REPORT + "print(json.dumps({'env': env, 'loaded': loaded}))",
                  _env(app), tmp_path)

    assert seen["env"] == {**{name: "1" for name in CONTROLS}, "GOTO_NUM_THREADS": None}
    # Startup ran one standard-library file: neither NumPy nor the product's `core`.
    assert seen["loaded"] == []


def test_the_generated_sitecustomize_keeps_a_users_thread_counts(tmp_path: Path) -> None:
    app = _stage_app(tmp_path)
    chosen = {name: str(index + 2) for index, name in enumerate(CONTROLS)}

    seen = _child(_REPORT + "print(json.dumps({'env': env}))", _env(app, **chosen), tmp_path)

    assert seen["env"] == {**chosen, "GOTO_NUM_THREADS": None}


def _live_pools(app: Path | None, tmp_path: Path, **chosen: str) -> dict[str, list[int]]:
    seen = _child(
        "import json, numpy, threadpoolctl\n"
        "try:\n"
        "    import assimulo.solvers\n"
        "except Exception:\n"
        "    pass\n"
        "pools = threadpoolctl.threadpool_info()\n"
        "print(json.dumps({api: [p['num_threads'] for p in pools if p.get('internal_api') == api]"
        " for api in ('openblas', 'openmp')}))",
        _env(app, **chosen), tmp_path,
    )
    if not seen["openblas"]:
        pytest.skip("this interpreter's NumPy does not load OpenBLAS")
    return seen


@pytest.mark.parametrize(("chosen", "openblas", "openmp"), [
    ({}, 1, 1),
    ({"OPENBLAS_NUM_THREADS": "3"}, 3, 1),
    ({"OMP_NUM_THREADS": "3"}, 3, 3),          # OpenBLAS falls back to the user's OMP value
    ({"GOTO_NUM_THREADS": "3"}, 3, 1),         # ... and to GOTO before OMP
    ({"OPENBLAS_NUM_THREADS": "0"}, 1, 1),     # 0 means "not set" to OpenBLAS: bounded
], ids=["default", "openblas", "omp-only", "goto-only", "openblas-zero"])
def test_the_live_pools_follow_the_policy_and_the_users_choice(
    tmp_path: Path, chosen: dict[str, str], openblas: int, openmp: int,
) -> None:
    app = _stage_app(tmp_path)
    cpus = os.cpu_count() or 1

    pools = _live_pools(app, tmp_path, **chosen)

    assert set(pools["openblas"]) == {min(openblas, cpus)}
    if pools["openmp"]:
        assert set(pools["openmp"]) == {openmp}


def test_without_the_policy_the_pool_is_unbounded(tmp_path: Path) -> None:
    # The defect this guards against. Not "== cpu_count": processor groups and
    # MAX_THREADS can cap it on very large hosts.
    if (os.cpu_count() or 1) < 2:
        pytest.skip("needs more than one logical CPU")

    assert min(_live_pools(None, tmp_path)["openblas"]) > 1


def test_a_missing_policy_is_reported_and_dlls_are_still_registered(tmp_path: Path) -> None:
    app = _stage_app(tmp_path, policy=False)

    completed = _run(_REPORT + "print(json.dumps({'env': env}))", _env(app), tmp_path)

    assert "PyxCybSim: the runtime thread policy was not applied" in completed.stderr
    assert "BLAS/OpenMP thread pools are unbounded" in completed.stderr
    assert "Error in sitecustomize" not in completed.stderr
    assert json.loads(completed.stdout.strip().splitlines()[-1])["env"]["OPENBLAS_NUM_THREADS"] is None


def test_the_generated_sitecustomize_registers_native_dlls_first() -> None:
    source = _build_portable().sitecustomize_source()

    compile(source, "sitecustomize.py", "exec")
    assert "os.add_dll_directory(str(_native))" in source
    assert source.index("add_dll_directory") < source.index("apply_thread_policy()")
    assert "core\" / \"config\" / \"runtime_threads.py\"" in source
    assert "from core" not in source and "import core" not in source


def test_the_build_writes_the_sitecustomize_and_checks_the_policy_took_effect() -> None:
    build_source = (ROOT / "packaging" / "build_portable.py").read_text(encoding="utf-8")

    assert '(app_dir / "sitecustomize.py").write_text(sitecustomize_source()' in build_source
    assert "thread_policy = check_thread_policy(out_dir)" in build_source
    assert '"runtime_thread_policy": thread_policy' in build_source


def test_the_build_refuses_an_artifact_without_the_policy(tmp_path: Path) -> None:
    (tmp_path / "app" / "core" / "config").mkdir(parents=True)

    with pytest.raises(SystemExit, match="thread policy .* is missing"):
        _build_portable().check_thread_policy(tmp_path)


# ------------------------------------------------ acceptance step 13


def _clean_host():
    return _load("cha_thread_policy_under_test", ROOT / "packaging" / "clean_host_acceptance.py")


windows_only = pytest.mark.skipif(sys.platform != "win32",
                                  reason="the probe reads Windows process counters")


@windows_only
def test_the_acceptance_check_passes_with_the_policy(tmp_path: Path) -> None:
    app = _stage_app(tmp_path)

    detail = _clean_host().run_thread_policy_checks(python=sys.executable, package_root=ROOT,
                                                     base_env=_env(app))

    assert "default to 1 before NumPy loads" in detail
    assert "OpenBLAS and OpenMP pools 1 thread" in detail
    assert "same in a spawned worker" in detail
    assert "only OMP_NUM_THREADS; only GOTO_NUM_THREADS" in detail


@windows_only
def test_the_acceptance_check_fails_without_the_policy(tmp_path: Path) -> None:
    with pytest.raises(AssertionError, match="default, process: thread controls"):
        _clean_host().run_thread_policy_checks(python=sys.executable, package_root=ROOT,
                                               base_env=_env(None))


def test_the_acceptance_check_refuses_a_policy_that_drops_a_control(tmp_path: Path) -> None:
    app = _stage_app(tmp_path)
    policy = app / "core" / "config" / "runtime_threads.py"
    policy.write_text(policy.read_text(encoding="utf-8").replace(
        '    "OMP_NUM_THREADS",\n', "", 1), encoding="utf-8")

    with pytest.raises(AssertionError, match="the thread policy owns"):
        _clean_host().run_thread_policy_checks(python=sys.executable, package_root=app,
                                               base_env=_env(app))


def test_clean_host_main_registers_the_thread_policy_step() -> None:
    source = (ROOT / "packaging" / "clean_host_acceptance.py").read_text(encoding="utf-8")

    assert ('step(13, "Native thread pools are bounded before NumPy loads; a user\'s choice '
            'takes effect"') in source
    assert "s13_thread_policy)" in source
