"""User/project LLM state outside replaceable installation payloads.

No history or draft persistence. Reads never create storage. Failed reads fail
closed rather than reverting privacy defaults. Migrations are explicit writes.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
import json
import os
from pathlib import Path
import tempfile

from . import contracts as c
from .profiles import decode_contract, encode_contract, reject_secrets

SCHEMA = 2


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
        if data["schema_version"] != SCHEMA:
            raise StateError("migration_required" if data["schema_version"] == 1 else "unknown_or_newer_schema")
        self._validate(owner, data)
        return data

    @staticmethod
    def _validate(owner, data):
        reject_secrets(data)
        expected = StateStore.empty(owner)
        if set(data) != set(expected) or data["schema_version"] != SCHEMA:
            raise StateError("invalid_state_schema")
        if any(not isinstance(data[k], dict) for k in data if k != "schema_version"):
            raise StateError("invalid_state_container")
        if owner is c.StateOwner.USER:
            for category, cls in (("profiles", c.ResolvedProfile), ("personas", c.Persona), ("references", c.CredentialReference)):
                for name, value in data[category].items():
                    if not name or len(name) > 200:
                        raise StateError("invalid_state_identity")
                    decode_contract(cls, value)
            if set(data["defaults"]) - {"profile", "persona"} or any(not isinstance(v, str) for v in data["defaults"].values()):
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
                                             prefix=".llm-", delete=False) as stream:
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
        self._validate(owner, data)
        with self._locked(owner) as path:
            # Refuse to overwrite corrupt/newer state implicitly.
            if path.exists():
                self.read(owner)
            self._write(path, data)

    def put(self, value, *, known_secrets=()):
        encoded = encode_contract(value, known_secrets=known_secrets)
        category, key = (("profiles", value.profile_id) if isinstance(value, c.ResolvedProfile) else
                         ("personas", value.persona_id) if isinstance(value, c.Persona) else
                         ("references", value.name))
        with self._locked(c.StateOwner.USER) as path:
            data = self.read(c.StateOwner.USER)
            data[category][key] = encoded
            self._validate(c.StateOwner.USER, data)
            self._write(path, data)

    def migrate(self, owner):
        """v1 -> v2 adds defaults/privacy or project context policy; retains source."""
        with self._locked(owner) as path:
            try:
                raw = path.read_bytes()
                old = json.loads(raw)
                version = old.get("schema_version")
                if type(version) is not int or version != 1:
                    raise StateError("unknown_or_newer_schema")
                updated = self.empty(owner)
                updated.update(old)
                updated["schema_version"] = SCHEMA
                self._validate(owner, updated)
                backup = path.with_suffix(".v1.backup.json")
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
        reject_secrets(data, known_secrets=known_secrets)
        return json.dumps(data, ensure_ascii=False, sort_keys=True)

    def import_state(self, owner, text, *, known_secrets=()):
        data = json.loads(text)
        reject_secrets(data, known_secrets=known_secrets)
        self.save(owner, data)

    def delete(self, scope: c.DeletionScope, *, confirmed_scope_hash):
        if not c.deletion_policy(scope, confirmed_scope_hash=confirmed_scope_hash).allowed:
            raise StateError("scoped_deletion_confirmation_required")
        owner = scope.state.owner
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
            self._validate(owner, data)
            self._write(path, data)

    def cache_root(self, owner=c.StateOwner.USER):
        root = self.locations.root(owner)
        path = root / "cache"
        _check_path(root, path, self.locations.installation)
        return path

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
