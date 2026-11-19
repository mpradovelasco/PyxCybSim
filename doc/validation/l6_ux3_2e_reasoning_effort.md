# L6-UX3-2E reasoning effort

## E1 saved-profile characterization

The existing USER profile `smoke-openai` declares adapter `openai` at
`l1-1`, runtime `openai-api` without a service version, official Responses
at `https://api.openai.com/v1/responses`, and `gpt-6-luna` without an asserted
revision. It has no configured generation fallback. The S2 checkout accepted
Default and rejected explicit `none` and `low` before provider construction.
The capability diagnostic was `runtime_identity_must_be_openai`.

The compatibility rule recognizes that exact declaration as the reviewed
official transport. The original runtime string and profile identity remain
in the request and authorization. Profiles are read via the existing USER
selection interface, with PROJECT privacy still applied. Unverified models,
revisions, API flavors, adapter/runtime versions and proxy endpoints gain no
new qualification.

## Evidence and control semantics

| Level | Scope |
| --- | --- |
| Documented | Luna Responses offers `none`, `low`, `medium`, `high`, `xhigh` and `max`. The documented omission default is `medium`. |
| Offline serialization verified | OpenAI Python 2.44.0 and httpx 0.28.1 on the reviewed Responses transport. Default omits the field. Explicit `none` sends `{"reasoning":{"effort":"none"}}`. |
| Real provider accepted | The previously authorized UX3-2 requests established acceptance of `none` and `low` on the recorded route/account. Current account readiness and real acceptance of the other values remain unverified. |
| Behavior verified | No behavioral evidence for the effect of the tested efforts. The historical zero reasoning-token count for `low` leaves its behavioral effect undetermined. |

Temperature and top-p are incompatible with active Luna effort, including
omission at the documented default. Explicit `none` preserves configured
sampling fields. Profile validation allows these defaults to be saved before
choosing a per-request effort. Preparation still rejects incompatible
combinations for every configured route. Legacy direct-client config defaults
remain separate from the Assistant's Default selection.

Workbench derives choices from route evidence and sampling compatibility. It
keeps a selected effort while compatible and clears it when the route no
longer offers it. The profile and favorite remain unchanged by selection.
The control and its help button share the same tooltip, and the help dialog
wraps and scrolls within narrow windows. Changing the effort or its effective
route invalidates prior Preview and consent.

