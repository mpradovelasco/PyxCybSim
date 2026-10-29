"""Pure, informative relations over captured text and caller-supplied bindings.

No path resolution, import of inspected modules, environment census, acquisition
or recursive source selection. INTERNAL means a supplied logical binding, not
runtime import resolution. UNKNOWN never makes the captured source unusable.
"""
from __future__ import annotations

import ast
from dataclasses import dataclass
from enum import StrEnum

from core.models_py.specs.diagnostics import ModelSpecParseError
from core.models_py.specs.parser import parse_model_spec
from core.scenarios.experiment_specs.diagnostics import ExperimentSpecParseError
from core.scenarios.experiment_specs.parser import parse_experiment_spec

from . import contracts as c
from .source_context import Knowledge, SourceFact, SourceState, _validate_hash


class RelationshipScope(StrEnum):
    INTERNAL = "internal"
    EXTERNAL = "external"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class ReferenceBinding(c._Value):
    """Already supplied evidence about an exact name; no installed ownership claim.

    Multiple candidates are ambiguous and must remain UNKNOWN. Candidates carry
    identity/authority only: their content has not thereby been consulted.
    """

    reference: str
    scope: RelationshipScope
    evidence: str
    candidates: tuple[c.ArtifactTarget, ...] = ()

    def __post_init__(self):
        super(ReferenceBinding, self).__post_init__()
        if (not self.reference.strip() or not self.evidence.strip()
                or len({t.handle for t in self.candidates}) != len(self.candidates)
                or any(not t.handle.strip() for t in self.candidates)
                or (self.scope is RelationshipScope.INTERNAL and len(self.candidates) != 1)
                or (self.scope is RelationshipScope.EXTERNAL and self.candidates)):
            raise ValueError("invalid_supplied_reference_binding")


@dataclass(frozen=True, slots=True)
class StaticRelationship(c._Value):
    """Observed syntax/IR linked to the enclosing analysis source snapshot.

    Lines are one-based within the specified consulted fragment, not unobserved
    original lines. A None fragment denotes caller-recorded upstream metadata.
    """

    reference: str
    kind: str
    scope: RelationshipScope
    fragment_index: int | None
    start_line: int | None
    end_line: int | None
    evidence: str
    candidates: tuple[c.ArtifactTarget, ...] = ()
    limitations: tuple[str, ...] = ()

    def __post_init__(self):
        super(StaticRelationship, self).__post_init__()
        if (not self.reference.strip() or not self.evidence.strip()
                or self.kind not in {"import", "dynamic", "model_module", "external_model", "upstream"}
                or (self.fragment_index is not None and self.fragment_index < 0)
                or ((self.fragment_index is None) != (self.kind == "upstream"))
                or (self.fragment_index is None and self.start_line is not None)
                or ((self.start_line is None) != (self.end_line is None))
                or (self.start_line is not None and not 1 <= self.start_line <= self.end_line)
                or (self.kind in {"import", "dynamic"} and self.start_line is None)
                or len({t.handle for t in self.candidates}) != len(self.candidates)
                or any(not note.strip() for note in self.limitations)
                or (self.scope is RelationshipScope.INTERNAL and len(self.candidates) != 1)
                or (self.scope is RelationshipScope.EXTERNAL and self.candidates)
                or (len(self.candidates) > 1 and self.scope is not RelationshipScope.UNKNOWN)):
            raise ValueError("invalid_static_relationship")


@dataclass(frozen=True, slots=True)
class RelationshipAnalysis(c._Value):
    source_fact_identity: str
    relationships: tuple[StaticRelationship, ...]
    limitations: tuple[str, ...]
    bindings: tuple[ReferenceBinding, ...] = ()
    package: str | None = None
    completeness: Knowledge = Knowledge.UNKNOWN

    def __post_init__(self):
        super(RelationshipAnalysis, self).__post_init__()
        _validate_hash(self.source_fact_identity)
        if self.completeness is not Knowledge.UNKNOWN:
            raise ValueError("static_analysis_cannot_certify_dependency_completeness")
        if (not self.limitations or any(not note.strip() for note in self.limitations)
                or len({b.reference for b in self.bindings}) != len(self.bindings)):
            raise ValueError("invalid_relationship_analysis_evidence")

    @property
    def identity(self) -> str:
        return c.contract_hash(self)


