"""Native review/authorize/execute adapter; IPython is an optional frontend.

No namespace discovery, implicit conversation, source mutation or candidate
execution. Python hosts own explicit context snapshots and workflow freshness.
"""
from __future__ import annotations

import argparse
import json
import shlex
import threading
from collections.abc import Callable
from tokenize import DEDENT, INDENT
from uuid import uuid4

from . import contracts as c
from ._ipython_presentation import (
    _endpoint,
    exact_audit,
    has_remote_destination,
    preparation_summary,
    result_summary,
    review_summary,
    user_error,
)
from .assistance import AssistanceError, AssistanceOutcome, AssistanceService, PreparedQuestion
from .client import CancellationToken
from .context import selection_budget
from .prompts import SuppliedContext
from .rag import PreparedEmbedding
from .research import configured_backend
from .research_request import interpret_research, prepare_public_request
from .state import StateLocations, StateStore
from .workflows import PreparedWorkflow, WorkflowService

Preparation = PreparedQuestion | PreparedWorkflow | PreparedEmbedding


def _plain(value) -> str:
    """Quote controls/markup as plain text, never render provider HTML/Markdown."""
    return json.dumps(value, ensure_ascii=True, default=str)


class NativeAssistant:
    """One pending, single-use preview, backed exclusively by shared services.

    Call request -> prepare -> review -> authorize -> execute. Every new
    preparation invalidates the previous one. Reset forgets adapter state only;
    it never deletes profiles, caches or host-owned result objects.
    """

    def __init__(self, service: AssistanceService | None = None, *,
                 user_root=None, project_root=None, research_backend=None):
        if service is not None and any(v is not None for v in (user_root, project_root, research_backend)):
            raise AssistanceError("service_or_explicit_roots_required")
        self._service = service or AssistanceService(state=StateStore(
            StateLocations.resolve(user_root=user_root, project_root=project_root)),
            research_backend=research_backend,
            research_backend_factory=configured_backend if research_backend is None else None)
        self._workflows = WorkflowService(self._service)
        self._research = self._service.research_session()
        self._lock = threading.RLock()
        self._pending: Preparation | None = None
        self._authorization = None
        self._check: Callable[[], None] | None = None
        self._active: CancellationToken | None = None
        self._result = None
        self._epoch = 0

    @property
    def service(self):
        return self._service

    @property
    def research(self):
        """The shared research session. Preparation and review are local."""
        return self._research

    @property
    def pending(self):
        with self._lock:
            return self._pending

    @property
    def result(self):
        with self._lock:
            return self._result

    def selections(self):
        return self.service.selections()

    def request(self, question: str, **options) -> c.AssistanceRequest:
        """Resolve explicit selections using shared request > project > user rules."""
        options.setdefault("request_id", uuid4().hex)
        return self.service.request(question, **options)

    def cancel(self):
        """Invalidate consent and signal shared cancellation, without waiting."""
        with self._lock:
            self._epoch += 1
            self._research.cancel()
            if self._active is not None:
                self._active.cancel()
            self._pending = None
            self._authorization = None
            self._check = None

    def reset(self):
        with self._lock:
            self.cancel()
            self._research.close()
            self._research = self.service.research_session()
            self._result = None

    def _prepare(self, builder, *, consistency_check=None):
        with self._lock:
            self.cancel()
            epoch = self._epoch
            if consistency_check is not None:
                consistency_check()
            prepared = builder()
            if self._epoch != epoch:
                raise AssistanceError("native_cancelled_or_replaced")
            self._pending, self._check = prepared, consistency_check
            return prepared

    def prepare(self, request: c.AssistanceRequest, *, context=(), family=None,
                evidence=None, model_budget=None) -> PreparedQuestion:
        """Prepare Q&A only; supplied text is data, never discovered from a shell."""
        return self._prepare(lambda: self._build_question(request, context=context,
            family=family, evidence=evidence, model_budget=model_budget))

    def _build_question(self, request, *, context=(), family=None, evidence=None, model_budget=None):
        if request.intent is not c.Intent.QUESTION:
            raise AssistanceError("use_prepare_workflow_for_workflow_intent")
        return self.service.prepare(request, context=context,
            family=family, evidence=evidence, model_budget=model_budget)

    def prepare_research_answer(self, question: str, sources, **request_options) -> PreparedQuestion:
        """Select retrieved evidence and prepare an ordinary, separately authorized Send."""
        def build():
            session = self.research
            budget = selection_budget(request_options.get("budget_policy") or c.BudgetPolicy(), self.service.budget)
            selection = session.select(sources, budget=budget)
            context = self.service.research_context(selection, research_session=session)
            request = self.request(question, context_handles=tuple(item.handle for item in context),
                                   **request_options)
            return self.service.prepare(request, context=context, research=selection, research_session=session)
        return self._prepare(build)

    def prepare_research_request(self, text: str, *, source=None, review_disabled=False):
        """Prepare a local Preview. A host may request review before enabling research."""
        with self._lock:
            self.cancel()
            request = interpret_research(text)
            if request is None:
                raise AssistanceError("research_explicit_request_required")
            return prepare_public_request(self.research, request, source=source, review_disabled=review_disabled)

    def prepare_workflow(self, request: c.AssistanceRequest, *, source: str | None,
                         consistency_check: Callable[[], None], context=(), family=None,
                         evidence=None, model_budget=None,
                         output_mode=c.OutputMode.JSON_SCHEMA) -> PreparedWorkflow:
        """Trusted host integration for L5 workflows, with mandatory freshness.

        The host supplies authoritative target ownership and exact source, and a
        thread-safe read-only callback that raises on ownership/source changes.
        CREATE requires the callback to verify an absent destination and existing
        parent. No callback may come from model text. Use Workbench for automatic
        file classification; this API intentionally does not classify paths.
        """
        if not callable(consistency_check):
            self.cancel()
            raise AssistanceError("trusted_workflow_consistency_check_required")
        return self._prepare(lambda: self._workflows.prepare(request, source=source,
            context=context, family=family, evidence=evidence, model_budget=model_budget,
            output_mode=output_mode),
            consistency_check=consistency_check)

    def prepare_index(self, request, corpus, *, recipe, persist_index_metadata=False):
        return self._prepare(lambda: self.service.prepare_index(request, corpus,
            recipe=recipe, persist_index_metadata=persist_index_metadata))

    def prepare_query(self, request, index):
        return self._prepare(lambda: self.service.prepare_query(request, index))

    def _require_current(self, prepared):
        if prepared is None or prepared is not self._pending:
            raise AssistanceError("native_stale_preparation")

    def authorize(self, prepared: Preparation, *, explicit_action: bool,
                  remote_egress_confirmed=False):
        with self._lock:
            self._require_current(prepared)
            if self._check is not None:
                self._check()
            self._authorization = self.service.authorize(prepared, explicit_action=explicit_action,
                remote_egress_confirmed=remote_egress_confirmed)
            return self._authorization

    def execute(self, prepared: Preparation, authorization):
        """Synchronous bounded shared execution; cancel is safe from another thread.

        KeyboardInterrupt signals cancellation. Late completions never populate
        session state. Exceptions raised by trusted callbacks are sanitized.
        """
        with self._lock:
            self._require_current(prepared)
            if authorization is None or authorization is not self._authorization:
                raise AssistanceError("native_current_authorization_required")
            if self._active is not None:
                raise AssistanceError("native_execution_busy")
            token = CancellationToken()
            self._active = token
            epoch, check = self._epoch, self._check
            research = ({"research_session": self._research}
                        if isinstance(prepared, PreparedQuestion) and prepared.research is not None else {})

        def guard():
            with self._lock:
                if epoch != self._epoch or self._pending is not prepared:
                    raise AssistanceError("native_stale_preparation")
            if check is not None:
                check()

        try:
            if isinstance(prepared, PreparedEmbedding):
                outcome = self.service.execute_evidence(prepared, authorization, cancellation=token)
            else:
                service = self._workflows if isinstance(prepared, PreparedWorkflow) else self.service
                outcome = service.execute(prepared, authorization, cancellation=token,
                                          consistency_check=guard, **research)
            with self._lock:
                if epoch != self._epoch or token.cancelled:
                    raise AssistanceError("native_cancelled_or_replaced")
                self._result = outcome
            return outcome
        except KeyboardInterrupt:
            self.cancel()
            raise
        except AssistanceError:
            raise
        except Exception:
            raise AssistanceError("native_execution_failed") from None
        finally:
            with self._lock:
                if self._active is token:
                    self._active = None
                if self._pending is prepared:
                    self._pending, self._check = None, None
                    self._authorization = None

    def _prepared_for_review(self, prepared: Preparation | None = None) -> Preparation:
        with self._lock:
            prepared = self._pending if prepared is None else prepared
            self._require_current(prepared)
            return prepared

    def _preview_for_review(self, prepared: Preparation | None = None) -> c.PreparedAssistance:
        return self._prepared_for_review(prepared).preview

    def review(self, prepared: Preparation | None = None, *, exact=False) -> str:
        """Human disclosure; exact=True adds the complete immutable payload."""
        return self._format_review(prepared, exact=exact)

    def _format_review(self, prepared: Preparation | None, *, exact=False, redact_endpoints=False) -> str:
        prepared = self._prepared_for_review(prepared)
        p = prepared.preview
        r = p.request
        lines = ["PREVIEW ONLY - no provider request has been sent",
            f"Action: {p.action.value}; preview hash: {p.preview_hash}",
            f"Profile: {_plain(r.profile.profile_id)}; persona: {_plain(r.persona.persona_id)}",
            f"Project: {_plain(r.project)}; intent: {r.intent.value}; mode: {r.mode.value}",
            f"Question: {_plain(r.question)}; custom system: {_plain(r.custom_system)}",
            f"Target: {_plain(r.target)}",
            f"Response format: {p.output_format.review_label}",
            *([f"Reasoning effort: {r.reasoning_effort or 'Default (omitted)'}"] if p.action is c.Action.SEND else []),
            "Remote egress: " + ("YES - separate confirmation required" if any(
                route.runtime.locality is c.Locality.REMOTE for route in p.routes) else
                "NO - subject to declared runtime trust"),
            "Routes: " + _plain([dict(provider=x.provider.adapter, version=x.provider.version,
                endpoint=_endpoint(x.runtime.endpoint) if redact_endpoints else x.runtime.endpoint,
                locality=x.runtime.locality.value,
                model=x.model.requested) for x in p.routes]),
            "Context: " + _plain([dict(handle=x.handle, locator=x.locator, hash=x.content_hash,
                role=x.role, truncated=x.truncated) for x in p.context.items]),
            "Omissions: " + _plain(p.context.omissions),
            f"RAG: {r.rag_requested}; persistent payloads: {r.profile.persistent_payloads}",
            "Diagnostics: " + _plain(p.diagnostics),
            "Inspect exact payload with review(exact=True) or %pyxllm preview --exact.",
            "Authorize explicitly before execute; cache hits also require authorization."]
        if exact:
            lines.append("Exact serialized payload (JSON-escaped): " + _plain(p.serialized_messages))
            if isinstance(prepared, PreparedWorkflow) and p.output_format.native:
                from .messages import body
                for projection, rule in zip(p.message_projections, prepared.shared.message_rules, strict=True):
                    endpoint = _endpoint(projection.endpoint) if redact_endpoints else projection.endpoint
                    lines.append(f"Exact provider body for {endpoint}: "
                                 + _plain(body(prepared.shared.message_plan, projection, rule).decode("utf-8")))
        return "\n".join(lines)


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise AssistanceError("invalid_magic_arguments")


