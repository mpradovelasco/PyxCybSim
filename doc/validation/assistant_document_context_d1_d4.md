# Assistant D1–D4 — local implementation evidence

## Integration gate — 2026-11-04

Implementation authorized with `ROADMAP_EXECUTION_MODE = auto_continue_until_blocked`.
The earlier design-only stop is superseded by the author's explicit resume task.
This report records local implementation, not publication, independent acceptance,
or real-provider scientific-functional acceptance.

Fetched `origin/main`: `6ac1f2d887aedfff35d8ccfdd15fa77d99c61e4b`.
The published quantity-normalization correction is present. No UX2-R-F commit
was cherry-picked or rewritten. Dedicated worktree:
`notes/worktrees/assistant-d1-d4`, branch `codex/assistant-document-context-d1-d4`.
The primary design and existing review worktrees remain unchanged.

Controlled `git cherry-pick -x` integration:

| Original | Integrated | Scope |
|---|---|---|
| `e426fa9603cd68ec399b6edab329d233b87855c2` | `d57f852f4dc7c16c9a4e03063988265a45e78b6d` | Independent F2 maintenance |
| `cdb0e2cd38a4077ff0451586d923e102fb51ff8b` | `73a1d7a68a19ba6bbdf4cc8d8821aae8efc11f06` | D1–D4 design |

The roadmap append conflict retained both published UX2-R-F acceptance and local
F2/design records. History is linear; both source commit footers are retained.
F2 remains unpublished and not author accepted.

### Reproducible environment and baseline

Validation uses a disposable offline clone at
`$env:TEMP/pyx-d1d4-20261104` of `C:/DesarrolloyDatos/Areas/Working/Python/om_env`.
The operative environment and its editable installation were not changed.
In the clone only, the canonical editable installer selects this feature worktree;
F2's removal plan unlinked only `jupyterlab-dash` 0.1.0a3, then removal was applied.
No dependency upgrade or provider qualification is claimed.

Logs below are relative to this worktree's `notes/agent-runs/2026-11-04/`.
All commands use `conda run --no-capture-output --prefix $dPrefix`, where
`$dPrefix = Join-Path $env:TEMP 'pyx-d1d4-20261104'`, unless specified.

| Command (after Conda prefix) | Exit | Receipt |
|---|---|---|
| `python tools/agent/install_editable.py --no-deps` | 0 | `install_editable_173031.log` |
| `python tools/agent/run_monitored.py --label d1d4_remove_plan --hard-timeout 120 -- conda remove --prefix $dPrefix --offline --dry-run --json jupyterlab-dash` | 0 | `d1d4_remove_plan_173044.log` |
| `python tools/agent/run_monitored.py --label d1d4_remove_clone --hard-timeout 120 -- conda remove --prefix $dPrefix --offline --yes jupyterlab-dash` | 0 | `d1d4_remove_clone_173120.log` |
| `python tools/agent/run_monitored.py --label d1d4_env --hard-timeout 120 -- python tools/agent/env_check.py` | 0 | `d1d4_env_173133.log` |
| `python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_context_continuity.py tests/gui/test_workbench_context_continuity.py tests/gui/test_workbench_continuity_smoke_recovery.py --timeout 240 --maxfail 1 -- -o cache_dir=notes/agent-runs/2026-11-04/d1d4-cache` | 0; 143 PASS | `pytest_sandbox_tests_test_llm_context_continuity.py_tests_gui_test_workbench_context_continuity.py_tests_gui_t_173136.log` |

Clone creation used operative `om_env` only to launch the monitor:
`python tools/agent/run_monitored.py --label d1d4_clone --hard-timeout 1200 -- conda create --yes --offline --prefix $dPrefix --clone C:/DesarrolloyDatos/Areas/Working/Python/om_env`.
Exit 0; `d1d4_clone_171927.log`. Baseline test QSettings snapshots are retained
beside the test log; no settings mutation was reported. Worktree/index were clean
at the integration gate, before this implementation increment.

**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**

## D1 — resource policy, streaming acquisition and explicit strategies

Implemented in core LLM contracts/admission, Workbench service/viewmodel and
secondary document-strategy presentation. No scientific/runtime layer changes.
`DocumentResourcePolicy` is frozen in BudgetPolicy/preparation/authorization
identity. Defaults remain compatible; Documents is a separately selected preset.
Every authorized fallback intersects the RDX estimate, output reservation,
framing/margin, complete-input and actual serialized-body guards, including the
client's final checkpoint. Declarations remain distinct from qualification.

| Resource | Documents hard maximum / default | Compatibility |
|---|---|---|
| Physical UTF-8 bytes per file / collection | 8,388,608 / 16,777,216 | 512,000 / 2,000,000 |
| Mandatory item / aggregate characters | 512,000 / 512,000, at most 16 items | Existing Compact/Full files |
| Complete composed input characters | 640,000 | 160,000 |
| Canonical and every native wire body bytes | 4,194,304 | 1,048,576 |
| Read/decoder buffer | 65,536 bytes | Streaming also used by compatibility |
| Staged range plan | at most 64 ranges, each 64–512,000 characters | Explicit ordinary requests only |
| Resident sessions / total retained RAM | unchanged: 8 / 32 MiB | Existing owner/residence admission |

Typed callers can lower resource bounds, never raise installation maxima. The
selection and wire limits are independent; worst-case escaping may hit wire
admission before character admission. No bytes-to-tokens equality is assumed.
Output/reasoning product quotas and provider qualification were not raised.

Pre-policy benchmark: `python tools/agent/run_monitored.py --label d1_measure
--hard-timeout 120 -- python tools/agent/benchmark_document_context.py`, exit 0,
`d1_measure_173603.log`. On native Windows/clone Python, 512,000-character ASCII,
mixed Unicode and escaped samples peaked at 3,475,472 / 12,874,898 / 4,678,994
traced bytes, with 560,826 / 804,640 / 977,526 serialized bytes; 0.0029–0.0064 s.
These are measured sample allocations, not worst-case process RAM or tokenizer
bounds. The selected ceiling leaves preparation headroom within bounded process
work; separate 32 MiB residence admission remains authoritative. No invisible
spool or persistent document store was added.

