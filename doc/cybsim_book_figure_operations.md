# CybSim book figure operations

Status: `GENERIC_PHASE_AWARE_CAMPAIGNS_IMPLEMENTED_WITH_PHASE10G_COMPATIBILITY`

This document defines the reusable operational boundary learned from the
six-artifact reproducible-figures vertical pilot. It does not execute Book
roadmap Phase 10G and it is not a Phase 10G canonical prompt.

## Architecture and authority

The permanent flow is:

```text
book-owned declarative figure request
  -> PyxCybSim preparation, validation, and execution tooling
  -> generated outputs plus generated manifest
  -> LaTeX integration and canonical book build
  -> independent author review
```

The request records reader intent and scientifically meaningful inputs. The
manifest records observed execution, hashes, dimensions, effective DPI,
provenance, and states. A request cannot declare its own `freshness`,
`validation`, or `review`, and cannot contain `semantic_validation=pass`.
Derived manifest fields must never be hand-filled.

Authorized deferred execution is represented by an additive manifest record
conforming to
[`cybsim_book_figure_execution_evidence_v1.schema.json`](schemas/cybsim_book_figure_execution_evidence_v1.schema.json).
The corresponding
[`example`](examples/cybsim_book_figure_execution_evidence_v1.example.json)
shows the phase, request/dependency fingerprints, runtime and source identity,
output hashes, dataset provenance, scientific checks, timestamp, and pending
review state. Existing v1 requests and manifests remain readable; no request
field is repurposed.
For a deferred request, absent execution evidence defaults only to the original
pre-execution state when no generated output exists. Once output evidence is
present, the new binding is required; legacy or hand-dropped output remains
invalid rather than being migrated implicitly.

The complete request set is campaign authority. The manifest is observed
evidence and is never the authority for whether a request exists. Global
`audit`, `verify`, and `report` therefore perform a request-complete left join:
every request is reported even when no manifest record or generated output
exists. A passing subset of manifest records cannot make an incomplete
campaign pass.

PyxCybSim may execute a live CybSim model or consume normalized runtime data,
but generated figures and results must not modify CybSim Modelica semantics.
Book-specific objectives stay in the book request; model-specific scientific
logic stays out of the generic figure runtime.

## Production request v1

The schema is
[`cybsim_book_figure_request_v1.schema.json`](schemas/cybsim_book_figure_request_v1.schema.json).
A minimal example is
[`cybsim_book_figure_request_v1.example.json`](examples/cybsim_book_figure_request_v1.example.json).
The additive generic phase contract, including all three production lanes, is
shown by
[`cybsim_book_figure_phase_campaign_v1.example.json`](examples/cybsim_book_figure_phase_campaign_v1.example.json).

The only common author fields are:

- stable artifact `id`;
- `kind`: `scientific_plot`, `omedit_capture`, or `book_native`;
- reader-facing `objective`;
- target chapter source and semantic figure label;
- an optional layout profile or width override.

Existing requests without `phase_order` remain on the exact historical
compatibility path. A generic campaign declares an ordered list of roadmap
phases and gives every artifact a `roadmap.phase` plus a kind-compatible lane:
`manual`, `scientific`, or `book_native`. That order lets audit distinguish a
future declaration, the currently authorized production lane, and evidence
that a later phase must preserve. `build` requires the exact artifact phase;
later audit phases may accept earlier evidence only when its recorded phase,
request fingerprint, dependencies, outputs, validation, and review binding
remain exact.

An OMEdit request adds only the target class or instance list, required view,
navigation instructions, and context that must remain visible. A scientific
plot adds the model/data source, intended result series with display units,
and scientifically meaningful axis or panel intent. The established live-model
policy supplies simulation annotations; the author does not restate stop time,
solver, tolerance, runtime paths, output paths, checksums, tool versions, DPI,
or state fields.

A scientific plot with no `execution` block retains the backward-compatible
`build_now` meaning. A plot intentionally deferred to a later phase declares
`execution.timing=deferred`, the phase, runtime source, simulation authority,
result-resolution contract, scientific invariants/comparison policy, and an
empty unresolved-decision list. A complete generic deferred contract becomes
`READY_FOR_AUTHORIZED_PHASE` in its declared phase and
`DECLARED_OR_PROPOSED` beforehand; it requires neither a publication file nor
a review derivative before execution. Historical requests without the generic
phase contract retain the exact Phase 10G labels, including
`PHASE10G_EXECUTION_READY`. Tooling-derived output paths, normalized-data
serialization, units, and renderer policy are not duplicated in author JSON.

