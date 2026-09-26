# PyxCybSim Workbench book figure operations

Status: P7R-A — PASS — AUTHOR APPROVED; P7R-B — PASS.
Date: 2026-09-26. Book Phases 7 and 7L are PASS / COMPLETE. Phase 7L
publication geometry and all five revised targets are AUTHOR APPROVED.
Figures 14.1 and 14.3 include the author's validated upward-placement refinement.

## Authority and scope

`mpradovelasco/PyxCybSim` owns actual Workbench behavior, accepted D1/D2
boundaries, this orchestration contract, schema and validation tooling.
`mpradovelasco/simulation_books`, physical `pyxcybsim/` tree, owns manuscript,
figures, acquisition evidence and `build.ps1`. A local `book/` link is only a
convenience. Resolve it to the live book checkout and verify its Git status
and remote before work; never prefer a copied tree over that authority.
CybSim source semantics and its book figure contract remain independent.

The precedent is [CybSim figure operations](cybsim_book_figure_operations.md):
immutable RAWs, generated evidence, deterministic derivation, hash/freshness
binding and independent author approval. Its current adapter hard-codes the
`cybsim` book root, OMEdit capture kinds and CybSim layout/identity semantics.
Those are inappropriate for a Windows Workbench capture. The separate
`tools/agent/pyxcybsim_book_figures.py` adapter reuses those principles without
changing or pretending to satisfy the CybSim schema.

The production direction is:

```text
book intent -> exact Workbench state -> genuine RAW -> observed provenance
-> deterministic publication derivative -> technical validation -> author decision
```

No capture, validation, build or approval changes simulation, model, solver,
units, dataset, metrics or external-runtime behavior. Product defects discovered
during acquisition are reported separately, never disguised in screenshots.

## Book ownership and request

All paths below are relative to physical `simulation_books/pyxcybsim/`:

```text
figures/campaigns/<request>.json
figures/fixtures/<fixture>/
figures/capture-sheets/<campaign>__<id>.json
figures/manual-input/<campaign>/<id>_raw.png    # or .jpg: actual acquisition format
figures/provenance/<campaign>/<id>.json
figures/generated/<campaign>/<id>.png
figures/manifests/<campaign>__<id>.json
figures/reviews/<campaign>__<id>.json
```

The existing Pyx book already owns `figures/` and has no `latex/` subroot.
Do not import CybSim's extra path level. `manual-input` preserves original
acquisitions from either route; its historical name does not imply manual-only.
The book's `figures/.gitattributes` disables line-ending conversion for hashed
campaign evidence and fixtures so a Git checkout preserves their exact bytes.

The [v1 schema](schemas/pyxcybsim_book_figure_request_v1.schema.json) defines
one figure per request, with campaign and artifact IDs, chapter/section/label,
objective, intended width in inches, minimum native dimensions, source and
fixture dependencies, exact UI state, visibility requirements and recipe.
Multiple requests may share a campaign. Author input declares intent; it does
not declare hashes, validation success, freshness or approval.

UI state identifies Standard/Advanced mode, the book-relative fixture,
project-relative open document, visible panels, selected node/tab and runtime
state. List what must appear and what must remain absent. Prefer a dedicated
fixture with no private data. Do not imply that D1/D2 ship Jupyter or execute
external experiments inside the GUI; refer to current packaged help and
[the operational contract](pyxcybsim_workbench_operational_layer.md).

## Acquisition and immutable RAWs

First probe the actual available Computer Use runtime; model names and
documentation do not prove desktop access. A successful library import alone
is insufficient: require a targetable real Workbench window, stable state
observation and a faithful native capture that can be preserved.

- `COMPUTER_USE`: launch through a supported route, use genuine application
  controls, inspect the settled state, and save the returned original image
  bytes exclusively to the prepared RAW path. Preserve its real format.
- `AUTHOR_MANUAL`: prepare the same capture sheet, give the author the exact
  launch/project/mode/panel/tab state, visibility requirements, minimum native
  dimensions and RAW filename. The author supplies only the untouched capture;
  the agent hashes, records provenance, derives and validates it. Wait at
  **P7R-A — AWAITING AUTHOR RAW CAPTURE** until it exists.

Run `prepare` before acquisition. Never overwrite an acquired RAW. A revised
capture receives a new artifact/request identity; retain the earlier evidence.
Reject incomplete, undecodable or undersized captures. No upscaling, invented
UI, altered labels, moved controls, fabricated dialogs or scientific values,
redrawing, reconstruction or AI-generated replacement screenshots are allowed.

Record observed acquisition route, exact Pyx source commit and runtime route,
Workbench version, actual UI state, Windows version, display scaling, native
capture geometry, UTC timestamp and capture tool identity. The provenance
schema is `$defs/provenance` in the request schema. Use book-relative fixture
identity and project-relative document names, not unnecessary private absolute
paths. Runtime source identity must be verified before capture. For D1/D2,
record the accepted artifact identity and verify its runtime/payload provenance;
an arbitrary source checkout does not prove which installed binary was captured.

