# Assistant documentary context, long-text reading and assisted recovery

2026-11-04. **DESIGN ONLY — D1–D4 PRODUCTION IMPLEMENTATION GATED.**
This records the attached Integrated Assistant Evolution task as constrained by
the author's revised execution instructions. It does not implement the proposed
interfaces or authorize integration, publication, provider qualification or global
L6-UX2 acceptance. Primary layers: core LLM admission/continuity, Workbench
service/viewmodel and presentation. Scientific model/execution layers are excluded.

## 1. Exact baselines and dependency gate

- Published/local main: `26310124733bc83eac528631e270f8f847688d13`; verified live with
  `git ls-remote`. Original worktree/index clean.
- UX2-R-F: `eb504eea1ffe25f87e0fcea91da975734ade45ba` on
  `codex/l6-ux2-r-f-scientific-smoke`, one local successor of published main,
  absent from remote main. Locally implemented/validated, **not independently
  accepted, integrated, published or scientifically-functionally accepted**.
- Independent F2 commit: `e426fa9603cd68ec399b6edab329d233b87855c2` on
  `codex/f2-jupyterlab-dash-maintenance`, directly from published main. Its
  [clone validation report](../validation/f2_jupyterlab_dash_maintenance.md)
  does not depend on UX2-R-F.
- This documentation-only planning branch, `codex/assistant-document-context-design`,
  starts at that F2 commit. It is **not a feature runtime baseline**: UX2-R-F is
  not its ancestor. No UX2-R-F changes have been copied, merged or rebased here.

The exact production dependency is acceptance of UX2-R-F and explicit authorized
integration into an identified feature baseline. Re-check its ancestry, source
equivalence if an accepted successor replaces its SHA, current main, and the F2
disposition before creating a production feature branch. F2 and UX2-R-F are
currently sibling successors of main; neither is silently part of the other.
Their coexistence requires an explicitly authorized integration decision, not an
assumption that both can independently fast-forward the same main. No automatic
cherry-pick, merge, rebase or remote write is part of this plan.

Under revised instruction 6, the present execution ends after F2 and this design.
The intended functional design baseline is the corrected UX2-R-F source, inspected
read-only with `git show eb504ee:<path>`. Its reported 501 fake-first tests were
not rerun or relabeled as acceptance in this workstream.

## 2. Saved source inspected and contracts already implemented

Authorities: AGENTS.md, `.github/copilot-instructions.md`, operational guide,
documentation lifecycle, `.github/prompts/action-plan-roadmap.prompt.md`, existing
LLM/Workbench roadmaps, UX2-R validation report and the UX2-R-F additive report
at its candidate SHA. No dedicated LLM flow prompt exists; the primary planning
layer is the saved LLM/Workbench service contract, not a scientific flow.

Inspected source: `core/llm/{contracts,prompts,context,assistance,continuity,
compaction_consent,rag,source_context}.py`; Workbench `services/llm_assist_service.py`,
`viewmodels/llm_assist.py`, `widgets/{assistant_continuity,assistant_context,
assistant_sessions,llm_assist,llm_execution_worker,assistant_transcript,
assistant_rendering}.py`; associated core/GUI continuity, RDX, source, Memory,
attachment, session and rendering tests. UX2-R-F service/continuity changes and
`tests/gui/test_workbench_continuity_smoke_recovery.py` were inspected from Git.

Do not duplicate UX2-R-F's fixes: whitespace-tolerant section/quantity validation,
boundary-based quantity comparison, a necessary scientific-detail size floor,
bounded whole-pair reduction, request/profile/policy-aware failure markers, fresh
manual recompression, one primary actionable notice, fitting-context continuation,
and the local mandatory-context counterfactual. That counterfactual preserves
recent-original candidates for coverage-dependent Required Memory admission;
dropping them can falsely claim mandatory exhaustion. None of those fixes adds
document summarization or lossy compaction consent.

Current pipeline:

