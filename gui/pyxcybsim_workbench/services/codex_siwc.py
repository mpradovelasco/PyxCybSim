"""Workbench SIWC adapter for local fixtures and the explicit installed pilot."""

from contextlib import ExitStack, contextmanager
from dataclasses import dataclass, replace
from functools import partial
from hashlib import file_digest, sha256
from ipaddress import IPv4Address, IPv6Address
import json
import os
from pathlib import Path
from re import fullmatch
from shutil import rmtree
import sys
from tempfile import TemporaryDirectory
from threading import Event, Lock
from time import monotonic
from uuid import uuid4

from core.llm._codex_frames import Disconnected, ProtocolError, ResponseError
from core.llm.codex_agent import CodexSession, WorkspaceGrant
from core.llm.siwc import SignInError
from .codex_connection import CodexConnection
from .codex_d1_pilot import DESTINATION, EXPERIMENT, MODULE, README, MODEL as D1_MODEL, D1Admission
from .codex_d1_content import D1TurnContent, OPERATIONS, actor_input_without_call_attribution
from .codex_response_protocol import CONTRACT, D1ProtocolError
from .codex_windows_process import WindowsLogon
from .codex_windows_egress import tool_destination
from .codex_windows_scope import WindowsProjectScope


@dataclass(frozen=True)
class ModelChoice:
    slug: str
    title: str
    efforts: tuple[str, ...]
    default: str | None
    preferred: bool = False


def model_choices(account_catalog, codex_catalog):
    """Use account visibility for admission and Codex metadata for effort."""
    options = {}
    for row in codex_catalog:
        slug = row.get("model")
        if not isinstance(slug, str) or row.get("hidden") is True:
            continue
        if slug in options:
            raise ProtocolError("duplicate_codex_model")
        raw = row.get("supportedReasoningEfforts")
        efforts = tuple(dict.fromkeys(
            item["reasoningEffort"] for item in raw if isinstance(item, dict)
            and item.get("reasoningEffort") in ("none", "minimal", "low", "medium", "high", "xhigh", "max", "ultra")
        )) if isinstance(raw, list) else ()
        default = row.get("defaultReasoningEffort")
        options[slug] = efforts, default if default in efforts else None, row.get("isDefault") is True
    seen = set()
    result = []
    for slug, title in account_catalog:
        if slug in seen or not fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:/-]{0,127}", slug):
            raise ProtocolError("invalid_siwc_model_catalog")
        seen.add(slug)
        if slug in options:
            result.append(ModelChoice(slug, title, *options[slug]))
    return tuple(result)


@dataclass(frozen=True)
class _Consent:
    conversation: str
    project: Path
    registration: str
    revision: int
    until: float | None
    scope: tuple
    account: tuple
    provider: str
    history: str
    d1_effort: str | None = None
    review_posts: bool = False
    edit_readme: bool = False
    replay_reasoning: bool = False


@dataclass(frozen=True)
class _LocalToolApproval:
    argv: tuple[str, ...]
    address: IPv4Address | IPv6Address
    port: int
    purpose: str
    until: float
    scope: tuple
    digest: str


@dataclass(frozen=True)
class Instruction:
    text: str
    model: str
    effort: str | None
    consent: _Consent


@dataclass(frozen=True)
class OfflineWindowsActor:
    """Disposable guest provision for the synthetic SIWC composition."""

    identity: WindowsLogon
    state_root: Path
    protected_state: tuple[Path, ...] = ()
    project_scope: WindowsProjectScope | None = None
    scientific_identity: WindowsLogon | None = None


@dataclass(frozen=True)
class _ScienceCancellation:
    stopped: object

    def is_set(self):
        return self.stopped()


@dataclass(frozen=True)
class _D1WorkerCaller:
    session: "_Session"
    thread: str
    turn: str
    name: str
    call: str
    permit: object

    @contextmanager
    def departure(self):
        session = self.session
        request = session.request
        if request is None:
            raise ProtocolError("siwc_d1_scientific_caller_expired")
        with session._provider_departure(self.thread, request.model):
            content = session._turn_content
            if (session._d1_turn_id != self.turn or session.session._turn_id != self.turn
                    or content is None or not content.worker_current(self.name, self.call, self.permit)):
                raise ProtocolError("siwc_d1_scientific_caller_expired")
            yield


class _D1WorkerAuthority:
    """One active worker under a live project grant and an optional claimed RPC."""

    def __init__(self, owner, departure, stop_signal, operation, consent, lease):
        self.owner = owner
        self._departure = departure
        self.stop_signal = stop_signal
        self.operation = operation
        self._consent = consent
        self._lease = lease
        self._count = 0

    @contextmanager
    def checked(self):
        with self._departure():
            if self.owner._d1_worker is not self or self.stop_signal.is_set():
                raise ProtocolError("siwc_d1_scientific_no_authority")
            yield

    def live(self):
        # The Windows Job watchdog runs independently of the command reader.
        owner = self.owner
        if (owner._d1_worker is not self or self.stop_signal.is_set() or owner._consent is not self._consent
                or not owner.connection.available or owner._auth.clock() >= self._lease.expires_at):
            return False
        try:
            with owner._auth.unchanged_lease(owner.registration, self._lease):
                return True
        except (SignInError, OSError):
            return False

    @contextmanager
    def command(self, argv):
        with self.checked():
            if self.operation == "check":
                expected = self.owner._local_check_commands()
                allowed = self._count < len(expected) and tuple(argv) == expected[self._count]
            else:
                from . import scientific_worker

                pilot = self.owner.ordinary_pilot
                operations = ("bind", "run") if self.operation is None else (self.operation,)
                allowed = (self._count == 0 and len(argv) == 9
                           and tuple(argv[:5]) == (str(Path(sys.executable).resolve(strict=True)), "-I", "-B", "-m",
                                                  scientific_worker.__name__)
                           and argv[5] in operations and fullmatch(r"[0-9a-f]{32}", argv[6])
                           and argv[7] == str(pilot.root / EXPERIMENT)
                           and argv[8] == dict(pilot.inventory)[EXPERIMENT])
            if not allowed:
                raise ProtocolError("siwc_d1_command_scope")
            self._count += 1
            yield


