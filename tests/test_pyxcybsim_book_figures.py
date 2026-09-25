"""Synthetic PNGs here exercise integrity; they are never publication evidence."""
from __future__ import annotations

import copy
import subprocess
from pathlib import Path

import pytest
from PIL import Image

from tools.agent import pyxcybsim_book_figures as tool

pytestmark = pytest.mark.sandbox


def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(tool.json_bytes(value))


@pytest.fixture
def campaign(tmp_path):
    pyx = tmp_path / "pyx"
    book = tmp_path / "books" / "pyxcybsim"
    pyx.mkdir()
    book.mkdir(parents=True)
    subprocess.run(["git", "init", str(pyx)], check=True, capture_output=True)
    (pyx / "gui").mkdir()
    (pyx / "gui/app.py").write_text("# native UI\n")
    (pyx / "pyproject.toml").write_text('[project]\nversion="1.2.0"\n')
    tool.git(pyx, "add", ".")
    tool.git(pyx, "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-m", "fixture")
    source_commit = tool.git(pyx, "rev-parse", "HEAD").decode().strip()
    fixture_source = "figures/fixtures/pilot/models/demo.modelspec"
    fixture = book / fixture_source
    fixture.parent.mkdir(parents=True)
    fixture.write_text("fixture declaration\n")
    request = {
        "schema_version": "pyxcybsim-book-figure-request-v1", "campaign_id": "pilot", "id": "workbench",
        "target": {"chapter": "chapters/ch07.tex", "section": "Workbench", "label": "fig:workbench"},
        "objective": "Show project navigation and model validation", "width_inches": 4.75,
        "minimum_pixels": [1500, 900], "source_paths": ["gui", "pyproject.toml"],
        "fixture_sources": [fixture_source],
        "state": {"mode": "Standard", "fixture": "figures/fixtures/pilot", "open_document": "models/demo.modelspec",
                  "visible_panels": ["Explorer", "Editor", "Output"], "selection": "demo.modelspec",
                  "runtime_state": "Validation PASS", "must_show": ["Validation result"], "must_hide": ["Private desktop"]},
        "recipe": {"operation": "exact_copy"},
    }
    request_path = book / "figures/campaigns/pilot.json"
    write_json(request_path, request)
    derived = tool.paths(request)
    raw = book / derived["raw"]
    raw.parent.mkdir(parents=True)
    Image.new("RGB", (1500, 900), "white").save(raw)
    provenance = {key: request["state"][key] for key in ("mode", "fixture", "open_document", "visible_panels", "selection", "runtime_state")}
    provenance.update(acquisition_route="AUTHOR_MANUAL", source_commit=source_commit, runtime_route="developer_checkout",
                      workbench_version="1.2.0", windows_version="Windows 11", display_scaling_percent=100,
                      capture_pixels=[1500, 900], timestamp="2026-09-25T12:00:00Z", capture_tool="Synthetic test only",
                      source_identity_evidence="Test checkout identity; not a real capture")
    write_json(book / derived["provenance"], provenance)
    tool.prepare(request_path, book, pyx)
    return request_path, book, pyx, request, provenance


def test_exact_copy_separate_author_review_and_repeatability(campaign):
    path, book, pyx, request, _ = campaign
    sheet = tool.prepare(path, book, pyx)
    assert sheet["minimum_pixels"] == [1500, 900]
    first = tool.build(path, book, pyx)
    assert first["technical_validation"] == "PASS"
    assert first["author_review"] == "author_review_required"
    assert tool.build(path, book, pyx) == first
    derived = tool.paths(request)
    assert (book / derived["raw"]).read_bytes() == (book / derived["output"]).read_bytes()
    assert not (book / derived["review"]).exists()


def test_native_jpeg_preserved_with_lossless_decoded_png(campaign):
    path, book, pyx, request, provenance = campaign
    request["acquisition_format"] = "jpeg"
    request["recipe"] = {"operation": "lossless_png"}
    write_json(path, request)
    derived = tool.paths(request)
    (book / derived["capture_sheet"]).unlink()
    tool.prepare(path, book, pyx)
    raw = book / derived["raw"]
    Image.new("RGB", (1500, 900), "blue").save(raw, format="JPEG", quality=90)
    original = raw.read_bytes()
    first = tool.build(path, book, pyx)
    assert tool.build(path, book, pyx) == first
    assert raw.read_bytes() == original
    manifest = tool.read_json(book / derived["manifest"])
    assert manifest["raw"]["format"] == "JPEG"
    assert manifest["output"]["format"] == "PNG"
    assert manifest["raw"]["sha256"] != manifest["output"]["sha256"]
    assert manifest["raw"]["decoded_pixels_sha256"] == manifest["output"]["decoded_pixels_sha256"]


def test_jpeg_cannot_be_mislabeled_png(campaign):
    path, book, pyx, request, _ = campaign
    raw = book / tool.paths(request)["raw"]
    Image.new("RGB", (1500, 900)).save(raw, format="JPEG")
    with pytest.raises(tool.FigureError, match="single-frame PNG"):
        tool.build(path, book, pyx)


@pytest.mark.parametrize("decision", ["AUTHOR_APPROVED", "CONTRACT_APPROVED_PUBLICATION_DEFERRED", "AUTHOR_REJECTED"])
def test_explicit_review_binding(campaign, decision):
    path, book, pyx, request, _ = campaign
    result = tool.build(path, book, pyx)
    review = {"schema_version": "pyxcybsim-book-figure-review-v1", "campaign_id": "pilot", "id": "workbench",
              "content_fingerprint": result["content_fingerprint"], "decision": decision,
              "author": "Explicit author", "timestamp": "2026-09-25T13:00:00Z", "decision_evidence": "Test decision"}
    review_path = book / tool.paths(request)["review"]
    write_json(review_path, review)
    assert tool.verify(path, book, pyx)["author_review"] == decision
    review["content_fingerprint"] = "0" * 64
    write_json(review_path, review)
    with pytest.raises(tool.FigureError, match="stale or wrong"):
        tool.verify(path, book, pyx)


