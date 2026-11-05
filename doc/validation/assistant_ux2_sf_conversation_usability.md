# UX2-SF conversational usability and compaction recovery

## Baseline and author evidence

Local and live published `main` matched
`f71cd67e69fc703294ddb5aba77c8cd0a5176b18` on 2026-11-05. The single
registered worktree was clean and at that commit on the UX2-E branch. The
implementation uses `codex/l6-ux2-sf-conversation-usability` in the same
checkout and installed `om_env`. No concurrent agent was active in this task.

**AUTHOR UX2-E SMOKE — PASS WITH FOCAL FINDINGS**

The author used Question, `gpt-6-luna`, Fixed max 8,192, Light, Ask each time
and automatic compaction. The author reported about three eligible completed
exchanges. Manual compaction produced
`continuity_invalid_summary_size_or_format;characters=1015;limit=754`.
The author rejected the ratio-derived failure and the need to press Cancel
after the completed failure. The report also identifies poorly arranged
recovery actions, dense History storage settings and broad Reasoning help.
The original conversation and generated summary are unavailable for replay.

Classification is focal implementation with debugging and saved-file
validation. The authoritative code is in `core/llm` and the Workbench
Assistant service and widgets. Derived Audit, RAM summaries, logs and Qt
settings receipts are evidence. The campaign leaves scientific execution
layers and stored History schema outside the editable set.

## SF1 contract

The starting plan kept the two most recent eligible pairs and took a bounded
oldest whole-pair prefix. Light calculated the target as previous summary
characters plus 75% of the new framed text, bounded by the selected level and
the preparation's output-derived character clamp. For example, 1,006 framed
characters with no previous summary yield 754. The exact framed length of the
author's run is unknown. The same target constrained the prompt, lexical
feasibility and result validation. Nine sections and scientific checks applied
after that size gate.

Strict levels now express synthesis goals. The existing 6,000-character
maximum available in Light serves as the application cap for strict summaries
at all levels. RDX continues to admit input, serialization and the reserved
output against applicable provider and model limits. Deliberately reduced
fidelity keeps its existing hard target and separately bound approval.

A bounded local floor uses the required section structure, complete recognized
quantities and protected quotations. The feasibility check compares that
optimistic floor with the text being replaced and the RDX-framed history
representation, including a previous summary, speaker roles, safety framing
and applicable route serialization. It skips dispatch when the plan cannot
help. Candidate checks run after validity, quantities, pins and loss-decision
validation. A useful replacement shrinks historical message and summary
bodies and improves the comparable request representation without growing
any measured dimension. This conservative rule excludes apparent savings
from bookkeeping alone. Measured UTF-8 bytes, characters and estimated
model-context units are separate.

An accepted Summary represents **COMPACTED**. A typed **UNCHANGED** represents
no eligible history or no useful replacement. Invalid, incomplete, stale,
unauthorized or scientifically rejected output represents **FAILED**. Only an
accepted result changes coverage or lineage. The Workbench locally checks
the actual pending stage before installing an automatic replacement. A fitting
question can proceed through ordinary Send on a no-op. Unresolved capacity
pressure keeps the draft and requires a request adjustment.

## SF2 starting lifecycle and correction

The worker queues one terminal result and the UI polls it. The original
`poll_result()` captured its delivery callback, called `shutdown()` and
released `_job` and `execution_active` before running the callback. Starting
compaction had projected an active operation through the Context overview.
Failed validation returned through a path that updated the notice and
continuity controls but skipped the overview refresh. Cancel was always
enabled. The observation is consistent with a stale projection after worker
release. A deterministic native Qt test checks the distinction.

The correction separates completed-job detachment from cancellation and
refreshes the overview and controls after terminal delivery or transition.
Cancel remains available for pending work or approval and late delivery from
a cancelled job cannot take ownership again.

## SF3 recovery contract

The starting Workbench combined a continuity-specific message table with the
core D3 decision table. The fixed grid preserved empty cells when actions
were hidden. One cause table supplies the primary explanation and ordered
actions. The Workbench shows one recommended action and groups the remaining
choices in More options. Audit retains technical details. A hard scientific
size refusal offers no identical strict retry. Incomplete output directs the
user to the model and response-length controls. Mandatory-document exhaustion
leads to document options. The normal no-op has no error panel. A separate
pending-question notice gives request options when capacity is still binding.

## SF4 context and Settings contract

