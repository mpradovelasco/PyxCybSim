"""User/project LLM state outside replaceable installation payloads.

History is explicitly opted in and never request context. Reads never create storage. Failed reads fail
closed rather than reverting privacy defaults. Migrations are explicit writes.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from collections import Counter
from contextlib import ExitStack, contextmanager
from dataclasses import asdict, dataclass, fields, replace
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

from . import contracts as c
from .profiles import decode_contract, encode_contract, reject_secrets
from .research_settings import ResearchSettings, ResearchSettingsError

SCHEMA = 2
HISTORY_SCHEMA = 3
_COMPACTION_POLICY_REVISION = "compaction_policy_revision"
_GENERATION_PREFERENCE_REVISION = "remote_generation_confirmation_revision"
_GENERATION_PREFERENCE = "remote_generation_confirmation"
HISTORY_LIMITS = dict(retention_days=30, conversations=100, total_bytes=32 * 1024 * 1024,
                      record_bytes=1024 * 1024)
HISTORY_INVENTORY_LIMIT = 400


@dataclass(frozen=True)
class HistoryRetentionResult:
    removed_records: int
    removed_temporary_files: int
    remaining_temporary_files: int
    orphan_temporary_files: int
    skipped_records: int
    remaining_temporary_bytes: int


@dataclass(frozen=True, slots=True)
class ConversationSummary:
    """Unverified inventory metadata; Open/reuse validates the full record."""
    conversation_id: str
    project: str | None
    title: str
    created: str
    updated: str
    turn_count: int
    storage_hash: str


def _history_file_identity(name):
    match = re.fullmatch(r"(?:([0-9a-f-]{36})\.json|\.llm-([0-9a-f-]{36})-[A-Za-z0-9_-]{1,64})", name)
    if match is None:
        return None
    identity = match[1] or match[2]
    try:
        if str(UUID(identity)) != identity:
            return None
    except ValueError:
        return None
    return identity, match[2] is not None


def history_scope(project=None):
    """An explicit association, never inferred from the working directory."""
    if project is not None:
        if not Path(project).is_absolute():
            raise StateError("absolute_history_project_required")
        project = str(Path(project).resolve())
    return hashlib.sha256((project or "no-project").encode()).hexdigest(), project


@dataclass(frozen=True)
class HistoryTurn:
    turn_id: str
    request_id: str
    role: str
    text: str
    status: str
    intent: str = "question"
    model: str = ""
    provider: str = ""
    preview_hash: str = ""
    context_hashes: tuple[str, ...] = ()
    requested_model: str = ""
    actual_route: str = ""
    cache_origin: str = ""
    context_locators: tuple[str, ...] = ()


def eligible_completed_pairs(turns):
    """Return eligible adjacent exchanges in the supplied immutable snapshot."""
    identities = Counter(turn.turn_id for turn in turns)
    requests = Counter(turn.request_id for turn in turns)
    return tuple((ordinal, user, answer)
        for ordinal, (user, answer) in enumerate(zip(turns, turns[1:], strict=False))
        if ((user.role, answer.role) == ("user", "assistant")
            and user.status == answer.status == "completed"
            and user.text.strip() and answer.text.strip()
            and user.request_id == answer.request_id and requests[user.request_id] == 2
            and identities[user.turn_id] == identities[answer.turn_id] == 1))


@dataclass(frozen=True)
class Conversation:
    conversation_id: str
    project: str | None
    title: str
    created: str
    updated: str
    turns: tuple[HistoryTurn, ...] = ()
    schema_version: int = 1

    @classmethod
    def new(cls, project=None, title="New conversation"):
        _, project = history_scope(project)
        now = datetime.now(UTC).isoformat()
        return cls(str(uuid4()), project, title, now, now)

    @property
    def revision(self):
        cached = self.__dict__.get("_history_revision")
        if cached is not None:
            return cached
        # Preserve the exact legacy logical hash without a second expanded JSON
        # string. Storage encoding is deliberately absent from the CAS identity.
        payload = {"type": "dict", "schema": 1, "value": _history_values(self)}
        encoder = json.JSONEncoder(sort_keys=True, ensure_ascii=False,
            separators=(",", ":"), allow_nan=False)
        digest = hashlib.sha256()
        for chunk in encoder.iterencode(payload):
            digest.update(chunk.encode("utf-8"))
        revision = digest.hexdigest()
        # Frozen DTOs can still be constructed with caller-owned mutable lists.
        # Memoize only exact immutable values, on this existing record alone.
        if _history_is_immutable(self):
            object.__setattr__(self, "_history_revision", revision)
        return revision


def _history_is_immutable(record):
    if (type(record) is not Conversation or type(record.turns) is not tuple
            or type(record.schema_version) is not int
            or not (record.project is None or type(record.project) is str)
            or any(type(getattr(record, name)) is not str for name in (
                "conversation_id", "title", "created", "updated"))):
        return False
    scalar_fields = tuple(f.name for f in fields(HistoryTurn)
        if f.name not in {"context_hashes", "context_locators"})
    return all(type(turn) is HistoryTurn
        and all(type(getattr(turn, name)) is str for name in scalar_fields)
        and all(type(values) is tuple and all(type(value) is str for value in values)
            for values in (turn.context_hashes, turn.context_locators)) for turn in record.turns)


def _history_values(record):
    """Project immutable fields without deepcopying expanded reference tuples."""
    return {field.name: ([{f.name: getattr(turn, f.name) for f in fields(turn)}
                         for turn in record.turns] if field.name == "turns"
                        else getattr(record, field.name)) for field in fields(record)}


def _dialogue_locator(record, turn):
    return (f"conversation={record.conversation_id}; turn={turn.turn_id}; "
            f"request={turn.request_id}; status=completed")


def _encode_history(record, legacy_turns=frozenset()):
    """Self-contained v2 storage; selected tuples are never inferred from a window."""
    pairs = dict.fromkeys(pair for turn in record.turns
        if turn.turn_id not in legacy_turns and len(turn.context_hashes) == len(turn.context_locators)
        for pair in zip(turn.context_hashes, turn.context_locators, strict=True))
    automatic = {}
    for ordinal, turn in enumerate(record.turns):
        if turn.status == "completed":
            pair = (hashlib.sha256(turn.text.encode("utf-8")).hexdigest(), _dialogue_locator(record, turn))
            if pair in pairs:
                automatic[pair] = ordinal
    ordered = (*automatic, *(pair for pair in pairs if pair not in automatic))
    indices = {pair: index for index, pair in enumerate(ordered)}
    data = {f.name: getattr(record, f.name) for f in fields(record) if f.name != "turns"}
    data.update(schema_version=2, context_encoding="ordered-provenance-v1",
        context_references=[({"turn": automatic[pair], "hash": pair[0]} if pair in automatic
            else {"hash": pair[0], "locator": pair[1]}) for pair in ordered], turns=[])
    for turn in record.turns:
        row = {f.name: getattr(turn, f.name) for f in fields(turn)
               if f.name not in {"context_hashes", "context_locators"}}
        if turn.turn_id in legacy_turns or len(turn.context_hashes) != len(turn.context_locators):
            key = "context_legacy" if turn.turn_id in legacy_turns else "context_opaque"
            row[key] = {"hashes": turn.context_hashes, "locators": turn.context_locators}
        else:
            runs = []
            for pair in zip(turn.context_hashes, turn.context_locators, strict=True):
                index = indices[pair]
                if runs and runs[-1][0] + runs[-1][1] == index:
                    runs[-1][1] += 1
                else:
                    runs.append([index, 1])
            row["context_selection"] = runs
        data["turns"].append(row)
    return data


def _decode_history(data):
    """Return the logical record and explicit compatibility rows; perform no I/O."""
    if not isinstance(data, dict):
        raise StateError("history_unavailable_corrupt_or_newer")
    data = dict(data)
    version = data.get("schema_version")
    if type(version) is not int or version not in {1, 2}:
        raise StateError("history_unavailable_corrupt_or_newer")
    rows = data.pop("turns")
    if not isinstance(rows, list) or len(rows) > 1000:
        raise StateError("invalid_history_record")
    if version == 1:
        turns = tuple(HistoryTurn(**dict(row, context_hashes=tuple(row["context_hashes"]),
            context_locators=tuple(row.get("context_locators", ())))) for row in rows)
        return Conversation(**data, turns=turns), frozenset(t.turn_id for t in turns), True
    if data.pop("context_encoding") != "ordered-provenance-v1":
        raise StateError("history_unavailable_corrupt_or_newer")
    table = data.pop("context_references")
    if not isinstance(table, list) or len(table) > len(rows) * 17:
        raise StateError("invalid_history_provenance")
    data["schema_version"] = 1
    scalar_fields = {f.name for f in fields(HistoryTurn)} - {"context_hashes", "context_locators"}
    modes, base = [], []
    for row in rows:
        modes.append(set(row) - scalar_fields)
        if modes[-1] not in ({"context_selection"}, {"context_opaque"}, {"context_legacy"}):
            raise StateError("invalid_history_provenance")
        if set(row) - modes[-1] != scalar_fields:
            raise StateError("invalid_history_turn")
        base.append(HistoryTurn(**{key: row[key] for key in scalar_fields}))
    record = Conversation(**data, turns=tuple(base))
    resolved, seen = [], set()
    for atom in table:
        if not isinstance(atom, dict) or set(atom) not in ({"turn", "hash"}, {"locator", "hash"}):
            raise StateError("invalid_history_provenance")
        digest = atom["hash"]
        if not isinstance(digest, str) or len(digest) != 64:
            raise StateError("invalid_history_provenance")
        if "turn" in atom:
            ordinal = atom["turn"]
            if type(ordinal) is not int or not 0 <= ordinal < len(base):
                raise StateError("invalid_history_provenance")
            target = base[ordinal]
            if (not isinstance(target.text, str) or target.status != "completed"
                    or hashlib.sha256(target.text.encode("utf-8")).hexdigest() != digest):
                raise StateError("invalid_history_provenance")
            locator = _dialogue_locator(record, target)
            if len(locator) > 4096:
                raise StateError("invalid_history_provenance")
        else:
            locator = atom["locator"]
            if not isinstance(locator, str) or len(locator) > 4096 or locator.startswith("conversation="):
                raise StateError("invalid_history_provenance")
        pair = (digest, locator)
        if pair in seen:
            raise StateError("invalid_history_provenance")
        seen.add(pair)
        resolved.append(pair)
    turns, used, legacy = [], set(), set()
    for ordinal, (turn, row, mode) in enumerate(zip(base, rows, modes, strict=True)):
        key = next(iter(mode))
        if key == "context_selection":
            selections = row[key]
            if not isinstance(selections, list):
                raise StateError("invalid_history_provenance")
            hashes, locators = [], []
            for run in selections:
                if (not isinstance(run, list) or len(run) != 2
                        or any(type(value) is not int for value in run)):
                    raise StateError("invalid_history_provenance")
                start, count = run
                if (not 0 <= start < len(resolved) or not 0 < count <= len(resolved) - start
                        or len(hashes) + count > ordinal + 16):
                    raise StateError("invalid_history_provenance")
                for index in range(start, start + count):
                    digest, locator = resolved[index]
                    hashes.append(digest)
                    locators.append(locator)
                    used.add(index)
        else:
            literal = row[key]
            if (not isinstance(literal, dict) or set(literal) != {"hashes", "locators"}
                    or not isinstance(literal["hashes"], list) or not isinstance(literal["locators"], list)):
                raise StateError("invalid_history_provenance")
            hashes, locators = literal["hashes"], literal["locators"]
            if key == "context_opaque":
                if (max(len(hashes), len(locators)) > 16
                        or any(not isinstance(loc, str) or loc.startswith("conversation=") for loc in locators)):
                    raise StateError("invalid_history_provenance")
            else:
                legacy.add(turn.turn_id)
        turns.append(replace(turn, context_hashes=tuple(hashes), context_locators=tuple(locators)))
    if used != set(range(len(resolved))):
        raise StateError("invalid_history_provenance")
    return replace(record, turns=tuple(turns)), frozenset(legacy), False


def _history_encoded_size(data, limit):
    """Count the unchanged writer's physical bytes, stopping at the real quota."""
    total = 0
    for chunk in json.JSONEncoder(ensure_ascii=False, indent=2, allow_nan=False).iterencode(data):
        total += len(chunk.replace("\n", os.linesep).encode("utf-8"))
        if total > limit:
            raise StateError("history_record_limit")
    return total


