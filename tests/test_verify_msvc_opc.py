from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

import pytest

from tools.agent import verify_msvc_opc as verifier
from tools.agent._common import AgentToolError

pytestmark = pytest.mark.sandbox


def ordinary_package(path: Path) -> Path:
    with ZipFile(path, "w") as package:
        package.writestr("manifest.json", '{"id":"ordinary-fixture"}')
        package.writestr("Contents/build-input.txt", "ordinary fixture, no executable")
    return path


def test_archive_inspection_only_describes_ordinary_parts(tmp_path):
    package = ordinary_package(tmp_path / "payload.vsix")
    before = package.read_bytes()
    observed = verifier.inspect_archive(package)
    assert observed["entry_count"] == 2
    assert observed["consumable_parts"][0]["decoded_relative"] == "Contents/build-input.txt"
    assert package.read_bytes() == before
    assert list(tmp_path.iterdir()) == [package]


def test_identity_manifest_must_be_an_object(tmp_path):
    package = tmp_path / "payload.vsix"
    with ZipFile(package, "w") as archive:
        archive.writestr("manifest.json", "[]")
        archive.writestr("Contents/ordinary.txt", "ordinary")
    with pytest.raises(AgentToolError, match="object"):
        verifier.inspect_archive(package)


def test_missing_payload_identity_is_not_a_build_input(tmp_path):
    package = tmp_path / "payload.vsix"
    with ZipFile(package, "w") as archive:
        archive.writestr("readme.txt", "ordinary incomplete metadata fixture")
    with pytest.raises(AgentToolError, match="identity"):
        verifier.inspect_archive(package)


def test_review_hash_mismatch_stops_before_native_commands(monkeypatch, tmp_path):
    calls = []
    monkeypatch.setattr(verifier, "run_monitored", lambda *args, **kwargs: calls.append(args))
    output = tmp_path / "fresh"
    with pytest.raises(AgentToolError, match="Reviewed"):
        verifier.execute(tmp_path / "not-read.vsix", output, "0" * 64, "0" * 64, 60, "0" * 64)
    assert calls == []
    assert not output.exists()


def test_review_matches_both_exact_source_files():
    source_sha = hashlib.sha256(verifier.SOURCE.read_bytes()).hexdigest()
    wrapper_sha = hashlib.sha256(Path(verifier.__file__).read_bytes()).hexdigest()
    observed = verifier.validate_review(source_sha, wrapper_sha)
    assert observed["csharp"]["sha256"] == source_sha
    assert observed["wrapper"]["sha256"] == wrapper_sha


def test_compile_command_uses_owned_source_and_no_default_response_file(tmp_path):
    command = verifier.compile_command(tmp_path / "csc.exe", tmp_path / "reviewed.cs", tmp_path / "owned.exe", [tmp_path / "WindowsBase.dll"])
    assert "/noconfig" in command and "/nostdlib+" in command
    assert "/platform:x64" in command and "/langversion:5" in command
    assert command[-1] == str(tmp_path / "reviewed.cs")
    assert not any("payload.vsix" in item for item in command)


def test_short_native_input_is_fresh_identical_and_original_is_preserved(monkeypatch, tmp_path):
    monkeypatch.setattr(verifier, "ROOT", tmp_path)
    output = tmp_path / "dist" / "ordinary"
    output.mkdir(parents=True)
    source = ordinary_package(tmp_path / "original.vsix")
    expected = verifier.identity(source)
    copied = output / "input.vsix"
    result = verifier.stage_native_input(source, copied, expected)
    assert verifier.identity(source) == verifier.identity(copied) == expected
    assert result["relative_path"] == "dist/ordinary/input.vsix"
    with pytest.raises(FileExistsError):
        verifier.stage_native_input(source, copied, expected)
    assert verifier.identity(source) == verifier.identity(copied) == expected


