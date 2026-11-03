# UX2-R conversational context continuity redesign

Campaign: 2026-11-03. Implementation and local commits authorized; publication
not authorized. Base/main verified: `5d24bad6702d5e117bb9988d2423286762f9696b`.
Branch: `codex/l6-ux2-r-context-continuity`. Initial tree/index clean.
Status: **IN PROGRESS**. One independent technical/security review at closeout.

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

## Scope boundaries

UX2-E general consent, UX2-M, UX3, L7 and Book Phase 10 remain out of scope.
No global L6-UX2 acceptance or publication.
**C3 / RDX3-RESULT-PROVENANCE-01: OPEN / UNIMPLEMENTED / NOT WAIVED.**
