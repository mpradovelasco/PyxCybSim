---
description: "Workflow guidance for preparing, generating, validating, and integrating reproducible CybSim book figures without changing CybSim scientific semantics."
---

<!-- pyxcybsim-prompt-resolution-v1 -->

# Prompt resolution contract

- Canonical prompt path: `.github/prompts/flow-cybsim-book-figures.prompt.md`.
- Use this prompt for CybSim-book figure requests, capture sheets, manual OMEdit ingestion, deterministic scientific plots, figure manifests, and figure integration evidence.
- This is a `flow-*` prompt. Combine it with an action/module prompt for tooling implementation and with the relevant Modelica or LaTeX prompt when execution crosses those boundaries.
- Always read `.github/copilot-instructions.md` first.

# Required authority

Read the live files before acting:

- `doc/cybsim_book_figure_operations.md`;
- `doc/schemas/cybsim_book_figure_request_v1.schema.json`;
- `tools/agent/cybsim_book_figures.py` and its reusable libraries;
- the book-owned request, generated manifest, relevant chapter source, and current figure evidence;
- `.github/prompts/latex-operational-local.prompt.md` before book build or visual PDF QA.

Compose with:

- `flow-sim-modelica.prompt.md` for real OpenModelica simulation or MAT/result acquisition;
- `cybsim-model-frmgen-review.prompt.md` for read-only class, frame, inheritance, or component-source inspection;
- `module-extend-python.prompt.md` or another normal action/module prompt when extending tooling;
- the local LaTeX operational prompt for integration, canonical build, page rendering, and reference QA.

# Operational boundary

Preserve this direction:

```text
book request -> PyxCybSim tooling -> generated outputs/manifest -> LaTeX build -> author review
```

- The complete request set is campaign authority; the manifest is optional observed/generated evidence. Global audit must report manifest-absent requests.
- Do not hand-fill derived paths, hashes, DPI, provenance, freshness, validation, or review in a production request.
- Keep `freshness`, `validation`, and `review` independent. Validation never implies approval.
- Use artifact-local request/evidence fingerprints for freshness. Keep the consolidated request hash only for campaign/package identity.
- Treat specification readiness, physical raw presence/hash validity, and generation readiness as separate facts.
- Keep byte-hash computation, decodable PNG integrity, manifest evidence binding, and checksum match separately reportable.
- Treat author approval as effective only when its structured evidence binding matches the exact artifact, outputs, raws, and source provenance; never parse approval notes as bindings.
- Validate durable editorial handoffs as structured audit inputs. Legacy prose remains readable but incomplete until normalized from authority.
- Preserve raw manual captures unchanged under the book-owned `manual-input/<campaign>/` tree.
- Never fabricate, redraw, reconstruct, or AI-generate OMEdit screenshots.
- Computer Use is optional. Author-assisted real OMEdit capture is supported directly.
- Do not change CybSim Modelica source or scientific semantics to make a figure match prose.
- Do not write runtime outputs inside `CYBSIM_ROOT`.

# Author and tooling responsibilities

The author supplies only stable intent and scientifically/editorially meaningful
choices: artifact ID, kind, objective, target label/chapter, model or class
target, view/navigation context, intended series, and an optional profile or
layout override.

Tooling derives raw/publication/review/data/manifest paths, pixel requirements,
effective DPI, checksums, fingerprints, and observed states. Run `prepare`
before manual acquisition and follow its deterministic filename and native-pixel
requirements. Never upscale a deficient capture.

# Figure profiles

- Use `single_icon` as a compact default near `0.30\textwidth`, with an explicit override when needed.
- Use `source_context` to retain useful OMEdit context; do not enlarge it solely to make every source token listing-readable.
- Prefer vector publication output for scientific plots.
- Require raster captures to retain at least 300 effective dpi at actual LaTeX width.
- Treat all profiles as defaults, not universal immutable rules.
- For new or normalized Icon-view plus parameter-dialog composites, declare the
  canonical `ICON_DIALOG_DOMINANT` role layout unless the request carries an
  explicit justified override. The dialog must dominate usable area; icons are
  compact identifying views, centered horizontally and vertically, and are not
  enlarged to fill whitespace. Balance apparent internal typography/detail,
  not raw pixel dimensions. Group peer icons in equal compact cells beside or
  above the larger dialog.

