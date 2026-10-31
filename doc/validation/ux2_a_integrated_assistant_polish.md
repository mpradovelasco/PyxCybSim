# UX2-A — Integrated Assistant product polish

**UX2-A — IMPLEMENTED / VALIDATED / INDEPENDENT REVIEW PENDING.**

2026-10-30. Bounded implementation campaign authorized by the author in chat.
Publication is not authorized. UX2 global acceptance, UX3, L7, RDX-4 remainder,
RDX-5 and C3 are outside this campaign. Independent review remains pending.

## Baseline, authority and interfaces

Live GitHub main and clean local main were verified at
`7e6e450a53ff6a52753f78c8e0ebeb9d707b9cd0` with `git ls-remote origin refs/heads/main`,
`git rev-parse HEAD`, branch and porcelain/index inspection. One branch,
`codex/l6-ux2-a-product-polish`, was created in the existing checkout. Existing
`om_env` resolves `core` here and uses
`C:\DesarrolloyDatos\Areas\Working\Python\om_env\python.exe`.
Initial restricted Git credential-helper execution failed with Windows access
denial; the unchanged remote query passed through managed escalation. No new
checkout, environment, dependency, credentials or real provider is used.

Classification: implementation with focal validation and budget investigation.
Affected layer: Workbench presentation and isolated answer rendering. Widgets
remain presentation owners; the existing Qt-independent `LlmQuestionInput`,
`EffectiveContextView`, `ScientificMemoryOwner` and `WorkbenchAssistance` service
remain authoritative. No generated artifact is edited.

Inspected sources: AGENTS.md; canonical copilot instructions and agent guide;
roadmap §§34–37.8, especially the current RDX-1 §36.19 and RDX-2 §§36.42–43
accepted reports; S0 design; S2/S3/S4 validation reports; documentation lifecycle;
Assistant/context/transcript/rendering widgets; assistance viewmodels/service;
shared context, source, memory, budget and provider contracts; relevant GUI and
shared tests and canonical test/monitor wrappers. The read-only reconciliation
was retrieved from chat **Reconcile L6-UX2 gaps**,
`01a18e3b-6f1b-7340-b39f-e82807c34035`, final response. Its conclusions are planning
evidence, not new acceptance. Historical unpublished RDX-3 was not recovered.
The historical original review files unavailable in this checkout remain
attributed to the accepted roadmap, not freshly independently verified.

The author's explicit three-increment campaign supersedes historical per-phase
approval pauses for A1/A2/A3 only. Scientific units, solver/time/ZOH/state-jump,
observable/dataset/export/metrics semantics and external-runtime boundaries are
unchanged. Source authority, content/Preview/MessagePlan identities, stale-input
checks, explicit stage authorization, cancellation, cache and Audit remain the
single existing shared path. Reading or memory approval never authorizes Send.

## A1 — ordinary presentation and Sources

Selected Sources is a compact combo with readable states and direct removal in
Conversation. Removal unchecks the existing inventory row, using its established
invalidation signal to clear Preview/consent and preserve local consultation
facts. It does not create another selection owner. Sending an authorized stage
returns to Conversation; failure/empty-response recovery and Audit remain
available. Navigation occurs after authorization and worker start, not on failed
authorization or mere inspection.

Memory revision labels use ordinal names; identity remains in exact provenance.
Ordinary memory shows approval, original support, paraphrase fidelity, evidence,
coverage, scientific validation and readable conflict/freshness reasons. Context
identities move to an explicit Review / Audit disclosure. Unknown execution
diagnostics remain in Audit, with actionable ordinary feedback. F1 exposes the
focused control's contextual help; actions use palette-preserving font emphasis
and never become default consent actions. Missing read/recheck/review prerequisites
produce visible feedback. No new persistent preference or permission exists.

Final commands, evidence and dispositions are recorded below. Raw operational
logs and inventories are retained under
`notes/agent-runs/2026-10-30/ux2-a/` and canonical dated wrapper log paths.
No book candidate is produced.

Retained A1 intermediate evidence (all logs under `notes/agent-runs/2026-10-30/`):

