"""Export only bounded diagnostic metadata from a disposable guest's pilot.jsonl.

Run inside the guest with its Python and copy stdout through the qualification
evidence channel. The existing pilot report covers authentication, models and
workspace effects. This companion projection covers transport and turn outcomes.
"""

import argparse
import json
from pathlib import Path
import re

from core.llm.codex_agent import TURN_ERROR_CATEGORIES
from gui.pyxcybsim_workbench.services.codex_response_diagnostics import ERROR_CODES, PARAMS, SSE_EVENT_TYPES

CHECKS = frozenset("""
turn-reserved relay-request relay-upstream-start responses-http responses-error relay-media-probe relay-finished
response.completed response.failed response.incomplete error app-server-turn-accepted
app-server-error app-server-terminal app-server-correlation app-server-wait
app-server-wait-failed workbench-turn workbench-wait workbench-wait-expired
""".split())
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
        stdio_closed rpc_error protocol_error local_error""".split()),
    "terminal": {"response.completed", "response.failed", "response.incomplete", "error"},
    "mismatch": {"thread", "turn"},
    "status": {"completed", "failed", "interrupted", "other"},
}
BOOLS = frozenset("""will_retry inspection_limited observed_created observed_in_progress observed_output
    id_match upstream_write_started upstream_write_completed upstream_headers downstream_headers_written""".split())
COUNTS = frozenset("""trace_ms elapsed_ms deadline_ms sse_events sse_bytes malformed_events unknown_events
    responses_completed count prefix_bytes""".split())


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
        elif name in ("status", "codex_http_status") and type(value) is int and 100 <= value <= 599:
            result[name] = value
        elif name == "rpc_code" and type(value) is int and -32768 <= value <= -32000:
            result[name] = value
        elif name in ("status", "codex_http_status", "rpc_code", "terminal", "param", "last_event") and value is None:
            result[name] = None
        elif name in ENUMS and isinstance(value, str) and value in ENUMS[name]:
            result[name] = value
        elif name == "code" and isinstance(value, str) and value in ERROR_CODES | {"unclassified"}:
            result[name] = value
        elif name == "codex_error" and isinstance(value, str) and value in TURN_ERROR_CATEGORIES:
            result[name] = value
    return result


def export(path, stream):
    # Validate the entire bounded input before releasing any records.
    with path.open("rb") as source:
        data = source.read(1024 * 1024 + 1)
    if len(data) > 1024 * 1024:
        raise ValueError("pilot_trace_size_limit")
    references = {"trace_ref": {}, "request_ref": {}}
    records = [project(json.loads(line), references) for line in data.splitlines() if line.strip()]
    for record in records:
        if record is not None:
            print(json.dumps(record, separators=(",", ":")), file=stream)


if __name__ == "__main__":
    import sys

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    export(args.receipt, sys.stdout)
