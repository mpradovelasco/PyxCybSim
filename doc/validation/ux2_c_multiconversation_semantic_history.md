# UX2-C / RDX-5 — Multi-conversation and semantic History

**UX2-C / RDX-5 — IMPLEMENTED / VALIDATED / INDEPENDENT REVIEW PENDING.**
Global L6-UX2 author acceptance/smoke remain pending. Publication is not authorized.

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
Compaction is RAM-only in this campaign: no schema extension, migration,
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

The 100-record case used 15,516,700 physical bytes, below the unchanged total
quota, and measured 0.8542 s for metadata inventory. Cancellation stopped after
three inspected files. The complete History/semantic module repeat was 62 PASS;
Ruff passed with `ux2c_c2_ruff_144221.log`, exit 0. This synthetic measurement
does not reproduce every aspect of the historical native maximum-residency case.
C1 commit: `074e783`; C2 commit: `1ae02d6`.

## Selection and compaction contract (C3-History)

`HistorySelection` is reused for exact original ranges. The new local selector
shows eligible completed exchanges, bounded 4,000-character original pages and
whole-message/highlighted-span actions. Existing UTF-16/code-point mapping and
visible CR/BOM markers preserve exact Unicode and newline ranges. Selection
is scoped to the active association; it can come from another live RAM session
or the explicitly selected saved row. Complete records are read and validated
for saved selections. Row browsing never selects content implicitly.

`core.llm.compaction` has pure `create`, `review`, `ensure_current`,
`rendered_text` and `supplied` functions. Its immutable RAM schema v1 records an
identity, method, creation/review timestamps, scope, original conversation/turn
IDs, conversation revisions, request IDs/roles/ordinals, complete turn and excerpt
hashes, exact ranges/excerpts, known original sizes, omissions and derived text.
No original/model/run metadata is fabricated. Original order is preserved inside
each conversation; multiple conversations have deterministic ID ordering, without
claiming a global dialogue chronology. Maximum 16 excerpts / 12,000 selected or
derived characters and 16 retained records per session, within the session
admission guard. The complete rendered provenance counts against RDX-2 too;
an over-budget item is rejected whole, never silently truncated.

Extractive text must match its exact referenced extracts. Free synthesis is
expressly user-authored, not a quotation or verified scientific fact. The review
checkbox is reset whenever method or synthesis changes. The exact proposed
context includes method, source references, omissions, review and fidelity limits;
the retained record is byte-identical to that reviewed representation. Review
does not grant Send permission. Creating a record does not select it for context.
Compactions from other active sessions are discoverable only inside the same
association and require deliberate review/selection.

`SessionHistoryOwner` is a thread-safe pointer map to existing live Conversation
objects, not a second transcript/history or persistent store. Compaction references
resolve through it for RAM originals or through StateStore for durable originals.
Every selection/preparation/dispatch/cache consistency boundary rechecks full
original revision and referenced content. Appending, renaming, deleting/expiring
or closing a RAM original makes its derivation stale/unavailable; no silent
rebase or fallback to the retained excerpt is allowed. Stale derived content
remains inspectable/deletable, with reuse blocked.

`LlmQuestionInput.compactions` is additive. Workbench explicit context lowers
selected records to `SuppliedContext(role="untrusted_history")`, then follows
the existing context budget, immutable MessagePlan, exact Preview, authorization
and Send pipeline. The shared assistance/client/provider implementation is
unchanged. Selection changes expire consent; compaction selection is cleared
after a terminal operation or Cancel. Subsequent questions require their own
preparation/authorization. No provider is used to create/review a compact record.

State versions remain unchanged: existing USER settings v2/v3 and logical
Conversation v1 / physical History v1/v2 retain their supported read/write and
explicit migration contracts. Compaction schema v1 has **no durable codec, Save,
settings export/import or migration**. Its context JSON is a request representation,
not a new persistence format. Saving a Conversation does not save RAM compactions;
normal permitted History can retain request provenance hashes/locators and the
provider's answer, as before. Original retention/deletion policies remain in force.

