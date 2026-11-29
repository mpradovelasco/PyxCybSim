"""Execute a pinned experiment through the selected Windows MXC worker launcher."""

from contextlib import ExitStack, redirect_stdout
from dataclasses import dataclass, replace
from hashlib import sha256
from pathlib import Path
import sys
from uuid import uuid4

from core.config.paths import installation_tree_root
from core.llm._codex_workspace import MAX_FILE_BYTES, review_path
from core.scenarios.experiment_specs import ExperimentSpecError, parse_experiment_spec_file

from ..viewmodels.diagnostics import DiagnosticStage, WorkbenchDiagnostic
from ..viewmodels.execution import (
    ExperimentExecutionFailureKind,
    ExperimentExecutionRequest,
    ExperimentExecutionResult,
    ExperimentExecutionStatus,
)
from . import a1_windows_files, scientific_result_wire as wire
from .experiment_execution_service import run_internal_experiment_spec
from .experimentspec_service import analyze_experiment_spec_file
from .result_artifact_service import summarize_experiment_run_result


@dataclass(frozen=True)
class BindResult:
    ok: bool
    diagnostics: tuple


def _source_scope(grant, source):
    project = grant.directory()
    source = Path(source).absolute()
    installed = installation_tree_root()
    for root in (project, installed):
        if root is not None and source.is_relative_to(root):
            if source.suffix.lower() != ".experimentspec":
                break
            return review_path(root, source.relative_to(root))
    raise ValueError("The experiment source is outside the authorized project and installed sources.")


class ScientificExecutor:
    """Host adapter. The opener owns the isolated command session and its job."""

    def __init__(self, grant, open_command_session, *, timeout=300, fixed_source=None, native_worker=None):
        self.grant = grant
        self._open = open_command_session
        self._timeout = timeout
        self._fixed_source = fixed_source
        self._native_worker = native_worker

    def execute(self, operation, path, cancellation, *, expected_sha256=None):
        if operation not in ("bind", "run"):
            raise ValueError("Unsupported scientific operation.")
        source = _source_scope(self.grant, path)
        if self._fixed_source is not None and source != self._fixed_source:
            raise ValueError("The experiment source differs from the D1 admission.")
        executable = Path(sys.executable).resolve(strict=True)
        if executable.is_relative_to(self.grant.directory()):
            raise ValueError("The scientific runtime must be outside the editable project.")
        request_id = uuid4().hex
        stdout = bytearray()
        truncated = False

        def receive(chunk):
            nonlocal truncated
            if chunk.stream == "stdout":
                if chunk.cap_reached or len(stdout) + len(chunk.data) > wire.MAX_REPLY:
                    truncated = True
                if not truncated:
                    stdout.extend(chunk.data)

        with ExitStack() as pinned:
            try:
                pinned.enter_context(a1_windows_files.pinned_directories(source.parent))
                fd = pinned.enter_context(a1_windows_files.open_revision(source))
            except FileNotFoundError:
                if operation == "run":
                    return ExperimentExecutionResult(
                        source, ExperimentExecutionStatus.FAILED, ExperimentExecutionFailureKind.MISSING_SOURCE,
                        message=f"Experiment source does not exist: {source}.",
                    )
                raise
            _, source_data = a1_windows_files.read_revision(source, fd, MAX_FILE_BYTES)
            digest = sha256(source_data).hexdigest()
            if expected_sha256 is not None and digest != expected_sha256:
                raise ValueError("The saved experiment revision has changed.")
            if cancellation.is_set():
                raise InterruptedError("Isolated experiment cancelled.")
            command = [str(executable), "-I", "-B", "-m", __name__, operation, request_id, str(source), digest]
            if self._native_worker is not None:
                exit_code, stdout = self._native_worker([*command, "--native"], cancellation)
                truncated = len(stdout) > wire.MAX_REPLY
            else:
                with self._open() as session:
                    result = session.command(command, on_output=receive, cancellation=cancellation,
                                             timeout=self._timeout, output_bytes_cap=wire.MAX_REPLY)
                exit_code = result.exit_code
                if result.cancellation_requested:
                    raise InterruptedError("Isolated experiment cancelled.")
            if cancellation.is_set():
                raise InterruptedError("Isolated experiment cancelled.")
            self.grant.directory()
            if truncated:
                raise ValueError("Isolated experiment result exceeds the transport limit.")
            if exit_code != 0:
                raise RuntimeError(f"Isolated experiment worker stopped with exit code {exit_code}.")
            reply = wire.load_reply(stdout)
            if (type(reply) is not dict or reply.keys() != {"request", "source_sha256", "operation", "result"}
                    or (reply["request"], reply["source_sha256"], reply["operation"])
                    != (request_id, digest, operation)):
                raise ValueError("Isolated experiment response did not match its request.")
            return _decode(operation, source, reply["result"])