`execution.timing=deferred` is immutable request intent, not runtime state.
Building such an artifact requires the caller to activate the exact authorized
phase with `--execution-phase`. Audit accepts the resulting output only when
the active phase, request phase, evidence phase, artifact-local request
fingerprint, dependency fingerprint, outputs, provenance, and scientific
validation all match. An unbound file or old manifest record remains invalid.

Production v1 accepts two backward-compatible OMEdit capture forms:

- the original single-raw form, retained for the completed pilot and simple
  figures;
- a typed multi-raw form with `acquisitions` plus one declarative grid
  `composition` for publication artifacts that need several native views.

Each acquisition has a stable subview ID, typed target roles, one native view,
navigation, and a Keep-visible contract. Every parameter, configuration, or
structural dialog is classified explicitly as `CLASS_DEFAULT_DIALOG` or
`SPECIALIZED_INSTANCE_DIALOG`. An ordinary specialized dialog identifies its
generic declaration class, concrete versioned carrier class, and exact instance
path. A historical manual capture may instead declare typed
`TEMPORARY_UNVERSIONED_CARRIER` provenance when its acquisition carrier was
temporary, non-versioned, not retained, and cannot be reconstructed. That form
requires `retained=false`, the known instance name,
`implementation_authority=GENERIC_CLASS`, the fixed non-reconstruction
qualification, an exact `CybSim.*` declaration class, and enabled Modelica
identity verification. It never fabricates a carrier class: the generic live
class remains implementation authority and its declaration, source path, line,
and SHA-256 remain mandatory. This narrow exception does not relax ordinary
carrier or instance-chain verification. Unresolved author input is represented
explicitly and blocks only the affected raw; it cannot be silently defaulted.

## Book-native/source-derived lane

`book_native` is a third, explicit production kind. It is neither an OMEdit
capture nor a scientific plot: it has no manual raw and no runtime execution
evidence. The current bounded method is `exact_copy` from one versioned path in
the Simulation, CybSim, or PyxCybSim repository. The request declares the
repository, relative source path, publication format, and meaningful checks;
tooling derives the generated path, preserves and hashes the source, copies it
byte-for-byte, and records source/output provenance. Source changes stale the
artifact and invalidate an approval normally. More elaborate book-native
composition remains a separately declared deterministic contract until a
renderer exists; it must never be mislabeled as a GUI raw or simulation.

The pilot schema `cybsim-book-figure-campaign-pilot-v0` remains supported by
`audit`, `build`, `verify`, and `report` as an explicit compatibility path. It
is historical evidence, not the production author contract.

## Derived paths

For campaign `<campaign>` and artifact `<id>`, tooling derives:

```text
latex/figures/manual-input/<campaign>/<id>_raw.png
latex/figures/manual-input/<campaign>/<id>__<subview>_raw.png
latex/figures/generated/<campaign>/<id>.png
latex/figures/generated/<campaign>/<id>.pdf
latex/figures/generated/<campaign>/<id>.svg
latex/figures/generated/<campaign>/<id>_review.png
figures/data/<campaign>/<id>.csv
figures/manifests/<campaign>.json
figures/reviews/<campaign>.json
figures/capture-sheets/<campaign>.{json,md}
```

Only paths applicable to an artifact are created. Every derived book output is
resolved against the physical book root; escapes are rejected. Raw
`manual-input` and generated publication trees are deliberately distinct.
The legacy filename is retained for a legacy single-raw request. Typed
acquisitions always use the subview filename, including a one-raw publication
artifact, so the author never invents names.

## Capture preparation

`prepare` is the single pre-capture command:

```powershell
conda run --no-capture-output -n om_env python tools/agent/cybsim_book_figures.py prepare `
  --campaign <request-id-or-json> `
  --simulation-root C:\path\to\Simulation `
  --cybsim-root C:\path\to\CybSim
