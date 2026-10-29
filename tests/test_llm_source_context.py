"""S1 synthetic saved-content contracts; no providers or scientific runtimes."""
from __future__ import annotations

import builtins
import importlib
import importlib.metadata
import importlib.util
import json
import os
import socket
import subprocess
from dataclasses import FrozenInstanceError, replace
from pathlib import Path

import pytest

from core.llm import contracts as c
from core.llm.prompts import SuppliedContext, text_hash
from core.llm.source_context import (
    CapturedRevision,
    ConsultationEvidence,
    Knowledge,
    SourceContent,
    SourceFact,
    SourceFragment,
    SourceState,
    TransmissionEvidence,
)
from core.llm.source_relationships import (
    ReferenceBinding,
    RelationshipScope,
    analyze_relationships,
)

pytestmark = pytest.mark.sandbox


def selection_for(path, root):
    from core.llm.rag import SourceSelection
    return SourceSelection(str(root), "explicit-test-selection", str(root), path.relative_to(root).as_posix())


def test_s2_acquire_raw_identity_normalization_and_invalid_syntax(tmp_path):
    import hashlib

    from core.llm.rag import acquire_source
    path = tmp_path / "broken.py"
    raw = b"\xef\xbb\xbfimport absent\r\ndef broken(:\r\n    pass\r\n"
    path.write_bytes(raw)
    fact = acquire_source(selection_for(path, tmp_path))
    assert fact.state is SourceState.CONSULTED and not fact.transmissions
    assert fact.target.ownership is c.ArtifactOwnership.UNKNOWN
    assert fact.content.revision.raw_hash == hashlib.sha256(raw).hexdigest()
    assert fact.content.revision.total_bytes == len(raw)
    assert fact.content.fragments[0].text == "import absent\ndef broken(:\n    pass\n"
    assert fact.content.transformations == ("utf8_bom_removed", "line_endings_normalized")
    analysis = analyze_relationships(fact)
    assert any("python_syntax_unknown" in s for s in analysis.limitations)


@pytest.mark.parametrize("relative", ["../escape.py", "/escape.py"])
def test_s2_acquisition_scope_escape_before_open(tmp_path, monkeypatch, relative):
    from core.llm.rag import EvidenceError, SourceSelection, acquire_source
    reads = []
    monkeypatch.setattr(Path, "open", lambda *a, **k: reads.append(a) or pytest.fail("unauthorized read"))
    with pytest.raises(EvidenceError):
        acquire_source(SourceSelection(str(tmp_path), "explicit", str(tmp_path), relative))
    assert not reads


@pytest.mark.parametrize("raw, code", [
    (b"x" * 512001, "source_size_limit"), (b"\xff", "unavailable"),
    (b"x\x00y", "binary_or_control"), (b"password = not-a-real-secret", "unavailable"),
], ids=["over-byte-cap", "invalid-utf8", "binary", "sensitive"])
def test_s2_acquisition_rejects_without_substitute(tmp_path, raw, code):
    from core.llm.rag import EvidenceError, acquire_source
    path = tmp_path / "bad.py"
    path.write_bytes(raw)
    with pytest.raises(EvidenceError, match=code):
        acquire_source(selection_for(path, tmp_path))


def test_s2_saved_notebook_cells_not_live_state_or_outputs(tmp_path):
    from core.llm.rag import EvidenceError, acquire_source, collect
    path = tmp_path / "saved.ipynb"
    path.write_text(json.dumps(dict(nbformat=4, nbformat_minor=5,
        metadata={"language_info": {"name": "python"}}, cells=[
            dict(id="intro", cell_type="markdown", source=["Saved explanation"]),
            dict(id="code", cell_type="code", source=["import unknown_module\n"],
                 outputs=[{"text": "HISTORICAL OUTPUT NOT CONSULTED"}], execution_count=10)])), encoding="utf-8")
    selection = selection_for(path, tmp_path)
    fact = acquire_source(selection)
    assert fact.target.kind is c.ArtifactKind.NOTEBOOK
    assert [f.cell_id for f in fact.content.fragments] == ["intro", "code"]
    assert [f.cell_index for f in fact.content.fragments] == [0, 1]
    assert "HISTORICAL OUTPUT" not in "".join(f.text for f in fact.content.fragments)
    assert fact.content.omissions == ("notebook_outputs_attachments_and_metadata_omitted",)
    assert analyze_relationships(fact).relationships[0].scope is RelationshipScope.UNKNOWN
    # This is a bounded Sources adapter, not an expansion of RAG formats.
    with pytest.raises(EvidenceError, match="unsupported_extraction_format"):
        collect((selection,))