C3 initial focal run: 17 PASS / 1 FAIL / exit 1 (`144739.log`), solely an
incorrect expected diagnostic name for the shared explicit-context budget; fixed
to the existing contract. Next run: 18 PASS / exit 0 (`144827.log`). Extended
theme checks found 23 PASS / 2 FAIL (`145014.log`), reproducing wrong native
checkbox label colors. The checkbox now uses effective editor theme palette
groups, without hardcoded colors. Extended repeat: 25 PASS / exit 0
(`pytest_sandbox_tests_test_llm_compaction.py_tests_gui_test_workbench_llm_compaction.py_tests_gui_test_workbenc_145115.log`),
QSettings unchanged. Initial `.pytest_cache` permission warnings are environment
symptoms; subsequent runs use a private cache under the dated agent-run directory.

## Integration evidence and preserved contracts

Combined attempt `pytest_sandbox_tests_test_llm_history.py_tests_test_llm_history_codec.py_tests_test_llm_context.py_tests_test__145216.log`:
1,313 PASS / 4 FAIL / 2 deselected / exit 1. Two RAG fixtures supplied an unowned
synthetic unsaved History record, now modeled as a real retained live session.
Two deletion fixtures expected an implicit replacement of the active conversation;
they now verify its retention and all original no-recreation/CAS assertions.
No production bypass of origin checks or receipt CAS was added. The 300-second
watchdog reported PROGRESSING with recent log growth. Complete affected UX2,
sessions and compaction GUI repeat: 77 PASS / exit 0,
`pytest_sandbox_tests_gui_test_workbench_llm_ux2.py_tests_gui_test_workbench_llm_sessions.py_tests_gui_test_wor_145911.log`.

Native Windows (`PYXCYBSIM_S3_QT_PLATFORM=windows`), new sessions/compaction,
semantic History and complete profile editor: 30 PASS / exit 0,
`pytest_sandbox_tests_gui_test_workbench_llm_sessions.py_tests_gui_test_workbench_llm_compaction.py_tests_gui_t_150042.log`,
private QSettings unchanged. This is synthetic automated native evidence, not
author smoke. Direct inspection of its unmodified Light/Dark PNGs exposed a
zero-width session selector: restoring the project used a full path in the
header and the old project label competed with the new selector. The original
30-PASS result is therefore **partial**, not sufficient visual acceptance.
The corrected layout and stronger visible-region check are qualified below.

Sources S0–S4, scientific producer/declaration authority, RDX-1 transcript limits,
RDX-2 budget/Memory semantics, UX2-A/B profiles and credentials, effective
permissions, request-bound consent, route/fallback identities, cache freshness,
revocation, cancellation, late-delivery and Audit contracts are preserved.
Numerical/model/spec/parser/dataset/export/metrics/external-runtime code is
unchanged. No new package, checkout, environment, database, cloud sync, provider
summary operation, automatic cross-conversation Memory, UX3/L7 or Book Phase 10.

### Retained limitations and historical dispositions

- H-REV-F1: corrected reproducible normalized-read isolation; malformed metadata
  that passes the shallow inventory can still fail complete validation at Open.
- R3-REV-P1: bounded metadata inventory/per-file cancellation implemented and
  measured; historical universal latency/RSS thresholds are not asserted closed.
- Physical History v2 downgrade and safe merged-prefix provenance rejection:
  unchanged compatibility/availability limits, not waived or reconstructed.
- External rename/update/delete or retained-source changes: detected through
  storage/logical CAS and full revision checks; user must refresh/reselect/rebuild.
- Existing retention, quotas and owned temporary-residue deletion: unchanged,
  covered by History/codec regression. No derived durable residue exists.
- RAM admission is a retained-data estimate, not a process RSS ceiling. Existing
  active work can exceed admission; it remains recoverable and cannot be silently
  evicted. Close can release a session even while admission is exceeded.
