"""Optional Workbench tools for the native Codex dynamic-tool protocol."""

from concurrent.futures import InvalidStateError
from dataclasses import asdict
from hashlib import sha256
from heapq import nsmallest
import json
import os
from pathlib import Path
from queue import Full
from re import fullmatch
from threading import Event, Thread
from uuid import uuid4

from core.llm._codex_workspace import review_path
from core.models_py.specs import ModelSpecParseError, parse_model_spec
from core.scenarios.experiment_specs import ExperimentSpecError, parse_experiment_spec

from .agent_workspace_changes import read_pinned_revision
from .a1_windows_files import pinned_directories
from .experimentspec_service import analyze_experiment_spec_text, summarize_experiment_spec
from .modelspec_service import analyze_model_spec_text, summarize_model_spec
from .scientific_result_wire import encode_table_page


NAMESPACE = "pyxcybsim_science"
_EXTENSIONS = {".modelspec", ".experimentspec"}
_PAGE_SIZE = 50
_MAX_RESULT_TEXT = 32 * 1024
_PATH = {"type": "string", "minLength": 1, "maxLength": 1024}
_SHA = {"type": "string", "pattern": "^[0-9a-f]{64}$"}
_RESULT_CATEGORY = {"dataset": "dataset_artifacts", "metric": "metric_artifacts", "summary": "summary_artifacts"}
_STATIC_TOOLS = frozenset({"discover", "inspect", "validate"})


def _tool(name, description, properties, required=()):
    return {"type": "function", "name": name, "description": description, "inputSchema": {
        "type": "object", "properties": properties, "required": list(required), "additionalProperties": False,
    }}


_TOOLS = (
    _tool("discover", "List scientific declarations and subfolders in a project directory. Pass next as after.",
          {"directory": _PATH, "after": _PATH}),
    _tool("inspect", "Parse and summarize a saved model or experiment declaration without binding or running it.",
          {"path": _PATH}, ("path",)),
    _tool("validate", "Parse and statically validate a saved model or experiment declaration.",
          {"path": _PATH}, ("path",)),
    _tool("bind_lower", "Bind and lower a saved native experiment in the Scientific Worker without running it.",
          {"path": _PATH, "sha256": _SHA}, ("path",)),
    _tool("run", "Execute a saved native experiment in the Scientific Worker and send results to Monitor.",
          {"path": _PATH, "sha256": _SHA}, ("path",)),
    _tool("results", "Query run metadata or a page of rows for a named dataset, metric or summary.",
          {"result_id": {"type": "string", "pattern": "^[0-9a-f]{32}$"},
           "category": {"type": "string", "enum": list(_RESULT_CATEGORY)}, "name": _PATH, "table": _PATH,
           "offset": {"type": "integer", "minimum": 0, "maximum": 10_000_000},
           "limit": {"type": "integer", "minimum": 1, "maximum": 50}}, ("result_id",)),
)


def _response(ok, payload):
    text = json.dumps(payload, ensure_ascii=True, allow_nan=False)
    if len(text) > _MAX_RESULT_TEXT:
        ok, text = False, '{"error":"result_exceeds_tool_transport"}'
    return {"success": ok, "contentItems": [{"type": "inputText", "text": text}]}


def _diagnostics(items):
    return [{"severity": item.severity, "stage": item.stage.value, "code": item.code,
             "message": item.message, "line": item.line, "column": item.column} for item in items]


def _valid(value, schema):
    if schema["type"] == "integer":
        return type(value) is int and schema["minimum"] <= value <= schema["maximum"]
    return (type(value) is str and value and "\0" not in value and len(value) <= schema.get("maxLength", 64)
            and ("pattern" not in schema or fullmatch(schema["pattern"], value) is not None)
            and ("enum" not in schema or value in schema["enum"]))