@pytest.mark.parametrize("body", ["{}", '{"nbformat":4,"cells":[]}',
    '{"nbformat":4,"cells":[{"cell_type":"code","source":10}]}',
    '{"nbformat":4,"metadata":{"api_key":"synthetic"},"cells":[]}'])
def test_s2_invalid_or_sensitive_notebook_fails(tmp_path, body):
    from core.llm.rag import EvidenceError, acquire_source
    path = tmp_path / "bad.ipynb"
    path.write_text(body, encoding="utf-8")
    with pytest.raises(EvidenceError, match="invalid_or_empty_saved_notebook"):
        acquire_source(selection_for(path, tmp_path))


@pytest.mark.parametrize("metadata", [None, [], 1, {"language_info": None},
    {"language_info": []}, {"language_info": True}, {"language_info": {"name": []}}],
    ids=["null", "list", "scalar", "language-null", "language-list", "language-scalar", "name-list"])
def test_r1_invalid_notebook_metadata_has_safe_evidence_error(tmp_path, metadata):
    from core.llm.rag import EvidenceError, acquire_source
    path = tmp_path / "invalid-metadata.ipynb"
    path.write_text(json.dumps(dict(nbformat=4, metadata=metadata,
        cells=[dict(id="saved", cell_type="code", source="x = 1")])), encoding="utf-8")
    with pytest.raises(EvidenceError, match="^invalid_or_empty_saved_notebook$"):
        acquire_source(selection_for(path, tmp_path))


def test_r1_maximum_file_requires_eof_within_aggregate_allowance(tmp_path):
    from core.llm.rag import MAX_SOURCE_BYTES, EvidenceError, acquire_source
    path = tmp_path / "maximum.py"
    path.write_bytes(b"#" * MAX_SOURCE_BYTES)
    consumed = []
    fact = acquire_source(selection_for(path, tmp_path), remaining_bytes=MAX_SOURCE_BYTES + 1,
                          on_read=consumed.append)
    assert fact.content.revision.byte_length == sum(consumed) == MAX_SOURCE_BYTES
    consumed.clear()
    with pytest.raises(EvidenceError, match="^source_collection_size_limit$"):
        acquire_source(selection_for(path, tmp_path), remaining_bytes=MAX_SOURCE_BYTES,
                       on_read=consumed.append)
    assert sum(consumed) == MAX_SOURCE_BYTES  # No additional byte consumed to prove EOF.


def test_s2_declaration_authority_and_generated_header_without_upstream_read(tmp_path, monkeypatch):
    from core.llm.rag import acquire_source
    declaration = tmp_path / "source.modelspec"
    declaration.write_text("invalid readable declaration", encoding="utf-8")
    generated = tmp_path / "derived.py"
    generated.write_text('"""Generated LINEAR model module from PyxCybSim model spec v0.1.\n'
                         'Source spec: source.modelspec\n"""\nraise RuntimeError("never execute")\n', encoding="utf-8")
    original_open = Path.open
    reads = []
    def selected_only(path, *args, **kwargs):
        reads.append(path)
        assert path == generated
        return original_open(path, *args, **kwargs)
    with monkeypatch.context() as patch:
        patch.setattr(Path, "open", selected_only)
        fact = acquire_source(selection_for(generated, tmp_path))
    assert reads == [generated]
    assert fact.target.ownership is c.ArtifactOwnership.GENERATED
    assert fact.target.source_handle == "source.modelspec"
    assert analyze_relationships(fact).relationships[0].scope is RelationshipScope.UNKNOWN
    fact = acquire_source(selection_for(declaration, tmp_path))
    assert fact.target.ownership is c.ArtifactOwnership.DECLARATIVE
    assert "parse_failed" in analyze_relationships(fact).limitations[-1]


