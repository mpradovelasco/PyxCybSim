from __future__ import annotations

import argparse
import datetime as dt
import json
import subprocess
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.agent._common import AgentToolError, find_repo_root, sanitize_label
    from tools.agent._cybsim_common import (
        EXIT_CODES,
        STATUS_INTERNAL_ERROR,
        STATUS_PASS,
        STATUS_SOURCE_ERROR,
        STATUS_TOOL_ERROR,
        CybSimDiagnostic,
        allocate_run_paths,
        collect_git_identity,
        make_base_report,
        reject_inside_cybsim,
        resolve_cybsim_root,
        verify_independent_git_roots,
        write_json_report,
    )
else:  # pragma: no cover
    from ._common import AgentToolError, find_repo_root, sanitize_label
    from ._cybsim_common import (
        EXIT_CODES,
        STATUS_INTERNAL_ERROR,
        STATUS_PASS,
        STATUS_SOURCE_ERROR,
        STATUS_TOOL_ERROR,
        CybSimDiagnostic,
        allocate_run_paths,
        collect_git_identity,
        make_base_report,
        reject_inside_cybsim,
        resolve_cybsim_root,
        verify_independent_git_roots,
        write_json_report,
    )


TOOL_NAME = "cybsim_validate_campaign"
CAMPAIGN_SCHEMA_VERSION = "cybsim-validation-campaign-v1"
CAMPAIGN_REPORT_SCHEMA_VERSION = "cybsim-validation-campaign-report-v1"

POLICY_CONTINUE = "continue_independent_validation"
POLICY_STRICT_AGGREGATE = "phase_success_requires_all_required_gates"

EVIDENCE_DOMAINS = frozenset(
    {
        "source_provenance",
        "frame_static",
        "class_package_structural",
        "runtime",
        "fingerprint",
        "documentary_note",
        "gui",
        "manual_author_review",
    }
)

WORKER_SCRIPTS = {
    "frame_manifest": Path("tools/agent/cybsim_validate_frame_manifest.py"),
    "env": Path("tools/agent/cybsim_env_check.py"),
    "source_context": Path("tools/agent/cybsim_sources_context_check.py"),
    "class": Path("tools/agent/cybsim_validate_class.py"),
    "package": Path("tools/agent/cybsim_validate_package.py"),
    "matrix": Path("tools/agent/cybsim_validate_matrix.py"),
}
IMPORT_WORKERS = frozenset({"documentary_import", "manual_import"})
WORKER_KINDS = frozenset((*WORKER_SCRIPTS, *IMPORT_WORKERS))

WORKER_DOMAINS = {
    "frame_manifest": frozenset({"frame_static"}),
    "env": frozenset({"source_provenance", "runtime"}),
    "source_context": frozenset({"source_provenance"}),
    "class": frozenset({"class_package_structural", "runtime"}),
    "package": frozenset({"class_package_structural"}),
    "matrix": frozenset({"class_package_structural", "runtime", "fingerprint"}),
    "documentary_import": frozenset({"documentary_note", "source_provenance"}),
    "manual_import": frozenset({"gui", "manual_author_review"}),
}

EXPECTED_STATUS_VALUES = frozenset(
    {
        "PASS",
        "SKIP_UNAVAILABLE",
        "ENVIRONMENT_ERROR",
        "SOURCE_ERROR",
        "TOOL_ERROR",
        "INTERNAL_ERROR",
        "FAIL",
        "PENDING",
        "REQUIRES_AUTHOR_GUI_REVIEW",
        "NO_EVIDENCE",
    }
)

GATE_PASS = "PASS"
GATE_FAIL = "FAIL"
GATE_UNAVAILABLE = "UNAVAILABLE"
GATE_PENDING = "PENDING"
GATE_AUTHOR_REVIEW = "REQUIRES_AUTHOR_GUI_REVIEW"
GATE_BLOCKED = "BLOCKED_DEPENDENCY"
GATE_MISSING_REPORT = "MISSING_REPORT"

FORBIDDEN_REQUEST_KEYS = frozenset(
    {
        "argv",
        "command",
        "executable",
        "script",
        "shell",
        "shell_command",
    }
)

COMMON_REQUEST_KEYS = frozenset({"timeout_seconds"})
WORKER_REQUEST_KEYS = {
    "frame_manifest": frozenset({"manifest"}),
    "env": frozenset({"load_package", "load_msl"}),
    "source_context": frozenset({"bundle_dir", "manifest", "build_if_missing", "require_current"}),
    "class": frozenset(
        {
            "class",
            "stages",
            "simulate",
            "start_time",
            "stop_time",
            "number_of_intervals",
            "method",
            "variables",
        }
    ),
    "package": frozenset(
        {
            "package",
            "stages",
            "include_partials",
            "max_classes",
            "roots",
            "time_limit_seconds",
        }
    ),
    "matrix": frozenset(
        {
            "matrix",
            "mode",
            "baseline",
            "baseline_out",
            "overwrite_baseline",
        }
    ),
    "documentary_import": frozenset(
        {
            "source",
            "status",
            "exit_code",
            "json_report",
            "log",
            "artifacts",
            "git",
            "diagnostics",
            "evidence_label",
        }
    ),
    "manual_import": frozenset(
        {
            "source",
            "status",
            "exit_code",
            "json_report",
            "log",
            "artifacts",
            "git",
            "diagnostics",
            "evidence_label",
        }
    ),
}


@dataclass(frozen=True)
class ExpectedOutcome:
    statuses: tuple[str, ...]
    exit_codes: tuple[int, ...] | None = None
    matrix_entries: Mapping[str, tuple[str, ...]] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "statuses": list(self.statuses),
            "matrix_entries": {
                entry_id: list(statuses) for entry_id, statuses in self.matrix_entries.items()
            },
        }
        if self.exit_codes is not None:
            payload["exit_codes"] = list(self.exit_codes)
        return payload


@dataclass(frozen=True)
class GateProvenance:
    mode: str
    cybsim_head: str
    source: str | None = None

    def to_dict(self) -> dict[str, Any]:
        payload = {
            "mode": self.mode,
            "cybsim_head": self.cybsim_head,
        }
        if self.source is not None:
            payload["source"] = self.source
        return payload


@dataclass(frozen=True)
class CampaignGate:
    gate_id: str
    evidence_domain: str
    worker: str
    required: bool
    independent: bool
    depends_on: tuple[str, ...]
    request: Mapping[str, Any]
    expected_outcome: ExpectedOutcome
    frame_nodes: tuple[str, ...]
    provenance: GateProvenance

    def to_dict(self) -> dict[str, Any]:
        return {
            "gate_id": self.gate_id,
            "evidence_domain": self.evidence_domain,
            "worker": self.worker,
            "required": self.required,
            "independent": self.independent,
            "depends_on": list(self.depends_on),
            "request": dict(self.request),
            "expected_outcome": self.expected_outcome.to_dict(),
            "frame_nodes": list(self.frame_nodes),
            "provenance": self.provenance.to_dict(),
        }


@dataclass(frozen=True)
class CampaignSpec:
    schema_version: str
    campaign_id: str
    live_source: Mapping[str, str]
    policies: Mapping[str, bool]
    gates: tuple[CampaignGate, ...]
    description: str | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "schema_version": self.schema_version,
            "campaign_id": self.campaign_id,
            "live_source": dict(self.live_source),
            "policies": dict(self.policies),
            "gates": [gate.to_dict() for gate in self.gates],
            "metadata": dict(self.metadata),
        }
        if self.description is not None:
            payload["description"] = self.description
        return payload


@dataclass(frozen=True)
class WorkerProcess:
    exit_code: int
    stdout: str
    stderr: str
    timed_out: bool = False


WorkerRunner = Callable[..., WorkerProcess]


