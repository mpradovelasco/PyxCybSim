"""Export only bounded diagnostic metadata from a disposable guest's pilot.jsonl.

Run inside the guest with its Python and copy stdout through the qualification
evidence channel. The existing pilot report covers authentication, models and
workspace effects. This companion projection covers transport and turn outcomes.
"""

import argparse
import json
from pathlib import Path
import re

from core.llm._codex_stdio import FLOW_FAILURES, _METERED_METHODS
from core.llm.codex_agent import TURN_ERROR_CATEGORIES
from gui.pyxcybsim_workbench.services.codex_response_diagnostics import ERROR_CODES, PARAMS, SSE_EVENT_TYPES
from gui.pyxcybsim_workbench.services.codex_response_protocol import CONTRACT, FIELD_FAMILIES, ITEM_FAMILIES, STRUCTURAL_TYPES

# Historical v3 receipts used a fixed field-label vocabulary. New receipts
# carry only the classifiers and never carry the spelling of an extension.
_V3 = "d1-responses/codex-0.167.1/v3"
_V3_REPORTABLE_FIELD_KEYS = FIELD_FAMILIES | frozenset({
    "approval_request_id", "description", "environment", "error", "execution", "function",
    "metadata", "parameters", "recipient", "result", "schema", "server_label", "strict",
    "tool", "tool_calls", "tools", "trace_details", "execution_context", "unknown_fixture_extension",
})

CHECKS = frozenset("""
turn-reserved relay-request relay-upstream-start responses-http responses-error relay-media-probe relay-finished
response.completed response.failed response.incomplete error app-server-turn-accepted
app-server-error app-server-terminal app-server-correlation app-server-wait
app-server-jsonl-flow app-server-interrupt-started app-server-interrupt-ack d1-workbench-output
app-server-wait-failed workbench-turn workbench-wait workbench-wait-expired
d1-protocol-denied d1-post-policy d1-tool-denied d1-tool-start d1-tool-finished d1-project-consent-revoked
d1-project-consent d1-turn-settings-verified d1-function-item
""".split())
RULES = (
    {"siwc_d1_stream_" + name for name in """
        missing_terminal json event_type event_shape model_mismatch identity terminal_shape item_index
        item_identity item_arguments item_text terminal_identity terminal_output terminal_authority limit
    """.split()}
    | {"siwc_d1_content_" + name for name in """
        tool_fields unknown_fields item_identity item_status tool_private_metadata tool_metadata_shape tool_unsupported unattributed
        tool_name tool_arguments tool_artifact tool_caller tool_async tool_namespace tool_call_id tool_encrypted_item
        tool_encrypted_arguments tool_result call_reuse item_reuse response_ordinal response_reuse opaque_shape
        model_output reasoning_opaque_continuity reasoning_private_continuity reasoning_identity_continuity message_opaque_continuity
        message_metadata_continuity identity request_fields changed_history context provider_history size reasoning_provenance
    """.split()}
    | set("""
        siwc_d1_task_not_authorized siwc_d1_post_identity_changed siwc_d1_post_identity_missing
        siwc_d1_post_context_mismatch siwc_d1_post_opaque_content siwc_d1_post_denied siwc_d1_post_shape
        siwc_d1_post_input_type siwc_d1_post_message_type siwc_d1_post_unreviewable_content siwc_d1_post_declined
        siwc_d1_post_cancelled siwc_d1_review_deadline siwc_d1_turn_not_acknowledged siwc_d1_post_review_busy
        siwc_d1_project_revision_unavailable siwc_d1_scientific_caller_expired siwc_effective_scope_check_failed
        siwc_no_active_turn siwc_fixture_consent_expired siwc_d1_replay_transport unattributed_call
        siwc_d1_scientific_no_authority siwc_d1_scientific_busy siwc_d1_command_scope
        siwc_d1_turn_dispatch_mismatch siwc_d1_turn_settings_mismatch
    """.split())
)
ENUMS = {
    "param": PARAMS,
    "last_event": set(SSE_EVENT_TYPES) | {"other"},
    "mime": {"text/event-stream", "application/json", "text/html", "other", "missing"},
    "encoding": {"identity", "gzip", "deflate", "br", "zstd", "other"},
    "media_probe": {"sse", "empty", "unrecognized", "limit"},
    "stage": {"admission", "upstream", "downstream", "turn_start", "turn_events"},
    "reason": set("""not_forwarded scope_denied timeout truncated transport_error route_denied capability_denied
        request_size request_truncated request_shape shutdown redirect upstream_http_error unexpected_mime
        unsupported_encoding response_id_mismatch inspection_partial finished eof_before_terminal deadline
        stdio_closed rpc_error protocol_error local_error io_error cancelled""".split()) | RULES,
    "terminal": {"response.completed", "response.failed", "response.incomplete", "error"},
    "provider_terminal": {"response.completed", "response.failed", "response.incomplete", "error"},
    "accepted_terminal": {"response.completed", "response.failed", "response.incomplete", "error"},
    "mismatch": {"thread", "turn"},
    "status": {"completed", "failed", "interrupted", "other"},
    "contract": {CONTRACT, "d1-responses/codex-0.167.1/v1", "d1-responses/codex-0.167.1/v2", _V3,
                 "d1-responses/codex-0.167.1/v4", "d1-responses/codex-0.167.1/v5", "d1-responses/codex-0.167.1/v6"},
    "direction": {"provider_in", "post_out", "tool_dispatch"},
    "origin": {"provider_item", "actor_echo"},
    "item_family": ITEM_FAMILIES,
    "item_phase": {"added", "done", "terminal"},
    "field_family": FIELD_FAMILIES,
    "field_shape": set(STRUCTURAL_TYPES.values()) | {"other"},
    "decision": {"auto", "reviewed", "denied"},
    "effort": {"none", "minimal", "low", "medium", "high", "xhigh", "max", "ultra"},
    "rule": RULES | {"local_error", "protocol_error", "io_error", "deadline", "cancelled"},
    "operation": {"read", "bind", "run", "note", "check"},
    "outcome": RULES | {"completed", "failed", "local_error", "protocol_error", "io_error", "deadline", "cancelled"},
}
BOOLS = frozenset("""will_retry inspection_limited observed_created observed_in_progress observed_output
    id_match upstream_connected upstream_write_started upstream_write_completed upstream_headers
    downstream_headers_written tool_intent upstream_tls_verified replay_reasoning review_posts ephemeral
    decoded operation_validated metadata_present metadata_projected control_limit""".split())