The starting header used capacity unknown for both a missing preparation
and a prepared request on an unverified route. Accepted compaction counted
generation-input framing in the byte comparison. History administration
was interleaved with ordinary Assistant settings. The new presentation
distinguishes those budget states, measures the replaced text bodies, and
puts the existing storage controls in a collapsed section. Opening and
expanding it retain the same read-only policy projection. Measurement,
permission changes and administration remain explicit actions.

## SF5 Reasoning contract

The starting Reasoning help opened Request details and reused its context
inventory. Capability resolution already requires the exact runtime
identifier `openai` for the reviewed OpenAI Responses route. The new
help explains effort and Response maximum, then presents the effective
route reason and the available action. Settings retains the technical
diagnostic. Capability resolution and provider adapters are read-only
inputs to this increment.

## Preservation and evidence scope

- The original completed messages, recent-pair protection, exact coverage,
  and bounded summary lineage remain authoritative. The plan and summary
  field shapes remain compatible. Existing valid RAM summaries fit the
  shared strict ceiling. History continues to reopen from original records.
  The updated prompt and exact preparation retain their own identities.
- Strict generation still requires the nine sections, complete recognized
  quantities, protected original quotations, and finished, identity-bound
  output. The instruction retains assumptions, corrections, attribution,
  verification status, uncertainties and contradictions. Lexical checks
  provide bounded evidence. Semantic fidelity of actual provider output
  requires separate scientific review.
- Each provider operation still requires the existing exact authorization.
  Strict session grants retain RAM ownership and USER/PROJECT revision
  checks. Reduced-fidelity loss acceptance retains its hard target, pins,
  inherited lineage and independent remote approval. The local check of a
  pending automatic stage grants no authority to send it.
- Attachments, explicit History, Sources, RAG and Scientific Memory retain
  their own selection and provenance rules. The compaction payload contains
  only eligible historical exchanges, the prior summary and protected
  quotations. The actual pending stage is locally checked with its selected
  inputs and the existing RDX admission rules.
- Marginal history measurements compare fixed request representations.
  An actual ordinary request still has its own admission limits. RDX model
  budget units are estimates. Historical-text byte counts exclude generation
  framing and have no direct token interpretation.

## Files and local provenance

Governance and baseline evidence inspected include `AGENTS.md`,
`.github/copilot-instructions.md`, `doc/guia_operativa_agentes_pyxcybsim.md`,
`doc/documentation_lifecycle.md`, the LLM roadmap, and the UX2-R-F, D1–D4
and UX2-E validation and acceptance records. The runtime investigation read
the changed production files and read-only seams in
`core/llm/{assistance,compaction,compaction_consent,contracts,messages,prompts,state}.py`,
`core/llm/providers/base.py`, and Workbench
`widgets/{assistant_dock,assistant_history,assistant_sessions,llm_execution_worker}.py`.
The test files listed in the command receipts and the corresponding wrapper
implementations were inspected.

Production files changed are `core/llm/{context,continuity,recovery}.py`,
Workbench `services/{llm_assist_service,llm_profile_service}.py` and
`widgets/{assistant_continuity,assistant_guidance,assistant_recovery,llm_assist}.py`.
Focused core and Qt test changes are in the continuity, reduced continuity,
context recovery, document workflow, Workbench budgeting, secondary views,
Settings and smoke modules.
The LLM roadmap and this report carry the durable campaign record.

| Increment | Local commit |
|---|---|
| SF1 useful compaction | `7a5c1bb` |
| SF2 terminal worker lifecycle | `86af051` |
| SF3 recovery actions | `060c3e3` |
| SF4 context and storage presentation | `c11e1f0` |
| SF5 contextual Reasoning help and integrated validation | Commit carrying this closeout |

## Validation receipts

Commands ran from the repository root in native Windows `om_env` with managed
escalation for Conda and Git metadata access. Logs and QSettings snapshots
are under `notes/agent-runs/2026-11-05/`. Test counts across rows overlap.
The GUI commands set `PYXCYBSIM_S3_QT_PLATFORM=windows` and
`QT_QPA_PLATFORM=windows`. The wrappers select `sandbox and not slow`.

