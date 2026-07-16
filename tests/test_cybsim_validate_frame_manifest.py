from __future__ import annotations

import builtins
import copy
import datetime as dt
import hashlib
import importlib
import json
import sys
from pathlib import Path

import pytest

from tools.agent import _cybsim_common as common
from tools.agent import cybsim_validate_frame_manifest as tool
from tools.agent._common import AgentToolError

pytestmark = pytest.mark.sandbox


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _minimal_roots(tmp_path: Path) -> tuple[Path, Path]:
    repo_root = tmp_path / "PyxCybSim"
    cybsim_root = tmp_path / "ExternalCybSim"
    repo_root.mkdir()
    cybsim_root.mkdir()
    _write(repo_root / "pyproject.toml", "[project]\nname='demo'\n")
    _write(cybsim_root / "package.mo", "within;\npackage CybSim\nend CybSim;\n")
    return repo_root, cybsim_root


def _fake_git_collector(repo_root: Path, cybsim_root: Path):
    repo_resolved = repo_root.resolve(strict=False)
    cybsim_resolved = cybsim_root.resolve(strict=False)

    def collect(path: Path):
        resolved = path.resolve(strict=False)
        root = repo_resolved if resolved == repo_resolved else cybsim_resolved
        return common.GitIdentity(
            root=root,
            branch="main" if root == repo_resolved else "workingMPV",
            head="abc123" if root == repo_resolved else "def456",
            status_short=(),
        )

    return collect


def _declaration(restriction: str, name: str) -> list[str]:
    if restriction == "type":
        return [f"  type {name} = Real;"]
    return [f"  {restriction} {name}", f"  end {name};"]


def _write_inventory_fixture(
    repo_root: Path,
    cybsim_root: Path,
) -> tuple[Path, dict]:
    restrictions = ("block", "class", "model", "record", "type")
    evidence_labels = ("CURRENT_IMPLEMENTATION", "PARTIAL_SCAFFOLDING", "PENDING")
    frames: list[dict] = []
    node_serial = 0
    for frame_index in range(17):
        frame_name = f"Frame{frame_index:02d}"
        frame_path = f"CybSim.Test.{frame_name}"
        relative_source = f"Test/{frame_name}.mo"
        node_count = 8 if frame_index < 14 else 7
        lines = ["within CybSim.Test;", f"package {frame_name}"]
        classes: list[dict] = []
        for local_index in range(node_count):
            node_name = f"Node{node_serial:03d}"
            node_path = f"{frame_path}.{node_name}"
            restriction = restrictions[node_serial % len(restrictions)]
            line_number = len(lines) + 1
            lines.extend(_declaration(restriction, node_name))
            node = {
                "path": node_path,
                "restriction": restriction,
                "visibility": "protected" if node_serial % 4 == 0 else "public",
                "partial": bool(node_serial % 11 == 0),
                "inherits": (
                    ["enumeration(A,B)"]
                    if restriction == "type"
                    else (
                        ["CybSim.ModelBuilding.Interfaces.pbpkSingle"] if local_index == 0 else []
                    )
                ),
                "redeclares": [f"carrier={frame_path}.Node{node_serial + 1:03d}"]
                if local_index == 0
                else [],
                "instantiatedBy": [f"{frame_path}.Node{node_serial + 2:03d}"]
                if local_index == 0 and node_count >= 3
                else (["all scientific models"] if local_index == 1 else []),
                "executable": restriction in {"block", "model"},
                "guiRole": f"Declared GUI role for {node_name}.",
                "evidenceLabel": evidence_labels[node_serial % len(evidence_labels)],
                "source": f"{relative_source}:{line_number}",
            }
            if local_index == 0:
                node["instantiatesNestedClasses"] = [f"{frame_path}.Node{node_serial + 1:03d}"]
            classes.append(node)
            node_serial += 1
        helper_line = len(lines) + 1
        lines.extend(["  function helper", "  end helper;", f"end {frame_name};"])
        _write(cybsim_root / relative_source, "\n".join(lines) + "\n")
        frame = {
            "path": frame_path,
            "source": relative_source,
            "restriction": "package",
            "visibility": "public",
            "inherits": ["CybSim.ModelBuilding.Icons.modelsFrame"],
            "earliestGit": {
                "commit": f"commit-{frame_index}",
                "date": "2020-01-01",
            },
            "classes": classes,
        }
        if frame_index == 0:
            frame["analyticRecProtectedFunctions"] = [
                {
                    "path": f"{frame_path}.helper",
                    "restriction": "function",
                    "visibility": "protected",
                    "source": f"{relative_source}:{helper_line}",
                }
            ]
        frames.append(frame)
    assert node_serial == 133
    payload = {
        "schema": tool.COMPATIBLE_INVENTORY_SCHEMA,
        "phase": "Book roadmap Phase 8R1",
        "generatedOn": "2026-07-16",
        "liveSource": {
            "repository": "CybSim",
            "branch": "workingMPV",
            "head": "def456",
            "statusAtAuditStart": "clean",
            "pantelidesStatus": "PANTELIDES_BLOCKER_RESOLVED_BY_AUTHOR_COMMIT",
        },
        "counts": {
            "testFrames": 17,
            "papersPbpkFrames": 0,
            "papersLbioFrames": 0,
        },
        "chronologyPolicy": "Use Git history, never package.order.",
        "frames": frames,
        "nonFramePackages": [
            {
                "path": "CybSim.UseCases.Papers.LBio",
                "status": "PARTIAL_SCAFFOLDING",
            }
        ],
        "guiBoundary": {
            "sourceSupported": ["Diagram annotations"],
            "requiresAuthorReview": ["Inherited diagram preservation"],
            "evidenceLabel": "REQUIRES_AUTHOR_GUI_REVIEW",
        },
    }
    manifest_path = repo_root / "frame_inventory.json"
    _write(manifest_path, json.dumps(payload, indent=2))
    return manifest_path, payload


