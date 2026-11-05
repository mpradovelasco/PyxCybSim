# UX2-E conversational consent and context presentation

**Implemented and validated locally on 2026-11-05. Independent review pending.**

## Integration and source scope

GitHub `main` and `codex/assistant-document-context-d1-d4` pointed to
`4ad5af66e64545ffbeabf3c48bedf9ac4e925a06`. The clean author-smoke commit
`d6c614eaceb8abbdc16fc6a436b349ad9e4743bc` was its immediate child. Its diff
contained exactly the roadmap and D1–D4 validation report. The existing clean
checkout was the only registered worktree and matched the `om_env` editable
import. `codex/l6-ux2-e-conversation-consent-context-ux` starts directly at the
smoke commit. The original `codex/assistant-author-smoke-acceptance` branch still
points to `d6c614e`. All feature commits are local.

| Increment | Local commit | Source ownership |
|---|---|---|
| E1 | `a51b46b` | USER interaction preference, `ConsentOwner` and Workbench confirmation |
| E2 | `684bf4b` | Workbench coordinator and shared dispatch observation |
| E3 | `5891783` | Context accounting presentation |
| E4 | `0d9b29c` | Summary inspector and original coverage presentation |
| E5 | This closeout commit | Workbench cleanup, visible caption, final tests and documentation |

The implementation uses the existing shared LLM consent, settings and continuity
contracts. The Workbench owns the controls and projections. The one-job
coordinator continues to own preparation, cancellation and delivery. Tests,
packaged help and this report accompany those sources. Raw logs and native captures
are derived evidence under `notes/agent-runs/2026-11-05/`.

### Files inspected

- `AGENTS.md`, `.github/copilot-instructions.md`, `doc/guia_operativa_agentes_pyxcybsim.md`,
  `doc/documentation_lifecycle.md` and `doc/pyxcybsim_llm_v1_roadmap.md`.
- UX2-R and UX2-R-F in `doc/validation/ux2_r_context_continuity_redesign.md`,
  `doc/design/assistant_document_context_and_recovery.md`, the D1–D4 report, command
  receipts and independent-review handoff, including the 2026-11-05 author entry.
- Shared `continuity`, `compaction_consent`, `context`, `recovery`, `assistance`,
  `client`, `contracts`, `profiles` and `state` under `core/llm/`. Workbench
  `llm_assist_service`, `llm_profile_service`, Assistant dock, execution worker,
  Conversation, continuity, session and recovery widgets, profile controls and
  packaged Assistant help. Core and GUI test paths appear in the receipts below.

### Files changed

- Shared LLM `core/llm/{compaction_consent,continuity,contracts,state}.py`.
- Workbench `gui/pyxcybsim_workbench/main_window.py`, `services/llm_assist_service.py`,
  `widgets/{assistant_continuity,assistant_sessions,llm_assist}.py` and
  `resources/help/assistant-workflows.md`, with those subpaths relative to the Workbench package.
- `tests/test_llm_context_continuity.py` and
  `tests/gui/{test_assistant_context_recovery,test_assistant_document_workflow,test_workbench_context_continuity}.py`.
- This report and `doc/pyxcybsim_llm_v1_roadmap.md`.

## Consent and context behavior

- **Ask each time** approves one prepared strict historical compaction. The user
  can inspect the exact payload. Confirmation produces the existing typed
  `ExecutionAuthorization` for that preparation. Local routes use current
  operation policy. A remote primary or fallback requires remote approval.
- **Offer session approval** is the default for existing settings. This preserves
  the prior prompt behavior. Saving either option changes how the Assistant asks.
  An explicit approval creates the RAM grant. It covers strict compaction of
  eligible older exchanges and the previous summary within the active owner,
  conversation, project, profile, model, effective destinations and fallbacks.
  The owner and shared client recheck scope and freshness for each exact operation.
  Manual approval leaves the automatic toggle under user control.
- Turning off automatic compaction or choosing **Revoke session grant** clears
  the active grant. A saved preference change in the Workbench revokes its
  recorded grants, including inactive owners, and expires the pending preparation.
  Route and policy changes invalidate mismatched grants. Cancel expires the
  pending operation. Closing the conversation or Workbench revokes its grants.
  Hiding the dock retains the live session owner. Opening a closed conversation
  from History creates a fresh owner. Selecting an already active conversation
  returns to that same live owner. USER defaults store only `each` or `session`.
- Ordinary remote questions, Tools, Sources and RAG keep their own exact-stage
  authorizations. D3 keeps independent explicit loss acceptance and transmission
  approval. The roadmap's earlier goal of skipping confirmation for future
  ordinary cloud questions would require authorization of unseen payloads under
  a new policy. Ordinary remote Send retains confirmation of every prepared stage.