```

It writes a deterministic JSON capture sheet and a matching Markdown sheet.
The sheet groups every individual raw acquisition under its final publication
artifact and states the later deterministic composition separately. The author
captures each native OMEdit view alone; unrelated windows are never arranged
manually into a ShareX plate. For every raw the sheet gives:

- artifact ID, exact class/instance target, view, and navigation;
- context that must remain visible;
- deterministic raw filename and canonical manual-input directory;
- profile and intended LaTeX width;
- calculated minimum native pixel width and height for at least 300 effective
  dpi at that raw's eventual tile size, including its declared grid span,
  configured column gap, aspect ratio, and any original height needed to retain
  enough publication content after an explicit top trim;
- native-resolution, no-upscale, context-preservation, and privacy guidance;
- an explicit insufficiency warning when an already present raw PNG is too
  narrow.

The capture sheet separates five facts for every acquisition:

```text
specification_ready
raw_required
raw_present
raw_hash_computed
raw_integrity_valid
raw_hash_valid
generation_ready
```

`specification_ready` means only that acquisition metadata contain no
unresolved author input. A raw may be specification-ready and still absent.
`raw_hash_computed` records byte-level hashing, while `raw_integrity_valid`
records successful PNG decoding. `raw_hash_valid` requires both; campaign audit
also reports whether that hash is bound to and matches existing manifest
evidence. `generation_ready` additionally requires a present, readable, hashable PNG that
meets the native-size/DPI contract. Legacy `status=ready` and
`ready_raw_count` remain for readers of older sheets, but they are explicitly
specification-only fields and never evidence of acquisition completion.

The current 6x9 layout uses the live `342.56021 pt` text width and TeX's
`72.27 pt/in`. Per-tile thresholds are calculated from the plate width, grid
columns, column span, and aspect ratio with `ceil(tile inches × 300)`; the
author never calculates them.

Computer Use is optional. Author-assisted real OMEdit capture is a first-class
path and requires no GUI automation backend.

## Manual capture contract

Raw PNGs are author-supplied evidence and remain byte-for-byte unchanged.
For a legacy single raw, production v1 publishes an exact-byte copy. For a
multi-raw artifact, it deterministically fits each native raw into its declared
tile without upscaling, pads unused tile space, and writes one lossless PNG
plate. An explicitly declared fractional top trim may remove OMEdit header
chrome while preserving the raw evidence byte-for-byte; the derived crop
rectangle is recorded. Optional row alignment, fractional column gaps, group
headings, panel labels, short headings, and target labels are deterministic and
backward-compatible. The optional panel-annotation font fraction changes the
first-line panel label/short heading without affecting the native tile or the
default used by existing requests. A request may also emit a deterministic
grayscale review PNG. Raw and publication hashes, original/cropped/resized dimensions, tile and
annotation rectangles, and transformation metadata are recorded. No
composition step may add, remove, redraw, replace, synthesize, or AI-generate
semantic GUI content.

An individual panel may opt in to bounded `crop_fractions` (`left`, `top`,
`right`, and `bottom`) and a `row_vertical_alignment` (`top`, `center`, or
`bottom`). These controls operate only on the deterministic publication
derivative: they never modify the raw, never upscale, and record the exact crop
rectangle and effective alignment in provenance. Omitted fields retain the
historical byte-compatible grid behavior; `ICON_DIALOG_DOMINANT` continues to
center its panels unless a panel declares an explicit row alignment.

Typed compositions may declare `role_layout.kind=ICON_DIALOG_DOMINANT`. This is
the canonical authoring rule for an Icon view paired with one or more parameter
dialogs: each icon occupies a compact equal peer cell, every dialog is wider
and larger than each icon, and same-row one-icon/one-dialog layouts allocate
approximately 25--35 percent of occupied width to the icon. The renderer
centers reduced icon tiles vertically within the row and centers every raw
inside its tile; it never upscales. Unless explicitly overridden, an icon in an
icon+parameter-dialog publication composite is a compact identifying view and
should be rendered substantially smaller than the parameter dialog. The dialog
should dominate the usable area, while the icon remains centered and readable.
Final-book readability and apparent internal typography/detail scale matter
more than equal panel dimensions.

`role_layout.kind=EXPLICIT_OVERRIDE` requires a non-empty editorial reason and
permits another declared grid hierarchy. Existing v1 requests without
`role_layout` retain their byte-compatible declared-grid behavior. New or
normalized icon+dialog requests must use `ICON_DIALOG_DOMINANT` unless a
request-level `EXPLICIT_OVERRIDE` documents the exception. For multiple icons
plus a dialog, peer icon cells remain equal and compact while the dialog
occupies a larger row or wider region; the policy does not encode individual
historical plates as special cases.

For every typed raw, manifest provenance also records the original and
post-trim content dimensions, exact publication-tile dimensions in pixels and
inches, applicable minimum native dimensions, and effective width, height, and
limiting DPI. These values use the same rounded grid edges, column gap, span,
aspect, and trim rules as the actual composition. They are observed evidence,
not author-supplied request fields.

An opt-in composition identity gate resolves fully qualified `CybSim.*`
class/package/declaration/carrier targets against the live CybSim checkout,
verifies the exact declaration and restriction statically, and records the
source path, line, and SHA-256 in provenance and freshness dependencies. When
the target role is `authoritative_source_class`, the same declaration check
records the CybSim authority while leaving external scratch targets unverified
as implementation authority. When
an acquisition supplies one carrier plus an instance path, the same gate walks
each component declaration, verifies its declared type, and records the exact
carrier-to-effective-declaration chain.

For `TEMPORARY_UNVERSIONED_CARRIER`, exact carrier-class and instance-chain
resolution are intentionally not applicable. The identity gate instead emits
a typed temporary-instance record bound to the verified generic declaration
and its current source SHA-256. That record participates in artifact-local
freshness, source-provenance fingerprints, and structured approval bindings.
Changes to the typed provenance, generic class/source, raw, request, or outputs
therefore invalidate the approval normally; the explicitly unavailable carrier
path does not itself make current preserved evidence stale.

An artifact may carry an `editorial_handoff` list. The durable structured form
binds each handoff to the artifact ID, chapter/section owner, exact versioned
evidence anchors, confirmed statement, qualification, intended placement, and
current/historical/future classification. It is copied into manifest
provenance for later book integration; it never edits reader-facing Chapter
text or starts the integration phase. Legacy handoff strings remain parseable
but are counted as incomplete audit inputs and cannot satisfy final PRE-10G
handoff gates until normalized from authoritative evidence.

The architecture is:

```text
individual real OMEdit raw captures
  -> deterministic crop/normalization when explicitly declared
  -> deterministic composed publication plate
  -> LaTeX figure
