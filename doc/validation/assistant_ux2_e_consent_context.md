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

## Final E1 consent remediation (2026-11-05)

This focal correction follows reviewed candidate `4bcf98c099773eaaf60484f5ae6f60223f2fa65a`
on `codex/l6-ux2-e-conversation-consent-context-ux`. The starting checkout
and index were clean. Published baseline `4ad5af66e64545ffbeabf3c48bedf9ac4e925a06`
is an ancestor. The author-smoke verdict and the earlier E1–E5 evidence above
remain as recorded.

- **BLOCKER — strict session grant replay.** A second `StateStore` saved
  **Ask each time**. Workbench projected the changed mode and offered an exact
  approval, but the strict grant remained in RAM. After refusal, restoring
  **Offer session approval** reproduced the original settings digest and the
  grant matched again. Reading **Ask each time** during strict preparation,
  approval or a session-authorized execution checkpoint now clears the strict
  grant from each live owner in the Workbench, including inactive sessions.
  Revocation takes effect even if the worker's result is discarded. Restoring
  the saved value requires fresh approval. Same-value reads in **Offer session
  approval** retain valid grants. This uses existing owner locks and observation
  boundaries. A round trip completed entirely between observations has no
  separate persisted revision to identify it.
- **P2 — stale session enablement.** The dialog checked the current saved mode
  before storing the grant, but it could still accept an old preparation after
  a fallback edit. Before recording a session grant, the dialog now calls the
  shared local freshness check. The check re-prepares with the same request
  identity and compares the complete preparation, including resolved profile,
  model, effective routes, fallbacks and authorization epoch. A mismatch
  rejects the dialog, asks for fresh approval and preserves originals and draft.
  The execution-time check still runs at the existing client checkpoints.
  Configuration changes after dialog validation can still expire an approval.

The editable layer is shared LLM consent and preparation freshness plus
Workbench interaction. Changed production files are
`core/llm/assistance.py`, `core/llm/compaction_consent.py` and
`gui/pyxcybsim_workbench/widgets/assistant_continuity.py`.
Permanent regressions are in `tests/gui/test_workbench_context_continuity.py`.
The patch preserves E2 activity, E3 metrics and E4 coverage, as well as
ordinary Send, D3's separate loss decision, scientific validation, context
budgets and document handling. The USER preference and History formats
retain their existing contracts.

### Focal validation receipts

Commands ran at the repository root in `om_env`. The GUI runs used
deterministic fake providers with the native Windows Qt backend. QSettings
guards reported `UNCHANGED`. The three permanent regressions cover the
observed round trip with refusal and fresh approval, stale enablement followed
by valid approval, and policy change during provider setup before invocation.
The focused runs also cover cancellation, owner isolation, History reopen,
D3 loss independence and ordinary remote Send.

```powershell
# Reproduction on the reviewed production source with the first two regressions
$env:PYXCYBSIM_S3_QT_PLATFORM='windows'; $env:QT_QPA_PLATFORM='windows'; conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_context_continuity.py --timeout 120 --maxfail 2 -- -k 'observed_external_preference_round_trip or session_enablement_rejects_fallback' -o cache_dir=notes/agent-runs/2026-11-05/ux2e-e1-fix-cache
# Final native Qt
$env:PYXCYBSIM_S3_QT_PLATFORM='windows'; $env:QT_QPA_PLATFORM='windows'; conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_context_continuity.py tests/gui/test_assistant_context_recovery.py tests/gui/test_assistant_document_workflow.py --timeout 180 -- -k 'external_preference or session_enablement or pre_dispatch_preference or remote_enable_once or ask_each_time or changed_fallback or pending_session_dialog or remote_dispatch_audit or cancel_before_provider_invocation or dispatch_notification_keeps_ram_owner or workbench_close_revokes or scope_changes_revoke or automatic_preserves_pending_question or explicit_loss_and_remote_permission or history_reopen or reduced_fidelity_then_pending_remote_question' -o cache_dir=notes/agent-runs/2026-11-05/ux2e-e1-fix-cache
# Final core
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_context_continuity.py tests/test_llm_reduced_continuity.py --timeout 120 -- -k 'consent or confirmation_preference or live_freshness or loss_route_epoch or loss_never' -o cache_dir=notes/agent-runs/2026-11-05/ux2e-e1-fix-cache-core
```

