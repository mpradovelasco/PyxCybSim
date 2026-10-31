# UX2-S1 — Integrated Assistant usability and responsiveness

**UX2-S1 — IMPLEMENTED / VALIDATED / INDEPENDENT REVIEW PENDING.**

2026-10-31. Implementation campaign authorized in chat; three bounded local
increments, no publication. Global L6-UX2 acceptance and independent review are
separate. C3 / RDX3-RESULT-PROVENANCE-01 remains OPEN / UNIMPLEMENTED / NOT WAIVED.
UX2-D, UX3, L7 and Book Phase 10 have no execution authorization.

## Authority and baseline

Classification: implementation, GUI debugging and focal native validation.
Layer: Workbench presentation; one listing-only diagnostic normalization in the
existing client. Source authority remains the saved widgets and shared services;
no generated artifacts or scientific sources are edited.

Live GitHub main and clean local main both verified at
`5769f209f7fbc4c9331521a1038b937c07b59f2a`. Created the requested local branch
`codex/l6-ux2-s1-smoke-usability`. No fetch/push or private state mutation is
needed. Restricted Git credential-helper execution failed with access denial;
the unchanged remote query passed through managed escalation. env_check exited
0, required failures 0. om_env resolves to
`C:\DesarrolloyDatos\Areas\Working\Python\om_env\python.exe`; core and sessions
resolve to this checkout (provenance log `ux2s1_profile_provenance_231016.log`).
The two author images are unavailable; only the exact supplied descriptions
are reproduction references. Synthetic captures are new evidence, not recreated
author screenshots or author acceptance.

Inspected authorities: AGENTS, canonical Copilot instructions, operational guide,
LLM roadmap current RDX/UX2 dispositions, UX2-A/B/C reports and Sources S0–S4
interfaces, documentation lifecycle, test/monitor/settings/source-manifest tools.
The roadmap execution prompt was inspected as context; this explicit campaign's
three-increment autonomy supersedes its generic per-phase invocation protocol.

## S1-A — models, conversations and source evidence

Read-only allowlisted inspection of the existing profiles found:

| Profile | Effective configured generation route | Listing route |
|---|---|---|
| smoke-openai | OpenAI / Responses / openai-api / remote / gpt-6-luna | https://api.openai.com/v1/models |
| smoke-ollama | local / chat-completions / Ollama / local / phi4 | http://127.0.0.1:11434/api/tags |

No credential value was read or resolved; no provider was constructed or started.
The author's phi4-mini may be a transient session choice, not the stored phi4.
These distinct names are not a defect. Both adapters implement listing. The
historical generic error cannot establish whether access, transport, incompatible
endpoint or another failure caused that episode. No historical cause is invented
and no remote listing was run. Editing remains in the existing Profile Manager.

Previously all unknown listing failures suggested unsupported listing. Now an
allowlisted diagnostic distinguishes operation unavailable, HTTP 404/405/501 at
the listing endpoint, access/credential, transport, timeout, malformed response,
server/rate/quota and unclassified failure. Success and successful-empty listing
are separate; both explicitly retain selection. A visible Manage profiles action
opens RDX-4. Raw vendor errors never enter ordinary presentation. Authorization,
single primary GET, payload, cancellation, no retry/fallback/cache are unchanged.

Previously Conversations competed with navigation and New in one header row.
It now owns a labelled expanding row with active count, ordinal/saved-state/title,
full title/project tooltip and accessible text, up to eight items and native
keyboard navigation. Session identities, RAM quotas, History receipts and busy
switch restrictions remain authoritative in assistant_sessions.py.

The exact literal `source: core/llm/assistance.py` originates in DEFAULT_PERSONA's
Provenance, the shipped instruction definition. Preview explains this separately
from selected source fragments. result.provenance is RouteProvenance (actual,
attempted, cache origin), not file access. Structured references are model claims;
matching a supplied citation locator also does not prove reading. Current Sources
selection/local consultation/current Preview counts are separate from retained
transmission receipts and previous-result text. Audit retains every hash/identity.
A synthetic model claims it read an unselected file: its unknown citation is
diagnosed, not admitted, and creates zero source_transmissions.

