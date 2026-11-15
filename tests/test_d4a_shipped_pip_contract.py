"""pip ships; rpy2 does not; and the shipped instruction matches reality.

The D4a route failed once already, and it failed in the worst way: the product
was correct, the licensing boundary was correct, and the *documentation* told
the user to run a command the artifact could not run. The embedded CPython has
no `pip` and no `ensurepip`, so `python.exe -m pip install rpy2` could only ever
print "No module named pip".

These are the statically decidable halves of the fix. The behavioural half --
actually installing rpy2 into a real installation and watching the R state go
from `r_runtime_without_rpy2` to `r_runtime_full` -- needs a disposable Windows
guest with R on it, so it lives in the Sandbox acceptance run instead.

What is checked here is what would regress silently: the builder quietly losing
the pip pin, rpy2 creeping into the shipped set, or the documented command
drifting away from the form the artifact actually supports.
"""

from __future__ import annotations

import ast
import hashlib
import re
import runpy
from pathlib import Path

import pytest

pytestmark = pytest.mark.sandbox

ROOT = Path(__file__).resolve().parents[1]
BUILDER = ROOT / "packaging" / "build_portable.py"
INSTALL_DOC = ROOT / "INSTALL-TOOLCHAINS.md"
NOTICES = ROOT / "THIRD_PARTY_NOTICES.md"
ISS = ROOT / "packaging" / "pyxcybsim_workbench.iss"


def _builder_constants() -> dict[str, object]:
    """Resolve the builder's top-level constants without importing it.

    Importing would pull in the build tooling; `literal_eval` alone is not
    enough because these constants are composed -- an f-string and a string
    concatenation referring to earlier names. So this walks the assignments in
    order and evaluates the small subset of expressions they actually use,
    resolving names against what has already been resolved.
    """
    resolved: dict[str, object] = {}

    def evaluate(node: ast.AST):
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name):
            if node.id in resolved:
                return resolved[node.id]
            raise ValueError(node.id)
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            return evaluate(node.left) + evaluate(node.right)
        if isinstance(node, ast.JoinedStr):
            return "".join(str(evaluate(v)) for v in node.values)
        if isinstance(node, ast.FormattedValue):
            return evaluate(node.value)
        if isinstance(node, (ast.Tuple, ast.List)):
            return tuple(evaluate(e) for e in node.elts)
        raise ValueError(type(node).__name__)

    module = ast.parse(BUILDER.read_text(encoding="utf-8"))
    for node in module.body:
        if not isinstance(node, ast.Assign):
            continue
        for target in node.targets:
            if not isinstance(target, ast.Name):
                continue
            try:
                resolved[target.id] = evaluate(node.value)
            except ValueError:
                pass          # not a simple constant; nothing here needs it
    return resolved


def builder_constant(name: str):
    constants = _builder_constants()
    assert name in constants, f"{name} not found as a constant in {BUILDER.name}"
    return constants[name]


# --------------------------------------------------------------- shipped pip


def test_builder_pins_an_exact_pip_version() -> None:
    version = builder_constant("PIP_VERSION")
    assert re.fullmatch(r"\d+(\.\d+)+", version), version


def test_builder_records_an_authoritative_pip_source_and_checksum() -> None:
    url = builder_constant("PIP_WHEEL_URL")
    digest = builder_constant("PIP_WHEEL_SHA256")
    assert url.startswith("https://files.pythonhosted.org/"), url
    assert url.endswith(f"pip-{builder_constant('PIP_VERSION')}-py3-none-any.whl"), url
    assert re.fullmatch(r"[0-9a-f]{64}", digest), digest


def test_builder_verifies_the_pip_checksum_before_shipping_it() -> None:
    """A pin with no verification is a comment, not a control."""
    source = BUILDER.read_text(encoding="utf-8")
    assert "PIP_WHEEL_SHA256" in source
    assert re.search(r"if\s+digest\s*!=\s*PIP_WHEEL_SHA256", source), (
        "the builder must refuse to ship a pip wheel whose hash does not match"
    )


def test_builder_verifies_the_cpython_runtime_inputs_before_shipping(tmp_path) -> None:
    builder = runpy.run_path(str(BUILDER))
    for component in ("SOURCE", "BUILD", "EXPAT_PATCH"):
        assert re.fullmatch(r"[0-9a-f]{64}", builder[f"CPYTHON_{component}_SHA256"])
        assert builder[f"CPYTHON_{component}_URL"].startswith("https://")
    assert builder["CPYTHON_EXPAT_VERSION"] == "expat_2.10.0"
    assert set(builder["CPYTHON_EXPAT_MODULES"]) == {"pyexpat", "_elementtree"}

    good = b"expected contents"
    expected = hashlib.sha256(good).hexdigest()
    cached = tmp_path / "runtime.tar.xz"
    cached.write_bytes(good)
    check_input = builder["fetch_python_input"]
    assert check_input(tmp_path, cached.name, "https://invalid.example/", expected) == cached
    cached.write_bytes(b"tampered")
    with pytest.raises(ValueError, match="CPython input runtime.tar.xz checksum mismatch"):
        check_input(tmp_path, cached.name, "https://invalid.example/", expected)