def test_native_input_copy_rejects_wrong_identity_before_creating_target(monkeypatch, tmp_path):
    monkeypatch.setattr(verifier, "ROOT", tmp_path)
    output = tmp_path / "dist" / "ordinary"
    output.mkdir(parents=True)
    source = ordinary_package(tmp_path / "original.vsix")
    with pytest.raises(AgentToolError, match="identity"):
        verifier.stage_native_input(source, output / "input.vsix", {"bytes": 1, "sha256": "0" * 64})
    assert not (output / "input.vsix").exists()


@pytest.mark.parametrize("field,value", [("admission_performed", True), ("strict_criteria_satisfied", True), ("facts_only", False), ("input_sha256", "different")])
def test_json_never_overrides_pending_admission_policy(field, value):
    facts = {"facts_only": True, "admission_performed": False, "strict_criteria_satisfied": False, "input_sha256": "input"}
    changed = deepcopy(facts)
    changed[field] = value
    with pytest.raises(AgentToolError):
        verifier.validate_facts(changed, "input")


def test_failed_native_observation_stays_facts_only():
    verifier.validate_facts({"facts_only": True, "admission_performed": False, "strict_criteria_satisfied": False,
                             "error_type": "OrdinaryUnavailablePrerequisite"}, "input")


def test_native_json_field_order_does_not_change_record_identity():
    assert verifier.parse_native_facts('header\n{"strict_criteria_satisfied":false,"facts_only":true}\nfooter')["facts_only"] is True
    with pytest.raises(AgentToolError, match="one"):
        verifier.parse_native_facts('{"facts_only":true}\n{"facts_only":true}')


def test_complete_payload_inventory_is_compared_across_zip_and_opc():
    archive = {"consumable_parts": [{"decoded_relative": "Contents/read me.txt", "bytes": 3}]}
    facts = {"parts": [{"part_uri": "/manifest.json", "bytes": 4}, {"part_uri": "/Contents/read%20me.txt", "bytes": 3}]}
    verifier.compare_consumed_parts(facts, archive)
    with pytest.raises(AgentToolError, match="complete"):
        verifier.compare_consumed_parts({"parts": []}, archive)


