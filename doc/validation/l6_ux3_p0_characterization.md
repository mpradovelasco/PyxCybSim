# L6-UX3 P0 characterization and implementation plan

2026-11-08. **S0 PASS. UX3-P0 characterized offline. UX3 implementation requires a separate author decision.**

## Scope and source authority

This is validation and environment work followed by planning and documentation.
The primary planning layer is shared Assistant preparation, provider integration
and authorization under `core/llm/`. Native IPython and Workbench are consumers.
Developer tooling and dependency selection are separate layers. The repository
has no matching LLM `flow-*` prompt. The planning workflow is
[action-plan-roadmap](../../.github/prompts/action-plan-roadmap.prompt.md),
under [AGENTS.md](../../AGENTS.md), [Copilot instructions](../../.github/copilot-instructions.md),
the [operational guide](../guia_operativa_agentes_pyxcybsim.md) and
[documentation lifecycle](../documentation_lifecycle.md).

The pinned source is GitHub `main` at `d9fa7e176a3b286e4278c106de9e7efd233b5bc8`.
The [roadmap](../pyxcybsim_llm_v1_roadmap.md) and
[UX2 reconciliation](l6_ux2_global_acceptance_reconciliation.md) govern §35.6,
§37.44, the UX3 phase and the registered UX3-WEB design. L6-UX2 is globally
author approved, technically accepted and published with its recorded limitations.
P0 changes only this report and the additive roadmap entry. The disposable probe
scripts, raw logs and kernel state are derived evidence.

## S0 synchronization receipt

| Ref | Before | After |
|---|---|---|
| Primary local `main` | `2ab6da2607b992dda6b512722f0511fe79b28fda` | `d9fa7e176a3b286e4278c106de9e7efd233b5bc8` |
| GitHub `main`, `origin/main` and the published `codex/l6-ux2-global-accepted` | `d9fa7e176a3b286e4278c106de9e7efd233b5bc8` | `d9fa7e176a3b286e4278c106de9e7efd233b5bc8` |
| Retained F6 worktree | `65ad10ed28d42bde23de551eebdb4a55c64e4ccb` | `65ad10ed28d42bde23de551eebdb4a55c64e4ccb` |

The first S0 comparison stopped on the unequal full-file hashes. The author's
subsequent authorization accepted the exact additive suffix and authorized
archival of the distinct original before moving the primary ref. The archive
is a newly created sibling of the primary checkout outside Git worktrees and
the cleanup inventory. Its `archival-manifest.json` records the original and
preserved paths, hashes, lengths and prefix relationship.

| File | Bytes | SHA-256 |
|---|---:|---|
| `../PyxCybSim-PreservedEvidence-UX2-f15bc68735d5-20261108/doc/validation/l6_ux2_global_acceptance_reconciliation.md` | 45,837 | `f15bc68735d5780d74c10f54d08b0bda35f9be6afbd5cf2161361258c8d9ebd7` |
| Independently reopened copy at `verified-copy/doc/validation/l6_ux2_global_acceptance_reconciliation.md` within that archive | 45,837 | `f15bc68735d5780d74c10f54d08b0bda35f9be6afbd5cf2161361258c8d9ebd7` |
| `doc/validation/l6_ux2_global_acceptance_reconciliation.md` on synchronized `main` and the fetched blob | 49,730 | `3f7c35ec82432670ef2d1967a4883f50bde3f028354db76a9ce043b1659414ec` |

The move followed independent copy and manifest verification. The tracked
report's first 45,837 bytes match both archive files exactly. Lines 386–447
are a 3,893-byte addition. `git fetch origin`, live `git ls-remote`, the
ancestry check, `git merge --ff-only origin/main` and `git fsck --full --no-dangling`
all exited 0. Before the move the report was the sole untracked file and both
tracked comparisons were clean. The primary was clean after the merge. The
other branch refs and registered F6 checkout were preserved.

The desktop activity read found only the current task active. The ignored
inventory matched across the merge at 46 entries. The four inaccessible
fixtures retained access status and metadata, and the 22 prior cleanup archive
entries retained their names, sizes and timestamps. Both native HKCU QSettings
views matched by snapshot hash
`f05fdeaf40e3fa5e5a40b64fea5923607b13526bf36e2db732eb12375630b0be`.
The workspace project config hash matched. Git updated the two published
documents. Preservation evidence for external user projects is the scope of the
operations, not a survey of arbitrary project paths.

The isolated `om_env` interpreter
`C:\DesarrolloyDatos\Areas\Working\Python\om_env\python.exe` retained its editable
`core` origin at `notes/ux2-m-f6-review-cycle1/core/__init__.py`, with
`direct_url.json` SHA-256
`1cba5dc7866dda935716f6e0cb4561836711c22439771377e921a41890e14f75`.
The new planning worktree is `notes/worktrees/ux3-p0-characterization` on
`codex/l6-ux3-p0-characterization`, created after the S0 checks.

## A. Real IPython and Jupyter parsing

### Method and exact invocation

The authoritative adapter is [core/llm/ipython.py](../../core/llm/ipython.py).
`%load_ext core.llm.ipython` invokes `load_ipython_extension` and
`register_magics`, which registers `pyxllm` as `line_cell` with `no_var_expand`.
The probe injected a real `NativeAssistant` and `AssistanceService` with a
private `StateStore`, one synthetic loopback route and a provider factory that
raises if constructed. Both shells loaded the extension via `%load_ext`.
The second process used a private `ux3-p0-offline` kernelspec and an allowlisted
environment. Kernel messaging used loopback.

