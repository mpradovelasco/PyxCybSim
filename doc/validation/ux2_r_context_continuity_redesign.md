# UX2-R conversational context continuity redesign

Campaign: 2026-11-03. Implementation and local commits authorized; publication
not authorized. Base/main verified: `5d24bad6702d5e117bb9988d2423286762f9696b`.
Branch: `codex/l6-ux2-r-context-continuity`. Initial tree/index clean.
**UX2-R — IMPLEMENTED / VALIDATED / INDEPENDENT SECURITY REVIEW PENDING.**
R1–R5 closed locally. One independent static technical/security review performed;
final remediated-candidate security acceptance and author scientific smoke pending.

Classification: implementation. Source of truth: saved core LLM contracts,
services, Workbench presentation and tests. No generated source is edited.
Derived evidence lives under `notes/agent-runs/2026-11-03/`. Scientific models,
units, time/solver/ZOH/state-jump semantics, datasets, exports and metrics are
unchanged. No scientific execution, new file acquisition, dependencies or
commercial providers are part of this campaign.

## Direction and increments

The author's UX2-D smoke rejects its ordinary compaction interaction. Its
historical implementation, tests and acceptance records remain intact. UX2-R
replaces that ordinary interaction with one shared manual/automatic process.
Legacy schema-1 manual and schema-2 generated records remain independent,
reviewed explicit selections; they are never silently promoted to continuity.

R1: accumulated semantic summary, exact original pair coverage, bounded lineage,
append-safe freshness and ordinary-context integration.
R2: RDX-2 budget assessment, manual/automatic trigger, bounded recovery and
pending-question continuity.
R3: RAM session/project/profile/destination/purpose consent, revocation and shared
immutable execution/cancellation checkpoints.
R4: Context status / Automatic compaction / Compact now, Settings levels and an
optional summary inspector; legacy operations relegated to Advanced.
R5: combined regressions, native Windows evidence, lifecycle/source seal/Git
integrity, documentation and one independent technical/security review.

## R1 contract

One operational summary belongs to one conversation. It covers exact eligible
adjacent completed user/assistant pairs; full recent exchanges keep chronological
order. Its semantic text is supplied automatically and covered originals are
excluded from automatic context. Conversation/History retain all originals.
Each covered turn binds ordinal, role, request/turn identity and full turn hash.
Append and unrelated uncovered edits preserve coverage; covered changes/deletion
invalidate reuse. Technical evidence is separate from normal semantic text.

Each generation merges the previous semantic summary with a bounded chunk of
whole old pairs, leaving the actual two most recent pairs. No generation nests
JSON/provenance. The last eight lineage entries are retained; older entries are
folded into a cumulative digest/count, with full current coverage retained.
Only the current generation's full result/evidence is retained by the summary.
Originals remain inspectable. Recompression explicitly preserves prior specifics;
structural and lexical safeguards do not prove model semantic fidelity.

Light: at most 6,000 summary characters, explanatory detail/alternatives/rationale,
target at most 75% of selected semantic input. Normal (default): at most 4,000,
material specifics/concise rationale, target 60%. Strong: at most 2,500, material
specifics/uncertainty/pending work, target 45%. Short input has a 500-character
structural floor; targets remain within existing application quotas. All retain
parameters/units, hypotheses, decisions and conflicting claims with attribution.

Nine explicit sections distinguish goals, user facts, decisions, assumptions,
parameters/units, files/sources, reported results/verification, pending questions
and uncertainty/contradictions. Complete result/request/Preview matching, size,
section structure, minimum substance and exact detected scientific quantities
are checked before replacement. This is fake-first contract evidence, never
real-model scientific qualification. Failure preserves the previous state.

Summary/consent are RAM-only; no History schema/storage extension. History stays
default-off. When enabled, only original turns persist under existing permissions,
quotas/retention/deletion. Restart/Open restores originals without summary or
automatic-compaction consent; the user can regenerate with Compact now. No
cross-restart summary continuity is claimed.

## Evidence ledger

Canonical command prefix: `conda run --no-capture-output -n om_env python`.
Native sandbox denied branch-ref writing and Conda execution (exit 1); managed
escalation succeeded unchanged. Environment wrapper exit 0, required failures 0;
interpreter `Working/Python/om_env/python.exe`, current-checkout core provenance
exit 0. No environment failure was converted into project code changes.

R1 initial focused suite exit 1, `pytest_sandbox_tests_test_llm_context_continuity.py_tests_test_llm_compaction.py_tests_test_llm_supervised_com_135400.log`:
new Coverage fingerprint passed HistoryTurn directly to the typed contract hash.
Implementation serialization defect, corrected with explicit dataclass projection.
Pytest cache had existing ACL symptoms; subsequent runs use a dated local cache.
The 135514 retry (exit 1) exposed geometric target shrinkage on small incremental
appends. Corrected to retain the prior summary's allocation and apply the level's
ratio to new semantic input; explicit smaller targets request recompression.
One wrapper invocation used unsupported `--pytest-args` (argument error, no tests);
correct invocation passes extra pytest arguments after `--`.
R1 focal command: `tools/agent/run_tests.py --scope sandbox --paths
tests/test_llm_context_continuity.py tests/test_llm_compaction.py
tests/test_llm_supervised_compaction.py --timeout 180 --maxfail 1 -- -o
cache_dir=notes/agent-runs/2026-11-03/ux2r-cache`: **36 PASS**, exit 0,
`pytest_sandbox_tests_test_llm_context_continuity.py_tests_test_llm_compaction.py_tests_test_llm_supervised_com_135547.log`.
QSettings guard unchanged. R1 complete; continue R2.

## R2 / R3 execution contract

RDX-2's immutable all-route assessment owns input, serialized/wire bodies,
framing, engineering margin and reserved output. Recovery triggers on admitted
old-pair omissions or remaining operational headroom below 10% (at least 1,024
budget units); the application also triggers at 90% of its input/serialized cap.
The trigger does not replace capacity with a message/character threshold.
Unknown/declared-only capacity displays **Model capacity unknown**, application
usage and reserved output, with no free-model-window percentage. Verified
capacity requires applicable supported route evidence for every destination.

One recovery campaign permits at most four distinct generation frontiers before
the original question resumes or a visible error preserves it. Failed snapshots
do not automatically retry; Compact now is an explicit retry. Preparation and
detection run at request preparation/Send boundaries, outside paint/resize/type
callbacks. No provider is queried when opening Assistant. Manual and automatic
paths use the same Plan, prepare_continuity, execute_continuity, structural
admission and Summary state. Ordinary-message consent remains separate.

CompactionConsent is typed, ephemeral and held by a lock-protected owner with a
unique active-session identity. It binds conversation/project, effective profile,
all endpoints/flavors/fallbacks and authorization epoch to one fixed purpose and
content scope. Only original eligible pairs plus the previous summary may enter.
No attachment/Source/Memory/RAG/custom prompt/target channel is admitted. A grant
creates a fresh exact typed ExecutionAuthorization per immutable preparation;
it never bypasses shared policies, resource bounds or L1 freshness/cancellation.
Remote revocation is rechecked at shared execution checkpoints. Profile/model,
project, route/fallback or effective stored policy changes expire the grant.
The effective profile hash excludes only the per-payload execution-settings
binding; that binding is independently checked by each exact preparation. This
avoids reconsenting merely because a subsequent summary has different input.
Local routes use current operation permissions without remote consent.

R2 core budget/plan regression command: `tools/agent/run_tests.py --scope sandbox
--paths tests/test_llm_context_continuity.py tests/test_llm_message_budget.py
tests/test_llm_context_plan.py --timeout 180 --maxfail 1 -- -o
cache_dir=notes/agent-runs/2026-11-03/ux2r-cache`: **211 PASS**, exit 0,
`pytest_sandbox_tests_test_llm_context_continuity.py_tests_test_llm_message_budget.py_tests_test_llm_context_pl_135749.log`.

R2/R3 integrated preliminary command: `tools/agent/run_tests.py --scope sandbox
--paths tests/test_llm_context_continuity.py tests/gui/test_workbench_context_continuity.py
tests/gui/test_workbench_llm_sessions.py --timeout 180 --maxfail 1 -- -o
cache_dir=notes/agent-runs/2026-11-03/ux2r-cache`: **33 PASS**, exit 0,
`pytest_sandbox_tests_test_llm_context_continuity.py_tests_gui_test_workbench_context_continuity.py_tests_gui_t_140809.log`.
R2/R3 core complete; product wiring/native validation continues R4/R5.

Retained integration failures: `140426`, isolated `140526`/`140607`/`140643`
(exit 1) identified consent's accidental dependence on the payload-dependent
execution-settings hash; scope fixed without weakening exact authorization.
`140735` exit 1: automatic-trigger fixture patched a different Workbench adapter
and matched an obsolete prompt string; fixture now observes the actual widget
adapter and fixed purpose. Ruff `ux2r_ruff_140908.log` exit 1: import ordering and
one unused test import; focused ordering correction exit 0 in
`ux2r_import_order_140947.log`. No scientific/runtime or environment repair.

