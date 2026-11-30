"""Projection of Codex 0.167.1 account/rateLimits telemetry."""

from dataclasses import dataclass, replace
from time import monotonic, time

from ._codex_frames import ProtocolError


USAGE_METHOD = "account/rateLimits/read"
USAGE_NOTICE = "account/rateLimits/updated"


def _object(value):
    return value if isinstance(value, dict) else {}


def _text(value):
    if isinstance(value, str) and value and len(value) <= 160 and value.isprintable():
        return value
    return None


def _int(value, maximum):
    return value if type(value) is int and 0 <= value <= maximum else None


def _bool(value):
    return value if type(value) is bool else None


def _timestamp(value):
    return _int(value, 253402300799)


@dataclass(frozen=True)
class UsageWindow:
    remaining: int
    minutes: int | None = None
    resets_at: int | None = None


def _window(raw):
    raw = _object(raw)
    used = _int(raw.get("usedPercent"), 100)
    if used is None:
        return None
    return UsageWindow(100 - used, _int(raw.get("windowDurationMins"), 10**8) or None,
                       _timestamp(raw.get("resetsAt")))


@dataclass(frozen=True)
class UsageCredits:
    available: bool
    unlimited: bool
    balance: str | None


def _credits(raw):
    raw = _object(raw)
    available, unlimited = _bool(raw.get("hasCredits")), _bool(raw.get("unlimited"))
    if available is None or unlimited is None:
        return None
    return UsageCredits(available, unlimited, _text(raw.get("balance")))


@dataclass(frozen=True)
class UsageSpend:
    remaining: int | None
    resets_at: int | None
    used: str | None
    limit: str | None


def _spend(raw):
    raw = _object(raw)
    if not raw:
        return None
    values = (_int(raw.get("remainingPercent"), 100), _timestamp(raw.get("resetsAt")),
              _text(raw.get("used")), _text(raw.get("limit")))
    return UsageSpend(*values) if any(value is not None for value in values) else None


@dataclass(frozen=True)
class UsageBucket:
    limit_id: str | None
    name: str | None
    model: str | None
    primary: UsageWindow | None
    secondary: UsageWindow | None
    credits: UsageCredits | None
    spend: UsageSpend | None
    spend_reached: bool | None
    updated_at: float


@dataclass(frozen=True)
class UsageAccountDisplay:
    alias: str
    plan: str | None = None

    @classmethod
    def from_verified_account(cls, email, raw):
        initial = email.partition("@")[0][:1]
        alias = f"{initial}•••" if initial.isascii() and initial.isalnum() else "•••"
        plan = _text(raw.get("planType"))
        # Codex 0.167.1 GetAccountResponse.PlanType. Display only public enum values.
        plans = {
            "free", "go", "plus", "pro", "prolite", "promax", "team", "business",
            "self_serve_business_prolite", "self_serve_business_usage_based", "ent26",
            "enterprise_cbp_automation", "enterprise_cbp_usage_based", "enterprise",
            "edu", "edu_plus", "edu_pro", "sci", "sci_plus",
        }
        return cls(alias, plan.replace("_", " ").title() if plan in plans else None)


def _bucket(raw, now, key=None):
    return UsageBucket(key or _text(raw.get("limitId")), _text(raw.get("limitName")),
                       _text(raw.get("normalModelSlug")), _window(raw.get("primary")),
                       _window(raw.get("secondary")), _credits(raw.get("credits")),
                       _spend(raw.get("individualLimit")), _bool(raw.get("spendControlReached")), now)


@dataclass(frozen=True)
class AccountUsage:
    buckets: tuple[UsageBucket, ...] = ()
    reset_credits: int | None = None
    ordinary_allowed: bool | None = None
    updated_at: float | None = None
    stale: bool = False
    reset_credit_details: tuple[tuple[str, int | None], ...] = ()
    reset_credit_details_at: float | None = None
    account: UsageAccountDisplay | None = None

    def old(self):
        return replace(self, stale=True) if self.updated_at is not None else self

    @classmethod
    def from_read(cls, raw, *, now=None):
        if not isinstance(raw, dict) or not isinstance(raw.get("rateLimits"), dict):
            return None
        now = time() if now is None else now
        keyed = _object(raw.get("rateLimitsByLimitId"))
        buckets = tuple(_bucket(row, now, key) for key, row in keyed.items()
                        if _text(key) and isinstance(row, dict))
        if not buckets:
            buckets = (_bucket(raw["rateLimits"], now),)
        reset = _object(raw.get("rateLimitResetCredits"))
        reset_credits = _int(reset.get("availableCount"), 10**9)
        rows = reset.get("credits")
        details = tuple((title, _timestamp(row.get("expiresAt"))) for row in rows
                        if isinstance(row, dict) and (title := _text(row.get("title")))) if isinstance(rows, list) else ()
        return cls(buckets, reset_credits, _bool(raw.get("ordinaryUsageAllowed")), now,
                   reset_credit_details=details, reset_credit_details_at=now if isinstance(rows, list) else None)

    def updated(self, params, *, now=None):
        """Apply a rolling update only when it can be attributed to a bucket."""
        raw = _object(_object(params).get("rateLimits"))
        if not raw:
            return None
        now = time() if now is None else now
        update = _bucket(raw, now)
        buckets = list(self.buckets)
        if update.limit_id is None and buckets:
            # An anonymous update cannot identify even a single known named limit.
            if len(buckets) != 1 or buckets[0].limit_id is not None:
                return None
        index = next((i for i, current in enumerate(buckets) if current.limit_id == update.limit_id), None)
        if index is None:
            if buckets:
                return None  # Confirm a new bucket with a complete read.
            buckets.append(update)
        else:
            previous = buckets[index]
            fields = {name: getattr(update, name) for name in ("name", "model", "spend_reached")
                      if getattr(update, name) is not None}
            if update.credits is not None:
                credits = update.credits
                if (credits.balance is None and previous.credits is not None
                        and credits.available == previous.credits.available
                        and credits.unlimited == previous.credits.unlimited):
                    credits = replace(credits, balance=previous.credits.balance)
                fields["credits"] = credits
            if update.spend is not None:
                spend = update.spend
                if previous.spend is not None:
                    spend = replace(previous.spend, **{name: value for name, value in vars(spend).items()
                                                       if value is not None})
                fields["spend"] = spend
            for key in ("primary", "secondary"):
                current, old_window = getattr(update, key), getattr(previous, key)
                if current is None:
                    continue
                if old_window is not None:
                    current = replace(current, minutes=current.minutes or old_window.minutes,
                                      resets_at=old_window.resets_at if current.resets_at is None else current.resets_at)
                fields[key] = current
            if not fields:
                return None
            buckets[index] = replace(previous, **fields, updated_at=now)
        return replace(self, buckets=tuple(buckets), updated_at=now, stale=False)


