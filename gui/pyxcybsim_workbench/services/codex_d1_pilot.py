"""Scope and in-memory POST review for the single external D1 pilot."""

from concurrent.futures import Future, InvalidStateError
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass, field
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
from queue import Full, Queue
from re import fullmatch
from time import monotonic
from xml.etree import ElementTree

from core.llm._codex_frames import ProtocolError
from core.llm.siwc import Account, CredentialStore, RegisteredAccount, SignInWithChatGPT

from . import a1_windows_files as files
from .codex_d1_content import D1Post
from .codex_response_protocol import D1ProtocolError, strict_json
from .codex_windows_scope import WindowsProjectScope


MODEL = "gpt-6.1-sol"
DESTINATION = "https://api.openai.com/v1/responses"
EXPERIMENT = Path("experiments/tutorial/specchap/01_lti_fixed_dose_datasets.experimentspec")
MODULE = Path("models/models_py/two_comp_depot_working_copy.py")
README = Path("README.md")
SOURCES = (
    (MODULE.with_suffix(".modelspec"), "9ebdd1cbfb4e0f63343f3c14ef4dca1278c38e1d1b1a1c1902e1a59849879b06"),
    (EXPERIMENT, "b2beafed12f132f545736d197fc64fa92e73d24990fb84c3fc9fcafd11d503f6"),
    (MODULE, "0bb618c2148a2e70545d670aee199a0bcf62015285e1cca6e43d0cdbe7da8d6d"),
    (Path("pyproject.toml"), "504c3a2cf0aee663b06d114ae845448b448122dfd50b30b9aa058a839abdb6aa"),
)
CONFIG = Path(".pyxcybsim/config.json")
PROVENANCE = Path(".pyxcybsim/working_copy.json")
_CONTROLS = {README, CONFIG, PROVENANCE}
_CONFIG_SHA256 = "8b9ed20a6e8a01fd951253c33b3be3b7805c306c2d16d1c462df011525877e26"
MAX_POST = 512 * 1024
_POST_FIELDS = {
    "client_metadata", "include", "input", "instructions", "model", "parallel_tool_calls",
    "prompt_cache_key", "reasoning", "store", "stream", "text", "tool_choice", "tools",
}
_INPUT_TYPES = {
    "additional_tools", "message", "reasoning", "function_call", "function_call_output",
    "custom_tool_call", "custom_tool_call_output",
}
_OPAQUE_FIELDS = {"encrypted_content", "file_id", "file_data", "audio", "image_url", "url", "previous_response_id"}


@dataclass(frozen=True)
class PostReview:
    text: str = field(repr=False)
    digest: str
    deadline: float
    kind: str = "post"
    decision: Future = field(default_factory=Future, repr=False, compare=False)
    revisions: tuple[str, str] | None = field(default=None, repr=False)
    redacted_reasoning: int = 0

    def resolve(self, allowed):
        try:
            self.decision.set_result(self.digest if allowed else None)
        except InvalidStateError:
            pass


@dataclass(frozen=True)
class D1TurnRequirements:
    """Turn settings fixed by the supervisor before installed Workbench starts."""

    effort: str
    replay_reasoning: bool
    review_posts: bool

    def __post_init__(self):
        if (type(self.effort) is not str or self.effort not in ("none", "minimal", "low", "medium", "high", "xhigh", "max", "ultra")
                or type(self.replay_reasoning) is not bool or type(self.review_posts) is not bool):
            raise ValueError("siwc_d1_authority_invalid")

    @classmethod
    def from_authority(cls, settings):
        if type(settings) is not dict or settings.keys() != {"effort", "replay_reasoning", "review_posts"}:
            raise ValueError("siwc_d1_authority_invalid")
        return cls(**settings)