def _history_policy():
    return dict(limits=dict(HISTORY_LIMITS), scopes={})


def _validate_history_policy(policy):
    if not isinstance(policy, dict) or set(policy) != {"limits", "scopes"}:
        raise StateError("invalid_history_policy")
    limits = policy["limits"]
    if (not isinstance(limits, dict) or set(limits) != set(HISTORY_LIMITS)
            or any(type(v) is not int or v <= 0 or v > HISTORY_LIMITS[k] for k, v in limits.items())
            or limits["record_bytes"] > limits["total_bytes"]):
        raise StateError("invalid_history_limits")
    if not isinstance(policy["scopes"], dict) or len(policy["scopes"]) > 100:
        raise StateError("invalid_history_scopes")
    for key, item in policy["scopes"].items():
        if (not isinstance(item, dict) or set(item) != {"project", "enabled", "limits"}
                or type(item["enabled"]) is not bool or history_scope(item["project"])[0] != key
                or not isinstance(item["limits"], dict) or set(item["limits"]) != set(limits)
                or any(type(v) is not int or not 0 < v <= limits[k] for k, v in item["limits"].items())):
            raise StateError("invalid_history_scope")


class StateError(RuntimeError):
    pass


@dataclass(frozen=True)
class StateLocations:
    user: Path
    project: Path | None
    installation: Path | None

    @classmethod
    def resolve(cls, *, user_root=None, project_root=None, installation_root=None):
        if installation_root is None:
            from core.config.paths import installation_tree_root
            installation_root = installation_tree_root()
        if user_root is None:
            local = os.environ.get("LOCALAPPDATA")
            user_root = (Path(local) if local else Path.home() / ".local" / "share") / "PyxCybSim" / "llm"
        roots = [p for p in (user_root, project_root, installation_root) if p is not None]
        if any(not Path(p).is_absolute() for p in roots):
            raise StateError("absolute_state_roots_required")
        install = None if installation_root is None else Path(installation_root).resolve()
        user = Path(user_root).resolve()
        project = None if project_root is None else Path(project_root).resolve() / ".pyxcybsim" / "llm"
        if project_root is not None and not Path(project_root).is_dir():
            raise StateError("explicit_existing_project_required")
        if install and any(p.resolve().is_relative_to(install) for p in (user, project) if p is not None):
            raise StateError("state_inside_installation_forbidden")
        if project and (user.is_relative_to(project.resolve()) or project.resolve().is_relative_to(user)):
            raise StateError("state_owners_must_be_separate")
        return cls(user, project, install)

    def root(self, owner):
        if owner is c.StateOwner.USER:
            return self.user
        if owner is c.StateOwner.PROJECT and self.project is not None:
            return self.project
        raise StateError("explicit_user_or_project_required")