class UsageSubscription:
    """Own one rate-limit request on the existing app-server controller."""

    interval = 180
    minimum_interval = 30
    timeout = 8

    def __init__(self, rpc, request, publish, *, clock=monotonic):
        self.rpc, self.request, self.publish, self.clock = rpc, request, publish, clock
        self.observation = AccountUsage()
        self.identity = None
        self.account = None
        self.needs_account = True
        self._pending = None
        self._next = self._earliest = float("-inf")
        self._details = False
        self._updates = []

    def _set(self, observation):
        observation = replace(observation, account=self.account)
        self.observation = observation
        self.publish(observation)

    def select(self, identity, *, account=None):
        first_verification = self.needs_account
        self.needs_account = False
        if identity == self.identity and not first_verification:
            if identity is not None and account != self.account:
                self.account = account
                self._set(self.observation)
            return
        self._abandon()
        self.identity = identity
        self.account = account if identity is not None else None
        self._set(AccountUsage())
        self._next = self._earliest
        self._details = False

    def account_changed(self):
        self.select(None)
        self.needs_account = True

    def refresh(self, *, details=False):
        if self._pending is None or (details and not self._pending[2]):
            self._next = self._earliest
            self._details |= details

    def notice(self, params):
        if self.identity is None:
            return
        if self._pending is not None and self._updates is not None:
            if len(self._updates) == 32:
                # Avoid rolling the displayed state back to an older response.
                self._updates = None
            else:
                self._updates.append(params)
        if self.observation.updated_at is None:
            return
        observation = self.observation.updated(params)
        if observation is None:
            self.refresh()
        else:
            self._set(observation)

    def _abandon(self):
        if self._pending is not None:
            self.rpc.abandon_response(self._pending[0])
            self._pending = None
        self._updates = []

    def tick(self):
        if self.identity is None:
            return
        now = self.clock()
        if self._pending is not None:
            request_id, deadline, details = self._pending
            if self.rpc.response_ready(request_id):
                try:
                    raw = self.rpc.response(request_id, timeout=0)
                except (OSError, ProtocolError, TimeoutError):
                    self._set(self.observation.old())
                else:
                    self._apply_response(raw, details=details)
                finally:
                    self._abandon()
            elif now >= deadline:
                self._abandon()
                self._set(self.observation.old())
            return
        if now < max(self._next, self._earliest):
            return
        details, self._details = self._details, False
        self._next = now + self.interval
        self._earliest = now + self.minimum_interval
        try:
            request_id = self.request(USAGE_METHOD, {"excludeResetCreditDetails": not details})
        except (OSError, ProtocolError, TimeoutError):
            self._set(self.observation.old())
        else:
            self._pending = request_id, now + self.timeout, details

    def _apply_response(self, raw, *, details):
        observation = AccountUsage.from_read(raw)
        # Publish an explicitly identified response only for the selected account.
        routing = self.identity[1]
        account_id = raw.get("accountId") if isinstance(raw, dict) else None
        mismatch = account_id is not None and (not _text(account_id) or routing is None or account_id != routing[0])
        if observation is None or mismatch:
            self._set(self.observation.old())
            return
        if self._updates is None:
            self._next = self._earliest
            return
        if (not details and observation.reset_credit_details_at is None
                and observation.reset_credits == self.observation.reset_credits):
            observation = replace(observation, reset_credit_details=self.observation.reset_credit_details,
                                  reset_credit_details_at=self.observation.reset_credit_details_at)
        for params in self._updates:
            merged = observation.updated(params)
            if merged is not None:
                observation = merged
            else:
                self._next = self._earliest
        self._set(observation)