def _require_mapping(value: Any, *, label: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{label} must be a JSON object.")
    return value


def _require_string(value: Any, *, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be a non-empty string.")
    return value.strip()


def _require_bool(value: Any, *, label: str) -> bool:
    if not isinstance(value, bool):
        raise ValueError(f"{label} must be a boolean.")
    return value


def _require_int(value: Any, *, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{label} must be an integer.")
    return value


def _strict_keys(
    data: Mapping[str, Any],
    *,
    label: str,
    required: frozenset[str],
    optional: frozenset[str] = frozenset(),
) -> None:
    missing = sorted(required - set(data))
    if missing:
        raise ValueError(f"{label} missing required field(s): {', '.join(missing)}.")
    unknown = sorted(set(data) - required - optional)
    if unknown:
        raise ValueError(f"{label} contains unsupported field(s): {', '.join(unknown)}.")


def _parse_string_list(value: Any, *, label: str, allow_empty: bool) -> tuple[str, ...]:
    if not isinstance(value, list):
        raise ValueError(f"{label} must be a JSON array.")
    values = tuple(_require_string(item, label=f"{label}[]") for item in value)
    if not allow_empty and not values:
        raise ValueError(f"{label} must not be empty.")
    if len(set(values)) != len(values):
        raise ValueError(f"{label} must not contain duplicates.")
    return values


def _parse_expected_outcome(value: Any, *, gate_id: str) -> ExpectedOutcome:
    label = f"gates[{gate_id}].expected_outcome"
    data = _require_mapping(value, label=label)
    _strict_keys(
        data,
        label=label,
        required=frozenset({"statuses"}),
        optional=frozenset({"exit_codes", "matrix_entries"}),
    )
    statuses = _parse_string_list(
        data.get("statuses"),
        label=f"{label}.statuses",
        allow_empty=False,
    )
    unsupported = sorted(set(statuses) - EXPECTED_STATUS_VALUES)
    if unsupported:
        raise ValueError(
            f"{label}.statuses contains unsupported value(s): {', '.join(unsupported)}."
        )

    exit_codes: tuple[int, ...] | None = None
    if "exit_codes" in data:
        raw_exit_codes = data.get("exit_codes")
        if not isinstance(raw_exit_codes, list) or not raw_exit_codes:
            raise ValueError(f"{label}.exit_codes must be a non-empty integer array.")
        exit_codes = tuple(
            _require_int(item, label=f"{label}.exit_codes[]") for item in raw_exit_codes
        )
        if len(set(exit_codes)) != len(exit_codes):
            raise ValueError(f"{label}.exit_codes must not contain duplicates.")

    matrix_entries: dict[str, tuple[str, ...]] = {}
    raw_entries = data.get("matrix_entries", {})
    if not isinstance(raw_entries, Mapping):
        raise ValueError(f"{label}.matrix_entries must be a JSON object.")
    for entry_id, entry_statuses in raw_entries.items():
        normalized_id = _require_string(entry_id, label=f"{label}.matrix_entries key")
        parsed_statuses = _parse_string_list(
            entry_statuses,
            label=f"{label}.matrix_entries[{normalized_id}]",
            allow_empty=False,
        )
        unsupported = sorted(set(parsed_statuses) - EXPECTED_STATUS_VALUES)
        if unsupported:
            raise ValueError(
                f"{label}.matrix_entries[{normalized_id}] contains unsupported "
                f"status value(s): {', '.join(unsupported)}."
            )
        matrix_entries[normalized_id] = parsed_statuses

    return ExpectedOutcome(
        statuses=statuses,
        exit_codes=exit_codes,
        matrix_entries=matrix_entries,
    )


def _parse_provenance(
    value: Any,
    *,
    gate_id: str,
    campaign_head: str,
) -> GateProvenance:
    label = f"gates[{gate_id}].provenance"
    data = _require_mapping(value, label=label)
    _strict_keys(
        data,
        label=label,
        required=frozenset({"mode", "cybsim_head"}),
        optional=frozenset({"source"}),
    )
    mode = _require_string(data.get("mode"), label=f"{label}.mode")
    if mode not in {"current", "historical"}:
        raise ValueError(f"{label}.mode must be current or historical.")
    head = _require_string(data.get("cybsim_head"), label=f"{label}.cybsim_head")
    if mode == "current" and head != campaign_head:
        raise ValueError(
            f"{label}.cybsim_head must equal campaign live-source HEAD for current gates."
        )
    source = (
        None
        if data.get("source") is None
        else _require_string(data.get("source"), label=f"{label}.source")
    )
    return GateProvenance(mode=mode, cybsim_head=head, source=source)


def _validate_request(worker: str, value: Any, *, gate_id: str) -> Mapping[str, Any]:
    label = f"gates[{gate_id}].request"
    data = _require_mapping(value, label=label)
    forbidden = sorted(set(data).intersection(FORBIDDEN_REQUEST_KEYS))
    if forbidden:
        raise ValueError(f"{label} rejects arbitrary command field(s): {', '.join(forbidden)}.")
    allowed = WORKER_REQUEST_KEYS[worker] | COMMON_REQUEST_KEYS
    unknown = sorted(set(data) - allowed)
    if unknown:
        raise ValueError(
            f"{label} contains unsupported field(s) for worker {worker}: "
            + ", ".join(unknown)
            + "."
        )

    required_by_worker = {
        "frame_manifest": frozenset({"manifest"}),
        "env": frozenset(),
        "source_context": frozenset(),
        "class": frozenset({"class"}),
        "package": frozenset({"package"}),
        "matrix": frozenset({"matrix", "mode"}),
        "documentary_import": frozenset({"source"}),
        "manual_import": frozenset({"source"}),
    }
    missing = sorted(required_by_worker[worker] - set(data))
    if missing:
        raise ValueError(f"{label} missing required field(s): {', '.join(missing)}.")

    if "timeout_seconds" in data:
        timeout = data["timeout_seconds"]
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or timeout <= 0:
            raise ValueError(f"{label}.timeout_seconds must be a positive number.")

    for bool_key in (
        "load_package",
        "load_msl",
        "build_if_missing",
        "require_current",
        "simulate",
        "include_partials",
        "overwrite_baseline",
    ):
        if bool_key in data:
            _require_bool(data[bool_key], label=f"{label}.{bool_key}")

    if worker == "source_context" and data.get("build_if_missing") is True:
        raise ValueError(
            f"{label}.build_if_missing=true is not allowed in "
            f"{CAMPAIGN_SCHEMA_VERSION}; CybSim source bundles are read-only "
            "campaign inputs."
        )

    if worker == "class":
        _require_string(data.get("class"), label=f"{label}.class")
        simulate = bool(data.get("simulate", False))
        if simulate:
            required = {
                "start_time",
                "stop_time",
                "number_of_intervals",
                "variables",
            }
            missing = sorted(required - set(data))
            if missing:
                raise ValueError(f"{label} simulation missing field(s): {', '.join(missing)}.")
        if "variables" in data:
            _parse_string_list(
                data["variables"],
                label=f"{label}.variables",
                allow_empty=not simulate,
            )

    if worker == "package":
        _require_string(data.get("package"), label=f"{label}.package")

    if worker == "matrix":
        _require_string(data.get("matrix"), label=f"{label}.matrix")
        mode = _require_string(data.get("mode"), label=f"{label}.mode")
        if mode not in {"validate", "capture", "compare"}:
            raise ValueError(
                f"{label}.mode must be validate, capture, or compare for campaign execution."
            )
        if mode == "compare" and data.get("baseline") is None:
            raise ValueError(f"{label}.baseline is required in compare mode.")
        if data.get("overwrite_baseline") and mode != "capture":
            raise ValueError(f"{label}.overwrite_baseline is allowed only in capture mode.")

    if worker in IMPORT_WORKERS:
        _require_string(data.get("source"), label=f"{label}.source")
        if "status" in data:
            status = _require_string(data.get("status"), label=f"{label}.status")
            if status not in EXPECTED_STATUS_VALUES:
                raise ValueError(f"{label}.status has unsupported value: {status}.")
        if "exit_code" in data:
            _require_int(data["exit_code"], label=f"{label}.exit_code")
        for key in ("json_report", "log", "evidence_label"):
            if key in data:
                _require_string(data[key], label=f"{label}.{key}")
        for key in ("artifacts", "git"):
            if key in data and not isinstance(data[key], Mapping):
                raise ValueError(f"{label}.{key} must be a JSON object.")
        if "diagnostics" in data and not isinstance(data["diagnostics"], list):
            raise ValueError(f"{label}.diagnostics must be a JSON array.")

    return dict(data)


def load_campaign(path: Path) -> CampaignSpec:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"Campaign file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"Campaign file is not valid JSON: {path}: {exc}") from exc

    data = _require_mapping(raw, label="campaign")
    _strict_keys(
        data,
        label="campaign",
        required=frozenset({"schema_version", "campaign_id", "live_source", "policies", "gates"}),
        optional=frozenset({"description", "metadata"}),
    )
    schema_version = _require_string(
        data.get("schema_version"),
        label="campaign.schema_version",
    )
    if schema_version != CAMPAIGN_SCHEMA_VERSION:
        raise ValueError(f"Unsupported campaign schema_version: {schema_version}.")
    campaign_id = _require_string(data.get("campaign_id"), label="campaign.campaign_id")

    live_source_data = _require_mapping(
        data.get("live_source"),
        label="campaign.live_source",
    )
    _strict_keys(
        live_source_data,
        label="campaign.live_source",
        required=frozenset({"root", "branch", "head"}),
    )
    live_source = {
        "root": _require_string(
            live_source_data.get("root"),
            label="campaign.live_source.root",
        ),
        "branch": _require_string(
            live_source_data.get("branch"),
            label="campaign.live_source.branch",
        ),
        "head": _require_string(
            live_source_data.get("head"),
            label="campaign.live_source.head",
        ),
    }

    policies_data = _require_mapping(data.get("policies"), label="campaign.policies")
    _strict_keys(
        policies_data,
        label="campaign.policies",
        required=frozenset({POLICY_CONTINUE, POLICY_STRICT_AGGREGATE}),
    )
    policies = {
        POLICY_CONTINUE: _require_bool(
            policies_data.get(POLICY_CONTINUE),
            label=f"campaign.policies.{POLICY_CONTINUE}",
        ),
        POLICY_STRICT_AGGREGATE: _require_bool(
            policies_data.get(POLICY_STRICT_AGGREGATE),
            label=f"campaign.policies.{POLICY_STRICT_AGGREGATE}",
        ),
    }
    if not policies[POLICY_CONTINUE] or not policies[POLICY_STRICT_AGGREGATE]:
        raise ValueError(
            "Campaign policy flags must both be true for cybsim-validation-campaign-v1."
        )

    raw_gates = data.get("gates")
    if not isinstance(raw_gates, list) or not raw_gates:
        raise ValueError("campaign.gates must be a non-empty array.")

    gates: list[CampaignGate] = []
    seen_gate_ids: set[str] = set()
    for index, raw_gate in enumerate(raw_gates):
        gate_data = _require_mapping(raw_gate, label=f"campaign.gates[{index}]")
        _strict_keys(
            gate_data,
            label=f"campaign.gates[{index}]",
            required=frozenset(
                {
                    "gate_id",
                    "evidence_domain",
                    "worker",
                    "required",
                    "independent",
                    "depends_on",
                    "request",
                    "expected_outcome",
                    "frame_nodes",
                    "provenance",
                }
            ),
        )
        gate_id = _require_string(
            gate_data.get("gate_id"),
            label=f"campaign.gates[{index}].gate_id",
        )
        if gate_id in seen_gate_ids:
            raise ValueError(f"Duplicate campaign gate_id: {gate_id}.")
        seen_gate_ids.add(gate_id)

        evidence_domain = _require_string(
            gate_data.get("evidence_domain"),
            label=f"gates[{gate_id}].evidence_domain",
        )
        if evidence_domain not in EVIDENCE_DOMAINS:
            raise ValueError(f"gates[{gate_id}].evidence_domain is unsupported: {evidence_domain}.")
        worker = _require_string(
            gate_data.get("worker"),
            label=f"gates[{gate_id}].worker",
        )
        if worker not in WORKER_KINDS:
            raise ValueError(f"gates[{gate_id}].worker is not whitelisted: {worker}.")
        if evidence_domain not in WORKER_DOMAINS[worker]:
            raise ValueError(
                f"gates[{gate_id}] worker {worker} cannot satisfy evidence domain "
                f"{evidence_domain}."
            )

        independent = _require_bool(
            gate_data.get("independent"),
            label=f"gates[{gate_id}].independent",
        )
        depends_on = _parse_string_list(
            gate_data.get("depends_on"),
            label=f"gates[{gate_id}].depends_on",
            allow_empty=True,
        )
        if independent and depends_on:
            raise ValueError(f"gates[{gate_id}] is independent and must not declare dependencies.")
        if not independent and not depends_on:
            raise ValueError(f"gates[{gate_id}] is dependent and must declare depends_on.")
        earlier_gate_ids = {gate.gate_id for gate in gates}
        missing_or_forward = [
            dependency for dependency in depends_on if dependency not in earlier_gate_ids
        ]
        if missing_or_forward:
            raise ValueError(
                f"gates[{gate_id}] dependency must reference an earlier gate: "
                + ", ".join(missing_or_forward)
                + "."
            )

        gates.append(
            CampaignGate(
                gate_id=gate_id,
                evidence_domain=evidence_domain,
                worker=worker,
                required=_require_bool(
                    gate_data.get("required"),
                    label=f"gates[{gate_id}].required",
                ),
                independent=independent,
                depends_on=depends_on,
                request=_validate_request(
                    worker,
                    gate_data.get("request"),
                    gate_id=gate_id,
                ),
                expected_outcome=_parse_expected_outcome(
                    gate_data.get("expected_outcome"),
                    gate_id=gate_id,
                ),
                frame_nodes=_parse_string_list(
                    gate_data.get("frame_nodes"),
                    label=f"gates[{gate_id}].frame_nodes",
                    allow_empty=True,
                ),
                provenance=_parse_provenance(
                    gate_data.get("provenance"),
                    gate_id=gate_id,
                    campaign_head=live_source["head"],
                ),
            )
        )

    if not any(gate.required for gate in gates):
        raise ValueError("campaign.gates must include at least one required gate.")

    metadata = data.get("metadata", {})
    if not isinstance(metadata, Mapping):
        raise ValueError("campaign.metadata must be a JSON object.")
    description = (
        None
        if data.get("description") is None
        else _require_string(data.get("description"), label="campaign.description")
    )
    return CampaignSpec(
        schema_version=schema_version,
        campaign_id=campaign_id,
        live_source=live_source,
        policies=policies,
        gates=tuple(gates),
        description=description,
        metadata=dict(metadata),
    )


def _resolve_input_path(value: str | Path, *, base: Path) -> Path:
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = base / path
    return path.resolve(strict=False)


def _list_argument(value: Any, *, label: str) -> str:
    if isinstance(value, str):
        return _require_string(value, label=label)
    if isinstance(value, list):
        return ",".join(_parse_string_list(value, label=label, allow_empty=False))
    raise ValueError(f"{label} must be a string or string array.")


def build_worker_command(
    *,
    repo_root: Path,
    cybsim_root: Path,
    gate: CampaignGate,
    run_id: str,
    json_out: Path,
) -> tuple[str, ...]:
    if gate.worker not in WORKER_SCRIPTS:
        raise AgentToolError(f"Worker {gate.worker} is import-only.")

    script = (repo_root / WORKER_SCRIPTS[gate.worker]).resolve(strict=False)
    command: list[str] = [sys.executable, str(script)]
    request = gate.request

    if gate.worker == "frame_manifest":
        manifest = _resolve_input_path(str(request["manifest"]), base=repo_root)
        command.extend(["--manifest", str(manifest)])
    elif gate.worker == "env":
        if bool(request.get("load_package", False)):
            command.append("--load-package")
        if request.get("load_msl") is False:
            command.append("--no-load-msl")
    elif gate.worker == "source_context":
        if request.get("bundle_dir") is not None:
            command.extend(
                [
                    "--bundle-dir",
                    str(_resolve_input_path(str(request["bundle_dir"]), base=repo_root)),
                ]
            )
        if request.get("manifest") is not None:
            command.extend(
                [
                    "--manifest",
                    str(_resolve_input_path(str(request["manifest"]), base=repo_root)),
                ]
            )
        if bool(request.get("build_if_missing", False)):
            command.append("--build-if-missing")
        if bool(request.get("require_current", False)):
            command.append("--require-current")
    elif gate.worker == "class":
        command.append(str(request["class"]))
        if request.get("stages") is not None:
            command.extend(
                [
                    "--stages",
                    _list_argument(
                        request["stages"],
                        label=f"gates[{gate.gate_id}].request.stages",
                    ),
                ]
            )
        if bool(request.get("simulate", False)):
            command.append("--simulate")
            command.extend(["--start-time", str(request["start_time"])])
            command.extend(["--stop-time", str(request["stop_time"])])
            command.extend(["--number-of-intervals", str(request["number_of_intervals"])])
            if request.get("method") is not None:
                command.extend(["--method", str(request["method"])])
            for variable in request.get("variables", []):
                command.extend(["--variable", str(variable)])
    elif gate.worker == "package":
        command.append(str(request["package"]))
        if request.get("stages") is not None:
            command.extend(
                [
                    "--stages",
                    _list_argument(
                        request["stages"],
                        label=f"gates[{gate.gate_id}].request.stages",
                    ),
                ]
            )
        if bool(request.get("include_partials", False)):
            command.append("--include-partials")
        if request.get("max_classes") is not None:
            command.extend(["--max-classes", str(request["max_classes"])])
        if request.get("roots") is not None:
            command.extend(
                [
                    "--roots",
                    _list_argument(
                        request["roots"],
                        label=f"gates[{gate.gate_id}].request.roots",
                    ),
                ]
            )
        if request.get("time_limit_seconds") is not None:
            command.extend(["--time-limit-seconds", str(request["time_limit_seconds"])])
    elif gate.worker == "matrix":
        matrix = _resolve_input_path(str(request["matrix"]), base=repo_root)
        command.extend(["--matrix", str(matrix), "--mode", str(request["mode"])])
        if request.get("baseline") is not None:
            command.extend(
                [
                    "--baseline",
                    str(_resolve_input_path(str(request["baseline"]), base=repo_root)),
                ]
            )
        if request.get("baseline_out") is not None:
            command.extend(
                [
                    "--baseline-out",
                    str(
                        _resolve_input_path(
                            str(request["baseline_out"]),
                            base=repo_root,
                        )
                    ),
                ]
            )
        if bool(request.get("overwrite_baseline", False)):
            command.append("--overwrite-baseline")

    command.extend(["--cybsim-root", str(cybsim_root.resolve(strict=False))])
    command.extend(["--run-id", run_id])
    command.extend(["--json-out", str(json_out.resolve(strict=False))])
    return tuple(command)


def default_worker_runner(
    *,
    gate: CampaignGate,
    command: Sequence[str],
    cwd: Path,
    timeout_seconds: float | None,
) -> WorkerProcess:
    del gate
    try:
        proc = subprocess.run(
            list(command),
            cwd=str(cwd),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_seconds,
            shell=False,
        )
        return WorkerProcess(
            exit_code=int(proc.returncode),
            stdout=proc.stdout or "",
            stderr=proc.stderr or "",
            timed_out=False,
        )
    except subprocess.TimeoutExpired as exc:
        return WorkerProcess(
            exit_code=124,
            stdout=exc.stdout if isinstance(exc.stdout, str) else "",
            stderr=exc.stderr if isinstance(exc.stderr, str) else str(exc),
            timed_out=True,
        )


def _diagnostic(
    code: str,
    message: str,
    *,
    severity: str = "error",
) -> dict[str, Any]:
    return CybSimDiagnostic(
        code=code,
        message=message,
        severity=severity,
        source=TOOL_NAME,
    ).to_dict()


def _load_json_mapping(path: Path, *, label: str) -> Mapping[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise AgentToolError(f"{label} not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise AgentToolError(f"{label} is not valid JSON: {path}: {exc}") from exc
    if not isinstance(value, Mapping):
        raise AgentToolError(f"{label} must be a JSON object: {path}")
    return value


def _cybsim_head_from_git(value: Any) -> str | None:
    if not isinstance(value, Mapping):
        return None
    cybsim = value.get("cybsim")
    if not isinstance(cybsim, Mapping):
        return None
    head = cybsim.get("head")
    return str(head) if isinstance(head, str) and head else None


def _matrix_preflight(
    *,
    gate: CampaignGate,
    repo_root: Path,
    cybsim_root: Path,
) -> tuple[list[dict[str, Any]], bool]:
    if gate.worker != "matrix":
        return [], False

    diagnostics: list[dict[str, Any]] = []
    fatal = False
    matrix_path = _resolve_input_path(str(gate.request["matrix"]), base=repo_root)
    try:
        matrix = _load_json_mapping(matrix_path, label="Matrix")
    except AgentToolError as exc:
        return [_diagnostic("CAMPAIGN_MATRIX_INVALID", str(exc))], True

    raw_entries = matrix.get("entries")
    entries = raw_entries if isinstance(raw_entries, list) else []
    expected_failure_ids: list[str] = []
    nonempty_override_ids: list[str] = []
    optional_variable_ids: list[str] = []
    matrix_entry_ids: set[str] = set()

    for raw_entry in entries:
        if not isinstance(raw_entry, Mapping):
            continue
        entry_id = str(raw_entry.get("id") or "")
        if entry_id:
            matrix_entry_ids.add(entry_id)
        if raw_entry.get("expected_failure") not in (None, ""):
            expected_failure_ids.append(entry_id or "<unnamed>")
        simulation = raw_entry.get("simulation")
        if not isinstance(simulation, Mapping):
            continue
        if simulation.get("parameter_overrides") not in (None, {}):
            nonempty_override_ids.append(entry_id or "<unnamed>")
        if simulation.get("start_value_overrides") not in (None, {}):
            nonempty_override_ids.append(entry_id or "<unnamed>")
        variables = simulation.get("variables")
        if isinstance(variables, list) and any(
            isinstance(variable, Mapping) and variable.get("required") is False
            for variable in variables
        ):
            optional_variable_ids.append(entry_id or "<unnamed>")

    if expected_failure_ids:
        typed_ids = set(gate.expected_outcome.matrix_entries)
        uncovered = sorted(set(expected_failure_ids) - typed_ids)
        if uncovered:
            diagnostics.append(
                _diagnostic(
                    "LEGACY_EXPECTED_FAILURE_RELIANCE_REJECTED",
                    "Matrix entries rely on inert legacy expected_failure without a "
                    "typed campaign matrix_entries expectation: " + ", ".join(uncovered),
                )
            )
            fatal = True
        else:
            diagnostics.append(
                _diagnostic(
                    "LEGACY_EXPECTED_FAILURE_INERT",
                    "Legacy expected_failure remains inert; typed campaign entry "
                    "expectations replace it for: " + ", ".join(sorted(expected_failure_ids)),
                    severity="warning",
                )
            )

    unknown_expected_entries = sorted(set(gate.expected_outcome.matrix_entries) - matrix_entry_ids)
    if unknown_expected_entries:
        diagnostics.append(
            _diagnostic(
                "CAMPAIGN_MATRIX_EXPECTATION_ENTRY_MISSING",
                "Typed matrix entry expectation references absent entry id(s): "
                + ", ".join(unknown_expected_entries),
            )
        )
        fatal = True

    if nonempty_override_ids:
        diagnostics.append(
            _diagnostic(
                "MATRIX_NONEMPTY_OVERRIDES_UNSUPPORTED",
                "Recovery campaign rejects non-empty parameter/start-value overrides "
                "until matrix worker semantics are separately authorized: "
                + ", ".join(sorted(set(nonempty_override_ids))),
            )
        )
        fatal = True

    if optional_variable_ids:
        diagnostics.append(
            _diagnostic(
                "MATRIX_OPTIONAL_VARIABLES_UNSUPPORTED",
                "Recovery campaign rejects optional-variable non-gating assumptions "
                "until matrix worker semantics are separately authorized: "
                + ", ".join(sorted(set(optional_variable_ids))),
            )
        )
        fatal = True

    if gate.request.get("baseline_out") is not None:
        baseline_out = _resolve_input_path(
            str(gate.request["baseline_out"]),
            base=repo_root,
        )
        try:
            reject_inside_cybsim(
                baseline_out,
                cybsim_root=cybsim_root,
                label="campaign matrix baseline output",
            )
        except AgentToolError as exc:
            diagnostics.append(_diagnostic("CAMPAIGN_OUTPUT_INSIDE_CYBSIM", str(exc)))
            fatal = True

    if gate.request.get("baseline") is not None:
        baseline_path = _resolve_input_path(
            str(gate.request["baseline"]),
            base=repo_root,
        )
        try:
            baseline = _load_json_mapping(baseline_path, label="Matrix baseline")
            baseline_head = _cybsim_head_from_git(baseline.get("git"))
            if baseline_head is None:
                diagnostics.append(
                    _diagnostic(
                        "BASELINE_CYBSIM_HEAD_MISSING",
                        f"Matrix baseline does not record git.cybsim.head: {baseline_path}",
                    )
                )
                fatal = True
            elif baseline_head != gate.provenance.cybsim_head:
                diagnostics.append(
                    _diagnostic(
                        "BASELINE_CYBSIM_HEAD_MISMATCH",
                        "Matrix baseline CybSim HEAD does not match the gate provenance: "
                        f"{baseline_head} != {gate.provenance.cybsim_head}.",
                    )
                )
                fatal = True
        except AgentToolError as exc:
            diagnostics.append(_diagnostic("CAMPAIGN_BASELINE_INVALID", str(exc)))
            fatal = True

    return diagnostics, fatal


def _stdout_values(stdout: str) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in stdout.splitlines():
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if key and key.replace("_", "").isalnum() and key.upper() == key:
            values[key] = value.strip()
    return values


def _prepare_worker_report_path(
    *,
    run_dir: Path,
    gate_directory_name: str,
) -> Path:
    if run_dir.is_symlink():
        raise AgentToolError(f"Campaign run directory must not be a symlink: {run_dir}")
    resolved_run_dir = run_dir.resolve(strict=False)
    gates_root = resolved_run_dir / "gates"
    if gates_root.is_symlink():
        raise AgentToolError(f"Campaign gates directory must not be a symlink: {gates_root}")
    gates_root.mkdir(parents=True, exist_ok=True)

    gate_dir = gates_root / gate_directory_name
    if gate_dir.is_symlink():
        raise AgentToolError(f"Campaign gate directory must not be a symlink: {gate_dir}")
    gate_dir.mkdir(parents=True, exist_ok=True)
    resolved_gate_dir = gate_dir.resolve(strict=False)
    try:
        resolved_gate_dir.relative_to(resolved_run_dir)
    except ValueError as exc:
        raise AgentToolError(
            f"Campaign gate directory escaped the campaign run directory: {resolved_gate_dir}"
        ) from exc

    report_path = resolved_gate_dir / "worker_report.json"
    try:
        if report_path.is_symlink():
            report_path.unlink()
        elif report_path.exists():
            if not report_path.is_file():
                raise AgentToolError(
                    f"Refusing to replace a non-file campaign worker report path: {report_path}"
                )
            report_path.unlink()
    except OSError as exc:
        raise AgentToolError(
            f"Could not remove the previous campaign-owned worker report "
            f"{report_path}: {type(exc).__name__}: {exc}"
        ) from exc
    return report_path


def _worker_result_from_process(
    *,
    gate: CampaignGate,
    command: Sequence[str],
    process: WorkerProcess,
    expected_json_path: Path,
    repo_root: Path,
) -> dict[str, Any]:
    stdout_values = _stdout_values(process.stdout)
    report_path = expected_json_path.resolve(strict=False)
    report: Mapping[str, Any] | None = None
    diagnostics: list[dict[str, Any]] = []
    contract_error = False

    stdout_report_path: Path | None = None
    if stdout_values.get("JSON_REPORT"):
        stdout_report_path = _resolve_input_path(
            stdout_values["JSON_REPORT"],
            base=repo_root,
        )
        if stdout_report_path != report_path:
            diagnostics.append(
                _diagnostic(
                    "WORKER_REPORT_PATH_MISMATCH",
                    f"Worker {gate.gate_id} reported JSON path "
                    f"{stdout_report_path}, but the campaign assigned "
                    f"{report_path}.",
                )
            )
            contract_error = True

    if report_path.is_file():
        try:
            report = _load_json_mapping(report_path, label="Worker JSON report")
        except AgentToolError as exc:
            diagnostics.append(_diagnostic("WORKER_REPORT_INVALID", str(exc)))
            contract_error = True
    else:
        diagnostics.append(
            _diagnostic(
                "WORKER_REPORT_MISSING",
                f"Worker did not produce its required JSON report: {report_path}",
            )
        )
        contract_error = True

    report_artifacts = (
        dict(report.get("artifacts") or {})
        if isinstance(report, Mapping) and isinstance(report.get("artifacts"), Mapping)
        else {}
    )
    report_diagnostics = (
        list(report.get("diagnostics") or [])
        if isinstance(report, Mapping) and isinstance(report.get("diagnostics"), list)
        else []
    )
    diagnostics.extend(item for item in report_diagnostics if isinstance(item, Mapping))

    raw_status = (
        str(report.get("status"))
        if isinstance(report, Mapping) and report.get("status") not in (None, "")
        else stdout_values.get("STATUS")
    )
    report_exit_code = (
        int(report.get("exit_code"))
        if isinstance(report, Mapping)
        and isinstance(report.get("exit_code"), int)
        and not isinstance(report.get("exit_code"), bool)
        else None
    )
    process_exit_code = int(process.exit_code)
    if process.timed_out:
        diagnostics.append(
            _diagnostic(
                "WORKER_PROCESS_TIMED_OUT",
                f"Worker {gate.gate_id} exceeded its campaign timeout.",
            )
        )
        contract_error = True
    if process_exit_code != 0:
        diagnostics.append(
            _diagnostic(
                "WORKER_PROCESS_NONZERO_EXIT",
                f"Worker {gate.gate_id} process exited with "
                f"{process_exit_code}; a JSON PASS cannot override process failure.",
            )
        )
        contract_error = True
    if report is not None and report_exit_code is None:
        diagnostics.append(
            _diagnostic(
                "WORKER_REPORT_EXIT_CODE_MISSING",
                f"Worker {gate.gate_id} JSON report does not contain an integer exit_code.",
            )
        )
        contract_error = True
    elif report_exit_code is not None and report_exit_code != process_exit_code:
        diagnostics.append(
            _diagnostic(
                "WORKER_EXIT_CODE_MISMATCH",
                f"Worker {gate.gate_id} process exit {process_exit_code} "
                f"differs from report exit {report_exit_code}.",
            )
        )
        contract_error = True

    log_path = report_artifacts.get("log") or stdout_values.get("LOG")
    return {
        "command": list(command),
        "import_source": None,
        "exit_code": process_exit_code,
        "process_exit_code": process_exit_code,
        "report_exit_code": report_exit_code,
        "raw_status": raw_status,
        "json_report": str(report_path) if report_path.is_file() else None,
        "log": log_path,
        "artifacts": report_artifacts,
        "git": (
            dict(report.get("git") or {})
            if isinstance(report, Mapping) and isinstance(report.get("git"), Mapping)
            else {}
        ),
        "diagnostics": diagnostics,
        "worker_commands": (
            list(report.get("commands") or [])
            if isinstance(report, Mapping) and isinstance(report.get("commands"), list)
            else []
        ),
        "worker_stdout": process.stdout,
        "worker_stderr": process.stderr,
        "timed_out": process.timed_out,
        "_report": report,
        "_missing_report": report is None,
        "_contract_error": contract_error,
    }


def _import_result(
    *,
    gate: CampaignGate,
    repo_root: Path,
) -> dict[str, Any]:
    request = gate.request
    source_path = _resolve_input_path(str(request["source"]), base=repo_root)
    diagnostics: list[dict[str, Any]] = []
    report: Mapping[str, Any] | None = None
    if not source_path.is_file():
        diagnostics.append(
            _diagnostic(
                "IMPORTED_EVIDENCE_MISSING",
                f"Imported evidence source does not exist: {source_path}",
            )
        )
    elif source_path.suffix.lower() == ".json":
        try:
            report = _load_json_mapping(source_path, label="Imported evidence")
        except AgentToolError as exc:
            diagnostics.append(_diagnostic("IMPORTED_EVIDENCE_INVALID", str(exc)))

    artifacts: dict[str, Any] = {}
    git: dict[str, Any] = {}
    worker_commands: list[Any] = []
    raw_status: str | None = None
    exit_code: int | None = None
    source_report_exit_code: int | None = None
    json_report: str | None = None
    log: Any = None
    if report is not None:
        raw_status = str(report.get("status")) if report.get("status") not in (None, "") else None
        if isinstance(report.get("exit_code"), int) and not isinstance(
            report.get("exit_code"),
            bool,
        ):
            exit_code = int(report["exit_code"])
            source_report_exit_code = exit_code
        if isinstance(report.get("artifacts"), Mapping):
            artifacts.update(report["artifacts"])
        if isinstance(report.get("git"), Mapping):
            git.update(report["git"])
        if isinstance(report.get("commands"), list):
            worker_commands.extend(report["commands"])
        if isinstance(report.get("diagnostics"), list):
            diagnostics.extend(item for item in report["diagnostics"] if isinstance(item, Mapping))
        json_report = str(source_path)
        log = artifacts.get("log")

    if request.get("status") is not None:
        declared_status = str(request["status"])
        if raw_status is not None and raw_status != declared_status:
            diagnostics.append(
                _diagnostic(
                    "IMPORTED_STATUS_MISMATCH",
                    f"Imported report status {raw_status} differs from declared "
                    f"status {declared_status}.",
                )
            )
        raw_status = raw_status or declared_status
    if request.get("exit_code") is not None:
        declared_exit = int(request["exit_code"])
        if exit_code is not None and exit_code != declared_exit:
            diagnostics.append(
                _diagnostic(
                    "IMPORTED_EXIT_CODE_MISMATCH",
                    f"Imported report exit code {exit_code} differs from declared "
                    f"exit code {declared_exit}.",
                )
            )
        exit_code = exit_code if exit_code is not None else declared_exit
    if request.get("json_report") is not None:
        json_report = str(_resolve_input_path(str(request["json_report"]), base=repo_root))
    if request.get("log") is not None:
        log = str(_resolve_input_path(str(request["log"]), base=repo_root))
    if isinstance(request.get("artifacts"), Mapping):
        artifacts.update(request["artifacts"])
    if isinstance(request.get("git"), Mapping):
        if git and dict(request["git"]) != git:
            diagnostics.append(
                _diagnostic(
                    "IMPORTED_GIT_MISMATCH",
                    "Imported report Git provenance differs from the declared "
                    "campaign import provenance.",
                )
            )
        if not git:
            git.update(request["git"])
    if isinstance(request.get("diagnostics"), list):
        diagnostics.extend(item for item in request["diagnostics"] if isinstance(item, Mapping))

    if raw_status is None:
        diagnostics.append(
            _diagnostic(
                "IMPORTED_STATUS_MISSING",
                "Imported documentary/manual evidence must provide a status.",
            )
        )
    if exit_code is None:
        exit_code = 0 if raw_status == "PASS" else 2

    contract_error_codes = {
        "IMPORTED_EVIDENCE_MISSING",
        "IMPORTED_EVIDENCE_INVALID",
        "IMPORTED_STATUS_MISMATCH",
        "IMPORTED_EXIT_CODE_MISMATCH",
        "IMPORTED_GIT_MISMATCH",
        "IMPORTED_STATUS_MISSING",
    }
    contract_error = any(
        isinstance(item, Mapping) and item.get("code") in contract_error_codes
        for item in diagnostics
    )

    return {
        "command": None,
        "import_source": str(source_path),
        "exit_code": exit_code,
        "process_exit_code": None,
        "report_exit_code": source_report_exit_code,
        "raw_status": raw_status,
        "json_report": json_report,
        "log": log,
        "artifacts": artifacts,
        "git": git,
        "diagnostics": diagnostics,
        "worker_commands": worker_commands,
        "worker_stdout": "",
        "worker_stderr": "",
        "timed_out": False,
        "evidence_label": request.get("evidence_label"),
        "_report": report,
        "_missing_report": not source_path.is_file(),
        "_contract_error": contract_error,
    }


def _entry_statuses(report: Any) -> dict[str, str]:
    if not isinstance(report, Mapping):
        return {}
    matrix_validation = report.get("matrix_validation")
    if not isinstance(matrix_validation, Mapping):
        return {}
    entries = matrix_validation.get("entries")
    if not isinstance(entries, list):
        return {}
    return {
        str(entry["id"]): str(entry["status"])
        for entry in entries
        if isinstance(entry, Mapping)
        and entry.get("id") not in (None, "")
        and entry.get("status") not in (None, "")
    }


def _evaluate_expectation(
    gate: CampaignGate,
    result: Mapping[str, Any],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    diagnostics: list[dict[str, Any]] = []
    raw_status = result.get("raw_status")
    exit_code = result.get("exit_code")
    status_match = raw_status in gate.expected_outcome.statuses
    if not status_match:
        diagnostics.append(
            _diagnostic(
                "GATE_STATUS_UNEXPECTED",
                f"Gate {gate.gate_id} returned status {raw_status!r}; expected one of "
                + ", ".join(gate.expected_outcome.statuses)
                + ".",
            )
        )

    exit_match = True
    if gate.expected_outcome.exit_codes is not None:
        exit_match = exit_code in gate.expected_outcome.exit_codes
        if not exit_match:
            diagnostics.append(
                _diagnostic(
                    "GATE_EXIT_CODE_UNEXPECTED",
                    f"Gate {gate.gate_id} returned exit code {exit_code!r}; expected "
                    + ", ".join(str(item) for item in gate.expected_outcome.exit_codes)
                    + ".",
                )
            )

    entry_matches: dict[str, Any] = {}
    actual_entry_statuses = _entry_statuses(result.get("_report"))
    for entry_id, allowed in gate.expected_outcome.matrix_entries.items():
        actual = actual_entry_statuses.get(entry_id)
        matched = actual in allowed
        entry_matches[entry_id] = {
            "actual": actual,
            "allowed": list(allowed),
            "matched": matched,
        }
        if not matched:
            diagnostics.append(
                _diagnostic(
                    "MATRIX_ENTRY_OUTCOME_UNEXPECTED",
                    f"Gate {gate.gate_id} matrix entry {entry_id} returned "
                    f"{actual!r}; expected one of {', '.join(allowed)}.",
                )
            )

    matched = (
        status_match and exit_match and all(item["matched"] for item in entry_matches.values())
    )
    return {
        "matched": matched,
        "status": {
            "actual": raw_status,
            "allowed": list(gate.expected_outcome.statuses),
            "matched": status_match,
        },
        "exit_code": {
            "actual": exit_code,
            "allowed": (
                None
                if gate.expected_outcome.exit_codes is None
                else list(gate.expected_outcome.exit_codes)
            ),
            "matched": exit_match,
        },
        "matrix_entries": entry_matches,
    }, diagnostics


def _evaluate_provenance(
    *,
    gate: CampaignGate,
    result: Mapping[str, Any],
    campaign_head: str,
    actual_head: str,
    live_source_identity_matches: bool,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    diagnostics: list[dict[str, Any]] = []
    report_head = _cybsim_head_from_git(result.get("git"))
    if report_head is None:
        diagnostics.append(
            _diagnostic(
                "GATE_CYBSIM_HEAD_MISSING",
                f"Gate {gate.gate_id} result does not record git.cybsim.head.",
            )
        )
    elif report_head != gate.provenance.cybsim_head:
        diagnostics.append(
            _diagnostic(
                "GATE_CYBSIM_HEAD_MISMATCH",
                f"Gate {gate.gate_id} result HEAD {report_head} does not match "
                f"declared {gate.provenance.mode} provenance "
                f"{gate.provenance.cybsim_head}.",
            )
        )

    if gate.provenance.mode == "current":
        if not live_source_identity_matches:
            diagnostics.append(
                _diagnostic(
                    "CAMPAIGN_LIVE_SOURCE_IDENTITY_MISMATCH",
                    f"Current gate {gate.gate_id} cannot validate against a campaign "
                    "whose declared live-source identity differs from the repository.",
                )
            )
        if gate.provenance.cybsim_head != campaign_head:
            diagnostics.append(
                _diagnostic(
                    "CURRENT_GATE_DECLARED_HEAD_MISMATCH",
                    f"Current gate {gate.gate_id} does not declare campaign HEAD {campaign_head}.",
                )
            )
        if report_head is not None and report_head != actual_head:
            diagnostics.append(
                _diagnostic(
                    "CURRENT_GATE_ACTUAL_HEAD_MISMATCH",
                    f"Current gate {gate.gate_id} report HEAD {report_head} differs "
                    f"from actual live-source HEAD {actual_head}.",
                )
            )

    return {
        "mode": gate.provenance.mode,
        "declared_cybsim_head": gate.provenance.cybsim_head,
        "report_cybsim_head": report_head,
        "campaign_cybsim_head": campaign_head,
        "actual_cybsim_head": actual_head,
        "matched": not diagnostics,
    }, diagnostics


def _normalized_gate_status(
    *,
    raw_status: Any,
    exit_code: Any,
    expectation_matched: bool,
    provenance_matched: bool,
    missing_report: bool,
    fatal_preflight: bool,
    contract_error: bool,
) -> str:
    if missing_report:
        return GATE_MISSING_REPORT
    if fatal_preflight or contract_error or not expectation_matched or not provenance_matched:
        return GATE_FAIL
    if raw_status == "PASS" and exit_code == 0:
        return GATE_PASS
    if raw_status == "SKIP_UNAVAILABLE":
        return GATE_UNAVAILABLE
    if raw_status == "PENDING":
        return GATE_PENDING
    if raw_status == "REQUIRES_AUTHOR_GUI_REVIEW":
        return GATE_AUTHOR_REVIEW
    return GATE_FAIL


def _gate_result_base(
    *,
    index: int,
    gate: CampaignGate,
    dependency_decision: Mapping[str, Any],
) -> dict[str, Any]:
    return {
        "index": index,
        "gate_id": gate.gate_id,
        "evidence_domain": gate.evidence_domain,
        "worker": gate.worker,
        "required": gate.required,
        "independent": gate.independent,
        "depends_on": list(gate.depends_on),
        "dependency_decision": dict(dependency_decision),
        "frame_nodes": list(gate.frame_nodes),
        "expected_outcome": gate.expected_outcome.to_dict(),
        "declared_provenance": gate.provenance.to_dict(),
    }


def _blocked_gate_result(
    *,
    index: int,
    gate: CampaignGate,
    unsatisfied: Sequence[str],
) -> dict[str, Any]:
    diagnostic = _diagnostic(
        "GATE_DEPENDENCY_UNSATISFIED",
        f"Gate {gate.gate_id} was not run because explicit dependency gate(s) "
        f"did not pass: {', '.join(unsatisfied)}.",
    )
    result = _gate_result_base(
        index=index,
        gate=gate,
        dependency_decision={
            "decision": "BLOCKED",
            "unsatisfied": list(unsatisfied),
        },
    )
    result.update(
        {
            "status": GATE_BLOCKED,
            "raw_status": None,
            "exit_code": None,
            "process_exit_code": None,
            "report_exit_code": None,
            "command": None,
            "import_source": None,
            "json_report": None,
            "log": None,
            "artifacts": {},
            "git": {},
            "diagnostics": [diagnostic],
            "worker_commands": [],
            "worker_stdout": "",
            "worker_stderr": "",
            "timed_out": False,
            "expectation": {"matched": False, "reason": "dependency_blocked"},
            "provenance": {"matched": False, "reason": "dependency_blocked"},
        }
    )
    return result


def _write_campaign_log(report: Mapping[str, Any], path: Path) -> None:
    campaign = report.get("campaign_validation")
    campaign_data = campaign if isinstance(campaign, Mapping) else {}
    lines = [
        "CybSim validation campaign",
        f"campaign_id: {campaign_data.get('campaign_id')}",
        f"status: {report.get('status')}",
        f"exit_code: {report.get('exit_code')}",
        f"started_at: {report.get('started_at')}",
        f"finished_at: {report.get('finished_at')}",
        f"{POLICY_CONTINUE}: {campaign_data.get('policies', {}).get(POLICY_CONTINUE) if isinstance(campaign_data.get('policies'), Mapping) else None}",
        f"{POLICY_STRICT_AGGREGATE}: {campaign_data.get('policies', {}).get(POLICY_STRICT_AGGREGATE) if isinstance(campaign_data.get('policies'), Mapping) else None}",
        "",
        "gates:",
    ]
    for gate in campaign_data.get("gates", []) or []:
        if not isinstance(gate, Mapping):
            continue
        dependency = gate.get("dependency_decision")
        dependency_label = dependency.get("decision") if isinstance(dependency, Mapping) else None
        lines.append(
            "  - "
            f"{gate.get('index'):03d} {gate.get('gate_id')} "
            f"worker={gate.get('worker')} required={gate.get('required')} "
            f"status={gate.get('status')} raw={gate.get('raw_status')} "
            f"process_exit={gate.get('process_exit_code')} "
            f"report_exit={gate.get('report_exit_code')} "
            f"timed_out={gate.get('timed_out')} "
            f"dependency={dependency_label}"
        )
        if gate.get("command"):
            lines.append("    command: " + " ".join(str(item) for item in gate["command"]))
        if gate.get("import_source"):
            lines.append(f"    import_source: {gate.get('import_source')}")
        if gate.get("json_report"):
            lines.append(f"    json_report: {gate.get('json_report')}")
        if gate.get("log"):
            lines.append(f"    log: {gate.get('log')}")
        for diagnostic in gate.get("diagnostics", []) or []:
            if isinstance(diagnostic, Mapping):
                lines.append(
                    "    diagnostic: "
                    f"{diagnostic.get('severity')} {diagnostic.get('code')}: "
                    f"{diagnostic.get('message')}"
                )
    lines.extend(["", "summary:", json.dumps(campaign_data.get("summary", {}), sort_keys=True)])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_campaign(
    *,
    repo_root: Path,
    cybsim_root: Path,
    campaign_path: Path,
    run_id: str | None,
    json_out: str | None,
    worker_runner: WorkerRunner = default_worker_runner,
    now: dt.datetime | None = None,
) -> tuple[int, dict[str, Any]]:
    campaign_path = campaign_path.resolve(strict=False)
    campaign = load_campaign(campaign_path)
    now_value = now or dt.datetime.now()
    started_at = now_value.isoformat(timespec="seconds")

    pyx_git = collect_git_identity(repo_root)
    cybsim_git = collect_git_identity(cybsim_root)
    verify_independent_git_roots(pyx_git, cybsim_git)
    paths = allocate_run_paths(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        tool_name=TOOL_NAME,
        run_id=run_id or campaign.campaign_id,
        log_root=None,
        json_out=json_out,
        now=now_value,
    )
    report = make_base_report(
        tool=TOOL_NAME,
        paths=paths,
        pyx_git=pyx_git,
        cybsim_git=cybsim_git,
        started_at=started_at,
    )
    report["artifacts"]["campaign"] = str(campaign_path)
    report["campaign_validation"] = {
        "schema_version": CAMPAIGN_REPORT_SCHEMA_VERSION,
        "campaign_schema_version": CAMPAIGN_SCHEMA_VERSION,
        "campaign_id": campaign.campaign_id,
        "campaign": campaign.to_dict(),
        "policies": dict(campaign.policies),
        "declared_live_source": dict(campaign.live_source),
        "actual_live_source": cybsim_git.to_dict(),
        "gates": [],
        "summary": {},
        "aggregate_status": "PENDING",
    }

    declared_root = _resolve_input_path(
        campaign.live_source["root"],
        base=repo_root,
    )
    live_identity_diagnostics: list[dict[str, Any]] = []
    if declared_root != cybsim_git.root:
        live_identity_diagnostics.append(
            _diagnostic(
                "CAMPAIGN_LIVE_SOURCE_ROOT_MISMATCH",
                f"Campaign live-source root {declared_root} differs from actual "
                f"CybSim Git root {cybsim_git.root}.",
            )
        )
    if campaign.live_source["head"] != cybsim_git.head:
        live_identity_diagnostics.append(
            _diagnostic(
                "CAMPAIGN_LIVE_SOURCE_HEAD_MISMATCH",
                f"Campaign live-source HEAD {campaign.live_source['head']} differs "
                f"from actual CybSim HEAD {cybsim_git.head}.",
            )
        )
    if campaign.live_source["branch"] != cybsim_git.branch:
        live_identity_diagnostics.append(
            _diagnostic(
                "CAMPAIGN_LIVE_SOURCE_BRANCH_MISMATCH",
                f"Campaign live-source branch {campaign.live_source['branch']} differs "
                f"from actual CybSim branch {cybsim_git.branch}.",
            )
        )
    report["diagnostics"].extend(live_identity_diagnostics)
    live_source_identity_matches = not live_identity_diagnostics

    results_by_gate: dict[str, dict[str, Any]] = {}
    gate_results: list[dict[str, Any]] = report["campaign_validation"]["gates"]
    for index, gate in enumerate(campaign.gates, start=1):
        unsatisfied = [
            dependency
            for dependency in gate.depends_on
            if results_by_gate.get(dependency, {}).get("status") != GATE_PASS
        ]
        if unsatisfied:
            gate_result = _blocked_gate_result(
                index=index,
                gate=gate,
                unsatisfied=unsatisfied,
            )
            gate_results.append(gate_result)
            results_by_gate[gate.gate_id] = gate_result
            continue

        preflight_diagnostics, fatal_preflight = _matrix_preflight(
            gate=gate,
            repo_root=repo_root,
            cybsim_root=cybsim_root,
        )
        dependency_decision = {"decision": "RUN", "unsatisfied": []}
        base = _gate_result_base(
            index=index,
            gate=gate,
            dependency_decision=dependency_decision,
        )

        if gate.worker in IMPORT_WORKERS:
            raw_result = _import_result(gate=gate, repo_root=repo_root)
        elif fatal_preflight:
            raw_result = {
                "command": None,
                "import_source": None,
                "exit_code": None,
                "process_exit_code": None,
                "report_exit_code": None,
                "raw_status": None,
                "json_report": None,
                "log": None,
                "artifacts": {},
                "git": {},
                "diagnostics": [],
                "worker_commands": [],
                "worker_stdout": "",
                "worker_stderr": "",
                "timed_out": False,
                "_report": None,
                "_missing_report": False,
                "_contract_error": True,
            }
        else:
            try:
                expected_json_path = _prepare_worker_report_path(
                    run_dir=paths.run_dir,
                    gate_directory_name=(f"{index:03d}_{sanitize_label(gate.gate_id)}"),
                )
            except AgentToolError as exc:
                fatal_preflight = True
                preflight_diagnostics.append(
                    _diagnostic(
                        "CAMPAIGN_WORKER_REPORT_PATH_UNSAFE",
                        f"Gate {gate.gate_id} cannot prepare its campaign-owned "
                        f"worker report path: {exc}",
                    )
                )
                raw_result = {
                    "command": None,
                    "import_source": None,
                    "exit_code": None,
                    "process_exit_code": None,
                    "report_exit_code": None,
                    "raw_status": None,
                    "json_report": None,
                    "log": None,
                    "artifacts": {},
                    "git": {},
                    "diagnostics": [],
                    "worker_commands": [],
                    "worker_stdout": "",
                    "worker_stderr": "",
                    "timed_out": False,
                    "_report": None,
                    "_missing_report": False,
                    "_contract_error": True,
                }
            else:
                worker_run_id = f"{paths.run_dir.name}_{index:03d}_{sanitize_label(gate.gate_id)}"
                command = build_worker_command(
                    repo_root=repo_root,
                    cybsim_root=cybsim_root,
                    gate=gate,
                    run_id=worker_run_id,
                    json_out=expected_json_path,
                )
                timeout_value = gate.request.get("timeout_seconds")
                timeout_seconds = None if timeout_value is None else float(timeout_value)
                try:
                    process = worker_runner(
                        gate=gate,
                        command=command,
                        cwd=repo_root,
                        timeout_seconds=timeout_seconds,
                    )
                except Exception as exc:
                    process = WorkerProcess(
                        exit_code=EXIT_CODES[STATUS_INTERNAL_ERROR],
                        stdout="",
                        stderr=f"{type(exc).__name__}: {exc}",
                    )
                    preflight_diagnostics.append(
                        _diagnostic(
                            "CAMPAIGN_WORKER_RUNNER_FAILED",
                            f"Worker runner failed for gate {gate.gate_id}: "
                            f"{type(exc).__name__}: {exc}",
                        )
                    )
                raw_result = _worker_result_from_process(
                    gate=gate,
                    command=command,
                    process=process,
                    expected_json_path=expected_json_path,
                    repo_root=repo_root,
                )
                report["commands"].append(
                    {
                        "gate_id": gate.gate_id,
                        "expression": list(command),
                        "exit_code": process.exit_code,
                        "timed_out": process.timed_out,
                    }
                )

        raw_result["diagnostics"] = [
            *preflight_diagnostics,
            *list(raw_result.get("diagnostics") or []),
        ]
        expectation, expectation_diagnostics = _evaluate_expectation(
            gate,
            raw_result,
        )
        provenance, provenance_diagnostics = _evaluate_provenance(
            gate=gate,
            result=raw_result,
            campaign_head=campaign.live_source["head"],
            actual_head=cybsim_git.head,
            live_source_identity_matches=live_source_identity_matches,
        )
        raw_result["diagnostics"].extend(expectation_diagnostics)
        raw_result["diagnostics"].extend(provenance_diagnostics)
        normalized_status = _normalized_gate_status(
            raw_status=raw_result.get("raw_status"),
            exit_code=raw_result.get("exit_code"),
            expectation_matched=bool(expectation["matched"]),
            provenance_matched=bool(provenance["matched"]),
            missing_report=bool(raw_result.get("_missing_report")),
            fatal_preflight=fatal_preflight,
            contract_error=bool(raw_result.get("_contract_error")),
        )

        gate_result = {
            **base,
            **{key: value for key, value in raw_result.items() if not key.startswith("_")},
            "status": normalized_status,
            "expectation": expectation,
            "provenance": provenance,
        }
        gate_results.append(gate_result)
        results_by_gate[gate.gate_id] = gate_result

    required_unsatisfied = [
        result["gate_id"]
        for result in gate_results
        if result.get("required") is True and result.get("status") != GATE_PASS
    ]
    status_counts: dict[str, int] = {}
    for result in gate_results:
        status = str(result.get("status") or GATE_FAIL)
        status_counts[status] = status_counts.get(status, 0) + 1

    aggregate_pass = live_source_identity_matches and not required_unsatisfied
    report["campaign_validation"]["summary"] = {
        "gate_count": len(gate_results),
        "required_gate_count": sum(1 for result in gate_results if result.get("required") is True),
        "optional_gate_count": sum(1 for result in gate_results if result.get("required") is False),
        "status_counts": status_counts,
        "required_unsatisfied": required_unsatisfied,
        "live_source_identity_matches": live_source_identity_matches,
    }
    report["campaign_validation"]["aggregate_status"] = "PASS" if aggregate_pass else "FAIL"
    if aggregate_pass:
        report["status"] = STATUS_PASS
        report["exit_code"] = EXIT_CODES[STATUS_PASS]
    else:
        report["status"] = STATUS_SOURCE_ERROR
        report["exit_code"] = EXIT_CODES[STATUS_SOURCE_ERROR]
        if required_unsatisfied:
            report["diagnostics"].append(
                _diagnostic(
                    "REQUIRED_CAMPAIGN_GATES_UNSATISFIED",
                    "Required campaign gate(s) did not pass: " + ", ".join(required_unsatisfied),
                )
            )

    report["finished_at"] = dt.datetime.now().isoformat(timespec="seconds")
    write_json_report(report, paths.json_path)
    _write_campaign_log(report, paths.log_path)
    return int(report["exit_code"]), report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Run a typed, non-abortive CybSim validation campaign using only "
            "whitelisted operational workers."
        )
    )
    parser.add_argument(
        "--campaign",
        required=True,
        help="Path to a cybsim-validation-campaign-v1 JSON document.",
    )
    parser.add_argument(
        "--cybsim-root",
        help="Independent CybSim repository root containing package.mo.",
    )
    parser.add_argument(
        "--run-id",
        help="Stable run id below notes/agent-runs/YYYY-MM-DD/.",
    )
    parser.add_argument("--json-out", help="Optional safe campaign JSON report path.")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        repo_root = find_repo_root()
        cybsim_root = resolve_cybsim_root(
            repo_root,
            explicit=args.cybsim_root,
        )
        campaign_path = _resolve_input_path(args.campaign, base=repo_root)
        exit_code, report = run_campaign(
            repo_root=repo_root,
            cybsim_root=cybsim_root,
            campaign_path=campaign_path,
            run_id=args.run_id,
            json_out=args.json_out,
            worker_runner=default_worker_runner,
        )
    except ValueError as exc:
        print(f"ERROR={exc}", file=sys.stderr)
        return EXIT_CODES[STATUS_TOOL_ERROR]
    except AgentToolError as exc:
        print(f"ERROR={exc}", file=sys.stderr)
        return EXIT_CODES[STATUS_TOOL_ERROR]
    except Exception as exc:  # pragma: no cover - defensive CLI boundary
        print(f"ERROR={type(exc).__name__}: {exc}", file=sys.stderr)
        return EXIT_CODES[STATUS_INTERNAL_ERROR]

    summary = report["campaign_validation"]["summary"]
    print(f"STATUS={report['status']}")
    print(f"EXIT_CODE={exit_code}")
    print(f"CAMPAIGN_ID={report['campaign_validation']['campaign_id']}")
    print(f"JSON_REPORT={report['artifacts']['json_report']}")
    print(f"LOG={report['artifacts']['log']}")
    print(
        "SUMMARY="
        f"gates={summary['gate_count']},"
        f"required={summary['required_gate_count']},"
        f"unsatisfied={len(summary['required_unsatisfied'])}"
    )
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
