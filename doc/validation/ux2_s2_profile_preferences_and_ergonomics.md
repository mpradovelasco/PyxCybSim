# UX2-S2 — Profile preferences, model shortlists and Assistant ergonomics

2026-11-01. Bounded implementation campaign; local commits only. Independent
campaign review and subsequent express publication authority remain separate
gates. Global L6-UX2 acceptance is pending.

## Authority and baseline

The author reports **L6-UX2 AUTHOR RE-SMOKE — PASS WITH FINDINGS**, with notable
usability improvement, clearer navigation/workflow help, improved Assistant
resizing and functional Refresh. Roadmap §37.17 records all ten findings and
their dispositions additively. This is author evidence, not an executor smoke.

Clean local main and live GitHub main matched
`3505cad0d3defc547ad628a74d0c8924f129b937`. Created only
`codex/l6-ux2-s2-product-config-ux` in the existing checkout. `env_check.py`
and the narrow interpreter/import check passed (exit 0): existing
`C:\DesarrolloyDatos\Areas\Working\Python\om_env\python.exe`, with core and
Workbench imports from this checkout. No editable reinstall was required.
Restricted Git helper/ref writes failed with Windows permissions; the same
operations passed through managed escalation. No ACL/environment changes.
Initial smoke record: commit `926b98c`; lifecycle exit 0,
`notes/agent-runs/2026-11-01/ux2s2_smoke_lifecycle_200658.log`.

## Architecture and preserved boundaries

Classification: implementation/documentation/validation. Affected layers: shared
LLM profile configuration and Workbench presentation. Scientific layers,
declarative sources, generated artifacts and external runtimes remain unchanged.
Source of truth: typed contracts and saved service/widget code, with existing
StateStore and AssistanceService as the sole persistence/dispatch owners.

Inspected: AGENTS, canonical copilot instructions/agent guide, documentation
lifecycle, roadmap §§34, 36.5/7/8/19.3/42–43/37 and accepted UX2-A/B/C/S1 reports;
contracts/profiles/state/context/assistance/provider capabilities, profile and
Assistant services/viewmodels/widgets, History/session helpers, bundled help,
focal GUI/shared fixtures and canonical validation/source-manifest wrappers.

StateStore.change_profile compares complete reviewed USER/PROJECT snapshots
under the existing locks, validates and atomically writes USER only. Existing
backups/recovery and refusal on concurrent edits remain authoritative. PROJECT
privacy intersects USER/profile permissions. No separate preference database,
catalog of capabilities, credentials or retained provider response is introduced.

Selection precedence remains REQUEST > PROJECT > USER > SHIPPED. A transient
model uses with_session_model; saved defaults change only through explicit Save.
Route/backend/fallback, capability/configuration/budget and exact payload
identities remain bound by shared preparation, authorization and cache rules.
Changing model/settings expires Preview and consent. No new consent/send path.

## S2-A — Ergonomics and Settings

Native Qt tooltips are scoped to the Assistant and owned dialogs. Text is escaped,
empty paragraphs removed and wrapped with Qt font metrics in logical DPI units;
the native tooltip is clamped to the monitor. A modest font reduction retains
the system font and original accessible tooltip text. Workbench-wide styles are
unchanged. F1 explains the actual palette-based filled/bold primary actions,
ordinary secondary buttons, dashed cancellation/destructive actions, muted
disabled controls, focus and explicit review/authorization labels.

Removed the redundant Settings prompt-family navigation button. Effective family
selection remains in Conversation. Additional request text is labelled and
explained as payload context subject to Preview/authorization. Custom system
instructions and capacity declarations share existing advanced disclosure.
Ownership confirmation is shown/enabled only for Advanced Create/Refine on a
concrete Python/notebook target. Changing target/action clears that declaration;
it grants no automatic write permission and backend source checks still apply.

Intermediate canonical logs (all under notes/agent-runs/2026-11-01) are retained:
`...200902.log` (24 PASS/2 FAIL, exit 1): actual rich-text width defect and stale
workflow test order. `...200958.log` (38 PASS/2 FAIL, exit 1): other old test-order
cases; updated target-before-confirmation fixtures. `...201041.log` and
`...201055.log` (1 PASS/2 FAIL each, exit 1): new F1 fixture used the wrong dialog
attribute and lacked activation. `...201117.log` (1 PASS/2 FAIL, exit 1): native
tooltip placement exceeded offscreen monitor bounds by four pixels; fixed explicit
clamping. These are not passed gates. All QSettings guards remained UNCHANGED.

The expanded S2-A gate `...201143.log` stopped at 72 PASS/2 FAIL (exit 1)
on RAG draft continuity. Isolated `...llm_ux2.py_201341.log` reproduced it.
An exclusive temporary replay of only the published llm_assist.py reproduced
the identical failure (`...201401.log`, exit 1); the candidate was restored
byte-exactly, SHA256 `60abdf3cc16c28c933d04302d8adb47e0c658d26fea39feb6c8892f896955707`.
No application/test ran concurrently with that replay. Diagnostic runs
`...201459.log` and `...201520.log` (exit 1) identified a preexisting presentation
exception: source_evidence_summary accessed generation-only source receipts on
EmbeddingOutcome. The small presentation guard now states that Sources receipts
do not apply to that evidence stage; exact payload/execution provenance remains.
It changes no receipts, request, budget or authorization. The original RAG test
now passes unchanged; temporary traceback instrumentation was removed.