def policy_fixture():
    """Synthetic composition facts only; this fixture proves no cryptography."""
    now = "2026-11-16T20:00:00Z"
    signed = "2025-10-17T06:45:50Z"
    root = verifier.MICROSOFT_ROOT_2010_SHA256
    archive = {"consumable_parts": [{"decoded_relative": "Contents/ordinary.txt", "bytes": 3}],
               "manifest": {"sha256": "m" * 64, "bytes": 50, "id": "fixture", "version": "1.0", "type": "Vsix"}}
    timestamp = {"api_signature_and_imprint_valid": True, "timestamp_version": 1,
                 "hash_oid": "2.16.840.1.101.3.4.2.1", "authenticated_time_utc": signed,
                 "current_chain_evaluation_time_utc": now, "not_in_future": True,
                 "publisher_leaf_valid_at_timestamp": True, "tsa_leaf_valid_at_timestamp": True,
                 "policy_oid": "1.3.6.1.4.1.601.10.3.1"}
    facts = {"facts_only": True, "admission_performed": False, "strict_criteria_satisfied": False,
             "input_sha256": "a" * 64, "opc_signature_valid": True, "opc_verify_result": "Success",
             "xmldsig_profile": verifier.XMLDSIG_PROFILE.copy(), "all_consumable_parts_signed": True,
             "manifest_identity_part_signed": True, "all_consumable_relationships_covered": True,
             "relationships": [{"covered": True, "internal": True}], "timestamp": timestamp,
             "parts": [{"part_uri": "/Contents/ordinary.txt", "bytes": 3, "signed_part": True},
                       {"part_uri": "/manifest.json", "bytes": 50, "sha256": "m" * 64, "signed_part": True}]}
    for role, cn, usage in (("publisher", "Microsoft Corporation", verifier.CODE_SIGNING),
                            ("tsa", "Microsoft Time-Stamp Service", verifier.TIME_STAMPING)):
        leaf_hash, issuer_hash = ("b" if role == "publisher" else "c") * 64, ("d" if role == "publisher" else "e") * 64
        cert = {"subject_cn": cn, "subject_o": "Microsoft Corporation", "eku": [usage], "eku_critical": True,
                "required_eku_present": True, "tsa_eku_exclusive_and_critical": True, "der_sha256": leaf_hash,
                "not_before_utc": "2025-01-01T00:00:00Z", "not_after_utc": "2026-05-01T00:00:00Z"}
        if role == "publisher":
            facts["publisher"] = cert
        else:
            timestamp["tsa"] = cert
        chain = {"api_returned_true": True, "trust_error": "0x00000000", "ignore_flags": 0,
                 "base_policy": {"api_returned_true": True, "dw_error": "0x00000000", "policy_flags": 0},
                 "chain_flags": "0x48000100", "automatic_root_update_disabled": True,
                 "requested_usage_oid": usage, "certificate_is_ca": False,
                 "revocation_information_must_be_current": True, "verification_time_utc": signed,
                 "revocation_evaluation_time_utc": signed, "root_der_sha256": root,
                 "first_chain_elements": [{"der_sha256": value} for value in (leaf_hash, issuer_hash, root)],
                 "same_issuer_path_and_root_der": True}
        current = deepcopy(chain)
        current.update(certificate_is_ca=True, verification_time_utc=now, revocation_evaluation_time_utc=now,
                       first_chain_elements=[{"der_sha256": value} for value in (issuer_hash, root)])
        chain["current_issuer_chain"] = current
        chain["current_leaf_revocation"] = {"api_returned_true": True, "dw_error": "0x00000000", "context_count": 1,
                                            "leaf_der_sha256": leaf_hash, "issuer_der_sha256": issuer_hash,
                                            "evaluation_time_utc": now, "freshness_current_time_utc": now,
                                            "revocation_flags": "0x00000004", "url_timeout_ms": 15000,
                                            "ocsp_chain_flags": "0x48000100", "automatic_root_update_disabled": True,
                                            "ignore_flags": 0}
        root_chain = deepcopy(current)
        root_chain["first_chain_elements"] = [{"der_sha256": root}]
        chain["current_root_chain"] = root_chain
        issuer_revocation = deepcopy(chain["current_leaf_revocation"])
        issuer_revocation.update(leaf_der_sha256=issuer_hash, issuer_der_sha256=root)
        chain["current_path_revocations"] = [chain["current_leaf_revocation"], issuer_revocation]
        timestamp[role + "_chain"] = chain
    return facts, archive, datetime(2026, 11, 16, 20, 0, 1, tzinfo=timezone.utc)


def assess_fixture(facts, archive, now):
    return verifier.evaluate_policy(facts, archive, "a" * 64, "fixture", "1.0", now=now)


def test_policy_composition_requires_every_independent_check_without_admission():
    result = assess_fixture(*policy_fixture())
    assert result["checks_satisfied"] is True
    assert result["admission_performed"] is False
    assert result["root_der_sha256"] == verifier.MICROSOFT_ROOT_2010_SHA256


@pytest.mark.parametrize("path,value", [
    (("timestamp", "tsa_chain", "current_leaf_revocation", "dw_error"), "0x80092013"),
    (("timestamp", "publisher_chain", "base_policy", "dw_error"), "0x800b0101"),
    (("timestamp", "tsa_chain", "current_root_chain", "trust_error"), "0x00000001"),
    (("timestamp", "tsa_chain", "current_leaf_revocation", "api_returned_true"), "true"),
    (("timestamp", "tsa_chain", "root_der_sha256"), "0" * 64),
    (("timestamp", "tsa", "eku_critical"), False),
    (("timestamp", "authenticated_time_utc"), None),
    (("publisher", "subject_o"), "Ordinary Fixture Organization"),
    (("all_consumable_parts_signed",), False),
    (("manifest_identity_part_signed",), False),
    (("all_consumable_relationships_covered",), False),
])
def test_policy_composition_fails_closed_for_ordinary_missing_or_unsatisfied_fact(path, value):
    facts, archive, now = policy_fixture()
    target = facts
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    assert assess_fixture(facts, archive, now)["checks_satisfied"] is False


