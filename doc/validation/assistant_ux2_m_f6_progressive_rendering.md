# UX2-M-F6 — Progressive scientific rendering

## F6-A — Reproduction and design

The reviewed starting object is `1afbc18aa053e12eb39318b61eb781ae8dfb5e13`,
descended from published `main` at `d7766fbd9b7efbda5fbc4e756b6536d01c3c22e6`.
The isolated checkout is `notes/ux2-m-f6-render-budget` on
`codex/l6-ux2-m-f6-render-budget`. The Assistant presentation layer owns
the change. Each stored turn's original Markdown is authoritative. Source
spans, inert HTML, PNGs, document resources and cache entries are derived.

The author's native Windows probe used logical DPI 96, measured DPR 1.25
and 10 pt. The first 21 expressions used 261,544 of 262,144 decoded bytes.
Expression 22, the first equation in section 3, independently used 85,440 bytes
at 534 × 40. The remaining allowance was 600 bytes. The remaining 12 expressions
all rendered independently as a group. Repeating the full window repeated the
cutoff. The diagnostic attributed both individual complexity and batch
exhaustion to `math_resource_limit`.

The probe and original receipt are in the reviewed checkout under
`notes/agent-runs/2026-11-07/` as `ux2mf_smoke_render_probe.py` and
`ux2mf_author_smoke_render_budget_105835.log` (exit 0). The fixture
`ux2mf-smoke-response-replay.txt` is reconstructed from pasted Markdown.
Its LF UTF-8 SHA-256 is
`4908dd33b1049559489788ec83da743843ddbe74992bcade3857b7c42913fe06`.
It has 3,869 characters, 33 spans and nine display blocks. The original
provider transport was unavailable.

### Pipeline and predecessor measurements

The transcript slices the original turn to at most 4,000 characters
(and 50 lines for compact previews). The delimiter lexer uses bounded source
context to preserve fencing, code spans, escapes and partial formulas. The
render thread sends at most 64 expressions of 2,000 characters each to an
isolated Python worker. The worker parses the restricted grammar, composes
MathText paths, draws one Agg RGBA raster, encodes PNG with Pillow and returns
base64 plus geometry and baseline in JSON. Its outline and raster checks used
the remaining result allowance as the next expression's raster allowance.
Parent stdout ingress is capped at 512 KiB. After JSON shape checks the parent
validates each base64 PNG, IHDR, CRC, scanline filter bytes, exact inflate size
and aggregate decoded cost. Qt validates again before decoding and registers
only local QImage resources. Width and descent drive native text layout.
The 24-row pool holds decoded resources and the 24-entry result LRU holds
encoded strings. Overlapping reader windows can retain duplicate encoded
images. Each document's resources are released on rebinding or retirement.

The same operative editable installation reproduced the predecessor with
Python 3.12.13, Matplotlib 3.11.2, Pillow 12.3.0 and PySide6 6.11.2.
From the F6 root, run with `QT_QPA_PLATFORM=windows` and
`conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux2mf6_baseline --hard-timeout 90 -- python -I notes/agent-runs/2026-11-07/ux2mf6_baseline.py`.
It exited 0 in `notes/agent-runs/2026-11-07/ux2mf6_baseline_113121.log`.

| Predecessor allocation or payload | First 21 | Separate tail of 12 |
|---|---:|---:|
| Largest individual Agg RGBA raster (bytes) | 96,000 | 85,440 |
| Total decoded cost (bytes) | 261,544 | 208,720 |
| Encoded PNG payload (bytes) | 28,668 | 22,212 |
| Base64 payload (bytes) | 38,248 | 29,628 |
| JSON stdout (bytes) | 39,350 | 30,091 |
| Parent validation time (ms) | 0.79 | 0.58 |

The first result took 822 ms. Native document construction and first paint
took another 304 ms in this cold standalone probe. The first document held
261,544 QImage bytes. The observed parent peak working set was 78,385,152
bytes. Maximum sampled child peak working set and commit were 64,065,536 and
183,377,920 bytes. Process metrics include library and native allocations.
The payload table identifies logical allocations and avoids adding them to
process totals again.

### Selected architecture

| Option | Decision |
|---|---|
| A — Render individual viewport fragments and evict images in place | Would need stable fragment geometry and selection remapping as inline literals are replaced. Keep the existing native document and reader navigation. |
| B — Bounded batches in an on-demand reader page | Selected. Keep the existing worker and bounded text window. Admit validated products in reading order, and continue from a source boundary when a display page fills. |
| C — Recalibrate the single worker result | The replay needs 470,264 decoded bytes at DPR 1.25 and a longer reply could fill the new limit. A larger result would also increase transport and parent allocation bounds. |

Use distinct limits for one formula, one worker reply and one native page.
Keep the effective 256 KiB per-formula and per-reply limits and the 512 KiB
stdout limit. A worker returns an explicit deferred suffix when a valid
individual raster would overflow its reply. The render thread advances
through successful and terminal slots, retries the deferred suffix in a new
bounded worker and preserves successes across later failures. Up to four
sequential worker launches share the existing 15-second operation deadline.
Cancellation owns the slot until cleanup. No backlog of offscreen pages is
enqueued.

A document page may hold up to 768 KiB of validated RGBA and up to 256
resources. The measured replay fits at 470,264 bytes. The larger display
allocation accommodates higher DPR while leaving each decode and worker
reply at the reviewed ceiling. The 24-row pool gives a structural decoded
ceiling of 18 MiB. A separate 2 MiB encoded-payload LRU, also capped at 24
entries, controls overlapping windows. The native document owns decoded
images independently of LRU membership, so evicting an encoded result does
not churn a visible row. Rebinding a document releases all old images
before decoding replacements. Use the same finite resource-name slots in
each document. Qt's native handler reads a supplied QImage directly.
[Qt 6.11.2 image resource handling](https://github.com/qt/qtbase/blob/v6.11.2/src/gui/text/qtextimagehandler.cpp#L52-L66)

The result carries its admitted source range. The reader retains the original
bounded text while work is pending. Wheel and Page Up/Down traverse forward
or backward from a mathematical source boundary, with the existing overlap
for ordinary text windows. Each independently admissible formula can fit in
a fresh page. Style and DPI changes, view retirement and session changes
invalidate stale deliveries. Turn identity, source range, effective style
and render generation bind the result to its current row. Local resource
indices distinguish repeated formulas. Keep native text selection, wide
equation scrolling, original Copy and the existing dock.

The worker protocol distinguishes operation deferral from pathological math,
timeout, cancellation and transport failure. A page continuation is an
ordinary reading state with its own technical detail. Keep literal notation
for terminal formula errors. Retry is local and reserved for transient
presentation failures and manual pause.

### Qualification plan

Use the exact reconstructed replay at native Windows DPR 1.25 and 10 pt.
Compare the source-order products and clipboard, scroll through section 3
and back, and capture the native transcript. Exercise mixed valid and
invalid formulas, more than 64 small expressions, wide and large formulas,
byte and count pressure, overlapping forward and reverse windows, cache
eviction, theme and font changes, resize, conversation switches, close and
child reaping. Record first useful display, time through the replay, process
memory, logical allocations, cache occupancy and worker concurrency. Use
the canonical wrappers, QSettings guards and separate native/offscreen
processes. Restore the original reviewed editable binding after validation.

**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**