## R4 product integration and preliminary R5 evidence

Conversation now has Context status, Automatic compaction and Compact now in a
compact header toolbar. The second status line shows unknown model capacity,
estimated application use, or verified-window use/remaining units as applicable.
Full estimates include reserved output/framing/margin and remain inspectable.
The existing header surface is reused; no extra occupancy panel displaces the
transcript. Settings owns Light/Normal/Strong. Context status opens the optional
semantic summary inspector with edit/discard; technical records stay in Audit.
Ordinary compaction never asks for individual ranges, hashes or acceptance.
Advanced History retains the legacy explicit workflows. Originals remain in
the transcript. Session snapshots isolate summary, consent, recovery and level
among the existing eight sessions / 32 MiB residence policy.

Compaction output is a distinct bounded operation: ceiling `min(4096, level
target characters)` total output tokens, subject to the shared all-route limits,
deadline/retry policy and existing 100,000 product ceiling. This does not change
ordinary-message output defaults or any safety/storage quota. Failure never
automatically retries a bad summary or dispatches the pending ordinary question.
Recent exchanges have an execution-time admission guard: a summary cannot
displace the newest two eligible uncovered pairs. Automatic recovery may request
a smaller summary; otherwise the request remains blocked with originals intact.

Preliminary evidence, all canonical wrapper / om_env, exit 0 unless listed:

| Scope | Result | Log basename (under dated agent runs) |
|---|---|---|
| Continuity + legacy compaction compatibility | 41 PASS | `pytest_sandbox_tests_test_llm_context_continuity.py_tests_gui_test_workbench_context_continuity.py_tests_gui_t_141742.log` |
| 30 core LLM modules, including RDX-1/2, Sources, Memory, History and profiles | 1,437 PASS | `pytest_sandbox_tests_test_llm_assistance.py_tests_test_llm_cache.py_tests_test_llm_capabilities.py_tests_test__142020.log` |
| Six product UX2-S1/S2/D modules | 84 PASS | `pytest_sandbox_tests_gui_test_workbench_context_continuity.py_tests_gui_test_workbench_supervised_compaction.p_142143.log` |
| Continuity + six execution/budget/chat/profile/UX2 modules | exit 0; summary retained in log | `pytest_sandbox_tests_test_llm_context_continuity.py_tests_gui_test_workbench_llm_execution.py_tests_gui_test_w_142333.log` |
| Native Windows first matrix | 8 PASS; DPR 1.25 | `pytest_sandbox_tests_gui_test_workbench_context_continuity.py_141211.log` |
| Native corrected contrast/counter matrix | 8 PASS; DPR 1.875 | `pytest_sandbox_tests_gui_test_workbench_context_continuity.py_141856.log` |
| Original Memory/attachment geometry assertions, isolated | 7 PASS | `pytest_sandbox_tests_gui_test_workbench_llm_memory.py_tests_gui_test_workbench_llm_attachment_recovery.py_143411.log` |
| Final header, continuity, Memory and attachment modules | 72 PASS | `pytest_sandbox_tests_gui_test_workbench_context_continuity.py_tests_gui_test_workbench_llm_memory.py_tests_gui_143531.log` |

Counts overlap; they are not summed. Final native evidence and remaining combined
modules follow below at R5. No single-process global Qt or all-DPI claim is made.
Raw native captures are unmodified; Dark/floating images at DPR 1.25 and 1.875
were visually inspected. Later header layout replaces those preliminary captures.

Retained failures: `141420` exit 1 was a History fixture missing the existing
explicit schema-3 migration. `141554` exit 1 used a capacity fixture that omitted
Conversation framing; corrected to measure actual recent-pair composition.
`142409`, isolated `142628`, `142804`, `142939`, diagnostic `143003`, `143330`
and Sources/attachments batch `142513` exit 1 exposed real header/transcript
geometry regression: extra rows could grow the floating window during an existing
error notice, leaving a different viewport after Memory closed; an attachment
case also fell below its 195-pixel viewport requirement. Reusing the header and
compacting feature-local margins/spacing fixes both. Original assertions and
thresholds remain intact; temporary dimension probes were removed. `143411`
and `143531` pass. Sources batch `142513` stopped after 171 PASS and one failure;
it is not a passed combined batch. Ruff `142421` exit 1 was one new test import
ordering issue; corrected by scoped Ruff (`143526`, exit 0).

## Independent closeout review and remediation

Exactly one independent technical/security review was performed, statically and
read-only against `13ad2a3`. It identified six actionable findings:

| Finding | Correction and focused evidence |
|---|---|
| P1: compaction breaks final RAG continuation | An explicit typed Summary update is admitted only at QUERY_EMBEDDING → SEND, with every other input unchanged, live originals/parent coverage checked, and a fresh generation Preview. Earlier evidence preparations remain immutable; no embedding is repeated. Core and actual Qt chain tests assert two embeddings, one summary and one ordinary answer to the original question. |
| P1: embedding budget can trigger conversation compaction | Detection accepts generation/SEND assessments only; embedding input has its independent budget. Large synthetic embedding assessments never trigger a summary. |
| P2: selected originals/output do not adapt to RDX | At most 16 local admission attempts halve a complete-pair prefix, then the output reservation to a 512-token engineering floor. They call the same shared RDX preparation, never a provider. No turn or previous summary is sliced. Targets shrink with the effective reservation; all product/provider ceilings remain authoritative. |
| P2: cancellation leaves “compacting” | Cancellation and permission rejection restore a terminal state without replacing summary/originals. Dialogs are single-instance, disposed on close and closed at conversation/scope transitions. |
| P2: deleting recent uncovered pairs hides current recents | Coverage intersecting the current newest two eligible pairs invalidates reuse. The user can discard/rebuild the summary; the execution guard also prevents displacement of remaining recent pairs. |
| P2: legacy compaction can duplicate active summary | Explicit legacy references are checked against active continuous coverage, independently of ordinary History-span checks. Overlap is rejected before generation. |

The reviewer found no concrete grant-extension route to attachments, Sources,
Scientific Memory or tools. Remediation also binds the canonical compaction
persona/instruction, fixed question, intent and project at grant issuance; each
execution retains its independent exact immutable preparation/freshness check.
An admitted near-limit request with all old pairs already represented is allowed
to continue when recent pairs fit, avoiding a no-eligible-work compaction loop.

The review's findings were corrected by the executor with synthetic regressions;
no second independent review was performed. Independent security acceptance of
the final remediated candidate remains **PENDING**, as required by the delivery
status. This is not a waiver or a claim of real-model semantic qualification.

Review-remediation focal matrix: **88 PASS**, exit 0,
`pytest_sandbox_tests_test_llm_context_continuity.py_tests_gui_test_workbench_context_continuity.py_tests_gui_t_145321.log`.
Canonical-purpose/continuity focal matrix: **45 PASS**, exit 0,
`pytest_sandbox_tests_test_llm_context_continuity.py_tests_gui_test_workbench_context_continuity.py_145747.log`.
Ruff remediation gate exit 0: `ux2r_review_ruff_150135.log`.

Retain v1 combined failures at `144028`: Memory/History batch stopped after 131
PASS because a legacy-compaction visibility test had not opened the newly
authorized Advanced option. The Sources/UX1 batch stopped after 203 PASS because
an older wheel test treated the Custom output maximum as a Settings scroller;
UX2-S2 already puts it in Conversation. Tests now exercise Advanced and the actual
Custom control location, preserving visibility, keyboard and wheel assertions.
No production workaround was added for these stale UI assumptions. The v1 core
and product batches passed **1,438** and **297** cases respectively; final source
has changed for review remediation, so the successor seal and matrix supersede
them. `144507` exit 1 was a new fixture comparing retrieval timestamps instead of
unchanged index/query/hits; `145043` exit 1 was a missing fixture directory. Both
are corrected test defects, retained without reclassifying their failed runs.

## Author scientific/product smoke protocol

1. Open Assistant without a provider operation. Confirm Context status and honest
   unknown-capacity/application estimates; History remains opt-in. Inspect Settings
   levels, then return to Conversation with keyboard navigation.
2. Use a long scientific conversation with explicit goals, user facts, decisions,
   assumptions, parameters/units, filenames, unverified Assistant results, a
   contradiction and pending questions. Inspect originals before/after Compact now.
3. Confirm one action compacts old complete pairs, keeps the most recent complete
   exchanges and inserts the accumulated semantic summary into the next request
   without duplicates. Review/edit/discard is optional; no hashes/JSON in Conversation.
4. Compare Light/Normal/Strong on equivalent synthetic and real scientific text.
   Judge useful specificity, preserved quantities/units, attribution, conflicting
   values, verification status and pending work. Fake providers do not establish
   the scientific fidelity or usefulness of the selected real model.
5. For remote routes, decline then explicitly enable the session permission.
   Inspect project/profile/all destinations/fallbacks, historical-content and token
   notice. Verify repeated eligible compactions do not ask for payload consent;
   ordinary sends still require their independent existing consent.