@pytest.mark.parametrize("what", ["raw", "output", "provenance", "request", "fixture", "source", "manifest"])
def test_mutation_invalidates_evidence(campaign, what):
    path, book, pyx, request, provenance = campaign
    tool.build(path, book, pyx)
    derived = tool.paths(request)
    if what in ("raw", "output"):
        Image.new("RGB", (1500, 900), "black").save(book / derived[what])
    elif what == "provenance":
        provenance["capture_tool"] = "changed"
        write_json(book / derived["provenance"], provenance)
    elif what == "request":
        request["objective"] = "changed intent"
        write_json(path, request)
    elif what == "fixture":
        (book / request["fixture_sources"][0]).write_text("changed fixture")
    elif what == "source":
        (pyx / "gui/app.py").write_text("# changed UI")
    else:
        manifest_path = book / derived["manifest"]
        manifest = tool.read_json(manifest_path)
        manifest["technical_validation"] = "FORGED"
        write_json(manifest_path, manifest)
    with pytest.raises(tool.FigureError):
        tool.verify(path, book, pyx)
    if what == "raw":
        with pytest.raises(tool.FigureError, match="Existing manifest differs"):
            tool.build(path, book, pyx)


def test_docs_only_commit_preserves_source_freshness(campaign):
    path, book, pyx, _, _ = campaign
    first = tool.build(path, book, pyx)
    (pyx / "README.md").write_text("documentation closure")
    tool.git(pyx, "add", ".")
    tool.git(pyx, "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-m", "docs")
    assert tool.verify(path, book, pyx) == first


@pytest.mark.parametrize("field,value", [("capture_pixels", [1499, 900]), ("mode", "Advanced"), ("workbench_version", "0.0"), ("timestamp", "invalid")])
def test_invalid_provenance_rejected(campaign, field, value):
    path, book, pyx, request, provenance = campaign
    provenance[field] = value
    write_json(book / tool.paths(request)["provenance"], provenance)
    with pytest.raises(tool.FigureError):
        tool.build(path, book, pyx)


def test_low_dpi_rejected_without_upscale(campaign):
    path, book, pyx, request, _ = campaign
    request["width_inches"] = 6
    write_json(path, request)
    (book / tool.paths(request)["capture_sheet"]).unlink()
    tool.prepare(path, book, pyx)
    with pytest.raises(tool.FigureError, match="DPI below 300"):
        tool.build(path, book, pyx)
    assert not (book / tool.paths(request)["output"]).exists()


@pytest.mark.parametrize("relative", ["../escape", "/escape", "C:/escape", "figures/../../escape", "figures\\escape"])
def test_path_confinement(tmp_path, relative):
    with pytest.raises(tool.FigureError):
        tool.owned(tmp_path, relative)


def test_symlink_escape_rejected(tmp_path):
    root = tmp_path / "book"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    try:
        (root / "figures").symlink_to(outside, target_is_directory=True)
    except OSError as exc:
        pytest.skip(f"OS symlink capability unavailable: {exc}")
    with pytest.raises(tool.FigureError, match="escapes owner"):
        tool.owned(root, "figures/file.png")


def test_unsupported_recipe_and_derived_request_fields_rejected(campaign):
    _, _, _, request, _ = campaign
    altered = copy.deepcopy(request)
    altered["recipe"] = {"operation": "AI_reconstruction"}
    with pytest.raises(tool.FigureError):
        tool.validate_schema(altered)
    request["technical_validation"] = "PASS"
    with pytest.raises(tool.FigureError):
        tool.validate_schema(request)


def test_truncated_png_and_missing_provenance_fail_closed(campaign):
    path, book, pyx, request, _ = campaign
    derived = tool.paths(request)
    raw = book / derived["raw"]
    raw.write_bytes(raw.read_bytes()[:40])
    assert tool.main(["build", "--request", str(path), "--book-root", str(book), "--pyx-root", str(pyx)]) == 2
    (book / derived["provenance"]).unlink()
    assert tool.main(["build", "--request", str(path), "--book-root", str(book), "--pyx-root", str(pyx)]) == 2


@pytest.mark.parametrize("operation", [tool.build, tool.verify])
@pytest.mark.parametrize("mutation", ["missing", "stale", "tampered", "reformatted"])
def test_capture_sheet_required_and_bound(campaign, operation, mutation):
    path, book, pyx, request, _ = campaign
    if operation is tool.verify:
        tool.build(path, book, pyx)
    sheet_path = book / tool.paths(request)["capture_sheet"]
    if mutation == "missing":
        sheet_path.unlink()
    elif mutation == "stale":
        request["objective"] = "New capture intent requires a new prepared sheet"
        write_json(path, request)
    elif mutation == "tampered":
        sheet = tool.read_json(sheet_path)
        sheet["minimum_pixels"] = [1, 1]
        write_json(sheet_path, sheet)
    else:
        sheet_path.write_bytes(sheet_path.read_bytes() + b"\n")
        if operation is tool.build:
            # A semantically identical sheet before first build is valid, and its
            # exact byte hash is then frozen in the generated manifest.
            result = operation(path, book, pyx)
            manifest = tool.read_json(book / result["manifest"])
            assert manifest["capture_sheet_sha256"] == tool.digest(sheet_path.read_bytes())
            return
    with pytest.raises((tool.FigureError, FileNotFoundError)):
        operation(path, book, pyx)
