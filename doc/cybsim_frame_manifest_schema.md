# CybSim frame manifest schema

`cybsim-frame-manifest-v1` is the operational, static contract for validating
CybSim model-family frames and their nested members. The implementation is
[cybsim_validate_frame_manifest.py](../tools/agent/cybsim_validate_frame_manifest.py).
It is import-safe without OMPython and does not parse, translate, instantiate,
or simulate Modelica.

The validator has two supported input paths:

1. a native document with `schema_version: cybsim-frame-manifest-v1`;
2. an explicit compatibility import of the Phase 8R1 artifact with
   `schema: cybsim-frame-inventory-v1`.

The compatibility import does not rewrite or duplicate the canonical Phase 8R1
inventory. Its normalized manifest is embedded in the validation report.

## Command

```powershell
conda run --no-capture-output -n om_env python tools/agent/cybsim_validate_frame_manifest.py `
  --manifest CybSim_book/source_audit/frame_inventory.json `
  --cybsim-root C:\path\to\independent\CybSim `
  --run-id phase8r2i_frame_manifest
```

Optional `--json-out` selects the JSON report path. Every generated report and
log must resolve outside the independent `CYBSIM_ROOT`; an inside-root path is
rejected.

## Required identity and policies

```json
{
  "schema_version": "cybsim-frame-manifest-v1",
  "manifest_id": "phase8r1-frame-inventory",
  "compatibility_import": true,
  "source_inventory": {
    "schema": "cybsim-frame-inventory-v1",
    "path": "C:/path/to/frame_inventory.json",
    "phase": "Book roadmap Phase 8R1",
    "generated_on": "2026-07-16",
    "declared_counts": {},
    "extensions": {}
  },
  "live_source": {
    "repository": "CybSim",
    "branch": "workingMPV",
    "head": "<git-head>",
    "extensions": {}
  },
  "policies": {
    "continue_independent_validation": true,
    "phase_success_requires_all_required_gates": true
  },
  "frames": []
}
```

Both policy flags are fixed and required. The declared `live_source.head` must
equal the current committed HEAD of the independently resolved CybSim Git
repository. A historical HEAD cannot satisfy current-source validation.
`compatibility_import` records how the current input was parsed; a native
manifest reports `false` even when its provenance still points to the Phase 8R1
inventory.

## Frame and nested-member records

Each frame contains:

- `path`: fully qualified frame path;
- `source_path`: POSIX-style path relative to `CYBSIM_ROOT`;
- `source_hash_at_validation`: SHA-256 computed by the validator;
- `source_anchor`: exact source declaration anchor;
- `restriction`, `visibility`, and `partial`;
- `inheritance`;
- `semantic_role`;
- `evidence_label` and typed `evidence`;
- `nested_classes`;
- the semantic sections described below;
- `extensions`, which preserves fields outside the v1 core.

Each nested member contains:

- `path`;
- `restriction`, `visibility`, and `partial`;
- `inheritance`, `redeclarations`, and `instantiated_by`;
- `executable`;
- `semantic_role` and `gui_role`;
- `source_anchor`;
- `evidence_label` and typed `evidence`;
- `extensions`.

The restrictions `block`, `class`, `model`, `record`, and `type` are preserved
without collapsing them to `unknown`. Version 1 also accepts `package`,
`function`, `connector`, `operator`, and explicit `unknown`. Visibility accepts
`public`, `protected`, and explicit `unknown`.

Every nested path must be contained by its declared frame path. Frame and member
paths are globally unique within the manifest and must use fully qualified
unquoted Modelica syntax rooted at `CybSim`, with identifier segments matching
`[A-Za-z_][A-Za-z0-9_]*`.

## Source anchors, containment, and hashes

A source anchor is:

```json
{
  "path": "Test/RyuPBPKframe.mo",
  "line": 55,
  "symbol": "RyuLumpPBPK",
  "source_hash_at_validation": "<sha256>"
}
```

Rules:

- paths are relative POSIX `.mo` paths;
- absolute paths, drive-qualified paths, backslashes, and `..` escapes fail;
- the resolved file, including symlink resolution, must remain inside
  `CYBSIM_ROOT`;
- a nested member must declare a positive line number;
- for native manifests, `source_anchor.symbol` must exactly equal the leaf
  identifier of the frame or member `path`;
- the exact line must contain a Modelica declaration matching both the symbol
  and restriction;
- matching is performed on Modelica code after removing line comments, block
  comments, and string literals, so commented-out declarations and
  annotation/documentation text cannot satisfy an anchor;
- a frame without a declared line is accepted only when its declaration is
  found exactly once in its source file;
- source SHA-256 hashes are computed in the report; Phase 8R1 does not need to
  be edited to add them;
- a hash already declared by a native manifest is a freshness assertion and
  must match the recomputed value.

The compatibility extension
`analyticRecProtectedFunctions` remains an extension so the canonical Phase 8R1
count stays unchanged, but its declared source anchors are also verified.

## Typed claims and unresolved state

Collection claims use one of four states:

| State | Meaning | `items` |
|---|---|---|
| `DECLARED` | One or more claims are explicitly declared. | non-empty |
| `AUDITED_EMPTY` | The section was audited and no applicable item exists. | empty |
| `NOT_APPLICABLE` | The section does not apply to this frame. | empty |
| `UNRESOLVED` | Evidence is absent or insufficient. | empty |

`DECLARED` with an empty list is invalid because it would conflate audited
absence with missing evidence.

Every frame contains a typed `ontology` with:

- `living_structures_path`;
- `chemicals`;
- `mcr_chemicals`;
- `genes`;
- `tissues`;
- `proteins`;
- `species`;
- `physiological_instance`;
- `tailored_data`.

It also contains:

- `provider_consumers`;
- `desk_chains`;
- `applications`;
- `tutorial_provenance`;
- `note_provenance`;
- `source_evidence`;
- `runtime_evidence`;
- `gui_evidence`;
- `manual_review_requirements`.

Sections absent from `cybsim-frame-inventory-v1` normalize to `UNRESOLVED`.
The importer does not infer ontology, providers, consumers, applications,
chronology, or GUI acceptance from names, `package.order`, or prose.

## Graph edges and compatibility references

Typed `edges` support:

- `inheritance`;
- `instantiation`;
- `redeclaration`;
- `inner_provider_outer_consumer`;
- `desk_output_model_consumer`;
- `ontology_use`;
- `application`.

An edge declares `source`, `target`, `target_scope` (`internal` or `external`),
`evidence_label`, and `verification_mode:
schema_validated_declaration`.

An internal typed edge whose source or target is absent is a `DANGLING_EDGE`
failure. A fully qualified external CybSim inheritance target is retained as an
external edge.

The Phase 8R1 compatibility artifact also contains relative references,
component-instance paths, and descriptive phrases. The adapter converts only
exact, deterministic node references into edges. It preserves every other
reference in typed `unresolved_relationships`; it does not invent an edge from
free text. The explicitly named compatibility extension
`instantiatesNestedClasses` is treated as an internal typed relationship and
therefore fails if its target is missing.

Every `executable: true` member produces a required structural-gate declaration
covering `load`, `exists`, `restriction`, `check`, and `instantiate`. Runtime
simulation remains a separate campaign concern.

## Evidence domains

Evidence records keep verification domains disjoint:

| Domain | Allowed verification |
|---|---|
| `declaration` | `schema_validated_declaration` |
| `source` | `live_git_source_path_verified`, `exact_source_anchor_verified` |
| `structural` | `openmodelica_existence_restriction_verified` |
| `runtime` | `existing_runtime_report_imported` |
| `documentary` | `documentary_note_imported` |
| `gui` | `source_annotation_declared` |
| `manual` | `manual_author_review` |

A runtime report cannot be recorded as GUI evidence, and a source annotation
cannot satisfy manual author review. Static manifest validation reports
OpenModelica, runtime, and manual GUI verification as `NOT_RUN`.

Allowed evidence labels are:

- `CURRENT_IMPLEMENTATION`;
- `PARTIAL_SCAFFOLDING`;
- `DESIGN_RATIONALE`;
- `HISTORICAL`;
- `SUPERSEDED`;
- `PENDING`;
- `FUTURE`;
- `NO_EVIDENCE`;
- `EXISTING_RUNTIME_EVIDENCE`;
- `PANTELIDES_BLOCKER_RESOLVED_BY_AUTHOR_COMMIT`;
- `SUPERSEDED_GENERATED_TUTORIAL`;
- `REQUIRES_AUTHOR_GUI_REVIEW`.

## Tutorial authority

The generated `CybSim.UseCases.Tutorial` tree is normalized as:

```json
{
  "path": "CybSim.UseCases.Tutorial",
  "authoritative": false,
  "evidence_label": "SUPERSEDED_GENERATED_TUTORIAL",
  "status": "SUPERSEDED_GENERATED_TUTORIAL",
  "verification_mode": "schema_validated_declaration"
}
```

Selecting that path with `authoritative: true`, or assigning it another
evidence label, fails validation.

## Compatibility preservation

The adapter preserves values mapped into the v1 core and places additional
content under `extensions`:

- top-level Phase 8R1 fields such as `chronologyPolicy`,
  `nonFramePackages`, and `guiBoundary` are retained in
  `source_inventory.extensions`;
- frame fields such as `earliestGit` and
  `analyticRecProtectedFunctions` are retained in frame `extensions`;
- member fields such as `instantiatesNestedClasses` are retained in member
  `extensions`;
- additional `liveSource` fields are retained in `live_source.extensions`.

For the canonical Phase 8R1 artifact, acceptance requires exactly 17 frames and
133 unique nested nodes after normalization. These numbers are an assertion
about that artifact, not a hard-coded limit in the schema.

## Report contract and exit codes

The tool writes the existing `cybsim-operational-report-v1` envelope. Its
`frame_manifest_validation` payload contains:

- `schema_version`, `manifest_id`, `source_schema`, and
  `compatibility_import`;
- `policies` and `live_source`;
- `counts`;
- normalized `manifest`;
- `source_files` with SHA-256;
- typed `edges`;
- `unresolved_summary`;
- `verification`;
- `tutorial_authority`.

Artifacts include `manifest`, `package_mo`, `json_report`, and `log`.

| Exit code | Status | Meaning |
|---:|---|---|
| 0 | `PASS` | Schema, graph, HEAD, sources, anchors, and hashes pass. |
| 2 | `SOURCE_ERROR` | Source, provenance, evidence, authority, or graph claim fails. |
| 3 | `TOOL_ERROR` | JSON/schema input is malformed or unsupported. |
| 4 | `INTERNAL_ERROR` | Unexpected defensive boundary failure. |

The stdout summary prints `STATUS`, `EXIT_CODE`, `JSON_REPORT`, `LOG`,
`FRAME_COUNT`, and `NODE_COUNT`.