6. Revoke, change profile/model/project or fallback, and confirm the old grant is
   unusable. Cancel an active operation, switch conversations only after cancellation,
   and confirm no late result or summary is delivered to another session.
7. Exercise incomplete/timeout/failure with a controlled provider; the previous
   summary, original messages and pending question survive, with a readable error
   and technical Audit evidence. Repeating Send does not silently retry the same
   failed frontier; Compact now is the explicit retry.
8. Exercise a RAG request through its separately authorized index/query stages.
   If compaction is required before final generation, the original question and
   evidence continue without repeated embeddings or newly selected channels.
9. Switch among sessions, close/reopen, and restart with History enabled. Original
   saved turns reopen; summary/grant do not persist. Regenerate explicitly. Covered
   message mutation/deletion and recency changes are additionally covered by fixtures.
10. Check Light/Dark, docked/floating, Tab/Space/focus and the author's actual DPI.
    Recorded synthetic native evidence covers only the documented observed DPRs;
    broader monitor combinations and scientific usability require author smoke.

## Final R5 validation and source receipt

The final saved executable candidate is `6db7de12c978744882cf8f299e840e5469540efe`.
The final documentary successor records this receipt without embedding its own
unknown SHA. Local implementation commits: R1 `96f9afd`, R2/R3 `56467b3`, R4
`13ad2a3`, review remediation `6db7de1`. No push, merge, main promotion, dependency
installation or credential use was performed. Main/origin/main and live GitHub
main were verified at the expected base.

All four final batches use `conda run --no-capture-output -n om_env python
tools/agent/run_tests.py --scope sandbox --paths <batch paths> --timeout 240
--maxfail 1 -- -o cache_dir=notes/agent-runs/2026-11-03/ux2r-cache`. Each log's
COMMAND header contains the exact disjoint module list. No markers, timeout
thresholds or numerical/scientific assertions were weakened.

| Final batch | Modules | PASS / exit | Log basename |
|---|---:|---|---|
| A: all `tests/test_llm_*.py`, including contracts/client/RDX/transport/Sources/Memory/History/continuity | 30 | 1,442 / 0 | `pytest_sandbox_tests_test_llm_cache.py_tests_test_llm_assistance.py_tests_test_llm_conversation.py_tests_test__150427.log` |
| B: continuity, supervised compaction, UXR2, S1/S2/R1, execution/budget/chat/UX2/profile editor/focus | 12 | 300 / 0 | `pytest_sandbox_tests_gui_test_workbench_context_continuity.py_tests_gui_test_workbench_supervised_compaction.p_150426.log` |
| C: Memory/Memory UX, sessions, semantic History, compaction, continuity, persistence | 7 | 180 / 0 | `pytest_sandbox_tests_gui_test_workbench_llm_memory.py_tests_gui_test_workbench_llm_memory_ux.py_tests_gui_test_150426.log` |
| D: secondary views, source context/integration/UX/qualification, attachment recovery, UX1/R2 | 8 | 250 / 0 | `pytest_sandbox_tests_gui_test_workbench_llm_secondary_views.py_tests_gui_test_workbench_source_context.py_test_150426.log` |

**2,172 PASS across 57 disjoint modules; all exits 0.** These are focused
fake-first integration/regression batches, not all-sandbox or real-provider
qualification. All four QSettings/HKCU guards report UNCHANGED. Bounded fresh
processes do not establish that UX2-D's inherited aggregate Qt stall is fixed.

Final native Windows command uses the same canonical prefix/wrapper with
`--paths tests/gui/test_workbench_context_continuity.py --timeout 180 --maxfail 1`
and the same dated cache. `PYXCYBSIM_S3_QT_PLATFORM=windows`, first
`QT_SCALE_FACTOR=1`, then `1.5`: **13 PASS / exit 0 per run**, observed DPR **1.0**
and **1.5**, respectively. Logs:
`pytest_sandbox_tests_gui_test_workbench_context_continuity.py_150742.log` and
`pytest_sandbox_tests_gui_test_workbench_context_continuity.py_150906.log`.
Each includes Light/Dark × docked/floating, focus/Space, contrast, original
preservation, optional inspector and transcript geometry. Original captures
under `pytest-temp/pytest-er0jr1ha/` and `pytest-temp/pytest-whh6af_3/` remain
unmodified. Final Dark/floating DPR 1.0 and Light/docked DPR 1.5 were visually
inspected. Native cases overlap the matrix and are not added to its count.

Source seal: `notes/agent-runs/2026-11-03/ux2r/source-manifest-v2.json`, 442 files,
SHA256 `0a811f4fe114bbab8e2bbacdc37af0348ee72a298fe813d9b033650d65264b1a`.
Canonical `run_monitored.py --hard-timeout 120 -- python
tools/agent/source_manifest.py create|verify <manifest>` receipts:
`ux2r_source_v2_before_150420.log` and `ux2r_source_v2_after_150821.log`, exit 0,
**UNCHANGED**. Verify supplies the exact digest. v1 is retained as superseded
pre-remediation evidence; it was not overwritten or represented as final.

Other monitored gates, each hard timeout 120 seconds and exit 0:

- `python -m ruff check <17 changed Python paths>`:
  `ux2r_final_ruff_150823.log`; no source changes.
- `python tools/agent/env_check.py`: `ux2r_env_gate_144116.log`, required failures 0.
- Narrow interpreter/import-origin check: `ux2r_import_gate_144115.log`; core,
  continuity, consent and Workbench imports resolve inside this checkout and the
  existing `Working/Python/om_env` interpreter.
- `python tools/agent/check_notes_lifecycle.py`: `ux2r_lifecycle_143945.log`;
  documentary closure is checked again after the final report edit.
- `git fsck --no-reflogs`: `ux2r_git_integrity_144114.log`.
- `git diff --check`: exit 0 before each local commit and at closure.

Post-native/documentary closure checks also exit 0:
`ux2r_closeout_source_151707.log` verifies the same v2 seal UNCHANGED;
`ux2r_closeout_lifecycle_151707.log` validates the final report/roadmap lifecycle.

Inspected authorities: AGENTS.md, `.github/copilot-instructions.md`, operational
guide, documentation lifecycle, LLM roadmap, full UX2-D report and its retained
acceptance/evidence. Inspected interfaces include `core/llm/{compaction,context,
assistance,contracts,state,profiles,prompts,messages,client}.py`, provider/budget
contracts; Workbench service/viewmodel/coordinator, History, Sessions, Context,
guidance and worker; associated core/GUI tests and canonical validation tools.

Changed core: `core/llm/{continuity,compaction_consent,assistance,contracts}.py`.
Changed Workbench: `services/llm_assist_service.py`, `viewmodels/llm_assist.py`,
`widgets/{assistant_continuity,assistant_guidance,assistant_history,assistant_sessions,
llm_assist,llm_execution_worker}.py`, bundled `resources/help/assistant-workflows.md`.
Changed tests: new `tests/test_llm_context_continuity.py` and
`tests/gui/test_workbench_context_continuity.py`; adaptations in supervised
compaction, semantic History and UX1 wheel tests. Documents: this report and
additive roadmap §37.23. No generated source, scientific code, declarative
specification, notebook or existing UX2-D historical report changed.

Limits retained: unknown capacities remain unknown; UTF-8/framing/margin units
are estimates, not tokenizer or model-semantic proofs. Recompression can lose
semantic detail despite structural/quantity checks, so original turns remain
authoritative and author scientific smoke is required. Summary targets/chunks,
four-generation recovery bound and lineage checkpoint retention are explicit;
older generation receipts are folded into a digest/count, not retained as an
unbounded replay store. History restart does not restore summary or consent.
Real commercial/local models, Modelica/FMU/R/PKNCA and scientific execution were
not invoked. The inherited pip/platform finding from UX2-D remains environment
maintenance scope; no clean-Jupyter claim or dependency repair is made here.

## Scope boundaries and local stop

UX2-E general consent, UX2-M, UX3, L7 and Book Phase 10 remain out of scope.
No global L6-UX2 acceptance or publication.
**C3 / RDX3-RESULT-PROVENANCE-01: OPEN / UNIMPLEMENTED / NOT WAIVED.**
**STOP after this local campaign closeout.**

## Focal independent-review remediation — 2026-11-03

The independent UX2-R review of `c01dd9ca23b5191c1cd4919661081212e33122a3`
returned **PASS WITH MINOR FINDINGS**, with no demonstrated blocker. This
addendum preserves the preceding campaign evidence. Starting branch:
`codex/l6-ux2-r-context-continuity`; starting HEAD exactly the reviewed candidate.
Index/worktree were clean. Local main, origin/main and live GitHub main were
verified at `5d24bad6702d5e117bb9988d2423286762f9696b`. This is a local, focal
remediation, without publication or author acceptance.

Three findings and their fixes:

