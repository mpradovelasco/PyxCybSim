"""Account idleness, independent of project grants and OAuth leases."""

from dataclasses import dataclass
from threading import Lock
from time import monotonic

from core.llm._codex_frames import ProtocolError
from core.llm.codex_agent import NATIVE_OFFLINE_PROVIDER, NativeAccountStatus, NativeModel, NativeThreadStatus


DEFAULT_IDLE_MINUTES = 240
MAX_IDLE_MINUTES = 30 * 2_000_000
_PREFERENCE = "codex/chatgpt-idle-minutes"
_RETRIES_PREFERENCE = "codex/managed-retries"
_RUNTIME_PREFERENCE = "codex/external-runtime"


def load_runtime_preference():
    from PySide6.QtCore import QSettings

    return QSettings("PyxCybSim", "PyxCybSim Workbench").value(_RUNTIME_PREFERENCE, "", type=str) or None


def save_runtime_preference(path):
    from PySide6.QtCore import QSettings

    settings = QSettings("PyxCybSim", "PyxCybSim Workbench")
    if path is None:
        settings.remove(_RUNTIME_PREFERENCE)
    else:
        settings.setValue(_RUNTIME_PREFERENCE, str(path))
    settings.sync()
    if settings.status() != QSettings.Status.NoError:
        raise OSError("The Codex runtime preference could not be saved.")


def load_managed_retries():
    from PySide6.QtCore import QSettings

    value = QSettings("PyxCybSim", "PyxCybSim Workbench").value(_RETRIES_PREFERENCE, "native")
    return value if value in ("native", "finite") else "native"


def save_managed_retries(policy):
    from PySide6.QtCore import QSettings

    if policy not in ("native", "finite"):
        raise ValueError("codex_managed_retry_policy_not_supported")
    settings = QSettings("PyxCybSim", "PyxCybSim Workbench")
    settings.setValue(_RETRIES_PREFERENCE, policy)
    settings.sync()
    if settings.status() != QSettings.Status.NoError:
        raise OSError("codex_retry_preference_not_saved")


@dataclass(frozen=True)
class NativeConnectionStatus:
    provider: str | None = None
    account: NativeAccountStatus | None = None
    models: tuple[NativeModel, ...] = ()
    thread: NativeThreadStatus | None = None
    catalog_failed: bool = False
    thread_unavailable: bool = False
    retry_policy: str | None = None


def read_native_connection(session, retained_id):
    """Gather status without a turn, a refresh or any transcript payload."""
    try:
        account = session.native_account()
    except (OSError, ProtocolError):
        return NativeConnectionStatus()
    provider = getattr(session, "native_provider", None)
    if not isinstance(provider, str):
        provider = NATIVE_OFFLINE_PROVIDER
    policy = getattr(session, "native_retry_policy", None)
    if policy not in ("native", "finite", "off"):
        policy = None
    if not account.available:
        return NativeConnectionStatus(provider, account, retry_policy=policy)
    try:
        models = session.native_models()
        catalog_failed = False
    except (OSError, ProtocolError):
        models, catalog_failed = (), True
    try:
        thread = session.native_thread()
        if thread is None and retained_id is not None:
            thread = session.inspect_retained_thread(retained_id)
        thread_unavailable = False
    except (OSError, ProtocolError):
        thread, thread_unavailable = None, True
    return NativeConnectionStatus(provider, account, models, thread,
                                  catalog_failed, thread_unavailable, policy)


def retry_policy_label(policy):
    return {"native": "Codex defaults", "finite": "Finite native retries",
            "off": "Provider retries disabled"}.get(policy, "Unavailable")


def validate_duration(minutes):
    if minutes is not None and (type(minutes) is not int or not 30 <= minutes <= MAX_IDLE_MINUTES or minutes % 30):
        raise ValueError("invalid_codex_connection_duration")
    return minutes


def load_duration():
    from PySide6.QtCore import QSettings

    raw = QSettings().value(_PREFERENCE, str(DEFAULT_IDLE_MINUTES))
    if raw == "keep":
        return None
    try:
        return validate_duration(int(raw))
    except (TypeError, ValueError):
        return DEFAULT_IDLE_MINUTES


def save_duration(minutes):
    from PySide6.QtCore import QSettings

    settings = QSettings()
    settings.setValue(_PREFERENCE, "keep" if minutes is None else str(validate_duration(minutes)))
    settings.sync()
    if settings.status() != QSettings.Status.NoError:
        raise OSError("codex_connection_preference_not_saved")


class CodexConnection:
    def __init__(self, minutes=DEFAULT_IDLE_MINUTES, *, clock=monotonic):
        self._lock = Lock()
        self._clock = clock
        self._minutes = validate_duration(minutes)
        self._last_activity = clock()
        self._active = False
        self._connected = True
        self._idle_closed = False

    def _expired(self, now):
        return (not self._active and self._minutes is not None
                and now >= self._last_activity + self._minutes * 60)

    @property
    def minutes(self):
        with self._lock:
            return self._minutes

    @property
    def available(self):
        with self._lock:
            return self._connected and not self._expired(self._clock())

    @property
    def idle_closed(self):
        with self._lock:
            return self._idle_closed

    def touch(self):
        with self._lock:
            now = self._clock()
            if not self._connected or self._expired(now):
                return False
            self._last_activity = now
            return True

    def configure(self, minutes):
        validate_duration(minutes)
        with self._lock:
            now = self._clock()
            if self._connected and not self._expired(now):
                self._last_activity = now
            elif self._connected:
                # A preference can be chosen after expiry, but cannot revive
                # authority that has already elapsed.
                return False
            self._minutes = minutes
            return True

    def begin_turn(self):
        with self._lock:
            now = self._clock()
            if self._active or not self._connected or self._expired(now):
                return False
            self._active = True
            return True

    def end_turn(self):
        with self._lock:
            self._active = False

    def expire(self):
        with self._lock:
            if not self._connected or not self._expired(self._clock()):
                return False
            self._connected = False
            self._idle_closed = True
            return True

    def disconnect(self):
        with self._lock:
            self._connected = False
