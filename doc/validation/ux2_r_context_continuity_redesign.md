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

## Scope boundaries

UX2-E general consent, UX2-M, UX3, L7 and Book Phase 10 remain out of scope.
No global L6-UX2 acceptance or publication.
**C3 / RDX3-RESULT-PROVENANCE-01: OPEN / UNIMPLEMENTED / NOT WAIVED.**
