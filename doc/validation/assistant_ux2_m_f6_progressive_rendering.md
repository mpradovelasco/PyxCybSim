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

## F6-B and F6-C — Implementation and allocation bounds

The child checks each formula against the full individual cap before admitting
it to a batch. A valid raster that would overflow the batch produces
`math_batch_deferred` for the remaining suffix. The parent accepts this
marker only in a suffix following a validated image. A malformed, oversized
or aborted reply has a separate outcome. An invalid formula, a formula that
exceeds the individual bound or a later failed batch leaves accepted images
in the page. The 15-second deadline covers all launches for that page, with
the existing separate cleanup allowance. Off-thread work is limited to one
requested page, with one child and its bounded pipe exchange at a time.

The reader carries actual source offsets through composition. It uses the
forward prefix or backward suffix that fits and advances from its boundary.
Ordinary adjacent windows can overlap in prose up to 200 characters. The
reader avoids carrying edge images into the overlap so they cannot consume
the next page's allowance before it advances. Advancing edges keep eligible
formulas whole. A direct seek into the middle of a span can show a partial
literal until the reader reaches a window containing the whole formula.
Scrolling within a populated page reuses its document. A style change,
retirement or reuse releases old resources. Selection holds the current
projection until deselection. The source-position bar and both scroll axes
continue to work with Qt keyboard and mouse input.

`math_resource_limit` now describes an individual bound. `math_display_deferred`
describes a page continuation and offers reading guidance in Display details.
Syntax, parse, timeout, cancellation, transport and Qt decode outcomes have
separate codes. A Qt decode failure leaves the escaped source alternative
visible and drops the unresolved image URL. Retry appears for transient
outcomes and manual pause. Both Copy actions use the original turn.

| Allocation | Enforced bound and lifetime |
|---|---|
| Source and grammar | The GUI uses 4,000-character slices and the existing 200,000-character lexical context. A formula has at most 2,000 source characters, eight brace and paired-delimiter levels, three matrices, 6 × 6 grid bounds, 48 scalar components, 2,000 glyphs and rules, and 200,000 path vertices. |
| Child raster | At most 2,048 pixels per axis and 256 KiB RGBA per image within the existing pixel cap. The Agg canvas is local to encoding one image. The parser, path, PNG, encoder and JSON temporaries share the 512 MiB child-process OS limit. |
| Worker result and pipe | At most 64 formulas and 256 KiB summed decoded cost in a reply. Uncompressed PNG scanlines add at most one filter byte per row. With four or more RGBA bytes per row, aggregate pre-deflate data is at most 327,680 bytes. PNG headers and deflate overhead, base64 expansion of four bytes per three binary bytes, and JSON are separate from that cost. Child stdout serialization and parent ingress each enforce 512 KiB, which bounds the accepted binary PNG payload to less than 384 KiB after JSON overhead. |
| Parent validation | One bounded stdout buffer per exchange. The current JSON parse incurs transient strings and containers in addition to the results already accumulated for the page. Each PNG's geometry and exact bounded inflate are checked before retaining its encoded string. An individual inflate allows at most 256 KiB plus 2,048 filter bytes and an overflow probe byte. The Qt path repeats this validation before asking Qt to decode. |
| In-flight page | At most four child replies and 256 image slots per page. The result retains at most 768 KiB of charged decoded cost and at most 2 MiB of encoded payload. Work done on a batch that crosses a page boundary can be discarded and requested again at that boundary. |
| Resident Qt resources | At most 768 KiB per document and 24 pooled rows, giving 18 MiB of charged QImage data per Workbench transcript. Rebinding clears old images before replacement. Validation, decode and paint may use additional temporary native memory. Qt receives QImage resources directly. The resource-name namespace is finite per document. |
| Encoded cache | Both 24 pages and 2 MiB of ASCII base64 payload across the LRU. It also retains bounded markup, keys, offsets and diagnostics. The old LRU plus an in-flight or newly inserted page can temporarily hold up to 4 MiB of encoded payload before eviction. Eviction leaves a currently projected Qt document intact. |

The predecessor's structural payload allowances were 6 MiB of resident
QImage data and at most 12 MiB of encoded reply payload across its cache.
F6 budgets 18 MiB and 2 MiB respectively. These limits account for the
renderer's retained image data. The measured process peaks below also include
Python, Qt, loaded libraries, transient decoding and native window buffers.
Workbench and simulation services share the parent process, whose overall
memory usage is measured separately from the enforced renderer budgets.