```powershell
# Integrated core
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_context_continuity.py tests/test_llm_reduced_continuity.py tests/test_llm_message_budget.py tests/test_llm_capabilities.py tests/test_llm_history.py tests/test_llm_profile_preferences.py tests/test_llm_document_context.py --timeout 210 --maxfail 4 -- -p no:cacheprovider

# Native continuity, recovery, document, budgeting and session integration
$env:PYXCYBSIM_S3_QT_PLATFORM='windows'
$env:QT_QPA_PLATFORM='windows'
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_context_continuity.py tests/gui/test_workbench_continuity_smoke_recovery.py tests/gui/test_assistant_context_recovery.py tests/gui/test_assistant_document_workflow.py tests/gui/test_workbench_llm_budgeting.py tests/gui/test_workbench_llm_sessions.py --timeout 240 --maxfail 4 -- -p no:cacheprovider

# Shared execution and History controls
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_ux2_s2.py tests/gui/test_workbench_llm_execution.py tests/gui/test_workbench_llm_secondary_views.py tests/gui/test_workbench_llm_persistence.py --timeout 210 --maxfail 4 -- -p no:cacheprovider

# First combined native matrix, before separating the storage-dialog stress cases
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_context_continuity.py tests/gui/test_workbench_continuity_smoke_recovery.py tests/gui/test_assistant_context_recovery.py tests/gui/test_assistant_document_workflow.py tests/gui/test_workbench_llm_budgeting.py tests/gui/test_workbench_llm_sessions.py tests/gui/test_workbench_ux2_s2.py tests/gui/test_workbench_llm_execution.py tests/gui/test_workbench_llm_secondary_views.py tests/gui/test_workbench_llm_persistence.py --timeout 285 --maxfail 4 -- -p no:cacheprovider

# Final functional matrix and separate bounded storage-dialog stress run
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_context_continuity.py tests/gui/test_workbench_continuity_smoke_recovery.py tests/gui/test_assistant_context_recovery.py tests/gui/test_assistant_document_workflow.py tests/gui/test_workbench_llm_budgeting.py tests/gui/test_workbench_llm_sessions.py tests/gui/test_workbench_ux2_s2.py tests/gui/test_workbench_llm_execution.py tests/gui/test_workbench_llm_secondary_views.py tests/gui/test_workbench_llm_persistence.py --timeout 240 --maxfail 4 -- -k 'not storage_configuration_native_layout_keyboard_and_residency' -p no:cacheprovider
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_ux2_s2.py tests/gui/test_workbench_llm_secondary_views.py --timeout 170 -- -k 'history_recommendations_and_measurement or storage_configuration_native_layout_keyboard_and_residency' -p no:cacheprovider

# Run once for each QT_SCALE_FACTOR in 0.8 and 1.2
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_context_continuity.py tests/gui/test_workbench_llm_budgeting.py --timeout 110 -- -k 'native_settings_collapse or native_continuity_controls or reasoning_help_explains' -p no:cacheprovider

# Changed-file Ruff, environment, import origins and documentation lifecycle
$sfBase='f71cd67e69fc703294ddb5aba77c8cd0a5176b18'
$sfFiles=@(git diff --name-only $sfBase -- '*.py')
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux2_sf_ruff --hard-timeout 90 -- python tools/agent/check_changed_ruff.py --base $sfBase @sfFiles
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux2_sf_env --hard-timeout 100 -- python tools/agent/env_check.py --require llm
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux2_sf_imports --hard-timeout 60 -- python -c 'import core.llm.continuity as continuity, gui.pyxcybsim_workbench.widgets.llm_assist as assistant, PySide6; print(continuity.__file__, assistant.__file__, PySide6.__version__, sep=chr(10))'
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux2_sf_lifecycle --hard-timeout 100 -- python tools/agent/check_notes_lifecycle.py

# Closeout Git checks
git diff --check $sfBase HEAD
git merge-base --is-ancestor $sfBase HEAD
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux2_sf_git_fsck --hard-timeout 180 -- git fsck --full --no-dangling
git status --short --branch
git worktree list --porcelain
git ls-remote origin refs/heads/main refs/heads/codex/l6-ux2-sf-conversation-usability
```

| Gate | Exit and result | Log filename |
|---|---|---|
| Integrated core | 0, 463 passed | `pytest_sandbox_tests_test_llm_context_continuity.py_tests_test_llm_reduced_continuity.py_tests_test_llm_messag_191951.log` |
| Final native functional matrix | 0, 320 passed | `pytest_sandbox_tests_gui_test_workbench_context_continuity.py_tests_gui_test_workbench_continuity_smoke_recove_193154.log` |
| Native storage measurement and isolated stress | 0, 3 passed | `pytest_sandbox_tests_gui_test_workbench_ux2_s2.py_tests_gui_test_workbench_llm_secondary_views.py_193541.log` |
| Native DPR 1.0 | 0, 9 passed | `pytest_sandbox_tests_gui_test_workbench_context_continuity.py_tests_gui_test_workbench_llm_budgeting.py_193553.log` |
| Native DPR 1.5 | 0, 9 passed | `pytest_sandbox_tests_gui_test_workbench_context_continuity.py_tests_gui_test_workbench_llm_budgeting.py_193606.log` |
| Changed-file Ruff | 0, zero new diagnostics | `ux2_sf_ruff_193152.log` |
| Environment and LLM SDK imports | 0, required failures zero | `ux2_sf_env_191603.log` |
| Import origins | 0, current checkout and PySide6 6.11.2 | `ux2_sf_imports_191604.log` |
| Documentation lifecycle | 0, policy satisfied | `ux2_sf_lifecycle_193333.log` |

