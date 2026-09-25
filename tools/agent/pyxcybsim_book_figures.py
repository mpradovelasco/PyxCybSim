"""Bounded Workbench capture preparation, immutable publication, and verification.

This tool consumes genuine acquisition evidence; it never captures or fabricates UI.
Version 1 supports one native PNG/JPEG and exact-copy or lossless PNG encoding.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import io
import json
import math
import subprocess
import tomllib
import zlib
from pathlib import Path, PurePosixPath
from typing import Any

SCHEMA_PATH = Path(__file__).resolve().parents[2] / "doc/schemas/pyxcybsim_book_figure_request_v1.schema.json"
VERSION = "1"


class FigureError(ValueError):
    """A figure lacks valid, current, or confined evidence."""


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fingerprint(value: Any) -> str:
    return digest(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode())


def owned(root: Path, relative: str) -> Path:
    """Reject absolute paths, traversal, and links escaping the physical owner."""
    parts = PurePosixPath(relative).parts
    if not parts or "\\" in relative or ":" in relative or relative.startswith("/") or ".." in parts:
        raise FigureError(f"Unsafe relative path: {relative}")
    result = (root / relative).resolve()
    if not result.is_relative_to(root.resolve()) or result == root.resolve():
        raise FigureError(f"Path escapes owner: {relative}")
    return result


def read_json(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(value, dict):
        raise FigureError(f"Expected JSON object: {path}")
    return value


def validate_schema(value: dict, kind: str = "request") -> None:
    from jsonschema import Draft202012Validator, FormatChecker

    schema = read_json(SCHEMA_PATH)
    if kind != "request":
        schema = {"$ref": f"#/$defs/{kind}", "$defs": schema["$defs"]}
    errors = sorted(Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(value), key=str)
    if errors:
        raise FigureError(f"Invalid {kind}: {errors[0].message}")


def git(root: Path, *args: str) -> bytes:
    proc = subprocess.run(["git", "-C", str(root), *args], capture_output=True, timeout=30)
    if proc.returncode:
        raise FigureError(f"Git {' '.join(args)} failed: {proc.stderr.decode(errors='replace')}")
    return proc.stdout


def paths(request: dict) -> dict[str, str]:
    campaign, artifact = request["campaign_id"], request["id"]
    extension = "jpg" if request.get("acquisition_format", "png") == "jpeg" else "png"
    return {
        "raw": f"figures/manual-input/{campaign}/{artifact}_raw.{extension}",
        "output": f"figures/generated/{campaign}/{artifact}.png",
        "provenance": f"figures/provenance/{campaign}/{artifact}.json",
        "manifest": f"figures/manifests/{campaign}__{artifact}.json",
        "review": f"figures/reviews/{campaign}__{artifact}.json",
        "capture_sheet": f"figures/capture-sheets/{campaign}__{artifact}.json",
    }


def load_request(request_path: Path, book_root: Path) -> dict:
    if not request_path.resolve().is_relative_to(owned(book_root, "figures/campaigns")):
        raise FigureError("Request must be book-owned under figures/campaigns")
    request = read_json(request_path)
    validate_schema(request)
    if request.get("acquisition_format", "png") == "jpeg" and request["recipe"]["operation"] != "lossless_png":
        raise FigureError("JPEG RAW requires lossless_png publication encoding")
    for value in [request["target"]["chapter"], request["state"]["fixture"], *request["fixture_sources"]]:
        owned(book_root, value)
    for value in paths(request).values():
        owned(book_root, value)
    return request


def write_immutable(path: Path, data: bytes) -> None:
    """Permit identical reruns; never overwrite existing acquisition/publication evidence."""
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("xb") as stream:
            stream.write(data)
    except FileExistsError:
        if path.read_bytes() != data:
            raise FigureError(f"Existing evidence differs; use a new artifact ID: {path}") from None


def json_bytes(value: dict) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n").encode()


def capture_sheet(request_path: Path, request: dict) -> dict:
    """Derive the complete pre-acquisition contract without writing evidence."""
    derived = paths(request)
    return {
        "schema_version": "pyxcybsim-book-capture-sheet-v1",
        "campaign_id": request["campaign_id"], "id": request["id"],
        "request_sha256": digest(request_path.read_bytes()),
        "objective": request["objective"], "target": request["target"],
        "state": request["state"], "paths": derived,
        "minimum_pixels": [max(request["minimum_pixels"][0], math.ceil(request["width_inches"] * 300)), request["minimum_pixels"][1]],
        "width_inches": request["width_inches"], "recipe": request["recipe"],
        "acquisition_format": request.get("acquisition_format", "png"),
        "instructions": "Capture the real Workbench in the declared native format. Preserve original acquisition bytes without transcoding. No upscale, reconstruction, or private desktop data. Retain RAW unchanged; record observed provenance separately. Technical validation is not author approval.",
    }


def prepare(request_path: Path, book_root: Path, pyx_root: Path) -> dict:
    request = load_request(request_path, book_root)
    sheet = capture_sheet(request_path, request)
    write_immutable(owned(book_root, paths(request)["capture_sheet"]), json_bytes(sheet))
    return sheet


def source_evidence(request: dict, provenance: dict, pyx_root: Path) -> dict:
    commit = provenance["source_commit"]
    git(pyx_root, "merge-base", "--is-ancestor", commit, "HEAD")
    recorded: dict[str, str] = {}
    for source in request["source_paths"]:
        owned(pyx_root, source)
        old = git(pyx_root, "ls-tree", "-r", "--name-only", commit, "--", source).decode().splitlines()
        current = git(pyx_root, "ls-tree", "-r", "--name-only", "HEAD", "--", source).decode().splitlines()
        untracked = git(pyx_root, "ls-files", "--others", "--exclude-standard", "--", source).strip()
        if not old or old != current or untracked:
            raise FigureError(f"Source set missing or stale: {source}")
        for relative in old:
            source_path = owned(pyx_root, relative)
            expected = git(pyx_root, "rev-parse", f"{commit}:{relative}").strip()
            actual_blob = git(pyx_root, "hash-object", f"--path={relative}", str(source_path)).strip()
            if actual_blob != expected:
                raise FigureError(f"Source differs from captured commit: {relative}")
            recorded[relative] = digest(source_path.read_bytes())
    version = tomllib.loads(git(pyx_root, "show", f"{commit}:pyproject.toml").decode())["project"]["version"]
    if provenance["workbench_version"] != version:
        raise FigureError("Workbench version differs from captured source project version")
    return {"commit": commit, "version": version, "files": recorded}


def image_evidence(data: bytes, required_format: str) -> dict:
    from PIL import Image

    with Image.open(io.BytesIO(data)) as image:
        if image.format != required_format or getattr(image, "n_frames", 1) != 1:
            raise FigureError(f"RAW/output must be a single-frame {required_format}")
        image.verify()
    with Image.open(io.BytesIO(data)) as image:
        image.load()
        dimensions = list(image.size)
        mode, pixel_hash = image.mode, digest(image.tobytes())
    return {"sha256": digest(data), "pixels": dimensions, "format": required_format, "mode": mode, "decoded_pixels_sha256": pixel_hash}


def publication_bytes(raw: bytes, operation: str) -> bytes:
    if operation == "exact_copy":
        return raw
    from PIL import Image

    with Image.open(io.BytesIO(raw)) as image:
        image.load()
        if image.mode not in {"RGB", "RGBA", "L"}:
            raise FigureError("Lossless PNG encoding supports RGB, RGBA or L input only")
        # Construct from decoded pixels to strip incidental JPEG/desktop metadata.
        output = Image.frombytes(image.mode, image.size, image.tobytes())
        buffer = io.BytesIO()
        output.save(buffer, format="PNG", optimize=False, compress_level=9)
    return buffer.getvalue()


def evidence(request_path: Path, book_root: Path, pyx_root: Path) -> dict:
    from PIL import __version__ as pillow_version

    request = load_request(request_path, book_root)
    derived = paths(request)
    sheet_path = owned(book_root, derived["capture_sheet"])
    if read_json(sheet_path) != capture_sheet(request_path, request):
        raise FigureError("Capture sheet is stale or modified; prepare the exact request before capture")
    provenance_path = owned(book_root, derived["provenance"])
    provenance = read_json(provenance_path)
    validate_schema(provenance, "provenance")
    if dt.datetime.fromisoformat(provenance["timestamp"].replace("Z", "+00:00")).utcoffset() is None:
        raise FigureError("Capture timestamp requires timezone")
    for key in ("mode", "fixture", "open_document", "visible_panels", "selection", "runtime_state"):
        if provenance[key] != request["state"][key]:
            raise FigureError(f"Observed capture state differs from request: {key}")
    fixture = owned(book_root, request["state"]["fixture"])
    fixture_hashes = {}
    for relative in request["fixture_sources"]:
        path = owned(book_root, relative)
        if not path.is_relative_to(fixture):
            raise FigureError("Fixture source is outside the declared fixture")
        fixture_hashes[relative] = digest(path.read_bytes())
    raw_bytes = owned(book_root, derived["raw"]).read_bytes()
    raw = image_evidence(raw_bytes, request.get("acquisition_format", "png").upper())
    output = image_evidence(publication_bytes(raw_bytes, request["recipe"]["operation"]), "PNG")
    if any(raw[key] != output[key] for key in ("pixels", "mode", "decoded_pixels_sha256")):
        raise FigureError("Publication encoding changed decoded RAW pixels")
    if raw["pixels"] != provenance["capture_pixels"]:
        raise FigureError("RAW geometry differs from acquisition provenance")
    if any(actual < minimum for actual, minimum in zip(raw["pixels"], request["minimum_pixels"], strict=True)):
        raise FigureError("Native RAW dimensions below minimum; recapture, never upscale")
    dpi = raw["pixels"][0] / request["width_inches"]
    if dpi < 300:
        raise FigureError("Effective publication DPI below 300; recapture, never upscale")
    result = {
        "schema_version": "pyxcybsim-book-figure-manifest-v1",
        "campaign_id": request["campaign_id"], "id": request["id"], "paths": derived,
        "request_sha256": digest(request_path.read_bytes()),
        "capture_sheet_sha256": digest(sheet_path.read_bytes()),
        "provenance_sha256": digest(provenance_path.read_bytes()), "provenance": provenance,
        "source": source_evidence(request, provenance, pyx_root), "fixture_sha256": fixture_hashes,
        "generator": {"version": VERSION, "pillow_version": pillow_version, "zlib_version": zlib.ZLIB_VERSION, "tool_sha256": digest(Path(__file__).read_bytes()), "schema_sha256": digest(SCHEMA_PATH.read_bytes())},
        "raw": raw, "output": output, "recipe": request["recipe"],
        "width_inches": request["width_inches"], "effective_dpi": dpi,
        "technical_validation": "PASS", "latex_integration": "NOT_INTEGRATED_PILOT",
    }
    result["content_fingerprint"] = fingerprint(result)
    return result


def review_state(manifest: dict, book_root: Path) -> str:
    review_path = owned(book_root, manifest["paths"]["review"])
    if not review_path.exists():
        return "author_review_required"
    review = read_json(review_path)
    validate_schema(review, "review")
    for key in ("campaign_id", "id", "content_fingerprint"):
        if review[key] != manifest[key]:
            raise FigureError(f"Author decision has stale or wrong binding: {key}")
    return review["decision"]


def build(request_path: Path, book_root: Path, pyx_root: Path) -> dict:
    manifest = evidence(request_path, book_root, pyx_root)
    # Check prior evidence before any write: a changed RAW cannot be silently re-baselined.
    manifest_path = owned(book_root, manifest["paths"]["manifest"])
    if manifest_path.exists() and read_json(manifest_path) != manifest:
        raise FigureError("Existing manifest differs; preserve RAW and use a new artifact ID")
    raw_path = owned(book_root, manifest["paths"]["raw"])
    write_immutable(owned(book_root, manifest["paths"]["output"]), publication_bytes(raw_path.read_bytes(), manifest["recipe"]["operation"]))
    write_immutable(manifest_path, json_bytes(manifest))
    return verify(request_path, book_root, pyx_root)


def verify(request_path: Path, book_root: Path, pyx_root: Path) -> dict:
    expected = evidence(request_path, book_root, pyx_root)
    stored = read_json(owned(book_root, expected["paths"]["manifest"]))
    if stored != expected:
        raise FigureError("Manifest evidence is stale or modified")
    if image_evidence(owned(book_root, expected["paths"]["output"]).read_bytes(), "PNG") != expected["output"]:
        raise FigureError("Publication output differs from bound RAW/recipe")
    return {"technical_validation": "PASS", "freshness": "CURRENT", "author_review": review_state(expected, book_root), "content_fingerprint": expected["content_fingerprint"], "manifest": expected["paths"]["manifest"]}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare", "build", "verify"))
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--book-root", type=Path, required=True)
    parser.add_argument("--pyx-root", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = {"prepare": prepare, "build": build, "verify": verify}[args.command](args.request.resolve(), args.book_root.resolve(), args.pyx_root.resolve())
        print(json.dumps(result, indent=2))
        return 0
    except (FigureError, OSError, ValueError, KeyError, subprocess.TimeoutExpired) as exc:
        print(f"FIGURE_ERROR={exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
