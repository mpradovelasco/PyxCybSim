"""Native Assistant contract tests using an isolated IPython shell and fake providers."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import threading
from dataclasses import replace
from hashlib import sha256
from pathlib import Path

import pytest
from test_llm_assistance import FakeProvider, setup
from test_llm_workflows import MATRIX, notebook, report

from core.llm import assistance, messages
from core.llm import contracts as c
from core.llm.assistance import DEFAULT_PERSONA, AssistanceError, AssistanceService
from core.llm.client import LLMClient, LLMExecutionError
from core.llm.context import ModelBudget
from core.llm.ipython import NativeAssistant, register_magics, unload_ipython_extension
from core.llm.prompts import SuppliedContext
from core.llm.providers.base import LLMResponse
from core.llm.rag import EmbeddingRecipe, SourceSelection, collect, retrieve
from core.llm.workflows import WORKFLOW_INTENTS

pytestmark = pytest.mark.sandbox


def native(tmp_path, **options):
    service, calls = setup(tmp_path, **options)
    return NativeAssistant(service), calls


def send(adapter, prepared, **options):
    return adapter.execute(prepared, adapter.authorize(prepared, explicit_action=True, **options))


def test_python_preview_authorization_provenance_and_no_hidden_history(tmp_path):
    adapter, calls = native(tmp_path)
    before = {p: p.read_bytes() for p in tmp_path.rglob('*') if p.is_file()}
    prepared = adapter.prepare(adapter.request("first"))
    assert "PREVIEW ONLY" in adapter.review()
    assert prepared.preview.serialized_messages in json.loads(
        adapter.review(exact=True).split("Exact serialized payload (JSON-escaped): ")[1])
    assert not calls
    with pytest.raises(AssistanceError, match="authorization_rejected"):
        adapter.authorize(prepared, explicit_action=False)
    outcome = send(adapter, prepared)
    assert outcome.result.status is c.CompletionStatus.COMPLETED
    assert outcome.result.provenance.actual == prepared.preview.routes[0]
    assert adapter.result is outcome and adapter.pending is None
    assert not outcome.result.granted_actions
    with pytest.raises(AssistanceError, match="stale"):
        send(adapter, prepared)
    second = adapter.prepare(adapter.request("second"))
    assert 'first' not in second.composition.user and 'reviewable answer' not in second.composition.user
    assert before == {p: p.read_bytes() for p in tmp_path.rglob('*') if p.is_file()}


def test_selection_project_context_and_custom_system(tmp_path):
    adapter, calls = native(tmp_path, project=True)
    service = adapter.service
    teacher = replace(DEFAULT_PERSONA, persona_id="teacher", system_text="Teach carefully")
    service.state.put(teacher)
    profile, _ = service.state.selected_profile()
    service.state.put(replace(profile, profile_id="other"))
    state = service.state.read(c.StateOwner.PROJECT)
    state["selection"] = dict(profile="other", persona="teacher")
    service.state.save(c.StateOwner.PROJECT, state)
    request = adapter.request("Explain", context_handles=("chosen",), custom_system="Short sentences")
    assert request.persona == teacher and request.profile.profile_id == "other"
    assert request.project == str(tmp_path / "project")
    prepared = adapter.prepare(request, context=(SuppliedContext("chosen", "Selected text"),))
    assert 'Selected text' in prepared.composition.user
    assert 'Short sentences' in prepared.composition.system
    explicit = adapter.request("Explicit", profile_id="fixture", persona_id=DEFAULT_PERSONA.persona_id)
    assert explicit.profile.profile_id == "fixture" and explicit.persona == DEFAULT_PERSONA
    assert set(adapter.selections()["profiles"]) == {"fixture", "other"}
    assert not calls


@pytest.mark.parametrize("action", ["cancel", "reset", "replace", "bad-replace", "state"])
def test_stale_preview_and_cached_authorization(tmp_path, action):
    adapter, calls = native(tmp_path, persistent=True)
    request = adapter.request("same")
    send(adapter, adapter.prepare(request))
    prepared = adapter.prepare(request)
    authorization = adapter.authorize(prepared, explicit_action=True)
    if action in {"cancel", "reset"}:
        getattr(adapter, action)()
    elif action == "replace":
        adapter.prepare(adapter.request("new"))
    elif action == "bad-replace":
        with pytest.raises(AssistanceError):
            adapter.prepare(replace(request, context_handles=("missing",)))
    else:
        state = adapter.service.state.read(c.StateOwner.USER)
        state["defaults"]["persona"] = DEFAULT_PERSONA.persona_id
        adapter.service.state.save(c.StateOwner.USER, state)
    if action == "state":
        assert adapter.execute(prepared, authorization).result.status is c.CompletionStatus.FAILED
    else:
        with pytest.raises(AssistanceError, match="stale"):
            adapter.execute(prepared, authorization)
    assert len(calls) == 1
    fresh = adapter.prepare(adapter.request("same"))
    with pytest.raises(AssistanceError, match="current_authorization"):
        adapter.execute(fresh, None)
    assert len(calls) == 1


def remote_profile(adapter):
    service = adapter.service
    p, _ = service.state.selected_profile()
    runtime = c.RuntimeIdentity("fixture-cloud", "1", "https://fixture.invalid", c.Locality.REMOTE,
                                "synthetic remote trust", remote_tls_verified=True)
    p = replace(p, kind=c.ProfileKind.CLOUD, allow_remote_egress=True,
                generation=replace(p.generation, runtime=runtime), embedding=replace(p.embedding, runtime=runtime))
    service.state.put(p)
    state = service.state.read(c.StateOwner.USER)
    state["privacy"]["allow_remote"] = True
    service.state.save(c.StateOwner.USER, state)


def test_remote_egress_requires_current_stage_confirmation(tmp_path):
    adapter, calls = native(tmp_path)
    remote_profile(adapter)
    prepared = adapter.prepare(adapter.request("public synthetic question"))
    assert "Remote egress: YES" in adapter.review()
    with pytest.raises(AssistanceError, match="authorization_rejected"):
        adapter.authorize(prepared, explicit_action=True)
    assert not calls
    assert send(adapter, prepared, remote_egress_confirmed=True).result.status is c.CompletionStatus.COMPLETED


@pytest.fixture
def shell(tmp_path):
    pytest.importorskip("IPython")
    from IPython.core.interactiveshell import InteractiveShell
    from traitlets.config import Config

    config = Config()
    config.HistoryManager.enabled = False
    shell = InteractiveShell(config=config, ipython_dir=str(tmp_path / "ipython"))
    yield shell
    unload_ipython_extension(shell)
    shell.history_manager.end_session()


@pytest.fixture
def usage_error(shell):
    from IPython.core.error import UsageError

    return UsageError


def test_line_cell_prepare_send_and_namespace_never_expanded(tmp_path, shell, capsys):
    adapter, calls = native(tmp_path)
    register_magics(shell, adapter)
    class Explosive:
        def __str__(self):
            pytest.fail("namespace was evaluated")
    shell.user_ns["private"] = Explosive()
    shell.run_line_magic("pyxllm", 'prepare --profile fixture --system "Concise" --context "chosen" Explain $private {private}')
    prepared = adapter.pending
    assert prepared.preview.request.question == "Explain $private {private}"
    assert prepared.preview.request.profile.profile_id == "fixture"
    assert prepared.supplied_context[0].text == "chosen"
    assert not calls
    summary = capsys.readouterr().out
    assert "No request has been sent." in summary
    assert "Explain $private {private}" in summary
    assert "preview hash" not in summary and "chosen" not in summary
    shell.run_line_magic("pyxllm", "preview --exact")
    assert "PREVIEW ONLY" in capsys.readouterr().out
    shell.run_line_magic("pyxllm", "send " + prepared.preview.preview_hash)
    assert len(calls) == 1 and adapter.result.result.status is c.CompletionStatus.COMPLETED
    body = "raise RuntimeError('must remain data')\n!echo no-shell\n{private}"
    shell.run_cell_magic("pyxllm", "", body)
    assert adapter.pending.preview.request.question == body
    assert len(calls) == 1
    shell.run_line_magic("pyxllm", "cancel")
    assert adapter.pending is None
    shell.run_line_magic("pyxllm", "reset")
    assert adapter.result is None
    assert "localai" not in shell.magics_manager.magics["line"]


def test_collision_unload_invalid_arguments_and_explicit_remote_magic(tmp_path, shell, usage_error, capsys):
    adapter, calls = native(tmp_path)
    remote_profile(adapter)
    register_magics(shell, adapter)
    with pytest.raises(AssistanceError, match="collision"):
        register_magics(shell, adapter)
    shell.run_cell("%pyxllm prepare Public fixture question?").raise_error()
    prepared = adapter.pending
    hash_value = prepared.preview.preview_hash
    summary = capsys.readouterr().out
    assert "Destination: Remote (fixture-cloud)" in summary
    assert "separate remote confirmation" in summary and hash_value not in summary
    shell.run_cell("%pyxllm preview").raise_error()
    review = capsys.readouterr().out
    command = next(line.strip() for line in review.splitlines() if "%pyxllm send" in line)
    assert command == f"%pyxllm send {hash_value} --confirm-remote"
    assert "only if you approve" in review and "https://fixture.invalid" in review
    rejected = shell.run_cell(f"%pyxllm send {hash_value}")
    assert isinstance(rejected.error_in_exec, usage_error)
    assert "requires explicit confirmation" in str(rejected.error_in_exec)
    assert "[authorization_rejected]" in str(rejected.error_in_exec)
    captured = capsys.readouterr()
    assert "UsageError:" in captured.err
    assert "Traceback" not in captured.out + captured.err
    with pytest.raises(usage_error, match="changed or was discarded"):
        shell.run_line_magic("pyxllm", "send wrong")
    assert adapter.pending is prepared
    assert not calls
    shell.run_cell(command).raise_error()
    assert len(calls) == 1
    assert capsys.readouterr().out == "PyxCybSim Assistant — answer\n  reviewable answer\n"
    shell.run_cell("%pyxllm result").raise_error()
    assert "reviewable answer" in capsys.readouterr().out and len(calls) == 1
    shell.run_line_magic("pyxllm", "prepare new")
    with pytest.raises(usage_error, match="invalid_magic_arguments"):
        shell.run_line_magic("pyxllm", "prepare --unknown flag")
    assert adapter.pending is None
    with pytest.raises(usage_error, match="cell_magic_only_prepares"):
        shell.run_cell_magic("pyxllm", "send", "not executable")
    unload_ipython_extension(shell)
    assert adapter.result is None and "pyxllm" not in shell.magics_manager.magics["line"]


@pytest.mark.parametrize("header", [
    "%%pyxllm",
    "%%pyxllm prepare",
    "%%pyxllm prepare\t--profile fixture",
    "%%pyxllm --profile fixture",
    "\n \t%%pyxllm\tprepare\t--profile\tfixture \t",
])
def test_literal_cell_headers_preserve_the_body(tmp_path, shell, header):
    adapter, calls = native(tmp_path)
    register_magics(shell, adapter)
    body = "  raise RuntimeError('literal')\n \t \n!echo NEVER_RUN\n$private {private} λ⁻¹\n"
    shell.run_cell(f"{header}\n{body}").raise_error()
    assert adapter.pending.preview.request.question == body
    assert adapter.pending.preview.request.profile.profile_id == "fixture"
    assert not calls


def test_literal_magic_options_and_exact_payload(tmp_path, shell, capsys):
    adapter, calls = native(tmp_path)
    register_magics(shell, adapter)

    class Private:
        def __str__(self):
            pytest.fail("expanded a kernel variable")

    shell.user_ns["private"] = Private()
    shell.run_cell('%pyxllm\tprepare\t--profile fixture Explain $private {private}').raise_error()
    assert adapter.pending.preview.request.question == "Explain $private {private}"
    body = "Explain the λ² term and `{private}`.\n"
    shell.run_cell('%%pyxllm\t--system "Say \\"λ²\\" $private" '
                   '--context selected\\ {private}\n' + body).raise_error()
    assert adapter.pending.preview.request.question == body
    assert adapter.pending.preview.request.custom_system == 'Say "λ²" $private'
    assert adapter.pending.supplied_context[0].text == "selected {private}"
    capsys.readouterr()
    shell.run_cell("%pyxllm\tpreview\t--exact").raise_error()
    exact = capsys.readouterr().out.split("Exact serialized payload (JSON-escaped): ")[1]
    assert json.loads(exact) == adapter.pending.preview.serialized_messages
    assert not calls


def test_three_magic_views_preserve_long_unicode_and_exact_payload(tmp_path, shell, capsys, monkeypatch):
    adapter, calls = native(tmp_path, project=True)
    profile, _ = adapter.service.state.selected_profile()
    credential_name = "PYX_SYNTHETIC_CREDENTIAL_REFERENCE"
    credential_value = "synthetic-private-value"
    monkeypatch.setenv(credential_name, credential_value)
    adapter.service.state.put(replace(profile, generation=replace(profile.generation,
        credential=c.CredentialReference(c.CredentialStore.ENVIRONMENT, credential_name))))
    unselected = "UNSELECTED_PROJECT_TEXT"
    (tmp_path / "project" / "private.txt").write_text(unselected, encoding="utf-8")
    register_magics(shell, adapter)

    selected = "Explicit concentration notes λ²"
    body = "What is the λ⁻¹ term in dC/dt?\n" + "Δt µg·mL⁻¹ " * 160 + "\n<literal> \x1b[31m tail\n"
    shell.run_cell(f'%%pyxllm\t--profile "fixture" --context "{selected}"\n{body}').raise_error()
    prepared = adapter.pending
    assert prepared.preview.request.question == body
    summary = capsys.readouterr().out
    assert len(summary) < 750
    assert "question prepared" in summary and "No request has been sent." in summary
    assert "Profile: fixture" in summary and "Model: model" in summary and "Destination: Local (fixture)" in summary
    assert "λ⁻¹" in summary and "Question shortened" in summary
    assert prepared.preview.preview_hash not in summary

    shell.run_cell("%pyxllm preview").raise_error()
    review = capsys.readouterr().out
    assert "Planned action:" in review and "requires your explicit action" in review
    assert "Text provided with --context" in review and selected not in review
    assert "projected endpoint for adapter input" in review
    assert f"%pyxllm send {prepared.preview.preview_hash}\n" in review
    assert "Δt µg·mL⁻¹" in review and "Question shortened" in review

    shell.run_cell("%pyxllm preview --exact").raise_error()
    audit = capsys.readouterr().out
    assert "exact audit" in audit and "complete text prepared for transmission" in audit
    assert prepared.preview.preview_hash in audit and "http://127.0.0.1:8080" in audit
    decoded = json.loads(audit.split("Exact serialized payload (JSON-escaped): ", 1)[1])
    assert decoded.encode("utf-8") == prepared.preview.serialized_messages.encode("utf-8")
    assert "Scope: adapter_input" in audit and "Projected HTTP body" not in audit
    line = next(line for line in audit.splitlines() if "Projected adapter input (JSON-escaped): " in line)
    projected = json.loads(line.split(": ", 1)[1]).encode("utf-8")
    assert projected == messages.body(prepared.message_plan, prepared.preview.message_projections[0],
        prepared.message_rules[0])
    assert selected in decoded and "\\u001b" in decoded
    for output in (summary, review, audit):
        assert not any(marker in output for marker in (unselected, credential_name, credential_value, "\x1b"))
    assert unselected not in decoded and credential_value not in decoded
    assert "Exact serialized payload" not in summary + review
    assert adapter.pending is prepared and not calls


@pytest.mark.parametrize(("base_path", "path", "display_suffixes"), [
    ("/prefix", "/v1/chat/completions", ("/prefix", "/prefix/v1/chat/completions", "/prefix/v1/completions")),
    ("/prefix", "/v1/chat/completions?api_key=synthetic-query-secret#synthetic-fragment",
     ("/prefix", "/prefix/v1/chat/completions", "/prefix/v1/completions")),
    ("/prefix", "/v1/password%3Dsynthetic-path-secret/chat", ("/prefix", "", "/prefix/v1/completions")),
    ("/prefix/password%3Dsynthetic-configured-secret", "/v1/chat/completions", ("", "", "")),
], ids=["projected-url", "redacted-query", "redacted-path", "redacted-configured-base"])
def test_readable_preview_and_exact_http_projections(tmp_path, shell, usage_error, capsys, monkeypatch,
                                                      base_path, path, display_suffixes):
    adapter, calls = native(tmp_path)
    remote_profile(adapter)
    state = adapter.service.state
    profile, _ = state.selected_profile()
    origin = "https://fixture.invalid"
    endpoint = origin + base_path
    route = replace(profile.generation, runtime=replace(profile.generation.runtime, endpoint=endpoint))
    state.put(replace(profile, generation=route))
    config = replace(adapter.service.config, local_endpoint_fallbacks=("completions",),
                     local_chat_completions_path=path)
    adapter = NativeAssistant(AssistanceService(state=state, config=config))
    monkeypatch.setattr(assistance, "installed_transport_versions", lambda: (("httpx", "0.28.1"),))

    def forbidden(*args, **kwargs):
        pytest.fail("provider construction or dispatch during review")

    monkeypatch.setattr(LLMClient, "_make_provider", forbidden)
    register_magics(shell, adapter)
    shell.run_cell('%%pyxllm --context "λ-dependent source"\nHow does λ change C(t)?').raise_error()
    prepared = adapter.pending
    preview = prepared.preview
    hash_value = preview.preview_hash
    python_audit = adapter.review(exact=True)
    summary = capsys.readouterr().out

    shell.run_cell("%pyxllm preview").raise_error()
    review = capsys.readouterr().out
    shell.run_cell("%pyxllm preview --exact").raise_error()
    audit = capsys.readouterr().out
    assert f"%pyxllm send {hash_value} --confirm-remote" in review
    assert f"preview hash: {hash_value}" in audit
    assert f"Context manifest SHA-256: {preview.context_hash}" in audit
    assert f"Prompt SHA-256 hashes: {json.dumps(preview.prompt_hashes)}" in audit
    assert f"Persona source: {preview.request.persona.provenance.source}" in audit
    assert "λ-dependent source" not in review
    projection_lines = [line.split(": ", 1)[1] for line in audit.splitlines()
                        if line.startswith("  Projected HTTP body (JSON-escaped): ")]
    configured_display, *expected = (origin + suffix for suffix in display_suffixes)
    assert len(projection_lines) == len(preview.message_projections) == len(expected)
    for display_endpoint, projection, rule, line in zip(
            expected, preview.message_projections, prepared.message_rules, projection_lines, strict=True):
        assert display_endpoint in review and display_endpoint in audit
        assert projection.wire_scope == "http_body"
        assert f"Mode: {projection.mode} | Scope: http_body" in audit
        raw = json.loads(line).encode("utf-8")
        assert raw == messages.body(prepared.message_plan, projection, rule)
        assert len(raw) == projection.wire_bytes and sha256(raw).hexdigest() == projection.wire_sha256
        assert f"Byte count: {len(raw)} | SHA-256: {sha256(raw).hexdigest()}" in audit
    assert preview.routes[0].runtime.endpoint == endpoint
    assert preview.message_projections[0].endpoint == endpoint + path
    redaction = " [URL details redacted]" if expected[0] != endpoint + path else ""
    assert f"Primary endpoint: {expected[0]}{redaction} (projected HTTP endpoint)" in review
    assert f"Projection 1 endpoint: {expected[0]}{redaction}\n" in audit
    magic_routes = next(line for line in audit.splitlines() if line.startswith("Routes: "))
    python_routes = next(line for line in python_audit.splitlines() if line.startswith("Routes: "))
    if configured_display != endpoint:
        configured_display += " [URL details redacted]"
    assert json.loads(magic_routes.removeprefix("Routes: "))[0]["endpoint"] == configured_display
    assert json.loads(python_routes.removeprefix("Routes: "))[0]["endpoint"] == endpoint
    for marker in ("api_key", "synthetic-query-secret", "synthetic-fragment", "synthetic-path-secret",
                   "synthetic-configured-secret"):
        assert marker not in summary + review + audit
    semantic_line = audit.splitlines()[-1]
    assert semantic_line == python_audit.splitlines()[-1]
    semantic = json.loads(semantic_line.split(": ", 1)[1])
    assert semantic == preview.serialized_messages and "λ-dependent source" in semantic
    assert "Projected HTTP body" not in python_audit
    assert adapter.review(exact=True) == python_audit

    execution = shell.run_cell(f"%pyxllm send {hash_value}")
    assert isinstance(execution.error_in_exec, usage_error)
    assert "requires explicit confirmation" in capsys.readouterr().err
    assert adapter.pending is prepared and not calls


def test_magic_audit_for_explicit_workflow_and_embedding(tmp_path, shell, capsys):
    adapter, calls = native(tmp_path, project=True)
    register_magics(shell, adapter)
    target = c.ArtifactTarget("chosen.py", c.ArtifactKind.PYTHON, c.ArtifactOwnership.USER)
    request = adapter.request("Explain", target=target, intent=c.Intent.EXPLAIN)
    workflow = adapter.prepare_workflow(request, source="x = 1", consistency_check=lambda: None,
        output_mode=c.OutputMode.PROMPT_ONLY_JSON)
    shell.run_cell("%pyxllm preview --exact").raise_error()
    audit = capsys.readouterr().out
    projected_line = next(line for line in audit.splitlines() if "Projected adapter input (JSON-escaped): " in line)
    projected = json.loads(projected_line.split(": ", 1)[1]).encode("utf-8")
    assert projected == messages.body(workflow.shared.message_plan, workflow.preview.message_projections[0],
        workflow.shared.message_rules[0])

    root = tmp_path / "project"
    (root / "evidence.md").write_text("Explicit selected evidence", encoding="utf-8")
    corpus = collect((SourceSelection(str(root), "chosen", str(root), "evidence.md", approved_document=True),))
    embedding = adapter.prepare_index(adapter.request("Question", rag_requested=True), corpus,
                                      recipe=EmbeddingRecipe(2))
    shell.run_cell("%pyxllm preview").raise_error()
    assert "Primary endpoint: http://127.0.0.1:8080 (configured endpoint)" in capsys.readouterr().out
    shell.run_cell("%pyxllm preview --exact").raise_error()
    audit = capsys.readouterr().out
    assert "Projection 1 endpoint:" not in audit
    assert json.loads(audit.split("Exact serialized payload (JSON-escaped): ", 1)[1]) == (
        embedding.preview.serialized_messages)
    assert not calls


def test_review_and_result_print_inert_multiline_text(tmp_path, shell, capsys):
    answer = "C(t) = A e⁻ᵅᵗ\n<script>literal data</script>\x1b[31m\u202e"

    class TextProvider(FakeProvider):
        def generate(self, **kwargs):
            self.calls.append(kwargs)
            return LLMResponse(answer, kwargs["model"], {})

    calls = []
    adapter, _ = native(tmp_path, factory=lambda route: TextProvider(route, calls))
    register_magics(shell, adapter)
    shell.run_cell("%pyxllm result").raise_error()
    assert "no result is available" in capsys.readouterr().out
    body = "First line λ²\n!echo NEVER_RUN\n<literal>\x1b[31m\u202e\n"
    shell.run_cell("%%pyxllm\n" + body).raise_error()
    assert adapter.pending.preview.request.question == body
    shell.run_cell("%pyxllm preview").raise_error()
    output = capsys.readouterr().out
    assert "  First line λ²\n  !echo NEVER_RUN\n  <literal>\\x1b[31m\\u202e" in output
    assert "\x1b" not in output and "\u202e" not in output and not calls
    command = next(line.strip() for line in output.splitlines() if "%pyxllm send" in line)
    shell.run_cell(command).raise_error()
    expected = "  C(t) = A e⁻ᵅᵗ\n  <script>literal data</script>\\x1b[31m\\u202e"
    assert expected in capsys.readouterr().out
    shell.run_cell("%pyxllm result").raise_error()
    assert expected in capsys.readouterr().out
    assert adapter.result.result.answer == answer and len(calls) == 1


def test_local_primary_discloses_remote_fallback_before_send(tmp_path, shell, usage_error, capsys):
    adapter, calls = native(tmp_path)
    state = adapter.service.state
    profile, _ = state.selected_profile()
    remote = c.RuntimeIdentity("remote fallback", "1", "https://fixture.invalid", c.Locality.REMOTE,
                               "synthetic remote trust", remote_tls_verified=True)
    state.put(replace(profile, kind=c.ProfileKind.HYBRID, allow_remote_egress=True,
        embedding=replace(profile.embedding, runtime=remote),
        fallback_routes=(replace(profile.generation, runtime=remote),)))
    user = state.read(c.StateOwner.USER)
    user["privacy"]["allow_remote"] = True
    state.save(c.StateOwner.USER, user)
    register_magics(shell, adapter)
    shell.run_cell("%%pyxllm\nPublic fixture question?").raise_error()
    summary = capsys.readouterr().out
    assert "Destination: Local (fixture)" in summary and "separate remote confirmation" in summary
    shell.run_cell("%pyxllm preview").raise_error()
    review = capsys.readouterr().out
    assert "Fallback destination: Remote (remote fallback), model model, https://fixture.invalid" in review
    hash_value = adapter.pending.preview.preview_hash
    assert f"%pyxllm send {hash_value} --confirm-remote" in review
    error = shell.run_cell(f"%pyxllm send {hash_value}").error_in_exec
    assert isinstance(error, usage_error) and "requires explicit confirmation" in str(error)
    assert not calls


def test_empty_cell_then_preview_explains_how_to_recover(tmp_path, shell, usage_error, capsys):
    adapter, calls = native(tmp_path)
    register_magics(shell, adapter)
    shell.run_cell("%%pyxllm\nPrevious question?").raise_error()
    capsys.readouterr()
    for source, phrase, code in (
        ("%%pyxllm", "This cell is empty. Enter a question below %%pyxllm", "empty_magic_cell_body"),
        ("%pyxllm preview --exact", "No prepared request is available", "native_stale_preparation"),
        ("%pyxllm preview", "Prepare a new question with %%pyxllm", "native_stale_preparation"),
        ("%pyxllm unsupported", "This command or its options are invalid",
         "use_prepare_preview_send_result_selections_cancel_or_reset"),
    ):
        execution = shell.run_cell(source)
        assert isinstance(execution.error_in_exec, usage_error)
        captured = capsys.readouterr()
        assert phrase in captured.err and f"[{code}]" in captured.err
        assert "Traceback" not in captured.out + captured.err and "Exact serialized payload" not in captured.out
        assert adapter.pending is None and not calls
    shell.run_cell("%%pyxllm\nA new question?").raise_error()
    assert adapter.pending is not None and not calls


_REJECTED_INPUT = "synthetic-private-marker"


@pytest.mark.parametrize(("source", "code", "guidance"), [
    ("%pyxllm prepare", "empty_magic_line_question", "Enter a question after %pyxllm prepare"),
    ('%pyxllm prepare --profile missing "  "', "empty_magic_line_question", "Enter a question"),
    ("%pyxllm prepare --profile embedding-only Question", "generation_route_required",
     "choose a profile with a generation route"),
    ("%%pyxllm\n" + "x" * 160_001, "complete_prompt_exceeds_input_budget", "Shorten the question"),
    ('%%pyxllm --context "' + "x" * 12_001 + '"\nQuestion', "supplied_context_budget_or_identity",
     "Shorten or remove the text supplied with --context"),
    ("%pyxllm prepare Explain token=" + _REJECTED_INPUT, "preparation_state_policy_or_input_invalid",
     "Remove any credentials"),
], ids=["empty-line", "blank-question", "embedding-only", "input-budget", "context-budget", "rejected-input"])
def test_prepare_rejections_give_safe_guidance_and_invalidate(tmp_path, shell, usage_error, capsys,
                                                            source, code, guidance):
    adapter, calls = native(tmp_path)
    remote_profile(adapter)
    state = adapter.service.state
    profile, _ = state.selected_profile()
    state.put(replace(profile, profile_id="embedding-only", generation=None))
    register_magics(shell, adapter)
    shell.run_cell("%pyxllm prepare Previous question").raise_error()
    previous = adapter.pending
    approval = adapter.authorize(previous, explicit_action=True, remote_egress_confirmed=True)
    capsys.readouterr()

    execution = shell.run_cell(source)
    assert isinstance(execution.error_in_exec, usage_error) and not execution.success
    captured = capsys.readouterr()
    assert guidance in captured.err and f"[{code}]" in captured.err
    assert "Traceback" not in captured.out + captured.err
    assert _REJECTED_INPUT not in captured.out + captured.err
    assert adapter.pending is None and not calls
    with pytest.raises(AssistanceError, match="^native_stale_preparation$"):
        adapter.execute(previous, approval)


def test_unqualified_serializer_gives_profile_guidance(tmp_path, shell, usage_error, capsys, monkeypatch):
    service, _ = setup(tmp_path)
    adapter = NativeAssistant(AssistanceService(state=service.state, config=service.config))
    monkeypatch.setattr(assistance, "installed_transport_versions", tuple)
    register_magics(shell, adapter)
    execution = shell.run_cell("%pyxllm prepare Question")
    assert isinstance(execution.error_in_exec, usage_error)
    captured = capsys.readouterr()
    assert "choose a profile supported by this installation" in captured.err
    assert "[message_serializer_unqualified]" in captured.err
    assert "Traceback" not in captured.out + captured.err and adapter.pending is None
    with pytest.raises(AssistanceError, match="^message_serializer_unqualified$"):
        adapter.prepare(adapter.request("Question"))


def test_visible_profile_with_missing_credential_previews_but_cannot_send(tmp_path, shell, capsys, monkeypatch):
    from core.llm import providers

    service, _ = setup(tmp_path)
    adapter = NativeAssistant(AssistanceService(state=service.state, config=service.config))
    profile, _ = service.state.selected_profile()
    ref = c.CredentialReference(c.CredentialStore.ENVIRONMENT, "PYX_UX3_2_SYNTHETIC_MISSING")
    monkeypatch.delenv(ref.name, raising=False)
    service.state.put(replace(profile, generation=replace(profile.generation, credential=ref)))

    def unexpected(*args, **kwargs):
        pytest.fail("missing credential must not construct the provider")

    monkeypatch.setattr(providers, "LocalHTTPProvider", unexpected)
    register_magics(shell, adapter)
    assert profile.profile_id in adapter.selections()["profiles"]
    shell.run_cell("%pyxllm prepare Question").raise_error()
    prepared = adapter.pending
    assert ref == prepared.preview.routes[0].credential
    shell.run_cell("%pyxllm preview").raise_error()
    capsys.readouterr()
    shell.run_cell(f"%pyxllm send {prepared.preview.preview_hash}").raise_error()
    output = capsys.readouterr().out
    assert "credential_missing" in output and "availability to this kernel" in output
    assert "Traceback" not in output and adapter.pending is None
    assert adapter.result.diagnostics == ("credential_missing",)
    assert adapter.result.result.provenance.actual is None


def test_native_incomplete_summary_reports_output_limit_without_partial_text(tmp_path, shell, capsys):
    from core.llm.providers.base import IncompleteGeneration

    class Truncated(FakeProvider):
        def generate(self, **kwargs):
            raise IncompleteGeneration(reason="max_output_tokens", usage=c.Usage(output_tokens=8),
                                       visible_text="partial fixture")

    adapter, _ = native(tmp_path, factory=lambda route: Truncated(route, []))
    register_magics(shell, adapter)
    shell.run_cell("%pyxllm prepare Question").raise_error()
    capsys.readouterr()
    shell.run_cell(f"%pyxllm send {adapter.pending.preview.preview_hash}").raise_error()
    output = capsys.readouterr().out
    assert "incomplete answer" in output and "reached the output-token limit" in output
    assert "partial fixture" not in output and adapter.pending is None


def test_send_refuses_shared_stale_preparation_before_dispatch(tmp_path, shell, usage_error, capsys):
    adapter, calls = native(tmp_path)
    register_magics(shell, adapter)
    shell.run_cell("%pyxllm prepare Question").raise_error()
    prepared = adapter.pending
    state = adapter.service.state
    user = state.read(c.StateOwner.USER)
    user["privacy"]["allow_remote"] = True
    state.save(c.StateOwner.USER, user)
    capsys.readouterr()

    execution = shell.run_cell(f"%pyxllm send {prepared.preview.preview_hash}")
    assert isinstance(execution.error_in_exec, usage_error) and not execution.success
    captured = capsys.readouterr()
    assert "Prepare the question again" in captured.err and "[stale_preparation]" in captured.err
    assert "Traceback" not in captured.out + captured.err
    outcome = adapter.result
    assert outcome.result.status is c.CompletionStatus.FAILED
    assert outcome.diagnostics == ("stale_preparation",) and outcome.source_dispatch == "not_dispatched"
    assert adapter.pending is None and not calls
    shell.run_cell("%pyxllm result").raise_error()
    assert "request failed" in capsys.readouterr().out


def test_send_displays_failure_with_the_same_code_after_dispatch(tmp_path, shell, capsys):
    class StaleProvider(FakeProvider):
        def generate(self, **kwargs):
            self.calls.append(kwargs)
            raise LLMExecutionError("stale_preparation")

    calls = []
    adapter, _ = native(tmp_path, factory=lambda route: StaleProvider(route, calls))
    register_magics(shell, adapter)
    shell.run_cell("%pyxllm prepare Question").raise_error()
    capsys.readouterr()
    shell.run_cell(f"%pyxllm send {adapter.pending.preview.preview_hash}").raise_error()
    assert "request failed\nDetails: stale_preparation" in capsys.readouterr().out
    assert adapter.result.result.provenance.attempted and len(calls) == 1


@pytest.mark.parametrize("error", [RuntimeError("unexpected test failure"), AssistanceError("unexpected_test_code")])
def test_unexpected_magic_failure_remains_diagnosable(tmp_path, shell, capsys, monkeypatch, error):
    adapter, calls = native(tmp_path)
    register_magics(shell, adapter)
    shell.run_cell("%%pyxllm\nPrevious question?").raise_error()
    capsys.readouterr()

    def broken(*args, **kwargs):
        raise error

    monkeypatch.setattr(adapter.service, "prepare", broken)
    execution = shell.run_cell("%%pyxllm\nNew question?")
    captured = capsys.readouterr()
    assert execution.error_in_exec is error
    assert "Traceback" in captured.out + captured.err
    assert adapter.pending is None and not calls


@pytest.mark.parametrize("prefix", ["", "pass\n", "if True:\n    ", "assigned = "])
@pytest.mark.parametrize("separator", [" ", "\t"])
@pytest.mark.parametrize("question", ["?", "What is private[0]?"])
def test_line_magic_question_mark_is_literal(tmp_path, shell, prefix, separator, question):
    adapter, calls = native(tmp_path)
    register_magics(shell, adapter)

    class Private:
        def __getitem__(self, index):
            pytest.fail("IPython introspection evaluated a kernel variable")

    shell.user_ns["private"] = Private()
    shell.run_cell(f"{prefix}%pyxllm{separator}prepare {question}").raise_error()
    assert adapter.pending.preview.request.question == question
    if prefix == "assigned = ":
        assert "assigned" in shell.user_ns and shell.user_ns["assigned"] is None
    assert not calls


@pytest.mark.parametrize("source", [
    "%pyxllm prepare Question --system text\\ ",
    "%%pyxllm --system text\\ \nQuestion",
    '%%pyxllm --system "text " \t\nQuestion',
])
def test_literal_header_preserves_trailing_option_space(tmp_path, shell, source):
    adapter, calls = native(tmp_path)
    register_magics(shell, adapter)
    shell.run_cell(source).raise_error()
    assert adapter.pending.preview.request.custom_system == "text "
    assert not calls


def test_unfinished_line_escape_rejects_preparation(tmp_path, shell, usage_error):
    adapter, calls = native(tmp_path)
    register_magics(shell, adapter)
    shell.run_cell("%pyxllm prepare Previous question").raise_error()
    error = shell.run_cell("%pyxllm prepare Question --system text\\").error_in_exec
    assert isinstance(error, usage_error) and "[invalid_magic_arguments]" in str(error)
    assert adapter.pending is None and not calls


@pytest.mark.parametrize(("source", "error"), [
    ("%%pyxllm send\nQuestion", "cell_magic_only_prepares"),
    ("%%pyxllm execute\nQuestion", "cell_magic_only_prepares"),
    ("%%pyxllm authorize\nQuestion", "cell_magic_only_prepares"),
    ("%%pyxllm unknown-command\nQuestion", "cell_magic_only_prepares"),
    ("%%pyxllm --unknown\nQuestion", "invalid_magic_arguments"),
    ("%%pyxllm --prof fixture\nQuestion", "invalid_magic_arguments"),
    ("%%pyxllm prepare --profile\nQuestion", "invalid_magic_arguments"),
    ('%%pyxllm --context "unfinished\nQuestion', "invalid_magic_arguments"),
    ("%%pyxllm --profile missing\nQuestion", "request_state_or_selection_invalid"),
    ("%%pyxllm prepare Header question\nBody question", "cell_question_must_be_cell_body"),
    ("%%pyxllm", "empty_magic_cell_body"),
    ("%%pyxllm\t--profile fixture\n \t\n", "empty_magic_cell_body"),
])
def test_invalid_literal_cell_revokes_remote_approval(tmp_path, shell, usage_error, source, error, capsys):
    adapter, calls = native(tmp_path)
    remote_profile(adapter)
    register_magics(shell, adapter)
    shell.run_cell("%%pyxllm\nPrior question").raise_error()
    previous = adapter.pending
    approval = adapter.authorize(previous, explicit_action=True, remote_egress_confirmed=True)

    rejected = shell.run_cell(source).error_in_exec
    assert isinstance(rejected, usage_error) and f"[{error}]" in str(rejected)
    captured = capsys.readouterr()
    assert "Traceback" not in captured.out + captured.err
    assert adapter.pending is None
    with pytest.raises(AssistanceError, match="native_stale_preparation"):
        adapter.execute(previous, approval)
    stale = shell.run_cell(f"%pyxllm send {previous.preview.preview_hash} --confirm-remote")
    assert isinstance(stale.error_in_exec, usage_error)
    assert "changed or was discarded" in str(stale.error_in_exec)
    assert not calls


def test_cell_replacement_preserves_result_and_requires_a_fresh_hash(tmp_path, shell, usage_error):
    adapter, calls = native(tmp_path)
    register_magics(shell, adapter)
    outcome = send(adapter, adapter.prepare(adapter.request("Completed question")))
    profile, _ = adapter.service.state.selected_profile()
    adapter.service.state.put(replace(profile, profile_id="other"))
    source = "%%pyxllm --profile other --context selected\nSame question"
    shell.run_cell(source).raise_error()
    first = adapter.pending
    assert first.preview.request.profile.profile_id == "other"
    assert first.supplied_context[0].text == "selected"
    assert isinstance(shell.run_cell("%%pyxllm reset\nSame question").error_in_exec, usage_error)
    assert adapter.pending is None and adapter.result is outcome

    shell.run_cell(source).raise_error()
    second = adapter.pending
    assert second.preview.request.question == first.preview.request.question
    assert second.preview.preview_hash != first.preview.preview_hash
    assert isinstance(shell.run_cell(f"%pyxllm send {first.preview.preview_hash}").error_in_exec, usage_error)
    shell.run_cell("%%pyxllm --profile fixture --context changed\nSame question").raise_error()
    assert adapter.pending.preview.request.profile.profile_id == "fixture"
    assert adapter.pending.supplied_context[0].text == "changed"
    assert adapter.pending.preview.preview_hash != second.preview.preview_hash
    shell.run_cell("%pyxllm cancel").raise_error()
    assert adapter.pending is None and adapter.result is outcome
    shell.run_cell("%pyxllm reset").raise_error()
    assert adapter.result is None and len(calls) == 1


def test_reentrant_cancel_cannot_install_a_preparation(tmp_path, shell, usage_error, monkeypatch):
    adapter, calls = native(tmp_path)
    register_magics(shell, adapter)
    prepare = adapter.service.prepare

    def cancel_during_prepare(*args, **kwargs):
        adapter.cancel()
        return prepare(*args, **kwargs)

    monkeypatch.setattr(adapter.service, "prepare", cancel_during_prepare)
    error = shell.run_cell("%%pyxllm\nQuestion").error_in_exec
    assert isinstance(error, usage_error) and "[native_cancelled_or_replaced]" in str(error)
    assert adapter.pending is None and not calls


def test_extension_transform_is_owned_and_preserves_terminal_completion(tmp_path, shell, monkeypatch):
    from core.llm import ipython

    adapter, calls = native(tmp_path)
    monkeypatch.setattr(ipython, "NativeAssistant", lambda: adapter)
    cleanup = list(shell.input_transformers_cleanup)
    tokens = list(shell.input_transformer_manager.token_transformers)
    other = "%%other_magic\n%%pyxllm prepare\n"
    transformed_other = shell.transform_cell(other)
    help_command = shell.transform_cell("%pyxllm?")
    foreign_assignment = "assigned = %timeit len([1, 2, 3])"
    transformed_foreign = shell.transform_cell(foreign_assignment)
    quoted = 'text = """\n%pyxllm\tprepare What is private[0]?\n"""'
    transformed_quoted = shell.transform_cell(quoted)
    shell.run_cell("%load_ext core.llm.ipython").raise_error()
    assert shell.find_line_magic("pyxllm") is shell.find_cell_magic("pyxllm")
    assert len(shell.input_transformers_cleanup) == len(cleanup) + 2
    assert len(shell.input_transformer_manager.token_transformers) == len(tokens) + 1
    assert shell.transform_cell(other) == transformed_other
    assert shell.transform_cell("%pyxllm?") == help_command
    assert shell.transform_cell(foreign_assignment) == transformed_foreign
    assert shell.transform_cell(quoted) == transformed_quoted
    assert shell.input_transformer_manager.check_complete("%%pyxllm prepare")[0] == "incomplete"
    indented = " \t%%pyxllm\t--profile fixture\nQuestion"
    assert shell.input_transformer_manager.check_complete(indented)[0] == "incomplete"
    assert shell.input_transformer_manager.check_complete(indented + "\n\n")[0] == "complete"
    shell.run_cell("%%pyxllm\nQuestion").raise_error()

    def foreign(line, cell=None):
        return line, cell

    shell.register_magic_function(foreign, magic_kind="line_cell", magic_name="pyxllm")
    shell.run_cell("%unload_ext core.llm.ipython").raise_error()
    assert adapter.pending is None and shell.input_transformers_cleanup == cleanup
    assert shell.input_transformer_manager.token_transformers == tokens
    assert shell.find_line_magic("pyxllm") is shell.find_cell_magic("pyxllm") is foreign
    for kind in ("line", "cell"):
        shell.magics_manager.magics[kind].pop("pyxllm")
    shell.run_cell("%load_ext core.llm.ipython").raise_error()
    shell.run_cell("%%pyxllm\t--profile fixture\nQuestion").raise_error()
    shell.run_cell("%unload_ext core.llm.ipython").raise_error()
    assert shell.input_transformers_cleanup == cleanup
    assert shell.input_transformer_manager.token_transformers == tokens
    assert shell.find_line_magic("pyxllm") is shell.find_cell_magic("pyxllm") is None
    assert not calls


@pytest.mark.parametrize("remote", [False, True])
def test_rag_three_distinct_native_stages(tmp_path, remote):
    calls = []
    class Provider(FakeProvider):
        def embed(self, **kwargs):
            calls.append(("embed", kwargs))
            return [[1.0, 1.0] for _ in kwargs["texts"]]
    adapter, _ = native(tmp_path, project=True, factory=lambda r: Provider(r, calls))
    if remote:
        remote_profile(adapter)
    root = tmp_path / "project"
    (root / "evidence.md").write_text("Explicit selected evidence", encoding="utf-8")
    corpus = collect((SourceSelection(str(root), "chosen", str(root), "evidence.md", approved_document=True),))
    request = adapter.request("Question", rag_requested=True)
    build = adapter.prepare_index(request, corpus, recipe=EmbeddingRecipe(2))
    assert build.preview.action is c.Action.BUILD_INDEX and not calls
    if remote:
        with pytest.raises(AssistanceError):
            adapter.authorize(build, explicit_action=True)
    build_auth = adapter.authorize(build, explicit_action=True, remote_egress_confirmed=remote)
    built = adapter.execute(build, build_auth)
    query = adapter.prepare_query(request, built.index)
    assert query.preview.action is c.Action.QUERY_EMBEDDING
    with pytest.raises(AssistanceError, match="current_authorization"):
        adapter.execute(query, build_auth)
    query = adapter.prepare_query(request, built.index)
    queried = send(adapter, query, remote_egress_confirmed=remote)
    prepared = adapter.prepare(request, evidence=retrieve(built.index, queried.query),
        model_budget=ModelBudget(request.profile.generation.model, 64000))
    assert prepared.preview.action is c.Action.SEND
    assert send(adapter, prepared, remote_egress_confirmed=remote).result.status is c.CompletionStatus.COMPLETED
    assert len(calls) == 3


@pytest.mark.parametrize("intent", WORKFLOW_INTENTS)
@pytest.mark.parametrize("kind,family,text,mode", MATRIX)
def test_native_reuses_l5_matrix_no_apply_or_execute(tmp_path, kind, family, text, mode, intent):
    candidate = text if intent in {c.Intent.CREATE, c.Intent.REFINE} else None
    class Provider(FakeProvider):
        def generate(self, **kwargs):
            return LLMResponse(report(candidate), kwargs["model"], {})
    adapter, _ = native(tmp_path, factory=lambda r: Provider(r, []))
    owner = c.ArtifactOwnership.DECLARATIVE if kind in {
        c.ArtifactKind.MODELSPEC, c.ArtifactKind.EXPERIMENTSPEC} else c.ArtifactOwnership.USER
    request = adapter.request("Review", target=c.ArtifactTarget("host-selected", kind, owner), intent=intent, mode=mode)
    checks = []
    before = {p: p.read_bytes() for p in tmp_path.rglob('*') if p.is_file()}
    prepared = adapter.prepare_workflow(request, source=None if intent is c.Intent.CREATE else text,
        consistency_check=lambda: checks.append(True), family=family, output_mode=c.OutputMode.PROMPT_ONLY_JSON)
    outcome = send(adapter, prepared)
    assert outcome.result.status is c.CompletionStatus.COMPLETED and len(checks) >= 3
    assert not outcome.result.granted_actions
    if candidate:
        assert outcome.validation[0].is_current(candidate)
    assert before == {p: p.read_bytes() for p in tmp_path.rglob('*') if p.is_file()}


def test_workflow_ownership_freshness_and_notebook_candidate_is_data(tmp_path):
    sentinel = tmp_path / "must-not-exist"
    payload = notebook(f"open({str(sentinel)!r}, 'w').write('executed')")
    class Provider(FakeProvider):
        def generate(self, **kwargs):
            return LLMResponse(report(payload), kwargs["model"], {})
    adapter, _ = native(tmp_path, factory=lambda r: Provider(r, []))
    request = adapter.request("Refine", intent=c.Intent.REFINE, mode=c.Mode.ADVANCED,
        target=c.ArtifactTarget("host.ipynb", c.ArtifactKind.NOTEBOOK, c.ArtifactOwnership.USER))
    stale = []
    def guard():
        if stale:
            raise ValueError("host_source_changed")
    prepared = adapter.prepare_workflow(request, source=notebook(), consistency_check=guard,
        output_mode=c.OutputMode.PROMPT_ONLY_JSON)
    outcome = send(adapter, prepared)
    assert outcome.result.candidate.text == payload and not sentinel.exists()
    prepared = adapter.prepare_workflow(request, source=notebook(), consistency_check=guard,
        output_mode=c.OutputMode.PROMPT_ONLY_JSON)
    auth = adapter.authorize(prepared, explicit_action=True)
    stale.append(True)
    assert adapter.execute(prepared, auth).result.status is c.CompletionStatus.FAILED
    assert not sentinel.exists()
    stale.clear()
    for owner in (c.ArtifactOwnership.GENERATED, c.ArtifactOwnership.UNKNOWN):
        with pytest.raises(AssistanceError):
            adapter.prepare_workflow(replace(request, target=replace(request.target, ownership=owner)),
                source=notebook(), consistency_check=guard)
    with pytest.raises(AssistanceError):
        adapter.prepare_workflow(request, source=notebook(), consistency_check=None)


@pytest.mark.parametrize("action", ["cancel", "reset", "replace", "invalid-cell", "timeout"])
def test_cancel_timeout_late_result(tmp_path, request, action):
    if action == "invalid-cell":
        shell = request.getfixturevalue("shell")
        usage_error = request.getfixturevalue("usage_error")
    started, release, finished = threading.Event(), threading.Event(), threading.Event()
    class Provider(FakeProvider):
        def generate(self, **kwargs):
            started.set()
            release.wait(3)
            finished.set()
            return LLMResponse("late result", kwargs["model"], {})
    adapter, _ = native(tmp_path, factory=lambda r: Provider(r, []))
    if action == "timeout":
        adapter.service.config = replace(adapter.service.config, deadline_s=0.1, timeout_s=0.1)
    prepared = adapter.prepare(adapter.request("wait"))
    auth = adapter.authorize(prepared, explicit_action=True)
    results = []
    def work():
        try:
            results.append(adapter.execute(prepared, auth))
        except AssistanceError as exc:
            results.append(exc.code)
    worker = threading.Thread(target=work)
    worker.start()
    assert started.wait(2)
    try:
        if action == "replace":
            adapter.prepare(adapter.request("replacement"))
        elif action == "invalid-cell":
            register_magics(shell, adapter)
            error = shell.run_cell("%%pyxllm send\nInvalid replacement").error_in_exec
            assert isinstance(error, usage_error) and "[cell_magic_only_prepares]" in str(error)
            assert adapter.pending is None
        elif action != "timeout":
            getattr(adapter, action)()
        worker.join(2)
        assert not worker.is_alive()
        if action == "timeout":
            assert results[0].result.status is c.CompletionStatus.FAILED
            assert not results[0].result.answer
        else:
            assert results == ["native_cancelled_or_replaced"] and adapter.result is None
    finally:
        release.set()
        worker.join(3)
        assert finished.wait(2)
    if action != "timeout":
        assert adapter.result is None


def test_installed_resource_state_lookup_and_lazy_optional_imports(tmp_path):
    # Synthetic installed payload, site disabled: no editable checkout, .github,
    # Conda activation, provider SDK or IPython needed by the plain Python API.
    import core.llm
    source = Path(core.llm.__file__).parent
    installed = tmp_path / "installed"
    shutil.copytree(source, installed / "core" / "llm", ignore=shutil.ignore_patterns("__pycache__", "tests"))
    shutil.copyfile(source.parent / "__init__.py", installed / "core" / "__init__.py")
    (installed / "core" / "config").mkdir()
    shutil.copyfile(source.parent / "config" / "paths.py", installed / "core" / "config" / "paths.py")
    script = installed / "native_import.py"
    script.write_text('''import sys
from pathlib import Path
from core.llm.ipython import NativeAssistant
adapter = NativeAssistant(user_root=Path(__file__).parent.parent / "new-state")
assert adapter.service.state.locations.project is None
assert adapter.service.state.locations.installation == Path(__file__).parent
assert "question" in adapter.selections()["families"]
assert not (Path(__file__).parent.parent / "new-state").exists()
assert not {"IPython", "jupyter_ai", "ipywidgets", "openai", "groq", "httpx", "PySide6"} & set(sys.modules)
print("installed resources and lazy native imports: PASS")
''', encoding="utf-8")
    result = subprocess.run([sys.executable, "-S", str(script)], cwd=tmp_path, capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr


def test_explicit_roots_and_no_ambient_project(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    adapter = NativeAssistant(user_root=tmp_path / "user-new")
    assert adapter.service.state.locations.project is None
    assert not (tmp_path / "user-new").exists()
    explicit = NativeAssistant(user_root=tmp_path / "state", project_root=tmp_path)
    assert explicit.service.state.locations.project == tmp_path / ".pyxcybsim" / "llm"
    assert not explicit.service.state.locations.project.exists()


def test_reset_invalidates_authorization_even_for_identical_payload(tmp_path):
    adapter, calls = native(tmp_path)
    request = adapter.request("same request")
    previous = adapter.prepare(request)
    old_auth = adapter.authorize(previous, explicit_action=True)
    adapter.reset()
    current = adapter.prepare(request)
    assert current.preview.preview_hash == previous.preview.preview_hash
    with pytest.raises(AssistanceError, match="current_authorization"):
        adapter.execute(current, old_auth)
    assert not calls
    assert send(adapter, current).result.status is c.CompletionStatus.COMPLETED


@pytest.mark.parametrize("transition", ["construction", "response", "cache"])
def test_host_freshness_reaches_l1_checkpoints(tmp_path, monkeypatch, transition):
    from core.llm.cache import DiskCache
    stale, calls = [], []
    armed = False
    class Provider(FakeProvider):
        def generate(self, **kwargs):
            calls.append(True)
            if armed and transition == "response":
                stale.append(True)
            return LLMResponse(report("x = 2"), kwargs["model"], {})
    def factory(route):
        if armed and transition == "construction":
            stale.append(True)
        return Provider(route, [])
    adapter, _ = native(tmp_path, persistent=True, factory=factory)
    request = adapter.request("Refine", intent=c.Intent.REFINE, mode=c.Mode.ADVANCED,
        target=c.ArtifactTarget("host.py", c.ArtifactKind.PYTHON, c.ArtifactOwnership.USER))
    def check():
        if stale:
            raise ValueError("private host error")
    def prepare():
        return adapter.prepare_workflow(request, source="x = 1", consistency_check=check,
            output_mode=c.OutputMode.PROMPT_ONLY_JSON)
    if transition == "cache":
        assert send(adapter, prepare()).result.status is c.CompletionStatus.COMPLETED
        calls.clear()
        original = DiskCache.get
        def get(cache, *args, **kwargs):
            value = original(cache, *args, **kwargs)
            if armed and value is not None:
                stale.append(True)
            return value
        monkeypatch.setattr(DiskCache, "get", get)
    prepared = prepare()
    authorization = adapter.authorize(prepared, explicit_action=True)
    armed = True
    outcome = adapter.execute(prepared, authorization)
    assert outcome.result.status is c.CompletionStatus.FAILED
    assert "private host error" not in repr(outcome)
    assert len(calls) == (1 if transition == "response" else 0)


def test_native_no_kernel_shell_network_or_candidate_side_effects(tmp_path, monkeypatch, shell):
    import os
    import socket
    adapter, calls = native(tmp_path)
    register_magics(shell, adapter)
    def forbidden(*args, **kwargs):
        pytest.fail("unexpected side effect")
    monkeypatch.setattr(shell, "run_cell", forbidden)
    monkeypatch.setattr(shell, "set_next_input", forbidden)
    monkeypatch.setattr(os, "system", forbidden)
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    monkeypatch.setattr(socket, "create_connection", forbidden)
    shell.run_cell_magic("pyxllm", "prepare", "import os; os.system('forbidden')")
    prepared = adapter.pending
    send(adapter, prepared)
    assert len(calls) == 1


def test_saved_notebook_structure_and_no_implicit_execution():
    import nbformat
    root = Path(__file__).resolve().parents[1]
    path = "experiments/tests/Using_llms.ipynb"
    current = nbformat.read(root / path, as_version=4)
    baseline = subprocess.run(["git", "show", "HEAD:" + path], cwd=root,
                              capture_output=True, check=True).stdout.decode("utf-8")
    previous = nbformat.reads(baseline, as_version=4)
    assert len(current.cells) == len(previous.cells) == 51
    assert current.metadata == previous.metadata
    for old, new in zip(previous.cells, current.cells, strict=True):
        assert {k: v for k, v in old.items() if k != "source"} == {
            k: v for k, v in new.items() if k != "source"}
    code = "\n".join(cell.source for cell in current.cells if cell.cell_type == "code")
    active = "\n".join(line for line in code.splitlines() if not line.lstrip().startswith("#"))
    assert "API_KEY" not in active and "sys.path" not in active and "llm.ask(" not in active