def analyze_relationships(
    source: SourceFact, *, bindings: tuple[ReferenceBinding, ...] = (), package: str | None = None,
) -> RelationshipAnalysis:
    """Inspect supplied fragments only; preserve source order and all uncertainty.

    ``package`` is caller-supplied Python package context for relative syntax;
    neither a filename nor the current directory is used to guess it. Bindings
    describe exact names and are included in the analysis identity. Declarations
    use the real text parsers, never validators, model binding or lowering.
    """
    if type(source) is not SourceFact or type(bindings) is not tuple:
        raise TypeError("immutable_source_and_bindings_required")
    if any(type(b) is not ReferenceBinding for b in bindings):
        raise TypeError("invalid_reference_binding_type")
    if len({b.reference for b in bindings}) != len(bindings):
        raise ValueError("duplicate_reference_binding")
    if package is not None and (type(package) is not str or not package
                                or any(not part.isidentifier() for part in package.split("."))):
        raise ValueError("invalid_supplied_package")
    bindings = tuple(sorted(bindings, key=lambda b: b.reference))
    by_name = {b.reference: b for b in bindings}
    relations, limitations = [], ["informative_static_relations_only_not_runtime_closure"]

    def add(reference, kind, index, evidence, start=None, end=None, *, unknown=False, notes=()):
        binding = None if unknown else by_name.get(reference)
        scope = RelationshipScope.UNKNOWN if binding is None else binding.scope
        candidates = () if binding is None else binding.candidates
        if binding is not None:
            evidence += "\nSupplied binding: " + binding.evidence
        else:
            notes += ("no_sufficient_supplied_binding",)
        relations.append(StaticRelationship(reference, kind, scope, index, start, end,
                                            evidence, candidates, notes))

    if source.target.source_handle is not None:
        add(source.target.source_handle, "upstream", None, "ArtifactTarget.source_handle supplied by caller",
            notes=("upstream_content_and_freshness_not_established",))
    elif source.target.ownership is c.ArtifactOwnership.GENERATED:
        limitations.append("generated_upstream_reference_and_freshness_unknown")
    if source.state is SourceState.REFERENCED:
        limitations.append("referenced_content_not_consulted")
    else:
        limitations.extend(source.content.limitations)
        if source.content.omissions:
            limitations.append("analysis_excludes_recorded_omissions")
        for index, fragment in enumerate(source.content.fragments):
            kind = source.target.kind
            if kind is c.ArtifactKind.NOTEBOOK and fragment.cell_kind != "code":
                limitations.append(f"fragment:{index}:non_code_saved_cell_not_analyzed")
                continue
            if kind is c.ArtifactKind.NOTEBOOK and fragment.language != "python":
                limitations.append(f"fragment:{index}:saved_cell_language_unknown_or_unsupported")
                continue
            text = fragment.text
            if kind in {c.ArtifactKind.PYTHON, c.ArtifactKind.NOTEBOOK}:
                try:
                    tree = ast.parse(text)
                except (SyntaxError, ValueError, RecursionError):
                    limitations.append(f"fragment:{index}:python_syntax_unknown")
                    continue
                # AST traversal is not necessarily lexical order (nested bodies).
                nodes = sorted(ast.walk(tree), key=lambda n: (getattr(n, "lineno", 0),
                                                             getattr(n, "col_offset", 0)))
                for node in nodes:
                    if not isinstance(node, (ast.Import, ast.ImportFrom, ast.Call)):
                        continue
                    evidence = ast.get_source_segment(text, node)
                    if isinstance(node, ast.Import):
                        for alias in node.names:
                            add(alias.name, "import", index, evidence, node.lineno, node.end_lineno)
                    elif isinstance(node, ast.ImportFrom):
                        reference = "." * node.level + (node.module or "")
                        resolved = reference
                        unknown = False
                        notes = ("imported_members_may_be_attributes_not_modules",)
                        if node.level:
                            parts = () if package is None else package.split(".")
                            if len(parts) < node.level:
                                unknown = True
                                notes += ("relative_package_context_unknown",)
                            else:
                                resolved = ".".join((*parts[:len(parts) - node.level + 1],
                                                     *((node.module,) if node.module else ())))
                        if any(a.name == "*" for a in node.names):
                            notes += ("wildcard_members_unknown",)
                        add(resolved, "import", index, evidence, node.lineno, node.end_lineno,
                            unknown=unknown, notes=notes)
                    elif isinstance(node, ast.Call):
                        function = node.func
                        name = (function.id if isinstance(function, ast.Name) else
                                function.attr if isinstance(function, ast.Attribute) else "")
                        if name in {"__import__", "import_module", "exec", "eval", "compile",
                                    "run_module", "run_path", "open", "read_text", "read_bytes"}:
                            add(name, "dynamic", index, evidence, node.lineno, node.end_lineno,
                                unknown=True, notes=("dynamic_or_indirect_source_not_resolved",))
                limitations.append(f"fragment:{index}:aliases_runtime_paths_and_dynamic_behavior_not_resolved")
            else:
                # Parsing a fragment as a complete declaration may fail. That
                # limits relations only and never rejects the SourceFact.
                try:
                    if kind is c.ArtifactKind.MODELSPEC:
                        parse_model_spec(text)
                        limitations.append(f"fragment:{index}:modelspec_has_no_source_import_contract")
                    else:
                        declaration = parse_experiment_spec(text)
                        if declaration.model is not None:
                            add(declaration.model.module, "model_module", index,
                                "parse_experiment_spec: MODEL.module; factory=" + declaration.model.factory,
                                notes=("declared_factory_not_imported_or_model_bound",))
                        if declaration.external is not None:
                            model = declaration.external.model
                            for field in ("fmu_path", "package_path", "model_class", "library_paths"):
                                value = getattr(model, field)
                                references = value if isinstance(value, tuple) else (() if value is None else (value,))
                                for reference in references:
                                    add(reference, "external_model", index,
                                        "parse_experiment_spec: EXTERNAL_MODEL." + field,
                                        notes=("external_backend_does_not_determine_source_location",))
                            limitations.append(f"fragment:{index}:other_external_data_relations_not_analyzed")
                except (ModelSpecParseError, ExperimentSpecParseError, RecursionError):
                    limitations.append(f"fragment:{index}:declarative_relationships_unknown_parse_failed")
    return RelationshipAnalysis(source.identity, tuple(relations), tuple(dict.fromkeys(limitations)),
                                bindings, package)