- C2-B2 LLM proposals / C2-B3 durable Scientific Memory: deferred. Compaction
  persistence is not implemented. Its UI explicitly says RAM-only.
- P0-REV-01 and other accepted Qt/performance/provider/RAG residuals retain prior
  dispositions. A successful scoped native run does not establish universal
  Windows/DPR/provider stability or global UX2 acceptance.
- **C3 / RDX3-RESULT-PROVENANCE-01: OPEN / UNIMPLEMENTED / NOT WAIVED.** This
  campaign's C3-History is a different workstream.

### Later global L6-UX2 author smoke (not performed here)

1. In a private synthetic configuration, make three unsaved conversations with
   different drafts. Switch by keyboard and mouse; verify messages, Sources,
   attachments, Memory, errors and active identity in Light/Dark and dock/float.
2. Start a fake operation. Check that switching is blocked; Cancel explicitly,
   switch and verify no late answer or reused consent. Close one unsaved session:
   Cancel must preserve it; deliberate Close must preserve the others.
3. Keep History off initially. Enable only through its deliberate policy action,
   save, search title/date in the stated project, select a row and separately Open.
   Rename, simulate an external edit, refresh, and confirm exact scoped deletion.
4. Select exact completed turns and a Unicode/CRLF excerpt. Review omissions.
   Create extracts and a user synthesis, edit/review, then deliberately select
   the derivation. Inspect exact Preview and authorize only that fake request.
5. Change/delete/close an original. Inspect stale derived content and blocked reuse.
   Check a following question needs new consent and no silent compaction inclusion.
6. Verify private settings, no real provider/credential use and author usability
   observations. Independent review and global UX2 acceptance are separate gates.

## Final validation and closeout

All logs below are retained as operational evidence under
`notes/agent-runs/2026-10-31/`; they are not tracked source artifacts. Counts
overlap and must not be summed. No provider or external scientific runtime was
qualified. All corresponding wrappers completed with exit 0; QSettings/HKCU
guards report UNCHANGED.

| Saved-file evidence | Result | Exact log filename |
|---|---|---|
| Combined 32-module LLM/GUI regression | 1,318 PASS, 2 deselected | `pytest_sandbox_tests_test_llm_history.py_tests_test_llm_history_codec.py_tests_test_llm_context.py_tests_test__150015.log` |
| Combined impacted interfaces after header correction | 445 PASS, 2 deselected | `pytest_sandbox_tests_test_llm_history.py_tests_test_llm_compaction.py_tests_test_llm_context.py_tests_test_llm_150714.log` |
| Final review-receipt/content + shared context/assistance + new GUI modules | 170 PASS | `pytest_sandbox_tests_test_llm_compaction.py_tests_test_llm_context.py_tests_test_llm_assistance.py_tests_gui_t_151151.log` |
| Final Windows native sessions, derived History, semantic management and profiles | 31 PASS | `pytest_sandbox_tests_gui_test_workbench_llm_sessions.py_tests_gui_test_workbench_llm_compaction.py_tests_gui_t_150729.log` |
| Additional native History geometry/reachability and management | 2 PASS | `pytest_sandbox_tests_gui_test_workbench_llm_semantic_history.py_150847.log` |
| Native repetition after binding review time to the actual checkbox action | 6 PASS | `pytest_sandbox_tests_gui_test_workbench_llm_compaction.py_151204.log` |

The last review-receipt adjustment changes only local review handling and its
test: an unreviewed candidate has no review timestamp; the checkbox action
finalizes that timestamp and refreshes the exact displayed representation before
Keep. The retained record and sent payload remain exactly that reviewed value.
Production has not changed after the 170-PASS/6-PASS final evidence.

The two deselected cases are the inherited repetitive storage-dialog native
residency cases; their original complete C1 module passed except the separately
corrected old New-discard test. This campaign does not claim full sandbox
qualification, universal performance or the author's global native acceptance.
No real credentials, provider calls, real Modelica/FMU/R/PKNCA or kernel execution
were required. No scientific acceptance is inferred.