def target(handle="models.original", kind=c.ArtifactKind.PYTHON, ownership=c.ArtifactOwnership.USER,
           **kwargs):
    return c.ArtifactTarget(handle, kind, ownership, **kwargs)


def consulted(text="import local_model\n", *, artifact=None, content=None):
    content = content or SourceContent.from_utf8(text.encode("utf-8"), revision_id="saved-r1")
    return SourceFact(artifact or target(), SourceState.CONSULTED, Knowledge.KNOWN, content,
                      ConsultationEvidence("inspection-1", "existing-read-audit-1", content.identity))


def route():
    return c.RouteIdentity(operation=c.Operation.GENERATION,
                           provider=c.ProviderIdentity("local", "1", "http"),
                           runtime=c.RuntimeIdentity("test", "1", "http://localhost:1234", c.Locality.LOCAL),
                           model=c.ModelIdentity("synthetic"), capabilities=c.ProviderCapabilities())


def dispatched(source, **kwargs):
    fields = dict(content_identity=source.content.identity, fragments=source.content.fragments,
                  preview_hash="1" * 64, authorization_hash="2" * 64, route=route(),
                  dispatch_id="actual-dispatch-1", payload_hash="3" * 64,
                  outcome=c.CompletionStatus.COMPLETED)
    fields.update(kwargs)
    return TransmissionEvidence(**fields)


MODEL = """MODEL: Synthetic
TYPE: nonlinear
VERSION: 0.1
UNITS:
time: h
amount: mg
input: mg/h
PARAMETERS:
k = 1 1/h
STATES:
A
INPUTS:
u
RHS:
d/dt A = -k*A + u
"""

EXPERIMENT = """EXPERIMENT: Synthetic
VERSION: 1.0
MODEL:
module: models.original
factory: make_model
UNITS:
time: h
amount: mg
input: mg/h
STUDY:
cohort nominal:
  arms:
    arm baseline:
      regimen = single
EXECUTION:
engine = lin
mode = metrics_only
METRICS:
metric auc:
  kind = auc
  source = model
"""

EXTERNAL = """EXPERIMENT: SyntheticExternal
VERSION: 1.1
EXTERNAL_MODEL:
  backend = fmu
  fmu_path = supplied/model.fmu
EXTERNAL_RUNTIME:
  start_time = 0
  stop_time = 1
  number_of_intervals = 1
  time_unit = h
EXTERNAL_VARIABLES:
variable A:
  source = A
  unit = mg
"""


@pytest.mark.parametrize("kind,ownership,text", [
    (c.ArtifactKind.PYTHON, c.ArtifactOwnership.USER, "x = 1\n"),
    (c.ArtifactKind.PYTHON, c.ArtifactOwnership.GENERATED, "x = 1\n"),
    (c.ArtifactKind.MODELSPEC, c.ArtifactOwnership.DECLARATIVE, MODEL),
    (c.ArtifactKind.EXPERIMENTSPEC, c.ArtifactOwnership.DECLARATIVE, EXPERIMENT),
])
def test_identity_authority_and_captured_revision(kind, ownership, text):
    fact = consulted(text, artifact=target(kind=kind, ownership=ownership))
    assert fact.target.ownership is ownership
    assert fact.content.revision.revision_id == "saved-r1"
    assert fact.content.revision.byte_length == len(text.encode("utf-8"))
    assert fact.content.revision.raw_hash == text_hash(text)
    assert fact.identity == c.contract_hash(fact)
    assert fact.identity != replace(fact, target=replace(fact.target, handle="other")).identity
    updated = SourceContent.from_utf8(text.encode("utf-8"), revision_id="saved-r2")
    assert updated.identity != fact.content.identity