1. **P2 — dispatched compaction absent from Audit after cancellation.** The
   preparation/execution receipt depended on result delivery, which deliberately
   drops cancelled results. A metadata-only observer now runs immediately before
   the shared client's actual provider-adapter invocation, after its existing
   authorization, freshness, cancellation and parameter checks. No subsequent
   cancellation gate intervenes between notification and invocation. A queued Qt
   bridge delivers that evidence to the existing bounded session Audit independently
   of the cancellable result queue. It carries operation identity, route hash and
   locality only, without historical text, files, Sources, RAG or credentials.
   Authorization alone records no dispatch. Cancellation before adapter invocation
   produces no dispatch receipt. Dispatch records explicitly state that no result
   has yet been accepted and the final outcome is unknown; this is adapter
   invocation evidence, **not independent proof of network delivery**. Cancellation
   records result non-acceptance; a separate completion receipt records accepted/
   applied summaries only. Late cancelled results remain discarded. Receipts follow
   their conversation into its existing session snapshot, rather than the newly
   selected conversation. Existing Audit retention (60 cards), RAM lifetime and
   explicit conversation deletion remain unchanged.
2. **P2 — draft editing leaves `compacting` with no job.** Draft invalidation
   already shut down the worker but omitted the continuity terminal transition.
   `invalidate()` now reuses `cancel_continuity()`: the terminal state is
   `compacted` when an earlier summary exists, otherwise `capacity unknown`.
   Controls refresh, the edited draft remains untouched, and late results cannot
   install a summary. No new state or original-turn persistence behavior is added.
3. **P3 — obsolete Context help.** The Context paragraph now documents Compact
   now, automatic budget recovery, their common continuity mechanism, preserved
   originals and automatic use of accepted summaries. Remote automatic compaction
   requires scoped session/conversation permission. Ordinary questions, files,
   Sources, RAG, Scientific Memory, attachments and unrelated operations remain
   outside that permission.

Changed implementation: `core/llm/{client,assistance}.py` forwards the optional
dispatch observer through the existing shared execution path;
`widgets/llm_execution_worker.py` provides the queued metadata bridge;
`widgets/assistant_continuity.py` records lifecycle evidence through existing
Audit cards; `widgets/llm_assist.py` reuses cancellation on invalidation. Other
changes are the bundled help, focused GUI continuity regressions and this
addendum. Inspected authorities also include the current core continuity,
authorization and client tests, session ownership and cancellation coordinator.
No independent review finding required changes to scientific code, provider
qualification, dependencies, general consent, Sources/RAG/Memory or durable
History.

Focused regressions use a deterministic blocked fake provider. They verify valid
typed/scoped authorization at dispatch; exactly one invocation; revocation and
draft-edit cancellation; ignored late results; intact originals/draft; terminal
state and controls; retained metadata-only dispatch evidence without false
acceptance; and no false receipt when cancelled during provider construction
before invocation. Existing session-switch cancellation coverage now checks Audit
ownership too. A small resource assertion verifies the corrected Context help.
The unchanged core continuity/client suites exercise the shared contracts.

Validation uses `om_env` and canonical wrappers. Logs below are under
`notes/agent-runs/2026-11-03/`. Exact commands (repository root):

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux2r_minor_env --hard-timeout 120 -- python tools/agent/env_check.py
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux2r_minor_import --hard-timeout 120 -- python -c "from pathlib import Path; import sys, core; print(sys.executable); print(core.__file__); assert Path(core.__file__).resolve().is_relative_to(Path.cwd().resolve())"
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_context_continuity.py tests/gui/test_workbench_context_continuity.py tests/test_llm_client.py --timeout 180 --maxfail 1 -- -o cache_dir=notes/agent-runs/2026-11-03/ux2r-minor-cache
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux2r_minor_ruff_clean --hard-timeout 120 -- python -m ruff check core/llm/assistance.py gui/pyxcybsim_workbench/widgets/assistant_continuity.py gui/pyxcybsim_workbench/widgets/llm_assist.py gui/pyxcybsim_workbench/widgets/llm_execution_worker.py tests/gui/test_workbench_context_continuity.py
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux2r_minor_lint_compare --hard-timeout 120 -- python notes/agent-runs/2026-11-03/ux2r_minor_lint_compare.py
```

- Environment: exit 0, `ux2r_minor_env_174027.log`; import provenance: exit 0,
  `ux2r_minor_import_174129.log`, interpreter in `Working/Python/om_env`, core
  imported from this checkout.
- Focused suite: 121 PASS / exit 0 in the initial run
  (`pytest_sandbox_tests_test_llm_context_continuity.py_tests_gui_test_workbench_context_continuity.py_tests_test__174238.log`)
  and after adding session Audit ownership checks (`..._174445.log`). No complete
  2,172-test campaign matrix was rerun. Final saved-file verification follows below.
- Ruff on the five other changed Python files: exit 0,
  `ux2r_minor_ruff_clean_174813.log`. Full-file Ruff including the legacy shared
  client initially returned exit 1 (`ux2r_minor_ruff_174320.log`; exploratory
  import-only adjustment/recheck `ux2r_minor_client_imports_174439.log` /
  `ux2r_minor_ruff_final_174458.log`). That unrelated import adjustment was reverted.
  The final baseline comparison returns exit 0,
  `ux2r_minor_lint_compare_174808.log`: both reviewed and working client have
  exactly the same eight diagnostics (I001, F401, UP035, B008, UP017, two SIM105,
  B023), both raw Ruff exits 1, **no new diagnostics**. Existing lint debt was
  retained to respect this focal scope; full-file lint cleanliness is not claimed.
  The ignored diagnostic helper and its receipt preserve the comparison method.

Final saved-file focal run (same exact test command above): **121 PASS / exit 0**,
`pytest_sandbox_tests_test_llm_context_continuity.py_tests_gui_test_workbench_context_continuity.py_tests_test__174858.log`;
QSettings guard UNCHANGED. This includes the strengthened exact terminal-state,
Context status caption and Compact now availability assertions. Final Ruff with
the same five paths and label `ux2r_minor_ruff_close`: exit 0,
`ux2r_minor_ruff_close_175007.log`. Additional commands:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux2r_minor_lifecycle --hard-timeout 120 -- python tools/agent/check_notes_lifecycle.py
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux2r_minor_diff --hard-timeout 120 -- git diff --check
```

Both exit 0: `ux2r_minor_lifecycle_175007.log` and
`ux2r_minor_diff_175007.log`. Final diff review covers only the eight justified
files listed above. The help resource assertion passes in the final suite and
the Context paragraph was also inspected statically. No providers, credentials
or external scientific runtimes were used beyond the deterministic fakes.

All three findings are addressed by this patch and focal fake-provider evidence.
Residual limits: bounded in-memory Audit is not crash-durable or a transport
receipt; closing/deleting a conversation or exhausting its retention window still
removes its receipts under the existing contract. Independent verification can
focus on queued dispatch evidence during revoke/draft cancellation and session
switching. Real-model scientific smoke remains pending; these tests do not
qualify any real provider. No UX2-R author approval, publication or global L6-UX2
acceptance is asserted. **C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED /
NOT WAIVED**; operational compaction Audit does not close C3.

## Second-review residual P2 — RAM Audit owner isolation (2026-11-03)

Starting identity: `codex/l6-ux2-r-context-continuity` at exactly
`537bf7c7927186fde86a8f790e8234ba9e68b608`, clean index/worktree. Both main and
origin/main remain `5d24bad6702d5e117bb9988d2423286762f9696b`; Git ancestry from
that baseline and the expected candidate was verified before edits. This is a
single local remediation of the second independent review's residual P2. The
earlier three findings remain closed; previous review/evidence is preserved.

Confirmed root cause: `record_continuity_dispatch()` matched only logical
conversation/project identity. After closing S1, History can reopen identical
original turns and logical identity under a new RAM owner S2. A delayed observer
or previously queued Qt notification could then write S1's receipt into S2's
active Audit, or into S2's snapshot after another switch. No unauthorized
transmission or late-summary acceptance was demonstrated by this finding.

The existing `ConsentOwner.session_id` is the appropriate session-instance token:
it is generated once at owner construction, unchanged by grant/revocation, retained
in `assistant_sessions.PRIVATE_FIELDS` across switches, and replaced by
`reset_continuity()` on session reset/History reopening. No new token or ownership
registry is necessary. The dispatch closure now captures its string value when
execution is authorized, alongside conversation ID, project and operation request
ID. The notification retains its existing route hash/locality metadata. The
receiver checks the captured owner token as well as logical identity, for both
the selected owner and a retained snapshot. Ownership is never inferred solely
from the selected conversation at delivery time. The token remains internal;
receipt labels/content and provider execution/authorization boundaries are unchanged.

Explicit orphan policy: when the originating owner is no longer represented by
the active session or an existing session snapshot, the notification is
intentionally discarded. A worker retaining a Python reference to an old consent
owner does not keep its disposed Audit alive. Reopening the same logical
conversation never redirects that orphan to its successor. A live unselected S1
still receives its receipt in its own snapshot, and it remains visible when S1
is selected again. This follows the existing bounded, RAM-only Audit lifecycle;
it does not promise preservation after Close, process exit, or normal retention
eviction, and adds no disk storage or orphan-event ledger. Adapter invocation
evidence still does not establish confirmed network delivery.