# Manual acquisition provenance

An ordinary specialized-instance dialog must retain exact generic declaration,
versioned carrier, and effective instance identities. A preserved historical
capture may use typed `TEMPORARY_UNVERSIONED_CARRIER` provenance only when the
carrier was non-versioned, is not retained, and cannot be reconstructed. Never
invent a carrier path. Keep the exact live generic class as implementation
authority, verify and hash its source, record the known instance name and fixed
non-reconstruction qualification, and leave ordinary Modelica identity checks
unchanged.

# Scientific plots

Preserve exact normalized data, units, time semantics, event ordering, and
result identifiers. Axis and panel intent must be explicit. Dual-y is supported
for the validated compact two-unit case but is not the universal default.
Regenerate twice when deterministic hashes are required.

A scientific output intentionally deferred to a roadmap phase needs an
explicit, complete execution block. A generic request also declares
`phase_order` and a kind-compatible per-artifact `roadmap` binding. Audit may
classify the artifact `DECLARED_OR_PROPOSED` before its phase and
`READY_FOR_AUTHORIZED_PHASE` in that phase without publication bytes; it must
not call either state current or approved. Missing authority remains a real
gate rather than being inferred from campaign prose. A live-model route must
resolve the exact declared model class to one of the request's current source
paths; source-file existence alone is insufficient.

Never mutate `execution.timing=deferred` after execution. An authorized build
must receive the explicit active phase and emit bound execution evidence in the
manifest. Audit accepts it only when request phase, active phase, evidence
phase, request/dependency fingerprints, outputs, provenance, and scientific
validation match. Premature, wrong-phase, stale, missing, or manually dropped
evidence remains invalid. Valid generic execution plus validation may reach
`EXECUTED_OR_PRODUCED_AND_VALIDATED` while review remains
`author_review_required`; this is a technical terminus, not author approval.
An exact structured approval produces `CURRENT_APPROVED`. Historical Phase
10G requests retain the exact `PRE10G_*` and `PHASE10G_*` dispositions,
fields, and phase outcome without migration.

# Lane separation

- Manual artifacts require real preserved OMEdit raws and never require
  scientific execution evidence.
- Scientific plots require bound runtime/data evidence and never require
  fabricated manual raws.
- `book_native` exact-copy artifacts bind one versioned Simulation, CybSim, or
  PyxCybSim source to a deterministic publication derivative. They require
  neither OMEdit raws nor scientific runtime evidence.
- Generic phase summaries require prior lanes to be `CURRENT_APPROVED`, report
  the active lane progressively, and leave later lanes
  `DECLARED_OR_PROPOSED`.

Scoped builds preserve an unrelated artifact's matching artifact-local
dependency and review bindings. Campaign-wide provenance must not demote an
unchanged manual approval. Phase-aware audit reports a mixed progressive run
truthfully and distinguishes `IMPLEMENTATION_AND_VALIDATION_COMPLETE` with
`AWAITING_AUTHOR_REVIEW` from later structured author approval.

# Validation and reporting

Use the canonical focused wrapper:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_cybsim_book_figures.py
```

For a concrete campaign, run applicable `prepare`, `audit`, `build`, `verify`,
and `report` commands. Audit the complete request set, not only manifest records.
Verify raw hashes, output hashes, DPI, path confinement,
source/request/generator freshness, advisory-only tool drift, LaTeX references,
canonical build output, and rendered affected pages. Report exact commands,
exit codes, logs, files, states, and remaining author-review decisions.
Treat duplicate, orphan, malformed, or internally inconsistent manifest
evidence as a global gate while continuing to report every independently
auditable request.

# Phase boundary

A Phase 10G backlog or decision package is import context, not execution
authorization and not a canonical Phase 10G prompt. Do not execute Phase 10G or
prepare its effective canonical prompt unless the roadmap gate and explicit
user request independently authorize that later task.