Acquisition hashes the complete inert source in 64 KiB blocks, validates UTF-8
and control content, keeps BOM/newline character offsets exact, and retains only
chosen ranges. One identity pass serves multiple ranges of the same selected
file at each freshness checkpoint. Secret scanning runs on complete bounded
selected strings, so chunk boundaries cannot bypass it. Cancellation propagates
from local acquisition/preparation/execution workers. Exact hashes remain the
freshness authority. Sparse decoder checkpoints are bounded diagnostic facts;
no unchecked random byte seeking is introduced.

Full/excerpt inclusion stays mandatory. The document chooser explicitly replaces
a chosen mandatory file with partial RAG only on its corresponding user action;
the existing RAG extraction/embedding limits and separate authorizations are
preserved. Large-file RAG is **not** silently expanded. Staged reading plans whole
coverage but sends only the explicit chosen stage via ordinary independently
authorized Send. It does not autonomously issue calls, synthesize across stages,
or claim the plan is completed analysis. Scope/hash/range are rechecked. These
deliberate limits avoid borrowing compaction authority for documents.

Focused command (same Conda prefix as above):
`python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_document_context.py tests/gui/test_workbench_document_context.py tests/gui/test_workbench_llm_attachment_recovery.py tests/gui/test_workbench_llm_budgeting.py tests/test_llm_context_plan.py tests/test_llm_message_budget.py --timeout 240 --maxfail 1 -- -o cache_dir=notes/agent-runs/2026-11-04/d1d4-cache`.
Exit 0, **277 PASS**, receipt `pytest_sandbox_tests_test_llm_document_context.py_tests_gui_test_workbench_document_context.py_tests_gui_test__174512.log`.
An earlier development run (`...174358.log`, exit 1, 25 pass) detected an overly
broad acquisition item guard; it is now scoped to the new preset, preserving
the existing explicit collection-recovery regression. QSettings guard unchanged.
The new tests exercise >96k items, multiple large files, multibyte UTF-8, exact
ranges/hashes, cancelled reads, bounded excerpt allocation, staged/partial
coverage, every fallback, unknown capacity, resource refusal, drift and denied
remote authorization. Synthetic fakes are not real-provider qualification.

Ruff: initial diagnostic exit 1 (`d1_ruff_174437.log`), modified import blocks
sorted (`d1_import_sort_174506.log`, exit 0). The canonical monitored
`check_changed_ruff.py --base 73a1d7a68a19ba6bbdf4cc8d8821aae8efc11f06` over all
changed Python paths reports **0 new diagnostics**, exit 0,
`d1_ruff_delta_174624.log`; 8 inherited client diagnostics remain untouched.
Whitespace/lifecycle and final continuity compatibility receipts are recorded
at D1 closeout before commit. The sandbox Conda launch initially returned
"system cannot execute" (exit 1); unchanged managed-escalation retry passed.

D1 closure: the same test prefix with paths
`tests/test_llm_context_continuity.py tests/gui/test_workbench_context_continuity.py tests/gui/test_workbench_document_context.py tests/test_llm_rag.py`
and unchanged timeout/cache options returned exit 0, **191 PASS**;
`pytest_sandbox_tests_test_llm_context_continuity.py_tests_gui_test_workbench_context_continuity.py_tests_gui_t_174816.log`.
These runs overlap and are not summed as unique tests. This includes disposed-
owner delayed/queued notifications, active-owner switching, cancellation and
independent RAG stage authorization. `run_monitored.py --label d1_lifecycle
--hard-timeout 120 -- python tools/agent/check_notes_lifecycle.py` exited 0,
`d1_lifecycle_174830.log`; `git diff --check` exit 0. The next phase is D2,
with its executable prompt written into roadmap 37.28. No provider calls beyond
fakes, operative environment mutations or remote writes occurred.

## D2 — bounded long-text reading

D1 commit: `865b89066c90ee08b5a6195c4ac0dd8fc628fba6` (clean gate).
The existing `assistant_transcript.py` row/worker/cache remains authoritative for
presentation. Show more / Show less replaces Next part. Collapsed height is
eight font lines; expanded height is capped at twenty font lines and two thirds
of the transcript viewport. A per-message position scrollbar and wheel/Page
Up/Down slide 4,000-character render windows with 200-character overlap. Native
scrolling within the window precedes a slide; upward navigation starts at the
previous window's lower edge. Whole originals stay outside QTextDocuments.
At most 24 resident rows/cache entries and one render worker remain. No full
large rich-text document is built on the GUI thread; synchronous placeholders
are also at most 4,000 Unicode characters (up to 8,000 Qt UTF-16 units).

Expansion/positions follow immutable turn identity in this RAM transcript and
clear with its owner. Revision/style checks reject stale worker results, even
when a new owner reuses a logical turn identity. Late rich rendering preserves
local scroll fraction; a visible selection defers replacement/window sliding.
Native selection works within the loaded window; selecting across unloaded
windows is not implemented. Complete Markdown, response and code-block copying
still freezes the original across nested events and row recycling. Boundary-
crossing notation may remain literal; math capabilities are not expanded.

Validation (same isolated Conda prefix and cache options as D1):

- `python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_assistant_long_reader.py tests/gui/test_workbench_llm_chat.py tests/gui/test_assistant_matrix_rendering.py tests/gui/test_workbench_assistant_polish.py --timeout 300 --maxfail 1 -- -o cache_dir=notes/agent-runs/2026-11-04/d1d4-cache`: exit 0, **69 PASS**, `pytest_sandbox_tests_gui_test_assistant_long_reader.py_tests_gui_test_workbench_llm_chat.py_tests_gui_test_ass_175436.log`.
- Earlier development run `...175316.log`: exit 1, 23 pass; former tests required
  an unbounded row taller than the viewport. Those assumptions were updated for
  the requested capped preview while preserving latest-turn visibility checks.