Editable source set: only
`gui/pyxcybsim_workbench/widgets/assistant_continuity.py`,
`tests/gui/test_workbench_context_continuity.py` and this additive report.
Inspected authority includes `.github/copilot-instructions.md`, operational guide,
this report, `assistant_sessions.py`, `llm_assist.py` (reset, Audit, local worker,
History Open), `llm_execution_worker.py`, the History viewmodel,
`core/llm/compaction_consent.py`, shared-client dispatch and continuity/History/
session regressions. Core client, adapters, authorization machinery, session
storage, History restoration and user-facing cancellation behavior are unchanged.

Regression `test_dispatch_notification_keeps_ram_owner` has six deterministic
cases: delayed observer versus actual queued Qt notification, each combined with
History reopening as the selected session, reopening then becoming unselected,
and an ordinary switch that retains S1. Threading events control the boundary;
no new timing sleeps establish the ordering. In the queued cases, the real
notification is emitted before the provider signals entry, and the UI does not
process events until replacement is complete. The real History read and its
normal Open delivery run synchronously in the test to force that event ordering.
Assertions verify valid typed/scoped authorization before dispatch, exactly one
provider call, real saved originals restored unchanged, no inherited summary or
consent, no late summary application, no receipt in S2, and receipt retention only
in a still-live S1. All previous cancellation, pre-dispatch protection, draft,
revocation and metadata-only receipt tests remain in the focal suite.

Validation commands executed from the repository root (all in `om_env`):

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux2r_owner_env --hard-timeout 120 -- python tools/agent/env_check.py
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux2r_owner_import --hard-timeout 120 -- python -c "from pathlib import Path; import sys, core; print(sys.executable); print(core.__file__); assert Path(core.__file__).resolve().is_relative_to(Path.cwd().resolve())"
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_context_continuity.py --timeout 120 --maxfail 4 -- -k dispatch_notification_keeps_ram_owner -o cache_dir=notes/agent-runs/2026-11-03/ux2r-owner-cache
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_context_continuity.py --timeout 120 --maxfail 1 -- -k dispatch_notification_keeps_ram_owner -o cache_dir=notes/agent-runs/2026-11-03/ux2r-owner-cache
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux2r_owner_ruff --hard-timeout 120 -- python -m ruff check gui/pyxcybsim_workbench/widgets/assistant_continuity.py tests/gui/test_workbench_context_continuity.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_context_continuity.py tests/gui/test_workbench_context_continuity.py tests/test_llm_client.py --timeout 180 --maxfail 1 -- -o cache_dir=notes/agent-runs/2026-11-03/ux2r-owner-cache
```

Logs below are relative to `notes/agent-runs/2026-11-03/`:

| Command | Exit | Evidence |
|---|---:|---|
| Environment | 0 | `ux2r_owner_env_204331.log` |
| Import provenance | 0 | `ux2r_owner_import_204343.log`; current checkout / `Working/Python/om_env` |
| Pre-fix reproduction, maxfail 4 | 1 (expected) | `pytest_sandbox_tests_gui_test_workbench_context_continuity.py_204513.log`: four failed assertions show false receipts in selected and unselected replacement owners; stopped at four failures, not an environment failure |
| Fixed targeted cases, maxfail 1 | 0 | `pytest_sandbox_tests_gui_test_workbench_context_continuity.py_204538.log`: 6 PASS, 17 deselected |
| Changed-file Ruff | 0 | `ux2r_owner_ruff_204539.log`: no diagnostics, hence no new changed-file diagnostics relative to the known baseline |
| Combined focal suite | 0 | `pytest_sandbox_tests_test_llm_context_continuity.py_tests_gui_test_workbench_context_continuity.py_tests_test__204555.log`: 127 PASS (prior 121 plus six cases) |

Every pytest invocation reports QSettings/HKCU guard UNCHANGED, including the
intentional pre-fix reproduction. No full 2,172-test matrix was rerun. The prior
eight shared-client Ruff diagnostics are unaffected: `git diff --quiet` against
the starting candidate confirms that client, assistance, consent, session mixin,
worker, coordinator and help are unchanged. No lint suppression or unrelated
cleanup was introduced. Additional documentary/whitespace closure receipts follow.

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux2r_owner_lifecycle --hard-timeout 120 -- python tools/agent/check_notes_lifecycle.py
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux2r_owner_diff --hard-timeout 120 -- git diff --check
```

Both exit 0: `ux2r_owner_lifecycle_204728.log` and
`ux2r_owner_diff_204728.log`. Repository identity checks (`git status --short`,
`git diff --cached --stat`, `git branch --show-current`, `git rev-parse HEAD main
origin/main`, `git merge-base --is-ancestor <candidate|base> HEAD`) returned exit 0
with clean starting state and the identities above. Static source reads and final
diff inspection use Git/PowerShell only; their output is in the task trace, not
separate validation logs. Before commit, `git diff --check` is repeated and the
three-file staged diff is checked; the final commit/status/ref receipt belongs
to the task closeout, without rewriting this report's historical evidence.

The residual P2 is addressed with focal fake-first evidence. No real provider,
scientific runtime, new dependency or general consent change is involved. A
focused independent recheck of owner isolation remains possible before
publication; this remediation does not grant publication, author acceptance or
real-model scientific qualification. Audit remains bounded/RAM-only and disposed
owner notifications are intentionally lost rather than misattributed. Real-model
scientific smoke remains pending. **C3 / RDX3-RESULT-PROVENANCE-01 — OPEN /
UNIMPLEMENTED / NOT WAIVED.** No operational Audit receipt closes C3.

## Author technical acceptance and publication authorization — 2026-11-03

The author explicitly **APPROVES UX2-R technical acceptance** after the completed
independent security and architecture review, with final supplied verdict
**PASS — OWNER ISOLATION CLOSED**. Final approved implementation HEAD:
`578e9cc2a05fdafd69a4310617c955aaf7eaba14`. This is the author's acceptance and
reported independent verification, not a new review performed by the publication
executor. It supersedes earlier pending technical-review/author/publication gates
in this report while preserving their historical evidence.

Review history: the original review returned **PASS WITH MINOR FINDINGS**.
`537bf7c7927186fde86a8f790e8234ba9e68b608` fixed missing dispatch receipts after
cancellation, draft-edit terminal state and obsolete Context help; focal evidence
was 121 PASS. The second review identified residual P2 Audit owner reuse.
`578e9cc2a05fdafd69a4310617c955aaf7eaba14` bound notifications to the existing RAM
owner token, discarding disposed-owner notifications instead of redirecting them;
six deterministic new cases and the combined 127 PASS suite support the fix.
The final independent verdict closes that residual owner-isolation finding.
Neither fake-provider evidence nor technical acceptance qualifies scientific
behavior of a real model. Earlier 2,172-test/native evidence remains scoped as
recorded and is not rerun for this documentation/publication operation.

Verified publication starting state: clean campaign branch
`codex/l6-ux2-r-context-continuity`, exact approved HEAD above; explicit
`git fetch origin` exit 0, with origin/main at expected published base
`5d24bad6702d5e117bb9988d2423286762f9696b`. Baseline ancestry permits fast-forward.
The complete campaign chain after that baseline is:

1. `96f9afd` — R1 incremental context and semantic summaries.
2. `56467b3` — R2/R3 budget recovery and scoped consent.
3. `13ad2a3` — R4 product integration.
4. `6db7de1` — R5 continuity/RAG remediation.
5. `c01dd9c` — integrated validation closeout.
6. `537bf7c` — cancellation Audit/state/help remediation.
7. `578e9cc` — RAM session-owner isolation.
8. One documentation-only author-acceptance successor (this record and roadmap
   §37.24); its final SHA and actual publication receipts are reported at closeout.

The author authorizes normal fast-forward publication of that complete chain to
the campaign branch and main, followed by explicit fetch/ref verification and
fast-forward alignment of local main. No force-push, rebase, squash, merge commit
or branch-protection change is authorized. Only Git/documentary/lifecycle checks
are appropriate here; no runtime, scientific or dependency edits are included.

**UX2-R — TECHNICALLY AUTHOR ACCEPTED; PUBLICATION AUTHORIZED.** Real scientific
smoke and scientific-functional acceptance remain pending. Global L6-UX2
acceptance remains pending. No environment maintenance, UX2-E, UX2-M, UX3 or
other roadmap phase begins here. **C3 / RDX3-RESULT-PROVENANCE-01 — OPEN /
UNIMPLEMENTED / NOT WAIVED.** Compaction Audit does not close C3.

## UX2-R-F — scientific smoke remediation (2026-11-04, local only)