The grammar in `assistant_math.py` retains the reviewed code-span, grid and
entity protections. The worker still uses isolated Python and
`TextPath(usetex=False)`. The existing egress and Windows Job Object checks
remain applicable. Only the renderer and transcript production modules
changed. Workbench delivery, stored turns, the native dock and provider
controls continue through their existing entry points.

## F6-D — Matched native memory and timing

The paired probe ran in fresh native Qt processes with the same renderer
dependencies and 540 × 620 logical-pixel transcript, black foreground,
96 logical DPI, measured DPR 1.25 and 10 pt. It sampled Windows working set
and private commit with psutil at 8 ms intervals. The operating-system
peak counters for each observed PID and simultaneous sample totals are
separate measurements. Timing is a local observation from this machine.

| Measure | Reviewed predecessor | F6 candidate |
|---|---:|---:|
| Original text visible (ms) | 14.3 | 13.9 |
| Compact preview math ready (ms) | 788.6 | 771.5 |
| Expanded page ready (ms after Show more) | 845.6 for 21 | 1,567.3 for 33 |
| Child launches for preview and expansion | 2 | 3 |
| Maximum simultaneous math children | 1 | 1 |
| Native expanded QImage bytes | 261,544 | 470,264 |
| Encoded LRU bytes for both windows | 72,512 | 99,932 |
| Expanded native image decode (ms) | 0.710 | 1.212 |
| Expanded document population, including decode (ms) | 8.888 | 8.819 |
| Parent peak working set / commit (MiB) | 82.27 / 44.83 | 79.91 / 44.42 |
| Maximum observed child peak working set / commit (MiB) | 60.50 / 173.72 | 60.72 / 174.43 |
| Peak simultaneous sampled working set / commit (MiB) | 142.36 / 217.13 | 140.62 / 214.45 |

The two F6 expanded replies carried 37,226 and 27,820 stdout bytes. They
contained 27,172 and 20,552 PNG bytes, expanded to 36,256 and 27,420 base64
bytes. Parent validation took 0.724 and 0.521 ms. The largest admitted
image was 96,000 RGBA bytes, with 96,040 bytes including filter bytes during
validation. The second batch's largest image was 85,440 RGBA bytes. These
figures measure distinct allocation stages.

The first section 3 equation has the same 534 × 40 raster geometry as the
isolated predecessor expression. The SHA-256 of the ordered concatenation
of all 33 PNGs is
`239e9d83ae98c8ee0bdd9c1d6cd053f21bf6ec665e7bd2998f7e7d56c6102968`
in both F6 and the predecessor's prefix plus independently rendered tail.
The integrated Workbench test additionally verified every source span and
native image alternative, scrolled every image into the viewport, resized
at the bottom, returned to the start with zero new launches and compared
the original clipboard bytes.

The paired probe receipts are
`ux2mf6_memory_predecessor_final_115445.log` and
`ux2mf6_memory_candidate_115510.log`, both exit 0. See the command table
for the saved-file runs.

### Source chain

| Increment | Local commit |
|---|---|
| F6-A — Reproduction and resource design | `f3d494f08ecff49e7be0863cc15526b6fef6744b` |
| F6-B — Batch protocol, compositor, bounded PNG projection | `37cc23080e95813341ab25544f2a183d1f9de289` |
| F6-C — Native reader continuation, release and encoded LRU | `e49a32dae6aa245926336416601d4dfd824b0f0b` |
| F6-D — Reconstructed fixture and native regression | `328d78ab5ef99971fd9a8ac5d464e1bb98786be3` |
| F6-D — Raster-safe crossing-window test fixture | `b4f3da926d0ca757258ebfd19614bc029d4cc248` |

The last F6-D commit pins the saved code and tests. F6-E records the
qualification, updates the reader help and appends the roadmap entry.

### Native Workbench results

The tracked replay fixture is `tests/fixtures/assistant_scientific_replay.json`.
Joining its lines with LF restores the recorded hash, including whitespace
on otherwise blank lines. Native test timings include widget events.
Keyboard traversal timing includes processing the events and taking the
section 3 capture. The heartbeat is a 10 ms Qt timer; the listed value is
the largest observed gap during the test.