- Python 3.12.13 (conda-forge), IPython 9.17.1, ipykernel 7.3.0 and
  jupyter-client 8.10.0. The process classes were
  `IPython.core.interactiveshell.InteractiveShell` and
  `ipykernel.zmqshell.ZMQInteractiveShell`.
- Both processes asserted that `core/__init__.py` and `core/llm/ipython.py`
  resolved from the pinned planning worktree. The IPython transformer was
  `om_env/Lib/site-packages/IPython/core/inputtransformer2.py`. The kernel
  argv was the explicit interpreter followed by
  `-m ipykernel_launcher -f {connection_file} --IPKernelApp.ip=127.0.0.1 --HistoryManager.enabled=False`.
- The first harness used `InteractiveShell.run_cell(source, store_history=False)`.
  The second submitted the same literal source with `jupyter_client` and checked
  the matching `execute_reply`, IOPub completion and preparation state.
  The source transformer emitted `get_ipython().run_cell_magic('pyxllm', header, body)`
  and the registered callback then parsed the header via `shlex` and `argparse`.
  The existing [focal test](../../tests/test_llm_ipython.py) calls
  `run_cell_magic` directly and remains useful for callback and lifecycle tests.

The executed cell used quoted profile, persona, system and context options.

```ipython
%%pyxllm prepare --profile fixture --persona scientific_assistant --system "Be concise $private" --context "selected {private}"
raise RuntimeError('literal only')
!echo MUST_NOT_RUN
$private {private}
```

### Observed results in both paths

| Input | Observed result and first responsible layer |
|---|---|
| `%pyxllm prepare --profile fixture Explain $private {private}` | Prepared the exact line question. No interpolation. |
| `%%pyxllm` with a body, `%%pyxllm prepare` with a body, and the quoted cell above | Prepared literal body, including the last newline, with the exact selected options. Neither Python nor shell text ran. |
| `%%pyxllm --profile fixture` with a body | `AssistanceError: cell_magic_only_prepares` at `core/llm/ipython.py:249`. IPython delivered the correct header. Current documented options use explicit `prepare`. |
| `%%pyxllm prepare<TAB>--profile fixture` with a body | Same exception at line 249. The transformed header retains the tab. `line.strip().partition(" ")` splits only on literal space and misidentifies the command. In the ordered probe the earlier preview hash survived this rejection. |
| `%%pyxllm prepare --unknown flag` or unterminated `--system` quotation | `AssistanceError: invalid_magic_arguments`. Recognized `prepare` resets the old preview before argument parsing. |
| `%%pyxllm prepare extra` with a body | `AssistanceError: cell_question_must_be_cell_body`. |
| `%%pyxllm` with a body before registration, or `%%pyxllm` alone after registration | IPython `UsageError` for missing cell magic or empty cell body, respectively. These failures precede the PyxCybSim callback. |
| `%%pyxllm send` with a body or `%pyxllm send wrong-hash` | `cell_magic_only_prepares` or `native_stale_preparation`, respectively. Zero dispatch. |

There were zero provider constructions or dispatches. Neither shell loaded a
Jupyter AI module. The exact historical cell, traceback and kernel identity
remain unavailable in the acceptance evidence. The historical cause is
**NOT VERIFIED**. The documented grammar works at this SHA and runtime.
The tab failure is a verified native-adapter header parsing defect. Options-only
is a separate grammar decision. A retained prior preview still requires its
exact hash and the ordinary Send authorization.

Workbench does not use the IPython magic parser. Its
[adapter](../../gui/pyxcybsim_workbench/services/llm_assist_service.py) and
`NativeAssistant` share [AssistanceService](../../core/llm/assistance.py) and
[WorkflowService](../../core/llm/workflows.py). The tested failures occur
before provider request construction or scientific handling. Static inspection
of `experiments/tests/Using_llms.ipynb` confirmed the current native examples.
The notebook was inspected without executing it.

## B. Provider, model and runtime inventory

**SUPPORTED** means affirmative evidence at the specified layer. **UNSUPPORTED**
means that layer excludes the capability. **UNKNOWN** means the identity or
capability is insufficiently specified. **NOT VERIFIED** means the required
real-route observation has not been made. Public documentation and installed
SDK fields are different evidence from PyxCybSim adapter behavior. No provider
API or runtime probe was issued in P0.

All four PyxCybSim adapters currently have **UNSUPPORTED** provider-enforced JSON
mode/schema, tool calling and Internet search. The workflow path supplies
`RESPONSE_CONTRACT` as prompt text and validates returned text locally. Its
bounded parser rejects fences, duplicate keys, nonfinite values, wrong fields
or types and invalid candidate shapes. It flags and filters unsupplied citation
handles and keeps static candidate checks separate. A conforming JSON object
establishes report shape. Scientific correctness requires the independent
scientific layer.

