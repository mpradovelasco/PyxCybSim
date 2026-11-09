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