- With `PYXCYBSIM_S3_QT_PLATFORM=windows`, `QT_SCALE_FACTOR=1.5`, the same wrapper
  with only `tests/gui/test_assistant_long_reader.py --timeout 180` returned
  exit 0, **9 PASS**, `pytest_sandbox_tests_gui_test_assistant_long_reader.py_175554.log`.
  Actual native DPR was **1.875** (OS scale multiplied by requested scale), DPI
  96; this is not mislabeled as measured DPR 1.5. Light/Dark, docked/floating,
  keyboard focus, complete copying and bounded height passed. Four unmodified
  native PNG captures are named by `D2_CAPTURE` in that receipt; the dark floating
  capture was visually inspected. Final settled captures are retained at closure.
- Native 1,230,000-character / 100-turn navigation samples: p95 **6.85 / 6.48 ms**
  Light/Dark, retained browser count 5, RSS growth **10,002,432 / 9,781,248 bytes**,
  under the focused 64 MiB growth guard. Samples share immutable originals and
  use a fake renderer for reproducibility; they do not benchmark MathText or a
  real provider. Existing matrix/render fallback tests exercise the real renderer.
- `run_monitored.py --label d2_ruff --hard-timeout 120 -- python tools/agent/check_changed_ruff.py --base 865b89066c90ee08b5a6195c4ac0dd8fc628fba6 gui/pyxcybsim_workbench/widgets/assistant_transcript.py tests/gui/test_assistant_long_reader.py tests/gui/test_workbench_llm_chat.py`: exit 0, no new diagnostics, `d2_ruff_175330.log`.

Final updated-fixture, Ruff/lifecycle/whitespace receipts follow before commit.
No transcript storage, renderer trust, network, scientific or UX2-M contract was
changed. D3 is the next authorized increment.

D2 closure: final reader-only wrapper command above exits 0, 9 PASS,
`pytest_sandbox_tests_gui_test_assistant_long_reader.py_175827.log`, with settled
captures and unchanged QSettings. Two preceding fixture runs (`...175724.log`,
exit 1 / 5 pass; `...175754.log`, exit 1 / 7 pass) exposed offscreen native-window
activation limits. Actual focus remains asserted on native Windows; offscreen
asserts StrongFocus navigation policy. No runtime workaround was introduced.
Final Ruff comparison: exit 0, `d2_ruff_close_175735.log`. Lifecycle monitor
`--label d2_lifecycle --hard-timeout 120 -- python tools/agent/check_notes_lifecycle.py`:
exit 0, `d2_lifecycle_175805.log`. `git diff --check`: exit 0. No native/provider
semantic qualification is inferred from UI or fake-renderer performance.

## D3 — assisted recovery and one-operation reduced fidelity

D2 commit: `e528d4e7afd8276fbda22a3fc307e3794abee497` (clean gate).
Pure `ContextRecoveryDecision` is exposed by Workbench without I/O. Visible actions
distinguish selection/acquisition, mandatory-document exhaustion, request/model/
wire capacity, unknown capacity, eligible history, strict size infeasibility,
format/completion, scientific omission/invention, stale input and expired consent.
Mandatory-document exhaustion offers document/settings choices, never a futile
history retry or historical-loss proposal. One primary notice retains detailed
diagnostics in Audit; published unchanged-request retry bounds remain.

Strict quantity normalization/token boundaries, nine sections, size/completion
checks, whole-pair preparation and necessary scientific-detail floor remain.
A separately prepared reduced Plan uses the same shared service/client and an
explicit omission instruction. It cannot accept malformed/incomplete/generic
output or invented lexical scientific quantities. Strict missing-quantity
diagnostic priority remains compatible with published tests. Lexical checking
cannot establish semantic fidelity, parameter association, negation, complete
non-quantitative retention or scientific truth. No real-provider failure is
reclassified from fake evidence.

### Ownership and authorization

`ReducedFidelityProposal` binds `ConsentOwner.session_id`, a revocable loss epoch,
logical conversation/project, immutable plan, preview/context/config, authorization
epoch, complete routes/fallbacks and pin hash/target. Draft/context edits invalidate
the loss epoch independently of strict session permission. Strict `scope()` refuses
reduced purpose. `LossDecision` records explicit affirmative loss acceptance and
the existing typed `ExecutionAuthorization`. Remote permission is independently
unchecked; loss alone cannot authorize transmission. Atomic begin/check/finish
allows one bounded operation. Replay, revocation, changed route/profile/resources,
cancellation or replaced owner prevent dispatch/application as appropriate. Shared
client retry/fallback limits remain disclosed; no new permission backend or UX2-E
general policy is introduced.

The scrollable risk dialog explains affected history/prior summary, target,
possible scientific loss, incomplete omission knowledge, preserved originals,
protected facts, destinations and additional call/cost exposure. Continue, preserve
and cancel remain outside the scroll area. No default/auto-default acceptance;
Escape/dismissal declines. Opening/inspecting/preparing pins sends nothing. The
pending ordinary question requires a fresh complete preparation and authorization.

### Scientific pins, lineage and lifecycle

At most 16 unique exact original quotations / 4,000 characters may be mandatory.
They bind original coverage/hash/range and remain untrusted historical data, not
verified science or a capacity guarantee. Subsequent generations inherit pins.
Overflow, ambiguous/changed originals and missing pins are rejected. Pin preparation
locks native editing and verifies visible text again at delivery; a programmatic
replacement cannot approve an old pin selection. Closing cancels the local job.

Summary tags distinguish strict, user-edited and deliberately reduced fidelity.
Known lexical omissions and the decision hash remain technical provenance; normal
context contains only a brief fidelity/uncertainty label and semantic summary.
Reduced ancestry remains reduced after strict recompression. Full strict restoration
would require rebuilding from authoritative originals; no automatic restoration is
claimed. Existing strict RAM instances default to strict; no durable Summary schema
is read/migrated. Legacy compactions keep their independent contract. New decision
and dispatch receipts are metadata only. Existing exact-payload inspection remains
in Audit. Dispatch routing retains the legitimate RAM owner and discards disposed-
owner orphans. History stays default-off and reopens original turns without transient
summaries, pins or loss/strict grants.

### Focal evidence

Same disposable Conda prefix/cache as D1. These overlapping runs are not summed.