Native probe logs `...201423.log`, `...201547.log`, `...201604.log`,
`...201620.log` and `...201639.log` failed on asynchronous tooltip visibility.
The final fixture disables/restores only tooltip animations during capture.
Native final focal `pytest_sandbox_tests_gui_test_workbench_ux2_s2.py_tests_gui_test_workbench_llm_ux2.py_201703.log`:
**6 PASS / 63 deliberately deselected / exit 0**, including both RAG routes,
Light/Dark, docked/floating, F1 and monitor-contained native tooltip geometry,
DPR 1.0. Four original PNGs remain in its `pytest-0bg270oc` directory; the Dark
floating capture was visually inspected. This is programmatic native evidence,
not author acceptance or a physical mouse/fade/performance qualification.
Initial Ruff `ux2s2_a_ruff_201741.log` exited 1 only for new-test import ordering
and missing zip strict; no production finding.

Final S2-A offscreen gate: **122 PASS / exit 0**, log
`pytest_sandbox_tests_gui_test_workbench_ux2_s2.py_tests_gui_test_workbench_ux2_s1.py_tests_gui_test_workbench__201720.log`.
Command: `conda run --no-capture-output -n om_env python tools/agent/run_tests.py
--scope sandbox --paths tests/gui/test_workbench_ux2_s2.py
tests/gui/test_workbench_ux2_s1.py tests/gui/test_workbench_llm_workflows.py
tests/gui/test_workbench_llm_ux2.py --timeout 300 --maxfail 2 --
-o cache_dir=notes/agent-runs/2026-11-01/ux2s2-a-cache`.
The native command uses the new S2 module and UX2 module with
`PYXCYBSIM_S3_QT_PLATFORM=windows`, `-k 'native_tooltip or rag_keeps'`, timeout
120 and a separate cache. All native/offscreen QSettings/HKCU guards unchanged.

## S2-B — Persistent model shortlists and effort diagnosis

`ResolvedProfile.model_shortlists` is an additive tuple of typed ModelShortlist
entries, default empty for historical files. Each entry retains at most 32 unique
model_identifier-validated IDs (256-character existing bound) under a SHA256 key
of operation/provider/runtime/credential reference, independent of chosen model.
At most 16 destination shortlists are retained per profile. Route changes do not
erase earlier entries or activate another route's favorites. Disabling generation
retains dormant preferences. Separate profiles stay independent; duplication
explicitly copies their preferences. No top-level schema or destructive migration
is needed. Older readers may reject the additive fields; no downgrade write is
attempted. Existing StateStore validation/locks/CAS/atomic recovery remain sole owners.

LLM Profiles adds Models / favorites: explicit saved-route Refresh, remote
destination/content-free authorization, checkboxes/Space, manual IDs, default
label, explicit Save/Cancel. It reuses prepare_model_listing/authorize/
execute_model_listing and the existing cancelable worker. Catalogs remain RAM-only,
bounded to existing 500-result/first-page semantics; no cursor traversal is invented.
Unknown/missing/empty/failing results preserve favorites. Form changes/close discard
late results. Credentials are resolved only inside authorized shared execution.
Conversation places the active model next to request controls, offers Profiles,
and retains the explicitly labelled compatible-profile selection capability.
Favorite selection uses the existing transient model override, expires Preview/
consent and never rewrites the saved default. Opening/selecting causes no Refresh.

Reasoning diagnosis reuses effective_capabilities without changing evidence or
adding model heuristics. Human causes appear beside the selector and in Profile
Manager: unsupported adapter, unknown model/revision, API flavor, exact endpoint,
runtime/adapter identity, offline SDK serialization, evidence expiry, all fallbacks
and sampling conflicts. Synthetic current evidence supports only the preexisting
exact gpt-6-luna official Responses contract, with real qualification UNKNOWN;
local/Groq/Gemini effort is unsupported. Other routes/models/revisions need UX3
evidence. This cannot reconstruct the author's unspecified private profile.

S2-B focal: 105 PASS / exit 0 (`...profile_preferences.py_tests_test_llm_profile_configuration.py_tests_test_llm_ca_202359.log`).
After adding remote cancel/late-result, embedding-only, effort-cause and native-capable
keyboard cases, final focal: **130 PASS / exit 0**, same prefix ending `202601.log`.
Exact wrapper paths: tests/test_llm_profile_preferences.py,
tests/test_llm_profile_configuration.py, tests/test_llm_capabilities.py,
tests/gui/test_workbench_ux2_s2.py, tests/gui/test_workbench_llm_profile_editor.py,
tests/test_llm_discovery.py; scope sandbox, timeout 300, maxfail 2, private
`ux2s2-b-cache`. All QSettings/HKCU guards UNCHANGED. Initial Ruff
`ux2s2_b_ruff_202521.log` exited 1 on one new test import block; corrected.

Final B native `pytest_sandbox_tests_gui_test_workbench_ux2_s2.py_202753.log`:
10 PASS / 10 deselected / exit 0. New module with `-k 'favorite_editor or
favorite_selection or effort_cause or remote_profile'`, native windows QPA,
timeout 120, separate `ux2s2-b-native-cache`. Includes Light/Dark profile keyboard
captures and exact effective-model fake-provider check. Ruff `...202816.log`
found one additional test import separator; fixed before commit.

## Deferred scope and closeout gates

UX2-D owns supervised automatic compaction after S2; UX2-E owns configurable
conversational consent after D; UX2-M owns broader scientific LaTeX rendering
before UX3. UX3 owns real model/adapter/effort qualification and Jupyter/IPython.
Workbench shell owns global resize investigation. None is implemented here.
L7 owns installed help and D1/D2 integration; no packaging or book change.
**C3 / RDX3-RESULT-PROVENANCE-01: OPEN / UNIMPLEMENTED / NOT WAIVED.**

Raw logs, temporary synthetic stores, captures and manifests remain operational
evidence under notes; durable decisions are recorded here and in the roadmap.
No real provider, private credential, paid request or scientific runtime is used.