Changed: client.py (listing-only HTTP diagnostic), llm_assist_service.py (readable
provenance boundaries), widgets llm_assist.py, assistant_sessions.py, new
assistant_guidance.py, new tests/gui/test_workbench_ux2_s1.py and this report.
No declaration, simulation, solver, units, ZOH/state-jump, dataset, metrics,
external scientific runtime, budget, consent or persistence contract changes.

S1-A saved-file gate: 114 PASS / exit 0, canonical run_tests scope sandbox, paths
`test_workbench_ux2_s1.py`, `test_workbench_llm_sessions.py`,
`test_workbench_llm_workflows.py`, `test_workbench_source_integration.py` under
tests/gui plus tests/test_llm_discovery.py; timeout 300, maxfail 2, private cache.
Log `pytest_sandbox_tests_gui_test_workbench_ux2_s1.py_tests_gui_test_workbench_llm_sessions.py_tests_test_llm_disc_231254.log`.
Native Windows gate: same wrapper with PYXCYBSIM_S3_QT_PLATFORM=windows, new test
module, `-k conversations_narrow`: 4 PASS / 10 deselected / exit 0, log
`pytest_sandbox_tests_gui_test_workbench_ux2_s1.py_231341.log`. Light/Dark,
docked/floating, narrow long titles and keyboard; original PNGs retained in the
log's private pytest temp directory. Both QSettings/HKCU guards UNCHANGED.

Ruff GUI/service/tests exit 0, `ux2s1_a_ruff_gui_231403.log`. Full changed-file
Ruff exit 1 retains eight preexisting client findings; baseline/current exact
code/message comparison passes, `ux2s1_a_lint_delta_231400.log`, no new finding.
Initial test collection exit 2 (`231152`) was invalid synthetic ProviderDiagnostic
construction; exit 1 (`231206`) exposed a new init-order missing Sources guard,
corrected. Focal 39 PASS (`231220`) predates final HTTP classification; the 114
gate qualifies the final increment. No failures are retroactively called passes.
All logs are under notes/agent-runs/2026-10-31, retained operational evidence.

S1-A local commit: `1de1b12`. S1-B/S1-C follow under the same bounded authority.

## S1-B — guided interaction and context comprehension

F1 now opens a small accessible workflow dialog for the visible page, independent
of the focused control. Each page explains purpose, currently available actions,
the usual sequence, principal controls, local retention/transmission and next
steps. The bundled assistant-workflows.md is shared with the existing help
catalog. Conversation, Settings, Review/Audit, Sources, History, Context and
Compaction are covered; expert State/Offline pages have bounded guidance too.
Memory keeps focused-control help; standalone History/Compaction and Request
details receive specific F1. Tooltips/accessibility descriptions remain available.

Primary actions use static, widget-local QSS with Qt palette highlight/text roles;
secondary actions remain neutral. Cancel and destructive actions have dashed
borders and explicit labels. Focus, hover and disabled styles do not require
event-time recomputation. No default consent action, global stylesheet or fixed
Light/Dark color is introduced. Local-button tooltips now survive busy-state
refresh instead of being replaced by empty text. Current profile/model are named
in the effective route line even when the combo selects the effective default.

The old "Context: auto" control is labelled "Recent: auto" to identify its actual
scope. The compact context summary now combines sources, eligible recent messages,
explicit History, compaction and approved requested Memory, plus preparation
state. Request details and Context progressively distinguish selected/locally
read/admitted sources, pasted text, pending eligibility, requested/approved Memory,
selected/available compactions and RAM loss on closing the session. Selected
target/attachment counts retain their existing manifest admission contract.
Prepared measures use the existing BudgetAssessment; DECLARED capacity remains
an estimate and UNKNOWN has no fabricated percentage or remaining tokens.
Omissions have readable reasons with exact records retained in Audit. Technical
selection-identity records are not counted as omitted content. Review/compaction
is discoverable from Recent; automatic compaction and durable compaction remain
unimplemented. No automatic inclusion, budget or consent changed.