| Measured DPR at 96 logical DPI and 10 pt | 1.0 | 1.25 | 1.5 |
|---|---:|---:|---:|
| First source text (ms) | 30.2 | 26.3 | 29.6 |
| Expansion to all 33 native images (ms) | 1,517.7 | 1,534.0 | 2,239.2 |
| Forward traversal (ms) | 33.8 | 38.6 | 47.4 |
| Maximum heartbeat gap (ms) | 30.9 | 38.5 | 44.8 |
| Expanded QImage bytes | 314,120 | 470,264 | 665,984 |
| Encoded LRU bytes, compact and expanded | 84,320 | 108,464 | 132,296 |
| Child launches, preview plus expansion | 3 | 3 | 5 |
| Child launches on return to start | 0 | 0 | 0 |

The 18-expression pressure case uses the replay's 85,440-byte section 3
equation at DPR 1.25. Nine images cost 768,960 bytes. A tenth would reach
854,400 bytes against a 786,432-byte document cap. Forward and reverse
reader navigation reached every source span. The pressure detail showed
scroll guidance without a Retry action. The 257-small-formula case advanced
from the actual four-batch limit and rendered the remaining formula in a
fresh page. Tests also cover overlapping text windows, repeated source
positions, image release and encoded eviction, selection during delivery,
and the 1–5 formula corpus with inline math, matrices and aligned systems.

The worker security run admitted the 4 KiB control allocation and denied
512 MiB plus 4 KiB. It exercised the existing egress guard, command and
entity rejection, isolated imports, malformed PNG and transport rejection,
timeouts and cancellation. A failed second batch preserved the first image
for both malformed replies and deadlines. Native session replacement and
Workbench close reaped the deliberately blocked second child and discarded
its delivery after a real first batch.

The native captures include
`pytest-temp/pytest-l3p5otj5/test_author_replay_all_33_in_n0/f6-author-section-3-1.25.png`
and
`pytest-temp/pytest-l3p5otj5/test_native_scientific_convers3/ux2-m-dark-True-narrow-right.png`
under the F6 dated run directory. Visual inspection found the expected
subscripts, differentials, signs and sums in section 3 and full-size
wide-equation access in Dark. The native geometry suite exercised both
themes, both dock states and narrow/wide viewport sizes. The focused
Windows dock fit regression passed. The previous real drag-to-dock,
floating geometry and Z-order evidence remains in the
[UX2-M-F report](assistant_ux2_m_f_author_smoke.md).

### Saved-file commands and receipts

Run from the F6 root with prefix `conda run --no-capture-output -n om_env`.
Use `python` after the prefix for direct runs. For overlay runs use
`notes/agent-runs/f6-venv/Scripts/python.exe`. The overlay shares the
operative environment's dependencies. Logs are under
`notes/agent-runs/2026-11-07/` in the F6 root unless indicated otherwise.
The wrappers log expanded commands and exit codes.

For the test table, use `<interpreter> tools/agent/run_tests.py --scope sandbox --paths`,
the filenames in the table prefixed with `tests/gui/`, then
`--timeout <seconds> --maxfail 6 -- -p no:cacheprovider -o faulthandler_timeout=40`
and any specified filter. Native lanes set `QT_QPA_PLATFORM` and
`PYXCYBSIM_S3_QT_PLATFORM` to `windows`. DPR 1.0, 1.25 and 1.5 use
`QT_SCALE_FACTOR` 0.8, 1 and 1.2 on the native 1.25 host, and
`PYXCYBSIM_F6_EXPECTED_DPR` set to the expected effective ratio. Offscreen
lanes set both platform variables to `offscreen`. All QSettings guards
reported unchanged.