```mermaid
flowchart LR
    S[Explicit selection] --> A[Bounded local acquisition]
    A --> R[Immutable source/range facts]
    R --> B[Selection and all-route RDX admission]
    B --> P[Immutable preparation]
    P --> C[Typed authorization and freshness]
    C --> L[Shared LLM client]
    L --> E[Completion and semantic admission]
    E --> U[Owner-bound state update and optional continuation]
```

| Domain | Current implementation/limit | Meaning |
|---|---|---|
| Attachment physical read | Workbench `attachment`: 512,000 bytes/file; 2,000,000 bytes/unique selected collection | Full bounded read/hash even when selecting an excerpt; not model capacity |
| Ordinary selections | `ContextBudget`: 16 items, 12,000 chars/item, 32,000 aggregate | Mandatory selection admission, never silently clipped |
| Expanded selections | `selection_budget`: 96,000 chars/item, 128,000 aggregate, at most 16 items | Still application policy, not free model-window space |
| Composed input | 160,000 characters including policy, metadata and escaping | Application resource/workflow guard |
| Serialized request | 1,048,576 bytes | Complete request allocation guard |
| RAG collection | 512,000 bytes/source; 2,000,000 collection; 2,048 chunks; 128 embedding items | Separate existing collection/embedding authorization |
| Model/route | Effective capabilities, exact endpoint/flavor and optional declarations | Declaration is not qualification; account for every fallback |
| RDX measurement | UTF-8/framing/margin estimates, reserved output | Not character-to-token equality or a mathematical tokenizer bound |
| Continuity | Old complete pairs; two most recent pairs retained; 12,000-character old-input chunks | Attachments/Sources/Memory are independent; original turns intact |
| Summary targets | Light 6,000 / Normal 4,000 / Strong 2,500 chars; bounded recovery/lineage | Strict admission may correctly refuse a dense scientific history |
| Session residence | Eight RAM sessions, 32 MiB residence admission | Must account for new document/recovery references and retained buffers |
| Transcript | 24 resident rows/cache entries, 4,000 chars/50 lines per visual part | Current Next part loop, with originals outside row widgets |
| Renderer | 200,000-char parser cap; isolated math process; bounded image/expression limits | Presentation only, no file/provider activity |

Current physical acquisition, logical selection, provider payload and model
capacity are distinct facts. A selected file may be read in full for identity but
only its excerpt sent. Retrieval hits do not imply complete-document analysis.
Hashes establish captured identity/drift, not scientific producer verification.
Document and historical text remain untrusted data, never privileged instructions.

## 3. D1 architecture — bounded, model-aware document context

Proposed names in this section are **new design interfaces**, not existing APIs.

### Ownership and configuration

Introduce a versioned `DocumentResourcePolicy` in the existing configuration /
typed-request path. Installation hard maxima protect file bytes, collection bytes,
resident snapshot bytes, serialized request bytes, preparation work and cancellation
granularity. Project/user presets may choose validated envelopes within those
maxima; resolving a larger envelope invalidates preparation and consent. Freeze
the effective policy/hash in each request and cache/preparation identity. Do not
add an independent configuration store or let per-profile declarations raise
installation hard maxima.

Do not select new production constants in this design. D1 starts with measurement
of raw/decoded/JSON/native-payload amplification, peak RAM, CPU and cancellation
latency on representative Unicode and escaped text. Then choose and document
bounded expanded presets that measurably exceed former selection thresholds.
Keep a compatibility preset. Validate cross-field consistency (per-file <=
collection, selected/serialized materialization fits resident/work quotas) and
reject unsafe combinations. These are supported configuration values, not arbitrary
provider-limit guesses or an instruction to raise every constant.

