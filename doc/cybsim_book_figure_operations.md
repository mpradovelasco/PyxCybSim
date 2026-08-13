# CybSim book figure operations

Status: `PRODUCTION_V1_MULTI_RAW_ACQUISITION_IMPLEMENTED_AND_VALIDATED_AWAITING_AUTHOR_COMMIT`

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

PyxCybSim may execute a live CybSim model or consume normalized runtime data,
but generated figures and results must not modify CybSim Modelica semantics.
Book-specific objectives stay in the book request; model-specific scientific
logic stays out of the generic figure runtime.

## Production request v1

The schema is
[`cybsim_book_figure_request_v1.schema.json`](schemas/cybsim_book_figure_request_v1.schema.json).
A minimal example is
[`cybsim_book_figure_request_v1.example.json`](examples/cybsim_book_figure_request_v1.example.json).

The only common author fields are:

- stable artifact `id`;
- `kind`: `scientific_plot` or `omedit_capture`;
- reader-facing `objective`;
- target chapter source and semantic figure label;
- an optional layout profile or width override.

An OMEdit request adds only the target class or instance list, required view,
navigation instructions, and context that must remain visible. A scientific
plot adds the model/data source, intended result series with display units,
and scientifically meaningful axis or panel intent. The established live-model
policy supplies simulation annotations; the author does not restate stop time,
solver, tolerance, runtime paths, output paths, checksums, tool versions, DPI,
or state fields.

Production v1 accepts two backward-compatible OMEdit capture forms:

- the original single-raw form, retained for the completed pilot and simple
  figures;
- a typed multi-raw form with `acquisitions` plus one declarative grid
  `composition` for publication artifacts that need several native views.

Each acquisition has a stable subview ID, typed target roles, one native view,
navigation, and a Keep-visible contract. Every parameter, configuration, or
structural dialog is classified explicitly as `CLASS_DEFAULT_DIALOG` or
`SPECIALIZED_INSTANCE_DIALOG`. A specialized dialog must identify its generic
declaration class, concrete carrier class, and exact instance path. Unresolved
author input is represented explicitly and blocks only the affected raw; it
cannot be silently defaulted.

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

An OMEdit artifact may carry an `editorial_handoff` list. It is validated as
request metadata and copied into manifest provenance for later book integration;
it never edits reader-facing Chapter text or starts the integration phase.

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
`cybsim-book-figure-review-v1`; it can approve or reject an artifact but cannot
change technical validation.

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

Real OpenModelica acquisition composes with
`flow-sim-modelica.prompt.md`. The runtime adapter supplies normalized data to
the figure library or the CLI `--plot-data ARTIFACT_ID=CSV` option. Transient MAT
or work paths are execution inputs, not author-request fields. Modelica source,
request, generator, normalized data, raw capture, and publication checksums are
recorded as applicable.

`build --artifact <id>` rebuilds only named production-v1 artifacts and merges
their generated records with any existing manifest records. Prepared but
unbuilt requests remain absent and unprocessed. This is the canonical path for
a bounded author-review revision that must not execute the rest of a prepared
campaign.

`prepare --artifact <id>` likewise refreshes only the named artifact's capture
sheet records. It uses the committed capture sheet as its baseline, preserving
all unselected artifact and acquisition records byte-for-byte at the structured
record level while recalculating the selected artifact and global counts.

The `--artifact` selector is repeatable only for production-v1 `prepare` and
`build`. Unknown or duplicate IDs are rejected, and selected artifacts are
processed in request order. `audit`, `verify`, and `report` always inspect the
whole generated manifest; the pilot compatibility path remains whole-campaign.

## States and provenance

Every artifact keeps three independent states:

```text
freshness = current | stale | missing
validation = pass | invalid | not_run
review = author_review_required | approved | rejected
```

Validation never implies review. Request, relevant Modelica source, generator,
normalized data, raw evidence, and output changes participate in dependency or
checksum freshness. OpenModelica- or OMEdit-version drift is advisory and does
not by itself stale a source-current artifact.

Generated production records carry per-artifact dependency evidence and a
fingerprint. A scoped build replaces those fields only for rebuilt artifacts;
preserved records retain their previous fingerprint and are marked stale when
their current dependencies differ. A changed unselected raw, normalized
dataset, Modelica source, request, or generator therefore remains stale until
that artifact is rebuilt. The top-level campaign fingerprint remains a
compatibility baseline while preserved records still describe older
dependencies. Manifests created before per-artifact fingerprints use that
campaign baseline conservatively until their artifacts are rebuilt.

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