| Lane | Test files and extra arguments | Seconds | Exit / result | Receipt |
|---|---|---:|---|---|
| Native DPR 1.25 | `test_assistant_scientific_rendering.py test_assistant_matrix_rendering.py test_assistant_progressive_rendering.py test_assistant_scientific_transcript.py test_assistant_long_reader.py test_workbench_assistant_polish.py` | 220 | 0 / 157 passed | `pytest_sandbox_tests_gui_test_assistant_scientific_rendering.py_tests_gui_test_assistant_matrix_rendering.py_t_115515.log` |
| Native DPR 1.0 | `test_assistant_progressive_rendering.py test_assistant_scientific_transcript.py` | 145 | 0 / 18 passed | `pytest_sandbox_tests_gui_test_assistant_progressive_rendering.py_tests_gui_test_assistant_scientific_transcrip_115652.log` |
| Native DPR 1.5, corrected fixture, overlay | `test_assistant_progressive_rendering.py test_assistant_scientific_transcript.py` | 145 | 0 / 18 passed | `pytest_sandbox_tests_gui_test_assistant_progressive_rendering.py_tests_gui_test_assistant_scientific_transcrip_120024.log` |
| Corrected boundary at DPR 1.25 and 1.0, overlay | `test_assistant_progressive_rendering.py`, `-k char_windows_keep_crossing_formula_and_overlap` | 90 each | 0 and 0 / one passed each | `pytest_sandbox_tests_gui_test_assistant_progressive_rendering.py_120111.log`, `pytest_sandbox_tests_gui_test_assistant_progressive_rendering.py_120119.log` |
| Native dock fit at DPR 1.25 | `test_workbench_llm_ux1.py`, `-k windows_floating_assistant` | 90 | 0 / one passed | `pytest_sandbox_tests_gui_test_workbench_llm_ux1.py_115810.log` |
| Offscreen chat and UX1 | `test_workbench_llm_chat.py test_workbench_llm_ux1.py` | 180 | 0 / 77 passed, one Windows-only skip | `pytest_sandbox_tests_gui_test_workbench_llm_chat.py_tests_gui_test_workbench_llm_ux1.py_115816.log` |
| Offscreen UX2 | `test_workbench_llm_ux2.py` | 140 | 1 / 62 passed, inherited Reasoning-tooltip assertion | `pytest_sandbox_tests_gui_test_workbench_llm_ux2.py_115857.log` |
| Offscreen UX2 scoped | `test_workbench_llm_ux2.py`, `-k 'not test_model_selector_uses_whole_compatible_profile_without_discovery'` | 140 | 0 / 62 passed, one deselected | `pytest_sandbox_tests_gui_test_workbench_llm_ux2.py_115924.log` |
| Import boundaries and bundled help | `test_workbench_import_smoke.py`, `-k 'non_qt_services_import or gui_shell_modules_import or help_does_not_import or services_package_import'` | 100 | 0 / four passed, 28 deselected in each run | `pytest_sandbox_tests_gui_test_workbench_import_smoke.py_115951.log` and overlay `pytest_sandbox_tests_gui_test_workbench_import_smoke.py_120526.log` |

The first DPR 1.5 lane had 17 passes and one test fixture failure
(`…115728.log`, exit 1). The wide synthetic crossing-window fixture
needed 262,824 bytes at 144 render DPI. The preserved per-formula limit
is 262,144 bytes. Its native worker returned `math_resource_limit` in
`ux2mf6_boundary_fixture_115849.log`. The test-only correction reduced
that synthetic raster while retaining the same source-boundary case.
The author replay passed in both DPR 1.5 lanes.

For monitored commands, use
`<interpreter> tools/agent/run_monitored.py --label <label> --hard-timeout <seconds> --`
and the trailing command below. The log timestamp follows the label.

| Label / seconds | Trailing command | Exit / result | Receipt |
|---|---|---|---|
| `ux2mf6_origin_main` / 45 | `git -c http.lowSpeedLimit=1000 -c http.lowSpeedTime=15 ls-remote --exit-code origin refs/heads/main` | 0 / published main verified | `ux2mf6_origin_main_113138.log` |
| `ux2mf6_memory_predecessor_final` and `ux2mf6_memory_candidate` / 90 | `python -I notes/agent-runs/2026-11-07/ux2mf6_native_memory.py predecessor` and the same command with `candidate`. Both set native Windows QPA and scale 1. | 0 and 0 / matched samples and identical ordered PNG digest | `ux2mf6_memory_predecessor_final_115445.log`, `ux2mf6_memory_candidate_115510.log` |
| `ux2mf6_candidate_env` / 120 | `python tools/agent/env_check.py --require llm` | 0 / operative dependencies available | `ux2mf6_candidate_env_115501.log` |
| `ux2mf6_candidate_imports` / 75 | `python -I -c <interpreter, distribution and four Assistant module origins>` | 0 / candidate origins. The receipt has the exact Python argument. | `ux2mf6_candidate_imports_115458.log` |
| `ux2mf6_ruff_final` / 90 | `python tools/agent/check_changed_ruff.py --base 1afbc18aa053e12eb39318b61eb781ae8dfb5e13` followed by the five changed Python files listed below | 0 / zero current or new diagnostics | `ux2mf6_ruff_final_120055.log` |
| `ux2mf6_git_fsck_final` / 120 | `git fsck --full --no-dangling` | 0 / Git integrity | `ux2mf6_git_fsck_final_120057.log` |
| `ux2mf6_lifecycle` / 100 | `python tools/agent/check_notes_lifecycle.py` | 0 / documentation lifecycle | `ux2mf6_lifecycle_120524.log` |
| `ux2mf6_whitespace` / 75 | `git diff --check 1afbc18aa053e12eb39318b61eb781ae8dfb5e13` | 0 / whitespace | `ux2mf6_whitespace_120525.log` |
| `ux2mf6_pip_check` / 60 | `python -m pip check` | 1 / inherited `jupyterlab-dash 0.1.0a3` platform residue | `ux2mf6_pip_check_115957.log` |