| Paths after canonical `run_tests.py --scope sandbox --paths` | Timeout | Exit / result | Dated receipt |
|---|---|---|---|
| `tests/test_llm_reduced_continuity.py tests/test_llm_context_continuity.py` | 180 | development 1 / 31 pass; restored strict diagnostic priority | `pytest_sandbox_tests_test_llm_reduced_continuity.py_tests_test_llm_context_continuity.py_180939.log` |
| Same core plus `tests/gui/test_assistant_context_recovery.py tests/gui/test_workbench_continuity_smoke_recovery.py` | 240 | development 1 / 129 pass; fixture now verifies unchanged local automatic policy | `pytest_sandbox_tests_test_llm_reduced_continuity.py_tests_test_llm_context_continuity.py_tests_gui_test_assist_181149.log` |
| `tests/gui/test_assistant_context_recovery.py tests/gui/test_workbench_context_continuity.py tests/gui/test_workbench_continuity_smoke_recovery.py` | 240 | 0 / 52 PASS | `pytest_sandbox_tests_gui_test_assistant_context_recovery.py_tests_gui_test_workbench_context_continuity.py_tes_181259.log` |
| Core new/continuity; GUI new/continuity/smoke-recovery/sessions | 240 | 0 / 197 PASS | `pytest_sandbox_tests_test_llm_reduced_continuity.py_tests_test_llm_context_continuity.py_tests_gui_test_assist_181500.log` |
| Core new/continuity and GUI new; final pin-race/layout changes | 240 | 0 / 151 PASS | `pytest_sandbox_tests_test_llm_reduced_continuity.py_tests_test_llm_context_continuity.py_tests_gui_test_assist_181817.log` |
| `tests/gui/test_assistant_context_recovery.py`, native Windows | 180 | 0 / 18 PASS | `pytest_sandbox_tests_gui_test_assistant_context_recovery.py_181804.log` |

All include `--maxfail 1 -- -o cache_dir=notes/agent-runs/2026-11-04/d1d4-cache`.
The 197-test command's exact six paths were
`tests/test_llm_reduced_continuity.py tests/test_llm_context_continuity.py tests/gui/test_assistant_context_recovery.py tests/gui/test_workbench_context_continuity.py tests/gui/test_workbench_continuity_smoke_recovery.py tests/gui/test_workbench_llm_sessions.py`.
Native settings: `PYXCYBSIM_S3_QT_PLATFORM=windows`, `QT_SCREEN_SCALE_FACTORS=1`,
`QT_SCALE_FACTOR=1.5`; actual DPR **1.875**, not claimed as 1.5. Risk-dialog PNG
named `D3_CAPTURE` was visually inspected. QSettings guards unchanged.
Tests cover strict success/infeasibility, separate decisions, refuse/close/Escape,
expiry, pins/missing/overflow/races, invalid/incomplete output, prior-summary and
draft integrity, source/profile/fallback/policy changes, one-call/replay bounds,
pre-dispatch cancellation/no false receipt, after-dispatch cancellation/revocation,
session switch, late results and History reopen. All provider evidence is fake.

Import-only Ruff normalization: `d3_import_sort_181253.log`, exit 0. Monitored
`check_changed_ruff.py --base e528d4e7afd8276fbda22a3fc307e3794abee497` over all D3
Python paths: exit 0, no new diagnostics, `d3_ruff_181514.log`. Final lifecycle,
whitespace and diff checks follow before commit. D4 is the next authorized phase.

D3 closeout: `run_monitored.py --label d3_ruff_close --hard-timeout 120 -- python
tools/agent/check_changed_ruff.py --base e528d4e7afd8276fbda22a3fc307e3794abee497`
with the same D3 paths returned exit 0, no new diagnostics,
`d3_ruff_close_182252.log`. `run_monitored.py --label d3_lifecycle --hard-timeout
120 -- python tools/agent/check_notes_lifecycle.py`: exit 0,
`d3_lifecycle_182300.log`. `git diff --check`: exit 0. Final diff inspected across
consent, shared execution and GUI lifecycle; no scientific, runtime, environment
or remote-reference change. Continue automatically to the recorded D4 gate.

## D4 — integrated local closeout

D3: `5d180fb38971b8ac5cbe9baf24d0541076cefd44`.
**D1–D4 — IMPLEMENTED / VALIDATED LOCALLY / INDEPENDENT REVIEW PENDING.**
No publication, author acceptance, global L6-UX2 acceptance or real-provider
scientific-functional PASS. The original real-provider rejection remains
unclassified without its original Audit diagnostic/finish/level evidence.

Six combined deterministic scenarios cover initial strict compaction; multiple
>96k mandatory documents with exact inclusion; actual RDX pressure triggering one
history-only compaction then the pending question; explicit loss with original
pins followed by a separately authorized ordinary remote question; selection and
mandatory-route refusal followed by working recovery; complete preparation
resource measurement; and the independent RAG acquisition envelope. Originals,
prior valid summaries, drafts and authorization boundaries are asserted at their
relevant failure points. Stages are independently chosen ordinary requests,
without autonomous execution or a claim of exhaustive scientific analysis.

### Demonstrated integration corrections

- Existing 480×700 attachment-recovery tests found a duplicate new action grid
  consuming reader space. Source-specific selection/removal, Excerpt and request
  details now retain priority; the redundant grid is hidden for that path.
- Existing Memory/model-family recovery retains its primary explanation and
  independent actions; generic context recovery cannot override those controls.
  A new regression covers the specialized Required Memory message.
- Actual Sources/RAG size, embedding and missing-route-window diagnostics now
  offer useful document/stage or model-setting choices. The Documents preset
  does not raise those independent limits. A >512k source is refused before calls.
- An exact original pin can restore a previously omitted quantity. The current
  omission ledger removes that restored value while retaining reduced ancestry,
  pin provenance and published strict quantity normalization. A new shared-service
  regression verifies restoration without falsely retitling fidelity strict.

### Validation evidence

[Command receipts](assistant_document_context_d1_d4_commands.md) retain exact
executed child commands, exits and log paths, including development failures.
The Conda prefix, wrappers and native environment variables are recorded above.
All receipts below are under this worktree's `notes/agent-runs/2026-11-04/`.