[GPT-6 Luna model](https://developers.openai.com/api/docs/models/gpt-6-luna) ·
[GPT-6 sampling and effort](https://developers.openai.com/api/docs/guides/latest-model) ·
[Historical acceptance](l6_ux3_2_provider_qualification.md).

## Author smoke

Use the implementation worktree's `notes/ux3-2se-venv/Scripts/python.exe`.
Verify that `core`, `core.llm.ipython` and `gui.pyxcybsim_workbench` import
from that worktree with `-I -B`. The saved notebook cells were also tested
in a real ipykernel started by that interpreter with a deterministic
provider. [Structured format smoke and interpreter check](l6_ux3_2s_structured_outputs.md#author-smoke)

1. In Workbench, select the configured `smoke-openai` profile and
   `gpt-6-luna`. Open the Reasoning help and compare the Default, documented
   options, offline serialization and historical acceptance explanations.
2. Enter a synthetic question and use Prepare / Review. Under Default,
   `reasoning_effort` is absent from the serialized parameters. Select
   `none`, confirm the prior Preview expires, then prepare again and inspect
   the explicit value. The offline wire test checks the corresponding
   Responses field. Leave remote confirmation clear and use Preview only.
3. Select an unqualified favorite or enter a temporary model identifier.
   Check that explicit choices disappear and the unavailable explanation
   names the model or route restriction. Return to `gpt-6-luna` and check
   the choices again. Selection alone causes zero provider requests.

The recorded offline saved-profile check uses the supported USER path
and blocks provider construction. It can be repeated from the worktree.

```powershell
$P = 'notes/ux3-2se-venv/Scripts/python.exe'
& $P -I -B notes/agent-runs/2026-11-09/ux3_2se_openai_profile_metadata.py
```

**Historical date policy:** the runtime expiry described below is superseded
by the author-approved [non-expiring maintenance policy](l7_llm_evidence_renewal.md)
for RC13. Technical compatibility and request freshness remain mandatory.

The evidence review window of this historical implementation ends on 2026-11-17. A changed transport,
model revision or expired review needs its own evidence. Existing USER
configuration, credential references and project privacy stay in effect.

## Saved-file regression commands

Run from the implementation worktree with the isolated interpreter. These
scopes are disjoint. The notebook test launches an actual kernel with a fake
provider. The Workbench runs use offscreen Qt and guard native QSettings.

```powershell
$P = 'notes/ux3-2se-venv/Scripts/python.exe'
$core = @(rg --files tests -g 'test_llm_*.py' |
    Where-Object { $_ -match '^tests[\\/]test_llm_' -and $_ -notmatch 'test_llm_ipython_kernel\.py$' } |
    Sort-Object) + @('tests/test_runtime_detection.py')
& $P -I -B tools/agent/run_tests.py --scope sandbox --paths $core --timeout 350 --capture --maxfail 12 -- -p no:cacheprovider -k 'not native_windows_synthetic_roundtrip_and_cleanup'
& $P -I -B tools/agent/run_tests.py --scope notebook --paths tests/test_llm_ipython_kernel.py --timeout 110 --capture -- -p no:cacheprovider

$env:QT_QPA_PLATFORM = 'offscreen'
$workbench = @(
    'tests/gui/test_workbench_llm_budgeting.py'
    'tests/gui/test_workbench_llm_workflows.py'
    'tests/gui/test_workbench_llm_profile_editor.py'
    'tests/gui/test_workbench_llm_execution.py'
    'tests/gui/test_workbench_llm_r2.py'
    'tests/gui/test_workbench_info_service.py'
)
& $P -I -B tools/agent/run_tests.py --scope sandbox --paths $workbench --timeout 350 --capture --maxfail 12 -- -p no:cacheprovider -k 'not (test_help_scope_excludes_theory_and_local_book_paths or test_precise_oversize_error_excerpt_and_failed_selection_blocks_send)'

$context = @(
    'tests/gui/test_assistant_document_workflow.py'
    'tests/gui/test_assistant_context_recovery.py'
    'tests/gui/test_workbench_llm_memory_ux.py'
    'tests/gui/test_workbench_llm_continuity.py'
    'tests/gui/test_workbench_llm_sessions.py'
    'tests/gui/test_workbench_llm_semantic_history.py'
    'tests/gui/test_workbench_source_integration.py'
    'tests/gui/test_workbench_source_qualification.py'
    'tests/gui/test_workbench_budget_diagnosis.py'
    'tests/gui/test_workbench_llm_attachment_recovery.py'
    'tests/gui/test_workbench_ux2_s1.py'
    'tests/gui/test_workbench_ux2_s2.py'
)
& $P -I -B tools/agent/run_tests.py --scope sandbox --paths $context --timeout 450 --capture --maxfail 12 -- -p no:cacheprovider -k 'not (test_long_route_combined_state_retains_readable_conversation or test_context_overview_unknown_capacity_then_exact_preparation)'
```

| Scope | Result | Log under `notes/agent-runs/2026-11-09/` |
| --- | --- | --- |
| Core, including transport, capability, RAG, History, workflows, Native IPython and runtime detection | Exit 0. 1,789 passed, one deselected | `pytest_sandbox_tests_test_llm_assistance.py_tests_test_llm_cache.py_tests_test_llm_capabilities.py_tests_test__125602.log` |
| Workbench Reasoning, structured workflows, profiles, execution, connection and Help | Exit 0. 193 passed, two deselected | `pytest_sandbox_tests_gui_test_workbench_llm_budgeting.py_tests_gui_test_workbench_llm_workflows.py_tests_gui_t_125601.log` |
| Workbench Context, Memory, History, source recovery, consent and related UX2 controls | Exit 0. 296 passed, seven deselected | `pytest_sandbox_tests_gui_test_assistant_document_workflow.py_tests_gui_test_assistant_context_recovery.py_test_125904.log` |
| Saved Native IPython notebook cells | Exit 0. One passed through real ipykernel with a fake provider | `pytest_notebook_tests_test_llm_ipython_kernel.py_125603.log` |

The final scope counts exclude all overlapping focal checks. Workbench tests
verify the real Qt controls in the offscreen harness. Author visual and
functional smoke remains a separate gate.
The saved-cell test used
`experiments/tests/native_ipython_assistant_smoke.ipynb` without changing
the notebook. Its Windows ZeroMQ event-loop warning was non-failing.

The before and after saved-profile command was
`$P -I -B notes/agent-runs/2026-11-09/ux3_2se_openai_profile_metadata.py`
under the monitored wrapper. Both exited 0. Before E2, Default prepared and
explicit `none` and `low` were rejected. After E2, all three prepared. The
USER settings hashes matched. Receipts are `ux3_2se_e1_saved_profile_122642.log`
and `ux3_2se_e2_saved_profile_123303.log`. This operation constructed no
generation provider.

## Source chain and independent review

| Local checkpoint | Exact SHA |
| --- | --- |
| Published `main` and `codex/l6-ux3-2-accepted` | `7270ef3559d98f4625e4785232cb5db443ce40bb` |
| S0 policy registration, documentation only | `71508ed8f2651d154f1880a9ba28b06adb5b9f30` |
| S2 structured output implementation | `5ea32b0f13c1d9680869d051ae0e180cd57b2a24` |
| E2 Reasoning Effort implementation | `8ef38f4f41bde6df0fd3ec41ea2f0307398fa7d7` |
| Integration fixtures and lint | `4775eec24417e372cffe6f7b1ce00549efda253f` |
| Corrective cycle 1 | `2e32af25ed34006b7cc1def70a765be14aec1917` |
| Corrective cycle 2 and reviewed technical candidate | `5ff64c6b88303dfbbe36e4c9a36bfb4322fa5cd6` |
| Reasoning help regression fixture only | `55090cb351b124b22ed88f313962b75e11b4a236` |

The independent reviewer inspected the published-to-candidate diff and
reproduced the initial findings using in-memory SDK/httpx transports.
A separate implementation agent made both corrective cycles. In cycle 1,
the native Ollama route began requiring both declared pins, native adapters
rejected error/success contradictions and kept genuine incomplete responses,
and report parsing rejected unpaired Unicode surrogates. The new Response
format control moved into Settings to preserve space in Conversation, and
its compact review label reads the frozen Preview mode. The native
incomplete paths preserve status and usage with partial JSON withheld.

The first re-review confirmed those corrections and reproduced one
additional contradiction in a native OpenAI envelope. Cycle 2 rejected
completed status with non-null incomplete details. The independent reviewer
approved the exact technical SHA above, with no unresolved findings. The
final in-memory probe confirmed exact single-send HTTP body bytes for
both native formats, rejection of the contradiction, genuine INCOMPLETE,
and preserved prompt-only behavior. Git ancestry and diff checks passed.
These are independent offline findings. Qt and live Ollama have separate
validation receipts.

The corrective implementation agent ran the canonical wrapper with the
commands below. The cycle 1 default-sandbox attempt stopped before pytest
with Windows registry access denied during the QSettings snapshot.
Managed escalation completed both cycles. QSettings guards were unchanged.

```powershell
& $P -I -B tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_structured_outputs.py tests/test_llm_providers.py tests/test_llm_workflows.py tests/gui/test_workbench_llm_workflows.py --maxfail 4 --timeout 180 --capture
& $P -I -B tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_structured_outputs.py --timeout 90 --capture
```

Cycle 1 exited 0 with 229 passes in
`pytest_sandbox_tests_test_llm_structured_outputs.py_tests_test_llm_providers.py_tests_test_llm_workflows.py_te_125046.log`.
Cycle 2 exited 0 with 64 passes in
`pytest_sandbox_tests_test_llm_structured_outputs.py_125434.log`.

The branch is `codex/l6-ux3-2s-2e-structured-effort` in the isolated
`notes/worktrees/ux3-2s-2e-structured-effort`. The editable venv uses
Python 3.12.13 with inherited SDK 2.44.0, httpx 0.28.1, PySide6 6.11.2,
IPython 9.17.1 and ipykernel 7.3.0. Isolated imports of `core`,
`core.llm.ipython`, and Workbench resolve to the candidate. The editable
metadata in shared `om_env` still points to the previously accepted
`ux3-1r-ipython-usability` worktree.

The isolated binding used `python -I -B -m venv --system-site-packages
notes/ux3-2se-venv` from the shared interpreter, then the candidate's
`$P -I -B tools/agent/install_editable.py --no-deps --extras ""` with
package indexes and build isolation disabled. Both exited 0
(`ux3_2se_venv_121015.log`, `install_editable_121021.log`).
The monitored `$P -I -B tools/agent/env_check.py` exited 0
(`ux3_2se_env_check_122335.log`). S0's
`tools/agent/check_notes_lifecycle.py`, `git diff --check` and
`git fsck --no-dangling` exited 0 before the documentation-only commit.
S0 receipts include `ux3-2s-2e-s0-lifecycle.log` and
`ux3-2s-2e-s0-git-integrity.log`.

The final review inspected the campaign attachment, repository instructions
and workflow prompts, the canonical roadmap and accepted qualification
report, shared assistance and message contracts, providers, profiles,
Workflows, Native IPython, Workbench services/viewmodels/widgets/help, and
the regression tests above. The Git preservation receipt lists the complete
changed-file inventory. Production changes are in Assistant request
preparation, provider transport and Workbench presentation. The
scientific model, experiment, units, time, solver, dataset and metrics
contracts remain in their existing layers. No generated sources or
scientific artifacts changed.

The final `$P -I -B tools/agent/check_notes_lifecycle.py`,
`git diff --check` and `git fsck --no-dangling` checks are recorded in
`ux3-2se-closeout-lifecycle.log`, `ux3-2se-closeout-git-integrity.log`,
and `ux3-2se-final-preservation.log`. The final receipt also compares the
published refs, seven pre-existing worktree heads, profile hashes and
isolated import origins. The guarded Qt snapshots match. The campaign
used no operative LLM credential changes and sent no cloud requests.

## Baseline exceptions

The detached control `notes/worktrees/ux3-2se-baseline-check` was run at
`7270ef3559d98f4625e4785232cb5db443ce40bb`. The following failures reproduced
there. They are separate from the Reasoning help change exercised in Light
and Dark, and remain for their owning campaigns.

| Baseline check | Result and detached-worktree log in `notes/agent-runs/2026-11-09/` |
| --- | --- |
| Matrix renderer and Help scope | Exit 1. Six renderer cases reported `math_renderer_unavailable` and Help scope flagged existing dollar-delimited content. `pytest_sandbox_tests_gui_test_assistant_matrix_rendering.py_tests_gui_test_workbench_info_service.py_123651.log` |
| Long-route continuity tooltip | Exit 1. Six variants expected the model name in the budget tooltip. `pytest_sandbox_tests_gui_test_workbench_llm_continuity.py_124207.log` |
| Oversized attachment notice | Exit 1. The notice omitted the numeric limits expected by the assertion. `pytest_sandbox_tests_gui_test_workbench_llm_r2.py_125452.log` |
| Context overview | Exit 1. The overview says the draft has no budget assessment, while the assertion expects older capacity wording. `pytest_sandbox_tests_gui_test_workbench_ux2_s1.py_125816.log` |
| Scoped Ruff | Exit 1 on baseline and candidate. All five diagnostics match by file, code and message. `ux3_2se_ruff_baseline_final_125303.log` and candidate `ux3_2se_ruff_closeout_125905.log` |

The isolated interpreter lacks the optional MiniRacer runtime. The
renderer-dependent GUI cases and the documented baseline assertions sit
outside the passing scopes above. The Windows Credential Manager round-trip
is deselected to keep credential validation mock-only. The campaign used
static candidate validators and fake-first runtime-detection tests for
scientific paths. No Modelica, FMU, R or PKNCA runtime was invoked.

## Joint author acceptance and publication authorization

**UX3-2E — AUTHOR TECHNICALLY AND FUNCTIONALLY APPROVED.**

**UX3-2E — AUTHOR SMOKE PASS.**

The author confirmed the final joint smoke on
`c4fda0701bfed76d8a6753317c76a5ba09807023`. The two-cycle independent
technical review passed `5ff64c6b88303dfbbe36e4c9a36bfb4322fa5cd6`.
Closure review at `0756a434beb6423b21035ba2957d66aa77f7e619` covered the
test-only Reasoning Help fixture adjustment and documentation closeout.
R1 independent review and regression evidence confirm preservation of the
Reasoning path. [Structured output and R1 acceptance](l6_ux3_2s_structured_outputs.md#joint-author-acceptance-and-publication-authorization)

Acceptance covers the saved `openai-api` identity on the narrowly qualified
official Responses route and preservation of the stored profile. Workbench
derives available efforts from the effective model, adapter, route and every
configured fallback. Default omits explicit effort. Explicit `none` is
distinct and remains subject to the route's sampling rules. Incompatible
effort and sampling combinations are blocked during preparation. Changes to
request identity expire Preview and consent, and the control and its Help
reflect the effective capability evidence.

Provider documentation, SDK serialization, historical live acceptance and
observed behavior retain separate scopes. All six explicit efforts were
verified by offline serialization. Only `none` and `low` have real OpenAI
acceptance within the historical receipt scope. The zero reported reasoning
tokens for `low` leave the effect of that setting undetermined.

The original qualification retained 1,789 Core, 193 Workbench, and 296
Context/History passes, one real ipykernel test with a deterministic fake
provider, and the separate pinned loopback Ollama probes. Counts are scoped
to their receipts and can overlap with R1. UX3-2S/2E made no cloud generation
requests. The optional MiniRacer environment limitation, deselected real
Windows credential round trip, and reproduced GUI, Help and Ruff baseline
findings remain classified above.

The author authorizes the joint documentation-only successor for one atomic,
non-forced publication to `main` and `codex/l6-ux3-2s-2e-accepted`.
[Joint decision and remaining gates](../pyxcybsim_llm_v1_roadmap.md#3756-joint-ux3-2s-ux3-2e-and-ux3-2s-r1-author-acceptance-2026-11-09)
