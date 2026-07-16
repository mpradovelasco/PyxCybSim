from __future__ import annotations

import builtins
import datetime as dt
import importlib
import json
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest

from tools.agent import _cybsim_common as common
from tools.agent import cybsim_validate_campaign as tool
from tools.agent._common import AgentToolError

pytestmark = pytest.mark.sandbox

_NOW = dt.datetime(2026, 1, 2, 3, 4, 5)
_PYX_HEAD = "pyx-head"
_CYBSIM_HEAD = "cybsim-head"
_HISTORICAL_HEAD = "historical-cybsim-head"

_DEFAULT_DOMAINS = {
    "frame_manifest": "frame_static",
    "env": "source_provenance",
    "source_context": "source_provenance",
    "class": "class_package_structural",
    "package": "class_package_structural",
    "matrix": "runtime",
    "documentary_import": "documentary_note",
    "manual_import": "manual_author_review",
}


def _write_minimal_roots(tmp_path: Path) -> tuple[Path, Path]:
    repo_root = tmp_path / "PyxCybSim"
    cybsim_root = tmp_path / "ExternalCybSim"
    repo_root.mkdir()
    cybsim_root.mkdir()
    (repo_root / "pyproject.toml").write_text(
        "[project]\nname='campaign-test'\n",
        encoding="utf-8",
    )
    (cybsim_root / "package.mo").write_text(
        "within;\npackage CybSim end CybSim;\n",
        encoding="utf-8",
    )
    return repo_root, cybsim_root


def _fake_git_collector(repo_root: Path, cybsim_root: Path):
    repo_resolved = repo_root.resolve(strict=False)
    cybsim_resolved = cybsim_root.resolve(strict=False)

    def collect(path: Path) -> common.GitIdentity:
        resolved = path.resolve(strict=False)
        if resolved == repo_resolved:
            return common.GitIdentity(
                root=repo_resolved,
                branch="main",
                head=_PYX_HEAD,
                status_short=(),
            )
        return common.GitIdentity(
            root=cybsim_resolved,
            branch="workingMPV",
            head=_CYBSIM_HEAD,
            status_short=(),
        )

    return collect


def _gate(
    gate_id: str,
    *,
    worker: str = "env",
    evidence_domain: str | None = None,
    required: bool = True,
    independent: bool = True,
    depends_on: list[str] | None = None,
    request: Mapping[str, Any] | None = None,
    statuses: list[str] | None = None,
    exit_codes: list[int] | None = None,
    matrix_entries: Mapping[str, list[str]] | None = None,
    provenance_mode: str = "current",
    provenance_head: str = _CYBSIM_HEAD,
) -> dict[str, Any]:
    expected_outcome: dict[str, Any] = {
        "statuses": list(statuses or ["PASS"]),
    }
    if exit_codes is not None:
        expected_outcome["exit_codes"] = list(exit_codes)
    if matrix_entries is not None:
        expected_outcome["matrix_entries"] = dict(matrix_entries)
    return {
        "gate_id": gate_id,
        "evidence_domain": evidence_domain or _DEFAULT_DOMAINS[worker],
        "worker": worker,
        "required": required,
        "independent": independent,
        "depends_on": list(depends_on or []),
        "request": dict(request or {}),
        "expected_outcome": expected_outcome,
        "frame_nodes": [f"CybSim.Test.{gate_id}"],
        "provenance": {
            "mode": provenance_mode,
            "cybsim_head": provenance_head,
        },
    }


def _campaign_payload(
    cybsim_root: Path,
    gates: list[dict[str, Any]],
    *,
    branch: str = "workingMPV",
    head: str = _CYBSIM_HEAD,
) -> dict[str, Any]:
    return {
        "schema_version": tool.CAMPAIGN_SCHEMA_VERSION,
        "campaign_id": "unit-campaign",
        "live_source": {
            "root": str(cybsim_root),
            "branch": branch,
            "head": head,
        },
        "policies": {
            tool.POLICY_CONTINUE: True,
            tool.POLICY_STRICT_AGGREGATE: True,
        },
        "gates": gates,
    }


