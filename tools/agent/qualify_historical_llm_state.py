"""Generate and exercise historical LLM state using two verified source trees.

The seed command runs the historical implementation from a temporary Git export.
The verify command runs with the embedded interpreter supplied by the candidate.
Both commands work exclusively with synthetic paths and values.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path
from unittest.mock import patch

BASELINE = "710bcd580cb93794e0705d5001d97353383e60ff"
HISTORICAL_HASHES = {
    "core/llm/state.py": "46cd7e845b2fc9416d23fbcb968b0faa1bc280e51b2e1a39a6d88c82941c4165",
    "core/llm/contracts.py": "372baa429eb52cb2a30b32a32033ad6904ddf1f6dbfb5e45bd6ac0d6b0a37cee",
    "core/llm/providers/base.py": "b8faf4937e25548ee6a81b9b535c87218ae67a8bd9da55a6c8c3e73a355eaeab",
}
PROFILE = "historical-local"
PERSONA = "historical-persona"
REFERENCE = "PYXCYBSIM_L7_MIGRATION_TEST_REFERENCE"
SECRET = "synthetic-L7-excluded-value"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def state_api(source: Path):
    from core.llm import contracts, state

    for module in (contracts, state):
        origin = Path(module.__file__).resolve()
        if not origin.is_relative_to(source):
            raise RuntimeError(f"Foreign state implementation: {origin}")
    return contracts, state


def historical_api(source: Path):
    expected = {source / name: checksum for name, checksum in HISTORICAL_HASHES.items()}
    for path, checksum in expected.items():
        if path.resolve() != path or not path.is_file() or digest(path) != checksum:
            raise RuntimeError(f"Historical source does not match {BASELINE}: {path.relative_to(source)}")

    c, state = state_api(source)
    from core.llm.providers import base

    loaded = {Path(module.__file__).resolve() for module in (c, state, base)}
    if loaded != set(expected):
        raise RuntimeError("Historical imports do not resolve to the verified source files")
    return c, state


def make_store(work: Path, state, candidate: Path | None = None):
    return state.StateStore(state.StateLocations.resolve(
        user_root=work / "user", project_root=work / "project",
        installation_root=candidate or work / "installation",
    ))


def seed(work: Path, source: Path) -> dict:
    c, state = historical_api(source)
    from core.llm.providers.base import capabilities

    if state.SCHEMA != 2:
        raise RuntimeError("Historical source does not write schema 2")
    work.mkdir()
    (work / "project").mkdir()
    store = make_store(work, state)
    locality = c.RuntimeIdentity(
        "fixture", "1", "http://127.0.0.1:17099", c.Locality.LOCAL, "test loopback", True,
    )
    route = c.RouteIdentity(c.Operation.GENERATION, c.ProviderIdentity("local", "1", "chat/completions"),
                            locality, c.ModelIdentity("historical-model"), capabilities("local"))
    store.put(c.ResolvedProfile(PROFILE, "1", c.ProfileKind.LOCAL, route, None))
    store.put(c.Persona(PERSONA, "1", "Historical L7 fixture", "Use the selected record.",
                        (c.Intent.QUESTION,), "explicit", "review",
                        c.Provenance("PyxCybSim fixture", "L7 migration", "0" * 64)))
    store.put(c.CredentialReference(c.CredentialStore.ENVIRONMENT, REFERENCE), known_secrets=(SECRET,))
    user = store.read(c.StateOwner.USER)
    user["defaults"].update(profile=PROFILE, persona=PERSONA)
    store.save(c.StateOwner.USER, user)
    project = store.read(c.StateOwner.PROJECT)
    project["selection"].update(profile=PROFILE, persona=PERSONA)
    project["context_policy"].update(allow_remote=False, persistent_payloads=False)
    store.save(c.StateOwner.PROJECT, project)
    assert SECRET not in store.export(c.StateOwner.USER, known_secrets=(SECRET,))
    return {"historical_revision": BASELINE, "historical_schema": state.SCHEMA,
            "files": snapshot(work), "historical_source_sha256": HISTORICAL_HASHES}


def snapshot(work: Path) -> dict:
    return {p.relative_to(work).as_posix(): digest(p) for p in sorted(work.rglob("settings.json"))}


def verify_restored(work: Path, source: Path, seed_receipt: Path) -> dict:
    c, state = historical_api(source)
    receipt = json.loads(seed_receipt.read_text(encoding="utf-8"))
    assert receipt["historical_revision"] == BASELINE
    assert receipt["historical_source_sha256"] == HISTORICAL_HASHES
    assert state.SCHEMA == receipt["historical_schema"] == 2
    assert snapshot(work) == receipt["files"]
    store = make_store(work, state)
    profile, _ = store.selected_profile()
    assert profile.profile_id == PROFILE
    assert store.read(c.StateOwner.USER)["defaults"] == {"profile": PROFILE, "persona": PERSONA}
    assert store.read(c.StateOwner.PROJECT)["selection"] == {"profile": PROFILE, "persona": PERSONA}
    assert SECRET not in store.export(c.StateOwner.USER, known_secrets=(SECRET,))
    return {"historical_revision": BASELINE, "restored_files": receipt["files"],
            "historical_consumer_schema": state.SCHEMA, "profile": profile.profile_id,
            "historical_source_sha256": HISTORICAL_HASHES}


def verify(work: Path, seed_receipt: Path, candidate: Path) -> dict:
    assert sys.flags.isolated and sys.dont_write_bytecode
    assert Path(sys.executable).resolve() == candidate / "python" / "python.exe"
    assert (candidate / "BUILD-PROVENANCE.json").is_file()
    assert not Path.cwd().is_relative_to(candidate) and not work.is_relative_to(candidate)
    c, state = state_api(candidate / "app")
    receipt = json.loads(seed_receipt.read_text(encoding="utf-8"))
    assert receipt["historical_revision"] == BASELINE and receipt["historical_schema"] == 2
    assert receipt["historical_source_sha256"] == HISTORICAL_HASHES
    assert snapshot(work) == receipt["files"] and state.HISTORY_SCHEMA == 3
    store = make_store(work, state, candidate)
    user_file = store.locations.user / "settings.json"
    project_file = store.locations.project / "settings.json"
    backup_file = user_file.with_suffix(".v2.backup.json")
    original_user = user_file.read_bytes()
    original_project = project_file.read_bytes()
    original_profile, _ = store.selected_profile()
    assert original_profile.profile_id == PROFILE

    # Force failure only at final replacement. The historical bytes and the
    # exact backup must survive. A fresh instance then retries via the real API.
    def refuse_replacement(*_):
        raise OSError("simulated atomic replacement failure")

    with patch.object(state.os, "replace", refuse_replacement):
        try:
            store.migrate(c.StateOwner.USER, target_version=3)
        except state.StateError as exc:
            assert str(exc)
        else:
            raise AssertionError("Simulated migration failure went undetected")
    assert user_file.read_bytes() == original_user == backup_file.read_bytes()
    assert not user_file.with_suffix(".lock").exists()
    assert not list(user_file.parent.glob(".llm-settings-*"))

    store = make_store(work, state, candidate)
    store.migrate(c.StateOwner.USER, target_version=3)
    assert backup_file.read_bytes() == original_user
    assert project_file.read_bytes() == original_project
    new = store.read(c.StateOwner.USER)
    assert new.pop("schema_version") == 3
    new.pop("history_policy")
    old = json.loads(original_user)
    old.pop("schema_version")
    assert new == old
    assert not store.history_policy()["enabled"]
    assert store.selected_profile()[0] == original_profile
    export = store.export(c.StateOwner.USER, known_secrets=(SECRET,))
    assert REFERENCE in export and SECRET not in export
    with patch.dict("os.environ", {REFERENCE: SECRET}):
        assert SECRET not in store.export(c.StateOwner.USER, known_secrets=(SECRET,))

    # Restore to a separate disposable owner. The historical verifier can
    # then read these bytes with the original implementation again.
    restored = work / "restore"
    restored.mkdir()
    (restored / "project").mkdir()
    rollback_store = make_store(restored, state, candidate)
    rollback_store.locations.user.mkdir()
    rollback_store.locations.project.mkdir(parents=True)
    restored_user = rollback_store.locations.user / "settings.json"
    shutil.copyfile(backup_file, restored_user)
    shutil.copyfile(project_file, rollback_store.locations.project / "settings.json")
    assert restored_user.read_bytes() == original_user
    assert rollback_store.read(c.StateOwner.USER)["schema_version"] == 2
    assert rollback_store.selected_profile()[0] == original_profile
    return {"candidate_provenance_sha256": digest(candidate / "BUILD-PROVENANCE.json"),
            "candidate_interpreter": str(Path(sys.executable).resolve()),
            "historical_revision": BASELINE, "user_schema": 3, "project_schema": 2,
            "historical_input_sha256": receipt["files"], "backup_sha256": digest(backup_file),
            "migrated_user_sha256": digest(user_file), "policy_default_off": True,
            "atomic_failure_retained_source": True, "retry_succeeded": True,
            "rollback_profile_and_bytes_preserved": True, "secret_free_export": True}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for action in ("seed", "verify", "verify-restored"):
        command = sub.add_parser(action)
        command.add_argument("--work", required=True, type=Path)
        command.add_argument("--report", required=True, type=Path)
        command.add_argument("--candidate" if action == "verify" else "--source", required=True, type=Path)
        if action != "seed":
            command.add_argument("--seed-receipt", required=True, type=Path)
    args = parser.parse_args()
    work = args.work.resolve()
    if args.action in ("seed", "verify-restored"):
        source = args.source.resolve()
        # The seed command is deliberately bound to the isolated Git export.
        # There is no historical source projected into the current package.
        assert Path.cwd().resolve() == source
        if args.action == "seed":
            result = seed(work, source)
        else:
            result = verify_restored(work, source, args.seed_receipt.resolve())
    else:
        result = verify(work, args.seed_receipt.resolve(), args.candidate.resolve())
    with args.report.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2)
        handle.write("\n")
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
