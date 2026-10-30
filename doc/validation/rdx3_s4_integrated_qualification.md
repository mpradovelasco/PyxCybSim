# RDX3 S4 — Sources integrated qualification and acceptance preparation

Current decision: **S4 — TECHNICAL QUALIFICATION PASS / INDEPENDENT REVIEW
PASS WITH MINOR FINDINGS / AUTHOR SMOKE PASS / AUTHOR APPROVED.** See the
2026-10-30 acceptance/publication addendum below; earlier pending gates are
retained as dated history and are superseded by that express author decision.

Date: 2026-10-30. Branch: `codex/rdx3-source-context-s4`.
The original S4 record below is retained for commit
`c4d0e5c862ef8b151a7962ec7c78ea94b6ee7c57`; the dated S4-UX1 addendum records
its focused local successor and the author's reported usability obstacles.
**S4 — IMPLEMENTED / QUALIFIED / INDEPENDENT REVIEW PENDING / AUTHOR SMOKE PENDING.**
Technical qualification is provisional and bounded by the explicit runtime
SKIPs and retained observations below. No author acceptance or publication.
Authority: the author's S4-only bounded instruction, `stop_after_each_phase`.
Normative scope: [S0](../design/rdx3_traceable_scientific_source_context.md) and
[roadmap §37](../pyxcybsim_llm_v1_roadmap.md#37-rdx3-source-context-rebase--traceable-scientific-source-context).
The [author smoke protocol](rdx3_s4_author_smoke.md) is prepared for execution
**after independent review**, not recorded as PASS.

## Published base, prior evidence and exact scope

Connected GitHub GETs of `branches/main` and `commits?sha=main&per_page=12`
confirmed published main **`adcf373fcaffea81b4f3cdd03f3d364ca18aa9c2`**,
[S3 author acceptance](https://github.com/mpradovelasco/PyxCybSim/commit/adcf373fcaffea81b4f3cdd03f3d364ca18aa9c2).
Its sole parent is S3-R1 `a5d1663d7f952aabc988ffc048fe0188aa576ce4`, whose
sole parent is original S3 `57786e26cefdf724fd136e2523db32a7a748c25a`, based
on S2 acceptance `d21baf6c559c9369d93ed129ebda380ffc2b258b`. The published
chain also contains S1/S2/S2-R1 and their accepted documentary successors.
`git fetch origin main` and both S3 ancestry checks returned exit 0; origin/main
still equals the verified base. Initial local main/HEAD matched, index/tree
were clean. S4 was created from that exact SHA in this same checkout; all four
earlier Sources branches remain. No additional checkout/environment was made.

S4 delivery is a **single local successor** containing this report and its
seven-file set; its sole parent is the published SHA above. Resolve its exact
identity with `git rev-parse codex/rdx3-source-context-s4` or
`git log adcf373fcaffea81b4f3cdd03f3d364ca18aa9c2..codex/rdx3-source-context-s4`.
The final response and post-commit `s4_commit_closure_*.log` retain the actual
SHA; no self-referential commit hash is invented inside its own content.

S1's acceptance is in S0's dated addendum and roadmap §37.1 (there is no separate
S1 validation report). Inspected its actual 28/226 PASS logs, the
[S2 report](rdx3_s2_explicit_sources_acquisition.md), its 324 PASS R1 log, and the
[S3 report](rdx3_s3_shared_preview_send.md), including the 378 PASS R1 log.
Those are historical accepted-byte evidence, distinct from this new campaign:
S2's initial independent FAIL and S3's initial PASS WITH MINOR FINDINGS remain
unchanged. S2-R1 fixed physical-read accounting/notebook metadata; S3-R1 fixed
overlap and workflow Audit. Their subsequent author-accepted review PASSes do
not imply general scientific or remote-provider qualification.

Classification: integrated validation, with bounded test/tool/documentary work
and one presentation-text correction. Layer: Workbench Sources/Assistant and
qualification tooling. Saved sources remain capture authority; shared DTOs,
MessagePlan, client, consent, cache and history remain request/evidence authority.

| Changed file | Purpose |
|---|---|
| `gui/pyxcybsim_workbench/widgets/llm_assist.py` | Correct one obsolete Sources help sentence claiming S2 has no Preview/Send integration. No behavior/policy change. |
| `tests/gui/test_workbench_source_qualification.py` | 12 new cases: eight family/syntax variants, fixture edit retention, actual main-window access/error/reopen, Explain/Review plus cross-channel refusal. |
| `tools/agent/rdx3_source_smoke.py` | Reproducible synthetic fixture and injected fake provider in the real main window, private storage, native-settings guard, bounded lifetime, saved adapter inputs. |
| `tools/agent/rdx3_s4_test_limits.py` | Explicit opt-in campaign limit: three real-kernel tests SKIP under S4's prohibition; sanitized underlying OS error codes on failure. Original tests and all Sources/shared regressions remain intact. |
| This report; `rdx3_s4_author_smoke.md`; roadmap §37.6 | Evidence, human protocol and next independent-review gate. |

Inspected: canonical AGENTS/Copilot/operational and phase-execution instructions;
S0 and roadmap §37/prior retained findings; S1–S3 evidence above; documentation
lifecycle; `source_context.py`, `source_relationships.py`, relevant `rag.py`,
`assistance.py`, `contracts.py`, `messages.py`, `client.py`, `cache.py`,
`state.py` interfaces; Workbench assistance service/viewmodel, `llm_assist.py`,
`assistant_context.py`, app/main-window/settings; source-context/integration and
execution/workflow tests; canonical run_tests/monitored/common/Qt guards.
No generated scientific file or notebook is edited. Synthetic fixture declarations,
derived-header text and notebook documents are test inputs, not generated model
or executed notebook evidence.

## S0 functional matrix against executed evidence

Evidence types: **static** = inspected contracts; **fake-first** = saved-file
tests with fake adapters; **Qt offscreen** = event-loop/widget behavior without a
physical display; **Windows native** = asserted `windows` platform and actual
main-window inspection. None is human usability acceptance or remote delivery.
Test paths below are under `tests/`; every named case was included in the focal
or complete sandbox campaign, not merely found by static inspection.

| S0 requirement | Executed oracle / observation | Kind |
|---|---|---|
| Original Python, declarative model/experiment, generated Python, saved notebook | `gui/test_workbench_source_qualification.py::test_s4_every_family_exact_preview_fake_input_audit_and_cache` (eight variants). Actual selected-file reads, raw hash/authority, exact Preview/fake arguments, fragment evidence and cache reuse. | fake-first |
| Explicit internal candidate and no recursive acquisition | `gui/test_workbench_source_context.py::test_discovery_and_suggestions_do_not_read_unselected_sources`; new family tests reject rb opens of every unselected source; main-window suggestion only checks a row. | fake-first / Qt / native |
| External, ambiguous, dynamic, UNKNOWN and invalid syntax | `test_llm_source_context.py` static-binding/dynamic/syntax/declarative cases; new invalid Python/model/experiment cases still prepare/send readable text. Native original displays INTERNAL and UNKNOWN without executing it. | fake-first / native |
| Generated authority, upstream not consulted, unknown freshness | New derived variant plus `test_s2_declaration_authority_and_generated_header_without_upstream_read` and `test_generated_upstream_is_a_reference_with_unknown_freshness`. No read of upstream declaration through a relation. | fake-first |
| Notebook saved cells/IDs/order, no outputs or kernel | New notebook variant; `gui/test_workbench_source_integration.py::test_saved_notebook_exact_cells_omissions_and_subset`; S1 saved-language/cell tests. Output sentinel absent from Preview. | fake-first |
| No execution/import/census at source inspection | `test_analysis_has_no_io_source_import_provider_or_execution_side_effects` and `test_consultation_does_not_prepare_execute_send_or_write`, plus inert raise-containing fixtures. Native consultation displays raise text without running it. | fake-first / native |
| Exact Sources → Preview → MessagePlan → adapter input | `test_llm_source_integration.py::test_exact_normalized_fragments_manifest_payload_and_dispatch`; new family matrix compares both actual system/user strings and exact fragment evidence. Prepared route-body hash is separately checked by S3 tests. | fake-first |
| Extents, Unicode/BOM/CRLF, normalization and omissions | Core normalized-fragment/subset tests; notebook subset; manifest omissions equal budget omissions; source-budget all-or-refuse. UI selects whole text/all saved cells, not an invented range editor. | fake-first |
| Sources/target/attachment/alias duplication | All S3-R1 overlap cases in `gui/test_workbench_source_integration.py`, plus new Explain/Review cases. Distinct equal-content files and proven disjoint extents remain valid; incompatible representations refuse conservatively. | fake-first |
| REFERENCED / CONSULTED / TRANSMITTED independence | Core facts tests; native unchecked/checked/consulted observations; Source UI/history S3 tests. References gain no body/hash; reading and Preview do not evidence transmission. | fake-first / Qt / native |
| Read permission does not authorize send; embeddings separately consented | New family tests reject absent remote confirmation with zero fake inputs; S3 remote revocation and stage-specific embedding tests. Native consent shown, exact payload opened, send declined. | fake-first / native |
| Changed bytes/stat, file/path/scope/selection/permissions/route | S3 source-currentness cases, material-authorization changes, cache-boundary mutations/revocations; new main-window missing-source failure/recovery. Shared source epoch/live checks remain authoritative. | fake-first / Qt / native |
| Cache hit, pre-dispatch cancel, late cancel, retries, uncertain/incomplete dispatch | Core/Workbench S3 integration cases and new eight-family cache checks. Cache produces no new transmission; uncertain attempt stays unknown; terminal fake response is adapter evidence, not delivery. | fake-first / Qt / native |
| Audit and workflow result evidence | S3-R1 projection tests, new Explain/Review cases, native `test_s3r1_gui_workflow_both_visible_audits_show_existing_evidence`. Result and expandable Audit compare actual internal metadata and exclude raw/vendor sentinels. | fake-first / Qt / native |
| History reflects used context, no inference from cached/failed turns | S3 Sources UI/send/history round trip; complete shared history/context/message/authorization/cache regressions. Source locators/context hashes retain prepared content identity; history is not a per-retry delivery receipt. | fake-first / Qt / native |
| Project scope, private/missing/denied/binary/sensitive/invalid content, escapes/links | S1/S2 acquisition cases, native junction, symlink/late-escape and safe-diagnostic cases. No roots, formats, read grants or link policy expanded. | fake-first; Windows filesystem |
| Physical per-file/aggregate read caps, failed reads and retained captures | All S2-R1 instrumented stream cases, including growth, short reads, partial I/O, invalid data, exact-fit refusal and retained allowance. Caps stay 512,000 accepted bytes/file and 2,000,000 actual bytes/pass. | fake-first |
| Private configuration and QSettings | GUI conftest private INI factory and wrapper before/after native snapshots. Standalone smoke has separate state/cache/history plus its own snapshots; native profile is unchanged. | Qt / Windows native |
| Untrusted source/provider content | Existing selected-fragment untrusted-data tests and shared literal-rendering tests; original fixture includes inert executable-looking text. No content is treated as permission or executed. | fake-first / Qt |
| Discover/add/remove/state/Preview/errors/keyboard/close/reopen | New `test_s4_main_window_accessible_sources_error_recovery_and_reopen`; S2 close-during-worker; S3 UI cancellation/currentness tests. Actual More menu action, Space/Tab, Escape and retained panel verified, including native. | Qt offscreen / Windows native |
| RDX-1/RDX-2 regression and historical/C3 unknowns | Complete sandbox campaign plus static retained-disposition reconciliation. No producer/run/data/metric provenance reconstructed, no general code-readiness claim. | fake-first / static |

## Commands, environment and logs

All commands run from the repository root. `conda` below resolves explicitly to
`C:\Users\usuario\anaconda3\Scripts\conda.exe`; prefix:
`conda run --no-capture-output -n om_env python`. Existing interpreter:
`C:\DesarrolloyDatos\Areas\Working\Python\om_env\python.exe`; `core` originates
from this checkout's `core/__init__.py`. No install/dependency/environment change.
`env_check.py`: exit 0, zero required failures (console evidence).

All S4 operational logs below live under `notes/agent-runs/2026-10-30/`.
`run_tests.py` owns logs, private basetemp, read-only native Qt snapshots and
300-second watchdog assessments. `-p no:cacheprovider` disables only pytest's
auxiliary cache, not LLM caches under test. `-ra` exposes reasons for non-PASS.

```powershell
# Baseline S1–S3 / Sources / offscreen GUI: 135 PASS, exit 0.
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_source_context.py tests/test_llm_source_integration.py tests/gui/test_workbench_source_context.py tests/gui/test_workbench_source_integration.py --maxfail 0 --timeout 600 -- -p no:cacheprovider

# New S4 focal campaign: final 12 PASS, exit 0.
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_source_qualification.py --maxfail 0 --timeout 300 -- -p no:cacheprovider

# Complete sandbox selection, with three explicit forbidden-runtime SKIPs.
# Set before the first QApplication; no source/test/tool edits while running.
$env:QT_QPA_PLATFORM='offscreen'
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --maxfail 0 --timeout 1800 -- -p no:cacheprovider -p tools.agent.rdx3_s4_test_limits -ra -o faulthandler_timeout=300
Remove-Item Env:QT_QPA_PLATFORM

# Separate process: native Windows focal GUI, 5 PASS, 51 deselected, exit 0.
$env:PYXCYBSIM_S3_QT_PLATFORM='windows'
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_source_qualification.py tests/gui/test_workbench_source_integration.py --maxfail 0 --timeout 300 -- -k 'main_window_accessible or sources_ui or selection_change or identical_bytes or s3r1_gui' -p no:cacheprovider -ra
Remove-Item Env:PYXCYBSIM_S3_QT_PLATFORM

# Style of exactly the changed Python files.
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label s4_ruff_closure --hard-timeout 120 -- python -m ruff check gui/pyxcybsim_workbench/widgets/llm_assist.py tools/agent/rdx3_source_smoke.py tools/agent/rdx3_s4_test_limits.py tests/gui/test_workbench_source_qualification.py
```

| Evidence | Result / exit | Log filename |
|---|---|---|
| Baseline focal | 135 PASS / 0; no skips/warnings | `pytest_sandbox_tests_test_llm_source_context.py_tests_test_llm_source_integration.py_tests_gui_test_workbench__114911.log` |
| S4 focal | 12 PASS / 0; no skips/warnings | `pytest_sandbox_tests_gui_test_workbench_source_qualification.py_115350.log` |
| Second complete attempt | 5472 PASS, 2 SKIP, 35 deselected, 25 warnings, 1 fixture ERROR / 1 | `pytest_sandbox_all_testpaths_120626.log` |
| Memory fixture isolation | 12 PASS, 33 deselected / 0 | `pytest_sandbox_tests_gui_test_workbench_llm_memory.py_122557.log` |
| Final complete sandbox, explicit runtime limits | **5471 PASS, 4 SKIP, 35 deselected, 25 warnings / 0**; 997.62 s pytest / 1017.937 s wrapper | `pytest_sandbox_all_testpaths_122703.log` |
| Native Windows focal | 5 PASS / 0; 51 intentionally deselected, no skips/warnings | `pytest_sandbox_tests_gui_test_workbench_source_qualification.py_tests_gui_test_workbench_source_integration.py_115653.log` |
| Ruff final (four Python files) | PASS / 0 | `s4_ruff_closure_122801.log` |
| Import provenance | PASS / 0 | `s4_import_120700.log` |
| Git objects | PASS / 0 | `s4_git_integrity_120703.log` |
| Published-base fetch | PASS / 0 | `s4_remote_base_115748.log` |
| Real main-window inspection (fake only) | Ordinary close, exit 0; 193 s; QSettings UNCHANGED | `s4_native_inspection_115320.log` |
| Documentary lifecycle | PASS / 0; no findings | `s4_lifecycle_124514.log` |
| Final source-byte pin | PASS / 0; all 15 files match the pre-final-campaign capture | `s4-source-pin-check.txt` |

Explicitly unqualified cases and warning classes:

- `core/llm/tests/test_local_provider_smoke.py`: real local-provider module
  requires configured generation/embedding endpoints; absent in this campaign.
  Its collection SKIP is not provider delivery evidence. No real endpoint was
  enabled to turn it into a PASS.
- `test_notebook_run_cell_control_requires_advanced_mode` and
  `test_notebook_kernel_session_preserves_state_across_cells` /
  `test_notebook_kernel_session_emits_execution_events`: three exact S4
  runtime-prohibition SKIPs, explicitly selected by the opt-in limit plugin.
  Their production implementations and original test assertions remain unchanged.
  No Sources, authorization, cache, overlap or traceability case is waived.
- Scope deselections follow the existing `sandbox and not slow` predicate;
  external/other scopes are not asserted as executed qualification.
- OMPython/pyparsing deprecations originate in the installed parser imported by
  `test_cybsim_validate_package.py::test_main_emits_paths_status_and_summary`.
  Its discovery/class runners are fake; this is no OpenModelica runtime claim.
  Keep the dependency warning, without upgrading packages or editing tooling.
- Three `PytestReturnNotNoneWarning`s belong to existing `test_sweeps.py` list
  returns (`test_grid_node_cartesian_product`, `test_nested_plan_crossover_structure`,
  `test_montecarlo_node_is_reproducible`). They are historical test-maintenance
  warnings, not changes to numerical semantics; no out-of-scope test rewrite.

Final campaign accounting is exact: **22** OMPython/pyparsing deprecations and
**3** sweep return-value warnings, **4** runtime/endpoint SKIPs, **35** marker
deselections, **0 FAIL/ERROR**, exit **0**. All 147 Sources/S4 focal cases are
included and PASS. Native QSettings is UNCHANGED after child/atexit completion.
Watchdog assessments at 300/600/900 s were PROGRESSING; ordinary exit, no
inactivity/hard timeout. No IPKernelApp warning, kernel launch, OS-error diagnostic
or faulthandler timeout dump appears in the final campaign. This final PASS does
not erase the preceding storage incident or incidental kernel executions.

Before/after JSON snapshots accompany each pytest log; native inspection uses
`s4-native-inspection/qsettings-before.json` and `qsettings-after.json`.
The native GUI test process asserts `QApplication.platformName() == 'windows'`;
default source integration/new main-window tests assert `offscreen`. Neither
platform is inferred from an environment variable alone.

Operational provenance also retains `s4-published-base.json` (captured connected
GitHub response fields), `s4-source-snapshot.json` (raw SHA256 for the four S4
Python files and eleven relevant unchanged source files, captured during the
second attempt), `s4-source-snapshot-final.json` (captured before the final
campaign, after completing the kernel limit), and `s4-evidence-manifest.json`
(final file/log/snapshot hashes and active
environment/base). Source bytes must match that snapshot at closure. Log headers
identify the actual command, interpreter, cwd and timeout; nested fake-wrapper
messages printed by wrapper unit tests are not independent qualification logs.
These ignored operational files do not replace the canonical report or Git.

## Actual Windows inspection and human boundary

Started through `run_monitored.py --label s4_native_inspection --review-after
300 --hard-timeout 1020 --expected-max-duration 900 -- python
tools/agent/rdx3_source_smoke.py --session-root
notes/agent-runs/2026-10-30/s4-native-inspection --launch --seconds 900`.
Using the Windows Computer Use skill, selected the actual returned S4 main
window and observed screenshots/accessibility. Opened Assistant with Ctrl+Alt+A,
Details / settings → Sources…, Discover, original candidate, Space and Consult.
Observed referenced/no hash before consultation; consulted/hash/text/extent and
INTERNAL core.related / UNKNOWN unknown_s4_dependency afterward. Related stayed
unchecked/unconsulted. Returned with Alt+Left, entered a synthetic question,
clicked Send, inspected exact payload from the separate confirmation, then
declined. The visible notice said the remote request was not sent and the
question remained; Exact preview became empty/expired. Closed the actual window
with Alt+F4. No fake-input file was created in that inspection session.

The inspection proves these controls exist and can be reached in the real
application. Tool accessibility focus metadata lagged the visible editor;
used the identified edit's supported set-value action and confirmed visible
text. Keyboard focus behavior is separately asserted by Qt tests. No screenshots
were reconstructed or substituted. This is agent-operated native inspection,
**not the author's smoke or general human usability acceptance**. Narrow panel
geometry leaves small candidate/detail viewports under long project paths;
filtering/resizing is available, but author-scale comfort remains unqualified.

## Failures, findings and residual limits

Retained intermediate evidence (not final PASS evidence):

- Restricted Git branch creation failed on `.git/index.lock` permission; Conda
  failed before Python with Windows DLL-relocation/process-launch symptoms.
  The same branch/import command succeeded under managed escalation. Environment/
  Windows permissions, no project defect or ACL workaround.
- `_115230.log`: 10 PASS / 2 FAIL, exit 1. New tests incorrectly expected
  UNKNOWN instead of existing notebook USER authority, and `Sources` instead of
  actual menu `Sources…`. Corrected test expectations only.
- `_115307.log`: 11 PASS / 1 FAIL, exit 1. Return does not activate a non-default
  QPushButton; changed the keyboard test to standard Space activation. No Qt
  production behavior or focus policy changed.
- `s4_ruff_initial_115230.log`: exit 1 for one import-formatting issue in the new
  smoke tool. Explicit grouped import corrected; final Ruff passes.
- First complete attempt, `pytest_sandbox_all_testpaths_115433.log`: interrupted,
  **not PASS**, child exit 4294967295 (outer Conda exit 1), 603.75 s, native
  QSettings unchanged. First QApplication used Windows by default before later
  fixtures requested offscreen. It emitted a handled Windows COM diagnostic
  `0x8001010d` in the existing source-editor close test (the test then passed).
  Native storage-dialog residency subsequently buffered its 40-sample block,
  approximately 5 s per dialog. CPU activity was high and the log appeared idle;
  the agent classified it STALLED and terminated the verified pytest process/tree.
  The terminal trace actually shows the first residency variant had completed
  PASS, with the floating variant starting. Thus termination was premature:
  classify as **agent-interrupted / expensive progressing native validation**,
  not a demonstrated production deadlock or Sources regression. The wrapper's
  300/600 s assessments were PROGRESSING; its recorded ordinary child exit is
  not a timeout. No result total is fabricated for this incomplete attempt.
- That unmodified sandbox selection also started an actual IPython kernel in
  `test_workbench_import_smoke.py::test_notebook_run_cell_control_requires_advanced_mode`
  for synthetic `value = 3` / `print(value)` cells. It did not execute selected
  Sources, scientific models or project notebooks. This was outside S4's desired
  no-notebook-execution perimeter; the verified child kernel was terminated.
  The retry explicitly marks exactly this test SKIP through the opt-in S4
  plugin, initializes Qt offscreen before the first application, and adds the
  120-second stack-dump diagnostic. Existing real-kernel test bytes/production
  runtime remain unchanged; this excluded behavior is **not qualified**.
- The retry's two storage-residency variants each emitted a **nonfatal
  120-second faulthandler stack dump**, then completed PASS. Their actual
  `qpa=offscreen` records contain 40 samples each, with light/dark medians
  approximately 5.4–5.7 s/dialog in the accumulated full-suite process. CPU
  activity and repeatedly updated temporary captures demonstrated progress.
  These are diagnostic/performance observations, not command timeouts, test
  FAILs, source-preparation timings or proof of a new leak/deadlock. No sample,
  test or production lifetime/persistence behavior was removed to accelerate it.
- Second complete attempt, `_120626.log`: **5472 PASS / 2 SKIP / 35 deselected /
  25 warnings / 1 setup ERROR**, exit 1, 1072.32 s pytest / 1092.359 s wrapper,
  native QSettings unchanged. Existing memory case
  `test_r2_neutral_omissions_keep_exact_tuple_and_fresh_receipt[False-spaces-order-duplicates]`
  failed in fixture `setup → StateStore.save → _write` during the atomic write
  of the temporary USER profile, before Assistant construction or Sources use.
  The specific write/fsync/replace operation that failed is not established.
  Existing safe diagnostics suppressed the original OSError detail. Classify as
  **unreproduced shared fixture/storage availability error**, causally outside
  the one-line S4 presentation correction; exact underlying Windows cause is
  **UNKNOWN**, not a proven permission or production-code regression. The
  canonical focal rerun of all twelve variants passed, exit 0, without changing
  state/authorization/cache/production code. The final campaign's opt-in plugin
  only prints errno/winerror if an underlying OS failure recurs; it does not
  retry, suppress or alter that failure.
- That second log also exposed two existing real-kernel service tests executing
  synthetic `x=41`/`print(x+1)` and a hello message. Their sessions shut down in
  their own finally blocks. Together with the editor case above, **all three**
  real-kernel tests are explicitly SKIP in the final campaign. The initial
  one-case guard was incomplete; neither partial guard nor these incidental
  executions is claimed as a no-kernel campaign. Explicit test cells were
  synthetic and did not execute the selected Sources. Kernel startup/environment
  behavior is not qualified, and no kernel-dependent behavior is accepted by S4.

The final complete campaign passed without a fixture/storage error. Keep the
earlier isolated atomic-profile-write incident as **S4-ENV1: NOT REPRODUCED /
UNDERLYING CAUSE UNKNOWN**, not a corrected storage defect or new waiver.

**S4-U1, minor presentation finding, corrected:** Sources help still claimed
"No Preview/Send integration in S2" despite implemented S3. Replaced only that
sentence with accurate Preview/separate-send-authority guidance. The real
main-window test asserts the visible description; native inspection saw it.
No material Sources defect requiring a contract/security extension was found
in the executed focal scope. Complete-suite disposition is recorded above.

Preserved limits: Sources UI selects whole captured text/all saved cells;
no cell/range editor, silent clipping, recursive capture or filesystem watcher.
Currentness is checked at existing prepare/use/cache boundaries. Static bindings
and generated headers do not certify dependency closure, upstream freshness or
scientific correctness. UTF-8/BOM/CRLF-incomparable overlap remains conservative.
The injected smoke provider saves actual adapter input strings, not a vendor
receipt or full transport/delivery evidence. Embeddings are deliberately refused
by that smoke provider; stage tests use their existing separate fake providers.

Inherited findings remain at [roadmap §36.42.5](../pyxcybsim_llm_v1_roadmap.md):
P0-REV-01 remains MINOR / OPEN / DEFERRED FOR THIS PROMOTION; performance/resource,
corrupt-history, SDK/listing/attachment, RAG F4 and other recorded observations
retain their exact bounded dispositions. Passing general regressions does not
close them or certify physical latency, long-duration resource plateau, real
SDK routes or historical private failures. S4 does not reopen OA-1/FS-1.

Units, time, solvers, ZOH/state jumps, observables, model/declaration authority,
datasets, exports, metrics and external-runtime boundaries are unchanged.
Sources focal/native flows launch no real provider, notebook kernel,
Modelica/FMU/R runtime or external simulation. The first shared-suite synthetic
kernel exception and its explicit retry exclusion are disclosed above. No
scientific validation, execution/export PASS,
LLM Code Readiness, C3, UX3, L7 or Book Phase 10 is claimed. C3 /
RDX3-RESULT-PROVENANCE-01 is **OPEN / UNIMPLEMENTED / NOT WAIVED**.

## Provisional gate and review handoff

Closure commands (same root/environment/prefix):

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label s4_lifecycle --hard-timeout 120 -- python tools/agent/check_notes_lifecycle.py
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label s4_staged_diff --hard-timeout 120 -- git diff --cached adcf373fcaffea81b4f3cdd03f3d364ca18aa9c2 --check
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label s4_git_integrity --hard-timeout 120 -- git fsck --full --no-dangling
```

Source-pin closure compares each current raw SHA256 with the pre-final-campaign
JSON and fails on any drift. Four focal/native/full wrapper snapshot pairs were
also compared byte-for-byte: identical. Final staged review is limited to the
seven files above; Git whitespace, commit/parent/tree/index and retained-branch
checks are recorded in `s4_staged_diff_*.log` / `s4_commit_closure_*.log`.
Main/origin remain the published base; no push, PR or promotion is performed.

Technical disposition: **S4 — IMPLEMENTED / QUALIFIED / INDEPENDENT REVIEW
PENDING / AUTHOR SMOKE PENDING**. The complete sandbox selection passed under
the explicit no-kernel limit; unexecuted real runtime cases remain unqualified.
Next boundary is a separate independent read-only review of the exact local S4
commit, then the author's protocol. Publication/promotion remains **NOT AUTHORIZED**. No further
implementation phase is inferred. Raw logs and synthetic payloads stay under
notes as operational evidence; durable decisions and protocol live here. No
new book candidate. Stop after the coherent local commit and final SHA/tree report.

## S4-UX1 — author-smoke usability remediation, 2026-10-30

**S4-UX1 — IMPLEMENTED / VALIDATED / INDEPENDENT REVIEW
PENDING / AUTHOR SMOKE PENDING. Publication is not authorized.**
The author began the real S4 smoke and reported seven usability obstacles:
insufficient file/relationship space, persistent discovery diagnostics, technical
identities preceding understandable content, unclear check/read/use distinctions,
confusion with Memory/transmission, and an unclear transition to the question.
The original S4 automation is retained as technical evidence, **not functional
acceptance by the author**. This focused corrective authority does not reopen
Sources architecture or authorize another workstream.

Starting checks: exact local `codex/rdx3-source-context-s4` HEAD
`c4d0e5c862ef8b151a7962ec7c78ea94b6ee7c57`, clean index/tree. Connected GitHub
`branches/main` again returned published S3 acceptance
`adcf373fcaffea81b4f3cdd03f3d364ca18aa9c2`, parent S3-R1 `a5d1663d...`.
Local main/origin matched. Original S4 remains the parent of this single local
UX1 successor; earlier branches remain. Same checkout and principal om_env,
verified interpreter/import origin; no checkout, installation or environment change.

Classification: focused UX implementation and qualification. Layer: Workbench
presentation only. Saved sources and the existing shared prepared manifest,
operation evidence and invalidation mechanisms remain authoritative.

### Visible behavior and exact file scope

| File | Change |
|---|---|
| `gui/pyxcybsim_workbench/widgets/assistant_context.py` | Compact project/counters, standard vertical splitter, large file list, Saved text / Related files / Technical details tabs, readable state labels, explicit Read locally and Review in question. Complete original technical evidence/discovery policy remains on demand. |
| `gui/pyxcybsim_workbench/widgets/llm_assist.py` | Connect the Sources action to existing Conversation; add a Sources summary distinct from Memory and a Review / Preview button reusing `prepare_request` / `show_exact_preview`. Project actual prepared entries and clear the projection through existing invalidation/completion. |
| `tests/gui/test_workbench_sources_ux1.py` | 17 new cases: sizes, native actual main window, keyboard, long names, highlight/check/read distinctions, related candidate/no implicit acquisition, multiple files, shared Preview, consent/invalidation, cache/dispatch, embedding deferral, unavailable/changed/invalid source, summary refresh without body rehash. |
| `tests/gui/test_workbench_source_context.py`, `test_workbench_source_qualification.py` | One UI lookup each now uses the existing row's SourceSelection logical path, since visible row labels intentionally contain user-readable state. No oracle weakened. |
| This report; `rdx3_s4_author_smoke.md`; roadmap §37.7 | Additive correction/evidence, revised author steps and separate review/smoke gates. |

No service/viewmodel adaptation was needed. Core, parser, acquisition,
authorization, provider, transport, cache, scientific producer, dataset, metric
and wrapper code remain unchanged. The existing S4 no-kernel test-limit plugin
is reused unchanged. Units, time, solver, ZOH/state jumps, observables, physical
read caps, scope/link policy, authority and external-runtime boundaries remain intact.

| Author concern | Corrected presentation / evidence |
|---|---|
| Main list too small; discovery text dominant | Project name/count and concise guidance stay visible. Full project path/limits/policy move to Technical details → Discovery policy. Files and lower information pane use a resizable Qt splitter; native normal case 500×800 has a 446×252 file viewport. |
| Hashes before understandable source information | Saved text is the default tab, with file status and a plain-language kind/authority label. Raw hash, consultation IDs, representation, transforms, omissions and complete captured extents/text remain in Technical details → Source evidence. |
| Related list uncomfortable | Related files occupies the whole lower pane when opened; splitter adjustment is available. INTERNAL adds a checked candidate only, with a visible instruction to read it. EXTERNAL/UNKNOWN remain information, never read grants/completeness requirements. |
| Highlighting confused with using a source | Highlight inspects, checkbox selects, Read locally consults explicitly. Labels distinguish Not selected, Selected · Not read, Read locally · Ready for Preview, Included in current Preview and Sent · See Audit. Removing a check invalidates the existing Preview, retaining previous local consultation facts. |
| CONSULTED confused with Memory or send | Visible guidance and the question summary explicitly separate Sources from Memory. Read/selection count cannot create operation evidence. Sent counts only captured revisions present in existing `source_transmissions`; a cache hit alone produces no new Sent state. Exact contractual terms stay in technical evidence. |
| No clear path to the question | Review in question is enabled only for checked, locally captured, non-stale/non-unavailable selections; it navigates and focuses the existing draft without reading or sending. Review / Preview uses existing preparation and Exact preview, with no automatic consent/send. An empty question is never invented. |
| Prepared state/currentness | The widget projects `selected_source` locators from the actual shared ContextManifest. Merely reading/checking does not mark inclusion; embedding stages holding Sources do not count as included. Existing selection/question/route/cancel/hide invalidation and operation completion clear this ephemeral projection. No alternate planner or permission store exists. |
| Long paths and resizing | File list scrolls horizontally and exposes full logical paths in tooltips. The summary filename is elided to available width, with its full path retained in tooltip/technical evidence. A 216-character relative filename now fits an actual 480×740 native dock with a 426×216 file list. |

Counters distinguish selected local captures, actual current-Preview files, and
captured revisions with evidenced provider operations. `Sent` is scoped to that
existing evidence and still does not attest full remote delivery. The current
Sources UI still selects whole saved text/all saved notebook cells. It adds no
range editor, automatic read, file watcher, persistence, silent clip or recursive
acquisition. Summary refresh uses immutable capture evidence and an ephemeral
selection lookup, without body rehash or filesystem polling.

### Saved-file validation and reproducible visual evidence

All commands use the same root, explicit installed Conda launcher and om_env
prefix documented above. Logs are under `notes/agent-runs/2026-10-30/`.

```powershell
# Final source/selection/consent/cache/GUI regression, offscreen.
$env:QT_QPA_PLATFORM='offscreen'
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_source_context.py tests/test_llm_source_integration.py tests/gui/test_workbench_source_context.py tests/gui/test_workbench_source_integration.py tests/gui/test_workbench_source_qualification.py tests/gui/test_workbench_sources_ux1.py --maxfail 0 --timeout 600 -- -p no:cacheprovider -ra

# Separate native Windows process; existing private QSettings guard applies.
$env:QT_QPA_PLATFORM='windows'
$env:PYXCYBSIM_S3_QT_PLATFORM='windows'
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_sources_ux1.py tests/gui/test_workbench_source_integration.py --maxfail 0 --timeout 300 -- -k 'native_capable or actual_preview_counts or files_space or sources_ui or s3r1_gui or selection_change or long_filename' -p no:cacheprovider -ra

# Final complete sandbox; native tests above remain separate evidence.
Remove-Item Env:PYXCYBSIM_S3_QT_PLATFORM
$env:QT_QPA_PLATFORM='offscreen'
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --maxfail 0 --timeout 1800 -- -p no:cacheprovider -p tools.agent.rdx3_s4_test_limits -ra -o faulthandler_timeout=300
```

| Evidence | Result / exit | Log |
|---|---|---|
| Initial existing affected GUI regression | 82 PASS / 0 | `pytest_sandbox_tests_gui_test_workbench_source_context.py_tests_gui_test_workbench_source_integration.py_tests_150644.log` |
| Final combined Sources regression | **164 PASS / 0**, no skips/warnings | `pytest_sandbox_tests_test_llm_source_context.py_tests_test_llm_source_integration.py_tests_gui_test_workbench__152859.log` |
| Final native Windows focal | **12 PASS / 0**, 49 intentional deselections, no skips/warnings | `pytest_sandbox_tests_gui_test_workbench_sources_ux1.py_tests_gui_test_workbench_source_integration.py_152857.log` |
| Native long-path repro after correction | PASS / 0; 480×740 dock, QSettings unchanged | `s4ux1_long_path_fresh_152913.log` |
| Environment | PASS / 0; zero required failures | `s4ux1_env_151918.log` |
| Final Ruff, five affected Python files | PASS / 0 | `s4ux1_ruff_frozen_153155.log` |
| Final complete sandbox | **5488 PASS / 4 SKIP / 35 deselected / 25 warnings / 0** | `pytest_sandbox_all_testpaths_153204.log` |
| Final import provenance | PASS / 0; exact principal interpreter and checkout origin | `s4ux1_import_final_153657.log` |
| Documentary lifecycle | PASS / 0; final check repeated after documentary closure | `s4ux1_lifecycle_final_153656.log`, `s4ux1_lifecycle_closure_*.log` |
| Git object integrity | PASS / 0 | `s4ux1_git_integrity_153655.log`; post-commit check in `s4ux1_commit_closure_*.log` |
| Frozen bytes / evidence provenance | PASS / 0; seven raw file hashes and three QSettings pairs unchanged | `s4ux1_evidence_closure_154920.log`, `s4ux1-evidence-manifest.json` |

The final complete campaign finished normally: pytest 992.78 s; wrapper
1012.469 s, exit 0, no timeout, three watchdog reviews all PROGRESSING.
All 17 new UX1 cases passed in that complete selection as well as focal validation.
The four SKIPs are explicit: unconfigured `core/llm/tests/test_local_provider_smoke.py`
and the three unchanged real-kernel cases listed by
`tools/agent/rdx3_s4_test_limits.py` (`test_notebook_run_cell_control_requires_advanced_mode`,
`test_notebook_kernel_session_preserves_state_across_cells`,
`test_notebook_kernel_session_emits_execution_events`). They are unexecuted,
not waived or PASS. The existing sandbox/not-slow marker selection deselects 35;
no Sources requirement is removed. The 25 warnings retain the S4 dispositions:
22 installed OMPython/pyparsing deprecations from the synthetic package-validation
test and three pre-existing `PytestReturnNotNoneWarning` cases in `test_sweeps.py`.
They are not Sources regressions or closed historical findings. No real provider,
notebook kernel, OpenModelica process, FMU or external simulation was launched
to qualify Sources.

Every focal/native wrapper reports `QT_SETTINGS_GUARD=UNCHANGED`; adjacent
before/after JSON snapshots include child exit/atexit. Native platform is asserted
by the fixture, not inferred from the test name. Existing private INI factories
remain installed through teardown; no Sources setting is added to native HKCU.

The actual native main-window fixture produced unmodified captures in
`pytest-temp/pytest-lmjsmbre/test_ux1_native_capable_main_w0/`:
`s4ux1-sources-windows.png`, `s4ux1-related-windows.png`, and
`s4ux1-technical-windows.png`. Additional corrected long-path capture:
`s4ux1-long-paths-final/long-paths-windows.png`. These are Qt-generated native
widget captures of synthetic data, not reconstructed/edited images or an
independent human smoke. The agent inspected the actual captures. The earlier
offscreen-only captures with missing font glyphs are not readability evidence;
the new test fixture follows existing workflow tests by loading installed Segoe UI
into that test process, without changing application or Windows font settings.

### Intermediate findings and limits retained

- Initial Ruff `s4ux1_ruff_initial_150643.log`: exit 1, redundant generator
  parentheses; corrected, no behavior/policy change. Intermediate 14/15/16-case
  GUI and native iterations remain operational evidence, superseded by the
  final affected-byte focal results above.
- Native long-path diagnostic `s4ux1_long_paths_152403.log`: genuine presentation
  FAIL / exit 1, a long filename forced 1288×740. Corrected by a width-constrained,
  elided summary heading with full tooltip/evidence. Permanent offscreen/native
  regression covers the 216-character relative path. Follow-up `_152625` failed
  before GUI construction due to a misplaced test insertion (SyntaxError), which
  was corrected; `_152657` still showed enlarged geometry in the reused private
  session (the exact cause of that follow-up result is not established).
  Subsequent native checks, including a fresh private session `_152913`, PASS.
- First UX1 complete attempt `pytest_sandbox_all_testpaths_151928.log`: deliberately
  interrupted for this discovered UX defect before changing code. Child/outer exit
  1, 379.469 s, QSettings unchanged, watchdog PROGRESSING. It is **INCOMPLETE, NOT
  PASS**, not an alleged hang. No broad campaigns were run during the initial UI
  tweaks; the corrected bytes receive their own final complete campaign.

Previously recorded S4 incidents, historical findings and C3 dispositions remain
unchanged. No statistical latency/resource improvement, screen-reader certification,
all-display-scaling coverage, real provider delivery or scientific acceptance is
claimed. The author must still judge actual comfort, wording and workflow at the
author's own scaling/project after independent review. The revised smoke protocol
uses a new synthetic private session and preserves the author's first smoke.
No publication/promotion, UX3/L7/C3 work, scientific parser/producer/runtime change,
or author acceptance is inferred. **C3 OPEN / UNIMPLEMENTED / NOT WAIVED.**

### Local delivery and review boundary

Pre-final-campaign `s4ux1-source-pin-final.json` pins the five affected Python
files plus the unchanged S4 test-limit and smoke tools. Closure compares all seven
raw SHA256 values; they remain identical to the executable bytes qualified by the
complete campaign. The evidence manifest pins three final logs, their native
QSettings before/after snapshots and four unmodified Windows captures. Documentation
is reconciled after terminal results; no executable/test/tool change follows the
final campaign. Operational helpers/logs stay under ignored notes, not the commit.

Final staged review (`s4ux1_staged_diff_*.log`) checks exactly the eight files above,
whitespace and absence of unstaged/untracked changes. `s4ux1_commit_closure_*.log`
and `s4ux1-commit-closure.json` record the actual final SHA, sole parent original
S4 `c4d0e5c862ef8b151a7962ec7c78ea94b6ee7c57`, tree/index cleanliness, object
integrity and preserved earlier branches/main/origin. Resolve the UX1 identity
with `git rev-parse codex/rdx3-source-context-s4`; its exact SHA is also delivered
in the final response, avoiding a self-referential hash in its own content.

**S4-UX1 — IMPLEMENTED / VALIDATED / INDEPENDENT REVIEW PENDING / AUTHOR SMOKE
PENDING.** The next step is independent review of this exact local successor and
retained S4 qualification, then the revised author protocol. Human comfort and
acceptance remain the author's decision. No publication or promotion is authorized.
**STOP after local commit and evidence delivery.**

## S4 author acceptance and direct publication authority — 2026-10-30

The author expressly accepts original qualified S4
`c4d0e5c862ef8b151a7962ec7c78ea94b6ee7c57` and S4-UX1
`aa70d715f557e8cadd2e6c9e3daad07c4de85c9c`. UX1 resolved usability obstacles
reported in the first smoke. The author now reports independent review
**PASS WITH MINOR FINDINGS**, with no material defects, and a satisfactory
second functional smoke **PASS**. These review/smoke outcomes are recorded
from the author's explicit closeout instruction, not inferred from automation
or presented as a newly executed agent review/smoke. No separate review artifact
or human test log was supplied with that decision.

Accepted-byte evidence is reused unchanged: final sandbox **5488 PASS / 4 SKIP /
35 deselected / 25 warnings / exit 0**; native Windows Qt **12 PASS / exit 0**,
QSettings/HKCU unchanged. The existing skipped-kernel/unconfigured-provider,
warning and historical-incident dispositions above remain intact. No suite replay,
production/test change, real-provider delivery claim or scientific qualification
is added by this documentary successor.

Non-blocking deferred improvements remain OPEN:

| Identifier | Deferred scope |
|---|---|
| UX-FOLLOWUP-1 | Direct access to selected sources for removal, with correct Preview invalidation. |
| UX-FOLLOWUP-2 | Automatic return to Conversation after sending, keeping Audit accessible. |
| UX-FOLLOWUP-3 | Study configurable compact/integrated review in Conversation, preserving every contractually required consent. |
| BUDGET-FOLLOWUP | Diagnose the author's length/budget concerns separately; do not modify limits without diagnosis. |
| Reviewer minor finding | Improve visible feedback for actions whose prerequisites are missing. |

These are not smoke failures, material blockers, waivers or authorization for a
new RDX. No UX or budget implementation is included. **C3 /
RDX3-RESULT-PROVENANCE-01 OPEN / UNIMPLEMENTED / NOT WAIVED.** No LLM Code
Readiness is declared; acceptance closes Sources S0–S4 only.

The author authorizes a documentary acceptance commit on the existing S4 branch
and normal direct fast-forward publication of that final HEAD to the S4 branch
and GitHub main, only while remote main is exactly published S3 acceptance
`adcf373fcaffea81b4f3cdd03f3d364ca18aa9c2`. Administrative bypass of the PR
requirement is permitted; force push, rebase, squash and protection changes are
not. Earlier branches and original commits must remain. An unexpected remote
main change stops publication. Fetch immediately before push, verify remote refs
by subsequent fetch, and fast-forward local main to the exact published SHA.

This two-file documentary successor changes only this report and roadmap §37.8.
Checks: exact documentary diff/whitespace, canonical lifecycle, ancestry and clean
tree/index; accepted implementation evidence is reused without sandbox replay.
Monitored commands/logs are retained under `notes/agent-runs/2026-10-30/` with
the `s4_acceptance_*` prefix. Actual publication SHA and remote verification are
reported after push; no self-referential commit hash is invented here. This
decision supersedes earlier review/smoke/publication pending gates for Sources
only. **STOP after verified promotion; no later workstream is authorized.**