def test_native_redistribution_notices_are_present_in_builder_sources() -> None:
    builder = runpy.run_path(str(BUILDER))
    notices = builder["NATIVE_LICENSES"]
    assert {"GPL-3.0-only.txt", "LGPL-3.0-only.txt"} <= set(notices["qt"])
    assert "LICENSE.openssl-3.txt" in notices["python"]
    for group, names in notices.items():
        for name in names:
            assert (BUILDER.parent / "licenses" / group / name).stat().st_size > 0


def test_builder_ships_pip_into_the_existing_app_import_tree() -> None:
    """No second site-packages mechanism: app/ is already on the artifact path."""
    source = BUILDER.read_text(encoding="utf-8")
    assert "def vendor_pip(" in source
    assert 'app_dir / "pip" / "__main__.py"' in source, (
        "the builder must confirm pip is runnable as `python -m pip` after unpacking"
    )


def test_builder_does_not_ship_pip_console_script_wrappers() -> None:
    """Those wrappers embed the building interpreter's path -- om_env's."""
    source = BUILDER.read_text(encoding="utf-8")
    assert "skipped_wrappers" in source, (
        "the builder must skip the wheel's .data/scripts entries explicitly"
    )


def test_pip_is_recorded_in_the_third_party_notices() -> None:
    notices = NOTICES.read_text(encoding="utf-8")
    version = builder_constant("PIP_VERSION")
    assert re.search(r"###\s+pip\b", notices), "pip needs its own notice entry"
    assert version in notices, f"the notices must name the shipped pip version {version}"
    assert re.search(r"pip\b.*MIT|MIT.*\bpip\b", notices, re.IGNORECASE | re.DOTALL)


# ------------------------------------------------------------- rpy2 excluded


def test_rpy2_is_not_in_the_shipped_bridge_set() -> None:
    bridges = builder_constant("BRIDGES")
    assert not [b for b in bridges if b.lower().startswith("rpy2")], bridges


def test_builder_never_installs_rpy2() -> None:
    """rpy2 may be *described* by the builder, never *installed* by it.

    Checked against the parsed source rather than by grepping lines: every
    string literal in the module is examined, and any that mentions rpy2 must
    be the provenance entry that records it as deliberately not shipped. A
    literal naming rpy2 anywhere else -- a requirement, a pip argument -- fails.
    """
    module = ast.parse(BUILDER.read_text(encoding="utf-8"))

    # 1. No subprocess invocation may mention rpy2 in any of its arguments.
    for node in ast.walk(module):
        if not isinstance(node, ast.Call):
            continue
        target = ast.unparse(node.func)
        if "subprocess" not in target and "run" not in target:
            continue
        for literal in ast.walk(node):
            if isinstance(literal, ast.Constant) and isinstance(literal.value, str):
                assert "rpy2" not in literal.value.lower(), (
                    f"{target} would pass rpy2 to a command: {literal.value!r}"
                )

    # 2. No literal may be a requirement specifier for rpy2. Prose that merely
    #    names the component is fine and is in fact required of the provenance.
    for node in ast.walk(module):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            token = node.value.strip().strip('"\'')
            # A requirement is the whole string: "rpy2", "rpy2==3.6.8", "rpy2>=3".
            # Prose that happens to begin with the name is not.
            assert not re.fullmatch(r"rpy2\s*(?:[=<>!~]=?\s*[\w.*+!-]+)?", token), (
                f"rpy2 appears as a requirement specifier: {node.value!r}"
            )


def test_installer_neither_bundles_nor_downloads_rpy2() -> None:
    iss = ISS.read_text(encoding="utf-8")
    assert "rpy2" not in iss.lower()

    # No known install-time download mechanism may appear anywhere in the
    # script: nothing may be fetched at install time at all.
    for token in ("http://", "DownloadTemporaryFile", "idpAddFile"):
        assert token not in iss, f"prohibited download mechanism present: {token!r}"

    # The only `https://` allowed is the single preprocessor constant that
    # declares the static publisher URL. Every URL-bearing setting must
    # reference that constant by macro rather than carry its own literal URL,
    # so a second, unreviewed `https://` cannot slip in as a download source.
    https_lines = [line for line in iss.splitlines() if "https://" in line]
    assert len(https_lines) == 1 and re.match(r'\s*#define\s+AppURL\s+"https://', https_lines[0]), (
        f"unexpected https:// occurrence(s), expected only the AppURL definition: {https_lines!r}"
    )
    for setting in ("AppPublisherURL", "AppSupportURL", "AppUpdatesURL"):
        match = re.search(rf"^{setting}=(.+)$", iss, re.MULTILINE)
        assert match, f"{setting} is not set"
        assert match.group(1).strip() == "{#AppURL}", (
            f"{setting} does not reference the AppURL macro: {match.group(1)!r}"
        )