def test_reference_only_has_no_content_hash_or_implicit_promotion():
    fact = SourceFact(target(), evidence=("observed in supplied source revision r1",))
    assert fact.state is SourceState.REFERENCED and fact.content is None
    assert analyze_relationships(fact).relationships == ()
    assert "referenced_content_not_consulted" in analyze_relationships(fact).limitations
    content = SourceContent.from_utf8(b"x = 1")
    assert fact.content is None  # Representing bytes cannot promote an observation.
    with pytest.raises(ValueError, match="reference_is_not"):
        replace(fact, content=content)
    with pytest.raises(ValueError, match="authorized_inspection"):
        replace(fact, state=SourceState.CONSULTED)
    with pytest.raises(ValueError, match="observed_reference"):
        SourceFact(target())


@pytest.mark.parametrize("knowledge", [Knowledge.KNOWN, Knowledge.UNKNOWN, Knowledge.UNAVAILABLE])
def test_reference_knowledge_is_separate_from_read_state(knowledge):
    fact = SourceFact(target(), knowledge=knowledge, evidence=("caller observation",))
    assert fact.content is None and fact.knowledge is knowledge
    if knowledge is not Knowledge.KNOWN:
        with pytest.raises(ValueError, match="authorized_inspection"):
            replace(consulted(), knowledge=knowledge)


def test_consultation_requires_evidence_bound_to_exact_capture():
    fact = consulted()
    with pytest.raises(ValueError, match="consultation_evidence"):
        replace(fact.consultation, read_authorization_id="")
    with pytest.raises(ValueError, match="authorized_inspection"):
        replace(fact, content=SourceContent.from_utf8(b"changed"))
    with pytest.raises(ValueError, match="actual_dispatch"):
        replace(fact, state=SourceState.TRANSMITTED)
    with pytest.raises(ValueError, match="actual_dispatch"):
        replace(fact, transmissions=(dispatched(fact),))


@pytest.mark.parametrize("status", tuple(c.CompletionStatus))
def test_transmission_records_actual_extent_and_existing_outcome(status):
    fact = consulted("abcdef")
    sent = (SourceFragment("bc", 1, 3),)
    receipt = dispatched(fact, fragments=sent, outcome=status)
    transmitted = replace(fact, state=SourceState.TRANSMITTED, transmissions=(receipt,))
    assert transmitted.transmissions[0].fragments == sent
    assert transmitted.transmissions[0].outcome is status
    assert fact.state is SourceState.CONSULTED  # No transition or dispatch machinery.
    assert transmitted.identity != fact.identity
    with pytest.raises(ValueError, match="was_not_consulted"):
        replace(transmitted, transmissions=(replace(receipt, fragments=(SourceFragment("xx", 1, 3),)),))
    with pytest.raises(ValueError, match="revision_mismatch"):
        replace(transmitted, transmissions=(replace(receipt, content_identity="f" * 64),))
    with pytest.raises(ValueError, match="actual_dispatch"):
        replace(receipt, dispatch_id="")
    with pytest.raises(ValueError, match="actual_dispatch"):
        replace(receipt, fragments=(SourceFragment("", 0, 0),))


def test_raw_bom_crlf_and_unicode_are_separate_from_normalized_representation():
    raw = b"\xef\xbb\xbf" + "# café\r\nx = 'e\u0301'\r\n".encode("utf-8")
    a = SourceContent.from_utf8(raw)
    b = SourceContent.from_utf8("# café\nx = 'e\u0301'\n".encode("utf-8"))
    assert a.revision.raw_hash != b.revision.raw_hash
    assert a.fragments == b.fragments
    assert a.fragments[0].content_hash == b.fragments[0].content_hash
    assert a.fragments[0].identity == b.fragments[0].identity
    assert a.transformations == ("utf8_bom_removed", "newlines_to_lf")
    assert a.identity != b.identity
    assert "e\u0301" in a.fragments[0].text  # No Unicode NFC normalization.
    with pytest.raises(UnicodeDecodeError):
        SourceContent.from_utf8(b"\xff")