The synthetic 1,015-character candidate at the Light 754-character objective
produced UNCHANGED after valid output and scientific checks. A comparable
1,015-character candidate with more older source text was useful and accepted
under each level. Tiny histories were declined locally. A smaller summary
body that expanded JSON serialization kept its previous summary. The native
manual scenario used the reported model name and request settings with a fake
remote provider. The unresolved-pressure case preserved the pending draft
and produced no second automatic compaction call on the same inputs.

The native tests exercised light and dark themes and docked and floating
panels. The measured narrow viewports were 455–464 logical pixels and the
wide viewport was 804 logical pixels. The dark-mode capture exposed a
Settings checkbox contrast issue. The corrected controls follow the existing
editor palette and the DPI tests assert contrast. The Qt guard reported
unchanged QSettings across the passing runs. The storage fixture also checks
that passive inspection leaves both owners' persisted state intact.

The native SF2 reproduction failed the stale-label assertion with the worker
already released and `execution_active` false. The corrected SF2 matrix passed
68 cases. The final evidence uses deterministic fakes and local Qt only.
Real-provider behavior, scientific semantic fidelity of provider-generated
text and author/global acceptance remain pending.

### Development evidence

| Log suffix | Exit | Disposition |
|---|---|---|
| `184721.log`, `184903.log` | 1, 1 | The old pin-restoration fixture had no useful text savings. The updated density fixture also overflowed the original-input guard after spacing changes. The fixtures now exercise restoration with real savings and keep the dense input within the guard. |
| `185048.log` | 0, 270 passed | First integrated SF1 continuity, loss and consent run. |
| `185408.log`, `185625.log` | 1, 0 | Pre-SF2 stale-label reproduction, followed by the 68-case lifecycle and consent run. |
| `190103.log`, `190248.log` | 1, 0 | The recovery test expected an immediate retry after incomplete output. The focused rerun asserts the response/model settings action. |
| `190631.log`, `190808.log`, `190821.log` | 0, 0, 1 | The DPR 1.5 wide dock was constrained by the fixture's desktop and other panels. The final matrix uses the Workbench's existing panel controls to obtain the wide viewport. |
| `190950.log`, `191003.log` | 0, 0 | Eight layout cases at each measured DPR, before the final dark palette check and Reasoning addition. |
| `191417.log`, `191420.log`, `191805.log` | 1, 1, 1 | Corrected stale context-caption assertions and the test fixture's Fixed max enum and profile setup. The first Ruff gate at `ux2_sf_ruff_191420.log` identified an unused test import and a missing explicit zip strictness check. |
| `191806.log` | 0, 164 passed | Native continuity and recovery integration before the final tooltip and palette refinements. |
| `192013.log`, `192140.log` | 1, 1 | Preserved the short route diagnostic in the Reasoning tooltip. Updated the dialog assertion to inspect the focused help rather than the request inventory. |
| `192340.log` | 1 | Older secondary-view assertions expected explicit profile/privacy writes to preserve the UX2-E USER policy revision. Static comparison with the published StateStore and tests identified stale assertions. The updated tests check the revision increment and compare the rest of the owner state exactly. |
| `192634.log` | 124 | The combined run reached its timeout during the native storage-dialog stress sequence. It also exposed one more stale revision assertion after an explicit profile change in the simulated concurrent-review case. The focused correction updates that expectation. The stress sequence runs separately with its own timeout. |

## Independent-review handoff

Review the local feature branch against `f71cd67e69fc703294ddb5aba77c8cd0a5176b18`.
Use saved files, fake providers and the native Qt commands in the receipts.
Review priorities follow.

1. Recompute the strict feasibility lower bound and compare the reference
   request measurements. Check a candidate above its soft target that saves
   context, a larger-than-original candidate, and a smaller text body whose
   JSON framing increases resource use.