Additional inspected/changed sources: assistant_context.py (summary presentation),
assistant_history.py (dialog help), new bundled assistant-workflows.md and help
catalog/profile cross-links; existing assistant polish, Memory UX, secondary-view
and help-catalog tests adapt their presentation expectations while preserving
wire, source count, authorization and no-transmission assertions. No generated
artifact, scientific source, new dependency or persistence exists.

Validation (all canonical om_env wrappers; QSettings/HKCU UNCHANGED):

- 187 PASS / exit 0, `pytest_sandbox_tests_gui_test_workbench_ux2_s1.py_tests_gui_test_workbench_assistant_polish.py_tests_gui_test__231842.log`:
  new module, assistant polish, Memory UX, compaction and secondary views;
  scope sandbox, timeout 300, maxfail 3, private cache.
- Windows native: 7 PASS / 18 deselected / exit 0,
  `pytest_sandbox_tests_gui_test_workbench_ux2_s1.py_tests_gui_test_workbench_llm_compaction.py_231934.log`;
  new module + compaction, `-k 'f1 or action_hierarchy or context_overview or native'`.
  Actual Light/Dark PNGs inspected; unchanged originals remain in private temp.
- Final new-module/help-catalog gate uses scope sandbox, timeout 120, maxfail 1,
  private cache; its final receipt is recorded below.
- Ruff changed GUI/tests PASS / exit 0, `ux2s1_b_final_ruff_232559.log`.

Intermediate evidence is retained: `231747` exit 1 (85 PASS/3 FAIL: showEvent
overwrote the new summary and old tests expected identical compact/detail text).
`232131` exit 124: the new capacity fixture patched getInt instead of the actual
QDialog, blocked on input and was terminated by the 180-second watchdog. Product
was not changed for this fixture failure. `232508` exit 1 (24 PASS/2 FAIL) and
`232544` exit 1 (51 PASS/1 FAIL) identified a DECLARED spelling expectation and
missing help-catalog cross-links/Further reading; `232629` exit 1 required the
catalog's outward book reference. Corrected the actual resource/fixture, not
the canonical help checks. These are not successful final qualification runs.

Final gate: 52 PASS / exit 0,
`pytest_sandbox_tests_gui_test_workbench_ux2_s1.py_tests_gui_test_workbench_info_service.py_232648.log`.
S1-B commit follows this passing receipt; S1-C performance work is separate.

## S1-C — evidence-led native resize investigation

S1-B local commit: `28a7b19`. tools/agent/diagnose_assistant_resize.py records
native Windows/Qt identity, actual geometry/DPR, repeated resize+processEvents
latencies, 5-ms heartbeat gaps, Resize/LayoutRequest handler durations, focal
Python call counts/inclusive times and widget/plain-editor population deltas.
The measured workload is deterministic: 40 widths repeated three times per
condition, empty/short/80-message mathematical transcript/large Review/Context
with History selection presentation; closed, main-with-docked-Assistant,
floating, and direct dock-width changes; Light/Dark. It creates only temporary
synthetic project/state/INI settings, blocks provider construction and verifies
native settings. It does not contact even a local LLM. Real mathematical display
uses the existing isolated renderer; this is not scientific-runtime qualification.

Initial calibration caught widths below the main window's minimum, producing
zero Resize events in docked-main conditions. Those samples are excluded from
comparison. Final geometry exceeds the actual minimum; dock-width changes are
also measured separately. First probe exit 1 (`ux2s1_resize_before_instrumented_232152.log`)
was a tooling import error, corrected by the existing sibling-module pattern.
`232211`/early baseline logs remain calibration/supporting evidence, not final
performance qualification. No production fix was made for an environment error.

