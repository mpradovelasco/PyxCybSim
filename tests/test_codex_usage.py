from unittest.mock import Mock

import pytest

from core.llm._codex_frames import ResponseError
from core.llm.codex_usage import AccountUsage, UsageAccountDisplay, UsageSubscription


pytestmark = pytest.mark.sandbox


def snapshot():
    return {
        "accountId": "fixture-account",
        "ordinaryUsageAllowed": False,
        "rateLimitResetCredits": {"availableCount": 2, "credits": [
            {"id": "private-credit-id", "title": "Fixture credit", "expiresAt": 1_800_000_000},
        ]},
        "rateLimits": {"limitId": "codex", "primary": {"usedPercent": 30}},
        "rateLimitsByLimitId": {
            "codex": {"limitName": "Codex", "primary": {"usedPercent": 30, "windowDurationMins": 300,
                                                       "resetsAt": 1_800_000_100},
                      "secondary": {"usedPercent": 80}, "spendControlReached": False,
                      "credits": {"hasCredits": True, "unlimited": False, "balance": "12.50"}},
            "special": {"normalModelSlug": "fixture-model", "primary": {"usedPercent": 1},
                        "individualLimit": {"limit": "100", "used": "9", "remainingPercent": 91}},
        },
    }


def test_projects_independent_windows_and_backend_credits_without_account_identifiers():
    state = AccountUsage.from_read(snapshot(), now=100)
    first, second = state.buckets
    assert (first.limit_id, first.primary.remaining, first.secondary.remaining) == ("codex", 70, 20)
    assert first.primary.minutes == 300 and first.primary.resets_at == 1_800_000_100
    assert first.credits.balance == "12.50" and first.spend_reached is False
    assert (second.model, second.primary.remaining, second.spend.remaining) == ("fixture-model", 99, 91)
    assert state.reset_credits == 2 and state.ordinary_allowed is False
    assert state.reset_credit_details == (("Fixture credit", 1_800_000_000),)
    assert "fixture-account" not in repr(state) and "private-credit-id" not in repr(state)


@pytest.mark.parametrize("value", (None, True, -2, 101, "22"))
def test_unavailable_window_has_neither_artificial_full_nor_zero_usage(value):
    state = AccountUsage.from_read({"rateLimits": {"primary": {"usedPercent": value}}}, now=0)
    assert state.buckets[0].primary is None
    assert state.buckets[0].secondary is None


def test_sparse_notification_preserves_other_limits_and_nullable_metadata():
    state = AccountUsage.from_read(snapshot(), now=100)
    updated = state.updated({"rateLimits": {"limitId": "codex", "primary": {"usedPercent": 35},
                                            "credits": None, "spendControlReached": None}}, now=200)
    first, other = updated.buckets
    assert first.primary.remaining == 65 and first.primary.minutes == 300
    assert first.primary.resets_at == 1_800_000_100 and first.credits.balance == "12.50"
    assert first.secondary == state.buckets[0].secondary
    assert first.spend_reached is False and other == state.buckets[1]
    assert updated.reset_credits == 2
    assert updated.updated({"rateLimits": {"primary": {"usedPercent": 0}}}, now=250) is None
    assert updated.updated({"rateLimits": {"limitId": "new", "primary": {"usedPercent": 0}}}) is None
    assert updated.updated({"rateLimits": {"limitId": "codex", "credits": None}}) is None


def test_query_periodic_notification_and_manual_refresh_share_one_request():
    now = 0
    rpc, request, publish = Mock(), Mock(side_effect=(11, 12, 13, 14)), Mock()
    usage = UsageSubscription(rpc, request, publish, clock=lambda: now)
    rpc.response_ready.return_value = False
    usage.tick()
    request.assert_not_called()
    usage.select(("fixture", ("fixture-account", "origin", "routing")))
    usage.tick()
    usage.tick()
    assert request.call_count == 1
    request.assert_called_with("account/rateLimits/read", {"excludeResetCreditDetails": True})
    usage.notice({"rateLimits": {"limitId": "codex", "primary": {"usedPercent": 39}}})
    assert not usage.observation.buckets  # Wait for the full snapshot.
    rpc.response_ready.return_value = True
    rpc.response.return_value = snapshot()
    usage.tick()
    assert usage.observation.buckets[0].primary.remaining == 61
    usage.notice({"rateLimits": {"limitId": "codex", "primary": {"usedPercent": 42}}})
    assert usage.observation.buckets[0].primary.remaining == 58
    usage.refresh(details=True)
    now = 29
    usage.tick()
    assert request.call_count == 1
    now = 30
    usage.tick()
    request.assert_called_with("account/rateLimits/read", {"excludeResetCreditDetails": False})
    assert request.call_count == 2
    usage.notice({"rateLimits": {"limitId": "codex", "primary": {"usedPercent": 58}}})
    rpc.response.return_value = snapshot()  # A read sent before the notice.
    usage.tick()
    assert usage.observation.buckets[0].primary.remaining == 42
    now = 209
    usage.tick()
    assert request.call_count == 2
    now = 210
    usage.tick()
    request.assert_called_with("account/rateLimits/read", {"excludeResetCreditDetails": True})
    rpc.response.side_effect = ResponseError(-32000)
    usage.tick()
    assert usage.observation.stale and usage.observation.buckets[0].primary.remaining == 42
    assert {call.args[0] for call in request.call_args_list} == {"account/rateLimits/read"}