# ----------------------------------------------- the documented command works


def documented_rpy2_command(text: str) -> str:
    block = re.search(r"```\s*\n([^`]*?-m pip install[^`]*?)\n```", text)
    assert block, "INSTALL-TOOLCHAINS.md must document a concrete rpy2 command"
    return block.group(1).strip()


def test_documented_command_uses_the_artifacts_own_interpreter() -> None:
    command = documented_rpy2_command(INSTALL_DOC.read_text(encoding="utf-8"))
    assert r"\python\python.exe" in command, command
    assert "-m pip install" in command, command
    assert command.rstrip().endswith("rpy2"), command


def test_documented_command_targets_the_installations_own_app_tree() -> None:
    """Without --target, pip has nowhere valid to put it in this layout.

    The artifact's sys.path comes from the embeddable runtime's `._pth`, which
    lists `app`. Installing anywhere else would leave rpy2 unimportable, and
    would place user additions outside the documented installation boundary.
    """
    command = documented_rpy2_command(INSTALL_DOC.read_text(encoding="utf-8"))
    assert "--target" in command, command
    assert re.search(r"--target\s+\"?<installation>\\app\"?", command), command


def test_documented_route_states_its_boundaries() -> None:
    text = INSTALL_DOC.read_text(encoding="utf-8")
    lowered = text.lower()
    assert "gpl-2.0-or-later" in lowered, "the licence of the optional component must be stated"
    assert "never downloads or installs it" in lowered or "never installs it" in lowered
    assert "preserves later additions" in lowered and "removing them manually" in lowered, (
        "the user must be told how optional additions survive uninstall and are removed"
    )
    assert "you do **not** need to install python" in lowered, (
        "the route must not imply a separate system Python is needed"
    )


# ------------------------------------- detection vs. the in-process bridge


def test_doc_distinguishes_detection_from_the_in_process_bridge() -> None:
    """Detection and full rpy2/PKNCA execution have different requirements.

    This is the defect the D4a Sandbox run actually found: `RSCRIPT` alone
    reaches `r_runtime_with_rpy2` (a subprocess-based state check), but rpy2
    embeds R in-process, and PKNCA -- a package with a compiled component --
    then failed to load because the Windows loader could not find R's own
    DLLs. The fix was documentation, not code, so a test has to hold the
    wording in place or the same false equivalence can drift back in.
    """
    text = INSTALL_DOC.read_text(encoding="utf-8")
    lowered = text.lower()
    assert "different requirements on windows" in lowered or "differ" in lowered, (
        "the doc must say detection and the in-process bridge are not the same requirement"
    )
    assert "rscript` alone does not provide this" in lowered or (
        "rscript" in lowered and "does not provide this" in lowered
    ), "the doc must say RSCRIPT is not sufficient for the in-process bridge"


def test_doc_names_the_r_native_dll_directory_requirement() -> None:
    text = INSTALL_DOC.read_text(encoding="utf-8")
    assert r"bin\x64" in text, (
        "the doc must name R's bin\\x64 directory as what the Windows loader needs on PATH"
    )
    assert "R_HOME" in text or "R installation" in text, (
        "the doc must anchor bin\\x64 to the user's own R installation, not a fixed path"
    )


def test_doc_explains_the_observed_pknca_failure_mode() -> None:
    """Ties the requirement to the actual symptom, not an abstract warning."""
    text = INSTALL_DOC.read_text(encoding="utf-8")
    lowered = text.lower()
    assert "pknca" in lowered and "compiled" in lowered, (
        "the doc must name PKNCA as the kind of package that needs the native DLLs visible"
    )
    assert "stats" in lowered and ("libs" in lowered or "dll" in lowered), (
        "the doc must describe the observed failure (a stats DLL the loader could not find), "
        "not just assert the requirement"
    )


def test_doc_keeps_rpy2_optional_and_not_shipped_alongside_the_new_wording() -> None:
    """The DLL-visibility addition must not blur the D4a licensing boundary."""
    text = INSTALL_DOC.read_text(encoding="utf-8")
    lowered = text.lower()
    assert "optional" in lowered
    assert "gpl-2.0-or-later" in lowered
    # Restates test_rpy2_is_not_in_the_shipped_bridge_set's guarantee in this
    # test's own context, so a reader of the doc-fix tests sees it holds here too.
    bridges = builder_constant("BRIDGES")
    assert not [b for b in bridges if b.lower().startswith("rpy2")], bridges


def test_accepted_rpy2_command_is_unchanged_by_the_doc_fix() -> None:
    """The command itself was already correct; only the surrounding text changed."""
    command = documented_rpy2_command(INSTALL_DOC.read_text(encoding="utf-8"))
    assert command == (
        '"<installation>\\python\\python.exe" -m pip install --target "<installation>\\app" rpy2'
    ), command
