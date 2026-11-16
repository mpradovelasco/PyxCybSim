from decimal import Decimal
from pathlib import Path
import json
from runpy import run_path

import pytest


pytestmark = pytest.mark.sandbox
module = run_path(str(Path(__file__).parents[1] / "packaging/provider_qualification_budget.py"))
Budget = module["QualificationBudget"]
BudgetError = module["BudgetError"]
API = module["API"]
BODY = json.dumps({"model": "gpt-6-luna", "input": "Synthetic ORION 42",
                   "max_output_tokens": 192, "store": False}).encode()


def reserve(budget):
    return budget.reserve(API + "/responses", BODY, product="fixture", purpose="generation")


def test_requests_remain_counted_after_transport_error_and_reopen(tmp_path):
    path = tmp_path / "budget.json"
    budget = Budget(path, max_requests=1)
    item = reserve(budget)
    budget.complete(item, error="SyntheticTransportError")
    with pytest.raises(BudgetError, match="request_budget_exhausted"):
        reserve(Budget(path, max_requests=1))
    assert len(json.loads(path.read_bytes())["requests"]) == 1


def test_cost_limit_rejects_before_creating_reservation(tmp_path):
    budget = Budget(tmp_path / "budget.json", limit_usd=Decimal("0.000001"))
    with pytest.raises(BudgetError, match="cost_budget_exhausted"):
        reserve(budget)
    assert not budget.path.exists()


def test_new_process_cannot_raise_existing_campaign_limits(tmp_path):
    path = tmp_path / "budget.json"
    reserve(Budget(path, max_requests=1))
    with pytest.raises(BudgetError, match="campaign_limits_changed"):
        reserve(Budget(path, max_requests=2))
    with pytest.raises(BudgetError, match="authorization_limit_invalid"):
        Budget(tmp_path / "other.json", limit_usd="0.26")


def test_unknown_route_or_unbounded_generation_never_creates_ledger(tmp_path):
    budget = Budget(tmp_path / "budget.json")
    with pytest.raises(BudgetError, match="route_not_authorized"):
        budget.reserve(API + "/other", BODY, product="fixture", purpose="generation")
    body = json.dumps({"model": "gpt-6-luna", "max_output_tokens": 513, "store": False}).encode()
    with pytest.raises(BudgetError, match="generation_not_bounded"):
        budget.reserve(API + "/responses", body, product="fixture", purpose="generation")
    assert not budget.path.exists()


def test_concurrent_lock_fails_closed_without_creating_reservation(tmp_path):
    budget = Budget(tmp_path / "budget.json")
    with module["locked"](budget.lock):
        with pytest.raises(OSError):
            reserve(budget)
    assert not budget.path.exists()
    reserve(budget)
    assert len(json.loads(budget.path.read_bytes())["requests"]) == 1


def test_usage_estimate_is_separate_from_conservative_reserved_cost(tmp_path):
    budget = Budget(tmp_path / "budget.json")
    reservation = reserve(budget)
    before = json.loads(budget.path.read_bytes())["requests"][0]["maximum_nano_usd"]
    budget.complete(reservation, status_code=200, tier="default", usage={
        "input_tokens": 100, "output_tokens": 10, "input_tokens_details": {"cached_tokens": 20},
    })
    row = json.loads(budget.path.read_bytes())["requests"][0]
    assert row["usage_price_estimate_nano_usd"] == 13200
    assert row["maximum_nano_usd"] == before
    assert row["usage_price_estimate_nano_usd"] < before
    with pytest.raises(BudgetError, match="already_closed"):
        budget.complete(reservation, status_code=200)