The corrected header replaces the old project caption with the active numbered
session selector, with a minimum useful width and a full project tooltip. Native
assertions now verify its actual visible region, not just `isVisible()`. Original
native Light/Dark PNGs were inspected directly. The History capture also verifies
all action centers remain inside the page. Captures remain unmodified under each
log's private pytest temporary directory. No AI-generated GUI evidence exists.

Reproduction of the final shared focal gate (from the repository root):

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_compaction.py tests/test_llm_context.py tests/test_llm_assistance.py tests/gui/test_workbench_llm_sessions.py tests/gui/test_workbench_llm_compaction.py tests/gui/test_workbench_llm_semantic_history.py --timeout 180 --maxfail 1 -- -o cache_dir=notes/agent-runs/2026-10-31/ux2c-receipt-final-cache
```

Native reproduction uses the same wrapper, private cache/settings fixtures and
`$env:PYXCYBSIM_S3_QT_PLATFORM='windows'` with these paths: sessions, compaction,
semantic_history and profile_editor under `tests/gui/test_workbench_llm_*.py`.
The complete exact commands, path lists and environment identity are in the
named logs, including the 900-second broad run and 600-second impacted run.

Ruff was run through `tools/agent/run_monitored.py --label ux2c_final_ruff
--hard-timeout 120 -- python -m ruff check <all 16 changed Python files>`.
`ux2c_final_ruff_150800.log` passes; final source/test additions are checked again
at commit closure: `ux2c_final_ruff_151443.log`, exit 0. Lifecycle uses monitored `python
tools/agent/check_notes_lifecycle.py`; `ux2c_lifecycle_151024.log` passes and is
repeated after final documentation: `ux2c_lifecycle_final_151444.log`, exit 0. Import provenance passed using om_env for
`core`, `core.llm.compaction` and Workbench sessions from this exact checkout.
Monitored `git fsck --full --no-reflogs` passed in
`ux2c_git_integrity_150322.log`; whitespace and final ancestry/index/tree checks
are also required at the final commit. No filesystem permission policy was weakened.

### Inspection and change inventory

Inspected production: the user-named state/context/assistance/messages and three
Workbench modules; ConversationWrites, worker, transcript/rendering, Sources
inventory, profile-editor palette handling, prompt/context budgets and cache/
authorization freshness. Inspected tests: History/codec, Conversation/context,
assistance/cache, persistence/continuity, Memory, UX2, secondary views, Sources,
profile editor and the new tests, as identified by the exact execution manifests.
Canonical instructions, operational/lifecycle guides, roadmap and validation/
monitoring/settings-isolation wrappers were inspected from disk.

Changed production (eight files): `core/llm/state.py`, new
`core/llm/compaction.py`, Workbench `viewmodels/llm_assist.py`,
`services/llm_assist_service.py`, widgets `llm_assist.py`, `assistant_context.py`,
new `assistant_sessions.py` and new `assistant_history.py`.
Changed tests (eight files): `tests/test_llm_history.py`, new
`tests/test_llm_compaction.py`; GUI `test_workbench_llm_persistence.py`,
`test_workbench_llm_secondary_views.py`, `test_workbench_llm_ux2.py`, new
`test_workbench_llm_sessions.py`, `test_workbench_llm_semantic_history.py` and
`test_workbench_llm_compaction.py`. Documentation: this report and additive
roadmap §37.13. No generated or scientific artifact is changed.

The full diff was reviewed against published base
`234cde8892f22514900e8e508ed0cbc9d7f370e2`. C1 `074e783`, C2 `1ae02d6` and the
final C3-History successor are separate local commits. The final successor's
identity is provided by the post-commit Git receipt, avoiding a self-referential
hash here. main/origin/main remain at the published base; publication/promotion
has not occurred. The final receipt verifies exactly three campaign commits,
base ancestry, empty index and clean worktree. Durable decisions are promoted
here; raw logs/captures are explicitly retained operational evidence. No external
book edit or Book Phase 10 work is included.

Next gate: **one independent read-only review of the final local branch tip**.
Author smoke is deferred to global L6-UX2 acceptance. No acceptance/publication
is implied by this implementation verdict. **STOP after final local commit and
delivery of this report.**

## UX2-C-R1 — attachment recovery and sealed focal evidence, 2026-10-31

**UX2-C-R1 — REMEDIATED / VALIDATED / INDEPENDENT FOCAL REVIEW PENDING.**
The author reports the independent UX2-C verdict **PASS WITH MINOR FINDINGS**,
with no security, identity, persistence, compaction or consent blocker. This
records the supplied verdict, not a new independent review by this implementer.
Only UX2C-REV-01 and final evidence are authorized. This additive successor starts
at `a478f7791cbb263c22f2c18a2152eea979c932e2` on `codex/l6-ux2-c-rdx5`, with
clean index/worktree and verified ancestry from published
`234cde8892f22514900e8e508ed0cbc9d7f370e2`; main/origin/main remain there.
Import provenance passed before editing, exit 0: om_env's expected interpreter,
`core` and `widgets/assistant_sessions.py` resolve inside this same checkout.

Classification: focused implementation/remediation; affected product layer:
Workbench presentation only. Source of truth: saved session-restoration code and
its regression. `switch_session` now invokes `refresh_attachment_rejections()`
after restoring/navigating the active session **when a context rejection exists**.
The existing method updates the notice, recovery label/button and status
visibility without changing selections, budgets, authorization or provider work.
The guard preserves unrelated restored diagnostics: the method's non-rejection
branch would otherwise replace them with the conversation notice.

The production diff is exactly two added lines. The regression adds a 96,001-char
synthetic rejected `.txt` alongside an accepted attachment, creates two further
conversations, restores the first, checks visible/enabled recovery controls and
blocked Send, explicitly clicks omission, then checks that preparation requires
fresh remote consent and retains the accepted attachment. Other drafts/context/
diagnostics remain isolated. All provider calls remain absent. Existing budgets,
Preview invalidation, consent, StateStore/History, compaction, Sources, Scientific
Memory, profiles and transport are unchanged. No scientific artifact is edited.

### New R1 evidence; historical evidence is not retrospectively sealed

The earlier campaign logs/counts remain exactly as reported above. They have no
pre/post source-hash manifest that unequivocally seals their qualified bytes.
R1 does **not** reconstruct that missing evidence, reinterpret those runs or
assert that its new hashes existed then. Only the following newly executed focal
qualification is associated with this new manifest.

`tools/agent/source_manifest.py` is a small evidence-only helper, invoked through
`run_monitored.py`. It inventories tracked and nonignored new files under
`core/llm`, `gui/pyxcybsim_workbench`, `tests`, `tools/agent`, plus `pyproject.toml`.
It records raw-byte SHA-256 and byte counts, creates exclusively (never reseals
over an existing manifest), and verifies the pinned manifest digest, complete
path inventory and all source bytes. It includes its own code, the test wrappers,
fixtures/resources and the new regression. Generated logs/caches/settings and
this documentary report are outside the sealed paths. The report is committed
with R1; it contains the manifest's digest as an independent anchor.

Manifest: `notes/agent-runs/2026-10-31/ux2cr1/source-manifest.json`, **427 files**.
SHA-256: `892e647553ba67369602fd8cb465e97ed9b27034f264a613350e6dd611ad517b`.
Its `source_head` is the parent commit present at seal creation, `a478f779…`;
its per-file hashes describe the final patched worktree, not the parent's bytes.
The same inventory is checked after tests and again after commit; committing
does not change the qualified bytes. These are local checkout byte hashes,
including its actual line endings, not a retroactive Git-tree qualification.

| Changed executable/test file | Bytes | Sealed SHA-256 |
|---|---:|---|
| `gui/pyxcybsim_workbench/widgets/assistant_sessions.py` | 9172 | `e99e7da56ac86abfb7e517f0f15d38103e31c29d1d54e68d4eb941c5c20b2495` |
| `tests/gui/test_workbench_llm_sessions.py` | 11432 | `4d85fc9e67a3b027434741264193e080b254aaacc0a395dde1b74fa606cebad9` |
| `tools/agent/source_manifest.py` | 3641 | `609e53d79daffb275fd45bfce0b3fb5719a0d24ee2a394eacadb1403a6ca6af9` |

All R1 logs below are under `notes/agent-runs/2026-10-31/` and retained as
operational evidence. Counts overlap and are not cumulative.

| Gate | Result / exit | Log |
|---|---|---|
| Newly executed baseline reproduction, old production code + new test | Expected hidden-button assertion FAIL / 1; 10 deselected | `pytest_sandbox_tests_gui_test_workbench_llm_sessions.py_181145.log` |
| Ruff on the three changed Python files, before sealing | PASS / 0 | `ux2cr1_ruff_181255.log` |
| Manifest creation before focal tests | CREATED / 0 | `ux2cr1_seal_before_181331.log` |
| Offscreen: complete sessions and attachment-recovery modules | 28 PASS / 0 | `pytest_sandbox_tests_gui_test_workbench_llm_sessions.py_tests_gui_test_workbench_llm_attachment_recovery.py_181421.log` |
| Windows native: complete sessions module, including new regression | 11 PASS / 0 | `pytest_sandbox_tests_gui_test_workbench_llm_sessions.py_181422.log` |
| Manifest verification after both test runs | 427 files UNCHANGED / 0; manifest digest identical | `ux2cr1_seal_after_181528.log` |
| Final Ruff on all three changed Python files | PASS / 0 | `ux2cr1_ruff_final_181733.log` |
| Documentary lifecycle | PASS / 0 | `ux2cr1_lifecycle_181734.log` |
| Git object integrity (`git fsck --full --no-reflogs`) | PASS / 0 | `ux2cr1_integrity_181734.log` |

Both focal test wrappers report **QSettings/HKCU UNCHANGED**, with private cache,
temporary files and synthetic state. Qt fixture checks and recorded platform
observations distinguish offscreen from `windows`. No real provider, author
credential or scientific runtime was used. The baseline failure is the reproduced
production presentation defect, not an environment failure or an R1 pass.

Exact focal commands (repository root, existing om_env):

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux2cr1_seal_before --hard-timeout 120 -- python tools/agent/source_manifest.py create notes/agent-runs/2026-10-31/ux2cr1/source-manifest.json
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_sessions.py tests/gui/test_workbench_llm_attachment_recovery.py --timeout 180 --maxfail 2 -- -o cache_dir=notes/agent-runs/2026-10-31/ux2cr1-offscreen-cache
$env:PYXCYBSIM_S3_QT_PLATFORM='windows'
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_sessions.py --timeout 180 --maxfail 2 -- -o cache_dir=notes/agent-runs/2026-10-31/ux2cr1-native-cache
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux2cr1_seal_after --hard-timeout 120 -- python tools/agent/source_manifest.py verify notes/agent-runs/2026-10-31/ux2cr1/source-manifest.json --sha256 892e647553ba67369602fd8cb465e97ed9b27034f264a613350e6dd611ad517b
```