Classification: implementation/debugging in core LLM admission/continuity and
Workbench presentation; no scientific execution/model changes. Starting main,
origin/main and HEAD were exactly published `26310124733bc83eac528631e270f8f847688d13`,
clean index/worktree. Explicit fetch confirmed that base; branch
`codex/l6-ux2-r-f-scientific-smoke` was created from it. Published commits and
UX2-R's author technical acceptance / completed independent review remain intact.
This successor is not authorized for publication or scientific-functional approval.

### Author evidence and diagnosis

The author reports successful ordinary conversation and initial Compact now.
Adding a second large document caused F1 `explicit_context_budget_exceeded`,
with nothing sent. Reducing it admitted the ordinary question but automatic
compaction produced F2 the generic unusable-summary error twice; F3 subsequent
Send paused retries at the failed conversation snapshot; F4 Compact now also
failed and removing the attachment did not restore continuation.

The author subsequently confirmed that the original Audit admission diagnostic,
generation status/finish reason and compaction level were not recorded. Therefore
the exact real-provider F2/F4 cause is **UNRESOLVED**, not reconstructed from a
fake provider. Oversize output, missing headings, incomplete generation and
parameter/unit omission remain hypotheses for that particular response.

Independently demonstrated defects:

- F1 is a local explicit-selection admission guard, not a model-window estimate.
  Synthetic Full-files selection of 90,000 + 40,000 characters reproduces aggregate
  refusal before dispatch. Existing limits are correct and unchanged. Removing a
  document cannot itself repair a bad historical summary: attachments are never
  part of compaction input under conversational permission.
- Exact heading matching rejected CRLF/trailing-space Markdown. Literal substring
  matching rejected harmless `5mg` versus `5 mg`, yet could accept `15 mg` as
  containing required `5 mg`. These are formatting/fidelity defects, not evidence
  that a real response met the remaining material requirements.
- Required scientific expressions and all nine headings do not fit every allowed
  target. A synthetic old turn with 800 distinct unverified mg values exceeds
  Strong/Normal targets even before descriptions/decisions; Light admits its
  necessary lexical floor. No model can preserve that entire required ledger
  within the smaller targets merely by changing its prose.
- Failures were keyed only by Conversation revision. Attachment, policy or route
  changes did not create a new recovery identity. A failed auto-recompression
  followed by manual Compact now could encounter no new eligible pairs instead
  of making a fresh recompression attempt.
- `continuity_failed()` copied one generic failure to both status and notice
  surfaces. It discarded the actionable rejection category available in Audit.

### Corrected execution contract

Ordinary preparation reads only explicitly selected sources/attachments, checks
collection and selection budgets, then uses shared RDX-2 admission. No failed
mandatory selection is transmitted. Complete fitting context remains eligible
for ordinary independently authorized Send. If only proactive headroom advice
caused a failed compaction, an unchanged subsequent Send may use that complete
fitting context without another compaction attempt; omitted/blocked required
recent exchanges never take that path.

When generation admission fails with an accumulated summary, a local, non-dispatched
counterfactual removes only that summary and invokes the existing RDX evaluator.
All independently selected context, sources, evidence, output policy and Memory
remain. Recent-original candidates remain available to RDX's coverage-dependent
Required Memory admission: dropping their origin evidence could falsely classify
a recoverable request as mandatory exhaustion. No counterfactual request is
authorized, sent, installed or used as an ordinary answer. Persistent capacity
failure is reported as mandatory-context exhaustion with explicit document/output/
route recovery, rather than attempting conversation compaction repeatedly.

Compaction still accepts only the historical Plan, shared client and scoped
authorization; no documents, Sources, RAG or Scientific Memory are added to it.
Summary admission keeps complete-response/identity checks, nine ordered sections,
substantive-content and character bounds. It tolerates Markdown line endings and
horizontal heading whitespace without rewriting response text. Quantities are
extracted at boundaries, including compound slash units, and compared with only
whitespace removed; values/unit spellings are not converted or inferred. Missing
expressions reject the result, with a count-only diagnostic. Material facts,
decisions, assumptions, verification and contradictions remain explicitly required
by the existing generation instruction. These lexical/structural checks cannot
prove semantic scientific fidelity or completeness outside recognized expressions.

Before provider dispatch, the total minimal recognized-quantity spelling plus
required heading length is compared with the chosen target. This is a necessary
lower bound, not a sufficient semantic-size estimator. Infeasible chunks use the
existing bounded local whole-pair reduction. An indivisible old pair or previous
summary that cannot fit is refused explicitly; no values, units or coverage are
silently dropped. Levels and product quotas are unchanged. Smaller chunks claim
only their actual coverage; subsequent recovery remains bounded.

Failure recovery now retains at most eight immutable request snapshots/messages,
including question, Conversation, summary, explicit attachments/selections, budget
policy, effective selected profile/routes and level. An unchanged failed request
does not retry automatically; changing an explicit selection can initiate one new
attempt. Manual Compact now resets the bounded per-action recovery and recompresses
the prior summary when all eligible old pairs are already covered. Every remote
attempt still passes the existing scoped permission/freshness/client checks; it
does not grant ordinary Send consent. Session-owner dispatch notifications and
bounded RAM Audit are unchanged. No hidden persistence is introduced.

Provider failure, incomplete output, structural/length rejection, numeric/unit
loss, infeasible scientific target, absent eligible history and mandatory-context
exhaustion now have distinct recovery explanations. One primary notice contains
the cause/action; status and Context status are compact state messages. Audit
retains technical diagnostics, exact size bounds, completion/finish evidence and
the existing dispatch lifecycle. All failures retain originals, previous valid
summary and pending draft. Help describes these limits/actions.

### Validation and reproducibility

All evidence below is deterministic fake-first/static inspection in `om_env`;
no real-provider credentials, new dependencies or scientific runtimes were used.
No entire UX2-R matrix was rerun. Source authorities inspected include current
`core/llm/{continuity,context,prompts,assistance,contracts,compaction}.py`, Workbench
service/coordinator/continuity/session/worker/History interfaces and associated
continuity, Memory, RDX, attachment, session and authorization tests.

Changed source: `core/llm/{continuity,assistance}.py`, Workbench
`services/llm_assist_service.py`, `widgets/{assistant_continuity,llm_assist}.py`,
bundled `resources/help/assistant-workflows.md`; extended
`tests/test_llm_context_continuity.py`, new
`tests/gui/test_workbench_continuity_smoke_recovery.py`; this report and roadmap
§37.25. No generated or scientific source is edited.

New cases cover initial manual success, independently selected large documents,
pre-dispatch selection refusal, four distinct auto-generation failures, unchanged
retry suppression, removed/replaced attachments, manual retries with/without newly
eligible pairs, fitting ordinary continuation, absent eligible history, policy/
profile/fallback identity, impossible targets and whole-pair reduction, exact-origin
Required Memory admission, original/summary/draft preservation and provider counts.
Prior scope/consent/owner-isolation/RAG-continuation regressions remain in the suite.

Final command receipts and intermediate failure classifications follow below.