def test_partial_bytes_ranges_and_omissions_are_not_full_source_claims():
    revision = CapturedRevision.from_bytes(b"import x", byte_start=20, total_bytes=50)
    content = SourceContent(revision, (SourceFragment("import x", 10, 18),), "supplied-extract-v1",
                            omissions=("normalized characters 0:10 and 18:end not consulted",),
                            limitations=("only original bytes 20:28 captured",))
    fact = consulted(content=content)
    assert fact.content.revision.byte_start == 20
    assert "analysis_excludes_recorded_omissions" in analyze_relationships(fact).limitations
    assert replace(content, omissions=("different omission",)).identity != content.identity
    with pytest.raises(ValueError, match="extent_requires_limitation"):
        replace(content, limitations=())
    with pytest.raises(ValueError, match="gap_requires_omission"):
        replace(content, omissions=())
    with pytest.raises(ValueError, match="captured_revision"):
        replace(revision, total_bytes=25)


def test_static_internal_external_ambiguous_and_unresolved_references():
    fact = consulted("import local_model, external_lib\nfrom ambiguous import thing\nimport missing\n")
    bindings = (
        ReferenceBinding("local_model", RelationshipScope.INTERNAL, "supplied module catalog", (target("local"),)),
        ReferenceBinding("external_lib", RelationshipScope.EXTERNAL, "caller supplied external reference"),
        ReferenceBinding("ambiguous", RelationshipScope.UNKNOWN, "two supplied logical candidates",
                         (target("a"), target("b"))),
    )
    report = analyze_relationships(fact, bindings=bindings)
    assert [r.scope for r in report.relationships] == [RelationshipScope.INTERNAL, RelationshipScope.EXTERNAL,
                                                      RelationshipScope.UNKNOWN, RelationshipScope.UNKNOWN]
    assert [r.reference for r in report.relationships] == ["local_model", "external_lib", "ambiguous", "missing"]
    assert report.relationships[2].candidates == (target("a"), target("b"))
    assert report.relationships[0].start_line == 1
    assert "supplied module catalog" in report.relationships[0].evidence
    assert report.source_fact_identity == fact.identity
    assert report.completeness is Knowledge.UNKNOWN
    assert report == analyze_relationships(fact, bindings=tuple(reversed(bindings)))
    assert report.identity == analyze_relationships(fact, bindings=bindings).identity
    assert fact.state is SourceState.CONSULTED
    with pytest.raises(ValueError, match="completeness"):
        replace(report, completeness=Knowledge.KNOWN)
    with pytest.raises(ValueError, match="duplicate_reference"):
        analyze_relationships(fact, bindings=(bindings[0], bindings[0]))
    with pytest.raises(ValueError, match="binding"):
        replace(bindings[2], scope=RelationshipScope.INTERNAL)


def test_relative_from_imports_do_not_turn_members_into_modules():
    fact = consulted("from .child import Thing\nfrom . import value\nfrom elsewhere import *\n")
    binding = ReferenceBinding("pkg.child", RelationshipScope.INTERNAL, "supplied catalog", (target("child"),))
    report = analyze_relationships(fact, bindings=(binding,), package="pkg")
    assert report.relationships[0].reference == "pkg.child"
    assert report.relationships[0].scope is RelationshipScope.INTERNAL
    assert report.relationships[1].reference == "pkg"
    assert "wildcard_members_unknown" in report.relationships[2].limitations
    unknown = analyze_relationships(fact, bindings=(binding,))
    assert unknown.relationships[0].reference == ".child"
    assert unknown.relationships[0].scope is RelationshipScope.UNKNOWN
    assert "relative_package_context_unknown" in unknown.relationships[0].limitations


def test_syntax_error_dynamic_calls_and_nested_imports_do_not_reject_source():
    broken = consulted("import x\nif (:\n")
    report = analyze_relationships(broken)
    assert report.relationships == () and "fragment:0:python_syntax_unknown" in report.limitations
    assert broken.content.fragments[0].text == "import x\nif (:\n"
    fact = consulted("if flag:\n import conditional\nimport later\n__import__(name)\nloader.import_module(name)\n")
    report = analyze_relationships(fact)
    assert [r.reference for r in report.relationships] == ["conditional", "later", "__import__", "import_module"]
    assert all(r.scope is RelationshipScope.UNKNOWN for r in report.relationships)
    assert all("dynamic_or_indirect_source_not_resolved" in r.limitations for r in report.relationships[2:])


