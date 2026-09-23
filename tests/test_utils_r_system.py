from __future__ import annotations

from pathlib import Path

import pytest

pytestmark = [
    pytest.mark.sandbox,
    pytest.mark.integration,
]

import core.models_r.utils_r_system as urs
from core.models_r.utils_r_system import (
    RPathDetectionError,
    RPaths,
    build_clean_r_env,
    build_expected_windows_r_user_lib,
    detect_r_paths,
    detect_r_user_lib,
    detect_r_version,
    infer_r_home_from_rscript,
    resolve_preferred_r_lib,
    _parse_r_version_from_dirname,
)


def test_parse_r_version_from_dirname_valid() -> None:
    assert _parse_r_version_from_dirname("R-4.5.3") == (4, 5, 3)
    assert _parse_r_version_from_dirname("R-3.6.1") == (3, 6, 1)


def test_parse_r_version_from_dirname_invalid() -> None:
    assert _parse_r_version_from_dirname("R-4.5") is None
    assert _parse_r_version_from_dirname("4.5.3") is None
    assert _parse_r_version_from_dirname("foo") is None


def test_build_expected_windows_r_user_lib() -> None:
    home = Path(r"C:\Users\TestUser")
    got = build_expected_windows_r_user_lib((4, 5), user_home=home)
    expected = home / "AppData" / "Local" / "R" / "win-library" / "4.5"
    assert got == expected


def test_resolve_preferred_r_lib_prefers_existing_user_lib(tmp_path: Path) -> None:
    user_lib = tmp_path / "userlib"
    user_lib.mkdir()

    lib1 = tmp_path / "lib1"
    lib1.mkdir()

    rpaths = RPaths(
        rscript=tmp_path / "Rscript.exe",
        r_home=tmp_path / "R",
        r_version_major_minor=(4, 5),
        r_user_lib=user_lib,
        r_lib_paths=(lib1,),
    )

    assert resolve_preferred_r_lib(rpaths) == user_lib


def test_resolve_preferred_r_lib_falls_back_to_first_active_lib(tmp_path: Path) -> None:
    lib1 = tmp_path / "lib1"
    lib1.mkdir()
    lib2 = tmp_path / "lib2"
    lib2.mkdir()

    rpaths = RPaths(
        rscript=tmp_path / "Rscript.exe",
        r_home=tmp_path / "R",
        r_version_major_minor=(4, 5),
        r_user_lib=tmp_path / "missing_userlib",
        r_lib_paths=(lib1, lib2),
    )

    assert resolve_preferred_r_lib(rpaths) == lib1


def test_resolve_preferred_r_lib_returns_none_when_empty(tmp_path: Path) -> None:
    rpaths = RPaths(
        rscript=tmp_path / "Rscript.exe",
        r_home=tmp_path / "R",
        r_version_major_minor=(4, 5),
        r_user_lib=None,
        r_lib_paths=(),
    )

    assert resolve_preferred_r_lib(rpaths) is None