| Gate | Exit / result | Log |
|---|---|---|
| 16-path core assistance/client/contracts/RDX/dialogue/continuity/document/loss/RAG/Sources/Memory/compaction/History | 0 / **1,009 PASS** | `pytest_sandbox_tests_test_llm_assistance.py_tests_test_llm_client.py_tests_test_llm_contracts.py_tests_test_ll_182725.log` |
| 14-path main GUI matrix | 0 / **345 PASS** | `pytest_sandbox_tests_gui_test_assistant_document_workflow.py_tests_gui_test_assistant_context_recovery.py_test_183054.log` |
| Renderer/Memory/legacy compaction/secondary/budget/UX2-S1/S2 supplemental matrix | 0 / **349 PASS, 2 deselected** | `pytest_sandbox_tests_gui_test_workbench_llm_chat.py_tests_gui_test_assistant_matrix_rendering.py_tests_gui_tes_183831.log` |
| Two excluded storage stress cases in a fresh process, **QPA offscreen** (classification corrected after independent review) | 0 / **2 PASS, 71 unrelated deselected** | `pytest_sandbox_tests_gui_test_workbench_llm_secondary_views.py_183833.log` |
| F2 runtime-detection/wrapper compatibility | 0 / **55 PASS** | `pytest_sandbox_tests_test_runtime_detection.py_tests_test_agent_run_tests.py_183214.log` |
| Final Memory/budget/recovery priority | 0 / **108 PASS** | `pytest_sandbox_tests_gui_test_workbench_llm_memory_ux.py_tests_gui_test_workbench_budget_diagnosis.py_tests_gu_183644.log` |
| Final RAG/loss/workflow | 0 / **109 PASS** | `pytest_sandbox_tests_gui_test_assistant_document_workflow.py_tests_gui_test_assistant_context_recovery.py_test_184041.log` |
| Final pin restoration + published continuity + combined workflow/recovery | 0 / **159 PASS** | `pytest_sandbox_tests_test_llm_reduced_continuity.py_tests_test_llm_context_continuity.py_tests_gui_test_assist_184224.log` |
| Native reader, measured DPR 1.0 (`QT_SCALE_FACTOR=0.8`) | 0 / **9 PASS** | `pytest_sandbox_tests_gui_test_assistant_long_reader.py_183324.log` |
| Native reader/recovery, measured DPR 1.5 (`QT_SCALE_FACTOR=1.2`) | 0 / **28 PASS** | `pytest_sandbox_tests_gui_test_assistant_long_reader.py_tests_gui_test_assistant_context_recovery.py_183504.log` |

The large core/main-GUI/supplement/F2 paths are disjoint; smaller/final/native
runs overlap and must not be added as unique evidence. No full unrelated
scientific or historical 2,172-test matrix, real credentials or paid calls.
F2's earlier native-kernel Dash smoke remains its historical independent evidence;
it was not rerun or relabeled as scientific/provider acceptance.

Retained failures: main GUI `...182725.log`, exit 1 / 141 pass, exposed the dock
regression; `...183009.log`, exit 0 / 35 pass, validated its correction. Initial
supplement `...183214.log` reached a **Windows Qt access violation under offscreen**
in repeated floating storage-dialog stress, then hard timeout **124** at 300 s.
Stack/watchdog evidence remains. No storage-code workaround was inferred. Both
cases passed in a fresh **offscreen** process; the receipt explicitly records
`qpa=offscreen`, despite the original intended native launch. Separately, the
independent reviewer reports successful **Windows-native** reproduction in the
author's blocker-closure task. That is reviewer-reported evidence, not a native
qualification of this original receipt; no separate reviewer log path was supplied
in the task. The remaining matrix passes with those two cases excluded. The mixed
offscreen crash has no established root cause and is not definitively resolved.
Every before/after QSettings
pair compares unchanged: zero changed and zero missing-after receipts.

### Measurements and operational checks

Complete 500k-character Unicode/escaped document preparation: **11,703,025 traced
peak bytes**, **0.307 s**, **858,512 serialized bytes** (`...182545.log`, initial
5 PASS). This sample is not a worst-case total-process RAM guarantee. Native
1.23M-character reader at DPR 1.0: p95 **10.62 / 7.92 ms**, RSS growth
**6,643,712 / 6,569,984 bytes** Light/Dark. DPR 1.5: **9.26 / 7.76 ms**,
**8,728,576 / 8,568,832 bytes**. Five resident browsers, 4k-character windows.
Native PNGs/sample records remain in each receipt's pytest-temp directory;
captures were not edited. Renderer-fake performance does not qualify MathText.

Environment/import: `d4_env_182826.log`, `d4_import_182825.log`, both exit 0;
Python 3.12.13, core and Workbench service resolve to this isolated checkout.
Clone-only `pip check`: exit 0, `d4_clone_dependencies_183631.log`. Operative
`om_env` was not installed into, removed from or upgraded. F2 remains local,
independently reviewable, not published or author accepted.

Git fsck: exit 0, `d4_git_integrity_182826.log`. Read-only live refs: exit 0,
`d4_refs_183339.log`; remote/local main remain
`6ac1f2d887aedfff35d8ccfdd15fa77d99c61e4b`; no F2/design/feature remote branch
was returned. Existing branches/worktrees retain their starting identities.

Ruff development exit 1 (`d4_ruff_183023.log`) identified only an unused import
in the new workflow fixture, removed. Final delta: exit 0, zero new diagnostics,
`d4_ruff_final_184336.log`; eight inherited client diagnostics remain. Final
lifecycle/source verification commands and exits are in the command receipts.
Whitespace and staged-scope inspection pass before local commit.

Final exact-byte seal: `notes/agent-runs/2026-11-04/d4-source-closeout.json`,
**457 files**, SHA-256
`6c110ae00e1f3cda9bdfbaaa4340c5330fcfa90ddb726b31a6fdf429d5f51324`.
It records D3 HEAD plus the explicit D4 source/test/tool delta subsequently
committed with those exact bytes. Earlier `d4-source-final.json` is an intermediate
pre-correction seal. Reports lie outside the source seal. Verify after report
generation and commit; no manifest is overwritten.