- **UX2-OBS-01** displays local preparation and pre-dispatch checks, then
  compaction at provider invocation, resumption after summary acceptance and
  answer generation at its own invocation. Waiting for remote approval is distinct.
  A cache hit can complete without the generation stage. Terminal status and
  existing recovery actions cover success, cancellation, refusal and failure.
- **UX2-OBS-02** compares `Plan.original_text` and accepted `Summary.text` in
  UTF-8 bytes. The historical input includes speaker labels and can include the
  previous summary and protected quotations. Context status shows that reduction
  separately from the last prepared generation's estimated occupancy in budget
  units, applicable qualified window and output reservation in tokens, and
  framing and margin in budget units. Unknown capacity shows no occupancy
  percentage. Application input is reported in characters. Admission calculations
  and the compaction trigger use the existing estimator and thresholds.
- **UX2-OBS-03** explains eligible older exchanges, separate intact recent turns
  and access to originals. It shows the count of covered complete pairs, first
  and last covered message positions, level, fidelity and known lexical omissions
  from the accepted record. The positions can span gaps. The inspector checks
  the live original coverage locally. It explains independent documents,
  attachments, Sources, RAG and Scientific Memory and keeps technical provenance
  in Audit. Editing and discarding keep the same owner and current-record checks.
  Protected quotations and D3's loss and omission rules retain their authority.

## Validation receipts

All Python commands ran from the repository root with this prefix. The test
wrapper selects `sandbox and not slow` and records the expanded command and
before/after QSettings receipts. GUI runs set both Qt variables below.

```powershell
conda run --no-capture-output -n om_env python
$env:PYXCYBSIM_S3_QT_PLATFORM='windows'
$env:QT_QPA_PLATFORM='windows'
```

Append each command line below to the Python prefix. Log basenames are under
`notes/agent-runs/2026-11-05/`.

```text
# E1 core
tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_context_continuity.py tests/test_llm_reduced_continuity.py tests/test_llm_profile_preferences.py --timeout 180
# E1 GUI
tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_context_continuity.py tests/gui/test_assistant_context_recovery.py --timeout 180
# E2 GUI
tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_context_continuity.py tests/gui/test_workbench_continuity_smoke_recovery.py tests/gui/test_assistant_document_workflow.py --timeout 180
# E3 core
tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_context_continuity.py tests/test_llm_message_budget.py --timeout 180
# E3 GUI
tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_context_continuity.py tests/gui/test_workbench_continuity_smoke_recovery.py --timeout 180
# E4 GUI
tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_context_continuity.py tests/gui/test_assistant_context_recovery.py tests/gui/test_assistant_document_workflow.py --timeout 180
# E5 core
tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_context_continuity.py tests/test_llm_reduced_continuity.py tests/test_llm_message_budget.py tests/test_llm_profile_preferences.py tests/test_llm_profile_configuration.py tests/test_llm_history.py --timeout 180
# E5 GUI
tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_context_continuity.py tests/gui/test_assistant_context_recovery.py tests/gui/test_assistant_document_workflow.py tests/gui/test_workbench_continuity_smoke_recovery.py tests/gui/test_workbench_llm_sessions.py tests/gui/test_workbench_llm_profile_editor.py --timeout 240
# E5 DPI, once with QT_SCALE_FACTOR=0.8 and once with QT_SCALE_FACTOR=1.2
tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_context_continuity.py --timeout 120 -- -k native_continuity_controls_keyboard_summary_and_originals
```

| Run | Exit / result | Log |
|---|---|---|
| E1 core | 0 / 174 passed | `pytest_sandbox_tests_test_llm_context_continuity.py_tests_test_llm_reduced_continuity.py_tests_test_llm_profil_111116.log` |
| E1 Windows GUI | 0 / 59 passed | `pytest_sandbox_tests_gui_test_workbench_context_continuity.py_tests_gui_test_assistant_context_recovery.py_111116.log` |
| E2 Windows GUI | 0 / 50 passed | `pytest_sandbox_tests_gui_test_workbench_context_continuity.py_tests_gui_test_workbench_continuity_smoke_recove_111553.log` |
| E3 core | 0 / 243 passed | `pytest_sandbox_tests_test_llm_context_continuity.py_tests_test_llm_message_budget.py_112107.log` |
| E3 Windows GUI | 0 / 45 passed | `pytest_sandbox_tests_gui_test_workbench_context_continuity.py_tests_gui_test_workbench_continuity_smoke_recove_112107.log` |
| E4 Windows GUI | 0 / 68 passed | `pytest_sandbox_tests_gui_test_workbench_context_continuity.py_tests_gui_test_assistant_context_recovery.py_tes_112511.log` |
| E5 core | 0 / 396 passed | `pytest_sandbox_tests_test_llm_context_continuity.py_tests_test_llm_reduced_continuity.py_tests_test_llm_messag_113007.log` |
| E5 Windows GUI, measured DPR 1.25 | 0 / 109 passed | `pytest_sandbox_tests_gui_test_workbench_context_continuity.py_tests_gui_test_assistant_context_recovery.py_tes_113327.log` |
| E5 Windows GUI, measured DPR 1.0 | 0 / 4 passed | `pytest_sandbox_tests_gui_test_workbench_context_continuity.py_113451.log` |
| E5 Windows GUI, measured DPR 1.5 | 0 / 4 passed | `pytest_sandbox_tests_gui_test_workbench_context_continuity.py_113500.log` |