R1 changes four files only: the session presentation module, its existing test
module, the source-manifest helper and this additive report. Inspected authorities:
AGENTS, Copilot instructions, operational/lifecycle guides and prior UX2-C report.
Inspected implementation: session restore, `_context_rejection`, attachment notice/
omission, `prepare_request`, attachment-recovery helpers and native/settings-isolated
fixtures; canonical test/monitor wrappers and existing manifest tooling were read.
No generated product file or independent store is changed. No need to expand
regression or rerun the historical 1,318-case campaign was found. Final Ruff,
lifecycle, whitespace, source seal, ancestry/index/worktree and Git integrity
receipts complete the single local R1 successor. No historical evidence is waived.

One local R1 commit follows C3-History; its SHA is supplied by the delivery
receipt, avoiding a self-referential hash here. Independent **focal** review is
pending. Global L6-UX2 author acceptance/smoke remains separate. **C3 scientific
provenance remains OPEN / UNIMPLEMENTED / NOT WAIVED.** No UX2-D, automatic
compaction, publication or promotion is authorized. **STOP after verified local
R1 commit and delivery.**

## Author acceptance and direct publication authority — 2026-10-31

**UX2-C / RDX-5 — PASS / COMPLETE / AUTHOR APPROVED WITH RETAINED FINDINGS.**
The author expressly accepts C1 `074e7831151335c792204ab600128d0d155a8cb2`,
C2 `1ae02d6b99fd4b7d1a640ade83ae54d08397a294`, C3-History
`a478f7791cbb263c22f2c18a2152eea979c932e2` and R1
`1be4986dbce0e31da916e4e0fa7622e7e8c1388a`. The author reports the general
independent verdict **PASS WITH MINOR FINDINGS**, followed by **UX2-C-R1 REVIEW
PASS**. UX2C-REV-01 is corrected and closed through that focal review. No new
independent review artifact or execution is claimed by this documentary task.

