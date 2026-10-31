# UX2-C / RDX-5 — Multi-conversation and semantic History

Status: implementation campaign in progress; independent review and global
L6-UX2 author acceptance remain pending. Publication is not authorized.

## Authority and scope

The author's 2026-10-31 bounded campaign authorizes C1, C2 and C3-History,
including local commits and continuation after validation. Base main,
origin/main and GitHub main were `234cde8892f22514900e8e508ed0cbc9d7f370e2`;
index and worktree were clean. Branch: `codex/l6-ux2-c-rdx5`, same checkout
and existing `C:\DesarrolloyDatos\Areas\Working\Python\om_env`.

Classification: implementation. Layers: LLM state/context and Workbench
viewmodel/service/presentation. Source of truth: saved Python modules and
synthetic tests; no generated artifact or scientific source is edited.

Inspected authorities: AGENTS.md, `.github/copilot-instructions.md`, operational
guide, documentation lifecycle, roadmap §§36.8, 36.19.3, 36.42.5, 36.43.1,
37.8–37.12. The campaign instruction supersedes older not-authorized phase
markers and per-increment stop defaults, without reopening scientific work.

## Session architecture (C1)

One existing coordinator and one bounded transcript/Audit widget surface serve
up to eight RAM sessions. Inactive sessions retain data, not Qt documents.
Admission to New/Switch measures reachable retained data, including expanded
provenance, Scientific Memory and Audit, against 32 MiB. An oversized active
session is preserved and can be saved/closed; admission does not truncate it.
The existing active request/input/presentation limits are unchanged.

Each session owns its Conversation, draft/recovery draft, explicit context,
History selections, attachments/rejections, Sources observations/selections and
transmission evidence, ScientificMemoryOwner, settings selections, response/error
presentation and ConversationWrites. Scientific Memory retains its RDX-2 owner
and separate approval semantics; it is neither History nor compaction.

New/Switch/Open preserve other unsaved sessions. Close warns for unsaved turns
or drafts and releases that session; closing the last starts an empty session.
Open focuses an already active identity without overwriting its unsaved state.
Changing project creates a new session; each saved record retains its scope.

An active worker, preparation, evidence continuation or consent blocks session
navigation until completion or explicit Cancel. No provider concurrency is
introduced. Worker delivery checks conversation/project, with existing request
identity checks. Cancel abandons presentation, not ConversationWrites receipts;
the worker publishes successful disk commits independently of Qt delivery.
Preparation/authorization and render jobs are never restored after switching.

## Storage decision

History remains optional/default-off and continues to use StateStore and CAS.
Compaction will be RAM-only in this campaign: no schema extension, migration,
derived durable export/import, retention change or second store. A future durable
compaction feature requires its own explicit Save and lifecycle implementation.
C2-B2/B3 remain deferred; C3 scientific producer provenance remains **OPEN /
UNIMPLEMENTED / NOT WAIVED**.

## Execution evidence

The initial non-elevated env check failed before project execution with Windows
`Illegal System DLL Relocation` (exit 1). The unchanged command through managed
escalation passed (exit 0), reporting the expected interpreter and core origin.
Post-branch import-origin check passed (exit 0).

Initial session-only tests: 4 PASS, exit 0,
`notes/agent-runs/2026-10-31/pytest_sandbox_tests_gui_test_workbench_llm_sessions.py_142720.log`.
Initial continuity integration: 26 PASS / 5 FAIL / 1 teardown ERROR, exit 1,
`pytest_sandbox_tests_gui_test_workbench_llm_continuity.py_tests_gui_test_workbench_llm_persistence.py_tests_gu_142738.log`:
new row reduced viewport; direct DTO replacement exposed stale selector identity.
Both corrected in C1. The subsequent `142900.log` attempt was explicitly
terminated: an existing position-based menu test invoked Close and blocked on
its confirmation. The menu action ordering was corrected before rerunning.
These interrupted/failed attempts are not successful qualification evidence.

C1 combined run `143133.log`: 163 PASS / 1 FAIL / exit 1. The sole residual
failure was the obsolete New-discard expectation in the quota test, adapted to
Close. Complete affected module plus new sessions then passed, exit 0,
`pytest_sandbox_tests_gui_test_workbench_llm_sessions.py_tests_gui_test_workbench_llm_persistence.py_143648.log`,
QSettings unchanged. Ruff passed, exit 0, `ux2c_c1_ruff_143408.log` (after
correcting one unused import and import ordering). `git diff --check` passed.
C1 is implemented and focally validated; continuation to C2 is authorized.

## Semantic History (C2)

StateStore.list_conversations keeps its full-record default and adds bounded
metadata-only inventory, title/date query and per-file cancellation. Workbench
uses metadata pages of at most 60 across at most 100 inspected files in the
selected project association. It discloses partial/unreadable/expired results;
it does not claim body search or unrestricted/exhaustive cross-project search.
Metadata is explicitly unverified; Open and reuse still validate the complete
record. Row selection, Open and double-click Open never send a request.

Rename binds the reviewed physical-content hash, then uses existing logical CAS
and storage permissions for the write. Turns, creation date and provenance are
preserved. Own live receipts are advanced only when they match the previous
saved record. Delete Selected uses the existing reviewed exact USER scope and
inventory confirmation, including owned residue; active RAM content is retained.
Retention/location/policy are exposed without automatically enabling History.

H-REV-F1: reproducible deep-JSON failure fixed by normalized read-error isolation,
with valid-neighbor tests on full and metadata inventory. R3-REV-P1: metadata
inventory avoids expanded dialogue/provenance and checks cancellation between
files. This addresses the implementation cost, not a universal 50-ms event-gap
or 100-ms cancel-latency guarantee. Single-file JSON decoding remains bounded
to 1 MiB and noninterruptible inside the parser. Older v1 readers still cannot
read v2 storage; no downgrade conversion, schema or quota expansion is added.

C2 validation commands use `conda run --no-capture-output -n om_env python
tools/agent/run_tests.py --scope sandbox --paths ...`. Full History + codec +
semantic GUI + secondary views (excluding the two repetitive native residency
cases): 193 PASS / 2 deselected / exit 0,
`pytest_sandbox_tests_test_llm_history.py_tests_test_llm_history_codec.py_tests_gui_test_workbench_llm_semantic_144001.log`.
History + semantic GUI including the 100-record inventory/cancellation case:
exit 0, `pytest_sandbox_tests_test_llm_history.py_tests_gui_test_workbench_llm_semantic_history.py_144134.log`.
Both preserve QSettings. An initial wrapper argument error (`--pytest-args`)
ran no tests; corrected to the documented trailing `-- -k ...` form.
