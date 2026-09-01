from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import numpy as np
import pytest
from jsonschema import Draft202012Validator
from PIL import Image
from scipy.io import savemat

from tools.agent import _cybsim_book_figure_ops as production
from tools.agent import _cybsim_book_figures as tool
from tools.agent import cybsim_book_figures as cli

pytestmark = pytest.mark.sandbox


def _campaign_payload() -> dict:
    artifacts = [
        {
            "id": "minimalmodel-dynamics",
            "kind": "scientific-plot",
            "source_class": "CybSim.Demo.MinimalModel",
            "series": [
                {
                    "semantic_id": "regional-drug-concentration",
                    "requested_result": "region.c[lvchems.Drug]",
                    "display_unit": "ug/L",
                    "suggested_limits": [0, 1000],
                },
                {
                    "semantic_id": "administration-rate",
                    "requested_result": "source.drugRate[1]",
                    "display_unit": "ug/min",
                    "suggested_limits": [0, 220],
                },
            ],
            "validation_only_series": ["region.m[lvchems.Drug]"],
            "publication_path": "latex/figures/generated/pilot/dynamics.pdf",
            "review_path": "latex/figures/generated/pilot/dynamics_review.png",
            "normalized_data_path": "figures/data/pilot/dynamics.csv",
            "latex": {"chapter_path": "latex/chapters/ch02.tex", "label": "fig:dynamics", "width_fraction": 1.0},
            "raster_review": {"minimum_pixel_width": 1200, "minimum_effective_dpi": 300},
        },
        {
            "id": "diagram",
            "kind": "modelica-diagram-view",
            "source_class": "CybSim.Demo.MinimalModel",
            "publication_path": "latex/figures/generated/pilot/diagram.png",
            "latex": {"chapter_path": "latex/chapters/ch03.tex", "label": "fig:diagram", "width_fraction": 0.8},
            "raster": {"minimum_pixel_width": 1138, "minimum_effective_dpi": 300},
        },
        {
            "id": "inherited",
            "kind": "omedit-inherited-text-view",
            "source_class": "CybSim.Demo.Base",
            "source_path": "Demo/Base.mo",
            "publication_path": "latex/figures/generated/pilot/inherited.png",
            "latex": {"chapter_path": "latex/chapters/ch03.tex", "label": "fig:inherited", "width_fraction": 1.0},
            "raster": {"minimum_pixel_width": 1422, "minimum_effective_dpi": 300},
        },
        {
            "id": "icon",
            "kind": "omedit-instantiated-icon-view",
            "source_class": "CybSim.Demo.Region",
            "source_path": "Demo/Region.mo",
            "publication_path": "latex/figures/generated/pilot/icon.png",
            "latex": {"chapter_path": "latex/chapters/ch03.tex", "label": "fig:icon", "width_fraction": 0.5},
            "raster": {"minimum_pixel_width": 711, "minimum_effective_dpi": 300},
        },
        {
            "id": "browser",
            "kind": "omedit-library-browser-crop",
            "source_class": "CybSim.Demo.MinimalModel",
            "publication_path": "latex/figures/generated/pilot/browser.png",
            "latex": {"chapter_path": "latex/chapters/ch03.tex", "label": "fig:browser", "width_fraction": 0.6},
            "raster": {"minimum_pixel_width": 853, "minimum_effective_dpi": 300},
        },
        {
            "id": "frame",
            "kind": "omedit-application-text-view",
            "source_class": "CybSim.Demo",
            "source_path": "Demo/package.mo",
            "publication_path": "latex/figures/generated/pilot/frame.png",
            "latex": {"chapter_path": "latex/chapters/ch03.tex", "label": "fig:frame", "width_fraction": 1.0},
            "raster": {"minimum_pixel_width": 1422, "minimum_effective_dpi": 300},
        },
    ]
    for artifact in artifacts[1:]:
        artifact["manual_capture"] = {
            "capture_method": "author_assisted_manual_omedit",
            "raw_path": f"latex/figures/manual-input/pilot/{artifact['id']}.png",
            "capture_date": None,
            "capture_date_advisory": "Fixture has no asserted capture date.",
            "transformation": {
                "type": "exact_byte_copy",
                "crop_rectangle_px": [0, 0, 1800, 900],
            },
            "semantic_validation": {
                "state": "pass",
                "checks": [
                    {
                        "check": "manual_visual_fixture",
                        "pass": True,
                        "evidence": "Synthetic test fixture only.",
                    }
                ],
            },
        }
    return {
        "schema": tool.CAMPAIGN_SCHEMA_VERSION,
        "campaign_id": tool.CAMPAIGN_ID,
        "status": "provisional-pilot-pending-author-review",
        "path_basis": "cybsim-book-root",
        "source": {"repository": "CybSim", "class": "CybSim.Demo.MinimalModel", "path": "Demo/package.mo"},
        "output_root": "latex/figures/generated/pilot",
        "data_root": "figures/data/pilot",
        "manifest_path": "figures/manifests/pilot.json",
        "simulation": {
            "start_time_s": 0,
            "stop_time_s": 3600,
            "output_interval_s": 30,
            "number_of_intervals": 120,
            "tolerance": 1e-8,
            "solver": "dassl",
        },
        "layout": {"latex_text_width_in": 4.74, "minimum_effective_dpi": 300},
        "artifacts": artifacts,
    }


def _write_fixture(tmp_path: Path) -> tuple[tool.CampaignContext, Path]:
    simulation_root = tmp_path / "Simulation"
    book_root = simulation_root / "cybsim"
    campaign_path = book_root / "figures" / "campaigns" / f"{tool.CAMPAIGN_ID}.json"
    campaign_path.parent.mkdir(parents=True)
    campaign_path.write_text(json.dumps(_campaign_payload(), indent=2) + "\n", encoding="utf-8")
    cybsim_root = tmp_path / "CybSim"
    for relative in ("Demo/package.mo", "Demo/Base.mo", "Demo/Region.mo"):
        source = cybsim_root / relative
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_text(f"// {relative}\n", encoding="utf-8")
    (cybsim_root / "package.mo").write_text("within; package CybSim end CybSim;\n", encoding="utf-8")
    for artifact in _campaign_payload()["artifacts"][1:]:
        target = book_root / artifact["manual_capture"]["raw_path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", (1800, 900), "white").save(target)
    names = ["time", "region.c[lvchems.Drug]", "source.drugRate[1]", "region.m[lvchems.Drug]"]
    width = max(map(len, names))
    name_matrix = np.asarray([[ord(char) for char in name.ljust(width)] for name in names], dtype=np.uint8).T
    time = np.asarray([0.0, 300.0, 300.0, 3600.0])
    concentration = np.asarray([0.0, 9.5946798466e-4, 9.5946798466e-4, 3.8364261009e-4])
    rate = np.asarray([1.0e-6 / 300.0, 1.0e-6 / 300.0, 0.0, 0.0])
    mass = concentration * 1.0e-3
    mat_path = tmp_path / "result.mat"
    savemat(
        mat_path,
        {
            "name": name_matrix,
            "dataInfo": np.asarray([[0, 2, 2, 2], [1, 2, 3, 4], [0, 0, 0, 0], [-1, 0, 0, 0]]),
            "data_1": np.zeros((1, 2)),
            "data_2": np.vstack([time, concentration, rate, mass]),
        },
        format="5",
    )
    pyx_root = Path(tool.__file__).resolve().parents[2]
    context = tool.create_context(
        campaign_path,
        pyx_root=pyx_root,
        cybsim_root=cybsim_root,
        simulation_root=simulation_root,
    )
    return context, mat_path


def test_loader_rejects_absolute_parent_and_template_paths(tmp_path: Path) -> None:
    payload = _campaign_payload()
    campaign = tmp_path / "campaign.json"
    for invalid in ("C:/outside/manifest.json", "../manifest.json", "figures/<agent>/manifest.json"):
        payload["manifest_path"] = invalid
        campaign.write_text(json.dumps(payload), encoding="utf-8")
        with pytest.raises(tool.BookFigureError):
            tool.load_campaign(campaign)


def test_build_from_mat_is_deterministic_and_normalizes_event_times(tmp_path: Path) -> None:
    context, mat_path = _write_fixture(tmp_path)
    first = tool.build_campaign(
        context,
        mat_path=mat_path,
        runtime_provenance={"openmodelica_version": "OM 1", "omedit_version": "OMEdit 1"},
    )
    scientific = next(item for item in first["artifacts"] if item["kind"] == "scientific_plot")
    manual = next(item for item in first["artifacts"] if item["kind"] == "modelica_diagram")
    hashes = {item["path"]: item["sha256"] for item in scientific["outputs"]}
    assert scientific["validation"] == "pass"
    assert manual["validation"] == "pass"
    assert manual["capture_provenance"]["capture_method"] == "author_assisted_manual_omedit"
    assert manual["capture_provenance"]["raw"]["sha256"] == manual["outputs"][0]["sha256"]
    csv_path = context.book_root / "figures/data/pilot/dynamics.csv"
    rows = list(csv.DictReader(csv_path.open(encoding="utf-8")))
    time = np.asarray([float(row["time_s"]) for row in rows])
    assert np.all(np.diff(time) > 0)
    second = tool.build_campaign(context, mat_path=mat_path)
    scientific_2 = next(item for item in second["artifacts"] if item["kind"] == "scientific_plot")
    assert {item["path"]: item["sha256"] for item in scientific_2["outputs"]} == hashes


def test_audit_detects_stale_missing_invalid_and_restoration(tmp_path: Path) -> None:
    context, mat_path = _write_fixture(tmp_path)
    tool.build_campaign(
        context,
        mat_path=mat_path,
        runtime_provenance={"openmodelica_version": "OM 1", "omedit_version": "OMEdit 1"},
    )
    baseline = tool.audit_campaign(
        context,
        current_runtime={"openmodelica_version": "OM 2", "omedit_version": "OMEdit 2"},
    )
    assert baseline["states"] == {
        "freshness": "current",
        "validation": "pass",
        "review": "author_review_required",
    }
    assert {item["code"] for item in baseline["advisories"]} == {"tool_version_drift"}

    original_spec = context.campaign_path.read_bytes()
    payload = json.loads(original_spec)
    payload["simulation"]["tolerance"] = 2e-8
    context.campaign_path.write_text(json.dumps(payload), encoding="utf-8")
    stale_context = tool.create_context(
        context.campaign_path,
        pyx_root=context.pyx_root,
        cybsim_root=context.cybsim_root,
        simulation_root=context.simulation_root,
    )
    stale = tool.audit_campaign(stale_context)
    assert stale["states"]["freshness"] == "stale"
    assert stale["states"]["review"] == "author_review_required"
    context.campaign_path.write_bytes(original_spec)
    restored_context = tool.create_context(
        context.campaign_path,
        pyx_root=context.pyx_root,
        cybsim_root=context.cybsim_root,
        simulation_root=context.simulation_root,
    )
    assert tool.audit_campaign(restored_context)["states"]["freshness"] == "current"

    target = context.book_root / "latex/figures/generated/pilot/diagram.png"
    original_output = target.read_bytes()
    target.unlink()
    missing = tool.audit_campaign(restored_context)
    assert missing["states"]["freshness"] == "missing"
    assert missing["states"]["validation"] == "not_run"
    target.write_bytes(original_output)
    assert tool.audit_campaign(restored_context)["states"]["freshness"] == "current"

    target.write_bytes(original_output + b"corrupt")
    invalid = tool.verify_campaign(restored_context, update_manifest=False)
    assert invalid["states"]["freshness"] == "stale"
    assert invalid["states"]["validation"] == "invalid"
    assert invalid["states"]["review"] == "author_review_required"
    target.write_bytes(original_output)
    restored = tool.verify_campaign(restored_context, update_manifest=False)
    assert restored["states"]["freshness"] == "current"
    assert restored["states"]["validation"] == "pass"


def _production_payload() -> dict:
    return {
        "schema_version": production.REQUEST_SCHEMA_VERSION,
        "campaign_id": "production-fixture",
        "book_layout": "cybsim_6x9",
        "description": "Minimal production request fixture.",
        "artifacts": [
            {
                "id": "region-icon",
                "kind": "omedit_capture",
                "objective": "Show the defining reusable region class in OMEdit context.",
                "target": {
                    "chapter": "latex/chapters/chapter_03.tex",
                    "label": "fig:region-icon",
                },
                "capture": {
                    "targets": ["CybSim.Demo.Region"],
                    "view": "Icon",
                    "navigation": ["Open Demo.Model", "Open the class of instance region"],
                    "keep_visible": ["class breadcrumb", "complete icon"],
                },
            },
            {
                "id": "base-source-context",
                "kind": "omedit_capture",
                "objective": "Show inherited class identity and source context.",
                "target": {
                    "chapter": "latex/chapters/chapter_03.tex",
                    "label": "fig:base-source-context",
                },
                "capture": {
                    "targets": ["CybSim.Demo.Base"],
                    "view": "Text",
                    "navigation": ["Open Demo.Model Text View", "Follow the extends reference"],
                    "keep_visible": ["originating class identity", "inherited class identity"],
                },
            },
            {
                "id": "demo-dynamics",
                "kind": "scientific_plot",
                "objective": "Compare concentration and source rate on one compact time plot.",
                "target": {
                    "chapter": "latex/chapters/chapter_02.tex",
                    "label": "fig:demo-dynamics",
                },
                "source": {
                    "model_class": "CybSim.Demo.Model",
                    "source_paths": ["Demo/package.mo"],
                },
                "series": [
                    {
                        "id": "concentration",
                        "result": "region.c[1]",
                        "label": "region.c[1]",
                        "display_unit": "ug/L",
                        "axis": "left",
                        "limits": [0, 1000],
                    },
                    {
                        "id": "source-rate",
                        "result": "source.rate[1]",
                        "label": "source.rate[1]",
                        "display_unit": "ug/min",
                        "axis": "right",
                        "limits": [0, 220],
                    },
                ],
                "plot": {
                    "layout": "dual_y",
                    "time_label": "Time",
                    "time_unit": "min",
                    "time_scale": "linear",
                },
            },
        ],
    }


def _write_production_fixture(
    tmp_path: Path,
    *,
    icon_width: int = 900,
    icon_override: float | None = None,
) -> tuple[production.ProductionContext, production.NormalizedPlotData]:
    payload = _production_payload()
    if icon_override is not None:
        payload["artifacts"][0]["layout"] = {"width_fraction": icon_override}
    simulation_root = tmp_path / "Simulation"
    book_root = simulation_root / "cybsim"
    request_path = book_root / "figures" / "campaigns" / "production-fixture.json"
    request_path.parent.mkdir(parents=True)
    request_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    for chapter in ("chapter_02.tex", "chapter_03.tex"):
        target = book_root / "latex" / "chapters" / chapter
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("% fixture\n", encoding="utf-8")
    cybsim_root = tmp_path / "CybSim"
    source = cybsim_root / "Demo" / "package.mo"
    source.parent.mkdir(parents=True)
    source.write_text(
        "within CybSim;\npackage Demo\n"
        "  model Model\n  end Model;\n"
        "  model Region\n  end Region;\n"
        "  model Base\n  end Base;\n"
        "end Demo;\n",
        encoding="utf-8",
    )
    pyx_root = Path(production.__file__).resolve().parents[2]
    context = production.create_production_context(
        request_path,
        pyx_root=pyx_root,
        cybsim_root=cybsim_root,
        simulation_root=simulation_root,
    )
    sizes = {
        "region-icon": (icon_width, 700),
        "base-source-context": (1800, 900),
    }
    for artifact in context.request["artifacts"]:
        if artifact["kind"] != "omedit_capture":
            continue
        raw = book_root / production.derive_artifact_paths(context, artifact)["raw"]
        raw.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", sizes[artifact["id"]], "white").save(raw)
    data = production.normalize_plot_data(
        [0.0, 5.0, 5.0, 60.0],
        {
            "concentration": [0.0, 959.0, 959.0, 383.0],
            "source-rate": [200.0, 200.0, 0.0, 0.0],
        },
    )
    return context, data


def _deferred_execution(*, phase: str = "phase10g", unresolved: list[str] | None = None) -> dict:
    return {
        "timing": "deferred",
        "phase": phase,
        "runtime_source": {"kind": "live_model"},
        "simulation_authority": "model_annotations",
        "result_resolution": {"mode": "declared_series_results"},
        "scientific_validation": {
            "invariants": ["Time remains strictly increasing after normalization."],
            "comparison_policy": "Compare every requested series in its declared display unit.",
        },
        "unresolved_author_decisions": list(unresolved or []),
    }


def _write_phase10g_fixture(
    tmp_path: Path,
) -> tuple[production.ProductionContext, production.NormalizedPlotData]:
    context, data = _write_production_fixture(tmp_path)
    payload = json.loads(context.request_path.read_text(encoding="utf-8"))
    scientific_template = next(
        item for item in payload["artifacts"] if item["kind"] == "scientific_plot"
    )
    scientific = []
    for index in range(1, 5):
        artifact = json.loads(json.dumps(scientific_template))
        artifact["id"] = f"phase10g-plot-{index}"
        artifact["target"]["label"] = f"fig:phase10g-plot-{index}"
        artifact["execution"] = _deferred_execution()
        scientific.append(artifact)
    payload["artifacts"] = [
        item for item in payload["artifacts"] if item["kind"] == "omedit_capture"
    ] + scientific
    context.request_path.write_text(
        json.dumps(payload, indent=2) + "\n", encoding="utf-8"
    )
    return (
        production.create_production_context(
            context.request_path,
            pyx_root=context.pyx_root,
            cybsim_root=context.cybsim_root,
            simulation_root=context.simulation_root,
        ),
        data,
    )