Closeout receipts: `d4_source_verify_184905.log` exit 0 / UNCHANGED;
`d4_lifecycle_184919.log` exit 0; command export `d4_receipts_184912.log` exit 0.
The final export includes these completed receipts. A read-only sandbox check of
the separate review worktree returned permission denied; unchanged managed-
escalation retry returned exit 0 and confirmed both existing worktrees clean.
Local main/origin-main, F2 `e426fa9` and design `cdb0e2c` retain their exact
reported identities. The final commit SHA is reported at delivery, avoiding a
self-referential documentation commit.

[Independent-review handoff](assistant_document_context_independent_review.md)
records file groups, residual risks and author smoke. Review is pending. Unknown
capacity can still cause provider refusal under existing bounded unverified
policy. RAG remains partial with separate limits; stages require individual review,
without automatic synthesis. Cross-window selection, advanced LaTeX, durable
summaries/consent and cross-restart continuity are not implemented. Scientific
semantic fidelity needs the author's real-provider smoke. UX2-E, UX2-M, UX3 and
global L6-UX2 acceptance remain pending.
**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**

## Final focal blocker correction — 2026-11-04

Task classification: debugging/implementation and correction of validation evidence.
Starting branch `codex/assistant-document-context-d1-d4`, exact HEAD
`14df4215213fb28abfc3f0359f1f2f2837550f48`; clean worktree/index. Local main and
origin/main remain `6ac1f2d887aedfff35d8ccfdd15fa77d99c61e4b`; ancestry verified.
No redesign, publication, environment maintenance or changes to other worktrees.
Scope is one core continuity file, its two existing regression modules and the
three documentation locations repeating the mistaken storage classification.

### Mandatory scientific pins

The independent BLOCKER is reproduced: `pin.text in answer` accepted a pin
`5 mg` inside `15 mg`, `0.5 mg`, `-5 mg` or `5 mg/kg`. In the new synthetic
fixtures these alternative quantities are also present in the originals, so the
separate invention guard cannot mask pin failure. The originals contain only one
literal pin selection; harmless spacing disambiguates other numeric source text.
The pre-fix reproduction failed because generation did not raise, not because a
provider or authorization failed (`...211904.log`, exit 1).

Generation, edits (including no-op edits) and operational Summary reuse now use
one pin validator. It reuses the published UX2-R-F QUANTITY grammar, emphasis
cleanup and number/unit comparison; no independent quantity grammar, unit
conversion or numeric rewriting. Complete recognized quantity tokens are framed
only in a temporary comparison string, preventing substring matches even when a
correct quantity appears elsewhere. Raw generated/edited text and original pin
identity/ranges remain intact. Nonnumeric pins still require exact text; surrounding
nonnumeric text within numeric pins is also retained. Signs, exponent spelling,
case and compound units are preserved, while only established Markdown/whitespace
equivalences are admitted.

A mandatory recognized quantity must be present and absent from known_omissions.
Inconsistent operational summaries are rejected; explicit valid edits reconcile
the current omission ledger against retained quantities. Original-source freshness
checks remain unchanged. Invalid remote recovery results are not installed or
marked compacted: the prior valid summary, original conversation and pending draft
remain unchanged, job becomes inactive/error, one authorized fake generation only.
Strict failure, local pin preparation, affirmative loss decision and separate remote
authorization are exercised through the real Workbench coordinator.

### P3 receipt correction

The original `...secondary_views.py_183833.log` explicitly records **qpa=offscreen**
for both passing storage cases. Its table/prose and the corresponding roadmap/
handoff classification have been corrected; raw receipts/counts remain unchanged.
The author's new task separately reports the independent reviewer's successful
**Windows-native** storage reproduction. This is attributed reviewer evidence;
no separate reviewer log path was provided, and this correction does not pretend
that the original receipt was native or rerun those unrelated storage tests.
The original mixed offscreen crash has no proven root cause and is **not
definitively resolved**. No storage runtime changes were made.

### Exact focal validation receipts

Run from the existing isolated feature worktree. The validation overlay uses
om_env's installed packages without changing its installation or another agent's
environment. Define the exact prefix used below:

```powershell
$pinPython = (Resolve-Path 'notes/agent-runs/2026-11-04/d4-pin-env/Scripts/python.exe').Path
# Prefix for every wrapper below:
conda run --no-capture-output -n om_env $pinPython
```

Logs are under this worktree's `notes/agent-runs/2026-11-04/`.

| Command after prefix | Exit / result | Log |
|---|---|---|
| `tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_reduced_continuity.py --timeout 120 --maxfail 1 -- -k quantity_pin_rejects_substring_substitutions -o cache_dir=notes/agent-runs/2026-11-04/d4-pin-cache` | 1; pre-fix blocker reproduced (DID NOT RAISE) | `pytest_sandbox_tests_test_llm_reduced_continuity.py_211904.log` |
| `tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_reduced_continuity.py tests/gui/test_assistant_context_recovery.py --timeout 180 --maxfail 1 -- -k 'quantity_pin or complete_quantity_pin' -o cache_dir=notes/agent-runs/2026-11-04/d4-pin-cache` | 0 / 33 PASS | `pytest_sandbox_tests_test_llm_reduced_continuity.py_tests_gui_test_assistant_context_recovery.py_212009.log` |
| `tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_reduced_continuity.py tests/test_llm_context_continuity.py tests/gui/test_assistant_context_recovery.py tests/gui/test_workbench_context_continuity.py tests/gui/test_workbench_continuity_smoke_recovery.py --timeout 180 --maxfail 1 -- -o cache_dir=notes/agent-runs/2026-11-04/d4-pin-cache` | 0 / **228 PASS** | `pytest_sandbox_tests_test_llm_reduced_continuity.py_tests_test_llm_context_continuity.py_tests_gui_test_assist_212152.log` |
| `tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_reduced_continuity.py tests/gui/test_assistant_context_recovery.py --timeout 120 --maxfail 1 -- -k 'quantity_pin or complete_quantity_pin or quantity_elsewhere' -o cache_dir=notes/agent-runs/2026-11-04/d4-pin-cache` | 0 / **39 PASS**, overlaps above; final added boundary controls | `pytest_sandbox_tests_test_llm_reduced_continuity.py_tests_gui_test_assistant_context_recovery.py_212508.log` |
| `tools/agent/run_monitored.py --label d4_pin_ruff_final --hard-timeout 120 -- $pinPython tools/agent/check_changed_ruff.py --base 14df4215213fb28abfc3f0359f1f2f2837550f48 core/llm/continuity.py tests/test_llm_reduced_continuity.py tests/gui/test_assistant_context_recovery.py` | 0 / zero new diagnostics | `d4_pin_ruff_final_212337.log` |
| `tools/agent/run_monitored.py --label d4_pin_env --hard-timeout 120 -- $pinPython tools/agent/env_check.py` | 0 | `d4_pin_env_212344.log` |
| `tools/agent/run_monitored.py --label d4_pin_import --hard-timeout 120 -- $pinPython -c 'import sys; from pathlib import Path; import core; import core.llm.continuity as continuity; print(sys.executable); print(core.__file__); print(continuity.__file__); assert Path(core.__file__).resolve().is_relative_to(Path.cwd()); assert Path(continuity.__file__).resolve().is_relative_to(Path.cwd())'` | 0 / exact worktree imports | `d4_pin_import_212351.log` |