The trace attributes large-Review cost to ExactPreview/QPlainTextEdit resize,
roughly 21–22 ms per long-payload event in the diagnostic run. NoWrap alone did
not improve latency. QTextDocument layout disabling also did not improve it;
that experimental implementation was removed. These negative probes are retained
as `ux2s1_resize_after_instrumented_232834.log` and
`ux2s1_resize_audit_coalescing_probe_233106.log` (both exit 0; they completed their
measurement, not a successful remedy). Qt still invalidated long blocks inside
its text-control resize. The final patch coalesces only the expensive text-control
resize for large NoWrap Audit documents (>32,768 characters) after a 40-ms burst;
the native scroll-area geometry continues immediately. Key, mouse and wheel
interaction flush pending geometry; exact content/cursor remain in Qt. Small or
explicitly wrapped documents follow the ordinary path. The optional Wrap technical
text checkbox preserves user access and full copy/search with horizontal scrolling.
No transcript engine, dependency or durable setting is introduced.

Transcript traces demonstrated repeated 180-pixel estimate resets and row/document
recycling on width changes. Preserve proportional lightweight estimates until
visible rows are measured exactly, and reuse a row's unchanged content measurement.
Offscreen turns still have no documents. Changed content/style/page/width and
paused/fallback state invalidate measurement; viewport height still applies the
current minimum. Existing follow/anchor, focus, theme, copy and math behavior remain.

ContextSummary.fit_summary was measured rather than presumed guilty (about
0.05–0.1 ms per focal call); session-selector refresh was absent from measured
resize callbacks. No speculative optimization of either or of the main-window
layout was applied. Native root splitter/layout work remains separately reported;
this campaign does not claim to solve all main-window stutter or old performance/DPI
findings. A broader main-shell investigation belongs to the Qt/native layout owner.

Final matched measurements replay S1-B's three campaign-owned GUI sources from
Git `28a7b19` with the final instrument, then restore exact candidate bytes in
finally. Durable interruption backups and per-file restoration hashes are retained.
No tests/application run concurrently with those exclusive source swaps; no Git
index, private state or environment is swapped. Both the Python-profiled and lower
instrumentation (no sys.setprofile) runs include the final 80-ms settle interval,
so deferred work is included in heartbeat/call evidence. No failure or late work
is hidden by timing only the fast resize handler. Final table/log receipts follow.

### Matched native results and practical limits

Windows 11 build 26300, Qt/PySide6 6.11.2, native windows QPA, DPR 1.0. Each
condition has 120 requested width changes (40 widths × 3 passes) on the
same host and synthetic data. Actual final geometries were also compared:
18 conditions match, including all table rows and the direct dock-width cases.
The eight main-with-docked-Assistant conditions use an automatically derived
minimum-safe base that changed by 19 px after the new Audit control. Those eight
are diagnostic evidence only, excluded from matched performance conclusions.
The table uses lower instrumentation (no Python
call profiler; Qt event/heartbeat timing remains enabled). Values are ms:

| Theme / target / visible workload | p50 before → after | p95 before → after | maximum heartbeat gap before → after |
|---|---:|---:|---:|
| Light / floating / Review | 32.67 → 10.87 | 34.78 → 12.96 | 31.84 → 22.27 |
| Dark / floating / Review | 33.07 → 11.13 | 35.60 → 13.37 | 33.14 → 21.97 |
| Light / dock width / Review | 30.57 → 9.79 | 32.48 → 10.52 | 32.96 → 22.00 |
| Dark / dock width / Review | 30.86 → 9.95 | 32.70 → 10.80 | 33.07 → 23.44 |
| Light / dock width / 80 mathematical messages | 2.98 → 2.15 | 3.30 → 2.95 | 15.04 → 13.66 |
| Dark / dock width / 80 mathematical messages | 2.93 → 2.20 | 3.30 → 2.95 | 14.14 → 13.49 |
| Light / main, Assistant closed | 8.57 → 9.27 | 10.29 → 10.56 | 21.23 → 12.22 |
| Dark / main, Assistant closed | 9.26 → 8.99 | 13.24 → 11.70 | 14.17 → 17.41 |