def _write_generic_phase_fixture(
    tmp_path: Path,
) -> tuple[production.ProductionContext, production.NormalizedPlotData]:
    context, data = _write_production_fixture(tmp_path)
    payload = json.loads(context.request_path.read_text(encoding="utf-8"))
    payload["phase_order"] = [
        "campaign-p",
        "campaign-m",
        "campaign-s",
        "campaign-i",
    ]
    for artifact in payload["artifacts"]:
        if artifact["kind"] == "omedit_capture":
            artifact["roadmap"] = {"phase": "campaign-m", "lane": "manual"}
        else:
            artifact["roadmap"] = {
                "phase": "campaign-s",
                "lane": "scientific",
            }
            artifact["execution"] = _deferred_execution(phase="campaign-s")
    payload["artifacts"].append(
        {
            "id": "source-derived-context",
            "kind": "book_native",
            "objective": "Preserve one versioned source-derived figure by exact copy.",
            "target": {
                "chapter": "latex/chapters/chapter_03.tex",
                "label": "fig:source-derived-context",
            },
            "roadmap": {"phase": "campaign-i", "lane": "book_native"},
            "production": {
                "method": "exact_copy",
                "source": {
                    "repository": "simulation",
                    "path": "cybsim/figures/source/source-derived-context.svg",
                },
                "publication_format": "svg",
                "checks": [
                    "The versioned source remains byte-identical.",
                    "The generated publication is an exact byte copy.",
                ],
            },
        }
    )
    source = (
        context.simulation_root
        / "cybsim"
        / "figures"
        / "source"
        / "source-derived-context.svg"
    )
    source.parent.mkdir(parents=True, exist_ok=True)
    source.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="600" height="300">'
        '<rect width="600" height="300" fill="white"/>'
        '<path d="M50 150 H550" stroke="black"/></svg>\n',
        encoding="utf-8",
    )
    context.request_path.write_text(
        json.dumps(payload, indent=2) + "\n", encoding="utf-8"
    )
    return (
        production.create_production_context(
            context.request_path,
            pyx_root=context.pyx_root,
            cybsim_root=context.cybsim_root,
            simulation_root=context.simulation_root,
        ),
        data,
    )


def _phase10g_fixture_with_approved_manuals(
    tmp_path: Path,
) -> tuple[production.ProductionContext, production.NormalizedPlotData]:
    context, data = _write_phase10g_fixture(tmp_path)
    manual_ids = {
        item["id"]
        for item in context.request["artifacts"]
        if item["kind"] == "omedit_capture"
    }
    manifest = production.build_production_campaign(
        context, artifact_ids=sorted(manual_ids)
    )
    _write_bound_review(context, manifest, artifact_ids=manual_ids)
    return context, data