Core `context.py` owns the intersection of resource limits, workflow selection
requirements, all effective route capacities/output ceilings, framing and margins.
`prompts.py` owns composition and exact size accounting. `assistance.py` freezes
the result and keeps the shared execution path. Provider-specific adapters may
offer a tokenizer only with route/model/tokenizer/version evidence and tests;
otherwise retain labeled estimates. The most restrictive fallback governs
admission. If any effective route capacity is unknown, do not display a qualified
window percentage. Preserve the existing explicit unverified-attempt policy
within hard resource bounds; it does not establish that a remote request will fit.

### Acquisition and immutable plan

A shared bounded UTF-8 reader (proposed `core/llm/document_context.py`) serves
attachments and, where compatible, existing Sources/RAG ingestion. It enforces
current absolute/resolved-path/type/ownership and secret checks, handles UTF-8
across chunk boundaries, streams full identity hashing with cancellation, and
builds a sparse byte-to-character range index. Retain BOM/newlines and distinguish
raw byte offsets from Unicode-character ranges. Scan selected content with a
bounded cross-chunk secret recognizer; a chunk boundary must not bypass it.

Large file acquisition does not require full-file materialization in RAM or one
provider request. Use fixed-size buffers and selected immutable ranges. Before
dispatch, revalidate source identity through the existing freshness path; changing
content requires a new preparation, never a silently substituted selection. Do
not use only mtime/size as identity, or keep an unbounded hash/range cache. No
implicit document discovery, symlink following, external tools, binary parsing
or scientific source execution. Larger PDF/DOCX support is excluded; existing
format-specific contracts remain independent.

Proposed `DocumentSelectionPlan` composes existing `CapturedRevision`,
`SourceFragment` and selection/consultation/transmission facts. It records source
identity, physical captured extent, exact selected ranges, included/omitted ranges,
strategy and full/partial/unknown coverage. Full coverage requires evidence for
the whole relevant source, not just a complete read or a few retrieval matches.
The UI shows understandable coverage; hashes/IDs stay in optional Audit/inspector.

Full document is admitted only if every mandatory range fits all route/resource
budgets. Excerpt means explicitly chosen ranges. Retrieval reuses existing RAG
collection/embedding/query services and their independent stage permissions,
including their acquisition limits; changing attachments alone cannot imply that
RAG now supports larger files. Staged analysis is a bounded job plan with stage
count, coverage obligations, cost/call estimates and explicit stage authorization.
If no existing permission covers a stage, offer it as unavailable until reviewed;
never dispatch it under a conversational compaction grant. No staged process may
label partial results as complete without satisfying its coverage contract.

### Complexity and resource obligations

For B source bytes, K index entries, S selected text and T serialized request,
stream identity checks in O(B) time with O(buffer + K + S) acquisition memory,
then O(T) bounded serialization. Avoid repeated full string joins and per-fragment
full-history copies. Measure peak simultaneous raw/Unicode/JSON/native/caller
buffers, not just S. Freeze selected text once and share immutable references;
include them in the existing session residence admission. No new persistent
document store or invisible spool. Disk-backed temporary snapshots would require
a separately explicit retention/quota/deletion contract before implementation.

## 4. D2 architecture — expandable bounded reading

Keep `TranscriptTurn`/Conversation originals authoritative. Extend the existing
virtualized row and worker/cache path; do not replace the transcript renderer.
Collapsed rows show a compact initial portion. Show more opens a bounded inner
scrolling reader; collapse restores the prior transcript anchor. It must read
through the whole original via incrementally loaded windows, not turn every scroll
into a Next part click or allocate the whole message as a rich QTextDocument.

Store expansion/scroll anchors by RAM owner token, turn identity/text revision and
style; invalidate on edit/close and reject stale worker results. Keep bounded
render windows/LRU and current math subprocess/image quotas. Build lightweight
range/fence indexes off the GUI thread where needed. Split fences/math honestly:
unalignable or oversized notation stays literal, with an indication that only a
portion is rendered. Never modify raw Markdown or scientific notation to repair
display. Resize/paint/typing must not acquire files, estimate provider capacity,
prepare or authorize work.