| Run | Exit / result | Log basename under `notes/agent-runs/2026-11-05/` |
|---|---|---|
| Reproduction | 1 / both expected failures. One extra fake dispatch after the preference round trip and a stale RAM grant after fallback change | `pytest_sandbox_tests_gui_test_workbench_context_continuity.py_132850.log` |
| Final native Qt | 0 / 27 passed | `pytest_sandbox_tests_gui_test_workbench_context_continuity.py_tests_gui_test_assistant_context_recovery.py_tes_133044.log` |
| Final core | 0 / 16 passed | `pytest_sandbox_tests_test_llm_context_continuity.py_tests_test_llm_reduced_continuity.py_133044.log` |

```powershell
conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and Path(spec.origin).resolve().is_relative_to(root) else 1)"
$files=@(git diff --name-only HEAD -- '*.py'); conda run --no-capture-output -n om_env python tools/agent/check_changed_ruff.py --base 4bcf98c099773eaaf60484f5ae6f60223f2fa65a @files
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --hard-timeout 120 --label ux2e-e1-fix-fsck -- git fsck --full --no-dangling
git diff --check 4bcf98c099773eaaf60484f5ae6f60223f2fa65a HEAD
git status --porcelain=v1
```

Import origin, changed-file Ruff, documentation lifecycle, Git object integrity
and whitespace checks completed with exit 0. See `ux2e-e1-fix-import.log`,
`ux2e-e1-fix-ruff.log`, `ux2e-e1-fix-lifecycle.log`, `ux2e-e1-fix-fsck.log`
and `ux2e-e1-fix-git.log` in the same dated directory. One local correction
commit follows the candidate. The remote-tracking references are unchanged.
The prior mixed Qt offscreen crash remains outside this validation.

**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**

## Durable strict-compaction policy revision (2026-11-05)

Starting candidate `39cf4e5205700ae28733121c07857b0a8abc4125` was clean on
`codex/l6-ux2-e-conversation-consent-context-ux` and descended from published
`4ad5af66e64545ffbeabf3c48bedf9ac4e925a06`. This focal correction supersedes
the unobserved round-trip limitation above. The earlier observations,
stale-enable fix, and author-smoke verdict remain as recorded.

### Confirmed blocker and correction

The starting code permitted an additional fake remote dispatch and accepted
its summary after a second `StateStore` saved **Ask each time** and restored
**Offer session approval** without an intervening Workbench read. Both the
configuration digest and the RAM grant matched again. The regression now
asserts two persisted revision advances, no additional dispatch from the
old grant and a successful operation after fresh explicit approval.

The USER `settings.json` holds an optional nonnegative integer
`compaction_policy_revision`. It is separate from the schema version and holds
no permission. Existing USER schemas 2 and 3 read a missing revision as zero
without rewriting the file. Existing explicit migrations and backups are
preserved. The 2-to-3 History migration carries the revision forward.

One StateStore settings-write boundary derives the new value from the current
on-disk state under the existing owner lock. It compares the effective prompting
mode, USER default profile, profile records including route and fallback
identities, USER privacy and credential references. A change advances the
revision once in the same atomic replacement as the settings update. Same-value
policy writes preserve it. The boundary covers the dedicated preference setter,
general save and import, typed put, conditional profile/default/privacy updates,
storage permissions, scoped deletion and History settings writes. History-only
changes preserve the revision. The revision from an imported or stale document
has no authority over the value derived from disk. Conditional profile writes
also compare the reviewed snapshot, so the old snapshot fails after ABA.
Concurrent writers use the existing lock-conflict and retry behavior.

### Authorization and ownership

Strict preparation brackets configuration resolution with revision reads.
Workbench checks the preparation and live policy at delivery before reusing a
grant. The session approval dialog still verifies the complete preparation,
including effective destinations and fallbacks, before recording a grant.
The RAM grant explicitly binds the revision. The exact authorization epoch
also incorporates it through the existing USER snapshot digest. Strict approval,
reuse, the final pre-invocation checkpoint and the worker's terminal check all
revalidate the applicable preparation. Workbench checks again immediately before
applying the summary. The previous observed-**Ask each time** revocation path
still clears live strict grants without treating the preference as consent.

Ordinary Send and D3 keep their independent exact approvals. Their existing
snapshot check sees the USER revision as part of the settings digest. A strict
grant conveys neither remote Send approval nor a D3 information-loss decision.
Scientific pins, source identity, original conversations, History reopen, and
E2–E4 behavior retain their existing contracts.

