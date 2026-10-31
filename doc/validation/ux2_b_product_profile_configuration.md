# UX2-B / RDX-4 — Product profile configuration

2026-10-31. Local campaign on `codex/l6-ux2-b-rdx4`, based on published
`9ba9fa473535e42ef044e46bf4feef1838b4874d`. Implementation classification;
affected layers: LLM configuration contracts/state, shared assistance/credential
boundary and Workbench presentation. No scientific layer or generated artifact
is edited. No publication, new checkout, environment or dependency is authorized.

Campaign qualification is recorded below. Closeout disposition is
**UX2-B / RDX-4 — IMPLEMENTED / VALIDATED / INDEPENDENT REVIEW PENDING**. This is
executor evidence, not an independent review or global UX2 author acceptance.
The single independent security/technical review belongs to campaign closeout;
no incremental review verdict is invented or counted here.

## Delivered configuration and preserved contracts

Assistant Settings exposes **Manage LLM profiles** before the request controls,
with the current profile, selection scope, generation and embedding models and
locality. The scrollable editor supports New, explicit Save, unsaved Duplicate,
Use profile, confirmed Delete, Reload, Cancel, F1 help, keyboard access and
Light/Dark under docked or floating Assistant. Changes retain the active
Conversation, draft and History association; earlier Preview/consent is expired.
Configuration is blocked while an Assistant request/reviewed stage is pending.

Generation and embeddings have independent enabled state, adapter, explicit
model, endpoint, locality/declaration and credential reference. LOCAL/CLOUD/HYBRID
are checked by `profile_policy` and `validate_profile_routes`. Existing adapter
capabilities/restrictions and unchanged runtime/model metadata are preserved on
edit/duplication. A model change clears resolved model identity. UNKNOWN does not
become verified because a user types a model name or tests connectivity.
Existing explicit fallback routes are displayed and may be retained or disabled;
new profiles receive none. This editor does not author additional fallback routes.

`ProfileParameters` is an additive optional immutable field of `ResolvedProfile`:
temperature, top-p, request timeout and total deadline. Missing declarations
decode with `None` for compatibility. Blank sampling values mean provider default,
not a support assertion. `profile_config` applies these defaults before existing
execution-setting binding and Preview. Shared parameter/capability checks reject
known incompatible combinations. Output allowance, reasoning effort and capacity
declarations retain their existing request controls and precedence. The editor
does not persist arbitrary SDK parameters or create another config system.

`ProfileConfiguration`, `ProfileDraft` and `RouteDraft` adapt forms to existing
contracts. They hold an ephemeral review snapshot, not another profile store.
`StateStore.profile_configuration()` reads USER and the explicit PROJECT.
`change_profile(expected, ...)` locks USER then PROJECT, compares the complete
reviewed snapshots, validates, and performs one existing atomic USER write.
Its receipt is produced under the locks without a fallible post-commit read.
It preserves unrelated profiles, personas, references, History policy, schema,
defaults and privacy fields except the explicitly requested profile/default and
optional user remote permission. It never uses import/export for ordinary edits.
All locks cooperate with the preexisting store; lock/access/write/conflict errors
fail closed. No cross-process noncooperating writer guarantee is added.

Use profile sets the user default and explicitly selects that profile for the
next request. PROJECT selection remains intact, with REQUEST > PROJECT > USER >
SHIPPED precedence. Profile/user remote flags still intersect with PROJECT and
per-operation consent. Retention intersects separately; existing P0 storage
configuration and History opt-in are unchanged. Deletion rejects known active
request, default and current-project references and requires confirmation.
Other projects cannot be enumerated; deletion warns their selections may need
repair. No credential, conversation, cache or provider-side record is deleted.

## Credential strategy and platform boundary

`CredentialReference` and the existing `LLMClient._make_provider` resolver seam
are reused. An injected resolver retains precedence. The default resolver accepts
existing environment references and native Windows OS_STORE references.
APPROVED_STORE remains unavailable without an application-supplied resolver.
No environment value or OS credential is read while opening, typing, saving,
selecting or rendering capability/status information. Environment status tests
only membership of the lookup name; Windows presence remains UNKNOWN until
authorized use, or is known from a successful write in that dialog.

`core/llm/credentials.py` uses standard-library `ctypes` and Advapi32:
`CredWriteW`, `CredReadW`, `CredFree`, and exact confirmed `CredDeleteW` for
synthetic cleanup/API lifecycle. CREDENTIALW signatures use pointer-sized native
fields, CRED_TYPE_GENERIC=1 and CRED_PERSIST_LOCAL_MACHINE=2. Names are restricted
to symbolic references up to 160 characters under `PyxCybSim/LLM/`.
Credential blobs use UTF-8 and the native 2,560-byte bound. No enumeration or
automatic external deletion is performed. Other platforms or unavailable native
APIs report unavailable; there is no plaintext/file fallback or new dependency.