@dataclass(frozen=True)
class D1Provision:
    """Local authority prepared before a Workbench process receives credentials."""

    scope: WindowsProjectScope
    task_sha256: str
    actor_sid: str
    scientific_sid: str
    agents_sha256: str | None = None
    turn_requirements: D1TurnRequirements | None = field(default=None, kw_only=True)

    def __post_init__(self):
        if (not isinstance(self.scope, WindowsProjectScope) or self.scope.dependencies or not self.scope.excluded
                or self.turn_requirements is not None and type(self.turn_requirements) is not D1TurnRequirements
                or self.actor_sid == self.scientific_sid
                or not all(fullmatch(r"S-1-5-21-(?:[0-9]+-){3}[0-9]+", sid)
                           for sid in (self.actor_sid, self.scientific_sid))
                or not all(fullmatch(r"[0-9a-f]{64}", digest) for digest in
                           (self.task_sha256,
                            self.agents_sha256 if self.agents_sha256 is not None else self.task_sha256))):
            raise ValueError("siwc_d1_invalid_admission")

    @property
    def root(self):
        return self.scope.project

    @property
    def inventory(self):
        return SOURCES if self.agents_sha256 is None else (*SOURCES, (Path("AGENTS.md"), self.agents_sha256))

    def require_task(self, text):
        if sha256(text.encode("utf-8")).hexdigest() != self.task_sha256:
            raise ProtocolError("siwc_d1_task_not_authorized")

    def require_turn_settings(self, consent, effort, *, ephemeral):
        expected = self.turn_requirements
        if expected is not None and (
            ephemeral is not True or effort != expected.effort or consent.replay_reasoning is not expected.replay_reasoning
            or consent.review_posts is not expected.review_posts
        ):
            raise ProtocolError("siwc_d1_turn_settings_mismatch")

    def validate_post(self, request, body, *, effort, task, instructions, bearer, defer_reasoning_proof=False):
        reasoning = request.get("reasoning")
        if (len(body) > MAX_POST or set(request) - _POST_FIELDS
                or type(reasoning) is not dict or reasoning.get("effort") != effort
                or body.startswith(b"\xef\xbb\xbf")):
            raise ProtocolError("siwc_d1_post_shape")
        users, developers = [], []
        direct_items = set()
        for item in request["input"]:
            kind = item.get("type") if type(item) is dict else item
            if type(item) is not dict or type(kind) is not str or kind not in _INPUT_TYPES:
                raise D1ProtocolError("siwc_d1_post_input_type", "actor_echo", "request", "type", kind)
            direct_items.add(id(item))
            if kind == "message":
                role = item.get("role")
                content = item.get("content")
                if (role not in ("developer", "assistant", "user") or type(content) is not list
                        or any(type(block) is not dict or block.get("type") not in ("input_text", "output_text")
                               or type(block.get("text")) is not str for block in content)):
                    raise ProtocolError("siwc_d1_post_message_type")
                if role == "user":
                    users.extend(block["text"] for block in content)
                elif role == "developer":
                    developers.extend(block["text"] for block in content)
        if (not users or users[-1] != task or len(users) > 2
                or instructions and not any(instructions in text for text in developers)):
            raise ProtocolError("siwc_d1_post_context_mismatch")
        if len(users) == 2:
            context = users[0]
            if not context.startswith("<environment_context>") or "<!" in context:
                raise ProtocolError("siwc_d1_post_context_mismatch")
            try:
                environment = ElementTree.fromstring(context)
                tags = [item.tag for item in environment]
                if (Path(environment.findtext("cwd", "")) != self.root
                        or environment.findtext("shell") != "powershell"
                        or [Path(item.text) for item in environment.findall("filesystem/workspace_roots/root")]
                        != [self.root]
                        or len(tags) != len(set(tags))
                        or set(tags) - {"cwd", "shell", "current_date", "timezone", "filesystem"}):
                    raise ValueError()
            except (ElementTree.ParseError, ValueError, TypeError) as exc:
                raise ProtocolError("siwc_d1_post_context_mismatch") from exc

        values = [request]
        while values:
            item = values.pop()
            if type(item) is dict:
                opaque = item.keys() & _OPAQUE_FIELDS
                if "encrypted_content" in opaque and id(item) in direct_items:
                    kind, encrypted = item["type"], item["encrypted_content"]
                    model_output = kind in ("reasoning", "function_call") or (
                        kind == "message" and item.get("role") == "assistant")
                    needs_proof = defer_reasoning_proof and kind == "reasoning" and type(encrypted) is str and bool(encrypted)
                    if (encrypted is None and model_output) or needs_proof:
                        opaque.remove("encrypted_content")
                if opaque or item.get("type") in (
                    "input_image", "input_file", "input_audio", "item_reference"
                ):
                    raise ProtocolError("siwc_d1_post_opaque_content")
                values.extend(item.keys())
                values.extend(item.values())
            elif type(item) is list:
                values.extend(item)
            elif isinstance(item, str):
                if bearer in item or any(not ch.isprintable() and ch not in "\r\n\t" for ch in item):
                    raise ProtocolError("siwc_d1_post_unreviewable_content")
            elif type(item) is float and not isfinite(item):
                raise ProtocolError("siwc_d1_post_unreviewable_content")

    def validate_projected_post(self, post, **policy):
        if type(post) is not D1Post:
            raise ProtocolError("siwc_post_body_not_approved")
        post.content.verify_post(post)
        self.validate_post(strict_json(post.body.decode("utf-8")), post.body, **policy,
                           defer_reasoning_proof=post.replayed_reasoning_items > 0)

    @contextmanager
    def pinned_inputs(self, *, pin_readme=True):
        """Verify and hold the admitted declarations and generated Python revision."""
        from .installed_example_service import _source_receipt, installed_example_sources

        expected = {**dict(self.inventory), CONFIG: _CONFIG_SHA256}
        allowed = set(expected) | _CONTROLS
        directories = {parent for path in allowed for parent in path.parents}
        with ExitStack() as stack:
            def read(relative):
                source = self.root / relative
                fd = stack.enter_context(files.open_revision(source))
                files.require_plain_file(fd)
                return files.read_revision(source, fd, 128 * 1024)[1]

            stack.enter_context(files.pinned_directories(self.root))
            pending = [self.root]
            while pending:
                for entry in pending.pop().iterdir():
                    relative = entry.relative_to(self.root)
                    if entry.is_symlink() or entry.is_junction():
                        raise ProtocolError("siwc_d1_unexpected_project_entry")
                    if relative == Path(".git") and self.scope.git_metadata and entry.is_dir():
                        continue
                    if entry.is_dir() and relative in directories:
                        stack.enter_context(files.pinned_directories(entry))
                        pending.append(entry)
                    elif relative not in allowed or not entry.is_file():
                        raise ProtocolError("siwc_d1_unexpected_project_entry")
            for relative, digest in expected.items():
                if sha256(read(relative)).hexdigest() != digest:
                    raise ProtocolError("siwc_d1_source_changed")
            masters = installed_example_sources()
            if masters is None:
                raise ProtocolError("siwc_d1_working_copy_required")
            receipt = {
                "model": _source_receipt(masters.model, masters.model.read_bytes(), MODULE.with_suffix(".modelspec")),
                "experiment": _source_receipt(masters.experiment, masters.experiment.read_bytes(), EXPERIMENT),
            }
            if read(PROVENANCE) != (json.dumps(receipt, indent=2) + "\n").encode("utf-8").replace(b"\n", b"\r\n"):
                raise ProtocolError("siwc_d1_working_copy_receipt_changed")
            if pin_readme and (self.root / README).exists():
                read(README)
            yield


