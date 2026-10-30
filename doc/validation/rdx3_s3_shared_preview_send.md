# RDX3 S3 — Shared Preview/Send integration

Date: 2026-10-30. **S3 — PASS / IMPLEMENTED AND VALIDATED / INDEPENDENT REVIEW PENDING.**
**Publication is not authorized. Independent review is pending.**
Branch: `codex/rdx3-source-context-s3`. Base: published S2 acceptance
`d21baf6c559c9369d93ed129ebda380ffc2b258b`.
Authority: the author's S3-only bounded implementation instruction, with
`ROADMAP_EXECUTION_MODE=stop_after_each_phase`. The
[source contract](../design/rdx3_traceable_scientific_source_context.md) and
[roadmap §37](../pyxcybsim_llm_v1_roadmap.md#37-rdx3-source-context-rebase--traceable-scientific-source-context)
remain normative. Earlier phase/publication decisions are historical and unchanged.

## Verified starting gate and inspected scope

Classification: implementation with documentary closure. Affected layers:
shared LLM preparation/currentness and the Workbench source adapter/presentation.
Saved source files remain authoritative for capture; no scientific source,
generated Python, notebook, dataset, metric or export was edited.

GitHub's connected `GET /repos/mpradovelasco/PyxCybSim/branches/main` returned
the exact base above, message `docs: record S2 author acceptance and direct
publication authority`, parent `2414bd46275c1586914aa67de67cfd6516ba893a`.
`git fetch origin main` refreshed the local tracking ref. Git ancestry checks
confirmed original S2 `50373eda4668573f4767e8ae2dcd4c813c7f20de` and S2-R1
`2414bd46275c1586914aa67de67cfd6516ba893a` in that main. Local HEAD matched;
index/tree were clean. The authorized branch was created from `origin/main`.
S0/S1/S2 branches were retained. No checkout or environment was created.

Inspected: `AGENTS.md`, `.github/copilot-instructions.md`,
`doc/guia_operativa_agentes_pyxcybsim.md`, the complete S0 contract, roadmap §37,
S2 validation/acceptance, `doc/documentation_lifecycle.md`, and
`.github/prompts/action-execute-roadmap-phases.prompt.md`. Code/API inspection:
`core/llm/{source_context,source_relationships,rag,assistance,context,contracts,
prompts,messages,client,cache,state,profiles,workflows}.py`, the Workbench
assistance service/viewmodel, `llm_assist.py`/`assistant_context.py` widgets,
their focused existing tests, `tools/agent/run_tests.py`, Qt storage guards and
lifecycle/monitored wrappers.

The existing `om_env` resolves to
`C:\DesarrolloyDatos\Areas\Working\Python\om_env\python.exe`; `core` resolves
to this checkout's `core/__init__.py`. `env_check.py` returned exit 0 with zero
required failures. Initial restricted-shell Git/Conda launch failures were
classified as sandbox/environment operation and retried successfully with
managed escalation; no ACL or sandbox policy was changed.

## Interfaces and the single request path

1. S2 discovery/consultation still produces `SourceObservation` with an authorized
   `SourceFact`/`SourceContent`. Discovery/reference relations add no content.
2. New immutable `SourceContextSelection(fact, fragments)` accepts only exact,
   ordered, disjoint subsets of consulted text. `selected_source_context` maps
   each fragment to the existing `SuppliedContext`, role `selected_source`.
3. Its existing locator binds logical target/authority, raw revision, extraction
   identity/representation, consultation evidence, saved cell metadata, exact
   Unicode offsets, transformations, limitations and omissions. The ordinary
   context item hashes the actual text. Omitted consulted ranges are listed by
   cell and half-open character extent, without serializing their bodies.
4. `LlmQuestionInput` carries the discovery, selected observations and selections.
   `WorkbenchAssistance.sources_context` reacquires only those selected files via
   unchanged S2 machinery and compares the complete facts before preparation/use.
   Distinct notebook cells may contain identical or empty text; they retain their
   independent saved-cell identities rather than the legacy text deduplication.
5. `AssistanceService.prepare(..., sources=...)` checks the exact association of
   reserved source entries and selections. `PreparedQuestion.sources` retains
   that snapshot. `WorkflowService.prepare` only forwards this input to the same
   service. There is no second composition, planner or request serializer.
6. Existing composition/context budgeting, conversation/RAG admission,
   `MessagePlan`/route projections and `PreparedAssistance` produce Preview.
   Captured-source omissions also enter `ContextManifest`/`BudgetAssessment`.
   Sources is mandatory context under the existing all-or-refuse limits: no
   silent clipping, splitting or automatic omission to make a request fit.
7. The existing Preview-bound `ExecutionAuthorization` authorizes the actual
   stage/routes. Selection, consultation and Preview grant no egress. Sources is
   held for generation during embedding stages; its bodies are absent from those
   payloads. Local/remote embeddings retain their separate existing consent.
8. Execution requires the caller-owned live source check. The existing L1
   consistency callback composes that check with source authorization-epoch
   currentness and existing RAG checks at use, cache acceptance and publication.
   A changed/revoked user/project state cannot be rescued by an old cache entry.
   Source identity/representation/fragments are already in context/MessagePlan
   hashes and hence the existing semantic cache identity.

Sources changes emit the existing invalidation/cancellation mechanism, clear
current Preview/consent and require preparation again. Consultation/recheck
updates do likewise. Workers perform disk I/O; pure DTOs and widgets do not.
Preview and its readable summary distinguish Sources fragments and embedding
deferral. Existing History records retain the exact context hashes/locators,
Preview ID, actual route and cache origin. They describe the prepared selection;
they are not independent per-attempt delivery receipts. Exact operation evidence
is presented in the existing result/Audit envelope.

## Consultation and actual operation evidence

`AssistanceOutcome.source_dispatch` and `source_transmissions` project existing
client evidence; they do not instrument transport or change its semantics.

| Shared evidence | Sources report |
|---|---|
| No attempted route, including cancellation before dispatch | `not_dispatched`; no transmission evidence |
| Route attempted but no sufficiently evidenced terminal provider response | `dispatch_unknown`; no invented full transmission |
| Successful or incomplete provider response with an actual route | Exact selected fragments, Preview/auth hashes, actual route, operation ID, route-body hash and response outcome |
| Cache origin present | `cache_reuse_no_new_dispatch`; no new transmission evidence |
| Retry/fallback followed by an actual response | One evidenced terminal operation per source; other attempts remain unknown |

The operation ID identifies this shared execution observation, not a vendor
receipt. The payload hash identifies the prepared route projection. Its existing
`wire_scope` is explicit: `adapter_input` proves the evidenced provider operation
at that scope; native transport has its stronger existing serialized-body scope.
Neither proves complete remote delivery or every failed/retried attempt.
Incomplete output is never converted to successful completion. Workflow response
rejection remains separate from the already observed provider operation.

The Sources page keys observations by logical handle **and** captured content
identity: identical bytes in another file cannot inherit a transmitted label.
It records an authorized operation as dispatch-unknown until the shared outcome
is observed. Closing/cancelling/invalidating the UI may suppress a late result
under the existing lifecycle contract; it retains no affirmative transmission
claim from that missing result. Discovery/New/project reset clears this transient
inventory; existing Audit/History retention policies remain independent.

## Exact modified file set and rationale

| File | Bounded change |
|---|---|
| `core/llm/source_context.py` | Pure exact-subset adaptation and omission extents |
| `core/llm/assistance.py` | Source/context binding, live-check composition and truthful operation projection |
| `core/llm/workflows.py` | Forward Sources to the existing shared preparation |
| `gui/pyxcybsim_workbench/services/llm_assist_service.py` | S2 reacquisition/currentness, shared context adaptation and Preview details |
| `gui/pyxcybsim_workbench/viewmodels/llm_assist.py` | Immutable explicit input snapshot fields |
| `gui/pyxcybsim_workbench/widgets/assistant_context.py` | Selection-change signal, independent consultation/operation presentation |
| `gui/pyxcybsim_workbench/widgets/llm_assist.py` | Existing Preview/consent/Send and cancellation integration |
| `tests/test_llm_source_integration.py` | New focused shared-service fake-first regression cases |
| `tests/gui/test_workbench_source_integration.py` | New adapter, Qt offscreen/native and cache-boundary cases |
| This report and roadmap §37.4 | Canonical implementation/review handoff; no publication authority |

`client.py`, `cache.py`, authorization policies, context budgeting, MessagePlan,
RAG acquisition and state/history codecs are unchanged. No dependency, provider,
permission store, cache, history path or independent invalidation system was added.

## Validation evidence

All commands run from the repository root using the same existing `om_env`.
The shell resolves `conda` through
`C:\Users\usuario\anaconda3\Scripts\conda.exe`. No credentials, real provider
requests, simulations or scientific/external-runtime acceptance are involved.
Qt fixtures isolate native QSettings; wrapper snapshots must report `UNCHANGED`.
Logs below are retained operational evidence under
`notes/agent-runs/2026-10-30/` and are intentionally not committed.

Canonical combined command (explicit focal paths, **not** a general suite):

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_source_context.py tests/test_llm_source_integration.py tests/test_llm_context.py tests/test_llm_context_plan.py tests/test_llm_assistance.py tests/test_llm_contracts.py tests/test_llm_prompts.py tests/test_llm_message_transport.py tests/test_llm_message_budget.py tests/test_llm_client.py tests/test_llm_cache.py tests/test_llm_rag.py tests/test_llm_history.py tests/test_llm_history_codec.py tests/test_llm_conversation.py tests/test_llm_workflows.py tests/gui/test_workbench_source_context.py tests/gui/test_workbench_source_integration.py tests/gui/test_workbench_llm_execution.py tests/gui/test_workbench_llm_budgeting.py tests/gui/test_workbench_llm_prompt_assembly.py tests/gui/test_workbench_llm_persistence.py tests/gui/test_workbench_llm_secondary_views.py --timeout 600 -- -o cache_dir=notes/agent-runs/2026-10-30/pytest-cache-s3
```

New focal tests use `run_tests.py --scope sandbox --paths
tests/test_llm_source_integration.py tests/gui/test_workbench_source_integration.py
--timeout 300 -- -o cache_dir=notes/agent-runs/2026-10-30/pytest-cache-s3`.
The final authorization-boundary check adds `tests/test_llm_assistance.py` and
`tests/test_llm_workflows.py` to those same paths.

Native Windows Qt command, in a fresh test process with the same private settings:

```powershell
$env:PYXCYBSIM_S3_QT_PLATFORM='windows'
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_source_integration.py --timeout 180 -- -k 'sources_ui or selection_change or identical_bytes' -o cache_dir=notes/agent-runs/2026-10-30/pytest-cache-s3-native
```

Ruff: `conda run --no-capture-output -n om_env python
tools/agent/run_monitored.py --hard-timeout 120 -- python -m ruff check` followed
by the nine Python files in the table above. Final import provenance uses the
same monitored wrapper with the canonical one-line `find_spec('core')` check.
Closure also runs `check_notes_lifecycle.py`, monitored `git diff --check`,
object integrity and final branch/parent/cleanliness checks.

Intermediate evidence is preserved rather than overwritten:

- `...source_c_091843.log`: 172 PASS / exit 0, one auxiliary `.pytest_cache`
  permission warning. Relocating only that test cache under `notes/` removed it.
- `...source_integration.py_092122.log`: exit 1, fixture omitted explicit
  capacity/allowance when changing to expanded selection; five preceding PASS.
- `...source_integration.py_092205.log`: exit 1, RAG fixture lacked an explicit
  matching generation capacity; 25 preceding PASS.
- `...source_integration.py_092238.log`: exit 1, history fixture needed its
  existing explicit schema migration; 27 preceding PASS.
- `monitored_command_092205.log`: initial Ruff exit 1; corrected three import
  ordering issues, one unused test import and the new widget's missing local
  `AssistanceError` import. No policy or production behavior was weakened.
- `...source_integration.py_092349.log`: 29 PASS / exit 0.
- `...source_integration.py_092903.log`: 32 PASS / exit 0, before the final two
  cache-boundary revocation cases.
- `...context.py_092457.log`: first combined 1259 PASS / exit 0.
- `...context.py_093038.log`: second combined 1262 PASS / exit 0, before the
  final authorization-epoch callback addition.

Final saved-file evidence (all exit 0; no test skips or warnings):

| Check | Result | Log under the operational directory above |
|---|---|---|
| Combined focal regression, final code | **1264 PASS** in 142.06 s; includes all 34 new S3 cases | `pytest_sandbox_tests_test_llm_source_context.py_tests_test_llm_source_integration.py_tests_test_llm_context.py_093330.log` |
| Source integration + assistance/workflows after epoch addition | **214 PASS** | `pytest_sandbox_tests_test_llm_source_integration.py_tests_gui_test_workbench_source_integration.py_tests_test__093239.log` |
| Native Windows Qt, final code | **3 PASS**, 15 intentionally deselected by `-k`; platform asserted `windows` | `pytest_sandbox_tests_gui_test_workbench_source_integration.py_093652.log` |
| Ruff, nine changed Python files | All checks passed | `monitored_command_093651.log` |
| Import provenance | Existing om_env and active checkout confirmed | `monitored_command_093343.log` |
| Documentation lifecycle | No lifecycle findings | `s3_lifecycle_093858.log` |
| Staged complete diff whitespace | Clean | `s3_diff_check_093858.log` |
| Git object integrity | Clean | `s3_git_integrity_093858.log` |

The combined offscreen and final Windows-native runs report
`QT_SETTINGS_GUARD=UNCHANGED`; their adjacent `.qsettings-before.json` and
`.qsettings-after.json` files retain the native profile snapshots. Native
deselections are the explicit focal selector, not skipped tests or a runtime gap.
The first simultaneous closure wrappers shared the default second-resolution
filename `monitored_command_093823.log`; that collided trace is not evidence.
They were repeated with unique `--label s3_lifecycle`, `s3_diff_check` and
`s3_git_integrity` logs above. The wrappers themselves were not changed.

## Preserved contracts and remaining review

S2-R1 physical per-file/aggregate read limits, scope, link handling, decoding and
fail-closed acquisition are unchanged. Selection never imports or executes a
source; `.modelspec`/`.experimentspec` retain declarative authority, generated
Python remains derived, and notebooks use only saved document cells. Content is
untrusted data in the existing product policy and JSON context boundaries.
Units, time, solver, ZOH/state jumps, observables, datasets, exports, metrics and
external-runtime boundaries are untouched.

The API can select exact consulted fragment subsets. The current Sources UI
retains S2's whole captured text/all saved cells selection; oversized mandatory
selections are refused and need a smaller explicit source selection. No new cell
editor, automatic clipping, recursive acquisition or environment certification
was added. Provider wire delivery, suppressed late UI results, scientific
correctness and C3 producer provenance are not inferred from source hashes.

Author smoke for the independent review: select a small saved declaration and
notebook in Sources; inspect exact Preview/omissions; decline remote confirmation;
change the selection/bytes; prepare again; then use an independently configured
test/fake provider to inspect the recorded payload and cache reuse. Check keyboard
focus, Escape/close and a project reset at the author's display scaling. A real
provider test would require its own explicit consent and is not S3 PASS evidence.

No S4 qualification/general suite, C3 producers, historical RDX-3/OA-1/FS-1,
L7, LLM Code Readiness or Book Phase 10 was executed or claimed. C3 /
`RDX3-RESULT-PROVENANCE-01` remains **OPEN / UNIMPLEMENTED / NOT WAIVED**.
Next gate is independent read-only review of the exact local commit, followed
by a separate author decision. **STOP after the S3 local commit and report.**