- `pytest_sandbox_tests_gui_test_workbench_assistant_polish.py_tests_gui_test_workbench_sources_ux1.py_tests_gui__203718.log`,
  exit 1: 6 PASS, F1 test lacked window activation. Fixture corrected; two cache
  permission warnings avoided with a private cache directory on later runs.
- Same label ending `203806.log`, exit 1: 212 PASS; a real presentation omission
  removed the explicit no-transmission-authorization explanation. Restored it.
- `pytest_sandbox_tests_gui_test_workbench_llm_memory_ux.py_204006.log`, exit 0:
  focused confirmation of the restored explanation.
- Combined labels ending `204100.log` and `204215.log`, exit 1: 103 and 110 PASS;
  stale tests expected raw diagnostic codes in ordinary Memory labels. Updated
  expectations to readable reasons, preserving all no-publication assertions.
- `ux2a_a1_ruff_final_204407.log`, exit 0: all five A1 Python files pass Ruff.

These partial runs are not final campaign qualification. Every recorded wrapper
QSettings guard remained UNCHANGED. No failure justified a scientific, provider
or security change.

Final A1 focal: **216 PASS / exit 0**, combined label ending `204317.log`,
76.41 s pytest / 81.844 s monitored child. Command:
`conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_assistant_polish.py tests/gui/test_workbench_sources_ux1.py tests/gui/test_workbench_llm_secondary_views.py tests/gui/test_workbench_llm_memory.py tests/gui/test_workbench_llm_memory_ux.py --timeout 600 -- -o cache_dir=notes/agent-runs/2026-10-30/ux2-a/pytest-cache`.
No skips/warnings; QSettings unchanged. `git diff --check`: exit 0.
A1 passes its continuation gate; A2 follows under the same bounded authority.

## A2 — integrated review and scientific rendering

Conversation now presents a compact review of the existing prepared stage,
destinations, admitted source counts, memory and output allowance, with Exact
Preview, Send reviewed and Discard Preview. Audit offers the same readable
summary and a return to Conversation above the existing exact/result/records
tabs. Compact Send calls `confirm_and_send`, unchanged as the single consent
entry to `send`; there is no new authorization, planner, persistence or dispatch.
Remote acceptance remains explicit, not a default action; editing or discarding
revokes preparation and pending consent. Completed/failed delivery clears the
compact review; earlier evidence stays in Audit. Focus returns to the composer
after authorized dispatch. Exact payload access remains available throughout.

One standalone `bmatrix` of 1–6 rows and 1–6 equal-length, nonempty columns is
supported inside existing math delimiters. Each cell uses the existing scalar
MathText allowlist. Nesting, arrays, directives, empty/ragged/oversized matrices,
arbitrary environments and surrounding matrix equations remain safe original-text
fallbacks. The isolated child composes bounded glyph paths and brackets without
TeX or a new dependency. Existing process memory/time, expression, dimensions,
pixels, paths, aggregate image bytes, cancellation, theme and DPI limits remain.
Rows/columns are positioned as written; there is no scientific interpretation.
Original mathematical-source copying is unchanged. Visible paused/fallback
messages and Resume display invoke only the existing local renderer; an occupied
cancelled worker retains its slot until acknowledgement. Explicit retry evicts
only cached fallbacks, never original text or accepted answers.

Validation: canonical offscreen focal **126 PASS / exit 0**, log
`pytest_sandbox_tests_gui_test_workbench_assistant_polish.py_tests_gui_test_assistant_matrix_rendering.py_tests_204802.log`.
Its `--paths` are `test_workbench_assistant_polish.py`,
`test_assistant_matrix_rendering.py`, `test_workbench_llm_chat.py` and
`test_workbench_llm_ux2.py`, all under `tests/gui/`, using the same scope, private
cache and 600-second timeout as A1. Actual MathText child results include six
Light/Dark matrices/vectors and seven grammar negatives. A generated matrix PNG
was inspected visually. Native Qt additionally passes **13 cases / exit 0**,
log `pytest_sandbox_tests_gui_test_workbench_assistant_polish.py_tests_gui_test_workbench_sources_ux1.py_204859.log`,
with `PYXCYBSIM_S3_QT_PLATFORM=windows`, the two named paths, 300-second timeout,
and `-k "product_review or selected_sources_remove or review_send or compact_review or display_pause or native_capable_main_window"`.
All QSettings guards unchanged, no skips/warnings. Actual native Light/Dark
captures at 540x900 were inspected; source Preview wording was then shortened
to avoid clipped text and receives a final native recheck. Native screenshots
are test-generated, unmodified evidence, not author usability acceptance.