def _command_and_arguments(line: str) -> tuple[str, str]:
    words = line.split(maxsplit=1)
    if not words:
        return "", ""
    return words[0], words[1] if len(words) == 2 else ""


def _magic_question(native: NativeAssistant, arguments: str, cell: str | None) -> PreparedQuestion:
    if cell is not None:
        command, options = _command_and_arguments(arguments)
        if command == "prepare":
            arguments = options
        elif command and not command.startswith("-"):
            raise AssistanceError("cell_magic_only_prepares")
    parser = _Parser(add_help=False, allow_abbrev=False)
    for option in ("profile", "persona", "system", "context"):
        parser.add_argument("--" + option)
    parser.add_argument("question", nargs="*")
    try:
        tokens = shlex.split(arguments)
    except ValueError:
        raise AssistanceError("invalid_magic_arguments") from None
    args = parser.parse_args(tokens)
    if cell is not None and args.question:
        raise AssistanceError("cell_question_must_be_cell_body")
    question = cell if cell is not None else " ".join(args.question)
    if not question.strip():
        raise AssistanceError("empty_magic_cell_body" if cell is not None else "empty_magic_line_question")
    context = () if args.context is None else (SuppliedContext("explicit_context", args.context),)
    request = native.request(question,
        profile_id=args.profile, persona_id=args.persona, custom_system=args.system or "",
        context_handles=tuple(item.handle for item in context))
    return native._build_question(request, context=context)


