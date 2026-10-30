# UX2-A — Integrated Assistant product polish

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

Validation in progress; final commands, evidence and dispositions follow at
campaign closure. Raw operational logs and inventories are retained under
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