Intermediate `204618.log` is a collection failure (exit 1) from a misplaced new
test block; fixed without product changes. `204636.log` passes before the last
presentation refinements. Ruff `ux2a_a2_ruff_204708.log` exits 1 for one test import
separator; corrected. Final `ux2a_a2_ruff_final_205007.log` exits 0.
No historical Qt/performance/DPI investigation was reopened.

Final native A2 recheck: **13 PASS / 18 deliberately deselected / exit 0**,
same command, log ending `205033.log`, QSettings unchanged, no warnings/skips.
A2 passes its continuation gate. A3 follows for diagnosis only, without budget
or quota increases.

## A3 — causal budget diagnosis and focal stabilization

Fifteen saved-file probes separate acquisition, selection, full composition,
route estimation, effective output, actual fake-provider arguments, omissions
and incomplete responses. All data are synthetic. Successful fake responses
with null usage do not establish actual consumed tokens or real-model fit.
No numeric limit, quota, policy, provider, client or cache code changes.

| Probe | Observed causal result |
|---|---|
| Literal 8 KiB / 80 KiB source, Full files, unknown model capacity | Both captured and prepared without truncating selected text. Observed complete composed inputs 16,696 / 90,427 characters and serialized requests 17,389 / 91,120 bytes in `205305.log`; path-length-dependent measurements, not new constants. Capacity UNKNOWN, bounded attempt only. |
| Literal 400 KiB source | All 409,600 bytes consulted; preparation rejects `explicit_context_budget_exceeded`: one item exceeds 96,000 characters and the selected total 128,000. This is selection, not the physical read cap or demonstrated model insufficiency. |
| 512,001-byte source | Acquisition rejects `source_size_limit` before preparation. Physical per-file cap 512,000; existing aggregate cap 2,000,000 remains separate. |
| Question / Explain, Extended ceiling 8,192, Auto, declared 64k route | Effective and fake-sent maxima are 800 / 2,048. The existing task target explains the reduction; choosing a higher ceiling alone does not change it. |
| Same tasks, Fixed max | Effective and fake-sent maxima are 8,192. No hidden reduction. |
| Readable 80 KiB target, unknown versus declared 32,768 window | Unknown capacity permits an explicitly bounded unverified attempt. The declaration instead rejects the mandatory prompt plus output under the existing conservative byte/framing/margin estimate. Readability does not prove route fit. |
| 80 KiB selected body dominated by quotes | It fits acquisition and per-item selection, but escaping/instructions push complete composed input over 160,000 characters: `complete_prompt_exceeds_input_budget`. |
| 1,048,577-byte allocation, pure guard probe | `canonical_serialized_request_limit` at the separate 1,048,576-byte ceiling. This is a synthetic guard boundary, not a claimed provider payload or source-read test. |
| Eight completed exchanges, 4,000 characters per message, declared 20k route | Seven old complete pairs omitted, one recent pair retained. Omissions are explicit; the exact prepared user payload equals the fake-provider input. Mandatory sources remain all-or-refuse. |
| Auto Question, ceiling 8,192, fake incomplete output | One call with effective 800; reported total output 800 includes reasoning subset 700. Never add those counts. Partial evidence/reason stay in Audit; no accepted answer and no automatic larger request/retry. |
| Model changed after a session declaration | `capacity_declaration_route_mismatch`; model/endpoint/API identity cannot inherit the old declaration. |