| Provider and model identity | Exact route and credential | JSON or schema at the upstream layer | Reasoning Effort or upstream control | Tools and Internet search at the upstream layer | Qualification |
|---|---|---|---|---|---|
| OpenAI `gpt-6-luna`, the exact model in the repository effort rule and historical `smoke-openai` | `OpenAIProvider`, official OpenAI Responses at `https://api.openai.com/v1/responses`, installed OpenAI `2.44.0` and httpx `0.28.1`. Product credential reference required. Legacy `OPENAI_API_KEY`. | **SUPPORTED** in model documentation, unbound in PyxCybSim. | **SUPPORTED** for this exact Responses route by repository evidence and offline SDK serialization. Omitted versus explicit `none` is distinct. Exact values `none`, `low`, `medium` default, `high`, `xhigh`, `max`. Different models, endpoints and revisions need evidence. | Function calling and Responses web search **SUPPORTED** in model documentation. Neither is enabled in this adapter. | Real account, resolved model, access and composed features **NOT VERIFIED**. [Model](https://developers.openai.com/api/docs/models/gpt-6-luna) · [Structured outputs](https://developers.openai.com/api/docs/guides/structured-outputs) |
| Groq `openai/gpt-oss-120b`, documented comparison candidate, selected profile **UNKNOWN** | `GroqProvider`, `https://api.groq.com/openai/v1/chat/completions`, Groq `1.5.0`. Product credential reference required. Legacy `GROQ_API_KEY`. | JSON object mode and schema **SUPPORTED** for this model in vendor docs, including strict schema. | Vendor reasoning controls **SUPPORTED** for the documented model. Explicit PyxCybSim effort **UNSUPPORTED**. | Tool use and Browser Search **SUPPORTED** for this model in docs. Browser Search with structured outputs is **UNSUPPORTED** per the vendor. Hosted search involves Exa. | Exact route, access and output **NOT VERIFIED**. [Model](https://console.groq.com/docs/model/openai/gpt-oss-120b) · [Schema](https://console.groq.com/docs/structured-outputs) · [Reasoning](https://console.groq.com/docs/reasoning) · [Search](https://console.groq.com/docs/tool-use/built-in-tools/browser-search) |
| Gemini `gemini-3.5-flash`, documented comparison candidate, selected profile **UNKNOWN** | `GeminiProvider`, Google GenAI `2.10.0`, Developer API v1beta `generateContent` at `https://generativelanguage.googleapis.com`, `vertexai=False`. Product credential reference required. Legacy `GEMINI_API_KEY`. | Vendor SDK documentation demonstrates JSON MIME type and schema for this model via `generate_content`. **SUPPORTED** at that documented layer. | Installed SDK has Gemini thinking config and level types. PyxCybSim Reasoning Effort **UNSUPPORTED**. The exact thinking mapping is **NOT VERIFIED**. | Function declarations **SUPPORTED** in the SDK's `generate_content` examples. Google Search example for the model uses **Interactions**. Search on the exact current `generateContent` route is **UNKNOWN** here. Current adapter explicitly disables automatic function calling. | Exact route and runtime result **NOT VERIFIED**. Some Google reference pages were inaccessible. The cited SDK release documents the separately named API examples. [Google GenAI v2.10.0](https://github.com/googleapis/python-genai/tree/v2.10.0) |
| Ollama `phi4`, historically configured in `smoke-ollama` | `LocalHTTPProvider` and httpx `0.28.1`. Historical `http://127.0.0.1:11434/v1/chat/completions` with Ollama identity and `/api/tags` listing. Local bearer optional, trust explicit. Model tag, digest and active server version **UNKNOWN**. | Current local Ollama documents structured outputs and compatibility `response_format`. Support for the exact historical route/version and tag is **UNKNOWN**. | Adapter **UNSUPPORTED**. No documented effort mapping for this tuple was established. | Exact model tool support **UNKNOWN**. Internet search **UNKNOWN** at the server/model layer. | Historical rejection cause and current runtime behavior **NOT VERIFIED**. [Model](https://ollama.com/library/phi4) · [Ollama schema](https://docs.ollama.com/capabilities/structured-outputs) · [Compatibility](https://docs.ollama.com/api/openai-compatibility) |
| Ollama `phi4-mini`, reported possible session selection, not the stored `phi4` | Same adapter family. Exact profile, endpoint, variant, quantization, digest and server version **UNKNOWN**. | Current Ollama schema mechanism is documented. Strict workflow conformance for this model and actual transport is **NOT VERIFIED**. | Adapter **UNSUPPORTED**. No verified model/runtime mapping. | Public `phi4-mini` advertises function calling and requires Ollama 0.5.13 or later. **SUPPORTED** for the documented tag, runtime behavior **NOT VERIFIED**. Internet search **UNKNOWN**. | Historical malformed/truncated output and transport rejection remain distinct cases. [Ollama model](https://ollama.com/library/phi4-mini) · [Microsoft model card](https://huggingface.co/microsoft/Phi-4-mini-instruct) |
| Other local OpenAI-compatible runtime, explicit model | `LocalHTTPProvider`, httpx, configured sanitized origin and chat, Responses or completions flavor. Loopback HTTP or permitted HTTPS. Bearer optional. | **UNKNOWN** upstream. Compatibility URL shape is insufficient. | Adapter **UNSUPPORTED**. | **UNKNOWN** upstream. No generic transport inference. | Runtime name, version, endpoint and model revision require exact qualification. |

The inventory is scoped to declared adapter interfaces and public examples.
`ollama.exe` is discoverable on PATH with no usable version metadata. Its
running server, models and weights were not queried. For `phi4` and `phi4-mini`,
neither a model rejection nor a JSON error proves the other. Historical
[UX2-S1 evidence](ux2_s1_integrated_smoke_remediation.md#s1-a--models-conversations-and-source-evidence)
distinguishes the stored `phi4` from the possible session `phi4-mini` and lacks
the original sanitized route trace.

Source inventory includes [provider base](../../core/llm/providers/base.py),
[adapters](../../core/llm/providers/), [profiles](../../core/llm/profiles.py),
[contracts](../../core/llm/contracts.py), [credentials](../../core/llm/credentials.py),
[client](../../core/llm/client.py), [messages](../../core/llm/messages.py),
[workflow validation](../../core/llm/workflows.py) and their focal tests.
`ProviderCapabilities` covers generation, embeddings, streaming, listing and
usage. Listing is a bounded, authorized primary-route operation that yields
identifiers. It supplies no model capability attestation. `effective_capabilities`
assesses effort by concrete endpoint and flavor, current SDK serialization and
model identity, with a review date of 2026-11-17 for the Luna rule. A profile
can restrict support. It cannot promote missing evidence. The offline test
proved the `reasoning.effort` wire field with an actual SDK over `MockTransport`,
including omission and rejection across unsupported fallbacks. The C2-A2 native
message route separately guards the final serialized body.

### Separate real-provider qualification plan

1. Obtain a separate author decision specifying the exact routes, public or
   synthetic input text, accounts, approved operations and request, time and
   spend ceilings. Use existing credential references during authorized
   dispatch. Start with explicit cache, retry and fallback policies and a
   bounded fixture. Record the source SHA, adapter and SDK versions, actual
   endpoint/flavor, requested and returned model ID, model revision or digest
   where available, and locality. Qualify alternatives as independent routes.
2. For Ollama, request separate authorization for local runtime version and
   installed tags, digest and configuration inspection. Use existing models.
   Compare `phi4` and `phi4-mini` on the precise configured compatibility route.
   An optional provider-native comparison is a separate authorized route and
   cannot silently substitute for the product transport. Separate DNS or
   transport, access, unsupported path, rejected model, response shape,
   truncation, refusal and valid completion.
3. On approved generation routes, run the same small known-answer synthetic
   prompt in plain text and prompt-only JSON. Test provider JSON mode and
   schema only where the exact route implements and documents them. Compare
   valid JSON, schema match, `interpret_workflow` disposition and candidate
   hash-specific static validation. Record safe finish status, token allowances,
   visible output, usage and incomplete/refusal diagnostics. Never auto-repair
   malformed text or treat a prompted JSON success as constrained output.
4. For the supported effort route, compare omission and explicit `none` and
   a separately approved bounded reasoning level. Confirm exact outbound field,
   allowed sampling, reason/output usage and insufficient-budget handling.
   Test unsupported levels, absent credentials and route substitution offline.
   New exact-route evidence is required before enabling a provider capability.
5. Qualify tool and Internet behavior separately from generation. Prove
   explicit query and destination control, exact consent/egress identity,
   citations, failure and cancellation in fixtures first. Submit only approved
   public query text on eligible real routes and use zero automatic fallbacks.

## C. Historical Jupyter AI compatibility

**REPLACEABLE BY EXISTING CAPABILITIES** for the mandatory native product
interface. An optional thin adapter is **DEFERRED** as in roadmap §8. A
separate use case, supported API and dependency decision are prerequisites.

- The saved notebook at `2677eef` loaded `jupyter_ai_magic_commands` and
  demonstrated `%ai`/`%%ai` alongside local magics. The current notebook and
  `core/llm/ipython.py` use `NativeAssistant` and `%pyxllm`/`%%pyxllm` for the
  shared service. The v2 `jupyter-ai-magics` package is absent. Upstream uses a
  different optional v3 magic package, with its own provider routing and prompt
  interpolation behavior. Neither extension is needed for the native entry
  point. [Current magic contract](https://jupyter-ai.readthedocs.io/en/latest/users/magic_commands/index.html) · [Upstream package](https://github.com/jupyter-ai-contrib/jupyter-ai-magic-commands)
- `pyproject.toml` keeps `jupyter-ai==3.0.0b9` in legacy `llm` and `all` extras.
  `om_env.yml` and `om_ml.yml` declare `jupyter-ai[all]==3.0.0b9`, and
  `requirements.txt` records an older resolved stack. Installed beta metadata
  declares `test`, with no `all` extra. Installed `jupyter-ai-magic-commands`
  `0.0.2` has its own `all` extra. These are different declarations. The native
  extras and `om_run.yml` are separate from the beta distribution choice.
- The environment has JupyterLab `4.6.4`, Jupyter Server `2.21.1`,
  jupyter-core `5.9.1`, and the IPython/kernel versions in section A. Installed
  beta base requirements inspected match their declared version ranges.
  `jupyter-ai-jupyternaut` `0.0.9`, `jupyter-ai-router` `0.0.2`,
  `jupyter-ai-persona-manager` `0.0.5`, `jupyter-ai-litellm` `0.0.1`,
  `jupyterlab-chat` `0.19.0a3` and LiteLLM `1.81.9` illustrate the version and
  trust surface. The upstream docs advertise 3.2.0 and describe minor release
  API compatibility risks. Declared dependency compatibility and the native
  kernel receipt leave beta server, frontend, persona and provider behavior
  **NOT VERIFIED**. [Version policy](https://jupyter-ai.readthedocs.io/en/latest/users/versioning.html) · [3.2.0 release](https://jupyter-ai.readthedocs.io/en/latest/releases/v3.2.0.html)
- The installed beta and inspected Jupyter AI components report BSD 3-Clause.
  The LiteLLM distribution reports MIT, and the installed cloud SDKs report
  Apache-2.0. These are package metadata facts. Any optional adoption needs a
  pinned minimal package set and a separate review of transitive notices,
  binaries, vulnerabilities, cloud routing and exact D1/D2 selection in the
  appropriate distribution phase. P0 keeps dependency declarations as-is.

## D. UX3-WEB shared architecture

Extend the [registered UX3-WEB design](../pyxcybsim_llm_v1_roadmap.md#ux3-web--permission-controlled-internet-research)
through the same shared preparation and authorization boundary used by
Workbench and the native interface. The existing `authorization_policy`
allows `SEND`, `LIST_MODELS`, `BUILD_INDEX` and `QUERY_EMBEDDING` only.
`Action.INVOKE_TOOL` is forbidden. Existing UX2-E
`ExecutionAuthorization`, `preview_hash`, `context_hash`, `config_hash`, route
manifest and epoch checks protect exact payload identity.
`compaction_consent.ConsentOwner` demonstrates purpose-bound RAM grants and
revalidation on dispatch, with separate policy revisions for USER and PROJECT.
Extend this lifecycle under one shared authority. Strict compaction, loss
acceptance, ordinary Send and research each retain their purpose boundaries.
[UX2-E evidence](assistant_ux2_e_consent_context.md) · [Contracts](../../core/llm/contracts.py) ·
[Consent owner](../../core/llm/compaction_consent.py)

### Proposed interfaces and flow

| Boundary | Proposed contract |
|---|---|
| Intent and availability | Immutable `ResearchProposal` for **search** or **retrieve** carries exact query or normalized URL, a chosen destination and optional explicitly selected disclosure handles. `ResearchCapability` is per operation and exact service/adapter/SDK/model/endpoint tuple, with evidence, review horizon and a visible unavailable reason. The request begins locally. |
| Preparation and Preview | `prepare_research` freezes the exact outbound bytes or canonical URL, destination and permitted redirect policy, provenance of query text, approval state of each project fragment, data scope, limits, route and policy epochs. Show the query, who receives it, optional selected disclosure and bounds before dispatch. Any change invalidates the preview. |
| Authorization | `authorize_research` issues a purpose-specific, single-operation authorization using the existing shared policy and identity checks. Default off. A visibly enabled, revocable RAM session grant can preauthorize explicitly submitted public terms within operation, destination, owner/conversation/project, expiry and quota bounds. It never carries across reopen or owner changes. Project-derived query fragments or excerpts require independent, exact disclosure approval for that recipient, even with a session grant. |
| Execution | `execute_research` atomically claims an authorized operation and rechecks preview bytes, capability, destination, policy revisions and active owner immediately before egress. A narrow transport accepts only prepared operations and cannot widen the allowed query, host, context or capability. It shares cancellation/deadline semantics with `LLMClient`. Check owner, epoch and cancellation again before handing back results. |
| Result and provenance | `ResearchReceipt` and bounded `ExternalCitation` records include route, timestamp, query/payload hash, normalized and final URL, page/title, DOI/PMID when verified, status, excerpt origin and digest. Distinguish a search result or provider citation from a fetched document. Publish inert results to the originating conversation only. Make citations readable and user-opened, with attribution and evidence uncertainty. |
| Follow-on generation | User selects relevant returned excerpts into a new Assistant Preview. The usual UX2-E authorization independently governs any provider disclosure. Use the existing source/receipt and History policies, with default ephemeral research content. A research grant cannot authorize unrelated Send, History, compaction, Scientific Memory changes or scientific execution. |

Provider-native search is eligible only if the exact submitted query,
destinations, disclosures and action budget can be enforced before the call.
OpenAI's documented Responses tool may search based on the prompt and usually
reports queries in output after the call. Its domain, cache and token controls
do not establish query equality. That integration is ineligible under this
permission contract without a stronger supported mechanism. Apply the same
test to Gemini grounding and Groq Browser Search. SDK tools are never enabled
solely because the API advertises them. [OpenAI search behavior](https://developers.openai.com/api/docs/guides/tools-web-search) ·
[Google GenAI examples](https://github.com/googleapis/python-genai/tree/v2.10.0) ·
[Groq Browser Search](https://console.groq.com/docs/tool-use/built-in-tools/browser-search)

A separately configured service can receive exactly the user-approved public
query or perform one approved bounded retrieval. A bibliographic API such as
Europe PMC is a candidate for reference discovery. General web search service
selection, data handling and terms require a separate decision. Neither route
is an automatic fallback. Changing destination or revealing further data
requires a fresh preview and appropriate approval. Conversation can continue
with research disabled or unavailable. [Europe PMC REST documentation](https://dev.europepmc.org/RestfulWebService)

### Safety and failure criteria

- Search starts from explicit user text or a draft that the user reviews.
  Query preparation excludes ambient turns, project contents, project paths,
  environment values, hidden metadata and credentials. A scope change or
  revocation invalidates queued work, cancels in-flight work and suppresses
  late results. Record any already-started transmission as such. Closing the
  owning session revokes its grant.
- Bind HTTPS origin, allowed public destinations and content types. Disable
  ambient proxies and cookies, auth propagation and automatic redirects.
  Check host/port, address ranges, DNS rebinding, redirect destination and
  credentials in URLs. Reject local/private/link-local targets, non-web schemes
  and unapproved destinations before connecting. Recheck a permitted redirect
  at every hop. Cap requests, redirects, elapsed time, streamed/decompressed
  bytes, excerpt sizes and rate. Use separate endpoint credentials if approved.
- Treat fetched HTML/text, titles, citations and tool-call-looking content as
  untrusted. Parse bounded inert data, retain provenance and never expose
  model-controlled filesystem, code, browser or generic network execution.
  Show timeout, cancellation, rejected destination, rate limit, unsupported
  capability and partial/failure states explicitly. Retry requires a current
  authorization for the exact operation. A backend cannot substitute another
  provider or destination on failure.
- Focal fixtures cover disabled mode, once/session grants, revocation races,
  stale bytes, context disclosure, cross-session access, redirect and DNS
  attacks, malicious documents, malformed citations, retention boundaries,
  no egress on failed policy, bounded recovery and traceable legitimate sources.

## E. Scientific contracts

`.modelspec` declarations remain authoritative for parsing, IR, validation,
lowering, code generation and realized models. `.experimentspec` declarations
retain separate parsing, validation/model binding, lowering, execution,
datasets and metrics. Preserve units and dimensions, time and solver behavior,
ZOH/state jumps, observables, datasets/exports and metric definitions.
Generated modules, lowered plans, notebooks, model and result files remain
under their existing owners. Scientific Memory uses its existing selected
evidence and provenance boundaries. Retrieval and LLM interpretation do not
establish deterministic scientific validation or produce scientific results.
Candidate review does not grant an apply, edit or execution action.

**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**
L7 retains the independent MathJax/MiniRacer/V8/Qt distribution, security,
licensing, notices, installed-equivalence and author gates. Future agentic
A/B/E, general scientific tool execution and Book Phase 10 are separate.

## Implementation increments and approval gates

Keep the provisional order. UX3-1 establishes the native parsing contract
before broader client work. UX3-2 supplies exact route evidence for UX3-3.
UX3-4 depends on the remaining native product gap after the earlier work.
All edits below are proposed future changes. Review each pinned local
increment and its command receipts before the next one. Publication of any
reviewed increment requires its own authorization.

| Increment | Objective, likely editable files and interfaces | Tests and acceptance | Dependencies, risk and authorization |
|---|---|---|---|
| **UX3-1 Native parser** | Narrow `core/llm/ipython.py`, `tests/test_llm_ipython.py` and native usage guidance if necessary. Normalize the confirmed whitespace boundary if approved, distinguish intentional cell grammar from malformed headers, and preserve exact body and explicit Send. Read P0, AssistanceService and the saved notebook as context. | Repeat Jupyter preflight and this real-parser matrix. Run the focused IPython test wrapper. Confirm unchanged authorization/hash checks, zero-dispatch parsing, stale-preview behavior, no expansion and successful documented forms. Record disposition of the unavailable original cell. | Author decides the tab/diagnostic and options-only grammar scope. No provider runtime or dependencies required. Review at the exact source SHA before local phase acceptance. |
| **UX3-2 Provider/model capability** | Extend only `core/llm/providers/{base,selected adapter}.py`, `contracts.py`, `profiles.py`, `client.py`, `messages.py` and `workflows.py` where needed to freeze an exact schema/effort choice in existing Preview/transport. A route that lacks support keeps explicit prompt-only behavior or fails closed per approved policy. Read existing C2-A2 and profile contracts. | Run `tests/test_llm_capabilities.py`, `test_llm_providers.py`, `test_llm_discovery.py`, `test_llm_message_transport.py` and `test_llm_workflows.py` through the sandbox wrapper. Check omission, endpoint identity, expiry, fallback, output shape, malformed/incomplete/refusal and scientific-static separation. Review separate real-route receipts. | UX3-1 baseline. Separate authorization for real APIs, credential resolution and explicit ceilings. Stable diagnostics without leaking vendor response details. Require exact accepted provider route evidence for any newly enabled feature. |
| **UX3-3 UX3-WEB** | Add the smallest shared research preparation/transport module and purpose-bound operation contracts in `core/llm/`, extend the existing consent and client checkpoints, and project them in the Workbench service/Assistant. Native client may expose the same proposal/preview if approved. Read Sources, continuity, Scientific Memory and UX2-E. | Focal future `tests/test_llm_web_research.py` plus `tests/test_llm_supervised_compaction.py`, `tests/test_llm_source_context.py` and Workbench consent tests via canonical wrapper. Require all safety criteria in section D and separately approved public-query qualification for an eligible backend. | UX3-2 exact route evidence. Author selects service, data terms, limits and session UX. Review destination control and receipt scope before native author smoke or publication. |
| **UX3-4 Jupyter AI decision** | Record deferral if native covers the need. If a concrete product gap is approved, isolate a versioned thin adapter and optional dependency declarations from Workbench/base. Preserve shared permissions and no hidden namespace or provider egress. Read historical notebook and upstream APIs. | Repeat native qualification without the optional stack. For an approved adapter, use a disposable environment with a pinned server/kernel/frontend test and fake backend. Review package metadata, data flow, licenses and migration separately. | UX3-1 and approved UX3-3 native scope establish the gap. Optional package install, dependency and distribution decisions need explicit authorization. |
| **UX3-5 Integrated qualification** | Close the UX3 acceptance report with exact source, import, kernel, UI, provider and permission evidence. Use the existing Assistant Help and focused integration surface for verified changes. | Combine the focal wrappers, real parser, native Workbench permission smoke, authorized real-provider and research evidence, negative paths and unchanged scientific/user artifacts. Independent review and explicit author acceptance precede any separately authorized publication. | Prior increments accepted. Separate permissions for external services. Preserve L7 installed Help, D1/D2, MathJax/V8 and all existing release gates. |

Use the `C` prefix defined below for future focal validation. New test paths
are conditional on the approved implementation. Update the disposable parser
probe's expected SHA and approved case outcomes before using it at a successor.

| Increment | Focused commands and evidence |
|---|---|
| UX3-1 | `C tools/agent/preflight_runtime.py jupyter` and `C tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_ipython.py`, followed by the actual-parser probe. |
| UX3-2 | `C tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_capabilities.py tests/test_llm_providers.py tests/test_llm_discovery.py tests/test_llm_message_transport.py tests/test_llm_workflows.py`. Real-route preflight and validation command are selected only after route and operation approval, because `preflight_runtime.py llm` can contact a provider. |
| UX3-3 | `C tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_web_research.py tests/test_llm_supervised_compaction.py tests/test_llm_source_context.py tests/gui/test_workbench_context_continuity.py` and the separate approved search receipt. |
| UX3-4 | Repeat UX3-1 in the selected native-only runtime. If an adapter is approved, run the canonical Jupyter preflight and the adapter's focal saved fixture in the approved disposable prefix. |
| UX3-5 | Repeat accepted phase commands at the integration SHA and `C tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_execution.py tests/gui/test_workbench_context_continuity.py tests/gui/test_workbench_web_research.py` for the approved integrated UI scope. Keep technical, real-route and author evidence separate. |

## Operational follow-up

**OPS-UX3-SMOKE-01**, proposed owner **`tools/agent` maintainer**. Add a
read-only selection and import-origin command before considering a new
environment. P0 used a child-process `PYTHONPATH` set to the exact checkout,
with `PYTHONNOUSERSITE=1`, `PYTHONDONTWRITEBYTECODE=1`, private test state and
an isolated kernelspec. The shared editable distribution still refers to F6.
This is source-smoke evidence with existing installed dependencies.

1. Accept one absolute registered worktree and expected SHA. Verify root,
   checked-out HEAD and allowed worktree status. Pin interpreter, Conda prefix,
   SDK/wrapper versions and a dependency manifest. Display package
   `direct_url.json` separately from the actual selected import origins.
2. Set the checkout only for the bounded child, with explicit CWD, environment
   allowlist and private settings/cache/kernel roots. Verify resolved paths
   for `core`, its target submodule and the applicable GUI/service in the
   runner and every kernel. Fail closed on mixed source, unexpected site paths,
   user startup or stale package data. Use canonical preflight and test wrappers.
3. Child exit restores the prior selection by process lifetime. Compare the
   isolated parent editable binding and QSettings snapshots before/after.
   Keep only intended logs and allowlisted evidence. Regression cases should
   cover two concurrent smoke worktrees, wrong SHA, stale import, cancellation
   and stale kernel, with stable dependency provenance.
4. For installed/resource equivalence, use a separately approved disposable
   Conda prefix with the canonical editable or package installation and locked
   local dependencies. The selected target can change in that prefix without
   touching the shared environment. P0 did not create a prefix or change
   the environment manager.

## Commands and evidence

The prefixes below ran from the specified repository root through managed
Windows execution. `C` denotes `conda run --no-capture-output -n om_env python`.
The P0 worktree runs used a child-scoped `PYTHONPATH` equal to that worktree,
`PYTHONNOUSERSITE=1` and `PYTHONDONTWRITEBYTECODE=1`. The parser and inventory
also used `PYTHONIOENCODING=utf-8`. Logs and disposable scripts are retained
as operational evidence under `notes/agent-runs/2026-11-08/` in the indicated
checkout. The canonical Jupyter preflight verified the import origin without
skipping the check.

| Checkout | Command after expansion of `C` | Exit and log basename |
|---|---|---|
| Primary | `C tools/agent/run_monitored.py --label ux3_s0_report_compare --hard-timeout 60 -- python -B notes/agent-runs/2026-11-08/ux3_s0_report_compare.py` | 1 as designed for the mismatch. `ux3_s0_report_compare_002013.log` |
| Primary | `C tools/agent/run_monitored.py --label ux3_s0_resume_fetch --hard-timeout 90 -- git fetch origin` | 0. `ux3_s0_resume_fetch_095137.log` |
| Primary | `C tools/agent/run_monitored.py --label ux3_s0_authorized_sync --hard-timeout 150 -- python -I -B notes/agent-runs/2026-11-08/ux3_s0_authorized_sync.py` | 0. `ux3_s0_authorized_sync_095333.log` records each nested Git command and exit, archive verification and matched snapshots. |
| Primary | `C tools/agent/run_monitored.py --label ux3_p0_worktree_add --hard-timeout 120 -- git worktree add -b codex/l6-ux3-p0-characterization notes/worktrees/ux3-p0-characterization d9fa7e176a3b286e4278c106de9e7efd233b5bc8` | 0. `ux3_p0_worktree_add_095417.log` |
| P0 | `C tools/agent/run_monitored.py --label ux3_p0_jupyter_preflight --hard-timeout 90 -- python tools/agent/preflight_runtime.py jupyter` | 0. `ux3_p0_jupyter_preflight_095549.log` |
| P0 | `C tools/agent/run_monitored.py --label ux3_p0_notebook_inspect --hard-timeout 75 -- python tools/agent/inspect_notebook.py experiments/tests/Using_llms.ipynb --errors --large-outputs` | 0. `ux3_p0_notebook_inspect_095548.log`, static only. |
| P0 | `C tools/agent/run_monitored.py --label ux3_p0_real_parser --hard-timeout 150 -- python -B notes/agent-runs/2026-11-08/ux3_p0_real_parser.py` | 0. `ux3_p0_real_parser_095810.log`, isolated shell and kernel. |
| P0 | `C tools/agent/run_monitored.py --label ux3_p0_real_parser_sequence --hard-timeout 150 -- python -B notes/agent-runs/2026-11-08/ux3_p0_real_parser.py` | 0. `ux3_p0_real_parser_sequence_100546.log`, adds registration and prior-preview assertions. |
| P0 | `C tools/agent/run_monitored.py --label ux3_p0_installed_inventory --hard-timeout 75 -- python -B notes/agent-runs/2026-11-08/ux3_p0_installed_inventory.py` | 0. `ux3_p0_installed_inventory_100059.log`, metadata and SDK surface only. |
| P0 | `C tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_ipython.py tests/test_llm_capabilities.py tests/test_llm_providers.py tests/test_llm_discovery.py tests/test_llm_workflows.py tests/test_llm_message_transport.py --timeout 150 -- -p no:cacheprovider` | 0, **323 passed**, native QSettings guard unchanged. `pytest_sandbox_tests_test_llm_ipython.py_tests_test_llm_capabilities.py_tests_test_llm_providers.py_tests_test_100203.log` |
| P0 | `C tools/agent/run_monitored.py --label ux3_p0_doc_lifecycle --hard-timeout 90 -- python tools/agent/check_notes_lifecycle.py` | 0. `ux3_p0_doc_lifecycle_101151.log` |

The runtime evidence is actual IPython/kernel parsing and fake-first provider
transport. Public-document review used only public provider/model terms.
Real provider/model, GUI author acceptance, full notebook execution, full
scientific suites, Modelica/FMU/R/PKNCA runtimes and installed L7 artifacts
remain outside this validation. Provider fixtures used synthetic credentials.
No credential mutation was performed.

## Roadmap execution handoff

Recommended executor [action-execute-roadmap-phases](../../.github/prompts/action-execute-roadmap-phases.prompt.md).
Default `ROADMAP_EXECUTION_MODE = stop_after_each_phase`. Automatic
continuation would require that executor and explicit
`ROADMAP_EXECUTION_MODE = auto_continue_until_blocked`. The current P0
authorization stops at documentation and characterization.

> After separate authorization, execute only UX3-1 at the approved source SHA.
> Read AGENTS.md, Copilot instructions, the operational guide,
> action-plan-roadmap and action-execute-roadmap-phases prompts, roadmap §37.45
> and this P0 evidence. The editable perimeter is core/llm/ipython.py and
> tests/test_llm_ipython.py, plus native usage guidance only if the approved
> grammar requires it. Treat core/llm/assistance.py, core/llm/contracts.py,
> the saved notebook and the UX2-E report as read-only. Address the verified
> tab-delimited prepare defect and its stale-preview consequence if approved.
> Keep the literal body and explicit Send/remote confirmation contract.
> Re-run the canonical Jupyter preflight, the P0 actual-parser harness, and
> conda run --no-capture-output -n om_env python tools/agent/run_tests.py
> --scope sandbox --paths tests/test_llm_ipython.py. Record exact imports,
> logs and diagnostics. Stop for review and separate phase authorization.

**Decisions before implementation**

- Confirm UX3-1 scope and options-only grammar. Supply a redacted original
  cell, traceback and runtime identity if available to resolve historical attribution.
- Select exact real route tuples and budgets, including the Ollama tag/digest
  pair and any authorized cloud account. Agree on the output format and
  Reasoning evidence threshold for each increment.
- Approve the web backend, acceptable retention and destination policy, bounded
  retrieval and session-grant UX. Provider-native routes need exact-query
  enforceability before they are eligible.
- Confirm optional Jupyter AI deferral and assign the smoke-tooling follow-up.
  Any future adapter or environment change has its own approval and review.