class SiwcFixtureWorkspace:
    """Bound to one account and one host workspace; explicit test composition."""

    def __init__(self, auth, registration, runtime, grant, *, retained_home=None, offline_actor=None):
        if auth.store.path is not None:
            raise ProtocolError("siwc_session_only_store_required")
        self.installed_pilot = getattr(runtime, "installed_pilot", False)
        if self.installed_pilot != auth.installed_pilot:
            raise ProtocolError("siwc_runtime_auth_mode_mismatch")
        self.ordinary_pilot = getattr(runtime, "ordinary_pilot", None)
        self.connection = None
        if self.ordinary_pilot is not None:
            pilot = self.ordinary_pilot
            if (type(pilot) is not D1Admission or not self.installed_pilot or offline_actor is None
                    or retained_home is not None or offline_actor.project_scope is not pilot.scope
                    or not offline_actor.protected_state
                    or pilot.root != grant.directory() or offline_actor.identity.sid != pilot.actor_sid
                    or getattr(offline_actor.scientific_identity, "sid", None) != pilot.scientific_sid):
                raise ProtocolError("siwc_d1_managed_admission_required")
            account = pilot.require_session(auth, registration)
            self._d1_account_text = account.email if account.email and account.email.isprintable() else None
            self.connection = getattr(runtime, "connection", None) or CodexConnection()
        elif offline_actor is not None and (self.installed_pilot or retained_home is not None):
            raise ProtocolError("siwc_alternate_actor_requires_disposable_fixture")
        if offline_actor is not None:
            from .project_code_boundary import require_protected_actor

            require_protected_actor(offline_actor.identity.sid)
            scientist = offline_actor.scientific_identity
            if (getattr(runtime, "network_broker", None) is not None
                    and (scientist is None or scientist.sid == offline_actor.identity.sid)):
                raise ProtocolError("siwc_distinct_scientific_actor_required")
            if scientist is not None:
                require_protected_actor(scientist.sid)
        self._auth = auth
        self.registration = registration
        self._runtime = runtime
        self._grant = grant
        self._offline_actor = offline_actor
        self._project_scope = None if offline_actor is None else offline_actor.project_scope
        if self._project_scope is not None and self._project_scope.project != grant.directory():
            raise ProtocolError("siwc_scope_project_mismatch")
        self._offline_state_identity = (
            self._identity(self._offline_state_root()) if offline_actor is not None else None
        )
        self._retained_home = retained_home
        self._retained_identity = self._identity(retained_home) if retained_home is not None else None
        self._consent = None
        self._revision = 0
        self._lock = Lock()
        self._routes_lock = Lock()
        self._d1_worker_lane = Lock()
        self._d1_worker = None
        self._route_signals = set()
        self._tool_approval = self._tool_stop = None
        self.d1_effort = None
        self._d1_logout_lock = Lock()
        self._d1_revoked = None

    @classmethod
    def provisioned_projects(cls, auth, registration, runtime, actor, project_policy, *, prompt_families=()):
        """Prepare fresh managed contexts for roots admitted by the launcher."""
        pilot = getattr(runtime, "ordinary_pilot", None)
        if runtime.network_broker is None or runtime.installed_pilot and pilot is None:
            raise ProtocolError("siwc_project_policy_requires_managed_local_runtime")

        def bind(root):
            if pilot is not None and root != pilot.root:
                return None
            provision = project_policy(root)
            if provision is None:
                return None
            scope, paths = provision
            if not isinstance(scope, WindowsProjectScope) or scope.project != root:
                raise ProtocolError("siwc_scope_project_mismatch")
            binding = cls.binding(auth, registration, runtime, root, paths,
                                  offline_actor=replace(actor, project_scope=scope))
            return replace(binding, project_binding=bind, prompt_families=prompt_families)

        return bind

    @classmethod
    def binding(cls, auth, registration, runtime, project, paths, *, retained_home=None, offline_actor=None):
        base = runtime.binding(project, paths)
        retention = None
        if retained_home is not None:
            if auth.store.persistent_host_id is None:
                raise ProtocolError("siwc_retention_requires_stable_host_id")
            retained_home = Path(retained_home).absolute()
            if (retained_home.resolve(strict=True) != retained_home or not retained_home.is_dir()
                    or retained_home.is_relative_to(base.grant.directory())):
                raise ProtocolError("siwc_fixture_unsafe_retained_home")
            info = retained_home.stat()
            account = auth.store.account(registration)
            if account is None:
                raise ProtocolError("siwc_account_unavailable")
            retention = sha256(repr(("siwc-fixture-full-scope-v2", registration, account.client_id, account.subject,
                                     auth.store.host_id(),
                                     str(retained_home), info.st_dev, info.st_ino, runtime,
                                     str(base.grant.root), cls._identity(base.grant.root))).encode("utf-8")).hexdigest()
            retained_home = retained_home / retention
            retained_home.mkdir(exist_ok=True)
            if retained_home.resolve(strict=True) != retained_home:
                raise ProtocolError("siwc_fixture_unsafe_retained_home")
        controller = cls(auth, registration, runtime, base.grant, retained_home=retained_home,
                         offline_actor=offline_actor)
        if controller.ordinary_pilot is not None:
            lease = auth.lease(registration, minimum_lifetime=250)
            choices = model_choices(auth.catalog(registration, lease), runtime.codex_catalog)
        elif offline_actor is not None:
            with controller.open(base.grant, None) as session:
                choices = session.discover()
        else:
            with TemporaryDirectory(prefix="siwc-catalog-") as path:
                probe_grant = WorkspaceGrant(Path(path), writable=True)
                probe = cls(auth, registration, runtime, probe_grant)
                with probe.open(probe_grant, None) as session:
                    choices = session.discover()
        executor = None
        if controller.ordinary_pilot is not None:
            choices = tuple(choice for choice in choices if choice.slug == D1_MODEL and choice.default is not None)
            if len(choices) != 1:
                raise ProtocolError("siwc_d1_catalog_default_unverified")
            controller.d1_effort = choices[0].default
        if offline_actor is not None:
            from .scientific_worker import ScientificExecutor

            fixed_source = None if controller.ordinary_pilot is None else base.grant.directory() / EXPERIMENT
            executor = ScientificExecutor(base.grant, controller.open_scientific_session, fixed_source=fixed_source)
        return replace(base, open_session=controller.open, siwc_fixture=controller, model_choices=choices,
                       backend_label="Codex · MXC · Sign in with ChatGPT" if controller.installed_pilot else base.backend_label,
                       inference_label=("Using ChatGPT plan · D1" if controller.ordinary_pilot is not None else
                                        "Using ChatGPT plan · synthetic pilot" if controller.installed_pilot
                                        else "Simulated · no remote inference"), model_label=None,
                       retention_scope=retention, scientific_executor=executor)

    def consent(self, conversation, allowed, *, model=None, effort=None, review_posts=False, edit_readme=False,
                replay_reasoning=False):
        with self._lock:
            self._invalidate_consent()
            if allowed:
                if type(replay_reasoning) is not bool or (replay_reasoning and self.ordinary_pilot is None):
                    raise ProtocolError("siwc_d1_reasoning_consent_scope")
                if self.ordinary_pilot is not None:
                    if not self.connection.available:
                        raise ProtocolError("siwc_connection_closed")
                    if model != D1_MODEL or self.d1_effort is None or effort not in (None, self.d1_effort):
                        raise ProtocolError("siwc_d1_model_or_effort_not_authorized")
                    with self.ordinary_pilot.pinned_inputs():
                        pass
                until = monotonic() + 1800 if self.connection is None else None
                consent = _Consent(conversation, self._grant.directory(), self.registration,
                                   self._revision, until, self._scope_authority(),
                                   self._account_authority(), self._provider(), self._history_policy(),
                                   self.d1_effort, review_posts, edit_readme, replay_reasoning)
                if self.ordinary_pilot is not None:
                    self._runtime.report("d1-project-consent", review_posts=review_posts, edit_readme=edit_readme,
                                         replay_reasoning=replay_reasoning)
                self._consent = consent

    def _invalidate_consent(self):
        # Caller owns the consent lock. Wake the watchdog before returning.
        had_consent = self._consent is not None
        self._revision += 1
        self._consent = None
        with self._routes_lock:
            for signal in self._route_signals:
                signal.set()
        if had_consent and self.ordinary_pilot is not None:
            self._runtime.report("d1-project-consent-revoked")

    def _scope_authority(self):
        if self._project_scope is None:
            return ()
        from .codex_local_runtime import PROFILE, VERSION

        # D1 measures the actor on its first authorized job. The scope above
        # fixes the root and readonly policy before any grants are installed.
        access = self._project_scope.actor_access() if self.ordinary_pilot is None else None
        return (self._project_scope.authority(), access, self._runtime.network_broker,
                self._offline_actor.identity.sid, self._offline_actor.identity.profile,
                self._offline_actor.protected_state, self._runtime.executable, VERSION, PROFILE,
                "standard-account-ambient-read-and-interactive-resources")

    def _account_authority(self):
        try:
            account = (self.ordinary_pilot.require_session(self._auth, self.registration)
                       if self.ordinary_pilot is not None else self._auth.store.account(self.registration))
        except SignInError as exc:
            raise ProtocolError("siwc_account_unavailable") from exc
        if account is None:
            raise ProtocolError("siwc_account_unavailable")
        if not account.plan_enabled:
            raise ProtocolError("siwc_account_lease_expired_or_revoked")
        return account.registration, account.client_id, account.subject, account.plan_enabled

    def _provider(self):
        if self.ordinary_pilot is not None:
            return DESTINATION
        return getattr(self._runtime, "session_type", CodexSession).siwc_provider

    def _history_policy(self):
        return "same-live-thread" if self._retained_home is None else "compatible-retained-thread"

    @property
    def read_dependencies(self):
        return () if self._project_scope is None else self._project_scope.dependencies

    @property
    def has_managed_scope(self):
        return self._project_scope is not None

    def approve_local_network_tool(self, argv, *, address, port, purpose):
        """Record a local user approval, separately from provider consent."""
        from . import a1_windows_files as files

        if not self.has_managed_scope or self.ordinary_pilot is not None:
            raise ProtocolError("codex_tool_network_not_provisioned")
        if (not isinstance(argv, (tuple, list)) or not argv or any(not isinstance(arg, str) or "\0" in arg for arg in argv)
                or not isinstance(purpose, str) or not 1 <= len(purpose.strip()) <= 160
                or not purpose.isprintable()):
            raise ValueError("codex_tool_network_operation")
        target = tool_destination(address, port)
        image = Path(argv[0])
        if (not image.is_absolute() or image.resolve(strict=True) != image or image.suffix.lower() != ".exe"
                or image.is_relative_to(self._grant.directory()) or image.is_relative_to(self._offline_state_root())):
            raise ValueError("codex_tool_network_image_or_scope")
        with files.pinned_directories(image.parent), files.open_revision(image) as fd:
            files.require_plain_file(fd)
            with os.fdopen(fd, "rb", closefd=False) as stream:
                digest = file_digest(stream, "sha256").hexdigest()
        with self._lock:
            if self._tool_stop is not None:
                raise ProtocolError("codex_tool_network_operation_active")
            self._tool_approval = _LocalToolApproval((str(image), *argv[1:]), target, port, purpose.strip(),
                                                      monotonic() + 60, self._project_scope.authority(), digest)
            return self._tool_approval

    def run_local_network_tool(self, approval):
        with self._lock:
            if (approval is None or approval is not self._tool_approval or approval.until <= monotonic()
                    or approval.scope != self._project_scope.authority()):
                raise ProtocolError("codex_tool_network_approval_missing_or_expired")
            self._tool_approval = None
            stop = self._tool_stop = Event()
        actor = self._offline_actor
        try:
            with self._session_home() as home:
                return self._runtime.run_local_network_tool(
                    self._grant, approval, home=home, identity=actor.identity, project_scope=self._project_scope,
                    protected_state=actor.protected_state, stop_signal=stop)
        finally:
            with self._lock:
                self._tool_stop = None

    def revoke_local_network_tool(self):
        with self._lock:
            self._tool_approval = None
            if self._tool_stop is not None:
                self._tool_stop.set()

    def revoke(self):
        self.revoke_local_network_tool()
        self.consent("", False)

    def instruction(self, conversation, text, model, effort):
        with self._lock:
            consent = self._consent
        if consent is None or consent.conversation != conversation:
            raise ProtocolError("siwc_fixture_requires_consent")
        self.check(consent)
        if self.ordinary_pilot is not None:
            if model != D1_MODEL or effort not in (None, consent.d1_effort):
                raise ProtocolError("siwc_d1_model_or_effort_not_authorized")
            self.ordinary_pilot.require_task(text)
        return Instruction(text, model, effort, consent)

    def check(self, consent):
        with self.departure(consent):
            pass

    @contextmanager
    def departure(self, consent):
        with self._lock:
            if consent is None or self._consent is not consent:
                raise ProtocolError("siwc_fixture_consent_expired")
            try:
                if (consent.until is not None and consent.until <= monotonic()
                        or self.connection is not None and not self.connection.available
                        or consent.project != self._grant.directory()
                        or consent.registration != self.registration or consent.scope != self._scope_authority()
                        or consent.account != self._account_authority() or consent.provider != self._provider()
                        or consent.history != self._history_policy()):
                    raise ProtocolError("siwc_fixture_consent_expired")
            except (OSError, ProtocolError):
                self._invalidate_consent()
                raise
            yield

    def sign_out(self):
        self.revoke()
        if self.ordinary_pilot is not None:
            self.connection.disconnect()
            with self._d1_logout_lock:
                if self._d1_revoked is None:
                    self._d1_revoked = self._auth.sign_out(self.registration)
                return self._d1_revoked
        return self._auth.sign_out(self.registration)

    def preserve_connection(self):
        self.revoke()
        with self._d1_logout_lock:
            if self._d1_revoked is not None or not self.connection.available or self.connection.minutes is not None:
                return False
            self._auth.store.preserve_renewable(self.registration)
            self.connection.disconnect()
            return True

    def configure_connection(self, minutes):
        with self._d1_logout_lock:
            if minutes is None:
                if self.connection.available and self._d1_revoked is None:
                    self._auth.store.preserve_renewable(self.registration)
                self.connection.configure(None)
            else:
                try:
                    if self.connection.available and self._d1_revoked is None:
                        self._auth.store.discard_renewable(self.registration)
                finally:
                    self.connection.configure(minutes)

    @property
    def d1_turn_spent(self):
        return self.ordinary_pilot is not None and self._runtime.budget.exists()

    @property
    def effective_model(self):
        return self._runtime.report.effective_model if self.installed_pilot else None

    def d1_diagnostic(self, event, **facts):
        if self.ordinary_pilot is not None:
            self._runtime.report(event, **facts)

    def d1_account_label(self):
        return self._d1_account_text

    def record_tool(self, item):
        if not self.installed_pilot or item.get("type") != "commandExecution":
            return
        command = item.get("command")
        output, cwd = item.get("aggregatedOutput"), item.get("cwd")
        if isinstance(command, str) and isinstance(output, str):
            lines = output.splitlines()
            self._runtime.report("agent-command", success=item.get("exitCode") == 0
                                 and item.get("status") == "completed" and isinstance(cwd, str)
                                 and Path(cwd) == self._grant.directory(),
                                 unittest="unittest" in command and "test_sample" in command
                                 and any(fullmatch(r"Ran 1 test in [0-9.]+s", line) for line in lines)
                                 and "OK" in lines,
                                 git_diff="git" in command.lower() and "diff" in command
                                 and "diff --git a/sample.py b/sample.py" in lines)

    @contextmanager
    def open(self, grant, on_approval):
        if grant is not self._grant:
            raise ProtocolError("siwc_fixture_workspace_changed")
        session = None
        try:
            with self._session_home() as home, ExitStack() as process:
                session = _Session(self, home, process, on_approval)
                yield session
        finally:
            if session is not None:
                session._finish_turn()
                if session.connection_turn:
                    self.connection.end_turn()

    @contextmanager
    def open_scientific_session(self):
        """Open the worker for an explicit local Bind or Run."""
        actor = self._offline_actor
        if actor is None:
            raise ProtocolError("siwc_isolated_science_not_provisioned")

        if self.ordinary_pilot is not None:
            with self._open_d1_worker() as session:
                yield session
            return

        def deny_inference():
            raise ProtocolError("siwc_scientific_session_has_no_provider_authority")

        with self._session_home() as home, self._runtime.open_siwc_fixture(
            self._grant, None, home=home, token="fixture-local-scientific-operation",
            departure=deny_inference, identity=actor.scientific_identity or actor.identity,
            protected_state=actor.protected_state, scientific=True,
            project_scope=self._project_scope,
        ) as session:
            yield session

    @contextmanager
    def _open_d1_worker(self, caller=None):
        if self.ordinary_pilot is None or self._offline_actor is None:
            raise ProtocolError("siwc_d1_scientific_no_authority")
        if caller is None:
            with self._lock:
                consent = self._consent
            if consent is None:
                raise ProtocolError("siwc_d1_scientific_no_authority")
            with self.departure(consent):
                self.ordinary_pilot.require_turn_settings(consent, consent.d1_effort, ephemeral=True)
                try:
                    lease = self._auth.lease(self.registration, minimum_lifetime=0, allow_refresh=False)
                except SignInError as exc:
                    raise ProtocolError("siwc_d1_scientific_no_authority") from exc

            @contextmanager
            def departure():
                try:
                    with self.departure(consent), self._auth.unchanged_lease(self.registration, lease):
                        yield
                except SignInError as exc:
                    raise ProtocolError("siwc_d1_scientific_no_authority") from exc

            operation = None
        else:
            if (type(caller) is not _D1WorkerCaller or caller.session.owner is not self
                    or caller.name not in ("pyxcybsim_bind", "pyxcybsim_run", "pyxcybsim_check")
                    or caller.session.request is None or caller.session.lease is None):
                raise ProtocolError("siwc_d1_scientific_no_authority")
            departure = caller.departure
            operation = OPERATIONS[caller.name][0]
            consent, lease = caller.session.request.consent, caller.session.lease
        if not self._d1_worker_lane.acquire(blocking=False):
            raise ProtocolError("siwc_d1_scientific_busy")
        try:
            with ExitStack() as stack:
                with departure():
                    if caller is not None:
                        caller.session._turn_content.open_worker(caller.name, caller.call, caller.permit)
                    stop = stack.enter_context(self._track_route())
                    authority = _D1WorkerAuthority(self, departure, stop, operation, consent, lease)
                    self._d1_worker = authority
                stack.enter_context(self.ordinary_pilot.pinned_inputs())
                home = stack.enter_context(self._session_home())
                actor = self._offline_actor
                opener = self._runtime.open_d1_local_check if operation == "check" else self._runtime.open_d1_science
                with opener(self._grant, home=home, identity=actor.scientific_identity,
                            project_scope=self._project_scope, protected_state=actor.protected_state,
                            stop_signal=stop, authority=authority) as session:
                    yield session
                    with authority.checked():
                        pass
        finally:
            self._d1_worker = None
            self._d1_worker_lane.release()

    def _local_check_commands(self):
        git = self._runtime.executable.parent / "git" / "git.exe"
        return (
            (sys.executable, "-I", "-B", "-c", "import sys; assert sys.flags.isolated"),
            (str(git), "--no-optional-locks", "-c", f"safe.directory={self._grant.root.as_posix()}",
             "-c", "core.fsmonitor=false", "-c", "core.hooksPath=NUL",
             "diff", "--no-ext-diff", "--no-textconv", "--check", "--", "README.md"),
        )

    @contextmanager
    def _session_home(self):
        with ExitStack() as stack:
            home = self._retained_home
            if home is None:
                if self._offline_actor is None:
                    path = stack.enter_context(TemporaryDirectory(prefix="siwc-"))
                    home = Path(path).resolve()
                else:
                    from .a1_windows_files import pinned_directories

                    staging = self._offline_state_root()
                    stack.enter_context(pinned_directories(staging))
                    if self._identity(staging) != self._offline_state_identity:
                        raise ProtocolError("siwc_fixture_actor_state_changed")
                    # Inherit the provisioned staging DACL. On Windows,
                    # mkdtemp's 0700 can exclude the separate actor.
                    home = staging / f"siwc-{uuid4().hex}"
                    home.mkdir()
                    stack.callback(rmtree, home)
            elif home.resolve(strict=True) != home or self._identity(home) != self._retained_identity:
                raise ProtocolError("siwc_fixture_retained_home_changed")
            yield home

    def _offline_state_root(self):
        root = Path(self._offline_actor.state_root).absolute()
        project = self._grant.directory()
        if (root.resolve(strict=True) != root or not root.is_dir()
                or root.is_relative_to(project) or project.is_relative_to(root)):
            raise ProtocolError("siwc_fixture_unsafe_actor_state")
        return root

    @contextmanager
    def _track_route(self):
        signal = Event()
        with self._routes_lock:
            self._route_signals.add(signal)
        try:
            yield signal
        finally:
            signal.set()
            with self._routes_lock:
                self._route_signals.remove(signal)

    @staticmethod
    def _identity(path):
        info = path.stat()
        return info.st_dev, info.st_ino