Freshness is evaluated at the authorization checkpoints. The settings lock
covers the policy write and is released independently of provider execution.
An invocation already dispatched cannot be recalled. Direct file replacement
outside StateStore and unobserved round trips confined to PROJECT settings are
outside the USER revision guarantee.

### Changed files and validation

- Shared settings and authorization under
  `core/llm/{state,contracts,assistance,compaction_consent}.py`.
- Workbench checks in `gui/pyxcybsim_workbench/widgets/assistant_continuity.py`.
- Regressions in `tests/gui/test_workbench_context_continuity.py`,
  `tests/test_llm_context_continuity.py`, `tests/test_llm_profile_preferences.py`
  and `tests/test_llm_profiles.py`.
- This additive validation record.

The commands ran from the repository root in `om_env`. Provider checks were
deterministic and fake-first. The Windows Qt guards reported `UNCHANGED`.
The focal suites exercised normal and adversarial consent, original and
fallback ABA, pre-dispatch cancellation and policy changes, late result
rejection, owner isolation, History reopen, source freshness, and D3 loss
and pin protection. They also checked legacy settings, explicit migration,
idempotence, concurrent writes, failed writes, stale snapshots and imports.

```powershell
# Original failure with the unobserved case enabled on the starting implementation
$env:PYXCYBSIM_S3_QT_PLATFORM='windows'; $env:QT_QPA_PLATFORM='windows'; conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_context_continuity.py --timeout 120 -- -k 'external_preference_round_trip and unobserved' -o cache_dir=notes/agent-runs/2026-11-05/ux2e-revision-gui-cache
# Final Windows Qt
$env:PYXCYBSIM_S3_QT_PLATFORM='windows'; $env:QT_QPA_PLATFORM='windows'; conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_context_continuity.py tests/gui/test_assistant_context_recovery.py tests/gui/test_assistant_document_workflow.py tests/gui/test_workbench_source_integration.py --timeout 180 -- -k 'external_preference or session_enablement or pre_dispatch_preference or late_strict_summary or remote_enable_once or ask_each_time or changed_fallback or pending_session_dialog or remote_dispatch_audit or cancel_before_provider_invocation or dispatch_notification_keeps_ram_owner or workbench_close_revokes or scope_changes_revoke or automatic_preserves_pending_question or explicit_loss_and_remote_permission or history_reopen or reduced_fidelity_then_pending_remote_question or sources_change_after_preview' -o cache_dir=notes/agent-runs/2026-11-05/ux2e-revision-gui-cache
# Final StateStore
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_profile_preferences.py tests/test_llm_profiles.py tests/test_llm_profile_configuration.py tests/test_llm_history.py --timeout 120 -- -k 'compaction_policy_revision or migration or history_export_import or concurrent_profile_editors or storage_review' -o cache_dir=notes/agent-runs/2026-11-05/ux2e-revision-state-cache
# Final core authorization
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_context_continuity.py tests/test_llm_reduced_continuity.py --timeout 120 -- -k 'consent or confirmation_preference or live_freshness or loss_route_epoch or loss_never or profile_route_round_trip or pin or history_restart or append_valid' -o cache_dir=notes/agent-runs/2026-11-05/ux2e-revision-core-cache
```

| Gate | Exit / result | Log under `notes/agent-runs/2026-11-05/` |
|---|---|---|
| Starting ABA reproduction | 1 / expected failure, additional fake remote invocation | `pytest_sandbox_tests_gui_test_workbench_context_continuity.py_135144.log` |
| Final Windows Qt | 0 / 35 passed | `pytest_sandbox_tests_gui_test_workbench_context_continuity.py_tests_gui_test_assistant_context_recovery.py_tes_135741.log` |
| Final StateStore | 0 / 32 passed | `pytest_sandbox_tests_test_llm_profile_preferences.py_tests_test_llm_profiles.py_tests_test_llm_profile_configu_135743.log` |
| Final core authorization | 0 / 50 passed | `pytest_sandbox_tests_test_llm_context_continuity.py_tests_test_llm_reduced_continuity.py_135604.log` |