Choose a font/DPI-scaled viewport height capped by the dock/available screen;
preserve keyboard selection/navigation, focus return, accessible action labels,
Light/Dark and docked/floating layout. Copy original Markdown and code blocks must
still freeze complete original identity across nested UI events. Find is optional:
bounded worker search with cancellation/match caps, not a general text editor.
Measure expansion/collapse/scroll latency and resident bytes at DPR 1.0/1.5 on
recorded reference hardware before freezing viewport/cache constants. Existing
resource ceilings are starting constraints, not proof of scalability.

## 5. D3 architecture — actionable recovery and deliberate loss consent

Move classification/action selection into a small immutable
`ContextRecoveryDecision` at the service/viewmodel boundary (proposed core
`recovery.py`, Workbench `viewmodels/context_recovery.py`). Reuse UX2-R-F's actual
diagnostics and request-scoped markers, rather than rebuilding its fixes in new
GUI conditionals. Widgets display one primary cause, meaningful available actions
and optional technical details. Send must have either a valid path or a visible
reason/action explaining its inactive state.

| Cause | Offered strategies / forbidden shortcut |
|---|---|
| Mandatory document exhaustion | Explicit smaller ranges, reviewed retrieval/stages, output adjustment or explicit route selection; **no futile conversation-compaction retry** |
| Historical context omission | Local re-admission, strict compaction if eligible, larger qualified route, then eligible explicit loss proposal |
| Strict detail floor/target infeasible | Light if useful, strict smaller whole-pair frontier, larger route, or explicit reduced-fidelity proposal |
| Invalid/incomplete/provider failure | Preserve state; explain format/finish/connection cause; bounded explicit retry or another user-selected method; never relabel incomplete output as a successful lossy summary |
| Source drift/unavailable | Re-select/re-consult exact source, then reprepare; no stale payload or automatic reading of replacement files |
| Expired/revoked permission | Review/renew the operation's scope, without borrowing another permission |
| Unknown capacity | Labeled uncertainty and bounded existing unverified policy, not fabricated free tokens |
| No eligible history / no strategy | Explain compaction cannot help, preserve draft, offer valid document/route actions or a safe stop |

Order applicable actions: local preparation; policy-compliant input/output
reassessment; strict history compaction; explicit qualified route selection;
explicit document excerpts/retrieval/stages; then deliberate loss for eligible
historical scope. Do not change source, endpoint, model, fallback or budget policy
silently. Unchanged failures remain bounded; no extra provider calls on merely
opening a recovery dialog. An unchanged complete fitting ordinary request may
continue through its independent authorization as in UX2-R-F.

### Reduced-fidelity proposal and permission

Proposed `ReducedFidelityProposal` is immutable and binds RAM owner token (not
logical identity alone), project/conversation, exact historical coverage hashes,
previous summary identity/fidelity, preparation/request hash, strategy/target,
selected profile/effective destinations including fallback alternatives, epoch,
pinned facts/ranges and potential-loss categories. Explain source scope, estimated
recovery/calls/tokens when estimable, known omissions, unknown semantic omissions
and original availability. No estimate is a guarantee that the next request fits.

Offer deliberate choices: Continue with reduced-fidelity summary; Keep full
information and choose another method; Inspect details; Cancel and keep my
question. No default selection, dismissal or closing action grants permission.
Existing ordinary Send and strict automatic-compaction consent do **not** cover
the extra loss. Use the existing immutable preview/ExecutionAuthorization and
shared client, with an operation-specific typed decision receipt and enforced
purpose checks. Strict `ConsentOwner.scope()` must continue refusing a mismatched
lossy purpose. This is an additive narrow operation decision, not a second
permission backend or UX2-E's future general configurable consent policy.