def test_declarative_parsers_preserve_authority_without_binding_or_execution():
    model = consulted(MODEL, artifact=target("model.modelspec", c.ArtifactKind.MODELSPEC,
                                           c.ArtifactOwnership.DECLARATIVE))
    report = analyze_relationships(model)
    assert "fragment:0:modelspec_has_no_source_import_contract" in report.limitations
    experiment = consulted(EXPERIMENT, artifact=target("run.experimentspec", c.ArtifactKind.EXPERIMENTSPEC,
                                                     c.ArtifactOwnership.DECLARATIVE))
    binding = ReferenceBinding("models.original", RelationshipScope.INTERNAL, "supplied catalog", (target(),))
    report = analyze_relationships(experiment, bindings=(binding,))
    assert len(report.relationships) == 1
    assert report.relationships[0].reference == "models.original"
    assert report.relationships[0].kind == "model_module"
    assert report.relationships[0].scope is RelationshipScope.INTERNAL
    assert "factory=make_model" in report.relationships[0].evidence
    broken = consulted("MODEL: x\nimport fake_python", artifact=model.target)
    report = analyze_relationships(broken)
    assert report.relationships == ()
    assert "fragment:0:declarative_relationships_unknown_parse_failed" in report.limitations
    assert broken.state is SourceState.CONSULTED
    external = consulted(EXTERNAL, artifact=experiment.target)
    report = analyze_relationships(external)
    assert report.relationships[0].reference == "supplied/model.fmu"
    assert report.relationships[0].scope is RelationshipScope.UNKNOWN  # Backend is not path ownership.


def test_generated_upstream_is_a_reference_with_unknown_freshness():
    artifact = target("generated", ownership=c.ArtifactOwnership.GENERATED, source_handle="model.modelspec")
    fact = consulted("# generated\nx = 1", artifact=artifact)
    relation = analyze_relationships(fact).relationships[0]
    assert relation.reference == "model.modelspec" and relation.kind == "upstream"
    assert "upstream_content_and_freshness_not_established" in relation.limitations
    assert relation.scope is RelationshipScope.UNKNOWN
    assert analyze_relationships(consulted("# generated from guessed.modelspec\nx=1")).relationships == ()


def test_saved_notebook_cell_order_identity_and_outputs_omitted_without_kernel():
    cells = [{"id": "intro", "cell_type": "markdown", "source": "# saved"},
             {"id": "code", "cell_type": "code", "source": "import saved_model\n",
              "outputs": [{"text": "historical output"}], "execution_count": 99},
             {"id": "magic", "cell_type": "code", "source": "%time unknown()"}]
    raw = json.dumps({"cells": cells, "nbformat": 4}).encode("utf-8")
    fragments = tuple(SourceFragment(cell["source"], 0, len(cell["source"]), i, cell["id"], cell["cell_type"],
                                     "python" if cell["cell_type"] == "code" else None)
                      for i, cell in enumerate(cells))
    content = SourceContent(CapturedRevision.from_bytes(raw, total_bytes=len(raw)), fragments, "saved-cells-v1",
                            omissions=("cell 1 outputs and execution_count excluded as derived history",))
    artifact = target("saved.ipynb", c.ArtifactKind.NOTEBOOK, cell_ids=("intro", "code", "magic"))
    fact = consulted(artifact=artifact, content=content)
    report = analyze_relationships(fact)
    assert len(report.relationships) == 1
    assert report.relationships[0].reference == "saved_model" and report.relationships[0].fragment_index == 1
    assert "fragment:0:non_code_saved_cell_not_analyzed" in report.limitations
    assert "fragment:2:python_syntax_unknown" in report.limitations
    assert fact.content.fragments == fragments and fact.content.omissions
    with pytest.raises(ValueError, match="ordered_and_disjoint"):
        replace(content, fragments=tuple(reversed(fragments)))
    with pytest.raises(ValueError, match="saved_cells_mismatch"):
        replace(fact, target=replace(artifact, cell_ids=("code",)))
    legacy = replace(fragments[1], cell_id=None)
    assert legacy.cell_index == 1


