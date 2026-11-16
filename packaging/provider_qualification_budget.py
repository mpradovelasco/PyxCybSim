"""Persistent, fail-closed budget for explicitly authorized product qualification."""
from __future__ import annotations

from contextlib import contextmanager
from decimal import Decimal, ROUND_CEILING
import json
import os
from pathlib import Path
from uuid import uuid4


MAX_REQUESTS = 12
MAX_USD = Decimal("0.25")
NANO_USD = Decimal(1_000_000_000)
API = "https://api.openai.com/v1"
# Conservative ceilings above published Standard/Fast and regional/cache rates.
# Official pricing was reviewed on 2026-11-16. No tools or paid add-ons are used.
RATES = {
    "gpt-6-luna": (Decimal("0.60"), Decimal("1.20")),
    "text-embedding-3-small": (Decimal("0.05"), Decimal("0")),
}
STANDARD_RATES = {
    "gpt-6-luna": (Decimal("0.10"), Decimal("0.01"), Decimal("0.50")),
    "text-embedding-3-small": (Decimal("0.02"), Decimal("0.02"), Decimal("0")),
}


class BudgetError(ValueError):
    """A fixed diagnostic raised before an unapproved transport attempt."""


@contextmanager
def locked(path):
    with path.open("a+b") as handle:
        if handle.tell() == 0:
            handle.write(b"0")
            handle.flush()
        handle.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            yield
        finally:
            handle.seek(0)
            if os.name == "nt":
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(handle, fcntl.LOCK_UN)


def amount(value):
    return int((value * NANO_USD).to_integral_value(rounding=ROUND_CEILING))


def observed_estimate(model, usage, tier):
    if not isinstance(usage, dict):
        return None
    incoming = usage.get("input_tokens", usage.get("prompt_tokens"))
    outgoing = usage.get("output_tokens", 0)
    details = usage.get("input_tokens_details") or {}
    cached = details.get("cached_tokens", 0)
    if any(type(value) is not int or value < 0 for value in (incoming, outgoing, cached)) or cached > incoming:
        return None
    factor = {"default": Decimal(1), "standard": Decimal(1), "flex": Decimal("0.5"),
              "priority": Decimal(2), "fast": Decimal(2)}.get(tier)
    if model == "text-embedding-3-small":
        factor = Decimal(1)
    if factor is None:
        return None
    ordinary, cached_rate, output_rate = STANDARD_RATES[model]
    return amount(((incoming - cached) * ordinary + cached * cached_rate +
                   outgoing * output_rate) * factor / 1_000_000)


class QualificationBudget:
    def __init__(self, path, *, limit_usd=MAX_USD, max_requests=MAX_REQUESTS):
        self.path = Path(path)
        self.limit = Decimal(str(limit_usd))
        self.count_limit = max_requests
        if not 0 < self.limit <= MAX_USD or type(max_requests) is not int or not 0 < max_requests <= MAX_REQUESTS:
            raise BudgetError("authorization_limit_invalid")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = self.path.with_suffix(self.path.suffix + ".lock")

    def read(self):
        if self.path.exists():
            ledger = json.loads(self.path.read_bytes())
        else:
            ledger = {
                "authorization": "L7-R4 section 7.2",
                "maximum_requests": self.count_limit,
                "maximum_nano_usd": amount(self.limit),
                "billing_status": "Provider invoice unavailable. Costs are estimates.",
                "requests": [],
            }
        if (ledger["maximum_requests"] != self.count_limit
                or ledger["maximum_nano_usd"] != amount(self.limit)):
            raise BudgetError("campaign_limits_changed")
        rows = ledger["requests"]
        if (not isinstance(rows, list) or len(rows) > self.count_limit
                or any(type(row["maximum_nano_usd"]) is not int or row["maximum_nano_usd"] < 0 for row in rows)
                or sum(row["maximum_nano_usd"] for row in rows) > amount(self.limit)):
            raise BudgetError("campaign_ledger_invalid")
        return ledger

    def save(self, ledger):
        temporary = self.path.with_name(self.path.name + "." + uuid4().hex + ".tmp")
        try:
            with temporary.open("x", encoding="utf-8", newline="\n") as output:
                json.dump(ledger, output, indent=2, sort_keys=True)
                output.write("\n")
                output.flush()
                os.fsync(output.fileno())
            os.replace(temporary, self.path)
        finally:
            temporary.unlink(missing_ok=True)

    def reserve(self, endpoint, body, *, product, purpose):
        if len(body) > 16_000:
            raise BudgetError("qualification_payload_limit")
        data = json.loads(body)
        model = data.get("model")
        if model not in RATES or endpoint not in {API + "/responses", API + "/embeddings"}:
            raise BudgetError("qualification_route_not_authorized")
        generation = endpoint.endswith("/responses")
        output_tokens = data.get("max_output_tokens", 0)
        if generation:
            if (model != "gpt-6-luna" or type(output_tokens) is not int or not 0 < output_tokens <= 512
                    or data.get("store") is not False or data.get("tools") or data.get("stream")):
                raise BudgetError("qualification_generation_not_bounded")
        elif model != "text-embedding-3-small" or not isinstance(data.get("input"), list):
            raise BudgetError("qualification_embedding_not_bounded")
        input_bound = len(body) + 4096
        input_rate, output_rate = RATES[model]
        maximum = amount((input_bound * input_rate + output_tokens * output_rate) / 1_000_000)
        from hashlib import sha256
        with locked(self.lock):
            ledger = self.read()
            rows = ledger["requests"]
            if len(rows) >= self.count_limit:
                raise BudgetError("qualification_request_budget_exhausted")
            if sum(row["maximum_nano_usd"] for row in rows) + maximum > amount(self.limit):
                raise BudgetError("qualification_cost_budget_exhausted")
            record = {
                "id": uuid4().hex, "number": len(rows) + 1, "product": product,
                "purpose": purpose, "endpoint": endpoint, "model": model,
                "payload_class": "Synthetic ORION plus reviewed installed prompt resources",
                "payload_bytes": len(body), "payload_sha256": sha256(body).hexdigest(),
                "input_token_bound": input_bound, "output_token_bound": output_tokens,
                "maximum_nano_usd": maximum, "state": "reserved_before_network",
                "requested_tier": data.get("service_tier", "provider_default"),
            }
            rows.append(record)
            self.save(ledger)
        return record["id"]

    def complete(self, reservation, *, status_code=None, usage=None, tier=None, error=None):
        # Reservations stay charged at their conservative ceiling, even after an
        # error or process interruption. Neither retries nor new processes reset it.
        with locked(self.lock):
            ledger = self.read()
            matches = [row for row in ledger["requests"] if row["id"] == reservation]
            if len(matches) != 1:
                raise BudgetError("qualification_reservation_missing")
            row = matches[0]
            if row["state"] != "reserved_before_network":
                raise BudgetError("qualification_reservation_already_closed")
            row.update(state="response_observed" if status_code is not None else "transport_error",
                       http_status=status_code, usage=usage, processing_tier=tier,
                       error=error, usage_price_estimate_nano_usd=observed_estimate(row["model"], usage, tier),
                       pricing_date="2026-11-16",
                       pricing_source="https://developers.openai.com/api/docs/pricing",
                       estimate_scope="Published token rates; invoice and unreported fees unavailable")
            self.save(ledger)