class CodexScientificTools:
    """One worker operation at a time, with a session-local result reference."""

    def __init__(self, grant, executor, publish):
        self._grant = grant
        self._executor = executor
        self._publish = publish
        self._active = None
        self._last_run = None
        # Dynamic host tools have no native command approval RPC. Keep static
        # tools available when the selected policy requires reviewing commands.
        available = [tool for tool in _TOOLS if executor is not None or tool["name"] in _STATIC_TOOLS]
        self._tools = {tool["name"]: tool for tool in available}
        self.specs = [{"type": "namespace", "name": NAMESPACE, "description": "PyxCybSim scientific workbench",
                       "tools": available}]

    def close(self):
        if self._active is not None:
            thread, stop, _ = self._active
            stop.set()
            thread.join()

    def dispatch(self, call, reply, turn_cancelled=None):
        spec = self._tools.get(call.tool)
        if call.namespace != NAMESPACE or spec is None:
            reply.set_result(_response(False, {"error": "scientific_tool_unavailable"}))
            return
        schema, args = spec["inputSchema"], call.arguments
        properties = schema["properties"]
        if (type(args) is not dict or not set(schema["required"]) <= args.keys() <= properties.keys()
                or not all(_valid(value, properties[key]) for key, value in args.items())):
            reply.set_result(_response(False, {"error": "invalid_scientific_arguments"}))
            return
        if self._active is not None:
            thread, stop, pending = self._active
            if thread.is_alive() and (not pending.done() or stop.is_set()):
                reply.set_result(_response(False, {"error": "scientific_worker_busy"}))
                return
        stop = Event()
        reply.add_done_callback(lambda completed: stop.set() if completed.cancelled() else None)
        thread = Thread(target=self._handle, args=(call, reply, stop, turn_cancelled),
                        name="workbench-codex-science", daemon=True)
        self._active = thread, stop, reply
        thread.start()

    def _handle(self, call, reply, stop, turn_cancelled):
        if turn_cancelled is not None and turn_cancelled.is_set():
            reply.cancel()
            return
        try:
            ok, output, publication = self._execute(call.tool, call.arguments, stop)
        except (OSError, ValueError):
            ok, output, publication = False, {"error": "scientific_source_unavailable"}, None
        except Exception:
            ok, output, publication = False, {"error": "scientific_worker_failed"}, None
        response = _response(ok, output)
        if stop.is_set() or turn_cancelled is not None and turn_cancelled.is_set():
            reply.cancel()
            return
        try:
            if publication is not None:
                try:
                    self._publish(call, reply, *publication)
                except (Full, InterruptedError):
                    response = _response(False, {"error": "scientific_result_presentation_unavailable"})
            if response["success"] and call.tool == "run":
                self._last_run = output, publication[1].raw_result
            reply.set_result(response)
        except InvalidStateError:
            return

    def _execute(self, tool, args, stop):
        root = self._grant.directory()
        if tool == "discover":
            return True, self._discover(root, args, stop), None
        if tool == "results":
            return (*self._results(args), None)

        source = review_path(root, args["path"])
        suffix = source.suffix.lower()
        if suffix not in _EXTENSIONS or tool in ("bind_lower", "run") and suffix != ".experimentspec":
            return False, {"error": "unsupported_scientific_source"}, None
        data, _ = read_pinned_revision(source, grant=self._grant)
        if data is None:
            return False, {"error": "missing_scientific_source"}, None
        digest = sha256(data).hexdigest()
        location = {"path": source.relative_to(root).as_posix(), "sha256": digest}
        if args.get("sha256", digest) != digest:
            return False, {"error": "scientific_source_changed", **location}, None
        text = data.decode("utf-8-sig")
        if tool in ("inspect", "validate"):
            return (*self._analyze(tool, suffix, text, location), None)

        try:
            parsed = parse_experiment_spec(text, source_name=location["path"])
        except ExperimentSpecError:
            return (*self._analyze("validate", suffix, text, location), None)
        if parsed.external is not None:
            return False, {"error": "external_backend_requires_own_workflow", **location}, None
        operation = "bind" if tool == "bind_lower" else "run"
        result = self._executor.execute(operation, source, stop, expected_sha256=digest)
        output = dict(location, diagnostics=_diagnostics(result.diagnostics))
        if operation == "run":
            output.update(status=result.status.value, failure_kind=result.failure_kind.value)
            if result.ok:
                raw = result.raw_result
                resolution = raw.provenance.get("model_resolution") or {}
                output.update(result_id=uuid4().hex, outcomes=raw.outcome_count,
                              model=raw.lowered.model_contract.model_name,
                              model_module=resolution.get("declared_module"), model_origin=resolution.get("kind"),
                              backend=raw.provenance.get("execution_backend"),
                              datasets=list(raw.dataset_artifacts), metrics=list(raw.metric_artifacts),
                              summaries=list(raw.summary_artifacts))
        return result.ok, output, (operation, result)

    def _results(self, args):
        if self._last_run is None or args["result_id"] != self._last_run[0]["result_id"]:
            return False, {"error": "unknown_scientific_result"}
        metadata, raw = self._last_run
        if args.keys() == {"result_id"}:
            return True, metadata
        if "category" not in args or "name" not in args:
            return False, {"error": "scientific_artifact_requires_category_and_name"}
        category, name, key = args["category"], args["name"], args.get("table", "data")
        artifact = getattr(raw, _RESULT_CATEGORY[category]).get(name)
        table = None
        if artifact is not None:
            table = artifact.tables.get(key) if category == "dataset" else artifact.data if key == "data" else None
        if table is None:
            return False, {"error": "unknown_scientific_table"}
        page = encode_table_page(table, args.get("offset", 0), args.get("limit", 20))
        return True, dict(page, result_id=args["result_id"], category=category, name=name, table=key)

    @staticmethod
    def _analyze(tool, suffix, text, location):
        name = location["path"]
        is_model = suffix == ".modelspec"
        if tool == "inspect":
            try:
                spec = parse_model_spec(text) if is_model else parse_experiment_spec(text, source_name=name)
                summary = (summarize_model_spec if is_model else summarize_experiment_spec)(spec)
            except (ModelSpecParseError, ExperimentSpecError):
                pass
            else:
                return True, dict(location, summary=asdict(summary), diagnostics=[])
        analyze = analyze_model_spec_text if is_model else analyze_experiment_spec_text
        analysis = analyze(text, source_name=name, lower=False)
        return analysis.ok, dict(location, summary=asdict(analysis.summary) if analysis.summary else None,
                                 diagnostics=_diagnostics(analysis.diagnostics))

    def _discover(self, root, args, stop):
        directory = args.get("directory", ".")
        folder = root if directory == "." else review_path(root, directory)
        after = args.get("after", "")
        with pinned_directories(folder):
            self._grant.directory()

            def entries():
                with os.scandir(folder) as children:
                    for entry in children:
                        if stop.is_set():
                            raise InterruptedError()
                        name = entry.name
                        path = folder / name
                        is_dir = entry.is_dir(follow_symlinks=False)
                        if name <= after or not (is_dir or path.suffix.lower() in _EXTENSIONS):
                            continue
                        try:
                            review_path(root, path.relative_to(root))
                        except ValueError:
                            continue
                        yield name, "directory" if is_dir else path.suffix[1:].lower()

            page = nsmallest(_PAGE_SIZE + 1, entries())
        return {"directory": directory, "entries": [{"name": name, "kind": kind} for name, kind in page[:_PAGE_SIZE]],
                "next": page[_PAGE_SIZE - 1][0] if len(page) > _PAGE_SIZE else None}