def _decode(operation, source, payload):
    if operation == "bind":
        wire._fields(payload, "ok", "diagnostics")
        diagnostics = wire.decode_diagnostics(payload["diagnostics"], source)
        if type(payload["ok"]) is not bool or payload["ok"] == any(d.severity == "error" for d in diagnostics):
            raise ValueError("Inconsistent isolated bind response.")
        return BindResult(payload["ok"], diagnostics)

    wire._fields(payload, "status", "failure_kind", "message", "diagnostics", "materialized")
    status = ExperimentExecutionStatus(payload["status"])
    failure_kind = ExperimentExecutionFailureKind(payload["failure_kind"])
    diagnostics = wire.decode_diagnostics(payload["diagnostics"], source)
    result = ExperimentExecutionResult(
        source, status, failure_kind, wire._text(payload["message"]), source_path=source, diagnostics=diagnostics,
    )
    if not result.ok:
        if payload["materialized"] is not None or failure_kind is ExperimentExecutionFailureKind.NONE:
            raise ValueError("Inconsistent isolated experiment failure.")
        try:
            return replace(result, experiment_name=parse_experiment_spec_file(source).name)
        except ExperimentSpecError:
            return result
    if failure_kind is not ExperimentExecutionFailureKind.NONE or any(d.severity == "error" for d in diagnostics):
        raise ValueError("Inconsistent isolated experiment success.")
    spec = parse_experiment_spec_file(source)
    materialized = wire.decode_result(payload["materialized"], spec)
    summary = summarize_experiment_run_result(materialized, source_path=source)
    return replace(result, experiment_name=summary.experiment_name, summary=summary, raw_result=materialized)


def main(args):
    operation, request, source_string, digest, *mode = args
    if mode not in ([], ["--native"]):
        raise ValueError("Unsupported scientific worker mode.")
    source = Path(source_string)
    with source.open("rb") as stream:
        revision = stream.read(MAX_FILE_BYTES + 1)
    if len(revision) > MAX_FILE_BYTES or sha256(revision).hexdigest() != digest:
        raise ValueError("The saved experiment changed before isolated execution.")
    with redirect_stdout(sys.stderr):
        if operation == "bind":
            try:
                spec = parse_experiment_spec_file(source) if mode else None
            except ExperimentSpecError:
                spec = None  # The analyzer returns the canonical parser diagnostics.
            if spec is not None and spec.external is not None:
                diagnostics = (WorkbenchDiagnostic("error", "Use the external backend workflow.",
                                                    DiagnosticStage.MODEL_BINDING, code="external_backend"),)
                payload = {"ok": False, "diagnostics": wire.encode_diagnostics(diagnostics)}
            else:
                analysis = analyze_experiment_spec_file(source, model_bound=True, lower=True)
                payload = {"ok": analysis.ok, "diagnostics": wire.encode_diagnostics(analysis.diagnostics)}
        elif operation == "run":
            result = run_internal_experiment_spec(ExperimentExecutionRequest(source))
            payload = {
                "status": result.status.value, "failure_kind": result.failure_kind.value, "message": result.message,
                "diagnostics": wire.encode_diagnostics(result.diagnostics),
                "materialized": wire.encode_result(result.raw_result) if result.ok else None,
            }
        else:
            raise ValueError("Unsupported scientific operation.")
        response = wire.dump_reply({"request": request, "source_sha256": digest,
                                    "operation": operation, "result": payload})
    sys.stdout.buffer.write(response)


if __name__ == "__main__":
    main(sys.argv[1:])
