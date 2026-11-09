# L6-UX3-2S native structured outputs

## S1 design

The workflow report is the structured generation consumer. RAG selection and
embedding, continuity compaction, ordinary Question, and Workbench Test
connection keep their existing contracts. WorkflowService supplies the report
instructions and selects the format before AssistanceService composes the
messages. Its v1 schemas use the existing report field names and finding types.
Create and Refine require a candidate string. Explain and both reviews require
null. All fields are required and extra fields are rejected. The workflow parser
retains nonblank source, finding lengths, response size, duplicate-key and
nonfinite-number checks, citation checks against supplied context, and the
existing static source and notebook rules. A schema or static pass carries no
scientific validation.

Workflow preparation defaults to provider JSON Schema. JSON object is a
separate provider mode and prompt-only JSON requires explicit selection. The
latter still uses the same report parser and offers lower assurance. An
unqualified route or configured fallback fails preparation for a native mode.
Ordinary text omits provider formatting. There is no automatic format downgrade.

The immutable Preview and serialized L1 input bind the mode and complete schema
with a versioned name. Each MessageRule includes the format before message
projection and resource accounting. The wire hash covers the format and exact
content, and schema bytes count against the input budget. Re-preparation and
L1 preflight recompute the binding before cache or dispatch. The existing
authorization, selected context, source freshness, cancellation and deadline
checks remain in the execution path.

The product projects Responses `text.format` with a flat strict schema and
Ollama Chat Completions `response_format` with a nested schema. SDK and adapter
versions, API flavor, endpoint, runtime identity, and requested model/revision
are checked offline. The native role qualification stays separate from format
qualification. The transport still sends the exact selected context through its
existing message plan. [Accepted UX3-2 evidence](l6_ux3_2_provider_qualification.md)

## Schema identities and route limits

| Workflow intent | Required candidate | Schema | OutputFormat identity |
| --- | --- | --- | --- |
| Explain, technical review, scientific review | JSON null | `pyxcybsim_workflow_report_v1` | `2d8339f797b5795c73a82bd30a466de0915fa6eb722571b96bfe345bce12bd07` |
| Create, Refine | Full source string | `pyxcybsim_workflow_candidate_v1` | `1ae629c0d4ec96e37c3cfd32aae3cd1daf98662e8f1f7d8981e3405ac33bf447` |

The identity covers the mode, schema name and complete compact schema.
The schema closes the object, requires all eight fields and limits each
array to 100 string items. The portable provider subset admits these
structural constraints. The parser still enforces the 200,000-character
response limit, the 12,000-character item bound, nonblank candidates,
selected citation handles, source ownership and candidate validity.
Notebook checks remain static and preserve the established structure,
metadata, and output rules. Experiment binding stays deferred where it
could import user code.

- **OpenAI Responses** requires `l1-1`, SDK 2.44.0, httpx 0.28.1,
  `https://api.openai.com/v1/responses`, the exact official `openai` or
  `openai-api` declaration and `gpt-6-luna` without a separately asserted
  revision. The SDK request guard checks endpoint, framing and final bytes.
  It preserves `store=false` and zero SDK retries. Prior UX3-2 direct requests
  accepted the controls with small schemas. This campaign's full workflow
  schemas have offline transport and post-validation evidence on this route.
  [OpenAI Responses Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs?api-mode=responses)
