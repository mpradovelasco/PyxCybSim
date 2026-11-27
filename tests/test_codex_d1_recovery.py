"""Offline regression for the ordinary D1 admission, POST gate and v2 tool boundary."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager, nullcontext
from dataclasses import replace
from hashlib import sha256
from http.client import HTTPConnection
import json
from pathlib import Path
import sys
from threading import Event
from types import SimpleNamespace

import pytest

from core.llm._codex_frames import ProtocolError
from core.llm.codex_agent import WorkspaceGrant
from core.llm.siwc import Account, CredentialStore, SignInError, SignInWithChatGPT
from gui.pyxcybsim_workbench.services import codex_responses as relay
from gui.pyxcybsim_workbench.services.codex_d1_content import D1TurnContent
from gui.pyxcybsim_workbench.services.codex_d1_stream import D1ResponseStream
from gui.pyxcybsim_workbench.services.codex_response_diagnostics import StreamObserver
from gui.pyxcybsim_workbench.services.codex_response_protocol import D1ProtocolError
from gui.pyxcybsim_workbench.services.codex_d1_pilot import D1Admission, D1Provision, D1TurnRequirements, EXPERIMENT, MODEL
from gui.pyxcybsim_workbench.services.codex_local_runtime import InstalledSiwcRuntime, _D1PilotSession
from gui.pyxcybsim_workbench.services.codex_siwc import OfflineWindowsActor, SiwcFixtureWorkspace, _Session
from gui.pyxcybsim_workbench.services.codex_windows_egress import WindowsEgressBroker
from gui.pyxcybsim_workbench.services.codex_windows_process import _watch_job
from gui.pyxcybsim_workbench.services.codex_windows_scope import WindowsProjectScope
from tests.d1_loopback_tls import create_tls_fixture, local_https, server_context
from tests.test_codex_responses_route import listener, post


pytestmark = pytest.mark.sandbox
HEADERS = {"thread-id": "d1-thread"}
TASK = "Run the admitted LTI study."


def digest(value):
    return sha256(value.encode("utf-8")).hexdigest()


def request_body(*, extra=(), effort="medium"):
    return {"store": False, "stream": True, "model": MODEL,
            "reasoning": {"effort": effort}, "input": [
                {"type": "message", "role": "user", "content": [{"type": "input_text", "text": TASK}]}, *extra]}


def encode(body):
    return json.dumps(body).encode("utf-8")


ACCOUNT = Account("fixture-registration", "oaiapp_fixture", "account", None, True)


def provisioned(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    canary = tmp_path / "protected.txt"
    canary.touch()
    return D1Provision(WindowsProjectScope(project.resolve(), excluded=(canary,)), digest(TASK),
                       "S-1-5-21-1-2-3-1001", "S-1-5-21-1-2-3-1002")


@pytest.fixture
def verified_auth(monkeypatch):
    with closing(CredentialStore()) as store:
        store.persistent_host_id = "fixture-host"
        monkeypatch.setattr(store, "account", lambda _: ACCOUNT)
        with closing(SignInWithChatGPT.for_installed_pilot(store)) as auth:
            yield auth


@pytest.fixture
def pilot(tmp_path, verified_auth):
    return D1Admission.bind(provisioned(tmp_path), verified_auth, ACCOUNT)


def test_pending_authority_has_no_provider_or_budget(tmp_path):
    provision = provisioned(tmp_path)
    budget = tmp_path / "turn-reserved"
    pending = InstalledSiwcRuntime(tmp_path / "codex.exe", None, None, budget,
                                   network_broker=WindowsEgressBroker(), ordinary_pilot=provision)
    with pytest.raises(ProtocolError, match="authentication_required"):
        pending.reserve_turn()
    with pytest.raises(ValueError, match="authentication_required"):
        pending._responses("fixture", departure)
    with pytest.raises(ValueError, match="managed_admission_required"):
        pending.open_d1_science(None, home=None, identity=None, project_scope=None,
                                protected_state=(), stop_signal=None)
    with pytest.raises(ValueError, match="runtime_scope_mismatch"):
        with pending.open_siwc_pilot(None, None, home=tmp_path, token="fixture", departure=departure):
            pytest.fail("Pending authority must not yield an inference session")
    assert not budget.exists()


def test_admission_is_bound_to_verified_account_and_workbench_store(tmp_path, verified_auth):
    provision = provisioned(tmp_path)
    auth = verified_auth
    store = auth.store
    with pytest.raises(ProtocolError, match="account_not_authorized"):
        D1Admission.bind(provision, SimpleNamespace(installed_pilot=True, store=store), ACCOUNT)
    with pytest.raises(ProtocolError, match="account_not_authorized"):
        D1Admission.bind(provision, auth, None)
    with pytest.raises(ProtocolError, match="account_not_authorized"):
        D1Admission.bind(provision, auth, replace(ACCOUNT, plan_enabled=False))
    admission = D1Admission.bind(provision, auth, ACCOUNT)
    assert admission.require_session(auth, ACCOUNT.registration) == ACCOUNT
    with pytest.raises(ProtocolError, match="account_not_authorized"):
        admission.require_session(SimpleNamespace(store=store), ACCOUNT.registration)
    with pytest.raises(ProtocolError, match="account_not_authorized"):
        admission.require_session(auth, "foreign-registration")
    store.account = lambda _: replace(ACCOUNT, client_id="oaiapp_different")
    with pytest.raises(ProtocolError, match="account_not_authorized"):
        admission.require_session(auth, ACCOUNT.registration)
    with closing(CredentialStore()) as replacement:
        replacement.persistent_host_id = store.host_id()
        replacement.account = lambda _: ACCOUNT
        auth.store = replacement
        with pytest.raises(ProtocolError, match="account_not_authorized"):
            admission.require_session(auth, ACCOUNT.registration)


@contextmanager
def departure(thread, model):
    if thread != "d1-thread" or model != MODEL:
        raise ProtocolError("scope_changed")
    yield


def test_initial_and_continuation_each_need_explicit_review(pilot, monkeypatch):
    received = []
    stop = Event()

    def origin(handler, body):
        received.append(body)
        handler.send_response(200)
        handler.send_header("Content-Type", "text/event-stream")
        handler.end_headers()

    def approve(_thread, _request, body):
        return pilot.review(body, cancelled=stop.is_set)

    with listener(origin) as upstream, ThreadPoolExecutor(1) as pool:
        monkeypatch.setattr(relay, "_official_connection", lambda: HTTPConnection("127.0.0.1", upstream))
        with relay.installed_responses_route("fixture-ignore", departure=departure, stop_signal=stop,
                                             approve_body=approve) as (port, capability):
            first = encode(request_body())
            continuation = encode(request_body(extra=({"type": "function_call_output", "call_id": "fixture",
                                                        "output": "approved result"},)))
            for body in (first, continuation):
                pending = pool.submit(post, port, capability, body=body, **HEADERS)
                proposed = pilot.reviews.get(timeout=2)
                assert proposed.digest == sha256(body).hexdigest()
                assert body not in received
                proposed.resolve(True)
                assert pending.result(timeout=3)[0] == 200
            assert received == [first, continuation]


@pytest.mark.parametrize("mode", ["different-digest", "declined", "cancelled", "outside-tool-output"])
def test_rejected_body_never_connects(pilot, monkeypatch, mode):
    stop, user_cancel = Event(), Event()
    connections = []
    monkeypatch.setattr(relay, "_official_connection", lambda: connections.append(True))

    def approve(_thread, _request, body):
        if mode == "different-digest":
            return sha256(encode(request_body())).hexdigest()
        return pilot.review(body, cancelled=user_cancel.is_set)

    extra = {"type": "function_call_output", "call_id": "fixture", "output": "outside the approved fixture"}
    body = encode(request_body(extra=(extra,)))
    with (ThreadPoolExecutor(1) as pool,
          relay.installed_responses_route("fixture-ignore", departure=departure, stop_signal=stop,
                                          approve_body=approve) as (port, capability)):
        future = pool.submit(post, port, capability, body=body, **HEADERS)
        if mode != "different-digest":
            proposed = pilot.reviews.get(timeout=2)
            if mode == "cancelled":
                user_cancel.set()
            else:
                proposed.resolve(False)
        assert future.result(timeout=3)[0] == 403
    assert not connections and stop.is_set()


def test_revocation_after_connection_prevents_write(monkeypatch):
    received, connected = [], Event()
    stop = Event()

    class Connection(HTTPConnection):
        def connect(self):
            super().connect()
            connected.set()
            stop.set()

    with listener(lambda _handler, body: received.append(body)) as upstream:
        monkeypatch.setattr(relay, "_official_connection", lambda: Connection("127.0.0.1", upstream))
        with relay.installed_responses_route("fixture-ignore", departure=departure, stop_signal=stop,
                                             approve_body=lambda _thread, _req, body: sha256(body).hexdigest()
                                            ) as (port, capability):
            try:
                assert post(port, capability, body=encode(request_body()), **HEADERS)[0] == 403
            except (ConnectionError, OSError):
                assert stop.is_set()
    assert connected.is_set() and not received


def test_second_digest_check_rejects_changed_body_after_connect(monkeypatch):
    received = []
    connected = Event()
    stop = Event()

    class Connection(HTTPConnection):
        def connect(self):
            super().connect()
            connected.set()

    def observed_hash(body):
        # Inject a changed digest at the second boundary. Production keeps
        # the bytes buffer immutable between approval and the HTTP write.
        return sha256(b"synthetic changed bytes" if connected.is_set() else body)

    monkeypatch.setattr(relay, "sha256", observed_hash)
    with listener(lambda _handler, body: received.append(body)) as upstream:
        monkeypatch.setattr(relay, "_official_connection", lambda: Connection("127.0.0.1", upstream))
        with relay.installed_responses_route("fixture-ignore", departure=departure, stop_signal=stop,
                                             approve_body=lambda _thread, _req, body: sha256(body).hexdigest()
                                            ) as (port, capability):
            assert post(port, capability, body=encode(request_body()), **HEADERS)[0] == 403
    assert connected.is_set() and stop.is_set() and not received


def test_d1_rejects_unapproved_account_reasoning_and_opaque_context(pilot):
    pilot.require_account(ACCOUNT)
    with pytest.raises(ProtocolError, match="account_not_authorized"):
        pilot.require_account(replace(ACCOUNT, subject="other"))
    with pytest.raises(ProtocolError, match="account_not_authorized"):
        pilot.require_account(replace(ACCOUNT, plan_enabled=False))
    with pytest.raises(ProtocolError, match="task_not_authorized"):
        pilot.require_task("different task")
    body = request_body()
    pilot.validate_post(body, encode(body), effort="medium", task=TASK, instructions=None, bearer="fixture-bearer")
    with pytest.raises(ProtocolError, match="post_shape"):
        pilot.validate_post(body, encode(body), effort="high", task=TASK, instructions=None, bearer="fixture-bearer")
    body["input"].append({"type": "reasoning", "summary": [], "encrypted_content": None})
    pilot.validate_post(body, encode(body), effort="medium", task=TASK, instructions=None, bearer="fixture-bearer")
    body["input"][-1]["encrypted_content"] = "unreviewable"
    with pytest.raises(ProtocolError, match="opaque_content"):
        pilot.validate_post(body, encode(body), effort="medium", task=TASK, instructions=None, bearer="fixture-bearer")


def test_scientific_rpc_accepts_only_current_acknowledged_caller():
    session = object.__new__(_D1PilotSession)
    session._thread_id, session._turn_id = "thread", None
    executions = []
    session.set_scientific_call(lambda *args: executions.append(args) or {"success": True, "contentItems": []})
    request = SimpleNamespace(method="item/tool/call", request_id=2,
                              params={"threadId": "thread", "turnId": "turn", "callId": "a",
                                      "tool": "pyxcybsim_bind", "arguments": {}})
    assert session._deny_request(request) is None
    session._turn_id = "turn"
    assert session._deny_request(SimpleNamespace(**{**vars(request), "params": {
        **request.params, "arguments": {"path": "other.experimentspec"}}})) is None
    assert session._deny_request(request)["success"]
    assert session._deny_request(request) is None
    assert executions == [("bind", "thread", "turn")]


def test_post_waits_for_ack_and_rejects_cancelled_turn():
    session = object.__new__(_Session)
    session._route_stop = Event()
    session._cancel = Event()
    session._d1_turn_acknowledged = Event()
    session._d1_turn_id = None
    with ThreadPoolExecutor(1) as pool:
        pending = pool.submit(session._await_d1_turn_ack)
        assert not pending.done()
        session._d1_turn_id = "acknowledged"
        session._d1_turn_acknowledged.set()
        assert pending.result(timeout=1) == "acknowledged"
    session._cancel.set()
    with pytest.raises(ProtocolError, match="turn_not_acknowledged"):
        session._await_d1_turn_ack()


@pytest.fixture
def project_post():
    from gui.pyxcybsim_workbench.services.codex_d1_content import BASE

    thread = "00000000-0000-4000-8000-000000000001"
    turn = "00000000-0000-4000-8000-000000000002"
    request = {
        "model": MODEL, "store": False, "stream": True, "include": ["reasoning.encrypted_content"],
        "text": {"verbosity": "low"}, "tool_choice": "auto", "parallel_tool_calls": False,
        "reasoning": {"effort": "low", "context": "all_turns"},
        "client_metadata": {"thread_id": thread, "session_id": thread, "root_turn_id": turn, "turn_id": turn,
                            "x-codex-turn-metadata": "fixture-local-only"},
        "prompt_cache_key": thread,
        "input": [
            {"type": "message", "role": "developer", "content": [
                {"type": "input_text", "text": BASE},
                {"type": "input_text", "text": "<skills_instructions>fixture-local-only</skills_instructions>"},
            ]},
            {"type": "message", "role": "user", "content": [{"type": "input_text", "text": TASK}]},
        ],
    }
    return request, dict(thread=thread, turn=turn, effort="low", guide=None, question=TASK, model=MODEL)


@pytest.mark.parametrize("foreign", (False, True))
def test_project_consent_constructs_wire_only_from_attributed_sources(project_post, foreign):
    from gui.pyxcybsim_workbench.services.codex_d1_content import D1TurnContent

    request, auth = project_post
    policy = D1TurnContent()
    post = policy.project(request, **auth)
    raw = post.body
    assert post.digest == sha256(raw).hexdigest() and b"fixture-local-only" not in raw
    assert b"pyxcybsim_bind" in raw
    function_call = {"type": "function_call", "name": "pyxcybsim_bind", "call_id": "fixture-bind", "arguments": "{}"}
    summary = {"type": "reasoning", "id": "rs_fixture_summary",
               "summary": [{"type": "summary_text", "text": "Fixture summary"}]}
    seal(policy, [summary, function_call])
    assert policy.tool_started("pyxcybsim_bind", "fixture-bind", {})
    assert not policy.tool_started("pyxcybsim_bind", "fixture-bind", {})
    policy.tool_finished("fixture-bind", "bounded-result")
    continuation = {**request, "input": [*request["input"],
        {**summary, "content": None, "encrypted_content": None}, function_call, {
        "type": "function_call_output", "call_id": "fixture-bind",
        "output": "unrelated-fixture-data" if foreign else "bounded-result",
    }]}
    if foreign:
        with pytest.raises(ProtocolError, match="provider_history"):
            policy.project(continuation, **auth)
    else:
        post = policy.project(continuation, **auth)
        assert post.digest == sha256(post.body).hexdigest() and b"bounded-result" in post.body


def seal(policy, items, *, continue_without_tools=False):
    policy.response_completed(tuple(map(policy.provider_item, items)), ordinal=policy.ordinal,
                              continue_without_tools=continue_without_tools)


def test_project_tool_requires_current_verified_provider_terminal(project_post):
    request, auth = project_post
    policy = D1TurnContent()
    call = {"type": "function_call", "name": "pyxcybsim_bind", "arguments": "{}", "call_id": "fixture-bind"}
    post = policy.project(request, **auth)
    assert not policy.tool_started(call["name"], call["call_id"], {})
    with pytest.raises(D1ProtocolError, match="response_ordinal"):
        policy.response_completed((policy.provider_item(call),), ordinal=post.ordinal + 1)
    assert not policy.tool_started(call["name"], call["call_id"], {})
    seal(policy, [call])
    assert policy.tool_started(call["name"], call["call_id"], {})


def admission_session(pilot, project_post, monkeypatch, *, initial=True):
    request, auth = project_post
    facts = []
    owner = SimpleNamespace(ordinary_pilot=pilot, d1_diagnostic=lambda event, **data: facts.append((event, data)))
    session = _Session(owner, None, None, None)
    session.effort = auth["effort"]
    session.request = SimpleNamespace(text=TASK, model=MODEL, consent=SimpleNamespace(review_posts=False))
    session.lease = SimpleNamespace(access="fixture-bearer")
    session._cancel = Event()
    session._route_stop = Event()
    session._d1_turn_id = auth["turn"]
    session._d1_turn_acknowledged.set()
    session._turn_content = D1TurnContent()
    monkeypatch.setattr(session, "_provider_departure", lambda *_: nullcontext())

    def approve(body):
        try:
            post = session._approve_post(auth["thread"], body, encode(body))
        except ProtocolError as error:
            error.add_note(f"Synthetic policy code: {facts[-1][1].get('reason', 'unknown')}")
            raise
        assert post.digest == sha256(post.body).hexdigest()
        return json.loads(post.body)

    if initial:
        approve(request)
    return session._turn_content, request, approve, facts


def assert_post_denial(facts, reason, **fields):
    event, receipt = facts[-1]
    assert event == "d1-post-policy"
    expected = dict(decision="denied", reason=reason, rule=reason, upstream_write_started=False, **fields)
    assert expected.items() <= receipt.items()


@pytest.mark.parametrize(("value", "shape"), [([], "array"), ({}, "object"), (True, "boolean")])
def test_d1_structured_actor_discriminator_has_a_denial_receipt(pilot, project_post, monkeypatch, value, shape):
    _, request, approve, facts = admission_session(pilot, project_post, monkeypatch, initial=False)
    with pytest.raises(ProtocolError, match="siwc_d1_post_denied"):
        approve({**request, "input": [*request["input"], {"type": value}]})
    assert_post_denial(facts, "siwc_d1_post_input_type", direction="post_out", origin="actor_echo",
                       item_family="request", field_family="type", field_shape=shape)


@pytest.mark.parametrize("form", [
    "assistant-arrays", "assistant-structured", "partial-answer", "reasoning-empty-content", "tool-text-block",
])
def test_d1_admits_attributed_native_continuation_forms(pilot, project_post, monkeypatch, form):
    content, request, approve, _ = admission_session(pilot, project_post, monkeypatch)
    if form.startswith("assistant") or form == "partial-answer":
        material = {"type": "message", "role": "assistant", "phase": "commentary",
                    "content": [{"type": "output_text", "text": "Observed fixture progress"}]}
        provider = {**material, "id": "msg_fixture", "status": "completed"}
        if form.startswith("assistant"):
            block = material["content"][0]
            block["annotations"], block["logprobs"] = [], []
            if form == "assistant-structured":
                block["annotations"].append({"type": "fixture-note", "indices": [0, 1]})
                block["logprobs"].append({"token": "fixture", "logprob": -0.5})
                provider["content"] = [{**block, "ignored_attachment": {"file_id": "not-transmissible"}}]
                provider["future_metadata"] = {"encrypted_content": "not-transmissible"}
        else:
            material["phase"] = provider["phase"] = "partial_answer"
        seal(content, [provider], continue_without_tools=True)
        actual = [json.loads(encode(provider))]
        expected = [{**material, "id": provider["id"]}]
    elif form.startswith("reasoning"):
        material = {"type": "reasoning", "id": "rs_fixture",
                    "summary": [{"type": "summary_text", "text": "Observed fixture summary"}]}
        provider = {**material, "status": "completed"}
        provider["content"] = []
        seal(content, [provider], continue_without_tools=True)
        actual = [json.loads(encode(provider))]
        expected = [material]
    else:
        call = {"type": "function_call", "name": "pyxcybsim_bind", "arguments": "{}", "call_id": "fixture-bind"}
        output = {"type": "function_call_output", "call_id": "fixture-bind", "output": "Observed fixture result"}
        seal(content, [call])
        assert content.tool_started("pyxcybsim_bind", "fixture-bind", {})
        content.tool_finished("fixture-bind", output["output"])
        actual = [call, {**output, "output": [{"type": "input_text", "text": output["output"]}]}]
        expected = [call, output]
    wire = approve({**request, "input": [*request["input"], *actual]})
    assert wire["input"][-len(expected):] == expected


@pytest.mark.parametrize(("change", "reason"), [
    ("unobserved-envelope", "siwc_d1_content_reasoning_opaque_continuity"),
    ("nested-envelope", "siwc_d1_post_opaque_content"),
    ("private-reasoning", "siwc_d1_content_reasoning_private_continuity"),
    ("nonempty-annotations", "siwc_d1_content_provider_history"),
    ("nonempty-logprobs", "siwc_d1_content_provider_history"),
    ("changed-message", "siwc_d1_content_provider_history"),
    ("changed-history", "siwc_d1_content_changed_history"),
    ("foreign-tool-text", "siwc_d1_content_provider_history"),
    ("multiple-tool-blocks", "siwc_d1_content_tool_result"),
])
def test_d1_continuation_rejects_out_of_scope_material(pilot, project_post, monkeypatch, change, reason):
    content, request, approve, facts = admission_session(pilot, project_post, monkeypatch)
    reasoning = {"type": "reasoning", "id": "rs_fixture_policy", "summary": []}
    message = {"type": "message", "role": "assistant", "phase": "partial_answer",
               "content": [{"type": "output_text", "text": "Observed fixture progress"}]}
    call = {"type": "function_call", "name": "pyxcybsim_run", "arguments": "{}", "call_id": "fixture-run"}
    seal(content, [reasoning, message, call])
    assert content.tool_started("pyxcybsim_run", "fixture-run", {})
    content.tool_finished("fixture-run", "workbench-result")

    actor_reasoning = dict(reasoning)
    actor_block = dict(message["content"][0])
    output = [{"type": "input_text", "text": "workbench-result"}]
    prefix = list(request["input"])
    if change == "unobserved-envelope":
        actor_reasoning["encrypted_content"] = "unrelated-fixture-envelope"
    elif change == "nested-envelope":
        actor_block["annotations"] = [{"encrypted_content": "unrelated-fixture-envelope"}]
    elif change == "private-reasoning":
        actor_reasoning["content"] = [{"type": "reasoning_text", "text": "private-fixture"}]
    elif change == "nonempty-annotations":
        actor_block["annotations"] = [{"type": "fixture-citation"}]
    elif change == "nonempty-logprobs":
        actor_block["logprobs"] = [{"token": "fixture"}]
    elif change == "changed-message":
        actor_block["text"] = "unrelated-fixture-text"
    elif change == "changed-history":
        prefix[0] = {**prefix[0], "id": "unapproved-change"}
    elif change == "foreign-tool-text":
        output[0]["text"] = "unrelated-fixture-result"
    elif change == "multiple-tool-blocks":
        output.append({"type": "input_text", "text": "unrelated-fixture-result"})
    with pytest.raises(ProtocolError, match="siwc_d1_post_denied"):
        approve({**request, "input": [*prefix, actor_reasoning, {**message, "content": [actor_block]}, call, {
            "type": "function_call_output", "call_id": "fixture-run", "output": output,
        }]})
    assert_post_denial(facts, reason)


def test_d1_cannot_send_provider_reasoning_on_first_post(pilot, project_post, monkeypatch):
    _, request, approve, facts = admission_session(pilot, project_post, monkeypatch, initial=False)
    with pytest.raises(ProtocolError, match="siwc_d1_post_denied"):
        approve({**request, "input": [*request["input"], {
            "type": "reasoning", "summary": [], "encrypted_content": "unrelated-fixture-envelope",
        }]})
    assert_post_denial(facts, "siwc_d1_content_context")


def test_d1_blocks_reasoning_envelopes_before_tools_without_replay_permission(project_post):
    request, authority = project_post
    content = D1TurnContent()
    content.project(request, **authority)
    reasoning = {"type": "reasoning", "id": "rs_fixture", "summary": [], "encrypted_content": "fixture-envelope"}
    call = {"type": "function_call", "name": "pyxcybsim_bind", "arguments": "{}", "call_id": "fixture"}
    with pytest.raises(D1ProtocolError, match="siwc_d1_content_reasoning_opaque_continuity") as denial:
        seal(content, [reasoning, call])
    assert denial.value.facts()["origin"] == "provider_item"
    assert not content.tool_started(call["name"], call["call_id"], {})


def test_d1_rejects_all_calls_in_a_response_with_ambiguous_call_identity(pilot, project_post, monkeypatch):
    content, request, approve, facts = admission_session(pilot, project_post, monkeypatch)
    bind = {"type": "function_call", "name": "pyxcybsim_bind", "arguments": "{}", "call_id": "fixture"}
    run = {**bind, "name": "pyxcybsim_run"}
    check = {**bind, "name": "pyxcybsim_check", "call_id": "distinct"}
    with pytest.raises(D1ProtocolError, match="call_reuse"):
        seal(content, [bind, run, check])
    assert not any(content.tool_started(item["name"], item["call_id"], {}) for item in (bind, run, check))
    with pytest.raises(ProtocolError, match="siwc_d1_post_denied"):
        approve({**request, "input": [*request["input"], bind, run, check]})
    assert_post_denial(facts, "siwc_d1_content_provider_history")


@pytest.mark.parametrize("metadata", [
    {"caller": {"type": "direct"}},
    {"async": False},
    {"caller": {"type": "direct"}, "async": False},
    {"internal_chat_message_metadata_passthrough": {"turn_id": None}},
    {"executionContext": {"mode": "foreign-fixture"}},
    {"internal_chat_message_metadata_passthrough": {"unknown_option": None}},
    {"internal_chat_message_metadata_passthrough": {"turn_id": "fixture-turn"}},
    {"internal_chat_message_metadata_passthrough": []},
], ids=["direct-caller", "synchronous", "combined", "empty-optional-metadata", "extension", "metadata-extension",
        "populated-metadata", "positional-metadata"])
def test_d1_admits_direct_function_metadata_lost_in_native_echo(pilot, project_post, monkeypatch, metadata):
    content, request, approve, _ = admission_session(pilot, project_post, monkeypatch)
    call = {"type": "function_call", "name": "pyxcybsim_read", "arguments": '{"artifact":"model"}',
            "call_id": "fixture-read"}
    seal(content, [{**call, **metadata}])
    started = content.tool_started(call["name"], call["call_id"], {"artifact": "model"})
    if started:
        content.tool_finished(call["call_id"], "measured-result")
    output = {"type": "function_call_output", "call_id": call["call_id"], "output": "measured-result"}
    wire = approve({**request, "input": [*request["input"], call, output]})
    assert started and wire["input"][-2:] == [call, output]


@pytest.mark.parametrize(("metadata", "code"), [
    ({"caller": {"type": "program", "caller_id": "fixture-program"}}, "caller"),
    ({"caller": {"type": "direct", "extra": "foreign-fixture"}}, "caller"),
    ({"async": True}, "async"),
    ({"async": 0}, "async"),
    ({"namespace": "foreign-fixture"}, "namespace"),
    ({"encrypted_content": ""}, "encrypted_item"),
    ({"encrypted_content": ["opaque-fixture"]}, "encrypted_item"),
    ({"encrypted_function_args": ["opaque-fixture"]}, "encrypted_arguments"),
    ({"encrypted_function_args": [""]}, "encrypted_arguments"),
    ({"encrypted_function_args": {}}, "encrypted_arguments"),
    ({"internal_chat_message_metadata_passthrough": {"turn_id": 7}}, "metadata_shape"),
    ({"internal_chat_message_metadata_passthrough": "invalid-container"}, "metadata_shape"),
    ({"arguments": '{"artifact":"foreign-fixture"}'}, "artifact"),
    ({"arguments": '{"artifact":"model","artifact":"experiment"}'}, "arguments"),
])
def test_d1_rejects_tool_metadata_even_if_native_echo_omits_it(pilot, project_post, monkeypatch, metadata, code):
    content, request, approve, facts = admission_session(pilot, project_post, monkeypatch)
    call = {"type": "function_call", "name": "pyxcybsim_read", "arguments": '{"artifact":"model"}',
            "call_id": "fixture-read"}
    with pytest.raises(D1ProtocolError, match=f"siwc_d1_content_tool_{code}") as failure:
        seal(content, [{**call, **metadata}])
    assert failure.value.origin == "provider_item"
    assert not content.tool_started(call["name"], call["call_id"], {"artifact": "model"})
    with pytest.raises(ProtocolError, match="siwc_d1_post_denied"):
        approve({**request, "input": [*request["input"], call]})
    assert_post_denial(facts, "siwc_d1_content_provider_history")


def test_d1_reports_rejected_metadata_in_actor_echo(pilot, project_post, monkeypatch):
    content, request, approve, facts = admission_session(pilot, project_post, monkeypatch)
    call = {"type": "function_call", "name": "pyxcybsim_bind", "arguments": "{}", "call_id": "fixture-bind"}
    seal(content, [{**call, "caller": {"type": "direct"}, "async": False}])
    assert content.tool_started(call["name"], call["call_id"], {})
    content.tool_finished(call["call_id"], "approved-bind-result")
    result = {"type": "function_call_output", "call_id": call["call_id"], "output": "approved-bind-result"}
    with pytest.raises(ProtocolError, match="siwc_d1_post_denied"):
        approve({**request, "input": [*request["input"], {**call, "async": True}, result]})
    assert_post_denial(facts, "siwc_d1_content_tool_async", origin="actor_echo")


@pytest.mark.parametrize("external_field", [False, True])
def test_d1_post_discarded_call_attribution_cannot_alter_transmission(pilot, project_post, monkeypatch, external_field):
    content, request, approve, facts = admission_session(pilot, project_post, monkeypatch)
    call = {"type": "function_call", "name": "pyxcybsim_bind", "arguments": "{}", "call_id": "fixture-bind"}
    inert = {"type": "input_file", "file_id": "fixture-private", "encrypted_content": "fixture-discarded"}
    evidence = {"turn_id": "fixture-turn", "provider_extra": inert}
    seal(content, [{**call, "internal_chat_message_metadata_passthrough": evidence}])
    assert content.tool_started(call["name"], call["call_id"], {})
    content.tool_finished(call["call_id"], "approved-bind-result")
    result = {"type": "function_call_output", "call_id": call["call_id"], "output": "approved-bind-result"}
    echo = {**call, "internal_chat_message_metadata_passthrough": evidence}
    if external_field:
        echo["file_id"] = inert["file_id"]
    continued = {**request, "input": [*request["input"], echo, result]}
    if external_field:
        with pytest.raises(ProtocolError, match="siwc_d1_post_denied"):
            approve(continued)
        assert_post_denial(facts, "siwc_d1_post_opaque_content")
    else:
        assert approve(continued)["input"][-2:] == [call, result]


@pytest.mark.parametrize("metadata", [
    {"encrypted_function_args": []},
    {"internal_chat_message_metadata_passthrough": {}},
    {"encrypted_function_args": [], "internal_chat_message_metadata_passthrough": {}},
    {"encrypted_function_args": None, "internal_chat_message_metadata_passthrough": None},
], ids=["empty-encrypted-arguments", "empty-passthrough", "combined", "null"])
@pytest.mark.parametrize("retained", [True, False], ids=["retained", "omitted"])
def test_d1_admits_empty_codex_function_transport_fields(pilot, project_post, monkeypatch, metadata, retained):
    content, request, approve, _ = admission_session(pilot, project_post, monkeypatch)
    call = {"type": "function_call", "name": "pyxcybsim_read", "arguments": '{"artifact":"model"}',
            "call_id": "fixture-read"}
    observed = {**call, **metadata}
    seal(content, [observed])
    started = content.tool_started(call["name"], call["call_id"], {"artifact": "model"})
    if started:
        content.tool_finished(call["call_id"], "measured-result")
    result = {"type": "function_call_output", "call_id": call["call_id"], "output": "measured-result"}
    echoed = json.loads(encode(observed if retained else call))
    wire = approve({**request, "input": [*request["input"], echoed, result]})
    assert started and wire["input"][-2:] == [call, result]


@pytest.mark.parametrize("echo_envelope", [False, True], ids=["provider-only", "actor-opaque"])
def test_d1_drops_attributed_provider_tool_envelope(pilot, project_post, monkeypatch, echo_envelope):
    content, request, approve, facts = admission_session(pilot, project_post, monkeypatch)
    call = {"type": "function_call", "name": "pyxcybsim_read", "arguments": '{"artifact":"model"}',
            "call_id": "fixture-read"}
    observed = {**call, "encrypted_content": "fixture-sealed-tool", "encrypted_function_args": []}
    seal(content, [observed])
    assert content.tool_started(call["name"], call["call_id"], {"artifact": "model"})
    content.tool_finished(call["call_id"], "measured-result")
    result = {"type": "function_call_output", "call_id": call["call_id"], "output": "measured-result"}
    continuation = {**request, "input": [*request["input"], observed if echo_envelope else call, result]}
    if echo_envelope:
        with pytest.raises(ProtocolError, match="siwc_d1_post_denied"):
            approve(continuation)
        assert_post_denial(facts, "siwc_d1_post_opaque_content")
    else:
        assert approve(continuation)["input"][-2:] == [call, result]


@pytest.fixture
def opacity_corpus():
    path = Path(__file__).parent / "fixtures" / "codex_d1_reasoning_replay.json"
    return json.loads(path.read_text(encoding="utf-8"))["reasoning"]


def load_response(stream, items, *, terminal_output=None, terminal="response.completed", indexes=None):
    response_id = f"resp_fixture_{stream.post.ordinal}"
    observer = StreamObserver(stream, wire_positions=True)

    def send(event):
        observer.feed(b"data: " + encode(event) + b"\n\n")

    send({"type": "response.created", "response": {"id": response_id}})
    for index, item in zip(indexes or range(len(items)), items):
        send({"type": "response.output_item.done", "output_index": index, "item": item})
    if terminal is not None:
        response = {"id": response_id, "model": MODEL, "end_turn": False,
                    "output": items if terminal_output is None else terminal_output}
        send({"type": terminal, "response": response})


@pytest.mark.parametrize("mutation", ["removed", "changed", "swapped", "summary", "different-turn"])
def test_ciphertext_echo_requires_the_same_attested_item(project_post, opacity_corpus, mutation):
    request, authority = project_post
    ledger = D1TurnContent(replay_reasoning=True)
    post = ledger.project(request, **authority)
    ledger.verify_post(post, dispatch=True, authenticated_tls=True)
    with pytest.raises(ProtocolError, match="not_approved"):
        ledger.verify_post(post, dispatch=True, authenticated_tls=True)
    stream = D1ResponseStream(post, MODEL)
    first, second, other = opacity_corpus
    load_response(stream, [first, second])
    stream.seal()
    echoes = [dict(first), dict(second)]
    if mutation == "removed":
        echoes[0].pop("encrypted_content")
    elif mutation == "changed":
        echoes[0]["encrypted_content"] += "x"
    elif mutation == "swapped":
        echoes.reverse()
    elif mutation == "summary":
        echoes[0]["summary"] = [{"type": "summary_text", "text": "Other summary"}]
    elif mutation == "different-turn":
        echoes[0] = other
    with pytest.raises(D1ProtocolError, match="reasoning_provenance") as denial:
        ledger.project({**request, "input": [*request["input"], *echoes]}, **authority)
    assert denial.value.facts()["direction"] == "post_out"
    assert "fixture-seal" not in repr(denial.value.facts())
    valid = ledger.project({**request, "input": [*request["input"], first, second]}, **authority)
    assert valid.replayed_reasoning_items == 2


@pytest.mark.parametrize(("fault", "reason"), [
    ("terminal-contents", "terminal_output"),
    ("out-of-order", "item_index"),
    ("legacy-id", "reasoning_identity_continuity"),
    ("private-content", "reasoning_private_continuity"),
    ("foreign-permit", "reasoning_provenance"),
    ("revoked", "response_ordinal"),
    ("failed", "provider_history"),
    ("missing-terminal", "missing_terminal"),
])
def test_ciphertext_requires_the_current_successful_response(project_post, opacity_corpus, fault, reason):
    request, authority = project_post
    ledger = D1TurnContent(replay_reasoning=True)
    post = ledger.project(request, **authority)
    ledger.verify_post(post, dispatch=True, authenticated_tls=True)
    first, second, other = opacity_corpus
    items, snapshot, indexes, terminal = [first, second], None, None, "response.completed"
    if fault == "terminal-contents":
        snapshot = [{**first, "encrypted_content": other["encrypted_content"]}, second]
    elif fault == "out-of-order":
        indexes = [1, 0]
    elif fault == "legacy-id":
        items[0] = {**first, "id": "fixture"}
    elif fault == "private-content":
        items[0] = {**first, "content": [{"type": "reasoning_text", "text": "fixture private"}]}
    elif fault == "foreign-permit":
        # Identical bytes and ordinal in a separate ledger are not authority.
        twin = D1TurnContent(replay_reasoning=True).project(request, **authority)
        assert twin.body == post.body and twin.ordinal == post.ordinal
        post = replace(twin, content=ledger)
    elif fault == "revoked":
        ledger.close()
    elif fault == "failed":
        terminal = "response.failed"
    elif fault == "missing-terminal":
        terminal = None
    stream = D1ResponseStream(post, MODEL)
    with pytest.raises(ProtocolError, match=reason):
        load_response(stream, items, terminal_output=snapshot, terminal=terminal, indexes=indexes)
        stream.require_terminal()
        stream.seal()
        ledger.project({**request, "input": [*request["input"], first, second]}, **authority)


def test_ciphertext_cannot_be_injected_on_first_post_or_moved_to_a_new_turn(project_post, opacity_corpus):
    request, authority = project_post
    ledger = D1TurnContent(replay_reasoning=True)
    first = opacity_corpus[0]
    forged = {**request, "input": [*request["input"], first]}
    with pytest.raises(ProtocolError, match="content_context"):
        ledger.project(forged, **authority)
    post = ledger.project(request, **authority)
    ledger.verify_post(post, dispatch=True, authenticated_tls=True)
    stream = D1ResponseStream(post, MODEL)
    load_response(stream, [first])
    stream.seal()
    other_turn = "00000000-0000-4000-8000-000000000003"
    forged["client_metadata"] = {**request["client_metadata"], "turn_id": other_turn, "root_turn_id": other_turn}
    with pytest.raises(ProtocolError, match="content_identity"):
        ledger.project(forged, **{**authority, "turn": other_turn})


def test_ciphertext_in_the_cumulative_history_is_unchangeable(project_post, opacity_corpus):
    request, authority = project_post
    first, _, third = opacity_corpus
    ledger = D1TurnContent(replay_reasoning=True)
    for item in (first, third):
        permit = ledger.project(request, **authority)
        ledger.verify_post(permit, dispatch=True, authenticated_tls=True)
        stream = D1ResponseStream(permit, MODEL)
        load_response(stream, [item])
        stream.seal()
        request = {**request, "input": [*request["input"], item]}
    initial, task, old, latest = request["input"]
    changed = {**old, "encrypted_content": old["encrypted_content"] + "x"}
    with pytest.raises(ProtocolError, match="changed_history"):
        ledger.project({**request, "input": [initial, task, changed, latest]}, **authority)
    permit = ledger.project(request, **authority)
    assert permit.replayed_reasoning_items == 2
    assert json.loads(permit.body)["input"][-2]["encrypted_content"] == first["encrypted_content"]


def test_post_review_redacts_ciphertext_before_qt_and_attests_exact_wire(pilot, opacity_corpus):
    item = opacity_corpus[0]
    body = encode(request_body(extra=(item,)))
    with ThreadPoolExecutor(1) as pool:
        pending = pool.submit(pilot.review, body, cancelled=lambda: False)
        proposal = pilot.reviews.get(timeout=2)
        try:
            preview = json.loads(proposal.text)["input"][-1]
            assert preview == {**item, "encrypted_content": "[sealed reasoning]"}
            assert proposal.redacted_reasoning == 1 and item["encrypted_content"] not in repr(proposal)
            assert proposal.digest == sha256(body).hexdigest()
        finally:
            proposal.resolve(True)
        assert pending.result(timeout=2) == sha256(body).hexdigest()


@pytest.fixture(scope="module")
def responses_tls_material(tmp_path_factory):
    directory = tmp_path_factory.mktemp("d1-responses-tls")
    openssl = Path(sys.prefix) / "Library" / "bin" / "openssl.exe" if sys.platform == "win32" else "openssl"
    create_tls_fixture(directory, openssl)
    return directory


@pytest.mark.parametrize("transport", ["plaintext", "untrusted", "wrong-name", "unverified", "revoked"])
def test_opted_in_relay_refuses_before_http_write(
    monkeypatch, project_post, responses_tls_material, opacity_corpus, transport,
):
    request, authority = project_post
    ledger = D1TurnContent(replay_reasoning=True)
    stop, written, reports = Event(), [], []
    if transport == "revoked":
        # Cancellation of a continuation that already has an attested envelope.
        first = ledger.project(request, **authority)
        ledger.verify_post(first, dispatch=True, authenticated_tls=True)
        stream = D1ResponseStream(first, MODEL)
        load_response(stream, opacity_corpus[:1])
        stream.seal()
        request = {**request, "input": [*request["input"], opacity_corpus[0]]}

    def origin(handler, body):
        written.append(body)
        handler.send_error(500)

    @contextmanager
    def scoped(thread, model):
        assert thread == authority["thread"] and model == MODEL
        if stop.is_set():
            raise ProtocolError("fixture_revoked")
        yield

    tls = None if transport == "plaintext" else server_context(responses_tls_material)
    with listener(origin, tls=tls) as upstream:
        def connection():
            if transport == "plaintext":
                return HTTPConnection("127.0.0.1", upstream)
            if transport == "revoked":
                connection = local_https("127.0.0.1", upstream, responses_tls_material)
                connect = connection.connect

                def connect_then_revoke():
                    connect()
                    stop.set()

                connection.connect = connect_then_revoke
                return connection
            return local_https("127.0.0.1", upstream, responses_tls_material,
                               peer="other.invalid" if transport == "wrong-name" else "api.openai.com",
                               trust=transport != "untrusted", verify=transport != "unverified")

        monkeypatch.setattr(relay, "_official_connection", connection)
        with relay.installed_responses_route(
            "fixture-bearer", departure=scoped, stop_signal=stop, require_d1_post=True,
            approve_body=lambda _thread, actor, _raw: ledger.project(actor, **authority),
            report=lambda check, **fields: reports.append((check, fields)),
        ) as (port, capability):
            if transport == "revoked":
                with pytest.raises(OSError):
                    post(port, capability, body=encode(request), **{"thread-id": authority["thread"]})
            else:
                assert post(port, capability, body=encode(request), **{"thread-id": authority["thread"]})[0] == 403
    assert not written
    finished, = [fields for check, fields in reports if check == "relay-finished"]
    assert finished["upstream_write_started"] is False
    if transport != "revoked":
        denied, = [fields for check, fields in reports if check == "d1-protocol-denied"]
        assert denied["rule"] == "siwc_d1_replay_transport"


@pytest.fixture
def worker_workspace(tmp_path, pilot, verified_auth, monkeypatch):
    from gui.pyxcybsim_workbench.services import project_code_boundary

    monkeypatch.setattr(project_code_boundary, "require_protected_actor", lambda _sid: None)
    monkeypatch.setattr(D1Provision, "pinned_inputs", lambda *_args, **_kwargs: nullcontext())
    runtime = InstalledSiwcRuntime(tmp_path / "codex.exe", None, lambda *_args, **_kwargs: None,
                                   tmp_path / "turn-reserved", network_broker=WindowsEgressBroker(),
                                   ordinary_pilot=pilot)
    grant = WorkspaceGrant(pilot.root, writable=True)
    state = tmp_path / "state"
    state.mkdir()
    actor = OfflineWindowsActor(
        SimpleNamespace(sid=pilot.actor_sid, profile=tmp_path / "actor"), state.resolve(),
        pilot.scope.excluded, pilot.scope, SimpleNamespace(sid=pilot.scientific_sid, profile=tmp_path / "scientist"),
    )
    workspace = SiwcFixtureWorkspace(verified_auth, ACCOUNT.registration, runtime, grant, offline_actor=actor)
    workspace.d1_effort = "low"
    lease = SimpleNamespace(expires_at=verified_auth.clock() + 600)
    valid = Event()
    valid.set()

    def current(_registration, **options):
        assert options == {"minimum_lifetime": 0, "allow_refresh": False}
        if not valid.is_set():
            raise SignInError("fixture_lease_expired")
        return lease

    @contextmanager
    def unchanged(_registration, candidate):
        if not valid.is_set() or candidate is not lease:
            raise SignInError("fixture_lease_expired")
        yield

    monkeypatch.setattr(verified_auth, "lease", current)
    monkeypatch.setattr(verified_auth, "unchanged_lease", unchanged)
    return workspace, valid


def test_scientific_entry_points_deny_before_consent_and_when_lease_is_inactive(worker_workspace):
    workspace, lease = worker_workspace
    runtime, actor = workspace._runtime, workspace._offline_actor
    with pytest.raises(ProtocolError, match="no_authority"):
        with workspace.open_scientific_session():
            pytest.fail("A local worker opened without project consent")
    with pytest.raises(ProtocolError, match="no_authority"):
        with runtime.open_d1_science(workspace._grant, home=actor.state_root, identity=actor.scientific_identity,
                                    project_scope=actor.project_scope, protected_state=actor.protected_state,
                                    stop_signal=Event()):
            pytest.fail("The runtime accepted a direct worker without the live authority")
    turn = _Session(workspace, None, None, None)
    assert turn._scientific_call("run", "thread", "turn")["success"] is False
    workspace.consent("fixture", True, model=MODEL)
    lease.clear()
    with pytest.raises(ProtocolError, match="no_authority"):
        with workspace.open_scientific_session():
            pytest.fail("A local worker opened with an inactive lease")


def test_d1_worker_authority_is_exclusive_and_rechecked_at_command(worker_workspace, monkeypatch):
    workspace, _ = worker_workspace
    entered, release, dispatched = Event(), Event(), []

    @contextmanager
    def open_isolated(_runtime, grant, *, authority, **_):
        with authority.checked():
            entered.set()
        assert release.wait(5)
        session = object.__new__(_D1PilotSession)
        session._restrict_d1_commands = True
        session._worker_authority = authority
        session._turn_id = session._mxc_profile = session._platform_os = None
        session.grant = grant
        session._request = lambda method, _params: dispatched.append(method)
        yield session

    monkeypatch.setattr(InstalledSiwcRuntime, "open_d1_science", open_isolated)
    workspace.consent("fixture", True, model=MODEL)
    source = workspace.ordinary_pilot.root / EXPERIMENT
    argv = [str(Path(sys.executable).resolve()), "-I", "-B", "-m",
            "gui.pyxcybsim_workbench.services.scientific_worker", "run", "0" * 32,
            str(source), dict(workspace.ordinary_pilot.inventory)[EXPERIMENT]]

    def run():
        with workspace.open_scientific_session() as session:
            session.command(argv)

    with ThreadPoolExecutor(1) as pool:
        active = pool.submit(run)
        try:
            assert entered.wait(5)
            with pytest.raises(ProtocolError, match="scientific_busy"):
                with workspace.open_scientific_session():
                    pytest.fail("Competing science work acquired the same lane")
            workspace.revoke()
        finally:
            release.set()
        with pytest.raises(ProtocolError, match="consent_expired"):
            active.result(timeout=5)
    assert not dispatched
    assert workspace._d1_worker is None


@pytest.mark.parametrize("loss", ["expiry", "credential-version"])
def test_d1_scientific_job_loses_lease_while_a_command_is_pending(worker_workspace, monkeypatch, loss):
    workspace, valid = worker_workspace
    written, terminated = Event(), Event()

    @contextmanager
    def open_isolated(_runtime, grant, *, authority, stop_signal, **_):
        session = object.__new__(_D1PilotSession)
        session._restrict_d1_commands = True
        session._worker_authority = authority
        session._turn_id = session._mxc_profile = session._platform_os = None
        session._thread_id, session._loopback_port = "fixture-worker-thread", None
        session.grant = grant
        session._request = lambda _method, _params: written.set()

        def response(*_args, **_):
            assert terminated.wait(5) and stop_signal.is_set()
            raise ProtocolError("fixture_job_terminated")

        session._rpc = SimpleNamespace(response=response)
        with _watch_job(stop_signal, authority.live, terminated.set):
            yield session

    monkeypatch.setattr(InstalledSiwcRuntime, "open_d1_science", open_isolated)
    workspace.consent("fixture", True, model=MODEL)
    pilot = workspace.ordinary_pilot
    argv = [str(Path(sys.executable).resolve()), "-I", "-B", "-m",
            "gui.pyxcybsim_workbench.services.scientific_worker", "run", "0" * 32,
            str(pilot.root / EXPERIMENT), dict(pilot.inventory)[EXPERIMENT]]

    def run():
        with workspace.open_scientific_session() as session:
            with pytest.raises(ProtocolError, match="turn_dispatch_mismatch"):
                session.start_turn(TASK, model=MODEL)
            session.command(argv)

    with ThreadPoolExecutor(1) as pool:
        future = pool.submit(run)
        assert written.wait(5)
        if loss == "expiry":
            monkeypatch.setattr(workspace._auth, "clock", lambda: float("inf"))
        else:
            valid.clear()
        with pytest.raises(ProtocolError, match="fixture_job_terminated"):
            future.result(timeout=5)
    assert terminated.is_set() and workspace._d1_worker is None


def test_d1_command_snapshots_arguments_before_authorizing_and_writing(tmp_path):
    session = object.__new__(_D1PilotSession)
    session._restrict_d1_commands = True
    session._turn_id = session._mxc_profile = session._platform_os = None
    session.grant = WorkspaceGrant(tmp_path, writable=True)
    original = ["fixture-binary", "authorized-argument"]
    frozen = tuple(original)
    session._request = lambda method, params: (method, params["command"])

    @contextmanager
    def authorization(argv):
        assert argv == frozen
        original[-1] = "modified-argument"
        yield

    def response(request, *_args, **_):
        assert request == ("command/exec", frozen)
        return {"exitCode": 0, "stdout": "", "stderr": ""}

    session._worker_authority = SimpleNamespace(command=authorization)
    session._rpc = SimpleNamespace(response=response)
    assert session.command(original).exit_code == 0


def test_d1_worker_rpc_can_open_only_one_job():
    content = D1TurnContent()
    call = {"type": "function_call", "name": "pyxcybsim_run", "arguments": "{}", "call_id": "fixture-run"}
    content.ordinal = 1
    seal(content, [call])
    assert content.tool_started("pyxcybsim_run", "fixture-run", {})
    permit = content.claim_worker("pyxcybsim_run", "fixture-run")
    content.open_worker("pyxcybsim_run", "fixture-run", permit)
    assert content.worker_current("pyxcybsim_run", "fixture-run", permit)
    with pytest.raises(ProtocolError, match="no_authority"):
        content.open_worker("pyxcybsim_run", "fixture-run", permit)
    content.tool_finished("fixture-run", "fixture-output")
    assert not content.worker_current("pyxcybsim_run", "fixture-run", permit)


@pytest.mark.parametrize("fault", ["mxc", "revoked", "expiring", "changed-argv", "wrong-effort", "other-thread",
                                  "replay-disabled", "review-enabled", "non-ephemeral", "stdio", None])
def test_turn_reserves_only_with_current_authority_after_runtime_verification(monkeypatch, fault):
    sequence = []
    pilot = SimpleNamespace(require_task=lambda _text: None, turn_requirements=D1TurnRequirements("low", True, False))
    pilot.require_turn_settings = lambda *args, **kwargs: D1Provision.require_turn_settings(pilot, *args, **kwargs)
    owner = SimpleNamespace(
        _runtime=SimpleNamespace(reserve_turn=lambda: sequence.append("reserve"), report=lambda *_args, **_kwargs: None),
        _auth=SimpleNamespace(clock=lambda: 0), ordinary_pilot=pilot,
        installed_pilot=True, connection=None,
    )
    session = _Session(owner, None, None, None)
    consent = SimpleNamespace(replay_reasoning=fault != "replay-disabled", review_posts=fault == "review-enabled")
    session.request = SimpleNamespace(text=TASK, model=MODEL, consent=consent)
    session.thread_id = "fixture-thread"
    session.effort = "medium" if fault == "wrong-effort" else "low"
    session.ephemeral = fault != "non-ephemeral"
    session.lease = SimpleNamespace(expires_at=230 if fault == "expiring" else 1000)

    @contextmanager
    def departure(_thread, _model):
        sequence.append("authority")
        if fault == "revoked":
            raise ProtocolError("fixture_revoked")
        yield

    def start(text, *, dispatch, model, effort, **_):
        sequence.append("mxc")
        if fault == "mxc":
            raise ProtocolError("fixture_mxc")
        thread = "other-thread" if fault == "other-thread" else session.thread_id
        with dispatch(thread, "other fixture task" if fault == "changed-argv" else text,
                      model, effort, session.ephemeral):
            sequence.append("write")
            if fault == "stdio":
                raise OSError("fixture_stdio")
        return "fixture-turn"

    session.session = SimpleNamespace(start_turn=start)
    monkeypatch.setattr(session, "_provider_departure", departure)
    if fault is None:
        assert session.start_turn(session.request) == "fixture-turn"
    else:
        with pytest.raises((ProtocolError, OSError)):
            session.start_turn(session.request)
    expected = {
        "mxc": ["mxc"], "revoked": ["mxc", "authority"], "expiring": ["mxc", "authority"],
        **dict.fromkeys(("changed-argv", "wrong-effort", "other-thread", "replay-disabled", "review-enabled", "non-ephemeral"),
                        ["mxc", "authority"]),
        "stdio": ["mxc", "authority", "reserve", "write"], None: ["mxc", "authority", "reserve", "write"],
    }
    assert sequence == expected[fault]


@pytest.mark.parametrize("settings", [None, {"effort": "low"}, {"effort": "low", "replay_reasoning": 1,
                                                                  "review_posts": False}])
def test_d1_authority_rejects_missing_or_untyped_campaign_settings(settings):
    with pytest.raises(ValueError, match="siwc_d1_authority_invalid"):
        D1TurnRequirements.from_authority(settings)


def test_d1_copies_campaign_settings_into_the_account_bound_admission(tmp_path, verified_auth):
    expected = D1TurnRequirements.from_authority({"effort": "low", "replay_reasoning": True, "review_posts": False})
    provision = replace(provisioned(tmp_path), turn_requirements=expected)
    assert D1Admission.bind(provision, verified_auth, ACCOUNT).turn_requirements is expected
