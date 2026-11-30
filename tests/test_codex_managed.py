from contextlib import contextmanager, nullcontext
from threading import Event
from unittest.mock import Mock

import pytest

from core.llm._codex_frames import Notice, ProtocolError
from core.llm.codex_agent import WorkspaceGrant
from core.llm.codex_managed import ManagedCodexSession, ThreadIdentityStore, _RehearsalSession


pytestmark = pytest.mark.sandbox
THREAD = "00000000-0000-4000-8000-000000000001"
LOGIN = "fixture-flow"
EMPTY = {"account": None, "requiresOpenaiAuth": True}


def account(email="fixture@example.invalid", workspace="fixture-scope", origin="https://example.invalid"):
    return {"account": {"type": "chatgpt", "email": email, "workspaceName": "visible name"},
            "workspaceRouting": {"chatgptAccountId": workspace, "backendOrigin": origin,
                                 "accountRoutingOverride": "NO_CONSTRAINT"},
            "requiresOpenaiAuth": True}


def managed(root, state, *, scope="scope", session_type=ManagedCodexSession):
    session = session_type.__new__(session_type)
    session.grant = WorkspaceGrant(root, writable=True)
    session._rpc = Mock()
    session._native_policy = ("workspace-write", "on-request")
    session._native_tools = session._mxc_profile = None
    session._siwc_fixture = False
    session._thread_id = session._turn_id = None
    session._account_identity = session._attached_identity = session._operation_identity = None
    session._threads = {}
    session._scope = scope
    session._identity_store = ThreadIdentityStore(root)
    session._verify_native_config = Mock()

    def handle(method, params, _timeout):
        if method == "account/read":
            assert params == {"refreshToken": False}
            return state["account"]
        if method == "thread/read":
            assert params["includeTurns"] is False
            return thread_result(root)
        if method == "account/logout":
            state["account"] = EMPTY
            return {}
        if method == "account/login/cancel":
            assert params == {"loginId": LOGIN}
            return {"status": "canceled"}
        raise AssertionError(method)

    session._call = Mock(side_effect=handle)
    session._rpc.response.return_value = thread_result(root)
    return session


def thread_result(root):
    return {"cwd": str(root), "model": "fixture", "modelProvider": "openai",
            "approvalPolicy": "on-request", "approvalsReviewer": "user",
            "activePermissionProfile": {"id": "pyxcybsim-managed"},
            "sandbox": {"type": "workspaceWrite", "networkAccess": False},
            "thread": {"id": THREAD, "modelProvider": "openai", "cwd": str(root),
                       "ephemeral": False, "status": {"type": "idle"}}}


def test_matched_identity_reopens_after_connection_is_recreated(tmp_path):
    state = {"account": account()}
    first = managed(tmp_path, state)
    assert first.start_thread(ephemeral=False) == THREAD
    assert b"fixture" not in (tmp_path / THREAD).read_bytes()
    second = managed(tmp_path, state)
    assert second.open_retained_thread(THREAD, dispatch=nullcontext) == THREAD
    assert "fixture@example.invalid" not in repr(second.native_account())
    state["account"] = account(workspace="other")
    with pytest.raises(ProtocolError, match="account_changed"):
        second.start_turn("local fixture must not dispatch")
    assert not any(call.args[0] == "turn/start" for call in second._rpc.request.call_args_list)


@pytest.mark.parametrize("wire_plan, displayed", [("plus", "Plus"), ("unknown", None), ("<private>", None)])
def test_existing_account_read_publishes_only_masked_display(tmp_path, wire_plan, displayed):
    raw = account(email="synthetic-private@example.invalid")
    raw["account"]["planType"] = wire_plan
    session = managed(tmp_path, {"account": raw})
    publish = Mock()
    session.enable_usage(publish)
    result = session.native_account()
    assert result.managed_available
    assert result.display.alias == "s•••" and result.display.plan == displayed
    assert session.usage.observation.account is result.display
    assert "synthetic-private" not in repr(result) and "visible name" not in repr(publish.call_args)


@pytest.mark.parametrize(("change", "scope"), [
    (account("other@example.invalid"), "scope"),
    (account(workspace="other"), "scope"),
    (account(origin="https://other.invalid"), "scope"),
    (account(), "different policy or workspace"),
    (account(workspace=None), "scope"),
    (EMPTY, "scope"),
])
def test_unverified_scope_blocks_retained_thread_before_any_thread_rpc(tmp_path, change, scope):
    managed(tmp_path, {"account": account()}).start_thread(ephemeral=False)
    session = managed(tmp_path, {"account": change}, scope=scope)
    with pytest.raises(ProtocolError):
        session.open_retained_thread(THREAD)
    assert all(call.args[0] == "account/read" for call in session._call.call_args_list)
    session._rpc.request.assert_not_called()


@pytest.mark.parametrize("outcome", ["available", "cancelled", "failed"])
def test_chatgpt_login_is_explicit_and_correlated(tmp_path, outcome):
    state = {"account": EMPTY}
    session = managed(tmp_path, state)
    cancelled = Event()
    url = "https://auth.openai.com/fixture?state=local-fixture"
    session._rpc.response.return_value = {"type": "chatgpt", "loginId": LOGIN, "authUrl": url}
    session._rpc.event.side_effect = [
        Notice("account/updated", {"authMode": "chatgpt"}),
        Notice("account/login/completed", {"loginId": "another", "success": True}),
        Notice("account/login/completed", {"loginId": LOGIN, "success": outcome == "available"}),
    ]
    assert not session.native_account().available
    session._rpc.request.assert_not_called()
    opened = []

    def browser(observed):
        opened.append(observed)
        if outcome == "cancelled":
            cancelled.set()
        elif outcome == "available":
            state["account"] = account()

    assert session.sign_in(browser, cancelled) == outcome
    assert opened == [url]
    assert session._rpc.request.call_args.args == ("account/login/start", {"type": "chatgpt"})
    if outcome == "cancelled":
        assert session._call.call_args.args[:2] == ("account/login/cancel", {"loginId": LOGIN})
    elif outcome == "available":
        session.sign_out()
        assert not session.native_account().available