Commands below run from the repository root. Logs are under
`notes/agent-runs/2026-11-04/`. Exact final validations:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux2rf_env --hard-timeout 120 -- python tools/agent/env_check.py
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux2rf_import --hard-timeout 120 -- python -c "from pathlib import Path; import sys, core; print(sys.executable); print(core.__file__); assert Path(core.__file__).resolve().is_relative_to(Path.cwd().resolve())"
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_context_continuity.py tests/test_llm_assistance.py tests/test_llm_message_budget.py tests/test_llm_context.py tests/test_llm_context_plan.py --timeout 240 --maxfail 1 -- -o cache_dir=notes/agent-runs/2026-11-04/ux2rf-cache
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_context_continuity.py tests/gui/test_workbench_continuity_smoke_recovery.py tests/gui/test_workbench_llm_attachment_recovery.py tests/gui/test_workbench_llm_sessions.py tests/gui/test_workbench_llm_budgeting.py tests/gui/test_workbench_budget_diagnosis.py --timeout 240 --maxfail 1 -- -o cache_dir=notes/agent-runs/2026-11-04/ux2rf-cache
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux2rf_ruff_final --hard-timeout 120 -- python -m ruff check core/llm/continuity.py core/llm/assistance.py gui/pyxcybsim_workbench/services/llm_assist_service.py gui/pyxcybsim_workbench/widgets/assistant_continuity.py gui/pyxcybsim_workbench/widgets/llm_assist.py tests/test_llm_context_continuity.py tests/gui/test_workbench_continuity_smoke_recovery.py
```

| Final gate | Exit / result | Log basename |
|---|---|---|
| Environment | 0; required checks pass | `ux2rf_env_130751.log` |
| Import provenance | 0; this checkout, `Working/Python/om_env` | `ux2rf_import_130804.log` |
| Core (five modules) | 0 / 379 PASS | `pytest_sandbox_tests_test_llm_context_continuity.py_tests_test_llm_assistance.py_tests_test_llm_message_budget_132818.log` |
| GUI (six modules) | 0 / 122 PASS | `pytest_sandbox_tests_gui_test_workbench_context_continuity.py_tests_gui_test_workbench_continuity_smoke_recove_132817.log` |
| Changed Python Ruff | 0 / no diagnostics | `ux2rf_ruff_final_132819.log` |

**501 PASS across 11 disjoint focal modules**, not a replacement for the historical
2,172-test matrix or real-provider qualification. Every pytest wrapper run below
and above reports its QSettings/HKCU guard UNCHANGED. Native-capable tests ran under
their fake/offscreen fixtures; no new real-model or manual native-DPI smoke is
claimed. Separate Scientific Memory exact-origin admission is directly covered;
existing session-owner isolation, cancellation and RAG-continuation cases pass.

Intermediate receipts are retained, not rewritten as successful final runs. All
pytest commands use the exact `conda run --no-capture-output -n om_env python
tools/agent/run_tests.py --scope sandbox --paths <paths> --timeout <seconds>
--maxfail <n> -- <filter, if any> -o
cache_dir=notes/agent-runs/2026-11-04/ux2rf-cache` form. The COMMAND header records
the complete executable/module/filter list for each receipt.

| Log suffix / module(s) | Arguments differing from final runs | Exit / classification |
|---|---|---|
| `test_llm_context_continuity.py_131116.log` | timeout 120, maxfail 3, `-k "markdown_line_endings or quantity_substrings or quantity_floor"` | 1 / three expected pre-fix reproduction failures: strict structure, false-positive numeric substring, missing infeasibility refusal |
| `test_llm_context_continuity.py_131229.log` | timeout 120, maxfail 1, no filter | 0 / 35 PASS after initial core correction |
| `test_workbench_continuity_smoke_recovery.py_131403.log` | timeout 180, maxfail 2, no filter | 1 / two expected failures showing generic/duplicated UI rejection before recovery changes |
| `test_workbench_continuity_smoke_recovery.py_131536.log` | timeout 180, maxfail 1, no filter | 1 / nine PASS, one fixture budget mismatch: Auto output could shrink to fit; not mandatory-document exhaustion |
| `test_workbench_continuity_smoke_recovery.py_131711.log` | timeout 120, maxfail 1, `-k mandatory_documents` | 0 / one PASS after reducing the synthetic window below mandatory input itself |
| Core final module list, suffix `131849.log` | same final core command | 0 / earlier 378 PASS before the Required Memory probe regression was added |
| GUI final module list, suffix `131848.log` | same final GUI command | 0 / earlier 121 PASS before manual-only recompression regression |
| `test_llm_context_continuity.py_tests_gui_test_workbench_continuity_smoke_recovery.py_test_132214.log` | paths: core continuity, GUI smoke recovery, GUI context continuity; timeout 180, maxfail 1 | 0 / 73 PASS after preserving exact-original Memory candidates |
| `test_workbench_continuity_smoke_recovery.py_132354.log` | timeout 120, maxfail 1, `-k manual_retry_recompresses` | 1 / expected manual-retry defect: no fresh provider attempt at an already covered frontier |
| `test_workbench_continuity_smoke_recovery.py_132426.log` | timeout 180, maxfail 1, no filter | 1 / 13 PASS; synthetic successful response exceeded recompression target and was correctly rejected |
| `test_workbench_continuity_smoke_recovery.py_132617.log` | timeout 120, maxfail 1, `-k manual_retry_recompresses` | 1 / bounded diagnostic confirms that same fixture-size rejection; production character limit retained |
| `test_workbench_continuity_smoke_recovery.py_132721.log` | timeout 120, maxfail 1, `-k manual_retry_recompresses` | 0 / one PASS with a genuinely smaller attributed scientific response |

Single-module GUI log basenames in this table start with
`pytest_sandbox_tests_gui_`; single-module core basenames start with
`pytest_sandbox_tests_`. Multi-module basenames use the exact names in the final
table or their recorded COMMAND headers. Initial Ruff, same paths with label
`ux2rf_ruff`, also passed: exit 0, `ux2rf_ruff_131722.log`. No environment failure
was converted into project code changes; fixture corrections did not loosen
production admission, assertions, markers or limits.

Closure commands also exit 0:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux2rf_lifecycle --hard-timeout 120 -- python tools/agent/check_notes_lifecycle.py
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux2rf_diff --hard-timeout 120 -- git diff --check
```

Receipts: `ux2rf_lifecycle_133226.log`, `ux2rf_diff_133223.log`. The final staged
diff is reviewed and whitespace-checked before the local remediation commit.
Status: **UX2-R-F — IMPLEMENTED / FOCAL FAKE-FIRST VALIDATED / AUTHOR RE-SMOKE
PENDING**. This does not declare the scientific-functional smoke PASS.

### Remaining evidence and author re-smoke

Scientific-functional smoke is **NOT PASSED** by this local remediation. The
original real-provider failure lacks its precise admission code, output length/
target, completion/finish reason, usage, level and effective model/route. Retain
these Audit fields on a new failure (without credentials/document contents).
Whitespace and lexical checks are deliberately narrower than semantic model
qualification: dense facts or decisions can exceed a target even when the numeric
floor fits. The system safely rejects rather than silently truncating; users may
need Light, fewer explicit documents, another route, or future document-context
support. Unknown model capacity remains unknown.

Author re-smoke: (1) complete ordinary PK/PD dialogue, then Compact now; (2) add
one document, then a second beyond selection limits and verify no send; (3) reduce
the selection and retry, checking one primary cause/action on any failure; (4)
inspect Audit before retrying Light/Compact now, including when only the old
summary can be recompressed; (5) remove/change an attachment and retry once, then
verify a fitting ordinary Send preserves recent complete turns; (6) verify the
original scientific goals, parameter names/values/units, decisions, hypotheses,
attributions and unresolved contradictions against the originals across successive
accepted summaries. Record actual model/route and level; do not infer scientific
acceptance from fake-first results.

Separate scalable-document-context requirements are recorded in roadmap §37.25,
unimplemented and outside this remediation. Technical UX2-R acceptance stands;
publication of UX2-R-F and global L6-UX2 acceptance remain unauthorized/pending.
**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**

## UX2-R-F final P2: scientific quantity formatting (2026-11-04)

Independent finding: **FAIL — REMEDIATION INCOMPLETE**, one P2. Valid nine-section,
identity-bound, admitted-length summaries falsely rejected `5 mg` -> `**5** mg`,
`1.2e-3 µg/mL` -> `1.2e-3 µg / mL`, and `5 mg` -> `5` + LF + `mg`, with
`continuity_parameter_or_unit_missing`. All three were independently reproduced
here through `from_generated()` before the correction (exit 1, three failures).
This addendum preserves the previous validation records and their limitations.

Classification: implementation; affected layer: core LLM conversational continuity.
Source authority: `core/llm/continuity.py`; tests and this report are the only other
changed files. No generated artifact or scientific execution code is changed.

Isolation: existing branch `codex/l6-ux2-r-f-scientific-smoke` checked out in
`C:/DesarrolloyDatos/Areas/ProyectosNoFinanciados/SciSimulationIDE/PyxCybSim-ux2-r-f-p2`.
Starting HEAD: `eb504eea1ffe25f87e0fcea91da975734ade45ba`; initial status clean.
Published base `26310124733bc83eac528631e270f8f847688d13` is an ancestor (exit 0).
Origin remains `https://github.com/mpradovelasco/PyxCybSim.git`. No remote ref is
changed. The primary checkout was not switched or edited: before/after HEAD
`cdb0e2cd38a4077ff0451586d923e102fb51ff8b`, branch
`codex/assistant-document-context-design`, clean status. No F2 file or environment
maintenance is implemented. The mandated no-dependency editable installation
points `om_env` at the isolated worktree; package imports were verified there.

Root cause: the extractor allowed only horizontal whitespace before units and
contiguous slash units. Closing number-emphasis delimiters interrupted matching;
a spaced slash could yield a shorter unit token. Whitespace removal after
extraction could not recover expressions that were never extracted completely.
The existing set comparison itself was retained.

Correction: on comparison copies only, remove one balanced pair of one to three
asterisks or underscores enclosing a number or complete recognized quantity.
Extract complete number/unit tokens, allow horizontal spaces/tabs/NBSP and at most
one LF/CRLF between number and unit, and remove horizontal spacing around slash
separators. Preserve numeric spelling, signs (including a distinct Unicode minus),
exponents, unit case/spelling and slash order. Both micro characters `µ` and `μ`
are recognized without equating their spellings. Full alphabetic unit atoms and
suffix guards prevent prefix matches, including `mg` vs `mg/kg`, longer denominator
names, powers, products and dangling slashes. Numeric boundaries also prevent
longer-number, repeated-sign and fraction-tail matches. Originals, summary text
and saved generation evidence remain verbatim; no numerical/unit conversion is
introduced. The same helper still supplies the feasibility lower bound.