@dataclass(frozen=True, kw_only=True)
class D1Admission(D1Provision):
    """The live authority marker for one verified account and Workbench session."""

    _auth: SignInWithChatGPT = field(repr=False, compare=False)
    _store: CredentialStore = field(repr=False, compare=False)
    _host_id: str = field(repr=False)
    _registration: str = field(repr=False)
    _identity: RegisteredAccount = field(repr=False)
    reviews: Queue = field(default_factory=lambda: Queue(1), repr=False, compare=False, init=False)

    @classmethod
    def bind(cls, provision: D1Provision, auth: SignInWithChatGPT, account: Account):
        if (type(provision) is not D1Provision or not isinstance(auth, SignInWithChatGPT)
                or not auth.installed_pilot or not isinstance(auth.store, CredentialStore)
                or auth.store.path is not None or auth.store.persistent_host_id is None
                or type(account) is not Account or not account.plan_enabled
                or auth.store.account(account.registration) != account):
            raise ProtocolError("siwc_d1_account_not_authorized")
        return cls(provision.scope, provision.task_sha256, provision.actor_sid, provision.scientific_sid,
                   provision.agents_sha256, turn_requirements=provision.turn_requirements,
                   _auth=auth, _store=auth.store, _host_id=auth.store.host_id(),
                   _registration=account.registration, _identity=RegisteredAccount.from_account(account))

    def require_session(self, auth, registration):
        if (auth is not self._auth or auth.store is not self._store or registration != self._registration
                or auth.store.host_id() != self._host_id):
            raise ProtocolError("siwc_d1_account_not_authorized")
        account = auth.store.account(registration)
        self.require_account(account)
        return account

    def require_account(self, account):
        if (account is None or not account.plan_enabled or account.registration != self._registration
                or not self._identity.matches(account.client_id, account.subject)):
            raise ProtocolError("siwc_d1_account_not_authorized")

    def review(self, body, *, cancelled, timeout=60, kind="post", revisions=None):
        if cancelled():
            raise ProtocolError("siwc_d1_post_cancelled")
        preview = body.decode("utf-8")
        hidden = 0
        if kind == "post":
            request = strict_json(preview)
            for item in request.get("input", []):
                if item.get("type") == "reasoning" and item.get("encrypted_content") is not None:
                    item["encrypted_content"] = "[sealed reasoning]"
                    hidden += 1
            if hidden:
                preview = json.dumps(request, ensure_ascii=True, separators=(",", ":"))
        proposal = PostReview(preview, sha256(body).hexdigest(), monotonic() + timeout, kind,
                              revisions=revisions, redacted_reasoning=hidden)
        try:
            self.reviews.put_nowait(proposal)
        except Full as exc:
            raise ProtocolError("siwc_d1_post_review_busy") from exc
        try:
            while not cancelled() and monotonic() < proposal.deadline:
                try:
                    digest = proposal.decision.result(timeout=0.05)
                except TimeoutError:
                    continue
                if digest != proposal.digest:
                    raise ProtocolError("siwc_d1_post_declined")
                return digest
            raise ProtocolError("siwc_d1_post_cancelled" if cancelled() else "siwc_d1_review_deadline")
        finally:
            proposal.decision.cancel()