For each prepared request the log records the full BudgetAssessment: selected
model, effective endpoint/API, capacity provenance, unknown runtime qualification,
framing, margin, input characters/UTF-8/serialized bytes, selected/dialogue counts,
output ceiling/effective allowance and omissions. Session capacity is DECLARED,
not verified; unknown fixture evidence remains UNKNOWN. Documented offline
capability evidence is also not real-provider qualification. Output reservation
includes reasoning where reported; no separate hidden reasoning budget is
invented. Real capacity, tokenizer efficiency and provider behavior remain
unverified. RDX-2/A3 exact-tokenizer work remains author-deferred.

These reproduce current mechanisms capable of causing the reported symptoms.
They do not reconstruct the author's unavailable historical private request.
**BUDGET-FOLLOWUP: synthetic causal diagnosis delivered; historical episode's
exact cause remains UNKNOWN.** No false effective-output claim was demonstrated.
The only budget product changes explain the existing Auto targets and distinguish
selection failure from read/model limits. A regression caught refresh overwriting
the initial tooltip; the fix updates its actual capability-refresh owner.

P0-REV-01 relevance was checked statically in `configure_storage`: after
`dialog.exec()`, cleanup still disconnects profile/project signals and deletes the
dialog without a destroyed-panel lifetime guard. **MINOR / OPEN / deferred for
the previous promotion** remains unchanged; no fresh reproduction, repair,
permission grant or publication disposition is claimed. A separately authorized
Qt/storage cleanup remains necessary if the author elects to repair it. P0-REV-02
stays with RDX-4; P0-REV-03, WB-QT-TEARDOWN-01, accepted performance/DPI limits and
UX-REC-REV-01 retain their historical dispositions. No scientific result producer
or C3 evidence is created.

Focal A3 command: canonical `run_tests.py --scope sandbox --paths`
`tests/gui/test_workbench_budget_diagnosis.py tests/gui/test_workbench_assistant_polish.py tests/gui/test_workbench_llm_budgeting.py tests/gui/test_workbench_llm_workflows.py`,
600-second timeout and the A1 private cache. Final log ending `205526.log`,
exit 0, QSettings unchanged. Earlier `205305.log`: 87 PASS / exit 0 before final
guidance. Initial `205200.log`: 11 PASS / 3 FAIL / exit 1, all probe-fixture/API
mistakes (Explain needs structured output; formatted Audit is text, not bare
JSON), corrected in tests only. `205413.log`: 29 PASS / 1 FAIL / exit 1, overwritten
tooltip corrected in the widget. Ruff `ux2a_a3_ruff_205454.log`: exit 0.

The first combined run `205744.log` stopped with 170 PASS / 1 FAIL / exit 1:
the new generic error status obscured the existing useful Authorization rejected
message. Sanitization now occurs where raw worker errors enter presentation;
existing human status messages remain. No provider call occurred in the rejected
authorization case. Accumulated-diff inspection additionally ensured the new
on-demand context Audit text is synchronously cleared alongside ordinary text
on invalidation, preserving the existing disposal boundary; a direct regression
covers both views.

The next complete candidate run, `205939.log`, completed **1,387 PASS / 1 FAIL /
exit 1**, 453.41 s pytest / 467.297 s child, one watchdog assessment PROGRESSING
with continuous output. Continue-with-justification used the existing 900-second
hard limit. The sole failure was an old persistence assertion requiring the raw
`history_record_limit` in ordinary status. Its replacement verifies readable
byte-limit feedback and the exact code retained for Audit, while retaining all
no-truncation/live-record/persistence assertions. The focused `true_quota`
selection passes in `pytest_sandbox_tests_gui_test_workbench_llm_persistence.py_210840.log`,
exit 0. That complete run predates the final context-view disposal regression;
it is supporting evidence, not final-byte qualification. The final run below
uses the closed executable pin.

One native launch used a pytest node selector as `--paths`, which the canonical
wrapper accepts only as a filesystem path; rejected before pytest, exit 1,
no test log or code change. The corrected file-path plus `-k` invocation passed.

## Final qualification scope and evidence

Executable pin: `notes/agent-runs/2026-10-30/ux2-a/validated-executable.json`,
522 GUI/core/tests/agent-tool files, created by `ux2a_closed_source_pin_210903.log`.
Earlier candidate pins are explicitly retained separately. The baseline Git
object manifest covers all 888 published entries; the final SHA256 inventory
covers 892 current source files. These are new prospective evidence, not a
fabricated replacement for the unavailable historical 839-file manifest.
The initial filesystem sweep is operational evidence only; the published Git
object map is the baseline authority. A temporary inventory helper is retained
as operational evidence and removed from the working tree before commit.