def register_magics(shell, assistant: NativeAssistant | None = None) -> NativeAssistant:
    """Explicit registration on a supplied shell; refuse existing/lazy collisions."""
    from IPython.core.error import UsageError
    from IPython.core.inputtransformer2 import (
        HelpEnd,
        MagicAssign,
        TokenTransformBase,
        assemble_continued_line,
        find_end_of_continued_line,
    )
    from IPython.core.magic import no_var_expand

    if (getattr(shell, "_pyxllm_magic", None) is not None
            or any("pyxllm" in shell.magics_manager.magics[kind] for kind in ("line", "cell"))
            or "pyxllm" in shell.magics_manager.lazy_magics):
        raise AssistanceError("native_magic_name_collision")
    native = assistant or NativeAssistant()

    @no_var_expand
    def pyxllm(line, cell=None):
        """Prepare a question, review it with preview, then explicitly send it.

        %%pyxllm [prepare] [--profile PROFILE] takes the question from the body.
        %pyxllm prepare QUESTION also prepares. %pyxllm preview shows the Send
        command and any required remote confirmation. Use preview --exact for
        the complete audit and result to read the latest outcome. Other line
        commands are selections, cancel and reset.
        """
        command, arguments = ("prepare", line) if cell is not None else _command_and_arguments(line)
        if command != "prepare":
            arguments = arguments.rstrip()
        remote_unconfirmed = False
        try:
            if command == "prepare":
                prepared = native._prepare(lambda: _magic_question(native, arguments, cell))
                output = preparation_summary(native._preview_for_review(prepared))
            elif command == "send":
                words = arguments.split()
                if not words or len(words) > 2 or (len(words) == 2 and words[1] != "--confirm-remote"):
                    raise AssistanceError("send_requires_hash_and_optional_remote_confirmation")
                prepared = native.pending
                if prepared is None or words[0] != prepared.preview.preview_hash:
                    raise AssistanceError("native_stale_preparation")
                confirmed = len(words) == 2
                remote_unconfirmed = not confirmed and has_remote_destination(prepared.preview)
                authorization = native.authorize(prepared, explicit_action=True, remote_egress_confirmed=confirmed)
                outcome = native.execute(prepared, authorization)
                if (isinstance(outcome, AssistanceOutcome)
                        and outcome.result.status is c.CompletionStatus.FAILED
                        and outcome.diagnostics == ("stale_preparation",)
                        and outcome.source_dispatch == "not_dispatched"
                        and not outcome.result.provenance.attempted):
                    raise AssistanceError("stale_preparation")
                output = result_summary(outcome) if isinstance(outcome, AssistanceOutcome) else _plain(outcome)
            elif command == "preview" and arguments in {"", "--exact"}:
                if arguments == "--exact":
                    prepared = native._prepared_for_review()
                    output = exact_audit(prepared, native._format_review(prepared, redact_endpoints=True))
                else:
                    output = review_summary(native._preview_for_review())
            elif command == "result" and not arguments:
                outcome = native.result
                output = (result_summary(outcome) if outcome is None or isinstance(outcome, AssistanceOutcome)
                          else _plain(outcome))
            elif command == "selections" and not arguments:
                output = _plain(native.selections())
            elif command in {"reset", "cancel"} and not arguments:
                getattr(native, command)()
                output = "Cancelled; pending preview invalidated." if command == "cancel" else "Session reset."
            else:
                raise AssistanceError("use_prepare_preview_send_result_selections_cancel_or_reset")
        except AssistanceError as exc:
            message = user_error(exc.code, command, remote_unconfirmed=remote_unconfirmed)
            if message is None:
                raise
            raise UsageError(f"PyxCybSim Assistant — {message} [{exc.code}]") from None
        print(output)

    def normalize_cell_header(lines):
        if shell.find_cell_magic("pyxllm") is not pyxllm:
            return lines
        for index, source in enumerate(lines):
            if not source.strip():
                continue
            name, _ = _command_and_arguments(source)
            if name == "%%pyxllm":
                return [source.lstrip(" \t"), *lines[index + 1:]]
            break
        return lines

    def transform_cell_input(lines):
        if not lines or shell.find_cell_magic("pyxllm") is not pyxllm:
            return lines
        name, arguments = _command_and_arguments(lines[0].rstrip("\r\n"))
        if name != "%%pyxllm":
            return lines
        # Preserve the header and body before IPython strips trailing header
        # whitespace and dedents the body. A blank body still reaches the
        # callback, which invalidates consent before rejecting it.
        body = "".join(lines[1:]) or "\n"
        return [f"get_ipython().run_cell_magic('pyxllm', {arguments!r}, {body!r})\n"]

    class PyxllmLine(TokenTransformBase):
        # A question ending in '?' is data, while the exact '%pyxllm?'
        # spelling still belongs to IPython's help syntax.
        priority = HelpEnd.priority - 1

        def __init__(self, statement, magic):
            # Compete with HelpEnd at the start of the statement. An
            # assignment's magic starts later, after the target and '='.
            super().__init__(statement)
            self.magic_line, self.magic_col = magic[0] - 1, magic[1]

        @classmethod
        def find(cls, tokens_by_line):
            if shell.find_line_magic("pyxllm") is not pyxllm:
                return None
            for tokens in tokens_by_line:
                first = next((token for token in tokens if token.type not in {INDENT, DEDENT}), None)
                if first is None:
                    continue
                magic = first
                if first.string != "%":
                    assignment = MagicAssign.find([tokens])
                    if assignment is None:
                        continue
                    location = assignment.start_line + 1, assignment.start_col
                    magic = next(token for token in tokens if token.start == location)
                name, _ = _command_and_arguments(magic.line[magic.start[1]:])
                if name == "%pyxllm":
                    return cls(first.start, magic.start)
            return None

        def transform(self, lines):
            start = self.magic_line, self.magic_col
            end = find_end_of_continued_line(lines, self.magic_line)
            source = assemble_continued_line(lines, start, end)
            # IPython's assembly removes trailing whitespace. An escaped
            # final space in an option value is part of the header.
            last_line = lines[min(end, len(lines) - 1)].rstrip("\r\n")
            trailing = last_line[len(last_line.rstrip()):]
            _, arguments = _command_and_arguments(source + trailing)
            prefix = lines[self.magic_line][:self.magic_col]
            call = f"{prefix}get_ipython().run_line_magic('pyxllm', {arguments!r})\n"
            return [*lines[:self.magic_line], call, *lines[end + 1:]]

    # IPython's completion probe must still see the literal %% header so
    # terminal input remains open until the user enters the cell body.
    transform_cell_input.has_side_effects = True
    pyxllm.native_assistant = native
    pyxllm.input_transforms = (normalize_cell_header, transform_cell_input)
    pyxllm.line_transform = PyxllmLine
    shell.register_magic_function(pyxllm, magic_kind="line_cell", magic_name="pyxllm")
    shell.input_transformers_cleanup[:0] = pyxllm.input_transforms
    shell.input_transformer_manager.token_transformers.append(PyxllmLine)
    shell._pyxllm_magic = pyxllm
    return native


def load_ipython_extension(ipython):
    register_magics(ipython)


def unload_ipython_extension(ipython):
    magic = getattr(ipython, "_pyxllm_magic", None)
    if magic is None:
        return
    magic.native_assistant.reset()
    for transform in magic.input_transforms:
        if transform in ipython.input_transformers_cleanup:
            ipython.input_transformers_cleanup.remove(transform)
    transforms = ipython.input_transformer_manager.token_transformers
    if magic.line_transform in transforms:
        transforms.remove(magic.line_transform)
    for kind in ("line", "cell"):
        magics = ipython.magics_manager.magics[kind]
        if magics.get("pyxllm") is magic:
            magics.pop("pyxllm")
    del ipython._pyxllm_magic