The first StateStore run exited 1 on the existing exact-field test because
it expected no change to policy metadata. The updated assertion still checks
all fields and now requires the correct revision for effective and idempotent
writes. The failure is retained in
`pytest_sandbox_tests_test_llm_profile_preferences.py_tests_test_llm_profiles.py_tests_test_llm_profile_configu_135604.log`.
The preliminary GUI run at `135604` passed 34 overlapping tests.

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py
conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and Path(spec.origin).resolve().is_relative_to(root) else 1)"
$files=@(git diff --name-only HEAD -- '*.py'); conda run --no-capture-output -n om_env python tools/agent/check_changed_ruff.py --base 39cf4e5205700ae28733121c07857b0a8abc4125 @files
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --hard-timeout 120 --label ux2e-revision-fsck -- git fsck --full --no-dangling
git diff --check 39cf4e5205700ae28733121c07857b0a8abc4125 HEAD
git status --porcelain=v1
```

Environment, import origin, changed-file Ruff, lifecycle, Git integrity and
whitespace completed with exit 0. Receipts are `ux2e-revision-env.log`,
`ux2e-revision-import.log`, `ux2e-revision-ruff-final.log`,
`ux2e-revision-lifecycle.log`, `ux2e-revision-fsck.log` and
`ux2e-revision-git.log` in the dated directory. Ruff found zero new diagnostics.
The worktree and index are clean following one local commit. Remote references
were preserved. Independent review of this correction and global L6-UX2
acceptance remain pending.

**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**

## PROJECT authorization ABA closure (2026-11-05)

The clean starting candidate `e95e0b901543c01ed91f29583a374f92baeeea1c` on
`codex/l6-ux2-e-conversation-consent-context-ux` descended from published
`4ad5af66e64545ffbeabf3c48bedf9ac4e925a06`. This focal correction supersedes
the PROJECT-only limitation above and preserves the earlier USER and
stale-dialog corrections and author-smoke evidence.

### State and authorization boundaries

The starting candidate passed both USER round-trip cases. The new PROJECT
regression reproduced a second fake remote invocation under the original
grant. A second StateStore first persisted PROJECT `allow_remote=False`
and verified remote profile resolution was refused. Restoring the saved
value before Workbench observed the denial recreated the PROJECT snapshot
and the old grant matched.

PROJECT `settings.json` now supports the same optional nonnegative integer
`compaction_policy_revision` as USER settings. The single settings-write
boundary derives the counter from the current on-disk PROJECT state under
the existing PROJECT lock. The selected profile and effective remote and
payload-persistence restrictions are the PROJECT policy inputs. Missing
restriction flags retain the existing default of true. PROJECT save,
import through save, and scoped deletion all use the same atomic settings
replacement. Effective changes advance the counter, while idempotent
writes preserve it. Stale and imported documents cannot supply the
authoritative counter. USER and PROJECT counters advance independently.

Existing PROJECT schema 2 reads a missing counter as zero. The existing
explicit schema 1 migration and recoverable backup still apply. An associated
project with no settings uses revision zero. With no project association,
the PROJECT component is absent. Both cases preserve their existing behavior
and passive reads create neither settings nor locks.

Strict preparations and RAM grants carry the typed pair of USER and
PROJECT revisions. The existing exact authorization epoch also incorporates
both owner snapshots. The policy reader brackets the PROJECT read with
USER reads and fails closed if the USER mode or revision changed across it.
Preparation checks the pair before and after resolving the operation.
Dialog acceptance still checks the complete current preparation. Grant reuse,
the provider invocation checkpoint, terminal execution and Workbench summary
delivery compare the applicable revisions alongside existing owner, route and
preparation checks. Ordinary remote Send and D3 retain their separate
approvals. Cancellation, owner isolation, History reopening, pin protection
and original conversation checks retain their existing contracts. E2–E4
presentation and accounting remain unchanged.

Each supported write is atomic within its owner. The revision read and
provider invocation or in-memory result installation are separate steps.
A writer can commit after a checkpoint's final relevant read, including
before invocation or installation. No filesystem lock is held across provider
execution. Later checkpoints can discard invalidated results. An already
dispatched invocation cannot be recalled. Direct file replacement outside
StateStore remains outside the revision guarantee.

### Validation and changed files

The patch changes `core/llm/{state,contracts,assistance,compaction_consent}.py`,
`gui/pyxcybsim_workbench/widgets/assistant_continuity.py`,
`tests/gui/test_workbench_context_continuity.py`,
`tests/test_llm_context_continuity.py`, `tests/test_llm_profile_preferences.py`
and this report.

The corrected PROJECT case advances PROJECT twice while USER stays fixed.
It refuses the old grant with the previous summary intact, then dispatches
and applies a new summary after fresh approval. Additional cases cover both
owners, fallback/profile restoration, stale dialogs, policy changes during
provider setup and before UI result delivery, absent settings, legacy
migration, corruption, imports, scoped deletion and stale writers.
Qt used the native Windows backend. The runs used fake providers and QSettings
guards reported `UNCHANGED`.

```powershell
# Starting candidate with the new PROJECT reproduction and existing USER cases
$env:PYXCYBSIM_S3_QT_PLATFORM='windows'; $env:QT_QPA_PLATFORM='windows'; conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_context_continuity.py --timeout 120 -- -k 'project_policy_round_trip or external_preference_round_trip' -o cache_dir=notes/agent-runs/2026-11-05/ux2e-project-gui-cache
# Corrected native Qt
$env:PYXCYBSIM_S3_QT_PLATFORM='windows'; $env:QT_QPA_PLATFORM='windows'; conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_context_continuity.py tests/gui/test_assistant_context_recovery.py tests/gui/test_assistant_document_workflow.py tests/gui/test_workbench_source_integration.py --timeout 180 -- -k 'external_preference or project_policy_round_trip or session_enablement or pre_dispatch_policy_change or late_strict_summary or remote_enable_once or ask_each_time or changed_fallback or pending_session_dialog or remote_dispatch_audit or cancel_before_provider_invocation or dispatch_notification_keeps_ram_owner or workbench_close_revokes or scope_changes_revoke or automatic_preserves_pending_question or explicit_loss_and_remote_permission or history_reopen or reduced_fidelity_then_pending_remote_question or sources_change_after_preview' -o cache_dir=notes/agent-runs/2026-11-05/ux2e-project-gui-cache
# Corrected StateStore
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_profile_preferences.py tests/test_llm_profiles.py tests/test_llm_profile_configuration.py tests/test_llm_history.py --timeout 120 -- -k 'compaction_policy_revision or project_policy_revision or strict_policy_read or migration or history_export_import or concurrent_profile_editors or storage_review or project_selection_and_restrictive_privacy' -o cache_dir=notes/agent-runs/2026-11-05/ux2e-project-state-cache
# Corrected core authorization
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_context_continuity.py tests/test_llm_reduced_continuity.py --timeout 120 -- -k 'consent or confirmation_preference or live_freshness or loss_route_epoch or loss_never or profile_route_round_trip or strict_grant_works_without_project or pin or history_restart or append_valid' -o cache_dir=notes/agent-runs/2026-11-05/ux2e-project-core-cache
```

| Gate | Exit / result | Log under `notes/agent-runs/2026-11-05/` |
|---|---|---|
| Starting reproduction | 1 / 2 USER cases passed, 1 expected PROJECT failure with an extra fake invocation | `pytest_sandbox_tests_gui_test_workbench_context_continuity.py_141525.log` |
| Corrected native Qt | 0 / 40 passed | `pytest_sandbox_tests_gui_test_workbench_context_continuity.py_tests_gui_test_assistant_context_recovery.py_tes_141912.log` |
| Corrected StateStore | 0 / 40 passed | `pytest_sandbox_tests_test_llm_profile_preferences.py_tests_test_llm_profiles.py_tests_test_llm_profile_configu_141912.log` |
| Corrected core authorization | 0 / 53 passed | `pytest_sandbox_tests_test_llm_context_continuity.py_tests_test_llm_reduced_continuity.py_141915.log` |

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py
conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and Path(spec.origin).resolve().is_relative_to(root) else 1)"
$files=@(git diff --name-only HEAD -- '*.py'); conda run --no-capture-output -n om_env python tools/agent/check_changed_ruff.py --base e95e0b901543c01ed91f29583a374f92baeeea1c @files
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --hard-timeout 120 --label ux2e-project-fsck -- git fsck --full --no-dangling
git diff --check e95e0b901543c01ed91f29583a374f92baeeea1c HEAD
git status --porcelain=v1
```