Preserved contracts: nine ordered substantive sections; length and completeness;
source/preview/request identities; authorization; exact pair coverage; recent-turn
retention; failure recovery; session ownership; Audit/History persistence and
provider transports. No quota, consent, scientific model, units/time/solver,
ZOH/state-jump, observable, dataset/export or metrics semantics are changed.

New coverage: **28 positive and 36 negative `from_generated()` cases**, plus five
isolated token tests. Positives include all three review reproductions, number
and whole-quantity emphasis, Markdown punctuation/lists/tables, LF/CRLF/NBSP/tabs,
compound separators, scientific/decimal notation, signs, both micro characters,
multiple quantities and formatted originals. Negatives include all five review
substitutions (`15 mg`, `0.5 mg`, `1e5 mg`, `5 ng`, `-5 mg`), emphasized variants,
changed exponents/signs, missing quantities, slash order/arity, unit-prefix
collisions and ambiguous unsupported formatting. Every acceptance-path fixture
uses a real prepared Plan with valid summary structure, source identity and bounds.

Files inspected include repository `AGENTS.md`, `.github/copilot-instructions.md`,
`doc/guia_operativa_agentes_pyxcybsim.md`, `doc/documentation_lifecycle.md`, the
changed source/tests/report, `tests/test_llm_history.py`, all four GUI test modules
below, and `tools/agent/{install_editable,run_tests,run_monitored}.py`. Editable
installation, import-origin checks, fake-first tests and static lint are local
execution evidence; no real provider, Modelica/FMU/R/PKNCA runtime or scientific
semantic qualification is claimed. The full historical 501-test matrix was not rerun.

### Exact validation receipts

All commands ran from the isolated worktree root in `om_env`, through managed
Windows escalation. Logs below are retained under
`notes/agent-runs/2026-11-04/` in that worktree (operational evidence, not committed).

```powershell
conda run --no-capture-output -n om_env python tools/agent/install_editable.py --no-deps
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux2rf_p2_import --hard-timeout 120 -- python -c "from pathlib import Path; import sys, core, core.llm.continuity as m; print(sys.executable); print(core.__file__); print(m.__file__); assert all(Path(p).resolve().is_relative_to(Path.cwd().resolve()) for p in (core.__file__, m.__file__))"
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux2rf_p2_env --hard-timeout 120 -- python tools/agent/env_check.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_context_continuity.py tests/gui/test_workbench_context_continuity.py tests/gui/test_workbench_continuity_smoke_recovery.py tests/gui/test_workbench_llm_continuity.py tests/gui/test_workbench_llm_sessions.py --timeout 240 --maxfail 1 -- -o cache_dir=notes/agent-runs/2026-11-04/ux2rf-p2-cache
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux2rf_p2_ruff_final --hard-timeout 120 -- python -m ruff check core/llm/continuity.py tests/test_llm_context_continuity.py
```

| Gate | Exit / result | Log basename |
|---|---|---|
| Editable installation | 0; isolated `core` origin verified | `install_editable_155059.log` |
| Import provenance | 0; `core` and `core.llm.continuity` both from isolated worktree | `ux2rf_p2_import_155401.log` |
| Environment | 0; required checks pass | `ux2rf_p2_env_155527.log` |
| Final five-module regression run | 0; **189 PASS**, QSettings/HKCU UNCHANGED | `pytest_sandbox_tests_test_llm_context_continuity.py_tests_gui_test_workbench_context_continuity.py_tests_gui_t_155606.log` |
| Changed Python Ruff | 0; no diagnostics | `ux2rf_p2_ruff_final_155823.log` |

The final run includes 106 core continuity tests (37 retained plus 69 new cases)
and 83 GUI tests. Dense quantities, pre-dispatch feasibility, retry invalidation,
manual recompression, mandatory-document exhaustion, failure recovery and session
isolation remain passing. No marker, assertion or admission requirement was weakened.

Intermediate receipts, retained as such: the command
`conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_context_continuity.py --timeout 120 --maxfail 3 -- -k review -o cache_dir=notes/agent-runs/2026-11-04/ux2rf-p2-cache`
exited 1 with the three expected pre-fix production-code failures, log
`pytest_sandbox_tests_test_llm_context_continuity.py_155254.log`. The command
`conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_context_continuity.py --timeout 180 --maxfail 1 -- -o cache_dir=notes/agent-runs/2026-11-04/ux2rf-p2-cache`
passed 99 then 104 cases during boundary hardening, exit 0, logs
`pytest_sandbox_tests_test_llm_context_continuity.py_155339.log` and
`pytest_sandbox_tests_test_llm_context_continuity.py_155503.log`. Initial changed-file
Ruff also passed (same final Ruff command with label `ux2rf_p2_ruff`), exit 0,
`ux2rf_p2_ruff_155527.log`. Every pytest receipt reports QSettings/HKCU UNCHANGED.

Limitations: this remains a lexical safeguard over the supported numeric/unit
grammar, not dimensional analysis, parameter attribution or semantic/scientific
fidelity. No conversion of alternate numeric or unit spellings is attempted.
Blank lines between number/unit, split compound units, nested/partial emphasis,
unit powers/products and other unsupported source expressions are not normalized;
unsupported source quantities remain outside this guard's coverage. Ambiguous
summary spellings cannot satisfy a recognized original quantity. Real-provider
scientific-functional smoke and author qualification remain pending as previously
recorded. This correction does not reopen the other UX2-R-F areas.

Status: **the independent quantity-formatting P2 is fully corrected and focally
fake-first validated**. Local commit only; publication remains unauthorized.
**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**

Closure checks (both exit 0):

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux2rf_p2_diff --hard-timeout 120 -- git diff --check
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux2rf_p2_lifecycle --hard-timeout 120 -- python tools/agent/check_notes_lifecycle.py
```

Logs: `ux2rf_p2_diff_160011.log`, `ux2rf_p2_lifecycle_160044.log`.
A final `git diff --cached --check` is required before the single local commit;
only the three declared source/test/report files are staged. Raw logs stay ignored.

## UX2-R-F author technical acceptance and publication authorization (2026-11-04)

The author explicitly approves technical acceptance and publication of the entire
UX2-R-F remediation campaign, including the scientific quantity-formatting fix,
following the completed independent review and final verdict reported by the author:
**PASS — UX2-R-F P2 CLOSED**. Approved implementation:
`e86c056352aa770680a79ec3accca267de012949`, on
`codex/l6-ux2-r-f-scientific-smoke`; published baseline:
`26310124733bc83eac528631e270f8f847688d13`.
This dated acceptance supersedes earlier publication-pending statements for UX2-R-F
only; historical findings and validation receipts are preserved unchanged.

The original author smoke passed ordinary conversation and initial manual
compaction, then found second-document admission refusal, generic automatic-summary
rejection, unclear paused-retry recovery and unsuccessful manual compaction after
removing a document. Initial remediation commit
`eb504eea1ffe25f87e0fcea91da975734ade45ba` corrected bounded feasibility/recovery,
manual recompression and actionable diagnostics while preserving admission and
scientific safeguards; its recorded fake-first evidence is 501 passing focal tests.
The subsequent independent review returned **FAIL — REMEDIATION INCOMPLETE** for
one P2: emphasis around a number, spaced slash units and a line break between
number/unit falsely rejected scientifically unchanged quantities. Commit
`e86c056352aa770680a79ec3accca267de012949` added bounded comparison-only normalization
and complete-token checks; its recorded evidence is 189 passing focused core/GUI
tests, including 28 positive, 36 negative and five isolated token regressions.
The author now reports the final independent verdict **PASS — UX2-R-F P2 CLOSED**;
no additional independent review or real-provider execution is claimed here.

This acceptance commit changes documentation only: the canonical roadmap and
UX2-R validation report. No runtime, scientific, dependency or test file changes.
Publication is authorized as one normal atomic fast-forward push of the complete
campaign to `main` and `codex/l6-ux2-r-f-scientific-smoke`, with explicit fetch/ref
and ancestry verification. Remote main was fetched and confirmed at the baseline;
the campaign branch was absent remotely before publication. No force-push, rebase,
squash, merge commit or branch-protection change is authorized or performed.
Publication command outcomes and final commit/ref identities are execution receipts
reported at completion; this authorization does not pre-claim remote success.

**UX2-R-F — TECHNICALLY ACCEPTED / PUBLICATION AUTHORIZED.** Real-provider
scientific-functional smoke remains **PENDING / NOT PASSED**. The author must still
verify scientific goals, parameter attribution, values/units, hypotheses,
verification status and unresolved contradictions across successive summaries,
plus document-admission and recovery behavior, with actual model/route, level,
completion/finish evidence and Audit diagnostics recorded. Lexical equivalence and
fake-first tests do not prove semantic fidelity or scientific correctness.
**Global L6-UX2 acceptance remains pending.** No real-provider smoke, F2 environment
maintenance, D1–D4 implementation, UX2-E, UX2-M or UX3 is part of this operation.
The existing isolated worktree is used without switching, stashing, resetting or
editing the primary/F2 checkout. Local main may move only by safe fast-forward
when not checked out in another worktree.
**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**