def _write_bound_review(
    context: production.ProductionContext,
    manifest: dict,
    *,
    artifact_ids: set[str] | None = None,
) -> None:
    by_request = {item["id"]: item for item in context.request["artifacts"]}
    decisions = []
    for record in manifest["artifacts"]:
        artifact_id = record["artifact_id"]
        if artifact_ids is not None and artifact_id not in artifact_ids:
            continue
        artifact = by_request[artifact_id]
        binding = production._approval_binding_evidence(
            context,
            artifact,
            record,
            record["dependency_record"],
            record["dependency_fingerprint"],
        )
        assert binding is not None
        decisions.append(
            {"artifact_id": artifact_id, "state": "approved", "binding": binding}
        )
    context.review_evidence_path.parent.mkdir(parents=True, exist_ok=True)
    context.review_evidence_path.write_text(
        json.dumps(
            {
                "schema_version": production.REVIEW_SCHEMA_VERSION,
                "campaign_id": context.campaign_id,
                "decisions": decisions,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


def _write_typed_capture_context(
    tmp_path: Path,
    artifact: dict,
    *,
    raw_sizes: dict[str, tuple[int, int]],
) -> production.ProductionContext:
    payload = _production_payload()
    payload["artifacts"] = [artifact]
    simulation_root = tmp_path / "Simulation"
    book_root = simulation_root / "cybsim"
    request_path = book_root / "figures" / "campaigns" / "typed-capture.json"
    request_path.parent.mkdir(parents=True)
    request_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    chapter = book_root / "latex" / "chapters" / "chapter_17.tex"
    chapter.parent.mkdir(parents=True)
    chapter.write_text("% fixture\n", encoding="utf-8")
    cybsim_root = tmp_path / "CybSim"
    source = cybsim_root / "Demo" / "package.mo"
    source.parent.mkdir(parents=True)
    source.write_text(
        "within CybSim;\npackage Demo\n"
        "  model Carrier\n    Region region;\n  end Carrier;\n"
        "  model Region\n  end Region;\n"
        "end Demo;\n",
        encoding="utf-8",
    )
    context = production.create_production_context(
        request_path,
        pyx_root=Path(production.__file__).resolve().parents[2],
        cybsim_root=cybsim_root,
        simulation_root=simulation_root,
    )
    paths = production.derive_artifact_paths(context, context.request["artifacts"][0])
    for acquisition_id, size in raw_sizes.items():
        raw = book_root / paths["raws"][acquisition_id]
        raw.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", size, "white").save(raw)
    return context


def _production_cli_args(
    context: production.ProductionContext, command: str
) -> list[str]:
    return [
        command,
        "--campaign",
        str(context.request_path),
        "--simulation-root",
        str(context.simulation_root),
        "--cybsim-root",
        str(context.cybsim_root),
    ]


def test_cli_repeatable_artifact_selection_preserves_request_order(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    context, _ = _write_production_fixture(tmp_path)

    assert cli.main(_production_cli_args(context, "prepare")) == 0
    baseline = json.loads(
        context.capture_sheet_json_path.read_text(encoding="utf-8")
    )
    monkeypatch.setattr(cli, "_committed_capture_sheet", lambda _context: baseline)

    reverse_selection = [
        "--artifact",
        "base-source-context",
        "--artifact",
        "region-icon",
    ]
    assert (
        cli.main(
            [*_production_cli_args(context, "prepare"), *reverse_selection]
        )
        == 0
    )
    prepared = json.loads(
        context.capture_sheet_json_path.read_text(encoding="utf-8")
    )
    assert [item["artifact_id"] for item in prepared["artifacts"]] == [
        "region-icon",
        "base-source-context",
    ]

    assert (
        cli.main([*_production_cli_args(context, "build"), *reverse_selection])
        == 0
    )
    manifest = json.loads(context.manifest_path.read_text(encoding="utf-8"))
    assert manifest["scoped_build_artifacts"] == [
        "region-icon",
        "base-source-context",
    ]
    assert [item["artifact_id"] for item in manifest["artifacts"]] == [
        "region-icon",
        "base-source-context",
    ]


@pytest.mark.parametrize("command", ["prepare", "build"])
@pytest.mark.parametrize(
    ("selectors", "message"),
    [
        (["region-icon", "region-icon"], "duplicate IDs"),
        (["unknown-artifact"], "unknown artifacts"),
        ([""], "unknown artifacts"),
    ],
)
def test_cli_rejects_invalid_repeatable_artifact_selection(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    command: str,
    selectors: list[str],
    message: str,
) -> None:
    context, _ = _write_production_fixture(tmp_path)
    monkeypatch.setattr(cli, "_committed_capture_sheet", lambda _context: {})
    selector_args = [
        value
        for artifact_id in selectors
        for value in ("--artifact", artifact_id)
    ]

    exit_code = cli.main(
        [*_production_cli_args(context, command), *selector_args]
    )

    assert exit_code == 2
    assert message in capsys.readouterr().err


@pytest.mark.parametrize("command", ["audit", "verify", "report"])
def test_cli_rejects_artifact_for_unscoped_production_commands(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    command: str,
) -> None:
    context, _ = _write_production_fixture(tmp_path)

    exit_code = cli.main(
        [
            *_production_cli_args(context, command),
            "--artifact",
            "region-icon",
        ]
    )

    assert exit_code == 2
    assert "supported only for production-v1 prepare/build" in capsys.readouterr().err


@pytest.mark.parametrize("command", ["audit", "build", "verify", "report"])
def test_cli_rejects_artifact_for_pilot_compatibility_path(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    command: str,
) -> None:
    context, _ = _write_fixture(tmp_path)

    exit_code = cli.main(
        [
            command,
            "--campaign",
            str(context.campaign_path),
            "--simulation-root",
            str(context.simulation_root),
            "--cybsim-root",
            str(context.cybsim_root),
            "--artifact",
            "diagram",
        ]
    )

    assert exit_code == 2
    assert "supported only for production-v1 prepare/build" in capsys.readouterr().err


def test_production_request_defaults_paths_and_self_certification_firewall(
    tmp_path: Path,
) -> None:
    context, _ = _write_production_fixture(tmp_path)
    by_id = {item["id"]: item for item in context.request["artifacts"]}
    assert by_id["region-icon"]["layout_profile"] == "single_icon"
    assert by_id["region-icon"]["layout"]["width_fraction"] == pytest.approx(0.30)
    assert by_id["base-source-context"]["layout_profile"] == "source_context"
    assert by_id["base-source-context"]["layout"]["width_fraction"] == pytest.approx(1.0)
    assert by_id["demo-dynamics"]["layout_profile"] == "scientific_compact"
    icon_paths = production.derive_artifact_paths(context, by_id["region-icon"])
    assert icon_paths == {
        "raw": "latex/figures/manual-input/production-fixture/region-icon_raw.png",
        "publication": "latex/figures/generated/production-fixture/region-icon.png",
    }
    assert "/manual-input/" in f"/{icon_paths['raw']}"
    assert "/generated/" in f"/{icon_paths['publication']}"

    payload = _production_payload()
    payload["artifacts"][0]["capture"]["semantic_validation"] = {"state": "pass"}
    context.request_path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(production.FigureRequestError, match="tooling-owned"):
        production.load_figure_request(context.request_path)

    payload = _production_payload()
    payload["artifacts"][0]["publication_path"] = "../../outside.png"
    context.request_path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(production.FigureRequestError, match="tooling-owned"):
        production.load_figure_request(context.request_path)

    payload = _production_payload()
    payload["artifacts"][0]["target"]["chapter"] = "../../outside.tex"
    context.request_path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(production.FigureRequestError, match="normalized relative"):
        production.load_figure_request(context.request_path)


def test_prepare_capture_sheet_is_deterministic_and_calculates_exact_pixels(
    tmp_path: Path,
) -> None:
    context, _ = _write_production_fixture(tmp_path)
    first = production.prepare_capture_sheet(context)
    first_json = context.capture_sheet_json_path.read_bytes()
    second = production.prepare_capture_sheet(context)
    assert context.capture_sheet_json_path.read_bytes() == first_json
    assert first == second
    by_id = {item["artifact_id"]: item for item in first["captures"]}
    assert by_id["region-icon"]["raw_filename"] == "region-icon_raw.png"
    assert by_id["region-icon"]["layout"]["minimum_native_pixel_width"] == 427
    assert by_id["base-source-context"]["layout"]["minimum_native_pixel_width"] == 1423
    assert by_id["region-icon"]["warnings"] == []
    assert first["computer_use_required"] is False

    icon_path = context.book_root / by_id["region-icon"]["raw_repository_path"]
    Image.new("RGB", (426, 700), "white").save(icon_path)
    insufficient = production.capture_sheet_payload(context)
    warning = next(
        item for item in insufficient["captures"] if item["artifact_id"] == "region-icon"
    )["warnings"]
    assert warning and warning[0].startswith("INSUFFICIENT_NATIVE_WIDTH")


def test_artifact_scoped_prepare_preserves_unselected_baseline_records(
    tmp_path: Path,
) -> None:
    context, _ = _write_production_fixture(tmp_path)
    baseline = production.capture_sheet_payload(context)
    unselected_artifact = next(
        item
        for item in baseline["artifacts"]
        if item["artifact_id"] == "base-source-context"
    )
    unselected_artifact["scope_sentinel"] = "preserve-exactly"
    unselected_capture = next(
        item
        for item in baseline["captures"]
        if item["artifact_id"] == "base-source-context"
    )
    unselected_capture["scope_sentinel"] = "preserve-exactly"
    selected_artifact = next(
        item for item in baseline["artifacts"] if item["artifact_id"] == "region-icon"
    )
    selected_artifact["objective"] = "stale selected record"

    scoped = production.prepare_capture_sheet(
        context,
        artifact_ids=["region-icon"],
        baseline_payload=baseline,
    )

    assert next(
        item
        for item in scoped["artifacts"]
        if item["artifact_id"] == "base-source-context"
    ) == unselected_artifact
    assert next(
        item
        for item in scoped["captures"]
        if item["artifact_id"] == "base-source-context"
    ) == unselected_capture
    assert next(
        item for item in scoped["artifacts"] if item["artifact_id"] == "region-icon"
    )["objective"] != "stale selected record"


def test_artifact_scoped_prepare_and_build_reject_duplicate_ids(
    tmp_path: Path,
) -> None:
    context, _ = _write_production_fixture(tmp_path)
    baseline = production.capture_sheet_payload(context)

    with pytest.raises(production.FigureRequestError, match="duplicate IDs"):
        production.prepare_capture_sheet(
            context,
            artifact_ids=["region-icon", "region-icon"],
            baseline_payload=baseline,
        )

    with pytest.raises(production.FigureRequestError, match="duplicate IDs"):
        production.build_production_campaign(
            context,
            artifact_ids=["region-icon", "region-icon"],
        )


def test_multi_raw_capture_plan_is_deterministic_typed_and_tile_sized(
    tmp_path: Path,
) -> None:
    payload = _production_payload()
    payload["artifacts"] = [
        {
            "id": "region-icon-and-dialog",
            "kind": "omedit_capture",
            "objective": "Show native iconography and the effective specialized settings.",
            "target": {
                "chapter": "latex/chapters/chapter_03.tex",
                "label": "fig:region-icon-and-dialog",
            },
            "capture": {
                "acquisitions": [
                    {
                        "id": "icon",
                        "targets": [{"role": "class", "path": "CybSim.Demo.Region"}],
                        "view": "Icon",
                        "navigation": ["Open CybSim.Demo.Region in Icon View."],
                        "keep_visible": ["Complete native icon and connectors."],
                    },
                    {
                        "id": "effective-dialog",
                        "targets": [
                            {"role": "declaration_class", "path": "CybSim.Demo.Region"},
                            {"role": "carrier_class", "path": "CybSim.Demo.Model"},
                            {"role": "instance", "path": "region"},
                        ],
                        "view": "Parameter Dialog",
                        "dialog_context": "SPECIALIZED_INSTANCE_DIALOG",
                        "navigation": ["Open CybSim.Demo.Model and edit instance region."],
                        "keep_visible": ["Effective modifier values and class identity."],
                    },
                ],
                "composition": {
                    "layout": "grid",
                    "columns": 2,
                    "panels": [
                        {
                            "acquisition_id": "icon",
                            "row": 1,
                            "column": 1,
                            "column_span": 1,
                            "aspect_ratio": 1.0,
                            "panel_label": "(a)",
                        },
                        {
                            "acquisition_id": "effective-dialog",
                            "row": 1,
                            "column": 2,
                            "column_span": 1,
                            "aspect_ratio": 1.5,
                            "panel_label": "(b)",
                        },
                    ],
                    "add_target_labels": True,
                },
            },
        }
    ]
    simulation_root = tmp_path / "Simulation"
    book_root = simulation_root / "cybsim"
    request_path = book_root / "figures" / "campaigns" / "multi-raw.json"
    request_path.parent.mkdir(parents=True)
    request_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    chapter = book_root / "latex" / "chapters" / "chapter_03.tex"
    chapter.parent.mkdir(parents=True)
    chapter.write_text("% fixture\n", encoding="utf-8")
    context = production.create_production_context(
        request_path,
        pyx_root=Path(production.__file__).resolve().parents[2],
        cybsim_root=tmp_path / "CybSim",
        simulation_root=simulation_root,
    )

    first = production.prepare_capture_sheet(context)
    first_bytes = context.capture_sheet_json_path.read_bytes()
    second = production.prepare_capture_sheet(context)
    assert context.capture_sheet_json_path.read_bytes() == first_bytes
    assert second == first
    assert first["publication_artifact_count"] == 1
    assert first["raw_acquisition_count"] == 2
    assert first["ready_raw_count"] == 2
    by_id = {item["acquisition_id"]: item for item in first["captures"]}
    assert by_id["icon"]["raw_filename"] == "region-icon-and-dialog__icon_raw.png"
    assert (
        by_id["effective-dialog"]["raw_filename"]
        == "region-icon-and-dialog__effective-dialog_raw.png"
    )
    assert by_id["icon"]["layout"]["minimum_native_pixel_width"] == 626
    assert by_id["icon"]["layout"]["minimum_native_pixel_height"] == 626
    assert by_id["effective-dialog"]["layout"]["minimum_native_pixel_width"] == 626
    assert by_id["effective-dialog"]["layout"]["minimum_native_pixel_height"] == 418
    assert by_id["effective-dialog"]["dialog_context"] == "SPECIALIZED_INSTANCE_DIALOG"
    paths = production.derive_artifact_paths(context, context.request["artifacts"][0])
    assert set(paths["raws"]) == {"icon", "effective-dialog"}
    assert all("/manual-input/" in f"/{value}" for value in paths["raws"].values())
    assert "/generated/" in f"/{paths['publication']}"
    assert len(set(paths["raws"].values())) == 2

    icon_raw = context.book_root / paths["raws"]["icon"]
    dialog_raw = context.book_root / paths["raws"]["effective-dialog"]
    icon_raw.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (625, 700), "red").save(icon_raw)
    Image.new("RGB", (900, 700), "blue").save(dialog_raw)
    with pytest.raises(production.FigureRequestError, match="publication tile.*upscaling"):
        production.build_production_campaign(context)
    publication = context.book_root / paths["publication"]
    assert not publication.exists()

    Image.new("RGB", (900, 700), "red").save(icon_raw)
    raw_hashes = {
        "icon": production.sha256_file(icon_raw),
        "effective-dialog": production.sha256_file(dialog_raw),
    }
    manifest = production.build_production_campaign(context)
    composite = manifest["artifacts"][0]
    assert composite["validation"] == "pass"
    assert composite["capture_provenance"]["publication_derivative"]["transformation"][
        "type"
    ] == "deterministic_grid_composition"
    assert all(
        not item["upscaled"]
        for item in composite["capture_provenance"]["publication_derivative"][
            "transformation"
        ]["panels"]
    )
    assert Image.open(publication).size == (1252, 626)
    first_hash = production.sha256_file(publication)
    assert production.sha256_file(icon_raw) == raw_hashes["icon"]
    assert production.sha256_file(dialog_raw) == raw_hashes["effective-dialog"]
    production.build_production_campaign(context)
    assert production.sha256_file(publication) == first_hash


def test_icon_dialog_role_layout_is_dominant_centered_and_overridable(
    tmp_path: Path,
) -> None:
    artifact = {
        "id": "icon-dialog",
        "kind": "omedit_capture",
        "objective": "Render a compact icon beside a dominant parameter dialog.",
        "target": {
            "chapter": "latex/chapters/chapter_17.tex",
            "label": "fig:icon-dialog",
        },
        "capture": {
            "acquisitions": [
                {
                    "id": "icon",
                    "targets": [{"role": "class", "path": "CybSim.Demo.Region"}],
                    "view": "Icon",
                    "navigation": ["Open Region icon."],
                    "keep_visible": ["Complete icon."],
                },
                {
                    "id": "dialog",
                    "targets": [
                        {"role": "declaration_class", "path": "CybSim.Demo.Region"},
                        {"role": "carrier_class", "path": "CybSim.Demo.Carrier"},
                        {"role": "instance", "path": "region"},
                    ],
                    "view": "Parameter Dialog",
                    "dialog_context": "SPECIALIZED_INSTANCE_DIALOG",
                    "navigation": ["Open Carrier.region parameters."],
                    "keep_visible": ["Effective parameter surface."],
                },
            ],
            "composition": {
                "layout": "grid",
                "columns": 3,
                "panels": [
                    {
                        "acquisition_id": "icon",
                        "row": 1,
                        "column": 1,
                        "column_span": 1,
                        "aspect_ratio": 1.0,
                    },
                    {
                        "acquisition_id": "dialog",
                        "row": 1,
                        "column": 2,
                        "column_span": 2,
                        "aspect_ratio": 1.5,
                    },
                ],
                "role_layout": {"kind": "ICON_DIALOG_DOMINANT"},
                "verify_modelica_identities": True,
            },
        },
    }
    context = _write_typed_capture_context(
        tmp_path,
        artifact,
        raw_sizes={"icon": (900, 900), "dialog": (1800, 1200)},
    )
    first = production.build_production_campaign(context)
    record = first["artifacts"][0]
    panels = {
        item["acquisition_id"]: item
        for item in record["capture_provenance"]["publication_derivative"][
            "transformation"
        ]["panels"]
    }
    icon = panels["icon"]
    dialog = panels["dialog"]
    assert dialog["tile_rectangle"][2] > icon["tile_rectangle"][2]
    assert icon["vertical_alignment"] == "center_in_row"
    assert dialog["vertical_alignment"] == "center_in_row"
    assert (
        2 * icon["tile_rectangle"][1] + icon["tile_rectangle"][3]
        == 2 * dialog["tile_rectangle"][1] + dialog["tile_rectangle"][3]
    )
    assert all(not item["upscaled"] for item in panels.values())
    dialog_raw = next(
        item
        for item in record["capture_provenance"]["raws"]
        if item["acquisition_id"] == "dialog"
    )
    assert dialog_raw["effective_dpi"] >= dialog_raw["minimum_effective_dpi"]
    assert next(
        item
        for item in record["validation_results"]
        if item["check"] == "icon_dialog_visual_hierarchy"
    )["pass"]
    publication = context.book_root / record["paths"]["publication"]
    first_hash = production.sha256_file(publication)
    production.build_production_campaign(context)
    assert production.sha256_file(publication) == first_hash

    payload = json.loads(context.request_path.read_text(encoding="utf-8"))
    composition = payload["artifacts"][0]["capture"]["composition"]
    composition["columns"] = 2
    composition["panels"][1]["column"] = 2
    composition["panels"][1]["column_span"] = 1
    composition["role_layout"] = {
        "kind": "EXPLICIT_OVERRIDE",
        "reason": "The icon is intentionally information-dense in this editorial use.",
    }
    context.request_path.write_text(json.dumps(payload), encoding="utf-8")
    overridden = production.create_production_context(
        context.request_path,
        pyx_root=context.pyx_root,
        cybsim_root=context.cybsim_root,
        simulation_root=context.simulation_root,
    )
    assert overridden.request["artifacts"][0]["capture"]["composition"][
        "role_layout"
    ]["kind"] == "EXPLICIT_OVERRIDE"
    overridden_record = production.build_production_campaign(overridden)["artifacts"][0]
    overridden_panels = {
        item["acquisition_id"]: item
        for item in overridden_record["capture_provenance"]["publication_derivative"][
            "transformation"
        ]["panels"]
    }
    assert overridden_panels["icon"]["tile_rectangle"][2] == overridden_panels[
        "dialog"
    ]["tile_rectangle"][2]
    assert overridden_panels["icon"]["vertical_alignment"] == "declared"


def test_icon_dialog_dominant_policy_rejects_equal_weight_but_supports_peer_icons(
    tmp_path: Path,
) -> None:
    payload = _production_payload()
    artifact = {
        "id": "multi-icon-dialog",
        "kind": "omedit_capture",
        "objective": "Group peer icons above a dominant dialog.",
        "target": {
            "chapter": "latex/chapters/chapter_17.tex",
            "label": "fig:multi-icon-dialog",
        },
        "capture": {
            "acquisitions": [
                {
                    "id": "icon-a",
                    "targets": [{"role": "class", "path": "CybSim.Demo.Region"}],
                    "view": "Icon",
                    "navigation": ["Open icon A."],
                    "keep_visible": ["Icon A."],
                },
                {
                    "id": "icon-b",
                    "targets": [{"role": "class", "path": "CybSim.Demo.Region"}],
                    "view": "Icon View",
                    "navigation": ["Open icon B."],
                    "keep_visible": ["Icon B."],
                },
                {
                    "id": "dialog",
                    "targets": [
                        {"role": "declaration_class", "path": "CybSim.Demo.Region"},
                        {"role": "carrier_class", "path": "CybSim.Demo.Carrier"},
                        {"role": "instance", "path": "region"},
                    ],
                    "view": "Parameter Dialog",
                    "dialog_context": "SPECIALIZED_INSTANCE_DIALOG",
                    "navigation": ["Open dialog."],
                    "keep_visible": ["Dialog."],
                },
            ],
            "composition": {
                "layout": "grid",
                "columns": 4,
                "panels": [
                    {
                        "acquisition_id": "icon-a",
                        "row": 1,
                        "column": 1,
                        "column_span": 1,
                        "aspect_ratio": 1.0,
                    },
                    {
                        "acquisition_id": "icon-b",
                        "row": 1,
                        "column": 2,
                        "column_span": 1,
                        "aspect_ratio": 1.0,
                    },
                    {
                        "acquisition_id": "dialog",
                        "row": 2,
                        "column": 1,
                        "column_span": 4,
                        "aspect_ratio": 1.5,
                    },
                ],
                "role_layout": {"kind": "ICON_DIALOG_DOMINANT"},
            },
        },
    }
    payload["artifacts"] = [artifact]
    request = tmp_path / "request.json"
    request.write_text(json.dumps(payload), encoding="utf-8")
    normalized = production.load_figure_request(request)
    assert normalized["artifacts"][0]["capture"]["composition"]["role_layout"] == {
        "kind": "ICON_DIALOG_DOMINANT"
    }

    artifact["capture"]["composition"]["columns"] = 2
    artifact["capture"]["composition"]["panels"] = [
        {
            "acquisition_id": "icon-a",
            "row": 1,
            "column": 1,
            "column_span": 1,
            "aspect_ratio": 1.0,
        },
        {
            "acquisition_id": "icon-b",
            "row": 2,
            "column": 1,
            "column_span": 1,
            "aspect_ratio": 1.0,
        },
        {
            "acquisition_id": "dialog",
            "row": 3,
            "column": 1,
            "column_span": 1,
            "aspect_ratio": 1.5,
        },
    ]
    request.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(production.FigureRequestError, match="dialog to be wider"):
        production.load_figure_request(request)


def test_icon_only_composition_keeps_declared_vertical_geometry(tmp_path: Path) -> None:
    artifact = {
        "id": "icon-only",
        "kind": "omedit_capture",
        "objective": "Preserve an unrelated icon-only composition.",
        "target": {
            "chapter": "latex/chapters/chapter_17.tex",
            "label": "fig:icon-only",
        },
        "capture": {
            "acquisitions": [
                {
                    "id": "icon",
                    "targets": [{"role": "class", "path": "CybSim.Demo.Region"}],
                    "view": "Icon",
                    "navigation": ["Open icon."],
                    "keep_visible": ["Complete icon."],
                }
            ],
            "composition": {
                "layout": "grid",
                "columns": 1,
                "panels": [
                    {
                        "acquisition_id": "icon",
                        "row": 1,
                        "column": 1,
                        "column_span": 1,
                        "aspect_ratio": 1.0,
                    }
                ],
            },
        },
    }
    context = _write_typed_capture_context(
        tmp_path, artifact, raw_sizes={"icon": (900, 900)}
    )
    record = production.build_production_campaign(context)["artifacts"][0]
    panel = record["capture_provenance"]["publication_derivative"]["transformation"][
        "panels"
    ][0]
    assert panel["vertical_alignment"] == "declared"
    assert panel["tile_rectangle"][1] == 0


def test_panel_crop_and_vertical_alignment_are_opt_in_and_provenanced(
    tmp_path: Path,
) -> None:
    artifact = {
        "id": "cropped-panels",
        "kind": "omedit_capture",
        "objective": "Crop native whitespace and align unequal icon panels.",
        "target": {
            "chapter": "latex/chapters/chapter_17.tex",
            "label": "fig:cropped-panels",
        },
        "capture": {
            "acquisitions": [
                {
                    "id": "tall",
                    "targets": [{"role": "class", "path": "CybSim.Demo.Tall"}],
                    "view": "Icon",
                    "navigation": ["Open tall icon."],
                    "keep_visible": ["Complete icon."],
                },
                {
                    "id": "wide",
                    "targets": [{"role": "class", "path": "CybSim.Demo.Wide"}],
                    "view": "Icon",
                    "navigation": ["Open wide icon."],
                    "keep_visible": ["Complete icon."],
                },
            ],
            "composition": {
                "layout": "grid",
                "columns": 2,
                "panels": [
                    {
                        "acquisition_id": "tall",
                        "row": 1,
                        "column": 1,
                        "column_span": 1,
                        "aspect_ratio": 1.0,
                        "crop_fractions": {
                            "left": 0.1,
                            "top": 0.05,
                            "right": 0.1,
                            "bottom": 0.05,
                        },
                        "row_vertical_alignment": "top",
                    },
                    {
                        "acquisition_id": "wide",
                        "row": 1,
                        "column": 2,
                        "column_span": 1,
                        "aspect_ratio": 2.0,
                        "row_vertical_alignment": "bottom",
                    },
                ],
            },
        },
    }
    context = _write_typed_capture_context(
        tmp_path,
        artifact,
        raw_sizes={"tall": (1200, 1200), "wide": (1200, 600)},
    )
    record = production.build_production_campaign(context)["artifacts"][0]
    panels = {
        item["acquisition_id"]: item
        for item in record["capture_provenance"]["publication_derivative"][
            "transformation"
        ]["panels"]
    }
    assert panels["tall"]["crop_rectangle"] == [120, 60, 960, 1080]
    assert panels["tall"]["vertical_alignment"] == "top_in_row"
    assert panels["wide"]["crop_rectangle"] == [0, 0, 1200, 600]
    assert panels["wide"]["vertical_alignment"] == "bottom_in_row"
    assert panels["wide"]["tile_rectangle"][1] > panels["tall"]["tile_rectangle"][1]
    assert all(not item["upscaled"] for item in panels.values())

    normalized = context.request["artifacts"][0]["capture"]["composition"]["panels"]
    assert normalized[0]["crop_fractions"] == {
        "left": 0.1,
        "top": 0.05,
        "right": 0.1,
        "bottom": 0.05,
    }
    assert "crop_fractions" not in normalized[1]


def test_annotated_plate_centers_rows_trims_chrome_and_writes_grayscale_review(
    tmp_path: Path,
) -> None:
    payload = _production_payload()
    acquisitions = []
    panels = []
    definitions = [
        ("alpha", 1, 1, 1, 1.0, "(a)", "Alpha"),
        ("beta", 1, 2, 1, 1.0, "(b)", "Beta"),
        ("gamma", 1, 3, 1, 1.0, "(c)", "Gamma"),
        ("tab-Source", 2, 1, 2, 2.0, "(d)", "tabSource"),
    ]
    for (
        acquisition_id,
        row,
        column,
        column_span,
        aspect_ratio,
        panel_label,
        heading,
    ) in definitions:
        acquisitions.append(
            {
                "id": acquisition_id,
                "targets": [
                    {"role": "class", "path": f"CybSim.Demo.{heading}"}
                ],
                "view": "Icon",
                "navigation": [f"Open CybSim.Demo.{heading}."],
                "keep_visible": ["Complete native icon."],
            }
        )
        panels.append(
            {
                "acquisition_id": acquisition_id,
                "row": row,
                "column": column,
                "column_span": column_span,
                "aspect_ratio": aspect_ratio,
                "panel_label": panel_label,
                "heading": heading,
            }
        )
    payload["artifacts"] = [
        {
            "id": "annotated-icons",
            "kind": "omedit_capture",
            "objective": "Show centered native icons with readable short labels.",
            "target": {
                "chapter": "latex/appendices/appendix_c.tex",
                "label": "fig:annotated-icons",
            },
            "capture": {
                "acquisitions": acquisitions,
                "composition": {
                    "layout": "grid",
                    "columns": 3,
                    "panels": panels,
                    "groups": [
                        {
                            "heading": "First family",
                            "acquisition_ids": ["alpha", "beta", "gamma"],
                        },
                        {
                            "heading": "Second family",
                            "acquisition_ids": ["tab-Source"],
                        },
                    ],
                    "add_target_labels": False,
                    "render_annotations": True,
                    "row_alignment": "center",
                    "column_gap_fraction": 0.1,
                    "panel_annotation_font_fraction": 0.04,
                    "trim_top_fraction": 0.1,
                    "grayscale_review": True,
                    "verify_modelica_identities": True,
                },
            },
        }
    ]
    simulation_root = tmp_path / "Simulation"
    book_root = simulation_root / "cybsim"
    request_path = book_root / "figures" / "campaigns" / "annotated.json"
    request_path.parent.mkdir(parents=True)
    request_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    chapter = book_root / "latex" / "appendices" / "appendix_c.tex"
    chapter.parent.mkdir(parents=True)
    chapter.write_text("% fixture\n", encoding="utf-8")
    cybsim_root = tmp_path / "CybSim"
    cybsim_root.mkdir()
    (cybsim_root / "Demo.mo").write_text(
        "within CybSim;\npackage Demo\n"
        "  block Alpha\n  end Alpha;\n"
        "  block Beta\n  end Beta;\n"
        "  block Gamma\n  end Gamma;\n"
        "  block tabSource\n  end tabSource;\n"
        "end Demo;\n",
        encoding="utf-8",
    )
    context = production.create_production_context(
        request_path,
        pyx_root=Path(production.__file__).resolve().parents[2],
        cybsim_root=cybsim_root,
        simulation_root=simulation_root,
    )
    artifact = context.request["artifacts"][0]
    paths = production.derive_artifact_paths(context, artifact)
    assert paths["raws"]["tab-Source"].endswith("__tab-Source_raw.png")
    raw_hashes = {}
    for index, raw_relative in enumerate(paths["raws"].values()):
        raw = book_root / raw_relative
        raw.parent.mkdir(parents=True, exist_ok=True)
        image = Image.new("RGB", (800, 800), (240, 240, 240))
        for y in range(80, 800):
            image.putpixel((index + 10, y), (20 + index, 40, 60))
        image.save(raw)
        raw_hashes[raw_relative] = production.sha256_file(raw)

    manifest = production.build_production_campaign(context)
    record = manifest["artifacts"][0]
    publication = book_root / paths["publication"]
    review = book_root / paths["review"]
    assert publication.is_file()
    assert review.is_file()
    assert Image.open(publication).size == Image.open(review).size
    assert all(
        production.sha256_file(book_root / relative) == digest
        for relative, digest in raw_hashes.items()
    )
    transformation = record["capture_provenance"]["publication_derivative"][
        "transformation"
    ]
    provenance_by_id = {
        item["acquisition_id"]: item
        for item in record["capture_provenance"]["raws"]
    }
    panels_by_id = {
        item["acquisition_id"]: item for item in transformation["panels"]
    }
    for acquisition_id, raw in provenance_by_id.items():
        panel = panels_by_id[acquisition_id]
        assert raw["pixel_width"] == 800
        assert raw["pixel_height"] == 800
        assert raw["content_pixel_width"] == 800
        assert raw["content_pixel_height"] == 720
        assert raw["trim_top_pixels"] == 80
        assert raw["tile_pixel_width"] == panel["tile_rectangle"][2]
        assert raw["tile_pixel_height"] == panel["tile_rectangle"][3]
        assert raw["tile_inclusion_width_inches"] == pytest.approx(
            raw["tile_pixel_width"]
            * record["layout"]["inclusion_width_inches"]
            / record["layout"]["minimum_native_pixel_width"]
        )
        assert raw["tile_inclusion_height_inches"] == pytest.approx(
            raw["tile_pixel_height"]
            * record["layout"]["inclusion_width_inches"]
            / record["layout"]["minimum_native_pixel_width"]
        )
        assert raw["minimum_native_pixel_width"] == math.ceil(
            raw["tile_inclusion_width_inches"] * raw["minimum_effective_dpi"]
            - 1e-12
        )
        assert raw["effective_width_dpi"] == pytest.approx(
            raw["content_pixel_width"] / raw["tile_inclusion_width_inches"]
        )
        assert raw["effective_height_dpi"] == pytest.approx(
            raw["content_pixel_height"] / raw["tile_inclusion_height_inches"]
        )
        assert raw["effective_dpi"] == pytest.approx(
            min(raw["effective_width_dpi"], raw["effective_height_dpi"])
        )
        assert raw["effective_dpi"] >= raw["minimum_effective_dpi"]
    assert provenance_by_id["tab-Source"]["tile_pixel_width"] > provenance_by_id[
        "alpha"
    ]["tile_pixel_width"]
    assert provenance_by_id["alpha"]["minimum_native_pixel_height"] > math.ceil(
        provenance_by_id["alpha"]["tile_inclusion_height_inches"]
        * provenance_by_id["alpha"]["minimum_effective_dpi"]
        - 1e-12
    )
    assert len(record["capture_provenance"]["modelica_identity_verification"]) == 4
    assert all(panel["crop_rectangle"][1] == 80 for panel in transformation["panels"])
    assert all(not panel["upscaled"] for panel in transformation["panels"])
    assert all(
        abs(sum(panel["row_content_bounds"]) - Image.open(publication).width) <= 1
        for panel in transformation["panels"]
    )
    assert all(
        not any("CybSim." in line for line in panel["annotation_lines"])
        for panel in transformation["panels"]
    )
    assert all(
        panel["annotation_font_sizes"] and max(panel["annotation_font_sizes"]) <= 20
        for panel in transformation["panels"]
    )
    assert {item["check"] for item in record["validation_results"]}.issuperset(
        {"row_alignment", "no_clipping", "no_text_collision", "grayscale_review"}
    )
    assert all(item["pass"] for item in record["validation_results"])
    grayscale = np.asarray(Image.open(review))
    assert np.array_equal(grayscale[..., 0], grayscale[..., 1])
    assert np.array_equal(grayscale[..., 1], grayscale[..., 2])
    first_hashes = (
        production.sha256_file(publication),
        production.sha256_file(review),
    )
    production.build_production_campaign(context)
    assert first_hashes == (
        production.sha256_file(publication),
        production.sha256_file(review),
    )


def test_modelica_identity_verification_resolves_nested_specialized_instance(
    tmp_path: Path,
) -> None:
    payload = _production_payload()
    payload["artifacts"] = [
        {
            "id": "predictor-chain",
            "kind": "omedit_capture",
            "objective": "Show the effective nested predictor instance.",
            "target": {
                "chapter": "latex/appendices/appendix_e.tex",
                "label": "fig:predictor-chain",
            },
            "editorial_handoff": [
                "Keep the verified carrier-to-instance distinction in later reader-facing text."
            ],
            "capture": {
                "acquisitions": [
                    {
                        "id": "desk-predictor",
                        "targets": [
                            {
                                "role": "declaration_class",
                                "path": "CybSim.Demo.Predictor",
                            },
                            {"role": "class", "path": "CybSim.Demo.Desk"},
                            {
                                "role": "carrier_class",
                                "path": "CybSim.Demo.Model",
                            },
                            {"role": "instance", "path": "desk.partition"},
                        ],
                        "view": "Diagram",
                        "navigation": ["Open Model, then the defining class of desk."],
                        "keep_visible": ["The effective partition predictor."],
                    }
                ],
                "composition": {
                    "layout": "grid",
                    "columns": 1,
                    "panels": [
                        {
                            "acquisition_id": "desk-predictor",
                            "row": 1,
                            "column": 1,
                            "column_span": 1,
                            "aspect_ratio": 1.5,
                            "heading": "partition predictor",
                        }
                    ],
                    "add_target_labels": False,
                    "render_annotations": True,
                    "grayscale_review": True,
                    "verify_modelica_identities": True,
                },
            },
        }
    ]
    simulation_root = tmp_path / "Simulation"
    book_root = simulation_root / "cybsim"
    request_path = book_root / "figures" / "campaigns" / "predictor.json"
    request_path.parent.mkdir(parents=True)
    request_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    chapter = book_root / "latex" / "appendices" / "appendix_e.tex"
    chapter.parent.mkdir(parents=True)
    chapter.write_text("% fixture\n", encoding="utf-8")
    cybsim_root = tmp_path / "CybSim"
    cybsim_root.mkdir()
    (cybsim_root / "Demo.mo").write_text(
        "within CybSim;\npackage Demo\n"
        "  block Predictor\n  end Predictor;\n"
        "  model Desk\n    Predictor partition;\n  end Desk;\n"
        "  model Model\n    Demo.Desk desk;\n  end Model;\n"
        "end Demo;\n",
        encoding="utf-8",
    )
    context = production.create_production_context(
        request_path,
        pyx_root=Path(production.__file__).resolve().parents[2],
        cybsim_root=cybsim_root,
        simulation_root=simulation_root,
    )
    artifact = context.request["artifacts"][0]
    raw = book_root / production.derive_artifact_paths(context, artifact)["raws"][
        "desk-predictor"
    ]
    raw.parent.mkdir(parents=True)
    Image.new("RGB", (1400, 900), "white").save(raw)

    manifest = production.build_production_campaign(context)
    identities = manifest["artifacts"][0]["capture_provenance"][
        "modelica_identity_verification"
    ]
    assert len(identities) == 4
    instance = next(item for item in identities if item["target_role"] == "instance")
    assert instance["carrier_path"] == "CybSim.Demo.Model"
    assert instance["target_path"] == "desk.partition"
    assert instance["effective_instance_path"] == "CybSim.Demo.Model.desk.partition"
    assert instance["resolved_declaration_path"] == "CybSim.Demo.Predictor"
    assert [item["declared_type_path"] for item in instance["resolution_chain"]] == [
        "CybSim.Demo.Desk",
        "CybSim.Demo.Predictor",
    ]
    assert manifest["artifacts"][0]["capture_provenance"]["editorial_handoff"] == [
        "Keep the verified carrier-to-instance distinction in later reader-facing text."
    ]
    assert all(item["pass"] for item in manifest["artifacts"][0]["validation_results"])

    source = cybsim_root / "Demo.mo"
    source.write_text(
        source.read_text(encoding="utf-8").replace("block Predictor", "block Removed"),
        encoding="utf-8",
    )
    audited = production.audit_production_campaign(context)
    record = audited["artifacts"][0]
    assert record["disposition"] == "GENUINELY_STALE"
    assert record["dependency_errors"]
    assert record["source_identity_removed"] is True


def test_modelica_identity_verification_includes_authoritative_source_class(
    tmp_path: Path,
) -> None:
    payload = _production_payload()
    payload["artifacts"] = [
        {
            "id": "scratch-edit",
            "kind": "omedit_capture",
            "objective": "Show a transient edit while preserving source authority.",
            "target": {
                "chapter": "latex/chapters/chapter_03.tex",
                "label": "fig:scratch-edit",
            },
            "capture": {
                "acquisitions": [
                    {
                        "id": "edit",
                        "targets": [
                            {
                                "role": "authoritative_source_class",
                                "path": "CybSim.Demo.Model",
                            },
                            {
                                "role": "scratch_model_class",
                                "path": "Scratch.Demo.Model",
                            },
                        ],
                        "view": "Diagram",
                        "navigation": ["Open the external scratch copy."],
                        "keep_visible": ["The transient edit."],
                    }
                ],
                "composition": {
                    "layout": "grid",
                    "columns": 1,
                    "panels": [
                        {
                            "acquisition_id": "edit",
                            "row": 1,
                            "column": 1,
                            "column_span": 1,
                            "aspect_ratio": 1.5,
                        }
                    ],
                    "verify_modelica_identities": True,
                },
            },
        }
    ]
    simulation_root = tmp_path / "Simulation"
    book_root = simulation_root / "cybsim"
    request_path = book_root / "figures" / "campaigns" / "scratch.json"
    request_path.parent.mkdir(parents=True)
    request_path.write_text(json.dumps(payload), encoding="utf-8")
    chapter = book_root / "latex" / "chapters" / "chapter_03.tex"
    chapter.parent.mkdir(parents=True)
    chapter.write_text("% fixture\n", encoding="utf-8")
    cybsim_root = tmp_path / "CybSim"
    cybsim_root.mkdir()
    (cybsim_root / "Demo.mo").write_text(
        "within CybSim;\npackage Demo\n  model Model\n  end Model;\nend Demo;\n",
        encoding="utf-8",
    )
    context = production.create_production_context(
        request_path,
        pyx_root=Path(production.__file__).resolve().parents[2],
        cybsim_root=cybsim_root,
        simulation_root=simulation_root,
    )
    artifact = context.request["artifacts"][0]
    raw = book_root / production.derive_artifact_paths(context, artifact)["raws"]["edit"]
    raw.parent.mkdir(parents=True)
    Image.new("RGB", (1400, 900), "white").save(raw)

    manifest = production.build_production_campaign(context)
    identities = manifest["artifacts"][0]["capture_provenance"][
        "modelica_identity_verification"
    ]
    assert len(identities) == 1
    assert identities[0]["target_role"] == "authoritative_source_class"
    assert identities[0]["target_path"] == "CybSim.Demo.Model"
    assert all(item["pass"] for item in manifest["artifacts"][0]["validation_results"])


def test_multi_raw_unresolved_author_input_blocks_only_its_acquisition(
    tmp_path: Path,
) -> None:
    payload = _production_payload()
    payload["artifacts"] = [
        {
            "id": "connection-creation",
            "kind": "omedit_capture",
            "objective": "Illustrate a connection in an author-owned copy.",
            "target": {
                "chapter": "latex/chapters/chapter_03.tex",
                "label": "fig:connection-creation",
            },
            "capture": {
                "acquisitions": [
                    {
                        "id": "connection-edit",
                        "targets": [
                            {
                                "role": "authoritative_source_class",
                                "path": "CybSim.Demo.MinimalFrame.MinimalModel",
                            },
                            {
                                "role": "scratch_frame_class",
                                "author_input_key": "scratch_frame_class",
                            },
                            {
                                "role": "scratch_model_class",
                                "derived_from": "scratch_frame_class",
                                "path_suffix": ".MinimalModel",
                            },
                            {"role": "connector", "path": "source.outMDrug[1]"},
                            {"role": "connector", "path": "region.inMDrug[1]"},
                        ],
                        "view": "Diagram — connection creation",
                        "navigation": ["Duplicate the complete frame into the supplied scratch class."],
                        "keep_visible": ["Connection operation and both endpoints."],
                    }
                ],
                "composition": {
                    "layout": "grid",
                    "columns": 1,
                    "panels": [
                        {
                            "acquisition_id": "connection-edit",
                            "row": 1,
                            "column": 1,
                            "column_span": 1,
                            "aspect_ratio": 1.5,
                        }
                    ],
                },
            },
        }
    ]
    simulation_root = tmp_path / "Simulation"
    request_path = (
        simulation_root / "cybsim" / "figures" / "campaigns" / "connection.json"
    )
    request_path.parent.mkdir(parents=True)
    request_path.write_text(json.dumps(payload), encoding="utf-8")
    context = production.create_production_context(
        request_path,
        pyx_root=Path(production.__file__).resolve().parents[2],
        cybsim_root=tmp_path / "CybSim",
        simulation_root=simulation_root,
    )
    sheet = production.capture_sheet_payload(context)
    assert sheet["ready_raw_count"] == 0
    assert sheet["blocked_raw_count"] == 1
    assert sheet["captures"][0]["status"] == "blocked_author_input"
    assert sheet["captures"][0]["unresolved_author_inputs"] == ["scratch_frame_class"]

    artifact = context.request["artifacts"][0]
    raw = context.book_root / production.derive_artifact_paths(context, artifact)[
        "raws"
    ]["connection-edit"]
    raw.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (1400, 900), "white").save(raw)
    audited = production.audit_production_campaign(context)
    record = audited["artifacts"][0]
    assert record["specification_ready"] is False
    assert record["missing_physical_input"] is False
    assert record["disposition"] == "MISSING_REQUIRED_INPUT"
    assert audited["campaign_summary"]["manual_specification_not_ready"] == 1


def test_multi_raw_dialogs_require_explicit_context_and_typed_owner(tmp_path: Path) -> None:
    payload = _production_payload()
    artifact = payload["artifacts"][0]
    artifact["capture"] = {
        "acquisitions": [
            {
                "id": "dialog",
                "targets": [{"role": "class", "path": "CybSim.Demo.Region"}],
                "view": "Parameter Dialog",
                "navigation": ["Open dialog."],
                "keep_visible": ["Configuration."],
            }
        ],
        "composition": {
            "layout": "grid",
            "columns": 1,
            "panels": [
                {
                    "acquisition_id": "dialog",
                    "row": 1,
                    "column": 1,
                    "column_span": 1,
                    "aspect_ratio": 1.5,
                }
            ],
        },
    }
    request = tmp_path / "request.json"
    request.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(production.FigureRequestError, match="classify every dialog"):
        production.load_figure_request(request)

    artifact["capture"]["acquisitions"][0]["dialog_context"] = "SPECIALIZED_INSTANCE_DIALOG"
    request.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(production.FigureRequestError, match="carrier_class and instance"):
        production.load_figure_request(request)


def test_temporary_unversioned_carrier_is_source_bound_and_approvable(
    tmp_path: Path,
) -> None:
    artifact = {
        "id": "temporary-dialog",
        "kind": "omedit_capture",
        "objective": "Preserve a dialog acquired through a non-retained temporary carrier.",
        "target": {
            "chapter": "latex/chapters/chapter_17.tex",
            "label": "fig:temporary-dialog",
        },
        "capture": {
            "acquisitions": [
                {
                    "id": "dialog",
                    "targets": [
                        {"role": "declaration_class", "path": "CybSim.Demo.Region"},
                        {"role": "instance", "path": "ves"},
                    ],
                    "view": "Parameter Dialog",
                    "dialog_context": "SPECIALIZED_INSTANCE_DIALOG",
                    "carrier_provenance": {
                        "kind": "TEMPORARY_UNVERSIONED_CARRIER",
                        "retained": False,
                        "instance_name": "ves",
                        "implementation_authority": "GENERIC_CLASS",
                        "qualification": "CARRIER_IDENTITY_CANNOT_BE_RECONSTRUCTED",
                    },
                    "navigation": ["Open the preserved temporary-instance dialog."],
                    "keep_visible": ["Generic class and instance name."],
                }
            ],
            "composition": {
                "layout": "grid",
                "columns": 1,
                "panels": [
                    {
                        "acquisition_id": "dialog",
                        "row": 1,
                        "column": 1,
                        "column_span": 1,
                        "aspect_ratio": 1.5,
                    }
                ],
                "grayscale_review": True,
                "verify_modelica_identities": True,
            },
        },
    }
    context = _write_typed_capture_context(
        tmp_path, artifact, raw_sizes={"dialog": (1800, 1200)}
    )
    manifest = production.build_production_campaign(context)
    record = manifest["artifacts"][0]
    identities = record["capture_provenance"]["modelica_identity_verification"]
    assert record["validation"] == "pass"
    assert len(identities) == 2
    temporary = next(item for item in identities if item["target_role"] == "instance")
    assert temporary["carrier_provenance"] == {
        "kind": "TEMPORARY_UNVERSIONED_CARRIER",
        "retained": False,
        "instance_name": "ves",
        "implementation_authority": "GENERIC_CLASS",
        "qualification": "CARRIER_IDENTITY_CANNOT_BE_RECONSTRUCTED",
    }
    assert temporary["implementation_authority_path"] == "CybSim.Demo.Region"
    assert temporary["source_sha256"] == production.sha256_file(
        context.cybsim_root / "Demo" / "package.mo"
    )
    _write_bound_review(context, manifest)
    approved = production.audit_production_campaign(context)
    approved_record = approved["artifacts"][0]
    assert approved_record["source_provenance_complete"] is True
    assert approved_record["review_binding_status"] == "matching"
    assert approved_record["disposition"] == "PRE10G_CURRENT_APPROVED"

    source = context.cybsim_root / "Demo" / "package.mo"
    source.write_text(source.read_text(encoding="utf-8") + "// changed\n", encoding="utf-8")
    changed = production.audit_production_campaign(context)["artifacts"][0]
    assert changed["review_binding_status"] == "mismatch"
    assert changed["disposition"] == "GENUINELY_STALE"


def test_temporary_carrier_contract_rejects_untyped_or_evasive_inputs(
    tmp_path: Path,
) -> None:
    payload = _production_payload()
    acquisition = {
        "id": "dialog",
        "targets": [
            {"role": "declaration_class", "path": "CybSim.Demo.Region"},
            {"role": "instance", "path": "ves"},
        ],
        "view": "Parameter Dialog",
        "dialog_context": "SPECIALIZED_INSTANCE_DIALOG",
        "navigation": ["Open dialog."],
        "keep_visible": ["Configuration."],
    }
    payload["artifacts"] = [
        {
            "id": "dialog",
            "kind": "omedit_capture",
            "objective": "Validate provenance failures.",
            "target": {
                "chapter": "latex/chapters/chapter_17.tex",
                "label": "fig:dialog",
            },
            "capture": {
                "acquisitions": [acquisition],
                "composition": {
                    "layout": "grid",
                    "columns": 1,
                    "panels": [
                        {
                            "acquisition_id": "dialog",
                            "row": 1,
                            "column": 1,
                            "column_span": 1,
                            "aspect_ratio": 1.5,
                        }
                    ],
                    "verify_modelica_identities": True,
                },
            },
        }
    ]
    request = tmp_path / "request.json"
    request.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(production.FigureRequestError, match="carrier_class and instance"):
        production.load_figure_request(request)

    acquisition["carrier_provenance"] = "temporary"
    request.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(production.FigureRequestError, match="must be an object"):
        production.load_figure_request(request)

    acquisition["carrier_provenance"] = {
        "kind": "TEMPORARY_UNVERSIONED_CARRIER",
        "retained": False,
        "instance_name": "ves",
        "implementation_authority": "GENERIC_CLASS",
        "qualification": "CARRIER_IDENTITY_CANNOT_BE_RECONSTRUCTED",
    }
    acquisition["targets"] = [{"role": "instance", "path": "ves"}]
    request.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(production.FigureRequestError, match="declaration_class"):
        production.load_figure_request(request)

    acquisition["targets"] = [
        {"role": "declaration_class", "path": "CybSim.Demo.Region"},
        {"role": "instance", "path": "ves"},
    ]
    acquisition["carrier_provenance"]["retained"] = True
    request.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(production.FigureRequestError, match="retained must be false"):
        production.load_figure_request(request)

    acquisition["carrier_provenance"]["retained"] = False
    payload["artifacts"][0]["capture"]["composition"][
        "verify_modelica_identities"
    ] = False
    request.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(production.FigureRequestError, match="must be true"):
        production.load_figure_request(request)

    payload["artifacts"][0]["capture"]["composition"][
        "verify_modelica_identities"
    ] = True
    acquisition["targets"].insert(
        1, {"role": "carrier_class", "path": "CybSim.Does.Not.Exist"}
    )
    request.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(production.FigureRequestError, match="must not declare carrier_class"):
        production.load_figure_request(request)


def test_versioned_carrier_still_requires_exact_live_identity(tmp_path: Path) -> None:
    artifact = {
        "id": "versioned-dialog",
        "kind": "omedit_capture",
        "objective": "Verify an ordinary versioned carrier.",
        "target": {
            "chapter": "latex/chapters/chapter_17.tex",
            "label": "fig:versioned-dialog",
        },
        "capture": {
            "acquisitions": [
                {
                    "id": "dialog",
                    "targets": [
                        {"role": "declaration_class", "path": "CybSim.Demo.Region"},
                        {"role": "carrier_class", "path": "CybSim.Demo.Carrier"},
                        {"role": "instance", "path": "region"},
                    ],
                    "view": "Parameter Dialog",
                    "dialog_context": "SPECIALIZED_INSTANCE_DIALOG",
                    "carrier_provenance": {
                        "kind": "VERSIONED_MODELICA_CARRIER",
                        "retained": True,
                    },
                    "navigation": ["Open Carrier.region."],
                    "keep_visible": ["Effective instance."],
                }
            ],
            "composition": {
                "layout": "grid",
                "columns": 1,
                "panels": [
                    {
                        "acquisition_id": "dialog",
                        "row": 1,
                        "column": 1,
                        "column_span": 1,
                        "aspect_ratio": 1.5,
                    }
                ],
                "verify_modelica_identities": True,
            },
        },
    }
    context = _write_typed_capture_context(
        tmp_path, artifact, raw_sizes={"dialog": (1800, 1200)}
    )
    assert production.build_production_campaign(context)["artifacts"][0][
        "validation"
    ] == "pass"

    payload = json.loads(context.request_path.read_text(encoding="utf-8"))
    targets = payload["artifacts"][0]["capture"]["acquisitions"][0]["targets"]
    next(item for item in targets if item["role"] == "carrier_class")["path"] = (
        "CybSim.Does.Not.Exist"
    )
    context.request_path.write_text(json.dumps(payload), encoding="utf-8")
    invalid_context = production.create_production_context(
        context.request_path,
        pyx_root=context.pyx_root,
        cybsim_root=context.cybsim_root,
        simulation_root=context.simulation_root,
    )
    with pytest.raises(production.FigureRequestError, match="Could not resolve live CybSim source"):
        production.build_production_campaign(invalid_context)


def test_production_build_preserves_raw_and_is_deterministic(tmp_path: Path) -> None:
    context, data = _write_production_fixture(tmp_path)
    raw_paths = {
        item["id"]: context.book_root / production.derive_artifact_paths(context, item)["raw"]
        for item in context.request["artifacts"]
        if item["kind"] == "omedit_capture"
    }
    raw_hashes = {key: production.sha256_file(value) for key, value in raw_paths.items()}
    first = production.build_production_campaign(
        context,
        plot_data={"demo-dynamics": data},
        runtime_provenance={"openmodelica_version": "OM 1", "omedit_version": "OMEdit 1"},
    )
    assert first["states"] == {
        "freshness": "current",
        "validation": "pass",
        "review": "author_review_required",
    }
    assert {key: production.sha256_file(value) for key, value in raw_paths.items()} == raw_hashes
    manual = next(item for item in first["artifacts"] if item["artifact_id"] == "region-icon")
    assert manual["capture_provenance"]["capture_method"] == "author_assisted_manual_omedit"
    assert manual["capture_provenance"]["publication_derivative"]["transformation"] == {
        "type": "exact_byte_copy",
        "upscaled": False,
    }
    assert manual["layout"]["layout_profile"] == "single_icon"
    plot = next(item for item in first["artifacts"] if item["artifact_id"] == "demo-dynamics")
    first_hashes = {item["role"]: item["sha256"] for item in plot["outputs"]}
    normalized_path = context.book_root / plot["paths"]["normalized_data"]
    rows = list(csv.DictReader(normalized_path.open(encoding="utf-8")))
    assert np.all(np.diff([float(row["time"]) for row in rows]) > 0)

    second = production.build_production_campaign(
        context, plot_data={"demo-dynamics": data}
    )
    second_plot = next(
        item for item in second["artifacts"] if item["artifact_id"] == "demo-dynamics"
    )
    assert {item["role"]: item["sha256"] for item in second_plot["outputs"]} == first_hashes

    scoped = production.build_production_campaign(
        context, artifact_ids=["region-icon"]
    )
    assert scoped["scoped_build_artifacts"] == ["region-icon"]
    scoped_plot = next(
        item for item in scoped["artifacts"] if item["artifact_id"] == "demo-dynamics"
    )
    assert {item["role"]: item["sha256"] for item in scoped_plot["outputs"]} == first_hashes

    context.manifest_path.unlink()
    partial = production.build_production_campaign(
        context, artifact_ids=["region-icon"]
    )
    assert [item["artifact_id"] for item in partial["artifacts"]] == ["region-icon"]
    verified_partial = production.verify_production_campaign(
        context, update_manifest=False
    )
    assert [item["artifact_id"] for item in verified_partial["artifacts"]] == [
        "region-icon",
        "base-source-context",
        "demo-dynamics",
    ]
    partial_by_id = {
        item["artifact_id"]: item for item in verified_partial["artifacts"]
    }
    assert partial_by_id["region-icon"]["disposition"] == "AUTHOR_REVIEW_REQUIRED"
    assert partial_by_id["base-source-context"]["disposition"] == "MISSING_REQUIRED_OUTPUT"
    assert partial_by_id["demo-dynamics"]["disposition"] == "MISSING_REQUIRED_OUTPUT"
    assert verified_partial["campaign_verdict"] == "fail"
    assert verified_partial["campaign_summary"]["total_requests"] == 3


@pytest.mark.parametrize("panel_count", [3, 4, 6])
def test_multi_panel_renderer_uses_a_deterministic_compact_6x9_grid(
    tmp_path: Path, panel_count: int
) -> None:
    context, _ = _write_production_fixture(tmp_path)
    artifact = json.loads(
        json.dumps(
            next(
                item
                for item in context.request["artifacts"]
                if item["kind"] == "scientific_plot"
            )
        )
    )
    artifact["plot"]["layout"] = "multi_panel"
    artifact["series"] = [
        {
            "id": f"series-{index}",
            "result": f"result[{index}]",
            "label": f"Series {index}",
            "display_unit": "1",
            "axis": "left",
            "panel": index,
            "scale": "linear",
            "limits": None,
        }
        for index in range(1, panel_count + 1)
    ]
    data = production.normalize_plot_data(
        [0.0, 1.0, 2.0],
        {
            f"series-{index}": [0.0, float(index), float(index) / 2.0]
            for index in range(1, panel_count + 1)
        },
    )
    pdf_path = tmp_path / "multi-panel.pdf"
    png_path = tmp_path / "multi-panel.png"
    production.render_scientific_plot(
        data, artifact, pdf_path=pdf_path, png_path=png_path
    )
    first_hashes = (
        production.sha256_file(pdf_path),
        production.sha256_file(png_path),
    )
    width, height = Image.open(png_path).size
    assert width == 1800
    assert height == round(max(3.2, 2.35 * math.ceil(panel_count / 2)) * 300)
    assert height <= 2700

    production.render_scientific_plot(
        data, artifact, pdf_path=pdf_path, png_path=png_path
    )
    assert (
        production.sha256_file(pdf_path),
        production.sha256_file(png_path),
    ) == first_hashes


@pytest.mark.parametrize(
    ("dependency_kind", "affected_id"),
    [
        ("manual_raw", "base-source-context"),
        ("cybsim_source", "demo-dynamics"),
        ("normalized_data", "demo-dynamics"),
    ],
)
def test_scoped_build_keeps_unselected_dependency_stale_until_rebuilt(
    tmp_path: Path,
    dependency_kind: str,
    affected_id: str,
) -> None:
    context, data = _write_production_fixture(tmp_path)
    initial = production.build_production_campaign(
        context,
        plot_data={"demo-dynamics": data},
    )
    initial_by_id = {item["artifact_id"]: item for item in initial["artifacts"]}
    assert all("dependency_fingerprint" in item for item in initial_by_id.values())

    if dependency_kind == "manual_raw":
        artifact = next(
            item
            for item in context.request["artifacts"]
            if item["id"] == affected_id
        )
        raw_path = context.book_root / production.derive_artifact_paths(
            context, artifact
        )["raw"]
        Image.new("RGB", (1800, 900), "black").save(raw_path)
    elif dependency_kind == "cybsim_source":
        source_path = context.cybsim_root / "Demo" / "package.mo"
        source_path.write_text(
            source_path.read_text(encoding="utf-8") + "// changed\n",
            encoding="utf-8",
        )
    else:
        plot_record = initial_by_id[affected_id]
        normalized_path = context.book_root / plot_record["paths"]["normalized_data"]
        normalized_path.write_text(
            normalized_path.read_text(encoding="utf-8") + "\n",
            encoding="utf-8",
        )

    scoped = production.build_production_campaign(
        context,
        artifact_ids=["region-icon"],
    )
    scoped_by_id = {item["artifact_id"]: item for item in scoped["artifacts"]}
    assert scoped["scoped_build_artifacts"] == ["region-icon"]
    assert scoped["states"]["freshness"] == "stale"
    assert scoped_by_id[affected_id]["freshness"] == "stale"
    assert (
        scoped_by_id[affected_id]["dependency_fingerprint"]
        == initial_by_id[affected_id]["dependency_fingerprint"]
    )

    audited = production.audit_production_campaign(context)
    audited_by_id = {item["artifact_id"]: item for item in audited["artifacts"]}
    assert audited_by_id["region-icon"]["freshness"] == "current"
    assert audited_by_id[affected_id]["freshness"] == "stale"
    assert audited_by_id[affected_id]["dependency_changed"] is True

    production.verify_production_campaign(context, update_manifest=True)
    still_stale = production.audit_production_campaign(context)
    assert next(
        item for item in still_stale["artifacts"] if item["artifact_id"] == affected_id
    )["freshness"] == "stale"

    build_args = (
        {"plot_data": {"demo-dynamics": data}}
        if affected_id == "demo-dynamics"
        else {}
    )
    production.build_production_campaign(
        context,
        artifact_ids=[affected_id],
        **build_args,
    )
    restored = production.audit_production_campaign(context)
    restored_by_id = {item["artifact_id"]: item for item in restored["artifacts"]}
    assert restored_by_id[affected_id]["freshness"] == "current"
    assert restored_by_id["region-icon"]["freshness"] == "current"


def test_scoped_build_preserves_legacy_campaign_dependency_fallback(
    tmp_path: Path,
) -> None:
    context, data = _write_production_fixture(tmp_path)
    legacy_manifest = production.build_production_campaign(
        context,
        plot_data={"demo-dynamics": data},
    )
    for item in legacy_manifest["artifacts"]:
        item.pop("dependency_record")
        item.pop("dependency_fingerprint")
    context.manifest_path.write_text(
        json.dumps(legacy_manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    artifact = next(
        item
        for item in context.request["artifacts"]
        if item["id"] == "base-source-context"
    )
    raw_path = context.book_root / production.derive_artifact_paths(
        context, artifact
    )["raw"]
    Image.new("RGB", (1800, 900), "black").save(raw_path)

    production.build_production_campaign(
        context,
        artifact_ids=["region-icon"],
    )
    audited = production.audit_production_campaign(context)
    audited_by_id = {item["artifact_id"]: item for item in audited["artifacts"]}
    assert audited_by_id["region-icon"]["freshness"] == "current"
    assert audited_by_id["region-icon"]["dependency_scope"] == "artifact"
    assert audited_by_id["base-source-context"]["freshness"] == "stale"
    assert (
        audited_by_id["base-source-context"]["dependency_scope"]
        == "legacy_campaign_fallback"
    )


def test_request_complete_audit_reports_manifest_absent_manual_and_missing_raw(
    tmp_path: Path,
) -> None:
    context, _ = _write_production_fixture(tmp_path)
    artifact = next(
        item for item in context.request["artifacts"] if item["id"] == "region-icon"
    )
    raw = context.book_root / production.derive_artifact_paths(context, artifact)["raw"]
    raw.unlink()

    sheet = production.capture_sheet_payload(context)
    capture = next(
        item for item in sheet["captures"] if item["artifact_id"] == "region-icon"
    )
    assert capture["specification_ready"] is True
    assert capture["raw_present"] is False
    assert capture["raw_hash_valid"] is False
    assert capture["generation_ready"] is False
    assert sheet["raw_acquisition_count"] == 2
    assert sheet["raw_present_count"] == 1

    audited = production.audit_production_campaign(context)
    by_id = {item["artifact_id"]: item for item in audited["artifacts"]}
    assert list(by_id) == ["region-icon", "base-source-context", "demo-dynamics"]
    assert by_id["region-icon"]["disposition"] == "MISSING_REQUIRED_INPUT"
    assert by_id["base-source-context"]["disposition"] == "MISSING_REQUIRED_OUTPUT"
    assert audited["campaign_summary"]["raws_required"] == 2
    assert audited["campaign_summary"]["raws_present"] == 1
    assert audited["campaign_summary"]["raws_hash_valid"] == 1
    assert audited["campaign_summary"]["raws_evidence_bound"] == 0
    assert audited["campaign_verdict"] == "fail"
    assert cli._status_code(audited) == 2
    report = production.production_markdown_report(audited, context)
    assert all(artifact_id in report for artifact_id in by_id)
    assert "Campaign verdict: `fail`" in report

    verified = production.verify_production_campaign(context, update_manifest=False)
    assert len(verified["artifacts"]) == 3
    assert verified["campaign_verdict"] == "fail"


def test_capture_sheet_reports_present_but_corrupt_raw_without_aborting(
    tmp_path: Path,
) -> None:
    context, _ = _write_production_fixture(tmp_path)
    artifact = next(
        item for item in context.request["artifacts"] if item["id"] == "region-icon"
    )
    raw = context.book_root / production.derive_artifact_paths(context, artifact)["raw"]
    raw.write_bytes(b"present but not a PNG")

    sheet = production.capture_sheet_payload(context)
    capture = next(
        item for item in sheet["captures"] if item["artifact_id"] == "region-icon"
    )
    assert capture["specification_ready"] is True
    assert capture["raw_present"] is True
    assert capture["raw_hash_computed"] is True
    assert capture["raw_integrity_valid"] is False
    assert capture["raw_hash_valid"] is False
    assert capture["generation_ready"] is False
    assert capture["observed_raw"]["readable_png"] is False
    assert any("INVALID_RAW_IMAGE" in item for item in capture["warnings"])
    assert sheet["legacy_field_semantics"]["status"].startswith("deprecated_")


def test_deferred_scientific_readiness_and_expected_future_output(tmp_path: Path) -> None:
    context, _ = _write_production_fixture(tmp_path)
    payload = json.loads(context.request_path.read_text(encoding="utf-8"))
    scientific = next(item for item in payload["artifacts"] if item["id"] == "demo-dynamics")
    scientific["execution"] = _deferred_execution()
    context.request_path.write_text(json.dumps(payload), encoding="utf-8")
    ready_context = production.create_production_context(
        context.request_path,
        pyx_root=context.pyx_root,
        cybsim_root=context.cybsim_root,
        simulation_root=context.simulation_root,
    )
    ready = production.audit_production_campaign(ready_context)
    ready_plot = next(
        item for item in ready["artifacts"] if item["artifact_id"] == "demo-dynamics"
    )
    assert ready_plot["disposition"] == "PHASE10G_EXECUTION_READY"
    assert ready_plot["freshness"] == "missing"
    assert ready_plot["validation"] == "not_run"

    ready_context.review_evidence_path.parent.mkdir(parents=True, exist_ok=True)
    ready_context.review_evidence_path.write_text(
        json.dumps(
            {
                "schema_version": production.REVIEW_SCHEMA_VERSION,
                "campaign_id": ready_context.campaign_id,
                "decisions": [
                    {"artifact_id": "demo-dynamics", "state": "rejected"}
                ],
            }
        ),
        encoding="utf-8",
    )
    rejected = production.audit_production_campaign(ready_context)
    rejected_plot = next(
        item for item in rejected["artifacts"] if item["artifact_id"] == "demo-dynamics"
    )
    assert rejected_plot["disposition"] == "INVALID"
    ready_context.review_evidence_path.unlink()

    scientific["execution"] = _deferred_execution()
    scientific["execution"]["simulation_authority"] = {
        "kind": "explicit_runtime_contract"
    }
    context.request_path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(production.FigureRequestError, match="simulation_authority.contract"):
        production.load_figure_request(context.request_path)

    scientific["execution"] = _deferred_execution()
    scientific["execution"]["simulation_authority"] = {
        "kind": "explicit_runtime_contract",
        "contract": "Use the versioned runtime contract attached to this request.",
    }
    context.request_path.write_text(json.dumps(payload), encoding="utf-8")
    explicit_context = production.create_production_context(
        context.request_path,
        pyx_root=context.pyx_root,
        cybsim_root=context.cybsim_root,
        simulation_root=context.simulation_root,
    )
    explicit_plot = next(
        item
        for item in production.audit_production_campaign(explicit_context)["artifacts"]
        if item["artifact_id"] == "demo-dynamics"
    )
    assert explicit_plot["disposition"] == "PHASE10G_EXECUTION_READY"

    scientific["execution"] = _deferred_execution(unresolved=["Choose comparison cohort"])
    context.request_path.write_text(json.dumps(payload), encoding="utf-8")
    unresolved_context = production.create_production_context(
        context.request_path,
        pyx_root=context.pyx_root,
        cybsim_root=context.cybsim_root,
        simulation_root=context.simulation_root,
    )
    unresolved = production.audit_production_campaign(unresolved_context)
    unresolved_plot = next(
        item for item in unresolved["artifacts"] if item["artifact_id"] == "demo-dynamics"
    )
    assert unresolved_plot["disposition"] == "INVALID"
    assert "unresolved_author_decisions" in unresolved_plot["scientific_execution"]["reasons"]

    scientific["execution"] = _deferred_execution(phase="phase11")
    context.request_path.write_text(json.dumps(payload), encoding="utf-8")
    future_context = production.create_production_context(
        context.request_path,
        pyx_root=context.pyx_root,
        cybsim_root=context.cybsim_root,
        simulation_root=context.simulation_root,
    )
    future = production.audit_production_campaign(future_context)
    future_plot = next(
        item for item in future["artifacts"] if item["artifact_id"] == "demo-dynamics"
    )
    assert future_plot["disposition"] == "EXPECTED_FUTURE_OUTPUT"

    scientific["source"]["model_class"] = "CybSim.Does.Not.Exist"
    scientific["execution"] = _deferred_execution()
    context.request_path.write_text(json.dumps(payload), encoding="utf-8")
    unresolved_model_context = production.create_production_context(
        context.request_path,
        pyx_root=context.pyx_root,
        cybsim_root=context.cybsim_root,
        simulation_root=context.simulation_root,
    )
    unresolved_model = next(
        item
        for item in production.audit_production_campaign(unresolved_model_context)[
            "artifacts"
        ]
        if item["artifact_id"] == "demo-dynamics"
    )
    assert unresolved_model["disposition"] == "INVALID"
    assert "unresolved_model_class" in unresolved_model["scientific_execution"]["reasons"]

    scientific["source"]["model_class"] = "CybSim.Demo.Model"
    scientific["source"]["source_paths"] = []
    scientific["execution"] = _deferred_execution()
    scientific["execution"]["runtime_source"] = {
        "kind": "validated_normalized_data",
        "authority": "versioned-study-dataset-v1",
    }
    context.request_path.write_text(json.dumps(payload), encoding="utf-8")
    data_context = production.create_production_context(
        context.request_path,
        pyx_root=context.pyx_root,
        cybsim_root=context.cybsim_root,
        simulation_root=context.simulation_root,
    )
    data_audit = production.audit_production_campaign(data_context)
    data_plot = next(
        item for item in data_audit["artifacts"] if item["artifact_id"] == "demo-dynamics"
    )
    assert data_plot["disposition"] == "PHASE10G_EXECUTION_READY"
    assert data_plot["source_provenance_complete"] is True
    assert data_plot["dependency_errors"] == []


def test_deferred_scientific_with_unbound_prior_manifest_remains_invalid(
    tmp_path: Path,
) -> None:
    context, data = _write_production_fixture(tmp_path)
    production.build_production_campaign(context, plot_data={"demo-dynamics": data})
    payload = json.loads(context.request_path.read_text(encoding="utf-8"))
    scientific = next(item for item in payload["artifacts"] if item["id"] == "demo-dynamics")
    scientific["execution"] = _deferred_execution()
    context.request_path.write_text(json.dumps(payload), encoding="utf-8")
    deferred_context = production.create_production_context(
        context.request_path,
        pyx_root=context.pyx_root,
        cybsim_root=context.cybsim_root,
        simulation_root=context.simulation_root,
    )
    audited = production.audit_production_campaign(deferred_context)
    plot = next(
        item for item in audited["artifacts"] if item["artifact_id"] == "demo-dynamics"
    )
    assert plot["disposition"] == "INVALID"
    assert plot["freshness"] == "stale"
    assert plot["validation"] == "invalid"
    assert plot["review"] == "author_review_required"
    assert plot["unexpected_future_evidence"] is True
    assert plot["execution_state"] == "INVALID_EXECUTION_EVIDENCE"
    assert {item["code"] for item in plot["execution_evidence_errors"]} == {
        "missing_active_execution_phase",
        "missing_execution_evidence",
    }
    assert audited["campaign_verdict"] == "fail"
    assert any(
        item["code"] == "unexpected_deferred_manifest_evidence"
        for item in audited["manifest_diagnostics"]
    )
    verified = production.verify_production_campaign(
        deferred_context, update_manifest=False
    )
    assert verified["campaign_verdict"] == "fail"
    assert any(
        item["code"] == "unexpected_deferred_manifest_evidence"
        for item in verified["manifest_diagnostics"]
    )


def test_authorized_phase10g_execution_is_progressive_and_preserves_manual_approvals(
    tmp_path: Path,
) -> None:
    context, data = _phase10g_fixture_with_approved_manuals(tmp_path)
    request_before = context.request_path.read_bytes()
    scientific_ids = [
        item["id"]
        for item in context.request["artifacts"]
        if item["kind"] == "scientific_plot"
    ]

    pre10g = production.audit_production_campaign(context)
    assert pre10g["campaign_verdict"] == "pass"
    assert pre10g["campaign_summary"]["manual_current_approved"] == 2
    assert pre10g["campaign_summary"]["phase10g_execution_ready"] == 4
    assert set(pre10g["campaign_summary"]["dispositions"]) == {
        "PRE10G_CURRENT_APPROVED",
        "PHASE10G_EXECUTION_READY",
        "PHASE10G_EXECUTED_AND_VALIDATED",
        "PHASE10G_CURRENT_APPROVED",
        "GENUINELY_STALE",
        "EXPECTED_FUTURE_OUTPUT",
        "MISSING_REQUIRED_INPUT",
        "MISSING_REQUIRED_OUTPUT",
        "AUTHOR_REVIEW_REQUIRED",
        "INVALID",
    }
    assert "book_native_requests" not in pre10g["campaign_summary"]
    assert all(
        "generic_phase_contract" not in item
        and "roadmap_phase" not in item
        and "phase_evidence_errors" not in item
        for item in pre10g["artifacts"]
    )

    first = production.build_production_campaign(
        context,
        plot_data={scientific_ids[0]: data},
        artifact_ids=[scientific_ids[0]],
        execution_phase="phase10g",
        runtime_provenance={"backend": "synthetic-test-fixture"},
    )
    assert context.request_path.read_bytes() == request_before
    assert all(
        "production_provenance" not in item for item in first["artifacts"]
    )
    assert all(
        item["review"] == "approved"
        and item["review_binding_status"] == "matching"
        for item in first["artifacts"]
        if item["kind"] == "omedit_capture"
    )
    first_record = next(
        item for item in first["artifacts"] if item["artifact_id"] == scientific_ids[0]
    )
    assert first_record["execution_evidence"]["authorized_phase"] == "phase10g"
    assert first_record["execution_evidence"]["request_fingerprint"]
    evidence_schema = json.loads(
        (
            context.pyx_root
            / "doc"
            / "schemas"
            / "cybsim_book_figure_execution_evidence_v1.schema.json"
        ).read_text(encoding="utf-8")
    )
    Draft202012Validator(evidence_schema).validate(
        first_record["execution_evidence"]
    )

    first_audit = production.audit_production_campaign(
        context, execution_phase="phase10g"
    )
    first_by_id = {item["artifact_id"]: item for item in first_audit["artifacts"]}
    assert all(
        first_by_id[item_id]["disposition"] == "PRE10G_CURRENT_APPROVED"
        for item_id in {"region-icon", "base-source-context"}
    )
    assert (
        first_by_id[scientific_ids[0]]["disposition"]
        == "PHASE10G_EXECUTED_AND_VALIDATED"
    )
    assert first_by_id[scientific_ids[0]]["execution_state"] == "EXECUTED_AND_VALIDATED"
    assert all(
        first_by_id[item_id]["disposition"] == "PHASE10G_EXECUTION_READY"
        for item_id in scientific_ids[1:]
    )
    assert first_audit["campaign_verdict"] == "fail"
    assert first_audit["phase_outcome"]["verdict"] == "in_progress"
    assert first_audit["phase_outcome"]["scientific_executed_and_validated"] == 1
    assert first_audit["phase_outcome"]["scientific_execution_ready"] == 3
    assert cli._status_code(first_audit) == 2
    assert (
        cli.main(
            [
                *_production_cli_args(context, "audit"),
                "--execution-phase",
                "phase10g",
            ]
        )
        == 2
    )

    production.build_production_campaign(
        context,
        plot_data={scientific_ids[1]: data},
        artifact_ids=[scientific_ids[1]],
        execution_phase="phase10g",
    )
    second_audit = production.audit_production_campaign(
        context, execution_phase="phase10g"
    )
    second_by_id = {item["artifact_id"]: item for item in second_audit["artifacts"]}
    assert second_by_id[scientific_ids[0]]["execution_state"] == "EXECUTED_AND_VALIDATED"
    assert second_by_id[scientific_ids[0]]["freshness"] == "current"
    assert second_audit["phase_outcome"]["scientific_executed_and_validated"] == 2

    final_manifest = production.build_production_campaign(
        context,
        plot_data={item_id: data for item_id in scientific_ids[2:]},
        artifact_ids=scientific_ids[2:],
        execution_phase="phase10g",
    )
    final_audit = production.verify_production_campaign(
        context,
        execution_phase="phase10g",
        update_manifest=False,
    )
    assert final_audit["phase_outcome"] == {
        "phase": "phase10g",
        "verdict": "pass",
        "state": "IMPLEMENTATION_AND_VALIDATION_COMPLETE",
        "review_gate": "AWAITING_AUTHOR_REVIEW",
        "scientific_total": 4,
        "scientific_execution_ready": 0,
        "scientific_executed_and_validated": 4,
        "scientific_author_approved": 0,
        "manual_current_approved": 2,
    }
    assert final_audit["campaign_verdict"] == "fail"
    assert "DONE" not in json.dumps(final_audit)
    assert cli._status_code(final_audit) == 0
    assert (
        cli.main(
            [
                *_production_cli_args(context, "audit"),
                "--execution-phase",
                "phase10g",
            ]
        )
        == 0
    )
    report = production.production_markdown_report(final_audit, context)
    assert "Phase state: `IMPLEMENTATION_AND_VALIDATION_COMPLETE`" in report
    assert "Review gate: `AWAITING_AUTHOR_REVIEW`" in report
    written_report = production.write_production_report(
        context,
        json_path=tmp_path / "phase10g-summary.json",
        markdown_path=tmp_path / "phase10g-summary.md",
        update_manifest=False,
        execution_phase="phase10g",
    )
    assert written_report["phase_outcome"]["review_gate"] == "AWAITING_AUTHOR_REVIEW"

    _write_bound_review(context, final_manifest)
    approved = production.audit_production_campaign(
        context, execution_phase="phase10g"
    )
    assert (
        approved["phase_outcome"]["state"]
        == "IMPLEMENTATION_AND_VALIDATION_COMPLETE"
    )
    assert approved["phase_outcome"]["review_gate"] == "AUTHOR_APPROVAL_RECORDED"
    assert approved["phase_outcome"]["scientific_author_approved"] == 4
    assert "DONE" not in json.dumps(approved)
    assert all(
        item["disposition"] == "PHASE10G_CURRENT_APPROVED"
        for item in approved["artifacts"]
        if item["kind"] == "scientific_plot"
    )
    assert context.request_path.read_bytes() == request_before


def test_deferred_build_requires_the_request_authorized_phase(tmp_path: Path) -> None:
    context, data = _write_phase10g_fixture(tmp_path)
    artifact = next(
        item for item in context.request["artifacts"] if item["kind"] == "scientific_plot"
    )
    with pytest.raises(production.FigureRequestError, match="explicit execution phase"):
        production.build_production_campaign(
            context,
            plot_data={artifact["id"]: data},
            artifact_ids=[artifact["id"]],
        )
    with pytest.raises(production.FigureRequestError, match="authorizes 'phase10g'"):
        production.build_production_campaign(
            context,
            plot_data={artifact["id"]: data},
            artifact_ids=[artifact["id"]],
            execution_phase="phase11",
        )
    paths = production.derive_artifact_paths(context, artifact)
    assert all(
        not (context.book_root / paths[key]).exists()
        for key in ("publication", "review", "normalized_data")
        )


def test_generic_manual_only_phase_is_progressive_and_review_gated(
    tmp_path: Path,
) -> None:
    context, _ = _write_generic_phase_fixture(tmp_path)
    payload = json.loads(context.request_path.read_text(encoding="utf-8"))
    payload["phase_order"] = ["campaign-p", "campaign-m"]
    payload["artifacts"] = [
        item for item in payload["artifacts"] if item["kind"] == "omedit_capture"
    ]
    context.request_path.write_text(json.dumps(payload), encoding="utf-8")
    context = production.create_production_context(
        context.request_path,
        pyx_root=context.pyx_root,
        cybsim_root=context.cybsim_root,
        simulation_root=context.simulation_root,
    )

    preparation = production.audit_production_campaign(
        context, execution_phase="campaign-p"
    )
    assert preparation["phase_outcome"] == {
        "phase": "campaign-p",
        "verdict": "pass",
        "state": "CONTRACTS_PREPARED_AND_FROZEN",
        "review_gate": "AWAITING_AUTHOR_REVIEW",
        "active_total": 0,
        "active_ready": 0,
        "active_executed_or_produced_and_validated": 0,
        "active_current_approved": 0,
        "prior_total": 0,
        "prior_current_approved": 0,
        "future_total": 2,
        "future_declared_or_proposed": 2,
        "active_lane_counts": {"manual": 0, "scientific": 0, "book_native": 0},
    }

    manual_ids = [item["id"] for item in context.request["artifacts"]]
    missing_artifact = context.request["artifacts"][1]
    missing_raw = (
        context.book_root
        / production.derive_artifact_paths(context, missing_artifact)["raw"]
    )
    missing_raw.unlink()
    ready = production.audit_production_campaign(
        context, execution_phase="campaign-m"
    )
    assert {
        item["disposition"] for item in ready["artifacts"]
    } == {"READY_FOR_AUTHORIZED_PHASE"}
    ready_by_id = {item["artifact_id"]: item for item in ready["artifacts"]}
    assert ready_by_id[manual_ids[1]]["raws"][0]["exists"] is False
    assert ready["phase_outcome"]["verdict"] == "in_progress"
    Image.new("RGB", (1800, 900), "white").save(missing_raw)

    partial_manifest = production.build_production_campaign(
        context,
        artifact_ids=[manual_ids[0]],
        execution_phase="campaign-m",
    )
    partial = production.audit_production_campaign(
        context, execution_phase="campaign-m"
    )
    partial_by_id = {item["artifact_id"]: item for item in partial["artifacts"]}
    assert (
        partial_by_id[manual_ids[0]]["disposition"]
        == "EXECUTED_OR_PRODUCED_AND_VALIDATED"
    )
    assert (
        partial_by_id[manual_ids[1]]["disposition"]
        == "READY_FOR_AUTHORIZED_PHASE"
    )
    assert partial["phase_outcome"]["verdict"] == "in_progress"
    assert len(partial_manifest["artifacts"]) == 1

    manifest = production.build_production_campaign(
        context,
        artifact_ids=[manual_ids[1]],
        execution_phase="campaign-m",
    )
    completed = production.audit_production_campaign(
        context, execution_phase="campaign-m"
    )
    assert completed["phase_outcome"]["verdict"] == "pass"
    assert completed["phase_outcome"]["review_gate"] == "AWAITING_AUTHOR_REVIEW"
    _write_bound_review(context, manifest)
    approved = production.audit_production_campaign(
        context, execution_phase="campaign-m"
    )
    assert {
        item["disposition"] for item in approved["artifacts"]
    } == {"CURRENT_APPROVED"}
    assert approved["phase_outcome"]["review_gate"] == "AUTHOR_APPROVAL_RECORDED"


def test_generic_scientific_only_phase_rejects_wrong_or_malformed_evidence(
    tmp_path: Path,
) -> None:
    context, data = _write_generic_phase_fixture(tmp_path)
    payload = json.loads(context.request_path.read_text(encoding="utf-8"))
    payload["phase_order"] = ["campaign-p", "campaign-s"]
    payload["artifacts"] = [
        item for item in payload["artifacts"] if item["kind"] == "scientific_plot"
    ]
    context.request_path.write_text(json.dumps(payload), encoding="utf-8")
    context = production.create_production_context(
        context.request_path,
        pyx_root=context.pyx_root,
        cybsim_root=context.cybsim_root,
        simulation_root=context.simulation_root,
    )
    artifact_id = context.request["artifacts"][0]["id"]
    ready = production.audit_production_campaign(
        context, execution_phase="campaign-s"
    )
    assert ready["artifacts"][0]["disposition"] == "READY_FOR_AUTHORIZED_PHASE"
    with pytest.raises(production.FigureRequestError, match="authorizes 'campaign-s'"):
        production.build_production_campaign(
            context,
            plot_data={artifact_id: data},
            execution_phase="campaign-p",
        )

    manifest = production.build_production_campaign(
        context,
        plot_data={artifact_id: data},
        execution_phase="campaign-s",
    )
    executed = production.audit_production_campaign(
        context, execution_phase="campaign-s"
    )
    assert (
        executed["artifacts"][0]["disposition"]
        == "EXECUTED_OR_PRODUCED_AND_VALIDATED"
    )
    assert executed["phase_outcome"]["verdict"] == "pass"
    assert executed["phase_outcome"]["review_gate"] == "AWAITING_AUTHOR_REVIEW"

    malformed = json.loads(context.manifest_path.read_text(encoding="utf-8"))
    del malformed["artifacts"][0]["production_phase"]
    context.manifest_path.write_text(json.dumps(malformed), encoding="utf-8")
    invalid = production.audit_production_campaign(
        context, execution_phase="campaign-s"
    )
    assert invalid["artifacts"][0]["disposition"] == "INVALID"
    assert invalid["phase_outcome"]["verdict"] == "fail"
    context.manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    early = production.audit_production_campaign(
        context, execution_phase="campaign-p"
    )
    assert early["artifacts"][0]["disposition"] == "INVALID"
    assert early["phase_outcome"]["verdict"] == "fail"

    _write_bound_review(context, manifest)
    approved = production.verify_production_campaign(
        context,
        execution_phase="campaign-s",
        update_manifest=False,
    )
    assert approved["artifacts"][0]["disposition"] == "CURRENT_APPROVED"
    assert approved["phase_outcome"]["review_gate"] == "AUTHOR_APPROVAL_RECORDED"
    mismatched_review = json.loads(
        context.review_evidence_path.read_text(encoding="utf-8")
    )
    mismatched_review["decisions"][0]["binding"]["publication_sha256"] = "0" * 64
    context.review_evidence_path.write_text(
        json.dumps(mismatched_review), encoding="utf-8"
    )
    mismatch = production.audit_production_campaign(
        context, execution_phase="campaign-s"
    )
    assert mismatch["artifacts"][0]["review_binding_status"] == "mismatch"
    assert mismatch["artifacts"][0]["review"] == "author_review_required"
    assert (
        mismatch["artifacts"][0]["disposition"]
        == "EXECUTED_OR_PRODUCED_AND_VALIDATED"
    )
    _write_bound_review(context, manifest)
    report = production.write_production_report(
        context,
        json_path=tmp_path / "generic-scientific.json",
        markdown_path=tmp_path / "generic-scientific.md",
        execution_phase="campaign-s",
        update_manifest=False,
    )
    assert report["phase_outcome"]["phase"] == "campaign-s"
    model_source = context.cybsim_root / "Demo" / "package.mo"
    source_before = model_source.read_bytes()
    model_source.write_bytes(source_before + b"// changed\n")
    stale = production.audit_production_campaign(
        context, execution_phase="campaign-s"
    )
    assert stale["artifacts"][0]["disposition"] == "INVALID"
    assert {
        item["code"]
        for item in stale["artifacts"][0]["execution_evidence_errors"]
    } >= {"execution_dependency_fingerprint_mismatch"}
    assert stale["phase_outcome"]["verdict"] == "fail"
    model_source.write_bytes(source_before)


def test_generic_book_native_lane_uses_source_provenance_without_raw_or_runtime(
    tmp_path: Path,
) -> None:
    context, _ = _write_generic_phase_fixture(tmp_path)
    payload = json.loads(context.request_path.read_text(encoding="utf-8"))
    payload["phase_order"] = ["campaign-p", "campaign-i"]
    payload["artifacts"] = [
        item for item in payload["artifacts"] if item["kind"] == "book_native"
    ]
    context.request_path.write_text(json.dumps(payload), encoding="utf-8")
    context = production.create_production_context(
        context.request_path,
        pyx_root=context.pyx_root,
        cybsim_root=context.cybsim_root,
        simulation_root=context.simulation_root,
    )
    artifact = context.request["artifacts"][0]
    sheet = production.capture_sheet_payload(context)
    assert sheet["captures"] == []
    assert production.audit_production_campaign(
        context, execution_phase="campaign-p"
    )["phase_outcome"]["state"] == "CONTRACTS_PREPARED_AND_FROZEN"
    ready = production.audit_production_campaign(
        context, execution_phase="campaign-i"
    )
    assert ready["artifacts"][0]["disposition"] == "READY_FOR_AUTHORIZED_PHASE"

    manifest = production.build_production_campaign(
        context, execution_phase="campaign-i"
    )
    record = manifest["artifacts"][0]
    assert record["capture_provenance"] is None
    assert record.get("execution_evidence") is None
    assert record["production_provenance"]["manual_raw_required"] is False
    assert record["production_provenance"]["scientific_execution_required"] is False
    paths = production.derive_artifact_paths(context, artifact)
    publication = context.book_root / paths["publication"]
    source = context.simulation_root / artifact["production"]["source"]["path"]
    assert publication.read_bytes() == source.read_bytes()

    produced = production.audit_production_campaign(
        context, execution_phase="campaign-i"
    )
    assert (
        produced["artifacts"][0]["disposition"]
        == "EXECUTED_OR_PRODUCED_AND_VALIDATED"
    )
    _write_bound_review(context, manifest)
    approved = production.audit_production_campaign(
        context, execution_phase="campaign-i"
    )
    assert approved["artifacts"][0]["disposition"] == "CURRENT_APPROVED"

    source.write_text(source.read_text(encoding="utf-8") + "<!-- changed -->\n", encoding="utf-8")
    stale = production.audit_production_campaign(
        context, execution_phase="campaign-i"
    )
    assert stale["artifacts"][0]["disposition"] == "GENUINELY_STALE"
    assert stale["phase_outcome"]["verdict"] == "fail"


def test_generic_mixed_campaign_keeps_lane_boundaries_and_future_declarations(
    tmp_path: Path,
) -> None:
    context, _ = _write_generic_phase_fixture(tmp_path)
    first_sheet = production.prepare_capture_sheet(context)
    first_json = context.capture_sheet_json_path.read_bytes()
    first_markdown = context.capture_sheet_markdown_path.read_bytes()
    second_sheet = production.prepare_capture_sheet(context)
    assert second_sheet == first_sheet
    assert context.capture_sheet_json_path.read_bytes() == first_json
    assert context.capture_sheet_markdown_path.read_bytes() == first_markdown
    assert len(first_sheet["captures"]) == 2
    assert not context.manifest_path.exists()
    assert not (
        context.book_root
        / "latex"
        / "figures"
        / "generated"
        / context.campaign_id
    ).exists()
    frozen = production.audit_production_campaign(
        context, execution_phase="campaign-p"
    )
    assert frozen["campaign_summary"]["manual_requests"] == 2
    assert frozen["campaign_summary"]["scientific_requests"] == 1
    assert frozen["campaign_summary"]["book_native_requests"] == 1
    assert frozen["phase_outcome"]["future_declared_or_proposed"] == 4
    assert {item["disposition"] for item in frozen["artifacts"]} == {
        "DECLARED_OR_PROPOSED"
    }
    manual = production.audit_production_campaign(
        context, execution_phase="campaign-m"
    )
    assert manual["phase_outcome"]["active_lane_counts"] == {
        "manual": 2,
        "scientific": 0,
        "book_native": 0,
    }
    assert manual["phase_outcome"]["future_declared_or_proposed"] == 2


def test_generic_request_rejects_lane_and_scientific_phase_mismatch(
    tmp_path: Path,
) -> None:
    context, _ = _write_generic_phase_fixture(tmp_path)
    payload = json.loads(context.request_path.read_text(encoding="utf-8"))
    payload["artifacts"][0]["roadmap"]["lane"] = "scientific"
    context.request_path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(production.FigureRequestError, match="must be 'manual'"):
        production.load_figure_request(context.request_path)

    payload["artifacts"][0]["roadmap"]["lane"] = "manual"
    scientific = next(
        item for item in payload["artifacts"] if item["kind"] == "scientific_plot"
    )
    scientific["execution"]["phase"] = "campaign-i"
    context.request_path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(production.FigureRequestError, match="execution.phase must equal"):
        production.load_figure_request(context.request_path)


def test_phase10g_audit_rejects_wrong_stale_or_mismatched_execution_evidence(
    tmp_path: Path,
) -> None:
    context, data = _phase10g_fixture_with_approved_manuals(tmp_path)
    artifact_id = next(
        item["id"]
        for item in context.request["artifacts"]
        if item["kind"] == "scientific_plot"
    )
    production.build_production_campaign(
        context,
        plot_data={artifact_id: data},
        artifact_ids=[artifact_id],
        execution_phase="phase10g",
    )
    baseline = json.loads(context.manifest_path.read_text(encoding="utf-8"))

    wrong_active = production.audit_production_campaign(
        context, execution_phase="phase11"
    )
    wrong_active_record = next(
        item for item in wrong_active["artifacts"] if item["artifact_id"] == artifact_id
    )
    assert wrong_active_record["disposition"] == "INVALID"
    assert "wrong_active_execution_phase" in {
        item["code"] for item in wrong_active_record["execution_evidence_errors"]
    }

    mutations = [
        ("missing_execution_evidence_phase", lambda evidence: evidence.pop("authorized_phase")),
        (
            "wrong_execution_evidence_phase",
            lambda evidence: evidence.__setitem__("authorized_phase", "phase11"),
        ),
        (
            "stale_execution_request_fingerprint",
            lambda evidence: evidence.__setitem__("request_fingerprint", "0" * 64),
        ),
        (
            "execution_output_binding_mismatch",
            lambda evidence: evidence["outputs"][0].__setitem__("sha256", "0" * 64),
        ),
        (
            "execution_evidence_artifact_mismatch",
            lambda evidence: evidence.__setitem__("artifact_id", "other-artifact"),
        ),
        (
            "execution_runtime_identity_mismatch",
            lambda evidence: evidence["runtime"].__setitem__(
                "runtime_source",
                {"kind": "validated_normalized_data", "authority": "other"},
            ),
        ),
        (
            "invalid_execution_timestamp",
            lambda evidence: evidence.__setitem__("recorded_at", "not-a-timestamp"),
        ),
    ]
    for expected_code, mutate in mutations:
        candidate = json.loads(json.dumps(baseline))
        record = next(
            item for item in candidate["artifacts"] if item["artifact_id"] == artifact_id
        )
        mutate(record["execution_evidence"])
        context.manifest_path.write_text(json.dumps(candidate), encoding="utf-8")
        audited = production.audit_production_campaign(
            context, execution_phase="phase10g"
        )
        audited_record = next(
            item for item in audited["artifacts"] if item["artifact_id"] == artifact_id
        )
        assert audited_record["disposition"] == "INVALID"
        assert expected_code in {
            item["code"] for item in audited_record["execution_evidence_errors"]
        }
    context.manifest_path.write_text(json.dumps(baseline), encoding="utf-8")


def test_phase10g_audit_rejects_manually_dropped_unbound_output(tmp_path: Path) -> None:
    context, _ = _write_phase10g_fixture(tmp_path)
    artifact = next(
        item for item in context.request["artifacts"] if item["kind"] == "scientific_plot"
    )
    publication = context.book_root / production.derive_artifact_paths(context, artifact)[
        "publication"
    ]
    publication.parent.mkdir(parents=True, exist_ok=True)
    publication.write_bytes(b"manually dropped output")
    audited = production.audit_production_campaign(
        context, execution_phase="phase10g"
    )
    record = next(
        item for item in audited["artifacts"] if item["artifact_id"] == artifact["id"]
    )
    assert record["disposition"] == "INVALID"
    assert {item["code"] for item in record["execution_evidence_errors"]} == {
        "unbound_generated_output"
    }


def test_artifact_local_request_freshness_ignores_unrelated_campaign_edits(
    tmp_path: Path,
) -> None:
    context, data = _write_production_fixture(tmp_path)
    production.build_production_campaign(context, plot_data={"demo-dynamics": data})
    original = json.loads(context.request_path.read_text(encoding="utf-8"))

    changed = json.loads(json.dumps(original))
    next(item for item in changed["artifacts"] if item["id"] == "base-source-context")[
        "objective"
    ] = "Changed only artifact B."
    context.request_path.write_text(json.dumps(changed), encoding="utf-8")
    changed_context = production.create_production_context(
        context.request_path,
        pyx_root=context.pyx_root,
        cybsim_root=context.cybsim_root,
        simulation_root=context.simulation_root,
    )
    by_id = {
        item["artifact_id"]: item
        for item in production.audit_production_campaign(changed_context)["artifacts"]
    }
    assert by_id["region-icon"]["freshness"] == "current"
    assert by_id["base-source-context"]["freshness"] == "stale"
    assert by_id["demo-dynamics"]["freshness"] == "current"

    campaign_only = json.loads(json.dumps(original))
    campaign_only["description"] = "Campaign identity changed; artifact inputs did not."
    context.request_path.write_text(json.dumps(campaign_only), encoding="utf-8")
    campaign_context = production.create_production_context(
        context.request_path,
        pyx_root=context.pyx_root,
        cybsim_root=context.cybsim_root,
        simulation_root=context.simulation_root,
    )
    campaign_audit = production.audit_production_campaign(campaign_context)
    assert campaign_audit["recorded_dependency_fingerprint"] != campaign_audit[
        "current_dependency_fingerprint"
    ]
    assert all(item["freshness"] == "current" for item in campaign_audit["artifacts"])

    explicit_build_now = json.loads(json.dumps(original))
    next(
        item
        for item in explicit_build_now["artifacts"]
        if item["id"] == "demo-dynamics"
    )["execution"] = {"timing": "build_now"}
    context.request_path.write_text(json.dumps(explicit_build_now), encoding="utf-8")
    explicit_context = production.create_production_context(
        context.request_path,
        pyx_root=context.pyx_root,
        cybsim_root=context.cybsim_root,
        simulation_root=context.simulation_root,
    )
    assert all(
        item["freshness"] == "current"
        for item in production.audit_production_campaign(explicit_context)["artifacts"]
    )

    changed_a = json.loads(json.dumps(original))
    next(item for item in changed_a["artifacts"] if item["id"] == "region-icon")[
        "objective"
    ] = "Changed artifact A."
    context.request_path.write_text(json.dumps(changed_a), encoding="utf-8")
    changed_a_context = production.create_production_context(
        context.request_path,
        pyx_root=context.pyx_root,
        cybsim_root=context.cybsim_root,
        simulation_root=context.simulation_root,
    )
    changed_a_audit = {
        item["artifact_id"]: item
        for item in production.audit_production_campaign(changed_a_context)["artifacts"]
    }
    assert changed_a_audit["region-icon"]["disposition"] == "GENUINELY_STALE"
    assert changed_a_audit["base-source-context"]["freshness"] == "current"


def test_structured_approval_binding_is_exact_and_artifact_local(tmp_path: Path) -> None:
    context, data = _write_production_fixture(tmp_path)
    manifest = production.build_production_campaign(
        context, plot_data={"demo-dynamics": data}
    )
    context.review_evidence_path.parent.mkdir(parents=True, exist_ok=True)
    context.review_evidence_path.write_text(
        json.dumps(
            {
                "schema_version": production.REVIEW_SCHEMA_VERSION,
                "campaign_id": context.campaign_id,
                "decisions": [
                    {"artifact_id": item["id"], "state": "approved", "note": "Legacy approval."}
                    for item in context.request["artifacts"]
                ],
            }
        ),
        encoding="utf-8",
    )
    legacy = production.audit_production_campaign(context)
    assert all(
        item["review_binding_status"] == "legacy_unbound"
        and item["disposition"] == "AUTHOR_REVIEW_REQUIRED"
        for item in legacy["artifacts"]
    )

    _write_bound_review(context, manifest)
    approved = production.audit_production_campaign(context)
    assert approved["campaign_verdict"] == "pass"
    assert all(
        item["disposition"] == "PRE10G_CURRENT_APPROVED"
        for item in approved["artifacts"]
    )

    uppercase_ledger = json.loads(
        context.review_evidence_path.read_text(encoding="utf-8")
    )
    uppercase_ledger["decisions"][0]["binding"]["publication_sha256"] = (
        uppercase_ledger["decisions"][0]["binding"]["publication_sha256"].upper()
    )
    context.review_evidence_path.write_text(
        json.dumps(uppercase_ledger), encoding="utf-8"
    )
    with pytest.raises(production.FigureRequestError, match="lowercase SHA-256"):
        production.audit_production_campaign(context)
    _write_bound_review(context, manifest)

    artifact = next(
        item for item in context.request["artifacts"] if item["id"] == "region-icon"
    )
    publication = context.book_root / production.derive_artifact_paths(context, artifact)[
        "publication"
    ]
    original_publication = publication.read_bytes()
    publication.write_bytes(original_publication + b"mutated")
    mutated = {
        item["artifact_id"]: item
        for item in production.audit_production_campaign(context)["artifacts"]
    }
    assert mutated["region-icon"]["review_binding_status"] == "mismatch"
    assert mutated["region-icon"]["disposition"] == "GENUINELY_STALE"
    publication.write_bytes(original_publication)

    scientific_artifact = next(
        item for item in context.request["artifacts"] if item["id"] == "demo-dynamics"
    )
    review = context.book_root / production.derive_artifact_paths(
        context, scientific_artifact
    )["review"]
    original_review = review.read_bytes()
    review.write_bytes(original_review + b"mutated")
    review_mutation = {
        item["artifact_id"]: item
        for item in production.audit_production_campaign(context)["artifacts"]
    }
    assert review_mutation["demo-dynamics"]["review_binding_status"] == "mismatch"
    assert review_mutation["demo-dynamics"]["disposition"] == "GENUINELY_STALE"
    review.write_bytes(original_review)

    source = context.cybsim_root / "Demo" / "package.mo"
    original_source = source.read_bytes()
    source.write_bytes(original_source + b"\n// provenance mutation\n")
    source_mutation = {
        item["artifact_id"]: item
        for item in production.audit_production_campaign(context)["artifacts"]
    }
    assert source_mutation["demo-dynamics"]["review_binding_status"] == "mismatch"
    assert source_mutation["demo-dynamics"]["disposition"] == "GENUINELY_STALE"
    source.write_bytes(original_source)

    raw = context.book_root / production.derive_artifact_paths(context, artifact)["raw"]
    original_raw = raw.read_bytes()
    Image.new("RGB", (900, 700), "black").save(raw)
    raw_mutation = production.audit_production_campaign(context)
    raw_mutation_by_id = {
        item["artifact_id"]: item for item in raw_mutation["artifacts"]
    }
    assert raw_mutation_by_id["region-icon"]["review_binding_status"] == "mismatch"
    assert raw_mutation["campaign_summary"]["raws_hash_valid"] == 1
    raw.write_bytes(original_raw)

    original_request = json.loads(context.request_path.read_text(encoding="utf-8"))
    unrelated = json.loads(json.dumps(original_request))
    next(item for item in unrelated["artifacts"] if item["id"] == "base-source-context")[
        "objective"
    ] = "Only B changed."
    context.request_path.write_text(json.dumps(unrelated), encoding="utf-8")
    unrelated_context = production.create_production_context(
        context.request_path,
        pyx_root=context.pyx_root,
        cybsim_root=context.cybsim_root,
        simulation_root=context.simulation_root,
    )
    unrelated_audit = {
        item["artifact_id"]: item
        for item in production.audit_production_campaign(unrelated_context)["artifacts"]
    }
    assert unrelated_audit["region-icon"]["review_binding_status"] == "matching"
    assert unrelated_audit["region-icon"]["disposition"] == "PRE10G_CURRENT_APPROVED"
    assert unrelated_audit["base-source-context"]["review_binding_status"] == "mismatch"

    changed_a = json.loads(json.dumps(original_request))
    next(item for item in changed_a["artifacts"] if item["id"] == "region-icon")[
        "objective"
    ] = "Artifact A request identity changed."
    context.request_path.write_text(json.dumps(changed_a), encoding="utf-8")
    changed_a_context = production.create_production_context(
        context.request_path,
        pyx_root=context.pyx_root,
        cybsim_root=context.cybsim_root,
        simulation_root=context.simulation_root,
    )
    changed_a_audit = {
        item["artifact_id"]: item
        for item in production.audit_production_campaign(changed_a_context)["artifacts"]
    }
    assert changed_a_audit["region-icon"]["review_binding_status"] == "mismatch"
    assert changed_a_audit["region-icon"]["disposition"] == "GENUINELY_STALE"


def test_structured_handoff_validation_and_legacy_completeness_audit(tmp_path: Path) -> None:
    context, _ = _write_production_fixture(tmp_path)
    payload = json.loads(context.request_path.read_text(encoding="utf-8"))
    artifact = payload["artifacts"][0]
    artifact["editorial_handoff"] = ["Legacy prose handoff remains readable."]
    context.request_path.write_text(json.dumps(payload), encoding="utf-8")
    legacy_context = production.create_production_context(
        context.request_path,
        pyx_root=context.pyx_root,
        cybsim_root=context.cybsim_root,
        simulation_root=context.simulation_root,
    )
    legacy = production.audit_production_campaign(legacy_context)
    assert legacy["campaign_summary"]["incomplete_handoffs"] == 1

    handoff = {
        "artifact_id": "region-icon",
        "owner": {"chapter": "chapter_03", "section": "Region icon"},
        "evidence": [
            {
                "authority": "live_cybsim_source",
                "anchor": "Demo/package.mo::CybSim.Demo.Region",
            }
        ],
        "statement": "Explain the reusable region icon.",
        "qualification": "Limit the statement to the current class.",
        "placement": "around_figure",
        "temporal_classification": "current",
    }
    artifact["editorial_handoff"] = [handoff]
    context.request_path.write_text(json.dumps(payload), encoding="utf-8")
    complete_context = production.create_production_context(
        context.request_path,
        pyx_root=context.pyx_root,
        cybsim_root=context.cybsim_root,
        simulation_root=context.simulation_root,
    )
    complete = production.audit_production_campaign(complete_context)
    assert complete["campaign_summary"]["incomplete_handoffs"] == 0

    del handoff["qualification"]
    context.request_path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(production.FigureRequestError, match="missing required fields"):
        production.load_figure_request(context.request_path)


def test_audit_and_verify_gate_inconsistent_manifest_evidence(tmp_path: Path) -> None:
    context, data = _write_production_fixture(tmp_path)
    manifest = production.build_production_campaign(
        context, plot_data={"demo-dynamics": data}
    )
    _write_bound_review(context, manifest)
    baseline = json.loads(context.manifest_path.read_text(encoding="utf-8"))

    def write_manifest(payload: dict) -> None:
        context.manifest_path.write_text(json.dumps(payload), encoding="utf-8")

    failed_check = json.loads(json.dumps(baseline))
    failed_check["artifacts"][0]["validation"] = "pass"
    failed_check["artifacts"][0]["validation_results"][0]["pass"] = False
    write_manifest(failed_check)
    failed = production.audit_production_campaign(context)
    failed_record = next(
        item for item in failed["artifacts"] if item["artifact_id"] == "region-icon"
    )
    assert failed_record["validation"] == "invalid"
    assert failed_record["disposition"] == "INVALID"

    incomplete_checks = json.loads(json.dumps(baseline))
    incomplete_checks["artifacts"][0]["validation_results"] = [
        {"check": "dummy", "pass": True}
    ]
    write_manifest(incomplete_checks)
    incomplete = production.audit_production_campaign(context)
    incomplete_record = next(
        item for item in incomplete["artifacts"] if item["artifact_id"] == "region-icon"
    )
    assert incomplete_record["validation"] == "invalid"
    assert incomplete_record["disposition"] == "INVALID"

    malformed_checks = json.loads(json.dumps(baseline))
    malformed_checks["artifacts"][0]["validation_results"] = None
    write_manifest(malformed_checks)
    malformed = production.verify_production_campaign(context, update_manifest=False)
    malformed_record = next(
        item for item in malformed["artifacts"] if item["artifact_id"] == "region-icon"
    )
    assert malformed_record["validation"] == "invalid"
    assert malformed_record["disposition"] == "INVALID"

    wrong_path = json.loads(json.dumps(baseline))
    wrong_path["artifacts"][0]["outputs"][0]["path"] = "elsewhere/figure.png"
    write_manifest(wrong_path)
    wrong_path_audit = production.audit_production_campaign(context)
    wrong_path_record = next(
        item
        for item in wrong_path_audit["artifacts"]
        if item["artifact_id"] == "region-icon"
    )
    assert wrong_path_record["disposition"] == "INVALID"
    assert wrong_path_record["output_evidence_errors"][0]["code"] == "output_path_mismatch"

    malformed_outputs = json.loads(json.dumps(baseline))
    malformed_outputs["artifacts"][0]["outputs"] = None
    write_manifest(malformed_outputs)
    malformed_outputs_audit = production.verify_production_campaign(
        context, update_manifest=False
    )
    assert malformed_outputs_audit["campaign_verdict"] == "fail"
    assert any(
        item["output_evidence_errors"]
        for item in malformed_outputs_audit["artifacts"]
        if item["artifact_id"] == "region-icon"
    )

    malformed_raws = json.loads(json.dumps(baseline))
    malformed_raws["artifacts"][0]["dependency_record"]["manual_raw"] = None
    write_manifest(malformed_raws)
    malformed_raw_audit = production.verify_production_campaign(
        context, update_manifest=False
    )
    malformed_raw_record = next(
        item
        for item in malformed_raw_audit["artifacts"]
        if item["artifact_id"] == "region-icon"
    )
    assert malformed_raw_record["disposition"] == "INVALID"
    assert malformed_raw_record["raw_evidence_errors"]

    corrupt_dependency = json.loads(json.dumps(baseline))
    corrupt_dependency["artifacts"][0]["dependency_record"][
        "cybsim_sources"
    ].append({"artifact_id": "region-icon", "path": "fake.mo", "sha256": "0" * 64})
    write_manifest(corrupt_dependency)
    corrupt_dependency_audit = production.audit_production_campaign(context)
    corrupt_dependency_record = next(
        item
        for item in corrupt_dependency_audit["artifacts"]
        if item["artifact_id"] == "region-icon"
    )
    assert corrupt_dependency_record["disposition"] == "INVALID"
    assert corrupt_dependency_record["dependency_evidence_errors"] == [
        {"code": "recorded_dependency_fingerprint_mismatch"}
    ]

    malformed_runtime = json.loads(json.dumps(baseline))
    malformed_runtime["runtime"] = []
    write_manifest(malformed_runtime)
    runtime_audit = production.verify_production_campaign(
        context, update_manifest=False
    )
    assert runtime_audit["campaign_verdict"] == "fail"
    assert any(
        item["code"] == "malformed_manifest_runtime"
        for item in runtime_audit["manifest_diagnostics"]
    )

    duplicate = json.loads(json.dumps(baseline))
    duplicate["artifacts"].append(json.loads(json.dumps(duplicate["artifacts"][0])))
    write_manifest(duplicate)
    duplicate_audit = production.verify_production_campaign(
        context, update_manifest=False
    )
    assert duplicate_audit["campaign_verdict"] == "fail"
    assert any(
        item["code"] == "duplicate_manifest_record"
        for item in duplicate_audit["manifest_diagnostics"]
    )

    orphan = json.loads(json.dumps(baseline))
    orphan_record = json.loads(json.dumps(orphan["artifacts"][0]))
    orphan_record["artifact_id"] = "orphan-artifact"
    orphan["artifacts"].append(orphan_record)
    write_manifest(orphan)
    orphan_audit = production.audit_production_campaign(context)
    assert orphan_audit["campaign_verdict"] == "fail"
    assert any(
        item["code"] == "orphan_manifest_record"
        for item in orphan_audit["manifest_diagnostics"]
    )


def test_campaign_can_pass_with_bound_manuals_and_ready_deferred_plot(
    tmp_path: Path,
) -> None:
    context, _ = _write_production_fixture(tmp_path)
    payload = json.loads(context.request_path.read_text(encoding="utf-8"))
    scientific = next(item for item in payload["artifacts"] if item["id"] == "demo-dynamics")
    scientific["execution"] = _deferred_execution()
    context.request_path.write_text(json.dumps(payload), encoding="utf-8")
    ready_context = production.create_production_context(
        context.request_path,
        pyx_root=context.pyx_root,
        cybsim_root=context.cybsim_root,
        simulation_root=context.simulation_root,
    )
    manifest = production.build_production_campaign(
        ready_context,
        artifact_ids=["region-icon", "base-source-context"],
    )
    _write_bound_review(
        ready_context,
        manifest,
        artifact_ids={"region-icon", "base-source-context"},
    )
    audited = production.audit_production_campaign(ready_context)
    by_id = {item["artifact_id"]: item for item in audited["artifacts"]}
    assert by_id["region-icon"]["disposition"] == "PRE10G_CURRENT_APPROVED"
    assert by_id["base-source-context"]["disposition"] == "PRE10G_CURRENT_APPROVED"
    assert by_id["demo-dynamics"]["disposition"] == "PHASE10G_EXECUTION_READY"
    assert audited["campaign_summary"]["manual_current_approved"] == 2
    assert audited["campaign_summary"]["phase10g_execution_ready"] == 1
    assert audited["campaign_verdict"] == "pass"
    assert cli._status_code(audited) == 0


def test_no_upscale_icon_override_and_native_threshold(tmp_path: Path) -> None:
    context, data = _write_production_fixture(tmp_path, icon_width=511, icon_override=0.36)
    icon = next(item for item in context.request["artifacts"] if item["id"] == "region-icon")
    assert icon["layout_profile"] == "single_icon"
    assert production.layout_metrics(context.request, icon)["minimum_native_pixel_width"] == 512
    raw_path = context.book_root / production.derive_artifact_paths(context, icon)["raw"]
    raw_hash = production.sha256_file(raw_path)
    with pytest.raises(production.FigureRequestError, match="upscaling is prohibited"):
        production.build_production_campaign(context, plot_data={"demo-dynamics": data})
    assert production.sha256_file(raw_path) == raw_hash
    publication = context.book_root / production.derive_artifact_paths(context, icon)["publication"]
    assert not publication.exists()

    Image.new("RGB", (512, 700), "white").save(raw_path)
    manifest = production.build_production_campaign(
        context, plot_data={"demo-dynamics": data}
    )
    assert manifest["states"]["validation"] == "pass"


def test_production_audit_staleness_corruption_restoration_and_review(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    context, data = _write_production_fixture(tmp_path)
    manifest = production.build_production_campaign(
        context,
        plot_data={"demo-dynamics": data},
        runtime_provenance={"openmodelica_version": "OM 1", "omedit_version": "OMEdit 1"},
    )
    drift = production.audit_production_campaign(
        context,
        current_runtime={"openmodelica_version": "OM 2", "omedit_version": "OMEdit 2"},
    )
    assert drift["states"]["freshness"] == "current"
    assert {item["code"] for item in drift["advisories"]} == {"tool_version_drift"}

    _write_bound_review(context, manifest)
    reviewed = production.verify_production_campaign(context, update_manifest=False)
    assert reviewed["states"] == {
        "freshness": "current",
        "validation": "pass",
        "review": "approved",
    }

    original_request = context.request_path.read_bytes()
    changed = json.loads(original_request)
    changed["description"] = "Changed request dependency."
    context.request_path.write_text(json.dumps(changed), encoding="utf-8")
    changed_context = production.create_production_context(
        context.request_path,
        pyx_root=context.pyx_root,
        cybsim_root=context.cybsim_root,
        simulation_root=context.simulation_root,
    )
    description_only = production.audit_production_campaign(changed_context)
    assert description_only["states"]["freshness"] == "current"
    assert description_only["campaign_verdict"] == "pass"
    context.request_path.write_bytes(original_request)

    source = context.cybsim_root / "Demo" / "package.mo"
    original_source = source.read_bytes()
    source.write_bytes(original_source + b"// changed\n")
    assert production.audit_production_campaign(context)["states"]["freshness"] == "stale"
    source.write_bytes(original_source)
    assert production.audit_production_campaign(context)["states"]["freshness"] == "current"

    monkeypatch.setattr(
        production,
        "SCIENTIFIC_RENDERER_CONTRACT_VERSION",
        "cybsim-book-scientific-renderer-v3-test-drift",
    )
    scientific_renderer_drift = production.audit_production_campaign(context)
    science_record = next(
        item
        for item in scientific_renderer_drift["artifacts"]
        if item["kind"] == "scientific_plot"
    )
    manual_records = [
        item
        for item in scientific_renderer_drift["artifacts"]
        if item["kind"] == "omedit_capture"
    ]
    assert science_record["disposition"] == "GENUINELY_STALE"
    assert all(
        item["disposition"] == "PRE10G_CURRENT_APPROVED"
        for item in manual_records
    )
    monkeypatch.setattr(
        production,
        "SCIENTIFIC_RENDERER_CONTRACT_VERSION",
        "cybsim-book-scientific-renderer-v2",
    )

    monkeypatch.setattr(
        production,
        "PRODUCTION_RENDERER_CONTRACT_VERSION",
        "cybsim-book-figure-renderer-v2-test-drift",
    )
    monkeypatch.setattr(
        production,
        "SCIENTIFIC_RENDERER_CONTRACT_VERSION",
        "cybsim-book-scientific-renderer-v3-test-drift",
    )
    renderer_drift = production.audit_production_campaign(context)
    assert renderer_drift["states"]["freshness"] == "stale"
    assert all(
        item["dependency_contract_status"] == "artifact_local"
        and item["disposition"] == "GENUINELY_STALE"
        for item in renderer_drift["artifacts"]
    )
    monkeypatch.setattr(
        production,
        "PRODUCTION_RENDERER_CONTRACT_VERSION",
        "cybsim-book-figure-renderer-v1",
    )
    monkeypatch.setattr(
        production,
        "SCIENTIFIC_RENDERER_CONTRACT_VERSION",
        "cybsim-book-scientific-renderer-v2",
    )

    icon = next(item for item in context.request["artifacts"] if item["id"] == "region-icon")
    output = context.book_root / production.derive_artifact_paths(context, icon)["publication"]
    original_output = output.read_bytes()
    output.write_bytes(original_output + b"corrupt")
    invalid = production.verify_production_campaign(context, update_manifest=False)
    assert invalid["states"]["freshness"] == "stale"
    assert invalid["states"]["validation"] == "invalid"
    output.write_bytes(original_output)
    assert production.verify_production_campaign(context, update_manifest=False)["states"]["validation"] == "pass"

    output.unlink()
    missing = production.audit_production_campaign(context)
    assert missing["states"]["freshness"] == "missing"
    assert missing["states"]["validation"] == "not_run"
    output.write_bytes(original_output)
    assert production.audit_production_campaign(context)["states"]["freshness"] == "current"


def test_production_context_rejects_request_outside_book_root(tmp_path: Path) -> None:
    request = tmp_path / "outside.json"
    request.write_text(json.dumps(_production_payload()), encoding="utf-8")
    with pytest.raises(production.FigureRequestError, match="book-owned"):
        production.create_production_context(
            request,
            pyx_root=Path(production.__file__).resolve().parents[2],
            cybsim_root=tmp_path / "CybSim",
            simulation_root=tmp_path / "Simulation",
        )


def test_production_schema_and_author_example_parse() -> None:
    pyx_root = Path(production.__file__).resolve().parents[2]
    schema_path = pyx_root / "doc" / "schemas" / "cybsim_book_figure_request_v1.schema.json"
    example_path = pyx_root / "doc" / "examples" / "cybsim_book_figure_request_v1.example.json"
    phase_example_path = (
        pyx_root
        / "doc"
        / "examples"
        / "cybsim_book_figure_phase_campaign_v1.example.json"
    )
    review_schema_path = pyx_root / "doc" / "schemas" / "cybsim_book_figure_review_v1.schema.json"
    review_example_path = pyx_root / "doc" / "examples" / "cybsim_book_figure_review_v1.example.json"
    execution_schema_path = (
        pyx_root
        / "doc"
        / "schemas"
        / "cybsim_book_figure_execution_evidence_v1.schema.json"
    )
    execution_example_path = (
        pyx_root
        / "doc"
        / "examples"
        / "cybsim_book_figure_execution_evidence_v1.example.json"
    )

    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    example_payload = json.loads(example_path.read_text(encoding="utf-8"))
    example = production.load_figure_request(example_path)
    phase_example_payload = json.loads(phase_example_path.read_text(encoding="utf-8"))
    phase_example = production.load_figure_request(phase_example_path)
    review_schema = json.loads(review_schema_path.read_text(encoding="utf-8"))
    review_example = json.loads(review_example_path.read_text(encoding="utf-8"))
    execution_schema = json.loads(execution_schema_path.read_text(encoding="utf-8"))
    execution_example = json.loads(execution_example_path.read_text(encoding="utf-8"))

    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema).validate(example_payload)
    Draft202012Validator(schema).validate(phase_example_payload)
    Draft202012Validator.check_schema(review_schema)
    Draft202012Validator(review_schema).validate(review_example)
    Draft202012Validator.check_schema(execution_schema)
    Draft202012Validator(execution_schema).validate(execution_example)

    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert schema["properties"]["schema_version"]["const"] == production.REQUEST_SCHEMA_VERSION
    assert example["schema_version"] == production.REQUEST_SCHEMA_VERSION
    assert {artifact["kind"] for artifact in example["artifacts"]} == {
        "omedit_capture",
        "scientific_plot",
    }
    assert phase_example["phase_order"] == [
        "campaign-p",
        "campaign-m",
        "campaign-s",
        "campaign-i",
    ]
    assert {artifact["kind"] for artifact in phase_example["artifacts"]} == {
        "omedit_capture",
        "scientific_plot",
        "book_native",
    }
    assert review_schema["properties"]["schema_version"]["const"] == production.REVIEW_SCHEMA_VERSION
    assert production._validate_review_binding(
        review_example["decisions"][0]["binding"], label="review example binding"
    ) == review_example["decisions"][0]["binding"]
    assert (
        execution_schema["properties"]["schema_version"]["const"]
        == production.EXECUTION_EVIDENCE_SCHEMA_VERSION
    )
    assert (
        execution_example["schema_version"]
        == production.EXECUTION_EVIDENCE_SCHEMA_VERSION
    )


def test_backlog_prepopulation_emits_only_unresolved_author_fields(tmp_path: Path) -> None:
    book_root = tmp_path / "cybsim"
    chapter = book_root / "latex" / "chapters" / "chapter_03.tex"
    chapter.parent.mkdir(parents=True)
    chapter.write_text("\\label{fig:result-browser}\n\\label{fig:dynamics}\n", encoding="utf-8")
    backlog = book_root / "source_audit" / "backlog.json"
    backlog.parent.mkdir(parents=True)
    backlog.write_text(
        json.dumps(
            {
                "records": [
                    {
                        "requirement_id": "10G-FIG-013",
                        "kind": "PLOT",
                        "source_owner": "latex/chapters/chapter_03.tex",
                        "label": "fig:result-browser",
                        "caption": "Selecting variables in the result-variable browser.",
                    },
                    {
                        "requirement_id": "10G-FIG-014",
                        "kind": "PLOT",
                        "source_owner": "latex/chapters/chapter_03.tex",
                        "label": "fig:dynamics",
                        "caption": "A concentration and rate time plot.",
                    },
                ]
            }
        ),
        encoding="utf-8",
    )
    package = production.prepopulate_author_decisions(backlog, book_root=book_root)
    assert package["executable_request"] is False
    assert package["decision_count"] == 2
    browser, plot = package["decisions"]
    assert browser["prepopulated"]["kind"] == "omedit_capture"
    assert browser["live_latex"] == {"label_present": True, "line": 1}
    assert "capture.targets" in browser["unresolved_author_fields"]
    assert "layout_profile" not in browser["unresolved_author_fields"]
    assert plot["prepopulated"]["kind"] == "scientific_plot"
    assert "series" in plot["unresolved_author_fields"]
    assert plot["unresolved_author_fields"] == ["source.model_class", "series"]
    assert "validation" not in json.dumps(package)