Environment, import origin, changed-file Ruff, lifecycle, Git integrity and
whitespace completed with exit 0. Receipts are `ux2e-project-env.log`,
`ux2e-project-import.log`, `ux2e-project-ruff.log`,
`ux2e-project-lifecycle.log`, `ux2e-project-fsck.log` and
`ux2e-project-git.log` in the dated directory. The worktree and index are
clean after one local correction commit. Remote references were preserved.
Independent review of this correction and global L6-UX2 acceptance remain
pending.

**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**

## Author technical acceptance and publication authorization (2026-11-05)

**UX2-E — AUTHOR TECHNICALLY APPROVED / PUBLICATION AUTHORIZED.**

The author approves the complete campaign at
`bc4c0850ab044f03d2c270ac3b8b3abe15f0d9b5` after the final independent verdict
**PASS — UX2-E AUTHORIZATION CLOSED**. The independent review titled
“Review UX2-E consent security” verified that exact HEAD and completed with
**0/4** corrective cycles. The initial review candidate passed this final
review, which required no corrective commit. The earlier defects and their
remediation remain recorded above.

### Approved linear provenance

| Commit | Scope |
|---|---|
| `4ad5af66e64545ffbeabf3c48bedf9ac4e925a06` | Published baseline |
| `d6c614eaceb8abbdc16fc6a436b349ad9e4743bc` | Author-smoke documentation |
| `a51b46b186f514c99d99f8713373a68f12c11513` | E1 strict-compaction consent configuration |
| `684bf4bf2633610afcf61f90c2ff8b1ed579b5f5` | E2 visible lifecycle stages |
| `5891783523b2bae2e1ab4b67467d96ef64232c51` | E3 historical UTF-8 bytes and context estimates |
| `0d9b29c0e90a26b57d54a092e1599d0f2b667045` | E4 summary coverage and fidelity |
| `4bcf98c099773eaaf60484f5ae6f60223f2fa65a` | E5 integration and validation |
| `39cf4e5205700ae28733121c07857b0a8abc4125` | Observed grant revocation and stale enablement correction |
| `e95e0b901543c01ed91f29583a374f92baeeea1c` | Durable USER policy revision |
| `bc4c0850ab044f03d2c270ac3b8b3abe15f0d9b5` | Durable PROJECT policy revision and combined authorization |
| This acceptance commit | Additive roadmap and validation documentation |

