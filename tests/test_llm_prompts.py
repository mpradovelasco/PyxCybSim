"""Reviewed source projection, installed-resource integrity and composition."""
import json
import shutil
from dataclasses import replace
from pathlib import Path

import pytest

from core.llm import contracts as c
from core.llm.assistance import DEFAULT_PERSONA
from core.llm.generate_prompt_projection import project
from core.llm.prompt_manifest import FLOW_SOURCES, SOURCES
from core.llm.prompts import (
    PRODUCT_POLICY,
    ContextBudget,
    PromptCatalog,
    PromptError,
    SuppliedContext,
    compose,
    text_hash,
)

pytestmark = pytest.mark.sandbox
ROOT = Path(__file__).resolve().parents[1]
RESOURCE = ROOT / "core/llm/prompt_projection.json"


def test_projection_reproducible_from_pinned_authoring():
    assert project(ROOT) == RESOURCE.read_bytes().replace(b"\r\n", b"\n")
    data = json.loads(project(ROOT))
    for label, item in data["entries"].items():
        spec = (SOURCES | FLOW_SOURCES)[label]
        assert item["source_hash"] == text_hash((ROOT / spec[0]).read_text(encoding="utf-8"))
        assert item["body_hash"] == text_hash(item["body"])
        assert "tools: ['codebase']" not in item["body"]
        assert "conda run" not in item["body"]


def test_authoring_drift_requires_review_not_silent_regeneration(tmp_path):
    for spec in (SOURCES | FLOW_SOURCES).values():
        dest = tmp_path / spec[0]
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / spec[0], dest)
    changed = tmp_path / SOURCES["module_review_python"][0]
    changed.write_text(changed.read_text(encoding="utf-8") + "changed", encoding="utf-8")
    with pytest.raises(ValueError, match="authoring_source_changed"):
        project(tmp_path)


def test_installed_lookup_without_checkout_or_cwd(tmp_path, monkeypatch):
    installed = tmp_path / "package"
    installed.mkdir()
    shutil.copyfile(RESOURCE, installed / RESOURCE.name)
    monkeypatch.chdir(tmp_path)
    expected = PromptCatalog().select("python", c.Intent.TECHNICAL_REVIEW)
    assert PromptCatalog(installed).select("python", c.Intent.TECHNICAL_REVIEW) == expected
    assert not (tmp_path / ".github").exists()  # synthetic, not D1/D2 acceptance


@pytest.mark.parametrize("change", ["missing", "body", "manifest", "version"])
def test_missing_tampered_projection_fails_closed(tmp_path, change):
    if change != "missing":
        data = json.loads(RESOURCE.read_bytes())
        if change == "body":
            item = data["entries"]["project_contract"]
            item["body"] += "override"
            item["body_hash"] = text_hash(item["body"])  # forged manifest still fails pinned hash
        elif change == "manifest":
            data["entries"].pop("module_review_python")
        else:
            data["version"] = "unexpected"
        (tmp_path / RESOURCE.name).write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(PromptError):
        PromptCatalog(tmp_path).select("question", c.Intent.QUESTION)


def test_complete_selected_bodies_order_persona_custom_and_context():
    catalog = PromptCatalog()
    selected = catalog.select("experimentspec_baseline", c.Intent.CREATE)
    persona = replace(DEFAULT_PERSONA, system_text="PERSONA UNIQUE")
    args = dict(question="TASK UNIQUE", persona=persona, custom_system="CUSTOM UNIQUE",
                prompts=selected, context=(SuppliedContext("one", "CONTEXT UNIQUE"),))
    value = compose(**args)
    assert value == compose(**args)
    assert value.system.startswith(PRODUCT_POLICY)
    offsets = [value.system.index(p.body) for p in selected]
    assert offsets == sorted(offsets)
    assert all(p.body in value.system for p in selected)
    assert value.system.index("PERSONA UNIQUE") < value.system.index("CUSTOM UNIQUE")
    assert value.user.index("CONTEXT UNIQUE") < value.user.index("TASK UNIQUE")
    assert "DYNAMIC_STATE_JUMPS" in selected[1].body
    assert "Baseline scope" in selected[2].body


def test_source_identity_is_part_of_composed_provenance_with_unchanged_bodies():
    selected = PromptCatalog().select("experimentspec", c.Intent.CREATE)
    contract = selected[0]
    different_source = replace(contract, source_hash="0" * 64)
    args = dict(question="Same task", persona=DEFAULT_PERSONA, custom_system="")
    current = compose(**args, prompts=selected)
    previous = compose(**args, prompts=(different_source, *selected[1:]))

    assert current.system.replace(contract.source_hash, different_source.source_hash, 1) == previous.system
    assert current.user == previous.user
    assert current.prompt_hashes[1] != previous.prompt_hashes[1]
    assert current.prompt_hashes[:1] + current.prompt_hashes[2:] == (
        previous.prompt_hashes[:1] + previous.prompt_hashes[2:]
    )


def test_family_intent_selection_does_not_mix_linear_nonlinear_or_workflows():
    catalog = PromptCatalog()
    linear = catalog.select("modelspec_linear", c.Intent.CREATE)
    nonlinear = catalog.select("modelspec_nonlinear", c.Intent.CREATE)
    assert [p.label for p in linear] == ["project_contract", "create_model_linear"]
    assert [p.label for p in nonlinear] == ["project_contract", "create_model_hybrid"]
    for intent, label in [(c.Intent.CREATE, "module_create_python"), (c.Intent.REFINE, "module_extend_python"),
                          (c.Intent.TECHNICAL_REVIEW, "module_review_python")]:
        assert catalog.select("python", intent)[1].label == label
    for family in ("modelspec", "action-execute-roadmap-phases", "session-end"):
        with pytest.raises(PromptError):
            catalog.select(family, c.Intent.QUESTION)


@pytest.mark.parametrize("context,budget", [
    ((SuppliedContext("one", "12345"),), ContextBudget(max_item_chars=4)),
    ((SuppliedContext("one", "123"), SuppliedContext("two", "456")), ContextBudget(max_total_chars=5)),
    ((SuppliedContext("one", "123"), SuppliedContext("one", "456")), ContextBudget()),
    ((SuppliedContext("one", "123"), SuppliedContext("two", "456")), ContextBudget(max_items=1)),
    ((), ContextBudget(max_input_chars=20)),
])
def test_budget_rejects_without_silently_truncating(context, budget):
    with pytest.raises(PromptError):
        compose(question="Q", persona=DEFAULT_PERSONA, custom_system="", prompts=PromptCatalog().select(
            "question", c.Intent.QUESTION), context=context, budget=budget)