## Derivation, size and freshness

The bounded v1 adapter implements two recipes:

- `exact_copy`: original PNG to publication PNG, byte-identical.
- `lossless_png`: decode an original PNG/JPEG and encode deterministic RGB PNG
  without resizing, cropping or changing decoded pixel values. The native JPEG
  remains the RAW; this recipe does not recover compression losses or claim
  lossless acquisition. The pilot's Computer Use API actually returns JPEG.

General editorial policy permits declared cropping/trimming, downscaling,
canvas placement, multi-RAW composition, labels, callouts, annotations and
controlled whitespace. Such recipes are **not implemented by v1** and are
rejected rather than silently substituted. A future bounded recipe must record
all source RAW hashes and exact operations, font/tool identities, coordinates,
tile sizes and per-tile effective DPI, with deterministic rebuild tests and
unchanged RAWs. An annotation must be visibly editorial and cannot masquerade
as an application control or change its meaning.

Require at least **300 effective DPI** at the intended inclusion width, using
actual decoded pixels, not embedded DPI metadata. Do not upscale to meet the
threshold. The Phase 7L publication layout follows the live CybSim monograph:
6 × 9 inches, 10 pt, twoside; inner 0.62 in plus binding offset 0.12 in,
outer 0.52 in, top 0.58 in, bottom 0.62 in; head/foot included, headheight
14 pt, headsep 9 pt, footskip 18 pt, heightrounded. TrimBox is [0 0 432 648].
The portrait text width is **4.74 in = 120.396 mm** (342.56021 TeX pt);
a full-width portrait raster needs **1422 native horizontal pixels** at 300 DPI.
The compiled body height is 526 TeX pt with the current font/rounding settings;
use the actual compiled geometry when later typography changes.

Wide whole-Workbench screenshots may use a normal book page with content
rotated 90 degrees through `pdflscape`. Compare compiled portrait and landscape
readability before choosing. The Phase 7L F1–F5 landscape image target is capped
at **6.25 in = 158.75 mm**, within the rotated body measure, requiring **1875
native horizontal pixels**. The macro uses the smaller of the available
linewidth and that cap; if a later layout changes the actual size, recertify
the target. The cap preserves >=300 DPI without upscaling: F1's 1920 pixels
give 307.2 DPI; F2–F5's 1894 pixels give 303.04 DPI. Portrait would give
405.063 and 399.578 DPI respectively but smaller UI text.

The historical Phase 7 A4 target was 154 mm (6.062992125984252 in), requiring
1819 pixels. Its requests, capture sheets, manifests and approvals remain
unchanged as historical evidence; they are not the new publication target.
Declare enough native height for the required UI state. DPI alone does not
prove readability: author review uses the final printed size and page context.

Generated manifests bind the current prepared capture sheet, request/provenance, source dependencies, fixture
bytes, tool/schema identity, RAW and output paths, file SHA-256, decoded pixel
identity, format/dimensions, recipe and effective DPI. The exact capture source
commit remains provenance; later documentation-only commits do not invalidate
unchanged product source. Changed relevant source/fixture bytes, recipe,
provenance, output or tool/schema requires renewed verification and review.
Never hand-fill a generated manifest or declare evidence valid from filenames.

### Publication-layout revisions of an existing acquisition

The v1 adapter's `capture_sheet()` binds the exact request SHA and intended
width. `evidence()` includes that sheet, request SHA, paths, width and effective
DPI in `content_fingerprint`; `review_state()` requires exact fingerprint,
campaign and artifact matches. A changed width therefore invalidates approval
for the changed target even when image bytes are identical. Chapter source and
PDF rotation are not directly hashed by v1; record orientation in the request
objective (which is hashed) and actual inclusion geometry in a separate
integration report. Do not claim that the hardcoded `NOT_INTEGRATED_PILOT`
manifest field verifies manuscript integration.

For a layout-only revision, create a new campaign/artifact identity and request;
prepare it through the unchanged canonical tool. Reuse the original RAW and
provenance as byte-identical copies at the new identity's derived paths, retaining
the original acquisition timestamp, runtime source and observed UI state. This
is **reuse of a recorded acquisition**, never a fresh capture. Record old/new
paths, hashes and fingerprints in a book-owned reuse report. Build and verify
through the tool; confirm the regenerated derivative is byte-identical to the
original. Leave all original evidence and reviews intact and create no copied
approval. The new target must receive its own explicit fingerprint-bound author
decision after publication-size PDF review. The Phase 7L campaign follows this
route; approval of the phase is not approval of its new publication targets.

During this bounded migration the manuscript may contain technically verified
new targets solely to produce a clearly identified development review PDF.
That is not approved publication integration or phase acceptance: stop for the
author decision, then verify the bound decision and final integration before
closeout/commit/push. No runtime, schema or tool changes are needed for reuse.

