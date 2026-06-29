from __future__ import annotations

import json
from pathlib import Path

import pytest

from core.models_mo.om_session import OMCommandResult, OMDiagnostic
from scripts import cybsim_list_models as tool


pytestmark = pytest.mark.sandbox


class FakeOMController:
    def __init__(self):
        self.calls: list[tuple[str, object]] = []
        self.closed = False

    def load_cybsim(self, package_mo):
        self.calls.append(("load_cybsim", Path(package_mo)))
        return OMCommandResult(
            expression=f"loadFile({package_mo})",
            raw_response=True,
            success=True,
            parsed_value=True,
            diagnostics=(
                OMDiagnostic(
                    message="loadModel(Modelica) returned false; CybSim loading may still succeed.",
                    severity="warning",
                    expression="loadModel(Modelica)",
                ),
            ),
        )

    def list_candidate_models(self, roots):
        self.calls.append(("list_candidate_models", tuple(roots)))
        return OMCommandResult(
            expression="getClassNames(CybSim.Test, recursive=true)",
            raw_response=(
                "CybSim.Test.A",
                "CybSim.UseCases.Papers.PBPK.ModelB",
            ),
            success=True,
            parsed_value=(
                "CybSim.Test.A",
                "CybSim.UseCases.Papers.PBPK.ModelB",
            ),
        )

    def close(self):
        self.closed = True


def test_parse_roots_accepts_common_separators_and_deduplicates() -> None:
    roots = tool.parse_roots("CybSim.Test, CybSim.UseCases; CybSim.Test")

    assert roots == ("CybSim.Test", "CybSim.UseCases")


def test_parse_roots_rejects_empty_input() -> None:
    with pytest.raises(ValueError, match="At least one"):
        tool.parse_roots("  , ;  ")


def test_list_cybsim_models_loads_package_and_returns_structured_report(
    tmp_path: Path,
) -> None:
    package_mo = tmp_path / "CybSim" / "package.mo"
    package_mo.parent.mkdir()
    package_mo.write_text("package CybSim end CybSim;", encoding="utf-8")
    controller = FakeOMController()

    report = tool.list_cybsim_models(
        controller,
        package_mo=package_mo,
        roots=("CybSim.Test", "CybSim.UseCases"),
    )

    assert report.package_mo == package_mo.resolve(strict=False)
    assert report.roots == ("CybSim.Test", "CybSim.UseCases")
    assert report.models == (
        "CybSim.Test.A",
        "CybSim.UseCases.Papers.PBPK.ModelB",
    )
    assert report.count == 2
    assert report.diagnostics[0]["severity"] == "warning"
    assert controller.calls == [
        ("load_cybsim", package_mo.resolve(strict=False)),
        ("list_candidate_models", ("CybSim.Test", "CybSim.UseCases")),
    ]


def test_main_emits_json_and_closes_controller(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    cybsim_dir = tmp_path / "CybSim"
    cybsim_dir.mkdir()
    (cybsim_dir / "package.mo").write_text("package CybSim end CybSim;", encoding="utf-8")
    controller = FakeOMController()

    def fake_create_controller(*, package_mo: Path, load_msl: bool = True):
        assert package_mo == (cybsim_dir / "package.mo").resolve(strict=False)
        assert load_msl is True
        return controller

    monkeypatch.setattr(tool, "create_controller", fake_create_controller)

    exit_code = tool.main(
        [
            "--cybsim-lib",
            str(cybsim_dir),
            "--roots",
            "CybSim.Test",
            "--json",
        ]
    )

    assert exit_code == 0
    assert controller.closed is True
    payload = json.loads(capsys.readouterr().out)
    assert payload["count"] == 2
    assert payload["roots"] == ["CybSim.Test"]
    assert payload["models"] == [
        "CybSim.Test.A",
        "CybSim.UseCases.Papers.PBPK.ModelB",
    ]
