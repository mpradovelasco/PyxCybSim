from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np
import pytest
from PIL import Image
from scipy.io import savemat

from tools.agent import _cybsim_book_figures as tool
from tools.agent import _cybsim_book_figure_ops as production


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
    source.write_text("within CybSim; package Demo end Demo;\n", encoding="utf-8")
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
    production.build_production_campaign(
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

    context.review_evidence_path.parent.mkdir(parents=True)
    context.review_evidence_path.write_text(
        json.dumps(
            {
                "schema_version": production.REVIEW_SCHEMA_VERSION,
                "campaign_id": context.campaign_id,
                "decisions": [
                    {"artifact_id": item["id"], "state": "approved"}
                    for item in context.request["artifacts"]
                ],
            }
        ),
        encoding="utf-8",
    )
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
    assert production.audit_production_campaign(changed_context)["states"]["freshness"] == "stale"
    context.request_path.write_bytes(original_request)

    source = context.cybsim_root / "Demo" / "package.mo"
    original_source = source.read_bytes()
    source.write_bytes(original_source + b"// changed\n")
    assert production.audit_production_campaign(context)["states"]["freshness"] == "stale"
    source.write_bytes(original_source)
    assert production.audit_production_campaign(context)["states"]["freshness"] == "current"

    original_sha256 = production.sha256_file

    def generator_drift(path: Path) -> str:
        if Path(path).name == "_cybsim_book_figure_ops.py":
            return "0" * 64
        return original_sha256(Path(path))

    monkeypatch.setattr(production, "sha256_file", generator_drift)
    assert production.audit_production_campaign(context)["states"]["freshness"] == "stale"
    monkeypatch.setattr(production, "sha256_file", original_sha256)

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

    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    example = production.load_figure_request(example_path)

    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert schema["properties"]["schema_version"]["const"] == production.REQUEST_SCHEMA_VERSION
    assert example["schema_version"] == production.REQUEST_SCHEMA_VERSION
    assert {artifact["kind"] for artifact in example["artifacts"]} == {
        "omedit_capture",
        "scientific_plot",
    }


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