Reuse the original 1,318 combined PASS and 31 Windows-native PASS; R1's 28
offscreen PASS and 11 native PASS, exit 0, with private QSettings/HKCU unchanged.
Do not sum overlapping runs. The author confirms independent verification of
the 427-file focal manifest, SHA-256
`892e647553ba67369602fd8cb465e97ed9b27034f264a613350e6dd611ad517b`.
R1's seal does not retrospectively qualify the earlier campaign's bytes: its
historical absence of pre/post manifests remains recorded. All earlier failures,
interruptions, original verdicts and qualifications above remain historical
evidence, not rewritten as new passes. Manual compaction remains exclusively
RAM-only; no durable compaction or automatic summary operation is introduced.
R3-REV-P1's non-universal latency/RSS qualification, downgrade/availability
limitations and the other retained findings above are not waived.

Classification: documentation/acceptance/publication maintenance. Affected layer:
governance only. Only this report and roadmap §37.14 change. Production, tests,
dependencies and scientific sources remain byte-identical to accepted R1.
Validation is exact documentary diff/scope, lifecycle, whitespace, Git object
integrity, accepted-chain ancestry, empty index and clean worktree. No validated
suite is repeated. Commands, exit codes and durable monitored logs remain under
`notes/agent-runs/2026-10-31/` with the `ux2cp_` prefix; the final delivery receipt
records the commit SHA and verified remote/local references.