Combined final command (all paths below are literal arguments, no directory-wide
or sandbox-complete selection):

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths `
  tests/gui/test_workbench_assistant_polish.py tests/gui/test_assistant_matrix_rendering.py tests/gui/test_workbench_budget_diagnosis.py `
  tests/gui/test_workbench_sources_ux1.py tests/gui/test_workbench_source_context.py tests/gui/test_workbench_source_integration.py tests/gui/test_workbench_source_qualification.py `
  tests/gui/test_workbench_llm_execution.py tests/gui/test_workbench_llm_ux2.py tests/gui/test_workbench_llm_chat.py tests/gui/test_workbench_llm_continuity.py `
  tests/gui/test_workbench_llm_details_focus.py tests/gui/test_workbench_llm_secondary_views.py tests/gui/test_workbench_llm_memory.py tests/gui/test_workbench_llm_memory_ux.py `
  tests/gui/test_workbench_llm_budgeting.py tests/gui/test_workbench_llm_workflows.py tests/gui/test_workbench_llm_persistence.py `
  tests/test_llm_source_context.py tests/test_llm_source_integration.py tests/test_llm_context.py tests/test_llm_context_plan.py tests/test_llm_conversation.py `
  tests/test_llm_message_budget.py tests/test_llm_message_transport.py tests/test_llm_scientific_memory.py tests/test_llm_history.py tests/test_llm_cache.py `
  tests/test_llm_assistance.py tests/test_llm_workflows.py tests/test_llm_capabilities.py `
  --maxfail 0 --timeout 900 -- -o cache_dir=notes/agent-runs/2026-10-30/ux2-a/pytest-cache
```

Final-byte native Windows command uses the two file paths
`tests/gui/test_workbench_assistant_polish.py tests/gui/test_workbench_sources_ux1.py`,
`PYXCYBSIM_S3_QT_PLATFORM=windows`, timeout 300, private cache
`notes/agent-runs/2026-10-30/ux2-a/native-cache`, and
`-k "selected_sources_remove or review_send or memory_identity or missing_prerequisites or compact_review or display_pause or product_review or budget_guidance or native_capable_main_window"`.
Result: **16 PASS / 16 deliberately deselected / exit 0**, QSettings unchanged,
no skips/warnings, log ending `210646.log`. It covers Light/Dark, keyboard help,
focus, source removal, compact/exact review, explicit consent, success/failure,
memory provenance and synchronous disposal, render pause/resume and the real
main-window Sources route. Unmodified native captures are under the log's
reported private pytest directory. DPI/multimonitor/universal geometry and
screen-reader certification are not claimed; UX-REC-REV-01 remains open.

Ruff for all eleven changed Python files: **exit 0**,
`ux2a_closed_ruff_211002.log`, canonical monitored `python -m ruff check` with
the four changed widgets and seven changed test files, `--force-exclude`.
No global lint waiver or untouched-file cleanup is introduced.

