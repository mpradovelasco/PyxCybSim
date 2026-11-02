# UX2-S2 — Profile preferences, model shortlists and Assistant ergonomics

2026-11-01. Bounded implementation campaign; local commits only. Independent
campaign review and subsequent express publication authority remain separate
gates. Global L6-UX2 acceptance is pending.

**UX2-S2 — IMPLEMENTED / VALIDATED / INDEPENDENT REVIEW PENDING.**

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

## S2-C — Profile output defaults, History and integration

ProfileParameters gains optional max_output_tokens; missing/None preserves the
legacy request default 800. profile_config does not replace an inherited config
maximum with None. Shared AssistanceService.request resolves omitted output from
the selected profile; an explicit request maximum wins. LlmQuestionInput uses
None only as an inheritance marker; immutable AssistanceRequest and exact
preparation always contain a concrete positive integer. No dispatch-time default
change, second resolver or token policy exists. The unchanged 100,000 product
ceiling now lives in pure contracts and remains available under context's
existing name, avoiding a contract-to-context import cycle.

LLM Profiles saves the maximum through the existing parameter-default checkbox
and atomic profile operation. Conversation starts at Profile default, exposes
explicit presets/Custom and can return to inheritance. Custom remains in
Conversation, including when its numeric value matches a preset. The ordinary
summary distinguishes selected profile/Conversation ceiling from prepared
effective maximum. Tooltip/help describes application ceiling, separately
evidenced route restrictions, headroom/Automatic reductions, total output
including reasoning and incomplete results. No visible-answer-length guarantee,
provider capacity invention, quota increase or automatic retry.

RAM sessions retain their own override, output mode, transient model and
target-bound ownership declaration. A new session inherits its profile again.
Restoring a transient model refreshes capability presentation without network.
All switches still revoke Preview/consent; session snapshots retain no workers
or authorization. The existing StateStore/CAS and recovery paths are unchanged.

History suggestions are read-only arithmetic within association limits and
applicable USER total/count ceilings: Light uses up to 7 days/20 records and
one quarter of existing bytes, Usual up to 14 days/60 records and half the bytes,
Intensive the existing limits. The 128 KiB average is explicitly an example;
no vendor quota is attributed. Suggestions apply no settings. Quota controls
remain drafts for the existing explicit saving action. Existing maxima/defaults
remain 30 days, 100 conversations, 32 MiB total and 1 MiB per conversation.

StateStore.history_storage_usage uses the writer's existing bounded safe-path
inventory, counting physical bytes, attributable temporary copies and distinct
conversation identities across USER/this association. It reads no payload,
creates no directory, validates no content, deletes nothing and grants no
context/Send permission. Cancellation/error handling remains the existing local
worker path. The measurement is explicitly a snapshot, not a reservation. It
includes expired files and is cleared when scope changes; History never persists
manual RAM compactions.

Tooltip integration also covers native item ToolTipRole values. Extremely long
help is height-bounded with an explicit F1 continuation; the original full text
is retained in the focused control's selectable, read-only F1 help and native
accessibility metadata. No untrusted HTML is interpreted. Original tooltips and
focus/text-copy behavior are preserved. Other Workbench tooltips are untouched.

| C evidence | Result / exit | Log in notes/agent-runs/2026-11-01 |
|---|---|---|
| Initial profiles/budget/session gate | 105 PASS / 0 | `pytest_sandbox_tests_test_llm_profile_preferences.py_tests_test_llm_profile_configuration.py_tests_gui_test_wo_203134.log` |
| Added exact default/override/persistence and physical-History oracles | 170 PASS / 0 | same prefix ending `203323.log` |
| Native Custom/F1, profile defaults, session ownership and History | 5 PASS / 20 deselected / 0 | `pytest_sandbox_tests_gui_test_workbench_ux2_s2.py_203617.log` |
| Final Auto/session/tooltip/full-F1 integration | 46 PASS / 0 | `pytest_sandbox_tests_test_llm_profile_preferences.py_tests_gui_test_workbench_ux2_s2.py_tests_gui_test_workben_203851.log` |
| All 16 changed Python files Ruff | PASS / 0 | `ux2s2_final_ruff_closed_204035.log` |

The C focal path lists/commands are recorded verbatim by the canonical logs,
with scope sandbox, private caches, timeouts 180–300 and maxfail 2. No skips or
real-provider qualification is inferred. All QSettings/HKCU guards UNCHANGED.
`ux2s2_c_ruff_203547.log` passed; final cumulative Ruff `...204014.log` found one
new long import block in F1 help, corrected before the final pass/seal. No rule
was waived. Intermediate tests predate the final source seal; the combined
sealed gate below supplies final-byte qualification.

## Final source seal and combined regression

Before combined execution, source-manifest-v1.json was created exclusively under
notes/agent-runs/2026-11-01/ux2s2. **433 files**, SHA256
`0f1c77435b732a5f133ca8c40454fa4a5b91c7651a5b82fab9fc5d96580d982a`.
Its pinned source_head is `ffac3076ae60cca15a315e1c2b0597678974894c`, the B parent
present before C's validation/commit; per-file hashes describe the patched saved
candidate, not that parent's committed bytes. Creation log
`ux2s2_seal_before_204049.log`, exit 0. Coverage: all tracked/nonignored source
under core/llm, Workbench/resources, tests and tools/agent plus pyproject.toml,
including the canonical wrappers and manifest helper. This report/roadmap are
outside those executable/help paths and may record results without resealing.
No historical seal is reconstructed or overwritten.

