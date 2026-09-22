"""Contract for the generic OMC compiler-option mechanism on FMU export.

Phase 4 added this because the installed OpenModelica nightly generates invalid
C for one CybSim model unless `-d=evaluateAllParameters` is set. A/B evidence is
recorded in the roadmap: no flags fails, `--evaluateStructuralParameters=all`
alone fails identically, `-d=evaluateAllParameters` alone succeeds.

The mechanism is deliberately generic. These tests pin that: no option is
hardcoded, the default is empty so current behavior is unchanged, and whatever
is applied is reported back so it can be recorded as artifact provenance.

They use a fake OMC session and never invoke OpenModelica.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from core.models_mo.om_session import OMFMUExportRequest, OMSessionController

pytestmark = pytest.mark.sandbox


class FakeOMC:
    """Records every expression sent, and answers plausibly."""

    def __init__(self, *, reject: set[str] | None = None, produce: Path | None = None) -> None:
        self.sent: list[str] = []
        self.reject = reject or set()
        self.produce = produce

    def sendExpression(self, expression: str):  # noqa: N802 - OMPython API
        self.sent.append(expression)
        if expression.startswith("OpenModelica.Scripting.setCommandLineOptions"):
            return not any(bad in expression for bad in self.reject)
        if expression.startswith("OpenModelica.Scripting.cd"):
            return "C:/somewhere"
        if expression.startswith("OpenModelica.Scripting.buildModelFMU"):
            if self.produce is not None:
                self.produce.parent.mkdir(parents=True, exist_ok=True)
                self.produce.write_bytes(b"PK\x03\x04fake")
                return str(self.produce)
            return ""
        if expression.startswith("getErrorString"):
            return ""
        return ""


def _request(tmp_path: Path, **kw) -> OMFMUExportRequest:
    return OMFMUExportRequest(model="A.B.C", out_dir=tmp_path, **kw)


def _option_calls(omc: FakeOMC) -> list[str]:
    return [e for e in omc.sent if "setCommandLineOptions" in e]


# --------------------------------------------------------------------------
# Default behavior is unchanged
# --------------------------------------------------------------------------


def test_no_compiler_option_is_applied_by_default(tmp_path: Path) -> None:
    """The mechanism must be inert unless a caller asks for something."""

    omc = FakeOMC(produce=tmp_path / "A_B_C.fmu")

    result = OMSessionController(omc).export_fmu(_request(tmp_path))

    assert _option_calls(omc) == []
    assert result.applied_compiler_options == ()
    assert result.ok


def test_no_openmodelica_flag_is_hardcoded_in_the_export_path(tmp_path: Path) -> None:
    """Regression guard: the workaround must never be baked in silently."""

    omc = FakeOMC(produce=tmp_path / "A_B_C.fmu")

    OMSessionController(omc).export_fmu(_request(tmp_path))

    joined = " ".join(omc.sent)
    assert "evaluateAllParameters" not in joined
    assert "evaluateStructuralParameters" not in joined


# --------------------------------------------------------------------------
# Options are applied, in order, before the build
# --------------------------------------------------------------------------


def test_requested_options_are_applied_before_building(tmp_path: Path) -> None:
    omc = FakeOMC(produce=tmp_path / "A_B_C.fmu")

    OMSessionController(omc).export_fmu(
        _request(tmp_path, compiler_options=("-d=evaluateAllParameters",))
    )

    option_index = next(i for i, e in enumerate(omc.sent) if "setCommandLineOptions" in e)
    build_index = next(i for i, e in enumerate(omc.sent) if "buildModelFMU" in e)
    assert option_index < build_index
    assert '"-d=evaluateAllParameters"' in omc.sent[option_index]


def test_multiple_options_are_applied_in_order(tmp_path: Path) -> None:
    omc = FakeOMC(produce=tmp_path / "A_B_C.fmu")

    result = OMSessionController(omc).export_fmu(
        _request(tmp_path, compiler_options=("--first=1", "-d=second"))
    )

    calls = _option_calls(omc)
    assert len(calls) == 2
    assert "--first=1" in calls[0]
    assert "-d=second" in calls[1]
    assert result.applied_compiler_options == ("--first=1", "-d=second")


# --------------------------------------------------------------------------
# Options must not leak into whatever this OMSession does next
# --------------------------------------------------------------------------


def test_applied_options_are_cleared_after_the_build(tmp_path: Path) -> None:
    """setCommandLineOptions is cumulative and session-scoped, not per-call.

    Left set, a compiler option from one export would silently apply to
    the next operation on the same OMSession -- another export, a
    simulation, or a later request that asked for no options at all.
    """

    omc = FakeOMC(produce=tmp_path / "A_B_C.fmu")

    OMSessionController(omc).export_fmu(
        _request(tmp_path, compiler_options=("-d=evaluateAllParameters",))
    )

    build_index = next(i for i, e in enumerate(omc.sent) if "buildModelFMU" in e)
    clear_index = next(i for i, e in enumerate(omc.sent) if "clearCommandLineOptions" in e)
    assert build_index < clear_index


def test_nothing_is_cleared_when_no_options_were_requested(tmp_path: Path) -> None:
    """Default behavior must stay inert: no extra round trip when unused."""

    omc = FakeOMC(produce=tmp_path / "A_B_C.fmu")

    OMSessionController(omc).export_fmu(_request(tmp_path))

    assert not any("clearCommandLineOptions" in e for e in omc.sent)


# --------------------------------------------------------------------------
# Applied options are reported for provenance
# --------------------------------------------------------------------------


def test_applied_options_are_reported_for_provenance(tmp_path: Path) -> None:
    """An artifact built under non-default options must be able to say so."""

    omc = FakeOMC(produce=tmp_path / "A_B_C.fmu")

    result = OMSessionController(omc).export_fmu(
        _request(tmp_path, compiler_options=("-d=evaluateAllParameters",))
    )

    assert result.applied_compiler_options == ("-d=evaluateAllParameters",)


def test_a_rejected_option_is_reported_and_not_claimed_as_applied(tmp_path: Path) -> None:
    omc = FakeOMC(reject={"--bogus"}, produce=tmp_path / "A_B_C.fmu")

    result = OMSessionController(omc).export_fmu(
        _request(tmp_path, compiler_options=("--bogus", "-d=good"))
    )

    assert result.applied_compiler_options == ("-d=good",)
    assert any("rejected compiler option" in d.message for d in result.diagnostics)
    assert not result.ok


# --------------------------------------------------------------------------
# Normalization and validation
# --------------------------------------------------------------------------


def test_blank_options_are_dropped(tmp_path: Path) -> None:
    request = _request(tmp_path, compiler_options=("", "   ", "-d=real"))

    assert request.compiler_options == ("-d=real",)


def test_an_option_containing_a_quote_is_rejected(tmp_path: Path) -> None:
    """The option is interpolated into an OMC string literal."""

    with pytest.raises(ValueError, match="quote"):
        _request(tmp_path, compiler_options=('-d=a"b',))