class _Session:
    def __init__(self, owner, home, stack, on_approval):
        self.owner, self.home, self.stack, self.on_approval = owner, home, stack, on_approval
        self.session = self.generation = self.request = None
        self.lease = None
        self.next_account_check = 0.0
        self.effort = None
        self.sent_effort = False
        self.thread_id = self.instructions = None
        self._thread_consent = None
        self.ephemeral = True
        self._turn_lock = Lock()
        self._active_request = None
        self._cancel = None
        self._route_stop = None
        self.on_science_result = None
        self.on_post_denied = None
        self._turn_content = None
        self._d1_post_identity = None
        self._d1_turn_acknowledged = Event()
        self._d1_turn_id = None
        self.connection_turn = False
        self._d1_note_requested = False
        self._d1_actor_access = None
        self._dispatch_turn = self._turn_departure

    @property
    def session_model(self):
        return self.session.session_model

    def _connect(self, lease, *, consent=None):
        # Digest used only in memory. Avoid exposing the token in receipts or errors.
        generation = sha256(lease.access.encode("ascii")).digest()
        self.lease = lease
        if generation == self.generation:
            return
        self.stack.close()
        if self.thread_id is not None and self.ephemeral:
            raise ProtocolError("siwc_ephemeral_thread_expired")
        runtime = self.owner._runtime
        connect = runtime.open_siwc_pilot if self.owner.installed_pilot else runtime.open_siwc_fixture
        actor = self.owner._offline_actor
        options = {}
        if actor is not None:
            if self.owner.ordinary_pilot is not None:
                with self.owner.departure(consent):
                    self._route_stop = self.stack.enter_context(self.owner._track_route())
            else:
                self._route_stop = self.stack.enter_context(self.owner._track_route())
            options.update(identity=actor.identity, protected_state=actor.protected_state,
                           stop_signal=self._route_stop, project_scope=self.owner._project_scope)
            if self.owner._project_scope is not None:
                options["git_metadata"] = self.owner._project_scope.git_metadata
                options["relay_scope"] = True
        if self.owner.ordinary_pilot is not None:
            options.update(approve_body=self._approve_post, turn_dispatch=self._dispatch_turn)
        self.session = self.stack.enter_context(connect(
            self.owner._grant, self.on_approval, home=self.home, token=lease.access,
            departure=self._provider_departure, **options))
        if self.owner.ordinary_pilot is not None:
            scope = self.owner._project_scope
            self._d1_actor_access = scope.actor_access()
            scope.verify_relay(self._d1_actor_access)
            self.owner.d1_diagnostic("d1-project-rights-bound")
            self.session.set_project_call(self._project_call)
        self.generation = generation
        if self.thread_id is not None:
            self.session.open_retained_thread(self.thread_id, instructions=self.instructions,
                                              dispatch=self._departure, on_poll=self._poll)

    def discover(self, *, consent=None):
        auth, registration = self.owner._auth, self.owner.registration
        if self.owner.ordinary_pilot is not None:
            self.owner._account_authority()
        lease = (auth.lease(registration, minimum_lifetime=250) if self.owner.installed_pilot
                 else auth.lease(registration))
        catalog = auth.catalog(registration, lease)
        self._connect(lease, consent=consent)
        return model_choices(catalog, self.session.model_catalog())

    def prepare(self, request, *, cancellation=None):
        if not isinstance(request, Instruction):
            raise ProtocolError("siwc_fixture_instruction_required")
        self.owner.check(request.consent)
        if self.thread_id is not None and self._thread_consent is not request.consent:
            raise ProtocolError("siwc_thread_consent_changed")
        try:
            catalog = self.discover(consent=request.consent)
        except SignInError as exc:
            raise ProtocolError(str(exc)) from None
        choice = next((item for item in catalog if item.slug == request.model), None)
        if choice is None or request.effort is not None and request.effort not in choice.efforts:
            raise ProtocolError("siwc_model_or_effort_unavailable")
        self.effort = request.effort if request.effort is not None else choice.default
        if self.owner.ordinary_pilot is not None:
            self.owner.ordinary_pilot.require_task(request.text)
            if request.model != D1_MODEL or self.effort != request.consent.d1_effort or choice.default != self.effort:
                raise ProtocolError("siwc_d1_model_or_effort_not_authorized")
        if self.effort is None and self.sent_effort:
            raise ProtocolError("siwc_reasoning_default_unverified")
        self.request = request
        self._cancel = cancellation

    def start_thread(self, *, instructions, ephemeral):
        if not ephemeral and self.owner._retained_home is None:
            raise ProtocolError("siwc_fixture_retention_not_provisioned")
        self.instructions, self.ephemeral = instructions, ephemeral
        self.thread_id = self.session.start_thread(instructions=instructions, ephemeral=ephemeral,
                                                   model=self.request.model, dispatch=self._departure,
                                                   on_poll=self._poll)
        if self.owner.ordinary_pilot is not None and self.session.session_model != self.request.model:
            raise ProtocolError("siwc_d1_effective_thread_model_mismatch")
        self._thread_consent = self.request.consent
        return self.thread_id

    def _approve_post(self, thread_id, request, body):
        ordinal = self._turn_content.ordinal + 1 if self._turn_content is not None else 1
        try:
            turn_id = self._await_d1_turn_ack()
            with self._provider_departure(thread_id, request.get("model")):
                pilot = self.owner.ordinary_pilot
                pilot.require_task(self.request.text)
                policy = dict(effort=self.effort, task=self.request.text, instructions=self.instructions,
                              bearer=self.lease.access)
                admission_view = {**request, "input": list(actor_input_without_call_attribution(request["input"]))}
                pilot.validate_post(admission_view, body, **policy, defer_reasoning_proof=True)
                metadata = request.get("client_metadata")
                if not isinstance(metadata, dict):
                    raise ProtocolError("siwc_d1_post_identity_missing")
                identity = tuple(metadata.get(key) for key in ("thread_id", "session_id", "root_turn_id", "turn_id"))
                if (identity[0] != thread_id or any(not isinstance(value, str) or not value for value in identity)
                        or identity[2:] != (turn_id, turn_id)
                        or self._d1_post_identity is not None and self._d1_post_identity != identity):
                    raise ProtocolError("siwc_d1_post_identity_changed")
                post = self._turn_content.project(
                    request, thread=thread_id, turn=turn_id, effort=self.effort, guide=self.instructions,
                    question=self.request.text, model=self.request.model,
                )
                pilot.validate_projected_post(post, **policy)
            if self.request.consent.review_posts:
                if self._await_review(post.body) != post.digest:
                    raise ProtocolError("siwc_d1_post_denied")
            with self._provider_departure(thread_id, request.get("model")):
                if self._d1_turn_id != turn_id or self._turn_content is not post.content:
                    raise ProtocolError("siwc_d1_post_identity_changed")
                self._turn_content.verify_post(post)
                self._d1_post_identity = identity
            self.owner.d1_diagnostic("d1-post-policy", decision="reviewed" if self.request.consent.review_posts else "auto",
                                     replayed_reasoning_items=post.replayed_reasoning_items)
            return post
        except (OSError, ProtocolError, ValueError, RecursionError) as exc:
            reason = _d1_failure(exc)
            facts = exc.facts() if isinstance(exc, D1ProtocolError) else {
                "contract": CONTRACT, "rule": reason, "item_family": "request", "tool_intent": False,
            }
            self.owner.d1_diagnostic("d1-post-policy", **{
                **facts, "decision": "denied", "reason": reason, "direction": "post_out",
                "turn_ordinal": 1, "request_ordinal": ordinal, "upstream_connected": False,
                "upstream_write_started": False,
            })
            if self._cancel is not None:
                self._cancel.set()
            self._route_stop.set()
            if self.on_post_denied is not None:
                self.on_post_denied(reason)
            raise ProtocolError("siwc_d1_post_denied") from None

    def _d1_cancelled(self):
        return self._route_stop.is_set() or self._cancel is None or self._cancel.is_set()

    def _await_review(self, body, *, kind="post", revisions=None):
        start = monotonic()
        self.owner.d1_diagnostic("d1-review-start", kind=kind, deadline_ms=60000)
        outcome = "approved"
        try:
            return self.owner.ordinary_pilot.review(body, cancelled=self._d1_cancelled, kind=kind, revisions=revisions)
        except ProtocolError as exc:
            outcome = _d1_failure(exc)
            raise
        finally:
            self.owner.d1_diagnostic("d1-review-finished", kind=kind, outcome=outcome,
                                     elapsed_ms=int((monotonic() - start) * 1000))

    def _project_call(self, name, call, values, thread, turn):
        content = self._turn_content
        reason = "unattributed_call"
        try:
            claimed = False
            if content is not None and name in OPERATIONS and self._d1_turn_id == turn:
                with self._provider_departure(thread, self.request.model):
                    claimed = content.tool_started(name, call, values)
        except (OSError, ProtocolError) as exc:
            reason = _d1_failure(exc)
        if not claimed:
            self.owner.d1_diagnostic(
                "d1-tool-denied", reason=reason, rule=reason, contract=CONTRACT, direction="tool_dispatch",
                item_family="function_call", tool_intent=True, turn_ordinal=1,
                request_ordinal=content.ordinal if content is not None else None,
            )
            return None
        operation, _, _ = OPERATIONS[name]
        started = monotonic()
        correlation = dict(turn_ordinal=1, request_ordinal=content.ordinal)
        self.owner.d1_diagnostic("d1-tool-start", operation=operation, **correlation)
        outcome = "failed"
        try:
            if operation in ("bind", "run"):
                response = self._scientific_call(operation, thread, turn, call=call)
            elif operation == "check":
                response = self._local_checks(thread, turn, call=call)
            else:
                response = self._workspace_tool(operation, values, thread, turn)
            outcome = "completed" if response["success"] else "failed"
        except Exception as exc:
            outcome = _d1_failure(exc)
            response = _tool_reply(False, {"operation": operation, "status": outcome})
        content.tool_finished(call, response["contentItems"][0]["text"])
        self.owner.d1_diagnostic("d1-tool-finished", operation=operation, outcome=outcome,
                                 elapsed_ms=int((monotonic() - started) * 1000), **correlation)
        return response

    def _workspace_tool(self, operation, values, thread, turn):
        from .agent_workspace_changes import read_pinned_revision

        grant = self.owner._grant
        if operation == "note":
            return self._append_readme(values["text"], thread, turn)
        with self._provider_departure(thread, self.request.model):
            if self._d1_turn_id != turn:
                raise ProtocolError("siwc_d1_scientific_caller_expired")
            if operation == "read":
                relative = {"model": MODULE.with_suffix(".modelspec"), "experiment": EXPERIMENT,
                            "generated": MODULE}[values["artifact"]]
                data, _ = read_pinned_revision(grant.root / relative, grant=grant)
                return _tool_reply(True, {"path": relative.as_posix(), "text": data.decode("utf-8"),
                                          "sha256": sha256(data).hexdigest()})
        raise ProtocolError("siwc_d1_command_scope")

    def _append_readme(self, note, thread, turn):
        from core.llm._codex_workspace import FileChange
        from .agent_workspace_changes import RevisionConflict, read_pinned_revision, restore_change

        grant = self.owner._grant
        with self._provider_departure(thread, self.request.model):
            if self._d1_note_requested:
                raise ProtocolError("siwc_d1_readme_operation_already_requested")
            self._d1_note_requested = True
            original, revision = read_pinned_revision(grant.root / README, grant=grant, inspect_undo_metadata=True)
            if original is None or revision is None or len(original) > 64 * 1024:
                raise ProtocolError("siwc_d1_readme_revision_unavailable")
        eol = b"\r\n" if b"\r\n" in original else b"\n"
        padding = b"" if original.endswith(eol * 2) else eol if original.endswith(eol) else eol * 2
        amended = original + padding + note.encode("utf-8") + eol
        if not self.request.consent.edit_readme:
            self._await_review(note.encode("utf-8"), kind="readme",
                               revisions=(original.decode("utf-8"), amended.decode("utf-8")))
        with self._provider_departure(thread, self.request.model, pin_readme=False):
            if self._d1_turn_id != turn:
                raise ProtocolError("siwc_d1_scientific_caller_expired")
            try:
                if restore_change(grant, FileChange(README, amended, original, revision), require_plain=True):
                    raise ProtocolError("siwc_d1_readme_recovery_required")
            except RevisionConflict:
                raise ProtocolError("siwc_d1_readme_revision_conflict") from None
        return _tool_reply(True, {"path": README.as_posix(), "status": "updated"})

    def _claim_worker(self, name, thread, turn, call):
        if call is None or self.request is None:
            raise ProtocolError("siwc_d1_scientific_no_authority")
        with self._provider_departure(thread, self.request.model):
            if (turn is None or self._d1_turn_id != turn or self.session._turn_id != turn
                    or self._turn_content is None):
                raise ProtocolError("siwc_d1_scientific_caller_expired")
            permit = self._turn_content.claim_worker(name, call)
            return _D1WorkerCaller(self, thread, turn, name, call, permit)

    def _local_checks(self, thread, turn, *, call=None):
        caller = self._claim_worker("pyxcybsim_check", thread, turn, call)
        with self.owner._open_d1_worker(caller) as session:
            cancellation = _ScienceCancellation(self._d1_cancelled)
            python, git_result = (
                session.command(argv, timeout=15, cancellation=cancellation, output_bytes_cap=4096)
                for argv in self.owner._local_check_commands()
            )
        with caller.departure():
            outcomes = {"python_ok": python.exit_code == 0, "git_ok": git_result.exit_code == 0}
            self.owner.d1_diagnostic("d1-local-checks", **outcomes)
            return _tool_reply(all(outcomes.values()), outcomes)

    def _await_d1_turn_ack(self):
        # Codex may start the HTTP request while the stdio ack is still queued.
        deadline = monotonic() + 8
        while (not self._route_stop.is_set() and self._cancel is not None and not self._cancel.is_set()
               and monotonic() < deadline):
            if self._d1_turn_acknowledged.wait(0.05):
                turn = self._d1_turn_id
                if turn is not None:
                    return turn
                break
        raise ProtocolError("siwc_d1_turn_not_acknowledged")

    def _scientific_call(self, operation, thread_id, turn_id, *, call=None):
        from .scientific_worker import ScientificExecutor

        def stopped():
            if self._cancel is None or self._cancel.is_set() or self._route_stop.is_set():
                return True
            try:
                self._poll()
            except (OSError, ProtocolError):
                return True
            return False

        pilot = self.owner.ordinary_pilot

        try:
            if operation not in ("bind", "run"):
                raise ProtocolError("siwc_d1_scientific_scope_mismatch")
            caller = self._claim_worker(f"pyxcybsim_{operation}", thread_id, turn_id, call)
            with caller.departure():
                source = self.owner._grant.directory() / EXPERIMENT
                if source != pilot.root / EXPERIMENT:
                    raise ProtocolError("siwc_d1_scientific_scope_mismatch")
            executor = ScientificExecutor(self.owner._grant, partial(self.owner._open_d1_worker, caller),
                                          timeout=90, fixed_source=source)
            result = executor.execute(operation, source, _ScienceCancellation(stopped))
            facts = {"operation": operation, "status": "succeeded" if result.ok else "failed",
                     "diagnostics": [diag.code for diag in result.diagnostics
                                     if isinstance(diag.code, str) and fullmatch(r"[A-Za-z0-9_]{1,80}", diag.code)],
                     "source_sha256": dict(pilot.inventory)[EXPERIMENT]}
            if operation == "run" and result.ok:
                run = result.raw_result
                resolution = run.provenance["model_resolution"]
                if (resolution["kind"] != "project" or Path(resolution["path"]) != pilot.root / MODULE
                        or run.outcome_count != 4 or set(run.metrics) != {"auc_cp", "cmax_cp", "tmax_cp"}
                        or set(run.dataset_artifacts) != {"observations", "doses"}):
                    raise ProtocolError("siwc_d1_scientific_provenance_mismatch")
                fields = ["original_arm", "dose_value", "metric", "kind", "value", "unit"]
                if any(list(frame.columns) != fields or len(frame) != 4 for frame in run.metrics.values()):
                    raise ProtocolError("siwc_d1_metric_shape_mismatch")
                facts.update(cases=run.outcome_count, model=MODULE.as_posix(),
                             datasets={name: {table: len(frame) for table, frame in artifact.tables.items()}
                                       for name, artifact in run.dataset_artifacts.items()},
                             metrics={name: frame.to_dict("records") for name, frame in run.metrics.items()})
            response = _tool_reply(result.ok, facts)
            with caller.departure():
                self.owner._runtime.report("d1-scientific-tool", operation=operation, succeeded=result.ok)
                if self.on_science_result is not None:
                    self.on_science_result((self.request.consent, operation, result))
                return response
        except (InterruptedError, OSError, ProtocolError, RuntimeError, ValueError, KeyError) as exc:
            reason = _d1_failure(exc)
            self.owner.d1_diagnostic("d1-scientific-tool-failed", operation=operation, reason=reason)
            return _tool_reply(False, {"operation": operation, "status": reason})

    def inspect_retained_thread(self, thread_id):
        return self.session.inspect_retained_thread(thread_id)

    def open_retained_thread(self, thread_id, *, instructions):
        if self.owner._retained_home is None:
            raise ProtocolError("siwc_fixture_retention_not_provisioned")
        self.instructions, self.ephemeral = instructions, False
        self.thread_id = self.session.open_retained_thread(thread_id, instructions=instructions,
            dispatch=self._departure, on_poll=self._poll)
        self._thread_consent = self.request.consent
        return self.thread_id

    def delete_retained_thread(self, thread_id):
        self._connect(self.owner._auth.lease(self.owner.registration))
        return self.session.delete_retained_thread(thread_id)

    @contextmanager
    def _departure(self):
        with self.owner.departure(self.request.consent), self._check_lease():
            self._check_turn_lifetime()
            yield

    def _check_turn_lifetime(self):
        minimum = 230 if self.owner.installed_pilot else 70
        if self.owner._auth.clock() + minimum >= self.lease.expires_at:
            raise ProtocolError("siwc_token_expired_before_turn")

    @contextmanager
    def _turn_departure(self, *rpc):
        # CodexSession has verified MXC and constructed the exact RPC before
        # entering this context. Keep authority through the stdio write.
        pilot = self.owner.ordinary_pilot
        if pilot is not None:
            with self._provider_departure(self.thread_id, self.request.model):
                if rpc != (self.thread_id, self.request.text, self.request.model, self.effort, self.ephemeral):
                    raise ProtocolError("siwc_d1_turn_dispatch_mismatch")
                self._check_turn_lifetime()
                pilot.require_task(self.request.text)
                consent = self.request.consent
                pilot.require_turn_settings(consent, self.effort, ephemeral=self.ephemeral)
                if pilot.turn_requirements is not None:
                    self.owner._runtime.report("d1-turn-settings-verified", effort=self.effort, ephemeral=self.ephemeral,
                                               replay_reasoning=consent.replay_reasoning, review_posts=consent.review_posts)
                self.owner._runtime.reserve_turn()
                yield
        else:
            with self._departure():
                if self.owner.installed_pilot:
                    self.owner._runtime.reserve_turn()
                yield

    @contextmanager
    def _check_lease(self):
        try:
            with self.owner._auth.unchanged_lease(self.owner.registration, self.lease):
                yield
        except SignInError as exc:
            raise ProtocolError(str(exc)) from None

    def _poll(self):
        try:
            self.owner.check(self.request.consent)
            if self.owner._auth.clock() >= self.lease.expires_at:
                raise ProtocolError("siwc_token_expired")
            now = monotonic()
            if now >= self.next_account_check:
                with self._check_lease():
                    pass
                self.next_account_check = now + 1.0
        except (ProtocolError, OSError):
            if self._route_stop is not None:
                self._route_stop.set()
            raise

    def usable_while_idle(self):
        if self.request is None:
            return True
        try:
            self._poll()
            return True
        except (ProtocolError, SignInError, OSError):
            return False

    def start_turn(self, request):
        if request is not self.request or self.thread_id is None:
            raise ProtocolError("siwc_fixture_turn_not_prepared")
        self.sent_effort = self.sent_effort or self.effort is not None
        if self.owner.connection is not None:
            if not self.owner.connection.begin_turn():
                raise ProtocolError("siwc_connection_closed")
            self.connection_turn = True
        with self._turn_lock:
            self._active_request = request
            self._d1_turn_acknowledged.clear()
            self._d1_turn_id = None
            if self.owner.ordinary_pilot is not None:
                self._turn_content = D1TurnContent(replay_reasoning=request.consent.replay_reasoning)
        try:
            turn = self.session.start_turn(request.text, model=request.model, effort=self.effort,
                                          dispatch=self._dispatch_turn, on_poll=self._poll)
            if self.owner.ordinary_pilot is not None:
                self._d1_turn_id = turn
                self._d1_turn_acknowledged.set()
            if self.owner.installed_pilot:
                self.owner._runtime.report("app-server-turn-accepted")
            return turn
        except BaseException as exc:
            self._finish_turn()
            if self.connection_turn:
                self.owner.connection.end_turn()
                self.connection_turn = False
            if self.owner.installed_pilot and isinstance(exc, Exception):
                self._report_rpc_failure("turn_start", exc)
            raise

    @contextmanager
    def _provider_departure(self, thread_id=None, model=None, *, pin_readme=True):
        with self._turn_lock:
            if (self.owner.installed_pilot or self.owner.has_managed_scope) and (thread_id != self.thread_id or not thread_id
                    or self.request is None or model != self.request.model):
                raise ProtocolError("siwc_request_scope_mismatch")
            if (self._active_request is None or self._active_request is not self.request
                    or self._thread_consent is not self.request.consent
                    or self._cancel is not None and self._cancel.is_set()
                    or self._route_stop is not None and self._route_stop.is_set()):
                raise ProtocolError("siwc_no_active_turn")
            if self._d1_post_identity is not None and self._d1_post_identity[-1] != self._d1_turn_id:
                raise ProtocolError("siwc_d1_post_identity_changed")
            with self.owner.departure(self.request.consent), self._check_lease():
                scope = self.owner._project_scope
                if scope is not None:
                    try:
                        access = (self.request.consent.scope[1] if self.owner.ordinary_pilot is None
                                  else self._d1_actor_access)
                        if access is None:
                            raise ProtocolError("siwc_project_actor_unmeasured")
                        scope.verify_relay(access)
                    except (OSError, ProtocolError) as exc:
                        self.owner._invalidate_consent()
                        raise ProtocolError("siwc_effective_scope_check_failed") from exc
                if self.owner.ordinary_pilot is None:
                    yield
                else:
                    with ExitStack() as pinned:
                        try:
                            pinned.enter_context(self.owner.ordinary_pilot.pinned_inputs(pin_readme=pin_readme))
                        except OSError as exc:
                            raise ProtocolError("siwc_d1_project_revision_unavailable") from exc
                        yield

    def _finish_turn(self):
        with self._turn_lock:
            self._active_request = None
            self._cancel = None
            if self._turn_content is not None:
                self._turn_content.close()
            self._turn_content = None
            self._d1_post_identity = None
            self._d1_turn_id = None
            self._d1_turn_acknowledged.set()

    def turn_events(self, **kwargs):
        if self.owner.installed_pilot:
            kwargs.setdefault("timeout", 210)
            kwargs["on_diagnostic"] = self.owner._runtime.report
            self.owner._runtime.report("app-server-wait", deadline_ms=int(kwargs["timeout"] * 1000))
        try:
            for event in self.session.turn_events(on_poll=self._poll, **kwargs):
                if self.owner.ordinary_pilot is not None and event.method == "model/rerouted":
                    self._route_stop.set()
                    raise ProtocolError("siwc_d1_model_rerouted")
                if event.method == "turn/completed":
                    self._finish_turn()
                yield event
        except Exception as exc:
            if self.owner.installed_pilot:
                self._report_rpc_failure("turn_events", exc)
            raise
        finally:
            self._finish_turn()

    def _report_rpc_failure(self, stage, exc):
        reason = "local_error"
        rpc_code = None
        if isinstance(exc, TimeoutError):
            reason = "deadline"
        elif isinstance(exc, Disconnected):
            reason = "stdio_closed"
        elif isinstance(exc, ResponseError):
            reason = "rpc_error"
            if type(exc.code) is int and -32768 <= exc.code <= -32000:
                rpc_code = exc.code
        elif isinstance(exc, ProtocolError):
            reason = "protocol_error"
        self.owner._runtime.report("app-server-wait-failed", stage=stage, reason=reason, rpc_code=rpc_code,
                                   detail=_d1_failure(exc))