def test_signed_manifest_expected_identity_and_full_issuer_path_are_required():
    facts, archive, now = policy_fixture()
    archive["manifest"]["version"] = "2.0"
    assert assess_fixture(facts, archive, now)["checks_satisfied"] is False
    facts, archive, now = policy_fixture()
    facts["timestamp"]["tsa_chain"]["current_root_chain"]["first_chain_elements"][0]["der_sha256"] = "f" * 64
    assert assess_fixture(facts, archive, now)["checks_satisfied"] is False


def test_current_issuer_expiry_is_observation_with_historical_path_and_every_current_revocation():
    facts, archive, now = policy_fixture()
    observed = facts["timestamp"]["publisher_chain"]["current_issuer_chain"]
    observed["trust_error"] = "0x00000001"
    observed["base_policy"]["dw_error"] = "0x800b0101"
    assert assess_fixture(facts, archive, now)["checks_satisfied"] is True
    assert observed["base_policy"]["dw_error"] == "0x800b0101"
    facts["timestamp"]["publisher_chain"]["current_path_revocations"][1]["dw_error"] = "0x80092013"
    assert assess_fixture(facts, archive, now)["checks_satisfied"] is False


def test_current_revocation_covers_every_consecutive_der_pair_without_omitting_ca():
    facts, archive, now = policy_fixture()
    facts["timestamp"]["tsa_chain"]["current_path_revocations"].pop()
    assert assess_fixture(facts, archive, now)["checks_satisfied"] is False
    facts, archive, now = policy_fixture()
    facts["timestamp"]["tsa_chain"]["current_path_revocations"][1]["issuer_der_sha256"] = "f" * 64
    assert assess_fixture(facts, archive, now)["checks_satisfied"] is False


def test_batch_stops_after_first_failed_policy_and_preserves_partial_receipt(monkeypatch, tmp_path):
    monkeypatch.setattr(verifier, "ROOT", tmp_path)
    monkeypatch.setattr(verifier, "validate_review", lambda *args: {})
    layout = tmp_path / "layout"
    dist = tmp_path / "dist"
    dist.mkdir()
    calls = []
    records = []
    for package_id in sorted(verifier.EXPECTED_PACKAGE_IDS):
        relative = package_id + ",version=1.0/payload.vsix"
        directory = layout / relative
        directory.parent.mkdir(parents=True)
        ordinary_package(directory)
        records.append({"package": relative, **verifier.identity(directory)})
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps({"schema": "pyxcybsim.msvc-layout-plan.v1", "packages": records}), encoding="utf-8")
    def fake_execute(package, output, *args):
        calls.append(package)
        output.mkdir()
        (output / "OBSERVATION.json").write_text("{}", encoding="utf-8")
        return {"strict_criteria_satisfied": len(calls) == 1, "commands": [{"exit_code": 0}]}
    monkeypatch.setattr(verifier, "execute", fake_execute)
    output = dist / "batch"
    result = verifier.execute_batch(layout, output, "unused", "unused", 30, 180,
                                    verifier.identity(plan)["sha256"], plan)
    assert len(calls) == 2 and result["packages_completed"] == 2
    assert result["stop_reason"] == "PACKAGE_CHECK_FAILED"
    assert result["all_policy_checks_satisfied"] is False and result["admission_performed"] is False
    assert len((output / "PROGRESS.jsonl").read_text().splitlines()) == 2
    assert json.loads((output / "BATCH.json").read_text())["packages_completed"] == 2


def test_unreviewed_batch_plan_stops_before_output_or_native_commands(monkeypatch, tmp_path):
    monkeypatch.setattr(verifier, "validate_review", lambda *args: {})
    calls = []
    monkeypatch.setattr(verifier, "run_monitored", lambda *args, **kwargs: calls.append(args))
    output = tmp_path / "not-created"
    plan = tmp_path / "plan.json"
    plan.write_text("{}", encoding="utf-8")
    with pytest.raises(AgentToolError, match="Reviewed batch plan"):
        verifier.execute_batch(tmp_path / "not-read", output, "unused", "unused", 30, 180, "0" * 64, plan)
    assert calls == [] and not output.exists()