COUNTS = frozenset("""trace_ms elapsed_ms deadline_ms sse_events sse_bytes malformed_events unknown_events
    responses_completed count prefix_bytes request_ordinal turn_ordinal replayed_reasoning_items
    item_position function_items_delivered wire_bytes read_span_ms terminal_taken server_callback_max_ms
    items peak_bytes updates finalized snapshots presentation_dropped""".split())
FLOW_GROUPS = {
    "decoded": _METERED_METHODS | {"rpc_reply", "other_request", "other_notice"},
    "incoming": frozenset("""depth bytes peak_depth peak_bytes merged producer_waits
        producer_wait_ms max_age_ms terminal_enqueued""".split()),
}
FLOW_GROUPS["notifications"] = FLOW_GROUPS["incoming"]


def project(record, references):
    if not isinstance(record, dict) or not isinstance(record.get("check"), str) or record["check"] not in CHECKS:
        return None
    result = {"check": record["check"]}
    for name, value in record.items():
        if name in ("trace_ref", "request_ref") and isinstance(value, str) and re.fullmatch("[0-9a-f]{16}", value):
            aliases = references[name]
            result[name] = aliases.setdefault(value, len(aliases) + 1)
        elif name in BOOLS and (type(value) is bool or value is None):
            result[name] = value
        elif name in COUNTS and type(value) is int and 0 <= value <= 2**53:
            result[name] = value
        elif record["check"] == "app-server-jsonl-flow" and name in FLOW_GROUPS and isinstance(value, dict):
            result[name] = {key: count for key, count in value.items()
                            if key in FLOW_GROUPS[name] and type(count) is int and 0 <= count <= 2**53}
        elif (record["check"] == "app-server-jsonl-flow" and name == "flow_failure"
              and (value is None or type(value) is str and value in FLOW_FAILURES)):
            result[name] = value
        elif name in ("status", "codex_http_status") and type(value) is int and 100 <= value <= 599:
            result[name] = value
        elif name == "rpc_code" and type(value) is int and -32768 <= value <= -32000:
            result[name] = value
        elif name in ("status", "codex_http_status", "rpc_code", "terminal", "provider_terminal",
                      "accepted_terminal", "param",
                      "last_event") and value is None:
            result[name] = None
        elif (name == "field_key" and record["check"] == "d1-protocol-denied"
              and record.get("contract") == _V3
              and record.get("origin") == "provider_item" and record.get("item_family") == "function_call"
              and record.get("field_family") == "unknown_field"
              and record.get("rule") == "siwc_d1_content_tool_fields"
              and type(value) is str and value in _V3_REPORTABLE_FIELD_KEYS):
            result[name] = value
        elif name in ENUMS and isinstance(value, str) and value in ENUMS[name]:
            result[name] = value
        elif name == "code" and isinstance(value, str) and value in ERROR_CODES | {"unclassified"}:
            result[name] = value
        elif name == "codex_error" and isinstance(value, str) and value in TURN_ERROR_CATEGORIES:
            result[name] = value
    return result


def export(path, stream):
    # A process can stop mid-append. A torn final record cannot erase earlier evidence.
    with path.open("rb") as source:
        data = source.read(1024 * 1024 + 1)
    if len(data) > 1024 * 1024:
        raise ValueError("pilot_trace_size_limit")
    references = {"trace_ref": {}, "request_ref": {}}
    lines = data.split(b"\n")
    records = [project(json.loads(line), references) for line in lines[:-1] if line.strip()]
    if lines[-1].strip():
        try:
            records.append(project(json.loads(lines[-1]), references))
        except (ValueError, RecursionError):
            pass
    for record in records:
        if record is not None:
            print(json.dumps(record, separators=(",", ":")), file=stream)


if __name__ == "__main__":
    import sys

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    export(args.receipt, sys.stdout)