The Credentials tab offers a deliberate masked Save/update for the exact Windows
reference. This is separate from the profile Save and clearly disclosed: cancelling
the profile does not undo a completed external store write. Values are cleared
from the input, never displayed afterward, and never enter settings, exports,
Conversation/Audit, Sources, logs or distribution manifests through this path.
Native mutable write/read buffers are cleared and returned read allocations are
freed. Python/SDK immutable copies cannot be guaranteed erased; credentials have
normal in-process lifetime during an authorized operation. Credential Manager
uses the current Windows user's logon context, not an application-isolated vault.

API evidence: [CREDENTIALW](https://learn.microsoft.com/en-us/windows/win32/api/wincred/ns-wincred-credentialw),
[CredWriteW](https://learn.microsoft.com/en-us/windows/win32/api/wincred/nf-wincred-credwritew),
[CredReadW](https://learn.microsoft.com/en-us/windows/win32/api/wincred/nf-wincred-credreadw).
Native support is bounded by the actual synthetic Windows lifecycle test; no
macOS/Linux keychain implementation or real author credential is claimed.

## Deliberate connection test

`AssistanceService.prepare_connection` / `execute_connection` reuse shared
Preview, authorization, state snapshots, `CancellationToken` and `LLMClient`.
Generation uses the existing shared question preparation/execution with fixed
synthetic text and product instructions; embeddings use a fixed synthetic string
under the existing QUERY_EMBEDDING action. No Conversation, draft, Sources or
project file content is supplied. The exact serialized payload and all authorized
destinations/models, including configured fallback, are visible before Run.
Cache and retries are disabled for the probe. Remote consent is explicit; current
USER/PROJECT resolution remains mandatory. Credentials are resolved only after
the client guard authorizes execution. No discovery/start/download occurs.

`LLMClient.embed` adds an optional consistency callback routed to its existing
execution checkpoints, matching generation's mechanism. Tests reject changed
profiles/policies before dispatch and at provider-construction checkpoints.
The existing `LlmExecutionWorker` and a dialog-owned timer keep execution
cancelable. Cancel stops accepting results and clears the worker; late responses
do not update capability evidence or Conversation. Already transmitted requests
cannot be recalled. Raw vendor errors/responses/vectors are not shown or retained;
fixed diagnostic guidance provides recovery. Success is connectivity only,
never real-model qualification, scientific validation or a capability upgrade.

## Inspection and exact change boundary

Instructions/context inspected: `AGENTS.md`, `.github/copilot-instructions.md`,
`doc/guia_operativa_agentes_pyxcybsim.md`, `doc/documentation_lifecycle.md`,
LLM roadmap §§36.7/36.18/36.19.3/36.42–43/37.10 and the accepted UX2-A report.
Interface inspection includes the changed modules below, shared `config.py`,
`providers/base.py`, `rag.py`, Workbench `llm_assist_service.py`,
`llm_execution_worker.py`, `theme_service.py`, relevant GUI/profile fixtures,
`pyproject.toml`, canonical `run_tests.py`, `run_monitored.py` and `_qt_settings.py`.

Changed production source: `core/llm/{contracts,profiles,state,assistance,client,credentials}.py`;
`gui/pyxcybsim_workbench/services/llm_profile_service.py`;
`gui/pyxcybsim_workbench/widgets/{llm_assist,llm_profile_editor}.py`.
Changed tests: `tests/test_llm_{profile_configuration,credentials,connection}.py`,
`tests/gui/test_workbench_llm_profile_editor.py` and the single additive topic
expectation in `tests/gui/test_workbench_info_service.py`.
Changed documentation: README, Workbench operational guide, bundled
`assistant-profiles.md`, its index and Start here cross-link, this report and
additive roadmap §37.11. The final Git receipt lists exact paths and commits.
No scientific/declarative/runtime source, generated artifact, dependency,
installed private state or preexisting evidence is changed. No book candidate.

## Validation evidence and failure classification

All commands use `conda run --no-capture-output -n om_env` from the existing root.
Canonical test and monitored wrappers retain exact commands, exits and Qt settings
snapshots under `notes/agent-runs/2026-10-31/`. Operational helper/pins are retained
there as evidence, not promoted as product code. Logs use host-local timestamp
labels; the campaign date is 2026-10-31 in Europe/Madrid.

Initial restricted-shell Git credential-manager access failed; managed escalation
then verified live GitHub main equals the expected base. `env_check.py` exit 0
confirmed `C:\DesarrolloyDatos\Areas\Working\Python\om_env\python.exe` and active
checkout imports. No environment repair or editable reinstall was needed.

| Validation | Result / exit | Log (under the dated directory) |
|---|---|---|
| B1 profiles/state/editor | 64 PASS / 0; one pytest cache-access warning | `pytest_sandbox_tests_test_llm_profile_configuration.py_tests_test_llm_profiles.py_tests_gui_test_workbench_llm_101509.log` |
| B1 contracts/assistance/capabilities | 294 PASS / 0 | `pytest_sandbox_tests_test_llm_contracts.py_tests_test_llm_assistance.py_tests_test_llm_capabilities.py_101549.log` |
| B2 credentials/connections, including real synthetic native store lifecycle | 18 PASS / 0 | `pytest_sandbox_tests_test_llm_credentials.py_tests_test_llm_connection.py_101949.log` |
| B2 GUI/client | 79 PASS / 0 | `pytest_sandbox_tests_gui_test_workbench_llm_profile_editor.py_tests_test_llm_client.py_102022.log` |
| B3 focal configuration after test-contract correction | 24 PASS / 0 | `pytest_sandbox_tests_test_llm_profile_configuration.py_102521.log` |
| Native Windows editor, initial | 11 PASS / 0 | `pytest_sandbox_tests_gui_test_workbench_llm_profile_editor.py_102507.log` |
| Native final production contrast/keyboard/dock/float/Light/Dark | 4 PASS, 7 deselected / 0 | `pytest_sandbox_tests_gui_test_workbench_llm_profile_editor.py_102623.log` |
| Final help after catalog/link correction | 32 PASS / 0 | `pytest_sandbox_tests_gui_test_workbench_info_service.py_103119.log` |
| Ruff on 12 changed Python files excluding preexisting client debt | PASS / 0 | `ux2b_final_ruff_102908.log` |
| Additive help-catalog test Ruff | PASS / 0 | `ux2b_help_catalog_ruff_103412.log` |
| Client Ruff baseline/current comparison | 8 existing diagnostics each; zero introduced / 0 | `ux2b_client_lint_delta_102742.log` |
| Active-checkout import provenance and initial executable pin | PASS / 0 | `ux2b_provenance_102937.log` |
| Git object integrity | PASS / 0 | `ux2b_git_integrity_102940.log` |
| Accumulated whitespace check | PASS / 0 | `ux2b_cumulative_whitespace_102945.log` |
| Final 551-file executable pin and checkout imports | PASS / 0 | `ux2b_final_provenance_103612.log` |
| Final documentation lifecycle | PASS / 0 | `ux2b_final_lifecycle_103615.log` |

The B1 cache warning is an environment/access issue; subsequent runs use private
cache paths under notes, without changing permissions. Initial Ruff exit 1
identified import ordering; imports were corrected. B2 Ruff exposed preexisting
client lint debt; unrelated auto-fixes were reverted. The baseline/current JSON
comparison preserves the original diagnostics and confirms no new client finding.
No global rule/config waiver or unrelated client refactor is introduced.

B3's first focal run was 34 PASS / 1 FAIL / exit 1 (`..._102418.log`): the new
test expected an outcome where the established Workbench adapter instead raises
`stale_preparation` before dispatch. The assertion alone was corrected; no
production compatibility change. Native visual inspection then caught dark
QGroupBox titles retaining Windows light colors; a local palette-derived title
color and direct native contrast assertion correct that new widget defect.
Original captures remain unchanged beside final captures in private pytest paths.

The single combined campaign regression completed **1,640 PASS / 5 FAIL / exit 1**,
325.21 s pytest / 337.672 s child, no skipped cases or warnings, QSettings/HKCU
UNCHANGED. Log:
`pytest_sandbox_tests_test_llm_profile_configuration.py_tests_test_llm_credentials.py_tests_test_llm_connection_102841.log`.
Its 300-second watchdog assessment was PROGRESSING with current output, continued
under the predeclared 900-second bound. All five failures belong to help:
three stale exact topic-count/order expectations and two missing new-page
cross-links/Further reading conventions. The additive expected topic, help
cross-links and final section were corrected; the entire affected help module
then completed **32 PASS / exit 0**, log `...test_workbench_info_service.py_103119.log`
in the table. No product-code fix followed the combined run. This is combined
qualification plus a focused documentation/catalog correction, not a falsely
reported all-green combined execution or sum of independent test cases.

Exact combined command (the log also records its fully resolved interpreter,
private temporary directory, settings snapshots and final child exit):

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths `
  tests/test_llm_profile_configuration.py tests/test_llm_credentials.py tests/test_llm_connection.py tests/test_llm_profiles.py `
  tests/test_llm_contracts.py tests/test_llm_client.py tests/test_llm_assistance.py tests/test_llm_capabilities.py `
  tests/test_llm_cache.py tests/test_llm_history.py tests/test_llm_history_codec.py tests/test_llm_conversation.py `
  tests/test_llm_message_budget.py tests/test_llm_message_transport.py tests/test_llm_rag.py tests/test_llm_workflows.py `
  tests/test_llm_source_context.py tests/test_llm_source_integration.py `
  tests/gui/test_workbench_llm_profile_editor.py tests/gui/test_workbench_info_service.py tests/gui/test_workbench_settings_isolation.py `
  tests/gui/test_workbench_llm_execution.py tests/gui/test_workbench_llm_secondary_views.py tests/gui/test_workbench_llm_persistence.py `
  tests/gui/test_workbench_llm_ux2.py tests/gui/test_workbench_llm_continuity.py tests/gui/test_workbench_llm_chat.py `
  tests/gui/test_workbench_llm_budgeting.py tests/gui/test_workbench_llm_workflows.py tests/gui/test_workbench_llm_memory.py `
  tests/gui/test_workbench_llm_memory_ux.py tests/gui/test_workbench_assistant_polish.py tests/gui/test_workbench_sources_ux1.py `
  tests/gui/test_workbench_source_context.py tests/gui/test_workbench_source_integration.py tests/gui/test_workbench_source_qualification.py `
  --maxfail 0 --timeout 900 -- -o cache_dir=notes/agent-runs/2026-10-31/ux2b-cache
```

The focused correction command uses the same prefix and wrapper, with
`--scope sandbox --paths tests/gui/test_workbench_info_service.py --timeout 180 --
-o cache_dir=notes/agent-runs/2026-10-31/ux2b-help-cache`. Native commands use
`PYXCYBSIM_S3_QT_PLATFORM=windows`, the editor test path, the same 180-second
bound/private cache, and final contrast selection `-k native_capable`.
All test/monitored logs in the table preserve literal commands for reproduction.

The original `ux2b/executable-pin.json` records 551 Python files before the
combined run. `ux2b/final-executable-pin.json`, recorded by
`ux2b_final_pin_103409.log` / exit 0, proves the only executable-file difference
is the additive expected help topic in `tests/gui/test_workbench_info_service.py`;
that complete test module passed on the final version. Product bytes remain
identical to combined qualification and final native contrast evidence.
The original pin and failed logs are retained, not overwritten/resealed.

Final checks use canonical monitored provenance/pin verification, documentation
lifecycle, cumulative whitespace and Git-object integrity. After B3 commit,
`ux2b/git-closure.json` records the actual commit chain, clean index/tree, unchanged
local main/origin/main and live remote main equality with the published base.
This post-commit receipt avoids a self-referential commit hash in the report.
No sandbox-wide suite, paid/local real provider, scientific runtime, installed
distribution, external notebook or real author credential was selected.

Local coherent increments: B1 `e037773` (profile forms/conditional state), B2
`f35eb87` (credential boundary/connection tests), and B3 as the final local
successor recorded in the Git receipt (integration/help/native/closure).
No push, promotion or branch publication has occurred.

## Residual limits and review boundary

P0-REV-01 remains **MINOR / OPEN / DEFERRED**, unrepaired. P0-REV-02 remains the
fail-closed PROJECT-lock availability limitation, specifically tested here without
discarding PROJECT scope. P0-REV-03, inherited Qt teardown/native uncertainty,
performance/DPI/screen-reader and accepted RDX-2/source findings are retained;
bounded native success does not resolve them. Native tests are synthetic automated
interaction, not human usability or all-monitor certification.

Real provider/model/account usefulness and credential validity remain unqualified.
No paid calls or author secrets were used. UX3/L7 retain model and installed
help/D1/D2 acceptance. No new developer entry point was needed: the ordinary GUI
uses the same services directly. No concurrent conversations/RDX-5, UX3, L7,
scientific memory durability, scientific producer work or Book Phase 10 is executed.
**C3 remains OPEN / UNIMPLEMENTED / NOT WAIVED.** Global UX2 acceptance is not granted.

One independent closeout review remains pending against the exact branch tip and
base, including the accumulated diff, Windows API lifecycle, lazy resolution and
secret non-persistence, consent/cancellation/stale checks, lock/conflict/rollback,
PROJECT denials, GUI preservation and saved evidence. No intermediate review or
independent PASS is claimed. Publication/promotion is not authorized. **STOP after
the clean local commit chain and receipt.**