Approval permits one bounded operation with the exact proposal/strategy and
disclosed shared-client retry/fallback envelope; a new operation needs a fresh
decision. Binding
changes, source/pin edits, project/profile/route/fallback changes, revocation,
owner disposal or cancellation invalidate it. Keep freshness/resource checks at
all existing dispatch checkpoints and metadata-only owner-bound Audit receipts.
An S1 notification can never be attached to reopened S2, even if logical identity
matches. Ordinary remote question continuation still needs its own permission.
If fitting this operation requires a breaking/general authorization redesign,
stop rather than infer permission from this design.

The user may pin exact original spans/facts as mandatory retention constraints,
using existing explicit History/source identities and normal admission. These are
not scientific verification or privileged instructions. A generic loss decision
cannot waive them. If pinned material cannot fit or a generated summary omits it,
reject/offer another strategy; never install a silently weakened summary.

### Fidelity, acceptance and lineage

Keep strict generation preferred. Prioritize current goals and continuing user
requirements without elevating historical instructions to product policy,
decisions/corrections, parameters
and units, assumptions/model structure, verification status, contradictions, open
questions and source uncertainty. Never invent values or reconcile a conflict by
guessing. Loss consent changes the permitted retention contract, not the
scientific validity of statements. Complete-output, scope/identity, structural,
size and mandatory-pin checks remain required even for reduced fidelity.
Light/Normal/Strong remain strict detail/size policies. Reduced fidelity is an
orthogonal deliberate decision; choosing Strong is not consent to information loss.
Omission permission is not invention permission: newly asserted scientific
quantities absent from the prepared originals/pins must not be introduced as
retained facts. Lexical matching alone cannot prove correct parameter association
or semantic preservation; maintain attribution/uncertainty and author verification.
Document summarization, if a separate staged document plan offers it, retains its
own document scope/permission and cannot borrow this historical-loss decision.

Design a versioned summary fidelity tag: strict generated; deliberately accepted
reduced fidelity; user-authored/edited. Incomplete and fidelity-rejected generations
remain rejected outcomes, not operational summaries; originals retain original
status. Show reduced fidelity in the optional inspector and relevant diagnostics.
Known missing expressions may be reported without claiming a complete semantic
omission inventory. Optional inspection is not a disguised technical-span approval
requirement after the deliberate risk decision.

Preserve bounded coverage/lineage and propagate the least-preserved fidelity of
ancestors: a strict recompression of an already lossy summary remains lossy.
Restoring strict classification requires rebuilding from authoritative originals
under a complete strict plan, not merely retitling a summary. Original turns remain
intact; technical provenance stays separate from semantic payload. Do not silently
reinterpret legacy manual/generated records, or turn old strict approval into
loss approval. RAM-only compatibility/migration must be explicit. Any new durable
summary/document persistence requires separate version/retention/quota/deletion
contracts; History remains default-off and restores originals without transient
summary/consent state.

State transitions: prepared -> classified failure -> local alternative or strict
attempt -> preserved failure or accepted strict summary. Eligible strict failure
may lead to proposal -> deliberate approval -> separately authorized generation
-> admission -> installed **lossy accepted** summary. Decline, cancel, revoke,
stale owner/source or rejected output returns to the prior context/draft with an
actionable terminal state. No failed path installs partial text, loses originals,
loops automatic calls or launders loss into scientific truth.

## 6. Phases, editable source and acceptance gates

All phases below are **proposed, not implemented**. They depend on the acceptance /
integration gate in section 1, then validated local predecessors. Inspect actual
saved source again before editing. Existing declarative/scientific code and
external Modelica/FMU/R/PKNCA boundaries are read-only throughout.

