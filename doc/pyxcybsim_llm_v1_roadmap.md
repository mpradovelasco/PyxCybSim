# PyxCybSim LLM V1 — consolidation, architecture and implementation roadmap

Status: **LLM V1 CONSOLIDATION / PLANNING — PASS / COMPLETE / AUTHOR APPROVED**.
Corrective revision: **PLANNING-R1 — PASS / COMPLETE / AUTHOR APPROVED**.
Implementation: **L0 — PASS / COMPLETE / AUTHOR APPROVED**.
L1-R2: **PASS / COMPLETE / AUTHOR APPROVED**.
L1: **PASS / COMPLETE / AUTHOR APPROVED** after R2;
the initial L1/R1 implementation closes and both independent review failures
remain preserved in §17. R1-02 through R1-07 are independently accepted as resolved.
L2: **PASS / COMPLETE / AUTHOR APPROVED** (§19).
L2-R1: **PASS / COMPLETE / AUTHOR APPROVED** (§19);
the initial L2 PASS, independent review FAIL and final review PASS are preserved there.
L2-R2: **NOT REQUIRED**.
L3: **PASS / COMPLETE / AUTHOR APPROVED** (§21); initial independent
technical/architecture review **FAIL** is preserved below.
L3-R1: **PASS / COMPLETE / AUTHOR APPROVED** (§21). L3-R2: **NOT REQUIRED**.
L4: **PASS / COMPLETE / AUTHOR APPROVED** (§26).
L4-R1: **PASS / COMPLETE / AUTHOR APPROVED**; L4-R2: **NOT REQUIRED** (§26).
Initial implementation PASS, independent review FAIL/P1 and R1 evidence remain
preserved in §§23–25; accepted independent focal PASS and author decision in §26.
L5: **PASS / COMPLETE / AUTHOR APPROVED** (§30).
L5-R1: **PASS / COMPLETE / AUTHOR APPROVED**; L5-R2: **NOT REQUIRED** (§30).
Initial independent FAIL/P2 and corrective evidence remain preserved in §29.
L6: **PASS / COMPLETE / AUTHOR APPROVED** (§33); L6-R1: **NOT REQUIRED**.
Independent technical/architecture review **PASS**; implementation history in §31;
canonical execution authority remains §28 plus the author's L6-only authorization.
MANUAL GUI ACCEPTANCE — **REQUIRED BEFORE L7 AUTHORIZATION / PENDING**.
L7: **NOT READY / NOT AUTHORIZED / NOT STARTED**; saved next prompt in §32.
L0/L1 evidence is in §§15–17, L2 in §19;
the complete executed L1/L2/L3 prompts remain in §§16/18/20.
LLM CODE-READINESS: **NOT SATISFIED / NOT AUTHOR APPROVED**.
Book Phase 10: **PLANNED / NOT STARTED / AUTHOR CODE-READINESS CONFIRMATION REQUIRED**;
execution remains **BLOCKED / NOT STARTED**.
Date: 2026-10-06. Owner: LLM assistance/tooling; scientific layers remain read-only.
Execution mode: `ROADMAP_EXECUTION_MODE = stop_after_each_phase`.

**Binding V1 product requirement:** LLM V1 is a PyxCybSim product capability
and must function from the accepted PyxCybSim portable/installer distribution.
It must not depend on a developer checkout, Conda environment or repository-local
tools for normal installed operation. Installing the PyxCybSim LLM subsystem
does not mean installing every external runtime or model. This invariant binds
L0 design and every subsequent phase, not only L7 packaging.

## 1. Authority, provenance and scope

This is the sole executable **software LLM V1** roadmap, subject to separate
author authorization for each phase. The parent
[next-product roadmap](pyxcybsim_next_product_stage_roadmap.md) coordinates
campaigns; the [book roadmap](docsource_extension_external_layer.md) alone owns
editorial execution. Neither this planning package nor acceptance of its design
constitutes LLM code readiness or permission to edit the book.

A dedicated document is justified because the parent already exceeds 4,700
lines, carries the accepted Metrics history, and this campaign needs eight
bounded phases plus contracts, evidence and a first-phase prompt. The two
parent links point here rather than maintain competing phase definitions.
Historical L0–L7 proposals are design input, superseded only as executable LLM
planning by this document; their historical records are not rewritten.

### Verified repositories

Both origins were fetched successfully before architecture planning. Local
HEAD and fetched `origin/main` matched these published baselines:

| Repository | Published revision | Role |
|---|---|---|
| [PyxCybSim](https://github.com/mpradovelasco/PyxCybSim/commit/2a5c476125a190585975764f14c5463beda30c35) | `2a5c476125a190585975764f14c5463beda30c35` | Current code/configuration and software authority |
| [simulation_books](https://github.com/mpradovelasco/simulation_books/commit/cad0f20f7825455d9ce9c659abf77ec6ca3a34f7) | `cad0f20f7825455d9ce9c659abf77ec6ca3a34f7` | Read-only published Book Phase 9 and LLM chapter context |

PyxCybSim began clean. The physical book checkout at
`C:/DesarrolloyDatos/Areas/PublicacionesYCharlas/Libros/Simulation` contained the
unrelated `cybsim/latex/cybsim_book.prj` modification. The campaign stopped;
the author then explicitly authorized continuation while preserving it.
Its pre-planning SHA-256 was
`f7676e703096cb769b1af27e323347f7e96fb1fbc50455982d22a2ac4c1ba4f5`.
The book chapter was read with `git show <published-revision>:pyxcybsim/chapters/13_llm_support.tex`,
not from that dirty working tree. No reset, clean, stash, merge, rebase,
staging, commit or publication was part of that initial planning campaign.

Planning-R1 fetched both origins again before editing and found the same
published revisions. Its incoming candidate was exactly the three documentation
paths in section 12; the previously authorized book modification remained
unchanged. The independent review rejected the initial **planning closure**
(`LLM V1 CONSOLIDATION / PLANNING REVIEW FAIL; L0 NOT READY; PLANNING-R1 REQUIRED`),
not the accepted architecture. This revision closes those five planning defects;
it supplied neither author approval nor implementation evidence. The subsequent
focal review and explicit author approval are recorded in section 12; no
implementation phase was authorized by that approval.

Accepted upstream states remain: M0/M0C–M4 and METRICS CODE-READINESS author
approved; P9-R1 and BOOK PHASE 9 complete/author approved; SF-PK-01
implemented/complete/author approved. These do not qualify LLM software.

### Evidence language and boundaries

- **Repository fact (R):** current saved source, configuration or test content
  at the revision above; test existence is not test execution.
- **External fact (E):** dated official documentation in section 4; it describes
  that vendor, not an implemented PyxCybSim capability.
- **Design recommendation (D):** contracts and phases accepted as planning by
  the author; planned filenames/API names are not existing exports or delivered code.
- **Author decision (A):** planning-only authorization, preserved upstream
  approvals, the dirty-book exception, stop-after-each-phase policy and the
  subsequent planning approval/publication authorization in section 12.

Classification: planning / architecture audit / documentation consolidation.
Primary layer: optional LLM assistance and external tooling. Secondary surfaces:
Workbench and notebook adapters. No existing `flow-*` represents LLM tooling;
`action-plan-roadmap` and `module-review-python` guide this audit. Scientific
flow prompts are inputs for future task selection, not authority to execute
their simulation/model workflows in this campaign.

Editable set now: this document and narrow links/status in the two parent
roadmaps. Sources of truth for current behavior are `core/llm`, Workbench
services, tests and packaging configuration. Cached answers, vector indices,
generated Python/notebooks and book PDFs are derived artifacts, not repair
targets. Production code, tests, dependencies, prompts and book sources stay
unchanged. No provider, notebook, simulation, Modelica/FMU or R execution is
needed to close planning.

## 2. Current-state inventory

These classifications describe the implemented surface and its limitations,
not a blanket production qualification.

| Artifact / evidence path | Classification | Current behavior / disposition |
|---|---|---|
| `core/llm/config.py` | IMPLEMENTED foundation; PARTIAL V1 | Frozen `LLMConfig`; provider fallback plus independent generation/embedding selection; split local URLs; no profile/privacy/persona contract. Retain and extend compatibly. |
| `core/llm/client.py` | IMPLEMENTED foundation; PARTIAL V1 | `ask`, `embed`, injection, caches and generation retry. Keep the two-route design. |
| `core/llm/providers/base.py` | PARTIAL | Structural `Provider` protocol and `LLMResponse`; methods imply capabilities without a descriptor. |
| `core/llm/providers/{openai,gemini,groq,local_http}_provider.py` | IMPLEMENTED adapters; EXPERIMENTAL qualification | Four actual providers; capability/runtime differences in section 3. No Ollama-specific provider exists. |
| `core/llm/providers/__init__.py` | IMPLEMENTED | Exports all four adapters and local config; imports local HTTP module eagerly. |
| `core/llm/cache.py` | IMPLEMENTED; PARTIAL V1 | SHA-256-keyed plaintext JSON `DiskCache`; no TTL, isolation, atomic write or provenance validation. |
| `core/llm/rag.py` | EXPERIMENTAL | One truncated file per `Chunk`, in-memory cosine search; no real chunking or freshness contract. |
| `core/llm/ai_helper.py` | LEGACY, still implemented/used | `AINavigator`, local magics, widgets, streaming and history. **Retain + isolate, then adapt/wrap**; do not delete or deprecate during planning. |
| `core/llm/__init__.py` | PARTIAL | Public exports include legacy helpers eagerly; `openai` and `httpx` can become import-time requirements even for otherwise pure LLM services. |
| `core/llm/tests/test_local_provider_smoke.py` | IMPLEMENTED test definitions; runtime unqualified here | Two local integration smoke tests, environment/model dependent, embeddings may skip. |
| `gui/pyxcybsim_workbench/services/llm_assist_service.py` | IMPLEMENTED review-first foundation | Deterministic selection/context/draft envelope only; no provider call or writeback. |
| `gui/pyxcybsim_workbench/viewmodels/llm_assist.py` | IMPLEMENTED | Qt-independent frozen DTOs/status enums; intent mode is distinct from Workbench Standard/Advanced. |
| `gui/pyxcybsim_workbench/widgets/llm_assist.py` | PARTIAL UI | Optional Qt placeholder/read-only preview factory; no send, provider picker or cancellation UI. |
| GUI `services`, `viewmodels`, `widgets` `__init__.py` | IMPLEMENTED | Lazy export mappings for assistance symbols; preserve imports when extracting shared services. |
| GUI `modes.py`, `settings.py`, `services/source_status.py`, `widgets/source_editor.py` | IMPLEMENTED source policy | Standard default; Advanced can detach; generated artifacts never edited in-place. Assistance availability is a flag, not execution. |
| GUI `services/{plugin_registry,workbench_config_service}.py` | IMPLEMENTED adjacent infrastructure | Descriptive `llm.prompt_assist` registry; no resolved LLM profile in current Workbench settings/configuration. |
| `tests/gui/test_workbench_llm_prompt_assembly.py` | IMPLEMENTED / fresh focal PASS | Six deterministic tests; no provider evidence. |
| `tests/gui/test_workbench_import_smoke.py` | IMPLEMENTED tests / static inspection here | Imports assistance service/DTO/widget modules with wider GUI boundary checks; not a provider qualification suite. |
| `tests/gui/test_workbench_{source_status,plugin_registry,detach_mode_policy,generated_model_provenance}.py` | IMPLEMENTED adjacent tests | Ownership, availability and integration context; retain as regressions for later adapters. |
| `tools/agent/preflight_runtime.py`, `core/runtime_detection.py::check_llm` | PARTIAL readiness | Canonical CLI delegates to shared runtime detection; configuration presence/import checks, no server/model capability probe. |
| `experiments/tests/Using_llms.ipynb` | EXPERIMENTAL / legacy examples | Uses both clients, `%local*`, Jupyter AI, direct calls and hybrid RAG; saved outputs empty. Static inspection only. |
| `.github/prompts/`, prompt guide | IMPLEMENTED developer/agent infrastructure | Reusable scientific/task material, but requires runtime allowlisting and composition fixes. |
| `pyproject.toml`, `om_env.yml`, `om_ml.yml` | IMPLEMENTED configuration with gaps | Optional LLM extra includes notebook AI beta; Google SDK declaration differs from adapter import. |
| `requirements.txt` | LEGACY generated snapshot | Header says dated developer snapshot, not current lock; do not repair by hand. |
| LOCAL/HYBRID/CLOUD profiles, selectable personas, common assistance execution, V1 RAG, native V1 magics | PLANNED | No product-wide implemented contract; phased below. |

Historical authority reconciliation:

| Source inspected | Disposition |
|---|---|
| `doc/SituacionMetrics_actualizado.md`, section 11 | Historical design input; dual routing and safe assistance remain valid. Its L0–L7 outline is SUPERSEDED as executable planning here. |
| `doc/pyxcybsim_next_product_stage_roadmap.md`, LLM handoff and latest book closeout | Campaign coordination; accepted Metrics/book states preserved. Older NOT STARTED book text is explicitly superseded by its later closeout. |
| `doc/book_doc_llm_metrics_roadmap.md`, final closeout | SUPERSEDED execution authority: completed 2026-06-28 despite opening “live” label. Do not reopen. |
| `doc/pyxcybsim_gui_workbench_meta_roadmap.md`, section 13 and Phase 15 closeout | Implemented review-first baseline; earlier future language does not negate delivered service/DTOs. |
| `doc/docsource_extension_external_layer.md`, Phase 10 and latest approval | Sole editorial authority; still blocked on LLM code readiness and author confirmation. |
| `doc/guia_operativa_agentes_pyxcybsim.md`, prompt guide, lifecycle policy | Maintained operations and canonical validation; not a second product prompt system. |
| Published `pyxcybsim/chapters/13_llm_support.tex` | Correctly labels seed package and narrow local tests; source/validation boundaries retained. Later Phase 10 must reconcile delivered V1, not describe this plan as software. |

## 3. Exact current behavior and gaps

### 3.1 Client, routing and metadata (R)

`LLMClient.ask()` uses `cfg.generate_provider or cfg.provider`; `embed()` uses
`cfg.embed_provider or cfg.provider`. A supplied `provider` object overrides
both routes; separate injected objects otherwise override the respective
factory route. Both providers and both cache directories are constructed
eagerly. Consequently an unused embedding route can still demand a cloud key,
and disabling caches does not avoid directory creation.

`ask` validates a nonempty string, applies per-call overrides, checks the cache,
then retries up to `max_retries + 1` attempts (default five). Retry uses
exponential backoff plus jitter. Integer status 408/409/429/500/502/503/504 is
checked before message text, so even an insufficient-quota message with 429
can retry. There is no cancellation or total request budget; SDK retries may
also occur. Local `httpx.HTTPStatusError` carries its status on `response`,
which this classifier does not inspect; local HTTP retry coverage is therefore
not equivalent to the listed SDK status handling. `embed` has **no client retry loop**, despite the broad class
description. It strips NUL/whitespace and drops empty entries, and a bare string
is iterated as characters instead of rejected. No general dimension,
cardinality or finite-vector contract is enforced.

`AskResult` contains text, provider, model, cached and meta. Client latency
measures the final provider attempt, not total retries or user-perceived time.
Cached results replay old metadata. Usage/cost and actual resolved model
revision are not standardized. Adapters generally return the requested model
string, not verified immutable model identity.

**D:** keep this separation as the hybrid foundation. Add policies/capabilities
around it rather than replace it with one client per UI or one vendor-specific
pipeline. Make unused routes lazy and unsupported operations explicit.

### 3.2 Adapter capability matrix (R)

“No” below means not exposed by the current PyxCybSim adapter, not necessarily
absent from the vendor API. No real-provider success is claimed in this audit.

| Adapter | Generation | Embeddings | Streaming / listing | Dependency/configuration | Errors and qualification |
|---|---|---|---|---|---|
| OpenAI | `responses.create`; system/user input | `embeddings.create`; default `text-embedding-3-small` | No / no | `openai`, `OPENAI_API_KEY`, requested model; timeout passed | Missing key RuntimeError; SDK errors propagate into generation retry. `stop` forwarded under an unverified Responses comment; recheck model/API support. No dedicated adapter tests discovered. |
| Gemini | `GenerativeModel.generate_content` | Sequential `embed_content`; default `text-embedding-004` | No / no | Imports **`google.generativeai`**, needs `GEMINI_API_KEY`; packaging declares **`google-genai`** | Missing key/import diagnostics; missing embedding RuntimeError. `timeout_s` ignored. Minimal finish_reason metadata; no dedicated tests found. |
| Groq | `chat.completions.create` | Explicit `NotImplementedError`, including default model method | No / no | `groq`, `GROQ_API_KEY` | `timeout_s` ignored; SDK errors propagate; response ID/requested model only. No dedicated tests found. |
| Generic local HTTP | Chat; optional Responses; legacy completions fallback | `/v1/embeddings` | No / internal heuristic `GET /v1/models` for embedding default only | `httpx`; base URL, optional Bearer key, configurable paths; separate generation/embedding URLs | HTTP/status/schema errors; embeddings 404/501 -> unsupported. Two environment-gated smoke tests; not executed here. |

Local transport details: the optional Responses attempt swallows **all**
exceptions and falls through to chat. Chat falls back to completions only for
404/501. This is an endpoint fallback within one configured server, not a
provider switch, but it can obscure the original diagnostic. Null decoding
parameters are sent; default stop tokens are injected for multiple model
families and response cleanup removes template tokens and role-only lines.
Embedding discovery catches every failure, prefers `nomic-embed`/`nomic`/
embedding-like IDs, then returns `text-embedding-3-small` even if unavailable.
Returned vector items are taken in list order without checking their `index`.
No public HTTP-client close lifecycle is defined. These are compatibility and
data-integrity risks to characterize with fake transports before changing them.

### 3.3 Cache (R)

Generation keys include `cache_schema=2`, `provider_schema=1`, provider name,
requested model, system text, user text and max output/temperature/top_p/stops.
They do not explicitly include endpoint/runtime identity, model revision,
profile, persona ID/version, source hashes, retrieval/index version or policy.
Persona/context content affects the key **only if actually serialized into
system/user text**; a changed source outside that text cannot invalidate it.
Local servers with the same model/name can collide across endpoints.

Embedding keys include provider name, resolved embedding-model string and
SHA-256 of the cleaned text; not endpoint, model revision, dimension, task type
or preprocessing version. Misses are batched; malformed cached vectors are
treated as misses, but malformed record JSON can fail earlier in `DiskCache`.

Both caches store readable JSON. `clear_cache()` and `clear_embed_cache()`
separately delete `*.json` in their respective directories; clearing generation
does not recurse into embeddings. No TTL, quota, expiry, atomic/concurrent
write, corruption policy, tenant/project partition or encryption is present.
`.pkmetrics_llm_cache` is the default relative path, not a security guarantee.

### 3.4 RAG (R)

`build_rag_index_from_paths` filters existing regular files, decodes UTF-8 with
errors ignored, truncates at **30,000 characters per file** by default, strips
NUL/whitespace, skips empty text and embeds batches of eight through `llm.embed`.
There is one `Chunk(source=str(path), text, vector)` per file; **no semantic or
token chunking**. `min(len(texts), len(E))` silently drops missing vectors.
`topk` computes cosine similarity against every chunk using NumPy, sorts and
returns chunks, **not scores**; defaults to five. It does not construct an
answer or invoke generation. Query embedding and context assembly are caller
responsibilities. No stable source/chunk ID, offsets, parser version, content
hash, stale-source check, token budget, deduplication, persistence or index
compatibility check exists. This remains a useful small-index foundation.

### 3.5 Legacy notebook path (R and D)

`AINavigator` assumes `http://127.0.0.1:<port>/v1` (8080 default), OpenAI SDK and
dummy key `not-needed`; first listed model is selected unless explicit.
Gemma uses hand-built completion templates; DeepSeek/Llama3 use chat; other
models try chat then catch-all completion fallback. Defaults/personality are
coupled to model-name substrings. Cleanup deletes literal words such as
`Typer`/`pyjama`, role text and a final 4–8-character word, potentially damaging
valid prose/code. `_get_stop_tokens` is defined twice.

It offers chat, code/code-with-progress, explain, review, debug, list models,
history/reset, switch/reload, streaming and two ipywidgets chat variants.
Registered line/cell magics are `localai`, `localcode`, `localexplain`,
`localstream`, `localreset`; registration happens on import in a live IPython
shell and is a no-op outside it. `chat()` uses unbounded in-memory history;
`chat_stream()` saves successful exchanges but **does not include earlier
history in its request**. Stop events are checked between streamed chunks;
they do not prove server-side cancellation. `switch_model` clears the singleton
then returns a new instance without storing it back, and touches the historical
`llm.ai_helper` module key. Widget thread/state handling needs deterministic
cancellation tests. IPython import is optional; `openai` import is not.

D: **retain** names and notebook compatibility; **isolate** optional imports
and legacy transport; **adapt/wrap** onto common service after golden behavior
tests. Preserve useful streaming, explicit reset, widgets and local discovery.
Mark behavior corrections explicitly; do not preserve destructive cleanup as
a universal provider requirement. “Supersede later” applies to duplicate
transport/template internals only after compatibility evidence and explicit
migration, not removal of public helpers in this campaign.

The only discovered notebook consumer is `experiments/tests/Using_llms.ipynb`:
51 cells, 40 code cells, zero saved output bytes/errors. It illustrates existing
local/local and Groq/local routing, not current runtime success. Static hazards
include stale `llm/...` paths, a bare-string embedding example, ad-hoc pytest
commands and cells that print a credential environment variable. Do not run
or publish those cells as V1 evidence before a scoped L6 repair. No credential
values were inspected or emitted during this audit.

### 3.6 Workbench (R)

`provider_execution=false` and `provider_status=disabled` mean assembly and
draft planning contain no provider invocation, not a temporarily disconnected
chat client. `build_llm_preflight_request` returns a tuple command without
running it. `plan_llm_draft` produces a deterministic textual plan, not an LLM
answer; missing non-create targets fail, create can target a new path.

The request has intent create/modify/review/explain/analyze but **no
Standard/Advanced field, persona or provider/profile**. Default source cap is
6,000 characters and each prompt cap 2,000 (minimum 200); there is no aggregate
token budget. These caps limit the snippet after `read_text`, not file-read
memory. Binary/invalid UTF-8 input is not robustly handled by this text path.
An existing target is read as text (including raw notebook JSON), classified
and included with a truncation flag. Missing prompt files produce diagnostics.

Selection currently adds both linear and nonlinear/hybrid creation prompts
plus `flow-sim-lti` for any `.modelspec`; experiment specs get general and
baseline creation plus study. Python selection is intent-dependent; notebooks
get study/datasets rather than notebook-specific parsing; analyze adds results.
`flow_sim_modelica` exists in the registry but is not selected by a branch.
No task-semantic disambiguation or runtime allowlist exists.

Crucially, prompt snippets are stored in `LlmPromptLayer.snippet`, but
`_build_user_prompt` includes their **labels/paths only**, not their content.
`prompt_text` joins only the system/user strings. A future call sending that
preview unchanged would omit those instruction bodies. Provenance currently
records mode, target, execution status and counts, not hashes/versions/model.

Generated/stale-generated targets get a warning directing changes to the
authoritative source. Actual write protection comes from existing editor/mode
policies; prompt wording alone is not enforcement. Both modes prohibit editing
generated artifacts in-place; Advanced detachment is explicit user ownership.
The preview widget is read-only and has no call controls. Main-window/settings
inspection does not establish a complete routed chat product; registry flags
and exported widget factories must not be mistaken for one.

### 3.7 Preflight, tests and packaging (R)

`core.runtime_detection.check_llm` imports `openai` and checks presence of
`LOCAL_CHAT_BASE_URL`/`LOCAL_BASE_URL` or OpenAI/OpenRouter/Anthropic/Gemini keys.
It omits Groq and the separate embedding endpoint, and accepts keys for
providers without current adapters. It does not call a server, authenticate a
request, discover capabilities, or validate either selected model. It prints
local URL and key-presence boolean, so future URL sanitation must strip
userinfo/query credentials. Keep the shared core implementation; do not put a
second detector in Workbench.

The six prompt-assembly tests passed freshly (section 12). Discovery found the
two local smoke tests and adjacent GUI tests above, but no deterministic
core-client/provider/cache/RAG/persona test suite. Local smoke requires both
endpoint variables even for generation, can skip missing models/embeddings,
and verifies only a nonempty answer or finite nonempty vector. A skipped smoke
does not qualify the provider.

`pyproject.toml` keeps science base dependencies separate but the `llm` extra
bundles `openai`, `google-genai`, `groq`, `jupyter-ai==3.0.0b9`; `all` repeats
them. Both Conda YAML files specify `jupyter-ai[all]==3.0.0b9`; `om_ml.yml`
still names its environment `om_env`. `httpx` is imported directly but is not
explicitly declared in the LLM extra. `requirements.txt` explicitly describes
an old generated snapshot with a failed regeneration history; it is not the
current distribution lock. Package-data declarations do not establish shipped
`.github/prompts` availability. Current GUI prompt resolution relies on a
project checkout and degrades with diagnostics outside it.

Notebook wrappers already support static inspection, portability checking,
Jupyter/external preflights and saved-file execution, including a non-inplace
output option. They are reused for evidence, not invoked automatically by an
LLM answer. Packaging/import and runtime qualification are separate gates.

## 4. External research and provider recommendation

Official sources checked on 2026-10-05. Links are evidence for external
capability only; versions/model catalogues must be rechecked in L1/L6.

| External source (E) | Verified fact and bounded inference (D) |
|---|---|
| [OpenAI text generation](https://developers.openai.com/api/docs/guides/text) and [embeddings reference](https://developers.openai.com/api/reference/resources/embeddings/methods/create) | Separate generation and embedding operations fit existing routing. Embeddings return model/index/usage. D: normalize available metadata without assuming all providers expose it; validate generation parameters per API/model. |
| [Google SDK guidance](https://ai.google.dev/gemini-api/docs/libraries.md) and [migration](https://ai.google.dev/gemini-api/docs/migrate?authuser=0) | `google-genai` is the maintained SDK; legacy `google-generativeai` is no longer actively maintained. D: scope an adapter migration/qualification in L1, not a dependency patch now. |
| [Groq API reference](https://console.groq.com/docs/api-reference) and [compatibility](https://console.groq.com/docs/openai) | Chat and model-list APIs exist; current PyxCybSim adapter exposes only generation. D: retain generation-only declaration until independently implemented/tested; route embeddings elsewhere. No universal latency/cost promise. |
| [Ollama compatibility](https://docs.ollama.com/api/openai-compatibility) | Local server supports chat, model selection/listing and `/v1/embeddings`; endpoint is configurable. It also supports cloud models, including via local server. D: generic HTTP is sufficient for V1 operations after qualification; loopback address alone cannot prove no cloud egress. |
| [Ollama Nomic model](https://ollama.com/library/nomic-embed-text) | `nomic-embed-text` is an embedding model served by Ollama, not a chat model. D: example route is runtime Ollama -> embedding model `nomic-embed-text`, through generic local provider; pin actual model identity in evidence. |
| [Nomic text embeddings](https://docs.nomic.ai/atlas/embeddings-and-retrieval/text-embedding) | Embedding task types distinguish query/document, and model versions/dimensions differ. D: task/preprocessing identity belongs in embedding config/cache/index; do not assume identical task encoding across Nomic API and local servers. |
| [Anaconda documentation](https://www.anaconda.com/docs/main) and [Desktop model servers](https://www.anaconda.com/docs/anaconda-desktop/servers) | Current product docs describe Desktop model servers, named configurations, model/address/port/key settings and OpenAI-compatible chat completions. D: use generic local contract for chat; qualify exact server separately. The inspected page does not establish compatible embeddings or streaming, so mark those unknown pending probe. |
| [Jupyter AI magics](https://jupyter-ai.readthedocs.io/en/latest/users/magic_commands/index.html) | Magics are an optional `jupyter-ai-magic-commands` extension; prompt interpolation/history and rendered outputs are additional policy surfaces. D: do not equate `%ai` with approved PyxCybSim assistance or allow hidden kernel-variable context. |
| [Jupyter AI personas](https://jupyter-ai.readthedocs.io/en/latest/contributors/jupyter-ai-persona-manager/overview.html) | The current persona interface routes UI selection in metadata; v3.1 changed earlier mention-based behavior. D: adapter must target an explicit tested API, not legacy beta assumptions. |
| [Jupyter AI versioning](https://jupyter-ai.readthedocs.io/en/latest/users/versioning.html) and [v3.2.0 release](https://jupyter-ai.readthedocs.io/en/latest/releases/v3.2.0.html) | Live docs advertise v3.2.0 and warn of breaking minor/subpackage changes. D: this is a research snapshot, not a selected PyxCybSim pin; evaluate a bounded optional dependency set in L6. |

Some old Anaconda URLs and the oversized OpenAI Responses reference failed
to fetch. The current Desktop servers page and OpenAI text-generation guide
were retrieved instead. No unsupported claim depends on the failed pages.

### Provider, runtime and model are different identities

| Target relevance | Transport/provider | Runtime/server | Generation / embedding choice | V1 posture |
|---|---|---|---|---|
| OpenAI cloud | Existing OpenAI adapter | Hosted service | Explicit separate model IDs | Qualify chosen models; optional SDK, no default paid call |
| Groq cloud | Existing Groq adapter | Hosted service | Generation; another route embeds | Preserve useful independent routing |
| Gemini cloud | Existing adapter, SDK correction needed | Hosted service | Explicit generation/embedding IDs after model verification | Migration is a blocker to claiming supported Gemini V1 |
| Generic compatible local | `LocalHTTPProvider` | User-configured server | Model IDs from explicit configuration/capability probe | Primary extension point; protocol compatibility is not qualification |
| Ollama | Generic HTTP | Ollama, normally loopback for local profile | E.g. local chat model + `nomic-embed-text` | No dedicated `OllamaProvider` needed for V1; native lifecycle/pull features excluded |
| Anaconda | Generic HTTP | Current Desktop server; historical AI Navigator separately identified | Chat documented; embeddings require evidence | Do not hard-bind product architecture to Navigator; unknown capabilities fail clearly |
| Other compatible servers | Generic HTTP | Explicit runtime/version | Configurable generation/embedding model | Admit by contract tests; no vendor conditionals in UI |

Separate URLs already permit local/local, local embeddings/cloud generation,
cloud embeddings/local generation, cloud embeddings/low-latency cloud
generation, and cloud A/cloud B. No vendor combination is mandatory. A provider
registry may own adapter construction; UI/workflow code asks for capabilities.
No provider installation, model download, runtime startup or automatic fallback
is a side effect of selecting a profile.

## 5. Target architecture and interfaces (D)

```text
Workbench widget    Python API    native IPython magics    optional Jupyter AI
        \              |                  |                    /
         shared assistance/workflow service (non-Qt, non-notebook)
          request + source policy + persona + runtime prompt selection
                context/RAG -> preview + provenance + policy decision
                explicit action -> preflight -> execution coordinator
                    generation route        embedding route
                       LLMClient + capability-aware adapters
                result/draft/findings + independent validation evidence
                               human review
```

There is no automatic edge from result to file mutation, kernel, shell,
simulation, model import or external runtime. Existing `.modelspec` and
`.experimentspec` pipelines remain authoritative. Units, time, solver,
ZOH/state jumps, observables, dataset/export and metrics semantics do not
change. No GUI-only scientific logic is introduced.

Proposed interface names below are design names, not existing APIs:

| Contract | Required fields / responsibility |
|---|---|
| AssistanceRequest | Request ID, intent, artifact kind, Standard/Advanced, explicit target/project, question, persona/custom instructions, profile, selected context handles, optional RAG, output budget; no ambient directory/kernel harvest |
| PreparedAssistance | Immutable serialized messages, resolved routing, source/prompt/persona hashes, retrieval manifest, egress/cache plan, token estimate, diagnostics, preview hash; preparation itself performs no hidden remote embedding |
| ExecutionAuthorization | Explicit action bound to preview/config/context hash and allowed destinations/capabilities; expires on relevant changes; never a generic execute-code permission |
| AssistanceResult | Answer or candidate/diff/findings, completed/cancelled/failed/partial, request/provenance reference, provider/model identities, cache status, timing/usage/cost-if-known, citations and independent validation states |
| ProviderCapabilities | Generation, embeddings, streaming, model_listing, usage_metadata as supported/unsupported/unknown with evidence; protocol/API flavor and parameter constraints; endpoint trust/locality in resolved profile, not inferred solely from provider name |
| Provider/model identity | Adapter/version, sanitized endpoint identity, runtime/version if known, requested/resolved model and immutable revision if available; explicit unknown values |
| ValidationEvidence | Parser/static/binding/test/runtime/human-review kind, artifact hash, command/API, result, environment/log identity; never “LLM agrees” |

`prepare`, `execute` and `cancel` are distinct responsibilities. Pure
preparation can plan retrieval, but remote embedding/index building/querying
requires its own authorized egress stage. Returned retrieval then produces the
final generation preview. Do not hide a cloud embedding call before consent.
Adapters normalize transport differences, not scientific meaning. Preserve
`LLMClient`, `LLMConfig`, `AskResult` and legacy imports with compatibility
facades where needed. No new top-level scientific facade is required.

### 5.1 Installed-product and distribution authority

The top-level installed-product invariant applies to the shared services and
all mandatory entry points. Shipped resources must be resolved through product
services, independently of working directory or repository paths. Developer
validation via `tools/agent/*` and `conda run ...` is not an installed workflow;
where a product action needs such functionality, an equivalent shipped command
or service must exist. L0 owns the contract, L1/L2 its service/resource design,
L4/L6 its entry-point integration and L7 distribution acceptance.

Current distribution authority is
[PyxCybSim licensing and distribution](pyxcybsim_licensing_and_distribution.md),
read with `pyproject.toml`, `packaging/build_portable.py`,
`packaging/pyxcybsim_workbench.iss`, `INSTALL-TOOLCHAINS.md`,
`THIRD_PARTY_NOTICES.md` and `tools/agent/license_audit.py` (R).
The historical audit's `llm` set was **not distributed**; its metadata verdict
and absence of unresolved records are **not LLM V1 distribution clearance**.
The audit tool inspects environment metadata, not by itself every file in D1/D2.
Current D2 copies accepted D1 byte-for-byte, resolves no dependencies at install
time, and removes the installation directory on uninstall. Preserve that policy.

This is engineering planning, not legal advice. Missing inventories, hashes or
licence texts require engineering evidence. Reserve **LEGAL REVIEW REQUIRED**
for obligations requiring qualified interpretation; record the component,
obligation and decision needed, and block the affected distribution claim until
resolved. Do not infer new clearance from historical engineering summaries.

### 5.2 Normative A–E distribution classification

| Category | V1 disposition and boundary | Decision / delivery owner |
|---|---|---|
| **A — PyxCybSim LLM infrastructure** | Expected to ship, subject to implementation and audit: profile/configuration infrastructure; provider/capability routing; persona/system-instruction and prompt composition; runtime prompt assets; context/provenance and RAG services; native Python API and native IPython integration; Workbench LLM UI; deterministic product-level acceptance support where required. Installing A must provide the subsystem without a checkout or Conda. | L0 intended shipped subset and contracts; L1–L6 respective implementations; L7 exact payload/audit/acceptance |
| **B — Optional Python integrations** | Individual distribution decision for each provider SDK, IPython/Jupyter extra, Jupyter AI and optional widget/notebook integration. Allowed decisions: **bundled**, **optional installer component**, **post-install optional dependency**, **notebook/developer-only**, **deferred/not selected for V1**. A package being in today's `llm` or `all` extra is not a shipping decision. | L0 decision schema; L1 SDK/minimum native-IPython dependency design; L6 notebook/Jupyter AI selection; L7 verify exact selected closure |
| **C — External local runtimes** | Default: **externally installed and configured**. Ollama runtime, Anaconda local model server/runtime and other local OpenAI-compatible servers are supported through declared capabilities. Support does not imply redistribution. Any later bundling requires a separate explicit licensing/distribution decision before dependency commitment. | L0 boundary; L1 route/configuration; L6 selected real qualification; L7 toolchain guidance |
| **D — Cloud services** | External services. Separate Python SDK redistribution (B) from hosted-service terms, API credentials and privacy/data processing. Cloud access is not software redistribution; credentials/egress require their own contract. | L0 policy; L1 SDK/route choice; L6 claimed real routes; L7 accurate release guidance |
| **E — Local model weights** | **No generation or embedding weights bundled by default.** Any future proposal requires explicit approval of exact **model, version, licence, redistribution terms, runtime and artifact identity**. Applies also to Nomic-family embeddings. | L0 prohibition/default; L1/L3 model/embedding identity; L6 qualification; L7 verify absence or separately approved exact artifacts |

Native Python/IPython access remains mandatory A functionality. Optional B
runtime/extra decisions must identify a supported installed-product path for
native IPython; they cannot defer that capability or make Jupyter AI its core.
L1 records the minimal dependency boundary and L6 proves the native path under
the selected supported environment. A notebook/developer-only disposition for
an optional frontend cannot satisfy the mandatory native installed interface.

**Ollama API support != bundling Ollama runtime != bundling Ollama-served models.**
**Anaconda server support != redistribution of Anaconda components**; current
`ai_helper.py` supplies no redistribution rights. A proposal to bundle either
runtime needs a separate terms/licence assessment and explicit authorization.
**Runtime licence != model licence != weight redistribution rights**, for both
generation and embeddings. A loopback endpoint does not prove local processing;
forwarding/cloud egress must still be declared under the profile policy.

Every new package/runtime decision in L1–L6 must record: component/version or
bounded candidate, A–E category, **shipped? optional? external? licence/distribution
consequence?**, transitive/native closure and size implications, evidence or
unresolved decision, owner and release claim. Apply section 5.3 before commitment.
An optional installer-component choice must preserve D2/base-D1 equivalence:
individually identify/audit any optional payload and its acceptance; it cannot
silently extend or re-resolve the accepted base payload. No such component is
selected by this planning revision.

### 5.3 Early and final licensing/distribution gates

**Early design gate — L0 contract, L1 entry and later dependency decisions.**
L0 records A as the intended shipped subsystem, B as individually gated,
C/D external and E absent by default, plus the required decision/evidence
schema. Before L1 commits its dependency/provider architecture, identify the
concrete proposed shipped subset and optional exclusions, classify every
component, inspect available licence/terms/provenance and closure information,
flag obvious blockers and constrain the design accordingly. Unresolved
components remain unselected; they cannot become implicit requirements of A.
Repeat for each new selection, including L3 extraction and L6 IPython/Jupyter
choices. No dependency, package or installer implementation occurs in L0.

**Final distribution gate — L7, before LLM CODE-READINESS.** Audit the **exact
versions and artifacts actually shipped**, including:

- direct and transitive Python dependencies and their active extras/markers;
- licence texts/metadata and their correspondence to actual files;
- native/binary components and embedded/vendored dependencies;
- file/copyleft obligations, attribution/notices and source-availability
  obligations where applicable;
- replaceability/relinking obligations where applicable;
- portable/installer size impact and package provenance (source, version/build,
  artifact identity/hash);
- exact D1 manifest/payload and D2 correspondence, including any separately
  selected optional component's identified payload.

L7 owns necessary updates to `THIRD_PARTY_NOTICES.md`, `INSTALL-TOOLCHAINS.md`,
portable/installer manifests, the canonical licence/distribution documentation,
and bounded `tools/agent/license_audit.py`/`tests/test_license_audit_tool.py`
extensions if needed for artifact closure. Reuse existing tooling; metadata
enumeration alone cannot certify native/filesystem obligations. Track each
applicable obligation to evidence or qualified review; a missing mandatory
artifact/obligation blocks readiness. These files are future-phase scope, not
editable during Planning-R1. No audit/build execution is claimed here.

### 5.4 Normative installed user-state lifecycle

| Owner | Contents | Lifecycle invariant |
|---|---|---|
| **INSTALLATION-OWNED STATE** | Executable code, shipped default templates/personas/profile templates, packaged prompts/resources | Replaceable on upgrade/removable on uninstall; defaults remain versioned resources, not writable user configuration |
| **USER-OWNED STATE** | User-defined provider profiles, custom personas/system instructions, consent/privacy settings, credential references; user-global cache/history if supported | Outside replaceable installation payload; no silent overwrite/removal by upgrade or uninstall |
| **PROJECT-OWNED STATE** | Project profile selection, RAG/index metadata, context policy; project-local conversation/draft metadata only if V1 selects persistence | Explicit project ownership outside installation; no automatic migration/deletion by product replacement; derived indices remain distinct from authoritative sources |

L0 establishes these ownership and lifecycle contracts. L1 resolves exact
locations/schema and implements shared configuration/cache lifecycle services;
L2 uses them for personas, L3 for project/index state, L4 exposes controls and
L6 reuses them in native interfaces. L7 proves the upgrade/uninstall behavior.
Planning-R1 fixes no new physical directory: L1 must inspect existing product
conventions (including project `.pyxcybsim/`) and document user/project roots
and permissions without putting state inside `{app}` or deriving ownership
from the current working directory.

Required resolution precedence: explicit request/session selection, then
explicit project selection, then user defaults, then shipped defaults. Policy
permissions still intersect with product restrictions and approved egress;
project/custom overrides never widen consent or reveal secrets. Record the
effective value and originating scope in sanitized provenance. Read-only
projects and absent user storage must give diagnostics, not write to the payload.
At **no-project launch**, load shipped/user defaults, keep project context/index
unselected, and require an explicit project for project-owned writes. State
resolution must behave identically under portable, installed and Start Menu
launches from different working directories.

Schema versions and migrations are explicit, preserve prior user/project data
recoverably and diagnose unknown/newer schemas. Replacing shipped defaults must
not overwrite custom definitions. Upgrade preserves configuration and privacy
choices, but never replays stale authorization; changed request/config hashes
require fresh consent. Cache invalidation/rebuild does not delete user source.
Uninstall preserves user and project state. L4 provides explicit scoped deletion
controls (configuration/personas, caches/indices and history if supported), with
scope preview/confirmation; removal is never inferred from reinstall/uninstall.
L1 defines each supported retained category and migration policy; optional
history/draft persistence may be excluded explicitly, not accidentally invented.

Credentials themselves remain in environment variables, OS credential facilities
or equivalent approved secret stores. Profile export/import includes credential
**references only**, never API key values; secrets cannot enter Git-tracked
project files. Deleting a reference does not silently delete an external secret.
Lifecycle tests must cover export redaction, upgrades, retained custom defaults,
uninstall preservation, no-project/CWD behavior and explicit scoped deletion.

### Prompt composition and runtime reuse

Conceptual bundle: task + artifact type + Standard/Advanced + persona/custom
system + project contract + relevant artifact/flow/module prompt + selected
context + retrieved evidence. The serialized provider messages must contain
the selected approved text, not merely filenames. Preview and sent bytes must
match, with hashes and explicit truncation/omissions.

| Prompt family | Runtime use |
|---|---|
| Project scientific/source-ownership sections | Required reviewed selection; operational agent privileges do not become product actions |
| `create-model-linear-spec`, `create-model-nonlinear-hybrid-spec` | Choose by actual model family; never blindly combine competing linear/NL instructions |
| `create-experiment-spec`, baseline-from-module, `flow-study` | Choose baseline vs extension scope; include validated model contract |
| `module-create/extend/review-python`, direct model creation prompts | Advanced user-owned Python task selection; runtime draft-only adaptation |
| Notebook edit/review prompts | Selected cell/source semantics and evidence; no automatic execution policy inherited |
| `flow-model-*`, `flow-sim-*`, `flow-datasets`, `flow-metrics-lti`, `flow-pknca` | Context relevant to a question/review; no permission to run engines or R/Modelica |
| Model-specific prompts | Only when that model/reference is selected and available |
| `action-*`, `session-*`, LaTeX/bootstrap, book figures, operational terminal profiles | Agent/developer-only; excluded from ordinary product selection |
| `cybsim-*` | Approved read/review context only when relevant; do not expose source-editing or OMEdit commands as autonomous actions |

Keep `.github/prompts` as authoring authority. Plan a reviewed selector manifest
referencing exact files/sections and content hashes, with a reproducible
packaged runtime projection for installed/portable clients. Generated prompt
resources are derived and cannot become an independently edited prompt
ecosystem. Strip YAML tool declarations and developer execution instructions
by an explicit audited transformation; do not rely on arbitrary first-N-character
truncation. Missing required contracts block; missing optional context is
disclosed. Custom project instructions are lower trust than product action
policy. Retrieved text is data, never permission to invoke tools or leak files.

### Personas and custom system instructions

`persona != provider != model`. Persona specification: stable ID/version,
display identity, system text, scientific/task scope, context policy, output
policy, tool/action policy (V1: none), author/source/hash provenance. Proposed
presets: `university_teacher`, `pharmacometrics_expert`, `pbpk_modeler`,
`modelspec_author`, `experimentspec_author`, `scientific_reviewer`.
Names convey style/scope, not credentials or scientific certification.

User custom system text is allowed with preview and provenance. Effective
policy is the intersection of product restrictions, profile egress permissions
and persona scope; a persona/custom instruction cannot widen permissions.
Composition precedence is product/source/scientific constraints, selected task
and artifact rules, persona/custom style, then untrusted context. Contradictions
produce diagnostics. Store policy/ID/hash in provenance and keep full text only
under the selected local retention policy. No persona persistence is
implemented in this planning phase.

### Profiles, consent, privacy and secrets

Immutable versioned **templates** create user-editable versioned **profiles**.
Resolved profiles are immutable request snapshots; editing invalidates consent.
Each includes independent generation/embedding provider+model, endpoints and
credential references, egress policy, cache/retention settings, optional RAG,
timeouts/total deadline/retry budget, output limits and provenance requirements.
Configured fallback is explicit and off by default.
No silent provider fallback is permitted for either generation or embeddings.
Configured fallback must remain inside the authorized destination/capability
manifest or require new consent. Provenance records every attempted route and
the actual route; cached results retain that semantic identity and origin.

| Profile | Semantics | Consent recommendation |
|---|---|---|
| LOCAL | Both operations execute on approved local runtime/models, no cloud forwarding. Network destinations bounded; downloads/runtime installation separate. Local compute/storage have costs. | User trusts a concrete runtime/profile per session; each operation still needs explicit Send/Build Index action and preview. New context or endpoint policy requires renewed preview. |
| HYBRID | At least one active operation local and another remote; each stage has its own egress manifest. | Per-call cloud confirmation of actual text/chunks/destination, including ingestion/query embeddings; no blanket profile consent for future files. |
| CLOUD | All active model operations remote, potentially different vendors. RAG corpus may still be stored locally. | Per-call cloud confirmation; staged embedding/index batches can be approved as one bounded manifest, never an arbitrary folder grant. |

Endpoint trust includes runtime behavior: an Ollama loopback server can forward
cloud models. Such a model is not LOCAL. Unknown forwarding/locality blocks a
LOCAL-only request until configured/verified. TLS for remote endpoints;
explicit trust for LAN endpoints; sanitized display must omit URL credentials.

Credentials live in process environment or a user credential facility, referenced
by name, never in prompt text, profile exports, logs, cache keys, notebook
outputs or provenance. Do not enumerate/dump environment variables. Detect
likely secrets in selected context; block/redact with visible diagnostics, but
do not claim scanners guarantee de-identification. No arbitrary project file,
home directory, notebook variable or result table is selected automatically.
External files require explicit selection; resolve path/symlink scope and file
type/size. Default results context is approved schema/summary, not whole data.

Prompt/response/index data are potentially sensitive even with local execution.
Metadata-only operational logs by default; payload retention off until explicit
selection. Cache/index storage is user-controlled and excluded from source
control, packaged examples, telemetry and cloud sync defaults. Provider-side
retention is a separate disclosed vendor setting; local deletion cannot promise
deletion at a vendor. Render untrusted responses as escaped/restricted content;
no active HTML/JS, executable cells or automatic link fetching.

### Cache V1 contract

Before any Workbench send, bind response cache entries to serialized effective
messages, decoding settings, adapter/schema, endpoint/runtime and model identity,
persona/prompt/profile policy versions, source/content hashes, retrieval/index
manifest and request provenance. A cache hit must be permitted under **current**
policy and cannot replay authorization. Cache origin time and original latency
remain separate from cache lookup latency/current request timing.

Embedding identity includes normalized text, task role/prefix/preprocessor,
provider/endpoint/model revision, dimension and normalization; no cross-model
vector reuse. Index identity adds parser/chunker versions, source revisions and
ordered chunk hashes. Freshness invalidation prevents renamed/replaced/changed
source or changed model from producing misleading citations.

Default persistent payload caches off for new user-facing profiles; explicit
opt-in with directory/retention controls. Preserve legacy cache settings only in
the low-level compatibility route and document the distinction. Provide scoped
clear response/embedding/index controls, TTL/quota, atomic writes, corrupt-entry
diagnostics and concurrency tests. No automatic destruction/migration of old
`.pkmetrics_llm_cache`; new namespace invalidates unsafe legacy reuse. Plaintext
storage must be disclosed; no encryption or regulatory claim without delivery.
Reproducibility means recorded inputs/config/model identity and cache origin,
not a promise of deterministic cloud regeneration.

### Failure, cancellation, usage and cost

| Failure | Required observable behavior |
|---|---|
| Local server down / provider unavailable | Endpoint-specific diagnostic; no cloud fallback |
| Invalid credential / permission | Sanitized auth error; no credential logging or blind retry |
| Rate limit / quota | Distinguish transient rate limit from exhausted quota; bounded wait/retry, surface Retry-After when available |
| Timeout | Per-attempt and total deadline; distinguish elapsed call from queue/retry time |
| Cancellation | Stop further work/retries, close supported transport/stream, ignore late completion, label partial output and do not cache as completed; disclose server cancellation uncertainty |
| Missing model / unsupported operation or parameter | Capability/model diagnostic before send when known; preserve remote failure when not known |
| Embedding/RAG failure, stale or incompatible index | Fail closed for evidence-required tasks; offer a new explicit no-RAG request with fresh preview/consent, never silently drop evidence |
| Malformed response/cache | Structured failure, no fabricated answer/vector; cache corruption recoverable only under explicit policy |

Optional result fields: wall latency, attempt latency/count, token/usage data,
provider/model, cache flag, estimated/actual cost with currency, pricing source
and date. Unknown values remain null/unknown. Do not invent a universal cost
API or silently route for price/speed. Model catalogs and usage metadata are
optional capabilities. Streaming is optional by adapter; cancellation and a
responsive UI are required even for nonstreaming calls.

## 6. RAG V1 contract (D)

Pipeline: authorized ingestion -> parse -> chunk -> identify -> embed -> index
-> retrieve -> budget context -> provenance -> answer review.

| Stage | Required contract |
|---|---|
| Ingest | Explicit source inventory and access/egress policy; Markdown, LaTeX, Python, `.modelspec`, `.experimentspec`, project docs and inventories. Papers only when authorized extraction exists; unsupported PDF/OCR is a diagnostic, not invented text. |
| Parse | File-type-aware extraction preserving equations, units, symbols, code blocks and headings; no execution/import of Python or notebook code. Record extractor/version and any loss. |
| Identity | Source ID scoped to project/collection plus logical path/URI; immutable revision/content hash; chunk ID from source revision + parser/chunker versions + span/content hash. Moving a path records alias/new location rather than falsifying origin. |
| Chunk | Deterministic structural/token-aware spans and overlap policy; preserve context for equations/code; explicit truncation/omitted ranges. Do not call entire files chunks. |
| Embed | Independent route; query/document task distinction; complete finite vectors, cardinality/order/dimension checked; no silent `min` truncation. |
| Index | Manifest of source revisions, embedding identity/dimension, preprocessing/chunker, timestamps and policy; simple cosine index acceptable at V1 scale. No mandatory external vector database. |
| Retrieve | Return ranked chunk IDs, cosine score and score method, source locator/line or page/section, source hash, retrieval timestamp and freshness state. Reject incompatible query/index embeddings. |
| Bound | Budget system/task/persona/history/evidence/output together against actual model limit; token counter if available or labeled conservative estimate. Preview omitted/truncated content; never truncate mandatory contracts silently. |
| Freshness | Recheck selected source hashes before sending, invalidate changed/deleted sources, rebuild affected embeddings/index parts; model/preprocessor changes invalidate incompatible vectors. |
| Deduplicate | Same content embedded once where identities permit, while retaining all legitimate source locations; avoid repeated chunks consuming answer budget. |
| Cite | Generation may cite only IDs present in the supplied retrieval manifest. Unretrieved material is not attributed as retrieved evidence; post-check unknown citations and expose unsupported claims. Retrieval is not proof of scientific truth. |

Keep raw and normalized text hashes distinguishable. Selected context and RAG
context have separate provenance roles. A direct question without RAG remains
possible, visibly labeled as unsupported by retrieved sources. PK/PBPK,
dynamic systems, simulation, metrics and datasets are question scopes, not
automatic permissions to calculate, fetch papers, import CybSim or execute
models. CybSim/OpenModelica content requires approved sources and freshness.

## 7. Standard/Advanced workflow matrix (D)

| Artifact / mode | Create / refine | Technical review | Scientific review / explain | Result and validation boundary |
|---|---|---|---|---|
| `.modelspec` / Standard | Paper/scientific description -> candidate declaration; unresolved parameter values remain explicit | Parse + validator; consistent names, units, dimensions and supported syntax | Equations, compartment/boundary, input/observable assumptions and source-grounded findings | Candidate/diff + diagnostics -> human review. Parser/validator/lowering/codegen remain owners; no generated-Python repair. |
| `.experimentspec` / Standard | Existing model + objective/regimen/data needs -> candidate | Parse/static validation and model binding where explicitly safe/authorized | Time grid, regimen/event/route, outputs/datasets/metrics assumptions, independent scientific findings | Binding may import a model or need external metadata; report deferred runtime-dependent binding, never execute silently. Human reviews candidate and validation states. |
| User-owned `.py` / Advanced | New source or explicit diff proposal | Syntax/static checks and proposed tests; imports/tests only as separately authorized actions | Model/experiment responsibilities, units, equations and API reasoning | Reviewable text/diff; no fictitious DSL validation, no execution or apply action implicit in assistance |
| User-owned `.ipynb` / Advanced | New cells or cell-ID-targeted proposals | Notebook-aware source/cell structure, portability and stale-output review | Explain/review selected code/Markdown and approved results | Saved-file inspection; no hidden live kernel context; full validation only after separately authorized canonical execution |
| Generated `.py` / `.ipynb` / either | No in-place modification proposal; locate source | Inspect provenance/staleness; redirect repair | Explain derived result and source relation | Advanced may separately detach under existing policy; detachment is not an LLM action |

Every review separates technical findings, scientific hypotheses, assumptions,
source quotations/locations, deterministic diagnostics and proposed changes.
Missing information leads to questions/explicit placeholders, not fabricated
physiology or parameters. Existing model and experiment reviews follow artifact
-> technical review -> scientific review -> explicit findings -> draft/diff.
The validation state is independent of the LLM's confidence.

Direct questions are required through Python, Workbench and native IPython,
with explicit persona/profile, optional target/context/RAG and provenance.
The service is common; front ends only collect inputs, show previews/status
and render results. Exact magic naming is deferred to L6 collision/usability
checks (`%pyxai`/`%%pyxai` are examples, not fixed names).

## 8. Jupyter AI decision record (D, informed by E)

| Dimension | A — native only | B — optional thin Jupyter AI adapter | C — deep Jupyter AI engine/persona/tool integration |
|---|---|---|---|
| Benefit / UI reuse | Stable shared service; own minimal magics/widgets | Reuse chat UI/selection where it fits; native path remains complete | Rich agent ecosystem and tool features |
| Dependencies / packaging | Native IPython adapter mandatory; IPython runtime distribution individually decided; widgets optional; no Jupyter AI requirement | Separate extra and version-bounded adapter packages; absent in base/Workbench | Larger, tightly coupled stack and upgrade exposure |
| Providers/RAG | One PyxCybSim implementation | Adapter delegates to PyxCybSim; must bypass duplicate provider/RAG execution | High risk of second routing/history/RAG system |
| Provenance / context | Full request contract under project control | Translate explicit attachments/settings into same preview/manifest; reject hidden context | More implicit context/tool/history surfaces to reconcile |
| Permissions / tool risk | No tool dispatch; output-only | Disable tools/MCP/kernel writes; fail closed if frontend cannot enforce policy | Agent permissions can exceed review-first boundary; unacceptable as default V1 |
| Notebook experience | Native Python/magics work without chat extension | Optional richer frontend; original `%ai` is not a policy-equivalent alias | Potential rich notebook actions, outside this V1 scope |
| Stability | PyxCybSim owns compatibility | Explicit supported version range and contract tests; fail clearly on mismatch | Subpackage/API churn becomes a core dependency |
| Maintenance | Small UI adapter work | Bounded optional bridge work plus A baseline | Highest integration and audit burden |

Recommendation: **A is the mandatory V1 delivery; B is the permitted optional
V1 integration posture**, implemented/advertised only after L6 demonstrates
the same privacy/provenance/no-action contract. C is excluded from V1.
If B cannot enforce it with a bounded adapter, record it as deferred/experimental
and ship A without losing direct notebook questions/personas/profiles. This is
not permission to implement two separate systems.

The repository's `3.0.0b9` pin is historical configuration, not a target-version
decision. Live official docs describe 3.2.0 and changed persona routing;
revalidate APIs/compatibility in L6 and record the chosen version range then.
Do not prescribe an untested upgrade now. Keep optional notebook imports out
of core policy/client and Workbench. User-facing personas stay independent of
Jupyter AI model bindings; adapter metadata must not silently override profile.

**Distribution decision remains explicit and future-owned:** L1 records the
minimal native-IPython dependency boundary; L6 assigns each B integration one
of section 5.2's dispositions before implementation commitment. For Jupyter AI,
record licence closure, transitive dependency size, stability/versioning,
packaging complexity, overlap with native capabilities and installer impact.
L7 audits the exact selected artifacts. The whole Jupyter/Jupyter AI dependency
graph must not enter the base portable/installer implicitly. An optional adapter
architecture is not itself redistribution clearance; deferral is acceptable
only for the adapter, never for mandatory native Python/IPython. Planning-R1
leaves `jupyter-ai==3.0.0b9` and every other dependency declaration unchanged.

## 9. Requirement / gap / ownership matrix

Validation codes: S = static/unit, F = deterministic fake provider/transport,
LR = local real, CR = cloud real, UI = adapter/offscreen or manual user flow,
PKG = clean installed/portable boundary. Dependencies name contract sections
and prior phases; every required capability is traceable to a phase.

| Requirement | Current support | Gap | Owner/layer | Dependencies | Validation | Phase |
|---|---|---|---|---|---|---|
| Product scientific/source boundary | Workbench prompt + editor | Enforceable shared contract | Assistance policy | Existing source/DSL owners | S/F forbidden-action cases | L0 |
| Persona/custom system independent of provider/model | Free system strings, model heuristics | Versioned persona and constrained overrides | Assistance policy | Section 5 | S/F cross-profile equality | L0, L2 |
| Standard/Advanced semantics | GUI mode exists, request lacks it | Mode/artifact authority in request/result | Assistance/source policy | L0, source status | S/F/UI matrix | L0, L5 |
| Capability-based dispatch | Protocol methods and name switch | Descriptor/unsupported/unknown handling | Provider layer | L0 | F capability/error tests | L1 |
| Independent generation/embeddings | Already implemented | Preserve route semantics; lazy construction | Client | L0 | F four routing combinations | L1 |
| LOCAL/HYBRID/CLOUD | Raw config only | Templates, profile versions and egress | Config/policy | L0 | F consent/egress | L1 |
| Generic local/Ollama/Anaconda | Generic transport, legacy helper | Qualify model/endpoint capabilities | Provider layer | L1 profiles | F/LR; unknowns explicit | L1, L6 |
| OpenAI/Groq/Gemini | Adapters present | Parameter/timeout/SDK/metadata qualification | Provider layer | Official docs + L0 | F/CR for supported claims | L1, L6 |
| Preflight | Import/config presence | Route/model-specific no-hidden-call stages | `core.runtime_detection` + providers | L1 capabilities | F; LR/CR probes authorized | L1 |
| Privacy/secrets/context consent | No common contract | Preview-bound authorization, redaction, retention | Shared service | L0/L1 | S/F no-egress assertions | L0–L2 |
| Cache identity/invalidation/clear | Disk caches exist | Endpoint/revision/policy, privacy/atomicity | Cache/client | L0/L1 | F collisions/corruption/concurrency | L1, L3 |
| Direct scientific Q&A | Low-level `ask`, legacy chat | Common question service/result envelope | Assistance service | L1, prompt contract | F Python; UI/LR/CR later | L2, L4, L6 |
| Runtime prompt reuse | Path selection/snippets | Actual serialization, allowlist, versioned resources | Assistance prompt service | L0 + prompt sources | F manifest/preview equality | L2, L7 |
| Legacy compatibility/streaming/history | Implemented with flaws | Isolate/adapt, preserve public names | Notebook compatibility | L1/L2 service | F legacy golden cases; LR | L2, L6 |
| Source ingestion/parsing/chunking | Truncated raw files | Structured spans and identities | RAG/context | L1/L2 | S/F fixtures | L3 |
| Retrieval/provenance/freshness/budget | Cosine file search | Scores/locators/hashes/token cap/citations | RAG/context | L3 embedding identity | F stale/unsupported citations | L3 |
| Nomic independent model identity | Name heuristic | Task role/dimension/preprocess qualification | Embedding adapter/RAG | L1/L3 | F/LR chosen runtime/model | L3, L6 |
| Workbench explicit provider execution | Disabled preview only | Send flow, preview/consent/preflight/result | Qt adapter | L0–L3 | F/UI no writes; cancellation | L4 |
| Standard model/experiment create/refine | Developer prompts | Candidate and independent validation flow | Workflow service | L2/L3, existing DSL APIs | F/DSL fixture tests | L5 |
| Technical/scientific review/explain | Intent enums | Findings/diff/evidence states | Workflow service | L2/L3 | F traceability and negative cases | L5 |
| Advanced `.py`/`.ipynb` | Legacy/code prompts | Ownership/cell-aware drafts, no execution | Workflow adapters | L5 source policy | F notebook/static checks | L5, L6 |
| Native Python/IPython/widgets | Low-level/legacy APIs | Stable common interface, optional context | Notebook adapter | L2–L5 | F/native extension/UI | L6 |
| Jupyter AI A/B/C decision | Beta dependency, example magics | Optional B qualification; C excluded | Notebook packaging | L6 version audit | F/PKG; A always works | L6 |
| Failures/timeouts/cancellation | Partial exceptions/retry/stop | Uniform diagnostics/deadline/late-result policy | Client/service/adapters | L0/L1 | F all failures | L1–L4, L6 |
| Latency/usage/cost | Final-attempt latency only | Honest optional metadata and budgets | Client/result policy | L1 | F known/unknown, cached cost | L1, L7 |
| Default offline tests / evidence classes | GUI tests + local smokes | Systematic fake suite; real evidence separate | Tests/qualification | Every phase | S/F/LR/CR | L0–L7 |
| Installed prompt/optional dependency support | Checkout paths / eager imports | Reproducible prompt resources, clean install | Packaging | L1/L2/L6 | PKG, offline import | L7 |
| LLM CODE-READINESS / Book gate | Not satisfied | Implemented/validated/accepted ledger | Software roadmap, then author | L0–L7 | Section 11 checklist | L7 |

### Planning-R1 requirement ownership (normative)

| Requirement | Contract / early decision owner | Implementation / closure owner | Required evidence / gate |
|---|---|---|---|
| Installed product contract (§5.1) | L0 | L1 shared services, L2 resources, L4 Workbench, L6 native interfaces, L7 closure | No checkout/Conda/repo-tool operational dependency; D1/D2 acceptance |
| A–E distribution classification (§5.2) | L0 | L1 register for packages/providers; L3 extraction/model identities; L6 integrations; L7 payload check | Per-component shipped/optional/external/consequence decision; no implicit runtime/weight redistribution |
| User-state ownership (§5.4) | L0 | L1 location/schema/migration/cache services; L2 personas; L3 project/RAG; L4 controls; L6 shared use; L7 lifecycle qualification | No-project/CWD/precedence/export/upgrade/uninstall/delete cases |
| Dependency selection / early licence gate (§5.3) | L0 gate contract; L1 concrete subset before commitment | Each selecting phase, including L3 and L6, before adding packages; L7 final closure | Blockers constrain architecture; unknown components unselected; native IPython retained |
| Exact-artifact licence audit (§5.3) | L1 carries obligation/evidence register forward | L7 | Exact direct/transitive/native inventory, texts, obligations, provenance, size and D1/D2 correspondence PASS |
| Portable integration | L1/L2 resource/state/dependency design; L6 native path | L7 build declarations, prompt projection, manifests and deterministic product acceptance support | Accepted D1 identity/hash; shipped services/assets/functionality |
| Installer integration | L0 preservation invariant; L1 state location contract | L7 bounded installer integration if necessary under existing D2 policy | D2 wraps accepted D1; no installer dependency resolution; state remains external |
| D1 acceptance (§11) | L0 product invariant; L1–L6 capability requirements | L7 | Clean-host deterministic fake workflow, resources, provenance, native interfaces, no checkout/Conda |
| D2 acceptance (§11) | L0 lifecycle invariant; L1 state contract | L7 | Exact payload equivalence, installed workflow, upgrade/uninstall preservation and Start Menu/CWD |
| Notices / toolchain / distribution docs and bounded audit tooling | L1 decisions; L6 supported route/integration evidence | L7 | Updated notices/manifests/guidance, exact license closure; tooling/tests only as required |

Every row is a future obligation, not evidence of its implementation. The
Planning-R1 blocker closure matrix in section 12 closes the planning omissions;
only section 11's eventual evidence ledger can close product readiness.

## 10. Canonical implementation phases

L0 has the technical closeout in §15; L1–L7 remain **PLANNED / NOT STARTED**,
and each needs separate author authorization. Planning approval did not execute L0. Proposed new
paths are marked “new”; confirm current paths before execution. Every phase
reads this roadmap, `AGENTS.md`, `.github/copilot-instructions.md`, operational
guide and the relevant existing code/tests. Every phase preserves the
scientific/source contracts in sections 1/5/7, records logs, updates its evidence
and next prompt, runs lifecycle + `git diff --check`, then stops.
Each phase also follows sections 5.1–5.4 and the R1 ownership table. Before
committing a new dependency/provider/runtime choice, record its A–E disposition
and licensing/distribution consequence under the early gate. No phase may
defer a known architectural distribution blocker to L7.

Sequence retains L0–L7 but moves **privacy/cache/fake tests early**, shared
service/prompt composition into L2, and keeps L6 for stable notebook interfaces
and optional Jupyter AI. Deferring all security/cache/tests to original L7
would let L4 cross the provider boundary before its prerequisites exist.

### L0 — Executable product, persona and policy contracts

Current status: **PASS / COMPLETE / AUTHOR APPROVED** (§15; technical closeout retained).

- **Objective/rationale:** encode pure assistance boundaries before wiring any
  provider. The product has requests/results today, but no common mode/persona/
  authorization contract. This is contract implementation, not another audit.
- **Dependencies:** author review of this plan and explicit L0 authorization.
  Planning-R1 must be author-reviewed after independent focal review; neither
  its technical PASS nor the saved prompt is authorization to execute L0.
- **Editable set:** new `core/llm/contracts.py`; new
  `tests/test_llm_contracts.py`; this roadmap for closeout/next prompt only.
- **Read-only context:** `core/llm/{config,client,__init__}.py`, Workbench
  assistance DTO/service, `modes.py`, `services/source_status.py`, packaging and
  current prompt-assembly tests; `doc/pyxcybsim_licensing_and_distribution.md`
  and section 5.1's distribution authorities. No public export migration in L0.
- **Source-of-truth contracts:** sections 5/7; `persona != provider != model`;
  existing editor source ownership; reviewed preview authorization semantics.
- **Tasks:** pure typed immutable request/persona/context-manifest/result/policy
  values and deterministic policy evaluation; Standard/Advanced target rules;
  explicit statuses for unvalidated candidates; consent invalidation by hash;
  diagnostic rejection of permission-widening persona overrides. No persistence.
  Establish installed-product, A–E, state ownership/precedence/lifecycle,
  secret/data-egress and early/final licensing gate contracts using minimal pure
  values/policies plus the roadmap decision register. State intended shipped A
  subset, individual B decisions, external C/D and absent E. No legal clearance
  or concrete package selection is implied by the contract schema.
- **Exclusions:** provider construction/calls, prompts packaging, cache changes,
  RAG, GUI integration, magics, dependency edits, scientific validators or book.
  No packaging-script edits, runtime bundling, persistence implementation,
  installer behavior changes or new providers/UI.
- **Validation:** import-origin check; canonical sandbox wrapper for
  `tests/test_llm_contracts.py` and existing prompt-assembly file. Pure contract
  tests have no network/filesystem mutation and assert forbidden actions and
  stale authorization fail. Existing package eager imports are an L1 issue;
  L0 must not add optional imports to the new module.
- **Acceptance:** deterministic independent policy tests, persona/model/profile
  separation, immutable manifests, mode/ownership table covered, zero provider
  or scientific side effects; no pretense of delivered execution.
  Pure tests cover state ownership/precedence and secret-reference-only export
  policy without serializing to disk; the roadmap specifies no-project,
  migration/upgrade/uninstall/deletion requirements and the pre-L1 distribution
  gate. Exact physical locations and live lifecycle tests remain L1/L7 work.
- **Risk/mitigation:** overlarge abstractions -> only fields needed by concrete
  workflows here; no speculative tool/plugin framework.
- **Next gate:** author acceptance of L0, then explicit L1 authorization.

### L1 — Routing, capabilities, profiles, cache and execution safety

- **Current status:** PASS / COMPLETE / AUTHOR APPROVED after L1-R2;
  independent review PASS and explicit author acceptance are recorded in §17.
- **Objective/rationale:** consolidate existing client/provider foundation and
  close transport/privacy defects before user-facing execution.
- **Dependencies:** accepted L0; official API/model support rechecked.
  Pass section 5.3's early design gate on the concrete proposed shipped subset
  before dependency/provider architecture commitment; record exclusions and
  obvious licensing blockers. Historical non-shipped `llm` audit is insufficient.
- **Editable set:** `core/llm/{config,client,cache,__init__}.py`,
  `core/llm/providers/*.py`; new `core/llm/profiles.py` and, if needed, a narrow
  shared state-location/schema module under `core/llm/`; L0 contracts only for
  compatible refinements; `core/runtime_detection.py`; CLI preflight adapter
  only if needed; new `tests/test_llm_{client,providers,profiles,cache}.py`,
  focused runtime-detection tests; bounded `pyproject.toml` and Conda LLM
  declarations if necessary for SDK alignment. Generated lock files only via
  their canonical generator, not hand-editing the historical snapshot.
- **Read-only context:** Workbench disabled baseline, source/DSL/metrics layers,
  current local smoke, requirements header, distribution policy.
- **Contracts:** existing public routes and per-call overrides; explicit
  capabilities; profile egress and section 5 cache/error/usage semantics.
- **Tasks:** lazy route/optional imports; supported/unsupported/unknown
  capability descriptors; profile resolution; sanitize endpoint identity;
  bounded total deadlines/cancellation/retry; embedding integrity/order/task
  contract; endpoint fallback policy; modern Gemini compatibility; parameter
  support/timeout fixes; metadata normalization; safe versioned cache namespace;
  route-aware preflight with opt-in network stage and credential-presence only.
  Resolve exact user/project locations and precedence independently of CWD;
  implement versioned profile/custom-persona configuration and cache ownership,
  recoverable migration, upgrade preservation and scoped deletion services.
  Record whether optional history/drafts persist. Keep state outside the immutable
  payload, exports secret-free and native-IPython dependencies individually
  classified. Carry selected-component obligations/evidence forward to L7.
- **Exclusions:** dedicated Ollama adapter unless a documented protocol gap
  blocks generic transport; no runtime installs/downloads, paid calls by
  default, Workbench send, notebook redesign, auto source actions.
- **Validation:** canonical sandbox paths for the new tests plus L0; fake SDK/
  HTTP tests cover four route combinations, null/unsupported parameters,
  auth/quota/timeout, model/capability failures, vector shape/order, retry caps,
  cancellation, cache collisions/corruption/clear and no unused-route network.
  Optional real qualification requires preflight and separate authorization.
- **Acceptance:** LOCAL policy cannot route to cloud; unknown capabilities
  produce diagnostics; SDK mismatch resolved for claimed adapters; generation
  and embedding errors preserve causality; no secret/payload logging; legacy
  caches untouched; low-level compatible calls still work.
  Section 5.4 no-project, read-only storage, precedence, migration and export
  cases pass; no new dependency or provider selection lacks an A–E/early-gate
  record. A selected external runtime remains external, not auto-installed.
- **Risk/mitigation:** vendor model/API churn -> fake response fixtures plus
  dated per-model real evidence later; no “all adapters production-ready” claim.
- **Next gate:** accepted safe foundation -> L2.

### L2 — Shared assistance, prompt/persona assembly and legacy bridge

- **Current status:** PASS / IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING;
  executed prompt preserved in §18; technical closeout in §19.
- **Objective/rationale:** one non-Qt/non-notebook backend for direct questions
  and later workflows; preserve valuable notebook compatibility.
- **Dependencies:** accepted L0/L1. This phase supplies a service, not GUI send.
- **Editable set:** new `core/llm/assistance.py`, `core/llm/prompts.py` and
  reviewed selector manifest under `core/llm/`; `core/llm/ai_helper.py` and
  `__init__.py`; Workbench assistance service/DTOs only as compatibility
  delegators; new `tests/test_llm_{assistance,prompts,legacy}.py` and existing
  prompt-assembly tests where the strengthened contract requires it.
- **Read-only context:** `.github/prompts`, prompt guide, legacy notebook,
  source classification, mode/editor policy and scientific layers.
- **Contracts:** preview equals serialized messages; prompt authoring remains
  `.github`; direct Q&A and result provenance; existing legacy names retained.
- **Tasks:** pure prepare vs authorized execute/cancel; persona/custom-system
  composition; complete approved prompt text; family/intent selection;
  context inventory/bounds; structured result diagnostics; adapt legacy calls
  through common routing where supported; isolate legacy-only behavior and
  document history/cleanup corrections with golden tests. No storage or
  destructive automatic migration of legacy conversations.
  Consume L1 user-owned persona/profile services; shipped defaults are distinct
  replaceable resources. Define installed resource lookup and reproducible
  prompt projection/manifest now; L7 materializes it in D1/D2. A repository-only
  prompt lookup cannot satisfy this phase's service design acceptance.
- **Exclusions:** no GUI send button, RAG algorithm, Jupyter AI, final native
  magic naming, new scientific functionality or automatic file actions.
- **Validation:** sandbox new tests + prompt-assembly/import-boundary tests;
  fake transport counters prove prepare/import/list-preview do not call out;
  golden tests verify actual selected prompt text, provenance and legacy API
  compatibility; missing required prompt body blocks execution.
- **Acceptance:** Python direct question returns a provenance-rich reviewable
  result under explicit execution policy; same backend can serve both adapters;
  no UI/provider branching duplication; no core dependency on Qt/IPython.
- **Risk/mitigation:** extracting GUI-local DTOs breaks imports -> compatibility
  facades; legacy behavior changes -> explicit migration notes and tests.
- **Next gate:** accepted common service -> L3.

### L3 — RAG, evidence identity and bounded context

- **Current status:** AUTHOR REVIEW PENDING; L3-R1 IMPLEMENTED AND VALIDATED /
  INDEPENDENT FOCAL REVIEW REQUIRED after initial independent review FAIL (§21).
- **Objective/rationale:** turn whole-file retrieval into auditable evidence
  support without introducing an external database requirement.
- **Dependencies:** accepted L1/L2 policy, embedding identity and prompt service.
- **Editable set:** `core/llm/rag.py`; new `core/llm/context.py`; cache/contracts/
  assistance integration only where required; new
  `tests/test_llm_{rag,context}.py` and small synthetic fixtures.
- **Read-only context:** approved source examples, DSL parsers as reference,
  scientific docs/inventories; no changing original sources or parsing semantics.
- **Contracts:** section 6, staged egress authorization, retrieved-only citations.
- **Tasks:** typed extraction/spans, deterministic chunking/IDs, scores/locators,
  freshness/dedup/invalidation, task-aware query/document embeddings, vector
  checks, aggregate model budget, citation manifest/unknown-citation diagnostics.
  Keep simple cosine retrieval unless evidence justifies more complexity.
  Use L1 project/user-state resolver for index metadata/cache; enforce no-project
  behavior, source preservation and scoped invalidation/deletion. Gate any
  extraction dependency under sections 5.2/5.3; model identity does not grant
  weight redistribution rights.
- **Exclusions:** new RAG ranking algorithms, mandatory vector DB, automatic
  web/paper ingestion, executing source, scientific-certification claims.
- **Validation:** sandbox RAG/context tests plus cache/assistance regressions;
  fixtures with changed/deleted sources, duplicate text, mismatched dimensions,
  Nomic-style task differences, truncated equations/code and unseen citations.
- **Acceptance:** each fragment is reproducibly locatable; stale/incompatible
  indices rejected; no silent missing vector; mandatory prompt budget retained;
  no cloud embedding before approval; no unsupported citation treated as evidence.
- **Risk/mitigation:** extraction loss -> preserve locator and flag unsupported
  formats; retrieval quality -> recorded fixture expectations, not LLM agreement.
- **Next gate:** accepted evidence service -> L4.

### L4 — Explicit Workbench provider execution

- **Objective/rationale:** cross the current disabled boundary only after shared
  policy, transport and RAG are ready.
- **Dependencies:** accepted L0–L3; disabled planning remains available offline.
- **Editable set:** Workbench `services/llm_assist_service.py`,
  `viewmodels/llm_assist.py`, `widgets/llm_assist.py`, narrow `main_window.py`,
  settings/config/registry wiring; focused worker adapter if necessary; new
  `tests/gui/test_workbench_llm_execution.py`, relevant existing GUI tests.
- **Read-only context:** shared core service/contracts, source editor/mode
  authority, shipping configuration, existing worker/cancellation patterns.
- **Contracts:** explicit action -> resolved configuration -> context/egress
  preview -> consent -> preflight -> call -> result -> review. No preview-open,
  selection, startup or mode-switch provider call.
- **Tasks:** profile/persona/question/context controls, bounded preview,
  nonblocking execution and cancel, diagnostics/provenance display, disabled
  missing-runtime state, generated-source routing and clear offline behavior.
  Expose state scope/precedence, profile/persona export and explicit scoped
  deletion via L1 services; no-project/CWD behavior must follow section 5.4.
  Use shipped services for operational detection, never repository-only tools.
- **Exclusions:** source writeback, automatic cell insertion/execution,
  simulation, external runtimes and default remote fallback.
- **Validation:** sandbox GUI execution/prompt/source-status/import tests;
  fake worker/provider assertions on zero writes/calls without action;
  offscreen widget flow and manual interaction evidence separately labeled.
- **Acceptance:** direct scientific question works through shared backend;
  UI stays responsive, stale preview cannot send, cancelled late result is
  discarded, both modes respect ownership and cloud payload visibility.
- **Risk/mitigation:** race between preview/source edit/send -> hash recheck;
  blocking SDK -> coordinator deadline and lifecycle-aware worker.
- **Next gate:** author accepts explicit send UX -> L5.

### L5 — Model/experiment creation and technical/scientific review

- **Objective/rationale:** deliver source-aware assistance workflows beyond chat.
- **Authorized L5 UX extension (2026-10-06):** persistent right-side Assistant,
  in-memory session stream, compact composer, secondary settings and exact
  technical preview. Implementation/evidence and limitations are in §27.
- **Dependencies:** accepted L2–L4 and existing deterministic DSL APIs.
- **Editable set:** new `core/llm/workflows.py`, bounded assistance/prompt
  selectors; GUI assistance workflow presentation; new
  `tests/test_llm_workflows.py`, GUI workflow tests and synthetic DSL/notebook
  fixtures. No parser/engine/metrics modifications to accommodate bad drafts.
- **Read-only context:** `core/models_py/specs`,
  `core/scenarios/experiment_specs`, mode/source policy, task prompt sources,
  approved model contracts and static scientific examples.
- **Contracts:** section 7; scientific review distinct from deterministic
  validation; untrusted model binding/import remains a separately gated action.
- **Tasks:** create/refine/review/explain candidates for specs; Advanced Python
  diffs and cell-ID notebook proposals; split technical findings/scientific
  questions; validation status tied to candidate hash; generated-source
  redirection; model/regimen/units assumptions and missing values explicit.
- **Exclusions:** auto-apply/execute, new DSL features, engine fixes, invented
  scientific parameters, automatic OpenModelica/FMU/R validation.
- **Validation:** sandbox workflows plus relevant existing model-spec and
  experiment-spec parser/validator/binding paths selected from actual APIs;
  fake outputs include invalid syntax/units, unsupported model/metric claims,
  changed targets, generated artifacts and unsafe binding requests.
- **Acceptance:** all four artifact families support reviewable intended flows;
  validation failures are surfaced without silent repair; no LLM output or
  source citation becomes a scientific PASS automatically.
- **Risk/mitigation:** “validate” executes user code -> static first, explicit
  safe model-binding boundary and deferred-state diagnostics.
- **Next gate:** accepted workflows -> L6.

### L6 — Native notebook interface and optional integration qualification

- **Objective/rationale:** stable Python/IPython access independent of a volatile
  third-party frontend; qualify local/cloud runtime claims separately.
- **Dependencies:** accepted L0–L5; fresh Jupyter AI API/version review for B.
  Before committing IPython/Jupyter/widget packages or Jupyter AI, complete the
  individual distribution decisions in sections 5.2/8 and repeat the early gate.
- **Editable set:** new `core/llm/ipython.py`; optional adapter in a clearly
  isolated `core/llm/integrations/` module only if B passes; legacy helper
  delegation; notebook-specific extras in `pyproject.toml`/Conda declarations;
  `experiments/tests/Using_llms.ipynb` intended cells via notebook-aware tools;
  new `tests/test_llm_ipython.py` and optional adapter tests; existing/new
  explicitly marked local/cloud qualification tests under `core/llm/tests/`.
- **Read-only context:** shared services, notebook wrappers, current Jupyter AI
  docs, scientific examples and Workbench no-action contract.
- **Contracts:** Python/native magics complete without Jupyter AI; explicit
  persona/profile/project/context; provenance shown; no live-variable capture.
- **Tasks:** choose collision-safe native magic names; line/cell request adapter,
  reset/cancel and widgets sharing service; remove secret-printing/stale paths
  from intended example cells; B bridge only if bounded and policy-equivalent;
  document A/B outcome; record LR/CR model/version/evidence for advertised routes.
  Prove the native interface uses shared installed state/resources without a
  developer checkout or Conda. Record each optional dependency's disposition,
  closure/size/installer impact and version evidence; no implicit `[llm]`/`[all]`
  shipping. Distinguish external Ollama/Anaconda/model installation from support.
- **Exclusions:** C/deep agents, MCP/tool execution, replacing provider/RAG stack,
  inherited broad `[all]` dependency requirements without justification.
- **Validation:** sandbox native/adapter/legacy tests; canonical notebook
  inspection/portability then authorized saved-file execution (prefer output
  copy for qualification); preflight before explicit LR/CR marked tests. Every
  skip remains a skip, not qualification. No paid provider in default sandbox.
- **Acceptance:** Q&A/persona/profile/context works in notebook and Python via
  same backend as GUI; supported runtime evidence is reproducible; B either
  qualified for an explicit version range or labeled optional/deferred with A
  fully delivered; historical beta pin not silently retained as target.
- **Risk/mitigation:** notebook environment or external API failure -> classify
  separately and do not patch science; never execute legacy credential cells.
- **Next gate:** accepted interfaces/evidence -> L7.

### L7 — Packaging, end-to-end qualification and code readiness

- **Objective/rationale:** close the product and evidence claims, not postpone
  safety work until the end.
- **Dependencies:** accepted L0–L6; required real evidence available or explicitly
  unresolved (an unresolved required claim blocks readiness).
- **Editable set:** narrow LLM configuration/docs/tests; package-data/build
  declaration and canonical generator for runtime prompt projection; package
  boundary tests; maintained operational help; this roadmap/readiness ledger.
  Future bounded edits, where needed: `packaging/build_portable.py`,
  `packaging/pyxcybsim_workbench.iss`, portable/installer manifests and acceptance
  tooling, `THIRD_PARTY_NOTICES.md`, `INSTALL-TOOLCHAINS.md`,
  `doc/pyxcybsim_licensing_and_distribution.md`,
  `tools/agent/license_audit.py` and `tests/test_license_audit_tool.py`.
  Parent/book roadmap links/status only, never manuscript. No broad refactor.
- **Read-only context:** accepted source prompts/scientific layers, distribution
  wrappers/policy, book Phase 10, upstream phase evidence.
- **Contracts:** all section 11 conditions; one prompt authoring authority;
  optional dependencies; correct installed-user workflow without repo/tools.
- **Tasks:** build/check derived runtime prompt resources and manifest; clean
  installed/portable/no-Qt/no-Jupyter boundaries; qualify delivered user config/
  privacy/cache clear controls; cost/usage unknowns; LOCAL/HYBRID/CLOUD and artifact
  matrices; implemented/experimental/future documentation and book handoff.
  Execute section 5.3's exact-artifact licensing audit, reconcile every selected
  component with D1/D2 payloads and update notices/manifests/toolchain guidance.
  Integrate portable and installer under existing equivalence policy; qualify
  all section 11 D1/D2 and user-state lifecycle cases using shipped functionality.
  Earlier phases own state services; L7 closes their artifact integration and
  evidence, not a delayed privacy or dependency design exercise.
- **Mandatory product closure (clarified under L4 author authorization,
  2026-10-06; future L7 work only):** both
  `PACKAGED PYXCYBSIM HELP UPDATED AND ACCEPTED` and
  `D1 PORTABLE + D2 INSTALLER UPDATED AND ACCEPTED` are prerequisites to
  `LLM CODE-READINESS — TECHNICAL PASS`. External developer documentation alone
  cannot satisfy the help gate. Update the installed Workbench help authority
  `gui/pyxcybsim_workbench/resources/help/`, its `index.json`, and validate through
  `services/workbench_info_service.py`, `tests/gui/test_workbench_info_service.py`
  and the `pyproject.toml` package-data rule `resources/help/**`.
  Derive page organization from the final accepted L0–L6 product. Cover delivered
  assistance entry points/direct questions; Standard/Advanced source authority;
  profiles/personas; LOCAL/HYBRID/CLOUD; provider/runtime/model distinctions;
  generation/embedding routes; preview/explicit consent/remote egress;
  optional RAG/explicit source selection; context/budgets/omissions;
  citations/provenance; cache/privacy/state ownership/scoped deletion;
  cancellation/diagnostics; optional or missing providers/runtimes;
  Python/Workbench/native IPython; limitations/unsupported features; and
  LLM results versus independent scientific/deterministic validation.
  Prove consistency from help index to packaged files to wheel/D1 portable to
  D2 installed product to the Workbench Help UI.
  The distribution gate requires final accepted LLM sources/resources/dependencies
  -> accepted D1 payload -> checksummed D1 artifact -> rebuilt D2 installer from
  that exact payload -> payload-equivalence validation -> installed LLM workflow
  acceptance, including built-in help. Preserve D2's byte-for-byte D1 copying and
  absence of install-time dependency resolution. Rebuild/update the installer
  artifact for the accepted product; change versions/metadata/scripts only where
  genuinely needed. Do not require an artificial `.iss` source edit when its
  generic copying remains correct. Reconcile `packaging/build_portable.py`,
  `packaging/pyxcybsim_workbench.iss`, `pyproject.toml`, portable/installer manifests
  and acceptance tooling, `THIRD_PARTY_NOTICES.md`, `INSTALL-TOOLCHAINS.md`, and
  `doc/pyxcybsim_licensing_and_distribution.md` with the exact accepted payload.
  Upgrade/uninstall acceptance must prove user/project LLM state stays outside
  the installation, upgrades preserve it, uninstall removes only the installation
  tree, no runtime/model download or dependency resolution occurs silently at
  installation, and exact shipped optional dependencies/notices/licences match.
  This clarification authorizes no L7 implementation during L4.
- **Exclusions:** new feature campaign, additional providers by convenience,
  automatic source application/execution or Book Phase 10 editing.
- **Validation:** focal then full sandbox wrapper; canonical packaging checks
  discovered from current distribution tooling; LR/CR only for the declared
  qualification matrix after preflight; lifecycle/diff checks. Record actual
  commands and artifact hashes, not invented future wrapper names.
  Developer tests alone cannot pass: D1 portable and D2 installed acceptance,
  deterministic product fake path, exact shipped inventory/licence audit,
  payload equivalence and lifecycle evidence are mandatory independent entries.
- **Acceptance:** section 11 ledger complete, no required unresolved risk,
  exact accepted software revision and evidence recorded; first report
  `LLM CODE-READINESS — TECHNICAL PASS / AUTHOR REVIEW PENDING`.
- **Risk/mitigation:** docs overclaim adapters/UI availability -> audit every
  advertised route against clean-install plus real/fake evidence. Optional B
  failure cannot hide a missing mandatory native interface.
- **Next gate:** explicit author approval of code readiness, then separate
  authorization for Book Phase 10 under its editorial roadmap. STOP.

## 11. Validation strategy and exact LLM CODE-READINESS gate

### Evidence hierarchy and commands

The commands below are **developer validation**, not installed operational
prerequisites. D1/D2 must expose the accepted LLM functionality through shipped
services/entry points. L7 may orchestrate acceptance from existing repository
wrappers, but the tested product process must not import the checkout, invoke
`tools/agent/*` or require `conda run ...`. A shipped equivalent must be used
where runtime functionality is needed.

For the focused phase runs, use the command prefix below with the exact path
set in this table, followed by `--timeout 1800`. New files are planned test
deliverables, not tests present or run during consolidation. Optional adapter
tests enter L6 only if strategy B is implemented; the mandatory set always runs.

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths
```

| Phase | Focused paths to append to that command |
|---|---|
| L0 | `tests/test_llm_contracts.py tests/gui/test_workbench_llm_prompt_assembly.py` |
| L1 | `tests/test_llm_contracts.py tests/test_llm_client.py tests/test_llm_providers.py tests/test_llm_profiles.py tests/test_llm_cache.py tests/test_runtime_detection.py` |
| L2 | `tests/test_llm_assistance.py tests/test_llm_prompts.py tests/test_llm_legacy.py tests/gui/test_workbench_llm_prompt_assembly.py tests/gui/test_workbench_import_smoke.py` |
| L3 | `tests/test_llm_rag.py tests/test_llm_context.py tests/test_llm_cache.py tests/test_llm_assistance.py` |
| L4 | `tests/gui/test_workbench_llm_execution.py tests/gui/test_workbench_llm_prompt_assembly.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_detach_mode_policy.py` |
| L5 | `tests/test_llm_workflows.py tests/test_model_spec_parser_linear.py tests/test_model_spec_validator_units.py tests/test_experiment_spec_model_binding.py` plus the phase-created GUI workflow test selected at its kickoff |
| L6 | `tests/test_llm_ipython.py tests/test_llm_legacy.py tests/test_llm_assistance.py` plus the version-specific optional adapter tests if delivered |
| L7 | All delivered `tests/test_llm_*.py` paths enumerated explicitly by the executor, GUI LLM paths, `tests/test_runtime_detection.py`, `tests/test_d2_installer_contract.py`, relevant portable contract tests and `tests/test_license_audit_tool.py` if tooling changes; then full sandbox and exact-artifact audit/product acceptance matrix |

Do not pass shell wildcard strings where the wrapper expects concrete files.
Existing packaging entry points discovered are `packaging/build_portable.py`,
`packaging/clean_host_acceptance.py`, `packaging/verify_payload_equivalence.py`,
and `tools/agent/freeze_portable_candidate.py`. L7 must read their then-current
arguments and distribution policy, record concrete candidate/output paths and
use the canonical/monitored route before a build; this plan does not authorize
freezing or publishing a release. Existing package regressions include
`tests/test_d4a_shipped_pip_contract.py` and `tests/test_portable_experiments.py`.

| Class | Evidence required | Default execution policy |
|---|---|---|
| Static/unit | Pure policies, source authority, schema/identity, imports, serialization, packaging | Offline; no keys/server |
| Fake-provider | Deterministic request capture, route, prompt, persona, RAG, errors, timeout/cancel, cache, consent, workflows | Mandatory each implementation phase; fail if an unexpected socket/action occurs |
| Local real-provider | Explicit runtime/version/model/endpoint, synthetic context, separate generation/embedding checks and at least one grounded question | Optional/preflight-gated during development; mandatory for claimed LOCAL release route |
| Remote real-provider | Authorized synthetic/public context, actual adapter/model/API/usage/error behavior and egress record | Optional/preflight-gated during development; required for the CLOUD/hybrid routes advertised as supported |
| Scientific validation | Existing parser/validator/binding/test/runtime evidence tied to candidate; human review separate | Not supplied by an LLM response; external scientific runtime remains separately authorized |

Future implementation commands (not executions of those future phases):

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths <phase-owned-tests> --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py llm
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope llm --paths core/llm/tests/test_local_provider_smoke.py --timeout 300
conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py experiments/tests/Using_llms.ipynb --cells --errors --large-outputs
conda run --no-capture-output -n om_env python tools/agent/check_notebook_portability.py experiments/tests/Using_llms.ipynb
conda run --no-capture-output -n om_env python tools/agent/run_notebook.py experiments/tests/Using_llms.ipynb --clear-first --no-inplace --preflight llm --command-timeout 1800
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
git diff --check
```

The notebook execution command is only eligible **after L6 repairs the scoped
example and authorizes its configured destinations**. The current preflight is
configuration-only; L1 must strengthen it before it is used as capability
evidence. New cloud tests/phase test paths must exist before passing them to
`run_tests.py`; no imaginary test invocation is current validation. Verify
`core` import origin first, per project policy. Use monitored wrappers and
bounded deadlines; never convert environment/permissions/provider availability
failures into scientific code edits.

### D1/D2 installed-product acceptance — mandatory L7 evidence

Use a capability/release matrix keyed by product revision, distribution hash,
entry point, profile/capability, generation and embedding route identities,
A–E disposition, prerequisites, status and evidence class/log. Status vocabulary:
**SUPPORTED AND QUALIFIED**, **SUPPORTED BUT OPTIONAL**, **EXPERIMENTAL**,
**NOT SHIPPED**, **DEFERRED**. Optional status must state which tests passed and
which external prerequisites remain; it cannot imply real qualification from
fake evidence. The base capability must pass without every optional vendor,
runtime, model, SDK or notebook frontend being installed on the acceptance host.
Qualify specifically claimed local/remote real routes in separate configured
environments. Provider-neutral profile semantics remain mandatory.

| Artifact / case | Required saved evidence |
|---|---|
| **D1 identity** | Exact portable artifact identity and SHA-256, software revision, dependency/resource manifests and acceptance environment; tested bytes are the accepted bytes |
| **D1 Workbench** | Launch from extracted portable on clean host; LLM UI/functionality, shipped profiles/personas and packaged prompts/default resources available; no checkout, Conda or developer-only tools |
| **D1 deterministic workflow** | Shipped fake-provider acceptance support exercises explicit question/preview/send/result, generation/embedding/RAG where claimed, visible correct provenance, configured-only fallback and retained attempted/actual route; no credentials or external server needed |
| **D1 native interfaces** | Installed Python and native IPython access to the same services/resources; record the selected IPython prerequisite/distribution path without requiring Jupyter AI; satisfy mandatory V1 interface under that supported installed setup |
| **D1 state** | Writable cache/user-state locations outside immutable distribution payload, correct project/no-project behavior, secret-reference-only export and behavior independent of launch CWD |
| **D2 correspondence** | Installer identity/hash; base payload byte-for-byte correspondence to accepted D1 under existing distribution policy; any authorized optional component separately identified/audited, never silently added to base equivalence |
| **D2 installed workflow** | Installed Workbench launch and same LLM UI/profiles/personas/prompts/fake-provider/provenance capability; native interfaces under the same declared setup; no checkout/Conda/repo tools; Start Menu and alternate-CWD launch equivalent |
| **D2 lifecycle** | Seed synthetic user/project configuration, custom personas/privacy/credential references and supported cache/history; upgrade preserves them and migrates versions recoverably; uninstall preserves user/project-owned state; explicit scoped user deletion operates separately; no secret values in exported/tracked profiles |

Deterministic fake-provider acceptance is mandatory in both product forms,
independent of real-provider success. Capture command/interaction, exit/result,
logs and state comparisons for each case; static installer tests, developer
checkout tests or an old D1 hash do not establish functional installed acceptance.
Missing required D1/D2 evidence keeps code readiness unsatisfied. Product fake
support is scoped to deterministic acceptance and makes no scientific claims.

### Exact acceptance conditions

`LLM CODE-READINESS — AUTHOR APPROVED` can be recorded only when all of these
conditions hold at an identified software revision:

1. L0–L7 required scope implemented and validated, closeouts accepted; no open
   blocker affecting a required user-facing capability.
2. Direct scientific questions work through **Python, Workbench and native
   IPython** with selectable persona/custom system, profile, optional context/
   RAG and visible provenance; optional Jupyter AI is independently labeled.
3. LOCAL, HYBRID and CLOUD semantics are enforced, with independent embedding/
   generation routes and explicit model/endpoint choices; unsupported capability
   fails clearly; no silent cloud fallback or hidden provider call.
4. Standard model/experiment create, refine, technical/scientific review and
   explanation yield candidates/findings; Advanced user-owned Python/notebook
   equivalents yield reviewable drafts/diffs. Generated sources stay protected.
5. Existing deterministic scientific/declarative contracts remain authoritative;
   model binding/runtime-dependent checks are explicit; no auto-apply, kernel,
   shell, simulation or external-runtime execution is reachable through results.
6. Prompt resources actually sent match preview and source manifest; RAG sources,
   chunks, scores, locators, hashes, freshness, budgets and citations are recorded;
   no unprovided source is claimed as retrieved scientific support.
7. Credentials/payload logging and context/egress/retention policies pass negative
   tests; response/vector/index caches have correct isolation/invalidation/clear;
   no unresolved cache-collision or source-provenance defect remains.
8. Timeout, unavailable server/model, auth/quota, partial capability, embedding/
   RAG failure, cancellation and late-result behavior pass deterministic tests
   and user-facing diagnostics; UI remains responsive.
9. Offline/fake suite and clean-install/packaged prompt/import boundaries pass;
   no default sandbox test needs a paid provider. Legacy supported imports and
   useful notebook behaviors have compatibility evidence and documented changes.
10. A dated qualification matrix includes **at least one local generation and
    embedding route, one cloud generation and embedding route, and one hybrid
    end-to-end route** with actual runtime/model identities and commands/logs.
    These can reuse the same qualified adapters/models; every possible vendor
    combination need not be tested. Unqualified adapters are visibly experimental
    or unavailable. Required LOCAL/CLOUD/hybrid evidence cannot be replaced by
    fake success or an optional skip; if unavailable, readiness stays pending.
11. Usage/latency/cache metadata is accurate and cost is known or explicitly
    unknown; local compute is not called free. Documentation identifies all
    implemented, experimental/optional and future capabilities without claiming
    scientific certification.
12. Exact shipped direct/transitive/native dependency inventory and artifact
    provenance pass section 5.3's final licensing/distribution gate. Applicable
    licence texts, file/copyleft/source-availability/replaceability obligations,
    notices/manifests and portable/installer size impact are evidenced; required
    qualified interpretation is resolved. Historical non-shipped `llm` metadata
    clearance is insufficient.
13. **D1 portable acceptance**, **D2 installer/payload-equivalence acceptance**
    and **installed LLM workflow acceptance** pass the matrix above for exact
    identified artifacts, including deterministic fake paths. No checkout or
    Conda is required; optional provider absence is explicit and does not erase
    mandatory base-product or native interface requirements.
14. **User-state lifecycle acceptance** passes ownership, no-project/CWD,
    precedence, migration, upgrade/uninstall preservation, secret-free exports
    and explicit deletion controls. Installation-owned defaults may be replaced;
    user/project state cannot be silently removed with the installation.
15. Documentation and toolchain guidance match the A–E release inventory,
    supported routes and optional prerequisites. They separate SDKs, external
    runtimes, cloud services and generation/embedding weights; notices and
    manifests match the actual payload, not an environment's entire extras set.
16. The author explicitly accepts the identified software/evidence as
    **LLM CODE-READINESS — AUTHOR APPROVED**. Technical PASS and approval of this
    planning document are insufficient. Book Phase 10 still needs separate
    execution authorization.

The release ledger must contain **all** of these named entries with evidence,
each **PASS** before technical code-readiness closure (all are currently
**NOT SATISFIED**, not assertions of execution):

| Required PASS entry | Owning evidence |
|---|---|
| core contract tests PASS | L0/L1/L2, rechecked L7 |
| fake-provider deterministic tests PASS | L1–L6 and independent D1/D2 L7 product paths |
| scientific/declarative boundaries PASS | L0/L5, rechecked L7 |
| privacy/data-egress contract PASS | L0–L4/L6, rechecked L7 |
| provenance/RAG contract PASS | L2/L3, rechecked L7 |
| selected provider capability qualification PASS | L1/L6 selected release routes and §11 condition 10; no all-vendor requirement |
| exact shipped dependency inventory PASS | L7 exact artifacts, informed by L1–L6 decision register |
| licensing/distribution audit PASS | L7 section 5.3 final gate |
| third-party notices/manifests PASS | L7 correspondence to shipped files |
| D1 portable acceptance PASS | L7 product matrix |
| D2 installer/payload-equivalence acceptance PASS | L7 product matrix |
| PACKAGED PYXCYBSIM HELP UPDATED AND ACCEPTED | L7 final L0–L6 workflows; help index/files, wheel/D1, D2 and Help UI consistency |
| D1 PORTABLE + D2 INSTALLER UPDATED AND ACCEPTED | L7 rebuilt exact-artifact chain, checksums, payload equivalence, installed LLM/help and upgrade/uninstall acceptance |
| installed LLM workflow acceptance PASS | L7 Workbench/Python/native IPython and deterministic fake paths |
| user-state lifecycle acceptance PASS | L1–L4 contracts/services; L7 artifact lifecycle evidence |
| documentation/toolchain guidance PASS | L7 A–E boundaries and release matrix |

An obligation may be marked not applicable only with artifact-specific evidence
and rationale within its gate; that does not waive a named gate. Developer-only
success cannot satisfy this ledger. Optional runtime/vendor absence on a clean
acceptance host is compatible with separately qualified selected real routes;
every vendor need not be present for base-product readiness.

Current result: none of these collectively establishes code readiness yet.
The RAG/client/GUI foundations are not a substitute for completion.

`BOOK_CANDIDATE`: the delivered assistance workflows, evidence hierarchy,
profiles/personas, prompt/RAG provenance and limitations belong in future
`simulation_books/pyxcybsim/chapters/13_llm_support.tex`. This roadmap owns
software contracts/evidence; it does not duplicate or edit that chapter.

## 12. Planning validation and closeout evidence

### Initial consolidation evidence — superseded planning closure

The initial candidate's mechanical checks below passed, but its independent
review failed on R1-01–R1-05. They are historical evidence, not Planning-R1
validation or an accepted L0 gate.

Narrow validation for that documentation-only candidate was current-source/static
inspection, the existing six prompt-assembly tests, documentation lifecycle,
roadmap consistency/link review and Git whitespace/scope checks. No new
production tests are created. Logs remain operational evidence under
`notes/agent-runs/2026-10-05/`, not canonical decisions.

| Command / check | Exit / result | Evidence |
|---|---|---|
| `conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --hard-timeout 120 --label llm_planning_fetch_pyx -- git fetch origin` | 0; expected HEAD = origin/main | `llm_planning_fetch_pyx_121453.log` |
| Same wrapper, label `llm_planning_fetch_book`, command `git -C C:\DesarrolloyDatos\Areas\PublicacionesYCharlas\Libros\Simulation fetch origin` | 0; expected HEAD = origin/main | `llm_planning_fetch_book_121508.log` |
| Project-prescribed single-line `importlib.util.find_spec('core')` / current-root check | 0; origin is this checkout's `core/__init__.py` | Terminal output; no editable-install change needed |
| `conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py experiments/tests/Using_llms.ipynb --cells --errors --large-outputs` | 0; static only, 51 cells / no saved outputs | Terminal output; not a notebook execution PASS |
| `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_prompt_assembly.py --timeout 180` | 0; **6 passed** | `pytest_sandbox_tests_gui_test_workbench_llm_prompt_assembly.py_121959.log` |

`conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py`
passed with exit 0, executed through `run_monitored.py --hard-timeout 180
--label llm_planning_lifecycle`; log `llm_planning_lifecycle_123155.log`.
`git diff --check` passed with exit 0. Search of current `tools/` and `tests/`
found no dedicated roadmap semantic-consistency checker. Static review checked
A–K deliverables, all eight phase contracts/dependencies, prompt completeness,
single software authority and the independent book/author gates. Final saved
scope/link/whitespace checks are recorded in the closeout below.

Files inspected are enumerated in sections 1–4; additional operational context
includes `tools/agent/{run_monitored,run_tests,inspect_notebook,run_notebook,check_notes_lifecycle}.py`,
the prompt README/guide and `doc/documentation_lifecycle.md`. Search probes for
`widgets/main_window.py` and `MANIFEST.in` found no such paths; the real
Workbench main window is at package root and packaging is in `pyproject.toml`.
These were read-only discovery corrections, not project failures.

Skipped by scope: full sandbox, GUI event loop/manual visual QA, provider
preflight/real local/real cloud, notebook execution, R/PKNCA, OpenModelica/FMU,
packaging builds and book builds. No real-runtime or scientific validation is
claimed. External API versions, Anaconda embedding support and optional
Jupyter AI compatibility remain implementation qualification risks with owners
and gates above; they do not prevent completing a candid planning package.

Initial self-reported planning closeout (superseded by independent review):
**PASS / COMPLETE / AUTHOR REVIEW PENDING**. Its saved-file PowerShell static check exited 0:
two relative links resolve, zero trailing-whitespace lines, eight L0–L7
headings and balanced code fences. Evidence:
`notes/agent-runs/2026-10-05/llm_planning_static_review.log`.
This mechanical check complements the semantic review; it does not validate
future code. The parent-to-roadmap links and readiness anchor were also
checked against the saved headings. `git diff --cached --exit-code` returned
0 with no staged content. The book .prj SHA-256 remained identical to section 1.

Exact documentation-only changed set / final intended Git state:

```text
 M doc/docsource_extension_external_layer.md
 M doc/pyxcybsim_next_product_stage_roadmap.md
?? doc/pyxcybsim_llm_v1_roadmap.md
```

The two existing files contain only navigation/status links to this canonical
LLM authority. No production source, test, dependency, prompt or book source
was changed. Logs are retained as ignored operational evidence. No staging,
commit or push occurred. L0 and Book Phase 10 remain unstarted. The next action
is author review; executing the prompt below requires separate L0 authorization.

### Planning-R1 closure matrix and evidence

Planning-R1 is a bounded documentation correction. Sections 3/4 retain the
original saved-source/research inventory; sections 5–11 add distribution/state
constraints without redesigning shared services, `LLMClient`, independent
generation/embedding, vendor-neutral profiles, declarative authority, prompt
reuse or review-first workflows. L0–L7 remain the only implementation phases.

| Independent-review blocker | Resolution / roadmap section | Phase owner | Gate / acceptance impact | Status |
|---|---|---|---|---|
| **R1-01 licensing/distribution gate** | §§5.1/5.3 and §11 exact ledger | L0 gate contract; L1 and each selecting phase early decision; L7 final audit | Historical non-distributed audit cannot clear V1; exact shipped closure/obligations/notices mandatory | **CLOSED — planning** |
| **R1-02 A–E installed/redistribution boundary** | Top-level invariant, §5.2 and §8 optional Jupyter decision | L0 inventory; L1 dependency boundary; L3 model identity; L6 integration/qualification; L7 payload | A ships; B individually decided; C/D external; E absent by default; native interface preserved | **CLOSED — planning** |
| **R1-03 user-state ownership** | §5.4 lifecycle/precedence/secrets and §9 owner table | L0 contract; L1 services/locations; L2/L3 consumers; L4 controls; L6 native use; L7 lifecycle | No-project/CWD/export/upgrade/uninstall/delete acceptance; no immutable-payload user state | **CLOSED — planning** |
| **R1-04 D1/D2 functional acceptance** | §11 product matrix, conditions 12–15 and named PASS ledger | L7, with L1–L6 implementation prerequisites | Exact portable/installer hashes, payload equivalence, installed fake workflows, resources and lifecycle mandatory | **CLOSED — planning** |
| **R1-05 early phase + L0 prompt integration** | §§9/10 owner/phase contracts and §13 complete saved prompt | L0 contract-only; L1–L6 selections; L7 qualification | Installed/A–E/state/licence constraints bind before implementation commitment; L0 exclusions explicit | **CLOSED — planning** |

Newly inspected R1 distribution sources: `doc/pyxcybsim_licensing_and_distribution.md`,
`pyproject.toml`, `packaging/build_portable.py`, `packaging/pyxcybsim_workbench.iss`,
`INSTALL-TOOLCHAINS.md`, `THIRD_PARTY_NOTICES.md`, `tools/agent/license_audit.py`.
Read these with the three candidate roadmaps and canonical agent/operational/
roadmap/lifecycle instructions. No distribution source was modified.

R1 validation evidence resides in `notes/agent-runs/2026-10-05/`:

| Command / check | Exit / result | Log |
|---|---|---|
| `conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --hard-timeout 120 --label llm_r1_fetch_pyx -- git fetch origin` | 0; expected HEAD/origin unchanged | `llm_r1_fetch_pyx_131653.log` |
| `conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --hard-timeout 120 --label llm_r1_fetch_book -- git -C C:\DesarrolloyDatos\Areas\PublicacionesYCharlas\Libros\Simulation fetch origin` | 0; expected HEAD/origin unchanged | `llm_r1_fetch_book_131652.log` |
| `conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --hard-timeout 180 --label llm_r1_lifecycle -- conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py` | 0; lifecycle PASS | `llm_r1_lifecycle_132415.log` |
| PowerShell saved-file review; exact script block retained in log | 0; 14 sections, eight ordered phases, balanced fences, no trailing whitespace (including untracked roadmap), relative links/parent anchor, five closure rows, 14 readiness entries and L0 prompt structure | `llm_r1_static_review.log` |
| `conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py` (final saved documentation) | 0; PASS | `llm_r1_lifecycle_final.log` |
| Final replay of the same saved-file review; `git diff --check`; `git diff --cached --exit-code`; `git status --short`; HEAD/origin and book SHA-256 comparison | 0; exact three-document unstaged scope, unchanged baselines and preserved book modification | `llm_r1_final_scope.log` |

The first static-review **logging invocation** exited 1 because PowerShell
`Tee-Object -LiteralPath` and `-Append` did not form a valid parameter set.
This was an operational command failure; replacing the logging pipeline with
`Add-Content` allowed the unchanged checks to finish with exit 0. No project
code was changed in response. The diagnostic and exact review script are retained.

Semantic self-audit also checked each blocker against its normative contract,
phase tasks/acceptance and full L0 prompt, plus the single canonical authority
and both parent references. No dedicated roadmap semantic checker was found;
mechanical checks do not substitute for this review or independent focal review.
Durable contracts live in this roadmap; ignored logs remain operational evidence.
Only the three documentation paths listed above changed. Layer: LLM product/
distribution planning, with Workbench/native interfaces as future consumers.

Preserved contracts: shared non-Qt/non-notebook services and `LLMClient`, dual
routing, provider-neutral profiles, review-first declarative/source ownership,
scientific units/time/solver/ZOH/observable/dataset/metrics semantics, prompt
authority, RAG provenance and explicit egress/fallback. All five planning
blockers are closed; the implementation and artifact evidence they require is
still future work. Package selections, exact state directories, Jupyter AI
disposition, licence obligations and real routes remain phase-owned decisions.

Skipped deliberately: production tests (no code changed in R1), provider calls,
licence-audit execution, portable/installer builds, scientific simulations,
notebooks, external scientific runtimes and all book work. No real-runtime,
fake-provider execution or installed-product PASS is claimed by Planning-R1.
At the Planning-R1 technical closeout, no author approval, staging, publication,
L0 or Book Phase 10 execution had occurred. Its historical status was:

```text
PLANNING-R1 — PASS / IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING
LLM V1 CONSOLIDATION / PLANNING — PASS / IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING
L0 — READY FOR INDEPENDENT FOCAL REVIEW / NOT AUTHORIZED
LLM CODE-READINESS — NOT SATISFIED
BOOK PHASE 10 — BLOCKED / NOT STARTED
```

### Independent focal review, author approval and publication authorization — 2026-10-05

Following the initial independent review failure and the bounded R1 correction
above, the author supplied the subsequent independent focal-review conclusion:

```text
PLANNING-R1 REVIEW PASS
LLM V1 CONSOLIDATION / PLANNING REVIEW PASS
L0 READY FOR SEPARATE AUTHOR AUTHORIZATION
PLANNING-R2 NOT REQUIRED
```

The author explicitly accepted both planning deliverables and authorized
publication of exactly this roadmap and its two parent reference/status files.
This supersedes the historical AUTHOR REVIEW PENDING planning status, preserves
the initial failure/correction chain, and requires no Planning-R2. Current state:

```text
PLANNING-R1 — PASS / COMPLETE / AUTHOR APPROVED
LLM V1 CONSOLIDATION / PLANNING — PASS / COMPLETE / AUTHOR APPROVED
L0 — READY FOR SEPARATE AUTHOR AUTHORIZATION / NOT STARTED
LLM CODE-READINESS — NOT SATISFIED
BOOK PHASE 10 — PLANNED / NOT STARTED / AUTHOR CODE-READINESS CONFIRMATION REQUIRED
```

Book Phase 10 remains blocked. Approval covers planning authority only, not L0,
production changes, scientific execution or book work. Publication uses
`codex/llm-v1-planning-closeout` from verified baseline
`2a5c476125a190585975764f14c5463beda30c35`, then fast-forwards `main` without
merge commit, rebase, squash, cherry-pick or force push, only if fetched
`origin/main` still equals that baseline. Book context remains
`cad0f20f7825455d9ce9c659abf77ec6ca3a34f7`; its preserved local change is outside scope.
The publication commit must contain only the three authorized documentation
paths. Current lifecycle and Git diff/staged checks are required before commit;
remote branch equality and a clean working tree are required after publication.
The commit SHA and command evidence belong in the publication report/logs.

## 13. Ready-to-use first implementation prompt — L0 (DO NOT EXECUTE NOW)

The following is the complete canonical first implementation prompt. It is
stored here, not duplicated into `.github/prompts/`. It becomes executable
only when the author separately requests L0.

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Execute only L0 — Executable product, persona and policy contracts — from
doc/pyxcybsim_llm_v1_roadmap.md, using section 13 as the phase prompt.
Read the latest saved roadmap and verify explicit author authorization for L0.
Planning approval alone does not authorize this implementation.
Prerequisites: Planning-R1 author review and independent focal review of the
corrected L0 prompt/contracts are complete; verify the author-reviewed version.
Independent focal review passed and planning is author approved (section 12).
The present READY FOR SEPARATE AUTHOR AUTHORIZATION / NOT STARTED status is not
permission to execute L0. Do not reopen the accepted LLM architecture.

Read and follow:
- AGENTS.md
- .github/copilot-instructions.md
- doc/guia_operativa_agentes_pyxcybsim.md
- doc/documentation_lifecycle.md
- doc/pyxcybsim_licensing_and_distribution.md
- doc/pyxcybsim_llm_v1_roadmap.md sections 5.1–5.4, 9–12
- .github/prompts/action-execute-roadmap-phases.prompt.md
- .github/prompts/module-extend-python.prompt.md
- .github/prompts/module-create-python.prompt.md for the two new modules

Classify as implementation in optional assistance/tooling. No scientific flow
dominates: do not execute a model, simulation or study flow by analogy.
Fetch PyxCybSim origin, inspect HEAD/branch/status, and stop on unexplained
divergence/unrelated dirty work. Never reset/clean/stash/discard/overwrite/merge/
rebase user work. The planning session allowed preservation of the existing
book .prj change; this is not permission to edit the book or ignore new changes.
Confirm the planning package is the author-reviewed version before coding.

Editable set, and only this set:
- core/llm/contracts.py (new)
- tests/test_llm_contracts.py (new)
- doc/pyxcybsim_llm_v1_roadmap.md (L0 closeout and complete next-phase prompt)

Read-only implementation context:
- core/llm/config.py, client.py, __init__.py, providers/base.py
- gui/pyxcybsim_workbench/viewmodels/llm_assist.py
- gui/pyxcybsim_workbench/services/llm_assist_service.py
- gui/pyxcybsim_workbench/services/source_status.py
- gui/pyxcybsim_workbench/modes.py and settings.py
- tests/gui/test_workbench_llm_prompt_assembly.py
- pyproject.toml, om_env.yml, om_ml.yml, requirements.txt
- packaging/build_portable.py, packaging/pyxcybsim_workbench.iss
- THIRD_PARTY_NOTICES.md, INSTALL-TOOLCHAINS.md, tools/agent/license_audit.py
- .github/prompts/README.md and existing artifact/flow prompts as context
- doc/pyxcybsim_next_product_stage_roadmap.md
- doc/docsource_extension_external_layer.md (Book Phase 10 gate)

Task:
1. Implement minimal pure typed/immutable assistance request, persona,
   context/preview manifest, result/validation state and policy-decision
   contracts described in sections 5 and 7. Names there are design names;
   choose clear compatible Python names without exposing new public exports.
2. Keep persona, provider, runtime/server, generation model, embedding model
   and profile identities separate. Include
   persona ID/version/system text/scope/context/output/action/provenance.
   Custom system text cannot widen product/profile action or egress policy.
3. Encode Standard declarative and Advanced user-owned artifact semantics;
   generated artifacts remain protected in both modes. Model-scientific,
   experiment, dataset and metrics owners remain unchanged.
4. Represent explicit execution authorization bound to immutable preview,
   context and resolved configuration hashes. Changed hashes invalidate it.
   LOCAL-only policy rejects remote or unknown execution locality. No code
   execution, source mutation or tool permission is supplied by an LLM result.
5. Represent candidate/technical/scientific findings and independent
   deterministic-validation status without treating LLM confidence as PASS.
6. Establish pure installed-product and A–E disposition contracts plus the
   decision register in this roadmap. The subsystem must work from accepted
   portable/installer without checkout, Conda or repository-only tools. Record
   intended shipped A infrastructure, individually gated B integrations,
   external C runtimes and D services, and no E generation/embedding weights
   by default. Native Python/IPython is required; Jupyter AI stays optional
   with its future distribution decision owned by L6. Do not select or install
   concrete new packages here. Supporting Ollama/Anaconda APIs is not runtime
   redistribution; runtime/model/weight rights remain separate.
7. Establish installation/user/project state ownership, resolution precedence,
   no-project behavior, versioned migration, upgrade/uninstall preservation
   and explicit scoped deletion contracts. Represent credential references
   only, with a no-secret-export/Git policy. Do not choose final physical
   directories, implement persistence/migration or change installer behavior.
   L1 resolves locations/services; L7 proves the real artifact lifecycle.
8. Establish licensing/distribution as a V1 invariant: L1 must pass the early
   concrete-subset/licence-blocker gate BEFORE committing dependencies/provider
   architecture; repeat on later new choices. Every proposal records shipped?,
   optional?, external?, licence/distribution consequence? Historical llm
   non-distributed audit is not clearance. L7 must audit exact shipped versions,
   direct/transitive/native artifacts, texts/obligations/notices/provenance/size,
   D1/D2 correspondence and installed acceptance before code-readiness. Record
   obligations needing qualified interpretation as LEGAL REVIEW REQUIRED;
   this engineering work is not legal advice. No audit/build implementation now.
9. Preserve configured-only fallback, attempted and actual route provenance,
   explicit remote egress, loopback-not-proof-of-locality and semantic cache
   identity as pure contracts; do not implement routing/cache behavior in L0.
10. Add focused deterministic tests for policy rejection, mode/artifact table,
   independent persona/model/profile, immutable snapshot and stale consent.
   Cover ownership/precedence and secret-reference-only export policy using
   pure values; do not turn contract tests into a filesystem/installer harness.
   Use synthetic values, no filesystem mutation/network/credentials/providers.

Constraints:
- Do not construct or call providers, start preflight network probes, read
  secrets, persist personas/profiles, change caches, prompts, dependencies,
  exports, GUI, magics or RAG. No scientific validators are reimplemented.
- No Qt/IPython/provider SDK imports in the new contract module. Existing
  package eager imports are an L1 issue; do not broaden L0 to fix them.
- Preserve units, time, solvers, ZOH/state jumps, observable, dataset/export,
  metrics and declarative source contracts. No generated artifact edits.
- Do not edit simulation_books, execute Book Phase 10, stage, commit or push.
- Do not edit packaging scripts, pyproject.toml or other dependency declarations,
  THIRD_PARTY_NOTICES.md, INSTALL-TOOLCHAINS.md, licence-audit tooling or installer
  behavior. No provider/UI additions, persistence, runtime/model bundling or
  packaging implementation. Those future requirements have owners in section 9.

Validation from repository root, om_env:
First run the project-prescribed import-origin check:

conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"

If origin is wrong, follow the editable-install rule in
.github/copilot-instructions.md; do not use import hacks. Then run:

conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_contracts.py tests/gui/test_workbench_llm_prompt_assembly.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
git diff --check

Classify failures before edits: environment/import origin, permission,
stale API test, missing source, external runtime, production regression or
scientific issue. Never patch science for an environment failure.

Acceptance: pure deterministic contract tests pass; no provider/scientific
side effects; existing review-first tests pass; only the editable set changes.
Installed-product, A–E, user-state, secret/egress and early/final licence gates
are explicit contracts with owners and acceptance consequences, not assertions
of delivered installed behavior. D1/D2 and exact-artifact qualification remain
L7 obligations; L0 cannot satisfy LLM CODE-READINESS.
Report files inspected/changed, preserved contracts, exact commands/exits/logs,
skips/risks and final Git status. Record L0 technical completion with AUTHOR
REVIEW PENDING, never author approval. Write the complete next L1 prompt into
the roadmap from the then-current code, including its pre-commitment early
distribution gate and concrete component-decision record. Do not execute L1.
STOP after L0. LLM CODE-READINESS remains unsatisfied; Book Phase 10 blocked.
```

## 14. Roadmap execution handoff

- Recommended executor: `.github/prompts/action-execute-roadmap-phases.prompt.md`.
- Default and authorized mode: `ROADMAP_EXECUTION_MODE = stop_after_each_phase`.
- Run cap: `MAX_PHASES_PER_RUN = 1`. This run executed L0 only under the separate
  explicit author authorization of 2026-10-05. The published Planning-R1 prompt
  in §13 is preserved verbatim as execution provenance, including its historical
  pre-authorization wording. It is not a new instruction to rerun L0.
- L0 technical closeout, independent review and author approval: §15. Next phase:
  L1, complete saved prompt in §16; separate explicit L1 authorization is still required.
- No automatic continuation. Any later automatic mode would require a new
  explicit author decision plus the executor's gates; it cannot bypass author
  acceptance or Book Phase 10's independent authorization.
- Accepted planning: `PLANNING-R1 — PASS / COMPLETE / AUTHOR APPROVED` and
  `LLM V1 CONSOLIDATION / PLANNING — PASS / COMPLETE / AUTHOR APPROVED`, by the
  explicit author decision in section 12 after independent focal review PASS.
- L0 is author approved; publication of exactly its three-file candidate is
  separately authorized under §15. No L1 or book execution is authorized.
  `LLM CODE-READINESS — NOT SATISFIED`; `BOOK PHASE 10 — BLOCKED / NOT STARTED`.
  STOP after L0 publication.

## 15. L0 technical implementation and decision register — 2026-10-05

Historical technical closeout (superseded only in approval/publication status
by the subsequent review and author decision below):

```text
L0 — PASS / IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING
L1 — READY FOR SEPARATE AUTHOR AUTHORIZATION / NOT AUTHORIZED
LLM CODE-READINESS — NOT SATISFIED
BOOK PHASE 10 — BLOCKED / NOT STARTED
```

The author separately authorized exactly §13 at published baseline
`edd51738c7f6097ac2b530406ddbb36fa799265f` (Establish LLM V1 canonical roadmap).
`git fetch origin` exited 0; `git rev-parse HEAD main origin/main` returned that
same revision three times, current branch was `main`, and `git status --short`
was empty. The saved roadmap was read from `main`; §12 records the independent
focal-review PASS and Planning-R1 author approval, and §13 was the complete
published corrected prompt. No older planning prompt was substituted.

Classification: implementation. Layer: optional shared LLM assistance/tooling.
Sources of truth: §§5/7, existing Workbench source/mode ownership and the new
pure contract module/tests. Editable set remained exactly
`core/llm/contracts.py`, `tests/test_llm_contracts.py` and this roadmap.
No generated product artifacts were edited. Wrapper logs are derived evidence.

### Implemented interfaces and policy decisions

The module uses standard-library imports only, frozen slotted dataclasses,
typed enums and tuple members. Construction rejects mutable containers and
mistyped enum/scalar inputs. It introduces no package-level exports. Existing
`LLMClient`, `LLMConfig`, `AskResult`, Workbench and legacy imports are unchanged.
No consumer is wired to the new contracts yet; service integration belongs to L1/L2.

| Area | Exact types / functions | Delivered contract |
|---|---|---|
| Request and ownership | `Mode`, `Intent`, `ArtifactKind`, `ArtifactOwnership`, `Action`, `ArtifactTarget`, `AssistanceRequest`, `PolicyDecision`, `request_policy` | Standard creates/refines declarative sources; Advanced additionally permits user-owned Python/notebook proposals. Generated targets redirect to source in both modes; datasets/metrics retain their owners. Review/explain remains possible. No mutation or execution permission. |
| Persona and context | `Provenance`, `Persona`, `ContextItem`, `ContextManifest` | ID/version/display/system text, scope/context/output/action policy and source/author/hash; custom text affects preview identity but cannot grant authority. Structured widening requests are rejected. Context/retrieval handles and omissions are explicit. |
| Separate identities | `ProfileKind`, `Locality`, `Operation`, `Support`, `ProviderIdentity`, `RuntimeIdentity`, `ModelIdentity`, `ProviderCapabilities`, `RouteIdentity`, `ResolvedProfile`, `profile_policy` | Vendor-independent LOCAL/HYBRID/CLOUD, separate generation/embedding routes/models and persona identity. Trust/locality is explicit; loopback alone proves nothing. Unknown locality/capability fails closed. Remote transport/processing requires TLS evidence; loopback forwarding still requires remote consent. |
| Preview/consent | `PreparedAssistance`, `ExecutionAuthorization`, `contract_hash`, `authorization_policy` | Hash of the complete serialized snapshot plus independently checked context/config hashes, explicit action, epoch and exact destination/capability manifest. Relevant changes invalidate consent. Embedding and generation are separate authorized stages. Fallback must be explicitly configured and previewed; no routing is implemented. |
| Output/evidence | `CompletionStatus`, `ValidationStatus`, `ValidationKind`, `FindingKind`, `Finding`, `ValidationEvidence`, `Candidate`, `RouteProvenance`, `Usage`, `AssistanceResult` | Candidate/diff, separate technical/scientific/assumption/question findings, independent artifact-bound validator evidence, completion/cancellation/failure/partial states, attempted/actual route and cache origin. Unknown usage/cost stays null. No confidence field or LLM scientific PASS; result actions are always empty. |
| Cache identity | `SemanticCacheIdentity` | Explicit route/runtime/model/settings/persona/prompt/policy/context/retrieval and request identity; embedding task/preprocessing/dimension/normalization. Hashing only; no cache lookup, persistence or authorization replay. |
| User state | `StateOwner`, `SelectionScope`, `ResolvedSelection`, `StateCategory`, `StateContract`, `DeletionScope`, `resolve_selection`, `state_write_policy`, `migration_policy`, `deletion_policy` | Request > explicit project > user > shipped; absent project ignores project selection. Installation defaults are immutable to configuration writes. User/project state survives upgrade/uninstall. Older schema needs a known recoverable migration; unknown/newer schema blocks. Scoped deletion requires matching confirmation and cannot imply source or external-secret deletion. |
| Secrets/export | `CredentialStore`, `CredentialReference`, `export_policy` | Credential lookup references only; endpoint credentials/query/fragment are rejected. Export/Git policy rejects secret values and retained payloads. No environment enumeration or credential resolution. |
| Distribution | `DistributionCategory`, `Disposition`, `GateStatus`, `RedistributionApproval`, `ComponentDecision`, `InstalledProductContract`, `component_commitment_policy` | A–E decisions, early commitment blockers, exact separate redistribution identity/rights/author decision, and mandatory installed interfaces/final evidence requirements. No audit result or installed qualification is fabricated. |

Assumptions and limits: trusted callers establish source ownership, selected
context, locality/forwarding/TLS evidence, sanitized identity, secret classification
and independent validation evidence. L0 does not discover or verify those facts.
Hashes are deterministic snapshot identities, not signatures or authenticated
user gestures. Future adapters must own issuance/revocation and refresh the
authorization epoch after restart/upgrade; caches cannot supply authorization.
The preview holds the exact caller-serialized text; L2 must establish equality
with sent bytes. Text containing an instruction cannot change the structured
action policy. This is not a natural-language contradiction/secret detector.

No unit, dimension, time, solver, ZOH/state-jump, observable, dataset/export,
metric, model binding or external-runtime semantics changed. Deterministic
scientific validation remains owned by existing APIs and separately authorized
execution; a stored validation record reports external evidence, not an LLM verdict.

### A–E installed-product decision register

These are L0 contract dispositions, not new package selections or clearance.
Every concrete later selection must supply all `ComponentDecision` fields:
component/version or bounded candidate, category/disposition, shipped?, optional?,
external?, licence/distribution consequence, closure/size, evidence/unresolved
decision, owner and release claim. Unknown means unselected until the early gate
passes; it must not become an implicit mandatory dependency.

| Component/subset | A–E | Shipped? / optional? / external? | Decision and consequence | Owner / acceptance |
|---|---|---|---|---|
| Profiles/configuration, route/capability infrastructure, cache/state policy | A | intended yes / no / no | Product services; no checkout, Conda or repository-only operational tools | L1; exact payload/acceptance L7 |
| Persona/system/prompt composition, reviewed runtime resources, common assistance | A | intended yes / no / no | `.github/prompts` authoring remains authoritative; resource projection is derived | L2; payload L7 |
| Context/provenance/RAG and source-aware workflows | A | intended yes / no / no | Bounded evidence services; no scientific authority or automatic actions | L3/L5; L7 acceptance |
| Workbench UI, Python API, native IPython integration, deterministic product acceptance support | A | intended yes / no / no | Native interfaces mandatory; minimum IPython dependency path individually gated | L4/L6; L7 acceptance |
| OpenAI SDK | B | unresolved / integration optional / package decision pending | Existing adapter candidate only; licence/closure/version/size gate before selection | L1, exact audit L7 |
| Google SDK | B | unresolved / integration optional / package decision pending | Existing `google.generativeai` import vs `google-genai` declaration mismatch must be resolved after the early gate | L1, exact audit L7 |
| Groq SDK | B | unresolved / integration optional / package decision pending | Generation candidate; no presumed embedding support or redistribution clearance | L1, exact audit L7 |
| HTTP transport dependencies | B | unresolved / dependency path pending / package decision pending | Existing generic local transport candidate; inspect its separate dependency closure | L1, exact audit L7 |
| Minimum IPython runtime dependency path | B | unresolved / dependency disposition pending / setup pending | Must support mandatory installed native IPython; cannot be deferred with optional frontend | L1 boundary, L6 proof, L7 artifact |
| Jupyter AI | B | unresolved / yes / setup pending | Optional thin adapter or explicit deferral; no core dependency and no inherited beta-version decision | L6 decision, L7 exact audit |
| Other Jupyter/widget extras | B | unresolved individually / yes / setup pending | No implicit full `[llm]`/`[all]` graph in base; select one allowed §5.2 disposition per integration | L6; L7 closure |
| Ollama, Anaconda and other local model servers | C | no by default / configured when needed / yes | API support is not runtime redistribution; separate explicit decision required before any bundling | L1 config, L6 qualification, L7 guidance |
| Hosted generation/embedding services | D | no / configured when needed / yes | Service terms/privacy/credentials separate from B SDK redistribution | L1 policy; L6 real route evidence |
| All generation and embedding weights, including Nomic-family | E | no by default / external model choice / yes when used | Exact model/version/licence/redistribution terms/runtime/artifact and separate author approval before any future bundle | L1/L3 identities, L6 qualification, L7 absence/artifact check |

No new concrete dependency, runtime or weight is selected or installed by L0.
L1 must pass the early concrete-subset/licence-blocker gate **before** committing
provider/dependency architecture; L3/L6 and any later choice repeat it. A historical
non-distributed `llm` environment audit supplies no V1 clearance. Missing engineering
evidence blocks selection; obligations needing qualified interpretation are
**LEGAL REVIEW REQUIRED**. These contracts do not provide legal advice.

L7 must prove exact shipped direct/transitive/native versions/artifacts, licence
texts and file obligations, notices/source availability/replaceability, provenance,
hashes and size, D1 acceptance, D2 byte-for-byte base payload correspondence and
installed acceptance. Optional installer payloads need separate identity/audit.
No dependency resolution at install time. Missing required evidence blocks
LLM CODE-READINESS independently of L0 unit-test PASS.

### State lifecycle decision register

| State | Owner / L0 decision | Future acceptance owner |
|---|---|---|
| Code/default personas/profile templates/prompts | Installation; versioned read-only resources; replacement/removal only as product payload | L1/L2 design, L7 actual upgrade/uninstall |
| Custom profiles/personas/system instructions/privacy/credential references | User; outside replaceable payload, preserve custom defaults across upgrade/uninstall | L1 locations/schema/services, L2 consumption, L7 proof |
| Explicit project selection/context/RAG index metadata | Project; no ambient CWD-derived ownership; sources separate from derived indices | L1 resolver, L3 integration, L7 proof |
| Response/embedding/index caches | Explicit user/project owner; payload retention opt-in; invalidation must preserve source | L1 services, L3 index, L4 deletion controls, L7 proof |
| History/draft persistence | Not selected in L0; L1 must explicitly include or exclude each category | L1 decision, L2/L6 consumers if selected |

Physical directories are intentionally unresolved. L1 inspects existing product
conventions (including `.pyxcybsim/`) and resolves roots independently of CWD.
At no-project launch only shipped/user defaults apply; project context/index is
unselected and project writes require an explicit project. Unavailable user
storage/read-only projects produce diagnostics, never writes into the payload.
Migrations need explicit versions/recoverable prior data; unknown/newer schema
blocks. Upgrade preserves configuration/privacy but cannot replay consent.
Uninstall preserves user/project state; explicit deletion has category/scope
preview and confirmation. Deleting a credential reference cannot remove an
external secret. Credentials remain in approved external stores; export/import
and Git carry references only. Free text still needs L1/L2 boundary checking.

### Validation, inspection and residual work

Inspected saved files (some larger context files inspected by relevant sections):

- `AGENTS.md`, `.github/copilot-instructions.md`, `doc/guia_operativa_agentes_pyxcybsim.md`,
  `doc/documentation_lifecycle.md`, `doc/pyxcybsim_licensing_and_distribution.md`;
  this roadmap, `doc/pyxcybsim_next_product_stage_roadmap.md` and
  `doc/docsource_extension_external_layer.md` (authority/Book Phase 10 gate).
- `.github/prompts/action-execute-roadmap-phases.prompt.md`,
  `module-extend-python.prompt.md`, `module-create-python.prompt.md`, `README.md`,
  `create-model-linear-spec.prompt.md`, `flow-study.prompt.md` (last two context only).
- `core/llm/config.py`, `client.py`, `__init__.py`, `providers/base.py`;
  `cache.py`, `providers/gemini_provider.py`, `ai_helper.py` and
  `core/runtime_detection.py` for current L1 handoff facts.
- `gui/pyxcybsim_workbench/viewmodels/llm_assist.py`,
  `services/llm_assist_service.py`, `services/source_status.py`, `modes.py`,
  `settings.py`; `tests/gui/test_workbench_llm_prompt_assembly.py` and
  `tests/test_runtime_detection.py`.
- `pyproject.toml`, `om_env.yml`, `om_ml.yml`, `requirements.txt` header,
  `packaging/build_portable.py`, `packaging/pyxcybsim_workbench.iss`,
  `THIRD_PARTY_NOTICES.md`, `INSTALL-TOOLCHAINS.md`, `tools/agent/license_audit.py`,
  `tools/agent/run_tests.py`; the new contract/test files and saved test logs.

Exact required validation commands from the repository root:

```powershell
conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_contracts.py tests/gui/test_workbench_llm_prompt_assembly.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
git diff --check
```

| Command/check | Exit / result | Evidence |
|---|---|---|
| Import-origin command, ordinary sandbox | 1; Conda `NotWritableError` at its user env-directory test path | Tool transcript; permissions/environment failure, no code repair |
| Identical import-origin command, managed escalation | 0; `core/__init__.py` resolves inside this checkout | Tool transcript; no editable reinstall needed |
| Canonical focal wrapper, initial implementation | 0; 150 passed | `notes/agent-runs/2026-10-05/pytest_sandbox_tests_test_llm_contracts.py_tests_gui_test_workbench_llm_prompt_assembly.py_144943.log` |
| Canonical focal wrapper, tightened CLOUD/redistribution contracts | 0; 152 passed | `notes/agent-runs/2026-10-05/pytest_sandbox_tests_test_llm_contracts.py_tests_gui_test_workbench_llm_prompt_assembly.py_145117.log` |
| Canonical focal wrapper, final saved Python files | 0; 152 passed | `notes/agent-runs/2026-10-05/pytest_sandbox_tests_test_llm_contracts.py_tests_gui_test_workbench_llm_prompt_assembly.py_145701.log` |
| `conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py` | 0; PASS | Tool transcript (wrapper emits no log path) |
| `git diff --check`; `git diff --cached --exit-code` | 0 for each; no whitespace errors or staged changes | Tool transcript |
| Saved-file PowerShell checks | 0; §13 byte text unchanged after line-ending normalization against `main`, balanced Markdown fences, no trailing whitespace in all three files including untracked modules | Tool transcript |

The test wrapper ran through managed escalation following the observed Conda
permission failure, with the command otherwise unchanged. New tests use only
synthetic values: 146 pure contract cases and six unchanged Workbench regression
cases (the existing GUI tests use temporary fixture files). No provider was
constructed/called by the contract tests. Evidence is **offline deterministic
contract validation**, not fake-provider transport or real-runtime qualification.
Git state at the technical closeout: branch `main`; HEAD/main/origin/main still
`edd51738c7f6097ac2b530406ddbb36fa799265f`; exactly the following unstaged changes:

```text
 M doc/pyxcybsim_llm_v1_roadmap.md
?? core/llm/contracts.py
?? tests/test_llm_contracts.py
```

`rg.exe` could not launch because its Windows application association was
unavailable; native PowerShell reads/search and `git ls-files` supplied the same
inspection. This tooling issue required no project change.

Skipped: broad sandbox (no connected service changed), provider/preflight calls,
network/SDK qualification, notebooks/magics/Jupyter AI, scientific validators,
Modelica/FMU/R/PKNCA, licence-audit execution, packaging/builds/installers and all
book work. They are outside L0 and cannot be inferred from these tests.
Residual work: package eager optional imports, real secret/context sanitization,
trusted evidence production, live state/migration/deletion and cache/routing
behavior, concrete dependency decisions, real routes and exact D1/D2 proof
remain phase-owned. No current runtime or installed-product PASS is claimed.

Durable decisions are here; ignored wrapper logs remain operational evidence.
The existing `BOOK_CANDIDATE` remains deferred to separately authorized Phase 10.
At the technical closeout, no scope expansion, staging, commit, push or author
approval had occurred.

### Independent technical review, author approval and publication authorization — 2026-10-05

After the implementation and saved-file validation above, the author supplied
the independent technical review conclusion:

```text
L0 TECHNICAL / CONTRACT REVIEW PASS
L1 READY FOR SEPARATE AUTHOR AUTHORIZATION
L0-R1 NOT REQUIRED
```

The author explicitly accepted L0. No L0-R1 is required. This supersedes the
historical AUTHOR REVIEW PENDING state without replacing its implementation
record or validation evidence. Current accepted state:

```text
L0 — PASS / COMPLETE / AUTHOR APPROVED
L1 — READY FOR SEPARATE AUTHOR AUTHORIZATION / NOT STARTED
LLM CODE-READINESS — NOT SATISFIED
BOOK PHASE 10 — BLOCKED / NOT STARTED
```

The separate publication authorization covers exactly `core/llm/contracts.py`,
`tests/test_llm_contracts.py` and this roadmap. Production/test content remains
the reviewed candidate; only this document's approval/provenance wording changes.
The 152-test PASS (146 L0 cases and six unchanged Workbench regressions), lifecycle
PASS and Git checks remain accepted evidence. No provider, notebook, scientific
runtime, installer or licence-audit execution is required merely for publication.

Publication starts from verified `HEAD = main = origin/main =
edd51738c7f6097ac2b530406ddbb36fa799265f`, after fetching origin, on
`codex/llm-v1-l0-closeout`. Stage only those three paths, verify the exact staged
set and whitespace, and create one commit: `Implement LLM V1 L0 contracts`.
Push the branch, fetch again and stop if `origin/main` moved from the baseline.
Otherwise fast-forward `main` to that commit, push without force, fetch, and
verify local/remote main and closeout branch equality, live GitHub contents and
a clean worktree. No merge commit, rebase, squash or cherry-pick is authorized.
The publication SHA and command evidence belong in the publication report.

The complete §16 prompt remains canonical with only its L0 approval provenance
updated. L1 scope is unchanged and execution is not authorized. STOP after
publication; neither approval nor publication satisfies LLM CODE-READINESS or
authorizes Book Phase 10.

## 16. Complete next implementation prompt — L1 (author authorized 2026-10-05)

L0 author acceptance is recorded in §15. The author explicitly authorized this
complete prompt on 2026-10-05 against published `3034fde78626b16518c3c26c59460bb7a4abb83a`.
The prompt below is preserved; authorization does not extend to L2 or the book.

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Execute only L1 — Routing, capabilities, profiles, cache and execution safety —
from doc/pyxcybsim_llm_v1_roadmap.md, using this complete section 16 prompt.
Before work, verify explicit author acceptance of L0 and separate authorization
for L1. L0 is PASS / COMPLETE / AUTHOR APPROVED as recorded in section 15;
L1 READY FOR SEPARATE AUTHOR AUTHORIZATION / NOT STARTED is not permission.
Do not execute L2 or Book Phase 10. Do not reopen the accepted architecture.

Read and follow:
- AGENTS.md
- .github/copilot-instructions.md
- doc/guia_operativa_agentes_pyxcybsim.md
- doc/documentation_lifecycle.md
- doc/pyxcybsim_licensing_and_distribution.md
- this roadmap, especially sections 3, 5.1–5.4, 5 cache/error/usage contracts,
  7–11, 15 and 16
- .github/prompts/action-execute-roadmap-phases.prompt.md
- .github/prompts/module-extend-python.prompt.md
- .github/prompts/module-create-python.prompt.md for new modules/tests

Classify as implementation in shared optional assistance/tooling. Identify
source/configuration authority and derived caches/resources. Fetch origin,
inspect HEAD/main/origin/main, branch and working-tree state. The L0 starting
revision was edd51738c7f6097ac2b530406ddbb36fa799265f; it is provenance, not a
future expected HEAD. Verify the then-current author-accepted L0 code/roadmap.
Stop on unexplained divergence or unrelated changes. Never reset, clean, stash,
discard, overwrite, merge or rebase user work. Preserve separately authorized
existing book changes; do not inspect or edit live book work unnecessarily.

Editable set (only where required by L1):
- core/llm/config.py, client.py, cache.py, __init__.py
- core/llm/providers/base.py, __init__.py, openai_provider.py,
  gemini_provider.py, groq_provider.py, local_http_provider.py
- core/llm/profiles.py (new)
- core/llm/state.py (new only if shared state location/schema services need it)
- core/llm/contracts.py and tests/test_llm_contracts.py for compatible refinements
- core/runtime_detection.py
- tools/agent/preflight_runtime.py only if a thin CLI adaptation is necessary
- tests/test_llm_client.py, tests/test_llm_providers.py,
  tests/test_llm_profiles.py, tests/test_llm_cache.py (new)
- tests/test_runtime_detection.py for focused LLM detection regressions
- bounded LLM SDK/minimum-native-IPython declarations in pyproject.toml,
  om_env.yml and om_ml.yml only after the early gate and only if necessary
- doc/pyxcybsim_llm_v1_roadmap.md: component/state decisions, L1 evidence/status
  and complete next L2 prompt
No hand editing requirements.txt or generated locks. No broad dependency update.

Read-only context before editing:
- all editable existing files and the L0 tests
- core/llm/ai_helper.py, rag.py, core/llm/tests/test_local_provider_smoke.py
- Workbench services/llm_assist_service.py, viewmodels/llm_assist.py,
  modes.py, settings.py, services/source_status.py and source-editor policy
- tests/gui/test_workbench_llm_prompt_assembly.py,
  tests/gui/test_workbench_import_smoke.py and source/detach policy tests
- existing product state conventions under gui/pyxcybsim_workbench/services/
  and project .pyxcybsim/ configuration; inspect actual resolvers before reuse
- pyproject.toml, om_env.yml, om_ml.yml and requirements.txt status/header
- packaging/build_portable.py, packaging/pyxcybsim_workbench.iss,
  THIRD_PARTY_NOTICES.md, INSTALL-TOOLCHAINS.md, tools/agent/license_audit.py
- tools/agent/run_tests.py, preflight_runtime.py and relevant current helpers
- model/experiment/dataset/metrics authority as needed for boundary verification;
  no scientific implementation changes
- current official SDK/protocol/model documentation for each claimed adapter;
  record dated links and separate external facts from repository/test evidence

MANDATORY EARLY GATE — before dependency/provider architecture commitment:
1. Identify the concrete proposed shipped A subset and each required B package,
   including HTTP transport and minimum native-IPython path. Review existing
   OpenAI/Groq/Gemini/generic HTTP adapters as candidates, not precleared choices.
2. Add a concrete decision row for EACH proposed component to this roadmap:
   component/version or bounded candidate; A–E category; chosen disposition;
   shipped? optional? external?; licence/distribution consequence; direct,
   transitive/native closure and size implications; evidence/unresolved blocker;
   owner; release claim; early gate status and any separate redistribution approval.
3. Inspect available licence texts/terms/provenance and closure information.
   Use existing read-only audit tooling where useful, but an environment metadata
   verdict is neither exact-artifact proof nor historical llm distribution clearance.
   Unresolved selections stay unselected and cannot become implicit A requirements.
   Obvious blockers must constrain design now. Mark qualified-interpretation
   obligations LEGAL REVIEW REQUIRED; do not give legal clearance by assumption.
4. Keep C runtimes/D services external and E generation/embedding weights absent
   by default. API support does not grant redistribution rights. Any proposed
   bundling requires separate exact identity/rights/author approval before commitment.
   This L1 run does not install/download runtimes or models.
5. Record native Python/IPython as mandatory, Jupyter AI optional with its actual
   distribution decision owned by L6. Do not inherit the complete llm/all graph.
   Repeat the early gate for every new later selection; carry obligations to L7.
   If no compliant concrete subset can support mandatory A, stop L1 as blocked
   before dependency or provider-architecture edits, with evidence and alternatives.

Implementation tasks after the early gate:
1. Preserve LLMClient, LLMConfig, AskResult and documented legacy imports; retain
   independent generation/embedding routing, injection and per-call overrides.
   Make unused routes, provider SDK imports and disabled caches lazy. Importing
   core.llm/contracts or core services must not need Qt/IPython/optional SDKs.
   Do not redesign or delete ai_helper.py; isolate its eager exports compatibly.
2. Consume L0 contracts rather than invent parallel GUI/notebook policies. Resolve
   LOCAL/HYBRID/CLOUD profiles into immutable snapshots; separate persona,
   provider/adapter, runtime/server, generation model and embedding model.
   LOCAL rejects remote/unknown forwarding. Keep explicit destination/capability
   manifests and per-stage egress; configured-only fallback is off by default.
   Record attempted and actual routes; a changed route/config/context needs consent.
3. Add supported/unsupported/unknown capability evidence and parameter constraints.
   Qualify adapters with fake SDK/HTTP fixtures. Reconcile google.generativeai
   imports against google-genai declarations using current official APIs and the
   selected early-gated SDK. Respect actual timeout/parameter/model support.
   Groq unsupported embeddings must fail clearly. Preserve original error causality;
   endpoint fallback must be explicit, bounded and provenance-visible.
   Do not add a dedicated Ollama adapter absent an evidenced generic-protocol gap;
   such a gap requires a bounded roadmap scope decision before adding a new file.
4. Enforce per-attempt timeout plus total deadline/retry budget. Distinguish transient
   rate limit from exhausted quota/auth failures, include response.status_code
   errors, honor cancellation and discard late results/partial cache writes.
   Keep honest optional usage/cost and separate attempt/wall/cache lookup timing.
   Validate embedding input, cardinality, response index/order, finite vectors,
   dimensions and task/model identity; never silently drop texts or fabricate vectors.
5. Implement a safe versioned cache namespace, default persistent payloads off for
   new user-facing profiles; preserve/document low-level legacy compatibility.
   Bind semantic identity to L0 fields, endpoints/revisions/policy/source/retrieval.
   Current policy must authorize cache use; cache records cannot replay consent.
   Add TTL/quota, atomic/concurrent write and corruption handling, scoped clearing,
   metadata-only logging and explicit plaintext retention. Do not destroy or
   auto-migrate .pkmetrics_llm_cache or its embedding directory.
6. Resolve exact user/project locations independent of CWD, portable vs installed
   launch and Start Menu. Shipped defaults/resources remain installation-owned;
   profiles/personas/privacy/references and selected project state stay outside
   replaceable payload. Implement explicit request > project > user > shipped
   resolution with sanitized provenance and policy intersection, no permission widening.
   No-project uses user/shipped defaults and leaves project context/index unselected.
   Read-only/unavailable storage must diagnose without falling back into installation.
7. Implement versioned profile/custom-persona configuration and cache state services,
   recoverable migrations, unknown/newer-schema diagnostics, retained custom defaults,
   upgrade preservation and explicit scoped deletion. Decide each supported retained
   category, including explicit inclusion/exclusion of optional history/drafts.
   No installer changes: L7 proves real upgrade/uninstall preservation. Deleting a
   reference must not delete external credentials; scoped cache deletion preserves source.
8. Keep secrets in approved stores, use references only in export/import/project files,
   sanitize endpoints/errors/provenance/logs and never dump environment values.
   Test export redaction with synthetic credentials and malicious field values.
   A reference type alone is not a secret scanner. Do not log prompt/response payloads
   by default or treat user/project instructions as tool authority.
9. Strengthen route/model-specific detection through shipped shared services.
   Configuration/capability preview performs no network call; opt-in probes need
   authorized destinations and synthetic/public context. CLI stays a thin adapter.
   Detection reports credential presence only. Do not run real probes in this phase
   without separate authorization. Never require repository tools for installed use.

Constraints:
- No Workbench send implementation, common prompt/assistance assembly (L2), RAG
  algorithms (L3), source workflows/validators, native magic implementation,
  Jupyter AI integration, notebook edits, package builds or installer changes.
- No changes to packaging scripts, notices, toolchain/licensing documents or audit
  tooling; L7 owns final exact-artifact integration. Record decisions in this roadmap.
- No runtime/model downloads/installations, paid calls or secret reads for tests.
- No autonomous file application, model imports, kernel/shell/tool/simulation actions.
- Preserve Standard declarative authority and Advanced review-first user-source
  behavior. Generated artifacts remain protected; no scientific meaning changes.
- Preserve units/time/solver/ZOH/state jumps/observables/datasets/metrics and external
  runtime boundaries. No LLM result or confidence constitutes scientific validation.
- No simulation_books edits, Book Phase 10, staging, commit or push. STOP after L1.

Validation from repository root in om_env:
First verify import origin with the exact project command:
conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"
If wrong, follow the canonical editable-install rule, never import hacks.

Create the four named new test files before executing this concrete focal set:
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_contracts.py tests/test_llm_client.py tests/test_llm_providers.py tests/test_llm_profiles.py tests/test_llm_cache.py tests/test_runtime_detection.py tests/gui/test_workbench_llm_prompt_assembly.py tests/gui/test_workbench_import_smoke.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
git diff --check

Fake tests must fail on unexpected sockets/provider construction/secret access;
cover four independent route combinations, unused-route laziness, optional-import
boundaries, unsupported/null parameters, auth/quota/HTTP errors, deadlines/retries/
cancel/late results, embedding integrity/order/task identity, endpoint fallback,
stale consent, cache collisions/corruption/concurrency/TTL/quota/scoped clearing,
attempted/actual/cached provenance and accurate unknown usage/cost. Cover installed
state resolution via synthetic roots, no-project/different CWD/read-only storage,
precedence, versioned recoverable migration, upgrade preservation, secret-free
export and explicit deletion without source/external-secret loss. These are service
tests, not D1/D2 installed acceptance. No real-provider PASS from fake evidence.

Classify any failure before edits: environment/import origin, Windows permission,
stale test/API mismatch, missing source, external runtime, production regression
or scientific issue. Use managed escalation after permission symptoms and keep
the canonical command unchanged. Follow the monitored five-minute assessment
contract; never leave silent unbounded commands. Do not patch science for tooling.

Acceptance:
- early concrete-subset gate and per-component records complete before selection;
  no unresolved implicit dependency or false historical distribution clearance;
- focused tests pass from saved files; existing review-first/import contracts preserved;
- LOCAL cannot egress remotely; no silent fallback or hidden call; secrets/payloads
  absent from default logs/exports; safe state/cache lifecycle and legacy preservation;
- shared installed services/resource boundary explicit; native IPython requirement
  retained without Jupyter AI; exact D1/D2/licence obligations carried to L7;
- only authorized files changed, no scientific or book action.

Closeout: record files inspected/changed, preserved interfaces/contracts, component
decisions/evidence/blockers, state locations/categories/migration/deletion decisions,
exact commands/exits/logs, fake vs real evidence, skips, risks and final Git status.
Write the complete next L2 prompt into the current roadmap from saved L1 code,
including installed-resource/user-state consumption and inherited distribution gates.
Report L1 PASS / IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING only after
required validation; never declare author approval. L2 requires separate acceptance
and authorization. LLM CODE-READINESS remains NOT SATISFIED; Book Phase 10 remains
BLOCKED / NOT STARTED. Leave changes unstaged, do not commit or push. STOP.
```

## 17. L1 execution record and technical closeout (2026-10-05)

Historical initial implementation closeout:
**L1 — PASS / IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING**.
This initial PASS was superseded by independent review:
**L1 TECHNICAL / ARCHITECTURE REVIEW FAIL; L2 NOT READY; L1-R1 REQUIRED**.
The review accepted the architecture and early distribution decisions; the
bounded author-authorized correction and its evidence are recorded below.
Before any provider/dependency edit,
`git fetch origin` exited 0, HEAD/main/origin/main equalled
`3034fde78626b16518c3c26c59460bb7a4abb83a`, and `git status --short` was empty.
The exact §16 import-origin command exited 0 in `om_env`, resolving `core` to
this checkout. L0 approval and the complete §16 prompt were verified on `main`.

### Mandatory early component gate

Engineering outcome: **PASS for the bounded subset below**, not legal clearance
or final distribution acceptance. The native path is Python plus IPython, without
Jupyter AI. Shared services depend on the standard library; generic HTTP uses
HTTPX. Cloud SDKs remain independently optional, post-install dependencies.
No dependency is installed by this run and no runtime/model is downloaded.

Evidence P: current installed `METADATA`, dependency markers and available
`dist-info/licenses`/`LICENSE` texts inspected on 2026-10-05. Canonical read-only
audit command `conda run --no-capture-output -n om_env python tools/agent/license_audit.py --report notes/agent-runs/2026-10-05/llm-l1-early-license-audit.md`
exited 0 (185 environment components; zero unresolved metadata). This is closure
discovery input, **not clearance of the historical 161-component llm graph**.
Versions below are concrete inspected candidates, not generated locks or an
assertion that those bytes already ship. A changed selection repeats this gate.

For every bundled B row: shipped = proposed for L7, optional = no in the selected
native product subset, external = no; disposition = **bundled**. Owner is L1
selection / L7 exact-artifact closure. Release claim is candidate only, gate is
early PASS with final payload/hash/notice/size evidence PENDING. No separate
runtime/weight redistribution approval is inferred. Pure Python size is expected
to be small relative to the existing scientific/Qt payload, but is not measured
installer evidence; L7 must measure the exact closure, including shared files.

| Component / concrete or bounded candidate | Category / disposition; shipped / optional / external | Licence/distribution consequence; closure/native/size implications | Evidence; unresolved blocker; owner; release claim; gate |
|---|---|---|---|
| PyxCybSim L1 services at this candidate | A / bundled; yes / no / no | BSD-3-Clause project code; standard library policy/state/cache; no scientific dependencies added | Repository LICENSE and §16; no early blocker; L1/L7; fake-first implementation validated below, installed acceptance pending; early PASS |
| CPython 3.12 existing product runtime | A host / retain; yes / no / no | Existing PSF/native OpenSSL/SQLite runtime and CRT obligations retained; no new runtime distribution | Distribution authority §5.8 and current packaging; exact L7 native inventory pending; L7; no new approval; early PASS |
| httpx 0.28.1 (`>=0.28.1,<0.29`) | B / bundled | BSD-3-Clause; anyio, certifi, httpcore, idna; no HTTP2/SOCKS/CLI extras | P + upstream licence/API below; no early blocker; L1/L7; candidate; early PASS |
| httpcore 1.0.9 | B / bundled | BSD-3-Clause; h11, certifi; sync transport, no native extension | P; final artifact pending; L7; candidate; early PASS |
| anyio 4.15.1 | B / bundled | MIT; idna and Python-version-dependent typing-extensions; no trio extra | P; final artifact pending; L7; candidate; early PASS |
| idna 3.20 | B / bundled | BSD-3-Clause; no runtime dependency extras | P; final artifact pending; L7; candidate; early PASS |
| h11 0.16.0 | B / bundled | MIT; pure Python HTTP parser | P; final artifact pending; L7; candidate; early PASS |
| typing-extensions 4.16.0 | B / bundled | PSF-family licence; pure Python compatibility definitions | P; final artifact pending; L7; candidate; early PASS |
| certifi 2026.7.22 | B / bundled | MPL-2.0 certificate bundle: retain licence and make corresponding covered source available; do not equate this with notice-only clearance | P licence identifies Mozilla-derived bundle; LEGAL REVIEW REQUIRED for release obligation interpretation; L7; distribution claim blocked pending discharge; early conditional PASS |
| IPython 9.17.1 (`>=9.17.1,<10`) | B / bundled | BSD-3-Clause; mandatory installed native frontend dependency; closure below, no Jupyter AI/kernel/server extras | P + upstream licence; native service qualification L6 and installed proof L7 pending; L1/L6/L7; candidate; early PASS |
| colorama 0.4.6 | B / bundled | BSD-3-Clause; Windows IPython terminal dependency | P; final artifact pending; L7; candidate; early PASS |
| ipython-pygments-lexers 1.1.1 | B / bundled | BSD-3-Clause; depends on Pygments | P; final artifact pending; L7; candidate; early PASS |
| jedi 0.20.0 | B / bundled | MIT; depends on parso; no dev/docs extras | P; final artifact pending; L7; candidate; early PASS |
| parso 0.8.7 | B / bundled | MIT plus PSF-derived tokenizer/parser files; retain both notices | P licence explicitly identifies stdlib-derived files; final artifact pending; L7; candidate; early PASS |
| matplotlib-inline 0.2.2 | B / bundled | BSD-3-Clause; traitlets; no test extras | P; final artifact pending; L7; candidate; early PASS |
| prompt-toolkit 3.0.53 | B / bundled | BSD-3-Clause; wcwidth | P; final artifact pending; L7; candidate; early PASS |
| wcwidth 0.8.5 | B / bundled | MIT; inspect vendored Unicode data notices in exact artifact | P; final artifact pending; L7; candidate; early PASS |
| psutil 7.2.2 | B / bundled | BSD-3-Clause; Windows native extension, wheel/CRT provenance and size must be audited | P; exact native artifact pending; L7; candidate; early PASS |
| Pygments 2.21.0 | B / bundled | BSD-2-Clause; existing shared dependency, count size once | P; final artifact pending; L7; candidate; early PASS |
| stack-data 0.6.3 | B / bundled | MIT; executing, asttokens, pure-eval | P; final artifact pending; L7; candidate; early PASS |
| executing 2.2.1 | B / bundled | MIT; no test extras | P; final artifact pending; L7; candidate; early PASS |
| asttokens 3.0.2 | B / bundled | Apache-2.0; retain licence/notice as applicable | P; final artifact pending; L7; candidate; early PASS |
| pure-eval 0.2.4 | B / bundled | MIT; no test extras | P; final artifact pending; L7; candidate; early PASS |
| traitlets 5.16.1 | B / bundled | BSD-3-Clause; no runtime extras | P; final artifact pending; L7; candidate; early PASS |
| openai 2.44.0 (`>=2.44,<3`) | B / post-install optional; no / yes / no | Apache-2.0 SDK; HTTPX/anyio/pydantic/distro/sniffio/typing-extensions plus jiter native and tqdm MPL/MIT; none implicitly shipped | P; no mandatory-A dependency; optional closure/native/size release proof pending L7; L1/L7; fake qualification only; early PASS for exclusion from bundle |
| groq 1.5.0 (`>=1.5,<2`) | B / post-install optional; no / yes / no | Apache-2.0 SDK; HTTPX/anyio/pydantic/distro/sniffio/typing-extensions; pydantic-core native closure stays optional | P; optional artifact proof pending L7; L1/L7; generation fixture only; early PASS for exclusion |
| google-genai 2.10.0 (`>=2.10,<3`) | B / post-install optional; no / yes / no | Apache-2.0 SDK; HTTPX/anyio/pydantic, google-auth[requests], requests, tenacity, websockets, distro/sniffio; auth crypto/native closure remains optional; no tokenizer/torch extras | P; optional exact closure/size pending L7; L1/L7; fixture only; early PASS for exclusion |
| google-generativeai legacy SDK | B / not selected; no / yes / no | Remove adapter dependence, not installed software; no parallel legacy Google stack selected | Existing import/declaration mismatch; L1; unsupported adapter path; early PASS for exclusion |
| Jupyter AI 3.0.0b9 and full llm/all graph | B / notebook/developer-only pending L6 decision; no / yes / no | Existing declarations are not the native product subset; large frontend/provider graph excluded | P and §8; L6 owns later selected version/closure; no product qualification; early PASS for exclusion |
| ipywidgets / JupyterLab / ipykernel | B / notebook/developer-only in L1; no / yes / no | Legacy integration remains lazy; not required for native Python/IPython services | Existing sources; L6 integration decision pending; no added bundle; early PASS for exclusion |
| Ollama / Anaconda AI Navigator / other compatible servers (user-selected versions) | C / external; no / yes / yes | API compatibility grants no runtime redistribution rights; no added installer size | Official protocol docs and §5.2; any future bundling LEGAL REVIEW REQUIRED plus author approval; L6/L7; external-only; early PASS |
| OpenAI / Groq / Gemini hosted APIs (user account) | D / external; no / yes / yes | Service terms, privacy and authorized egress separate from SDK licence; no payload contribution | Official APIs; account/model qualification later, LEGAL REVIEW REQUIRED where terms interpretation needed; L6; no real-provider PASS; early PASS |
| All generation and embedding weights, including Nomic | E / absent; no / yes / external if user supplies | No weight redistribution, downloads or model-size addition; future exact model/licence/hash requires separate approval | §5.2 and author authorization; L6/L7; absence only; early PASS |

The certifi obligation is identified and bounded: covered files stay discrete,
unmodified and attributable, with corresponding source delivery tracked to L7.
It is not an unresolved choice smuggled into A; final legal/distribution claims
remain blocked until the obligation is discharged. No whole-environment bundle
or change to D1/D2 packaging is authorized here.

External API/licence evidence checked 2026-10-05 (not runtime evidence):
[HTTPX API](https://www.python-httpx.org/api/),
[HTTPX licence](https://raw.githubusercontent.com/encode/httpx/0.28.1/LICENSE.md),
[IPython licence](https://raw.githubusercontent.com/ipython/ipython/9.3.0/LICENSE),
[OpenAI Responses](https://developers.openai.com/api/reference/python/resources/responses/methods/create),
[OpenAI embeddings](https://developers.openai.com/api/reference/resources/embeddings/methods/create),
[Google SDK](https://googleapis.github.io/python-genai/),
[Groq SDK](https://github.com/groq/groq-python),
[Ollama compatibility](https://docs.ollama.com/api/openai-compatibility).
The attempted Anaconda REST tutorial URL was unavailable; Anaconda is retained
as an external candidate, not newly qualified. Model-specific support stays
explicit/unknown until evidence is supplied; protocol support is not model proof.

### Implemented architecture, contracts and evidence limits

Affected layer: optional shared LLM assistance infrastructure and its thin
runtime-preflight adapter. Source authority is `core/llm/`, L0 contracts and the
bounded `pyproject.toml` declarations. State JSON and SQLite caches are derived
user/project artifacts; no generated dependency snapshot was edited.

`LLMClient`, `LLMConfig`, `AskResult`, legacy imports, injection and per-call
overrides remain available. Package and provider exports are lazy. Unused
generation/embedding routes do not construct an SDK or touch a network/cache.
Cloud SDKs are optional imports at construction. The two new extras are
`llm-native` (HTTPX/IPython) and `llm-providers` (optional cloud SDK candidates);
historical `llm`/`all` are unchanged and are not a release bundle definition.

Providers expose L0 supported/unsupported/unknown capability descriptors with
protocol/fixture evidence. OpenAI uses Responses and indexed embeddings; Groq
uses chat generation and rejects embeddings. Gemini now uses `google.genai`,
the inspected current typed configuration, millisecond request timeouts, one
SDK attempt and explicit task types. SDK-internal retries are disabled. The
generic HTTP adapter serves compatible external servers, including the Ollama
API shape, without a dedicated Ollama adapter or runtime/weight distribution.
Unsupported parameters fail explicitly; optional null parameters are omitted.
Model-specific support beyond the descriptor remains unknown, not inferred
from SDK presence. No Anaconda-server or other real-provider qualification is
claimed.

Profile resolution consumes L0 snapshots. Request > project > user > shipped
selection is intersected with user/project privacy permission; precedence never
widens permission. LOCAL rejects remote and unknown locality and requires a
declared local/private destination; HYBRID permits separately authorized local
and remote stages; CLOUD retains explicit remote egress consent. Generation and
embedding have independent provider/runtime/endpoint/model identities. Tests
exercise local/local, local/cloud, cloud/local and cloud/cloud. A private address
alone is not proof that a server cannot forward: the trusted runtime manifest
and L0 locality/forwarding policy remain required inputs.

Product calls require immutable L0 preview/authorization matching the canonical
transport payload, selected profile, settings, context and retention plan.
`bind_settings(profile, cfg)` binds execution and retention hashes;
`serialized_payload(operation, payload)` supplies the exact transport JSON;
`client.cache_plan(operation, enabled)` hashes effective persistence, location,
schema, scope, plaintext status, TTL and quota without creating storage.
Changed parameters, model, policy, endpoint, context or cache scope require a
new preview/authorization. Low-level legacy calls without a product profile
remain explicitly unverified and do not acquire a LOCAL/product consent claim.
L2 will assemble the common user-facing service; it is not implemented here.

The client enforces per-attempt timeout, monotonic total deadline and one global
attempt budget (`max_retries + 1`, including explicit route fallback). Auth,
permission and exhausted-quota failures are not retried. Transient HTTP/rate-limit
failures use bounded exponential delay and Retry-After. SDK raw error causes are
preserved, while public errors use safe codes. Cancellation, stale authorization
or deadline expiry prevents accepting late results or committing a pending
cache transaction. An abandoned in-flight worker retires the client and requests
transport closure; callers must create a fresh client. Python cannot forcibly
stop a remote server or arbitrary injected worker, so cancellation is not a
claim that the provider stopped processing/billing. A completed transaction
cannot be retroactively cancelled.

Embeddings require a nonempty ordered sequence of nonempty NUL-free strings;
identity preprocessing preserves whitespace and cardinality. Adapters reject
missing/duplicate/out-of-range indexes, count mismatches, inconsistent or wrong
dimensions and nonfinite values. Prefix/task/model/dimension/normalization and
preprocessing identity participate in cache identity. Batches commit atomically;
no partial vector result is accepted. Gemini task-type support is explicit;
other adapters reject unsupported task types instead of silently ignoring them.

Fallback is off by default. Only previewed configured routes may be attempted;
local endpoint fallback is separately ordered/configured and only follows
404/501 within the same timeout budget. Endpoint paths cannot escape origin;
credential-bearing URLs, unsafe paths, redirects and environment proxy routing
are rejected/disabled. Cleartext HTTP is limited to loopback. Provenance records
attempted routes, actual route and local endpoint attempts/actual endpoint.
Cache hits contain zero current attempts and retain origin provenance separately.
Usage and cost are unknown (`None`) when absent; zero cost is not fabricated.
Wall, attempt and cache-lookup times are separate. `last_embed_meta` carries
embedding provenance while preserving the existing vector-list return API.

### Cache and state lifecycle decisions

Cache schema is SQLite v3 under
`<cache-root>/llm-v3/{generation,embedding,index}/cache.sqlite3`. Product cache
roots are `<user-state>/cache` or `<project-state>/cache` when an explicit project
is selected. The index scope is reserved lifecycle infrastructure, not L3 RAG.
Default TTL is 86400 seconds and serialized payload quota is 33554432 bytes;
SQLite structural overhead is additional, so this is not a total-directory
disk-size guarantee. Writes use transactions, concurrent-writer serialization
and eviction. TTL expiry/corrupt records miss safely; corrupt databases remain
intact until explicit scoped clearing, and newer schemas fail closed. Clearing
uses the exact scope, secure-delete/VACUUM where valid, and never clears legacy
JSON caches or source files. Existing `.pkmetrics_llm_cache` and embedding JSON
are neither read as v3 nor automatically migrated/deleted. New caches have their
own ignore file. No encryption or forensic-erasure guarantee is claimed.

Persistent payloads default off for new product profiles; both resolved privacy
and per-call cache intent must allow them. Legacy cache defaults remain compatible
but write only a new namespace. Semantic keys bind routes, revisions, parameters,
persona, prompts, profile/policy, source/context/request/retrieval and embedding
identity. A cache record never replays authorization. Corruption diagnostics
contain codes, not stored prompts or provider bodies.

State schema is v2. Exact default Windows user root:
`%LOCALAPPDATA%/PyxCybSim/llm`; if LOCALAPPDATA is absent, the explicit fallback is
`~/.local/share/PyxCybSim/llm`. An explicitly supplied absolute user root is
supported for installed hosts/tests. The selected existing project root maps to
`<project>/.pyxcybsim/llm`. Each owner has `settings.json`; neither project nor
project context/index is inferred from CWD. Installation identity uses the
canonical `core.config.paths.installation_tree_root`; writes inside the whole
replaceable installation tree, owner overlap and linked scope escapes fail.
No-project operation uses user/shipped defaults and creates no project folder.

User state owns profile/persona definitions, credential references, defaults
and privacy. Project state owns selection IDs and restrictive context policy,
not independent credential values or profile copies. `StateStore.selected_profile`
loads those selections; the unconfigured shipped LOCAL default has no usable
routes and cannot execute. Reads create nothing. Exclusive lock plus atomic
replace protects writes; read-only, corrupt, unknown/newer or locked storage
produces explicit diagnostics without fallback into installation. A crashed
writer can leave `settings.lock`; recovery requires inspecting/removing that
specific stale lock, not discarding settings.

Migration is explicit v1 -> v2, preserves exact original bytes in
`settings.v1.backup.json`, validates before replacement and refuses conflicting
backups. Synthetic replacement of installation roots preserves custom user
state. This is service-level upgrade evidence, not an installer/uninstall test.
Deletion requires the L0 confirmed scope hash and exact owner/category/selection:
one profile/persona/default/privacy/reference/project selection or one cache
scope. It leaves other owners, source files and external credentials intact.
Migration backups are retained for recovery; deleting a current selection is
not deletion of its historical backup. No conversation history/drafts persist,
and no legacy conversation migration or deletion is performed.

Credentials are resolved only for an executed route from a declared reference
or trusted injected resolver. State/export schemas exclude credential values;
synthetic known-secret and malicious-field tests exercise rejection, including
credential URLs. The conservative scanner is not a proof against arbitrary
unknown secrets. Default diagnostics are allowlisted/sanitized and do not log
prompt/response payloads. Original vendor exceptions remain chained for trusted
diagnosis; callers must not expose raw traceback/cause text as sanitized output.
Trusted injected transports/resolvers remain responsible for their own behavior.

`check_llm` performs route/model/capability/package/credential-presence checks
without constructing SDKs or networking. CLI profile/root options delegate to
the same installed services. `probe_llm` is a separate opt-in authorized fixed
public probe, capped to 16 output tokens, with no project context or cache.
Its tests use fakes; no real probe was run. Shared services do not require CLI
scripts, a checkout, Qt or IPython during ordinary import/configuration preview.

### Exact inspection and change inventory

Inspected authoritative files (relevant sections/searches where appropriate):

- `AGENTS.md`, `.github/copilot-instructions.md`,
  `doc/guia_operativa_agentes_pyxcybsim.md`, `doc/documentation_lifecycle.md`,
  `doc/pyxcybsim_licensing_and_distribution.md`, this roadmap;
  `.github/prompts/action-execute-roadmap-phases.prompt.md`,
  `.github/prompts/module-extend-python.prompt.md`,
  `.github/prompts/module-create-python.prompt.md`.
- `core/llm/contracts.py`, `core/llm/config.py`, `core/llm/client.py`,
  `core/llm/cache.py`, `core/llm/__init__.py`, `core/llm/ai_helper.py`,
  `core/llm/rag.py`, `core/llm/tests/test_local_provider_smoke.py`,
  `core/llm/providers/__init__.py`, `core/llm/providers/base.py`,
  `core/llm/providers/openai_provider.py`, `core/llm/providers/groq_provider.py`,
  `core/llm/providers/gemini_provider.py`,
  `core/llm/providers/local_http_provider.py`, `core/runtime_detection.py`,
  `core/config/paths.py`; newly saved `core/llm/profiles.py`, `core/llm/state.py`.
- `gui/pyxcybsim_workbench/services/llm_assist_service.py`,
  `gui/pyxcybsim_workbench/viewmodels/llm_assist.py`,
  `gui/pyxcybsim_workbench/services/workbench_config_service.py`,
  `gui/pyxcybsim_workbench/services/workbench_ui_config_service.py`,
  `gui/pyxcybsim_workbench/services/source_status.py`,
  `gui/pyxcybsim_workbench/widgets/source_editor.py`,
  `gui/pyxcybsim_workbench/modes.py`, `gui/pyxcybsim_workbench/settings.py`.
- `tests/test_llm_contracts.py`, `tests/test_runtime_detection.py`,
  `tests/gui/test_workbench_llm_prompt_assembly.py`,
  `tests/gui/test_workbench_import_smoke.py`,
  `tests/gui/test_workbench_source_status.py`,
  `tests/gui/test_workbench_detach_mode_policy.py`; newly saved
  `tests/test_llm_client.py`, `tests/test_llm_providers.py`,
  `tests/test_llm_profiles.py`, `tests/test_llm_cache.py`.
- `pyproject.toml`, `om_env.yml`, `om_ml.yml`, `requirements.txt` header/status,
  `packaging/build_portable.py`, `packaging/pyxcybsim_workbench.iss`,
  `THIRD_PARTY_NOTICES.md`, `INSTALL-TOOLCHAINS.md`, `LICENSE`,
  `tools/agent/license_audit.py`, `tools/agent/run_tests.py`,
  `tools/agent/preflight_runtime.py`; installed package metadata/licence files
  for the concrete §17 candidates and the dated official sources above.

Exact changed file set (21 paths; all unstaged):

```text
core/llm/__init__.py
core/llm/cache.py
core/llm/client.py
core/llm/config.py
core/llm/profiles.py                         NEW
core/llm/state.py                            NEW
core/llm/providers/__init__.py
core/llm/providers/base.py
core/llm/providers/gemini_provider.py
core/llm/providers/groq_provider.py
core/llm/providers/local_http_provider.py
core/llm/providers/openai_provider.py
core/runtime_detection.py
tools/agent/preflight_runtime.py
pyproject.toml
tests/test_llm_cache.py                      NEW
tests/test_llm_client.py                     NEW
tests/test_llm_profiles.py                   NEW
tests/test_llm_providers.py                  NEW
tests/test_runtime_detection.py
doc/pyxcybsim_llm_v1_roadmap.md
```

L0 contracts/tests and GUI code are unchanged. Standard declarative authority,
Advanced review-first behavior, generated-artifact protection, immutable consent,
scientific validation separation and A–E ownership remain binding. No model,
`.modelspec`, `.experimentspec`, units, time, ZOH/state jump, solver, observable,
dataset/export, metrics or OpenModelica/FMU boundary changed.

### Initial L1 saved-file validation and final state (pre-review)

Commands executed from the repository root, not a live notebook/kernel:

```powershell
git fetch origin
git rev-parse HEAD main origin/main
git status --short
conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"
conda run --no-capture-output -n om_env python tools/agent/license_audit.py --report notes/agent-runs/2026-10-05/llm-l1-early-license-audit.md
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_contracts.py tests/test_llm_client.py tests/test_llm_providers.py tests/test_llm_profiles.py tests/test_llm_cache.py tests/test_runtime_detection.py tests/gui/test_workbench_llm_prompt_assembly.py tests/gui/test_workbench_import_smoke.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
git diff --check
git diff --cached --exit-code
```

Fetch, revision checks, exact import-origin and early audit exited 0. No import
repair, dependency installation or Windows managed-escalation retry was needed.
Audit artifact: `notes/agent-runs/2026-10-05/llm-l1-early-license-audit.md`.
Focal wrapper logs share this exact prefix:
`notes/agent-runs/2026-10-05/pytest_sandbox_tests_test_llm_contracts.py_tests_test_llm_client.py_tests_test_llm_providers.py_tests_test_llm_`.

| Log suffix | Wrapper exit | Result / classification |
|---|---|---|
| `181636.log` | 1 | 227 passed, 1 failed: quota test fixture allowed both records at 220 bytes; narrowed test fixture to 180. Test-expectation issue, not evidence of a production regression. The wrapper's recorded exit is authoritative despite the outer shell reporting zero. |
| `181809.log` | 0 | Focal suite passed after that fixture correction. Subsequent safety cases justified another run. |
| `182322.log` | 0 | 291 passed, 11.50 s. |
| `182649.log` | 0 | Final saved-code focal suite: **292 passed, 11.64 s**; wrapper duration 13.265 s; ordinary exit, no watchdog timeout. |

The focal set covers all four route combinations, optional-import and unused-route
laziness, auth/quota/HTTP and parameter errors, deadlines/retries/cancellation/late
results, embedding integrity/order/tasks, explicit endpoint and route fallback,
stale consent and cache retention changes, semantic collisions, corruption,
concurrent writes, TTL/quota/scoped clear, attempted/actual/cached provenance,
unknown usage/cost, synthetic installed/user/project roots, no-project/CWD,
read-only storage, precedence/migration/upgrade, secret-free exports and explicit
deletion. Fixtures block unintended network/provider construction; HTTP tests
use mock transports. Current Google SDK DTO construction is local API-shape
evidence, not a Gemini service call.

The unchanged GUI suite emitted PySide6/libshiboken already-deleted widget
tracebacks during teardown and an IPKernel parent-exit warning after its passing
tests. This observation is retained as a limitation; baseline causality was not
established and GUI teardown code was not changed. No claim of real GUI/provider
end-to-end acceptance follows from this focal PASS.

Final lifecycle check: PASS, exit 0; final `git diff --check`: exit 0;
`git diff --cached --exit-code`: exit 0. These commands emit no separate canonical
log file. Git remains on `main` at the verified baseline with exactly the 21
listed unstaged paths (15 modified, 6 new), no staged content, commit or push.
The complete §16 fenced prompt is preserved from published main.

Evidence classification: deterministic fake/fixture plus static source/API and
synthetic state-root evidence. Real OpenAI/Groq/Gemini calls, Ollama downloads,
Anaconda execution and Modelica/FMU/R/PKNCA runtime qualification were not run.
No scientific notebook/export, D1/D2 installation, packaging build, installer
upgrade/uninstall, native IPython integration or final licensing acceptance was
performed. Exact optional SDK/native closure, installer size, covered-source and
notice obligations remain with L6/L7; **LEGAL REVIEW REQUIRED** where identified
above. These checks are not substituted by the fake suite.

```text
L1 — PASS / IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING
L2 — READY FOR SEPARATE AUTHOR AUTHORIZATION / NOT AUTHORIZED
LLM CODE-READINESS — NOT SATISFIED
BOOK PHASE 10 — BLOCKED / NOT STARTED
```

### L1-R1 authorization and pre-change reproducibility gate

The author authorized only R1-01 through R1-07, preserving the local 21-path
unstaged L1 candidate. Fetch succeeded; HEAD/main/origin/main remained
`3034fde78626b16518c3c26c59460bb7a4abb83a`; index was empty. Exact import-origin
check passed. No candidate reset/reconstruction or unrelated path was needed.

Before environment edits: **NO NEW COMPONENT SELECTION**. R1-01 through R1-06
require **NO DEPENDENCY CHANGE REQUIRED**. R1-07 makes the already gated five
direct Python dependencies explicit/bounded in developer environment authorities.
The §17 per-component A–E decisions, closure/native/size evidence and obligations
remain binding; no new D1/D2 payload selection or legal clearance follows.

| Dependency | Why required; production/test/dev/optional | pyproject owner | om_env.yml disposition | om_ml.yml disposition | D1/D2 / external-runtime relation / gate |
|---|---|---|---|---|---|
| HTTPX >=0.28.1,<0.29 | Generic HTTP and cloud SDK transport; mock HTTP tests; optional runtime path, required L1 dev validation | llm-native (unchanged in R1) | Add direct conda-forge declaration | Add same direct dependency: specialized environment also develops local/LLM transports | B proposed native subset; communicates with external C/D, no runtime bundle; existing early PASS, certifi covered-source/legal obligations retained |
| IPython >=9.17.1,<10 | Selected native frontend dependency, existing notebook compatibility; dev/native optional feature | llm-native (unchanged in R1) | Add direct conda-forge declaration rather than rely on Jupyter transitivity | Add direct declaration because specialized ML/LLM interactive workflows use it | B proposed native subset; no new Jupyter AI integration; existing early PASS; L6/L7 qualification pending |
| openai >=2.44,<3 | Optional selected OpenAI adapter development/runtime | llm-providers (unchanged in R1) | Bound existing pip entry | Bound existing pip entry for specialized provider development | B post-install optional; D external; existing early PASS for exclusion, exact closure pending |
| google-genai >=2.10,<3 | Optional selected Gemini adapter and offline typed-config test | llm-providers (unchanged in R1) | Bound existing pip entry | Bound existing pip entry for specialized provider development | B post-install optional; D external; existing early PASS for exclusion, exact closure pending |
| groq >=1.5,<2 | Optional selected Groq generation adapter development/runtime | llm-providers (unchanged in R1) | Bound existing pip entry | Bound existing pip entry for specialized provider development | B post-install optional; D external; existing early PASS for exclusion, exact closure pending |

No new dependency is added to project base dependencies, historical llm/all/Jupyter
graphs, or generated locks. No Ollama Python SDK, server/toolchain or model weight
is selected. Development declarations are separate from package extras and from
the final distributed payload. LEGAL REVIEW REQUIRED items from the early gate
remain with L7. Static reconciliation and correction validation follow at closure.

### L1-R1 implementation closeout and required self-audit

Historical R1 implementation closeout, superseded by the focal review recorded
below; its PASS/FAIL evidence is preserved rather than rewritten.

**L1-R1 — PASS / IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING**.
The corrections below supersede the review failure as an implementation claim,
not as independent review acceptance or author approval. No L2 code was executed.

| Review item | Files / symbols and exact correction | Regression evidence | Result / remaining limitation |
|---|---|---|---|
| R1-01 cache/cancellation/deadline | `core/llm/client.py::LLMClient._execute`, `core/llm/cache.py::DiskCache.set`, `_connect`, `discard_write`: guard all write outcomes including quota skip/suppressed failure/rollback; nonblocking SQLite lock operations with <=10 ms guarded polling bounded by remaining deadline; final guard after storage and when disabled; retract only the exact committed record on terminal cancellation; terminal error metadata and returned wall time include persistence delay. Stored provenance uses `pre_store_seconds`, not an unmeasurable terminal persistence time. | `tests/test_llm_client.py::test_storage_failure_still_enforces_terminal_state` (generation/embedding x cancellation/fake-clock expiry), `test_terminal_after_store_retracts_exact_record` (same matrix), `test_wall_time_includes_successful_or_suppressed_persistence`, `test_cancel_during_cache_commit_rolls_back`; `tests/test_llm_cache.py::test_sqlite_lock_wait_obeys_operation_budget_and_rolls_back`, `test_quota_skip_still_runs_terminal_guard`, existing atomic/concurrency tests | PASS. No success/record on tested terminal paths, correct attempted/actual route and terminal wall time. SQLite contention does not receive an independent 2-second busy timeout. Native OS disk operations are not forcibly interruptible; terminal state is checked when they return. |
| R1-02 injected provider identity | `core/llm/profiles.py::route_from_config`, `core/llm/client.py::_primary`, `_provider`: injected name, declared capabilities (or legacy callable capability evidence) and provider-specific embedding default define effective identity; unbound injections get a per-client opaque cache namespace and explicitly UNKNOWN locality. An optional `route_identity` value/callable declares an exact route; product injection and route factories must return that authorized descriptor before dispatch. | `test_injected_effective_identity_defaults_capabilities_and_cache_separation`, `test_product_injection_must_match_exact_authorized_descriptor`, preserved single/dual injection and four-route tests | PASS. Two providers with identical config cannot collide. Unbound injected caches intentionally do not share across clients; stable sharing requires an explicit descriptor. The trusted injection implementation must honor its declaration; injection itself confers no local trust. |
| R1-03 structured quota classification | `core/llm/providers/base.py::structured_error_code`, `core/llm/client.py::_error_code`, retry budget handling: read only known code/type/status fields from SDK body or <=16 KiB already-buffered HTTP bytes, normalize an allowlist before status fallback. Exhausted quota/auth/config errors are nonretryable; temporary rate limit remains retryable. The last causal code survives exhausted global retry/fallback budget. | `tests/test_llm_providers.py::test_structured_http_error_controls_retry_and_provider_fallback` (quota/rate-limit x explicit fallback on/off), `test_structured_error_reader_is_bounded_and_allowlisted`, existing auth/quota tests | PASS. Exact counts and provider-fallback decisions checked; original HTTP exception remains chained. Unknown/oversized structures use safe status-based classification, not guessed quota semantics. No vendor body enters public metadata/logs/cache. |
| R1-04 failed endpoint provenance | `core/llm/providers/local_http_provider.py::generate` attaches bounded protocol labels to HTTP/schema/deadline failures; coordinator accumulates them across retries in result/error `meta["endpoint_attempts"]`, separate from L0 route provenance. | `test_failed_endpoint_fallback_preserves_history_and_cause` (404 responses -> chat HTTP/schema failure), `test_endpoint_history_accumulates_across_coordinator_retry`, structured HTTP tests | PASS. Ordered labels survive terminal errors, later success and cached origin. Labels identify configured protocol endpoints; no URLs/bodies are logged and endpoint fallback is not provider fallback. |
| R1-05 malformed Responses | `LocalHTTPProvider._post_json`, `_responses_text`, `generate`: require completed recognized envelope with list output and typed assistant message/content; distinguish text, explicit empty and refusal via `response_condition`. Invalid envelopes raise safe `provider_invalid_response`, preserve cause and do not fallback/retry/cache. | `test_malformed_responses_never_succeed_fallback_or_cache` (9 malformed fixtures), `test_responses_recognized_text_refusal_and_empty` | PASS. Generic adapter claims the validated message/text/refusal subset only; unknown output types fail closed, not a claim of tool/reasoning payload support. |
| R1-06 SDK/credential/config diagnostics | `ProviderDiagnostic` in `providers/base.py`; OpenAI/Groq/Gemini constructors; client classifier/credential resolution: explicit `provider_sdk_unavailable`, `credential_missing`, `provider_configuration_invalid`, nonretryable and causally chained. Ordinary imports stay lazy. | `test_selected_missing_sdk_or_credential_is_explicit` (3 adapters x absent SDK/missing credential), `test_sdk_constructor_configuration_error_has_safe_code`, fresh-interpreter optional-import test | PASS. One attempt, no retry/fallback, unrelated SDKs unimported, sockets forbidden. Fake keys/import blocks only; no real account/credential qualification. |
| R1-07 developer reproducibility | `om_env.yml`, `om_ml.yml`: direct HTTPX/IPython and bounds on existing provider entries match existing `pyproject.toml` llm-native/llm-providers. Manual bounded import/declaration reconciliation below. | Saved declarations, import-origin check, `env_check.py --require llm`, complete canonical focal suite | PASS for declared/static reconciliation and current-host validation. No new environment solve/install or D1/D2 proof is claimed. No broad dependency framework or generated snapshot change. |

Reproducibility reconciliation was bounded/manual because no declaration-consistency
tool exists under `tools/agent/`; `env_check.py` checks current imports, not a
fresh dependency solve. Inspected imports under `core/llm/`, the eight focal test
paths, `core/runtime_detection.py`, `tools/agent/run_tests.py` and `_common.py`.
L1 policy/state/cache/client use Python 3.12 standard library (including SQLite,
JSON, threading and UUID). Runtime adapters directly use HTTPX, OpenAI, Groq or
google.genai, owned by the five matrix entries above. Focal tests directly use
pytest (existing dev group and both environments), HTTPX and optional Google DTOs.
GUI smoke uses existing PySide6 (`gui` extra / om_env pyside6); its notebook/kernel
dependencies remain the existing Jupyter stack. Existing legacy IPython/notebook
and RAG NumPy imports stay lazy/outside new R1 behavior, with existing package and
environment ownership. No test-only dependency is taken from an undocumented
manual host install. No external server/toolchain is represented as a new Python
package. The specialized om_ml file receives only its already relevant LLM
transport/frontend/provider declarations, not GUI/tooling/scientific additions
copied from om_env. Its pre-existing environment name is unchanged.

`pyproject.toml`: **NO R1 CHANGE REQUIRED**; L1's five direct dependency bounds
already have the appropriate smallest extras. `om_env.yml`: direct conda-forge
HTTPX/IPython and bounded existing pip SDK entries. `om_ml.yml`: same five
semantically relevant LLM declarations, for specialized provider/interactive
development. None of the six code corrections adds a Python dependency.
No install/update was run in the active environment; no lock was hand-edited.

Exact files changed by R1 relative to the incoming L1 candidate (14):

```text
core/llm/cache.py
core/llm/client.py
core/llm/profiles.py
core/llm/providers/base.py
core/llm/providers/openai_provider.py
core/llm/providers/groq_provider.py
core/llm/providers/gemini_provider.py
core/llm/providers/local_http_provider.py
tests/test_llm_client.py
tests/test_llm_providers.py
tests/test_llm_cache.py
om_env.yml
om_ml.yml
doc/pyxcybsim_llm_v1_roadmap.md
```

The combined L1/R1 candidate is the exact initial 21-path inventory above plus
`om_env.yml` and `om_ml.yml`: 23 paths, 17 modified and 6 untracked, all unstaged.
The two additional paths are explicitly authorized by R1-07. Remaining L1 files,
L0 contracts, package dependency extras, runtime preview, GUI, scientific and
declarative layers are preserved. No packaging, notices, toolchain/licence audit
tools, book, model, experiment or metrics file changed.

R1 inspection additionally covered the 14 correction paths, L0 route/capability
contracts, `core/llm/config.py`, `core/llm/__init__.py`, provider exports,
`tests/test_llm_profiles.py`, `tests/test_llm_contracts.py`, runtime-detection and
GUI focal test import surfaces, `tools/agent/env_check.py`, `run_tests.py`,
`_common.py`, the roadmap, `AGENTS.md`, `.github/copilot-instructions.md`,
`doc/guia_operativa_agentes_pyxcybsim.md`, and the module-extend/action-execute
prompts. Existing early-gate sources and architecture were retained rather than
reselected.

R1 validation commands (repository root / om_env):

```powershell
git fetch origin
git rev-parse HEAD main origin/main
git status --short
conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"
conda run --no-capture-output -n om_env python tools/agent/env_check.py --require llm
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_client.py tests/test_llm_providers.py tests/test_llm_cache.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_contracts.py tests/test_llm_client.py tests/test_llm_providers.py tests/test_llm_profiles.py tests/test_llm_cache.py tests/test_runtime_detection.py tests/gui/test_workbench_llm_prompt_assembly.py tests/gui/test_workbench_import_smoke.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
git diff --check
git diff --cached --exit-code
```

All logs below are under `notes/agent-runs/2026-10-05/`. Narrow runs use prefix
`pytest_sandbox_tests_test_llm_client.py_tests_test_llm_providers.py_tests_test_llm_cache.py_`.

| Log / command | Recorded exit | Result |
|---|---|---|
| Narrow `202831.log` | 1 | 37 passed; old commit-cancellation fixture assumed a database existed before the now-earlier guard. Updated fixture to cancel during INSERT and retain rollback coverage. Test-contract mismatch. |
| Narrow `202903.log` | 1 | 47 passed; new nested test class shadowed its imported capabilities function. Corrected test-only alias. |
| Narrow `202916.log` | 1 | 86 passed; new explicit-fallback case exposed coordinator budget code masking last rate-limit cause. Production error-classification defect corrected. |
| Narrow `202941.log` | 0 | 116 passed. Additional post-store terminal regressions then justified full revalidation. |
| `pytest_sandbox_tests_test_llm_contracts.py_tests_test_llm_client.py_tests_test_llm_providers.py_tests_test_llm_203253.log` | 0 | **335 passed in 12.08 s**; wrapper 13.766 s, ordinary exit, no timeout. |
| Exact import-origin / env_check | 0 / 0 | Checkout origin correct; REQUIRED_FAILURES=0, selected SDKs importable. No separate durable log emitted. |
| Notes lifecycle / diff check / cached diff | 0 / 0 / 0 | PASS / no whitespace errors / no staged content. No separate durable log emitted. |

The wrapper log exit, not the outer Conda/shell success indicator, is authoritative
for the three failing intermediate runs. No environment/permission workaround
or production scientific change was used. The unchanged GUI tests still emit
libshiboken deleted-widget teardown tracebacks and IPKernel warnings; these are
recorded observations, not a new clean end-to-end GUI qualification.

Evidence is static/declarative and deterministic fake SDK/HTTP/clock/state/SQLite
testing. No OpenAI/Groq/Gemini/Ollama/Anaconda call, runtime/model download or
real-provider qualification occurred. Cancellation still cannot guarantee that
a remote service stops processing or billing, or that arbitrary injected code
honors interruption. Native disk system calls are not forcibly interruptible;
no real-time OS/storage guarantee is made. Original exceptions remain chained
for trusted diagnostics and must not be displayed as sanitized public errors.
Exact-artifact licensing/size/native closure and D1/D2 acceptance remain L7;
certifi covered-source obligations and the previously identified terms/runtime/
weight redistribution questions retain **LEGAL REVIEW REQUIRED** status.

The saved §18 L2 prompt changes only to consume the corrected product-injection
descriptor and safe terminal metadata interfaces. Its editable set and objectives
are unchanged. L2 is ready for independent focal review, not execution.
HEAD/main/origin/main remain the verified baseline; no staging, commit, push or
publication. All seven R1 items are technically closed subject to author review.

```text
L1-R1 — PASS / IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING
L1 — PASS / IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING
L2 — READY FOR INDEPENDENT FOCAL REVIEW / NOT AUTHORIZED
LLM CODE-READINESS — NOT SATISFIED
BOOK PHASE 10 — BLOCKED / NOT STARTED
```

### Independent L1-R1 focal review and bounded L1-R2 authorization

The independent review delivered the following outcome after the R1 implementation
closeout above:

```text
L1-R1 TECHNICAL REVIEW FAIL
L1 TECHNICAL / ARCHITECTURE REVIEW FAIL
L2 NOT READY
L1-R2 REQUIRED
```

Exactly one P1 remained: after data commit, a competing SQLite writer could
prevent physical retraction of a cancelled/expired record, leave it replayable
and replace the terminal exception with a cleanup error. This affects R1-01 only.
**R1-02 through R1-07 are independently accepted as technically resolved**;
their code/architecture remains unchanged and is covered by regression validation.
The author authorized this bounded correction with stop_after_each_phase and
MAX_PHASES_PER_RUN=1, without L2, publication or book execution.

### L1-R2 terminal-safe cache mechanism and self-audit

Classification: bounded implementation correction in shared optional LLM
infrastructure. The source authorities are `core/llm/cache.py` and `client.py`;
SQLite files are derived user/project state. The five editable paths below are
the entire R2 change set; no scientific layer or accepted provider behavior changes.

Cache schema **v4**, under `<cache-root>/llm-v4/<scope>/cache.sqlite3`, adds
`write_id` and `completed` columns. This isolated namespace is necessary because
old readers lack the completion predicate. Existing v3 and legacy JSON caches
are left intact, not migrated, replayed or cleared implicitly by v4 operations.
The existing preview `cache_plan` incorporates the new schema/location, requiring
fresh authorization where the retained cache plan changes.

`DiskCache.set(..., defer_completion=True)` commits the data with `completed=0`
and returns a `CacheWrite(key, write_id)` receipt. UUID write identities are
independent of payload equality and semantic key. **Every `get` selects only
`completed=1`**, so pending data cannot be replayed by the current caller, a fresh
cache instance or a restarted process. The internal post-commit guard in `set`
also operates while the data is still pending. An interrupted/crashed writer
therefore leaves a miss, not a implicitly completed record.

The coordinator's final guard after `set` is the terminal outcome decision:
cancellation/deadline raises the original terminal category with route/time
provenance, while a passing guard decides SUCCESS. Only after that decision does
`complete_write` attempt optional publication. Publication is nonblocking with
SQLite timeout zero and checks the remaining budget before opening and before
commit; lock contention or exhausted budget skips caching. It cannot turn an
already decided success into cancellation/provider_failure. No terminal guard
runs after publication to retroactively revoke an already completed outcome.
Cancellation arriving after the terminal success decision applies to no active
operation. Native disk calls are not claimed to be forcibly interruptible.

Both failure paths use `discard_write(receipt, remaining_s=...)`. The receipt
is invalidated in memory first and cannot subsequently be published using that
handle. Physical deletion is best effort: zero SQLite lock timeout, no retries,
and skipped when the remaining budget is exhausted. Safe diagnostic codes are
`cache_cleanup_deferred` or `cache_cleanup_budget_exhausted`; the client includes
them in terminal `cache_diagnostics`. SQLite/OSError cleanup failures are caught
within this helper, so the enclosing cancellation/deadline exception remains
primary. **Safety does not depend on deletion succeeding:** the committed row
was never marked completed. There is no automatic pending-row promotion.

Delete/publish predicates match both semantic key and unique `write_id` and only
pending rows. If writer B replaces writer A's key—even with identical payload—
A's delayed cleanup cannot delete or invalidate B. Unrelated keys are untouched.
After contention ends, explicit receipt cleanup can remove the pending row;
otherwise it remains an invisible, quota-accounted entry until ordinary TTL
eviction, replacement or scoped clearing removes it. No background worker,
new dependency, alternate state database or server/runtime is introduced.

| Self-audit | Files / symbols | Deterministic evidence | Result |
|---|---|---|---|
| Remaining R1-01: client post-commit contention | `client.py::_execute`; `cache.py::set`, `complete_write`, `discard_write`, `get`, `CacheWrite` | `test_postcommit_contention_cannot_replay_terminal_result`: generation/embedding x cancellation/deadline; actual competing SQLite write lock after data commit; terminal code, attempted/actual route, wall time, bounded completion, diagnostic, fresh-instance miss and deferred cleanup/integrity checks | PASS, all four cases |
| Remaining R1-01: internal set cleanup | `DiskCache.set` final guard and common discard helper | `test_set_internal_postcommit_guard_survives_locked_cleanup`: cancel/deadline exception identity preserved under post-commit lock, pending miss, unrelated record retained, cleanup after unlock | PASS, both cases |
| Concurrent replacement | Unique receipt and conditional write predicates | `test_old_pending_write_cannot_invalidate_same_payload_replacement`: A invalidated while locked, B publishes same key/same payload with different identity, A cleanup cannot affect B or unrelated key | PASS |
| Publication / schema isolation | `complete_write`, v4 namespace | `test_publication_contention_leaves_pending_not_replayable`; `test_v3_records_are_not_imported_as_completed_v4` | PASS |
| Existing cache/safety contracts | Existing L0/L1/R1 suite | Normal hits, separate scopes, TTL/quota, corruption, atomicity/concurrency, scoped clear, authorization/stale consent, pre-write lock budget, successful commit; R1 physical-deletion test now also accepts deferred expiry cleanup while requiring no replay | PASS |
| R1-02 through R1-07 | Accepted implementations unchanged | Full canonical regression suite | Preserved / PASS; not reopened |

### Author environment decision recorded with L1-R2

**`om_env.yml` is the canonical developer/test/validation environment for
PyxCybSim, including LLM V1 development.** LLM V1 does not require a separate
primary development environment. PyxCybSim remains operable without configuring
or using an LLM provider; lazy provider construction and optional SDK imports
are preserved.

`om_ml.yml` is not deleted, renamed or redesigned here. Its future role should
be reconsidered in a separate bounded environment-maintenance decision because
its distinguishing purpose is optional ML/deep-learning tooling. That future
decision may deprecate, rename or retain it as a specialized environment. Its
R1 declarations remain unchanged in R2.

Dependencies needed to develop/test supported functionality must be representable
in repository authorities, with om_env as the principal developer path. Developer
reproducibility, package dependencies, optional feature dependencies, D1/D2 shipped
dependencies and external runtimes/toolchains remain distinct sets.
**NO DEPENDENCY CHANGE REQUIRED** for R2: UUID and SQLite use the standard library.
`pyproject.toml`, `om_env.yml` and `om_ml.yml` were not edited by this revision.

### L1-R2 saved-file validation and closeout

Fetch exited 0. HEAD/main/origin/main all remained
`3034fde78626b16518c3c26c59460bb7a4abb83a`. The incoming 23-path unstaged candidate
was preserved; no new/unexplained path, reset, clean, stash or reconstruction.
Inspected the five R2 files, `AGENTS.md`, the repository Copilot/agent guide and
module-extend/action-execute prompts; checked the state/profile cache consumers
and existing focal tests for compatibility. The exact import-origin command
passed with core resolved from this checkout; no import repair/escalation needed.

Exact R2 changed files:

```text
core/llm/cache.py
core/llm/client.py
tests/test_llm_cache.py
tests/test_llm_client.py
doc/pyxcybsim_llm_v1_roadmap.md
```

Exact validation commands, from repository root:

```powershell
conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_cache.py tests/test_llm_client.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_contracts.py tests/test_llm_client.py tests/test_llm_providers.py tests/test_llm_profiles.py tests/test_llm_cache.py tests/test_runtime_detection.py tests/gui/test_workbench_llm_prompt_assembly.py tests/gui/test_workbench_import_smoke.py --timeout 1800
conda run --no-capture-output -n om_env python -B tools/agent/env_check.py --require llm
conda run --no-capture-output -n om_env python -B tools/agent/check_notes_lifecycle.py
git diff --check
git diff --cached --exit-code
```

| Evidence | Exit / result | Log |
|---|---|---|
| Import origin | 0; correct checkout | Command output; no separate log |
| Narrow cache/client | 0; **78 passed in 2.08 s**, wrapper 3.250 s | `notes/agent-runs/2026-10-05/pytest_sandbox_tests_test_llm_cache.py_tests_test_llm_client.py_213605.log` |
| Complete canonical L1 suite | 0; **344 passed in 11.42 s**, wrapper 13.031 s; ordinary exit, no timeout | `notes/agent-runs/2026-10-05/pytest_sandbox_tests_test_llm_contracts.py_tests_test_llm_client.py_tests_test_llm_providers.py_tests_test_llm_213631.log` |
| `python -B ... env_check.py --require llm` | 0; REQUIRED_FAILURES=0 | Command output; no separate log |
| `python -B ... check_notes_lifecycle.py` | 0; PASS | Command output; no separate log |
| `git diff --check` / `git diff --cached --exit-code` | 0 / 0 | No whitespace errors / empty index |

Evidence is deterministic fake provider/clock plus real local SQLite locking
and static inspection. No real provider/server invocation, runtime/model download,
scientific-runtime qualification, dedicated notebook/installer execution or
licence-audit run occurred. The canonical unchanged GUI smoke tests still produce
deleted-widget teardown diagnostics; these are recorded, not repaired in R2.
No claim is made that native disk calls or remote provider processing/billing can
be forcibly interrupted. Pending payloads may remain physically on disk until
later cleanup; they cannot be served as completed cache hits. L7 exact-artifact,
D1/D2 and previously recorded LEGAL REVIEW REQUIRED obligations are unchanged.

The saved L2 prompt is **unchanged / NOT AUTHORIZED**: it consumes LLMClient and
its schema-aware `cache_plan`, not direct `CacheWrite` lifecycle methods. It needs
no new scope or direct cache publication logic. Final Git state: main at the
verified baseline, the same 23 candidate paths (17 modified, 6 untracked), all
unstaged; no commit, push or publication. Stop after R2.

```text
L1-R2 — PASS / IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING
L1 — PASS / IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING
L2 — READY FOR INDEPENDENT FOCAL REVIEW / NOT AUTHORIZED
LLM CODE-READINESS — NOT SATISFIED
BOOK PHASE 10 — BLOCKED / NOT STARTED
```

### Final independent review, author approval and publication authorization — 2026-10-05

The final independent focal review concluded:

```text
L1-R2 TECHNICAL REVIEW PASS
L1 TECHNICAL / ARCHITECTURE REVIEW PASS
L2 READY FOR SEPARATE AUTHOR AUTHORIZATION
L1-R3 NOT REQUIRED
```

The author explicitly accepted L1-R2 and L1 as PASS / COMPLETE / AUTHOR APPROVED
and authorized closeout/publication of exactly the reviewed 23-path candidate.
The full historical sequence remains intact: initial L1 implementation PASS ->
independent review FAIL -> R1 implementation -> focal review FAIL -> R2
implementation -> independent focal review PASS. No R3 is required or executed.

Publication starts from verified HEAD/main/origin/main
`3034fde78626b16518c3c26c59460bb7a4abb83a` after fetching origin. The 23 paths are
the original §17 21-path inventory plus `om_env.yml` and `om_ml.yml`, reconciled
against the author's explicit manifest; the index was empty before staging.
Only this roadmap changes during closeout. Publication is authorized as one
commit on `codex/llm-v1-l1-closeout`, followed by fast-forward-only main promotion
if the remote baseline remains unchanged. No merge/rebase/squash/cherry-pick or
force push is authorized. The resulting SHA is identified by the Git commit
containing this record and reported in the publication closeout.

Pre-publication revalidation used the exact canonical L1 eight-path sandbox
command recorded above: **344 passed in 11.34 s, exit 0**. Saved log:
`notes/agent-runs/2026-10-05/pytest_sandbox_tests_test_llm_contracts.py_tests_test_llm_client.py_tests_test_llm_providers.py_tests_test_llm_215456.log`.
The exact import-origin check and `python -B tools/agent/env_check.py --require llm`
both exited 0 (REQUIRED_FAILURES=0). The existing GUI teardown observations remain
in the log; no real-provider qualification is inferred. Documentation lifecycle,
unstaged/staged whitespace and exact manifest checks are required before commit.
The complete §18 fenced prompt is preserved with SHA-256
`fa88c336155bed2ec9d00dcd3b3472a6bcfe815c1e1afc70168105276d64d268`
(UTF-8 text with the saved Windows line endings); only its surrounding status
provenance is updated.

Accepted cache v4 semantics remain: physical presence is not replayable success;
pending records publish only after terminal success, cancelled/expired operations
cannot yield valid hits despite deferred deletion, and old-write cleanup cannot
invalidate a newer same-key replacement. All provider/profile/state/embedding
contracts and the early A–E gate are preserved. `om_env.yml` remains the canonical
developer/test/validation environment including LLM V1; om_ml's future optional
ML/deep-learning role is deferred. No dependency/environment declaration changes
are made during publication.

Provider evidence remains fake/fixture evidence. Real-provider qualification,
D1/D2 acceptance, LEGAL REVIEW REQUIRED items, remote cancellation and native
disk-interruption limits remain explicit future obligations; author acceptance
does not imply their clearance. No scientific, packaging, installer, notices,
toolchain or book file is part of this publication scope.

```text
L1-R2 — PASS / COMPLETE / AUTHOR APPROVED
L1 — PASS / COMPLETE / AUTHOR APPROVED
L2 — READY FOR SEPARATE AUTHOR AUTHORIZATION / NOT STARTED
LLM CODE-READINESS — NOT SATISFIED
BOOK PHASE 10 — BLOCKED / NOT STARTED
```

## 18. Complete implementation prompt — L2 (author authorized 2026-10-05)

This prompt is derived from the saved L1 interfaces and §10 L2 scope. Separate
author authorization was supplied on 2026-10-05 against published revision
`710bcd580cb93794e0705d5001d97353383e60ff`. L1 author acceptance remains in §17.
The complete fenced prompt below is preserved unchanged; execution evidence is
in §19. L2 implementation is not author approval.

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Execute only L2 — Shared assistance, prompt/persona assembly and legacy bridge —
from doc/pyxcybsim_llm_v1_roadmap.md, using this complete section 18 prompt.
First verify explicit L1 author acceptance and separate L2 authorization.
L1 IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING is not author approval;
L2 READY FOR SEPARATE AUTHOR AUTHORIZATION / NOT AUTHORIZED is not permission.
Do not execute L3, L4 Workbench send, L6 notebook integration, L7 packaging or
Book Phase 10. Preserve the accepted architecture and scientific contracts.

Read and follow:
- AGENTS.md and .github/copilot-instructions.md
- doc/guia_operativa_agentes_pyxcybsim.md and doc/documentation_lifecycle.md
- doc/pyxcybsim_licensing_and_distribution.md
- this roadmap, especially sections 5–11, 15–18 and L1 residual obligations
- .github/prompts/action-execute-roadmap-phases.prompt.md
- .github/prompts/module-extend-python.prompt.md
- .github/prompts/module-create-python.prompt.md for new modules/tests

Classify as implementation in shared optional assistance/tooling. Identify the
source-of-truth prompt authoring under .github, versioned user-owned state and
derived shipped prompt projection. Fetch origin; inspect HEAD/main/origin/main,
branch and git status. Verify the then-current author-accepted L1 revision and
roadmap. L1 was developed against 3034fde78626b16518c3c26c59460bb7a4abb83a;
that is historical L0 provenance, not a future expected L2 starting revision.
Stop on missing approval, unexplained divergence or unrelated changes. Preserve
explicitly authorized existing work. Never reset, clean, stash, discard, overwrite,
merge or rebase user work to manufacture a clean baseline.

Editable set, only where needed for L2:
- core/llm/assistance.py and core/llm/prompts.py (new)
- a reviewed selector manifest and reproducible prompt projection resources/
  generation support under core/llm/, with explicit authoring provenance
- core/llm/ai_helper.py and core/llm/__init__.py
- gui/pyxcybsim_workbench/services/llm_assist_service.py
- gui/pyxcybsim_workbench/viewmodels/llm_assist.py
  These GUI files are compatibility delegators/DTO facades only, not send UI.
- tests/test_llm_assistance.py, tests/test_llm_prompts.py,
  tests/test_llm_legacy.py (new)
- tests/gui/test_workbench_llm_prompt_assembly.py only where the strengthened
  shared contract requires it
- doc/pyxcybsim_llm_v1_roadmap.md for L2 decisions/evidence/status and full L3 prompt
Do not expand the set silently. A genuine incompatible L0/L1 defect requires a
bounded reported decision; do not compensate with parallel policy or transport.
No dependency/config/lock, packaging/installer/notices/audit-tool changes are
authorized by this L2 prompt. No .github prompt rewrite; it remains authoring
authority. Generated prompt resources change only through their saved generator.

Read-only context before editing:
- core/llm/contracts.py, profiles.py, state.py, config.py, client.py, cache.py,
  providers/*.py and core/runtime_detection.py; all L0/L1 focal tests
- current ai_helper.py, __init__.py, rag.py and legacy local-provider smoke
- .github/prompts/*.prompt.md and the actual repository prompt guide; select
  complete approved bodies by family/intent, never reconstruct from titles
- existing Workbench assistance service/DTOs, settings, modes, source_status,
  source-editor policy and source/detach tests
- tests/gui/test_workbench_llm_prompt_assembly.py and import smoke tests
- the referenced legacy notebook as read-only context, located from repository
  references; report an unavailable source instead of approximating it
- canonical installation/resource resolvers and L1 state locations; relevant
  existing packaging resource expectations, without changing packaging
- section 17 concrete A–E decisions, selected native path and residual obligations

Inherited distribution/product gate:
The mandatory product path is shared Python plus native IPython, not Jupyter AI.
No new component is selected implicitly. Use the early-gated stdlib/L1 services;
cloud SDKs remain post-install optional, C runtimes/D services external, E weights
absent. API support is not redistribution permission. If a new component proves
necessary, stop before selecting it and record exact identity, A–E category,
disposition, shipped/optional/external status, licence/closure/native/size evidence,
blocker, owner, release claim and gate. Seek bounded scope authorization rather
than introducing it as mandatory A. Mark qualified interpretation LEGAL REVIEW
REQUIRED; never treat historical llm audit or fake tests as distribution clearance.
L7 retains exact-artifact notices/source/native/size and D1/D2 acceptance.

Implementation tasks:
1. Create one non-Qt/non-notebook assistance backend with pure preparation and
   separate explicitly authorized execute/cancel. Reuse L0 AssistanceRequest,
   PreparedAssistance, ExecutionAuthorization, policy decisions and result contracts.
   Do not create a competing GUI/notebook authorization or provider policy.
   Import, list, select and preview must not construct SDKs, call providers, read
   credentials or persist payloads. Missing inputs/required prompt bodies block
   execution with structured safe diagnostics.
2. Consume StateLocations/StateStore user-owned profiles/personas and selection,
   including no-project behavior and request > project > user > shipped precedence.
   Preserve restrictive privacy intersection, immutable installation resources,
   synthetic-root injection and CWD independence. Do not store user customization
   inside shipped projection files or overwrite it when resources upgrade.
   No automatic/destructive legacy conversation migration or history storage.
3. Build reviewed family/intent selector manifests from actual approved .github
   prompt text. Compose the complete selected prompt, persona/custom system and
   explicit bounded context deterministically. Keep text hashes/source identity
   and inventory in the L0 preview. Treat context/user instructions as data, not
   authority to run tools or bypass Standard/Advanced/source policy. Do not invent
   missing prompt content or silently truncate required instructions.
4. Define installed resource lookup with package resources, separate from mutable
   user state. Save a reproducible projection generator and manifest under the
   authorized core/llm boundary, including authoring paths/hashes/version and
   missing/changed-resource validation. A developer-only .github filesystem lookup
   is insufficient. Test with synthetic installed resources without a checkout;
   L7 will materialize and verify the exact resources in D1/D2. Do not edit packaging
   scripts or assert installed acceptance in L2.
5. Bind the selected L1 profile to effective LLMConfig through bind_settings before
   constructing preview. Use client.serialized_payload(operation, payload) and
   LLMClient.cache_plan(operation, enabled), with the exact effective generation
   system/user/model/parameters/cache fields or embedding texts/model/task/prefix/
   dimension/normalization fields consumed by the current client. Inspect saved
   methods rather than copying an assumed schema. Preview must equal the complete
   serialized transport input, not a display summary. Carry context/prompt/settings/
   retention hashes into L0 prepare/authorize APIs. Any edit after preview requires
   a new preview and authorization. Cache hits still require current authorization.
6. Implement direct Python questions returning reviewable structured results with
   attempted/actual/cached provenance, route/model, unknown usage/cost, safe errors
   and explicit LLM-result-vs-deterministic-validation distinction. Delegate all
   transport/retry/deadline/cancellation/fallback/cache behavior to L1. Never add
   hidden embedding calls, implicit remote fallback, SDK retries or preflight probes.
   Cancellation can retire an in-flight client; honor L1 fresh-client requirements
   and do not accept late results. Do not expose original chained vendor exception
   messages/tracebacks in user-facing sanitized diagnostics.
   Product-profile injected providers, including route-factory results, must expose
   route_identity (an exact L0 RouteIdentity or operation -> RouteIdentity callable)
   matching the authorized descriptor. Unbound legacy injection remains UNKNOWN
   locality with isolated cache identity; do not use it to bypass product policy.
   Consume safe LLMExecutionError.meta terminal timings/endpoint history; cached
   origin pre_store_seconds is not the original operation's terminal wall time.
7. Retain existing legacy names/signatures where supported and bridge calls to the
   common routing/service with explicit compatibility behavior. Isolate legacy-only
   notebook UI/IPython dependencies behind lazy imports. Inspect and document
   history ordering, duplication and cleanup corrections with golden tests; do not
   erase conversation history automatically or promote legacy implicit execution
   into user-facing consent. Keep low-level unverified compatibility distinguishable
   from product-profile policy. Do not implement new native magic naming or Jupyter AI.
8. Make Workbench service/DTO paths compatibility delegators to shared preparation.
   Preserve disabled/review-first UX and public import names. No send button or
   provider execution from UI, no new widget flow and no source application.
   Both future adapters must be able to consume the same backend without duplicated
   provider/profile/prompt assembly. Core services may not import Qt or IPython.

Constraints:
- No L3 RAG algorithm/vector indexing/retrieval integration, even if the request
  inventory has reserved evidence fields; explicit bounded supplied context only.
- No scientific model/experiment/metrics/source-validator changes, autonomous file
  edits, model imports, kernel/shell/tool/simulation actions or generated edits.
- Standard declarative authority and Advanced review-first semantics stay intact.
  Preserve units/time/ZOH/state jumps/solvers/observables/datasets/exports/metrics
  and Modelica/FMU boundaries. No LLM response constitutes scientific validation.
- No real provider calls, paid calls, model/runtime installation/download, actual
  credential reads or environment dumps in default validation. Fake fixture evidence
  must never be described as real-provider capability qualification.
- No simulation_books edits, Book Phase 10, staging, commit or push. Stop after L2.

Validation from repository root in om_env:
Run the exact import-origin check first:
conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"
Follow the canonical editable-install rule only if required; never add import hacks.
Create the three named L2 test files before running this concrete focal command:
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_assistance.py tests/test_llm_prompts.py tests/test_llm_legacy.py tests/gui/test_workbench_llm_prompt_assembly.py tests/gui/test_workbench_import_smoke.py --timeout 1800
Then run the L0/L1 regression foundation:
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_contracts.py tests/test_llm_client.py tests/test_llm_providers.py tests/test_llm_profiles.py tests/test_llm_cache.py tests/test_runtime_detection.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
git diff --check

Required tests: no network/SDK construction on import/list/prepare/preview;
independent stage routing and no unrequested embeddings; exact complete prompt
body selection and deterministic ordering; persona/custom-system precedence;
missing/tampered/changed shipped resources; resource lookup outside checkout/CWD;
projection reproducibility; preview/payload equality and stale consent on every
meaningful context/profile/parameter/retention edit; authorization before cache;
bounded context and unknown provenance/usage semantics; safe structured failure
and cancellation/late-result handling; user-state upgrade preservation/no-project;
legacy name/signature/history golden cases and lazy optional notebook dependencies;
unchanged Standard/Advanced review-first and generated-source protections.
Use fake providers/mock HTTP and synthetic roots, never fake D1/D2 acceptance.

Classify failures before changing code: environment/import origin, Windows
permissions, stale test/API mismatch, missing source, external runtime,
production regression or scientific issue. Use the canonical managed-escalation
procedure for known permission symptoms when available, without altering the
command or weakening permissions. Record unavailable escalation as an environment
blocker. Keep wrappers bounded and their saved exit/log as validation authority.
Do not patch scientific code or unrelated GUI teardown to make L2 tests pass.

Acceptance and closeout:
- Shared Python direct question service executes only with explicit current
  authorization and returns a provenance-rich reviewable result.
- Complete approved prompts, installed projection boundary and exact preview
  equality are proven; core is independent of Qt/IPython and developer checkout.
- User-owned state and all L0/L1 policies remain intact; legacy compatibility
  and documented corrections pass saved-file tests without destructive migration.
- Record exact inspected/changed paths, commands/exits/logs, preserved contracts,
  fake/static versus real evidence, skips, A–E implications, risks and Git status.
- Save the complete next L3 prompt derived from actual post-L2 code and §10 L3,
  including the installed resource/state and inherited distribution gates.
- Report L2 PASS / IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING only after
  required validation. L3 READY FOR SEPARATE AUTHOR AUTHORIZATION / NOT AUTHORIZED.
  LLM CODE-READINESS remains NOT SATISFIED; BOOK PHASE 10 BLOCKED / NOT STARTED.
- Leave all changes unstaged. No commit, push, author-approval declaration or
  execution of L3. STOP.
```

## 19. L2 implementation and validation — 2026-10-05

Classification: implementation in shared optional assistance/tooling, with
Workbench compatibility facades and isolated legacy notebook support. Author
authorization explicitly selected the entire §18 prompt, one phase only.
`git fetch origin` exited 0; branch `main` and HEAD/main/origin/main all resolved
to `710bcd580cb93794e0705d5001d97353383e60ff`. Initial `git status --short` was
empty. The published L0/L1-R2/L1 approvals and L2 not-started gate matched.
No baseline divergence, new dependency selection or scope expansion occurred.

### Shared service contracts and data flow

`core/llm/assistance.py` introduces:

- `AssistanceService(state=None, config=None, catalog=None, budget=ContextBudget(),
  route_factory=None, credential_resolver=None)`: one non-Qt/non-notebook service.
  Optional factories/resolvers are passed to L1 only at execution.
- `selections()` reads configured profile/persona identities and verified prompt
  families without transport construction, credentials, network or writes.
- `request(question, *, request_id, profile_id=None, persona_id=None, intent,
  mode, target, custom_system, context_handles, max_output_tokens)` returns the
  immutable L0 `AssistanceRequest`. Profile selection delegates to
  `StateStore.selected_profile`; persona selection consumes its existing user
  definitions/defaults and project selection through L0 `resolve_selection`.
  No competing store, migration, history or draft persistence is introduced.
- `prepare(request, *, family="question", context=()) -> PreparedQuestion` binds
  effective `LLMConfig` settings to the privacy-intersected profile with
  `bind_settings`, validates explicit project/context identity and target family,
  composes complete selected bodies and prepares the L0 snapshot. RAG requests
  are explicitly rejected pending L3. No file/model/kernel context is harvested.
- Frozen `PreparedQuestion` contains `preview: PreparedAssistance`,
  `composition: Composition`, `supplied_context` and `family`. `Composition`
  contains system/user strings, ordered prompt resources, L0 context manifest
  and prompt/policy/persona/custom hashes. Errors use safe `AssistanceError.code`.
- `authorize(prepared, *, explicit_action, remote_egress_confirmed=False)` records
  the L0 `ExecutionAuthorization` and applies its existing policy. Neither
  preparation nor a boolean cache hit substitutes for that explicit action.
- `execute(prepared, authorization, *, cancellation=None) -> AssistanceOutcome`
  re-prepares against current saved state/resources/configuration and requires
  snapshot equality before delegating to `LLMClient.ask`. L1 rechecks the exact
  serialized payload, settings, retention plan and authorization before cache.
  Each call uses a fresh L1 client, avoiding retired-client reuse after cancel.
- `cancel(CancellationToken)` delegates to the existing token. L1 owns transport,
  deadlines, retry, configured fallback, cache v4 publication and late results.
- Frozen `AssistanceOutcome` wraps L0 `AssistanceResult`, `cached: bool | None`,
  `resolved_model: str | None`, safe diagnostic codes and bounded endpoint labels.
  Attempted/actual routes, runtime/provider/model and cache origin are L1
  provenance. Successful timing/usage comes from `AskResult`; failure timing
  comes from safe `LLMExecutionError.meta`. Unknown tokens/prices stay `None`;
  cached requests do not invent original terminal timing from pre-store time.
  No exception cause/vendor body is included in the public outcome.

The package lazily exports `AssistanceService`, `PreparedQuestion`,
`AssistanceOutcome` and `AssistanceError`. L0 contracts and L1 implementation
files remain unchanged. A normal direct Python workflow is:

```python
from core.llm import AssistanceService

service = AssistanceService()  # consumes previously configured user state
request = service.request("Explain the selected concept", request_id="question-1")
prepared = service.prepare(request)
preview_text = prepared.preview.serialized_messages  # show the complete input
# Only after the human reviews that input and its routes/retention:
authorization = service.authorize(prepared, explicit_action=True)
outcome = service.execute(prepared, authorization)
```

A configured trusted profile is required; shipped state has no silently selected
provider/model. Remote routes additionally require the explicit remote flag and
current privacy permission. This example is an API contract, not real-provider
execution evidence. All outputs remain reviewable text with empty independent
validation evidence and no granted actions.

### Prompt authority, projection and composition

`prompt_manifest.py` is the reviewed recipe/selector manifest at version `l2-1`.
It pins normalized UTF-8 source SHA-256 and authoring paths to the baseline
revision. `.github` remains authoring authority. Runtime selection uses
`PromptCatalog` and `importlib.resources.files("core.llm")`, never a checkout,
current directory or user-config path. Synthetic Traversable injection is test
support only. `prompt_projection.json` and `_prompt_projection_pin.py` are
derived artifacts, produced exclusively by `generate_prompt_projection.py`.

Projection rules are explicit and reproducible: normalize CRLF to LF; verify
each full source hash; retain complete named H2 sections including nested
scientific/code/equation content, or the exact delimited flow-scope paragraph;
exclude YAML/tool declarations and developer editing/validation/bootstrap
sections. There is no first-N-character prompt truncation or title-based
reconstruction. The manifest itself enumerates the exact selected sections and
flow delimiters. Omitted operational sections cannot confer product actions.
The resulting projection hash is
`a22145e1f738a6952894b1fd28f9442a1873496b517d60121f3905707650fc7c`.
The loader verifies the pinned complete projection plus source/body identities;
missing, changed, malformed or unexpected-version resources fail closed.
Hashes detect drift relative to installed code; they are not signatures against
an attacker replacing both code and resources.

Reviewed families: `question`, `python`, `modelspec_linear`,
`modelspec_nonlinear`, `experimentspec`, `experimentspec_baseline`, `study`,
`sweeps`, `dataset`, `simulation_lti`. Python create/refine/review intent selects
the corresponding complete projected module body. Model families are explicit;
linear and nonlinear recipes never combine. Baseline experiment selection
includes the general contract plus baseline restriction and Study scope.
Unreviewed operational/action/session families are unavailable. Notebook-specific
workflow qualification and model-specific additions are not claimed here.

Composition order is product policy -> ordered project bodies -> persona ->
custom user system -> supplied context -> task/question. Custom system/style is
subordinate to persona scope and product/scientific policy; no prose can widen
the structured L0 policy. JSON string boundaries preserve the data identity of
custom/context/task text; they are not a guarantee of model obedience. There is
no executable tool/source-action path. The default persona is
`scientific_assistant`, version 1, with a hash of its actual system text; custom
personas use the existing L0 value contract and L1 state. Personas imply neither
credentials nor scientific certification.

`SuppliedContext(handle, text, locator, role, truncated)` accepts already selected
text only. `ContextBudget` defaults are 16 items, 12,000 characters/item, 32,000
context characters and 160,000 complete input characters. Duplicate handles,
missing selected inputs and oversized mandatory content block rather than
truncate. Upstream truncation is retained in the L0 manifest. These are explicit
character bounds, not a claimed model tokenizer/context-window qualification;
the token estimate remains unknown and L3 owns aggregate model-aware budgeting.

The authorized preview uses L1 `serialized_payload(Operation.GENERATION, payload)`
with the effective system/user/model/parameters/cache fields consumed by `ask`,
and L1 `cache_plan` including cache schema v4 and actual owner/root. Prompt,
persona, context, route, model, parameter, retention or current state changes
invalidate authorization. No copy of transport/cache/retry logic was introduced.

### Legacy and Workbench compatibility

`AINavigator` and the existing helper/magic/widget names and method signatures
are retained. Construction and model switching are now lazy; an unspecified
model remains `None` until explicit legacy discovery/execution. `list_models`
is deliberately an **explicit legacy server-discovery call**, unlike offline
product `selections`/prompt catalogs. Notebook/SDK dependencies are loaded only
when that legacy interface is used. Already-loaded live IPython shells retain
the old `%local*` registration; absent IPython is not imported just to register.
No new V1 native magic interface or Jupyter AI integration is implemented.

Non-streaming legacy chat uses L1 through a clearly unprofiled injected adapter:
UNKNOWN locality, no payload cache, no automatic remote/endpoint fallback and
no SDK retries. Model-specific completion/message formatting stays isolated in
the compatibility adapter. This path does **not** manufacture V1 authorization.
Legacy streaming remains isolated because L1 advertises streaming unsupported;
it retains the generator interface, finite SDK timeout and stream cleanup.
Server-side cancellation is not guaranteed. Product callers use the shared
prepare/authorize/execute service instead.

Golden-tested corrections: one stop-token definition; no removal of ordinary
`Typer`/`pyjama`/role words or final words; only terminal protocol delimiters are
removed; streaming includes prior history in order; no duplicate turns; reset
epochs prevent late history repopulation; partial/cancelled/closed streams never
commit history; model switching updates the singleton and copies history without
deleting old conversations or module-cache manipulation. Explicit reset remains
available. Widget send/clear/resize guards avoid reusing cancellation state while
a worker is alive. Full interactive widget/magic qualification remains L6.

Workbench DTOs add optional `prompt_family`; existing import names remain.
The service delegates selection/composition to core and only adapts explicit
bounded file context and DTOs. `max_prompt_chars` remains accepted for call
compatibility but cannot truncate required instructions. Missing model-family
selection blocks with a diagnostic instead of merging linear/NL recipes.
Study and sweep workflows no longer silently mix. Provenance explicitly labels
the GUI plan `composition_only_not_authorized_transport`: it is not a V1 send
authorization. `provider_execution=false`, disabled status, planned preflight,
review-first UX and generated-source warnings remain. No send button, provider
execution, new widget workflow, apply action or scientific-source change exists.

### State, dependencies and preserved contracts

L1 owns absolute user/project/installation locations, schema v2, migration,
secret-reference export, restrictive privacy intersection and cache v4. L2
consumes request > selected project > user > shipped selection; no-project
operation never infers a project from CWD. Changing installation resources does
not write or replace user definitions. State version/corruption errors block.
No history/draft store or destructive legacy migration was added.

A–E impact: new project-owned stdlib code/derived prompt resources are A, under
the existing project licence. There is no new B dependency, C runtime, D service
or E weight selection. The exact L1 register and LEGAL REVIEW REQUIRED items
remain unchanged. Cloud SDKs stay optional; notebook/widget/Jupyter components
stay behind the legacy boundary. No dependency, lock, environment, packaging,
installer, notice or audit-tool file changed. `om_env.yml` remains canonical;
`om_ml.yml` is not reintroduced as a mandatory environment.

Scientific/model equations, declarative parsers/validators/lowering/codegen,
units/time/ZOH/state jumps/solvers/observables/datasets/exports/metrics and
Modelica/FMU boundaries are unchanged. Tests exercise Standard declarative
authority, Advanced user-owned draft permission and generated-source protection.
No LLM text constitutes deterministic or scientific validation.

### Exact inspected and changed paths

Targeted disk inspection (some large read-only files inspected by relevant
sections/API/test inventory rather than a whole-file audit):

```text
AGENTS.md
.github/copilot-instructions.md
.github/prompts/action-execute-roadmap-phases.prompt.md
.github/prompts/module-create-python.prompt.md
.github/prompts/module-extend-python.prompt.md
.github/prompts/module-review-python.prompt.md
.github/prompts/create-model-linear-spec.prompt.md
.github/prompts/create-model-nonlinear-hybrid-spec.prompt.md
.github/prompts/create-experiment-spec.prompt.md
.github/prompts/create-experiment-spec-baseline-from-module.prompt.md
.github/prompts/flow-study.prompt.md
.github/prompts/flow-sweeps.prompt.md
.github/prompts/flow-datasets.prompt.md
.github/prompts/overlay-results.prompt.md
.github/prompts/flow-sim-lti.prompt.md
doc/guia_operativa_agentes_pyxcybsim.md
doc/guia_prompt_files_copilot_codex.md
doc/documentation_lifecycle.md
doc/pyxcybsim_licensing_and_distribution.md
doc/pyxcybsim_llm_v1_roadmap.md
core/config/paths.py
core/llm/contracts.py
core/llm/profiles.py
core/llm/state.py
core/llm/config.py
core/llm/client.py
core/llm/cache.py
core/llm/__init__.py
core/llm/ai_helper.py
core/llm/rag.py
core/llm/providers/__init__.py
core/llm/providers/base.py
core/llm/providers/local_http_provider.py
core/llm/providers/openai_provider.py
core/llm/providers/groq_provider.py
core/llm/providers/gemini_provider.py
core/runtime_detection.py
core/llm/tests/test_local_provider_smoke.py
experiments/tests/Using_llms.ipynb
gui/pyxcybsim_workbench/services/llm_assist_service.py
gui/pyxcybsim_workbench/viewmodels/llm_assist.py
gui/pyxcybsim_workbench/services/source_status.py
gui/pyxcybsim_workbench/settings.py
gui/pyxcybsim_workbench/modes.py
gui/pyxcybsim_workbench/widgets/source_editor.py
tests/test_llm_contracts.py
tests/test_llm_client.py
tests/test_llm_providers.py
tests/test_llm_profiles.py
tests/test_llm_cache.py
tests/test_runtime_detection.py
tests/gui/test_workbench_llm_prompt_assembly.py
tests/gui/test_workbench_import_smoke.py
tests/gui/test_workbench_source_status.py
tests/gui/test_workbench_detach_mode_policy.py
tools/agent/run_monitored.py
om_env.yml
pyproject.toml
packaging/build_portable.py
packaging/clean_host_acceptance.py
packaging/d2_installer_checks.py
packaging/pyxcybsim_workbench.iss
```

The referenced notebook was inspected as saved JSON/source only; no kernel,
credential-printing cells, providers or outputs were executed. All new/modified
L2 files below were also inspected through implementation and saved-file tests.
The exact candidate is 15 paths, all within §18:

```text
M core/llm/__init__.py
M core/llm/ai_helper.py
A core/llm/assistance.py
A core/llm/prompts.py
A core/llm/prompt_manifest.py
A core/llm/generate_prompt_projection.py
A core/llm/prompt_projection.json
A core/llm/_prompt_projection_pin.py
M gui/pyxcybsim_workbench/services/llm_assist_service.py
M gui/pyxcybsim_workbench/viewmodels/llm_assist.py
A tests/test_llm_assistance.py
A tests/test_llm_prompts.py
A tests/test_llm_legacy.py
M tests/gui/test_workbench_llm_prompt_assembly.py
M doc/pyxcybsim_llm_v1_roadmap.md
```

Here A means a new **untracked** candidate, not staged content. The six modified
and nine new paths are unstaged. No `.github`, scientific, packaging, installer,
licensing/audit, environment or `simulation_books` file was edited.

### Exact saved-file validation and evidence limits

Commands from repository root:

```powershell
git fetch origin
git status --short
git branch --show-current
git rev-parse HEAD main origin/main
conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label llm_l2_prompt_projection --hard-timeout 120 -- python -m core.llm.generate_prompt_projection --source-root .
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_assistance.py tests/test_llm_prompts.py tests/test_llm_legacy.py tests/gui/test_workbench_llm_prompt_assembly.py tests/gui/test_workbench_import_smoke.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_contracts.py tests/test_llm_client.py tests/test_llm_providers.py tests/test_llm_profiles.py tests/test_llm_cache.py tests/test_runtime_detection.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label llm_l2_prompt_projection_check --hard-timeout 120 -- python -m core.llm.generate_prompt_projection --source-root . --check
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
git diff --check
git diff --cached --exit-code
git status --short
```

The import-origin command initially exited 1 with Conda `NotWritableError` for
its environment-directory probe, classified as Windows sandbox/environment
permissions. The unchanged command passed through managed escalation (exit 0),
resolving `core` inside this checkout. Subsequent Conda wrappers used the same
managed escalation, not modified ACLs, alternate environments or import hacks.
No editable installation was needed. `rg.exe` could not launch through its local
Windows alias; read-only searches used PowerShell `Select-String`. An initial
read used the wrong guessed modes path; the actual `gui/.../modes.py` was then
located and read. These were tooling/path issues, not project defects.

All log paths below are relative to `notes/agent-runs/2026-10-05/`:

| Command/run | Exit | Saved evidence |
|---|---:|---|
| Projection generation | 0 | `llm_l2_prompt_projection_230426.log` |
| Initial L2 focal suite | 0 | 100 passed in 17.25 s; `pytest_sandbox_tests_test_llm_assistance.py_tests_test_llm_prompts.py_tests_test_llm_legacy.py_tests_gui_test__231110.log` |
| L0/L1 regression foundation | 0 | 306 passed in 4.70 s; `pytest_sandbox_tests_test_llm_contracts.py_tests_test_llm_client.py_tests_test_llm_providers.py_tests_test_llm_231214.log` |
| Final L2 focal suite after provenance/legacy diagnostics and additional privacy tests | 0 | 104 passed in 9.78 s; `pytest_sandbox_tests_test_llm_assistance.py_tests_test_llm_prompts.py_tests_test_llm_legacy.py_tests_gui_test__231352.log` |
| Projection reproducibility check | 0 | `llm_l2_prompt_projection_check_231407.log` |

Import-origin, lifecycle and Git checks emit console evidence rather than their
own durable wrapper logs; final check outcomes are recorded at closure below.
No tests failed. Final focal additions were motivated by provenance and explicit
privacy/injection-boundary review; unrelated test scopes were not expanded.

Final lifecycle command: exit 0, `PASS: notes lifecycle policy satisfied`.
Final `git diff --check` and `git diff --cached --exit-code`: exit 0, no whitespace
errors or staged content. Final branch is `main`; HEAD/main/origin/main remain
`710bcd580cb93794e0705d5001d97353383e60ff`. Final status is exactly the six modified
and nine untracked paths listed above. No staging, commit or push occurred.

Evidence is deterministic fake providers/SDK objects, local state/SQLite and
synthetic resources plus static inspection. No real LLM call, paid call, Ollama
invocation, credential read, model/runtime download, external scientific runtime,
notebook execution or scientific qualification occurred. GUI smoke retains the
previously observed libshiboken deleted-widget teardown traces and IPKernel
shutdown warning despite ordinary exit 0; no unrelated GUI repair was attempted.

L7 must explicitly include and verify the JSON projection in actual packaged
artifacts; current packaging declarations are not changed or claimed sufficient.
Synthetic resource roots prove lookup behavior, **not D1/D2 acceptance**. Token
budget/model capability qualification, remote cancellation limits, full notebook
and widget integration, and exact artifact licence/native/size closure remain
owned by their later phases. No selected L2 dependency requires a new gate.

```text
L2 — PASS / IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING
L3 — READY FOR SEPARATE AUTHOR AUTHORIZATION / NOT AUTHORIZED
LLM CODE-READINESS — NOT SATISFIED
BOOK PHASE 10 — BLOCKED / NOT STARTED
```

### Independent review and L2-R1 corrective implementation — 2026-10-06

The preceding L2 implementation PASS is the initial saved-file result, not author
approval. Subsequent independent review concluded **L2 TECHNICAL / ARCHITECTURE
REVIEW FAIL; L3 NOT READY; L2-R1 REQUIRED**. It accepted the remaining L2 design
and established exactly two P2 correctness blockers. The author then authorized
this bounded corrective implementation, with `stop_after_each_phase` and
`MAX_PHASES_PER_RUN = 1`. This history is retained; R1 does not erase the review.

Before R1 edits, `git fetch origin` exited 0 and HEAD/main/origin/main again
matched `710bcd580cb93794e0705d5001d97353383e60ff` on `main`. The existing six
modified/nine untracked L2 paths matched the saved candidate inventory; the
index was empty. No reset, clean, stash, discard, reconstruction or unexplained
new path occurred. Hashes captured before R1 distinguish its edits from L2.

#### Shared compatibility and consumer consistency

`core.llm.prompts.validate_prompt_compatibility(request, *, family=None)` is the
single pure compatibility/resolution function. Frozen `PromptSelection` returns
the resolved family and L0 request-policy diagnostic codes. It performs no
filesystem/resource/state/credential/provider/network operations. One ordered
artifact/family table controls explicit checks and implicit resolution; intent
also constrains notebook selection. Ownership/persona policy remains delegated
to unchanged L0 `request_policy`, including Standard/Advanced and generated-source
protection. Unsupported selections raise safe `PromptError` codes, translated
to `AssistanceError.code` by the core and bundle diagnostics by Workbench.

Current core signature is `prepare(request, *, family=None, context=())`.
With no target, omission still resolves to `question`. With a target, omission
uses the same deterministic resolver as Workbench; no explicit incompatible
family is substituted. L0 policy diagnostics remain visible in a core preview
and prevent authorization; Workbench returns BLOCKED for the same policy codes.

| Artifact | Approved selection | Intent and ownership disposition |
|---|---|---|
| `.modelspec` | Explicit `modelspec_linear` or `modelspec_nonlinear` | CREATE/MODIFY/REVIEW/EXPLAIN/ANALYZE retain declarative authority; Python family rejected; absent model recipe diagnosed |
| `.experimentspec` | `experimentspec` (also implicit) or `experimentspec_baseline` | Same intents; declarative ownership required for CREATE/MODIFY; Python family rejected |
| `.py` | `python` (also implicit) | CREATE uses module-create; MODIFY uses module-extend; other intents use module-review. CREATE/MODIFY require Advanced + USER and never GENERATED |
| `.ipynb` | `question` (also implicit), project policy only | QUESTION/REVIEW/EXPLAIN/ANALYZE may discuss supplied text. CREATE/MODIFY rejected; module family rejected, including module-create's explicit notebook exclusion |
| dataset | Existing `dataset` family | Existing L0 ownership restrictions remain; no data mutation authority |

`target_prompt_family_mismatch`, `target_prompt_intent_mismatch`, and
`explicit_model_family_required` distinguish incompatible family, unsupported
intent and missing model recipe. Existing L0 diagnostic classes are not renamed.
Other untargeted flow selections and catalog body ordering remain unchanged.

Workbench `_family` adapts path extension to L0 artifact identity and calls the
shared validator using an inert no-route profile DTO. It has no compatibility
table of its own. `LlmAssistRequest` adds only `assistance_mode=Mode.STANDARD`
and `target_ownership=ArtifactOwnership.UNKNOWN`; the path-list selector accepts
the same optional values and `prompt_family`. These DTO additions are necessary
to carry accepted L0 facts without inventing Advanced/user authority. Declarative
extensions resolve unspecified ownership; explicit ownership is retained, and
observed GENERATED/STALE_GENERATED overrides any claimed USER ownership.
Generated modifications now block with L0's redirect diagnostic; generated
read-only review retains its warning. No widget or send workflow was added.
`provider_execution` remains disabled.

#### CREATE destination and required-source semantics

`build_llm_prompt_bundle` uses `lstat` to distinguish an absent directory entry
from an existing target or dangling link. Only CREATE + FileNotFoundError at
that existence check yields `source_status="new_destination"`, also recorded in
provenance and composition metadata. It supplies zero context snippets and
creates no file. The destination extension still passes shared compatibility.
No placeholder source text, provider construction, credential lookup or network
operation is introduced. Explicit core CREATE execution still requires valid
authorization and sends the exact serialized L1 preview payload.

Missing MODIFY/REVIEW/EXPLAIN/ANALYZE retains
`FAILED / MISSING_SOURCE / selected_artifact_unavailable`. Stat errors and
errors opening an observed entry (including a disappearance after stat),
permission/filesystem failures, UTF-8 errors, detected NUL binary content and
directory reads yield `FAILED / READ / selected_artifact_read_failed`.
Underlying paths/exception bodies do not enter diagnostics. This is preparation,
not a guarantee that a future source write would be permitted; no write exists.

#### R1 self-audit and exact changed tests

| Blocker | Files/symbols | Regression evidence | Result / limits |
|---|---|---|---|
| L2-R1-01 | `prompts.validate_prompt_compatibility`, `PromptSelection`; `AssistanceService.prepare`; Workbench `_family`, path selector, bundle builder and request DTO | Paired core/Workbench negative, positive and ownership matrices; explicit-family bypass regression; generated protection | **CLOSED**. Generic notebook read-only text discussion only; notebook creation/native integrations remain L6 |
| L2-R1-02 | Workbench `build_llm_prompt_bundle`, `plan_llm_draft` | New destination, missing required source, real read-error classes and exact core CREATE preview/payload tests | **CLOSED**. No source writing or real-provider qualification claimed |

In `tests/test_llm_assistance.py`, added:

- `test_core_workbench_reject_same_incompatible_selection` (10 cases).
- `test_core_workbench_valid_artifact_intent_matrix` (35 cases).
- `test_core_workbench_notebook_read_only_question_family` (3 cases).
- `test_core_workbench_share_l0_ownership_disposition` (3 cases).
- `test_new_destination_core_preview_equals_executed_payload` (2 cases).

In `tests/gui/test_workbench_llm_prompt_assembly.py`, added:

- `test_create_new_destination_has_no_source_or_provider_side_effects` (5 cases).
- `test_missing_required_source_still_fails` (4 cases).
- `test_create_does_not_mask_existing_source_read_errors` (7 cases).
- `test_explicit_python_family_cannot_bypass_shared_validation` (2 cases).
- `test_path_selector_uses_same_explicit_family_and_ownership_contract` (1 case).
- `test_explicit_ownership_is_not_overridden_by_declarative_extension` (2 cases).

The existing generated-source warning test became
`test_generated_python_bundle_preserves_source_ownership` (MODIFY blocks; REVIEW
still plans with warning), adding one case. Net increase: **75 test cases**.
The two optional reviewer coverage suggestions (adversarial context and failed
legacy-call history) were not added; no speculative behavior change was made.

#### R1 file boundary and preserved artifacts

Exactly seven existing L2 candidate paths changed during R1:

```text
core/llm/assistance.py
core/llm/prompts.py
gui/pyxcybsim_workbench/services/llm_assist_service.py
gui/pyxcybsim_workbench/viewmodels/llm_assist.py
tests/test_llm_assistance.py
tests/gui/test_workbench_llm_prompt_assembly.py
doc/pyxcybsim_llm_v1_roadmap.md
```

R1 read context: `AGENTS.md`, `.github/copilot-instructions.md`,
`doc/guia_operativa_agentes_pyxcybsim.md`, this roadmap, and prompt files
`action-execute-roadmap-phases`, `module-create-python`, `module-extend-python`,
`module-review-python`, `create-model-linear-spec`,
`create-model-nonlinear-hybrid-spec`, `create-experiment-spec` under
`.github/prompts/` (all with `.prompt.md` suffix). Code/test context also included
`core/llm/contracts.py`, `core/llm/client.py`, `core/llm/providers/*.py`,
`core/llm/prompt_manifest.py`, Workbench `services/source_status.py`,
`widgets/llm_assist.py`, `tests/test_llm_prompts.py` and
`tests/gui/test_workbench_import_smoke.py`, plus the seven changed files above.
Read-only searches covered GUI DTO call sites; saved validation logs were read.
A guessed `create-experiment.prompt.md` path was absent; the exact manifest path
`create-experiment-spec.prompt.md` was then read. No behavior was reconstructed
from the absent name.

All other candidate files retain their pre-R1 hashes. Projection JSON, generator,
manifest/pins and authoring prompts are unchanged; JSON SHA-256 remains
`a22145e1f738a6952894b1fd28f9442a1873496b517d60121f3905707650fc7c`.
The complete saved §20 L3 prompt is unchanged: it consumes preparation generically
and needs no new call or interface assumption for this internal validation fix.
It remains NOT AUTHORIZED. L0/L1, legacy bridge, transport/cache/provenance,
scientific layers, dependencies/environment and packaging are untouched by R1.
A–E decisions and early distribution/licensing gates are unchanged; no dependency
was selected. D1/D2 remain L7 evidence, not a synthetic-resource test claim.

#### Exact R1 validation commands and results

All commands ran from the repository root. Conda used managed escalation for the
previously established Windows sandbox permission issue, without environment,
ACL or import-path workarounds. Import origin resolved to this checkout; no
editable-install repair was needed.

```powershell
git fetch origin
git status --short
git branch --show-current
git rev-parse HEAD main origin/main
conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_assistance.py tests/test_llm_prompts.py tests/test_llm_legacy.py tests/gui/test_workbench_llm_prompt_assembly.py tests/gui/test_workbench_import_smoke.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_contracts.py tests/test_llm_client.py tests/test_llm_providers.py tests/test_llm_profiles.py tests/test_llm_cache.py tests/test_runtime_detection.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label llm_l2_r1_prompt_projection_check --hard-timeout 120 -- python -m core.llm.generate_prompt_projection --source-root . --check
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
git diff --check
git diff --cached --exit-code
git status --short
```

Every command exited 0. Logs under `notes/agent-runs/2026-10-06/`:

| Run | Result | Log |
|---|---|---|
| Initial R1 focused suite | 164 passed in 11.55 s | `pytest_sandbox_tests_test_llm_assistance.py_tests_test_llm_prompts.py_tests_test_llm_legacy.py_tests_gui_test__000114.log` |
| Final focused suite after implicit-selection/ownership self-audit and CREATE payload checks | **179 passed in 12.05 s** | `pytest_sandbox_tests_test_llm_assistance.py_tests_test_llm_prompts.py_tests_test_llm_legacy.py_tests_gui_test__000300.log` |
| L0/L1 foundation | **306 passed in 4.33 s** | `pytest_sandbox_tests_test_llm_contracts.py_tests_test_llm_client.py_tests_test_llm_providers.py_tests_test_llm_000326.log` |
| Projection check, no regeneration | **PASS** | `llm_l2_r1_prompt_projection_check_000326.log` |

Import-origin, lifecycle and Git checks have console evidence. Lifecycle reports
`PASS: notes lifecycle policy satisfied`; whitespace and empty-index checks pass.
No required check was skipped. Evidence is deterministic/fake-first; no real
provider, Ollama, credential, notebook workflow or scientific runtime was used.
The GUI smoke suite still emits the previously documented deleted-widget
libshiboken teardown traces and IPKernel shutdown warning after passing; no
unrelated GUI repairs were made. These remain an existing evidence limitation.

Final Git inventory remains exactly the six modified/nine untracked paths in
the initial §19 inventory. R1 adds no new path. All changes are unstaged, index
empty; HEAD/main/origin/main remain the required published baseline. No commit,
push, publish, L3 execution or Book Phase 10 work occurred.

```text
L2-R1 — PASS / IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING
L2 — PASS / IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING
L3 — READY FOR INDEPENDENT FOCAL REVIEW / NOT AUTHORIZED
LLM CODE-READINESS — NOT SATISFIED
BOOK PHASE 10 — BLOCKED / NOT STARTED
```

Execution stops here. Neither this technical closeout nor the saved next prompt
grants author approval or authorizes another phase.

### Final independent review, author approval and publication — 2026-10-06

Following the R1 corrective implementation above, the author supplied the final
independent review outcome:

```text
L2-R1 TECHNICAL REVIEW PASS
L2 TECHNICAL / ARCHITECTURE REVIEW PASS
L3 READY FOR SEPARATE AUTHOR AUTHORIZATION
L2-R2 NOT REQUIRED
```

The author explicitly accepted L2-R1 and L2 as PASS / COMPLETE / AUTHOR APPROVED
and authorized closeout/publication of exactly the 15-path candidate recorded
above. This approval follows, and does not replace, the initial L2 PASS,
independent L2 review FAIL, R1 requirement and corrective implementation history.

Publication changes only this roadmap relative to the reviewed candidate.
The shared compatibility validator, CREATE/new-destination behavior, L0/L1
contracts, legacy bridge, prompt authoring/projection and disabled Workbench
provider boundary remain unchanged. No dependency or A–E component was selected;
`om_env.yml` remains the canonical developer/test/validation environment.
Scientific layers, packaging, installer and distribution acceptance are unchanged.
Evidence remains fake/fixture evidence, not real-provider or D1/D2 qualification.

Publication uses one commit, `Implement LLM V1 L2 shared assistance`, on
`codex/llm-v1-l2-closeout` from verified baseline
`710bcd580cb93794e0705d5001d97353383e60ff`, followed by fast-forward promotion of
`main` only if a fresh origin fetch confirms that baseline has not moved.
The resulting commit identity and remote equality are reported in the publication
closeout; this record does not claim a remote update before it is verified.

Pre-publication validation repeated the exact R1 focal/foundation and import-origin
commands above in `om_env`: **179 passed in 12.05 s**, **306 passed in 4.30 s**,
and correct checkout import origin, all exit 0. Projection verification used:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label llm_l2_publication_prompt_projection_check --hard-timeout 120 -- python -m core.llm.generate_prompt_projection --source-root . --check
```

It returned PASS / exit 0 without regeneration. Publication evidence is saved
under `notes/agent-runs/2026-10-06/`:

- `pytest_sandbox_tests_test_llm_assistance.py_tests_test_llm_prompts.py_tests_test_llm_legacy.py_tests_gui_test__075808.log`
- `pytest_sandbox_tests_test_llm_contracts.py_tests_test_llm_client.py_tests_test_llm_providers.py_tests_test_llm_075849.log`
- `llm_l2_publication_prompt_projection_check_075915.log`

The existing GUI teardown trace limitation remains as recorded above. No
implementation, scientific or dependency change was made during publication.

```text
L2-R1 — PASS / COMPLETE / AUTHOR APPROVED
L2 — PASS / COMPLETE / AUTHOR APPROVED
L3 — READY FOR SEPARATE AUTHOR AUTHORIZATION / NOT STARTED
L2-R2 — NOT REQUIRED
LLM CODE-READINESS — NOT SATISFIED
BOOK PHASE 10 — BLOCKED / NOT STARTED
```

L3 execution still requires separate author authorization. The complete next
prompt remains preserved below and has not been executed.

## 20. Complete implementation prompt — L3 (author authorized 2026-10-06)

This prompt is derived from actual L2 service/projection APIs above, the accepted
L0/L1 contracts and §6/§10 L3. Its complete canonical text below is preserved.
It was NOT AUTHORIZED at L2 publication. Separate author authorization on
2026-10-06 permitted L3 only; execution evidence and review status are in §21.

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Execute only L3 — RAG, evidence identity and bounded context — from
doc/pyxcybsim_llm_v1_roadmap.md using this complete section 20 prompt, only after
explicit L2 author acceptance and separate L3 author authorization. A technical
L2 PASS or L3 READY status does not authorize execution. Do not execute L4–L7,
Workbench send, final native magic integration or Book Phase 10.

Read and follow AGENTS.md, .github/copilot-instructions.md,
doc/guia_operativa_agentes_pyxcybsim.md, doc/documentation_lifecycle.md,
doc/pyxcybsim_licensing_and_distribution.md, roadmap sections 5–11 and 15–20,
.github/prompts/action-execute-roadmap-phases.prompt.md,
.github/prompts/module-extend-python.prompt.md and
.github/prompts/module-create-python.prompt.md.

Classify as implementation in optional evidence/context assistance tooling.
Identify source artifacts versus derived vectors/index manifests/caches. Fetch
origin and verify the then-current author-approved L2 baseline, branch and clean
or explicitly explained Git state. L2 started at 710bcd580cb93794e0705d5001d97353383e60ff;
that is historical provenance, not the expected future published L2 SHA. Stop on
missing approval, missing sources, divergent published roadmap or unexplained
changes. Never reset, clean, stash, discard, merge or rebase to manufacture a
clean baseline. Keep all changes unstaged; no commit or push is authorized.

Editable set, only where necessary for L3:
- core/llm/rag.py
- core/llm/context.py (new)
- core/llm/cache.py, core/llm/contracts.py, core/llm/assistance.py only for bounded
  evidence/manifest/cache integration; preserve all accepted L0/L1/L2 contracts
- tests/test_llm_rag.py, tests/test_llm_context.py (new)
- tests/test_llm_assistance.py, tests/test_llm_cache.py, tests/test_llm_contracts.py
  only for directly affected integration regression coverage
- small synthetic source fixtures under tests/fixtures/llm_rag/
- doc/pyxcybsim_llm_v1_roadmap.md for L3 evidence/status and complete next L4 prompt
Do not expand scope silently. An incompatible accepted contract or genuinely new
dependency requires a bounded reported decision before selecting/changing it.

Read-only context:
- core/llm/client.py, config.py, profiles.py, state.py, providers/*.py;
  all existing L0/L1/L2 tests, including prompt/legacy/Workbench tests
- core/llm/prompts.py, prompt_manifest.py, generate_prompt_projection.py,
  prompt_projection.json, _prompt_projection_pin.py and __init__.py
- current core/llm/rag.py and its callers; it currently embeds whole truncated
  files and silently pairs via min(cardinality), which L3 must replace safely
- core/config/paths.py, core/runtime_detection.py, existing resource/installation
  boundaries, pyproject.toml and om_env.yml (no declaration changes by default)
- explicitly approved scientific/source examples and DSL parsers as reference,
  never imported/executed as part of extraction; preserve source ownership
- .github prompt authors and guide when their contexts are relevant; do not
  rewrite prompts or edit generated installed resources by hand

Consume the actual shared service:
AssistanceService.request -> prepare -> PreparedQuestion.preview (L0
PreparedAssistance) -> authorize -> execute -> AssistanceOutcome. Current
prepare rejects rag_requested and accepts explicit SuppliedContext tuples with
ContextBudget character caps. Composition/PromptCatalog is shared across core
and Workbench; do not fork prompt/persona/provider logic. L3 may extend the
assistance integration for explicit evidence manifests and model-aware budgets,
preserving direct non-RAG questions and authorization on every stage/cache hit.

Preserve .github as prompt authoring authority and the verified derived installed
projection. Normal operation must not require a developer checkout. Resource
absence/drift remains blocking. Do not patch the generator, selector or projection
to hide an evidence-budget or input-contract error. L7 owns exact packaged
materialization and D1/D2 acceptance, not synthetic-root tests.

Implementation tasks:
1. Define typed source, extracted-span, chunk, embedding/index, retrieval and
   bounded-context manifests from the actual post-L2 contracts. Explicit source
   selection and project/collection identity are required; no ambient folder,
   home, kernel, Git, web or notebook-variable harvesting. Resolve paths/symlinks,
   file type/size and explicit access scope without importing/executing content.
2. Implement deterministic file-type-aware extraction for the approved bounded
   text formats (Markdown, LaTeX, Python, .modelspec, .experimentspec and approved
   project docs/inventories). Preserve equations, symbols, units, headings and
   code blocks. Record extractor/version, raw/normalized hashes, locators and
   losses. Unsupported PDF/OCR/binary extraction must diagnose, not invent text.
3. Replace whole-file chunks with reproducible structural spans and bounded
   overlap. Chunk identity includes source revision, parser/chunker versions,
   span and content hash. Preserve logical source identity and all legitimate
   locations across deduplication; do not falsify moved-file origin.
4. Build explicit embedding-stage previews using actual L1 serialized_payload
   and cache_plan. Bind settings before preview. Keep document/query task roles,
   prefixes/preprocessing, embedding route/model/revision, dimensionality and
   normalization in identities. No hidden embedding on import/list/selection/
   generation preview. Local and remote embedding stages require their own
   current explicit authorization and remote confirmation where applicable.
5. Delegate execution, retries, deadline/cancellation, configured fallback and
   cache integrity to L1. Enforce full cardinality, order, finite nonempty vectors
   and consistent dimensions; never truncate to min or pair silently. Failure
   must not publish a successful/usable index. Do not weaken cache v4 pending/
   completed semantics or infer completion from physical record presence.
6. Keep simple cosine retrieval with explicit score/method, ranked chunk IDs,
   source locator/hash, retrieval time and freshness. Verify query/index embedding
   compatibility. Recheck source identity before evidence-bearing generation;
   changed/deleted/renamed sources and changed embedding/preprocessor identities
   require explicit invalidation/rebuild or a new no-RAG request/consent.
7. Budget mandatory system/project/persona/custom/user/history/evidence/output
   together against an explicit model limit. Use a documented conservative
   estimate if no approved tokenizer exists, never claim exact tokens. Preserve
   all mandatory prompt bodies; expose omitted/truncated evidence ranges and
   do not silently split equations/code into misleading fragments. Deduplicate
   repeated content without losing locators or source provenance.
8. Supply only selected retrieved chunks to shared composition and bind their
   manifest/identity into the exact L0 preview/authorization. Post-check citations
   against that supplied manifest; unknown/unretrieved IDs become diagnostics,
   not evidence. LLM output and retrieval never grant scientific validation,
   tool actions, source edits, imports, simulation or kernel execution.
9. Reuse L1 StateLocations/StateStore ownership and request > project > user >
   shipped restrictive policy. No CWD-based ownership or parallel configuration
   store. Keep index metadata/cache derived and source-preserving; require an
   explicit owner/project where appropriate, diagnose no-project requests and
   unavailable/read-only storage, preserve user customization on upgrade, and
   require explicit scope for deletion/invalidation. Persist secret references
   only; no credentials, hidden payload retention or automatic history migration.

Inherited A–E/early gate: stdlib and already selected components first; no new
extraction/tokenizer/vector database dependency is assumed. Before selecting any
new component STOP and report exact identity/version/range, purpose, A–E category,
shipped/optional/external disposition, developer-environment consequence, licence,
native/transitive closure and size, D1/D2 implication, blocker/owner/release gate.
Seek bounded author authorization. API/model support is not redistribution rights;
C runtimes/D services remain external and E weights absent by default. Carry L1
LEGAL REVIEW REQUIRED obligations unchanged. om_env.yml remains canonical and
om_ml.yml is not a mandatory LLM environment. No dependency/packaging/installer/
notice/licence-audit tool edits are authorized by this prompt.

Required tests: explicit selection with no hidden network/provider/credential
operations; deterministic extraction/chunk spans/equations/code; raw/normalized
hash distinction; same text at multiple locations; moved/changed/deleted sources;
task-aware query/document embedding differences; cardinality/order/dimension and
nonfinite failures; atomic incomplete-index rejection; stale/incompatible index
rejection; source-preserving invalidation/no-project/read-only state; aggregate
budget including mandatory prompt and output; visible omissions; current
authorization before embedding/cache use; exact preview equality and stale
consent after evidence changes; only retrieved citations accepted; safe unknown
usage/provenance and sanitized failure/cancellation/late-result handling.
Use fake providers/mock HTTP/synthetic roots. Never call real providers or
Ollama, download runtimes/weights, execute source or assert D1/D2 acceptance.

Validation from repository root in om_env, first the exact import-origin check:
conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"
Apply canonical editable-install correction only if needed, never import hacks.
Create both named L3 test files before the focal command:
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_rag.py tests/test_llm_context.py tests/test_llm_assistance.py tests/test_llm_cache.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_contracts.py tests/test_llm_client.py tests/test_llm_providers.py tests/test_llm_profiles.py tests/test_llm_prompts.py tests/test_llm_legacy.py tests/test_runtime_detection.py tests/gui/test_workbench_llm_prompt_assembly.py tests/gui/test_workbench_import_smoke.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
git diff --check
Classify failures before fixes: environment/import origin, Windows permissions,
stale API tests, missing source, external runtime, production regression or
scientific issue. Use managed escalation for known permission symptoms with
the unchanged command; never repair scientific code to hide those failures.

Acceptance: locatable reproducible evidence; no stale/incompatible successful
index or silently missing vectors; no embedding/remote egress before consent;
mandatory complete prompts survive budgets; cited evidence matches supplied
retrieval; direct questions and L0/L1/L2 boundaries remain intact. No L4 send/UI,
L5 source validation integration, L6 native magic/Jupyter qualification, L7
packaging or Book Phase 10 implementation.

Close out with exact APIs/files inspected/changed, commands/exits/logs, fake
versus real evidence, skips/risks, A–E impact, installed/state boundary and final
Git status. Save the full next L4 prompt from actual post-L3 code in this roadmap.
Only after validation report L3 PASS / IMPLEMENTED AND VALIDATED / AUTHOR REVIEW
PENDING; L4 READY FOR SEPARATE AUTHOR AUTHORIZATION / NOT AUTHORIZED; LLM
CODE-READINESS NOT SATISFIED; BOOK PHASE 10 BLOCKED / NOT STARTED. Do not declare
author approval. Leave changes unstaged, do not commit/push, do not execute L4.
STOP.
```

## 21. L3 evidence implementation and validation — 2026-10-06

**Current author decision: L3-R1 and L3 — PASS / COMPLETE / AUTHOR APPROVED;
L3-R2 — NOT REQUIRED.** The final approval record below supersedes earlier
pending-review/readiness labels, including the historical summary and §22
readiness preamble. L4 is READY FOR SEPARATE AUTHOR AUTHORIZATION / NOT AUTHORIZED.

### Initial implementation record — historical, before independent review

The following initial implementation report and its PASS are historical test
evidence, not independent acceptance. The later independent review FAIL and
bounded L3-R1 correction are recorded at the end of this section and govern
current readiness. The original §20 implementation prompt remains unchanged.

**L3 — PASS / IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING.**
The author explicitly authorized §20 with `stop_after_each_phase` and
`MAX_PHASES_PER_RUN=1`. `git fetch origin` succeeded, the working tree was clean,
and HEAD/main/origin/main all equalled
`987ad973d6d4b527fb7c982da962270fa0d9904f` on `main`. The published §19 recorded
L2-R1/L2 author approval, L2-R2 NOT REQUIRED and L3 NOT STARTED. No baseline
reset, stash, merge, rebase, staging, commit or push occurred.

Classification: implementation in optional evidence/context assistance tooling.
Selected files are source authority; extracted spans, chunks, vectors, index
manifests and retrieval/budget snapshots are derived. The change consumes L0
values/policy, L1 execution/state/cache and L2 composition. No parallel provider,
persona, prompt, authorization or configuration system was added.

### APIs, identities and extraction

`core.llm.rag` defines frozen typed values using the existing L0 value/hash
machinery: `SourceSelection`, `SourceIdentity`, `ExtractedSpan`, `ChunkPolicy`,
`Chunk`, `Omission`, `Corpus`, `EmbeddingRecipe`, `EmbeddingIdentity`, `RAGIndex`,
`EmbeddedQuery`, `RetrievalHit`, `RetrievalResult`, `PreparedEmbedding` and
`EmbeddingOutcome`. `core.llm.context` adds `ModelBudget`, `EvidenceGroup` and
`BoundedEvidence`. These are explicit snapshots, not authority extracted from
LLM responses; hashes detect drift and are not signatures against hostile code.

`SourceSelection(project, collection, root, logical_path, approved_document=False)`
requires explicit absolute project/access roots and an explicit relative file.
`extract(selection)` and `collect(tuple_of_selections, policy=ChunkPolicy())`
resolve paths and symlinks within that scope, reject escapes/directories/missing
sources, and never enumerate a folder, import/execute selected content, inspect
Git/kernel state or fetch web content. RAG execution requires the matching
explicit project in `StateLocations`; no-project direct questions still work.

Logical identity binds project, collection, logical path, resolved access root
and resolved file location. Revision identity includes SHA-256 of raw bytes and
separately normalized UTF-8 text, file format, `utf8-structural-v1` extractor,
line spans and declared normalization losses. Only UTF-8 BOM removal and CRLF/CR
to LF conversion are performed; symbols, spacing, equations and units survive.
Different locations with identical content have distinct source/chunk IDs.
Moves/renames establish a new location identity and require explicit recollection;
old locators are never silently rewritten.

Supported source formats: `.md`, `.tex`, `.py`, `.modelspec`, `.experimentspec`.
Explicitly approved project documents/inventories may use `.txt`, `.json`, `.csv`
or `.tsv` with `approved_document=True`. UTF-8 errors, binary/control content,
PDF/OCR and unapproved formats diagnose. There is no OCR, PDF extraction,
LaTeX macro expansion/include resolution or notebook extraction. Python uses
stdlib AST syntax inspection only; a syntax error blocks extraction. JSON is
syntax-checked; JSON/CSV/TSV inventory units are retained whole to preserve
relationships and multiline records, or omitted whole if too large.

Structural spans preserve Markdown headings/paragraphs/fenced or indented code,
LaTeX headings/display equations/environments, Python top-level AST structures
including decorators, and ordered declarative sections. This is evidence
segmentation, not a replacement DSL parser/validator. `whole-spans-v1` groups
contiguous spans with default 4,000-character chunks and at most 256 characters
of whole-span overlap. It never fragments an oversized code/equation/structure
to meet the cap: `Omission` records source ID, full line range and reason.
Limits: 64 selected files, 512,000 raw bytes/file, 2,000,000 raw bytes/collection,
2,048 chunks, 128 unique texts/embedding call and 2,000,000 transformed input
bytes/call. Larger selections diagnose; no implicit partial batching/index.
Extraction/chunk omissions are exposed in embedding and generation manifests.

### Authorized embedding, retrieval and generation

The supported flow is:

```python
from core.llm.context import ModelBudget
from core.llm.rag import SourceSelection, EmbeddingRecipe, collect, retrieve

# service is the existing configured AssistanceService with an explicit project.
request = service.request("Explain the selected evidence", request_id="q1", rag_requested=True)
corpus = collect((SourceSelection(request.project, "selected-docs", request.project, "doc.md"),))
documents = service.prepare_index(request, corpus, recipe=EmbeddingRecipe(dimension=768))
# Display documents.preview, destinations and retention; record the actual user action.
document_auth = service.authorize(documents, explicit_action=True, remote_egress_confirmed=False)
indexed = service.execute_evidence(documents, document_auth)
# Require COMPLETED and non-null index; otherwise display diagnostics and stop.
query = service.prepare_query(request, indexed.index)
query_auth = service.authorize(query, explicit_action=True, remote_egress_confirmed=False)
embedded_query = service.execute_evidence(query, query_auth)
# Require COMPLETED and non-null query.
retrieved = retrieve(indexed.index, embedded_query.query, k=5)
prepared = service.prepare(request, evidence=retrieved,
    model_budget=ModelBudget(request.profile.generation.model, context_window=32768))
# Display exact generation payload, evidence, omissions and estimate before consent.
send_auth = service.authorize(prepared, explicit_action=True, remote_egress_confirmed=False)
answer = service.execute(prepared, send_auth)
```

Dimensions/context limits in this example are caller configuration, **not model
qualification or defaults inferred from a name**. Remote destinations require
their own explicit confirmation at each applicable stage. `EmbeddingRecipe`
declares separate document/query prefixes and optional provider task types,
dimension, `identity-v1` preprocessing and `none` normalization. Nomic-style
prefixes and Gemini retrieval task types are tested with fakes, not model claims.
Recipe, role, ordered content hashes and the actual L1 route/model/revision
participate in embedding identity. Unknown model revision remains explicitly
unknown; a mutable remote alias cannot be independently authenticated here.

`prepare_index` and `prepare_query` use the shared service's privacy-intersected
configuration and actual L1 `bind_settings`, `serialized_payload` and `cache_plan`.
They do not construct transports or resolve credentials. `authorize` also accepts
`PreparedEmbedding`, with BUILD_INDEX and QUERY_EMBEDDING respectively. The
execution method re-prepares and compares the entire snapshot before L1 cache
access. L1 owns providers, retries, timeout/cancellation, configured fallback,
vector integrity and cache v4. Successful embeddings are paired with exact order
and cardinality (`zip(..., strict=True)`), never `min`. Missing/empty/nonfinite/
inconsistent vectors fail. Cosine also rejects zero or nonfinite norms.

Identical text shares embedding work, while each source/span retains its own
chunk and vector relation. A document call is one bounded atomic batch. No
index is returned/published on partial failure, stale sources, cancellation or
deadline. Sources and state are checked again after embedding; metadata writes
remain pending through the final guard. A cancelled pending SQLite record cannot
be replayed even if another writer prevents cleanup. Late provider results do
not become indexes. Cancellation cannot guarantee a remote server stopped work.

`RAGIndex.identity` hashes corpus and embedding identity, including ordered
content/vector hashes; creation time is separate provenance, allowing repeated
identical builds to retain semantic identity. `validate_index`/`ensure_fresh`
re-extract the explicit source set and reject changed/deleted/moved sources,
extractor/chunker changes and integrity drift. No stale index is used implicitly.
Rebuild or a separately prepared no-RAG request is required. Metadata-only disk
records never count as a loadable successful vector index; reusable in-memory
indexes and explicitly authorized L1 embedding-cache reconstruction are the
supported reuse paths.

`retrieve(index, query, k=5)` / `index.topk(query, k)` perform stable cosine
ranking with chunk-ID tie breaks. `RetrievalResult` retains method, ranks,
scores, exact chunks and their source hashes/locators, query/index identity,
retrieval timestamp and checked freshness. Query/index route, model/revision,
recipe, role, dimensions and vector identity must match before scoring.
An embedding fallback cannot silently mix spaces: using an index made through
a fallback requires explicitly selecting its actual embedding route; an
incompatible query fallback is rejected. L1 fallback transport policy is unchanged.

`AssistanceService.prepare(..., evidence=..., model_budget=...)` accepts RAG only
with `rag_requested=True`, matching project/question/embedding identity and a
verified retrieval. Freshness and ranks are rechecked before generation, including
generation cache hits. Only retrieved chunks that fit are supplied. Duplicate
text is supplied once with every selected locator/ID retained. `PreparedQuestion`
stores retrieval, model budget and bounded manifest; the L0 context hash binds
the exact bounded manifest, omissions and source identities. Any relevant
change invalidates consent. `.github` authoring and the installed prompt
projection remain unchanged; complete mandatory bodies still use L2 `compose`.

### Aggregate budgeting and citations

Budgeting includes product/system and project prompts, persona/custom system,
task/question, all explicitly supplied context/history, evidence metadata/text
and output allowance. History is only caller-supplied `SuppliedContext`; no
automatic history capture or persistence exists. `ModelBudget` binds the actual
generation `ModelIdentity` to a caller-declared window. Every distinct configured
fallback generation model requires an explicit `fallback_budgets` entry; the
smallest window and greatest framing allowance govern admission.

The estimate is **one token per UTF-8 byte of complete system/user strings plus
at least 256 framing tokens**, then the required output allowance. It is a
documented conservative estimate, not exact token counting or proof of an
arbitrary tokenizer's framing. Existing L2 character/item limits also apply.
Mandatory input overflow blocks; evidence is admitted in retrieval order as
whole content groups, with full omitted ranges exposed. If no evidence fits,
RAG fails explicitly instead of silently becoming a direct question.

The payload declares citation syntax `[evidence:<chunk-id>]`. `check_citations`
accepts only IDs in the **supplied bounded evidence**, returning typed L0
`ContextItem` citations. Unknown, unretrieved or budget-omitted IDs generate
`unknown_or_unsupplied_evidence_citation`; their raw value is not reflected in
diagnostics. Other free-form references remain unverified model prose. This
checks evidence membership, not claim entailment or scientific correctness.
LLM interpretation remains separate from retrieval and from independent
deterministic/scientific validation; no granted actions or validation are added.

### State, compatibility, dependencies and limitations

L1 `StateStore`/`StateLocations` remain the sole ownership/configuration layer.
RAG has no CWD-derived storage or no-project fallback. Default persistence stays
off. Optional `persist_index_metadata=True` requires effective persistent-payload
permission and binds its hash-only retention plan into the embedding preview.
Metadata uses existing `DiskCache(scope="index")` beneath the explicit project's
state cache with the configured v4 TTL/quota and pending/completed semantics.
It contains hashes/IDs and creation time, no source text, vectors or credentials.
Read-only/unavailable index storage is an explicit diagnostic with a completed
in-memory result when computation succeeded; it does not claim a persisted index.
Existing `StateStore.delete(DeletionScope(... CACHE_INDEX, "index", project),
confirmed_scope_hash=...)` clears only that scope. Source files and custom
configuration remain untouched; newer cache schemas are not migrated implicitly.
No conversation persistence, credential values, external secrets or parallel
index configuration is introduced. Exact installer lifecycle evidence remains L7.

The obsolete `build_rag_index_from_paths` export is retained as a fail-closed
migration diagnostic with no I/O: its former signature cannot express project,
scope or embedding authorization. `Chunk`/`RAGIndex` now represent evidence
contracts, and `topk` requires an identity-bearing `EmbeddedQuery`. There were
no repository Python callers beyond lazy exports. Ordinary L2 direct Python
questions with `rag_requested=False` retain identical composition and perform
no extraction, chunking, embedding, indexing or retrieval.

**Dependency gate: NO NEW COMPONENT / NO DEPENDENCY CHANGE.** L3 uses existing
CPython standard-library AST, hashing, JSON, math and SQLite/L1 infrastructure;
no tokenizer, extraction library, vector DB, native/transitive closure or model
weights were selected. A gains project-owned BSD-3-Clause code; B is unchanged,
C/D remain external and E absent. `om_env.yml` remains canonical; `pyproject`,
environments, packaging, installers, notices and licence-audit tooling are
unchanged. Existing L1 LEGAL REVIEW REQUIRED obligations are retained, not
cleared by these tests. D1/D2 size and exact-artifact acceptance remain L7.

Preserved contracts: L0 request/persona/context/authorization; Standard declarative
authority and Advanced review-first/generated protection; independent routes;
LOCAL/HYBRID/CLOUD; L1 retry/deadline/cancel/cache-v4/secret references; L2 shared
composition and exact payload identity. Scientific units, time, solver, ZOH/state
jumps, observables, datasets/export, metrics and external-runtime boundaries are
unchanged. No L4 send, L5/L6/L7 implementation or Book Phase 10 work occurred.

Limits are deliberate: bounded text extraction only; oversized structural units
are omitted; no semantic citation verification; snapshots cannot lock external
files or attest a mutable provider alias; trusted injected providers must honor
L1's ordered-vector contract. No tokenizer/model-window, real-provider, notebook
workflow, scientific-runtime or installed D1/D2 qualification is claimed.

### Exact inspected and changed paths

Inspected from disk (complete implementation inputs, or relevant sections/searches
for larger references and regression inventories):

```text
AGENTS.md
.github/copilot-instructions.md
.github/prompts/action-execute-roadmap-phases.prompt.md
.github/prompts/module-create-python.prompt.md
.github/prompts/module-extend-python.prompt.md
doc/guia_operativa_agentes_pyxcybsim.md
doc/documentation_lifecycle.md
doc/pyxcybsim_licensing_and_distribution.md
doc/pyxcybsim_llm_v1_roadmap.md
core/llm/__init__.py
core/llm/assistance.py
core/llm/rag.py
core/llm/context.py
core/llm/contracts.py
core/llm/config.py
core/llm/client.py
core/llm/cache.py
core/llm/profiles.py
core/llm/state.py
core/llm/prompts.py
core/llm/prompt_manifest.py
core/llm/generate_prompt_projection.py
core/llm/prompt_projection.json
core/llm/_prompt_projection_pin.py
core/llm/providers/base.py
core/llm/providers/openai_provider.py
core/llm/providers/gemini_provider.py
core/llm/providers/groq_provider.py
core/llm/providers/local_http_provider.py
core/config/paths.py
core/runtime_detection.py
core/models_py/specs/parser.py
core/scenarios/experiment_specs/parser.py
tests/test_llm_rag.py
tests/test_llm_context.py
tests/test_llm_assistance.py
tests/test_llm_cache.py
tests/test_llm_contracts.py
tests/test_llm_client.py
tests/test_llm_providers.py
tests/test_llm_profiles.py
tests/test_llm_prompts.py
tests/test_llm_legacy.py
tests/test_runtime_detection.py
tests/gui/test_workbench_llm_prompt_assembly.py
tests/gui/test_workbench_import_smoke.py
gui/pyxcybsim_workbench/services/llm_assist_service.py
gui/pyxcybsim_workbench/viewmodels/llm_assist.py
gui/pyxcybsim_workbench/widgets/llm_assist.py
gui/pyxcybsim_workbench/widgets/notebook_execution_worker.py
gui/pyxcybsim_workbench/widgets/tool_registry.py
gui/pyxcybsim_workbench/main_window.py
gui/pyxcybsim_workbench/services/workbench_config_service.py
gui/pyxcybsim_workbench/settings.py
pyproject.toml
om_env.yml
tools/agent/run_tests.py
```

Saved logs listed below were also inspected. Exact changed set (six paths;
three modified and three new/untracked, all unstaged):

```text
M  core/llm/assistance.py
M  core/llm/rag.py
M  doc/pyxcybsim_llm_v1_roadmap.md
?? core/llm/context.py
?? tests/test_llm_context.py
?? tests/test_llm_rag.py
```

L0 contracts, L1 cache/client/state and existing tests required no modification.
Synthetic sources are created under test temporary roots; no scientific source
fixture or declaration was modified. No prompt/projection artifact was edited.

### Saved-file validation and closeout

Exact commands, from this repository root:

```powershell
git fetch origin
git branch --show-current
git rev-parse HEAD main origin/main
git status --short
conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"
conda run --no-capture-output -n om_env python tools/agent/env_check.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_rag.py tests/test_llm_context.py tests/test_llm_assistance.py tests/test_llm_cache.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_contracts.py tests/test_llm_client.py tests/test_llm_providers.py tests/test_llm_profiles.py tests/test_llm_prompts.py tests/test_llm_legacy.py tests/test_runtime_detection.py tests/gui/test_workbench_llm_prompt_assembly.py tests/gui/test_workbench_import_smoke.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label llm_l3_lint --hard-timeout 120 -- python -m ruff check core/llm/rag.py core/llm/context.py core/llm/assistance.py tests/test_llm_rag.py tests/test_llm_context.py
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
git diff --check
git diff --cached --exit-code
git status --short
```

Import-origin first failed with Conda `NotWritableError` (exit 1, console only),
then the **unchanged command** passed via managed escalation (exit 0) and resolved
`core` to this checkout. Subsequent Conda commands used that established path.
No editable-install correction, dependency install or ACL change was needed.
`env_check.py`: exit 0, REQUIRED_FAILURES=0. `rg.exe`'s Windows alias could not
launch; read-only searches used `git grep` and PowerShell `Select-String`.

Logs below are under `notes/agent-runs/2026-10-06/`. The focal log prefix is
`pytest_sandbox_tests_test_llm_rag.py_tests_test_llm_context.py_tests_test_llm_assistance.py_tests_test_llm_cac_`;
the foundation prefix is
`pytest_sandbox_tests_test_llm_contracts.py_tests_test_llm_client.py_tests_test_llm_providers.py_tests_test_llm_`.

| Command/run | Exit | Evidence |
|---|---:|---|
| Initial focal, `081942.log` | 1 | 21 passed, 2 setup/teardown errors: oversized parametrized test ID exceeded Windows environment-variable limit. Fixture IDs corrected; no production fix. |
| Focal, `082001.log` | 0 | 163 passed in 10.54 s. |
| Focal with source/cancellation/task-role regressions, `082214.log` | 0 | 168 passed in 10.89 s. |
| Focal, `082531.log` | 0 | 169 passed in 11.19 s; includes all configured generation-model budgets. |
| Final focal, `083301.log` | 0 | **170 passed in 11.17 s**; includes analytic cosine scores, ranking and provenance. |
| Foundation, `082304.log` | 0 | **383 passed in 10.79 s**. |
| Final foundation, `082649.log` | 0 | **383 passed in 10.59 s**. |
| Initial lint, `llm_l3_lint_082317.log` | 1 | Import ordering, immutable default construction style, adjacent-boundary zip and nested-if findings; bounded cleanup in changed files. |
| Import ordering, `llm_l3_import_order_082401.log` | 0 | `run_monitored.py --label llm_l3_import_order --hard-timeout 120 -- python -m ruff check --select I --fix` followed by the same five paths. |
| Lint, `llm_l3_lint_082544.log` | 0 | All checks passed. |
| Final lint, `llm_l3_lint_083457.log` | 0 | All checks passed on the final five Python files. |
| Notes lifecycle | 0 | PASS; console evidence, no separate log. |
| `git diff --check` | 0 | No whitespace errors; console evidence. |
| `git diff --cached --exit-code` | 0 | Index empty; all six changed paths remain unstaged. |

Final Git status contains exactly the six paths listed above. HEAD, main and
origin/main remain at `987ad973d6d4b527fb7c982da962270fa0d9904f`.
The complete fenced canonical §20 prompt was compared with `origin/main` and
is unchanged. No commit, push, L4 execution or Book Phase 10 work occurred.
The wrapper's recorded child EXIT_CODE is authoritative;
the outer Conda PowerShell status sometimes reports zero for failed child runs.
All evidence is static or deterministic fake-provider/mock-HTTP/synthetic-root
testing. No real OpenAI/Gemini/Groq/Ollama call, credential access, model/runtime
download or scientific execution occurred. GUI smoke retains the previously
documented libshiboken deleted-widget traces and IPKernel shutdown warning despite
exit 0; no unrelated GUI repair or manual GUI acceptance is claimed.

```text
L3 — PASS / IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING
L4 — READY FOR SEPARATE AUTHOR AUTHORIZATION / NOT AUTHORIZED
LLM CODE-READINESS — NOT SATISFIED
BOOK PHASE 10 — BLOCKED / NOT STARTED
```

L3 execution stops here. Author review is pending; no author approval is implied.
The complete next prompt below is saved continuation material, not permission.

### Independent review FAIL and L3-R1 corrective pass — 2026-10-06

Historical chain: **L3 initial implementation → independent technical/architecture
review FAIL → L3-R1**. The author supplied three blockers and explicitly authorized
only their corrective pass, with `stop_after_each_phase` and `MAX_PHASES_PER_RUN=1`.
Review provenance is the author's supplied R1-01/R1-02/R1-03 findings in this task;
no separate review file was supplied or located, and no independent review was
performed or inferred by this implementation pass. The original FAIL remains
FAIL; passing corrective tests does not replace reviewer re-entry or approval.

`git fetch origin` exited 0. HEAD, main and origin/main matched
`987ad973d6d4b527fb7c982da962270fa0d9904f` (`Implement LLM V1 L2 shared assistance`).
Starting status matched the six-path local candidate: modified `assistance.py`,
`rag.py` and this roadmap; untracked `context.py`, `test_llm_context.py` and
`test_llm_rag.py`, at their paths listed in the initial inventory above. All
existing work was preserved. No reset, clean, stash, checkout replacement,
discard, staging, commit or push was performed.

#### R1-01 — evidence freshness across L1 generation coordination

Root cause: L3 re-prepared before execution, but L1's subsequent guards knew only
authorization, cancellation and deadlines. Evidence could change during a call,
retry backoff or cache access without preventing successful generation/cache
publication. This was a production consistency defect, not provider qualification.

`LLMClient.ask(..., consistency_check: Callable[[], None] | None = None)` adds
one optional evidence-agnostic, read-only caller invariant. `AssistanceService`
supplies the existing `rag.ensure_fresh(prepared.evidence.index.corpus)` authority
only for RAG. No alternative source/hash authority or L3 retry loop exists.
L1 owns every provider attempt, fallback, retry, cache access and terminal result.
Callback failure becomes sanitized `execution_consistency_failed`, cannot retry,
and produces FAILED assistance with no answer or verified citations.

Checkpoints run before execution/cache work, after lookup, immediately before
cache-hit acceptance, before each attempt/retry and after provider construction
but before invocation, after a provider result, before staging persistence, after
staging, and at terminal publication/success. Existing high-frequency transport,
backoff and SQLite-lock guards remain free of source hashing. Callback exceptions
are not interpreted as retryable vendor failures. Failure before any attempt also
now records `attempt_seconds=0.0`; the focal test exposed the previous integer-zero
metadata incompatibility with the typed `Usage` contract.

The existing v4 pending/completed cache protocol is reused without changing
`cache.py` or its ownership/schema. Staging remains invisible. L1 supplies a
publication-budget callback to `complete_write`: it checks consistency before
publication and inside the SQLite transaction after UPDATE, immediately before
commit. A consistency exception rolls back the completed bit and L1 invalidates
the exact pending write. If publication is skipped/unavailable, consistency is
checked again before successful return. Cache hits get a separate final
checkpoint. Cancellation/deadline polling and the existing terminal-success
decision are preserved; no cancellation check after completed publication
retroactively revokes success.

Freshness is a bounded source-identity snapshot at these transitions, not a file
watcher or filesystem lock. Completion linearizes at the final consistency check
(inside the publication transaction when cached); future reuse always checks the
current evidence again. An external change-and-restore entirely between source
checks cannot be observed by a hash snapshot. This limitation is explicit, not
a claim of atomic locking against arbitrary external writers.

Regression evidence: event-controlled modification/deletion during blocked
generation; source change after a retryable failure during backoff; changes
during cache lookup and final hit processing; post-staging, publication-entry,
inside-transaction and unavailable-publication changes. Persistent tests inspect
SQLite completed records and prove that restoring original source bytes cannot
replay the failed generation. Existing before-execute drift tests remain. L1
tests independently prove bounded callback frequency and sanitized zero-attempt
failure. All providers and roots are fake/synthetic.

#### R1-02 — ordered, non-overlapping Python base extraction

Root cause: each top-level AST node emitted its entire physical line interval,
so nodes sharing a line duplicated bytes. `_ranges` now sorts AST intervals and
coalesces overlaps before emitting structure and gap spans. The invariant is an
ordered partition of normalized source lines: each line appears exactly once;
concatenating base span text reproduces the selected normalized source. The fix
is interval-based, not semicolon-specific. Decorators, compact bodies, comments,
blank gaps and missing final newline are retained. Deliberate chunk overlap is
separate and is not part of that reconstruction invariant.

`EXTRACTOR` becomes `utf8-structural-v2`, invalidating prior derived identities.
Four focused Python cases cover shared-line statements, compact function/class/
conditional bodies, decorators, comments, blanks and gap preservation.

#### R1-03 — explicit structural context boundaries

Root cause: chunk overlap previously retained only the final span, potentially a
blank separator, while supplied evidence omitted `ExtractedSpan.section` and
did not identify separated definitions/units/headings or declarations.

Whole-span overlap now retains the longest contiguous suffix fitting both overlap
and chunk limits. It preserves adjacent structural context when that context fits
without fragmenting it. `Chunk.separated_context` deterministically records the
preceding source prefix and any gaps absent from that chunk as bounded line
intervals. This conservative source-order relationship does not assert scientific
dependency or fabricate explanatory text. Each supplied locator renders the
actual span sections/ranges and `preceding_context_not_in_chunk` ranges, together
with source ID, path locator and revision hashes. The marker describes this chunk;
another separately retrieved chunk may supply some of those ranges.

No unselected source body is introduced. Section labels are exact extracted
source labels. The final provider payload contains this metadata through the
existing `SuppliedContext.locator`; complete serialized metadata counts in the
same aggregate UTF-8-byte estimate as evidence and mandatory prompts. The bounded
manifest and exact preview therefore bind it to authorization. `CHUNKER` becomes
`whole-spans-context-v2`; old chunks/indexes/previews require rebuilding.

Tests retrieve and supply only the posterior chunk for LaTeX equation with
definitions/units, align, .modelspec and .experimentspec. They check absent prefix
ranges, inherited/current sections, provider-payload equality, exact estimator
accounting, acceptance at the estimated limit and rejection one unit below it.
A separate boundary test proves units plus blank separators survive when the
whole structural suffix fits the overlap. No DSL, units or scientific semantics
were changed or scientifically validated.

#### R1 inspected and changed scope

Read: `AGENTS.md`, `.github/copilot-instructions.md`,
`doc/guia_operativa_agentes_pyxcybsim.md`, `doc/documentation_lifecycle.md`, this
roadmap (including historical §20/§21 and saved §22),
`.github/prompts/action-execute-roadmap-phases.prompt.md`,
`.github/prompts/module-extend-python.prompt.md`,
`core/llm/{assistance,client,rag,context,cache,contracts,prompts}.py`,
`tests/test_llm_{rag,context,client,cache}.py`, `tools/agent/run_tests.py`,
and the saved R1 logs below. The fetched main revision was inspected via Git.
Two initially guessed abbreviated prompt filenames were absent; the actual
tracked prompt paths above were then resolved/read. A read-only filename search
encountered inaccessible old July dependency directories under ignored notes;
they are unrelated to R1 and were not modified or used as review evidence.

Exact changed/final candidate set (eight paths, all unstaged):

```text
 M core/llm/assistance.py
 M core/llm/client.py
 M core/llm/rag.py
 M doc/pyxcybsim_llm_v1_roadmap.md
 M tests/test_llm_client.py
?? core/llm/context.py
?? tests/test_llm_context.py
?? tests/test_llm_rag.py
```

Only `client.py` and `test_llm_client.py` expand the initial six-file candidate;
both are expressly permitted by R1 and necessary for the generic L1 consistency
hook and its independent coordination tests. No provider, cache/state ownership,
dependency/A–E, environment, packaging, installer, prompt projection, Workbench,
scientific/runtime, external integration or book source was changed.

#### Exact R1 validation commands and saved evidence

All commands ran from the repository root; Conda used managed escalation for the
previously established native-Windows environment access requirement. Import
origin passed first (exit 0, console), resolving `core` to this checkout; no
editable-install, package install or permission change was needed.

```powershell
git fetch origin
git rev-parse HEAD main origin/main
git status --short
conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_rag.py tests/test_llm_context.py --timeout 1800 -- -- -k r1
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_rag.py tests/test_llm_context.py tests/test_llm_client.py --timeout 1800 -- -- -k r1
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_rag.py tests/test_llm_context.py tests/test_llm_assistance.py tests/test_llm_cache.py tests/test_llm_client.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_contracts.py tests/test_llm_client.py tests/test_llm_providers.py tests/test_llm_profiles.py tests/test_llm_prompts.py tests/test_llm_legacy.py tests/test_runtime_detection.py tests/gui/test_workbench_llm_prompt_assembly.py tests/gui/test_workbench_import_smoke.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label llm_l3_lint --hard-timeout 120 -- python -m ruff check core/llm/rag.py core/llm/context.py core/llm/assistance.py tests/test_llm_rag.py tests/test_llm_context.py
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
git diff --check
git diff --cached --exit-code
git status --short
```

The doubled `-- --` preserves pytest's separator through this Conda CLI. The
initial focused invocation with only `-- -k r1` stopped in argparse (exit 2,
console only, no tests/log); this was argument forwarding, not project failure.
The wrapper's child EXIT_CODE is authoritative: the outer Conda launcher can
report 0 despite a failing child, as in the first focal and lint runs.

All following log filenames are relative to `notes/agent-runs/2026-10-06/`.
Prefix **F** = `pytest_sandbox_tests_test_llm_rag.py_tests_test_llm_context.py_`;
**C** = `pytest_sandbox_tests_test_llm_rag.py_tests_test_llm_context.py_tests_test_llm_client.py_`;
**L** = `pytest_sandbox_tests_test_llm_rag.py_tests_test_llm_context.py_tests_test_llm_assistance.py_tests_test_llm_cac_`;
**B** = `pytest_sandbox_tests_test_llm_contracts.py_tests_test_llm_client.py_tests_test_llm_providers.py_tests_test_llm_`.

| Run | Exit | Result and exact log (prefix + filename) |
|---|---:|---|
| Initial focused R1 | 1 | 7 passed, 1 failed; zero-attempt integer metadata defect described above; **F**`092416.log` |
| Focused after metadata fix | 0 | 16 passed; **F**`092437.log` |
| Expanded R1 client/cache boundaries | 0 | 20 passed; **C**`092540.log` |
| Final event-controlled retry/overlap cases | 0 | 21 passed, 131 deselected; **C**`092628.log` |
| Complete L3 focal plus client | 0 | **254 passed in 17.25 s**; **L**`092657.log` |
| Existing L0/L1/L2 regression foundation | 0 | **385 passed in 11.05 s**; **B**`092737.log` |
| Initial existing L3 lint scope | 1 | B905 in the new adjacent-span assertion; changed to `pairwise`; `llm_l3_lint_092709.log` |
| Final existing L3 lint scope | 0 | All checks passed; `llm_l3_lint_092749.log` |
| Final focused after assertion lint fix | 0 | 21 passed; **C**`092838.log` |

No required tests were skipped; focused deselection selected R1 only before full
replay. Evidence is fake providers, event coordination, synthetic source roots
and actual local SQLite operations. No real provider/Ollama call, credential use,
download, PDF/OCR, vector DB, new tokenizer, Modelica/FMU or scientific execution
was performed. Foundation GUI smoke retains the inherited deleted-widget/IPKernel
teardown warnings with exit 0; no manual GUI or real-runtime qualification is
claimed. Independent focal review and author acceptance remain outstanding.

Final `check_notes_lifecycle.py`: exit 0, PASS (console evidence).
`git diff --check`: exit 0, no whitespace errors. `git diff --cached --exit-code`:
exit 0, empty index. `git status --short`: exit 0, exactly the eight paths above
(five modified, three untracked), all unstaged. HEAD/main/origin/main still equal
the starting published L2 SHA. No execution of L4 or Book Phase 10 occurred or is
authorized by this correction. The complete canonical fenced §20 prompt is
unchanged from fetched `origin/main`.

```text
L3-R1 — IMPLEMENTED AND VALIDATED / INDEPENDENT FOCAL REVIEW REQUIRED
L3 — AUTHOR REVIEW PENDING
L4 — NOT READY / NOT AUTHORIZED
LLM CODE-READINESS — NOT SATISFIED
BOOK PHASE 10 — BLOCKED / NOT STARTED
```

### Independent focal PASS and author approval — 2026-10-06

The author explicitly accepted the successful independent focal review of
L3-R1 and authorized recording and publishing only the existing eight-file L3
candidate. The accepted review chain is preserved in full:

```text
L3 initial implementation
→ independent technical/architecture review FAIL
→ L3-R1
→ independent focal technical review PASS
→ L3-R2 NOT REQUIRED
→ AUTHOR APPROVED
```

The independent focal review conclusions, supplied and accepted by the author,
are recorded exactly:

```text
L3-R1 FOCAL TECHNICAL REVIEW PASS
L3 TECHNICAL / ARCHITECTURE REVIEW PASS
L4 READY FOR SEPARATE AUTHOR AUTHORIZATION
L3-R2 NOT REQUIRED
```

This subsequent acceptance does not rewrite the original independent FAIL,
the three R1 blockers or their corrective/regression evidence above. All L3
runtime evidence remains static/fake/local; no real provider qualification is
implied. Publication preserves the reviewed production/test code. The only
publication edit is this lifecycle/approval record within §21.

Before publication, origin was fetched and HEAD/main/origin/main matched
`987ad973d6d4b527fb7c982da962270fa0d9904f`,
`Implement LLM V1 L2 shared assistance`. The starting index was empty and the
working tree contained exactly the eight accepted paths listed above. The
authorized publication is one commit, `Implement LLM V1 L3 RAG and evidence context`,
containing only those eight paths, followed by a non-force push to main only if
the immediately preceding fetch still reports that exact published L2 baseline.

This author decision accepts L3 and L3-R1 only. It grants no L4 implementation,
provider qualification, Ollama/runtime execution, packaging, LLM code-readiness
or Book Phase 10 authorization. L4 readiness permits a separate author decision;
the retained §22 prompt is not permission to execute it.

```text
L3-R1 — PASS / COMPLETE / AUTHOR APPROVED
L3 — PASS / COMPLETE / AUTHOR APPROVED
L3-R2 — NOT REQUIRED

L4 — READY FOR SEPARATE AUTHOR AUTHORIZATION / NOT AUTHORIZED

LLM CODE-READINESS — NOT SATISFIED
BOOK PHASE 10 — BLOCKED / NOT STARTED
```

## 22. Saved next implementation prompt — L4 (NOT READY / NOT AUTHORIZED)

**Historical draft notice (2026-10-06):** the heading and prerequisite wording
below describe the earlier review state and remain as history. The accepted
independent L3-R1 review, author approval and publication at
`fcf8a71def80d7773fe600f5939f1c7dc7a0943e`, followed by the author's explicit
L4-only implementation instruction, superseded that restriction. Section 23
records the revalidated execution; section 24 is the current next-phase prompt.

Retained continuation draft from the initial post-L3 APIs and disabled Workbench
facade/widget. **Not ready:** independent focal review of L3-R1 and author
acceptance must precede revalidation of this prompt and any separate L4
authorization. The initial readiness claim is historical and is superseded by
the current §21 R1 status. This pass neither executes nor authorizes the prompt.

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Execute only L4 — Explicit Workbench provider execution — from
doc/pyxcybsim_llm_v1_roadmap.md, using this complete section 22 prompt, only after
explicit author acceptance of L3 and separate author authorization of L4.
L3 technical PASS/AUTHOR REVIEW PENDING and L4 READY are not authorization.
Do not execute L5, L6, L7 or Book Phase 10.

Read AGENTS.md, .github/copilot-instructions.md,
doc/guia_operativa_agentes_pyxcybsim.md, doc/documentation_lifecycle.md,
doc/pyxcybsim_licensing_and_distribution.md, roadmap §§5–11 and §§15–22,
.github/prompts/action-execute-roadmap-phases.prompt.md,
.github/prompts/module-extend-python.prompt.md and
.github/prompts/module-create-python.prompt.md.

Classify as implementation in the Workbench adapter/UI layer consuming shared
LLM assistance. Fetch origin and verify the current author-approved published
L3 baseline, branch and clean or explicitly explained working tree. L3 started
at 987ad973d6d4b527fb7c982da962270fa0d9904f; this is historical provenance, not a
future L3 publication SHA. Read the published roadmap and author review record.
Stop on missing approval, unexpected divergence, missing sources or unexplained
local changes. Never reset, clean, stash, discard, merge or rebase to manufacture
a baseline. Leave all changes unstaged. No commit/push is authorized here.

Editable set, only where necessary for L4:
- gui/pyxcybsim_workbench/services/llm_assist_service.py
- gui/pyxcybsim_workbench/viewmodels/llm_assist.py
- gui/pyxcybsim_workbench/widgets/llm_assist.py
- gui/pyxcybsim_workbench/widgets/llm_execution_worker.py (new, if needed)
- gui/pyxcybsim_workbench/main_window.py, settings.py,
  services/workbench_config_service.py, widgets/tool_registry.py only for narrow
  LLM registration/configuration/UI lifecycle wiring; no second state store
- tests/gui/test_workbench_llm_execution.py (new)
- tests/gui/test_workbench_llm_prompt_assembly.py
- tests/gui/test_workbench_import_smoke.py only for directly affected behavior
- doc/pyxcybsim_llm_v1_roadmap.md for L4 evidence/status and complete next L5 prompt
Do not silently expand scope. Shared core fixes or incompatible accepted
contracts require a bounded reported decision before changing them.

Read-only context:
- core/llm/{contracts,assistance,rag,context,client,config,profiles,state,cache}.py
- core/llm/prompts.py, prompt_manifest.py, generate_prompt_projection.py,
  prompt_projection.json, _prompt_projection_pin.py, __init__.py, providers/*.py
- all L0–L3 tests, including tests/test_llm_rag.py and test_llm_context.py
- core/config/paths.py, core/runtime_detection.py, existing installed resources,
  pyproject.toml, om_env.yml and current distribution/state boundaries
- Workbench modes.py, services/source_status.py, widgets/source_editor.py,
  widgets/notebook_execution_worker.py, existing project/configuration and tool
  registry wiring; existing source-status/detach/import tests
- .github authoring prompts where their contexts are relevant; no rewrites or
  hand edits of the installed projection

Consume the actual shared APIs, not the old disabled DTO as transport consent:
AssistanceService.request -> prepare -> PreparedQuestion.preview -> authorize
-> execute -> AssistanceOutcome; cancel(CancellationToken). The request accepts
rag_requested=False by default. prepare accepts family/context and, only for an
explicit RAG request, evidence=RetrievalResult and model_budget=ModelBudget.
PreparedQuestion retains exact composition, supplied context, retrieval/budget
and bounded evidence. execute re-prepares and rejects stale snapshots before
L1 cache access. Returned L0 results contain safe status, provenance, usage,
typed citations and independent validation; unknown cost/usage stays unknown.

RAG remains optional, separate and explicit:
SourceSelection -> collect -> prepare_index(request, corpus, recipe,
persist_index_metadata=False) -> separate BUILD_INDEX authorization ->
execute_evidence -> COMPLETED index -> prepare_query -> separate QUERY_EMBEDDING
authorization -> execute_evidence -> COMPLETED query -> retrieve -> final
generation prepare/authorization. Check every EmbeddingOutcome status/diagnostic
and nullable result before continuing. There are no hidden embedding calls in
previews. ModelBudget must name the generation model/window and all distinct
fallback model budgets. Display the conservative estimate, output allowance,
full omitted ranges and actual supplied evidence. Do not call it exact tokens.
Do not use the obsolete build_rag_index_from_paths implicit API.

Implementation tasks:
1. Preserve offline draft planning and add a direct-question entry point with
   explicit profile/persona/custom instruction and optional artifact/context.
   Reuse shared prompt compatibility and complete shipped bodies. No model-name
   inference, alternate prompts, GUI-only source authority or ambient collection.
2. Adapt Workbench source ownership to L0 Standard/Advanced rules. Generated
   Python/notebooks remain derived and redirect proposals to declarations.
   Preserve L2 CREATE new-destination and missing-required-source behavior. A
   path/editor selection is not permission to import, execute or mutate source.
3. Provide explicit Prepare/Preview and Send actions. Show exact serialized
   payload, selected destinations and runtime trust, source/context identities,
   persona/prompt hashes, cache/retention plan and policy diagnostics. Record
   actual user consent only after reviewing that snapshot; remote routes require
   distinct current egress confirmation. Any input, policy, project, source,
   evidence, route/model or retention change invalidates the pending preview.
4. Resolve user/project state through L1 StateLocations/StateStore. Expose effective
   scope/precedence, privacy and persona/profile/reference-only export/import;
   explicit scoped deletion must show/confirm L0 DeletionScope. No project means
   no project RAG/index writes. Preserve customization on upgrade and do not infer
   state ownership from CWD or put secrets/settings under the installation tree.
5. Use installed core.runtime_detection.check_llm for bounded local configuration
   checks when appropriate. SDK/credential presence is not runtime qualification.
   No automatic probe, model discovery, downloads or provider call on startup,
   import, opening the widget, preview, selection, tab switch or mode change.
   A real probe is a separate explicit synthetic authorized action, not required
   for fake-first tests. Normal operation must not invoke tools/agent or Conda.
6. Run execute/execute_evidence off the GUI thread using a narrow worker adapter
   and fresh client lifecycle already owned by the shared service. Cancel delegates
   to CancellationToken. Window/widget closure, request replacement and late
   signals must not update deleted widgets or a different request. Do not block
   the GUI on a provider that ignores cancellation; expose safe terminal status.
7. Display reviewable text, candidate/findings/citations where available, actual
   route versus cache origin, safe diagnostics, attempts/timing and known/unknown
   usage/cost. Escape/restrict rendering; no active HTML/JS, automatic URL fetch,
   source writeback, apply button, shell, kernel, tool or simulation action.
   Retrieval and model confidence never grant scientific validation.
8. If RAG controls are exposed, use explicit selected file/project/collection
   inputs and the staged L3 services exactly. Unsupported/oversized/stale evidence
   diagnoses; any no-RAG fallback is a fresh explicit request/preview/consent.
   Keep read-only unavailable storage visible and scoped deletion source-preserving.
   Direct questions must never pay extraction/embedding/index/retrieval cost.

Preserve all accepted L0–L3 contracts: independent generation/embedding routes;
LOCAL/HYBRID/CLOUD and effective runtime identity; retry/deadline/cancellation;
cache v4 pending/completed publication; exact preview/payload identity; current
authorization before every cache hit; deterministic persona/prompt composition;
.github authoring and reproducible installed projection; Standard declarative
authority, Advanced review-first and scientific validation separation. Do not
introduce providers, prompt/state/authorization systems or scientific-layer changes.

Dependency gate: stdlib and already approved PySide6/L1 infrastructure first.
Before any genuinely new component, STOP and report exact identity/version/range,
purpose, A–E category, production/dev/optional/external disposition, licence,
native/transitive closure, size and om_env consequences, D1/D2 implication and
why current dependencies are insufficient. Request bounded author authorization.
Do not edit dependency/environment/packaging/installer/notices/licence-audit
sources implicitly. Preserve existing LEGAL REVIEW REQUIRED items. C/D remain
external; E weights are absent. om_env.yml is the developer validation authority.

Required tests: fake providers/mock workers/synthetic roots/offscreen Qt only.
Prove no provider/credential/network/source mutation on import/startup/open/prepare/
selection/mode switches; explicit local/remote consent; exact preview vs executed
bytes; stale source/evidence/config/project/persona consent; direct non-RAG path;
separate document/query embedding authorization when exposed; complete mandatory
prompts and visible budgets/omissions; missing SDK/runtime/config diagnostics;
cache hits still authorized; no-project/read-only state; safe export/scoped delete;
responsive cancellation, timeouts, late signals and widget/window destruction;
Standard/Advanced/generated-source policy; unknown usage remains unknown;
escaped result/citation rendering and zero automatic apply/kernel/tool actions.
Do not call real OpenAI/Gemini/Groq/Ollama or install/download runtimes/weights.
Label automated offscreen evidence separately from any manual interaction evidence.

Validate from repository root in om_env, first import origin:
conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"
Use canonical editable-install correction only if needed, never import hacks.
Create the named new GUI execution test file before its focal command:
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_execution.py tests/gui/test_workbench_llm_prompt_assembly.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_detach_mode_policy.py tests/gui/test_workbench_import_smoke.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_rag.py tests/test_llm_context.py tests/test_llm_assistance.py tests/test_llm_cache.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_contracts.py tests/test_llm_client.py tests/test_llm_providers.py tests/test_llm_profiles.py tests/test_llm_prompts.py tests/test_llm_legacy.py tests/test_runtime_detection.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
git diff --check
git diff --cached --exit-code
Classify failures before fixes: environment/import origin, Windows permissions,
stale test/API mismatch, missing source/runtime, production regression or science.
Use managed escalation for known sandbox symptoms with the unchanged command.
Never convert those failures into scientific or unrelated GUI changes.

Acceptance: a direct Workbench question reaches the shared authorized backend;
offline planning still works; UI is responsive; stale/absent consent and late
cancelled results fail closed; both modes respect source ownership; remote
payloads are visible before consent; all state/resources use installed services.
No source writes, automatic code/cell insertion, execution, simulation or L5–L7.

Close out exact files/APIs inspected/changed, commands/exits/logs, fake versus real
and offscreen versus manual evidence, skips/risks, A–E impact, state/installed
boundaries and final Git status. Save the complete next L5 prompt derived from
actual post-L4 code in this roadmap. Only after required validation report:
L4 — PASS / IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING
L5 — READY FOR SEPARATE AUTHOR AUTHORIZATION / NOT AUTHORIZED
LLM CODE-READINESS — NOT SATISFIED
BOOK PHASE 10 — BLOCKED / NOT STARTED
Do not declare author approval. Leave all changes unstaged. Do not commit/push,
execute L5 or start Book Phase 10. STOP.
```

## 23. L4 — explicit Workbench provider execution (2026-10-06)

**Historical initial closeout:** the independent review subsequently failed on
selected-source freshness reaching shared execution checkpoints. Section 25
preserves that FAIL and records the bounded R1 correction. The initial PASS
and next-phase readiness claim below are historical, not current authorization.

**L4 — PASS / IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING.**
This is implementation evidence, not independent review or author approval.
The author authorized L4 only, with `stop_after_each_phase` and
`MAX_PHASES_PER_RUN = 1`; no later phase was executed. Accepted L0–L3 contracts
and all earlier FAIL/R1 records remain authoritative and preserved.

### Authority and bounded implementation

Before editing, `git fetch origin` exited 0. `git rev-parse HEAD main origin/main`
returned `fcf8a71def80d7773fe600f5939f1c7dc7a0943e` for all three refs;
`git ls-remote origin refs/heads/main` independently returned the same GitHub
live SHA from `mpradovelasco/PyxCybSim`. `git status --short` was empty and
`git diff --cached --exit-code` exited 0. No reset, cleanup, stash, merge or
rebase was used. The initial §22 draft was revalidated against this published
post-L3 code, not used as authority to reopen L0–L3.

Classification: **implementation**, Workbench service/viewmodel/widget adapter
layer. Source of truth remains `core/llm` shared services, immutable contracts,
packaged prompt resources and shared state. No generated artifact was edited.
The smallest coherent editable set is the eight paths below:

| Changed file | Delivered behavior |
|---|---|
| `gui/pyxcybsim_workbench/services/llm_assist_service.py` | Preserved deterministic offline planning; added `WorkbenchAssistance`, frozen `WorkbenchPreparation`, shared-service construction, explicit source adaptation, staged RAG, freshness checks, preview/result plain-text formatting |
| `gui/pyxcybsim_workbench/viewmodels/llm_assist.py` | Frozen `LlmQuestionInput` for direct questions and explicit context/evidence settings; old planning DTO is not execution consent |
| `gui/pyxcybsim_workbench/widgets/llm_assist.py` | Offline and direct-question tabs; separate Prepare/Preview, Send and Cancel; current remote-egress confirmation; source/mode/profile/persona/custom context controls; three-stage RAG; shared state export/import and exact scoped deletion |
| `gui/pyxcybsim_workbench/widgets/llm_execution_worker.py` (new) | One-shot daemon thread, shared cancellation token and result queue; no Qt/widget references, retry policy or blocking join |
| `gui/pyxcybsim_workbench/main_window.py` | Lazy `LLM Assist` action/dialog; explicit project scope and mode wiring; cancellation on dialog rejection/close and main-window close |
| `tests/gui/test_workbench_llm_execution.py` (new) | Deterministic fake-provider and offscreen GUI execution, authority, consent, RAG, state, rendering and lifecycle regression coverage |
| `tests/gui/test_workbench_import_smoke.py` | Added the import-safe worker module to existing smoke inventory |
| `doc/pyxcybsim_llm_v1_roadmap.md` | Current status/evidence, historical §22 supersession notice, mandatory future L7 help/distribution gates, complete next L5 prompt |

The accepted path is `AssistanceService.request -> prepare ->
PreparedQuestion.preview -> authorize -> execute -> AssistanceOutcome`.
`WorkbenchPreparation` pairs UI inputs with that shared object; it is neither
an authorization token nor a second execution contract. The exact serialized
payload, routes/trust/locality, requested profile/persona, effective selection
scopes, prompt/persona/configuration/context identities, privacy/cache policy,
budgets, bounded evidence, omissions and diagnostics are reviewable before Send.
The shared authorization is created only by Send, including for a cache hit.
The adapter re-prepares from current explicit disk inputs before execution and
checks again before returning a result; shared freshness/authorization checks
remain the provider boundary. Input edits cancel/discard the current job and
invalidate preview and remote confirmation. Shared policy rejects stale
configuration/state/prompt/source/evidence identities. No UI permission
supersedes that policy.

Optional RAG uses only explicit files and an explicit project: `collect ->
prepare_index -> authorize BUILD_INDEX -> execute_evidence -> prepare_query ->
authorize QUERY_EMBEDDING -> execute_evidence -> retrieve -> prepare ->
authorize SEND -> execute`. Each arrow requiring provider activity is a separate
reviewed Send; status and nullable outputs are checked before advancement.
Failure stops the chain. A no-RAG retry requires new inputs, preview and consent.
Document/query recipes and model context windows, including configured generation
fallback models, are explicit. No automatic directory harvesting is introduced.
Direct questions perform zero extraction, embedding, indexing or retrieval.

The worker runs preparation/extraction and provider/embedding execution off the
GUI thread. Cancel uses `CancellationToken` / `AssistanceService.cancel`.
The owning widget polls only its current queue; replacement, cancellation,
widget destruction and window/dialog close detach the job. An uncooperative
transport may finish in its daemon thread but cannot update the discarded UI
request. There is no synchronous transport wait or Qt retry implementation.
Results/citations use plain-text widgets only, with status, attempted/actual or
cache provenance, timing and unknown usage/cost left unknown. No active links,
HTML, Apply, code insertion, kernel, tool, shell or simulation action is exposed.

### Preserved contracts, state and distribution boundary

- `.modelspec` / `.experimentspec` remain Standard authorities. Generated Python
  and notebooks remain derived, and Advanced remains review-first. Existing
  offline CREATE new-destination and missing-source behavior is preserved and
  replayed; direct-question input does not introduce a create/apply workflow.
- All scientific units, timing, solver, ZOH/jump, observables, datasets/exports,
  metrics and external-runtime boundaries remain unchanged. LLM output and
  retrieval scores grant no deterministic/scientific validation.
- `StateLocations.resolve` receives only the explicitly supplied project;
  missing scope stays missing, independently of CWD. `StateStore` owns state,
  shared validation, reference-only export/import and hash-confirmed scoped
  deletion. There is no Workbench-local LLM JSON authority or fallback store.
  Export displays the shared schema; import and deletion require separate
  explicit confirmation. Unavailable/read-only storage reports failure.
- Default shared configuration leaves response caching/history persistence off;
  this adapter does not persist index metadata. Explicitly configured shared
  cache behavior remains subject to current authorization and retention policy.
  User/project state stays outside the installation. No credential value is
  added to profiles/export or diagnostics; runtime/model availability is not
  probed on import, startup, open, selection or preview.
- A–E impact: consumes existing A/product code/resources and accepted PySide6/
  stdlib only; no new dependency, B optional adapter component, C external
  runtime, D hosted service or E model weights is added, installed or qualified.
  No dependency selection, environment, notices, packaging, installer or help
  file changed. Production optional providers retain the accepted L1 behavior.
- The existing help content inspected did not require a factual correction for
  this narrow UI addition. Complete final-product help remains L7 work. Section
  10's L7 contract and section 11's release ledger now explicitly block technical
  code-readiness until **PACKAGED PYXCYBSIM HELP UPDATED AND ACCEPTED** and
  **D1 PORTABLE + D2 INSTALLER UPDATED AND ACCEPTED**, including rebuilt D2
  artifact, exact D1-copy equivalence and state lifecycle evidence. Neither gate
  is fulfilled by this campaign; generic `.iss` source need not change merely
  to rebuild the artifact.

### Read-only sources inspected

Inspection covered `AGENTS.md`, `.github/copilot-instructions.md`,
`doc/guia_operativa_agentes_pyxcybsim.md`, `doc/documentation_lifecycle.md`,
the current roadmap and relevant `action-execute-roadmap-phases`,
`module-create-python` and `module-extend-python` prompts. Relevant implementation
boundaries were read from these saved files (large files inspected by relevant
sections, not represented as whole-file audits):

| Boundary | Inspected paths |
|---|---|
| Shared L0–L3 | `core/llm/{contracts,assistance,rag,context,client,config,profiles,state,cache,prompts}.py`; `core/llm/providers/*.py`; `core/llm/{prompt_manifest,generate_prompt_projection,_prompt_projection_pin}.py`, `prompt_projection.json`; package exports and `runtime_detection.py` |
| Workbench | Changed existing files above; `modes.py`, `settings.py`, `services/{source_status,workbench_config_service,workbench_info_service}.py`, `widgets/{source_editor,notebook_execution_worker,tool_registry}.py` under `gui/pyxcybsim_workbench/` |
| Tests | Existing LLM prompt assembly, source status, detach/mode policy, import smoke and shared L0–L3 tests used below; relevant `tests/gui/test_workbench_info_service.py` help boundary |
| Future L7 authority | `gui/pyxcybsim_workbench/resources/help/` and `index.json`; `pyproject.toml`; `packaging/build_portable.py`, `packaging/pyxcybsim_workbench.iss`; relevant distribution-policy sections |
| Future L5 API check | `core/models_py/specs/{parser,validator}.py`, `core/scenarios/experiment_specs/{parser,validator,model_binding}.py`, `gui/pyxcybsim_workbench/services/modelspec_service.py`; actual parser/validator/model-binding test inventory |

### Saved validation evidence

Evidence class: **deterministic fake-first, local, offscreen Qt**. Commands ran
from this repository in `om_env`. Logs below are operational files under
`notes/agent-runs/2026-10-06/` (ignored, not staged); the durable result is this
record. Exit codes are child/wrapper `EXIT_CODE`, not merely a parent shell code.
No legacy test path substitution was required.

Initial import-origin command, exit 0 (terminal evidence, no separate log):

```powershell
conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"
conda run --no-capture-output -n om_env python tools/agent/env_check.py
```

Both exited 0: `core` resolved to this checkout, Python 3.12.13 in `om_env`, zero
required environment failures. No editable-install correction or import hack.

Final required suites and Ruff commands:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_execution.py tests/gui/test_workbench_llm_prompt_assembly.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_detach_mode_policy.py tests/gui/test_workbench_import_smoke.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_rag.py tests/test_llm_context.py tests/test_llm_assistance.py tests/test_llm_cache.py tests/test_llm_client.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_contracts.py tests/test_llm_client.py tests/test_llm_providers.py tests/test_llm_profiles.py tests/test_llm_prompts.py tests/test_llm_legacy.py tests/test_runtime_detection.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label l4_ruff_final --hard-timeout 120 -- python -m ruff check gui/pyxcybsim_workbench/services/llm_assist_service.py gui/pyxcybsim_workbench/viewmodels/llm_assist.py gui/pyxcybsim_workbench/widgets/llm_assist.py gui/pyxcybsim_workbench/widgets/llm_execution_worker.py gui/pyxcybsim_workbench/main_window.py tests/gui/test_workbench_llm_execution.py tests/gui/test_workbench_import_smoke.py
```

| Final validation | Exit / result | Log filename |
|---|---|---|
| L4 focal, after final Python edits | 0 / 145 passed | `pytest_sandbox_tests_gui_test_workbench_llm_execution.py_tests_gui_test_workbench_llm_prompt_assembly.py_tests_103030.log` |
| L3 integration | 0 / 254 passed | `pytest_sandbox_tests_test_llm_rag.py_tests_test_llm_context.py_tests_test_llm_assistance.py_tests_test_llm_cac_102724.log` |
| L0–L2 foundation | 0 / 323 passed | `pytest_sandbox_tests_test_llm_contracts.py_tests_test_llm_client.py_tests_test_llm_providers.py_tests_test_llm_102836.log` |
| Ruff, seven changed Python files | 0 / all checks passed | `l4_ruff_final_102952.log` |

Failure classification and additional evidence:

- Initial new-file focal run used the same wrapper with only
  `tests/gui/test_workbench_llm_execution.py`: exit 1, 33 passed / 1 failed,
  `pytest_sandbox_tests_gui_test_workbench_llm_execution.py_102338.log`.
  **Test fixture/state isolation:** an existing restored QSettings mode was
  already Advanced, so a test attempting to switch to Advanced made no change.
  The synthetic test now uses an isolated CWD and explicitly starts in Standard;
  production mode behavior was not altered to accommodate the fixture.
- Initial Ruff found nine mechanical import/unused-name/style issues (exit 1,
  `l4_ruff_102403.log`); scoped Ruff fixes exited 0
  (`l4_ruff_fix_102504.log`). Final check above passed.
- Earlier full focal replay also passed 145, exit 0,
  `pytest_sandbox_tests_gui_test_workbench_llm_execution.py_tests_gui_test_workbench_llm_prompt_assembly.py_tests_102611.log`.
- **Unrelated GUI lifecycle diagnostic, deferred:** focal logs include
  non-failing `libshiboken ... already deleted` callbacks from unchanged
  `widgets/source_editor.py` (`_mark_source_dirty` / notebook cell commit during
  teardown), not the new worker/widget. Reproduction with only the existing
  import-smoke suite, without an LLM execution flow:
  `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py --timeout 1800`
  exited 0 / 32 passed, log
  `pytest_sandbox_tests_gui_test_workbench_import_smoke.py_102858.log`, with the
  same source-editor teardown diagnostics. This establishes an independent
  reproduction, not a claim of a clean Qt log or a separate baseline audit.
  No unrelated editor repair is included in L4.

Notes lifecycle was checked through the canonical monitored route:
`conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label l4_notes_lifecycle --hard-timeout 120 -- python tools/agent/check_notes_lifecycle.py`
exited 0, log `l4_notes_lifecycle_103426.log`. After the roadmap closeout,
the exact direct command
`conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py`
also exited 0: `PASS: notes lifecycle policy satisfied` (terminal evidence).
`git diff --check` and `git diff --cached --exit-code` exited 0;
`git status --short` showed only the eight listed unstaged paths. These Git
checks and `git rev-parse HEAD main origin/main` have terminal evidence, not
separate log files.

### Limits and handoff

No real-provider qualification, manual GUI acceptance, full sandbox campaign,
wheel build, clean-host installed-product acceptance, D1/D2 artifact acceptance,
model/runtime download or external-service request was performed or claimed.
Selected-source size limits fail explicitly; raw notebook context remains a
bounded explicit document, not live kernel state. RAG requires declared model
windows/recipes and explicit project scope. A transport ignoring cancellation
can continue internally, but cannot deliver a stale UI result. Product help,
release dependencies, provider qualification and installed lifecycle acceptance
remain later gates. Existing unrelated source-editor teardown diagnostics are
reported above for a separately scoped repair.

Final Git intent/state: exactly the eight listed paths are unstaged (six tracked
modifications and two new files); staging remains empty. HEAD/main/origin/main
remain the published L3 baseline. No commit or push; no author approval inferred.

```text
L4 — PASS / IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING
L5 — READY FOR SEPARATE AUTHOR AUTHORIZATION / NOT AUTHORIZED
L0 — PASS / COMPLETE / AUTHOR APPROVED
L1 — PASS / COMPLETE / AUTHOR APPROVED
L2 — PASS / COMPLETE / AUTHOR APPROVED
L3 — PASS / COMPLETE / AUTHOR APPROVED
LLM CODE-READINESS — NOT SATISFIED
BOOK PHASE 10 — BLOCKED / NOT STARTED
```

## 24. Complete next L5 prompt — READY FOR SEPARATE AUTHOR AUTHORIZATION / NOT AUTHORIZED

**Historical saved prompt:** L5 was subsequently authorized by the attached
“PyxCybSim LLM V1 — L5 only” task on 2026-10-06, with an explicit integrated
Assistant UX extension. That instruction controls the executed scope; §27
records its implementation. The original prompt and prior readiness history
below are preserved, not current authorization/status.

This is a saved continuation, not an execution request. It is derived from the
actual L4 adapter and the existing declarative validation APIs inspected above.
The initial readiness claim was suspended by the independent L4 review FAIL
and §25. The accepted independent focal PASS and author approval in §26 now
close P1 and restore readiness, without authorizing L5. Verified publication
of the approved L4 candidate must precede separate L5 authorization. Do not
use the L3 SHA as an invented L4 publication baseline.

```text
# PyxCybSim LLM V1 — L5 only, after separate author authorization
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Execute only L5 — declarative and Advanced reviewable workflows — after the
author explicitly approves L4, publishes it and separately authorizes L5.
This saved prompt alone is NOT authorization. Do not execute L6, L7 or Book
Phase 10. LLM code-readiness remains unsatisfied throughout this phase.

Before editing: obtain the author-identified published L4 SHA; git fetch origin;
verify HEAD, main, origin/main and GitHub live refs all equal that SHA. Inspect
git status --short and require clean working tree and empty staging. STOP on
unexpected divergence or unexplained work. Do not reset/clean/stash/rebase/merge
to manufacture the gate. Do not assume fcf8a71 is the L4 publication: it is L3.

Read saved AGENTS.md, .github/copilot-instructions.md,
doc/guia_operativa_agentes_pyxcybsim.md, doc/documentation_lifecycle.md,
doc/pyxcybsim_licensing_and_distribution.md,
doc/pyxcybsim_llm_v1_roadmap.md (especially accepted L0–L4, §10 L5/L7 and §11),
.github/prompts/action-execute-roadmap-phases.prompt.md,
.github/prompts/module-create-python.prompt.md and
.github/prompts/module-extend-python.prompt.md. Read the workflow-specific
flow-* prompt selected from the actual source family before editing. Classify
the task as implementation in shared LLM workflow orchestration plus narrow
Workbench presentation. Identify source authority, derived artifacts, minimal
files and focused validation. Do not reopen accepted L0–L4 architecture.

Read actual post-L4 core/llm/{contracts,assistance,rag,context,client,config,
profiles,state,cache,prompts}.py, provider interfaces and prompt manifest/
projection/pin. Read GUI services/llm_assist_service.py, viewmodels/llm_assist.py,
widgets/llm_assist.py, widgets/llm_execution_worker.py and the narrow main-window
wiring. Workbench L4 now has LlmQuestionInput, WorkbenchPreparation.shared,
WorkbenchAssistance.prepare/ensure_current/execute/preview_text,
format_assistance_outcome and create_assistance_service.
L4-R1 adds AssistanceService.execute(..., consistency_check=None) and
WorkbenchAssistance.ensure_source_current(prepared). Preserve the caller source
snapshot callback composed with RAG freshness at L1 semantic checkpoints; do
not replace it with a GUI-only pre/post check. The widget retains explicit
Prepare/Preview, Send, Cancel and lifecycle queue invalidation. Reuse this path;
do not use old offline LlmDraftResult/LlmPromptBundle as consent. Preserve direct
questions, offline CREATE planning, no-project ownership and explicit RAG.

Scope: add core/llm/workflows.py for bounded reviewable workflow orchestration,
with the narrow AssistanceService/prompt-selector integration genuinely required.
Extend existing Workbench service/viewmodel/widget only for workflow selection,
candidate/diff/findings and validation-evidence presentation. Main-window or
worker changes only if lifecycle/registration actually requires them. Create
tests/test_llm_workflows.py and tests/gui/test_workbench_llm_workflows.py. Modify
existing directly affected LLM/GUI tests and this roadmap. Prompt manifests are
source authority: if an authorized prompt changes, regenerate the projection
with the canonical generator and its matching pin; never hand-patch generated
projection bytes. Do not edit scientific parsers, validators, bindings, solver,
simulation, metrics or export implementations to make invalid drafts pass.
STOP before expanding accepted core behavior for a defect; classify and report
unless an unavoidable minimal integration change is explicitly justified.

Deliver the phase's accepted artifact matrix: Standard .modelspec and
.experimentspec creation/refinement/explanation/technical and scientific review;
Advanced user-owned Python and notebook equivalents. Every result is a candidate
or finding for review, never automatic source application. CREATE uses an
explicit new destination/family and does not require the destination to exist;
review/refine require an explicit existing source. A generated Python/notebook
is a derived artifact in both modes; preserve declarative source authority,
source-handle diagnostics and no silent generated-source rewrite permission.
Do not infer provider, runtime or model from artifact paths.

Represent workflow intent, candidate identity/hash, selected source identity,
findings, assumptions and validation evidence explicitly. Separate technical
issues from scientific hypotheses and unsupported claims. Keep provider text,
code, diff, citations and candidate notebook content untrusted plain/restricted
display. No Apply, file write, code insertion, import of candidate code, eval,
exec, shell/tool, kernel or simulation action from an LLM result. Preserve cell
structure/metadata in reviewable notebook candidates; never fabricate execution
outputs. Reviewable diffs must identify the original source and candidate hashes.

Use the shared request -> prepare -> immutable preview -> authorize -> execute
path, including all mandatory prompts and bounded context. Any changed intent,
source/destination, mode, question, profile/persona/custom instructions, project,
privacy/config, prompts, evidence, retrieval identity or budget invalidates
consent. Remote egress is a current explicit confirmation; cache never bypasses
authorization. Optional RAG keeps separate BUILD_INDEX, QUERY_EMBEDDING and SEND
previews/authorizations, checks status/non-null outputs and stops on failure.
A no-RAG retry is new preparation and consent. No ambient harvesting.

Reuse deterministic validation APIs instead of creating an LLM validator:
- core/models_py/specs/parser.py: parse_model_spec(text), parse_model_spec_file.
  validator.py: dispatch to validate_linear_model_spec or
  validate_nonlinear_model_spec according to the parsed family. At L4 inspection
  validate_model_spec is linear-only; do not mistake its generic name for a
  nonlinear dispatcher. Recheck current API. GUI analyze_model_spec_text(...,
  lower=False) demonstrates dispatch, but core workflows must not import GUI.
- core/scenarios/experiment_specs/parser.py: parse_experiment_spec(text,
  source_name=...), and validator.py: validate_experiment_spec(spec), for static
  evidence. validate_experiment_spec_model_bound may resolve/import a model;
  keep model binding/runtime-dependent validation separately explicit and
  distinguish unavailable/skipped evidence from static success. Never import
  provider-generated code for validation.
- Python: static syntax/structure checks such as ast.parse only by default.
  Notebook: use the accepted notebook schema tooling with preserved cells and
  metadata, static code-cell checks; no live kernel or execution.
Bind every validation result to candidate content hash, validation kind, tool/API,
status and safe diagnostics. Edits invalidate prior evidence. Static PASS is not
scientific validity, runtime evidence or author acceptance. External-model,
Modelica/FMU/R/PKNCA checks require separate explicit runtime authorization; no
such real runtime is required for this phase's fake/static campaign.

Keep all provider/evidence work off the GUI thread. Reuse the L4 cancellation
token/queue lifecycle; cancellation, request replacement, widget destruction and
window close discard late results without a synchronous transport wait. No Qt
retry policy, second provider/prompt/cache/state/RAG/authorization implementation.
Use StateLocations/StateStore and installed prompt resources; no CWD ownership,
secret values in exported settings, or project index writes without scope.

No new dependency is expected. Before any new package/runtime/adapter, STOP and
report exact package/version, purpose, A–E category, disposition, licence,
transitive/native closure, size, om_env and D1/D2 impact, and why the existing
stack is insufficient. Request separate bounded author authorization. Do not
change pyproject dependency selections, om_env.yml, packaging/installer, notices,
licence policy or complete product help by implication. Preserve the mandatory
future L7 packaged-help and rebuilt D1/D2 gates saved in §§10–11.

Tests: deterministic fakes, synthetic sources, offscreen Qt, no paid provider.
Cover every supported workflow/family/mode; new destination vs missing source;
generated-source protection; mandatory prompt/intent selection; exact preview
payload; consent invalidation; remote confirmation; cache and RAG authority;
valid and invalid static candidates; nonlinear/hybrid dispatcher semantics;
candidate-hash-bound validation and stale-evidence rejection; scientific
assumptions separate from deterministic results; malformed model output; safe
code/diff/notebook rendering; no source writes/imports/kernel/shell/simulation;
cancel/timeout/replacement/destruction; direct-question/offline L4 regression.

From repository root first verify import origin:
conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"
Only correct a genuinely wrong origin with tools/agent/install_editable.py under
om_env; no sys.path/reload hacks. Create the two phase tests before running:
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_workflows.py tests/gui/test_workbench_llm_workflows.py tests/gui/test_workbench_llm_execution.py tests/gui/test_workbench_llm_prompt_assembly.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_detach_mode_policy.py tests/gui/test_workbench_import_smoke.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_contracts.py tests/test_llm_assistance.py tests/test_llm_prompts.py tests/test_llm_rag.py tests/test_llm_context.py tests/test_llm_cache.py tests/test_llm_client.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_model_spec_parser_linear.py tests/test_model_spec_parser_errors.py tests/test_model_spec_parser_nonlinear.py tests/test_model_spec_parser_nonlinear_errors.py tests/test_model_spec_parser_hybrid.py tests/test_model_spec_validator_units.py tests/test_model_spec_validator_nonlinear_units.py tests/test_model_spec_validator_hybrid_units.py tests/test_experiment_spec_parser.py tests/test_experiment_spec_validator.py tests/test_experiment_spec_model_binding.py --timeout 1800
Resolve a renamed legacy path from the actual saved test inventory and document
the substitution; do not invent tests just to match an obsolete path. Run Ruff
on exact changed Python files through tools/agent/run_monitored.py. Then:
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
git diff --check
git diff --cached --exit-code
git status --short
Record exact commands/exits/logs. Classify failures before fixes: environment/
import origin, Windows permissions, stale test/API, unavailable dependency or
runtime, production regression, GUI lifecycle, scientific/modeling defect.
Existing L4 source-editor teardown diagnostics are separately recorded; do not
silently widen L5 into an unrelated editor repair or claim those logs are clean.

Acceptance requires bounded reviewable workflows for the phase artifact matrix,
shared exact current consent, preserved source/scientific authority, meaningful
static validation tied to candidates, and passing fake/offscreen regressions.
Update this roadmap with exact APIs/files, preserved contracts/assumptions,
commands/exits/logs, fake/static vs real/manual evidence, A–E/state/resource
impact, limits and final Git state. Preserve all historical review/FAIL/R1
records. Save a complete next L6 prompt derived from actual post-L5 APIs while
retaining L7's help/installer obligations. Do not execute that next prompt.

Only if all required validation passes, report:
L5 — PASS / IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING
L6 — READY FOR SEPARATE AUTHOR AUTHORIZATION / NOT AUTHORIZED
L0–L4 — PASS / COMPLETE / AUTHOR APPROVED (only if their author gate was met)
LLM CODE-READINESS — NOT SATISFIED
BOOK PHASE 10 — BLOCKED / NOT STARTED
Do not declare L5 author approval. Leave changes unstaged; no commit or push.
STOP after the L5 report. No L6/L7 implementation or Book Phase 10 work.
```

## 25. L4 independent FAIL and bounded L4-R1 correction (2026-10-06)

**Historical corrective closeout:** its review-pending and L5-not-ready states
below are preserved. Section 26 records the subsequent accepted independent
focal PASS and explicit author approval; the original FAIL/P1 is not removed.

### Review authority and preservation of history

The independent technical/architecture review supplied by the author concluded:

```text
L4 TECHNICAL / ARCHITECTURE REVIEW FAIL
L5 NOT READY
L4-R1 REQUIRED
P1 — selected-file freshness does not reach shared execution checkpoints
```

Section 23 retains the initial technical PASS claim and its evidence. It does
not override this subsequent FAIL. Exactly one blocker was identified: Workbench
checked an ordinary selected artifact before/after shared execution, but failed
to propagate that invariant to L1. A changed file could therefore leave old
payloads eligible for retries, cache acceptance or completed publication before
the Workbench post-check suppressed the result. L3's corpus callback protected
RAG evidence only, not an additional ordinary selected artifact.

The review accepted the other examined areas as technically coherent: shared
architecture (no second provider/prompt/cache/state/RAG system), worker/thread/
cancellation lifecycle, staged RAG authorization, source authority, restricted
rendering, state/privacy, offline planning and L5–L7 continuity. The packaged-help
and rebuilt D1/D2 installer gates remain mandatory. The existing source-editor
Qt destruction diagnostic remains pre-existing/non-blocking for this bounded
pass; the repeated focal log still contains it. No opportunistic editor fix.

The author separately authorized **L4-R1 only**, on the unpublished candidate,
with `stop_after_each_phase` / `MAX_PHASES_PER_RUN = 1`. Classification:
**debugging / bounded corrective implementation**, shared assistance plus its
Workbench adapter, not scientific code. Before edits, fetch and live GitHub
verification succeeded: HEAD, main, origin/main and `refs/heads/main` all remained
`fcf8a71def80d7773fe600f5939f1c7dc7a0943e`. The working inventory exactly matched
the eight §23 paths; staging was empty. That candidate was preserved without
reset, stash, cleanup, checkout replacement, merge or rebase.

### Minimal API correction

`AssistanceService.execute(prepared, authorization, *, cancellation=None,
consistency_check=None)` now accepts a generic optional read-only callback.
Without a caller callback or RAG, L1 receives `None`, preserving direct L2
semantics. Caller-only passes the caller check; RAG-only retains `ensure_fresh`;
the combined case checks caller first and then RAG corpus freshness. Either
exception reaches the existing terminal, sanitized
`execution_consistency_failed` contract. It is never a retryable Workbench or
provider exception and never exposes raw callback text.

`WorkbenchAssistance.ensure_source_current(prepared)` reuses `_source` and the
existing immutable target/context snapshot comparison. It does not add hashing,
prompt construction, providers, cache operations or Qt references. The generation
adapter supplies it only when an artifact was selected. Existing preflight and
successful-result postflight checks remain defense-in-depth. A shared failed or
cancelled generation outcome is returned directly so that a postflight exception
cannot mask its sanitized terminal status.

Only L1 invokes the callback during shared execution, at the already accepted
bounded semantic checkpoints. `LLMClient`, retry/fallback scheduling, deadlines,
cancellation and cache transactions are unchanged. No consistency work was put
inside provider, cancellation, backoff or SQLite-lock polling. The callback is
thread-safe in the existing read-only sense and bound to the reviewed immutable
snapshot, not widget state. This is checkpoint consistency, not filesystem
locking or continuous monitoring: **change -> exact restoration entirely between
checkpoints remains unobservable**.

R1 changed exactly these five files:

| File | R1 change |
|---|---|
| `core/llm/assistance.py` | Optional generic callback and caller/RAG composition passed into existing `LLMClient.ask` |
| `gui/pyxcybsim_workbench/services/llm_assist_service.py` | Reused source-snapshot check propagated during generation; preserve shared terminal failure |
| `tests/test_llm_assistance.py` | Eight shared composition cases plus cache-hit/publication rejection; four pre-existing import lint findings corrected in this touched test file |
| `tests/gui/test_workbench_llm_execution.py` | Nine controlled transition cases plus no-selected-file control; actual offscreen result rendering of terminal failures |
| `doc/pyxcybsim_llm_v1_roadmap.md` | Review FAIL, R1 evidence, current status and factual shared-callback update to the saved L5 prompt |

Read-only inspection included AGENTS/canonical instructions and operational
guide, module-extension and roadmap-execution prompts, current roadmap §§23–24,
`core/llm/{client,cache,rag,context}.py`, provider diagnostic classification,
existing shared/client/RAG tests and `tools/agent/run_tests.py`. No generated
artifact, dependency, packaging/help/installer, provider, worker, widget,
main-window or scientific file received an R1 edit. Their existing L4 changes
remain part of the preserved unpublished candidate. Final inventory is ten
unstaged paths: the original eight plus shared assistance and its existing test.

### Reproduction and adversarial evidence

New R1 tests ran **before** production edits: child exit 1, **16 failed / 4
passed / 128 deselected**. In particular, construction/response/staging/
publication accepted a stale shared answer and usually a completed cache row;
backoff made three calls with `max_retries=2`; ordinary selected context with
fresh RAG accepted a stale answer/citation. RAG-only freshness already failed
inside shared execution but the Workbench post-check masked its terminal result.
Missing new API cases failed on the unexpected `consistency_check` keyword.
These are reproductions of P1/new contract requirements, not environment failures.

After the correction the identical selection passed **20 / 128 deselected**.
Event barriers control provider construction, response return, token backoff
wait, cache lookup return, staging return and publication entry. They mutate disk
only after authorization and Workbench preflight, not before execution. Backoff
uses two configured retries; no polling-loop source hook was added.

The following observed counts refer to the adversarial generation execution
only (RAG setup's separately authorized embedding calls are excluded). L1 route
attempts count a constructed/attempted route even when generation is never called.

| Case | Generation calls / L1 route attempts | Cache lookup | Completed generation rows | Pending rows | Shared / Workbench terminal | Stale answer/citation displayed |
|---|---|---|---|---|---|---|
| R1-A construction | 0 / 1 | Yes, miss | 0 | 0 | FAILED / FAILED | No / No |
| R1-B backoff | 1 / 1 | Yes, miss | 0 | 0 | FAILED / FAILED | No / No |
| R1-C successful response | 1 / 1 | Yes, miss | 0 | 0 | FAILED / FAILED | No / No |
| R1-D cache hit | 0 / 0 | Yes, hit rejected | 1 previously valid row; no new publication | 0 | FAILED / FAILED | No / No |
| R1-E after staging | 1 / 1 | Yes, miss | 0 | 0 | FAILED / FAILED | No / No |
| R1-E at publication entry | 1 / 1 | Yes, miss | 0 | 0 | FAILED / FAILED | No / No |
| R1-E staging + cleanup lock | 1 / 1 | Yes, miss | 0 | 1, non-replayable | FAILED / FAILED | No / No |
| R1-F ordinary artifact changes, RAG fresh | 0 / 1 | Yes, miss | 0 | 0 | FAILED / FAILED | No / No |
| R1-F RAG changes, ordinary artifact fresh | 0 / 1 | Yes, miss | 0 | 0 | FAILED / FAILED | No / No |
| R1-G no selected artifact, no RAG | 1 / 1 | No (cache disabled) | 0 | 0 | COMPLETED / COMPLETED | No stale content; ordinary fresh answer |

R1-D reuses the identical immutable preparation with **new explicit authorization**
so the semantic cache identity is a genuine hit. The earlier valid row need not
be erased; its stale content cannot be accepted by this execution or cause a
provider fallback. R1-E deliberately holds a SQLite write lock during cleanup:
the physical pending row remains, and `DiskCache.get` explicitly returns no
record for it. Physical deletion is not the acceptance criterion. All nine
failed shared outcomes have empty answer/citations and reach the actual
Workbench offscreen result renderer as FAILED, with no stale answer/citation.

Core-only composition tests cover neither callback, caller-only, RAG-only and
both, including independent failure of each composed invariant after generation.
Callback exceptions deliberately look retryable (`TimeoutError`) and include
private fixture text: exactly one generation call occurs, failure remains
terminal and no private exception text escapes. Additional shared tests reject
cache hits (zero calls) and staged publication (one call) on caller failure.
No-file control verifies that L1 receives `None`, adding no selected-source
filesystem check. Existing L1 polling and L3 freshness/cache-v4 tests were replayed.

### Exact validation campaign

All evidence is local deterministic fake-first/offscreen; no real provider,
manual GUI, installed-product or D1/D2 qualification is claimed. Import-origin
verification used the exact §23 command and exited 0, resolving `core` to this
checkout; no editable correction or import hack was needed.

Commands, in required test order (PowerShell/Conda consumes one `--`, so the
R1 filter uses two separators to deliver `-k` to the canonical wrapper):

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_execution.py tests/test_llm_assistance.py --maxfail 0 --timeout 1800 -- -- -k l4_r1
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_execution.py tests/gui/test_workbench_llm_prompt_assembly.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_detach_mode_policy.py tests/gui/test_workbench_import_smoke.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_rag.py tests/test_llm_context.py tests/test_llm_assistance.py tests/test_llm_cache.py tests/test_llm_client.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_contracts.py tests/test_llm_client.py tests/test_llm_providers.py tests/test_llm_profiles.py tests/test_llm_prompts.py tests/test_llm_legacy.py tests/test_runtime_detection.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label l4_r1_ruff_final --hard-timeout 120 -- python -m ruff check core/llm/assistance.py gui/pyxcybsim_workbench/services/llm_assist_service.py tests/test_llm_assistance.py tests/gui/test_workbench_llm_execution.py
```

All log names below are under `notes/agent-runs/2026-10-06/` and record child
exit codes. Raw operational logs remain ignored; this closeout is durable.

| Validation | Child exit / result | Log filename |
|---|---|---|
| Pre-fix R1 reproductions | 1 / 16 failed, 4 controls passed | `pytest_sandbox_tests_gui_test_workbench_llm_execution.py_tests_test_llm_assistance.py_114942.log` |
| Corrected R1 selection | 0 / 20 passed | `pytest_sandbox_tests_gui_test_workbench_llm_execution.py_tests_test_llm_assistance.py_115031.log` |
| Complete L4 focal | 0 / 155 passed | `pytest_sandbox_tests_gui_test_workbench_llm_execution.py_tests_gui_test_workbench_llm_prompt_assembly.py_tests_115121.log` |
| Shared L3 integration/freshness | 0 / 264 passed | `pytest_sandbox_tests_test_llm_rag.py_tests_test_llm_context.py_tests_test_llm_assistance.py_tests_test_llm_cac_115210.log` |
| L0–L2 foundation | 0 / 323 passed | `pytest_sandbox_tests_test_llm_contracts.py_tests_test_llm_client.py_tests_test_llm_providers.py_tests_test_llm_115308.log` |
| Ruff final, four R1 Python files | 0 / all checks passed | `l4_r1_ruff_final_115221.log` |

An initial filter invocation with one separator failed argument parsing before
pytest (argparse exit 2, terminal evidence, no test log); it was corrected as
shown, not treated as a production failure. Initial Ruff (same file scope,
label `l4_r1_ruff`) exited 1, log `l4_r1_ruff_115121.log`: four existing import
ordering/unused-import issues in the newly touched shared test file. Only those
mechanical imports were corrected; the subsequent shared suite and final Ruff
passed. No legacy test-path substitution or scientific/environment repair.

Final closure checks:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label l4_r1_candidate_ruff --hard-timeout 120 -- python -m ruff check core/llm/assistance.py gui/pyxcybsim_workbench/services/llm_assist_service.py gui/pyxcybsim_workbench/viewmodels/llm_assist.py gui/pyxcybsim_workbench/widgets/llm_assist.py gui/pyxcybsim_workbench/widgets/llm_execution_worker.py gui/pyxcybsim_workbench/main_window.py tests/test_llm_assistance.py tests/gui/test_workbench_llm_execution.py tests/gui/test_workbench_import_smoke.py
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label l4_r1_notes --hard-timeout 120 -- python tools/agent/check_notes_lifecycle.py
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
git diff --check
git diff --cached --exit-code
git status --short
git rev-parse HEAD main origin/main
```

Whole-candidate Ruff exited 0, log `l4_r1_candidate_ruff_115557.log`;
notes lifecycle exited 0, log `l4_r1_notes_115557.log`. The final direct notes
invocation and Git checks exited 0 (terminal evidence, no separate logs).
Staging is empty; status contains exactly eight tracked modifications and two
untracked files, the ten-path accumulated candidate described above. All three
refs remain `fcf8a71def80d7773fe600f5939f1c7dc7a0943e`. The five original L4
files outside R1's edit set remain preserved; no original candidate file was
removed or replaced.

### Preserved contracts and stop boundary

Preview bytes, authorization including cache hits, cache-v4 pending/completed
semantics, generation/embedding routing, staged RAG, no-RAG behavior, source
authority/generated protection, offline planning, Qt lifecycle, safe rendering,
state ownership and absence of hidden provider work are unchanged. No scientific
units, time/solver/ZOH/state jumps, observables, dataset/export or metrics behavior
changed. No A–E dependency/distribution change; no packages/runtimes/models were
installed or downloaded. L7 help and exact D1/D2 artifact obligations remain
unsatisfied and binding.

The complete §24 L5 prompt remains saved but **NOT READY / NOT AUTHORIZED**.
Only the factual optional-callback API extension was added to its implementation
context. Independent focal review must close P1 before any L5 readiness claim;
L4 author approval/publication and separate L5 authorization are still required.

```text
L4-R1 — PASS / IMPLEMENTED AND VALIDATED / INDEPENDENT FOCAL REVIEW REQUIRED
L4 — AUTHOR REVIEW PENDING
L5 — NOT READY / NOT AUTHORIZED
L0 — PASS / COMPLETE / AUTHOR APPROVED
L1 — PASS / COMPLETE / AUTHOR APPROVED
L2 — PASS / COMPLETE / AUTHOR APPROVED
L3 — PASS / COMPLETE / AUTHOR APPROVED
LLM CODE-READINESS — NOT SATISFIED
BOOK PHASE 10 — BLOCKED / NOT STARTED
```

No staging, commit, push or publication. Execution stops after this R1 closeout;
L5–L7 and Book Phase 10 were not executed.

## 26. L4/L4-R1 independent focal PASS and author approval (2026-10-06)

The author explicitly accepts the successful independent focal review and
approves the existing reviewed L4/L4-R1 candidate as complete. The accepted
review conclusion supplied with this decision is:

```text
L4-R1 FOCAL TECHNICAL REVIEW PASS
L4 TECHNICAL / ARCHITECTURE REVIEW PASS
L5 READY FOR SEPARATE AUTHOR AUTHORIZATION
L4-R2 NOT REQUIRED
```

The preserved chain is **initial L4 implementation -> independent review FAIL
-> P1 selected-source freshness blocker -> L4-R1 -> independent focal review
PASS -> L4-R2 NOT REQUIRED -> AUTHOR APPROVED**. Initial implementation evidence
is not retroactively characterized as an independent PASS. Section 25 retains
the exact P1, corrective architecture, pre-fix 16 failed / 4 controls passed,
post-fix 20 passed and all broader evidence.

The focal reviewer accepted selected-source freshness at shared L1 checkpoints,
composition with RAG, guarded provider construction, stopped retries, rejected
stale responses/cache hits and non-replayable stale pending writes. LLMClient
remains generic; R1 left cache/RAG/context/provider implementations unchanged;
Workbench has no retry/fallback/cache-publication implementation. No R1-caused
blocking regression was identified. The previously documented source-editor Qt
destruction diagnostic remains unrelated and non-blocking, with no repair here.

### Approval evidence and publication-only scope

Classification: **documentation/lifecycle maintenance and authorized publication**,
not another implementation phase. Only this roadmap is edited during publication.
The author authorizes one commit containing the ten-path accumulated candidate,
message `Implement LLM V1 L4 Workbench provider execution`, on `main`, with sole
parent `fcf8a71def80d7773fe600f5939f1c7dc7a0943e`
(`Implement LLM V1 L3 RAG and evidence context`). Initial fetch, local refs,
`git ls-remote` and GitHub live commit API all matched this baseline; the branch
was `main`, with eight tracked modifications, two untracked files and empty index.

The exact accepted scope is:

```text
core/llm/assistance.py
gui/pyxcybsim_workbench/main_window.py
gui/pyxcybsim_workbench/services/llm_assist_service.py
gui/pyxcybsim_workbench/viewmodels/llm_assist.py
gui/pyxcybsim_workbench/widgets/llm_assist.py
gui/pyxcybsim_workbench/widgets/llm_execution_worker.py
tests/test_llm_assistance.py
tests/gui/test_workbench_llm_execution.py
tests/gui/test_workbench_import_smoke.py
doc/pyxcybsim_llm_v1_roadmap.md
```

SHA-256 of the nine reviewed non-roadmap files, recorded before this approval
edit (raw working-file bytes; Git's existing line-ending normalization is not
a code change):

| Path | SHA-256 |
|---|---|
| `core/llm/assistance.py` | `536587B06A958DC464FA3BCA8C4C06D888DBEE607637E5345FBD49841D85B0D5` |
| `gui/pyxcybsim_workbench/main_window.py` | `ED0B1533D85AB6D8B5EABBA67DC523A087CD705C1186E74B5AAEF7744E7F1D89` |
| `gui/pyxcybsim_workbench/services/llm_assist_service.py` | `FD7B9B288591899A7C51A4F3F7919E7BC952A98BF078EE05626925A4A0F3F1CE` |
| `gui/pyxcybsim_workbench/viewmodels/llm_assist.py` | `7328E6F568C0645A4C35FFF3B4CC923209142D4F1DA7AE0B625FE86C71B33A18` |
| `gui/pyxcybsim_workbench/widgets/llm_assist.py` | `155EC0C6C26F07F121478062B6D2CA58DCBC1CEF8484D8D6D4B3AF42E022C1E5` |
| `gui/pyxcybsim_workbench/widgets/llm_execution_worker.py` | `0156410CD514C76ACF588FB3C11EDCC1979000379E5BFD30535F33E9B9C6107B` |
| `tests/test_llm_assistance.py` | `BDADB393FDDC940D3D3DA8A190847E61C416C2EFF8EBE18D54A3481D5763CCE0` |
| `tests/gui/test_workbench_llm_execution.py` | `A883256D21F4589228418F2A499FA360282A22700108F66E5FD9039E26B15543` |
| `tests/gui/test_workbench_import_smoke.py` | `93257156301E83471CEC05F765B7BFC410C388B3B39551D4CB95FE578E99459D` |

Evidence retained, distinguished by origin:

- **Independently rerun**, per the author-accepted focal review: 20 R1 tests PASS
  and 155 complete L4 focal tests PASS.
- **Implementer evidence inspected by the reviewer:** 264 L3 integration tests
  PASS, 323 foundation tests PASS, Ruff PASS and notes lifecycle PASS. Exact
  implementation commands/logs remain in §25; no expensive campaign is repeated
  solely for publication of unchanged code.
- **Publication-only checks:** compare these nine hashes after the roadmap edit,
  run `conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py`,
  require whitespace PASS/empty index/exact inventory, stage precisely the ten
  paths, inspect staged names and whitespace, create one commit, verify its sole
  parent, re-fetch before normal push and verify GitHub live SHA/message/ten-file
  content afterward. Publication success is recorded in the final publication
  report; a local commit alone is not proof. No merge/rebase/force push is allowed.

Evidence remains **fake/local/offscreen**: no real-provider qualification, no
manual GUI acceptance and no D1/D2 acceptance occurred. L6/L7 remain future
phases. L4 approval does not authorize L5. The required L7 gates
`PACKAGED PYXCYBSIM HELP UPDATED AND ACCEPTED` and
`D1 PORTABLE + D2 INSTALLER UPDATED AND ACCEPTED` remain binding and unsatisfied;
neither is executed by this publication. No scientific behavior or dependencies
change. Book Phase 10 remains blocked.

```text
L4-R1 — PASS / COMPLETE / AUTHOR APPROVED
L4 — PASS / COMPLETE / AUTHOR APPROVED
L4-R2 — NOT REQUIRED
L5 — READY FOR SEPARATE AUTHOR AUTHORIZATION / NOT AUTHORIZED
L0 — PASS / COMPLETE / AUTHOR APPROVED
L1 — PASS / COMPLETE / AUTHOR APPROVED
L2 — PASS / COMPLETE / AUTHOR APPROVED
L3 — PASS / COMPLETE / AUTHOR APPROVED
LLM CODE-READINESS — NOT SATISFIED
BOOK PHASE 10 — BLOCKED / NOT STARTED
```

## 27. L5 workflows and integrated Assistant — 2026-10-06

**Historical initial implementation closeout:** the independent review later
failed U9/source freshness. Current corrective status is in §29; the initial
technical PASS below is not an independent review PASS.

**L5 — PASS / IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING.**
The author's attached L5-only execution task explicitly authorized the persistent
Assistant UX as well as the workflow engine. This supersedes the narrower saved
§24 scope for this execution, without rewriting any earlier FAIL/R1 evidence.
Classification: implementation; affected layers: shared optional LLM assistance,
Workbench adapter/presentation, prompt projection and tests. Scientific execution
layers and declaration semantics remain unchanged.

### Baseline, authority and preserved contracts

Before editing, `git fetch origin`, `git rev-parse HEAD main origin/main`,
`git ls-remote https://github.com/mpradovelasco/PyxCybSim.git refs/heads/main`
and clean working/index checks succeeded (exit 0). All four revision observations
were `f71e29cfaf6f75c363ed35e1f083ecbe2f135b20`; branch was `main`. No local
acceptance commit was manufactured. The import-origin check below resolved
`core` to this checkout; no editable reinstall, dependency install or permission
change was necessary.

Source declarations, their parsers/validators and existing L1–L4 services remain
authoritative. Candidates, diffs, static reports, cache entries and projected
prompt resources are derived evidence. Units, solver/time/ZOH/state-jump,
observable, dataset/export and metric contracts are unchanged. No source is
written, imported, lowered, bound or executed by a workflow. Model binding,
simulation, kernel/shell execution and external runtimes remain separate actions.
The accepted L4-R1 consistency callback still crosses the shared assistance/L1
execution boundary; the GUI does not implement a substitute client/cache policy.

### Delivered APIs and workflow matrix

`core/llm/workflows.py` adds `WorkflowService.prepare/execute`, immutable
`PreparedWorkflow`, `WorkflowOutcome` and `StaticValidation`. A prepared workflow
holds a shared `PreparedQuestion` and exact original source. The caller supplies
trusted ownership, disk freshness and a consistency callback. The service adds
a reserved `workflow_source` context item and bounded JSON response contract,
then delegates provider execution, consent, cache, cancellation and retries to
`AssistanceService`. Its additive `response_contract` field is included in the
exact prompt/budget and survives shared re-preparation; default Q&A behavior is
unchanged. No second provider transport, state store or workflow cache was added.

| Artifact / authority | Mode | Delivered intents | Independent candidate checks |
|---|---|---|---|
| `.modelspec`, declarative | Standard or Advanced | CREATE, REFINE, EXPLAIN, TECHNICAL_REVIEW, SCIENTIFIC_REVIEW | Existing parser, linear/nonlinear validator dispatch; hybrid uses existing nonlinear validator |
| `.experimentspec`, declarative | Standard or Advanced | All five | Existing static parser/validator; model binding explicitly DEFERRED |
| `.py`, explicitly user-owned | Advanced | All five | `ast.parse`, no imports or execution |
| `.ipynb`, explicitly user-owned | Advanced | All five | Bounded nbformat-4 JSON structure plus Python AST checks on code cells |
| Generated Python/notebooks | Either | Workflow request rejected with declaration/source redirection | Existing read-only QUESTION policy retained |

CREATE requires a nonexistent explicit destination whose parent exists; it never
creates that file. Other intents require a saved source snapshot. Unknown Python
ownership requires explicit user confirmation in the UI; it cannot override
generated status. Modelspec workflow families remain explicit. EXPLAIN/reviews
return reports with no candidate and no invented validation result. CREATE/REFINE
return a complete reviewable candidate, source/candidate hashes and unified diff.
Validation is tied to the exact candidate hash; changed text cannot inherit PASS.

Notebook REFINE preserves document metadata, cell count/order/IDs/types/metadata
and all other fields. Only cell source may change, with outputs/execution count
cleared for changed code cells and unchanged outputs retained exactly. CREATE
requires empty outputs and null execution counts. Diffs expose cell identities
and full JSON changes. Cell insertion/reordering and IPython-magic transformation
are outside this bounded implementation; unsupported code fails the static check.
No output is fabricated and no notebook kernel is accessed by workflow validation.

Provider text is untrusted data. The parser rejects malformed/duplicate-key or
nonfinite JSON, unknown schema fields and oversized responses; failures produce
bounded diagnostics, never an executable action. Technical/scientific findings,
assumptions, open scientific questions and unsupported claims are separate.
Only supplied context handles become accepted citations. Interpretation remains
unvalidated even when syntax/units checks pass: no physical, biological,
pharmacological or runtime correctness is inferred. Missing evidence and values
remain questions/assumptions, not parameter repair by the validator.

### Assistant UX and state decision

The main window lazily creates a persistent right-side Assistant in a new outer
horizontal splitter. The established three-panel root splitter and its indexes
remain intact. Existing layout settings persist only splitter geometry and panel
visibility; this does not introduce `QMainWindow.saveState` restoration. The menu
toggle, Hide and Escape conceal/cancel the panel while retaining session cards.
Window/panel destruction detaches late worker results. There is no independent
close-project command to modify; project-field changes invalidate preparation.

Normal use presents a scrollable conversation and compact composer with intent,
explicit artifact/destination, Use current artifact, question and prepare/send/
cancel/reset controls. Profile, persona, context/RAG and shared-state controls
remain available in secondary settings; offline planning remains a separate tab.
The human preview describes operation, destination and disclosure; expandable
details retain the immutable exact technical preview. Remote RAG still separates
BUILD_INDEX, QUERY_EMBEDDING and SEND authorization. No hidden consent or history
is added. Changing source/selection/project/mode/settings expires preparation.

Request/result cards contain plain text only, with expandable candidate, diff,
deterministic validation, interpretation and provenance sections. They are bounded
to the last 60 cards in process memory, scroll to the newest result, and never
silently become context for another request. Reset clears this UI session.
Preparation, provider work and static validation run through workers outside the
Qt thread. No chat-history file, transcript export, new state schema or new cache
was introduced. Existing opt-in L1 state/cache controls retain their lifecycle.

U1–U10 are covered by `tests/gui/test_workbench_llm_workflows.py`: persistent
workspace/selection/layout (U1/U5), repeated request/response, visible controls,
reports/diffs/validation and no hidden history (U2/U3/U4/U6/U7/U8/U9), and late
cancel/replacement/hide/close/destruction (U10). Additional tests cover off-thread
validation, timeout, project invalidation, generated ownership, fresh CREATE
destinations, exact remote/RAG stages and the L1 consistency checkpoint. Core
tests cover the family/intent matrix, malformed payloads, units/syntax errors,
hash freshness and no source import/binding/execution. Existing L4, offline,
source-policy, detach-mode and import-smoke regressions remain covered.

**Evidence: deterministic fake/static, local, offscreen Qt.** An actual constructed
window raster was inspected at
`notes/agent-runs/2026-10-06/l5_assistant_offscreen.png`; this exposed card sizing
and scroll issues that were corrected before the final campaign. Synthetic safe
text rendering is tested. This is not a human interaction study.
**MANUAL GUI ACCEPTANCE — PENDING.** Narrow-window usability, human discoverability
and installed-product operation remain later product-qualification obligations.

### Inspection and change inventory

Inspected authority: `AGENTS.md`, `.github/copilot-instructions.md`,
`doc/guia_operativa_agentes_pyxcybsim.md`, `doc/documentation_lifecycle.md`, this
roadmap and its accepted L0–L4/R1 histories, applicable licensing/distribution
policy and Workbench UX stabilization backlog. Workflow prompt sources inspected:
`action-execute-roadmap-phases`, `module-create-python`, `module-extend-python`,
`flow-model-lti`, `flow-model-nl`, `flow-create-model-py`, `flow-study`,
`notebook-edit`, `review-domain-nb`, `notebook-baseline-evaluation-from-module`
under `.github/prompts/*.prompt.md`. No prompt source was edited. A guessed
`notebook-create.prompt.md` does not exist and was not treated as authority.

Implementation reads included `core/llm/{contracts,assistance,prompts,
prompt_manifest,generate_prompt_projection,rag,context,client,config,profiles,
state,cache}.py`, existing provider boundaries and projection/pin; GUI main
window/docking/source status, assistance service/viewmodel/widget/worker; existing
LLM/GUI tests; actual model/experiment parser/validator/binding APIs and fixtures;
canonical validation wrappers. No live notebook state was used.

Exact changed set (16 files, including this roadmap):

| Files | Change |
|---|---|
| `core/llm/workflows.py` (new) | Shared orchestration, response parsing, static validation, hashes/diffs |
| `core/llm/assistance.py` | Additive exact response contract across prepare/reprepare |
| `core/llm/prompts.py`, `core/llm/prompt_manifest.py` | Notebook family compatibility and bounded authoritative prompt projection; immutable budget default/style cleanup |
| `core/llm/prompt_projection.json`, `core/llm/_prompt_projection_pin.py` | Generator-produced resources; manifest version `l5-1`, source revision baseline above |
| `gui/pyxcybsim_workbench/main_window.py` | Persistent right panel, layout lifecycle, accurate artifact selection clearing |
| `gui/pyxcybsim_workbench/services/llm_assist_service.py` | Source-aware workflow preparation/execution, staged consent, safe result sections |
| `gui/pyxcybsim_workbench/viewmodels/llm_assist.py` | Backward-compatible appended intent/ownership/model-window inputs |
| `gui/pyxcybsim_workbench/widgets/llm_assist.py` | Session/composer, settings/details, preview invalidation, worker/result lifecycle |
| `tests/test_llm_workflows.py` (new), `tests/gui/test_workbench_llm_workflows.py` (new) | Core matrix, static/adversarial tests, U1–U10 and offscreen capture |
| `tests/test_llm_assistance.py`, `tests/gui/test_workbench_llm_prompt_assembly.py` | Intentional notebook CREATE compatibility update plus rejection of generic-question family bypass |
| `tests/gui/test_workbench_llm_execution.py` | Persistent-panel expectations and isolated layout settings fixture |
| `doc/pyxcybsim_llm_v1_roadmap.md` | Current status, evidence and complete next L6 prompt |

Notebook projection authority is `notebook-edit.prompt.md` (normalized SHA-256
`bd9b934017a3532c0aaa5f0e50da1c0a8ab3fbd92ebdeb419b46331e751e9ef1`), using
Notebook content policy/Layer discipline and REFINE Editing policy sections.
Generated projection/pin were regenerated through the existing generator, not
patched independently. No declaration, scientific module, dependency declaration,
notebook artifact or wrapper was changed.

### Saved-file validation and failure classification

All commands ran from the repository root in `om_env`. The final test child exit
codes, rather than Conda's outer status alone, are the recorded authority.

```powershell
conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"
conda run --no-capture-output -n om_env python tools/agent/env_check.py
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label l5_prompt_projection --hard-timeout 120 -- python -m core.llm.generate_prompt_projection --source-root .
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_workflows.py tests/gui/test_workbench_llm_workflows.py tests/gui/test_workbench_llm_execution.py tests/gui/test_workbench_llm_prompt_assembly.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_detach_mode_policy.py tests/gui/test_workbench_import_smoke.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_contracts.py tests/test_llm_assistance.py tests/test_llm_prompts.py tests/test_llm_rag.py tests/test_llm_context.py tests/test_llm_cache.py tests/test_llm_client.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_model_spec_parser_linear.py tests/test_model_spec_parser_errors.py tests/test_model_spec_parser_nonlinear.py tests/test_model_spec_parser_nonlinear_errors.py tests/test_model_spec_parser_nonlinear_contract.py tests/test_model_spec_parser_hybrid.py tests/test_model_spec_validator_units.py tests/test_model_spec_validator_contract.py tests/test_model_spec_validator_nonlinear_units.py tests/test_model_spec_validator_nonlinear_contract.py tests/test_model_spec_validator_hybrid_units.py tests/test_experiment_spec_parser.py tests/test_experiment_spec_validator.py tests/test_experiment_spec_model_binding.py tests/test_experiment_spec_model_resolution.py tests/test_experiment_spec_nonlinear_hybrid.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label l5_ruff --hard-timeout 120 -- python -m ruff check core/llm/workflows.py core/llm/assistance.py core/llm/prompts.py core/llm/prompt_manifest.py core/llm/_prompt_projection_pin.py gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/services/llm_assist_service.py gui/pyxcybsim_workbench/viewmodels/llm_assist.py gui/pyxcybsim_workbench/widgets/llm_assist.py tests/test_llm_workflows.py tests/test_llm_assistance.py tests/gui/test_workbench_llm_workflows.py tests/gui/test_workbench_llm_execution.py tests/gui/test_workbench_llm_prompt_assembly.py
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
git diff --check
git diff --cached --exit-code
git status --short
```

The focal test run set `PYXCYBSIM_L5_SCREENSHOT` to the absolute path of the raster
above. It controls only the optional test capture, not production behavior.
Logs below are relative to `notes/agent-runs/2026-10-06/`:

| Check | Result / child exit | Log |
|---|---|---|
| Import origin and environment | PASS / 0 each; no install needed | Console evidence; no wrapper log |
| Prompt resource generation | PASS / 0 | `l5_prompt_projection_124642.log` |
| Final required focal suite | 253 passed / 0 | `pytest_sandbox_tests_test_llm_workflows.py_tests_gui_test_workbench_llm_workflows.py_tests_gui_test_workbench__124851.log` |
| Final shared LLM regression | 424 passed / 0 | `pytest_sandbox_tests_test_llm_contracts.py_tests_test_llm_assistance.py_tests_test_llm_prompts.py_tests_test_l_124945.log` |
| Declarative parser/validator/binding regression | 474 passed / 0 | `pytest_sandbox_tests_test_model_spec_parser_linear.py_tests_test_model_spec_parser_errors.py_tests_test_model__124705.log` |
| Exact changed-Python Ruff | PASS / 0 | `l5_ruff_124956.log` |
| Notes lifecycle | PASS / 0 | Console: `PASS: notes lifecycle policy satisfied` |
| `git diff --check`, cached diff and final status | PASS / 0 each; index empty | Console evidence; 13 modified tracked files and 3 new files |

Earlier failed attempts were retained as operational evidence, not hidden:
the `123619` new-test run failed on an incorrect experiment-validator unit
assumption (38 passed/1 failed); the fixture was corrected to a real negative
time-step violation without changing the validator. Focal `123721` failed on
non-isolated layout settings (86 passed); `124157` and GUI `124351`/`124504`
failed on stale/manual selection assumptions and a Python file excluded by the
existing Standard tree filter. Tests now use isolated settings and actual tree
selection. These are test/API-contract mismatches, not scientific regressions.
Initial Ruff failures were import/style findings, corrected in the changed set.
An attempted Conda forwarded `-k` invocation was rejected by wrapper argument
parsing (exit 2, no test log); the complete GUI path was rerun canonically.
Final passing runs above supersede those failures. No environment/permission or
external-runtime failure was converted into a production scientific-code patch.

The focal log still contains the previously documented source-editor Qt
destruction callbacks (`Internal C++ object ... already deleted`) and kernel
startup/shutdown warnings from existing import-smoke coverage. Its child exits
0, but this is not a clean-log claim or a repair of that unrelated editor issue.
LLM workflow tests themselves use fake providers and do not execute candidates.

### Distribution, lifecycle and remaining gates

A: existing infrastructure gains workflows/UI and regenerated prompt resources;
installed resource lookup remains checkout-independent in design. B: no package,
version, extra or integration selection changes; stdlib and existing PySide6
suffice. C: no runtime installed/executed/bundled. D: no real cloud call or service
qualification. E: no model weights downloaded/bundled. Existing early licensing
decisions stand; exact transitive/native/size/notices and D1/D2 proof remain L7.
No packaging build or synthetic claim of installed acceptance was made.

User state adds only existing window-layout geometry/visibility. Session text
is memory-only; accepted L1 cache/state policies are unchanged. Durable decisions
are merged here; raw logs/raster remain ignored operational evidence under
`notes/agent-runs/`. No new standalone handoff note needs promotion.
BOOK_CANDIDATE: the accepted Assistant interaction/workflow examples belong in
the PyxCybSim LLM chapter only after code-readiness and separate Book Phase 10
authorization; no book source was edited.

Mandatory L7 gates remain **PACKAGED PYXCYBSIM HELP UPDATED AND ACCEPTED** and
**D1 PORTABLE + D2 INSTALLER UPDATED AND ACCEPTED**. Help must document the
accepted Assistant and workflow limits. No L6 native integration, L7 packaging/
help, real Modelica/FMU/R/PKNCA or real-provider qualification occurred here.

Final Git closure: no staging, commit or push; HEAD remains the verified
baseline. Lifecycle/diff/index checks passed; the exact 16-file candidate above
remains local and unstaged for author review.

```text
L5 — PASS / IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING
L6 — READY FOR SEPARATE AUTHOR AUTHORIZATION / NOT AUTHORIZED
L0–L4 — PASS / COMPLETE / AUTHOR APPROVED (prior accepted records)
MANUAL GUI ACCEPTANCE — PENDING
LLM CODE-READINESS — NOT SATISFIED
BOOK PHASE 10 — BLOCKED / NOT STARTED
```

## 28. Complete next L6 prompt — separate authorization required

This saved prompt is not authorization. The independent focal PASS and author
approval in §30 close the §29 blocker. L6 is ready for separate authorization;
verified L5 publication remains a prerequisite to executing this future prompt.

```text
# PyxCybSim LLM V1 — L6 only
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES = 1

Execute only L6, native notebook/Python/IPython interfaces and bounded optional
integration qualification, after explicit author acceptance/publication of L5
and separate authorization for L6. Do not execute L7 or Book Phase 10. Do not
commit, stage or push unless separately instructed. This saved prompt is not
authorization, and no future accepted L5 commit SHA is asserted here.

1. Verify authority and baseline before editing

Read AGENTS.md, .github/copilot-instructions.md,
doc/guia_operativa_agentes_pyxcybsim.md, doc/documentation_lifecycle.md,
doc/pyxcybsim_llm_v1_roadmap.md (accepted L0–L4/R1 histories, actual L5 closeout
§27, L6 definition §10, architecture/distribution/state §§5–8 and gate §11),
and applicable licensing/distribution documents referenced there. Read
.github/prompts/action-execute-roadmap-phases.prompt.md,
module-create-python.prompt.md, module-extend-python.prompt.md and
notebook-edit.prompt.md; use actual relevant flow-* prompts without copying or
rewriting them. Inspect every named notebook/module on disk, never its live
kernel or remembered outputs. Confirm the author has accepted L5 and published
an identifiable revision before treating it as the next phase baseline.

Run git fetch origin; inspect branch, HEAD, main, origin/main and independently
git ls-remote https://github.com/mpradovelasco/PyxCybSim.git refs/heads/main.
Check git status --short and git diff --cached --exit-code. Require clean,
published, mutually matching accepted baseline; stop/report a mismatch rather
than reset/stash/merge/commit to manufacture it. Preserve unrelated work.

Classify as implementation. Affected layer is optional LLM notebook/native
adapters; shared services/resources/configuration are authoritative. Generated
candidates, notebook outputs and caches are evidence, not repair targets.

2. Inspect actual post-L5 APIs and preserve contracts

Read core/llm/{contracts,assistance,workflows,prompts,rag,context,client,state,
profiles,config,ai_helper,__init__}.py, prompt manifest/projection/generator,
existing native/legacy exports, provider boundaries and tests. Inspect the
Workbench L5 adapter/widget tests as parity evidence; do not introduce Qt into
core. Read pyproject.toml, om_env.yml, om_ml.yml and existing wrapper help before
any dependency or environment change. Read experiments/tests/Using_llms.ipynb
with notebook-aware tools and identify exactly the intended cells.

AssistanceService.prepare/execute remains the common Q&A path.
WorkflowService.prepare returns PreparedWorkflow(shared=PreparedQuestion,
original_source=...); WorkflowService.execute accepts existing authorization,
cancellation and consistency_check. WorkflowOutcome carries the shared result,
source/candidate hashes, diff, validation and diagnostics. StaticValidation is
tied to candidate_hash. The adapter owns trusted ownership and source freshness.
Preserve the accepted L4-R1 callback at the shared L1 boundary for every external
attempt. Do not replace it with notebook-only polling/checks.

The additive PreparedQuestion.response_contract is already part of exact
composition/budget/reprepare; do not invent notebook-specific prompt/cache or
transport forks. Use current profile/persona/project/context precedence and
shared installed resources/state. No ambient CWD project assumption, implicit
live-variable/namespace capture, credential printing or hidden session context.
Use the exact immutable preview, bounded human disclosure and explicit send.
Remote BUILD_INDEX, QUERY_EMBEDDING and SEND require their distinct accepted
authorizations; reset/cancel or source/profile/context changes invalidate stale
previews. Never execute source to discover context or metadata.

3. Smallest coherent implementation

Implement core/llm/ipython.py and tests/test_llm_ipython.py as a native optional
interface without mandatory Jupyter AI. Choose collision-safe magic names after
inspecting existing registrations. Provide native Python and IPython line/cell
requests using the shared service, explicit persona/profile/project/context,
reviewable preview/send, cancellation/reset and safe plain-text provenance.
Cell input is request data, never eval/exec or an automatically inserted cell.
If widgets are delivered, they must share the same preparation, state, consent
and result lifecycle, with optional imports and deterministic fake tests.

Reuse L5 create/refine/explain/technical/scientific review where exposed:
Standard specs; Advanced user-owned Python/notebooks; generated artifacts
redirect to their declarations. CREATE requires an absent explicit destination;
REFINE uses an exact snapshot. Do not write/apply/import/execute candidates or
silently broaden notebook cell editing. Preserve L5 cell identity/metadata and
output rules, hash-bound validation and deferred model binding. Static PASS is
not scientific/runtime acceptance. No engine, metrics or DSL semantics edits.

Adapt legacy helper delegation only where needed; preserve public names and
lazy imports. Repair only intended Using_llms.ipynb cells with notebook-aware
edits, removing secret-printing and stale frontend paths without executing old
credential cells. Preserve notebook structure and canonical output handling.
Use saved-file execution tools for authorized qualification; never hand-edit
outputs or rely on existing live kernel state. Do not introduce notebook-local
sys.path/importlib.reload workarounds.

4. Optional integration and distribution decision before commitment

The native A path must work independently of Jupyter AI. Inspect current official
Jupyter AI/IPython APIs and compatibility if evaluating B; record dated official
evidence, exact version/range and disposition. Historical beta pins are not a
selected shipping target. A clearly isolated core/llm/integrations/ adapter is
allowed only after the B early gate passes; deep agents/tools/MCP execution C
remains excluded. If B cannot be bounded, explicitly defer it while delivering A.

For each proposed package/runtime selection record A–E class, necessity,
production/test/optional role, direct/transitive/native closure, licence/notices,
size, pyproject/Conda owner, om_env consequence and D1/D2 disposition before
changing declarations. Do not assume llm/all extras are a distribution decision.
New dependencies or runtime/weight downloads outside accepted authorization
require an explicit decision; stop that dependent step and continue independent
native work. No model weights are bundled by default. Separate SDK redistribution
from hosted-service terms and egress; keep runtimes external unless separately
approved. Do not solve an environment by weakening permissions or changing science.

5. Qualification and saved-file validation

First verify import origin with:
conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"
conda run --no-capture-output -n om_env python tools/agent/env_check.py

Use tools/agent/install_editable.py --no-deps only if checkout/import origin
requires it; omit --no-deps only for an authorized dependency/extras change.
No ambient PYTHONPATH hacks. Classify failures before code changes as environment,
permissions, test/API mismatch, missing source, external runtime, production
regression or scientific/modeling issue. Use available managed escalation for
real permission failures subject to the active tool policy.

After creating the actual test path, run:
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_ipython.py tests/test_llm_assistance.py tests/test_llm_workflows.py tests/test_llm_contracts.py tests/test_llm_prompts.py tests/test_llm_rag.py tests/test_llm_context.py tests/test_llm_cache.py tests/test_llm_client.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_workflows.py tests/gui/test_workbench_llm_execution.py tests/gui/test_workbench_llm_prompt_assembly.py --timeout 1800

Find actual existing legacy/state/native test paths and add the narrowest
relevant canonical run; include any selected B adapter tests. Test synthetic
IPython shells, no eager optional imports, fake transports, explicit context,
all applicable intent/ownership/mode paths, preview invalidation, remote/RAG
stages, safe rendering, cancellation/timeout/late completion and no namespace,
kernel/shell/source side effects. Check installed resource/state behavior without
a developer checkout; synthetic tests alone cannot claim D1/D2 acceptance.

Read tools/agent/inspect_notebook.py, check_notebook_portability.py,
run_notebook.py and preflight_runtime.py help; run canonical inspection and
portability checks for changed notebook files with their actual supported flags.
Run saved-file notebook execution only with explicitly authorized endpoint and
disclosure/cost scope; prefer an output copy for qualification. Do not execute
credential-printing cells to establish the baseline. Every skip stays a skip.

Real local/cloud route qualification must use preflight and an explicit
runtime/model/endpoint/evidence matrix with version/identity and supported
capabilities. Do not infer real consent from a fake preview. If credentials,
runtime or consent are absent, record NOT PERFORMED and limit advertised support;
do not declare an unmet L6 qualification requirement passed. No paid provider in
default sandbox. Distinguish fake/static, saved notebook, local runtime, cloud
runtime and manual interface evidence throughout.

Run Ruff on the exact changed Python files through:
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label l6_ruff --hard-timeout 120 -- python -m ruff check <actual changed Python paths>
Run canonical prompt regeneration/check if prompt declarations changed; never
patch generated projection/pin alone. Then:
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
git diff --check
git diff --cached --exit-code
git status --short

Preserve earlier source-editor Qt shutdown warnings as an explicitly bounded
known issue unless root-cause evidence makes a repair necessary; do not report
a clean log when those messages occur. Record exact commands, child exits,
log paths, skipped checks, source hashes/versions and actual runtime evidence.

6. Close L6 only, preserve later gates

Update doc/pyxcybsim_llm_v1_roadmap.md with actual interfaces/magic names,
A/B decision, files/APIs, state/resources, dependency/distribution effects,
validation and qualification limits. Preserve all historical FAIL/R1 and L5
author decisions. Merge durable decisions into canonical documentation and
retain raw logs under notes/agent-runs. Save a complete L7 prompt derived from
actual post-L6 APIs and unmet requirements; do not implement it now.

Mandatory L7 gates remain:
PACKAGED PYXCYBSIM HELP UPDATED AND ACCEPTED
D1 PORTABLE + D2 INSTALLER UPDATED AND ACCEPTED

Final packaged help must cover the accepted Assistant panel/workflows, native
interfaces, configuration/personas/context/RAG, consent/privacy, cancellation,
validation limits and runtime prerequisites. L7 must rebuild/accept D1 and D2
with exact payload identity, notices/resources and installed Help UI, including
state/upgrade/uninstall cases. A notebook demo is not a substitute.

Only if all mandatory L6 acceptance evidence is satisfied report
L6 — PASS / IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING.
Otherwise state exactly the outstanding requirement; do not manufacture approval
or qualify skipped routes. LLM CODE-READINESS remains NOT SATISFIED and BOOK
PHASE 10 remains BLOCKED / NOT STARTED until their independent gates are met.
Report inspected/changed files, affected layer, preserved contracts, commands,
exits/logs and risks. Leave changes unstaged; no commit/push. STOP after L6.
```

## 29. L5 independent review FAIL and bounded L5-R1 correction — 2026-10-06

**Historical corrective closeout:** its review-pending/NOT READY states are
superseded by the independent focal PASS and author approval in §30. The original
FAIL, reproduction and corrective evidence below remain unchanged.

### Review authority, baseline and scope

The author supplied the independent technical/architecture/UX review decision:

```text
L5 TECHNICAL / ARCHITECTURE / UX REVIEW FAIL
L6 NOT READY
L5-R1 REQUIRED
P2 — completed workflow cards lose source-freshness tracking
U1–U8 PASS; U9 FAIL; U10 PASS
```

The independent review accepted all other principal areas: shared workflow
architecture, integrated Assistant UX, Standard declarative authority, Advanced
Python/notebook handling, candidate validation, technical/scientific separation,
L4 preview/authorization/freshness, staged RAG, cancellation/session lifecycle,
rendering/state safety and L6/L7 continuity. Its U9 FAIL remains historical review
authority until independent focal review closes it. The initial §27 implementation
PASS is preserved, not relabeled as an independent PASS.

The author authorized only L5-R1 on the existing unpublished candidate, with
`ROADMAP_EXECUTION_MODE = stop_after_each_phase` and `MAX_PHASES_PER_RUN = 1`.
Before edits, `git fetch origin`, `git branch --show-current`,
`git rev-parse HEAD main origin/main`, `git status --short`,
`git diff --cached --exit-code` and independent live
`git ls-remote https://github.com/mpradovelasco/PyxCybSim.git refs/heads/main`
all completed with exit 0. Branch `main`; all revisions still equal
`f71e29cfaf6f75c363ed35e1f083ecbe2f135b20`. The exact §27 inventory of 13 modified
tracked files plus 3 untracked new files was present, all unstaged; index empty.
No reset, clean, stash, checkout replacement, merge, rebase or publication occurred.

Classification: bounded corrective implementation. Affected layer: Workbench
retained-result presentation and its read-only source adapter. Existing immutable
`WorkflowOutcome` is the source of truth for target, intent, original source,
source hash, candidate hash, diff/findings and validation. No core API extension
or second workflow identity was needed. Derived current UI freshness is kept
separate from that historical outcome.

### Mechanism and preserved semantics

`SessionCard` retains the typed immutable workflow outcome. Each result card has
an always-visible plain-text SOURCE COMPARISON status and a separate CANDIDATE
VALIDATION summary with status/API/candidate hash. Expandable original sections
remain unchanged. Source status never promotes or invalidates candidate-intrinsic
evidence; `StaticValidation.is_current()` and its kind/API/status/diagnostics/hash
binding are untouched. Scientific interpretation remains unvalidated.

The GUI service adds `SourceFreshness`, `workflow_source_freshness()` and
`workflow_freshness_text()`. States distinguish CURRENT, STALE_SOURCE_CHANGED,
STALE_SOURCE_MISSING, STALE_SOURCE_UNREADABLE, STALE_DESTINATION_NOW_EXISTS and
STALE_DESTINATION_UNAVAILABLE. Visible stale text explains that the old diff and
source-relative findings are historical and requires a new preparation, preview
and authorization for a current comparison. Raw filesystem exceptions are never
rendered. No provider request, validation rerun, source write or diff recalculation
is triggered by observation.

Existing-source checks use the original absolute target and hash of UTF-8 text
with universal-newline decoding, matching L5 preparation. Reads are bounded to
the recorded source length plus one character and limited to regular files.
Exact restoration of that text identity returns CURRENT; line-ending-only
differences normalized by the accepted reader are likewise equivalent. This is
content-at-observation semantics, not inode/mtime or continuous change history.
An intermediate change/restoration between observations is not detected. Each
card compares against its own snapshot, independently of the active preparation.
CREATE checks destination existence with `lstat` (including dangling links),
without opening an appeared destination; loss of its parent is unavailable.

Policy: refresh on result delivery, on showing the execution panel and every
5 seconds while visible. A separate parented `QTimer` handles this; the existing
20 ms job polling path performs no retained-source reads. Hidden panels stop
this timer and recheck when shown. The existing 60-card session cap bounds each
sweep, with no watcher, filesystem lock or new dependency. These observations
are not a guarantee against a later disk change. Parent QObject destruction
removes the timer/callback; cleared/evicted cards leave the retained collection.
Direct question cards hold no workflow and perform no freshness I/O.

L5 already delivers candidate and deterministic validation as one worker result,
not incremental validation updates. R1 tests a delayed delivery after the existing
final execution check: source changes before the result reaches Qt, then the
first rendered card shows candidate PASS and source STALE together. No artificial
partial-validation API was introduced. Execution-time source/RAG checks through
AssistanceService/L1 remain unchanged and separately covered by L4-R1 regressions.

No redesign of panel/splitters/composer/settings/consent/session persistence;
no Apply/Rebase/Overwrite/Merge control. No core/client/cache/provider/RAG,
scientific parser/validator, simulation, metric, dependency, packaging, installer
or help change. A–E distribution decisions, prompt resources and user state are
unchanged. The saved L6 prompt body is unchanged: these GUI-only helpers do not
require native adapters to consume a new shared API. Its readiness notice now
reflects the independent blocker.

### Files and corrective evidence

Inspected: repository AGENTS/instructions/operational guide, documentation
lifecycle, action-execute-roadmap-phases and module-extend-python prompts;
§§27–28/accepted history; `core/llm/workflows.py`, `core/llm/prompts.py` identity
helpers; GUI service/widget and execution/workflow/import-smoke tests;
`tools/agent/run_tests.py` and saved L5 validation evidence. The task's supplied
review is the review authority; no independent approval is invented here.

R1 changes only four files within the same 16-file candidate:

| File | R1 change |
|---|---|
| `gui/pyxcybsim_workbench/services/llm_assist_service.py` | Safe bounded observation/status formatting using existing WorkflowOutcome |
| `gui/pyxcybsim_workbench/widgets/llm_assist.py` | Typed retained cards, visible orthogonal status, separate lifecycle-bound timer |
| `tests/gui/test_workbench_llm_workflows.py` | 12 R1 cases, including pre-fix reproduction, all requested R1-01–R1-10 dimensions |
| `doc/pyxcybsim_llm_v1_roadmap.md` | Independent FAIL history, correction evidence, current status/readiness |

Before production edits, `test_r1_completed_refine_card_marks_changed_source`
completed REFINE from `x = 1` to candidate `x = 2`, retained its diff, changed the
saved source to `x = 99`, hid/showed the panel and asserted a visible stale label.
The original L5 candidate failed that assertion: **1 failed, 18 deselected;
child exit 1**, log `pytest_sandbox_tests_gui_test_workbench_llm_workflows.py_133756.log`.
This is the expected production presentation defect, not an environment failure.
After the correction the same test passed (exit 0, `..._133924.log`).

| Required dimension | Corrective coverage |
|---|---|
| R1-01 / R1-06 | Actual completed REFINE card; content change and hide/show; original text/diff retained and no new provider call |
| R1-02 | Deletion for REFINE, EXPLAIN, technical review and scientific review; card retained with visible SOURCE MISSING |
| R1-03 | Absent CREATE destination appears with invalid UTF-8 bytes; status conflicts without reading or overwriting it |
| R1-04 / R1-05 | A/B/C cards, two different snapshots of A's path; B unaffected; active preparation cleared independently |
| R1-07 | Delayed validated worker-result delivery after source change; visible candidate PASS and source STALE remain orthogonal |
| R1-08 | Original immutable outcomes retained; candidate evidence still current for its own hash, rejects altered candidate |
| R1-09 | Direct Q&A refresh with filesystem methods forbidden; no source I/O |
| R1-10 / restoration | Unchanged source CURRENT; restoring one historical snapshot makes only the matching card CURRENT |
| Additional lifecycle/error cases | Real 5-second refresh, 100 job polls without freshness reads, hide stops timer, pending timer destroyed safely; permission/decode errors safely distinguished |

An intermediate matrix run (`..._134054.log`, child 1) failed because the test
checked visibility before Qt's queued layout event. The test now waits for actual
visibility; status content was already correct. Initial Ruff (`l5r1_ruff_134100.log`,
child 1) required StrEnum and explicit strict zip. Both were corrected within
R1 files. Final corrective run: **12 passed, 18 deselected / child 0**,
`pytest_sandbox_tests_gui_test_workbench_llm_workflows.py_134201.log`.

### Canonical commands and final evidence

Logs in this section are relative to `notes/agent-runs/2026-10-06/`. Canonical
wrappers ran in `om_env`; the wrapper's child exit is authoritative, since Conda
can expose a successful outer shell status after a failed child. The existing
documented import-origin command and `env_check.py` passed with exit 0, with
`core` resolving to this repository and no required environment failures.

Pre-fix reproduction used the first command below with
`PYTEST_ADDOPTS = '-k test_r1_completed_refine_card_marks_changed_source'`.
The final corrective selection and ordered regression commands were:

```powershell
$env:PYTEST_ADDOPTS = '-k r1_'
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_workflows.py --timeout 1800
$env:PYTEST_ADDOPTS = '--deselect=tests/gui/test_workbench_import_smoke.py::test_notebook_run_cell_control_requires_advanced_mode'
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_workflows.py tests/gui/test_workbench_llm_workflows.py tests/gui/test_workbench_llm_execution.py tests/gui/test_workbench_llm_prompt_assembly.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_detach_mode_policy.py tests/gui/test_workbench_import_smoke.py --timeout 1800
Remove-Item Env:PYTEST_ADDOPTS
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_contracts.py tests/test_llm_assistance.py tests/test_llm_prompts.py tests/test_llm_rag.py tests/test_llm_context.py tests/test_llm_cache.py tests/test_llm_client.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_model_spec_parser_linear.py tests/test_model_spec_parser_errors.py tests/test_model_spec_parser_nonlinear.py tests/test_model_spec_parser_nonlinear_errors.py tests/test_model_spec_parser_nonlinear_contract.py tests/test_model_spec_parser_hybrid.py tests/test_model_spec_validator_units.py tests/test_model_spec_validator_contract.py tests/test_model_spec_validator_nonlinear_units.py tests/test_model_spec_validator_nonlinear_contract.py tests/test_model_spec_validator_hybrid_units.py tests/test_experiment_spec_parser.py tests/test_experiment_spec_validator.py tests/test_experiment_spec_model_binding.py tests/test_experiment_spec_model_resolution.py tests/test_experiment_spec_nonlinear_hybrid.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label l5r1_ruff --hard-timeout 120 -- python -m ruff check gui/pyxcybsim_workbench/services/llm_assist_service.py gui/pyxcybsim_workbench/widgets/llm_assist.py tests/gui/test_workbench_llm_workflows.py
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
git diff --check
git diff --cached --exit-code
git status --short
```

Each actual command used a fresh shell, so PYTEST_ADDOPTS did not leak into the
next campaign; the removal above expresses the equivalent single-shell replay.

| Final check | Result / child exit | Log |
|---|---|---|
| R1 corrective selection | 12 passed, 18 deselected / 0 | `pytest_sandbox_tests_gui_test_workbench_llm_workflows.py_134201.log` |
| Kernel-free complete L5 focal paths | 264 passed, 1 explicitly deselected / 0 | `pytest_sandbox_tests_test_llm_workflows.py_tests_gui_test_workbench_llm_workflows.py_tests_gui_test_workbench__134223.log` |
| Shared LLM regression | 424 passed / 0 | `pytest_sandbox_tests_test_llm_contracts.py_tests_test_llm_assistance.py_tests_test_llm_prompts.py_tests_test_l_134319.log` |
| Existing L5 declarative validation selection | 474 passed / 0 | `pytest_sandbox_tests_test_model_spec_parser_linear.py_tests_test_model_spec_parser_errors.py_tests_test_model__134352.log` |
| R1 Python Ruff | PASS / 0 | `l5r1_ruff_134212.log` |
| Notes lifecycle | PASS / 0 | Console: `PASS: notes lifecycle policy satisfied` |
| Diff whitespace, empty staged index, final status | PASS / 0 each | Console; unchanged 16-file inventory, all unstaged |

The reviewer ran 252 original cases with 1 explicit kernel-test deselection;
the initial implementer ran all 253. This R1 focal result adds 12 tests to the
reviewer's kernel-free subset (264), retaining that same one exclusion. It does
not qualify kernel behavior. Existing source-editor deleted-object teardown
diagnostics remain in the focal log; no Assistant destruction diagnostic appeared
in the corrective run. This is not a clean-log or unrelated editor-repair claim.

Evidence remains **local / fake-static / Qt offscreen**. No real provider,
notebook kernel or Modelica/FMU/R runtime was needed or executed for R1.
**MANUAL GUI ACCEPTANCE — PENDING.** Source freshness is observed periodically,
not monitored continuously. No scientific validation semantics were modified.
Durable decisions are retained here and raw logs remain operational evidence.

L7 gates **PACKAGED PYXCYBSIM HELP UPDATED AND ACCEPTED** and
**D1 PORTABLE + D2 INSTALLER UPDATED AND ACCEPTED** remain mandatory and unexecuted.
The next action is independent focal review of this correction/U9, not L6.
No L5 approval or publication is inferred from the technical corrective pass.

Final Git state: HEAD remains `f71e29cfaf6f75c363ed35e1f083ecbe2f135b20`;
the original 16-file L5 inventory is retained with the four bounded R1 updates
listed above. Index is empty; no commit or push. Execution stops at L5-R1.
Independent focal acceptance must close U9 before any L6 readiness claim;
author acceptance/publication and separate authorization remain subsequent gates.

```text
L5-R1 — PASS / IMPLEMENTED AND VALIDATED / INDEPENDENT FOCAL REVIEW REQUIRED
L5 — AUTHOR REVIEW PENDING
L6 — NOT READY / NOT AUTHORIZED
L0 — PASS / COMPLETE / AUTHOR APPROVED
L1 — PASS / COMPLETE / AUTHOR APPROVED
L2 — PASS / COMPLETE / AUTHOR APPROVED
L3 — PASS / COMPLETE / AUTHOR APPROVED
L4 — PASS / COMPLETE / AUTHOR APPROVED
MANUAL GUI ACCEPTANCE — PENDING
LLM CODE-READINESS — NOT SATISFIED
BOOK PHASE 10 — BLOCKED / NOT STARTED
```

## 30. L5/L5-R1 independent focal PASS, author approval and publication authorization — 2026-10-06

The author explicitly accepted the successful independent focal review and
approved L5 and L5-R1 as complete. The accepted review conclusion is:

```text
L5-R1 FOCAL TECHNICAL / UX REVIEW PASS
L5 TECHNICAL / ARCHITECTURE / UX REVIEW PASS
L6 READY FOR SEPARATE AUTHOR AUTHORIZATION
L5-R2 NOT REQUIRED
```

The complete chain is preserved: initial L5 implementation (§27) → independent
technical/architecture/UX FAIL → P2 retained-card source-freshness blocker →
L5-R1 with pre-fix reproduction/corrective evidence (§29) → independent focal
PASS → L5-R2 NOT REQUIRED → AUTHOR APPROVED. P2 is CLOSED and U1–U10 PASS is
accepted. No initial failure is retroactively presented as a passing review.

Accepted semantics include visible stale source/destination status on retained
cards while preserving original source/candidate identities, hashes, diff,
findings and validation. Candidate-intrinsic PASS may coexist with source-relative
STALE. Observation on Assistant show and approximately every five seconds while
visible remains separate from execution polling. No automatic rebind, regeneration,
application, provider send or scientific-validation change is authorized.

### Publication-only scope and evidence

This authorization permits only recording approval and publishing the complete
cumulative §27 16-path candidate as one commit on main, with sole parent
`f71e29cfaf6f75c363ed35e1f083ecbe2f135b20`
(`Implement LLM V1 L4 Workbench provider execution`). The intended exact message is
`Implement LLM V1 L5 reviewable workflows and Assistant`. The four-file R1
attribution in §29 does not narrow the cumulative publication inventory.

Before any roadmap edit/staging, fetch, branch/ref/status/index checks and an
independent `git ls-remote` against GitHub confirmed main and all four identities
(HEAD/main/origin-main/live-main) at the required parent. The §27 inventory was
extracted from this saved roadmap and compared to Git: exactly 13 modified tracked
files and 3 untracked files, no other path, empty index. Classification:
documentation/lifecycle maintenance and publication; only this roadmap is edited.
No reviewed production, test or resource byte is intentionally changed.

Evidence accepted by the author is distinguished as follows:

- Independently rerun: 12 R1 corrective tests PASS; 264 kernel-excluded L5 focal
  tests PASS with the one known kernel test explicitly deselected.
- Implementer evidence inspected by that review: 424 shared LLM regressions PASS,
  474 declarative regressions PASS, Ruff PASS (exact saved commands/logs in §29).
- Publication checks: frozen working-byte SHA-256 equality for all 15 other files,
  read-only projection reproducibility, notes lifecycle, diff/index/path integrity,
  sole-parent check and independent live GitHub verification. Expensive implementation
  campaigns are not rerun for this lifecycle-only edit.

The projection check uses the existing generator in check mode only:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label l5_publication_projection_check --hard-timeout 120 -- python -m core.llm.generate_prompt_projection --source-root . --check
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
git diff --check
git diff --cached --exit-code
git status --short
```

Projection check PASS, child exit 0, log
`notes/agent-runs/2026-10-06/l5_publication_projection_check_140941.log`.
After the approval edit, all 15 non-roadmap working-byte hashes matched the
pre-edit freeze. Notes lifecycle returned PASS/0; whitespace and empty-index
checks returned 0, with the exact same 16-path candidate. No implementation
campaign was rerun and no code/test/resource byte changed during this step.
Prompt authoring → canonical generator → installed projection/pin authority is
unchanged; no regeneration or derived-resource edit occurs during publication.

The publication procedure stages only the frozen 16 explicit paths, checks staged
path equality and whitespace, creates exactly one commit, verifies its sole parent
and 16-path scope, then fetches/checks origin and GitHub live again before a normal
push. A moved remote is a stop condition, not authority to repair history. The
resulting SHA, actual push response, live commit/path/blob verification and final
clean-tree checks belong to the publication execution report/operational evidence;
this approval record does not claim a push has succeeded before it occurs.

Evidence remains local / fake-static / Qt offscreen.
MANUAL GUI ACCEPTANCE — PENDING. No real-provider qualification, scientific
Modelica/FMU/R acceptance or D1/D2 acceptance occurred. No notebook kernel was
required for the focal R1 review. The known source-editor Qt teardown diagnostic
remains PRE-EXISTING / NON-BLOCKING and is not repaired here.

L7 must still satisfy PACKAGED PYXCYBSIM HELP UPDATED AND ACCEPTED and
D1 PORTABLE + D2 INSTALLER UPDATED AND ACCEPTED before technical code-readiness.
Final help must cover the integrated Assistant and accepted workflow/freshness
semantics. The §28 prompt is continuation material only; no L6 interface/provider
qualification, L7 work or Book Phase 10 is authorized by this publication.

```text
L5-R1 — PASS / COMPLETE / AUTHOR APPROVED
L5 — PASS / COMPLETE / AUTHOR APPROVED
L5-R2 — NOT REQUIRED
L6 — READY FOR SEPARATE AUTHOR AUTHORIZATION / NOT AUTHORIZED
L0 — PASS / COMPLETE / AUTHOR APPROVED
L1 — PASS / COMPLETE / AUTHOR APPROVED
L2 — PASS / COMPLETE / AUTHOR APPROVED
L3 — PASS / COMPLETE / AUTHOR APPROVED
L4 — PASS / COMPLETE / AUTHOR APPROVED
MANUAL GUI ACCEPTANCE — PENDING
LLM CODE-READINESS — NOT SATISFIED
BOOK PHASE 10 — BLOCKED / NOT STARTED
```

### Frozen reviewed non-roadmap working-file bytes

SHA-256 values were captured before the approval edit and must match afterward
and before staging. The operational inventory is retained in
`notes/agent-runs/2026-10-06/l5_publication_freeze.json`. Git blob equality is checked
separately across the staged/committed/live trees (Git may normalize line endings).

| Reviewed path | SHA-256 of working bytes |
|---|---|
| `core/llm/_prompt_projection_pin.py` | `9F97ED215F00DDFB3171BD110116E86563569105AE1DDFED6FEA92BA34D3C387` |
| `core/llm/assistance.py` | `C76A291BB11BACB5C60BC94D34D4355BD3D780993D0A5CB44EC74A9000580D54` |
| `core/llm/prompt_manifest.py` | `CA7AF397573CAB9B7CADB3AD1A02A20E9F363FF2F6E5EC73F7CC94973960F8D6` |
| `core/llm/prompt_projection.json` | `9AE7EDC0F451B690458186BC2C637B0423CCC147AAFEA9227CB7A6E6C9FE8031` |
| `core/llm/prompts.py` | `6177F23F855490BDFA5A0234F4385CEA7A1B8FAC9DC0E7921F7305F13E214CD7` |
| `core/llm/workflows.py` | `DDE20C86005C5E035490DF9378D6A4ECD25927BAA16546EE8BF220B4A4EBA865` |
| `gui/pyxcybsim_workbench/main_window.py` | `54C898458BC679AB13A0BEF3BAFD4209BD6FA7218877A1552E85B4A2337602CC` |
| `gui/pyxcybsim_workbench/services/llm_assist_service.py` | `E1179BDCAF75D178D8DD0AFCD429BD2221B8FED33F2E4ACC0071C40CE77A075E` |
| `gui/pyxcybsim_workbench/viewmodels/llm_assist.py` | `802DCC83730618A0A39D3A8B7974D1B431F4B8F0DD5BACD4BA15AC7407361D6C` |
| `gui/pyxcybsim_workbench/widgets/llm_assist.py` | `B7DBE5BE175CB0F216D5156B949680F908C92238563613EB8E4295A5D8FDF0FF` |
| `tests/gui/test_workbench_llm_execution.py` | `6174D9A5FCEE328E2FA093FA85AA9C8BB0C6A0BC3DD8EFEED7C6F0AC2A81D705` |
| `tests/gui/test_workbench_llm_prompt_assembly.py` | `6088F0A49F2CFE21D264F52877CEB987DFF454B06A965859137990B1B686CDE2` |
| `tests/gui/test_workbench_llm_workflows.py` | `B4CED879C1F22958FB7942FFDBD32FBF1AE55E719293B359E97483E325221C78` |
| `tests/test_llm_assistance.py` | `6B8001A90CF4DC24D439ADA7FE1785DB1BDEBDECAFB4B7208A163CD00AD426C0` |
| `tests/test_llm_workflows.py` | `77D5AD2A0755CD9BFC4BBED8627723356FEC1021B37BBF358C564A178006424E` |

## 31. L6 native interface execution — 2026-10-06

Status: **L6 — PASS / IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING**;
author authorized L6 only under §28. The architecture statement below was saved
before production code; this status records the later validated closeout.
The accepted L0–L5/R1 histories remain unchanged. Baseline verification before
editing: fetch, branch, HEAD/main/origin-main, independent GitHub ls-remote,
status and empty index all exited 0. All refs were
`3948e61b090982802e594a29e48d2097d45d113a`, on main, sole parent
`f71e29cfaf6f75c363ed35e1f083ecbe2f135b20`. Import-origin and env_check exited 0;
core resolves to this checkout; Python 3.12.13. No reinstall was required.

### Pre-implementation architecture and decisions

Classification: implementation. Layer: optional native LLM adapter. Authority:
`AssistanceService`, `WorkflowService`, L1 client/profile/state and packaged
prompt resources. Smallest editable set: new `core/llm/ipython.py`, new
`tests/test_llm_ipython.py`, intended LLM example cells of
`experiments/tests/Using_llms.ipynb`, and this roadmap. No scientific layer,
prompt declaration/projection, dependency declaration or GUI change is planned.

Public interface: `NativeAssistant` constructed from the shared service or
explicit user/project roots; `request`, `prepare`, `prepare_workflow`,
`prepare_index`, `prepare_query`, `authorize`, `execute`, `cancel`, `reset`,
`review`, `selections`. It accepts immutable shared request/context DTOs.
Python workflow callers supply an explicit target/source and a mandatory trusted,
read-only consistency callback that checks ownership, source snapshot or absent
CREATE destination; it is an integration boundary, not namespace discovery or a
new filesystem classifier. Shared WorkflowService owns compatibility, candidate
hash/diff/validation and notebook limits. No native Apply/write/kernel API.

Data flow: explicit Python/IPython request -> adapter -> shared prepare -> exact
immutable preview and plain-text disclosure -> separate hash-bound authorization
-> shared execute/cancel -> existing L1 provider/cache machinery -> result with
provenance. RAG BUILD_INDEX, QUERY_EMBEDDING and SEND stay separately reviewed and
authorized. No notebook-specific provider, cache, prompt, RAG or consent engine.
The L4-R1 consistency callback remains at the shared execution boundary.

State/resource ownership: one pending preparation and last result in memory;
new preparation, cancel/reset invalidate the pending handle, cancel any active
token and prevent late results entering session state. No implicit transcript
context. Shared StateLocations/StateStore resolve user state and explicit project;
no ambient CWD project. Installed PromptCatalog owns resources; the adapter does
not read .github. Host-owned context snapshots and workflow callbacks are trusted
inputs; model text remains untrusted data and never supplies callbacks.

IPython line magic `%pyxllm` and cell magic `%%pyxllm` are selected after inspecting
legacy `%localai`, `%localcode`, `%localexplain`, `%localstream`, `%localreset`
registrations and notebook usage. `%pyxllm prepare ...` and `%%pyxllm` only prepare;
`%pyxllm send <preview-hash> [--confirm-remote]` explicitly authorizes/executes.
`preview`, `result`, `cancel`, `reset`, `selections` are line subcommands.
Registration is explicit and refuses collisions; IPython variable expansion is
disabled, and neither namespace nor local scope is read. Project/context/persona/
profile/custom-system arguments are explicit. Native Python supports richer
shared DTOs and staged RAG; magic does not invent namespace or evidence lookup.
Legacy exports remain compatibility-only and are not imported/delegated to by V1.

Dependency decisions: no new package/version selection or declaration change.
A: new BSD-3-Clause project adapter intended for L7 payload audit. B: reuse accepted
`llm-native` boundary (`ipython>=9.17.1,<10`, `httpx>=0.28.1,<0.29`); lazy IPython
import only for registration, no Qt/widgets/Jupyter AI requirement. Existing
closure/licence/size decisions in §17 stand; no added transitive/native payload.
om_env is sufficient; D1/D2 artifact acceptance remains L7. Historical
Jupyter AI beta pins are not a supported L6 target.
**JUPYTER AI — OPTIONAL / DEFERRED**; no B adapter evaluated or selected.
C/D: external runtimes/services unchanged; no real call inferred from credentials.
E: no downloads or bundled weights. Scientific units/time/solver/ZOH/state-jump,
DSL/binding/metrics/dataset/export and Modelica/FMU/R/PKNCA contracts are preserved.

API evidence: official IPython 9.17.1 documentation inspected 2026-10-06:
[custom magics](https://ipython.readthedocs.io/en/stable/config/custommagics.html)
and [magic API](https://ipython.readthedocs.io/en/stable/api/generated/IPython.core.magic.html).
Use explicit extension registration and no-variable-expansion behavior; validate
against the installed synthetic shell, independently of real-provider evidence.

Validation strategy: focused native tests first, then both exact mandatory §28
sandbox regressions plus discovered legacy/profile/state coverage; synthetic
IPython and fake providers, staged RAG/consent, stale/cancel/timeout/no-side-effect
checks; installed resources and alternate CWD; notebook inspection/portability;
Ruff on changed Python only, projection check, lifecycle/diff/index checks.
No old credential-printing notebook cell will execute. Saved notebook execution
and real local/cloud qualification are separate evidence classes, not implied by
sandbox success. Final real-route matrix will retain unavailable/unauthorized
routes as NOT PERFORMED. No CODE-READINESS claim in L6.

### Binding transition gate

MANUAL GUI ACCEPTANCE — REQUIRED BEFORE L7 AUTHORIZATION / PENDING.
L7 — NOT READY / NOT AUTHORIZED. Before separate L7 authorization, require L6
independent technical review PASS, author approval, verified publication, and
manual Workbench GUI acceptance performed and accepted by the author. Automated
Qt/offscreen tests cannot satisfy this gate. L7 and Book Phase 10 are not executed.

### Delivered native API and limitations

`NativeAssistant(service=None, *, user_root=None, project_root=None)` uses the
accepted shared service. A supplied service owns all roots/configuration; mixing
it with new root arguments fails. No-project construction reads only user state;
project selection uses an explicit absolute existing root. `selections()` reads
saved profile/persona names and verified installed prompt families, without SDK
construction, credentials, model discovery, network or state writes.

```python
from core.llm.ipython import NativeAssistant
from core.llm.prompts import SuppliedContext

assistant = NativeAssistant()  # optional explicit project_root; never CWD
context = (SuppliedContext("chosen", "Text explicitly selected by the caller"),)
request = assistant.request("Explain this text", profile_id="configured-profile",
    persona_id="scientific_assistant", custom_system="Be concise",
    context_handles=("chosen",))
prepared = assistant.prepare(request, context=context)
print(assistant.review(prepared))
print(assistant.review(prepared, exact=True))
# Separate, deliberate action after human review:
authorization = assistant.authorize(prepared, explicit_action=True,
                                    remote_egress_confirmed=False)
outcome = assistant.execute(prepared, authorization)
print(outcome.result.answer, outcome.result.provenance, outcome.result.usage)
```

`remote_egress_confirmed=True` is needed for remote routes in an already permitted
profile; it is not a way to override shared privacy. `authorize` returns the
shared ExecutionAuthorization, retained only for the current native preparation.
`execute` requires that exact retained authorization object. New preparation,
reset/cancel or completed execution invalidates it, including a new request with
identical payload/hash. This is adapter lifecycle bookkeeping, not another policy
engine. The shared policy still rechecks identity, state, cache and egress.

Execution is synchronous and bounded by existing L1 deadlines; Python hosts can
use their own worker thread and call `cancel` from another thread. KeyboardInterrupt
signals cancellation. The adapter owns no worker pool, widgets or event loop.
Late completions cannot repopulate reset/replaced session state. `cancel` invalidates
pending consent; `reset` also forgets the last result. Neither deletes user/project
state or host-held outcome objects. Results never become implicit next-request
context. One pending preparation and one result are retained, not a transcript.

IPython 9.17.1 and httpx 0.28.1 were observed in om_env (Python 3.12.13).
Register with `register_magics(get_ipython(), assistant)` for an explicit scoped
assistant, or `%load_ext core.llm.ipython` for user/no-project defaults.
`get_ipython()` supplies the shell object only; no namespace contents are read.
Both existing line/cell registrations and lazy-name collisions are rejected.
`unload_ipython_extension` cancels/resets its own registration without deleting a
replacement from another extension. No native legacy aliases were retained.

| Magic | Actual behavior |
|---|---|
| `%pyxllm prepare --profile NAME --persona NAME --system "style" --context "selected text" question` | Prepare only; each optional selection is resolved by shared state |
| `%%pyxllm` or `%%pyxllm prepare` with those options | Cell body is the literal question; never code execution |
| `%pyxllm preview` / `preview --exact` | Plain-text destination/context disclosure / complete JSON-escaped payload |
| `%pyxllm send HASH [--confirm-remote]` | Separate explicit authorization and synchronous execution; HASH must be current |
| `%pyxllm result` / `selections` | Plain-text last outcome/provenance or local selection names |
| `%pyxllm cancel` / `reset` | Invalidate pending consent / additionally forget session result |

IPython's `no_var_expand` disables both `$name` and `{name}` expansion. Line
arguments are parsed, never evaluated; cell bodies remain literal. No locals,
globals, Out, variables, credentials, CWD project or kernel state are harvested.
Output uses plain printed JSON-escaped text; no Markdown/HTML display, links or
rich provider-controlled rendering. The Python DTO retains full result/provenance.

Native Python exposes all five L5 intents through `prepare_workflow(request,
source=..., consistency_check=...)`; Standard declarative and Advanced user-owned
Python/notebook cases reuse WorkflowService. The mandatory callback is the trusted
host's ownership/freshness boundary, including destination nonexistence for CREATE.
It is invoked at prepare/authorize and passed through the accepted shared L1
checkpoints. It must be thread-safe/read-only and must never be model supplied.
The adapter deliberately does not implement a new file classifier or assert that
an arbitrary path is user-owned. File-oriented users can use the accepted Workbench
classifier. No workflow shorthand is exposed in magics. A malicious Python host
can call lower-level services directly; that is not an LLM-granted action.

The exact shared candidate/source hashes, diff and deterministic validation are
preserved. Generated/unknown ownership is rejected by shared workflows. Notebook
identity/order/metadata/output restrictions remain exactly L5; no automatic cell
insertion/replacement, kernel/shell/tool invocation, imports or writes. Validation
remains static; experiment binding and scientific/runtime acceptance are separate.

Optional RAG is native Python staged API: `prepare_index(request, corpus, recipe=...)`
-> review/authorize/execute -> `prepare_query(request, index)` -> fresh consent ->
`retrieve(index, query)` -> `prepare(request, evidence=..., model_budget=...)` ->
fresh SEND consent. The shared RAG service owns extraction, freshness, cache,
identity and budget. Corpus/project selection is explicit. Magics can be registered
against the same assistant and show/send its current staged preview, but do not
infer RAG sources or resolve Python expressions from strings.

### Legacy and notebook disposition

`core/llm/ai_helper.py` and lazy package exports remain unchanged: existing golden
compatibility tests justify retaining AINavigator, get_ai_instance, switch_model,
reload_instance, chat/widget/progress/history methods and local* magics. These
remain explicitly unverified legacy compatibility, with existing lazy SDK and
cancellation fixes. They supply no V1 credentials, endpoint/trust, conversation,
consent or prompt authority. Native V1 never imports or delegates to ai_helper.
No useful public legacy API was deleted; no new alias claims policy equivalence.

Notebook-aware inspection found 51 cells (40 code/10 markdown/1 raw), zero saved
outputs/errors. Read source without executing credential-printing cells 17/19.
Source-only replacements address the unsafe/superseded LLM examples in cells
1–28 and 30–50; cells 29/51 and every ID/type/order/metadata/execution-count/output
were preserved. All replaced cells belong to this LLM tutorial; no scientific
example or unrelated notebook was changed. Removed implicit legacy sends,
credential printing, Jupyter AI beta usage, stale top-level llm paths, autoreload,
ambient project inference, recursive repository capture, endpoint discovery,
direct transport/cache calls and shell pytest cells. Prose now matches consent
and qualification limits. Examples show preparation, explicit context/persona,
manual consent, staged RAG and safe result inspection. Sends are commented and
require deliberate manual execution after review; Run All does not send.

The temporary nbformat source-edit helper was moved to ignored operational evidence
`notes/agent-runs/2026-10-06/l6_notebook_source_edit.py`; it is not shipped or a new
canonical wrapper. A saved-file regression compares all non-source cell fields
and notebook metadata against Git baseline. Inspection/portability passed.
**SAVED NOTEBOOK EXECUTION — NOT PERFORMED**: no separately selected kernel/runtime
or endpoint/disclosure scope was supplied. Historical execution counts are not
current evidence and were not hand-edited. No source notebook was executed merely
to record output. Synthetic IPython tests are FAKE/STATIC, not notebook execution.

### Qualification and distribution ledger

No dependency declarations changed. Existing llm-native versions are sufficient;
new code uses stdlib plus shared infrastructure and imports IPython only at explicit
registration. No Jupyter AI adapter, widgets, SDK, runtime or weights selected,
installed or downloaded. No new direct/transitive/native closure or size increase
beyond project source. L7 must audit exact packaged bytes/notices and prove D1/D2.
A native path is implemented independently of Jupyter AI; B remains
**JUPYTER AI — OPTIONAL / DEFERRED**. The beta-era llm/all graph is not shipping
policy. A = new project source; B = accepted IPython prerequisite; C/D external;
E absent. No new A–E dependency commitment needed and no broad extra is required.

| Route / interface | Status | Evidence class and limit |
|---|---|---|
| Native Python + IPython/shared backend | SUPPORTED AND QUALIFIED for deterministic adapter contracts | FAKE/STATIC; Python 3.12.13, IPython 9.17.1, synthetic shell and local fake providers |
| Synthetic installed Python source/resource layout | FAKE/STATIC PASS | Separate process with site disabled, copied package resources, alternate CWD, no checkout/.github/SDK/IPython requirement; not D1/D2 acceptance |
| Native trusted-host L5 workflow API | SUPPORTED AND QUALIFIED for deterministic contracts | All five intents across shared seven-case artifact/family matrix; no filesystem UI/native classifier claim |
| Local generation | SUPPORTED BUT OPTIONAL; real qualification NOT PERFORMED | Preflight lacks valid selected profile; provider/runtime/endpoint/model/revision unspecified, no real call |
| Local embedding | SUPPORTED BUT OPTIONAL; real qualification NOT PERFORMED | Same unavailable profile boundary; no model dimension/runtime asserted |
| Cloud generation (OpenAI/Groq/Gemini adapters) | SUPPORTED BUT OPTIONAL; real qualification NOT PERFORMED | No current bounded paid/cloud/egress authorization; SDK presence is not evidence |
| Cloud embedding (OpenAI/Gemini adapters) | SUPPORTED BUT OPTIONAL; real qualification NOT PERFORMED | No separately authorized route/model; Groq embedding remains unsupported |
| Hybrid end-to-end | SUPPORTED BUT OPTIONAL; real qualification NOT PERFORMED | Staged consent covered synthetically; actual runtime/model identities outstanding |
| Jupyter AI adapter | DEFERRED / NOT SHIPPED by L6 | No supported version selected; historical beta not qualified |
| Legacy AINavigator/local* | EXPERIMENTAL compatibility, not V1 consent | Golden fake tests; no current real qualification |
| Saved notebook | NOT PERFORMED | Static source/structure/portability only |
| Manual Workbench interface | PENDING | Offscreen tests do not establish MANUAL INTERFACE acceptance |
| D1/D2 installed product | NOT PERFORMED in L6 | PACKAGED PRODUCT evidence remains L7 |

Canonical LLM preflight, through the monitored wrapper, exited 1 on 2026-10-06:
`llm:profile — No valid selected LLM profile; no probe performed.` This is a
configuration/runtime-availability gate, not a production or scientific failure.
No runtime was weakened or environment changed to manufacture qualification.
All five final real-route obligations in §11 remain outstanding. No real-route
provider/adapter/runtime/model identity, command result or log is fabricated.
The preflight log is the only runtime-gate observation, not a provider-call log.

### Saved-file validation and exact inspection/change inventory

Inspected: AGENTS.md; .github/copilot-instructions.md; operational guide;
documentation lifecycle; licensing/distribution policy; roadmap architecture,
phase/gate, canonical §28 and accepted predecessor/approval records. Prompt reads:
action-execute-roadmap-phases, module-create-python, module-extend-python,
notebook-edit, flow-create-model-py and flow-study. The flow rules inform preserved
model/study boundaries; no simulation/model creation workflow is executed.

Implementation reads: core/llm contracts, assistance, workflows, prompts,
prompt_manifest, generate_prompt_projection, profiles, state, config, context,
rag, client, provider base, ai_helper and package exports; config/paths and runtime
detection; Workbench assistance/source-status and LLM workflow/execution tests;
legacy, profile/state, shared assistance/workflow/prompt fixtures/tests; pyproject,
om_env/om_ml; notebook source via nbformat and canonical inspector; notebook,
preflight and monitored-wrapper code/help. Installed IPython no_var_expand source
and current official documentation were checked. No credential values read out.

Exact changed versionable set (four files):

- `core/llm/ipython.py` (new): native Python/session and explicit line/cell extension.
- `tests/test_llm_ipython.py` (new): deterministic API/synthetic shell, workflow,
  staged RAG, authorization/reset, timeout/late response, source checkpoints,
  no-side-effects, installed-resource and notebook-preservation regressions.
- `experiments/tests/Using_llms.ipynb`: intended L6 source examples above.
- `doc/pyxcybsim_llm_v1_roadmap.md`: architecture, API/evidence, transition gate and L7 prompt.

No shared service, GUI, scientific, dependency, prompt declaration or generated
projection/pin was changed. No migrations, source exports or model/runtime
artifacts were generated. Preserved contracts are those listed before implementation.

Commands run from this repository root in om_env (child exits are authoritative):

```powershell
git fetch origin
git branch --show-current
git rev-parse HEAD main origin/main
git status --short
git diff --cached --exit-code
git ls-remote https://github.com/mpradovelasco/PyxCybSim.git refs/heads/main
git show -s --format='%H%n%P%n%s' 3948e61b090982802e594a29e48d2097d45d113a
conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"
conda run --no-capture-output -n om_env python tools/agent/env_check.py
conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py --help
conda run --no-capture-output -n om_env python tools/agent/check_notebook_portability.py --help
conda run --no-capture-output -n om_env python tools/agent/run_notebook.py --help
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py --help
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_ipython.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_ipython.py tests/test_llm_assistance.py tests/test_llm_workflows.py tests/test_llm_contracts.py tests/test_llm_prompts.py tests/test_llm_rag.py tests/test_llm_context.py tests/test_llm_cache.py tests/test_llm_client.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_workflows.py tests/gui/test_workbench_llm_execution.py tests/gui/test_workbench_llm_prompt_assembly.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_legacy.py tests/test_llm_profiles.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label l6_preflight --hard-timeout 120 -- python tools/agent/preflight_runtime.py llm
conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py experiments/tests/Using_llms.ipynb --cells --errors --large-outputs
conda run --no-capture-output -n om_env python tools/agent/check_notebook_portability.py experiments/tests/Using_llms.ipynb
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label l6_ruff_final --hard-timeout 120 -- python -m ruff check core/llm/ipython.py tests/test_llm_ipython.py
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label l6_projection --hard-timeout 120 -- python -m core.llm.generate_prompt_projection --source-root . --check
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
git diff --check
git diff --cached --exit-code
git status --short
```

Logs below are relative to `notes/agent-runs/2026-10-06/`:

| Check | Result / child exit | Log |
|---|---|---|
| Baseline/ref/parent/index; import origin; env; wrapper help | PASS / 0 each | Tool console; no wrapper log |
| Initial native run | 7 passed, 1 fixture failure / 1 | `pytest_sandbox_tests_test_llm_ipython.py_142859.log` |
| Corrected initial native | 54 passed / 0 | `pytest_sandbox_tests_test_llm_ipython.py_142937.log` |
| First required native/shared campaign | 563 passed / 0 | `pytest_sandbox_tests_test_llm_ipython.py_tests_test_llm_assistance.py_tests_test_llm_workflows.py_tests_test_l_143651.log` |
| Final required native/shared campaign | 564 passed / 0 | `pytest_sandbox_tests_test_llm_ipython.py_tests_test_llm_assistance.py_tests_test_llm_workflows.py_tests_test_l_143901.log` |
| Workbench parity | 111 passed / 0 | `pytest_sandbox_tests_gui_test_workbench_llm_workflows.py_tests_gui_test_workbench_llm_execution.py_tests_gui_t_143740.log` |
| Legacy/profile-state | 32 passed / 0 | `pytest_sandbox_tests_test_llm_legacy.py_tests_test_llm_profiles.py_144004.log` |
| LLM preflight | NOT QUALIFIED / 1; no selected profile, no probe | `l6_preflight_142948.log` |
| Notebook inspector and portability | PASS / 0 each; 51 cells, zero errors/outputs/findings | Tool console; no wrapper log |
| Ruff final changed Python | PASS / 0 | `l6_ruff_final_143912.log` (initial also passed: `l6_ruff_143501.log`) |
| Projection check | PASS / 0; read-only | `l6_projection_143751.log` |

Initial failure classification: test-fixture/API-contract mismatch. The synthetic
remote RuntimeIdentity omitted required trust_evidence. Corrected only the test;
no policy weakened. The final lifecycle self-check additionally bound the retained
authorization object to its preparation, preventing replay after reset even when
payload hashes match. Final mandatory native/shared tests include that regression.
No production regression, permission or scientific failure was observed.
Known source-editor Qt teardown diagnostic remains historical/pre-existing; this
111-test run showed no such diagnostic. It is not claimed repaired by L6.

Synthetic installed-layout evidence excludes site startup and imports the copied
package's resources, not the editable checkout; it does not claim a complete
wheel/D1/D2 build. All provider executions were fake. No full sandbox, kernel
execution, real provider, manual GUI, package build or scientific-runtime campaign
was performed or required for this bounded adapter change. Earlier FAIL/R1 records
are preserved. Durable decisions live here; raw logs/edit helper remain operational
evidence under notes. BOOK_CANDIDATE: native consent/staged-RAG examples for the
future LLM chapter; no book source changed.

### Author manual Workbench acceptance checklist — all PENDING

Perform only after L6 review/approval/publication. Record tested revision, launch
form, date, observations and explicit author acceptance; do not infer PASS from Qt.

- [ ] Workbench launches; Assistant shows/hides from its controls/menu.
- [ ] Right-side panel width/layout is usable at normal and narrow window sizes.
- [ ] Layout width/visibility persist across a normal close and reopen.
- [ ] Simple direct question prepares, clearly discloses context and sends only after consent.
- [ ] Repeated requests show readable results without implicit history/context reuse.
- [ ] Profile/persona selections are visible and effective; project/context is explicit.
- [ ] Preview/consent distinction is understandable; remote-egress indication is unmistakable.
- [ ] Cancel/hide/reset during a request prevents late result or stale consent reuse.
- [ ] Artifact-aware create/refine/explain/technical/scientific review works in allowed modes.
- [ ] Candidate, original comparison/diff, hash-bound static validation and limitations are readable.
- [ ] Editing a selected source makes the retained card visibly stale without altering its candidate.
- [ ] RAG configuration, selected sources and separate index/query/send consent are usable, if configured.
- [ ] No automatic Apply/write/source execution/kernel/shell/simulation occurs.
- [ ] Observe close/teardown; record any known Qt source-editor diagnostic instead of hiding it.

No checklist item is PASS in this execution. Every unchecked item remains PENDING.

### L6 final technical closeout and Git state

Final lifecycle check PASS/0, whitespace diff check 0 and empty staging check 0
(console evidence, no separate wrapper logs). Final versionable status is exactly
two modified tracked files (roadmap/notebook) and two new untracked Python files
(adapter/tests), all unstaged. HEAD/main/origin-main remain
`3948e61b090982802e594a29e48d2097d45d113a`; no branch/history operation,
staging, commit or push was performed. The temporary notebook helper is retained
only in ignored operational evidence. Git's CRLF-to-LF advisory for this roadmap
is not a whitespace error. No dependency/prompt/scientific/GUI files changed.

L6 deterministic technical acceptance is satisfied. Independent technical review,
author approval and publication are not asserted by this implementation. The new
manual GUI transition gate is binding and still pending. The complete next prompt
is saved in §32; separate author authorization is required only after every
transition prerequisite passes. Execution stops after L6.

```text
L6 — PASS / IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING
L0 — PASS / COMPLETE / AUTHOR APPROVED
L1 — PASS / COMPLETE / AUTHOR APPROVED
L2 — PASS / COMPLETE / AUTHOR APPROVED
L3 — PASS / COMPLETE / AUTHOR APPROVED
L4 — PASS / COMPLETE / AUTHOR APPROVED
L5 — PASS / COMPLETE / AUTHOR APPROVED
L5-R1 — PASS / COMPLETE / AUTHOR APPROVED
L5-R2 — NOT REQUIRED
MANUAL GUI ACCEPTANCE — REQUIRED BEFORE L7 AUTHORIZATION / PENDING
L7 — NOT READY / NOT AUTHORIZED
LLM CODE-READINESS — NOT SATISFIED
BOOK PHASE 10 — BLOCKED / NOT STARTED
```

## 32. Complete next L7 prompt — NOT READY / NOT AUTHORIZED

This is saved continuation material only. It does not authorize implementation,
builds, cloud costs, publication, manual acceptance or Book Phase 10.

```text
# PyxCybSim LLM V1 — L7 only, after separate author authorization
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Execute L7 only after all transition gates below have actual recorded evidence
and the author separately authorizes L7. Do not start Book Phase 10. Do not stage,
commit or push unless separately instructed. This saved prompt is NOT READY and
NOT AUTHORIZED at the L6 implementation closeout.

1. Verify transition authority and published baseline before editing.
Read AGENTS.md, .github/copilot-instructions.md,
doc/guia_operativa_agentes_pyxcybsim.md, doc/documentation_lifecycle.md,
doc/pyxcybsim_licensing_and_distribution.md, and this roadmap: §§5–11, accepted
L0–L5/R1 histories, actual §31 L6 closeout and subsequent review/publication/manual
acceptance records. Read .github/prompts/action-execute-roadmap-phases.prompt.md,
module-create-python.prompt.md, module-extend-python.prompt.md,
notebook-edit.prompt.md and actual relevant flow/review/documentation prompts.

Require all: L6 independent technical review PASS; L6 author approval; exact L6
publication verified; manual Workbench GUI checklist performed and accepted by
the author at the accepted revision. Offscreen Qt is not manual acceptance.
Only after these and separate author authorization may L7 execute. Stop on a
missing gate; do not fill historical PASS fields by inference.

Run git fetch origin, branch, HEAD/main/origin-main, status and empty-index checks;
independently git ls-remote https://github.com/mpradovelasco/PyxCybSim.git
refs/heads/main. Require clean, mutually matching, author-accepted published L6
baseline. Use its actual recorded SHA; do not invent one here. Stop on mismatch;
no reset, clean, stash, merge, rebase or cherry-pick to manufacture it.

2. Inspect actual interfaces and classify work before modifying files.
Classification: implementation/qualification/documentation, limited to L7.
Read core/llm/{contracts,assistance,workflows,ipython,prompts,prompt_manifest,
generate_prompt_projection,state,profiles,config,client,rag,context,cache,
ai_helper,__init__}.py and relevant provider adapters; actual GUI Assistant,
source freshness, worker/presentation and shared-state control code and tests.
Read experiments/tests/Using_llms.ipynb with notebook-aware tools, not live state.

Preserve AssistanceService and WorkflowService as the shared backend. Native API:
NativeAssistant.request/prepare/prepare_workflow/prepare_index/prepare_query,
review, authorize, execute, cancel/reset, selections and result. Native workflows
require trusted host ownership/source and a read-only consistency callback.
Magics: %pyxllm prepare/preview/send/result/selections/cancel/reset and %%pyxllm
preparation, explicit registration, no namespace expansion. RAG has three separate
consents. Cache hits require authorization; identical payloads after reset do not
revive old native consent. Legacy APIs are compatibility-only, not V1 policy.
B/Jupyter AI is optional/deferred; do not silently enable the historical beta.

Scientific DSL, bindings, units/time, solver/ZOH/state-jump, metrics/datasets,
Modelica/FMU/R/PKNCA remain unchanged. No automatic Apply/write/execute, tools,
MCP, agent, kernel/shell, source import or simulation from a result. Preserve L5
candidate/diff/hash/validation and notebook restrictions, L4-R1 callback and
retained-card stale-source behavior. Do not reopen accepted earlier phases absent
a demonstrated regression. Bound corrections to actual L7 qualification defects.

3. Mandatory final help and distribution gates.
PACKAGED PYXCYBSIM HELP UPDATED AND ACCEPTED
D1 PORTABLE + D2 INSTALLER UPDATED AND ACCEPTED

Inspect actual help index/resources and build/packaging authority before selecting
editable files. Read packaging/build_portable.py,
packaging/pyxcybsim_workbench.iss, packaging/clean_host_acceptance.py,
packaging/verify_payload_equivalence.py, tools/agent/freeze_portable_candidate.py,
tools/agent/license_audit.py, pyproject.toml, om_env.yml, om_ml.yml,
THIRD_PARTY_NOTICES.md, INSTALL-TOOLCHAINS.md and relevant distribution docs/tests.
Inspect current help/options; do not invent flags, artifact paths or checks.

Update final product help for actual L0–L6 functionality: Assistant panel and
layout/session behavior, direct questions, Standard/Advanced ownership/workflows,
candidates/diff/validation/freshness limits, native Python/IPython instructions,
profiles/personas/project/custom system/context/RAG, staged consent/egress/cache,
credentials/state, cancellation/reset, optional integrations and runtime prerequisites.
No source checkout, Conda or tools/agent is an installed operational prerequisite.
Prove help index -> packaged files -> wheel/D1 -> D2 -> Help UI correspondence.

Before any new dependency/version/payload selection, record exact component,
A–E class, purpose/necessity/disposition, licence/notices, direct/transitive/native
closure, size, om_env effect, D1/D2 consequence and why current selection is
insufficient. Preserve existing llm-native boundary; broad llm/all extras never
become shipping requirements implicitly. C external runtimes and D services stay
external; E weights absent unless separately explicitly approved. No silent
model/runtime download or installer dependency resolution.

Audit exact shipped versions/files/artifact identities, licences and notices,
transitive/native/vendored closure, applicable copyleft/source/replaceability
obligations and size. Historical environment metadata is insufficient. Use
LEGAL REVIEW REQUIRED only for actual interpretation obligations and name them.
Keep installation defaults replaceable and user/project state outside installation.

Build the accepted D1 payload from accepted final source/resources/dependencies;
record exact checksums/manifests and acceptance host. Rebuild D2 from those exact
D1 bytes and prove payload equivalence. No artificial .iss edit is needed if its
copying contract is already correct. Test actual D1 portable and D2 installed
Workbench, native Python/IPython, prompts/state and Help UI from alternate CWD and
Start Menu with no checkout/Conda. Use deterministic shipped fake support for
base acceptance independent of paid providers. Verify absent optional SDK/runtime
behavior. Prove upgrade preserves custom state/privacy/references and uninstall
removes only the installation; explicit scoped deletion remains separate.
Do not treat static packaging tests as actual product acceptance.

4. Preserve outstanding real-route qualification obligations.
The L6 preflight found no selected valid profile; no real route was executed.
Final §11 still requires real evidence for at least one local generation route,
one local embedding route, one cloud generation route, one cloud embedding route
and one hybrid end-to-end route. Reusing qualified adapters/models is permitted;
all vendor combinations are not required. Fake tests/SDK imports/credential
presence/loopback addresses cannot replace this evidence.

For every real call first inspect current preflight behavior and run:
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py llm
Pass is necessary, not runtime qualification. Require exact provider/model,
purpose, bounded scope and egress authorization for paid/cloud calls; do not
send because credentials exist. Use already available local runtimes/models
only under documented trust and scope. Stop the affected route on unavailable
runtime/model/authorization; no unapproved downloads or fabricated qualification.

Record provider, adapter/version, runtime, endpoint/locality and trust, model/
revision if available, generation/embedding capability, command/date/time,
result/log, usage/cost or explicitly unknown. Use SUPPORTED AND QUALIFIED,
SUPPORTED BUT OPTIONAL, EXPERIMENTAL, NOT SHIPPED, DEFERRED accurately.
Distinguish FAKE/STATIC, SAVED NOTEBOOK, LOCAL RUNTIME, CLOUD RUNTIME,
MANUAL INTERFACE and PACKAGED PRODUCT. Missing mandatory real evidence blocks
final CODE-READINESS even when deterministic tests pass.

5. Validation and failure discipline.
Verify core import origin first and run env_check in om_env. Use install_editable
only for genuine origin correction; no sys.path/PYTHONPATH/reload hacks.
Use canonical monitored wrappers, progress/log review and bounded timeouts.
Before correcting failures classify environment/import, permissions, stale test/API,
missing dependency/runtime/model, provider/auth/quota/network, production,
notebook portability or scientific issue. Do not patch science to fix tooling.

Enumerate actual tests/test_llm_*.py and GUI/native/provider/runtime/packaging
regressions; run narrow fixes first, then required focal sets and full sandbox:
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths <actual enumerated focal paths> --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox
Include tests/test_llm_ipython.py, tests/test_llm_legacy.py,
tests/test_llm_profiles.py, shared core/GUI LLM tests, tests/test_runtime_detection.py,
tests/test_d2_installer_contract.py, actual portable/distribution tests and
license-audit tests if tooling changes. Never invent paths; inspect the inventory.
Run exact current canonical packaging/audit/installed acceptance tools discovered
above, and record child exits/artifact hashes. Developer tests alone are insufficient.

For any changed notebook, inspect and run portability checks; saved execution only
with explicit kernel/runtime/destination/disclosure authorization, preferably a
separate output copy. Never execute old secret-printing cells or hand-edit outputs.
Ruff exact changed Python through run_monitored; projection --check, regenerate
only from authoring declarations when changed; notes lifecycle; git diff --check;
empty staging/status. Record every command/exit/log, warnings, skips and evidence
limits. Manual acceptance requires author execution/acceptance, never inference.

6. Close L7 only and stop.
Update this roadmap with exact changed/inspected files, preserved contracts,
help and D1/D2 artifact identity chain, dependency/licence/state decisions,
validation/runtime matrix, failure history and every §11 ledger entry.
Report TECHNICAL PASS only if every required gate is evidenced. Otherwise name
outstanding requirements and retain CODE-READINESS NOT SATISFIED. Do not waive
missing real routes, help or D1/D2 by optional skip/fake success.
Only with complete evidence report:
LLM CODE-READINESS — TECHNICAL PASS / AUTHOR REVIEW PENDING.
Do not declare author approval. Book Phase 10 remains BLOCKED / NOT STARTED until
explicit code-readiness author approval and its separate execution authorization.
Leave changes unstaged unless separately authorized. Do not commit/push. STOP.
```

## 33. L6 independent acceptance, author approval and publication authority

Date: 2026-10-06. The author explicitly accepts the independent conclusion
**L6 TECHNICAL / ARCHITECTURE REVIEW PASS**, approves L6 as complete, and records
**L6-R1 NOT REQUIRED**. The independent reviewer reran 564 native/shared tests
(PASS) and inspected the accepted 111 Workbench and 32 legacy/state regressions,
Ruff, projection, notebook inspection/portability and lifecycle evidence (PASS).
These are accepted review evidence, not newly executed publication campaigns.
The implementation closeout and earlier FAIL/R1 histories remain preserved;
§31's review-pending status is historical and is superseded by this approval.

Classification: documentation/lifecycle and publication only, in the LLM
assistance/tooling layer. This roadmap owns approval and transition authority.
Only its approval record is edited; the reviewed native module, tests and notebook
are frozen. No generated resources or dependency declarations are changed.

### Accepted implementation semantics

- Native Python uses the shared backend; native IPython uses `%pyxllm` and
  `%%pyxllm`. Preparation/immutable preview is separate from authorized execution.
- There is no ambient namespace, CWD or history capture. Cell content is data,
  never automatically evaluated or executed.
- L5 workflows reuse `WorkflowService`; staged RAG authorization remains intact.
  Cancellation/reset and late-result protection are preserved.
- `ai_helper.py` remains compatibility-only. Intended `Using_llms.ipynb` examples
  no longer print credentials or use stale interfaces.
- Jupyter AI is deferred and is not required by the mandatory native interface.
  No dependency declarations changed; scientific contracts remain unchanged.

### Frozen reviewed working bytes and publication scope

Before this approval edit, SHA-256 working-byte hashes were recorded:

| Path | SHA-256 |
|---|---|
| `core/llm/ipython.py` | `94DA9372BF19BD884CC00CD8AFCD44B8B3429F6A72C0778C1745E88C4D7CF5C7` |
| `tests/test_llm_ipython.py` | `8854AD7183344DC69867716146EAA860909BA40619395068951C1103E5697288` |
| `experiments/tests/Using_llms.ipynb` | `FFD8E741AF398BC9E03C0258AD3CE4007F2A8BF3C34392E872ED4844F8FE731D` |

The exact publication scope is those three files plus this roadmap. Initial
`git fetch origin`, branch/ref/status/index checks and independent GitHub
`git ls-remote` confirmed branch `main`, empty staging, exactly these four
candidate paths, and HEAD/main/origin/main/GitHub live main all equal to
`3948e61b090982802e594a29e48d2097d45d113a`. This is the required sole parent.
The author authorizes one normal main publication with message
`Implement LLM V1 L6 native Python and IPython interface`.

Publication requires unchanged frozen hashes after this edit, all checks below
passing, exact four-path staging/commit, and a fresh remote/live baseline check
immediately before push. Any divergence stops publication without reconciliation.
The published commit identity, GitHub content verification and final clean
tree/index are recorded in the publication report and ignored operational
evidence; this commit cannot embed its own resulting SHA. No additional commit
is authorized merely to add that SHA here.

### Publication-only validation

The repository import-origin check passed (exit 0). Inspection and portability
passed (exit 0 each): 51 cells, zero saved errors/outputs or portability findings.
Projection passed (child exit 0), with log
`notes/agent-runs/2026-10-06/l6_publication_projection_check_162448.log`.
Inspection/portability and import-origin evidence is in the tool console.
Post-approval lifecycle, `git diff --check` and empty-index checks passed
(exit 0 each; console evidence). All three frozen hashes matched and status
contained exactly the four authorized candidate paths. Git's roadmap CRLF-to-LF
advisory is informational; no implementation bytes were changed.
Frozen hashes are retained in ignored operational evidence
`notes/agent-runs/2026-10-06/l6_publication_frozen_hashes.json`.

Exact publication checks (lifecycle and Git gates run after this approval edit):

```powershell
conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py experiments/tests/Using_llms.ipynb --cells --errors --large-outputs
conda run --no-capture-output -n om_env python tools/agent/check_notebook_portability.py experiments/tests/Using_llms.ipynb
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label l6_publication_projection_check --hard-timeout 120 -- python -m core.llm.generate_prompt_projection --source-root . --check
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
git diff --check
git diff --cached --exit-code
git status --short
```

### Qualification truth and binding transition gates

```text
REAL LOCAL PROVIDER QUALIFICATION — NOT PERFORMED
REAL CLOUD PROVIDER QUALIFICATION — NOT PERFORMED
REAL HYBRID QUALIFICATION — NOT PERFORMED
SAVED NOTEBOOK EXECUTION — NOT PERFORMED
JUPYTER AI — DEFERRED
```

L6 preflight found no valid selected profile and failed closed before any provider
probe. Deterministic/fake evidence is not real-runtime evidence. Local generation,
local embeddings, cloud generation, cloud embeddings and hybrid end-to-end
qualification with actual runtime/model identities remain outstanding for final
CODE-READINESS. No provider call or saved notebook execution is performed here.

**MANUAL GUI ACCEPTANCE — REQUIRED BEFORE L7 AUTHORIZATION / PENDING** is a
binding inter-phase gate. The author will perform the §31 Workbench/Assistant
checklist separately after publication. Every item remains PENDING; automated
Qt tests do not constitute manual acceptance. Even after this publication,
**L7 — NOT READY / NOT AUTHORIZED** remains binding until manual acceptance is
performed and accepted by the author. L7 still requires separate authorization.
Its saved §32 prompt retains **PACKAGED PYXCYBSIM HELP UPDATED AND ACCEPTED**,
**D1 PORTABLE + D2 INSTALLER UPDATED AND ACCEPTED**, and all unresolved real-route
requirements. Neither L7 nor Book Phase 10 is executed by this approval.

```text
L6 — PASS / COMPLETE / AUTHOR APPROVED
L6-R1 — NOT REQUIRED
L0 — PASS / COMPLETE / AUTHOR APPROVED
L1 — PASS / COMPLETE / AUTHOR APPROVED
L2 — PASS / COMPLETE / AUTHOR APPROVED
L3 — PASS / COMPLETE / AUTHOR APPROVED
L4 — PASS / COMPLETE / AUTHOR APPROVED
L5 — PASS / COMPLETE / AUTHOR APPROVED
REAL LOCAL/CLOUD/HYBRID QUALIFICATION — PENDING
MANUAL GUI ACCEPTANCE — REQUIRED BEFORE L7 AUTHORIZATION / PENDING
L7 — NOT READY / NOT AUTHORIZED
LLM CODE-READINESS — NOT SATISFIED
BOOK PHASE 10 — BLOCKED / NOT STARTED
```

## 34. L6-UX corrective product campaign — 2026-10-12

**Current UX1 decision (2026-10-13): PASS WITH FINDINGS / COMPLETE / AUTHOR APPROVED.**
The final author acceptance record at the end of this section closes UX1,
including UX1-R1 and the corrected floating-window z-order. Earlier failures,
review/smoke-pending statements and measurements below remain historical evidence.
The L6-UX campaign remains IN PROGRESS; overall LLM V1 product acceptance is NOT
SATISFIED. UX2, UX3 and L7 remain NOT AUTHORIZED.

This appended record governs the post-publication UX campaign; accepted L0–L6
and corrective FAIL/R1 histories above remain unchanged. Author-reported manual
smoke after L6 publication exercised real LOCAL/CLOUD/HYBRID routes, independent
RAG stages, L5 workflows and L6 native integration with broadly satisfactory
functionality and bounded findings. **Functional smoke: PASS WITH FINDINGS.**
This is author-reported evidence, not a new automated qualification of specific
provider/runtime/model identities. UX3 must reconcile that qualification ledger.

**Product/UX acceptance: NOT ACCEPTED. L6-UX: REQUIRED BEFORE L7.** The author
finds the frontend slow, hard to navigate and poorly organized for normal use.
Technical L0–L6 approval is not acceptance of that frontend. The historical §32
L7 prompt is additionally gated by completion and author acceptance of L6-UX.
L7 remains NOT READY / NOT AUTHORIZED; LLM CODE-READINESS remains NOT SATISFIED;
Book Phase 10 remains BLOCKED. Offscreen tests cannot close manual acceptance.

### Authority, boundary and phase plan

`ROADMAP_EXECUTION_MODE = stop_after_each_phase`; `MAX_PHASES_PER_RUN = 1`.
The author authorizes campaign definition and UX1 only, without staging,
commit or push. Sources of truth are this roadmap, the Qt source and existing
shared AssistanceService/WorkflowService. Logs and benchmark observations are
derived evidence under `notes/agent-runs/`; no generated module/projection edit.
Primary layer: Workbench presentation/lifecycle, with deterministic tests.
No scientific workflow prompt dominates this GUI-only change.

All increments preserve exact preview identity, stale-input rejection, staged
RAG consent, LOCAL/CLOUD/HYBRID egress policy, model/persona/prompt provenance,
candidate/hash-bound validation, retained-source freshness, declared source
ownership and Standard/Advanced boundaries. No second backend/client/cache/
profile resolver/state store, implicit history context, automatic source write,
tool/simulation execution, repository harvesting or hidden provider calls.
Settings/logs must contain no secrets. Scientific semantics and external-runtime
boundaries are unchanged. UX1 adds no dependencies, environment or packaging work.

| Increment / dependency | Objective and editable scope | Validation and acceptance | Risks / exclusions |
|---|---|---|---|
| **L6-UX1**, authorized now; accepted L6 baseline | Blocking structural usability: panel-group Assistant icon, native right dock/float/redock, Assistant-only layout persistence/migration, reusable safe wheel controls, measured bounded performance improvements. Edit `gui/pyxcybsim_workbench/main_window.py`, `widgets/llm_assist.py`, narrowly scoped Qt helper(s), worker only if needed, focal `tests/gui/` and this roadmap. | Canonical offscreen GUI/fake-provider and affected shared LLM regressions, lifecycle/cancellation/late delivery/freshness/ownership, persistence and old-state migration, intentional vs accidental control input; reproducible before/after performance; Ruff and diff/lifecycle checks. All UX1 criteria required; otherwise PARTIAL/FAIL. Independent review pending, never author-approved by executor. | Native dock transitions must not cancel/grant consent or duplicate panel/backend. Preserve other splitter settings. Timing is platform-sensitive; offscreen measurements do not establish desktop usability. No UX2 redesign, UX3 repair or L7. |
| **L6-UX2**, NOT AUTHORIZED; depends on reviewed UX1 and separate authorization | Chat-first Assistant; normal conversation separated from configuration; policy-bound profile/model/effort selection; persistent explicitly scoped conversation history; attachments/external files; reliable automatic prompt-family preparation with accessible manual/advanced alternatives; compact provider/activity/status; safe Markdown/math; one-action Send retaining underlying preview/authorization contracts; Advanced Review/Audit; context-budget and structured-output usability. Likely same widget/service/viewmodel and focused tests; shared code read-only unless a separately bounded contract extension is justified. | Canonical GUI/shared regression and adversarial rendering/privacy/history/consent tests; explicit interaction review and author-led usability evidence. Read current source and UX1 evidence before selecting exact new paths. | Automatic UI preparation is distinct from automatic provider execution. No silent cloud egress, implicit repository harvesting/source mutation, history submission or weakened authorization. No UX3/L7 by continuation. |
| **L6-UX3**, NOT AUTHORIZED; depends on reviewed UX2 and separate authorization | Integration/final acceptance: reproduce reported `%%pyxllm` failure through real IPython/Jupyter parser path; diagnose real-provider workflows including `phi4-mini` structured JSON limits; explicit compatibility/dependency audit of historical Jupyter AI beta before any decision; update tests/docs/guidance; final regression and renewed author-led usability acceptance; reconcile real-provider qualification. Candidate paths: `core/llm/ipython.py`, native/workflow diagnostics tests, canonical user guidance and this roadmap, after reproduction. | Actual parser execution beyond synthetic tests; scoped fake and separately authorized real-provider evidence, runtime/model identities; manual acceptance recorded independently; dependency decisions explicit. | No inferred paid API permission, dependency change or beta qualification. Preserve L7 **PACKAGED PYXCYBSIM HELP UPDATED AND ACCEPTED** and **D1 PORTABLE + D2 INSTALLER UPDATED AND ACCEPTED** gates; no L7 execution. |

Read-only context for UX1: `core/llm/{assistance,workflows,client,contracts,state}.py`,
Workbench assistance service/viewmodel, settings/docking/layout/theme/source
ownership helpers, existing GUI and shared LLM tests, licensing/distribution
policy, canonical wrappers and accepted roadmap records. No shared API changes
are planned. New Qt helpers remain lazily imported with the optional GUI runtime.

Separate **Workbench UX backlog**, owned by a future Workbench shell/editor
campaign and its maintainer, requiring separate author prioritization: global
panel state/geometry outside Assistant; command/panel-button styling; Light/Dark
variants and mockups; notebook width, cell insertion and editing UX. These are
not delegated to the LLM backend or included in UX1.

### UX1 implementation handoff (authorized by the present task only)

Read AGENTS.md, canonical instructions/operational guide, documentation lifecycle,
licensing/distribution policy and `.github/prompts/{action-plan-roadmap,
action-execute-roadmap-phases,module-create-python,module-extend-python}.prompt.md`.
Verify fetch, refs, working/index state and om_env import origin. Preserve user
files. Implement only §34 UX1: replace the Assistant-only outer splitter with a
native right-side QDockWidget owning one persistent panel; one icon toggle after
existing panel controls, accessible keyboard action; distinguish explicit hiding
and cancellation from dock transitions. Use existing QSettings with an
Assistant-only versioned namespace and bounded legacy splitter-width migration.
Measure hidden/idle/cards/active and available dock/float cases before optimizing;
prefer active-job polling and event-driven selection invalidation. Preserve
bounded source freshness and worker teardown. Add reusable safe-wheel controls
and focal tests proving intentional interactions still work. Do not implement
UX2/UX3/L7, change dependencies, stage, commit or push. Record exact commands,
logs, measurements, limits and proposed UX2 continuation here, then STOP.

Validation uses `conda run --no-capture-output -n om_env python
tools/agent/run_tests.py --scope sandbox --paths <verified focal paths>
--timeout 1800`; affected shared LLM tests use the same wrapper. Static checks
use `tools/agent/run_monitored.py` for Ruff; run `check_notes_lifecycle.py` and
`git diff --check`. Concrete paths/results follow in the implementation record.

### UX1 implementation record — 2026-10-12

**L6-UX1 — IMPLEMENTED AND VALIDATED / INDEPENDENT REVIEW PENDING.** This
statement covers the bounded technical criteria and measurements below, not
author approval, overall desktop responsiveness or manual product acceptance.
This is the historical implementation submission: subsequent independent review
failed it for the MAJOR geometry defect and two MINOR presentation findings.
The corrective submission and current review status are recorded below.

Initial repository: `main`; HEAD and fetched `origin/main` both
`74ce238ad42e187af86afe2754576cf708b5bb00`, matching the expected baseline.
`git fetch origin` exited 0; final `git ls-remote origin refs/heads/main` also
returned that SHA. Tracked tree and index were initially clean. Existing
untracked `artifacts/Doc1.txt` and `artifacts/Doc2.txt` were preserved, not read
as substitute source bundles. No reset/clean/stash/rebase/merge/discard occurred.
Python 3.12.13 resolves through `C:/DesarrolloyDatos/Areas/Working/Python/om_env/`
and both `core` and the Workbench main window resolve to this checkout;
PySide6 is 6.11.2. No editable-install correction was needed.

#### Architecture, ownership and interaction

- `QDockWidget` owns exactly one lazily created AssistancePanel and its existing
  WorkbenchAssistance/AssistanceService. Qt handles floating/redocking without
  manual reparenting or rebuilding. Only the redundant Assistant outer splitter
  is removed; the original three-pane root and inner splitter indexes/settings
  remain unchanged. The dock is restricted to the right area, so its persisted
  layout needs no global `QMainWindow.saveState` or other-panel restoration.
- The native `toggleViewAction` is the single visibility authority, exposed by
  one speech-bubble icon after the existing three panel controls. The icon is
  drawn using Qt and the palette, with no font, package or resource dependency.
  Accessible name: Assistant; tooltip explains hide/cancel; `Ctrl+Alt+A` toggles;
  the button is keyboard focusable. There is no menu-like Assistant entry.
- Drag/title-bar float, double-click redock, or the dock's **Dock / Undock
  Assistant** context action changes presentation only. Prepared identity,
  current consent, job, backend and visible session data survive. Opening,
  restoring, floating, redocking and passive selections call no provider.
- Icon hide, Escape within Assistant and title-bar close explicitly cancel and
  invalidate preview/egress consent, retaining cards and input text. New session
  additionally clears cards. Main-window close cancels after the existing dirty
  document confirmation. Standalone panels keep their prior hide-cancels default;
  the dock-owned panel opts out of transient `hideEvent` cancellation. Native
  presentation changes/minimization are not user cancellation or consent.
- The unchanged one-shot worker owns a shared cancellation token and a queue,
  never Qt widgets. The 20 ms result timer runs only for the current job and
  stops on completion/cancel/invalidation. Destruction cancels/detaches the job;
  uncooperative late work cannot update a dead/replaced panel. Provider deadlines
  and cancellation responsiveness are unchanged. Main-window dynamic-property
  events invalidate changed selected/active artifacts immediately while idle;
  active polling and Send retain defensive selection checks.
- Closed form combos ignore wheel events even when focused, allowing Qt to
  scroll the enclosing form. Open popup wheel handling remains native. Spinboxes
  also pass wheel scrolling through; typing, arrows and deliberate selection
  remain supported. One reusable opt-in Qt helper supplies the controls.
- Collapsed card sections retain plain immutable text until first expansion,
  then retain that editor on subsequent collapse/expand. Content remains plain
  text, never executable HTML. The 60-card cap and all source/candidate evidence
  remain. Freshness is still checked on delivery/show and every 5 seconds while
  visible, independently of execution polling, at most 60 snapshots and at most
  original source length + 1 characters per read. CREATE inspects existence
  only. These are count/size bounds, not a wall-time guarantee for slow storage;
  no directory scan or unbounded file read was introduced. Network-filesystem
  latency remains an unmeasured desktop risk, not a proven bottleneck or repair.

Assistant layout keys under existing `QSettings("PyxCybSim", "PyxCybSim
Workbench")`: `main_window/assistant_v1/{version,visible,floating,docked_width,
floating_geometry}`. Version is `1`. Last floating geometry survives a docked
restart, including hidden state; native restoreGeometry supplies screen handling.
Defaults are hidden, 440 px dock width (360 px minimum) and 480 x 720 floating.
Restored widths are bounded to a usable portion of the window. Without v1 state,
the old `assistant_visible` and `workbench_assistant_splitter` values are read;
a temporary empty splitter decodes its width. Legacy values remain untouched
for rollback, with no duplicate Assistant tree; subsequent saves use v1 only.
Other layout version, geometry, splitter and document-session keys are preserved.
There is no transcript, provider setting, payload, credential or new LLM state
store in these keys. This is a bounded layout migration, not global persistence.

#### Inspection and exact changed files

Inspected relevant sections on disk, not a whole-repository audit: AGENTS and
canonical instructions; operational, lifecycle and licensing/distribution guides;
four handoff prompts named above; roadmap L4–L6 accepted/corrective histories,
manual gate and L7 qualification/distribution requirements; `pyproject.toml`;
canonical `tools/agent/{run_tests,run_monitored}.py`; shared
`core/llm/{assistance,workflows,client,state}.py` boundaries; Workbench
`settings.py`, `docking.py`, `services/{llm_assist_service,workbench_config_service,
theme_service}.py`, `viewmodels/llm_assist.py`,
`widgets/llm_execution_worker.py`, main-window panel/layout/selection/close paths,
Assistant card/worker/freshness paths and relevant GUI/shared test inventory.

| Modified/new file | Purpose |
|---|---|
| `gui/pyxcybsim_workbench/main_window.py` | One icon/action, native dock integration, event-driven selection invalidation, isolated persistence wiring |
| `gui/pyxcybsim_workbench/widgets/llm_assist.py` | Presentation-aware hide policy, safe controls, active-job timer, lazy card editors |
| `gui/pyxcybsim_workbench/widgets/assistant_dock.py` (new) | Native dock lifecycle/size restoration, bounded legacy migration, Qt-drawn icon |
| `gui/pyxcybsim_workbench/widgets/safe_wheel.py` (new) | Reusable opt-in combo/spinbox policy, Qt remains optional at module import |
| `tests/gui/test_workbench_llm_ux1.py` (new) | 17 focal cases: placement, accessibility, migration/restart, one instance, active transitions, late work, consent, wheel/popup/keyboard, retained freshness, lazy text |
| `tests/gui/test_workbench_llm_ux1_performance.py` (new) | Reproducible bounded synthetic timing/instrumentation workload |
| `tests/gui/test_workbench_llm_workflows.py` | Existing acceptance tests follow native dock state and deliberately expand lazy details before inspecting them |
| `tests/gui/test_workbench_import_smoke.py` | New helper modules added to optional-GUI import coverage |
| `doc/pyxcybsim_llm_v1_roadmap.md` | Appended campaign, evidence and non-authorized continuation |

No shared service/worker/scientific/DSL/generated/notebook/prompt projection,
dependency, environment, packaging, installer or book source changed. A–E impact:
project-owned Qt source only; accepted Qt/stdlib suffice, with no new external
service/runtime/model qualification. Future D1/D2 compatibility is architectural;
actual artifact acceptance still belongs to L7.

#### Performance evidence and limits

Windows 11 build 26300, Python 3.12.13, PySide6 6.11.2, `om_env`, Qt offscreen,
isolated temporary project/settings and fake backend. Identical workload before
and after: 1 second idle observation, then 80 alternating main-window
move/resize operations with event drains; 60 cards x 8 sections x 8,050 characters.
Floating cases resize both windows, so their costs are not directly comparable
to the single-window docked cost. Active work waits on a controlled thread event;
it measures dispatch/layout overhead, not real-provider throughput.

Baseline log: `pytest_sandbox_tests_gui_test_workbench_llm_ux1_performance.py_204203.log`.
Final isolated log: `pytest_sandbox_tests_gui_test_workbench_llm_ux1_performance.py_205027.log`.
Both are under `notes/agent-runs/2026-10-12/`, child exit 0 / one test passed.
The baseline was measured before production edits. The final isolated replay
avoids concurrent shared-regression load; the broader suite's timings are not
used as the final comparison.

| Case | Idle execution ticks/s before → after | Resize median ms before → after | Resize p95 ms before → after |
|---|---|---|---|
| Hidden (panel already instantiated) | 50 → 0 | 5.70 → 5.29 | 6.51 → 5.83 |
| Visible, empty, idle | 49 → 0 | 6.99 → 7.27 | 7.97 → 7.71 |
| Visible, 60 cards | 49 → 0 | 8.42 → 8.49 | 8.87 → 9.38 |
| Active, 60 cards | 50 → 51 | 8.38 → 8.54 | 8.88 → 9.18 |
| Floating, 60 cards | unavailable → 0 | unavailable → 12.99 | unavailable → 13.59 |
| Floating, active | unavailable → 49 | unavailable → 13.17 | unavailable → 14.30 |

Card construction plus event drain: **399.96 → 182.37 ms**. Editors:
**489 → 69**; QWidget descendants: **3,674 → 1,634**. The intermediate isolated
run measured 311.51 ms card creation, showing timing variability; editor/timer
counts are deterministic improvements. Idle process CPU samples were 0 or
15.62 ms per second (Windows process-time resolution), insufficient for a
precise CPU-saving claim. No provider deadline or cancellation delay was relaxed.

**Unresolved:** no convincing docked movement/resize speedup is demonstrated;
card-heavy p95 rose 0.51 ms in the final comparison. This is explicitly retained,
not described as resolution of the author's overall responsiveness complaint.
Nested forms, visible text layout, real compositor/DPI and slow-storage freshness
costs need desktop profiling if the symptom remains. Synthetic cards do not
measure the five-second file-freshness workload; its existing bounded behavior
and correctness were replayed separately by R1 regressions. No speculative
global layout rewrite or provider-policy change was made to improve timings.
An actual offscreen Workbench raster was saved and inspected at
`notes/agent-runs/2026-10-12/ux1_assistant_offscreen.png`; controls and dock are
present, but this is not human usability acceptance.

#### Exact saved-file validation

All logs below are retained operational evidence in `notes/agent-runs/2026-10-12/`.
Child/wrapper exit code is authoritative (Conda/PowerShell sometimes returns 0
for the shell despite a reported child failure). No paid cloud API, model
download/install, real-provider qualification or external scientific runtime ran.

Preflight commands (exit 0 each, terminal evidence):

```powershell
git fetch origin
git branch --show-current
git rev-parse HEAD
git rev-parse origin/main
git remote -v
git diff --stat
git diff --cached --stat
git status --porcelain=v1 --untracked-files=all
conda run --no-capture-output -n om_env python -c "import sys, core, gui.pyxcybsim_workbench.main_window as m, PySide6; print(sys.executable); print(core.__file__); print(m.__file__); print(PySide6.__version__)"
conda run --no-capture-output -n om_env python tools/agent/env_check.py
```

Final regression commands (exit 0 each):

```powershell
$env:PYXCYBSIM_L5_SCREENSHOT = Join-Path (Get-Location) 'notes/agent-runs/2026-10-12/ux1_assistant_offscreen.png'
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_ux1.py tests/gui/test_workbench_llm_ux1_performance.py tests/gui/test_workbench_llm_workflows.py tests/gui/test_workbench_llm_execution.py tests/gui/test_workbench_llm_prompt_assembly.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_detach_mode_policy.py tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_settings.py --timeout 300 -- -- -k 'not notebook_session_survives_document_presentation_mode_switch'
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_workflows.py tests/test_llm_assistance.py tests/test_llm_contracts.py tests/test_llm_client.py tests/test_llm_cache.py tests/test_llm_context.py tests/test_llm_rag.py tests/test_llm_ipython.py tests/test_llm_profiles.py tests/test_llm_prompts.py tests/test_llm_providers.py tests/test_llm_legacy.py --basetemp .pytest_tmp_ux1_shared --timeout 300
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_ux1_performance.py --timeout 180
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux1_ruff_final --hard-timeout 120 -- python -m ruff check gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/widgets/llm_assist.py gui/pyxcybsim_workbench/widgets/assistant_dock.py gui/pyxcybsim_workbench/widgets/safe_wheel.py tests/gui/test_workbench_llm_workflows.py tests/gui/test_workbench_llm_ux1.py tests/gui/test_workbench_llm_ux1_performance.py tests/gui/test_workbench_import_smoke.py
```

| Final check | Result / exit | Log |
|---|---|---|
| GUI/ownership/layout/worker/freshness regression | 207 passed, 1 deselected / 0 | `pytest_sandbox_tests_gui_test_workbench_llm_ux1.py_tests_gui_test_workbench_llm_ux1_performance.py_tests_gui_t_204928.log` |
| Shared L0–L6 fake/static/native regression | 647 passed / 0 | `pytest_sandbox_tests_test_llm_workflows.py_tests_test_llm_assistance.py_tests_test_llm_contracts.py_tests_test_204928.log` |
| Isolated final performance | 1 passed / 0 | `pytest_sandbox_tests_gui_test_workbench_llm_ux1_performance.py_205027.log` |
| Ruff, eight Python files | PASS / 0 | `ux1_ruff_final_204928.log` |

Evidence-classification correction after independent review: the explicitly deselected test is
`tests/gui/test_workbench_import_smoke.py::test_notebook_session_survives_document_presentation_mode_switch`,
which asserts `kernel_session is None` and does **not** launch a live kernel.
The included `test_notebook_run_cell_control_requires_advanced_mode` executes
code through a real Jupyter kernel, checks stdout/execution counts and saves the
temporary notebook. Thus the historical 207-test GUI run is mixed **offscreen
Qt / fake-provider / real-kernel** evidence, not exclusively fake/static.
Its command, counts and logs above are retained unchanged. Other existing import-smoke
tests emit the previously recorded `source_editor.py` destroyed-QObject callbacks
and IPKernelApp shutdown warning; suite exit is 0, not a clean-log claim. No
source-editor repair is included. No tests skipped due to missing Qt/runtime.
The real `%%pyxllm` parser-path investigation is deferred to UX3; passing existing
native tests here does not close that reported finding. Full sandbox, real
desktop usability, saved notebook execution, D1/D2 and packaged Help were not run.

Earlier validation is retained, with exact commands formed by prefix
`conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox`:

| Arguments after that prefix | Child result / exit | Log |
|---|---|---|
| `--paths tests/gui/test_workbench_llm_ux1_performance.py --timeout 180` | Baseline: 1 passed / 0 | `pytest_sandbox_tests_gui_test_workbench_llm_ux1_performance.py_204203.log` |
| `--paths tests/gui/test_workbench_llm_ux1_performance.py tests/gui/test_workbench_llm_execution.py --timeout 180` | 52 passed / 0 | `pytest_sandbox_tests_gui_test_workbench_llm_ux1_performance.py_tests_gui_test_workbench_llm_execution.py_204358.log` |
| `--paths tests/gui/test_workbench_llm_ux1.py tests/gui/test_workbench_llm_workflows.py --maxfail 5 --timeout 240` | 3 failed, 42 passed / 1 | `pytest_sandbox_tests_gui_test_workbench_llm_ux1.py_tests_gui_test_workbench_llm_workflows.py_204602.log` |
| `--paths tests/gui/test_workbench_llm_ux1.py --maxfail 3 --timeout 180` | 1 failed, 14 passed / 1 | `pytest_sandbox_tests_gui_test_workbench_llm_ux1.py_204654.log` |
| `--paths tests/gui/test_workbench_llm_ux1.py tests/gui/test_workbench_llm_ux1_performance.py --timeout 180` | 16 passed / 0 | `pytest_sandbox_tests_gui_test_workbench_llm_ux1.py_tests_gui_test_workbench_llm_ux1_performance.py_204733.log` |
| `--paths tests/gui/test_workbench_llm_ux1.py --timeout 180` | 17 passed / 0 | `pytest_sandbox_tests_gui_test_workbench_llm_ux1.py_204842.log` |

Failure classification: new test-fixture/Qt interaction assumptions, corrected
without weakening the behavior. Escape requires the tested window active after
floating transitions; wait for tree refresh before installing a synthetic
selection; reopened offscreen popups may replace their QWindow; wheel-scrolling
assertions require an overflowing popup instead of a four-item list. Final tests
prove actual parent scrolling, popup scrolling, mouse selection and keyboard
editing. Initial Ruff used the final command without `test_workbench_import_smoke.py`
and label `ux1_ruff`: exit 1, `ux1_ruff_204706.log`, one SIM105 style finding in the
new migration helper; replaced try/except/pass with `contextlib.suppress`.
There were no permission, missing-environment or scientific failures.

#### Closure and deferred acceptance

Durable decisions/evidence are merged here; raw logs/raster remain ignored under
`notes/agent-runs/`. No separate canonical handoff document was introduced.
BOOK_CANDIDATE: the future accepted Assistant workflow belongs to the PyxCybSim
LLM chapter only after code-readiness and separate Book Phase 10 authorization.
No book edit is authorized. Exact lifecycle/diff/index closure is recorded below.

Closure commands:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux1_notes_lifecycle --hard-timeout 120 -- python tools/agent/check_notes_lifecycle.py
git diff --check
git diff --cached --exit-code
git rev-parse HEAD main origin/main
git ls-remote origin refs/heads/main
git status --porcelain=v1 --untracked-files=all
```

Lifecycle PASS / child exit 0, `ux1_notes_lifecycle_205428.log`; Git checks exit
0 (console evidence), index empty, all three refs unchanged at the verified
baseline. Nine task files remain unstaged (five tracked modifications and four
new files), alongside the two preserved unrelated artifacts. No commit/push.
Cross-monitor/DPI restoration and native desktop drag/compositor behavior remain
manual checks; no installed D1/D2 compatibility claim is inferred from offscreen.

```text
L0–L6 — PASS / COMPLETE / AUTHOR APPROVED
L6-UX CAMPAIGN — DEFINED / AUTHOR REVIEW PENDING
L6-UX1 — IMPLEMENTED AND VALIDATED / INDEPENDENT REVIEW PENDING
L6-UX2 — NOT AUTHORIZED
L6-UX3 — NOT AUTHORIZED
MANUAL GUI PRODUCT ACCEPTANCE — NOT SATISFIED
L7 — NOT READY / NOT AUTHORIZED
LLM CODE-READINESS — NOT SATISFIED
BOOK PHASE 10 — BLOCKED
```

Execution stops at UX1. The proposed UX2 prompt below requires separate author
authorization and is not executed by this closeout.

### L6-UX1-R1 corrective submission — 2026-10-12

**L6-UX1-R1 — IMPLEMENTED AND VALIDATED / INDEPENDENT RE-REVIEW PENDING.**
Only the three author-supplied confirmed independent findings are corrected.
The original UX1 submission failed independent review; neither this submission
nor the previous offscreen evidence constitutes author acceptance. Independent
re-review is required before subsequent author-led manual desktop acceptance.

| Independent finding | Minimal corrective implementation |
|---|---|
| UX1-R1, MAJOR: persisted floating geometry `"garbage"` raises `TypeError` during startup | One `restore_floating_geometry()` method serves startup and subsequent undocking. Only nonempty `QByteArray`/`bytes`/`bytearray` data reaches Qt, normalized to `QByteArray`. Check Qt's boolean result; catch binding `TypeError`, `ValueError`, `RuntimeError`. On failure clear only the in-memory optional geometry, resize toward 480 × 720 within available screen dimensions and center the Assistant. Qt minimum sizes still apply. Valid geometry retains normal restoration. No settings deletion/reset; normal close saves actual Assistant geometry, preserving unrelated keys. |
| UX1-R2, MINOR: 22 × 18 button inherits generic padding incompatible with its 16 × 16 icon | Add `quick_toggle_assistant` to the existing compact panel-button selector in both QSS themes (`padding: 0`), with explicit 16 × 16 icon size. No global stylesheet redesign. |
| UX1-R3, MINOR: black raster icon does not follow Dark theme | Draw from the polished Assistant button's `ButtonText` palette rather than the main window's palette. Refresh the same action's icon at initial button creation and in the existing `_apply_workbench_config` theme path. No independent theme state/subsystem, new asset, font or dependency. |

Task classification: corrective implementation, GUI/Qt presentation and
Assistant-only persistence; canonical evidence authority remains this roadmap.
Instructions inspected: `AGENTS.md`, `.github/copilot-instructions.md`,
`doc/guia_operativa_agentes_pyxcybsim.md`, documentation lifecycle guidance and
the applicable module/roadmap execution prompts. Relevant source inspected:
Assistant dock, main-window layout/theme/control integration, Light/Dark QSS,
theme service/palette conventions, Assistant execution/card lifecycle and
existing UX1, execution, workflow, theme and import-smoke tests. The live-kernel
observation was verified against the actual notebook run-cell test above.

Initial state: existing local UX1 working tree on `main`, HEAD and `origin/main`
at `74ce238ad42e187af86afe2754576cf708b5bb00`, empty index. Five tracked paths
were modified (roadmap, main window, `llm_assist.py`, import-smoke and workflow
tests); six paths were untracked (both protected artifacts, dock/safe-wheel
helpers, UX1 functional/performance tests). No reset/clean/stash or publication.
The current local working tree, including those changes, was the implementation
source. Python 3.12.13 in `om_env`, PySide6 6.11.2; `core` and GUI imports resolve
to this checkout. No editable install or dependency change was needed.

Exactly six paths changed in this corrective run:

- `gui/pyxcybsim_workbench/widgets/assistant_dock.py`
- `gui/pyxcybsim_workbench/main_window.py`
- `gui/pyxcybsim_workbench/resources/styles/light.qss`
- `gui/pyxcybsim_workbench/resources/styles/dark.qss`
- `tests/gui/test_workbench_llm_ux1.py`
- `doc/pyxcybsim_llm_v1_roadmap.md` (section 34 only).

Twenty added parametrized regression cases cover malformed setting types, empty
and invalid bytes, startup versus later undocking, rejected/exceptional Qt
restoration, valid byte geometry across redocking, unrelated-setting retention,
and Light → Dark → Light icon pixels/palette and compact spacing. They assert
visible floating fallback intersects the screen, preserve action identity,
shortcut/tooltip/accessibility/checked state and single panel/backend identity,
and observe no provider calls during these passive operations. Existing tests
replay cancellation/late results/destruction, active docking transitions,
safe-wheel intent, retained-source freshness, source ownership, authorization
and CREATE/REFINE candidate reviewability.

The dock still owns the same lazily created Assistant. Native presentation
signals only restore dimensions; explicit hide/close cancellation semantics are
unchanged. Theme updates mutate only the existing action's icon. No scientific,
declarative, transport, packaging or generated-source changes. SHA-256 comparison
against the initial snapshot confirms unchanged `llm_assist.py`, `safe_wheel.py`,
workflow/import-smoke tests, performance test and `artifacts/Doc1.txt`/`Doc2.txt`.
The active-job-only timer, deferred card construction and bounded freshness
paths were not edited and their behavioral regressions pass. Geometry recovery
and icon refresh occur on presentation/theme events, not idle polling or paint/
resize loops. The historical benchmark values above are preserved, not claimed
as newly measured; no complete benchmark rerun was justified by these changes.

#### Corrective validation evidence

Logs are in `notes/agent-runs/2026-10-12/`. Reported child/wrapper exits below
take precedence over PowerShell's sometimes-zero outer process result.
Final tests are **offscreen Qt / fake-provider / static shared LLM** evidence;
no live Jupyter kernel, real provider, paid API or external scientific runtime
was executed in this corrective run. Real desktop usability is still untested.

Exact final commands:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux1_r1_environment --hard-timeout 120 -- python tools/agent/env_check.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_ux1.py tests/gui/test_workbench_llm_workflows.py tests/gui/test_workbench_llm_execution.py tests/gui/test_workbench_llm_prompt_assembly.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_detach_mode_policy.py tests/gui/test_workbench_theme_service.py --basetemp .pytest_tmp_ux1_r1_gui --timeout 240
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py --basetemp .pytest_tmp_ux1_r1_smoke --timeout 180 -- -- -k 'main_window_uses_stable_splitter_layout_and_floating_tools or main_window_startup_runs_no_external_runtime_probe or notebook_session_survives_document_presentation_mode_switch'
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_assistance.py tests/test_llm_workflows.py --basetemp .pytest_tmp_ux1_r1_shared --timeout 240
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux1_r1_ruff --hard-timeout 120 -- python -m ruff check gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/widgets/assistant_dock.py tests/gui/test_workbench_llm_ux1.py
```

| Final check | Result / child exit | Log |
|---|---|---|
| Environment/import-origin | PASS / 0 | `ux1_r1_environment_214948.log` |
| Focal GUI/LLM/theme regressions (37 UX1 cases included) | 199 passed / 0 | `pytest_sandbox_tests_gui_test_workbench_llm_ux1.py_tests_gui_test_workbench_llm_workflows.py_tests_gui_test_wo_214835.log` |
| Selected startup/presentation smoke | 3 passed, 29 deselected / 0 | `pytest_sandbox_tests_gui_test_workbench_import_smoke.py_214846.log` |
| Shared AssistanceService/WorkflowService regressions | 177 passed / 0 | `pytest_sandbox_tests_test_llm_assistance.py_tests_test_llm_workflows.py_214811.log` |
| Ruff, three changed Python files | PASS / 0 | `ux1_r1_ruff_214811.log` |

Final total: 379 passed, zero failed or skipped; 29 import-smoke tests intentionally
deselected, including the real-kernel run-cell test. The three-test smoke log
retains an existing `source_editor.py` destroyed-`QPlainTextEdit` callback after
passing tests (exit 0); this is not a clean-log claim or a corrective fix for
that separate historical defect. No full suite, notebook execution, UX3 parser
investigation, desktop/DPI/multiple-monitor, D1/D2 or packaged Help validation.

Development evidence is also retained. For the table below, prefix each argument
list with `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox`:

| Arguments | Result / child exit | Log |
|---|---|---|
| `--paths tests/gui/test_workbench_llm_ux1.py --maxfail 0 --timeout 180 -- -- -k r1_` | Pre-fix: 19 failed, 1 passed, 17 deselected / 1 | `pytest_sandbox_tests_gui_test_workbench_llm_ux1.py_214313.log` |
| `--paths tests/gui/test_workbench_llm_ux1.py --maxfail 3 --timeout 180` | 3 failed / 1 | `pytest_sandbox_tests_gui_test_workbench_llm_ux1.py_214610.log` |
| Same preceding arguments | 36 passed, 1 failed / 1 | `pytest_sandbox_tests_gui_test_workbench_llm_ux1.py_214626.log` |
| `--paths tests/gui/test_workbench_llm_ux1.py --timeout 180 -- -- -k r1_compact` | 1 failed, 36 deselected / 1 | `pytest_sandbox_tests_gui_test_workbench_llm_ux1.py_214658.log` |
| Same preceding arguments | 1 failed, 36 deselected / 1 | `pytest_sandbox_tests_gui_test_workbench_llm_ux1.py_214717.log` |
| Same preceding arguments | 1 passed, 36 deselected / 0 | `pytest_sandbox_tests_gui_test_workbench_llm_ux1.py_214736.log` |

Failure classifications: pre-fix production restoration/presentation defects,
plus initial test assumptions about a 420 px height below the Assistant minimum
and fully opaque antialiased pixels; corrected fixture height to 700 and checked
the visible raster footprint with premultiplied-pixel rounding tolerance. The
first implementation run exposed a misplaced `QSize` import (production
NameError), fixed within the correct function. Later icon-only failures were
test assumptions: rounding tolerance and Windows native size hints. Final
assertions compare actual compact style sizing to neighboring panel controls,
check the available content rectangle and explicit icon size, and compare theme
pixels to the button foreground rather than assuming platform size hints fit
the fixed height. These are not scientific/environment/permission failures.

One attempted GUI invocation failed in wrapper path validation before tests
(exit 1, no wrapper log): it used the seven focal GUI paths from the final
command plus `tests/gui/test_workbench_import_smoke.py::` node identifiers for
`test_main_window_uses_stable_splitter_layout_and_floating_tools`,
`test_main_window_startup_runs_no_external_runtime_probe` and
`test_notebook_session_survives_document_presentation_mode_switch`, with
`--basetemp .pytest_tmp_ux1_r1_gui --timeout 240`. `--paths` accepts filesystem
paths only. It was replaced with the two exact final commands above; no project
code was changed to accommodate the wrapper.

#### Corrective closure and remaining gates

Cross-monitor/DPI restoration and small-screen native minimum-size behavior,
actual rendered icon appearance and overall manual desktop usability remain
acceptance checks. The separate source-editor destruction callback is retained
as a known limitation. No optimization was reversed; no fresh desktop
performance or author-acceptance claim is made. Earlier L0–L6 acceptance and all
recorded benchmark/history evidence remain unchanged.

Final Git state differs from the initial inventory only by the two additional
tracked QSS modifications: seven tracked modified paths and the same six
untracked paths. The index is empty; all changes remain unstaged. HEAD/main/
origin/main remain at the baseline. Both protected artifacts are unchanged.
No stage, commit, push, reset or clean. Closure checks and logs follow below.

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux1_r1_notes_lifecycle --hard-timeout 120 -- python tools/agent/check_notes_lifecycle.py
git diff --check
git diff --cached --exit-code
git rev-parse HEAD main origin/main
git status --porcelain=v1 --untracked-files=all
```

Lifecycle PASS / exit 0, `ux1_r1_notes_lifecycle_215153.log`. Git checks exit 0
(console evidence); diff check reports only the existing roadmap CRLF-to-LF
normalization notice, not a whitespace error. Initial inventory/content hashes
are retained in ignored `ux1_r1_initial_state.json`; protected/untouched paths
were compared at closure with `Get-FileHash` (all match). No test failure remains
in the final focal commands; intermediate failures above are preserved.

```text
L0–L6 — PASS / COMPLETE / AUTHOR APPROVED
L6-UX CAMPAIGN — DEFINED / AUTHOR REVIEW PENDING
L6-UX1 original submission — INDEPENDENT REVIEW FAILED
L6-UX1-R1 — IMPLEMENTED AND VALIDATED / INDEPENDENT RE-REVIEW PENDING
L6-UX2 — NOT AUTHORIZED / NOT EXECUTED
L6-UX3 — NOT AUTHORIZED / NOT EXECUTED
MANUAL GUI PRODUCT ACCEPTANCE — NOT SATISFIED
L7 — NOT READY / NOT AUTHORIZED / NOT EXECUTED
LLM CODE-READINESS — NOT SATISFIED
BOOK PHASE 10 — BLOCKED
```

STOP after this corrective submission. The saved UX2 continuation prompt below
remains NOT AUTHORIZED and was not executed.

### UX1 author acceptance and floating-window follow-up — 2026-10-13

**L6-UX1 — PASS WITH FINDINGS / AUTHOR ACCEPTED.** The author confirms completed
implementation, independent technical review, corrective re-review and manual
Windows desktop smoke. Assistant functionality, docking/undocking, configuration
persistence and Light/Dark presentation are satisfactory. Desktop performance
and responsiveness are sufficiently fluid. This author-reported manual evidence
closes UX1 acceptance; previous independent technical evidence, original review
findings, corrections and measured performance limits remain unchanged above.
It does not imply whole-campaign acceptance or authorize UX2, UX3, L7 or Book
Phase 10. LLM CODE-READINESS remains NOT SATISFIED.

One non-blocking Assistant improvement is authorized in this follow-up:
ordinary floating-window z-order, allowing either Assistant or Workbench to
come forward when clicked. Its implementation and native Windows verification
are separate from the accepted UX1 baseline. Scope: existing dock/window
integration, focused tests and this section only; no second panel/backend,
source mutation, dependency or scientific change. Stop after this follow-up.

#### Floating-window diagnosis and bounded implementation

Inspected the current local dock, main-window close/action/layout integration,
Assistant hide/worker lifecycle, UX1 tests, workflow/execution/theme/ownership
tests and canonical wrappers. No additional GUI-specific AGENTS file was found.
Python 3.12.13 / PySide6 6.11.2 in `om_env` imports both `core` and the GUI from
this checkout. Repository instructions, operational/lifecycle guidance and the
applicable licensing and module/roadmap execution instructions were read.

Qt 6.11.2 creates a floating dock as `Qt.Tool` and retains its QWidget parent.
Changing to `Qt.Window` alone still leaves a parented top-level window with a
transient owner. On Windows, an owned HWND must remain above its owner; this
does not require `WindowStaysOnTopHint`. Qt's Windows platform maps
`QWindow.transientParent()` to the native owner. The diagnosis follows the
[Qt dock source](https://github.com/qt/qtbase/blob/v6.11.2/src/widgets/widgets/qdockwidget.cpp),
[Qt Windows source](https://github.com/qt/qtbase/blob/v6.11.2/src/plugins/platforms/windows/qwindowswindow.cpp),
[QWindow API](https://doc.qt.io/qt-6/qwindow.html#transientParent-prop) and
[Microsoft owned-window rules](https://learn.microsoft.com/en-us/windows/win32/winmsg/window-features#owned-windows).
These are source/API evidence, not a new desktop stacking measurement.

`AssistantDock.configure_floating_window()` selects `Qt.Window`, removes the
topmost hint and clears only `windowHandle().transientParent()` using Qt's
public API. The Workbench remains the QWidget/QObject parent; the existing dock,
panel and backend are retained. No widget-tree reparenting, Win32 handle patch,
focus-stealing timer or forced foreground loop is introduced. A reentrancy guard
preserves geometry/visibility and suspends layout capture during flag changes.
Configuration runs on `topLevelChanged` and `showEvent`: Qt may reapply Tool
flags after a docking drag even when floating state does not change. Redocking
continues through Qt's normal dock layout.

The existing QAction is associated with both windows so `Ctrl+Alt+A` remains
available while the independent Assistant has focus; there is no second action
or state authority. After accepted Workbench close, existing shutdown and
settings save happen first, then the dock is hidden explicitly so no independent
window survives. The saved visible/floating state remains the user's pre-close
state. Dirty-document cancellation still precedes these operations. Independent
window minimization/task switching may differ from the previous tool palette;
the native checks below cover that deliberate presentation change.

Only four existing working-tree paths changed in this follow-up:

- `gui/pyxcybsim_workbench/widgets/assistant_dock.py`
- `gui/pyxcybsim_workbench/main_window.py`
- `tests/gui/test_workbench_llm_ux1.py`
- `doc/pyxcybsim_llm_v1_roadmap.md` (section 34 only).

No shared service, StateStore/profile, worker, source-editor, dependency,
scientific or packaging implementation changed. Conditional polling, deferred
cards, safe-wheel controls and bounded retained-source checks are preserved.
The accepted responsiveness report and earlier benchmark remain the performance
evidence; no new speedup or benchmark result is claimed for this event-only change.

#### Follow-up validation and exclusions

One new offscreen regression covers window type, absence of topmost/transient
ownership, unchanged QObject parent/panel/backend, typing and the shortcut in
both windows, repeated docking, hide/reopen, Qt-style flag reapplication, zero
passive provider calls and no floating window surviving Workbench close.
Existing restart tests additionally check the independent-window contract for
visible and hidden restored floating docks. The focal suite replays active
requests, cancellation/late delivery/destruction, geometry corruption handling,
Light/Dark behavior, freshness, ownership and CREATE/REFINE reviewability.

Exact commands, from the repository root:

```powershell
conda run --no-capture-output -n om_env python -c "import sys, core, gui.pyxcybsim_workbench.main_window as m, PySide6; print(sys.executable); print(core.__file__); print(m.__file__); print(PySide6.__version__)"
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_ux1.py --timeout 180 -- -- -k floating_window_ownership
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_ux1.py --maxfail 3 --timeout 180
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_ux1.py tests/gui/test_workbench_llm_execution.py tests/gui/test_workbench_llm_workflows.py tests/gui/test_workbench_llm_prompt_assembly.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_detach_mode_policy.py tests/gui/test_workbench_theme_service.py --basetemp .pytest_tmp_ux1_float --timeout 240
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py --basetemp .pytest_tmp_ux1_float_smoke --timeout 180 -- -- -k 'main_window_uses_stable_splitter_layout_and_floating_tools or main_window_startup_runs_no_external_runtime_probe'
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux1_float_ruff --hard-timeout 120 -- python -m ruff check gui/pyxcybsim_workbench/widgets/assistant_dock.py gui/pyxcybsim_workbench/main_window.py tests/gui/test_workbench_llm_ux1.py
```

All named logs below are under `notes/agent-runs/2026-10-13/`.
Child/wrapper exit codes are authoritative despite PowerShell sometimes returning
zero around a failed Conda command.

| Check | Result / child exit | Log |
|---|---|---|
| Interpreter/import origin | PASS / 0 | Console evidence |
| New test before implementation | 1 failed, 37 deselected / 1; expected `Tool` versus requested `Window` | `pytest_sandbox_tests_gui_test_workbench_llm_ux1.py_092650.log` |
| New test after implementation, initial fixture | 1 failed, 37 deselected / 1; cursor began before the draft, not at its end | `pytest_sandbox_tests_gui_test_workbench_llm_ux1.py_092730.log` |
| UX1 after explicit Ctrl+End in typing fixture | 38 passed / 0 | `pytest_sandbox_tests_gui_test_workbench_llm_ux1.py_092755.log` |
| Final GUI/Assistant/lifecycle regression | 200 passed / 0 | `pytest_sandbox_tests_gui_test_workbench_llm_ux1.py_tests_gui_test_workbench_llm_execution.py_tests_gui_test_wo_093007.log` |
| Selected Workbench startup/layout | 2 passed, 30 deselected / 0 | `pytest_sandbox_tests_gui_test_workbench_import_smoke.py_093136.log` |
| Ruff, three changed Python files | PASS / 0 | `ux1_float_ruff_093007.log` |

Final focal validation: **202 passed, zero failures/skips, 30 intentionally
deselected**. The two earlier failures are respectively the expected baseline
behavior and a test cursor-position assumption, not environment/scientific
failures. Evidence is offscreen Qt, fake providers and static inspection. No
live Jupyter kernel, real provider, external scientific runtime, full suite,
native Windows z-order automation, packaging or new performance benchmark ran.
The existing real-kernel classification correction above remains intact.

#### Native Windows confirmation required for this improvement

The floating-window follow-up is **IMPLEMENTED / OFFSCREEN VALIDATED / NATIVE
WINDOWS AUTHOR CONFIRMATION PENDING**, independently of UX1's accepted status.
Offscreen flags and transient-parent assertions cannot prove actual HWND
stacking, foreground activation, taskbar behavior or native frame dragging.
Before accepting this specific behavior, the author must confirm:

1. With overlapping windows, clicking Assistant brings it forward; clicking
   Workbench lets Workbench obscure it; clicking the exposed Assistant brings
   it forward again, with normal focus and typing.
2. Native drag/title-bar and context-action undock/redock remain reliable;
   `Ctrl+Alt+A` and Escape still work after repeated transitions.
3. Hide/reopen, restart geometry (including native frame/DPI), floating state,
   taskbar/Alt+Tab and minimize/restore behave acceptably for an independent
   window; no orphan Assistant remains after closing Workbench.

#### WB-QT-TEARDOWN-01 — separate historical Workbench backlog

- Component: `gui/pyxcybsim_workbench/widgets/source_editor.py`.
- Symptom: a teardown callback accesses an editor after its underlying QObject
  has been destroyed, raising `RuntimeError` (deleted `QPlainTextEdit`).
- Evidence: the author/reviewer reports that the diagnostic predates UX1 and
  was reproduced during independent review. It also appears in retained UX1
  and corrective smoke logs, including
  `notes/agent-runs/2026-10-12/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_214846.log`.
- Classification: historical pre-existing defect; no demonstrated causal
  relationship with UX1; not a blocker for UX1 acceptance.
- Ownership: Workbench source-editor/Qt lifecycle maintainer, in a separately
  authorized investigation. Reproduce callback/signal lifetime ordering and
  add a focused teardown regression before choosing a repair.
- Status: OPEN / SEPARATE SCOPE REQUIRED. `source_editor.py` is read-only during
  this follow-up. This backlog item is not part of UX2/UX3 implementation.

#### Follow-up repository closure

Initial and final state: `main`, HEAD/main/origin/main all
`74ce238ad42e187af86afe2754576cf708b5bb00`; empty index; seven tracked modified
paths and six untracked paths. The inventory is identical before/after:

```text
 M doc/pyxcybsim_llm_v1_roadmap.md
 M gui/pyxcybsim_workbench/main_window.py
 M gui/pyxcybsim_workbench/resources/styles/dark.qss
 M gui/pyxcybsim_workbench/resources/styles/light.qss
 M gui/pyxcybsim_workbench/widgets/llm_assist.py
 M tests/gui/test_workbench_import_smoke.py
 M tests/gui/test_workbench_llm_workflows.py
?? artifacts/Doc1.txt
?? artifacts/Doc2.txt
?? gui/pyxcybsim_workbench/widgets/assistant_dock.py
?? gui/pyxcybsim_workbench/widgets/safe_wheel.py
?? tests/gui/test_workbench_llm_ux1.py
?? tests/gui/test_workbench_llm_ux1_performance.py
```

SHA-256 comparison confirms that only the four follow-up paths listed above
changed during this run. `source_editor.py`, both protected artifacts and all
other pre-existing work are unchanged. Initial/final inventories and comparison
are retained as operational evidence in
`notes/agent-runs/2026-10-13/ux1_float_{initial,final}_state.json`.

Closure commands:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux1_float_notes_lifecycle --hard-timeout 120 -- python tools/agent/check_notes_lifecycle.py
git diff --check
git diff --cached --exit-code
git rev-parse HEAD main origin/main
git status --porcelain=v1 --untracked-files=all
```

Lifecycle PASS / exit 0, `ux1_float_notes_lifecycle_093407.log` in the same log
directory. Git checks exit 0 (console evidence); the roadmap's existing
CRLF-to-LF notice is not a whitespace failure. No stage, commit, push, reset or
clean occurred. Durable decisions/evidence are recorded here; raw logs remain
operational evidence. No book edit or new execution authority was introduced.

```text
L6-UX1 — PASS WITH FINDINGS / AUTHOR ACCEPTED
FLOATING-WINDOW FOLLOW-UP — IMPLEMENTED / OFFSCREEN VALIDATED / NATIVE WINDOWS AUTHOR CONFIRMATION PENDING
WB-QT-TEARDOWN-01 — OPEN / HISTORICAL / NON-BLOCKING / SEPARATE SCOPE REQUIRED
L6-UX2 — NOT AUTHORIZED / NOT EXECUTED
L6-UX3 — NOT AUTHORIZED / NOT EXECUTED
L7 — NOT READY / NOT AUTHORIZED / NOT EXECUTED
LLM CODE-READINESS — NOT SATISFIED
BOOK PHASE 10 — BLOCKED
```

STOP after this follow-up. The saved UX2 continuation remains NOT AUTHORIZED;
any further phase needs separate explicit author authorization.

### Floating z-order native failure and corrective investigation — 2026-10-13

The author reports that the preceding floating-window correction **FAILED native
Windows manual acceptance**: clicking Workbench still leaves the overlapping
Assistant above it. The previous offscreen PASS and implementation record remain
historical evidence, not proof of native success. **L6-UX1 — PASS WITH FINDINGS /
AUTHOR ACCEPTED** is preserved; this non-blocking follow-up has its own acceptance.
Classification: native-window debugging, bounded GUI implementation and roadmap
evidence. No UX2, UX3 or L7 work is authorized or executed.

#### Phase A: native reproduction and established cause

Used the current local working tree on `main`, HEAD/main/origin/main
`74ce238ad42e187af86afe2754576cf708b5bb00`, empty index; preserved the seven
tracked modifications and six untracked files inventoried in the preceding
closure. Read current instructions, operational/lifecycle guidance, this campaign,
the dock and main-window integration, Assistant execution/lifecycle/persistence
tests and canonical wrappers. No generated, scientific or service layer changes.

Added `tools/agent/diagnose_assistant_windows.py`, run through `run_monitored.py`.
It opens the actual Workbench with an isolated temporary project, QSettings and
StateStore; its provider factory raises if called. It records imported source
paths/SHA-256, Python executable, Qt version, QWidget parents, floating state,
Qt/QWindow flags, transient parent, existing HWND, `GW_OWNER`, native styles,
foreground HWND and relative front-to-back order. Observation uses
`internalWinId()`, never the handle-creating `winId()`. Event snapshots include
show/hide, WinIdChange, parent changes and activation/deactivation. The native
activation stimulus is `SetForegroundWindow`, confined to this diagnostic;
there are no native owner/style/z-order setters. Settings and providers remain
isolated and the diagnostic closes its own windows.

Environment: native Windows platform plugin, `om_env`, Python 3.12.13, PySide6
6.11.2. The running process imports `main_window.py` and `assistant_dock.py` from
this checkout, including the expected pre-correction helper hash
`9656e775f8af337b28a81886f4d32c6fb47c25e62f594ef27a8edc4ec65f2b5e`.
The initial helper snapshot and inventory are retained under the canonical log
directory as `ux1_zorder_before_assistant_dock.py` and
`ux1_zorder_initial_state.json`.

Native observations before modifying production code:

| Transition / probe | Observed result |
|---|---|
| Construction / first docked show | Initially neither HWND exists; showing Workbench creates its HWND, without forcing a dock HWND |
| First detach / floating show | Qt initially constructs an owned Tool window (`exstyle=0x180`), then the existing helper changes it to `Qt.Window` (`flags=0x3001`, `exstyle=0x100`) |
| Synchronous return / event-loop processing | Qt transient parent is `None`, but floating HWND 12519644 still has native owner 12061700 (Workbench); `WS_EX_TOPMOST=false` |
| Activate Workbench / Assistant / Workbench | All activation requests succeed and `GetForegroundWindow` changes correctly; Assistant nevertheless stays first in native z-order |
| Redock / second detach | Dock native handle is removed/re-established; the next floating HWND 12585180 reproduces the same stale owner and stacking failure |
| Reset transient parent to Workbench then `None`, after events | Qt properties change but `GW_OWNER` remains Workbench; delayed/repeated setter alone does not repair it |
| Clear transient parent while hidden, then show (diagnostic probe) | Native owner becomes 0; activating Workbench puts Workbench ahead of Assistant on both cycles |

Root cause: the previous helper called `setVisible(visible)` **before** clearing
the transient parent. Qt 6.11.2's `QWindow::setTransientParent` updates Qt state
and emits a signal; the Windows plugin synchronizes the HWND owner in its show
path. Clearing the property after mapping leaves a stale native owner. This
explains why the prior final-state offscreen assertions passed. The trace does
not show Qt changing the property back after the clear: the mismatch is already
present on synchronous return and persists through events. Handle re-creation
on later docking cycles repeats the faulty ordering. This is consistent with
[QWindow source](https://github.com/qt/qtbase/blob/v6.11.2/src/gui/kernel/qwindow.cpp),
[Windows show/owner source](https://github.com/qt/qtbase/blob/v6.11.2/src/plugins/platforms/windows/qwindowswindow.cpp)
and the [native owned-window rule](https://learn.microsoft.com/en-us/windows/win32/winmsg/window-features#owned-windows).
The measured cause is native ownership, not `WS_EX_TOPMOST` or an import-origin
problem.

#### Phases B/C: retain QDockWidget; correct presentation ordering

Selected **Option A** based on the successful pre-show Qt probe. Option B's
independent host would add panel-transfer, geometry and lifecycle machinery
without necessity: the existing dock demonstrably supports an unowned native
window. No second widget tree/backend or native production API is introduced.

The production correction only changes `AssistantDock.configure_floating_window`:
remember whether flags changed, let Qt apply `Qt.Window` and preserve geometry,
clear the transient parent, **then** restore visibility. Existing show-event and
top-level-change hooks, reentrancy/restoration guards, QObject parent, dock
layout, panel/backend and shutdown semantics remain intact. There is no new
timer, focus callback, raise/lower loop or extra production hide/show cycle.

Changed during this corrective task:

- `gui/pyxcybsim_workbench/widgets/assistant_dock.py`: pre-show ordering and rationale.
- `tests/gui/test_workbench_llm_ux1.py`: two parameterized first-show regressions
  (initially visible/hidden), observing `QWindow.visibleChanged` at presentation,
  through repeated undock/redock; hidden preparation stays hidden.
- `tools/agent/diagnose_assistant_windows.py`: native reproducer/checker, with
  optional visible/hidden floating-state restoration at startup.
- `doc/pyxcybsim_llm_v1_roadmap.md`: this section only.

`main_window.py`, StateStore/profiles, shared LLM services, worker/authorization
paths, styles, `source_editor.py` and all other pre-existing modifications are
unchanged in this corrective run. Existing tests preserve running jobs across
transitions, cancellation/late results/destruction, keyboard access, valid and
corrupt geometry handling, persistence/migration, themes, retained-card freshness
and CREATE/REFINE reviewability. Conditional polling, deferred card construction
and safe-wheel behavior are unchanged; no benchmark rerun or new performance
claim is warranted for this ordering-only correction.

#### Corrective validation ledger

All logs below are under `notes/agent-runs/2026-10-13/`. Commands run from the
repository root. Wrapper/child exit is authoritative (PowerShell can report 0
around failed Conda commands). Native diagnostic commands, in execution order:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux1_zorder_native_before --hard-timeout 90 -- python tools/agent/diagnose_assistant_windows.py
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux1_zorder_qt_reset_probe --hard-timeout 90 -- python tools/agent/diagnose_assistant_windows.py --probe-reset
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux1_zorder_qt_reshow_probe --hard-timeout 90 -- python tools/agent/diagnose_assistant_windows.py --probe-reshow
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux1_zorder_native_reordered --hard-timeout 90 -- python tools/agent/diagnose_assistant_windows.py
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux1_zorder_native_check --hard-timeout 90 -- python tools/agent/diagnose_assistant_windows.py --check
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux1_zorder_native_restore_visible --hard-timeout 90 -- python tools/agent/diagnose_assistant_windows.py --check --start-floating visible
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux1_zorder_native_restore_hidden --hard-timeout 90 -- python tools/agent/diagnose_assistant_windows.py --check --start-floating hidden
```

| Native run | Result / child exit | Log |
|---|---|---|
| Original correction | Functional failure reproduced / diagnostic completed 0 (observational, no native acceptance assertion) | `ux1_zorder_native_before_095836.log` |
| Reset after showing | Failure persists / diagnostic completed 0 | `ux1_zorder_qt_reset_probe_095916.log` |
| Pre-show Qt probe | Owner 0; Workbench can lead z-order / 0 | `ux1_zorder_qt_reshow_probe_100336.log` |
| Reordered production helper | Owner 0; activation/order alternate / 0 | `ux1_zorder_native_reordered_100434.log` |
| Final native assertions | PASS / 0 | `ux1_zorder_native_check_100942.log` |
| Restored floating visible | PASS / 0 | `ux1_zorder_native_restore_visible_101047.log` |
| Restored floating hidden then opened | PASS / 0 | `ux1_zorder_native_restore_hidden_101120.log` |

The three final native checks enforce owner 0, no topmost style, successful
foreground activation **and actual relative native z-order**, repeated
detach/redock, hide/show, Qt Tool-flag reapplication, one panel, zero provider
calls and no visible floating window after Workbench closes. Example final run:
main HWND 7343876, floating HWND 32834794; activating main yields `[main,
assistant]`, activating Assistant yields `[assistant, main]`. Later HWND
20252942 has the same independent behavior after redocking. Startup restoration
uses temporary settings; saved geometry round trips are separately tested
offscreen. Native checks are programmatic activation evidence, not mouse-click,
native-drag, screen/DPI or author usability acceptance.

Other exact validation commands:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux1_zorder_environment --hard-timeout 90 -- python tools/agent/env_check.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_ux1.py --basetemp .pytest_tmp_zorder_show --timeout 120 -- -- -k unowned_at_first_native_show
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_ux1.py --basetemp .pytest_tmp_zorder_negative --maxfail 0 --timeout 120 -- -- -k unowned_at_first_native_show
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_ux1.py tests/gui/test_workbench_llm_execution.py tests/gui/test_workbench_llm_workflows.py tests/gui/test_workbench_llm_prompt_assembly.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_detach_mode_policy.py tests/gui/test_workbench_settings.py --basetemp .pytest_tmp_zorder_gui --timeout 300
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py --basetemp .pytest_tmp_zorder_startup --timeout 120 -- -- -k 'main_window_uses_stable_splitter_layout_and_floating_tools or main_window_startup_runs_no_external_runtime_probe'
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux1_zorder_ruff --hard-timeout 90 -- python -m ruff check gui/pyxcybsim_workbench/widgets/assistant_dock.py tests/gui/test_workbench_llm_ux1.py tools/agent/diagnose_assistant_windows.py
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux1_zorder_ruff_final --hard-timeout 90 -- python -m ruff check gui/pyxcybsim_workbench/widgets/assistant_dock.py tests/gui/test_workbench_llm_ux1.py tools/agent/diagnose_assistant_windows.py
```

| Check | Result / child exit | Log |
|---|---|---|
| Environment/imports | PASS / 0 | `ux1_zorder_environment_100609.log`; running GUI source identities also in each native log |
| New regressions, correction present | 2 passed, 38 deselected / 0 | `pytest_sandbox_tests_gui_test_workbench_llm_ux1.py_100653.log` |
| Negative control: temporarily replay only the old ordering | 1 failed, 1 passed, 38 deselected / 1 (expected regression detected); correction reapplied immediately | `pytest_sandbox_tests_gui_test_workbench_llm_ux1.py_100729.log` |
| Final focal GUI/Assistant/lifecycle/persistence | 198 passed / 0 | `pytest_sandbox_tests_gui_test_workbench_llm_ux1.py_tests_gui_test_workbench_llm_execution.py_tests_gui_test_wo_100857.log` |
| Startup/layout | 2 passed, 30 deselected / 0 | `pytest_sandbox_tests_gui_test_workbench_import_smoke.py_101058.log` |
| Initial Ruff | 2 import-order findings in new diagnostic / 1, corrected locally | `ux1_zorder_ruff_100857.log` |
| Final Ruff | PASS / 0 | `ux1_zorder_ruff_final_101131.log` |

An initial invocation of the new-test command with only `-- -k` instead of
`-- -- -k` was consumed by Conda and stopped in wrapper argparse (exit 2; console
only, no tests/log created). Classification: command invocation, not production.
The negative-control failure is the confirmed presentation regression; the two
Ruff findings are static import ordering in the new tooling. Final focal total:
**200 passed, zero failures/skips, 30 intentionally deselected**. Evidence is
offscreen Qt/fake providers, static checks and the distinct native Windows
diagnostic. No live Jupyter kernel, real provider, scientific external runtime,
full suite, dependency install, packaging or benchmark execution occurred. The
earlier real-kernel evidence classification remains unchanged.

#### Native acceptance and repository closure

**NATIVE WINDOWS Z-ORDER ACCEPTANCE — PENDING AUTHOR SMOKE.** The corrected
native diagnostic no longer reproduces the failure, but actual mouse activation
and desktop docking still require the author to verify this source revision:

1. Fully restart Workbench from this checkout/`om_env`. Show Assistant and detach
   it, leaving the two windows overlapping with an exposed clickable area of each.
2. Click Assistant and type; click Workbench's exposed area and confirm it covers
   the overlapping Assistant; click the exposed Assistant again and confirm the
   reverse order and keyboard focus. Repeat in both Light and Dark themes.
3. Redock and detach using both the context action and native title-bar/drag
   interaction. Repeat the overlap/click test; exercise `Ctrl+Alt+A` and Escape,
   hide/reopen and normal typing without a provider request.
4. Move/resize, close/restart with Assistant floating visible and then floating
   hidden; confirm geometry/state, task switching/minimize/restore and DPI/multi-
   monitor behavior as applicable. Close Workbench with Assistant floating and
   confirm no orphan window remains. Cancel a dirty-document close if applicable
   and confirm both presentations stay usable.

Remaining limits: native activation tests require an interactive Windows session
and may be denied foreground access by the OS; they do not synthesize physical
clicks. Offscreen lifecycle/worker tests cannot establish desktop usability.
Re-run the native diagnostic after a Qt/platform change. `WB-QT-TEARDOWN-01`
remains **OPEN / DEFERRED / HISTORICAL / NON-BLOCKING / SEPARATE SCOPE REQUIRED**;
`source_editor.py` was not modified.

Initial Git inventory is the preceding follow-up's seven tracked modifications
and six untracked files. Final inventory preserves all of them and adds only
`?? tools/agent/diagnose_assistant_windows.py`; branch/HEAD remain unchanged and
the index is empty. SHA-256 verification and final inventory are retained in
`ux1_zorder_final_state.json`; only the three pre-existing paths listed above
(helper, test, roadmap) change, alongside the new diagnostic. Doc1/Doc2 and all
other pre-existing work remain intact. No stage, commit, push, reset or clean.
Raw logs/snapshots remain operational evidence; this roadmap carries the durable
decision and pending acceptance. No further phase is started.

Closure commands (all exit 0):

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux1_zorder_notes_lifecycle --hard-timeout 90 -- python tools/agent/check_notes_lifecycle.py
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux1_zorder_diff_check --hard-timeout 90 -- git diff --check
git diff --check
git diff --cached --exit-code
git rev-parse --abbrev-ref HEAD
git rev-parse HEAD main origin/main
git status --porcelain=v1 --untracked-files=all
```

Lifecycle log: `ux1_zorder_notes_lifecycle_101658.log`; whitespace log:
`ux1_zorder_diff_check_101657.log`. Final Git checks also have console evidence;
the roadmap's existing CRLF-to-LF notice is not a whitespace failure.

```text
L6-UX1 — PASS WITH FINDINGS / AUTHOR ACCEPTED
PREVIOUS FLOATING Z-ORDER CORRECTION — FAILED NATIVE AUTHOR SMOKE
FLOATING Z-ORDER CORRECTION — IMPLEMENTED / OFFSCREEN AND NATIVE DIAGNOSTIC VALIDATED
NATIVE WINDOWS Z-ORDER ACCEPTANCE — PENDING AUTHOR SMOKE
WB-QT-TEARDOWN-01 — OPEN / DEFERRED
L6-UX2 / L6-UX3 — NOT AUTHORIZED / NOT EXECUTED
L7 — NOT READY / NOT AUTHORIZED / NOT EXECUTED
LLM CODE-READINESS — NOT SATISFIED
BOOK PHASE 10 — BLOCKED
```

STOP after this corrective task; author smoke does not automatically authorize
another phase.

### Final UX1 author acceptance and closeout — 2026-10-13

**AUTHOR ACCEPTANCE: PASS. L6-UX1 — PASS WITH FINDINGS / COMPLETE / AUTHOR
APPROVED.** On October 13, 2026, the author reports completion of the final
native Windows desktop smoke after the floating Assistant z-order correction.
The Assistant behaves satisfactorily both docked and floating. Clicking
Workbench can bring it in front of the overlapping Assistant, and clicking
Assistant brings it back to the foreground. Overall Workbench/Assistant
interaction is sufficiently responsive, and the previously accepted UX1
functionality remains satisfactory. The author formally accepts the final UX1
implementation, including the floating-window correction and the previous
UX1-R1 corrective increment, whose independent technical review is complete.

This is author-reported native desktop acceptance, distinct from the retained
automated evidence. It closes the pending UX1/z-order author acceptance gates
in the historical submissions above. The failed original independent review,
corrective re-review evidence, failed first native z-order smoke, subsequent
diagnosis/correction, validation commands/results/logs and benchmark limitations
are preserved without rewriting their outcomes. Offscreen Qt, fake-provider,
real-kernel and native programmatic-activation evidence retain their original
classifications and limits; this closeout does not claim new test execution,
benchmark measurements, provider qualification or packaged D1/D2 acceptance.

`WB-QT-TEARDOWN-01 — OPEN / DEFERRED` remains the separate historical callback
defect involving a destroyed editor QObject in
`gui/pyxcybsim_workbench/widgets/source_editor.py`. It predates UX1, has no
demonstrated causal relationship with UX1 and is not a blocker for this author
acceptance. Its existing backlog evidence and separately scoped ownership remain
unchanged; no source-editor repair is authorized by this closeout.

UX1 acceptance is limited to this increment. It does not constitute acceptance
of the overall LLM V1 product or completion of the L6-UX campaign. The existing
UX2/UX3 scope, real-provider evidence reconciliation, L7 packaged Help and D1/D2
distribution acceptance gates, code-readiness and Book Phase 10 gates remain.

```text
L0–L6 — COMPLETE / AUTHOR APPROVED

L6-UX CAMPAIGN — IN PROGRESS

L6-UX1 — PASS WITH FINDINGS / COMPLETE / AUTHOR APPROVED
L6-UX1-R1 — COMPLETE / TECHNICALLY REVIEWED
L6-UX1 FLOATING Z-ORDER — PASS / AUTHOR ACCEPTED
L6-UX1 WINDOWS MANUAL SMOKE — PASS

WB-QT-TEARDOWN-01 — OPEN / DEFERRED

L6-UX2 — NOT AUTHORIZED / NOT STARTED
L6-UX3 — NOT AUTHORIZED / NOT STARTED

LLM V1 OVERALL PRODUCT ACCEPTANCE — NOT SATISFIED
L7 — NOT READY / NOT AUTHORIZED
LLM CODE-READINESS — NOT SATISFIED
BOOK PHASE 10 — BLOCKED
```

This task is documentation-only: section 34 is the sole editable artifact.
Implementation, tests, benchmarks, dependencies, scientific functionality and
the protected `artifacts/Doc1.txt` and `artifacts/Doc2.txt` are preserved. No
stage, commit or push. The next planned increment is **L6-UX2**, still **NOT
AUTHORIZED / NOT STARTED**; the saved continuation prompt is not authorization.
STOP after recording this acceptance; any next phase requires explicit author
authorization.

## 35. Proposed UX2 continuation prompt — NOT AUTHORIZED

This is saved continuation material, not permission to execute it. UX1 requires
independent review; the campaign requires author review. Separate explicit author
authorization is required before UX2, regardless of the technical test results.

```text
# PyxCybSim — L6-UX2 only, after separate author authorization
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Do not execute this saved prompt without explicit author authorization of UX2.
Read AGENTS.md, .github/copilot-instructions.md,
doc/guia_operativa_agentes_pyxcybsim.md, doc/documentation_lifecycle.md,
doc/pyxcybsim_licensing_and_distribution.md, and the current
doc/pyxcybsim_llm_v1_roadmap.md, including accepted L0–L6 corrective histories,
§34 campaign/UX1 evidence and all subsequent independent review/author decisions.
Read .github/prompts/action-execute-roadmap-phases.prompt.md,
.github/prompts/module-create-python.prompt.md and
.github/prompts/module-extend-python.prompt.md. Classify as GUI implementation;
verify fetch, branch/HEAD/origin/main, working tree/index and om_env import origin.
Preserve local work. Do not reset/clean/stash/rebase/merge, commit or push.
Report divergence from the recorded baseline; use current authoritative sources.

First inspect actual current main_window.py, widgets/llm_assist.py,
widgets/assistant_dock.py, widgets/safe_wheel.py, widgets/llm_execution_worker.py,
services/llm_assist_service.py and viewmodels/llm_assist.py under
gui/pyxcybsim_workbench, plus their focal GUI tests. Read shared
core/llm/{assistance,workflows,contracts,state,profiles,prompts,context,rag,client}.py
and existing shared tests as authority. Keep shared contracts read-only unless
a demonstrated UX2 requirement needs an explicitly bounded compatible extension.
Editable scope: those verified presentation/adapter files, narrow new GUI units,
relevant tests and this roadmap. No generated projections, scientific code,
notebooks, dependency/environment/packaging files or global Workbench redesign.

Implement §34 UX2 only: chat-first normal conversation separated from settings;
policy-bound profile/model/effort choices; explicitly scoped persistent history
with understandable retention/deletion and no implicit history submission;
explicit attachments/external files; reliable family preparation with accessible
manual/advanced fallback; compact provider/activity/status; safe Markdown and
math rendering; normal one-action Send while retaining immutable exact-preview,
stale-input rejection and authorization contracts; Advanced Review/Audit;
understandable budget and structured-output diagnostics. Design scope/storage,
rendering and consent behavior before editing. No new dependency without a
separate bounded dependency decision; use existing safe infrastructure first.

Automatic UI preparation is not automatic provider execution. Opening, editing,
selection and restoration grant no consent and contact no provider. A deliberate
Send may prepare the exact current request but must visibly disclose scope and
destinations and obtain required consent before provider execution. Remote RAG
document embedding, query embedding and generation keep independent boundaries.
No silent cloud egress, repository harvesting, automatic tool/simulation/source
mutation, second backend/client/cache/profile resolver/state store, hidden
history context or credential persistence. Preserve UX1 docking/geometry,
single-instance lifecycle, safe wheels, cancellation, lazy retained evidence,
freshness, Standard/Advanced and declared-source ownership policies.

Use fake providers only. Run canonical tools/agent/run_tests.py in om_env,
starting with tests/gui/test_workbench_llm_ux1.py and the verified new UX2 paths,
then test_workbench_llm_workflows.py, test_workbench_llm_execution.py,
test_workbench_llm_prompt_assembly.py, source/ownership/import/layout paths,
and affected shared tests/test_llm_*.py paths explicitly enumerated after inspection.
Retain UX1 performance workload and compare on equivalent conditions. Use
run_monitored.py for Ruff, check_notes_lifecycle.py and git diff --check.
Record commands, child exits, logs, skipped checks and failure classifications.
Offscreen tests never establish author manual GUI acceptance.

Do not implement UX3: real %%pyxllm parser repair, provider qualification,
phi4-mini real diagnostics and the Jupyter AI dependency audit belong there.
Do not implement L7, packaged Help, D1/D2 acceptance or Book Phase 10.
Close UX2 as IMPLEMENTED AND VALIDATED / INDEPENDENT REVIEW PENDING only if all
required evidence passes; otherwise PARTIAL/FAIL with exact corrective work.
Update this canonical roadmap and save a proposed UX3 prompt marked NOT
AUTHORIZED. Leave changes unstaged, without commit/push, and STOP after UX2.
```