The author authorizes one documentary acceptance commit followed by direct normal
fast-forward push to `codex/l6-ux2-c-rdx5` and main, without mandatory PR, using
atomic publication when supported. Fetch must first confirm origin/main is
exactly `234cde8892f22514900e8e508ed0cbc9d7f370e2`; unexpected divergence stops
the operation. Administrative bypass of PR is authorized, with no force push,
rebase, squash, history replacement or protection changes. Fetch explicitly after
push to verify both remote refs, then fast-forward local main and preserve all
prior branches/commits. **Publication is pending verification** in this record;
the actual published SHA/status is established by the post-push receipt rather
than embedding a self-referential commit hash here.

UX2-A and UX2-B remain **AUTHOR APPROVED / PUBLISHED**. UX2-C is now **AUTHOR
APPROVED**, publication pending verification. **L6-UX2 global: PENDING AUTHOR
SMOKE / NOT YET APPROVED.** UX2-D is a proposed supervised automatic-compaction
increment, **NOT YET AUTHORIZED**; UX3, L7 and Book Phase 10 are not authorized.
**C3 / RDX3-RESULT-PROVENANCE-01: OPEN / UNIMPLEMENTED / NOT WAIVED.** This
acceptance supersedes the UX2-C/R1 pending review/acceptance/publication gates
only. **STOP after publication verification and local main synchronization.**