def test_rehearsal_blocks_methods_at_rpc_boundary(tmp_path):
    session = managed(tmp_path, {"account": EMPTY}, session_type=_RehearsalSession)
    assert not session.native_account().available
    for method, params in (
        ("account/login/start", {"type": "chatgpt"}), ("account/login/cancel", {"loginId": LOGIN}),
        ("account/logout", {}), ("account/read", {"refreshToken": True}), ("turn/start", {}),
        ("thread/start", {}), ("model/list", {}), ("account/rateLimits/read", {}),
    ):
        with pytest.raises(ProtocolError, match="rehearsal_no_dispatch"):
            session._request(method, params)
    session._rpc.request.assert_not_called()


def test_usage_while_turn_active_and_account_change_recovers_only_at_idle(tmp_path):
    state = {"account": account()}
    session = managed(tmp_path, state)
    publish = Mock()
    usage = session.enable_usage(publish)
    session.native_account()
    session._thread_id, session._turn_id = THREAD, "active-turn"
    session._rpc.request.return_value = 17
    session._rpc.response_ready.return_value = True
    session._rpc.response.return_value = {
        "accountId": "fixture-scope", "rateLimits": {"limitId": "codex", "primary": {"usedPercent": 25}},
    }
    usage.tick()
    usage.tick()
    updated = Notice("account/rateLimits/updated",
                     {"rateLimits": {"limitId": "codex", "primary": {"usedPercent": 27}}})
    assert session._consume_notice(updated)
    assert usage.observation.buckets[0].primary.remaining == 73
    assert not session._consume_notice(Notice("account/updated", {"authMode": "chatgpt"}))
    assert usage.needs_account and not usage.observation.buckets
    usage.tick()
    session._rpc.request.assert_called_once_with("account/rateLimits/read", {"excludeResetCreditDetails": True})
    session._turn_id = None
    state["account"] = EMPTY
    session.poll_account_notifications()
    assert not usage.needs_account and usage.identity is None and not usage.observation.buckets
    assert {call.args[0] for call in session._call.call_args_list} == {"account/read"}


def test_identity_receipt_cannot_be_reused_for_another_thread(tmp_path):
    other = "00000000-0000-4000-8000-000000000002"
    store = ThreadIdentityStore(tmp_path)
    store.remember(THREAD, b"same account")
    (tmp_path / other).write_bytes((tmp_path / THREAD).read_bytes())
    with pytest.raises(ProtocolError, match="retained_identity_mismatch"):
        store.require(other, b"same account")


def test_completed_callback_racing_cancel_reports_fresh_account_status(tmp_path):
    state = {"account": EMPTY}
    session = managed(tmp_path, state)
    handle = session._call.side_effect

    def rpc(method, params, timeout):
        if method == "account/login/cancel":
            assert params == {"loginId": LOGIN}
            return {"status": "notFound"}
        return handle(method, params, timeout)

    session._call.side_effect = rpc
    session._rpc.response.return_value = {
        "type": "chatgpt", "loginId": LOGIN, "authUrl": "https://auth.openai.com/fixture",
    }
    cancellation = Event()

    def browser(_):
        state["account"] = account()
        cancellation.set()

    assert session.sign_in(browser, cancellation) == "available"
    assert session._call.call_args.args[:2] == ("account/read", {"refreshToken": False})


def test_managed_selection_is_explicit_and_routes_are_exclusive(tmp_path, monkeypatch):
    from gui.pyxcybsim_workbench import app

    compose = Mock(return_value=object())
    run = Mock(return_value=0)
    monkeypatch.setattr(app, "_managed_binding", compose)
    monkeypatch.setattr(app, "run", run)
    assert app.main([]) == 0
    compose.assert_not_called()
    assert run.call_args.kwargs["workspace_agent_binding"] is None
    assert app.main(["--project-root", str(tmp_path), "--codex-managed"]) == 0
    assert not compose.call_args.kwargs["rehearsal"]
    assert app.main(["--project-root", str(tmp_path), "--codex-managed-rehearsal"]) == 0
    assert compose.call_args.kwargs["rehearsal"]
    compose.reset_mock()
    assert app.main(["--project-root", str(tmp_path), "--codex-managed", "--codex-local-port", "4000"]) == 2
    assert app.main(["--codex-managed", "--codex-siwc-preflight", "D2"]) == 2
    compose.assert_not_called()


def test_account_result_marks_worker_closing_before_native_job_cleanup(tmp_path):
    from gui.pyxcybsim_workbench.widgets.assistant_workspace_agent import (
        WorkspaceAgentBinding, _SIGN_IN_NATIVE, _Worker,
    )

    release = Event()
    session = Mock()
    session.sign_in.side_effect = ProtocolError("codex_rehearsal_no_dispatch")

    @contextmanager
    def connection(*_):
        yield session
        assert release.wait(5)

    binding = WorkspaceAgentBinding(WorkspaceGrant(tmp_path), (), connection, native_managed=True,
                                    native_rehearsal=True)
    worker = _Worker(binding)
    try:
        worker.requests.put_nowait(_SIGN_IN_NATIVE)
        assert worker.native_account_result.get(timeout=5) == "blocked by Rehearsal"
        assert worker.closing.is_set() and not worker.closed.is_set()
    finally:
        release.set()
        worker.close()
        assert worker.closed.wait(5)