| Phase | Small coherent source set (proposed additions identified) | Validation/acceptance |
|---|---|---|
| D1 — resource policy, reader, immutable document plans and route admission | Existing `core/llm/{contracts,context,prompts,rag,source_context,assistance}.py`, Workbench service/viewmodel/context controls; proposed `core/llm/document_context.py` and focal document-context tests | First benchmark existing amplification; configure bounded expanded policy. Real synthetic UTF-8 files beyond former 96k selection thresholds; full/excerpt/retrieval/staged coverage, raw/character offsets, hashes, escaping, cancellation, source drift, secret boundary cases, every fallback, unknown capacity. No omitted mandatory selections or implicit stages; no second backend |
| D2 — bounded expanded message reader | Existing `widgets/{assistant_transcript,assistant_rendering}.py` and targeted transcript/rendering tests; read-only Conversation/History originals | Long text/Markdown/fences/math/Unicode, repeated expand/collapse, rapid scroll, stale result cancellation, complete copy, theme/focus/keyboard/docked/floating, DPR 1.0/1.5; measured memory and GUI latency. No new math/LaTeX capabilities |
| D3 — recovery decisions and operation-specific loss proposal | Existing continuity/assistance/contracts and Workbench service/viewmodel/continuity/context controls; proposed recovery core/viewmodel and tests | Realistic constrained PK/PD histories; strict success/failure, explicit loss consent/decline/inspect/cancel, pinned facts, incomplete output rejection, exact scope/epoch/route revocation, disposal/reopen, bounded retries, no extra sends. No general UX2-E consent or new file authority |
| D4 — bounded cross-layer matrix, evidence and handoff | New focused integration/performance fixtures; existing continuity/budget/source/Memory/session/renderer regressions; canonical reports/roadmaps only unless a reproduced defect justifies code | Ten scenarios below, independent review focused on new boundaries, then author real-provider smoke. No fake-first-to-functional acceptance promotion |

D1 may be split internally into measured-policy/reader and mode-admission commits
so no speculative staged executor is smuggled into a reader change. A mode is
not called supported until its preparation, authorization, coverage and failure
tests pass. Each increment gets one coherent local commit and exact receipt before
continuing. Any new significant dependency, migration or wider permission contract
needs explicit disposition, not a compatibility shim or unreviewed exception.

D4 matrix: ordinary continuity; larger full/excerpt document; multiple documents
whose mandatory sum cannot fit; automatic invalid/incomplete summary; deliberate
loss accepted; loss declined; long-text reading/copy; switch/close/History reopen
with late Qt notifications; unknown capacity; scientific values/units/decisions/
competing hypotheses and corrections. Assert original preservation, truthful
full/partial/lossy labels, exact provider-call counts and independent authorization.

Use canonical wrappers in `om_env` (or explicitly recorded disposable validation
environment). Proposed new test paths must be created in their phase, not treated
as already present. Representative future commands:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_document_context.py tests/test_llm_message_budget.py tests/test_llm_context_plan.py --timeout 240 --maxfail 1
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_document_context.py tests/gui/test_workbench_context_continuity.py tests/gui/test_workbench_continuity_smoke_recovery.py --timeout 240 --maxfail 1
```

Add narrowly selected transcript, Sources, RAG, Memory, sessions and new recovery
tests for D2–D4. Record exact disjoint lists/results rather than summing overlapping
focal runs. Run changed-file Ruff, import provenance, lifecycle, Git integrity,
whitespace and Qt-settings checks; capture native UI and measured performance
where available, marking skips honestly. No entire scientific or historical
2,172-test matrix by default. No real provider credentials/calls in automated tests.

## 7. Validation of this design and coordination

This execution validates F2 separately; D1–D4 validation is static source/contract
inspection plus documentation lifecycle/whitespace checks, **not implemented feature
tests**. Source diffs on the planning successor must contain documentation only.
The original real-provider UX2-R-F failure remains unclassified without its Audit
admission/finish/level evidence. An eventual real-provider scientific-functional
smoke remains required even if all future fake-provider matrices pass.

Executed documentary checks (all exit 0; logs under
`notes/agent-runs/2026-11-04/`):

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label assistant_design_lifecycle --hard-timeout 120 -- python tools/agent/check_notes_lifecycle.py
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label assistant_design_git --hard-timeout 120 -- git fsck --no-reflogs
git diff --check
git ls-remote --heads origin main codex/l6-ux2-r-f-scientific-smoke
```