def _write_json(path: Path, payload: Mapping[str, Any]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return path


def _write_campaign(
    repo_root: Path,
    cybsim_root: Path,
    gates: list[dict[str, Any]],
    *,
    branch: str = "workingMPV",
    head: str = _CYBSIM_HEAD,
) -> Path:
    return _write_json(
        repo_root / "campaign.json",
        _campaign_payload(
            cybsim_root,
            gates,
            branch=branch,
            head=head,
        ),
    )


def _status_exit(status: str) -> int:
    return {
        "PASS": 0,
        "SKIP_UNAVAILABLE": 0,
        "PENDING": 0,
        "REQUIRES_AUTHOR_GUI_REVIEW": 0,
        "NO_EVIDENCE": 2,
        "SOURCE_ERROR": 2,
        "FAIL": 2,
    }.get(status, 4)


def _fake_worker_runner(
    calls: list[str],
    *,
    statuses: Mapping[str, str] | None = None,
    heads: Mapping[str, str] | None = None,
    entry_statuses: Mapping[str, Mapping[str, str]] | None = None,
    process_exit_codes: Mapping[str, int] | None = None,
    report_exit_codes: Mapping[str, int] | None = None,
    timed_out_gates: set[str] | None = None,
):
    statuses = statuses or {}
    heads = heads or {}
    entry_statuses = entry_statuses or {}
    process_exit_codes = process_exit_codes or {}
    report_exit_codes = report_exit_codes or {}
    timed_out_gates = timed_out_gates or set()

    def runner(**kwargs: Any) -> tool.WorkerProcess:
        gate: tool.CampaignGate = kwargs["gate"]
        command = tuple(kwargs["command"])
        calls.append(gate.gate_id)
        json_path = Path(command[command.index("--json-out") + 1])
        log_path = json_path.with_suffix(".worker.log")
        status = statuses.get(gate.gate_id, "PASS")
        report_exit_code = report_exit_codes.get(
            gate.gate_id,
            _status_exit(status),
        )
        process_exit_code = process_exit_codes.get(
            gate.gate_id,
            report_exit_code,
        )
        cybsim_head = heads.get(gate.gate_id, gate.provenance.cybsim_head)
        report: dict[str, Any] = {
            "schema_version": common.REPORT_SCHEMA_VERSION,
            "tool": f"fake_{gate.worker}",
            "status": status,
            "exit_code": report_exit_code,
            "started_at": "2026-01-02T03:04:05",
            "finished_at": "2026-01-02T03:04:06",
            "git": {
                "pyxcybsim": {"head": _PYX_HEAD},
                "cybsim": {"head": cybsim_head},
            },
            "commands": [
                {
                    "expression": ["fixed-worker", gate.worker],
                    "exit_code": report_exit_code,
                }
            ],
            "artifacts": {
                "json_report": str(json_path),
                "log": str(log_path),
                "marker": f"artifact-{gate.gate_id}",
            },
            "diagnostics": [
                {
                    "code": "FAKE_WORKER_NOTE",
                    "severity": "warning",
                    "message": gate.gate_id,
                }
            ],
        }
        if gate.gate_id in entry_statuses:
            report["matrix_validation"] = {
                "entries": [
                    {"id": entry_id, "status": entry_status}
                    for entry_id, entry_status in entry_statuses[gate.gate_id].items()
                ]
            }
        _write_json(json_path, report)
        log_path.write_text(f"worker={gate.gate_id}\n", encoding="utf-8")
        stdout = (
            f"STATUS={status}\n"
            f"EXIT_CODE={report_exit_code}\n"
            f"JSON_REPORT={json_path}\n"
            f"LOG={log_path}\n"
        )
        return tool.WorkerProcess(
            exit_code=process_exit_code,
            stdout=stdout,
            stderr=f"stderr-{gate.gate_id}",
            timed_out=gate.gate_id in timed_out_gates,
        )

    return runner


def _run_campaign(
    monkeypatch: pytest.MonkeyPatch,
    *,
    repo_root: Path,
    cybsim_root: Path,
    campaign_path: Path,
    worker_runner: tool.WorkerRunner,
    json_out: str | None = None,
) -> tuple[int, dict[str, Any]]:
    monkeypatch.setattr(
        tool,
        "collect_git_identity",
        _fake_git_collector(repo_root, cybsim_root),
    )
    return tool.run_campaign(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        campaign_path=campaign_path,
        run_id="campaign-test",
        json_out=json_out,
        worker_runner=worker_runner,
        now=_NOW,
    )


def _import_report(
    path: Path,
    *,
    status: str,
    exit_code: int,
    cybsim_head: str,
) -> Path:
    return _write_json(
        path,
        {
            "schema_version": common.REPORT_SCHEMA_VERSION,
            "tool": "accepted_evidence",
            "status": status,
            "exit_code": exit_code,
            "git": {
                "pyxcybsim": {"head": _PYX_HEAD},
                "cybsim": {"head": cybsim_head},
            },
            "artifacts": {
                "json_report": str(path),
                "log": str(path.with_suffix(".log")),
            },
            "commands": [{"expression": ["accepted", "evidence"]}],
            "diagnostics": [],
        },
    )


def test_module_import_does_not_require_ompython(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original_import = builtins.__import__

    def guarded_import(
        name: str,
        globals: Mapping[str, Any] | None = None,
        locals: Mapping[str, Any] | None = None,
        fromlist: tuple[str, ...] = (),
        level: int = 0,
    ):
        if name == "OMPython" or name.startswith("OMPython."):
            raise AssertionError("campaign module imported OMPython")
        return original_import(name, globals, locals, fromlist, level)

    monkeypatch.setattr(builtins, "__import__", guarded_import)
    reloaded = importlib.reload(sys.modules[tool.__name__])
    assert reloaded.CAMPAIGN_SCHEMA_VERSION == "cybsim-validation-campaign-v1"


def test_schema_rejects_arbitrary_commands_and_false_policies(
    tmp_path: Path,
) -> None:
    _, cybsim_root = _write_minimal_roots(tmp_path)
    command_payload = _campaign_payload(
        cybsim_root,
        [
            _gate(
                "unsafe",
                request={"command": "echo unsafe"},
            )
        ],
    )
    command_path = _write_json(tmp_path / "unsafe.json", command_payload)
    with pytest.raises(ValueError, match="rejects arbitrary command"):
        tool.load_campaign(command_path)

    policy_payload = _campaign_payload(cybsim_root, [_gate("env")])
    policy_payload["policies"][tool.POLICY_CONTINUE] = False
    policy_path = _write_json(tmp_path / "policy.json", policy_payload)
    with pytest.raises(ValueError, match="must both be true"):
        tool.load_campaign(policy_path)

    bundle_write_payload = _campaign_payload(
        cybsim_root,
        [
            _gate(
                "bundle_write",
                worker="source_context",
                request={"build_if_missing": True},
            )
        ],
    )
    bundle_write_path = _write_json(
        tmp_path / "bundle-write.json",
        bundle_write_payload,
    )
    with pytest.raises(ValueError, match="source bundles are read-only"):
        tool.load_campaign(bundle_write_path)


def test_schema_rejects_forward_dependencies(tmp_path: Path) -> None:
    _, cybsim_root = _write_minimal_roots(tmp_path)
    campaign_path = _write_json(
        tmp_path / "forward.json",
        _campaign_payload(
            cybsim_root,
            [
                _gate(
                    "dependent",
                    independent=False,
                    depends_on=["later"],
                ),
                _gate("later"),
            ],
        ),
    )
    with pytest.raises(ValueError, match="must reference an earlier gate"):
        tool.load_campaign(campaign_path)


def test_failure_blocks_only_explicit_dependents_and_preserves_evidence(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    manifest = _write_json(repo_root / "frame.json", {"placeholder": True})
    campaign_path = _write_campaign(
        repo_root,
        cybsim_root,
        [
            _gate("source_failure"),
            _gate(
                "frame_pass",
                worker="frame_manifest",
                request={"manifest": str(manifest)},
                exit_codes=[0],
            ),
            _gate(
                "blocked_class",
                worker="class",
                independent=False,
                depends_on=["source_failure"],
                request={"class": "CybSim.Test.Blocked"},
                exit_codes=[0],
            ),
            _gate(
                "later_package",
                worker="package",
                request={"package": "CybSim.Test"},
                exit_codes=[0],
            ),
        ],
    )
    calls: list[str] = []
    exit_code, report = _run_campaign(
        monkeypatch,
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        campaign_path=campaign_path,
        worker_runner=_fake_worker_runner(
            calls,
            statuses={"source_failure": "SOURCE_ERROR"},
        ),
    )

    assert exit_code == common.EXIT_CODES[common.STATUS_SOURCE_ERROR]
    campaign = report["campaign_validation"]
    assert campaign["schema_version"] == tool.CAMPAIGN_REPORT_SCHEMA_VERSION
    assert campaign["campaign_schema_version"] == tool.CAMPAIGN_SCHEMA_VERSION
    assert calls == ["source_failure", "frame_pass", "later_package"]
    assert [gate["gate_id"] for gate in campaign["gates"]] == [
        "source_failure",
        "frame_pass",
        "blocked_class",
        "later_package",
    ]
    assert [gate["status"] for gate in campaign["gates"]] == [
        tool.GATE_FAIL,
        tool.GATE_PASS,
        tool.GATE_BLOCKED,
        tool.GATE_PASS,
    ]

    frame_gate = campaign["gates"][1]
    assert frame_gate["command"][0] == sys.executable
    assert frame_gate["exit_code"] == 0
    assert frame_gate["json_report"].endswith("worker_report.json")
    assert frame_gate["log"].endswith(".worker.log")
    assert frame_gate["artifacts"]["marker"] == "artifact-frame_pass"
    assert frame_gate["git"]["cybsim"]["head"] == _CYBSIM_HEAD
    assert frame_gate["worker_commands"][0]["expression"] == [
        "fixed-worker",
        "frame_manifest",
    ]
    assert frame_gate["worker_stderr"] == "stderr-frame_pass"
    assert any(diagnostic["code"] == "FAKE_WORKER_NOTE" for diagnostic in frame_gate["diagnostics"])

    log_text = Path(report["artifacts"]["log"]).read_text(encoding="utf-8")
    positions = [
        log_text.index(f"{index:03d} {gate_id}")
        for index, gate_id in enumerate(
            [
                "source_failure",
                "frame_pass",
                "blocked_class",
                "later_package",
            ],
            start=1,
        )
    ]
    assert positions == sorted(positions)


@pytest.mark.parametrize(
    (
        "case_id",
        "process_exit_code",
        "report_exit_code",
        "timed_out",
        "expected_diagnostics",
    ),
    [
        (
            "nonzero_process",
            7,
            0,
            False,
            {
                "WORKER_PROCESS_NONZERO_EXIT",
                "WORKER_EXIT_CODE_MISMATCH",
            },
        ),
        (
            "timeout",
            0,
            0,
            True,
            {"WORKER_PROCESS_TIMED_OUT"},
        ),
        (
            "report_exit_mismatch",
            0,
            2,
            False,
            {"WORKER_EXIT_CODE_MISMATCH"},
        ),
    ],
)
def test_process_truth_is_gate_fatal_and_independent_gates_continue(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    case_id: str,
    process_exit_code: int,
    report_exit_code: int,
    timed_out: bool,
    expected_diagnostics: set[str],
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    campaign_path = _write_campaign(
        repo_root,
        cybsim_root,
        [
            _gate(
                case_id,
                exit_codes=[process_exit_code],
            ),
            _gate("independent_after_process_failure", exit_codes=[0]),
        ],
    )
    calls: list[str] = []
    exit_code, report = _run_campaign(
        monkeypatch,
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        campaign_path=campaign_path,
        worker_runner=_fake_worker_runner(
            calls,
            process_exit_codes={case_id: process_exit_code},
            report_exit_codes={case_id: report_exit_code},
            timed_out_gates={case_id} if timed_out else set(),
        ),
    )

    assert exit_code == common.EXIT_CODES[common.STATUS_SOURCE_ERROR]
    assert calls == [case_id, "independent_after_process_failure"]
    gates = report["campaign_validation"]["gates"]
    failed_gate = gates[0]
    assert failed_gate["raw_status"] == "PASS"
    assert failed_gate["process_exit_code"] == process_exit_code
    assert failed_gate["report_exit_code"] == report_exit_code
    assert failed_gate["exit_code"] == process_exit_code
    assert failed_gate["expectation"]["matched"] is True
    assert failed_gate["provenance"]["matched"] is True
    assert failed_gate["status"] == tool.GATE_FAIL
    diagnostic_codes = {diagnostic["code"] for diagnostic in failed_gate["diagnostics"]}
    assert expected_diagnostics <= diagnostic_codes
    assert gates[1]["status"] == tool.GATE_PASS


def test_repeated_run_id_cannot_reuse_a_stale_worker_report(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    campaign_path = _write_campaign(
        repo_root,
        cybsim_root,
        [_gate("repeat_gate", exit_codes=[0])],
    )
    first_calls: list[str] = []
    first_exit, first_report = _run_campaign(
        monkeypatch,
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        campaign_path=campaign_path,
        worker_runner=_fake_worker_runner(first_calls),
    )
    assert first_exit == 0
    stale_report_path = Path(first_report["campaign_validation"]["gates"][0]["json_report"])
    assert stale_report_path.is_file()

    second_calls: list[str] = []

    def no_report_runner(**kwargs: Any) -> tool.WorkerProcess:
        gate: tool.CampaignGate = kwargs["gate"]
        command = tuple(kwargs["command"])
        second_calls.append(gate.gate_id)
        assigned_report = Path(command[command.index("--json-out") + 1])
        assert assigned_report == stale_report_path
        assert not assigned_report.exists()
        return tool.WorkerProcess(
            exit_code=0,
            stdout=(f"STATUS=PASS\nEXIT_CODE=0\nJSON_REPORT={assigned_report}\n"),
            stderr="",
        )

    second_exit, second_report = _run_campaign(
        monkeypatch,
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        campaign_path=campaign_path,
        worker_runner=no_report_runner,
    )

    assert second_exit == common.EXIT_CODES[common.STATUS_SOURCE_ERROR]
    assert second_calls == ["repeat_gate"]
    gate = second_report["campaign_validation"]["gates"][0]
    assert gate["status"] == tool.GATE_MISSING_REPORT
    assert gate["json_report"] is None
    assert not stale_report_path.exists()
    assert any(diagnostic["code"] == "WORKER_REPORT_MISSING" for diagnostic in gate["diagnostics"])


def test_optional_nonpass_does_not_weaken_or_fail_required_aggregate(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    manual_source = repo_root / "gui-review.md"
    manual_source.write_text("# Pending author GUI review\n", encoding="utf-8")
    campaign_path = _write_campaign(
        repo_root,
        cybsim_root,
        [
            _gate("required_pass", exit_codes=[0]),
            _gate(
                "optional_review",
                worker="manual_import",
                required=False,
                request={
                    "source": str(manual_source),
                    "status": "REQUIRES_AUTHOR_GUI_REVIEW",
                    "exit_code": 0,
                    "git": {"cybsim": {"head": _CYBSIM_HEAD}},
                },
                statuses=["REQUIRES_AUTHOR_GUI_REVIEW"],
                exit_codes=[0],
            ),
        ],
    )
    calls: list[str] = []
    exit_code, report = _run_campaign(
        monkeypatch,
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        campaign_path=campaign_path,
        worker_runner=_fake_worker_runner(calls),
    )

    assert exit_code == 0
    assert calls == ["required_pass"]
    gates = report["campaign_validation"]["gates"]
    assert gates[0]["status"] == tool.GATE_PASS
    assert gates[1]["status"] == tool.GATE_AUTHOR_REVIEW
    assert report["campaign_validation"]["aggregate_status"] == "PASS"
    assert report["campaign_validation"]["summary"]["required_unsatisfied"] == []


@pytest.mark.parametrize(
    ("raw_status", "expected_gate_status", "exit_code"),
    [
        ("SKIP_UNAVAILABLE", tool.GATE_UNAVAILABLE, 0),
        ("PENDING", tool.GATE_PENDING, 0),
        (
            "REQUIRES_AUTHOR_GUI_REVIEW",
            tool.GATE_AUTHOR_REVIEW,
            0,
        ),
        ("NO_EVIDENCE", tool.GATE_FAIL, 2),
    ],
)
def test_required_nonpass_statuses_fail_strict_aggregation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    raw_status: str,
    expected_gate_status: str,
    exit_code: int,
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    source = repo_root / "manual.md"
    source.write_text("# Evidence state\n", encoding="utf-8")
    campaign_path = _write_campaign(
        repo_root,
        cybsim_root,
        [
            _gate(
                "manual_gate",
                worker="manual_import",
                request={
                    "source": str(source),
                    "status": raw_status,
                    "exit_code": exit_code,
                    "git": {"cybsim": {"head": _CYBSIM_HEAD}},
                },
                statuses=[raw_status],
                exit_codes=[exit_code],
            )
        ],
    )
    exit_result, report = _run_campaign(
        monkeypatch,
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        campaign_path=campaign_path,
        worker_runner=_fake_worker_runner([]),
    )

    assert exit_result == common.EXIT_CODES[common.STATUS_SOURCE_ERROR]
    gate = report["campaign_validation"]["gates"][0]
    assert gate["expectation"]["matched"] is True
    assert gate["status"] == expected_gate_status
    assert report["campaign_validation"]["summary"]["required_unsatisfied"] == ["manual_gate"]


def test_current_identity_mismatch_fails_but_historical_import_can_pass(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    current_mismatch = _write_campaign(
        repo_root,
        cybsim_root,
        [
            _gate(
                "declared_other_head",
                provenance_head="declared-other-head",
            )
        ],
        head="declared-other-head",
    )
    mismatch_exit, mismatch_report = _run_campaign(
        monkeypatch,
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        campaign_path=current_mismatch,
        worker_runner=_fake_worker_runner([]),
    )
    assert mismatch_exit == common.EXIT_CODES[common.STATUS_SOURCE_ERROR]
    assert (
        mismatch_report["campaign_validation"]["summary"]["live_source_identity_matches"] is False
    )

    historical_report = _import_report(
        repo_root / "historical.json",
        status="PASS",
        exit_code=0,
        cybsim_head=_HISTORICAL_HEAD,
    )
    historical_campaign = _write_campaign(
        repo_root,
        cybsim_root,
        [
            _gate(
                "historical",
                worker="documentary_import",
                request={"source": str(historical_report)},
                exit_codes=[0],
                provenance_mode="historical",
                provenance_head=_HISTORICAL_HEAD,
            )
        ],
    )
    historical_exit, historical_result = _run_campaign(
        monkeypatch,
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        campaign_path=historical_campaign,
        worker_runner=_fake_worker_runner([]),
    )
    assert historical_exit == 0
    historical_gate = historical_result["campaign_validation"]["gates"][0]
    assert historical_gate["status"] == tool.GATE_PASS
    assert historical_gate["provenance"]["mode"] == "historical"
    assert historical_gate["provenance"]["report_cybsim_head"] == _HISTORICAL_HEAD
    assert historical_gate["provenance"]["actual_cybsim_head"] == _CYBSIM_HEAD


def test_import_declaration_mismatches_are_gate_failing_contract_errors(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    imported = _import_report(
        repo_root / "accepted.json",
        status="PASS",
        exit_code=0,
        cybsim_head=_CYBSIM_HEAD,
    )
    campaign_path = _write_campaign(
        repo_root,
        cybsim_root,
        [
            _gate(
                "contradictory_import",
                worker="documentary_import",
                request={
                    "source": str(imported),
                    "status": "SOURCE_ERROR",
                    "exit_code": 2,
                    "git": {"cybsim": {"head": "different-head"}},
                },
                statuses=["PASS"],
                exit_codes=[0],
            )
        ],
    )
    exit_code, report = _run_campaign(
        monkeypatch,
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        campaign_path=campaign_path,
        worker_runner=_fake_worker_runner([]),
    )

    assert exit_code == common.EXIT_CODES[common.STATUS_SOURCE_ERROR]
    gate = report["campaign_validation"]["gates"][0]
    assert gate["raw_status"] == "PASS"
    assert gate["expectation"]["matched"] is True
    assert gate["provenance"]["matched"] is True
    assert gate["status"] == tool.GATE_FAIL
    codes = {diagnostic["code"] for diagnostic in gate["diagnostics"]}
    assert {
        "IMPORTED_STATUS_MISMATCH",
        "IMPORTED_EXIT_CODE_MISMATCH",
        "IMPORTED_GIT_MISMATCH",
    } <= codes


def test_matrix_preflight_rejects_inert_recovery_assumptions_and_continues(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    matrix = _write_json(
        repo_root / "recovery-matrix.json",
        {
            "schema_version": "cybsim-validation-matrix-v1",
            "matrix_id": "recovery",
            "entries": [
                {
                    "id": "legacy_entry",
                    "class": "CybSim.Test.Legacy",
                    "required": True,
                    "expected_failure": "standalone_outer_context",
                    "simulation": {
                        "parameter_overrides": {"p": 1},
                        "start_value_overrides": {},
                        "variables": [
                            {
                                "source": "x",
                                "result": "x",
                                "required": False,
                            }
                        ],
                    },
                }
            ],
        },
    )
    campaign_path = _write_campaign(
        repo_root,
        cybsim_root,
        [
            _gate(
                "matrix_preflight",
                worker="matrix",
                request={"matrix": str(matrix), "mode": "validate"},
                exit_codes=[0],
            ),
            _gate("independent_after_preflight", exit_codes=[0]),
        ],
    )
    calls: list[str] = []
    exit_code, report = _run_campaign(
        monkeypatch,
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        campaign_path=campaign_path,
        worker_runner=_fake_worker_runner(calls),
    )

    assert exit_code == common.EXIT_CODES[common.STATUS_SOURCE_ERROR]
    assert calls == ["independent_after_preflight"]
    matrix_gate = report["campaign_validation"]["gates"][0]
    assert matrix_gate["status"] == tool.GATE_FAIL
    codes = {diagnostic["code"] for diagnostic in matrix_gate["diagnostics"]}
    assert {
        "LEGACY_EXPECTED_FAILURE_RELIANCE_REJECTED",
        "MATRIX_NONEMPTY_OVERRIDES_UNSUPPORTED",
        "MATRIX_OPTIONAL_VARIABLES_UNSUPPORTED",
    } <= codes
    assert report["campaign_validation"]["gates"][1]["status"] == tool.GATE_PASS


def test_typed_matrix_entry_expectation_replaces_legacy_annotation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    matrix = _write_json(
        repo_root / "covered-matrix.json",
        {
            "schema_version": "cybsim-validation-matrix-v1",
            "matrix_id": "covered",
            "entries": [
                {
                    "id": "covered_entry",
                    "class": "CybSim.Test.Covered",
                    "required": True,
                    "expected_failure": "historical_annotation",
                }
            ],
        },
    )
    campaign_path = _write_campaign(
        repo_root,
        cybsim_root,
        [
            _gate(
                "covered_matrix",
                worker="matrix",
                request={"matrix": str(matrix), "mode": "validate"},
                exit_codes=[0],
                matrix_entries={"covered_entry": ["PASS"]},
            )
        ],
    )
    calls: list[str] = []
    exit_code, report = _run_campaign(
        monkeypatch,
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        campaign_path=campaign_path,
        worker_runner=_fake_worker_runner(
            calls,
            entry_statuses={"covered_matrix": {"covered_entry": "PASS"}},
        ),
    )

    assert exit_code == 0
    assert calls == ["covered_matrix"]
    gate = report["campaign_validation"]["gates"][0]
    assert gate["status"] == tool.GATE_PASS
    assert gate["expectation"]["matrix_entries"]["covered_entry"]["matched"] is True
    assert any(
        diagnostic["code"] == "LEGACY_EXPECTED_FAILURE_INERT"
        and diagnostic["severity"] == "warning"
        for diagnostic in gate["diagnostics"]
    )


def test_campaign_output_inside_cybsim_is_rejected(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    campaign_path = _write_campaign(
        repo_root,
        cybsim_root,
        [_gate("env", exit_codes=[0])],
    )
    monkeypatch.setattr(
        tool,
        "collect_git_identity",
        _fake_git_collector(repo_root, cybsim_root),
    )

    with pytest.raises(AgentToolError, match="inside the independent CybSim"):
        tool.run_campaign(
            repo_root=repo_root,
            cybsim_root=cybsim_root,
            campaign_path=campaign_path,
            run_id="unsafe-output",
            json_out=str(cybsim_root / "campaign-report.json"),
            worker_runner=_fake_worker_runner([]),
            now=_NOW,
        )