### Independent security evidence

The reviewer verified that unobserved USER and PROJECT policy round trips
invalidate the prior RAM grant before another adapter invocation. Fresh
explicit approval permits the intended operation. An interleaved USER
save and PROJECT import advanced the revision pair from `(4, 0)` to
`(6, 2)` despite restoration of the old policy values. Same-value writes
preserved the pair. Supported StateStore writes derive monotonic counters
from current disk state under the applicable owner lock and atomically
commit policy and revision together. Direct file replacement lies outside
that guarantee.

Session consent remains a RAM grant bound to its owner and strict-compaction
scope. Exact remote authorization binds the immutable preparation and
destinations. Reduced-fidelity acceptance remains a separate D3 decision
with its own transmission approval. The independent tests exercised stale
dialogs, revocation, cancellation, owner isolation, History reopening
and result rejection.

A policy write after the final relevant read can race adapter invocation
or in-memory result installation. The settings lock is released independently
of provider execution. Policy changes after a committed dispatch cannot
recall transmitted content. Applicable later checks can reject application
of its result. The independent committed-dispatch probe recorded one fake
invocation and zero installed summaries after PROJECT denial.

| Independent run on the approved HEAD | Exit and result | Receipt under `notes/agent-runs/2026-11-05/` |
|---|---|---|
| Focused consent, recovery, StateStore and core authorization | 0 / 26 passed | `pytest_sandbox_tests_gui_test_workbench_context_continuity.py_tests_gui_test_assistant_context_recovery.py_tes_142712.log` |
| Interleaved owner writes and committed dispatch | 0 / 2 passed | `pytest_sandbox_tests_gui_test_workbench_context_continuity.py_notes_agent-runs_2026-11-05_test_ux2e_combined_p_142858.log` |

Both independent runs used the canonical test wrapper in `om_env`, native
Windows Qt, fake providers and disabled pytest cache. The saved receipts
record the exact selections and commands. Both QSettings snapshots matched.
The publication preflight also verified the prior 40 Qt, 40 StateStore
and 53 core passing receipts above. The final review left the exact
implementation HEAD clean.

### Publication scope and pending acceptance

The author authorizes one atomic, non-forced publication of this
documentation-only successor to `refs/heads/main` and
`refs/heads/codex/l6-ux2-e-conversation-consent-context-ux`. Preflight
confirmed that remote `main` was at the approved baseline and the
remote campaign branch was absent. Publication receipts record the new
commit and verified refs.

The 2026-11-05 **AUTHOR SCIENTIFIC-FUNCTIONAL SMOKE — PASS, WITH MINOR UX OBSERVATIONS**
describes the workflows exercised on `4ad5af66`. A short author smoke of the
new UX2-E behavior and global L6-UX2 acceptance remain pending. The earlier
mixed Qt offscreen incident remains unresolved.

**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**