def test_build_clean_r_env_sets_explicit_r_values(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("SYSTEMROOT", r"C:\Windows")
    monkeypatch.setenv("TEMP", r"C:\Temp")
    monkeypatch.setenv("TMP", r"C:\Temp")
    monkeypatch.setenv("PATH", r"C:\Conda\envs\om_env;C:\Other")
    monkeypatch.setenv("R_HOME", r"C:\Bad\R")
    monkeypatch.setenv("R_LIBS_USER", r"C:\Bad\Lib")
    monkeypatch.setenv("R_PROFILE", r"C:\Bad\profile.R")

    r_home = tmp_path / "R-4.5.3"
    (r_home / "bin" / "x64").mkdir(parents=True)
    user_lib = tmp_path / "win-library" / "4.5"
    user_lib.mkdir(parents=True)

    env = build_clean_r_env(
        r_home=r_home,
        r_user_lib=user_lib,
        append_parent_path=False,
    )

    assert env["R_HOME"] == str(r_home)
    assert env["R_LIBS_USER"] == str(user_lib)
    assert str(r_home / "bin" / "x64") in env["PATH"]
    assert str(r_home / "bin") in env["PATH"]
    assert r"C:\Conda\envs\om_env" not in env["PATH"]


def test_build_clean_r_env_can_append_parent_path(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("SYSTEMROOT", r"C:\Windows")
    monkeypatch.setenv("PATH", r"C:\BasePath")

    r_home = tmp_path / "R-4.5.3"
    (r_home / "bin" / "x64").mkdir(parents=True)

    env = build_clean_r_env(
        r_home=r_home,
        r_user_lib=None,
        append_parent_path=True,
    )

    assert env["PATH"].endswith(r"C:\BasePath")


# ---------------------------------------------------------------------------
# Segunda batería: tests con monkeypatch sobre la lógica de detección
# ---------------------------------------------------------------------------

def test_infer_r_home_from_rscript_uses_reported_value(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_run(rscript: Path, expr: str, *, env=None) -> str:
        assert "R.home()" in expr
        return r"C:/Program Files/R/R-4.5.3"

    monkeypatch.setattr(urs, "_run_rscript_expr", fake_run)

    got = infer_r_home_from_rscript(Path(r"C:/Program Files/R/R-4.5.3/bin/Rscript.exe"))
    assert got == Path(r"C:/Program Files/R/R-4.5.3")


def test_detect_r_version_parses_major_minor(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_run(rscript: Path, expr: str, *, env=None) -> str:
        assert "R.version$major" in expr
        return "4.5"

    monkeypatch.setattr(urs, "_run_rscript_expr", fake_run)

    assert detect_r_version(Path("Rscript.exe")) == (4, 5)


def test_detect_r_version_raises_on_bad_format(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_run(rscript: Path, expr: str, *, env=None) -> str:
        return "4.5.3"

    monkeypatch.setattr(urs, "_run_rscript_expr", fake_run)

    with pytest.raises(RPathDetectionError):
        detect_r_version(Path("Rscript.exe"))


def test_detect_r_user_lib_returns_matching_configured_path(monkeypatch: pytest.MonkeyPatch) -> None:
    expected_home = Path(r"C:\Users\Test")

    def fake_run(rscript: Path, expr: str, *, env=None) -> str:
        if 'Sys.getenv("R_LIBS_USER")' in expr:
            return r"C:\Users\Test\AppData\Local\R\win-library\4.5"
        if "normalizePath" in expr:
            return r"C:/Users/Test/AppData/Local/R/win-library/4.5"
        raise AssertionError(f"Unexpected expr: {expr}")

    monkeypatch.setattr(urs, "_run_rscript_expr", fake_run)
    monkeypatch.setattr(urs.Path, "home", staticmethod(lambda: expected_home))

    got = detect_r_user_lib(Path("Rscript.exe"), (4, 5))
    assert got == Path(r"C:/Users/Test/AppData/Local/R/win-library/4.5")


def test_detect_r_user_lib_falls_back_when_configured_version_is_stale(monkeypatch: pytest.MonkeyPatch) -> None:
    expected_home = Path(r"C:\Users\Test")

    def fake_run(rscript: Path, expr: str, *, env=None) -> str:
        if 'Sys.getenv("R_LIBS_USER")' in expr:
            return r"C:\Users\Test\AppData\Local\R\win-library\4.4"
        if "normalizePath" in expr:
            return r"C:/Users/Test/AppData/Local/R/win-library/4.4"
        raise AssertionError(f"Unexpected expr: {expr}")

    monkeypatch.setattr(urs, "_run_rscript_expr", fake_run)
    monkeypatch.setattr(urs.Path, "home", staticmethod(lambda: expected_home))

    got = detect_r_user_lib(Path("Rscript.exe"), (4, 5))
    assert got == expected_home / "AppData" / "Local" / "R" / "win-library" / "4.5"


def test_detect_r_user_lib_accepts_multiple_configured_paths(monkeypatch: pytest.MonkeyPatch) -> None:
    expected_home = Path(r"C:\Users\Test")
    configured = (
        r"C:\Other\lib;"
        r"C:\Users\Test\AppData\Local\R\win-library\4.5"
    )

    def fake_run(rscript: Path, expr: str, *, env=None) -> str:
        if 'Sys.getenv("R_LIBS_USER")' in expr:
            return configured
        if r'"C:/Other/lib"' in expr:
            return r"C:/Other/lib"
        if r'"C:/Users/Test/AppData/Local/R/win-library/4.5"' in expr:
            return r"C:/Users/Test/AppData/Local/R/win-library/4.5"
        raise AssertionError(f"Unexpected expr: {expr}")

    monkeypatch.setattr(urs, "_run_rscript_expr", fake_run)
    monkeypatch.setattr(urs.Path, "home", staticmethod(lambda: expected_home))

    got = detect_r_user_lib(Path("Rscript.exe"), (4, 5))
    assert got == Path(r"C:/Users/Test/AppData/Local/R/win-library/4.5")


def test_detect_r_lib_paths_parses_multiple_lines(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_run(rscript: Path, expr: str, *, env=None) -> str:
        assert ".libPaths()" in expr
        return "\n".join([
            r"C:/Users/Test/AppData/Local/R/win-library/4.5",
            r"C:/Program Files/R/R-4.5.3/library",
        ])

    monkeypatch.setattr(urs, "_run_rscript_expr", fake_run)

    got = urs.detect_r_lib_paths(Path("Rscript.exe"))
    assert got == (
        Path(r"C:/Users/Test/AppData/Local/R/win-library/4.5"),
        Path(r"C:/Program Files/R/R-4.5.3/library"),
    )


def test_detect_r_paths_assembles_full_context(monkeypatch: pytest.MonkeyPatch) -> None:
    rscript = Path(r"C:/Program Files/R/R-4.5.3/bin/x64/Rscript.exe")
    r_home = Path(r"C:/Program Files/R/R-4.5.3")
    r_user_lib = Path(r"C:/Users/Test/AppData/Local/R/win-library/4.5")
    r_lib_paths = (
        r_user_lib,
        Path(r"C:/Program Files/R/R-4.5.3/library"),
    )

    monkeypatch.setattr(urs, "detect_rscript", lambda prefer_system=True: rscript)
    monkeypatch.setattr(urs, "infer_r_home_from_rscript", lambda _: r_home)
    monkeypatch.setattr(urs, "detect_r_version", lambda _: (4, 5))
    monkeypatch.setattr(urs, "detect_r_user_lib", lambda _r, _v: r_user_lib)
    monkeypatch.setattr(urs, "detect_r_lib_paths", lambda _: r_lib_paths)

    got = detect_r_paths(prefer_system=True)

    assert got == RPaths(
        rscript=rscript,
        r_home=r_home,
        r_version_major_minor=(4, 5),
        r_user_lib=r_user_lib,
        r_lib_paths=r_lib_paths,
    )


def test_detect_rscript_prefers_system_when_requested(monkeypatch: pytest.MonkeyPatch) -> None:
    system_rscript = Path(r"C:/Program Files/R/R-4.5.3/bin/x64/Rscript.exe")
    monkeypatch.setattr(urs, "detect_system_rscript", lambda: system_rscript)

    got = urs.detect_rscript(prefer_system=True)
    assert got == system_rscript


def test_detect_rscript_uses_env_override_when_system_not_available(monkeypatch: pytest.MonkeyPatch) -> None:
    env_rscript = Path(r"C:/Custom/R/bin/Rscript.exe")

    monkeypatch.setattr(
        urs,
        "detect_system_rscript",
        lambda: (_ for _ in ()).throw(RPathDetectionError("system not found")),
    )
    monkeypatch.setenv("RSCRIPT", str(env_rscript))
    monkeypatch.setattr(urs, "_validate_rscript", lambda p: (p.resolve(strict=False), Path(r"C:/Custom/R")))

    got = urs.detect_rscript(prefer_system=True)
    assert got == env_rscript.resolve(strict=False)


def test_detect_rscript_uses_path_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    path_rscript = Path(r"C:/Path/Rscript.exe")

    monkeypatch.delenv("RSCRIPT", raising=False)
    monkeypatch.setattr(
        urs,
        "detect_system_rscript",
        lambda: (_ for _ in ()).throw(RPathDetectionError("system not found")),
    )
    monkeypatch.setattr(urs.shutil, "which", lambda name: str(path_rscript) if name == "Rscript" else None)
    monkeypatch.setattr(urs, "_validate_rscript", lambda p: (p.resolve(strict=False), Path(r"C:/R")))

    got = urs.detect_rscript(prefer_system=True)
    assert got == path_rscript.resolve(strict=False)


def test_run_rscript_expr_is_bounded_and_times_out_as_detection_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Decision 2: an Rscript that never answers cannot hang detection."""

    import subprocess

    seen: dict[str, object] = {}

    def fake_run(cmd, **kwargs):
        seen["timeout"] = kwargs.get("timeout")
        raise subprocess.TimeoutExpired(cmd, kwargs.get("timeout"))

    monkeypatch.setattr(urs.subprocess, "run", fake_run)

    with pytest.raises(urs.RscriptTimeoutError) as excinfo:
        urs._run_rscript_expr(Path("C:/R/bin/Rscript.exe"), "cat(1)")

    assert seen["timeout"] == urs.RSCRIPT_EXPR_TIMEOUT_SECONDS == 30
    # Still on the existing error path for every current caller.
    assert isinstance(excinfo.value, urs.RPathDetectionError)


def _fake_system_candidate(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    rscript = tmp_path / "R-4.6.1" / "bin" / "x64" / "Rscript.exe"
    rscript.parent.mkdir(parents=True)
    rscript.write_text("", encoding="utf-8")
    monkeypatch.setattr(urs, "_collect_system_r_candidates", lambda: [((4, 6, 1), rscript)])
    monkeypatch.delenv("RSCRIPT", raising=False)
    monkeypatch.setattr(urs.shutil, "which", lambda name: None)
    return rscript


def test_timeout_subtype_survives_system_candidate_discovery(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    import subprocess

    def fake_run(cmd, **kwargs):
        raise subprocess.TimeoutExpired(cmd, kwargs.get("timeout"))

    _fake_system_candidate(monkeypatch, tmp_path)
    monkeypatch.setattr(urs.subprocess, "run", fake_run)

    with pytest.raises(urs.RscriptTimeoutError):
        urs.detect_system_rscript()
    with pytest.raises(urs.RscriptTimeoutError) as excinfo:
        urs.detect_rscript(prefer_system=True)
    assert isinstance(excinfo.value, urs.RPathDetectionError)  # existing callers unaffected


def test_non_timeout_candidate_failure_stays_a_plain_detection_error(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    class Failed:
        returncode = 1
        stdout = ""
        stderr = "broken R"

    _fake_system_candidate(monkeypatch, tmp_path)
    monkeypatch.setattr(urs.subprocess, "run", lambda *_a, **_k: Failed())

    with pytest.raises(urs.RPathDetectionError) as excinfo:
        urs.detect_rscript(prefer_system=True)
    assert not isinstance(excinfo.value, urs.RscriptTimeoutError)