def _check_path(root, path, installation):
    if path.resolve() != path.absolute() or root.resolve() != root.absolute():
        raise StateError("linked_state_location_forbidden")
    if not path.resolve().is_relative_to(root.resolve()):
        raise StateError("state_scope_escape")
    if installation and path.resolve().is_relative_to(installation):
        raise StateError("state_inside_installation_forbidden")


@dataclass(frozen=True)
class StoragePermissionReview:
    """Transient reviewed configuration identity; not a reusable execution grant."""

    locations: StateLocations
    requested_profile: str | None
    profile_id: str
    user_hash: str
    project_hash: str
    user_permitted: bool
    profile_permitted: bool
    project_permitted: bool
    effective_permitted: bool
    history_enabled: bool


class StateStore:
    def __init__(self, locations: StateLocations):
        self.locations = locations

    def _path(self, owner):
        root = self.locations.root(owner)
        path = root / "settings.json"
        _check_path(root, path, self.locations.installation)
        return path

    @staticmethod
    def empty(owner):
        if owner is c.StateOwner.USER:
            return {"schema_version": SCHEMA, "profiles": {}, "personas": {}, "references": {},
                    "defaults": {}, "privacy": {"allow_remote": False, "persistent_payloads": False}}
        return {"schema_version": SCHEMA, "selection": {}, "context_policy": {}}

    def read(self, owner):
        path = self._path(owner)
        try:
            data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else self.empty(owner)
        except (OSError, ValueError):
            raise StateError("state_unreadable_or_corrupt") from None
        if not isinstance(data, dict) or type(data.get("schema_version")) is not int:
            raise StateError("unknown_or_newer_schema")
        if data["schema_version"] not in ({SCHEMA, HISTORY_SCHEMA} if owner is c.StateOwner.USER else {SCHEMA}):
            raise StateError("migration_required" if data["schema_version"] == 1 else "unknown_or_newer_schema")
        self._validate(owner, data)
        return data

    @staticmethod
    def _validate(owner, data):
        reject_secrets(data)
        expected = StateStore.empty(owner)
        if owner is c.StateOwner.USER and data.get("schema_version") == HISTORY_SCHEMA:
            expected["history_policy"] = _history_policy()
            _validate_history_policy(data.get("history_policy"))
        fields = set(data)
        if _COMPACTION_POLICY_REVISION in fields:
            revision = data[_COMPACTION_POLICY_REVISION]
            if type(revision) is not int or revision < 0:
                raise StateError("invalid_compaction_policy_revision")
            fields.remove(_COMPACTION_POLICY_REVISION)
        if owner is c.StateOwner.USER and _GENERATION_PREFERENCE_REVISION in fields:
            revision = data[_GENERATION_PREFERENCE_REVISION]
            if type(revision) is not int or revision < 1:
                raise StateError("invalid_remote_generation_confirmation_revision")
            fields.remove(_GENERATION_PREFERENCE_REVISION)
        if owner is c.StateOwner.USER and "research" in fields:
            try:
                ResearchSettings.from_settings(data)
            except ResearchSettingsError as exc:
                raise StateError(str(exc)) from None
            fields.remove("research")
        if fields != set(expected) or data["schema_version"] not in (
                {SCHEMA, HISTORY_SCHEMA} if owner is c.StateOwner.USER else {SCHEMA}):
            raise StateError("invalid_state_schema")
        if any(not isinstance(data[k], dict) for k in fields if k != "schema_version"):
            raise StateError("invalid_state_container")
        if owner is c.StateOwner.USER:
            for category, cls in (("profiles", c.ResolvedProfile), ("personas", c.Persona), ("references", c.CredentialReference)):
                for name, value in data[category].items():
                    if not name or len(name) > 200:
                        raise StateError("invalid_state_identity")
                    decode_contract(cls, value)
            defaults = data["defaults"]
            if (set(defaults) - {"profile", "persona", "compaction_confirmation", _GENERATION_PREFERENCE}
                    or any(not isinstance(v, str) for v in defaults.values())
                    or defaults.get("compaction_confirmation", c.CompactionConfirmation.SESSION) not in c.CompactionConfirmation
                    or StateStore._remote_generation_confirmation(data) not in c.RemoteGenerationConfirmation):
                raise StateError("invalid_defaults")
            if set(data["privacy"]) != {"allow_remote", "persistent_payloads"} or any(type(v) is not bool for v in data["privacy"].values()):
                raise StateError("invalid_privacy_policy")
        else:
            if set(data["selection"]) - {"profile", "persona"} or any(not isinstance(v, str) for v in data["selection"].values()):
                raise StateError("invalid_project_selection")
            if set(data["context_policy"]) - {"allow_remote", "persistent_payloads"} or any(type(v) is not bool for v in data["context_policy"].values()):
                raise StateError("invalid_project_policy")

    @contextmanager
    def _locked(self, owner):
        path = self._path(owner)
        lock = path.with_suffix(".lock")
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            _check_path(path.parent, path, self.locations.installation)
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except OSError:
            raise StateError("state_storage_unavailable_or_locked") from None
        try:
            os.close(fd)
            yield path
        finally:
            lock.unlink(missing_ok=True)

    @staticmethod
    def _write(path, data):
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                             prefix=".llm-" + path.stem + "-", delete=False) as stream:
                temporary = Path(stream.name)
                json.dump(data, stream, ensure_ascii=False, indent=2, allow_nan=False)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, path)
        except OSError:
            raise StateError("state_storage_unavailable") from None
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)

    def save(self, owner, data):
        with self._locked(owner) as path:
            self._write_settings(owner, path, data)

    @staticmethod
    def _compaction_policy_inputs(owner, data):
        if owner is c.StateOwner.PROJECT:
            policy = data["context_policy"]
            return (data["selection"].get("profile"), policy.get("allow_remote", True),
                policy.get("persistent_payloads", True))
        defaults = data["defaults"]
        return (defaults.get("compaction_confirmation", c.CompactionConfirmation.SESSION),
            defaults.get("profile"), data["profiles"], data["privacy"], data["references"])

    def _write_settings(self, owner, path, data, *, research_settings=None):
        """Commit under the owner's write lock, deriving revision from disk only."""
        self._validate(owner, data)
        current = self.read(owner)
        if path.exists() and current["schema_version"] != data["schema_version"]:
            raise StateError("explicit_migration_required")
        data = dict(data)
        if owner is c.StateOwner.USER:
            stored, research_revision = ResearchSettings.from_settings(current)
            if research_settings is not None and research_settings != stored:
                research = {"revision": research_revision + 1, "preferences": research_settings.preferences()}
                pdf_revision = current.get("research", {}).get("pdf_revision", 0)
                if research_settings.pdf_limits != stored.pdf_limits:
                    pdf_revision += 1
                if pdf_revision:
                    research["pdf_revision"] = pdf_revision
                data["research"] = research
            elif research_revision:
                data["research"] = current["research"]
            else:
                data.pop("research", None)
            revision = current.get(_GENERATION_PREFERENCE_REVISION, 0)
            if self._remote_generation_confirmation(data) != self._remote_generation_confirmation(current):
                revision += 1
            if revision:
                data[_GENERATION_PREFERENCE_REVISION] = revision
            else:
                data.pop(_GENERATION_PREFERENCE_REVISION, None)
        revision = current.get(_COMPACTION_POLICY_REVISION, 0)
        if self._compaction_policy_inputs(owner, data) != self._compaction_policy_inputs(owner, current):
            revision += 1
        if revision:
            data[_COMPACTION_POLICY_REVISION] = revision
        else:
            data.pop(_COMPACTION_POLICY_REVISION, None)
        self._write(path, data)
        return data

    def research_configuration(self) -> tuple[ResearchSettings, int]:
        """Read USER preferences and their revision. PROJECT policy remains separate."""
        return ResearchSettings.from_settings(self.read(c.StateOwner.USER))

    def research_settings(self) -> ResearchSettings:
        return self.research_configuration()[0]

    def pdf_configuration(self):
        """Read PDF preferences and the revision of PDF-specific changes."""
        data = self.read(c.StateOwner.USER)
        settings, _ = ResearchSettings.from_settings(data)
        return settings.pdf_limits, data.get("research", {}).get("pdf_revision", 0)

    def set_research_settings(self, value: ResearchSettings, *, expected=None) -> bool:
        """Save preferences under the existing USER lock, without creating a grant."""
        if type(value) is not ResearchSettings:
            raise StateError("invalid_research_settings")
        reject_secrets(asdict(value))
        with self._locked(c.StateOwner.USER) as path:
            data = self.read(c.StateOwner.USER)
            current = ResearchSettings.from_settings(data)
            if expected is not None and expected != current:
                raise StateError("research_settings_changed")
            if current[0] == value:
                return False
            self._write_settings(c.StateOwner.USER, path, data, research_settings=value)
            return True

    def put(self, value, *, known_secrets=()):
        encoded = encode_contract(value, known_secrets=known_secrets)
        category, key = (("profiles", value.profile_id) if isinstance(value, c.ResolvedProfile) else
                         ("personas", value.persona_id) if isinstance(value, c.Persona) else
                         ("references", value.name))
        with self._locked(c.StateOwner.USER) as path:
            data = self.read(c.StateOwner.USER)
            data[category][key] = encoded
            self._write_settings(c.StateOwner.USER, path, data)

    def profile_configuration(self):
        """Read-only optimistic snapshot, including the explicit project restriction."""
        user = self.read(c.StateOwner.USER)
        project = self.read(c.StateOwner.PROJECT) if self.locations.project is not None else None
        return user, project

    def compaction_confirmation(self):
        return self.compaction_policy()[0]

    @staticmethod
    def _remote_generation_confirmation(data):
        return data["defaults"].get(_GENERATION_PREFERENCE, c.RemoteGenerationConfirmation.EACH)

    def remote_generation_confirmation(self):
        return c.RemoteGenerationConfirmation(self._remote_generation_confirmation(self.read(c.StateOwner.USER)))

    def set_remote_generation_confirmation(self, preference: c.RemoteGenerationConfirmation):
        """Save how to ask. No permission is recorded in persistent state."""
        if not isinstance(preference, c.RemoteGenerationConfirmation):
            raise StateError("invalid_remote_generation_confirmation")
        with self._locked(c.StateOwner.USER) as path:
            data = self.read(c.StateOwner.USER)
            if self._remote_generation_confirmation(data) != preference:
                data["defaults"][_GENERATION_PREFERENCE] = preference.value
                self._write_settings(c.StateOwner.USER, path, data)

    def compaction_policy(self) -> tuple[c.CompactionConfirmation, int]:
        """Read mode and durable revision from one authoritative USER snapshot."""
        data = self.read(c.StateOwner.USER)
        mode = data["defaults"].get("compaction_confirmation", c.CompactionConfirmation.SESSION)
        return c.CompactionConfirmation(mode), data.get(_COMPACTION_POLICY_REVISION, 0)

    def strict_compaction_policy(self) -> tuple[c.CompactionConfirmation, c.CompactionPolicyRevisions]:
        """Read USER mode and both revisions without creating settings or locks."""
        mode, user_revision = self.compaction_policy()
        project_revision = None
        if self.locations.project is not None:
            project_revision = self.read(c.StateOwner.PROJECT).get(_COMPACTION_POLICY_REVISION, 0)
            # Bracket the PROJECT read to ensure the USER facts still applied at that read.
            if self.compaction_policy() != (mode, user_revision):
                raise StateError("stale_preparation")
        return mode, c.CompactionPolicyRevisions(user_revision, project_revision)

    def set_compaction_confirmation(self, preference: c.CompactionConfirmation):
        """Update the USER interaction preference under the existing state lock."""
        if not isinstance(preference, c.CompactionConfirmation):
            raise StateError("invalid_compaction_confirmation_preference")
        with self._locked(c.StateOwner.USER) as path:
            data = self.read(c.StateOwner.USER)
            if data["defaults"].get("compaction_confirmation", c.CompactionConfirmation.SESSION) != preference:
                data["defaults"]["compaction_confirmation"] = preference.value
                self._write_settings(c.StateOwner.USER, path, data)

    def change_profile(self, expected, *, value=None, delete_id=None, default_id=None,
                       allow_remote=None, active_id=None):
        """One conditional USER mutation; preserve all unrelated state and PROJECT.

        Deletion refuses known USER/PROJECT/current-session references. Other
        projects cannot be enumerated; their missing selections fail closed.
        """
        from .profiles import validate_profile_routes

        if (not isinstance(expected, tuple) or len(expected) != 2
                or sum(x is not None for x in (value, delete_id, default_id)) != 1
                or allow_remote is not None and type(allow_remote) is not bool):
            raise StateError("invalid_profile_change")
        encoded = None
        if value is not None:
            if not isinstance(value, c.ResolvedProfile) or not c.profile_policy(value).allowed:
                raise StateError("invalid_profile_configuration")
            validate_profile_routes(value)
            encoded = encode_contract(value)
        with ExitStack() as locks:
            path = locks.enter_context(self._locked(c.StateOwner.USER))
            if self.locations.project is not None:
                locks.enter_context(self._locked(c.StateOwner.PROJECT))
            if self.profile_configuration() != expected:
                raise StateError("profile_configuration_changed")
            data, project = self.profile_configuration()
            if value is not None:
                data["profiles"][value.profile_id] = encoded
            elif default_id is not None:
                if default_id not in data["profiles"]:
                    raise StateError("selected_profile_missing")
                data["defaults"]["profile"] = default_id
            else:
                if delete_id not in data["profiles"]:
                    raise StateError("selected_profile_missing")
                if delete_id in (active_id, data["defaults"].get("profile"),
                                 None if project is None else project["selection"].get("profile")):
                    raise StateError("profile_in_use")
                del data["profiles"][delete_id]
            if allow_remote is not None:
                data["privacy"]["allow_remote"] = allow_remote
            data = self._write_settings(c.StateOwner.USER, path, data)
            return data, project  # Committed receipt; no fallible read after commit.

    def review_storage_permissions(self, profile_id=None) -> StoragePermissionReview:
        """Read existing raw flags and bind review to owner, selection and configuration."""
        user = self.read(c.StateOwner.USER)
        project = self.read(c.StateOwner.PROJECT) if self.locations.project is not None else None
        try:
            selected, _ = self.selected_profile(profile_id)
            raw = user["profiles"].get(selected.profile_id)
            if raw is None or raw["profile_id"] != selected.profile_id:
                raise StateError("storage_profile_unavailable")
            history = self.history_policy(None if self.locations.project is None else self.locations.project.parent.parent)
            # Resolution uses the shared resolver. Detect concurrent changes during its reads.
            if user != self.read(c.StateOwner.USER) or (project is not None and project != self.read(c.StateOwner.PROJECT)):
                raise StateError("storage_review_changed")
            return StoragePermissionReview(self.locations, profile_id, selected.profile_id,
                c.contract_hash(user), c.contract_hash(project), user["privacy"]["persistent_payloads"],
                raw["persistent_payloads"], True if project is None else project["context_policy"].get("persistent_payloads", True),
                selected.persistent_payloads, history["enabled"])
        except (KeyError, TypeError, ValueError):
            raise StateError("storage_configuration_unavailable") from None

    def update_storage_permissions(self, review: StoragePermissionReview, *,
                                   user_permitted: bool | None = None,
                                   profile_permitted: bool | None = None) -> StoragePermissionReview:
        """Conditionally update only reviewed USER/profile flags in one existing-owner write.

        None leaves a flag unchanged. Lock order is USER then PROJECT; the latter
        only protects the reviewed restriction, never changes PROJECT settings.
        Settings import/export and conversation revisions are deliberately unused.
        """
        if (not isinstance(review, StoragePermissionReview) or review.locations != self.locations
                or any(value is not None and type(value) is not bool for value in (user_permitted, profile_permitted))):
            raise StateError("storage_review_changed")
        with ExitStack() as locks:
            path = locks.enter_context(self._locked(c.StateOwner.USER))
            if self.locations.project is not None:
                locks.enter_context(self._locked(c.StateOwner.PROJECT))
            if self.review_storage_permissions(review.requested_profile) != review:
                raise StateError("storage_review_changed")
            data = self.read(c.StateOwner.USER)
            if user_permitted is not None:
                data["privacy"]["persistent_payloads"] = user_permitted
            if profile_permitted is not None:
                data["profiles"][review.profile_id]["persistent_payloads"] = profile_permitted
            user_flag = data["privacy"]["persistent_payloads"]
            profile_flag = data["profiles"][review.profile_id]["persistent_payloads"]
            if c.contract_hash(data) != review.user_hash:
                data = self._write_settings(c.StateOwner.USER, path, data)
            # No fallible post-commit read: this receipt reflects the committed flags
            # under both owner locks. Callers refresh effective UI state separately.
            return replace(review, user_hash=c.contract_hash(data), user_permitted=user_flag,
                profile_permitted=profile_flag,
                effective_permitted=user_flag and profile_flag and review.project_permitted)

    def migrate(self, owner, *, target_version=SCHEMA):
        """v1 -> v2 adds defaults/privacy or project context policy; retains source."""
        with self._locked(owner) as path:
            try:
                raw = path.read_bytes()
                old = json.loads(raw)
                version = old.get("schema_version")
                if target_version == HISTORY_SCHEMA and owner is c.StateOwner.USER and version == SCHEMA:
                    self._validate(owner, old)
                    updated = dict(old, schema_version=HISTORY_SCHEMA, history_policy=_history_policy())
                elif target_version == SCHEMA and type(version) is int and version == 1:
                    updated = self.empty(owner)
                    updated.update(old)
                    updated["schema_version"] = SCHEMA
                else:
                    raise StateError("unknown_or_newer_schema")
                self._validate(owner, updated)
                backup = path.with_suffix(f".v{version}.backup.json")
                _check_path(path.parent, backup, self.locations.installation)
                if backup.exists() and backup.read_bytes() != raw:
                    raise StateError("migration_backup_conflict")
                if not backup.exists():
                    with backup.open("xb") as stream:
                        stream.write(raw)
                        stream.flush()
                        os.fsync(stream.fileno())
                self._write(path, updated)
            except (OSError, ValueError, AttributeError):
                raise StateError("migration_failed_original_retained") from None

    def export(self, owner, *, known_secrets=()):
        data = self.read(owner)
        if "history_policy" in data:
            data["history_policy"] = _history_policy()
        reject_secrets(data, known_secrets=known_secrets)
        return json.dumps(data, ensure_ascii=False, sort_keys=True)

    def import_state(self, owner, text, *, known_secrets=()):
        data = json.loads(text)
        reject_secrets(data, known_secrets=known_secrets)
        if "history_policy" in data:
            self._validate(owner, data)
            if self.read(owner)["schema_version"] != HISTORY_SCHEMA:
                raise StateError("explicit_migration_required")
            data["history_policy"] = _history_policy()
        if owner is c.StateOwner.USER and "research" in data:
            self._validate(owner, data)
            value, _ = ResearchSettings.from_settings(data)
            with self._locked(owner) as path:
                self._write_settings(owner, path, data, research_settings=value)
        else:
            self.save(owner, data)

    def delete(self, scope: c.DeletionScope, *, confirmed_scope_hash):
        if not c.deletion_policy(scope, confirmed_scope_hash=confirmed_scope_hash).allowed:
            raise StateError("scoped_deletion_confirmation_required")
        owner = scope.state.owner
        if scope.state.category is c.StateCategory.HISTORY_DRAFTS:
            self._delete_history(scope)
            return
        if owner is c.StateOwner.PROJECT and (self.locations.project is None or
                scope.project != str(self.locations.project.parent.parent)):
            raise StateError("project_deletion_scope_mismatch")
        if scope.state.category is c.StateCategory.CACHE_INDEX:
            from .cache import DiskCache
            if scope.selection_id not in {"generation", "embedding", "index"}:
                raise StateError("unknown_cache_scope")
            DiskCache(self.cache_root(owner), scope=scope.selection_id).clear()
            return
        allowed = ({"profiles", "personas", "defaults", "privacy"} if scope.state.category is c.StateCategory.PROFILES_PERSONAS_PRIVACY
                   else {"references"} if scope.state.category is c.StateCategory.CREDENTIAL_REFERENCES
                   else {"selection", "context_policy"} if scope.state.category is c.StateCategory.PROJECT_SELECTION_CONTEXT else set())
        category, separator, key = scope.selection_id.partition(":")
        if category not in allowed or not separator or not key:
            raise StateError("unknown_deletion_selection")
        with self._locked(owner) as path:
            data = self.read(owner)
            if category == "privacy":
                if key not in data[category]:
                    raise StateError("unknown_privacy_field")
                data[category][key] = False
            else:
                data[category].pop(key, None)
            self._write_settings(owner, path, data)

    def cache_root(self, owner=c.StateOwner.USER):
        root = self.locations.root(owner)
        path = root / "cache"
        _check_path(root, path, self.locations.installation)
        return path

    def history_policy(self, project=None):
        key, project = history_scope(project)
        data = self.read(c.StateOwner.USER)
        policy = data.get("history_policy", _history_policy())
        selected = policy["scopes"].get(key, dict(project=project, enabled=False, limits=policy["limits"]))
        return dict(selected, scope=key, owner="user", root=str(self.locations.user / "history" / "v1" / key),
                    schema=data["schema_version"])

    def configure_history(self, project=None, *, enabled, limits=None):
        key, project = history_scope(project)
        with self._locked(c.StateOwner.USER) as path:
            data = self.read(c.StateOwner.USER)
            if data["schema_version"] != HISTORY_SCHEMA:
                raise StateError("explicit_history_migration_required")
            data["history_policy"]["scopes"][key] = dict(project=project, enabled=enabled,
                limits=dict(limits or data["history_policy"]["limits"]))
            self._write_settings(c.StateOwner.USER, path, data)

    def _history_path(self, project, conversation_id):
        try:
            if str(UUID(conversation_id)) != conversation_id:
                raise ValueError
        except (ValueError, TypeError, AttributeError):
            raise StateError("invalid_conversation_identity") from None
        key, _ = history_scope(project)
        path = self.locations.user / "history" / "v1" / key / (conversation_id + ".json")
        _check_path(self.locations.user, path, self.locations.installation)
        return path

    def read_conversation(self, project, conversation_id, *, include_expired=False):
        record = self._read_conversation(project, conversation_id, include_expired=include_expired)[0]
        # The existing read worker publishes this same immutable record to Qt.
        # Complete its logical digest here so later status/CAS reads are bounded.
        _ = record.revision
        return record

    def _read_conversation(self, project, conversation_id, *, include_expired=False):
        path = self._history_path(project, conversation_id)
        policy = self.history_policy(project)
        try:
            with path.open("rb") as stream:
                raw = stream.read(HISTORY_LIMITS["record_bytes"] + 1)
            if len(raw) > HISTORY_LIMITS["record_bytes"]:
                raise ValueError
            record, legacy_turns, v1 = _decode_history(json.loads(raw))
            if record.project != history_scope(project)[1] or record.conversation_id != conversation_id:
                raise ValueError
            self._validate_conversation(record, legacy=v1, permitted_legacy=legacy_turns)
            age = (datetime.now(UTC) - datetime.fromisoformat(record.updated)).total_seconds()
            if not include_expired and age > policy["limits"]["retention_days"] * 86400:
                raise StateError("history_expired")
            return record, legacy_turns
        except StateError:
            raise
        except (OSError, ValueError, KeyError, TypeError, RecursionError, AttributeError):
            raise StateError("history_unavailable_corrupt_or_newer") from None

    @staticmethod
    def _validate_conversation(record, *, legacy=False, permitted_legacy=frozenset()):
        if (record.schema_version != 1 or type(record.schema_version) is not int
                or not isinstance(record.title, str) or len(record.title) > 200
                or len(record.turns) > 1000 or len({t.turn_id for t in record.turns}) != len(record.turns)):
            raise StateError("invalid_history_record")
        for stamp in (record.created, record.updated):
            if datetime.fromisoformat(stamp).tzinfo is None:
                raise StateError("history_utc_required")
        previous, seen_values, carried = {}, set(), set()
        content_bytes = 0
        metadata = {f.name: getattr(record, f.name) for f in fields(record) if f.name != "turns"}
        reject_secrets(metadata)
        for ordinal, turn in enumerate(record.turns):
            try:
                valid_id = str(UUID(turn.turn_id)) == turn.turn_id
            except (ValueError, TypeError, AttributeError):
                valid_id = False
            if (not valid_id or turn.role not in {"user", "assistant"}
                    or any(not isinstance(v, str) or len(v) > 200000 for v in (
                        turn.request_id, turn.text, turn.status, turn.intent, turn.model, turn.provider, turn.preview_hash,
                        turn.requested_model, turn.actual_route, turn.cache_origin))
                    or len(turn.context_hashes) > len(previous) + 16
                    or any(not isinstance(v, str) or len(v) != 64 for v in turn.context_hashes)
                    or len(turn.context_locators) > len(previous) + 16
                    or any(not isinstance(v, str) or len(v) > 4096 for v in turn.context_locators)):
                raise StateError("invalid_history_turn")
            # Original text/scalars remain literal in either encoding. Repeated
            # provenance is metered by the encoded representation, not expansion.
            for value in (turn.turn_id, turn.request_id, turn.text, turn.status, turn.intent,
                    turn.model, turn.provider, turn.preview_hash, turn.requested_model,
                    turn.actual_route, turn.cache_origin):
                content_bytes += len(value.encode("utf-8"))
                if content_bytes > HISTORY_LIMITS["record_bytes"]:
                    raise StateError("history_record_limit")
                reject_secrets(value)
            for value in (*turn.context_hashes, *turn.context_locators):
                if value not in seen_values:
                    reject_secrets(value)
                    seen_values.add(value)
            if legacy:
                if max(len(turn.context_hashes), len(turn.context_locators)) > 16:
                    StateStore._validate_dialogue_provenance(turn, previous)
            else:
                try:
                    StateStore._validate_current_provenance(record, ordinal, previous)
                except StateError:
                    if turn.turn_id not in permitted_legacy:
                        raise
                    if max(len(turn.context_hashes), len(turn.context_locators)) > 16:
                        StateStore._validate_dialogue_provenance(turn, previous)
                    carried.add(turn.turn_id)
            if turn.status == "completed":
                locator = _dialogue_locator(record, turn)
                previous[locator] = (len(previous), turn, hashlib.sha256(turn.text.encode("utf-8")).hexdigest())
        return frozenset(carried)

    @staticmethod
    def _validate_current_provenance(record, ordinal, previous):
        """Validate automatic references against the referring preparation prefix."""
        turn = record.turns[ordinal]
        automatic = any(locator.startswith("conversation=") for locator in turn.context_locators)
        if len(turn.context_hashes) != len(turn.context_locators):
            if automatic or max(len(turn.context_hashes), len(turn.context_locators)) > 16:
                raise StateError("invalid_history_provenance")
            return
        prefix = ordinal
        if (ordinal and turn.role == "assistant" and record.turns[ordinal - 1].role == "user"
                and record.turns[ordinal - 1].request_id == turn.request_id):
            prefix -= 1
        eligible = {item.turn_id: position + offset
            for position, user, answer in eligible_completed_pairs(record.turns[:prefix])
            for offset, item in enumerate((user, answer))} if automatic else {}
        dialogue, other = [], 0
        for digest, locator in zip(turn.context_hashes, turn.context_locators, strict=True):
            if not locator.startswith("conversation="):
                other += 1
                continue
            entry = previous.get(locator)
            if entry is None or digest != entry[2] or entry[1].turn_id not in eligible:
                raise StateError("invalid_history_provenance")
            dialogue.append((eligible[entry[1].turn_id], entry[1]))
        if (other > 16 or len(dialogue) % 2
                or [entry[0] for entry in dialogue] != sorted({entry[0] for entry in dialogue})):
            raise StateError("invalid_history_provenance")
        for user, answer in zip(dialogue[::2], dialogue[1::2], strict=True):
            if ((user[1].role, answer[1].role) != ("user", "assistant")
                    or user[1].request_id != answer[1].request_id or answer[0] != user[0] + 1):
                raise StateError("invalid_history_provenance")

    @staticmethod
    def _validate_dialogue_provenance(turn, previous):
        """Additional references identify retained dialogue, not extra source slots.

        Legacy records (including hash-only provenance) retain their old domain.
        Extended records use the same exact tuples and disk schema. References
        cannot resolve through an evictable cache or reopen an old source file.
        """
        if len(turn.context_hashes) != len(turn.context_locators):
            raise StateError("invalid_history_provenance")
        dialogue, other = [], 0
        for digest, locator in zip(turn.context_hashes, turn.context_locators, strict=True):
            if not locator.startswith("conversation="):
                other += 1
                continue
            entry = previous.get(locator)
            if entry is None or digest != entry[2]:
                raise StateError("invalid_history_provenance")
            dialogue.append(entry)
        if (other > 16 or len(dialogue) % 2
                or [x[0] for x in dialogue] != sorted({x[0] for x in dialogue})):
            raise StateError("invalid_history_provenance")
        for user, answer in zip(dialogue[::2], dialogue[1::2], strict=True):
            if ((user[1].role, answer[1].role) != ("user", "assistant")
                    or user[1].request_id != answer[1].request_id
                    or answer[0] != user[0] + 1):
                raise StateError("invalid_history_provenance")

    def _conversation_summary(self, project, conversation_id):
        """Bound physical JSON allocation; do not expand dialogue provenance."""
        path = self._history_path(project, conversation_id)
        try:
            with path.open("rb") as stream:
                raw = stream.read(HISTORY_LIMITS["record_bytes"] + 1)
            if len(raw) > HISTORY_LIMITS["record_bytes"]:
                raise ValueError
            data = json.loads(raw)
            if (not isinstance(data, dict) or type(data.get("schema_version")) is not int
                    or data["schema_version"] not in {1, 2}
                    or data.get("conversation_id") != conversation_id
                    or data.get("project") != history_scope(project)[1]
                    or not isinstance(data.get("title"), str) or len(data["title"]) > 200
                    or not isinstance(data.get("turns"), list) or len(data["turns"]) > 1000):
                raise ValueError
            for key in ("created", "updated"):
                if not isinstance(data.get(key), str) or datetime.fromisoformat(data[key]).tzinfo is None:
                    raise ValueError
            age = (datetime.now(UTC) - datetime.fromisoformat(data["updated"])).total_seconds()
            if age > self.history_policy(project)["limits"]["retention_days"] * 86400:
                raise StateError("history_expired")
            return ConversationSummary(conversation_id, data["project"], data["title"],
                data["created"], data["updated"], len(data["turns"]), hashlib.sha256(raw).hexdigest())
        except StateError:
            raise
        except (OSError, ValueError, KeyError, TypeError, RecursionError, AttributeError):
            raise StateError("history_unavailable_corrupt_or_newer") from None

    def list_conversations(self, project=None, *, offset=0, limit=60, query="", summaries=False,
                           cancellation=None):
        """Search title/date within one capped inventory, then page matches.

        summaries=True returns metadata, never validated dialogue or context.
        The legacy full-record return remains available to existing callers.
        """
        if type(offset) is not int or type(limit) is not int or offset < 0 or not 1 <= limit <= 60:
            raise StateError("invalid_history_page")
        if not isinstance(query, str) or len(query) > 200:
            raise StateError("invalid_history_query")
        key, _ = history_scope(project)
        root = self.locations.user / "history" / "v1" / key
        _check_path(self.locations.user, root, self.locations.installation)
        records, diagnostics = [], []
        for index, path in enumerate(root.glob("*.json")):
            if cancellation is not None and cancellation.cancelled:
                raise StateError("history_read_cancelled")
            if index >= HISTORY_LIMITS["conversations"]:
                diagnostics.append("history_inventory_limit")
                break
            try:
                record = (self._conversation_summary(project, path.stem) if summaries else
                          self._read_conversation(project, path.stem)[0])
                if not query or query.casefold() in (record.title + " " + record.updated).casefold():
                    records.append(record)
            except StateError as exc:
                diagnostics.append(str(exc))
        records.sort(key=lambda r: (r.updated, r.conversation_id), reverse=True)
        return tuple(records[offset:offset + limit]), tuple(diagnostics)

    def rename_conversation(self, project, conversation_id, title, *, expected_storage_hash,
                            profile_id=None, cancellation=None):
        """Preserve turns/provenance; reject changes since the reviewed inventory."""
        if not isinstance(title, str) or not title.strip() or len(title) > 200:
            raise StateError("invalid_history_title")
        with self._locked(c.StateOwner.USER):
            summary = self._conversation_summary(project, conversation_id)
            if summary.storage_hash != expected_storage_hash:
                raise StateError("history_revision_changed_or_deleted")
            before = self.read_conversation(project, conversation_id)
        after = replace(before, title=title.strip(), updated=datetime.now(UTC).isoformat())
        self.save_conversation(after, profile_id=profile_id, expected_revision=before.revision,
                               cancellation=cancellation)
        return before, after

    def save_conversation(self, record, *, profile_id=None, expected_revision=None, cancellation=None):
        """Compare-and-swap append; a deleted record cannot be recreated by late work.

        expected_revision=None is explicit creation only. Append workers must carry
        the revision obtained at creation/restoration, never silently retry creation.
        """
        path = self._history_path(record.project, record.conversation_id)
        with self._locked(c.StateOwner.USER):
            policy = self.history_policy(record.project)
            profile, _ = self.selected_profile(profile_id)
            if not policy["enabled"] or not profile.persistent_payloads:
                raise StateError("history_persistence_not_permitted")
            if cancellation is not None and cancellation.cancelled:
                raise StateError("history_save_cancelled")
            exists = path.exists()
            permitted_legacy = frozenset()
            if expected_revision is None:
                if exists:
                    raise StateError("history_creation_conflict")
            else:
                if not exists:
                    raise StateError("history_revision_changed_or_deleted")
                committed, compatibility = self._read_conversation(record.project, record.conversation_id)
                if committed.revision != expected_revision:
                    raise StateError("history_revision_changed_or_deleted")
                prior = {turn.turn_id: turn for turn in committed.turns if turn.turn_id in compatibility}
                permitted_legacy = frozenset(turn.turn_id for turn in record.turns
                    if turn.turn_id in prior and turn == prior[turn.turn_id])
            carried = self._validate_conversation(record, permitted_legacy=permitted_legacy)
            payload = _encode_history(record, carried)
            encoded_size = _history_encoded_size(payload, policy["limits"]["record_bytes"])
            data = self.read(c.StateOwner.USER)
            limits = data["history_policy"]["limits"]
            history_root = self.locations.user / "history" / "v1"
            total = scope_total = 0
            identities = {(path.parent.name, record.conversation_id)}
            for scope_root in self._history_directories(history_root):
                for candidate, identity, _temporary, size in self._history_files(scope_root):
                    identities.add((scope_root.name, identity))
                    if candidate != path:
                        total += size
                        if candidate.parent == path.parent:
                            scope_total += size
                    if len(identities) > limits["conversations"] or total > limits["total_bytes"]:
                        raise StateError("history_quota_review_deletion_required")
            scope_count = sum(scope == path.parent.name for scope, _ in identities)
            if (total + encoded_size > limits["total_bytes"]
                    or scope_count > policy["limits"]["conversations"]
                    or scope_total + encoded_size > policy["limits"]["total_bytes"]):
                raise StateError("history_quota_review_deletion_required")
            revision = record.revision
            path.parent.mkdir(parents=True, exist_ok=True)
            _check_path(self.locations.user, path, self.locations.installation)
            if cancellation is not None and cancellation.cancelled:
                raise StateError("history_save_cancelled")
            self._write(path, payload)
        return revision

    def _history_directories(self, root):
        _check_path(self.locations.user, root, self.locations.installation)
        if not root.exists():
            return
        with os.scandir(root) as entries:
            for index, entry in enumerate(entries):
                if index >= 100:
                    raise StateError("history_inventory_limit")
                if re.fullmatch(r"[0-9a-f]{64}", entry.name):
                    path = Path(entry.path)
                    _check_path(self.locations.user, path, self.locations.installation)
                    if entry.is_symlink() or not entry.is_dir(follow_symlinks=False):
                        raise StateError("unsafe_history_scope")
                    yield path

    def _history_files(self, root):
        """Bounded, nonrecursive inventory of attributable regular payload copies."""
        _check_path(self.locations.user, root, self.locations.installation)
        if not root.exists():
            return ()
        found = []
        with os.scandir(root) as entries:
            for index, entry in enumerate(entries):
                if index >= HISTORY_INVENTORY_LIMIT:
                    raise StateError("history_inventory_limit")
                identity = _history_file_identity(entry.name)
                if identity is None:
                    continue
                path = Path(entry.path)
                _check_path(self.locations.user, path, self.locations.installation)
                if entry.is_symlink() or not entry.is_file(follow_symlinks=False):
                    raise StateError("unsafe_history_payload")
                found.append((path, *identity, entry.stat(follow_symlinks=False).st_size))
        return tuple(sorted(found))

    def history_storage_usage(self, project=None, *, cancellation=None):
        """Read-only bounded physical inventory, using the writer's quota accounting.

        Includes attributable temporary copies and expired records; no payload is
        read, validated, deleted or made eligible for context. Not a reservation.
        """
        policy = self.history_policy(project)
        identities, selected = set(), set()
        total = scope_bytes = temporary = 0
        for root in self._history_directories(self.locations.user / "history" / "v1"):
            for _path, identity, is_temporary, size in self._history_files(root):
                if cancellation is not None and cancellation.cancelled:
                    raise StateError("history_read_cancelled")
                total += size
                temporary += size if is_temporary else 0
                identities.add((root.name, identity))
                if root.name == policy["scope"]:
                    scope_bytes += size
                    selected.add(identity)
        return dict(global_bytes=total, scope_bytes=scope_bytes, temporary_bytes=temporary,
            global_conversations=len(identities), scope_conversations=len(selected))

    def _remove_history_files(self, paths):
        # Remove residues first. On any failure keep the JSON owner for a retry;
        # never report complete deletion when a plaintext residue remains.
        for path in sorted(paths, key=lambda p: (not p.name.startswith(".llm-"), p.name)):
            _check_path(self.locations.user, path, self.locations.installation)
            try:
                path.unlink()
            except OSError:
                remaining = tuple(p.name for p in paths if p.exists() or p.is_symlink())
                raise StateError("history_cleanup_incomplete_remaining=" + ",".join(remaining)) from None

    def history_deletion(self, project=None, conversation_id=None):
        """Return the exact inventory and the existing hash-confirmed deletion DTO."""
        key, project = history_scope(project)
        root = self.locations.user / "history" / "v1" / key
        _check_path(self.locations.user, root, self.locations.installation)
        if conversation_id is not None:
            self._history_path(project, conversation_id)  # Validate before selection.
        paths = [path for path, identity, _, _ in self._history_files(root)
                 if conversation_id is None or identity == conversation_id]
        if conversation_id is not None and not paths:
            raise StateError("history_already_deleted")
        inventory = []
        for path in paths:
            _check_path(self.locations.user, path, self.locations.installation)
            try:
                with path.open("rb") as stream:
                    raw = stream.read(HISTORY_LIMITS["record_bytes"] + 1)
                if len(raw) > HISTORY_LIMITS["record_bytes"]:
                    raise StateError("history_record_limit")
                inventory.append((path.name, len(raw), hashlib.sha256(raw).hexdigest()))
            except FileNotFoundError:
                raise StateError("history_already_deleted") from None
        selection = (f"conversation:{key}:{conversation_id}:" if conversation_id else f"scope:{key}:")
        scope = c.DeletionScope(c.StateContract(c.StateOwner.USER, c.StateCategory.HISTORY_DRAFTS),
                                selection + c.contract_hash(tuple(inventory)), project)
        return scope, tuple(inventory)

    def purge_expired_history(self, project=None, *, details=False):
        """Expire valid owners and residues; orphan age is unknown, so review/delete.

        Detailed results disclose retained copies. Legacy count callers fail closed
        when orphan/corrupt records need review instead of implying full cleanup.
        """
        with self._locked(c.StateOwner.USER):
            policy = self.history_policy(project)
            if not policy["enabled"]:
                raise StateError("history_retention_not_enabled")
            root = self.locations.user / "history" / "v1" / policy["scope"]
            _check_path(self.locations.user, root, self.locations.installation)
            files = self._history_files(root)
            count = removed_temporary = skipped = 0
            for _path, identity, temporary, _ in files:
                if temporary:
                    continue
                try:
                    record = self.read_conversation(project, identity, include_expired=True)
                except StateError:
                    skipped += 1
                    continue  # Corrupt/newer data requires reviewed deletion, never overwrite.
                age = (datetime.now(UTC) - datetime.fromisoformat(record.updated)).total_seconds()
                if age > policy["limits"]["retention_days"] * 86400:
                    owned = [p for p, owner, _, _ in files if owner == identity]
                    self._remove_history_files(owned)
                    removed_temporary += len(owned) - 1
                    count += 1
            remaining = self._history_files(root)
            owners = {owner for _, owner, temporary, _ in remaining if not temporary}
            copies = [(owner, size) for _, owner, temporary, size in remaining if temporary]
            report = HistoryRetentionResult(count, removed_temporary, len(copies),
                sum(owner not in owners for owner, _ in copies), skipped, sum(size for _, size in copies))
            if not details and (report.orphan_temporary_files or skipped):
                raise StateError(f"history_retention_review_required: orphan_copies={report.orphan_temporary_files}; "
                    f"skipped_records={skipped}; removed_records={count}")
            return report if details else count

    def _delete_history(self, scope):
        if scope.state.owner is not c.StateOwner.USER:
            raise StateError("history_user_owner_required")
        parts = scope.selection_id.split(":")
        if len(parts) not in {3, 4} or parts[0] not in {"scope", "conversation"}:
            raise StateError("unknown_history_deletion")
        if (parts[0] == "scope") != (len(parts) == 3):
            raise StateError("unknown_history_deletion")
        with self._locked(c.StateOwner.USER):
            current, inventory = self.history_deletion(scope.project, parts[2] if len(parts) == 4 else None)
            if current != scope:
                raise StateError("history_inventory_changed_review_again")
            root = self.locations.user / "history" / "v1" / history_scope(scope.project)[0]
            self._remove_history_files([root / filename for filename, _, _ in inventory])

    def resolve(self, *, shipped, request=None):
        from .profiles import resolve_profile
        user = self.read(c.StateOwner.USER)
        project = self.read(c.StateOwner.PROJECT) if self.locations.project is not None else None
        def selected(selection):
            name = selection.get("profile")
            if name is None:
                return None
            if name not in user["profiles"]:
                raise StateError("selected_profile_missing")
            return decode_contract(c.ResolvedProfile, user["profiles"][name])
        privacy = user["privacy"]
        policy = {} if project is None else project["context_policy"]
        return resolve_profile(shipped=shipped, user=selected(user["defaults"]),
            project=None if project is None else selected(project["selection"]), request=request,
            project_selected=project is not None,
            allow_remote=privacy["allow_remote"] and policy.get("allow_remote", True),
            allow_persistence=privacy["persistent_payloads"] and policy.get("persistent_payloads", True))

    def selected_profile(self, profile_id=None):
        """Load configured selection; unconfigured shipped default cannot execute."""
        request = None
        if profile_id is not None:
            data = self.read(c.StateOwner.USER)
            if profile_id not in data["profiles"]:
                raise StateError("selected_profile_missing")
            request = decode_contract(c.ResolvedProfile, data["profiles"][profile_id])
        unconfigured = c.ResolvedProfile("unconfigured", "1", c.ProfileKind.LOCAL, None, None)
        return self.resolve(shipped=unconfigured, request=request)
