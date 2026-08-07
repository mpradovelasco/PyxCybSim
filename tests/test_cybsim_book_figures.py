from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np
import pytest
from PIL import Image
from scipy.io import savemat

from tools.agent import _cybsim_book_figures as tool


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