Before any author decision, a demonstrated tooling defect may require metadata
recertification without a new capture. Preserve the superseded manifest unchanged
in the book's reports, mark it NONCURRENT, record the defect and correction, and
regenerate current evidence through the corrected tool. This narrow exception
does not permit changing RAW/publication bytes or migrating author approval.
Changed capture content still requires a new artifact identity.

## Commands and author decision

Run from the PyxCybSim orchestrator root with `om_env`; substitute physical
paths for `<BOOK_ROOT>` and the book-owned request:

```powershell
conda run --no-capture-output -n om_env python tools/agent/pyxcybsim_book_figures.py prepare --request <REQUEST_JSON> --book-root <BOOK_ROOT> --pyx-root .
conda run --no-capture-output -n om_env python tools/agent/pyxcybsim_book_figures.py build --request <REQUEST_JSON> --book-root <BOOK_ROOT> --pyx-root .
conda run --no-capture-output -n om_env python tools/agent/pyxcybsim_book_figures.py verify --request <REQUEST_JSON> --book-root <BOOK_ROOT> --pyx-root .
```

`prepare` makes the deterministic capture sheet; `build` derives output and
manifest; `verify` reads current evidence without repairing it. Technical PASS
is independent of `author_review_required`. Inspect the publication image and
repeat a build to establish deterministic output before requesting review.

The author alone supplies the decision. Record it under `$defs/review`, bound
to the exact manifest `content_fingerprint`, campaign/artifact, author, time
and explicit decision evidence. Tooling never issues approval. Allowed states:

- `AUTHOR_APPROVED`: the bound publication may be used after integration QA.
- `CONTRACT_APPROVED_PUBLICATION_DEFERRED`: explicit author approval can close
  P7R-A as a production-contract pilot, but the image remains unapproved for
  publication. Phase 7 must obtain image approval before final acceptance.
- `AUTHOR_REJECTED`, missing or stale decision: P7R-A is not PASS.

When the processed pilot is technically valid but undecided, report
**P7R-A — AWAITING AUTHOR REVIEW**. Do not infer approval from tool success,
silence, a previous version or a general instruction to perform this task.

No manuscript integration is required for P7R's one pilot. Record its target
chapter/section and proposed figure label, and explicitly mark the actual
LaTeX reference check as not integrated. Phase 7 integration must verify the
real path, label, width, freshness, current author approval and rendered page.

## Canonical PyxCybSim book build

The physical book's `README.md` and `build.ps1` own the build interface.
From physical `simulation_books/pyxcybsim/`:

```powershell
# Development validation
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Clean
# Final editorial/release acceptance
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Clean -Release
```

The supported sequence is pdfLaTeX, Biber, pdfLaTeX, pdfLaTeX, with
`--disable-installer`, shell escape for minted, isolated `build/book/` output,
tool-resolution/version records and native transcript. Configure only the
process-local `PYXCYBSIM_PDFLATEX`, `PYXCYBSIM_BIBER` and
`PYXCYBSIM_LATEXMINTED` overrides when PATH is insufficient. Never install
packages without explicit author approval or replace this interface with an
independent raw `pdflatex` acceptance sequence.

All builds reject unresolved citations/cross-references. `-Release` additionally
rejects reader-facing `\pendingfigure` and `\placeholderbox` calls before
compilation. Existing legitimate manuscript placeholders can block release
while **the build contract remains valid**. Do not edit them merely to pass
P7R. Final release requires their resolution under separately authorized book
work and a successful release build plus visual QA; technical build PASS alone
is not editorial approval.

## Historical P7R coordination state (superseded by completed Phase 7)

Operational Readiness remains closed. P7R is a separate bounded coordination
task and does not write either Phase 7 chapter. The book-owned pilot request is
`figures/campaigns/p7r-workbench-pilot.json`, artifact
`workbench-model-validation`. Its report records the live build results and
pilot provenance. On 2026-09-25 the author explicitly approved both this contract
and the exact pilot. The book-owned decision at
`figures/reviews/p7r-workbench-pilot__workbench-model-validation.json` binds
`AUTHOR_APPROVED` to manifest fingerprint
`e22b249dd212af5ccdcc569a94667fa2a2400363e558664170e2626d0b7b903d`.
RAW, derivative and generated manifest remain unchanged; verification reports
PASS / CURRENT / AUTHOR_APPROVED. This does not approve future or changed images.

Both gates are closed. P7R-C updates `doc/docsource_extension_external_layer.md`
to **Phase 7 — READY** and its existing Phase 7 prompt references this screenshot
contract and the canonical builder. **PHASE 7 READINESS CLOSURE — PASS**;
**BOOK PHASE 7 — READY TO EXECUTE**. Read the book-owned P7R report for evidence.
Operational Readiness remains closed and Phase 7 has not been executed.