All 26 before/after observations, including short conversation, main with docked
Assistant and Context/History presentation, are retained in
`ux2s1-matched-before-timing.json`, `ux2s1-matched-after-v2-timing.json` and the
derived `ux2s1-matched-v2-comparison.json`. The earlier candidate timing/comparison
files remain supporting history. The raw scenario JSON is authoritative
for the geometry qualification above. Some Context/short/main tails worsen;
these are repeated workload observations, not independent statistical trials or
a universal improvement claim. Physical title-bar dragging, compositor/input
latency, other monitors, high DPI, concurrent scientific work and the author's
private long session are not qualified. The deferred final Audit layout still
costs time; final heartbeat maxima include it. Explicit Wrap opts into ordinary
large-document reflow. No new latency waiver or historical finding closure.

Instrumented traces agree on mechanism: floating mathematical-message document
populations fall 32 → 15 and relayouts 153 → 135; dock-width populations fall
93 → 9. Widget and plain-editor count deltas are zero across all final timing
conditions, not a universal RSS/leak qualification. The profiled candidate trace
predates the final active-dispatch/empty-list wording and session-reset ordering
adjustments; transcript and Audit resize implementation bytes match. The repeated
lower-instrumentation v2 run uses all final executable bytes. The final source seal
below independently qualifies those exact bytes.

Exact performance command forms (all under `conda run --no-capture-output -n om_env`
and canonical run_monitored with hard timeout 210):

```text
python tools/agent/_ux2s1_native_baseline.py instrumented
python tools/agent/_ux2s1_native_baseline.py timing
python tools/agent/diagnose_assistant_resize.py --instrument --placements closed docked floating dock-width --output notes/agent-runs/2026-10-31/ux2s1-matched-after-instrumented.json
python tools/agent/diagnose_assistant_resize.py --placements closed docked floating dock-width --output notes/agent-runs/2026-10-31/ux2s1-matched-after-timing.json
python tools/agent/diagnose_assistant_resize.py --placements closed docked floating dock-width --output notes/agent-runs/2026-10-31/ux2s1-matched-after-v2-timing.json
```

The temporary baseline helper is archived at
`notes/agent-runs/2026-10-31/ux2s1_native_baseline.py`; its original invocation
and transactional restoration receipts remain in the logs. It was removed from
versioned tooling before sealing. Final matched monitored logs, all exit 0:
`ux2s1_matched_before_instrumented_233411.log`,
`ux2s1_matched_before_timing_233558.log`,
`ux2s1_matched_after_instrumented_233739.log`,
`ux2s1_matched_after_timing_234032.log` and final exact-v2 repetition
`ux2s1_matched_after_v2_timing_235217.log` (26 observations; settings unchanged,
zero providers). To repeat the archived baseline helper, copy it back to its
original tools/agent path and run exclusively; direct execution from notes is not
its supported source-root layout.

Cumulative closeout also clarifies that source_transmissions is specifically the
Sources S0–S4 receipt inventory: zero receipts does not mean an attached/workflow
target was absent from the exact payload. The context overview now prioritizes
an active authorized dispatch over "Preview ready; not sent"; a gated fake-provider
regression proves it never makes that false claim during dispatch. The empty
successful model list retains direct Profile Manager access. Focal final module:
23 PASS / exit 0, `pytest_sandbox_tests_gui_test_workbench_ux2_s1.py_233955.log`.
Earlier C focal transcript/matrix cases: 71 PASS / exit 0 (`..._232912.log`),
before the final coalesced text-control resize; supporting, not final-byte evidence.

## Source seals and final validation receipt

Manifest `notes/agent-runs/2026-10-31/ux2s1/source-manifest.json`, 431 files;
SHA256 `c9a99c8b2e618fb75d56b6f4399728400583825cdbc6e9dc83b71e59d55e613c`.
Created before final tests by `ux2s1_final_source_seal_before_234241.log`, exit 0.
source_head `28a7b198bd9df2c72d8c09ad0c250e8f981f1432` is the parent at creation,
not a claim that the parent already contained these patched bytes. The inventory
covers current core/llm, GUI/resources, tests, tools/agent and pyproject; the report
and roadmap are outside it. Verification after tests/commit must retain this
same digest and complete inventory, never reseal silently over a changed source.
This first candidate is now explicitly superseded: its combined gate stopped
at 281 PASS / 2 FAIL, exit 1, log
`pytest_sandbox_tests_gui_test_workbench_ux2_s1.py_tests_gui_test_workbench_assistant_polish.py_tests_gui_test__234302.log`.
The two failures expected the old ordinary Audit prefix; the independent exact
JSON oracle remains byte-for-byte unchanged. Updated the presentation prefix
assertion, keeping incomplete/usage/sanitization/no-success/no-cache guarantees.