Tests include all four reviewer substitutions on generation, edit and full remote
recovery; seven positive variants (literal, no gap, tab, NBSP, one line break,
number emphasis and whole-quantity emphasis); signed exponents/compound units;
original identity/nonnumeric-context preservation; known-omission consistency;
no-op edit validation; and a false pin occurrence with the correct quantity
elsewhere. Existing authorization/revocation, owner-switch/History-reopen,
cancel/pre-dispatch/no-false-receipt/late-result and UX2-R-F normalization tests pass.
QSettings guards unchanged. All providers synthetic; no real scientific/provider
qualification and no repetition of the full 1,009-core/694-GUI matrices.

Retained setup/development failures: relative executable path rejected by Conda
(exit 1; task trace); offline build isolation lacked build-dependency resolution
(`install_editable_211749.log`, exit 1), corrected using installed build tooling;
an initial ambiguous dense fixture (`...211838.log`, exit 1), then disambiguated;
first Ruff run (`d4_pin_ruff_212205.log`, exit 1), only new-test import order and
assertion style, corrected. No production changes were made for environment issues.
Overlay creation was monitored via operative Python:
`conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label d4_pin_venv --hard-timeout 120 -- python -m venv --system-site-packages notes/agent-runs/2026-11-04/d4-pin-env`, exit 0,
`d4_pin_venv_211509.log`. Canonical `tools/agent/install_editable.py --no-deps`
with the prefix above, `PIP_NO_INDEX=1`, `PIP_NO_BUILD_ISOLATION=0`, exit 0,
`install_editable_211818.log`. Dependencies and the operative editable installation
were not altered. Old temporary prefixes were not modified.

The earlier 457-file seal applies to candidate **14df421 only**. New focal seal:
`d4-pin-correction-source.json`, SHA-256
`1707b717454970eb86946ffb9d80b45991a3606fd25b2ea2daef9c8ef74b6f72`,
created with `tools/agent/run_monitored.py --label d4_pin_source --hard-timeout 120 -- $pinPython tools/agent/source_manifest.py create notes/agent-runs/2026-11-04/d4-pin-correction-source.json`,
exit 0, `d4_pin_source_212524.log`. Final lint/lifecycle/whitespace and source
verification receipts follow before the single local correction commit.

Final gates (same prefix, all exit 0):

| Command after prefix | Receipt |
|---|---|
| `tools/agent/run_monitored.py --label d4_pin_lint --hard-timeout 120 -- $pinPython tools/agent/check_changed_ruff.py --base 14df4215213fb28abfc3f0359f1f2f2837550f48 core/llm/continuity.py tests/test_llm_reduced_continuity.py tests/gui/test_assistant_context_recovery.py` | `d4_pin_lint_212754.log`; zero new diagnostics |
| `tools/agent/run_monitored.py --label d4_pin_lifecycle --hard-timeout 120 -- $pinPython tools/agent/check_notes_lifecycle.py` | `d4_pin_lifecycle_212754.log` |
| `tools/agent/run_monitored.py --label d4_pin_source_verify --hard-timeout 120 -- $pinPython tools/agent/source_manifest.py verify notes/agent-runs/2026-11-04/d4-pin-correction-source.json --sha256 1707b717454970eb86946ffb9d80b45991a3606fd25b2ea2daef9c8ef74b6f72` | `d4_pin_source_verify_212756.log`; exact bytes unchanged |

`git diff --check` and the final staged whitespace/scope inspection return 0;
only the six scoped files above change. The single correction commit is identified
in the delivery report (a commit cannot contain its own SHA). No remote operation,
merge, history rewrite, branch switch or publication was performed.

Both findings are remediated locally; independent re-verification remains pending.
A lexical safeguard does not prove scientific meaning, quantity association or
semantic fidelity. Real-provider author smoke and global acceptance remain pending.
**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**

## Author technical acceptance and publication authorization — 2026-11-04

The author explicitly accepts the complete F2 + D1–D4 campaign technically and
 authorizes publication following the final independent verdict
**PASS — D1–D4 BLOCKER CLOSED**. Approved implementation:
`96d07fc5bf12b255bb1ea42721db290ac8050ec5`; published parent baseline:
`6ac1f2d887aedfff35d8ccfdd15fa77d99c61e4b`.
This addendum supersedes earlier pending technical-review/acceptance statements;
it preserves their historical evidence. It does not establish scientific-functional
or global L6-UX2 acceptance.

### Complete linear campaign provenance

| Commit | Increment / origin |
|---|---|
| `d57f852f4dc7c16c9a4e03063988265a45e78b6d` | F2; `cherry-pick -x` from `e426fa9603cd68ec399b6edab329d233b87855c2` |
| `73a1d7a68a19ba6bbdf4cc8d8821aae8efc11f06` | Design; `cherry-pick -x` from `cdb0e2cd38a4077ff0451586d923e102fb51ff8b` |
| `865b89066c90ee08b5a6195c4ac0dd8fc628fba6` | D1 expanded bounded documentary context |
| `e528d4e7afd8276fbda22a3fc307e3794abee497` | D2 bounded expandable long-text reader |
| `5d180fb38971b8ac5cbe9baf24d0541076cefd44` | D3 actionable recovery and explicit reduced-fidelity consent |
| `14df4215213fb28abfc3f0359f1f2f2837550f48` | D4 integrated validation and handoff |
| `96d07fc5bf12b255bb1ea42721db290ac8050ec5` | Final mandatory-scientific-pin blocker and P3 receipt correction |