| Requirement | Campaign disposition |
|---|---|
| UX2-ASSISTANT-POLISH-01 | SATISFIED within Assistant/Memory presentation: progressive disclosure, readable scientific distinctions, F1/tooltips and palette-preserving action hierarchy. Independent/author acceptance still pending. |
| UX-FOLLOWUP-1 | SATISFIED: compact selected Sources with direct deselection, established Preview/consent invalidation and retained consultation evidence. |
| UX-FOLLOWUP-2 | SATISFIED: authorized dispatch returns to Conversation with failure recovery and Audit accessible. Rejection or mere preparation grants no navigation-based consent. |
| UX-FOLLOWUP-3 / Review hierarchy | SATISFIED: integrated compact review uses the same prepared object, exact payload and required stage consent. No persistent option or second send path. |
| Missing prerequisites | SATISFIED for source read/recheck/review and memory/request operations touched here; existing disabled actions retain visible guidance and status. |
| Scientific matrices | SATISFIED with the explicitly bounded standalone bmatrix grammar above. General TeX/nested matrices/arrays/prefix equations remain unsupported safe fallbacks. |
| Faithful mathematical copy | PRESERVED; existing mechanism and regressions, no second copy transformation. |
| Manual resume/fallback | SATISFIED: keyboard-accessible local retry, unchanged original text and occupied-worker cancellation boundary. |
| BUDGET-FOLLOWUP | DIAGNOSED with representative synthetic cases; historical private episode remains UNKNOWN. No budget/quotas changed; exact tokenizer and real capacity remain deferred/unverified. |
| P0-REV-01 | STATIC RELEVANCE CHECK COMPLETE; historical MINOR/OPEN disposition preserved. Repair is outside UX2-A and needs separate authority. |
| Other historical findings | RETAINED; no claim of performance/DPI/Qt/RAG remediation or universal screen-size acceptance. |
| RDX-4 remainder / RDX-5 / UX3 / L7 | OUTSIDE SCOPE, no implementation or automatic continuation. |
| C3 / RDX3-RESULT-PROVENANCE-01 | OPEN / UNIMPLEMENTED / NOT WAIVED; no scientific producer or historical-run attestation. |

Exact editable source set against the published base: four widget files
`assistant_context.py`, `assistant_rendering.py`, `assistant_transcript.py`,
`llm_assist.py` under `gui/pyxcybsim_workbench/widgets/`; seven tests under
`tests/gui/` (`test_workbench_assistant_polish.py`, `test_assistant_matrix_rendering.py`,
`test_workbench_budget_diagnosis.py`, `test_workbench_llm_memory.py`,
`test_workbench_llm_secondary_views.py`, `test_workbench_llm_workflows.py`,
`test_workbench_llm_persistence.py`); this report and the additive roadmap §37.9.
The last four existing test files change presentation expectations only; safety,
scientific, exact-payload and persistence assertions remain. Shared services,
viewmodels, provider/security/cache code, scientific/declarative sources and all
generated artifacts remain unchanged.

Independent review protocol, once separately invoked: compare exact branch tip
against the published base, inspect the thirteen-file diff and final saved-file
logs/pins, then review direct Sources removal/revocation, compact-to-exact consent,
authorized navigation/failure recovery, scientific provenance/fidelity disclosure,
matrix resource bounds/copy/resume and the diagnostic budget traces. Report
actionable findings against exact lines; no publication, fixes, phase advancement
or new mandatory author smoke. Independent review and author acceptance remain
separate pending decisions.

## Final local closeout

Final combined regression: **1,388 PASS / exit 0**, 383.47 s pytest / 396.438 s
monitored child, no skips/warnings, QSettings UNCHANGED. Exact command above;
log `notes/agent-runs/2026-10-30/pytest_sandbox_tests_gui_test_workbench_assistant_polish.py_tests_gui_test_assistant_matrix_rendering.py_tests_210909.log`.
The 300-second watchdog assessment was PROGRESSING, continuous log output;
continue-with-justification under the existing 900-second hard bound. The source
pin is reverified in `ux2a_verified_source_pin_211644.log`, exit 0: all 522
executable hashes unchanged. No executable/test/tool bytes change after this
qualification. The final native result above is 16 PASS / exit 0; those widget
bytes match this same pin. The general sandbox suite and external runtime/provider
qualification were intentionally not selected; no runtime-dependent test is
reclassified or waived.

Additional saved-file checks, all exit 0: eleven-file Ruff
`ux2a_closed_ruff_211002.log`; active-checkout import provenance
`ux2a_final_provenance_205820.log`; lifecycle
`ux2a_lifecycle_211148.log`; final lifecycle/whitespace/protected-layer checks
are retained in the `ux2a_closed_*` monitored logs. The evidence manifest under
`notes/agent-runs/2026-10-30/ux2-a/evidence-manifest.json` names their exact paths
and hashes, the final test logs and native settings snapshots/captures.
All operational helpers/logs remain under ignored notes; no lasting tool is added.