The locked running launcher caused `WinError 32` in the initial
`python tools/agent/install_editable.py --no-deps` attempts
(`install_editable_114042.log` in F6 and `install_editable_114051.log` in
the reviewed root, both exit 1). The author closed Workbench, then the
reviewed reinstall and isolated origin checks passed. The development
overlay was created with monitored
`python -m venv --system-site-packages notes/agent-runs/f6-venv`
(`ux2mf6_create_overlay_114212.log`, exit 0), installed with the canonical
no-dependency wrapper (`install_editable_114219.log`, exit 0) and checked
with isolated Python (`ux2mf6_overlay_imports_114228.log`, exit 0).
The final direct run temporarily installed the F6 source with the same
canonical wrapper (`install_editable_115450.log`, exit 0). The final
reinstall from the reviewed root and the isolated origin check there
(`install_editable_120000.log` and `ux2mf6_restored_reviewed_120008.log`)
both exited 0. The interpreter, `core`, renderer and distribution metadata
resolve to the original `om_env` and `notes/ux2-m-f-review-fix` binding.

## F6-E — Scope and review handoff

Inspected the canonical agent instructions, operational guide, roadmap,
documentation lifecycle, UX2-M and UX2-M-F reports, the author diagnostic
probe and its replay, and the independent fixes `6869eaf`, `4f4fb05` and
`1afbc18`. Code inspection covered `assistant_math.py`,
`assistant_rendering.py`, `assistant_transcript.py`, `llm_assist.py`, the
Assistant dock and Workbench close path, the existing GUI tests and the
canonical wrappers.

The changed Python paths are
`gui/pyxcybsim_workbench/widgets/assistant_rendering.py`,
`gui/pyxcybsim_workbench/widgets/assistant_transcript.py`,
`tests/gui/test_assistant_scientific_rendering.py`,
`tests/gui/test_workbench_assistant_polish.py` and
`tests/gui/test_assistant_progressive_rendering.py`. Other changes are
the replay fixture, `gui/pyxcybsim_workbench/resources/help/assistant-workflows.md`,
this report and the additive LLM roadmap entry.

Review the reply-suffix validation, shared deadline, batch boundary and
cancel/reap ownership first. Check page cuts in both directions, copy and
selection through a projection, reuse of local Qt image keys, encoded
eviction with a live document, and the resident-byte accounting. Repeat
the native replay and pressure tests at the exact source pin. Reading
very long answers uses multiple bounded pages. High-DPR or complex
formulas can still reach genuine individual limits. Direct seeks can
cut through a span, and text beyond the lexical bound remains literal.
Changing the style, revisiting an evicted page or reversing into a
different range can require a fresh child.

For the short author smoke, use the F6 checkout and its local overlay
entry point `notes/agent-runs/f6-venv/Scripts/pyxcybsim-workbench.exe`
under `conda run --no-capture-output -n om_env`, or close
Workbench before a temporary canonical editable install and restore the
reviewed binding afterwards. Reopen the earlier 33-formula reply, select
**Show more**, and scroll through section 3 and the remaining formulas.
Scroll back to the beginning and compare **Copy original Markdown**.
Narrow or float the Assistant, try horizontal scrolling on a wide
equation, switch Light/Dark and recheck the existing docking gesture.
For a local fixture replay without a provider, run
`test_author_replay_all_33_in_native_reader` in the native test lane.

The historical mixed Qt offscreen incident and Dark scrollbar-thumb
contrast P3 remain separate. Hardware multi-monitor DPI movement, a new
manual native drag gesture, POSIX resource enforcement, real-provider
execution and scientific runtime suites were outside this qualification.
The author smoke and independent review are pending. Global L6-UX2
acceptance remains pending.

**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**