def _rewrite_manifest(path: Path, payload: dict) -> None:
    _write(path, json.dumps(payload, indent=2))


def _run(
    *,
    repo_root: Path,
    cybsim_root: Path,
    manifest_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    run_id: str,
) -> tuple[int, dict]:
    monkeypatch.setattr(
        tool,
        "collect_git_identity",
        _fake_git_collector(repo_root, cybsim_root),
    )
    return tool.run_frame_manifest_validation(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        manifest_path=manifest_path,
        run_id=run_id,
        json_out=None,
        now=dt.datetime(2026, 1, 2, 3, 4, 5),
    )


def test_frame_manifest_module_imports_without_ompython(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sys.modules.pop("tools.agent.cybsim_validate_frame_manifest", None)
    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "OMPython" or name.startswith("OMPython."):
            raise AssertionError("frame manifest import attempted to import OMPython")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)
    importlib.import_module("tools.agent.cybsim_validate_frame_manifest")


def test_compatibility_import_preserves_17_frames_133_nodes_and_extensions(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _minimal_roots(tmp_path)
    manifest_path, _ = _write_inventory_fixture(repo_root, cybsim_root)

    exit_code, report = _run(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        manifest_path=manifest_path,
        monkeypatch=monkeypatch,
        run_id="compatibility",
    )

    assert exit_code == 0
    assert report["status"] == "PASS"
    validation = report["frame_manifest_validation"]
    assert validation["schema_version"] == tool.MANIFEST_SCHEMA_VERSION
    assert validation["source_schema"] == tool.COMPATIBLE_INVENTORY_SCHEMA
    assert validation["compatibility_import"] is True
    assert validation["counts"]["frames"] == 17
    assert validation["counts"]["nodes"] == 133
    assert validation["counts"]["verified_anchors"] == 150
    assert validation["counts"]["verified_extension_anchors"] == 1
    assert validation["counts"]["source_files"] == 17
    manifest = validation["manifest"]
    all_nodes = [node for frame in manifest["frames"] for node in frame["nested_classes"]]
    assert len({node["path"] for node in all_nodes}) == 133
    assert {"block", "class", "model", "record", "type"} <= {
        node["restriction"] for node in all_nodes
    }
    assert {"public", "protected"} <= {node["visibility"] for node in all_nodes}
    assert "chronologyPolicy" in manifest["source_inventory"]["extensions"]
    assert "nonFramePackages" in manifest["source_inventory"]["extensions"]
    assert "guiBoundary" in manifest["source_inventory"]["extensions"]
    assert "earliestGit" in manifest["frames"][0]["extensions"]
    assert "analyticRecProtectedFunctions" in manifest["frames"][0]["extensions"]
    assert "instantiatesNestedClasses" in manifest["frames"][0]["nested_classes"][0]["extensions"]
    assert manifest["frames"][0]["ontology"]["state"] == "UNRESOLVED"
    assert manifest["frames"][0]["applications"]["state"] == "UNRESOLVED"
    assert validation["unresolved_summary"]["state"] == "UNRESOLVED"
    assert validation["tutorial_authority"]["authoritative"] is False
    assert validation["tutorial_authority"]["evidence_label"] == "SUPERSEDED_GENERATED_TUTORIAL"
    for source in validation["source_files"]:
        raw = Path(source["resolved_path"]).read_bytes()
        assert source["sha256"] == hashlib.sha256(raw).hexdigest()
    assert Path(report["artifacts"]["json_report"]).is_file()
    assert Path(report["artifacts"]["log"]).is_file()
    assert not common.is_path_inside(Path(report["artifacts"]["json_report"]), cybsim_root)


def test_native_manifest_round_trip_enforces_declared_source_hash(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _minimal_roots(tmp_path)
    inventory_path, _ = _write_inventory_fixture(repo_root, cybsim_root)
    exit_code, imported_report = _run(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        manifest_path=inventory_path,
        monkeypatch=monkeypatch,
        run_id="native-source",
    )
    assert exit_code == 0
    native = copy.deepcopy(imported_report["frame_manifest_validation"]["manifest"])
    native_path = repo_root / "native_frame_manifest.json"
    _rewrite_manifest(native_path, native)

    exit_code, native_report = _run(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        manifest_path=native_path,
        monkeypatch=monkeypatch,
        run_id="native-round-trip",
    )
    assert exit_code == 0
    assert native_report["frame_manifest_validation"]["compatibility_import"] is False
    assert native_report["frame_manifest_validation"]["counts"]["nodes"] == 133

    stale = copy.deepcopy(native)
    stale["frames"][0]["source_hash_at_validation"] = "0" * 64
    stale_path = repo_root / "stale_native_frame_manifest.json"
    _rewrite_manifest(stale_path, stale)
    exit_code, stale_report = _run(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        manifest_path=stale_path,
        monkeypatch=monkeypatch,
        run_id="native-stale-hash",
    )
    assert exit_code == 2
    assert stale_report["diagnostics"][-1]["code"] == "SOURCE_HASH_MISMATCH"


def test_native_source_anchor_symbol_must_equal_path_leaf(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _minimal_roots(tmp_path)
    inventory_path, _ = _write_inventory_fixture(repo_root, cybsim_root)
    exit_code, imported_report = _run(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        manifest_path=inventory_path,
        monkeypatch=monkeypatch,
        run_id="native-symbol-source",
    )
    assert exit_code == 0
    native = copy.deepcopy(imported_report["frame_manifest_validation"]["manifest"])
    native["frames"][0]["nested_classes"][0]["source_anchor"]["symbol"] = "DifferentSymbol"
    native_path = repo_root / "native_symbol_mismatch.json"
    _rewrite_manifest(native_path, native)

    exit_code, report = _run(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        manifest_path=native_path,
        monkeypatch=monkeypatch,
        run_id="native-symbol-mismatch",
    )

    assert exit_code == 2
    assert report["diagnostics"][-1]["code"] == "SOURCE_ANCHOR_SYMBOL_MISMATCH"


@pytest.mark.parametrize(
    ("mutation", "expected_code"),
    [
        ("duplicate", "DUPLICATE_PATH"),
        ("dangling", "DANGLING_EDGE"),
        ("evidence", "INVALID_EVIDENCE_LABEL"),
        ("fq_path", "INVALID_MODELICA_PATH"),
        ("head", "LIVE_HEAD_MISMATCH"),
        ("escape", "SOURCE_PATH_ESCAPE"),
        ("anchor", "SOURCE_ANCHOR_MISMATCH"),
    ],
)
def test_invalid_manifest_claims_fail_with_typed_diagnostic(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    mutation: str,
    expected_code: str,
) -> None:
    repo_root, cybsim_root = _minimal_roots(tmp_path)
    manifest_path, original = _write_inventory_fixture(repo_root, cybsim_root)
    payload = copy.deepcopy(original)
    first = payload["frames"][0]["classes"][0]
    if mutation == "duplicate":
        payload["frames"][0]["classes"][1]["path"] = first["path"]
    elif mutation == "dangling":
        first["instantiatesNestedClasses"] = ["CybSim.Test.Frame00.DoesNotExist"]
    elif mutation == "evidence":
        first["evidenceLabel"] = "UNDEFINED_LABEL"
    elif mutation == "fq_path":
        first["path"] = "CybSim.Test.Frame00.Invalid-Node"
    elif mutation == "head":
        payload["liveSource"]["head"] = "older-head"
    elif mutation == "escape":
        first["source"] = "../Outside.mo:1"
    elif mutation == "anchor":
        first["source"] = "Test/Frame00.mo:1"
    _rewrite_manifest(manifest_path, payload)

    exit_code, report = _run(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        manifest_path=manifest_path,
        monkeypatch=monkeypatch,
        run_id=f"invalid-{mutation}",
    )

    assert exit_code == 2
    assert report["status"] == "SOURCE_ERROR"
    assert report["diagnostics"][-1]["code"] == expected_code


@pytest.mark.parametrize(
    "false_declaration",
    (
        "// {restriction} {symbol}",
        'annotation(Documentation(info="{restriction} {symbol}"));',
    ),
)
def test_comment_or_annotation_string_cannot_satisfy_source_anchor(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    false_declaration: str,
) -> None:
    repo_root, cybsim_root = _minimal_roots(tmp_path)
    manifest_path, payload = _write_inventory_fixture(repo_root, cybsim_root)
    first = payload["frames"][0]["classes"][0]
    symbol = first["path"].rsplit(".", 1)[-1]
    source_path = cybsim_root / "Test" / "Frame00.mo"
    source_text = source_path.read_text(encoding="utf-8")
    false_line = false_declaration.format(
        restriction=first["restriction"],
        symbol=symbol,
    )
    anchor_line = len(source_text.splitlines()) + 1
    _write(source_path, source_text + false_line + "\n")
    first["source"] = f"Test/Frame00.mo:{anchor_line}"
    _rewrite_manifest(manifest_path, payload)

    exit_code, report = _run(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        manifest_path=manifest_path,
        monkeypatch=monkeypatch,
        run_id="false-source-anchor",
    )

    assert exit_code == 2
    assert report["diagnostics"][-1]["code"] == "SOURCE_ANCHOR_MISMATCH"


def test_empty_not_applicable_and_unresolved_claims_are_distinct() -> None:
    audited_empty = tool.normalize_claim_section(
        {"state": "AUDITED_EMPTY", "items": []},
        label="audited_empty",
    )
    not_applicable = tool.normalize_claim_section(
        {"state": "NOT_APPLICABLE", "items": []},
        label="not_applicable",
    )
    unresolved = tool.normalize_claim_section(
        {"state": "UNRESOLVED", "items": []},
        label="unresolved",
    )

    assert audited_empty["state"] == "AUDITED_EMPTY"
    assert not_applicable["state"] == "NOT_APPLICABLE"
    assert unresolved["state"] == "UNRESOLVED"
    assert len({audited_empty["state"], not_applicable["state"], unresolved["state"]}) == 3
    with pytest.raises(tool.FrameManifestSchemaError, match="use AUDITED_EMPTY"):
        tool.normalize_claim_section(
            {"state": "DECLARED", "items": []},
            label="ambiguous",
        )


def test_evidence_domains_cannot_be_conflated() -> None:
    with pytest.raises(tool.FrameManifestValidationError) as exc_info:
        tool.validate_evidence_record(
            {
                "domain": "gui",
                "verification_mode": "existing_runtime_report_imported",
                "evidence_label": "EXISTING_RUNTIME_EVIDENCE",
                "status": "PASS",
            },
            label="gui_evidence",
        )

    assert exc_info.value.code == "EVIDENCE_DOMAIN_CONFLATION"
    manual = tool.validate_evidence_record(
        {
            "domain": "manual",
            "verification_mode": "manual_author_review",
            "evidence_label": "REQUIRES_AUTHOR_GUI_REVIEW",
            "status": "REQUIRES_AUTHOR_GUI_REVIEW",
        },
        label="manual_review",
    )
    assert manual["domain"] == "manual"
    assert manual["status"] == "REQUIRES_AUTHOR_GUI_REVIEW"


def test_superseded_generated_tutorial_cannot_be_current_authority(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _minimal_roots(tmp_path)
    manifest_path, payload = _write_inventory_fixture(repo_root, cybsim_root)
    payload["tutorialAuthority"] = {
        "path": "CybSim.UseCases.Tutorial",
        "authoritative": True,
        "evidenceLabel": "CURRENT_IMPLEMENTATION",
        "status": "CURRENT_IMPLEMENTATION",
    }
    _rewrite_manifest(manifest_path, payload)

    exit_code, report = _run(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        manifest_path=manifest_path,
        monkeypatch=monkeypatch,
        run_id="tutorial-authority",
    )

    assert exit_code == 2
    assert report["diagnostics"][-1]["code"] == "SUPERSEDED_TUTORIAL_AUTHORITY"


def test_report_output_inside_cybsim_is_rejected(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _minimal_roots(tmp_path)
    manifest_path, _ = _write_inventory_fixture(repo_root, cybsim_root)
    monkeypatch.setattr(
        tool,
        "collect_git_identity",
        _fake_git_collector(repo_root, cybsim_root),
    )

    with pytest.raises(AgentToolError, match="inside the independent CybSim"):
        tool.run_frame_manifest_validation(
            repo_root=repo_root,
            cybsim_root=cybsim_root,
            manifest_path=manifest_path,
            run_id="unsafe-output",
            json_out=cybsim_root / "report.json",
            now=dt.datetime(2026, 1, 2, 3, 4, 5),
        )


def test_main_emits_status_paths_and_counts(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    repo_root, cybsim_root = _minimal_roots(tmp_path)
    manifest_path, _ = _write_inventory_fixture(repo_root, cybsim_root)
    monkeypatch.setattr(tool, "find_repo_root", lambda: repo_root)
    monkeypatch.setattr(
        tool,
        "collect_git_identity",
        _fake_git_collector(repo_root, cybsim_root),
    )

    code = tool.main(
        [
            "--manifest",
            str(manifest_path),
            "--cybsim-root",
            str(cybsim_root),
            "--run-id",
            "cli",
        ]
    )

    output = capsys.readouterr().out
    assert code == 0
    assert "STATUS=PASS" in output
    assert "EXIT_CODE=0" in output
    assert "JSON_REPORT=" in output
    assert "LOG=" in output
    assert "FRAME_COUNT=17" in output
    assert "NODE_COUNT=133" in output