Executor cumulative diff inspection compared all thirteen files against the
published base, including the newly staged diagnostic tests and final retention
expectation. The full diff is preserved in `ux2a_closed_diff_*.log`; this is an
implementation self-inspection, not the independent review. Scientific, shared
service/viewmodel, provider, safety, cache, declaration and generated layers have
no changed paths. The four existing test updates preserve the original protected
behavior while changing their presentation expectations.

Local increments:

1. A1 `2ad67ec4136fc70867b89e2fef948d6ab3938749` — source selection, ordinary
   presentation, help, authorized navigation and focal evidence.
2. A2 `f8bf987f4ff3e4f328dd6b4306d70124be88897b` — integrated review, bounded
   bmatrix and accessible renderer resumption, focal/native evidence.
3. A3 is the final local successor on `codex/l6-ux2-a-product-polish`: causal
   budget diagnosis, presentation stabilization and final campaign closure.
   Resolve exact HEAD with `git rev-parse codex/l6-ux2-a-product-polish`; the
   post-commit `git-closure.json` operational receipt and final delivery provide
   its actual SHA rather than a self-referential hash inside its own content.

The post-commit receipt verifies the sole branch chain from the published base,
unchanged local main/origin/main, clean index/tree, and live remote main. No push,
promotion, new checkout/environment, real provider, credential, simulator or
external notebook is used. **L6-UX2 global author approval is not granted.**
One independent review remains pending; no extra author smoke is made a campaign
gate. **STOP after local UX2-A delivery.**

## Author acceptance and direct publication authority — 2026-10-31

**UX2-A — PASS / COMPLETE / AUTHOR APPROVED.** The author expressly accepts
A1 `2ad67ec4136fc70867b89e2fef948d6ab3938749`, A2
`f8bf987f4ff3e4f328dd6b4306d70124be88897b` and A3
`6ad4275b771fbe9b3f2dc9fbf218061cee820cc7`. The author reports independent
**UX2-A REVIEW PASS**, no BLOCKER and no new MINOR. No separate review artifact
was supplied with this decision; the verdict is attributed to the author's
explicit acceptance, not inferred from tests or presented as a fresh review.
Earlier checkpoints and intermediate failures remain unchanged.

Accepted evidence is reused: **1,388 PASS / exit 0**, Windows native **16 PASS /
exit 0**, QSettings unchanged; Ruff, import provenance, lifecycle, executable
integrity and diff checks PASS. This successor changes only this report and
roadmap §37.10. Production and tests remain byte-identical to reviewed A3.
Classification: documentation/publication maintenance; affected layer is
acceptance governance only. No scientific, security, consent or cache contract
changes, generated artifacts, new environment or suite replay.

Publication authority is a normal direct fast-forward push of the documentary
acceptance successor to the UX2-A branch and main, only if fetched origin/main
remains `7e6e450a53ff6a52753f78c8e0ebeb9d707b9cd0`. Administrative PR bypass is
authorized; force push, history replacement and protection changes are not.
Fetch immediately before push; a changed base stops publication. Verify both
remote refs by subsequent fetch, then fast-forward local main and retain prior
branches/commits. Publication status and actual final SHA are established by the
post-push receipt and final delivery, not a self-referential hash in this commit.

Narrow checks: canonical monitored lifecycle, `git diff --check`, exact two-file
documentary scope, ancestry, active-checkout import provenance and clean Git
state after commit/promotion. Commands, exits and publication receipt remain
operational evidence under `notes/agent-runs/2026-10-31/ux2a-publication/` and
dated `ux2a_publication_*` monitored logs. Instructions, roadmap, this report
and documentation lifecycle were inspected. No book candidate is introduced.

Retain **P0-REV-01 MINOR / OPEN / DEFERRED**, unrepaired; **BUDGET-FOLLOWUP**
synthetic diagnosis delivered, private episode cause **UNKNOWN**; **L6-UX2 global
acceptance pending**; **C3 OPEN / UNIMPLEMENTED / NOT WAIVED**. No completion or
execution of UX2-B, RDX-4 remainder, RDX-5, UX3, L7 or LLM Code Readiness follows.
This author decision supersedes only prior pending UX2-A gates.
**STOP after verified publication and local fast-forward promotion.**