2. Trace the nine-section, complete-quantity, pin and loss checks before
   benefit classification. Recheck original coverage, inherited fidelity,
   prior summary integrity, attribution and verification-status safeguards.
3. Verify COMPACTED, UNCHANGED and FAILED Audit classifications. Follow the
   same pending question through optional no-op, unresolved pressure, bounded
   retry suppression and ordinary Send authorization.
4. Confirm worker identity release precedes delivery. Exercise preparation
   cancellation, in-flight cancellation, late delivery, refused approval,
   session switching, and a newly started unrelated operation.
5. Verify the exact remote authorization and durable policy-revision checks
   at dispatch and result application. Check that the loss decision remains
   separate and the ordinary Send flow retains its own explicit approval.
6. Review the recommended action and secondary options at each failure cause,
   then inspect Settings and Reasoning at the recorded widths, themes and
   DPRs. Confirm that passive inspection preserves stored policy and sends
   nothing. The exact runtime qualification belongs to UX3.
7. Check the diff against the campaign boundary. Independent review and
   author re-smoke of this successor remain pending.

**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**

## Author technical acceptance and publication authorization (2026-11-05)

**UX2-SF — AUTHOR TECHNICALLY APPROVED / PUBLICATION AUTHORIZED**

The independent verdict was **PASS WITH MINOR FINDINGS** after **2/4**
corrective cycles. The author completed the focal manual smoke with a
**PASS** and approved reviewed SHA `2dfab04d8bd5d37f7ce39a350b1a22b31b5a9aa0`.
This record closes the UX2-SF review and author smoke described in the
handoff above.

### Reviewed lineage

| SHA | Scope |
|---|---|
| `f71cd67e69fc703294ddb5aba77c8cd0a5176b18` | Published baseline |
| `8314d948924edaf28654c3badb6746949b4395cc` | Initial candidate after SF1–SF5 |
| `d2dc1f0c417fd422aef5c38ed81129b66538c645` | Cycle 1. Preserve explicit History and pending request admission during automatic compaction. Refresh Context after protected-quotation cancellation. |
| `2dfab04d8bd5d37f7ce39a350b1a22b31b5a9aa0` | Cycle 2. Retain the generation preflight facts for initial RAG recovery while preserving separate embedding authorization. |
| This acceptance commit | Additive roadmap and validation documentation |

### Accepted behavior and evidence

- Light, Normal and Strong guide synthesis through different retention goals.
  The former ratio-derived target serves as guidance. Application limits
  and provider admission remain binding.
- COMPACTED, UNCHANGED and FAILED distinguish an accepted useful replacement,
  a valid no-op, and a failure. A nonbeneficial compaction preserves the
  original conversation and previous valid summary. RDX compares consistent
  representations with framing, serialization, route limits and output
  reservations accounted for.
- Terminal outcomes release the worker and restore applicable controls
  without an additional Cancel action. Recovery, Context status, Settings
  and Reasoning help explain the current state and available actions.
- Scientific fidelity safeguards retain recognized quantities, mandatory
  pins, lineage, attribution and uncertainty. Existing USER and PROJECT
  policy revisions, exact authorization, independent Send consent and
  the separate reduced-fidelity decision retain their contracts.

The independent review of the approved SHA recorded 38 core cases, 20
adversarial cases, 55 native Windows Qt cases, nine layout cases at measured
DPR 1.5 and three isolated History storage cases. All exited 0 and the
QSettings guards matched. Counts can overlap. The exact commands and raw
logs are indexed by `ux2_sf_independent_execution_receipts.txt` in the
local dated agent-run evidence directory. Deterministic fake-provider
validation and the author usability smoke do not establish general
real-provider scientific qualification.

### Accepted P3 follow-ups

- **UX2-SF-P3-01 — Conservative feasibility floor.** A valid 290-character
  summary can be classified UNCHANGED against a 291-byte original because
  the current feasibility estimate uses a 297-character minimum.
- **UX2-SF-P3-02 — Bundled F1 Light recommendation.** The bundled keyboard
  help can still suggest Light when Light is already selected. The live
  recovery panel is cause-specific.

Both findings are deferred and nonblocking for this publication.

### Publication scope

The author authorized one atomic, non-forced publication of this
documentation-only successor to `refs/heads/main` and
`refs/heads/codex/l6-ux2-sf-conversation-usability`. The expected published
baseline is `f71cd67e69fc703294ddb5aba77c8cd0a5176b18`. Global L6-UX2
acceptance and general real-provider scientific qualification remain
pending. The historical Qt offscreen issue remains open.

**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**