@pytest.mark.parametrize("language", [None, "R", "julia"])
def test_notebook_language_cannot_be_inferred_from_live_kernel(language):
    fragment = SourceFragment("import could_be_python", 0, 22, 0, "cell", "code", language)
    content = SourceContent(CapturedRevision.from_bytes(b"saved notebook", total_bytes=14),
                            (fragment,), "supplied-saved-cell-v1", omissions=("other notebook data omitted",))
    fact = consulted(artifact=target("n", c.ArtifactKind.NOTEBOOK), content=content)
    report = analyze_relationships(fact)
    assert report.relationships == ()
    assert "fragment:0:saved_cell_language_unknown_or_unsupported" in report.limitations


def test_immutable_typed_values_and_inconsistent_extents_rejected():
    fact = consulted()
    with pytest.raises(FrozenInstanceError):
        fact.state = SourceState.TRANSMITTED
    with pytest.raises(TypeError):
        replace(fact.content, fragments=list(fact.content.fragments))
    with pytest.raises(TypeError):
        replace(fact, state="consulted")
    with pytest.raises(ValueError, match="fragment"):
        SourceFragment("abc", 0, 2)
    with pytest.raises(ValueError, match="ordered_and_disjoint"):
        replace(fact.content, fragments=(SourceFragment("ab", 0, 2), SourceFragment("bc", 1, 3)))
    with pytest.raises(ValueError, match="source_identity"):
        consulted(artifact=target(kind=c.ArtifactKind.MODELSPEC))


def test_existing_context_hashing_is_compatible_and_facts_grant_no_actions():
    fact = consulted("x = 1")
    fragment = fact.content.fragments[0]
    supplied = SuppliedContext(fact.target.handle, fragment.text)
    manifest = c.ContextManifest((c.ContextItem(supplied.handle, fragment.content_hash, "supplied", "source"),))
    assert manifest.items[0].content_hash == text_hash(supplied.text)
    assert len(c.contract_hash(manifest)) == 64
    assert not isinstance(fact, c.ExecutionAuthorization)
    assert not isinstance(fact, c.PreparedAssistance)
    assert not hasattr(fact, "granted_actions")
    assert fact.consultation.read_authorization_id == "existing-read-audit-1"


def test_analysis_has_no_io_source_import_provider_or_execution_side_effects(monkeypatch):
    sources = [consulted("import never_import_s1\nraise AssertionError('executed')\n"
                         "open('forbidden', 'w')\n__import__('never_import_s1')\n"),
               consulted(MODEL, artifact=target("m", c.ArtifactKind.MODELSPEC, c.ArtifactOwnership.DECLARATIVE)),
               consulted(EXPERIMENT, artifact=target("e", c.ArtifactKind.EXPERIMENTSPEC,
                                                    c.ArtifactOwnership.DECLARATIVE))]
    original_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        assert not name.startswith("never_import_s1"), "inspected source imported"
        return original_import(name, *args, **kwargs)

    def forbidden(*args, **kwargs):
        raise AssertionError("unexpected acquisition, environment inspection, provider or execution")

    with monkeypatch.context() as patch:
        patch.setattr(builtins, "__import__", guarded_import)
        patch.setattr(builtins, "open", forbidden)
        for name in ("open", "read_text", "read_bytes", "resolve", "stat", "iterdir"):
            patch.setattr(Path, name, forbidden)
        for name in ("getenv", "getcwd", "listdir", "scandir"):
            patch.setattr(os, name, forbidden)
        patch.setattr(socket, "socket", forbidden)
        patch.setattr(subprocess, "Popen", forbidden)
        patch.setattr(importlib, "import_module", forbidden)
        patch.setattr(importlib.util, "find_spec", forbidden)
        patch.setattr(importlib.metadata, "distributions", forbidden)
        from core.llm.client import LLMClient
        patch.setattr(LLMClient, "__init__", forbidden)
        reports = tuple(analyze_relationships(source) for source in sources)
        assert all(report.completeness is Knowledge.UNKNOWN for report in reports)
        assert SourceContent.from_utf8(b"supplied").fragments[0].text == "supplied"
    assert all(source.state is SourceState.CONSULTED for source in sources)