The independent D1–D4 review demonstrated a mandatory-pin quantity-boundary
BLOCKER and a P3 misclassification of the storage-test runtime. The final correction
reuses UX2-R-F complete-quantity comparison for generation and editing, checks
omission consistency, and retains nonnumeric pins/source identity. The final
independent verification closes the blocker. Earlier UX2-R reviews, minor-finding
remediations and owner-isolation closure remain recorded in their original report;
this acceptance does not reopen or replace those records.

F2 is technically accepted as part of this campaign publication. The operative
`om_env` has not been altered or cleaned; applying maintenance there remains a
separate operation. Existing fake-first matrices and the 228-test focal correction
receipt remain the validation evidence; publication requires no repeated matrix.

The original two storage tests used `qpa=offscreen`. The independent reviewer's
successful Windows-native reproduction is separate evidence. The earlier mixed
Qt offscreen crash has no proven root cause and is not definitively resolved.
Real-provider scientific-functional smoke, semantic fidelity qualification and
global L6-UX2 acceptance remain pending. UX2-E, UX2-M and UX3 remain outside scope.
Publication is authorized only as one atomic, non-forced fast-forward push of the
campaign and main refs. The documentation-only acceptance commit and post-push
reference/validation receipts are identified in the publication delivery report.

**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**

Publication preflight receipts (2026-11-04, all exit 0). From the campaign
worktree, `$pinPython` resolves to the existing disposable
`notes/agent-runs/2026-11-04/d4-pin-env/Scripts/python.exe`; prefix:
`conda run --no-capture-output -n om_env $pinPython tools/agent/run_monitored.py`.
No installation or operative-environment mutation was performed.

| Arguments after prefix | Log under `notes/agent-runs/2026-11-04/` |
|---|---|
| `--label publication_lifecycle --hard-timeout 120 -- $pinPython tools/agent/check_notes_lifecycle.py` | `publication_lifecycle_235327.log` |
| `--label publication_source --hard-timeout 120 -- $pinPython tools/agent/source_manifest.py verify notes/agent-runs/2026-11-04/d4-pin-correction-source.json --sha256 1707b717454970eb86946ffb9d80b45991a3606fd25b2ea2daef9c8ef74b6f72` | `publication_source_235330.log` |
| `--label publication_git --hard-timeout 120 -- git fsck --no-reflogs` | `publication_git_235334.log` |

Explicit `git fetch origin`, expected-baseline comparison, ancestry inspection and
`git diff --check` passed. The acceptance diff adds documentation only, preserving
all approved runtime, dependency and test bytes. Other registered worktrees retain
their original checkout and clean status. Atomic publication, explicit post-push
fetch and final reference identities are reported in the delivery receipt.

## Author post-publication scientific-functional smoke (2026-11-05)

**AUTHOR SCIENTIFIC-FUNCTIONAL SMOKE — PASS, WITH MINOR UX OBSERVATIONS**

The author directly reported successful use of the Workbench LLM Assistant
following publication of F2 and D1–D4 at
`4ad5af66e64545ffbeabf3c48bedf9ac4e925a06`. The author found the redesigned
conversational context experience substantially improved and reported no
scientific-functional blocker. This verdict closes the pending author smoke
record above for the workflows actually exercised. Broader qualification of
providers, models, context, recovery and scientific scenarios remains outside
the evidence from this smoke.

Provider and model identity, exact test sequence, test data and documents,
provider responses, token measurements, Audit diagnostics, execution logs and
quantitative performance results were **not supplied**.

### UX2-OBS-01 — Automatic compaction visibility

**P3 — UX clarity.** The author found automatic compaction hard to see while it
was running. Keep the activity visible and distinguish it from ordinary answer
generation. Show sequential stages such as preparing conversation context,
compacting earlier conversation and resuming the pending request. Report
observed stages and accepted outcomes, with provider dispatch shown as a
separate event from acceptance. Use stage indicators in place of fabricated
percentages. Preserve the algorithm, cancellation, consent and pending question.

### UX2-OBS-02 — Meaning of “units saved”

**P3 — Metric explanation and labeling.** The author could not interpret the
Context status label. It compares the UTF-8 byte lengths of the historical text
processed and the resulting summary. Label the metric as historical-text
reduction in bytes and explain it through labels, tooltips or help. Explain
estimated model-context occupancy separately, including applicable output
reservation, framing and safety margins. Reserve exact token claims for actual
tokenizer measurements and preserve the current accounting and admission rules.

### UX2-OBS-03 — Scope of “Conversation context summary”

**P3 — Context provenance and discoverability.** The author could not easily
tell what the accumulated summary represented. Explain the four context groups
in the inspector:

1. Eligible older completed conversation exchanges covered by the summary.
2. Recent conversation exchanges retained as complete originals.
3. Explicit attachments and documents handled independently.
4. Sources, RAG and Scientific Memory handled independently of compaction.

A document mention in a summary reflects the conversation about it. Establish
document text inclusion and coverage separately. Where existing records
support them, show the covered exchange count and boundary, compaction level,
strict, reduced or user-edited fidelity, and relevant omissions. Explain the
limits of semantic fidelity and document coverage. Preserve RAM-only ownership
and access to original messages.

These three items are presentation work. Proposed ownership is the next suitable
UX2 presentation increment, preferably UX2-E where compatible and subject to
separate authorization. The work depends on existing activity, accounting and
coverage records. UX2-M retains scientific and LaTeX rendering. The scope
preserves compaction acceptance, document budgets, loss consent, provider
authorization, scientific quantity and pin protection, Audit provenance and
History persistence.

F2, UX2-R-F and D1–D4 retain their accepted and published status, including the
completed independent review of D1–D4. UX2-E, UX2-M and global L6-UX2 acceptance
remain pending. The mixed Qt offscreen crash remains unresolved and its root
cause unproven.

**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**