That log also exposed Qt callback exceptions from the existing session-reset
order, also present in S1-B's log. With Required Memory, the new empty owner was
temporarily projected against old Required IDs as reset controls emitted signals.
The stricter existing reset test reproduces this as an explicit failure, exit 1,
`pytest_sandbox_tests_gui_test_workbench_llm_memory_ux.py_234619.log`.
The GUI now resets request modes alongside the new owner before those signals;
the saved outgoing session snapshot and the eventual reset state are unchanged.
No Memory approval, inclusion, ownership or security validation is weakened.
Focal corrected reset/incomplete-Audit/session gate: 15 PASS / 112 deselected /
exit 0, `pytest_sandbox_tests_gui_test_workbench_llm_memory_ux.py_tests_gui_test_workbench_llm_budgeting.py_tests_gui_t_234648.log`.

A new source-manifest-v2.json was created exclusively before repeating the full
20-module affected gate. The first manifest is retained, not overwritten or
claimed to seal these final bytes. Final v2 digest and receipts follow below.

Final v2: **431 files**, SHA256
`67d10011dfaad9fe019436570b1e468a8592af6d4c6113197bb9208431ebe993`, created by
`ux2s1_final_source_seal_v2_before_234717.log`, exit 0. Verified after the combined
gate: `ux2s1_seal_v2_after_combined_235148.log`, exit 0, all bytes/inventory unchanged.

| Final saved-file gate | Result / exit | Log under notes/agent-runs/2026-10-31 |
|---|---|---|
| Combined 20 affected modules | 725 PASS / 0; no warnings or callback tracebacks | `pytest_sandbox_tests_gui_test_workbench_ux2_s1.py_tests_gui_test_workbench_assistant_polish.py_tests_gui_test__234720.log` |
| Windows native focal | 44 PASS / 84 deliberately deselected / 0; no warnings or callback tracebacks | `pytest_sandbox_tests_gui_test_workbench_ux2_s1.py_tests_gui_test_workbench_llm_sessions.py_tests_gui_test_work_235112.log` |
| All changed GUI/service/tooling/tests Ruff | PASS / 0 | `ux2s1_final_ruff_gui_234758.log` |
| Final import provenance | PASS / 0; expected om_env and this checkout | `ux2s1_final_imports_234823.log` |
| Git object integrity | PASS / 0 | `ux2s1_final_integrity_234827.log` |

The native selection is the five paths new S1 module, sessions, compaction,
profile editor and Memory UX, with
`-k 'native or f1 or action_hierarchy or audit_horizontal or transcript_resize or conversations_narrow or session_reset_disposes or context_overview'`.
PYXCYBSIM_S3_QT_PLATFORM=windows, timeout 240, maxfail 2, private cache. Original
captures are retained in the wrapper's `pytest-qvxlj0s5` directory; Light/Dark,
docked/floating, long titles, keyboard, exact selection/copy and math are covered.
These are programmatic native checks, not the author's physical usability acceptance.
All final test wrappers report QSettings/HKCU UNCHANGED. Initial campaign before
snapshot and final native after snapshot have the identical SHA256
`83e5e5730477c7f7afe2c21ecde3ce637b75de54fd7596c466c5e60ddaf841a2`.
No author's profile/credential was modified; no real provider, scientific runtime
or notebook was executed. Counts overlap and are not to be summed.