### V1 failure and bounded correction

The first sealed combined gate stopped at **828 PASS / 2 FAIL / exit 1**,
`pytest_sandbox_tests_test_llm_profile_preferences.py_tests_test_llm_profile_configuration.py_tests_test_llm_pr_204058.log`.
At 300.093 seconds the watchdog recorded PROGRESSING with growing output; continued
within the 900-second bound (ordinary exit after 532.593 seconds). This is failed
candidate evidence, not final qualification. Verification immediately afterward
passed unchanged for all 433 files (`ux2s2_seal_v1_after_failure_205046.log`, exit 0).

The first failure was a production presentation regression: the added model and
budget rows reduced the transcript viewport to 145 px, below the unchanged
180-px contract in the quota-recovery test. The compact output summary now shares
the existing grid, and Task/Model/Reasoning plus Response/Length/Output occupy
two rows. Full selected/effective/source/ceiling details remain in tooltip, F1
and accessible description. Custom retains its local explicit field. Intermediate
geometry attempts `...persistence.py_tests_gui_test_workbench_ux2_s2.py_tests_test_llm_p_205342.log`
and `...205615.log` exited 1 at 170/172 px. Final focal `...205909.log` passes
**11 cases / 33 deselected / exit 0**, with transcript **194 px**, composer
**95 px**, no lowered assertion or hidden quota failure.

The second failure was the existing four-second exchange deadline during the
first storage-roundtrip request. Both variants pass unchanged in isolation,
`pytest_sandbox_tests_gui_test_workbench_llm_secondary_views.py_205035.log`, exit 0.
No storage/permission/consent rule or timeout assertion was weakened. The final
combined rerun remains the required gate; the isolated pass alone does not prove
universal timing. Tooltip filtering was also narrowed from application event
observation to the Assistant's own QObject subtree, including subsequently
created dialogs/children. No global application filter or tooltip theme remains.

Additional integration: the action hierarchy explanation appears in every page's
F1 help; a non-BMP Unicode preservation probe passes (`...ux2_s2.py_205229.log`,
exit 0; no Unicode implementation defect was inferred). Explicitly empty favorites
do not consume a destination slot or prevent unrelated profile edits at the
16-route bound; nonempty entries retain the same limits and ownership.

### V2 sealed candidate

Created source-manifest-v2.json exclusively before the repeated gate: **433 files**,
SHA256 `42edbfb1d9bd54059faacd5043055d3ff47072cd956dc4305b0ffb8fe8bab33b`,
same pinned B-parent HEAD. Creation `ux2s2_v2_seal_before_210025.log`, exit 0;
all-16-file Ruff `ux2s2_v2_ruff_210020.log`, exit 0. V1 is retained and superseded,
never resealed over changed bytes. This repetition is justified by the reproduced
geometry regression and corrected local event ownership; no full sandbox run.

Combined command form (existing repository root; V3/V4 add the attachment
recovery path listed below and use their distinct cache suffix):

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths `
  tests/test_llm_profile_preferences.py tests/test_llm_profile_configuration.py tests/test_llm_profiles.py tests/test_llm_contracts.py `
  tests/test_llm_history.py tests/test_llm_history_codec.py tests/test_llm_assistance.py tests/test_llm_context.py tests/test_llm_client.py `
  tests/test_llm_capabilities.py tests/test_llm_discovery.py tests/test_llm_connection.py `
  tests/gui/test_workbench_ux2_s2.py tests/gui/test_workbench_ux2_s1.py tests/gui/test_workbench_llm_profile_editor.py `
  tests/gui/test_workbench_llm_sessions.py tests/gui/test_workbench_llm_budgeting.py tests/gui/test_workbench_llm_persistence.py `
  tests/gui/test_workbench_llm_secondary_views.py tests/gui/test_workbench_llm_continuity.py tests/gui/test_workbench_llm_workflows.py `
  tests/gui/test_workbench_sources_ux1.py tests/gui/test_workbench_source_integration.py tests/gui/test_workbench_assistant_polish.py `
  tests/gui/test_workbench_llm_compaction.py tests/gui/test_workbench_llm_semantic_history.py tests/gui/test_workbench_llm_memory_ux.py `
  tests/gui/test_workbench_llm_r2.py tests/gui/test_workbench_llm_ux2.py `
  --timeout 1200 --maxfail 2 -- -o cache_dir=notes/agent-runs/2026-11-01/ux2s2-final-v2-cache
