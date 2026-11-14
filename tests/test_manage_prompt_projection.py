"""Canonical developer maintenance against an isolated copy of the prompt resources."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from core.llm import prompt_manifest
from core.llm.generate_prompt_projection import pin_bytes, sha
from tools.agent import manage_prompt_projection as manage

pytestmark = pytest.mark.sandbox
ROOT = Path(__file__).resolve().parents[1]
PACKAGE = Path("core/llm")
MANIFEST = PACKAGE / "prompt_manifest.py"
PROJECTION = PACKAGE / "prompt_projection.json"
PIN = PACKAGE / "_prompt_projection_pin.py"
MAINTAINED = (MANIFEST, PROJECTION, PIN)
SPECS = prompt_manifest.SOURCES | prompt_manifest.FLOW_SOURCES
TOOL = Path("tools/agent/manage_prompt_projection.py")


@pytest.fixture(scope="module")
def projection_template(tmp_path_factory):
    root = tmp_path_factory.mktemp("prompt-template")
    shutil.copyfile(ROOT / "AGENTS.md", _make_parent(root / "AGENTS.md"))
    shutil.copyfile(ROOT / "core/__init__.py", _make_parent(root / "core/__init__.py"))
    shutil.copytree(ROOT / PACKAGE, root / PACKAGE,
                    ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copyfile(ROOT / TOOL, _make_parent(root / TOOL))
    for path in sorted({spec[0] for spec in SPECS.values()}):
        shutil.copyfile(ROOT / path, _make_parent(root / path))

    # Seed one valid baseline independently from the maintenance tool. Tests for
    # the checked-in pins live in test_llm_prompts.py.
    baseline = (root / MANIFEST).read_text(encoding="utf-8")
    hashes = {}
    for path, expected, *_ in SPECS.values():
        observed = sha((root / path).read_text(encoding="utf-8"))
        hashes[path] = observed
        if observed != expected:
            baseline = baseline.replace(f'"{path}", "{expected}"', f'"{path}", "{observed}"')
    (root / MANIFEST).write_bytes(baseline.encode("utf-8"))
    run_python(root, "-B", "-m", "core.llm.generate_prompt_projection", "--source-root", ".")
    return root, hashes


@pytest.fixture
def checkout(projection_template, tmp_path):
    template, _ = projection_template
    root = tmp_path / "checkout with spaces"
    shutil.copytree(template, root)
    return root


def _make_parent(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def source(root, label):
    return root / SPECS[label][0]


def edit(path, before, after):
    text = path.read_text(encoding="utf-8")
    assert before in text
    path.write_bytes(text.replace(before, after, 1).encode("utf-8"))


def entries(root):
    return json.loads((root / PROJECTION).read_bytes())["entries"]


def snapshot(root):
    return {path: ((root / path).read_bytes(), (root / path).stat().st_mtime_ns)
            for path in MAINTAINED}


def review_hash(report):
    matches = re.findall(r"^Review SHA256: ([0-9a-f]{64})$", report, re.MULTILINE)
    assert len(matches) == 1
    return matches[0]


def run_python(root, *args):
    result = subprocess.run([sys.executable, "-X", "utf8", *args],
                            cwd=root, capture_output=True, encoding="utf-8", timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr


def check(root):
    paths = set(root.rglob("*"))
    run_python(root, str(TOOL), "--check")
    assert set(root.rglob("*")) == paths


def test_clean_report_check_and_idempotent_update(checkout, projection_template, capsys):
    before = snapshot(checkout)
    assert manage.main(["--report"], root=checkout) == 0
    report = capsys.readouterr().out
    _, hashes = projection_template
    for label, (path, *_) in SPECS.items():
        assert label in report and path in report and hashes[path] in report
    assert "SOURCE CHANGED" not in report
    assert "REVIEW REQUIRED" not in report
    assert snapshot(checkout) == before
    check(checkout)
    for _ in range(2):
        assert manage.main(["--update"], root=checkout) == 0
        assert snapshot(checkout) == before
    check(checkout)
    assert snapshot(checkout) == before


def test_administrative_drift_updates_metadata_with_identical_prompt_bodies(checkout, capsys):
    before = entries(checkout)
    path = source(checkout, "project_contract")
    edit(path, "## Prompt composition policy\n", "## Prompt composition policy\n\nDeveloper-only note.\n")
    source_bytes = path.read_bytes()
    observed = sha(path.read_text(encoding="utf-8"))
    drift = snapshot(checkout)

    assert manage.main(["--report"], root=checkout) == 0
    report = capsys.readouterr().out
    assert "SOURCE CHANGED / PROJECTED CONTENT UNCHANGED" in report
    assert "project_contract" in report and observed in report
    old_hash = before["project_contract"]["source_hash"]
    assert old_hash in report
    assert manage.main(["--check"], root=checkout) != 0
    streams = capsys.readouterr()
    assert "project_contract" in streams.out + streams.err
    assert snapshot(checkout) == drift

    assert manage.main(["--update"], root=checkout) == 0
    output = capsys.readouterr().out
    for resource in MAINTAINED:
        assert resource.name in output
        assert (checkout / resource).read_bytes() != drift[resource][0]
    before["project_contract"]["source_hash"] = observed
    assert entries(checkout) == before
    expected_manifest = drift[MANIFEST][0].replace(
        old_hash.encode(), observed.encode(), 1,
    )
    assert (checkout / MANIFEST).read_bytes() == expected_manifest
    assert path.read_bytes() == source_bytes

    after = snapshot(checkout)
    assert manage.main(["--update"], root=checkout) == 0
    check(checkout)
    assert snapshot(checkout) == after


def test_scientific_edit_requires_acknowledgement_of_current_diff(checkout, capsys):
    before = snapshot(checkout)
    before_entries = entries(checkout)
    label = "create_model_linear"
    path = source(checkout, label)
    edit(path, "## Units\n", "## Units\n\nReview test note about units.\n")
    assert manage.main(["--report"], root=checkout) == 0
    report = capsys.readouterr().out
    assert "PROJECTED CONTENT CHANGED — REVIEW REQUIRED" in report
    assert label in report and "Units" in report and "+Review test note about units." in report
    stale_ack = review_hash(report)

    assert manage.main(["--update"], root=checkout) != 0
    assert snapshot(checkout) == before
    edit(path, "Review test note about units.", "Reviewed final note about units.")
    assert manage.main(["--update", "--acknowledge", stale_ack], root=checkout) != 0
    assert snapshot(checkout) == before

    capsys.readouterr()
    assert manage.main(["--report"], root=checkout) == 0
    ack = review_hash(capsys.readouterr().out)
    assert ack != stale_ack
    assert manage.main(["--update", "--acknowledge", ack], root=checkout) == 0
    check(checkout)
    expected = before_entries[label]["body"].replace("## Units\n", "## Units\n\nReviewed final note about units.\n", 1)
    before_entries[label].update(body=expected, body_hash=sha(expected),
                                 source_hash=sha(path.read_text(encoding="utf-8")))
    assert entries(checkout) == before_entries


def test_unregistered_prompt_is_reported_without_installing_it(checkout, capsys):
    before = snapshot(checkout)
    path = Path(".github/prompts/unregistered-scientific.prompt.md")
    (checkout / path).write_bytes(b"## New scientific product family\n\nProposed guidance.\n")
    assert manage.main(["--report"], root=checkout) == 0
    report = capsys.readouterr().out
    assert "unregistered" in report.lower() and path.as_posix() in report
    assert manage.main(["--update"], root=checkout) == 0
    check(checkout)
    assert snapshot(checkout) == before


def test_explicit_new_family_and_removal_require_review(checkout, capsys):
    manifest = checkout / MANIFEST
    original = manifest.read_bytes()
    label = "new_scientific_prompt"
    path = ".github/prompts/new-scientific.prompt.md"
    body = "## Scientific instructions\n\nReviewed study guidance.\n"
    (checkout / path).write_bytes(body.encode())
    edit(manifest, "SOURCES = {\n",
         f'SOURCES = {{\n    "{label}": ("{path}", "{sha(body)}", ("Scientific instructions",)),\n')
    edit(manifest, "FAMILIES = {\n", f'FAMILIES = {{\n    "new_study": ("{label}",),\n')

    assert manage.main(["--report"], root=checkout) == 0
    report = capsys.readouterr().out
    assert "PROJECTED CONTENT CHANGED — REVIEW REQUIRED" in report
    assert label in report and "+## Scientific instructions" in report
    ack = review_hash(report)
    assert manage.main(["--update"], root=checkout) != 0
    assert label not in entries(checkout)
    assert manage.main(["--update", "--acknowledge", ack], root=checkout) == 0
    assert entries(checkout)[label]["body"] == body
    check(checkout)

    manifest.write_bytes(original)
    capsys.readouterr()
    assert manage.main(["--report"], root=checkout) == 0
    report = capsys.readouterr().out
    assert "PROJECTED CONTENT CHANGED — REVIEW REQUIRED" in report
    assert label in report and "-## Scientific instructions" in report
    assert manage.main(["--update", "--acknowledge", review_hash(report)], root=checkout) == 0
    assert label not in entries(checkout)
    check(checkout)


def test_shared_source_refreshes_every_registered_entry(checkout, capsys):
    path = source(checkout, "notebook_content")
    assert path == source(checkout, "notebook_edit")
    before = entries(checkout)
    edit(path, "## Notebook content policy\n",
         "## Notebook content policy\n\nReviewed note for the shared source.\n")
    observed = sha(path.read_text(encoding="utf-8"))
    assert manage.main(["--report"], root=checkout) == 0
    report = capsys.readouterr().out
    assert "notebook_content" in report and "notebook_edit" in report
    assert "SOURCE CHANGED / PROJECTED CONTENT UNCHANGED" in report
    assert "PROJECTED CONTENT CHANGED — REVIEW REQUIRED" in report
    assert manage.main(["--update", "--acknowledge", review_hash(report)], root=checkout) == 0
    check(checkout)
    assert (checkout / MANIFEST).read_text(encoding="utf-8").count(observed) == 2
    data = entries(checkout)
    assert data["notebook_content"]["source_hash"] == data["notebook_edit"]["source_hash"] == observed
    assert data["notebook_content"]["body_hash"] != before["notebook_content"]["body_hash"]
    assert data["notebook_edit"]["body_hash"] == before["notebook_edit"]["body_hash"]


@pytest.mark.parametrize("kind", ("heading-missing", "heading-ambiguous", "delimiter-ambiguous",
                                  "delimiter-order", "fence-open", "source-missing", "path-traversal",
                                  "path-drive", "path-backslash", "path-reserved", "family-entry-missing",
                                  "intent-entry-missing", "shared-hash-inconsistent"))
def test_invalid_input_fails_safely(checkout, kind, capsys):
    label = "create_model_linear"
    path = source(checkout, label)
    invalid_path = None
    if kind == "heading-missing":
        edit(path, "## Units\n", "## Unselected units\n")
    elif kind == "heading-ambiguous":
        edit(path, "## Units\n", "## Units\n\nDuplicate.\n\n## Units\n")
    elif kind == "fence-open":
        path.write_bytes(path.read_bytes() + b"\n```text\nOne unmatched fence.\n")
    elif kind.startswith("delimiter-"):
        label = "flow_study"
        path = source(checkout, label)
        if kind == "delimiter-ambiguous":
            edit(path, "Scope:\n", "Scope:\nScope:\n")
        else:
            spec = SPECS[label]
            path.write_bytes((spec[3] + "\n" + spec[2] + "late\n").encode("utf-8"))
    elif kind == "source-missing":
        path.unlink()
    elif kind.startswith("path-"):
        invalid_path = {
            "path-traversal": ".github/prompts/../../AGENTS.md",
            "path-drive": "C:/outside.prompt.md",
            "path-backslash": r".github\prompts\create-model-linear-spec.prompt.md",
            "path-reserved": ".github/prompts/NUL.prompt.md",
        }[kind]
        edit(checkout / MANIFEST, f'"{SPECS[label][0]}"', json.dumps(invalid_path))
    elif kind == "family-entry-missing":
        label = "modelspec_linear"
        edit(checkout / MANIFEST, '("create_model_linear",),', '("unknown_prompt_entry",),')
    elif kind == "intent-entry-missing":
        label = "module_extend_python"
        manifest = checkout / MANIFEST
        text = manifest.read_text(encoding="utf-8")
        start = text.index(f'    "{label}":')
        end = text.index('    "module_review_python":', start)
        manifest.write_bytes((text[:start] + text[end:]).encode("utf-8"))
    else:
        label = "notebook_content"
        edit(checkout / MANIFEST, SPECS[label][1], "0" * 64)

    before = snapshot(checkout)
    for mode in ("--report", "--check", "--update"):
        assert manage.main([mode], root=checkout) != 0
        streams = capsys.readouterr()
        diagnostics = (invalid_path or label,)
        if kind == "shared-hash-inconsistent":
            diagnostics = (SPECS[label][0], label) if mode == "--check" else (SPECS[label][0],)
        assert any(diagnostic in streams.out + streams.err for diagnostic in diagnostics)
        assert snapshot(checkout) == before


@pytest.mark.parametrize("resource", [PROJECTION, PIN])
def test_tampered_generated_resources_fail_closed(checkout, resource):
    path = checkout / resource
    path.write_bytes(path.read_bytes() + b"\n")
    before = snapshot(checkout)
    for mode in ("--report", "--check", "--update"):
        assert manage.main([mode], root=checkout) != 0
        assert snapshot(checkout) == before


def test_report_rejects_executable_recipe_statement_without_running_it(checkout, capsys):
    path = checkout / MANIFEST
    sentinel = checkout / "report-must-not-create"
    path.write_bytes(path.read_bytes() + f"open({str(sentinel)!r}, 'w').close()\n".encode())
    assert manage.main(["--report"], root=checkout) != 0
    assert "unsupported_manifest_statement" in capsys.readouterr().err
    assert not sentinel.exists()


def test_body_hash_is_checked_even_with_matching_global_pin(checkout):
    path = checkout / PROJECTION
    projection = json.loads(path.read_bytes())
    projection["entries"]["project_contract"]["body"] += "Artificial content.\n"
    data = (json.dumps(projection, sort_keys=True, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    path.write_bytes(data)
    (checkout / PIN).write_bytes(pin_bytes(data))
    before = snapshot(checkout)
    for mode in ("--check", "--update"):
        assert manage.main([mode], root=checkout) != 0
        assert snapshot(checkout) == before


def test_failed_replacement_restores_every_resource(checkout, monkeypatch):
    edit(source(checkout, "project_contract"), "## Prompt composition policy\n",
         "## Prompt composition policy\n\nDeveloper-only note.\n")
    before = {path: (checkout / path).read_bytes() for path in MAINTAINED}
    original_paths = set(checkout.rglob("*"))
    replace = os.replace
    destinations = {checkout / path for path in MAINTAINED}
    replaced = []
    failed = []

    def fail_last_once(src, dst):
        dst = Path(dst)
        if dst in destinations and len(replaced) == 2 and not failed:
            failed.append(dst)
            raise OSError("simulated Windows replacement failure")
        replace(src, dst)
        if dst in destinations:
            replaced.append(dst)

    with monkeypatch.context() as patch:
        patch.setattr(os, "replace", fail_last_once)
        assert manage.main(["--update"], root=checkout) != 0
    assert set(replaced[:2] + failed) == destinations
    assert {path: (checkout / path).read_bytes() for path in MAINTAINED} == before
    assert set(checkout.rglob("*")) == original_paths
    assert manage.main(["--update"], root=checkout) == 0
    check(checkout)


def test_rollback_preserves_concurrent_manifest_save(checkout, monkeypatch, capsys):
    edit(source(checkout, "project_contract"), "## Prompt composition policy\n",
         "## Prompt composition policy\n\nDeveloper-only note.\n")
    before = snapshot(checkout)
    manifest = checkout / MANIFEST
    concurrent_save = {}
    replace = os.replace

    def save_manifest_and_fail_on_pin(src, dst):
        dst = Path(dst)
        if dst == checkout / PIN:
            raise OSError("simulated Windows replacement failure")
        replace(src, dst)
        if dst == manifest:
            data = dst.read_bytes() + b"\n# Concurrent editor save.\n"
            dst.write_bytes(data)
            concurrent_save[dst] = data

    with monkeypatch.context() as patch:
        patch.setattr(os, "replace", save_manifest_and_fail_on_pin)
        assert manage.main(["--update"], root=checkout) != 0
    assert "prompt_projection_rollback_incomplete:prompt_manifest.py" in capsys.readouterr().err
    assert manifest.read_bytes() == concurrent_save[manifest]
    for path in (PROJECTION, PIN):
        assert (checkout / path).read_bytes() == before[path][0]
    lock = checkout / PACKAGE / manage.LOCK
    assert (lock / f"{manifest.name}.before").read_bytes() == before[MANIFEST][0]
    assert manage.main(["--check"], root=checkout) != 0
    assert "unsafe_or_locked_projection_directory" in capsys.readouterr().err
    assert manifest.read_bytes() == concurrent_save[manifest]


def test_windows_line_endings_do_not_change_source_identity(checkout, capsys):
    for name in {spec[0] for spec in SPECS.values()}:
        path = checkout / name
        text = path.read_bytes().replace(b"\r\n", b"\n")
        path.write_bytes(text.replace(b"\n", b"\r\n"))
    before = snapshot(checkout)
    assert manage.main(["--report"], root=checkout) == 0
    assert "SOURCE CHANGED" not in capsys.readouterr().out
    assert manage.main(["--update"], root=checkout) == 0
    check(checkout)
    assert snapshot(checkout) == before