Exact combined command (repository root):

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths `
  tests/gui/test_workbench_ux2_s1.py tests/gui/test_workbench_assistant_polish.py tests/gui/test_workbench_llm_sessions.py `
  tests/gui/test_workbench_llm_chat.py tests/gui/test_assistant_matrix_rendering.py tests/gui/test_workbench_llm_compaction.py `
  tests/gui/test_workbench_llm_semantic_history.py tests/gui/test_workbench_llm_secondary_views.py tests/gui/test_workbench_llm_memory_ux.py `
  tests/gui/test_workbench_llm_budgeting.py tests/gui/test_workbench_llm_profile_editor.py tests/gui/test_workbench_llm_workflows.py `
  tests/gui/test_workbench_sources_ux1.py tests/gui/test_workbench_source_integration.py tests/gui/test_workbench_info_service.py `
  tests/test_llm_discovery.py tests/test_llm_client.py tests/test_llm_assistance.py tests/test_llm_context.py tests/test_llm_message_transport.py `
  --timeout 600 --maxfail 2 -- -o cache_dir=notes/agent-runs/2026-10-31/ux2s1-final-combined-cache
```

Core client Ruff remains eight inherited findings, not a clean file; the exact
baseline/current code+message comparison in `ux2s1_a_lint_delta_231400.log` passes
with no new finding. No lint rule was waived or unrelated client code rewritten.
The new performance tool's initial Ruff failed only for import ordering
(`ux2s1_c_ruff_232924.log`); fixed before final Ruff and source seals.

## Re-smoke and remaining gates

1. In the existing profile selector inspect smoke-openai and smoke-ollama through
   Manage profiles. Confirm route/model labels. If deliberately testing Refresh,
   accept the remote content-free listing only when intended; inspect its specific
   safe diagnosis or successful/empty result and preserved selection. No commercial
   request is required by this campaign's validation.
2. Create several saved/unsaved conversations with long titles. Use the labelled
   selector, full tooltip and keyboard at narrow width, docked and floating; confirm
   draft/response isolation and busy switching restrictions.
3. On every page press F1 from different controls. Inspect primary/secondary/cancel
   hierarchy, disabled/focus/hover and Light/Dark readability. Check Compaction's
   own dialog help and its RAM-only loss disclosure.
4. Select/read Sources locally, add explicit History and optional Memory. Inspect
   compact counts then Context details, unknown/declared capacity and actual Preview
   measures. Create/review/select a manual compaction; it needs new consent and is
   lost when its session closes. Open/select History alone must never send it.
5. Prepare, inspect current Exact Preview, discard/edit, then inspect Last result
   and older records. Verify persona provenance and model-declared references do
   not claim file access. Inspect independent Sources receipts and the exact payload
   separately. During authorized execution, the context state must say active/
   outcome pending, never "not sent". New conversation with Required Memory must
   keep the old RAM session intact and show an empty new session cleanly.
6. On the same host repeat short and long mathematical transcript, large Audit
   (horizontal navigation and optional Wrap), Context/History, closed/docked/floating
   window resize. Check final settled text, scroll, selection and focus. Record
   physical stutter/DPI/resource observations separately from these measured bounds.

One independent read-only review of the final local tip remains pending. Global
L6-UX2 acceptance remains the author's gate. Main-shell physical-resize cause is
not established here; Qt/native layout ownership remains separate. P0-REV-01/02,
historical performance/DPI exceptions and C3 retain their prior dispositions.
No automatic compaction, streaming, cross-conversation memory, new persistent
compaction or new automatic calls exist. No book candidate or external book edit.

Final change inventory: the cumulative Git receipt is authoritative. Inspected
product sources include main_window/app/dock/theme, transcript/rendering, Sources
inventory, sessions/History, help/profile editor, Workbench inputs/projections and
shared assistance/client/contracts/context/memory/workflow/state/provider code.
Changes are limited to the named presentation modules, the listing diagnostic,
focal tests, the reproducible performance tool, this report and additive roadmap
§37.15. Raw logs, temporary probes, source backups, manifests and captures remain
operational evidence under notes; they are not generated product files or a new
state store. Scientific and declarative sources are byte-unchanged.