Receipts: `assistant_design_lifecycle_152744.log`,
`assistant_design_git_152744.log`. Git whitespace/ref output is retained in the
task trace; remote main still matches the section-1 base and no remote UX2-R-F
branch was returned. A final staged diff must contain only this design and the
two additive roadmap records, with no runtime, environment, notebook or test
changes relative to F2 `e426fa9`. F2's 55 tests/native-kernel result are its own
evidence, not D1–D4 feature tests. No UI/performance/real-provider design claims
are validated by documentary checks.

UX2-E owns general configurable conversational consent; D3 owns only its exact
loss proposal. UX2-M owns advanced LaTeX; D2 preserves current renderer contracts.
UX3 owns provider qualification, tools, Internet and general Jupyter development;
this design consumes verified capability facts without implementing those phases.
F2 environment maintenance is independent and does not qualify those features.
Scientific result provenance is not document or compaction operational provenance.
**C3 / RDX3-RESULT-PROVENANCE-01 — WITHDRAWN BY AUTHOR / NOT REQUIRED · 30-11-2026.**
The [current decision](../pyxcybsim_llm_v1_roadmap.md#rdx3-result-provenance-01--obligación-residual-de-productores)
withdraws the producer-provenance extension. Existing scientific and
documentary provenance boundaries remain binding.

## 8. Roadmap execution handoff

Recommended next phase: **integration/acceptance gate, then D1 measurement and
policy/reader**, not production edits on this planning branch. Recommended executor
prompt: `.github/prompts/action-execute-roadmap-phases.prompt.md`; default
`ROADMAP_EXECUTION_MODE = stop_after_each_phase`. Automatic continuation later
requires that executor prompt, explicit `auto_continue_until_blocked` and a fresh
instruction after the integration gate; this planning artifact grants none.

Ready-to-use next prompt:

> Verify an author-accepted feature baseline incorporating UX2-R-F candidate
> `eb504eea1ffe25f87e0fcea91da975734ade45ba` or its explicitly accepted replacement,
> and the independent F2 disposition. Read AGENTS.md, copilot instructions,
> action-execute-roadmap-phases, this design and current validation reports.
> If acceptance/integration is absent, stop before production edits. Otherwise
> create the authorized D1 branch from that exact clean baseline. Measure current
> acquisition/materialization/serialization costs before choosing resource policy
> maxima. Implement only the D1 measured policy/reader slice in the listed source
> files, create its focused tests, and run canonical validation. Preserve scientific
> semantics, strict/reduced-fidelity separation, all-route budgets, immutable
> authorization and owner-bound Audit. Do not implement D2/D3 loss execution early,
> general consent, new binary parsing, Internet, scientific smoke or publication.

Independent review should examine new budget/resource intersections and exact
payload sizes; source/range/coverage identity; loss/pin consent and fidelity
lineage; stale session/late-result isolation; bounded retries/calls; and original
copy/render memory behavior. Author re-smoke should repeat the ten D4 scenarios,
inspect actual scientific omissions/contradictions, record routes/levels/finish
evidence, and explicitly disposition scientific-functional acceptance. None of
those acceptance results is asserted by this design.

## 9. Authorized execution addendum — 2026-11-04

The author explicitly lifted the historical section-1 gate after publication of
UX2-R-F at `6ac1f2d887aedfff35d8ccfdd15fa77d99c61e4b`. Execution mode is now
`auto_continue_until_blocked` through D4 on an isolated feature worktree. F2 and
this design were integrated by authorized `cherry-pick -x`; earlier design-only
records remain historical. Runtime decisions, measurements and per-phase evidence
are recorded in [the implementation report](../validation/assistant_document_context_d1_d4.md)
and the canonical LLM roadmap. No publication or acceptance is implied.