The E5 GUI run at `113008` also passed 109 tests before the visible button
caption and final import formatting. Counts overlap. QSettings guards reported
`UNCHANGED`. The test logs report a Windows access warning for the existing
`.pytest_cache` path. Test execution and the isolated QSettings receipts completed.
Native cases cover Light and Dark, docked and floating, transcript and inspector
geometry, accessible descriptions, Space, Tab, Escape and keyboard selection of
the consent preference. The final DPI receipts record `SUMMARY_CAPTURE` and
`CONTINUITY_CAPTURE` PNG paths. Visual inspection included the DPR 1.0 light
docked Conversation and DPR 1.5 dark floating Conversation and inspector.

| Check | Command after Python prefix, or standalone Git command | Exit / log |
|---|---|---|
| Environment | `tools/agent/env_check.py` | 0 / `ux2e-env.log` |
| Import origin | `-c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"` | 0 / `ux2e-import.log` |
| Changed-file Ruff | `tools/agent/check_changed_ruff.py --base d6c614eaceb8abbdc16fc6a436b349ad9e4743bc @files` with `$files=@(git diff --name-only d6c614eaceb8abbdc16fc6a436b349ad9e4743bc -- '*.py')` | 0 / `ux2e-ruff-final.log`, zero new diagnostics |
| Documentation lifecycle | `tools/agent/check_notes_lifecycle.py` | 0 / `ux2e-lifecycle.log` |
| Git integrity | `tools/agent/run_monitored.py --hard-timeout 180 --label ux2e-git-fsck -- git fsck --full --no-dangling` | 0 / `ux2e-git-fsck_113441.log` |
| Whitespace | `git diff --check d6c614eaceb8abbdc16fc6a436b349ad9e4743bc HEAD` | 0 / `ux2e-git-final.log` |
| Remote tips | `git -c credential.interactive=never ls-remote --symref origin HEAD refs/heads/main 'refs/heads/codex/assistant*' 'refs/heads/codex/l6-ux2-e*'` | 0 / `ux2e-remote.log` |

Initial restricted execution hit Git credential helper and index-lock errors
(exit 128), and Conda launch failed (exit 1). Managed escalation resolved each
within the same checkout and `om_env`. The first changed-file Ruff check reported
one import formatting diagnostic (exit 1, `ux2e-ruff.log`). The final check passes.

## Independent-review handoff

1. Trace stored prompting mode, live `ConsentOwner` grant, exact prepared
   authorization and explicit D3 loss acceptance as four decisions. Probe changed
   fallback and model, stale dialog acceptance, and ordinary Send after strict
   or reduced compaction. A checked preference must never be sufficient for egress.
2. Review revocation through disable, explicit Revoke, settings changes, Workbench
   close, History reopen and session-owner switching. Inspect the pending exact
   operation's cancel token, the client's freshness checks and late Audit delivery.
   USER settings and History must contain only their respective durable records.
3. Compare the visible UTF-8 reduction with a multilingual exact historical
   payload. Check the separate admission estimate on all qualified routes and
   mixed or unknown routes. Examine the output reserve, framing and margin units.
4. Compare the inspector's pair count and boundaries to actual original references
   with ineligible gaps. Verify strict, reduced and user-edited lineage and the
   known-omission count. Probe document and Sources exclusion, pin-edit rejection,
   original-message integrity and passive inspection without provider activity.
5. Reproduce the activity transitions with blocked fake providers before and
   after invocation. Inspect recovery after refusal, failure, cancellation and
   cache completion. Use native Qt for layout and focus checks.

The evidence is fake-first. Semantic omission detection remains partial.
Real-provider qualification and global L6-UX2 acceptance remain pending. The earlier mixed Qt
offscreen crash remains unresolved. This campaign used the Windows Qt backend
and omitted the full D1–D4 matrices and paid provider smoke. The earlier author
verdict remains **AUTHOR SCIENTIFIC-FUNCTIONAL SMOKE — PASS, WITH MINOR UX OBSERVATIONS**
for the workflows the author exercised. Publication requires separate author approval.

**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**