def test_usage_absent_account_publishes_empty_and_background_read_preserves_reset_details():
    now = 0
    rpc, request, publish = Mock(), Mock(side_effect=(11, 12)), Mock()
    usage = UsageSubscription(rpc, request, publish, clock=lambda: now)
    usage.select(None)
    publish.assert_called_once_with(AccountUsage())
    usage.select(("fixture", ("fixture-account", "origin", "routing")))
    usage.refresh(details=True)
    usage.tick()
    rpc.response_ready.return_value = True
    rpc.response.return_value = snapshot()
    usage.tick()
    timestamp = usage.observation.reset_credit_details_at
    assert timestamp is not None
    now = 180
    usage.tick()
    no_details = snapshot()
    no_details["rateLimitResetCredits"]["credits"] = None
    rpc.response.return_value = no_details
    usage.tick()
    assert usage.observation.reset_credit_details_at == timestamp
    assert usage.observation.reset_credit_details == (("Fixture credit", 1_800_000_000),)


def test_account_change_abandons_old_request_and_rejects_mismatched_account():
    now = 0
    rpc, request, publish = Mock(), Mock(side_effect=(11, 12)), Mock()
    usage = UsageSubscription(rpc, request, publish, clock=lambda: now)
    first = UsageAccountDisplay.from_verified_account("alpha@example.invalid", {"planType": "plus"})
    usage.select(("first", ("fixture-account", "", "")), account=first)
    assert usage.observation.account == UsageAccountDisplay("a•••", "Plus")
    usage.tick()
    usage.account_changed()
    rpc.abandon_response.assert_called_once_with(11)
    usage.notice({"rateLimits": {"limitId": "codex", "primary": {"usedPercent": 1}}})
    assert not usage.observation.buckets and usage.needs_account and usage.observation.account is None
    second = UsageAccountDisplay.from_verified_account("beta@example.invalid", {"planType": "unknown"})
    usage.select(("second", ("different", "", "")), account=second)
    now = 30
    usage.tick()
    rpc.response_ready.return_value = True
    rpc.response.return_value = snapshot()
    usage.tick()
    assert not usage.observation.buckets
    assert usage.observation.account == UsageAccountDisplay("b•••")
    assert "example.invalid" not in repr(usage.observation)


def test_known_plan_refresh_preserves_same_account_bucket_and_read_cadence():
    rpc, request, publish = Mock(), Mock(return_value=11), Mock()
    usage = UsageSubscription(rpc, request, publish, clock=lambda: 0)
    identity = ("alpha@example.invalid", ("fixture-account", "", ""))
    usage.select(identity, account=UsageAccountDisplay("a•••"))
    usage.tick()
    rpc.response_ready.return_value = True
    rpc.response.return_value = snapshot()
    usage.tick()
    usage.select(identity, account=UsageAccountDisplay("a•••", "Plus"))
    usage.tick()
    assert usage.observation.buckets[0].primary.remaining == 70
    assert usage.observation.account.plan == "Plus"
    request.assert_called_once()


def test_usage_button_can_refresh_and_render_old_data_without_consumption_guess():
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication, QPushButton
    from gui.pyxcybsim_workbench.widgets.codex_usage import CodexUsageButton

    app = QApplication.instance() or QApplication([])
    refresh = Mock()
    button = CodexUsageButton(None, refresh)
    assert "Unavailable" in button.text()
    button.click()
    assert button.dialog.isVisible() and refresh.call_count == 1
    next(p for p in button.dialog.findChildren(QPushButton) if p.text() == "Refresh usage").click()
    assert refresh.call_count == 2
    button.show_usage(AccountUsage.from_read(snapshot(), now=100))
    assert "2 limits" in button.text()
    assert "70% remaining" in button.details.toPlainText()
    button.mark_previous()
    assert "Previous" in button.text()
    button.dialog.close()
    app.processEvents()