- **Ollama LocalHTTP** requires the `ollama-smoke-1` compatibility route,
  `http://127.0.0.1:11434/v1/chat/completions`, httpx 0.28.1,
  declared Ollama 0.40.7 and the exact
  `ac896e5b8b34a1f4efa7b14d7520725140d5512484457fab45d2a4ea14c69dba` revision for
  `phi4:latest` or its `phi4` spelling. Preview makes no live probes. An
  unpinned profile can use ordinary text or explicit prompt-only JSON.
  LocalHTTP checks the one reviewed Chat request before send. Ollama feeds
  the nested schema to its local grammar. The compatibility implementation
  does not interpret the OpenAI `strict` flag separately.
  [Ollama compatibility](https://docs.ollama.com/api/openai-compatibility) ·
  [Ollama 0.40.7 compatibility source](https://github.com/ollama/ollama/blob/v0.40.7/openai/openai.go)
- **Groq and Gemini** remain unqualified for these native formats. The Groq
  adapter supplies chat messages and the Gemini adapter supplies generation
  settings. Neither currently serializes a reviewed response format.

Every configured native-format fallback must satisfy the same format
contract. Incompatible endpoint flavors and stop sequences fail preparation.
The application keeps its explicit retry policy and checks consent and
freshness at the existing boundaries. Provider refusal, malformed or error
envelopes, incomplete generation and invalid reports remain distinct
outcomes. No provider result creates scientific validation.

## Runtime receipts

The real smoke used two bounded synthetic reports on the corrected technical
candidate `2e32af25ed34006b7cc1def70a765be14aec1917`. Each used the exact
loopback Chat endpoint with a 512-token allowance and zero retries. Version
and installed tag checks ran before generation, and the loaded digest matched
after each response. Both passed workflow report validation. The first S2
run used the same two fixtures and produced the same body hashes. Total
campaign local generation requests were four.

| Mode | Body SHA-256 | Result |
| --- | --- | --- |
| JSON Schema | `efdcd5101c23c9a0552c55e6c86d0837590fec9fc6f3e15f11dea02a66647e0d` | Completed, one Chat attempt, 2,086 input and 59 output tokens |
| JSON object | `256a764e050caa014359026b14c5c75162b68c99e74b1d260046f221898d0309` | Completed, one Chat attempt, 2,086 input and 59 output tokens |

```powershell
$P = 'notes/ux3-2se-venv/Scripts/python.exe'
& $P -I -B tools/agent/run_monitored.py --label ux3_2se_ollama_final --hard-timeout 130 -- $P -I -B notes/agent-runs/2026-11-09/ux3_2se_ollama_workflow.py
```

Both monitored local runs exited 0. The receipts in the worktree's
`notes/agent-runs/2026-11-09/` are `ux3_2se_ollama_workflow_122337.log` and
`ux3_2se_ollama_final_125229.log`. The existing unpinned `smoke-ollama`
profile failed native preparation and accepted explicit prompt-only
preparation with sockets blocked, exit 0 in
`ux3-2se-saved-ollama-profile.log`. The smoke used isolated synthetic state.
The campaign sent zero OpenAI generation requests. The full workflow schemas
used the installed OpenAI SDK against mock HTTP, with earlier direct
acceptance retained as historical evidence.

## Author smoke

From the isolated worktree root, set `$P` to the interpreter shown below.
The deterministic fixture uses Workbench preparation and HTTP mock transports.
It asserts the exact Preview body, separate remote consent where applicable,
provider-enforced formats, a valid report, and rejection of invalid, refused
and incomplete reports. The Workbench test exercises the format selector and
invalidates the old Preview before sending a changed format.

```powershell
$P = 'notes/ux3-2se-venv/Scripts/python.exe'
& $P -I -B -c "import sys, core.llm.ipython; print(sys.executable); print(core.llm.ipython.__file__)"
& $P -I -B tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_structured_outputs.py tests/gui/test_workbench_llm_workflows.py --capture -- -p no:cacheprovider -k 'test_workbench_workflow_format_and_exact_dispatch or test_native_schema_is_independently_validated or test_native_format_provider_failures_are_terminal or test_workbench_format_selector_reprepares_native_workflow'
```

The import path should resolve under the implementation worktree. In a
notebook, select the same worktree interpreter as the kernel and verify
`sys.executable` and `core.llm.ipython.__file__` in the running kernel.
Use `NativeAssistant.prepare_workflow(..., output_mode=...)` with a trusted
read-only consistency callback, then inspect `review(exact=True)` before
authorizing. Ordinary Native IPython questions retain the text path.

## UX3-2S-R1 Workbench author-smoke remediation

The author prepared Explain with one context item and no explicit target.
Preparation correctly stopped locally, but the generic failure status obscured
the required selection. Settings exposed the response-mode choice without
showing the schema name or the difference in provider enforcement. The author
also observed the wheel changing Compaction level while scrolling the form.
Compaction level and Remote compaction consent bypassed the existing form
controls. UX3-2E passed the author smoke.

The Workbench now exposes **Select source file…** for Explain, reviews and
Refine. It shows the selected filename and parent, with the path available
in the tooltip and Conversation field. A missing target is an actionable
local blocker and leaves the draft and optional context available. Create
uses **Choose new destination…**, with the existing destination and ownership
checks applied on preparation. The service still owns source validation
and freshness, and only an explicit target selection supplies the workflow
source. Accessible action names and descriptions follow the selected task.

Settings describes the draft format and derives the versioned schema name
from the workflow contract. The prepared summary uses the frozen response
format and explains that preparation sent nothing. Audit distinguishes that
step from an authorized execution with a pending outcome. Exact Preview
retains the complete format and body, including
`output_format.schema_name` and OpenAI Responses `text.format.name` when
applicable. The existing invalidation path clears the prior Preview and its
consent on a format change. Route qualification, fallback checks and workflow
report validation retain their original scope.

The continuity, document strategy and History forms now use the shared
guarded combos and spin boxes wherever they previously used raw Qt form
controls. The guard passes the wheel through closed controls, preserves
open popup behavior and leaves deliberate keyboard and numeric edits
available. The standalone Profile Manager is outside this Assistant form
change.

### Local regression procedure

Use the campaign interpreter from the worktree root. The test fixtures isolate
profiles and the wrapper checks the native Qt settings fingerprint before and
after each run. The structured-output tests use mock transports.

```powershell
$P = 'notes/ux3-2se-venv/Scripts/python.exe'
$Gui = @(
    'tests/gui/test_workbench_llm_workflows.py'
    'tests/gui/test_workbench_llm_attachment_recovery.py'
    'tests/gui/test_workbench_llm_execution.py'
    'tests/gui/test_workbench_llm_ux1.py'
    'tests/gui/test_workbench_context_continuity.py'
    'tests/gui/test_workbench_llm_budgeting.py'
    'tests/gui/test_workbench_llm_r2.py'
)
& $P -I -B tools/agent/run_tests.py --scope sandbox --paths @Gui --timeout 280 -- -p no:cacheprovider -rs -k 'not test_precise_oversize_error_excerpt_and_failed_selection_blocks_send'
& $P -I -B tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_structured_outputs.py tests/test_llm_capabilities.py --timeout 200 -- -p no:cacheprovider
& $P -I -B tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_assistant_document_workflow.py tests/gui/test_workbench_continuity_smoke_recovery.py tests/gui/test_workbench_source_integration.py tests/gui/test_workbench_sources_ux1.py --timeout 220 -- -p no:cacheprovider
& $P -I -B tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_r2.py tests/gui/test_workbench_llm_budgeting.py --timeout 150 -- -p no:cacheprovider -k 'reasoning or effort or model_change_expires_consent'
$env:PYXCYBSIM_S3_QT_PLATFORM = 'windows'
& $P -I -B tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_context_continuity.py tests/gui/test_workbench_llm_attachment_recovery.py --timeout 220 -- -p no:cacheprovider -k 'ux3_2s_r1 or test_native_continuity_controls_keyboard_summary_and_originals or test_native_settings_collapse_and_recovery_actions or test_combined_native_geometry_accessibility_and_details'
Remove-Item Env:PYXCYBSIM_S3_QT_PLATFORM
```

The unfiltered GUI run hit a pre-existing assertion on the exact character
counts in the oversize attachment notice. The same assertion failed on
`0756a434beb6423b21035ba2957d66aa77f7e619` with the Workbench and Core
imports verified in the baseline checkout. Both runs exited 1. The original
GUI log ends in `193426.log` and the isolated baseline log is
`pytest_sandbox_tests_gui_test_workbench_llm_r2.py_193729.log`. The focused
remediation leaves this separate attachment wording issue open.

| Final-source validation | Result | Log suffix |
| --- | --- | --- |
| Workbench workflows, attachment recovery, execution, UX1, continuity, budgeting and R2 | 260 passed, 1 skipped, 1 baseline test deselected | `194244.log` |
| Native Windows Qt, including Light and Dark wheel and consent checks | 16 passed | `194245.log` |
| Structured Outputs and capability regressions | 119 passed | `194326.log` |
| Document strategy, History recovery and Sources | 97 passed | `194329.log` |
| Changed-file Ruff against `0756a434` | No new diagnostics | `ux3_2s_r1_ruff_final_194241.log` |

The listed runs exited 0. Test logs and matching before/after QSettings
snapshots are under `notes/agent-runs/2026-11-09/`. The offscreen GUI run
skipped one native-only dock width test. The wheel cases emitted a Qt
deprecation warning for the test fixture's explicit active-window setup.
The focused Reasoning GUI run also passed seven tests before the review
correction, with the same tests exercised in the final Workbench run.

Independent review passed the final source
`499f04bf43dbd75ab5105d945d467d10c93d9795` from a separate detached worktree.
One correction cycle addressed stale status during authorized execution and
stale accessible names after task changes. The Workbench workflow file passed
all 35 tests in that cycle, including Audit navigation after a held mock
dispatch and Qt accessibility queries across task changes. Its log ends in
`194133.log`. Core and Workbench service files match the starting candidate
exactly. The original qualification remains associated with its recorded
commits and runtime receipts. R1 used only local fixtures and mocks and
leaves the revised manual smoke to the author.

### Revised Workbench author smoke

1. Select **Explain** and attach one small test context file. Leave the
   workflow source blank and use **Prepare / Review**. The Assistant should
   say to select a source file to explain, provide the selector and report
   that nothing was sent.
2. Use the offered action to select a different saved test `.py` file.
   Check the filename under Settings and its path in Conversation or the
   Settings tooltip. Prepare the request and inspect **Exact Preview**.
3. With **Provider JSON Schema** on a qualified route, check for
   `pyxcybsim_workflow_report_v1` in Settings and the prepared summary. The
   same name should appear in `output_format.schema_name` and, with OpenAI
   Responses, `text.format.name` in the exact body.
4. Choose another response format in Settings. Verify the previous Preview
   and its consent are cleared, then prepare again and check that the
   summary describes the new mode.
5. Scroll across closed **Compaction level** and **Remote compaction consent**
   with and without keyboard focus. The form should scroll with both values
   stable. Open the level menu to select an option, then change it with the
   keyboard and restore the original level.
6. Check that the previously accepted Reasoning options and Default behavior
   are available on the same qualified profile. End the smoke at Preview.

## Joint author acceptance and publication authorization

**UX3-2S — AUTHOR TECHNICALLY AND FUNCTIONALLY APPROVED.**

**UX3-2S-R1 — AUTHOR TECHNICALLY AND FUNCTIONALLY APPROVED.**

The author reported the final joint UX3-2S, UX3-2E and UX3-2S-R1 manual smoke
as PASS on `c4fda0701bfed76d8a6753317c76a5ba09807023`. The original
technical review passed `5ff64c6b88303dfbbe36e4c9a36bfb4322fa5cd6` after two
corrective cycles. R1 passed independent review after one corrective cycle at
`499f04bf43dbd75ab5105d945d467d10c93d9795`. The latter tree and the approved
smoke candidate differ only in this report and the roadmap.

The accepted contract covers provider-native JSON object and versioned JSON
Schema, explicit lower-assurance prompt-only JSON and ordinary Question text.
Every configured route must qualify for the requested native format.
Review/Audit retains the full format identity bound to Preview, authorization
and dispatch. Native requests are never silently downgraded. Invalid,
incomplete and contradictory responses retain their distinct diagnostics.
Workflow parsing and static validation remain active. Scientific correctness
requires its own evidence.

R1 acceptance covers the explicit existing-source selector, visible target,
and actionable local feedback for a missing Explain target. Auxiliary context
stays separate. Create retains its new-destination semantics. Source authority
and ownership are preserved, and selection neither executes source nor sends
a request. Settings and the prepared summary disclose the format and applicable
schema, and a format change expires the prior Preview and authorization.
The shared `safe_wheel.py` control guards preserve form scrolling and deliberate
keyboard and popup selection. Compaction level and remote compaction consent
are protected from unintended changes, including permission and grant changes.

Pinned Ollama 0.40.7 and the recorded `phi4` digest retain their real
loopback qualification for the two native formats. Explicit prompt-only JSON
remains available on compatible unqualified routes. The official OpenAI
Responses route retains its exact model, endpoint, adapter, runtime identity
and SDK scope. Full workflow-schema evidence on that route is offline. The
historical direct probes retain their separate, narrower scope. The R1
regression scopes above passed 260, 16, 119 and 97 cases respectively.
Scopes can overlap. The oversized-attachment assertion reproduced on the
earlier candidate, the offscreen docking skip, the test-only Qt warning and
the separate Profile Manager scope remain recorded. No new provider requests
were made for R1 or acceptance.

The author authorizes one atomic, non-forced publication of the documentation
successor to `main` and `codex/l6-ux3-2s-2e-accepted`. The joint roadmap
record also confirms the registered C3 design policy and the separate UX3-WEB
gate. [Joint decision](../pyxcybsim_llm_v1_roadmap.md#3756-joint-ux3-2s-ux3-2e-and-ux3-2s-r1-author-acceptance-2026-11-09)