def _tool_reply(success, facts):
    return {"success": success, "contentItems": [{"type": "inputText",
            "text": json.dumps(facts, ensure_ascii=True, allow_nan=False)}]}


def _d1_failure(exc):
    # Only application constants and exception categories enter the receipt.
    codes = {
        "siwc_d1_task_not_authorized",
        "stdio_incoming_overflow", "invalid_codex_terminal_status", "invalid_codex_agent_message",
        "siwc_d1_post_cancelled", "siwc_d1_post_declined", "siwc_d1_review_deadline",
        "siwc_d1_post_review_busy", "siwc_d1_turn_not_acknowledged", "siwc_d1_post_unreviewable_content",
        "siwc_d1_post_identity_changed", "siwc_d1_post_identity_missing", "siwc_d1_post_context_mismatch",
        "siwc_d1_post_opaque_content", "siwc_d1_post_shape", "siwc_d1_post_input_type", "siwc_d1_post_message_type",
        "siwc_d1_readme_revision_unavailable",
        "siwc_d1_readme_recovery_required", "siwc_d1_readme_revision_conflict",
        "siwc_fixture_consent_expired", "siwc_no_active_turn",
        "siwc_effective_scope_check_failed", "siwc_d1_project_revision_unavailable",
        "siwc_d1_scientific_caller_expired", "siwc_d1_scientific_provenance_mismatch",
        "siwc_d1_content_tool_fields", "siwc_d1_content_tool_namespace", "siwc_d1_content_tool_caller",
        "siwc_d1_content_tool_async", "siwc_d1_content_tool_call_id", "siwc_d1_content_tool_name",
        "siwc_d1_content_tool_arguments", "siwc_d1_content_tool_artifact",
        "siwc_d1_content_tool_encrypted_item", "siwc_d1_content_tool_encrypted_arguments",
        "siwc_d1_content_tool_private_metadata", "siwc_d1_content_tool_metadata_shape",
        "siwc_d1_content_model_output", "siwc_d1_content_tool_result",
        "siwc_d1_content_unattributed", "siwc_d1_content_context", "siwc_d1_content_provider_history",
        "siwc_d1_content_identity", "siwc_d1_content_request_fields", "siwc_d1_content_changed_history",
        "siwc_d1_content_size",
        "siwc_d1_scientific_busy", "siwc_d1_scientific_no_authority", "siwc_d1_command_scope",
        "siwc_d1_turn_dispatch_mismatch", "siwc_d1_turn_settings_mismatch",
    }
    if isinstance(exc, D1ProtocolError) or type(exc) is ProtocolError and str(exc) in codes:
        return str(exc)
    for category, label in ((TimeoutError, "deadline"), (InterruptedError, "cancelled"), (Disconnected, "stdio_closed"),
                            (ResponseError, "rpc_error"), (ProtocolError, "protocol_error"), (OSError, "io_error")):
        if isinstance(exc, category):
            return label
    return "local_error"