```

The larger monitored bound allows completion of the entire selected gate;
individual assertions/deadlines and per-request limits remain unchanged.

Final V2 native checks use those same sealed source bytes:

| Native gate | Result / exit | Log |
|---|---|---|
| Complete new S2 GUI module, 100% / DPR 1.0 | 27 PASS / 0 | `pytest_sandbox_tests_gui_test_workbench_ux2_s2.py_210109.log` |
| Light/Dark, docked/floating tooltip, profile editor and Custom at 150% / DPR 1.5 | 8 PASS / 19 deselected / 0 | `pytest_sandbox_tests_gui_test_workbench_ux2_s2.py_210223.log` |

Commands set windows QPA through PYXCYBSIM_S3_QT_PLATFORM and QT_SCALE_FACTOR
to 1 or 1.5; canonical run_tests scope sandbox, new S2 path, timeout 180,
maxfail 1 and distinct `ux2s2-v2-native-cache` / `ux2s2-v2-dpi-cache`.
The 150% selector is the same three native predicates recorded above. All
QSettings/HKCU guards unchanged. Final Dark Custom capture in `pytest-u8p4h4oa`
was inspected visually: compact controls, composer and Send remain reachable.
Prior V1 native results remain supporting history, not final V2 qualification.

### V2 blocked fixture and V3 final candidate

V2 passed 846 cases before an inherited continuity test blocked on input, not a
test assertion. It used `menu.actions()[-1]`, which now opens the existing manual
compaction chooser. Process inspection confirmed the campaign pytest PID and
stale selector; classification BLOCKED_ON_INPUT, action terminate and retry with
corrected test. Only that verified pytest was stopped. The wrapper completed its
QSettings guard (UNCHANGED); Windows child/wrapper exit **4294967295**, duration
483.625 s, log ending `210030.log`. No complete V2 combined PASS is claimed.
The operational termination receipt is `ux2s2-v2-blocked-input-receipt.json`.
V2's 433-file manifest then verified unchanged, exit 0,
`ux2s2_v2_seal_after_block_210906.log`.

The continuity test now selects **Inspect sources and context…** by text. Its
recovery helper also uses the current `technical_review` intent and asserts no
listing feedback without Refresh, rather than fabricating a listing label under
its hidden S1 parent. These are fixture/API-contract corrections; no provider,
authorization or listing behavior was changed to satisfy them.

The newly reachable long-target cases exposed additional height constraints.
Logs ending `210911.log`, `211138.log`, `211423.log`, `211653.log` and
`211856.log` each exited 1 during focal correction; geometry assertions were
never lowered. Final presentation keeps at least a 180-logical-pixel transcript
viewport and 95-pixel composer, lets Qt honor the resulting Assistant minimum,
and removes duplicated profile/model text from the ordinary route line. Full
identity remains in the selectors, tooltip, details and exact Preview. The
readable effort cause is available from the accessible **?** beside the selector
and the existing Request details panel; it occupies no permanent text row.

The subsequent four-module focal run `...212005.log` reached **98 PASS / 1 FAIL**:
the sole remaining assertion expected Custom to navigate to Settings. It now
asserts Conversation, as explicitly required by S2-C, retaining the actual
3,000-token fake-provider argument check. Final focused response/effort gate
`pytest_sandbox_tests_gui_test_workbench_llm_r2.py_tests_gui_test_workbench_ux2_s2.py_212230.log`:
**10 PASS / 37 deselected / exit 0**. The new profile maximum also reuses the
existing safe-wheel spin class; scrolling cannot accidentally edit it.

V3 candidate manifest: **433 files**, SHA256
`61f3a9241972bb95c9e70bd8f971058d9f191db57f8f44831e061d950c843708`,
same pinned B-parent HEAD, created exclusively by
`ux2s2_v3_seal_before_212511.log`, exit 0. All **19 changed Python files** pass
Ruff, `ux2s2_v3_ruff_212505.log`, exit 0. V1/V2 remain intact and superseded.
V3 combined command is the displayed 29-path command plus
`tests/gui/test_workbench_llm_attachment_recovery.py` (30 modules), timeout 1200,
maxfail 2 and `ux2s2-final-v3-cache`. Production/tests stay byte-fixed during it.

Sealed native 150%: **8 PASS / 18 deselected / exit 0**,
`pytest_sandbox_tests_gui_test_workbench_ux2_s2.py_204543.log`;
PYXCYBSIM_S3_QT_PLATFORM=windows, QT_SCALE_FACTOR=1.5, new S2 module,
`-k 'native_tooltip or native_response or native_favorite'`, timeout 180 and
`ux2s2-final-dpi-cache`. Captures record actual DPR 1.5, Light/Dark and
docked/floating tooltips; original PNGs remain in `pytest-4d24qx_u`.
Native 100% C response and B favorite-editor Dark captures were inspected
visually; all images are original Qt captures, never reconstructed or edited.
These are bounded programmatic DPI/native checks; physical monitor switching,
all accessibility tools, arbitrary DPI, native drag latency and author usability
acceptance remain unqualified. No inherited performance/DPI finding is waived.

### V3 width finding and final V4 source candidate

V3's combined gate stopped at **918 PASS / 2 FAIL / exit 1**, log
`pytest_sandbox_tests_test_llm_profile_preferences.py_tests_test_llm_profile_configuration.py_tests_test_llm_pr_212516.log`,
duration 308.578 s. Both failures were existing Sources width assertions: 514
versus 500, and 525 versus 520 logical pixels. The 300-second watchdog recorded
PROGRESSING; no test deadline or assertion was weakened. V3 verified unchanged,
`ux2s2_v3_seal_after_failure_213213.log`, exit 0.

The Assistant's local horizontal outer margins now use 2 rather than 9 pixels;
all controls, native frame rules and accepted minima remain. The nine tail
modules (Sources, integration, polish, compaction, semantic History, Memory,
R2, UX2 and attachment recovery) passed **258 tests / exit 0**,
`pytest_sandbox_tests_gui_test_workbench_sources_ux1.py_tests_gui_test_workbench_source_integration.py_tests_gu_213247.log`.
The profile summary also explicitly says **Profile defaults**, avoiding a claim
that its saved model/parameters are the next request's transient overrides.

V3 native supporting evidence: **44 PASS / exit 0** at 100%,
`...ux2_s2.py_tests_gui_test_workbench_llm_attachment_recovery.py_212559.log`;
**14 PASS / 30 deselected / exit 0** at 150%, log with the same prefix ending
`212756.log`. These precede the final two presentation edits and are superseded
by the V4 native checks below.

Final V4 before-manifest: **433 files**, SHA256
`93a0ac653913aa54f308565d7e88d2e556ba71d944e6a4eb36c3959265defaeb`,
`notes/agent-runs/2026-11-01/ux2s2/source-manifest-v4.json`, pinned B-parent HEAD
`ffac3076ae60cca15a315e1c2b0597678974894c`. Exclusive create receipt:
`ux2s2_v4_seal_before_213701.log`, exit 0. The exact 19 changed Python paths
pass Ruff, `ux2s2_v4_ruff_213656.log`, exit 0. No executable/test/help bytes
change during the final combined and native runs.

V4 native commands use the two paths `tests/gui/test_workbench_ux2_s2.py` and
`tests/gui/test_workbench_llm_attachment_recovery.py`, canonical scope sandbox,
`PYXCYBSIM_S3_QT_PLATFORM=windows`, `QT_SCALE_FACTOR=1` or `1.5`, maxfail 1:

| Final native gate | Result / exit | Log |
|---|---|---|
| Complete modules, Light/Dark, keyboard/F1, docked/floating, geometry, profiles and recovery; 100% | 44 PASS / 0 | `pytest_sandbox_tests_gui_test_workbench_ux2_s2.py_tests_gui_test_workbench_llm_attachment_recovery.py_213937.log` |
| `-k 'native_tooltip or native_response or native_favorite or narrow or tiny'`; 150% | 8 PASS / 36 deselected / 0 | same prefix ending `214019.log` |
| Attachment recovery `-k combined_native_geometry`; 150%, six narrow docked/floating cases | 6 PASS / 11 deselected / 0 | `pytest_sandbox_tests_gui_test_workbench_llm_attachment_recovery.py_214229.log` |

Timeouts 240/180, caches `ux2s2-v4-native-cache` / `ux2s2-v4-dpi-cache`.
The six geometry cases use timeout 120 and `ux2s2-v4-dpi-geometry-cache`.
All associated QSettings/HKCU guards are UNCHANGED. Original final PNGs live
under `notes/agent-runs/2026-11-01/pytest-temp/pytest-ovbdt5kf` (100%) and
`pytest-mzvpwh6f` (150%). The final Dark Conversation/inline Custom capture
`test_native_response_custom_an1/s2c-response-dark-windows.png` and Light
profile-editor capture `test_native_favorite_editor_ke0/s2b-profiles-light-windows.png`
were visually inspected. Tooltips have Light/Dark docked/floating captures
in the same roots. These are bounded programmatic native checks; physical
monitor switching, arbitrary DPI and global native resize latency remain open.

### Final combined result and integrity

The saved V4 combined command completed **1,162 PASS / no failures / exit 0**,
`pytest_sandbox_tests_test_llm_profile_preferences.py_tests_test_llm_profile_configuration.py_tests_test_llm_pr_213707.log`.
It is the displayed 29-path command plus
`tests/gui/test_workbench_llm_attachment_recovery.py`, timeout 1200, maxfail 2,
and `-o cache_dir=notes/agent-runs/2026-11-01/ux2s2-final-v4-cache`.
Duration 441.063 s (pytest 426.32 s); at 300.141 s the watchdog explicitly
assessed PROGRESSING, output growing, 0.078 s since last output. No timeout,
forced termination, skip, real-provider call or blanket sandbox run is claimed.
The 44 native and 14 selected 150% checks overlap this suite; counts are not
summed as unique coverage.

Before-manifest verification after all final regressions: **UNCHANGED / exit 0**,
`ux2s2_v4_seal_verify_after_214447.log`.
An independently created after-manifest,
`notes/agent-runs/2026-11-01/ux2s2/source-manifest-v4-after.json`, SHA256
`93544d4fc1aa091eb91c34e6c519b7e7a0211e11e35a0940515cd8fc9c774c5d`,
has the same pinned HEAD and all **433 identical byte-count/SHA256 entries**.
Receipts `ux2s2_v4_seal_after_214452.log` and
`ux2s2_v4_inventory_compare_214457.log`, both exit 0. Commands use
`run_monitored.py --hard-timeout 120 -- python tools/agent/source_manifest.py
verify|create <manifest>` (verify supplies the recorded before SHA256);
comparison asserts equality of `files`, `paths` and `source_head` in the two JSONs.
Different envelope hashes reflect independent creation timestamps.

QSettings/HKCU snapshot SHA256 is identical from first pre-test `200902` to
final combined post-test `213707` and final native post-test `214229`:
`83e5e5730477c7f7afe2c21ecde3ce637b75de54fd7596c466c5e60ddaf841a2`.
Canonical guards all report UNCHANGED, including the terminated V2 wrapper.
All stores/projects/providers are synthetic; cancellation/rollback/original-file
integrity and absence of unauthorized calls are covered by saved test assertions.

Final import provenance command through run_monitored (exit 0),
`ux2s2_closeout_imports_214115.log`: asserts the existing om_env executable
and core/Workbench import files under this repository. Final live read-only
`git ls-remote origin refs/heads/main` (exit 0),
`ux2s2_remote_main_final_214123.log`: still exactly the initial published base.
Local main/origin-main are not advanced. Lifecycle/whitespace and post-commit
integrity, ancestry, clean tree/index and source-seal receipts complete local
closeout without publishing. They remain operational receipts alongside this
report, so the commit need not embed its own SHA or amend validated sources.
Saved lifecycle check `python tools/agent/check_notes_lifecycle.py`:
PASS / exit 0, `ux2s2_closeout_lifecycle_214607.log`. Complete-base whitespace
check `git diff --check 3505cad0d3defc547ad628a74d0c8924f129b937`:
PASS / exit 0, `ux2s2_closeout_diff_check_214610.log`; both use run_monitored.
Post-commit Git/source/lifecycle receipts use the `ux2s2_postcommit_*` labels;
the compact machine-readable final Git receipt is
`notes/agent-runs/2026-11-01/ux2s2/local-closeout.json`.

## File inventory and review scope

The complete campaign diff is reviewed against the initial published main,
`3505cad0d3defc547ad628a74d0c8924f129b937`, including earlier A/B commits.
Exactly 23 paths change (19 Python, two bundled help pages and two documents):

| Layer / purpose | Changed paths |
|---|---|
| Shared typed preferences, inheritance and read-only occupancy | `core/llm/contracts.py`, `core/llm/profiles.py`, `core/llm/assistance.py`, `core/llm/context.py`, `core/llm/state.py` |
| Existing GUI service/viewmodel boundaries | `gui/pyxcybsim_workbench/services/llm_assist_service.py`, `gui/pyxcybsim_workbench/services/llm_profile_service.py`, `gui/pyxcybsim_workbench/viewmodels/llm_assist.py` |
| Assistant/profile presentation and RAM session integration | `gui/pyxcybsim_workbench/widgets/llm_assist.py`, `gui/pyxcybsim_workbench/widgets/llm_profile_editor.py`, `gui/pyxcybsim_workbench/widgets/assistant_guidance.py`, `gui/pyxcybsim_workbench/widgets/assistant_sessions.py` |
| New preference/GUI oracles | `tests/test_llm_profile_preferences.py`, `tests/gui/test_workbench_ux2_s2.py` |
| Current target/menu/Custom fixture contracts | `tests/gui/test_workbench_llm_workflows.py`, `tests/gui/test_workbench_llm_ux2.py`, `tests/gui/test_workbench_llm_continuity.py`, `tests/gui/test_workbench_llm_attachment_recovery.py`, `tests/gui/test_workbench_llm_r2.py` |
| Bundled product help | `gui/pyxcybsim_workbench/resources/help/assistant-profiles.md`, `gui/pyxcybsim_workbench/resources/help/assistant-workflows.md` |
| Additive decisions / canonical evidence | `doc/pyxcybsim_llm_v1_roadmap.md`, this report |

Additional inspected boundaries remain unchanged: `core/llm/providers/base.py`,
capability evidence, discovery, connection/client/budget preparation, StateStore
CAS/recovery/History codec, Sources, worker cancellation and validation wrappers.
There are no generated artifacts, scientific sources, notebooks, new dependencies,
SDKs, providers, installations or changes to QSettings persistence. Existing units,
solver/time/ZOH/state-jump/observable/export/metrics semantics are untouched.

Local commit sequence: smoke `926b98c375cf96b8a50142e297ee8631ccc54f10`;
S2-A `be73f8aab4229bc0d798a2447bf61c9d49e57c85`;
S2-B `ffac3076ae60cca15a315e1c2b0597678974894c`; the S2-C closeout commit
contains this report and is identified by the final Git receipt. Its own SHA
is not embedded in its tree.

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

After independent review and separately authorized publication, recommend a focal
author re-smoke: favorite several models, close/reopen the Assistant and profile
editor, alternate models and verify renewed Preview/consent; compare profile
output inheritance with a Conversation Custom override across sessions; inspect
History recommendations/measurement without applying deletion; check long
History tooltips, F1/color meanings, ownership target and Additional request text
in Light/Dark and narrow docked/floating windows. Default-only effort should
show the actual documented/adapter/flavor/fallback reason, not imply a newly
qualified model. Record author usability findings separately from these tests.

## 2026-11-02 additive review correction and UX2-S2-R1

**UX2-S2-R1 — REMEDIATED / VALIDATED / INDEPENDENT FOCAL REVIEW PENDING.**
The author reports that independent UX2-S2 review concluded **PASS WITH MINOR
FINDINGS** and authorizes only UX2S2-REV-01/02. This is the provenance of the
review disposition, not a new independent review by this executor. The earlier
closeout text/counters remain historical; the evidence attribution below
supersedes their mistaken combined native-150% description. Global acceptance,
publication and promotion remain pending/not authorized.

### UX2S2-REV-01 — explicit Custom identity in RAM sessions

Classification: focused debugging/implementation plus evidence correction.
Layer: Workbench Assistant presentation/RAM sessions only. Source of truth:
`ConversationSessions.session_snapshot` / `switch_session` and the existing
response controls in `llm_assist.py`. No generated artifacts or scientific code.
Read the canonical instructions/operating guide/lifecycle, these two widgets,
session/output-budget/profile-default fixtures and the specific original and
independent native logs. No full S2-A/B/C re-review or full suite was performed.

Initial reproduction on unchanged production HEAD
`37b58cd082f66ece5ee3293eb98c9ecbad8bc645`: Custom 2,048 restored as Balanced,
Custom hidden, numeric value/explicit override unchanged. Canonical run:
**1 expected FAIL / 9 deselected / exit 1**,
`pytest_sandbox_tests_gui_test_workbench_ux2_s2_r1.py_094149.log`.
This is a production presentation regression, not an environment/API/scientific
failure. The failing assertion requires Custom; no test expectation was weakened.

Minimal extension: one `output_preset` index in the existing RAM snapshot,
restored under QSignalBlocker before the existing numeric-ceiling projection.
The preset entries/order are fixed for the process lifetime. This keeps Custom
even at 800/2,048/4,096/8,192, separately from its numeric ceiling, the existing
`_output_override` flag, inherited profile default and prepared effective budget.
No persisted snapshot/schema/History migration is required: these snapshots live
only in this application's RAM. No changes to `llm_assist.py`, core budgets,
profiles, StateStore, History serialization or dispatch are needed.

The regression tests also alternate three sessions with the same 2,048 value
but inherited/Profile default, Balanced override and Custom override. They
assert Custom field visibility, exact prepared request/effective output, unchanged
saved USER preferences/generation route/model, no History directory and no
provider call. Existing busy-switch cancellation/late-consent and Conversation/
Settings tests remain authoritative. Switching still expires preparation and
consent. Inheritance/request precedence and automatic budgeting are unchanged.

Changed paths (exactly four):

- `gui/pyxcybsim_workbench/widgets/assistant_sessions.py`: five added lines, one removed.
- `tests/gui/test_workbench_ux2_s2_r1.py`: dedicated network-blocked synthetic regressions and native QPA assertions.
- This report and `doc/pyxcybsim_llm_v1_roadmap.md`: additive remediation/evidence records.

### UX2S2-REV-02 — documentary attribution error corrected

The previous report/roadmap and executor closeout incorrectly combined the six
original offscreen geometry cases with eight native cases as 14 native at 150%.
**UX2S2-REV-02: DOCUMENTARY ATTRIBUTION ERROR CORRECTED.** The saved original
commands/results are not rewritten, rerun or relabelled as native execution.

| Historical evidence, kept distinct | Result / exit | Original log |
|---|---|---|
| Original Windows native, DPR 1.0 / 100%, complete two modules | 44 PASS / 0 | `2026-11-01/pytest_sandbox_tests_gui_test_workbench_ux2_s2.py_tests_gui_test_workbench_llm_attachment_recovery.py_213937.log` |
| Original Windows native, DPR 1.5 / 150%, favorite editor, response and tooltip cases | 8 PASS / 36 deselected / 0 | same 2026-11-01 prefix ending `214019.log` |
| Original **offscreen**, DPR 1.5, six attachment-recovery geometry cases; previously misattributed | 6 PASS / 11 deselected / 0 | `2026-11-01/pytest_sandbox_tests_gui_test_workbench_llm_attachment_recovery.py_214229.log` |
| Independent Windows native, DPR 1.5 / 150%, four Light/Dark docked/floating tooltips plus six explain/review geometry cases | 10 PASS / 34 deselected / 0 | `2026-11-02/pytest_sandbox_tests_gui_test_workbench_ux2_s2.py_tests_gui_test_workbench_llm_attachment_recovery.py_002239.log` |

All paths in this and the following tables are relative to `notes/agent-runs/`.
The independent log records `qpa=windows`, DPR 1.5, floating 420×640/480×700
requests and docked 480×700 requests; Qt honors native minimum widths/heights.
It used the two S2/recovery paths, `-k 'native_tooltip or combined_native_geometry'`,
timeout 180, maxfail 1, `ux2s2-independent-native-cache`. The preceding/following
review source checks (`ux2s2_review_source_002220.log` and
`ux2s2_review_source_after_002455.log`) verify the original 433-file seal unchanged.
Native tooltips overlap the original eight; geometry cases repeat the six under
a different QPA. Neither 8+6 nor 8+10 is independent native coverage to sum.
QSettings snapshots for the independent run are unchanged. R1 does not rerun
favorites, credentials, Sources or those historical geometry cases.

### R1 saved validation evidence

All new commands use the existing repository/om_env, canonical wrappers, synthetic
state and fake providers. Private credentials, paid/real providers and external
scientific runtimes are unused. New tests deny real socket connections.

| R1 check | Result / exit | Log under 2026-11-02 |
|---|---|---|
| Complete new R1 module, offscreen | 10 PASS / 0 | `pytest_sandbox_tests_gui_test_workbench_ux2_s2_r1.py_094245.log` |
| Affected session/profile-budget/Conversation/Settings selection | 22 PASS / 88 deselected / 0 | `pytest_sandbox_tests_gui_test_workbench_ux2_s2_r1.py_tests_gui_test_workbench_llm_sessions.py_tests_gui_test_w_094443.log` |
| Windows native, Light/Dark × docked/floating, keyboard restoration; Qt factor 1, **measured DPR 1.25** | 4 PASS / 6 deselected / 0 | `pytest_sandbox_tests_gui_test_workbench_ux2_s2_r1.py_094455.log` |
| Same native cases; Qt factor 1.5, **measured DPR 1.875** | 4 PASS / 6 deselected / 0 | `pytest_sandbox_tests_gui_test_workbench_ux2_s2_r1.py_094532.log` |
| Ruff on the two changed Python files | PASS / 0 | `ux2s2_r1_ruff_094338.log` |
| Interpreter/core/session-module import provenance | PASS / 0 | `ux2s2_r1_imports_094258.log` |

R1 native QPA is asserted explicitly, with actual DPR printed for each capture;
Qt factors do not override the system's current 125% base scale. The earlier
progress message's "100%" referred to factor 1, and is corrected by these measured
values. These R1 runs do not retrospectively change the original evidence.
Original native PNGs remain in `pytest-temp/pytest-r2bwk4e_` and
`pytest-temp/pytest-bx3wi63d`; names `r1-custom-<theme>-<floating>-windows.png`.
The Dark floating factor-1 capture was visually inspected: restored Custom and
2,048 field visible. No image reconstruction or editing. Counts overlap and are
not summed; no physical monitor/resize-latency or author usability acceptance.

Commands (prefix for each: `conda run --no-capture-output -n om_env python`):

```powershell
tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_ux2_s2_r1.py --timeout 120 --maxfail 1 -- -k 'custom_restoration_preserves and 2048' -o cache_dir=notes/agent-runs/2026-11-02/ux2s2-r1-repro-cache
tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_ux2_s2_r1.py --timeout 180 --maxfail 2 -- -o cache_dir=notes/agent-runs/2026-11-02/ux2s2-r1-focal-cache
tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_ux2_s2_r1.py tests/gui/test_workbench_llm_sessions.py tests/gui/test_workbench_llm_budgeting.py tests/gui/test_workbench_llm_r2.py tests/gui/test_workbench_ux2_s2.py --timeout 240 --maxfail 2 -- -k 'custom_restoration or three_sessions_separate or three_unsaved_sessions or busy_switch_requires_explicit_cancel or context_only_close or unknown_controls_reason or declared_auto_summary or native_narrow_budget_settings or auto_manual_and_custom_response or conversation_controls_are_usable or conversation_native_layout_and_secondary_return or profile_output_custom_override_session' -o cache_dir=notes/agent-runs/2026-11-02/ux2s2-r1-regression-cache
tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_ux2_s2_r1.py --timeout 120 --maxfail 1 -- -k native_custom_restoration -o cache_dir=notes/agent-runs/2026-11-02/ux2s2-r1-native-100-cache
tools/agent/run_monitored.py --label ux2s2_r1_ruff --hard-timeout 120 -- python -m ruff check gui/pyxcybsim_workbench/widgets/assistant_sessions.py tests/gui/test_workbench_ux2_s2_r1.py
```

Native commands set `PYXCYBSIM_S3_QT_PLATFORM=windows`, QT_SCALE_FACTOR 1/1.5;
the latter uses `ux2s2-r1-native-150-cache`. Import check asserts the existing
`C:\DesarrolloyDatos\Areas\Working\Python\om_env\python.exe` and checkout-local
core/session-module files (exact narrow command in the saved log).

The source manifest `2026-11-02/ux2s2-r1/source-manifest.json` pins parent HEAD
`37b58cd082f66ece5ee3293eb98c9ecbad8bc645` and 434 source/test/wrapper entries;
SHA256 `aa96d6667ee5015de17492e12223318e381f3eaffae4d7520ce1188870e0f38a`.
It describes saved R1 candidate bytes, not the parent's committed version.
Create/verify use `run_monitored.py --hard-timeout 120 -- python
tools/agent/source_manifest.py create|verify <path>`; verify supplies this digest.
Create receipt `ux2s2_r1_source_before_094436.log`, exit 0; post-test verification
uses label `ux2s2_r1_source_after`, exit 0, **UNCHANGED**. Documentary files are
outside this executable seal. The final four-path byte/SHA256 manifest including
both documents is `2026-11-02/ux2s2-r1/final-files.json`; post-commit verification
is recorded separately without embedding the commit's own SHA in its tree.

Every R1 QSettings/HKCU guard is UNCHANGED; first reproduction-before through
both native/combined after snapshots share SHA256
`83e5e5730477c7f7afe2c21ecde3ce637b75de54fd7596c466c5e60ddaf841a2`.
Final lifecycle, diff whitespace, Git integrity/clean tree/index/ancestry and
final-manifest receipts use `ux2s2_r1_*` labels in the same operational folder.
Lifecycle command `python tools/agent/check_notes_lifecycle.py` and whitespace
command `git diff --check`, both through run_monitored, PASS / exit 0:
`ux2s2_r1_lifecycle_094825.log`, `ux2s2_r1_diff_check_094826.log`.
Post-test source verification: `ux2s2_r1_source_after_094750.log`, exit 0.
Final four-path manifest generation/verification uses explicit workspace-local
PowerShell `Get-Item`/`Get-FileHash -Algorithm SHA256` and byte-count comparison;
transcripts `ux2s2_r1_final_files.log` / `ux2s2_r1_local_closeout.log` preserve the
commands, results and final commit SHA. Its envelope hash is reported separately
to avoid self-reference. Post-commit source/lifecycle/Git receipts complete the
closure without modifying saved source bytes or embedding a commit in itself.
Only the expected initial reproduction failed. The original 1,162 tests and
unaffected favorites/credentials/Sources suites are deliberately not repeated.

One local R1 successor commit only; no new checkout, environment, dependency or
publication. An independent focal review is still required; this report does
not perform or waive it. No UX2-D/E/M, UX3 or L7 work. Scientific semantics are
untouched. **C3 / RDX3-RESULT-PROVENANCE-01: OPEN / UNIMPLEMENTED / NOT WAIVED.**
**STOP after local R1 closeout.**

## 2026-11-02 additive author acceptance and direct publication authority

**UX2-S2 — PASS / COMPLETE / AUTHOR APPROVED WITH RETAINED LIMITATIONS.**
The author expressly accepts the complete chain:

- Smoke: `926b98c375cf96b8a50142e297ee8631ccc54f10`.
- S2-A: `be73f8aab4229bc0d798a2447bf61c9d49e57c85`.
- S2-B: `ffac3076ae60cca15a315e1c2b0597678974894c`.
- S2-C: `37b58cd082f66ece5ee3293eb98c9ecbad8bc645`.
- R1: `a8e5fdc70af890cb05e8115b18a8cc04aed27031`.

The author's publication request reports general independent review **PASS WITH
MINOR FINDINGS**, followed by **UX2-S2-R1 REVIEW PASS**, no new defects.
**UX2S2-REV-01: CLOSED** — explicit Custom visual identity restored in RAM.
**UX2S2-REV-02: CLOSED** — documentary attribution corrected additively.
This records author authority and review disposition; it is not a new executor
review, test run or usability smoke. Earlier sections remain historical.

Accepted evidence (saved commands/logs above; overlap is not independent coverage):

| Evidence | Accepted result |
|---|---|
| Original combined regression | 1,162 PASS, exit 0 |
| Original Windows native DPR 1.0 | 44 PASS |
| Original Windows native DPR 1.5 | 8 PASS |
| Original offscreen geometry, retained as offscreen | 6 PASS |
| Additional independent Windows native DPR 1.5 | 10 PASS |
| R1 focal regression | 22 PASS |
| R1 native, actual DPR 1.25 and 1.875 | 4 PASS per configuration |
| R1 source manifest | 434 files, unchanged, exit 0 |
| Ruff/import provenance/lifecycle/Git/QSettings-HKCU | Satisfactory, saved evidence above |

No historical result or screenshot is rewritten. Retain real-provider/model/
effort qualification limits, bounded DPI/native checks, permissions, performance
and all other unresolved historical findings. No global UX2 acceptance is implied.
UX2-A/B/C/S1 are **AUTHOR APPROVED / PUBLISHED**; UX2-S2 is **AUTHOR APPROVED**,
publication pending verification. **L6-UX2 global: PENDING FINAL ACCEPTANCE.**
UX2-D remains not authorized; UX2-E/UX2-M pending; UX3/L7/Book Phase 10 not
authorized. **C3 / RDX3-RESULT-PROVENANCE-01: OPEN / UNIMPLEMENTED / NOT WAIVED.**

Classification: documentation/authorized publication only. Exactly this report
and the roadmap change in one successor commit; production, tests and original
evidence remain unchanged. Validate documentary scope, lifecycle, whitespace
and Git integrity, without repeating suites. Execution receipts use
`ux2s2_publication_*` under `notes/agent-runs/2026-11-02/`.

Direct normal fast-forward publication to main and the campaign branch is
expressly authorized, without mandatory PR; administrative PR bypass is allowed.
Require fetched origin/main exactly `3505cad0d3defc547ad628a74d0c8924f129b937`
and ancestry through every accepted commit. Prefer atomic push; no force,
rebase, squash or protection changes. Explicit post-push fetch/ref verification
and local main fast-forward supply the definitive publication receipt, including
the documentary commit SHA, commands, exit codes and final clean Git state.
That receipt avoids embedding a commit's own SHA in its tree. Preserve all
previous branches/commits. **STOP after verified publication.**