```

Upscaling is prohibited. A raw capture below the profile's native-pixel
threshold fails build rather than being enlarged. Capture date is recorded only
when evidence exists; filesystem timestamps are not invented as capture dates.

Technical validation covers existence, image dimensions, native DPI,
raw preservation, exact-copy ingestion, output hashes, and path confinement.
Semantic/content acceptance and author approval are independent review acts.
Production review evidence, when present, is book-owned at
`figures/reviews/<campaign>.json` with schema
[`cybsim-book-figure-review-v1`](schemas/cybsim_book_figure_review_v1.schema.json)
([example](examples/cybsim_book_figure_review_v1.example.json)); it can approve or reject an artifact but cannot
change technical validation. An effective approval is structurally bound to
the exact publication SHA-256, applicable review SHA-256, sorted raw SHA-256
set, artifact-local request and dependency fingerprints, and relevant source-
provenance fingerprint. Prose notes are never parsed as bindings. A legacy
note-only approval remains readable but is `legacy_unbound` and cannot produce
`PRE10G_CURRENT_APPROVED`. Changing any bound evidence invalidates the
effective approval without conflating review with technical validation.

## Layout profiles

Profiles are defaults, never immutable rules.

| Profile | Default | Rule |
|---|---:|---|
| `scientific_standard` | `1.00\textwidth` | Vector PDF publication when possible. |
| `scientific_compact` | `1.00\textwidth` | Reduced vertical aspect; useful for a compact single or dual-y plot. |
| `source_context` | `1.00\textwidth` | Maximize useful OMEdit class/navigation context. Listing-level token readability is not required. |
| `modelica_diagram` | `0.88\textwidth` | Retain meaningful components and connections. |
| `library_browser` | `0.45\textwidth` | Keep the hierarchy needed to locate the target. |
| `single_icon` | `0.30\textwidth` | Compact individual icon; allow an explicit per-figure override. |
| `book_native_standard` | `1.00\textwidth` | Exact versioned source-derived publication; no manual raw or scientific runtime. |

Raster captures must remain at least 300 effective dpi at the actual inclusion
width. LaTeX width may be reduced to meet the threshold while retaining visual
legibility; low-resolution captures are never upscaled. Exact source code for
reading belongs in a LaTeX listing rather than an enlarged `source_context`
screenshot.

## Scientific plots and normalized data

The reusable library accepts strictly increasing, finite data already
normalized to the display units declared by the request. Repeated event times
are retained deterministically by advancing non-increasing samples to the next
representable floating-point value. The normalized CSV is serialized with a
fixed column order and numeric representation.

Supported, backlog-justified layout intent is `single_axis`, `dual_y`, or
`multi_panel`. A right axis is explicit; dual-y is not a universal default. The
pilot's compact plot uses one linear time axis, concentration on the left,
administration rate on the right, and one combined legend. Publication output
is vector PDF and review output is PNG. Fixed metadata and style make repeated
generation hash-stable for identical normalized input.

For more than one declared panel, `multi_panel` uses a deterministic grid with
at most two columns and a shared time label. This keeps the four frozen Phase
10G plot contracts representable at the 6-by-9-inch publication scale without
heuristic layout or raster upscaling.

Real OpenModelica acquisition composes with
`flow-sim-modelica.prompt.md`. The runtime adapter supplies normalized data to
the figure library or the CLI `--plot-data ARTIFACT_ID=CSV` option. Transient MAT
or work paths are execution inputs, not author-request fields. Modelica source,
request, generator, normalized data, raw capture, and publication checksums are
recorded as applicable.

`build --artifact <id>` rebuilds only named production-v1 artifacts and merges
their generated records with any existing manifest records. Prepared but
unbuilt requests remain absent from manifest evidence, but request-complete
audit still reports and classifies them. This is the canonical path for
a bounded author-review revision that must not execute the rest of a prepared
campaign.

An unselected record is re-evaluated against its artifact-local dependencies
and structured review binding during that merge. If neither changed, its
`current/pass/approved` state and approval remain valid; a changing campaign
package hash alone cannot demote it.

`prepare --artifact <id>` likewise refreshes only the named artifact's capture
sheet records. It uses the committed capture sheet as its baseline, preserving
all unselected artifact and acquisition records byte-for-byte at the structured
record level while recalculating the selected artifact and global counts.

The `--artifact` selector is repeatable only for production-v1 `prepare` and
`build`. Unknown or duplicate IDs are rejected, and selected artifacts are
processed in request order. `audit`, `verify`, and `report` always inspect the
whole request set and join any available manifest/review evidence; the pilot
compatibility path remains whole-campaign.

## States and provenance

Every artifact keeps three independent states:

```text
freshness = current | stale | missing
validation = pass | invalid | not_run
review = author_review_required | approved | rejected
```

Global production audit derives exactly one campaign disposition per request.
Generic phase-aware campaigns use:

```text
DECLARED_OR_PROPOSED
READY_FOR_AUTHORIZED_PHASE
EXECUTED_OR_PRODUCED_AND_VALIDATED
CURRENT_APPROVED
```

Safety dispositions remain shared:

```text
GENUINELY_STALE
MISSING_REQUIRED_INPUT
MISSING_REQUIRED_OUTPUT
INVALID
```

Historical requests retain the exact established labels and fields without
migration:

```text
PRE10G_CURRENT_APPROVED
PHASE10G_EXECUTION_READY
PHASE10G_EXECUTED_AND_VALIDATED
PHASE10G_CURRENT_APPROVED
GENUINELY_STALE
EXPECTED_FUTURE_OUTPUT
MISSING_REQUIRED_INPUT
MISSING_REQUIRED_OUTPUT
AUTHOR_REVIEW_REQUIRED
INVALID
```

Its structured summary reports request/manual/scientific counts, dispositions,
required/present/hash-valid raws, incomplete handoffs, source-provenance gaps,
manifest duplicate/orphan/malformed evidence, and a gating campaign verdict.
Audit recomputes technical state from the complete required check set for each
artifact kind; it does not trust a stored aggregate `validation=pass`. A local
source-identity or manifest-evidence error invalidates only the affected request
while the rest of the request set remains reportable. Final PRE-10G can pass
with complete approved manual artifacts plus fully specified future Phase-10G
plots, without falsely calling those not-yet-generated plots
`current/pass/approved`.

For a request with `phase_order`, `--execution-phase` emits a generic
`phase_outcome`. A preparation phase with only later declared artifacts can
reach `CONTRACTS_PREPARED_AND_FROZEN`. In a productive phase, ready artifacts
make the phase `AUTHORIZED_PHASE_EXECUTION_IN_PROGRESS`; once all active
artifacts are executed or produced and technically valid, it reaches
`IMPLEMENTATION_AND_VALIDATION_COMPLETE` with `AWAITING_AUTHOR_REVIEW`.
Earlier lanes must be `CURRENT_APPROVED`; later lanes must remain declared.
After exact structured approvals, the review gate becomes
`AUTHOR_APPROVAL_RECORDED`. Manual artifacts never require scientific
evidence, scientific artifacts never require GUI raws, and source-derived
artifacts require neither.

When a historical request is explicitly activated with
`--execution-phase phase10g`, audit/verify instead emits the unchanged legacy
Phase 10G outcome. A valid mixture of approved manual
artifacts, executed-and-validated scientific artifacts awaiting author review,
and untouched execution-ready scientific artifacts is
`PHASE10G_EXECUTION_IN_PROGRESS`; it is truthful but not a passing phase gate.
Once all deferred scientific artifacts have
valid execution evidence, the technical state is
`IMPLEMENTATION_AND_VALIDATION_COMPLETE` with `AWAITING_AUTHOR_REVIEW`. This
phase verdict does not change the PRE-10G campaign verdict and never means
`DONE — AUTHOR APPROVED`; only a matching structured review binding can
establish the separate approved state.

Validation never implies review. Artifact request, relevant Modelica source, renderer contract,
normalized data, raw evidence, and output changes participate in dependency or
checksum freshness. OpenModelica- or OMEdit-version drift is advisory and does
not by itself stale a source-current artifact.

Generated production records carry per-artifact dependency evidence and a
fingerprint. The local request identity hashes campaign/output namespace,
material book-layout authority, and the normalized artifact, never the complete
consolidated request file.
Resolved layout/profile settings and exact live Modelica declaration evidence
are part of the artifact authority. Deferred live-model readiness resolves the
declared model class to one of its declared current source paths; file existence
alone is insufficient.
Its generator identity is an explicit artifact-kind-specific output-affecting
renderer contract,
rather than hashes of mixed audit/report code. The complete request SHA and
full tool hashes remain top-level campaign/package provenance. Thus an edit to
artifact B or campaign prose does not stale artifact A; an A request/raw/source/
data/renderer change still does. A scoped build replaces those fields only for rebuilt artifacts;
every output-affecting renderer/composer change must deliberately bump the
renderer contract version. Audit/report-only edits do not.
preserved records retain their previous fingerprint and are marked stale when
their current dependencies differ. A changed unselected raw, normalized
dataset, Modelica source, request, or generator therefore remains stale until
that artifact is rebuilt. The top-level campaign fingerprint remains a
compatibility baseline while preserved records still describe older
dependencies. Manifests created under the older campaign-bound artifact
fingerprint remain readable but are reported as a contract-migration gap until
their artifacts are rebuilt; they are not mislabeled as a proven material
source change.

## Phase 10G author workflow

The 54-item Phase 10G handoff is machine/import context, not a form for the
author to fill as 54 complete schemas.

1. `prepopulate_author_decisions()` imports the final handoff, current LaTeX
   labels/captions, current live-source facts supplied by the execution task,
   and the resolved pilot IDs.
2. It emits a non-executable author-decision package containing prepopulated
   IDs, kinds, objectives, targets, and only the unresolved scientific or GUI
   fields.
3. The author resolves those fields. Tooling owns every path, checksum, DPI,
   provenance fingerprint, and state.
4. Tooling emits a valid v1 request and runs `prepare`.
5. The author places required real PNGs under the sheet's canonical
   `manual-input/<campaign>/` directory.
6. Only then is the request ready for a later Phase 10G execution binding.

During that separately authorized phase, each deferred scientific artifact is
built through its individual contract with `--artifact <id>` and
`--execution-phase phase10g`. Whole-campaign `audit`, `verify`, and `report` use
the same explicit phase activation. The manifest records observed evidence;
the frozen request continues to say `execution.timing=deferred` throughout.

The post-pilot reconciliation is documentary readiness evidence; it does not start Phase 10G.
It must not be used as an effective canonical Phase 10G prompt.

## Validation

Run the focused suite through the canonical wrapper:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py `
  --scope sandbox --paths tests/test_cybsim_book_figures.py
```

Also parse the schema/example, exercise the live pilot compatibility path,
verify documentation links, run `git diff --check`, and rebuild the book by its
canonical LaTeX route when book sources change.