Final lifecycle: PASS / exit 0, `ux2s1_final_lifecycle_235428.log`. Final v2
post-native/performance verification: 431 files UNCHANGED / exit 0,
`ux2s1_seal_v2_after_native_perf_235431.log`. Cumulative whitespace passes.
GitHub main was rechecked at closeout and remains exactly the expected published
base `5769f209…`; no push/fetch/promotion occurred. Final local commit/ancestry,
empty index, clean tree, source-seal and Git integrity receipts are delivered
after commit. S1-A `1de1b12` and S1-B `28a7b19` are followed by the single S1-C
closeout successor. The final SHA is intentionally supplied in the Git receipt.

**UX2-S1 — IMPLEMENTED / VALIDATED / INDEPENDENT REVIEW PENDING.**
No independent review is claimed by this implementer. L6-UX2 global acceptance
is pending; publication is not authorized. **STOP after verified local commit.**

## Author acceptance and direct publication authority — 2026-11-01

**UX2-S1 — PASS / COMPLETE / AUTHOR APPROVED WITH RETAINED LIMITATIONS.**
The author expressly accepts the complete campaign:

- S1-A: `1de1b129c017c926e484a1f55f16bc4a164023ba`.
- S1-B: `28a7b198bd9df2c72d8c09ad0c250e8f981f1432`.
- S1-C: `e35492e2f9526b5c8be5538e04ce890848ccdcd6`.

The author reports **UX2-S1 REVIEW PASS**, with no newly confirmed defects,
three additional reviewer PASS cases and verification of the 431-file manifest
without differences. These are supplied independent-review conclusions, not a
new review or execution by this documentary successor. Retain the original
725 combined PASS and 44 Windows-native PASS, exit 0, with QSettings/HKCU
unchanged. Do not sum overlapping suites or reinterpret earlier failed runs.
The accepted v2 manifest remains SHA256
`67d10011dfaad9fe019436570b1e468a8592af6d4c6113197bb9208431ebe993`.

Accepted focal Audit p95 measurements, Light/Dark respectively: floating
34.78→12.96 ms and 35.60→13.37 ms; dock-width 32.48→10.52 ms and
32.70→10.80 ms. Comparability is established for 18 conditions; the other eight
are excluded from comparable performance conclusions. General main-window
stutter, other DPI and the historical Refresh cause remain pending or
undetermined. No global correction, real-provider qualification or waiver of
P0-REV-01/02 or other historical performance/resource limits is implied.

Classification: documentation/acceptance/publication maintenance; affected layer:
governance only. Source of truth: this additive record and roadmap §37.16.
Only these two documents change; production, tests, scientific declarations and
generated artifacts remain unchanged. No suites are repeated. Validation is the
documentary diff/scope, lifecycle, whitespace, Git object integrity, accepted-chain
ancestry and clean index/tree. Exact commands, exit codes and operational logs
are retained under `notes/agent-runs/2026-11-01/` with prefix `ux2s1p_`.

The author authorizes one documentary acceptance commit and normal direct
fast-forward push of this branch and main, preferably atomic, after explicit
fetch confirms origin/main is exactly
`5769f209f7fbc4c9331521a1038b937c07b59f2a`. Administrative bypass of the PR
requirement is authorized; force push, rebase, squash, protection changes and
history replacement are not. Unexpected remote divergence stops publication.
Fetch explicitly afterward to verify both remote references, then fast-forward
local main, preserving all prior branches and commits. **Publication is pending
verification in this record**; the post-push Git receipt supplies the definitive
SHA and published status without a self-referential hash in this commit.

UX2-A/B/C are **AUTHOR APPROVED / PUBLISHED**. UX2-S1 is **AUTHOR APPROVED**,
publication pending verification. **L6-UX2 global: PENDING AUTHOR RE-SMOKE / NOT
YET APPROVED.** UX2-D remains a proposed supervised automatic-compaction increment,
**NOT YET AUTHORIZED**; UX3, L7 and Book Phase 10 are not authorized.
**C3 / RDX3-RESULT-PROVENANCE-01: OPEN / UNIMPLEMENTED / NOT WAIVED.**
This decision supersedes only UX2-S1's pending review/acceptance/publication
gates; historical records and retained findings above remain intact.
**STOP after verified publication and local main synchronization.**
