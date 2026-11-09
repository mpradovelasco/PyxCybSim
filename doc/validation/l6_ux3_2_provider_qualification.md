# L6 UX3-2 provider qualification

**UX3-2 — IMPLEMENTED / QUALIFIED LOCALLY / INDEPENDENTLY REVIEWED.**

2026-11-08–09, Europe/Madrid

The local candidate distinguishes provider truncation from malformed responses
and documents cross-worktree credential operations. The existing OpenAI route
completed the authorized live Responses matrix. Ollama plain generation and
direct format controls have real route evidence. Its product prompt-only
structured workflow failed the tested fixtures.

## Baseline and provenance

- The published `mpradovelasco/PyxCybSim` main ref, primary HEAD and initial
  clean UX3-2 worktree matched `3cfc11d360f4d34eaaa84f544d6c9da0a358d43a`.
  The reviewed implementation is `0d53d7dbf7105422298326045d9992e27cf0bbb4`
  on `codex/l6-ux3-2-provider-qualification`. This report and the roadmap are
  recorded in its local documentation successor.
- `<repo>` is `C:\DesarrolloyDatos\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim`.
  `<candidate>` is `<repo>\notes\worktrees\ux3-2-provider-qualification`.
  The primary/candidate comparison used
  `C:\DesarrolloyDatos\Areas\Working\Python\om_env\python.exe` 3.12.13 and
  a child-only `PYTHONPATH` set to the selected checkout. Each actual state
  module was `<checkout>\core\llm\state.py`.
- The disposable editable interpreter is
  `<candidate>\notes\ux3-2-venv\Scripts\python.exe`, Python 3.12.13.
  Isolated `-I -B` imports resolved `core\__init__.py` and `core\llm\state.py`
  under the candidate. The real ipykernel smoke verified the native module
  from that checkout. Inherited dependencies included httpx 0.28.1,
  OpenAI SDK 2.44.0, IPython 9.17.1, ipykernel 7.3.0 and PySide6 6.11.2.
- The operative editable metadata and isolated import in shared `om_env`
  both point to `<repo>\notes\worktrees\ux3-1r-ipython-usability` at the
  baseline SHA. This import provenance is independent of USER profile and
  credential provenance.

## Profile visibility and readiness

Both ordinary Windows processes ran as `mpradov-etsi\usuario` with home
`C:\Users\usuario` and `LOCALAPPDATA=C:\Users\usuario\AppData\Local`. The
effective USER root was `C:\Users\usuario\AppData\Local\PyxCybSim\llm`. Both
listed `smoke-hybrid`, `smoke-ollama` and `smoke-openai`. The default was
`smoke-ollama` from USER. Explicitly requesting `smoke-openai` selected it at
REQUEST scope. Each process resolved PROJECT to its own
`<checkout>\.pyxcybsim\llm`. Both PROJECT settings files were absent. There
was no project selection or additional project restriction.

Under the restricted launcher the same account reported a redirected
`LOCALAPPDATA` under `C:\Users\usuario\AppData\Local\Packages\sandbox.{…}\AC`.
The resulting USER root contained no profile settings. The first failure
was `selected_profile_missing`, before Preview or credential lookup. The
supported absolute `user_root` restored inventory and Preview within the
restricted launcher while keeping the actual PROJECT association. The
ordinary Windows context also restored visibility. This establishes the
cause of the reproduced discrepancy. The author's earlier Workbench/kernel
process was unavailable for comparison. An implicit default and the
operative editable binding are separately verified sources of confusion.

| Existing profile `smoke-openai` | Metadata observed |
| --- | --- |
| Generation | `OpenAIProvider`, declared adapter `l1-1`, runtime identity `openai-api`, model `gpt-6-luna`, official remote HTTPS `POST https://api.openai.com/v1/responses`. No fallback. |
| Embedding | Independent `text-embedding-3-small` route at the same service. Connectivity unprobed. |
| Credential reference | Both use `environment` with symbolic name `OPENAI_API_KEY`. Name absent in the primary and candidate processes and in the Windows USER environment key inventory. Account access and key validity are unverified. |
| Permissions | USER and profile allow remote egress and persistence. Neither PROJECT adds a restriction. Per-operation consent is still required. Campaign caches disabled. |
| Native preparation | Synthetic Preview succeeded offline with one remote route, a 64-token output cap and separate confirmation. This stored route uses the `legacy_text` adapter projection. |
| Explicit reasoning | Default is available. The current rule requires runtime identity `openai`. The actual `openai-api` declaration produced `runtime_identity_must_be_openai` and explicit `low` failed before dispatch with `reasoning_effort_unavailable`. |

The [provider credential guide](../../gui/pyxcybsim_workbench/resources/help/provider-credentials-worktrees.md)
is indexed in Workbench Help and linked from profile/Assistant help and
[developer operations](../guia_operativa_agentes_pyxcybsim.md). It covers
Windows Credential Manager `PyxCybSim/LLM/<name>` and its masked control,
environment inheritance, approved host resolvers, profile selection and
PROJECT policy, key rotation and deletion, diagnostics and deliberate
connection tests. The cross-worktree fix uses launch configuration and the
existing USER root.

## Initial route capability matrix (2026-11-08)

The OpenAI column records the offline gate before author approval. See
[OpenAI live qualification](#openai-live-qualification-2026-11-09) for the
subsequent route evidence.

| Capability | Ollama `phi4`, loopback Chat Completions | OpenAI `gpt-6-luna`, official Responses |
| --- | --- | --- |
| Exact tuple | `LocalHTTPProvider`, declaration `ollama-smoke-1`, httpx 0.28.1, `http://127.0.0.1:11434/v1/chat/completions`, Ollama 0.40.7, requested/returned `phi4`. Installed `phi4:latest`, GGUF Q4_K_M, digest `ac896e5b8b34a1f4efa7b14d7520725140d5512484457fab45d2a4ea14c69dba`. Credential-free. | `OpenAIProvider` `l1-1`, SDK 2.44.0 and httpx 0.28.1, `https://api.openai.com/v1/responses`, runtime declaration `openai-api`, environment reference. Service version, account access and returned model/revision **UNKNOWN**. |
| Network boundary | **REAL ROUTE VERIFIED** for loopback peer and loaded digest. Client proxies and redirects disabled, installed tag had no remote tag fields, `/api/ps` confirmed the loaded digest and the profile declares no forwarding. Active listener process ownership and server-wide cloud-disable state were unverified. | Declared remote TLS with separate consent in Preview. Cloud HTTP calls sent 0. |
| Basic text | **REAL ROUTE VERIFIED** through the Native Assistant with one attempt, 1,500 input and 29 output tokens reported at cap 64. | **OFFLINE SERIALIZATION VERIFIED** and Native Preview ready. Actual completion **UNKNOWN**. |
| Prompt JSON and workflow post-validation | **REAL ROUTE TESTED, FAILED FIXTURES**. The JSON prompt replay at cap 64 stopped with non-JSON text, and cap 256 hit the output limit. The workflow parser rejected stopped responses at caps 384 and 768. | Local validation **OFFLINE VERIFIED**. Actual model adherence **UNKNOWN**. |
| Provider JSON object and schema | **REAL ROUTE VERIFIED** for direct `response_format` cases. Object mode returned an object, the strict schema passed post-validation, and an invalid schema produced 400. Both controls **NOT WIRED** in PyxCybSim. | SDK `text.format` object and strict schema **OFFLINE SERIALIZATION VERIFIED**. Both **NOT WIRED** in the product. Real acceptance **UNKNOWN**. |
| Reasoning Effort | Product control **UNSUPPORTED**. | Canonical `openai` combination **OFFLINE SERIALIZATION VERIFIED** for omission and `none`, `low`, `medium`, `high`, `xhigh`, `max`. Known sampling incompatibilities covered offline. Saved `openai-api` profile fails explicit effort offline. Real provider acceptance and behavioral effects **UNKNOWN**. |
| Tools and Internet search | Installed tag advertises completion. Tool/search behavior **UNKNOWN**, both **NOT WIRED** in the product. | Vendor documents function calling and Responses web search for the model. Both **NOT WIRED** here. Account behavior **UNKNOWN**. |
| Timeout, cancellation, retries | **REAL CLIENT BEHAVIOR VERIFIED** for timeout and cancellation. Each began one send and published no answer. Zero retries in the campaign. Offline tests cover transport faults, no implicit fallback and configured retry bounds. | SDK no-retry configuration and HTTP/timeout failures **OFFLINE VERIFIED**. Shared cancellation and deadlines **OFFLINE VERIFIED**. Server-side cancellation and billing **UNKNOWN**. |
| Error normalization | Output cap truncation **REAL ROUTE VERIFIED** after correction. Schema rejection observed directly. Connection and malformed provider envelopes covered offline. | Schema, authentication, permission, model HTTP and timeout failures **OFFLINE VERIFIED**. Typed SDK refusal yields no parsed data. Incomplete response stays terminal with reported usage. |

SDK fixtures used MockTransport and verified exact POST, model, output ceiling,
`store=False`, JSON modes and no automatic retry. Post-validation rejected
missing fields, wrong types, extra fields and truncated JSON. The adapter's
normal serialized request still omits provider-enforced formats and tools.
[OpenAI model](https://developers.openai.com/api/docs/models/gpt-6-luna) ·
[OpenAI Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs) ·
[Ollama compatibility](https://docs.ollama.com/api/openai-compatibility) ·
[Ollama Structured Outputs](https://docs.ollama.com/capabilities/structured-outputs)

## Local reproduction conditions

The baseline ran eight synthetic POST attempts and the corrective replay ran
eight, followed by one truncation check on the exact reviewed commit. All
17 attempts were pinned to the same model and compatibility endpoint. Preflight
checked `/api/version` and `/api/tags`, and `/api/ps` confirmed the digest
after generation. No fallback, retry, cache or scientific execution was
enabled. Timeout at 0.30 s and cancellation scheduled 0.15 s after the HTTP
send began yielded elapsed times of 0.36 s and 0.23 s, with one send-path
invocation each. Daemon cancellation after disconnect is unverified.

- The JSON question requested exactly `{"proof":"SCHEMA_OK"}` without fences.
  Technical Review received only synthetic source `def fraction():\n    return 1 / 2`
  and one requested technical finding. The stopped workflow responses failed
  `malformed_workflow_response` at both budgets.
- Direct object/schema requests used the same contrary instruction to emit
  the single word `UNCONSTRAINED`, with a 96-token cap. The no-format control
  returned non-JSON text. The strict schema required one property `proof`
  with the string enum `SCHEMA_OK` and no extra properties. The invalid
  schema fixture `{"type":"bogus"}` returned 400.
- A one-token cap and a request for at least 50 words yielded HTTP 200 with
  `finish_reason=length`. The baseline reported `provider_invalid_response`.
  The candidate produces terminal `INCOMPLETE` with `max_output_tokens`,
  usage and endpoint history, and withholds partial local text. A malformed
  envelope still fails independently. With multiple endpoint projections,
  incomplete source-bearing results keep the provider-response marker and
  attempt history and omit an ambiguous payload-specific receipt.
- `phi4-mini` was absent from the server inventory. The author selected the
  installed `phi4:latest` route for this closeout. The historical original
  trace was unavailable. The measured `phi4` prompt-only failures are
  reproduced here and remain distinct from direct schema success.

## OpenAI author gate (2026-11-08)

Offline credential preflight exited 1 for the absent environment name.
The available operating routes were a credential inherited by the
qualifying process or the masked Workbench control with a symbolic
Windows Credential Manager reference.

The proposed scope was the existing profile, `gpt-6-luna`,
`POST https://api.openai.com/v1/responses`, at most six calls, at most 256
output tokens per call and 1,536 total, up to 4,096 estimated input tokens
per call and US$0.05 maximum estimated cost. Inputs are fixed synthetic PK
questions and reviewed product instructions for the Native Assistant case.
The scope excluded retries, fallback, tools and search. Product-path and direct
SDK format/effort cases had separate evidence on the same API. Authentication,
permission and timeout failures used offline fixtures. At documented standard
short-context rates, these ceilings give about US$0.00323 before taxes or
account-specific charges. [OpenAI pricing](https://developers.openai.com/api/docs/pricing)

## OpenAI live qualification (2026-11-09)

The author explicitly approved that scope and supplied the existing
`OPENAI_API_KEY` reference in a dedicated Windows PowerShell process via
masked input. The author launched the reviewed one-shot fixture from that
session. The canonical metadata preflight exited 0 with the environment
name present, and the successful Responses calls establish authentication
and generation access for the credential supplied by the author.

The live source was `1a1ec50de150484936272e2286113602008364ff`, the
documentation successor of the reviewed implementation. The disposable
Python 3.12.13 interpreter and candidate import origin were checked before
dispatch. The same `smoke-openai` generation profile used `OpenAIProvider`
`l1-1`, runtime declaration `openai-api`, OpenAI SDK 2.44.0 and httpx 0.28.1
at `POST https://api.openai.com/v1/responses`. The receipt recorded
`gpt-6-luna` for the five completed cases. The native incomplete result
carries usage and a termination reason, with no returned model field. The
immutable model revision and service version were unreported.

All cases used fixed synthetic PK questions. The three product cases used
Native Assistant preparation, Exact Preview and explicit authorization with
the built-in policy and scientific persona and the product's synthetic-test
catalog. The normal full question catalog was characterized offline. The three
direct SDK cases used their own synthetic input and the same approved route.
The checked wire bodies carried `store=False` and no project context, history,
tools or search. The environment reference resolved only at authorized use.

| Case | Path | HTTP and terminal evidence | Input | Output | Reasoning |
| --- | --- | --- | ---: | ---: | ---: |
| Plain PK text | Native Assistant | 200, completed with text | 343 | 23 | 0 |
| Prompt-directed JSON | Native Assistant | 200, completed. The parsed object passed local schema validation. | 354 | 33 | 14 |
| JSON object mode | Direct SDK, `text.format=json_object` and effort `none` | 200, completed. The object passed local schema validation. Provider reported `none`. | 36 | 20 | 0 |
| Strict JSON schema | Direct SDK, `text.format=json_schema` with `strict=true` and effort `none` | 200, completed. The object satisfied the required numeric `k` and string `unit`, with `h^-1` and no extra fields, despite a prose instruction. Provider reported `none`. | 73 | 22 | 0 |
| Explicit effort | Direct SDK, `reasoning.effort=low` | 200, completed. Provider reported `low`. | 41 | 32 | 0 |
| Output limit | Native Assistant, cap 32 | 200, terminal `INCOMPLETE` with reason `max_output_tokens` and no completed answer. | 333 | 32 | 32 |
| **Total** | | **Six distinct POST attempts** | **1,180** | **162** | **46** |

The live results qualify plain generation, prompt-only JSON for this fixture
and terminal output-limit handling in the product. The provider format
mechanisms and explicit `none`/`low` are qualified for the tested direct SDK
cases. Product JSON and schema enforcement remain unwired. The saved
`openai-api` declaration still uses Default in the product, and the direct
SDK effort receipt establishes provider acceptance only. The native parser,
scientific validation and the observed reasoning-token counts answer separate
questions. Negative provider, refusal, incompatible sampling, timeout and
cancellation behavior retain their offline evidence.

The guard recorded one transport attempt for each of the six cases and one
HTTP 200 per attempt. No retry or fallback was observed. The largest
conservative input estimate was 2,143. The summed estimate was 8,194 and the
reserved output ceiling was 1,312, within the approved limits. Reported usage
at standard short-context list rates gives **US$0.000199**. This is a price
estimate from measured usage, with no billing receipt or service tier
recorded. [OpenAI model and pricing](https://developers.openai.com/api/docs/models/gpt-6-luna)

The [author smoke instructions](../../gui/pyxcybsim_workbench/resources/help/provider-credentials-worktrees.md#author-smoke-checks)
separate native Ollama, native OpenAI and Workbench connection checks.

## Validation receipts

`$P` below is the disposable Python executable identified above, invoked
with `-I -B`. Commands ran from `<candidate>` except rows marked primary.
The log root in each checkout is `notes/agent-runs/2026-11-08/`. Wrapper
logs retain full expanded arguments, durations, exit and watchdog status.
`M(label, seconds)` abbreviates
`$P -I -B tools/agent/run_monitored.py --label <label> --hard-timeout <seconds> --`.

| Check | Command and result | Log |
| --- | --- | --- |
| Baseline ref | `git ls-remote --exit-code origin refs/heads/main` in primary, exit 0 under managed escalation. Initial restricted Git credential helper was denied. | SHA verified live before worktree creation. |
| Isolated binding | `<shared-python> -I -B tools/agent/run_monitored.py --label ux3_2_venv --hard-timeout 90 -- <shared-python> -I -B -m venv --system-site-packages <candidate>/notes/ux3-2-venv`, exit 0. `$P -I -B tools/agent/install_editable.py --no-deps --extras ""`, exit 0. | `ux3_2_venv_214042.log`, `install_editable_214302.log`. Initial `install_editable_214048.log` exited 1 because pip tried isolated build dependency resolution with indexes disabled. Retried with build isolation disabled and existing local tools. |
| Primary and candidate selection | `<shared-python> -P tools/agent/run_monitored.py --label ux3_2_profile_default --hard-timeout 25 -- <shared-python> -P -B <candidate>/notes/agent-runs/2026-11-08/ux3_2_profile_metadata.py --project <checkout>` with per-child checkout `PYTHONPATH`, exit 0 in both checkouts. Repeat with label `ux3_2_profile_openai` and `--profile smoke-openai`, exit 0 in both. | `ux3_2_profile_default_214043.log` and `ux3_2_profile_openai_214130.log` in each checkout. |
| Final Preview / explicit root | `M(ux3_2_final_openai_metadata, 30) $P -I -B notes/agent-runs/2026-11-08/ux3_2_profile_metadata.py --project <candidate> --profile smoke-openai`, exit 0. Restricted launcher repeated with label `ux3_2_explicit_user_root` and `--user-root C:/Users/usuario/AppData/Local/PyxCybSim/llm`, exit 0. | `ux3_2_final_openai_metadata_220319.log`, `ux3_2_explicit_user_root_220318.log`. |
| Local/Jupyter preflight | `M(ux3_2_preflight, 45) $P -I -B tools/agent/preflight_runtime.py llm jupyter --llm-profile smoke-ollama --llm-project-root <candidate>`, exit 0. | `ux3_2_preflight_214331.log`. |
| OpenAI readiness | `M(ux3_2_openai_offline_preflight, 20) $P -I -B tools/agent/preflight_runtime.py llm --llm-profile smoke-openai --llm-project-root <candidate>`, exit 1 as expected for absent environment name on both operations. | `ux3_2_openai_offline_preflight_215214.log`. |
| Local model inventory | `<shared-python> -I -B tools/agent/run_monitored.py --label ux3_2_ollama_tags --hard-timeout 10 -- curl.exe --noproxy "*" --connect-timeout 2 --max-time 5 --fail --silent --show-error http://127.0.0.1:11434/api/tags`, exit 0. | `ux3_2_ollama_tags_214106.log`. |
| Real local generation | `M(ux3_2_ollama_matrix, 240) $P -I -B notes/agent-runs/2026-11-08/ux3_2_ollama.py`, exit 0, case-level dispositions above. The same script ran with `retest` under `M(ux3_2_ollama_retest, 200)` and `truncated` under `M(ux3_2_ollama_final_truncated, 85)`, exits 0. | `ux3_2_ollama_matrix_214519.log`, `ux3_2_ollama_retest_215318.log`, `ux3_2_ollama_final_truncated_220858.log`. |
| Final offline core | `$P -I -B tools/agent/run_tests.py --scope sandbox --paths <sorted tests/test_llm_*.py> tests/test_runtime_detection.py --timeout 300 --capture -- -p no:cacheprovider -k "not native_windows_synthetic_roundtrip_and_cleanup"`. Exit 0, **1,716 passed, 2 deselected**. | `pytest_sandbox_tests_test_llm_assistance.py_tests_test_llm_cache.py_tests_test_llm_capabilities.py_tests_test__220318.log`. |
| Workbench / Help | `$P -I -B tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_profile_editor.py tests/gui/test_workbench_llm_execution.py tests/gui/test_workbench_llm_budgeting.py tests/gui/test_workbench_info_service.py --timeout 200 --capture --tb no -- -p no:cacheprovider -k "not test_reasoning_help_explains_the_exact_runtime_qualification and not test_help_scope_excludes_theory_and_local_book_paths"`. Exit 0, **138 passed, 2 deselected**. | `pytest_sandbox_tests_gui_test_workbench_llm_profile_editor.py_tests_gui_test_workbench_llm_execution.py_tests__220418.log`. |
| Saved native notebook cells through ipykernel | `$P -I -B tools/agent/run_tests.py --scope notebook --paths tests/test_llm_ipython_kernel.py --timeout 110 -- -p no:cacheprovider`. Exit 0, **1 passed** with fake provider and actual kernel, saved notebook unchanged. | `pytest_notebook_tests_test_llm_ipython_kernel.py_215743.log`. |
| Static and Git | `M(ux3_2_lifecycle, 45) $P -I -B tools/agent/check_notes_lifecycle.py` and `M(ux3_2_git_integrity, 90) git fsck --no-dangling`, both exit 0. `git diff --check` exit 0. | `ux3_2_lifecycle_220856.log` and `ux3_2_git_integrity_220940.log`. |

The following receipts use `notes/agent-runs/2026-11-09/` in the candidate.

| Check | Command and result | Log |
| --- | --- | --- |
| OpenAI launcher offline | `M(ux3_2_openai_launcher_offline_final, 50) $P -I -B notes/agent-runs/2026-11-09/ux3_2_openai_qualify.py --offline`. Exit 0. Six SDK/adapter requests exercised by mock transport. The initial launcher used an unavailable isolated import for the developer tool, exited 2 and was corrected to invoke the canonical preflight script. | `ux3_2_openai_launcher_offline_final_001926.log` and initial `ux3_2_openai_launcher_offline_001808.log`. |
| OpenAI live | `$P -I -B tools/agent/run_monitored.py --label ux3_2_openai_live --review-after 60 --hard-timeout 285 -- $P -I -B notes/agent-runs/2026-11-09/ux3_2_openai_qualify.py --live`. Exit 0, 12.281 s. Metadata preflight exit 0, six unique POST attempts, six HTTP 200 responses. The author executed the same launcher file verified offline and pinned its file SHA-256 at launch. | `ux3_2_openai_live_002124.log` and `ux3_2_openai_live_receipt.jsonl`. |

The native Windows credential round trip was intentionally deselected to
keep credential tests mock-only. The notebook marker ran in its own scope.
Workbench offscreen geometry and Help scope assertions reproduced on the
published baseline. The former measured a 128 px label against 144 px
required. The latter flagged existing dollar-delimited content in
`assistant-workflows.md`. Both initial Workbench attempts exited 1 and the
same isolated baseline cases exited 1. Primary logs are
`pytest_sandbox_tests_gui_test_workbench_llm_budgeting.py_220026.log` and
`pytest_sandbox_tests_gui_test_workbench_info_service.py_220317.log`.
Candidate logs for the two initial runs end `215744.log` and `220106.log`
under the same Workbench selection prefix as the passing run.

Ruff `-m ruff check --no-cache --select F,B,SIM --output-format concise`
on the edited Python file set reported the same six existing findings as
the baseline, exit 1 on each. Findings were compared by path, code and
message. See `ux3_2_final_ruff_220106.log` in the candidate and
`ux3_2_baseline_ruff_220106.log` in primary.

## Implementation and independent review

Affected layers are the L1 provider/attempt path, shared Assistant handling
of incomplete source receipts, Native IPython presentation, offline runtime
preflight and Workbench Help. Existing exact Preview, separate remote consent,
source disclosure, credential resolution and independent embedding selection
contracts still govern execution. Simulation units, solver and time semantics,
ZOH and state jumps, observables, datasets, metrics and Modelica/FMU/R/PKNCA
boundaries retain their existing contracts. Schema conformance establishes
report shape. Scientific assumptions, equations and results require their
own validation.

Independent static review passed after one corrective cycle. The cycle
addressed an ambiguous incomplete fallback receipt, F1 Help navigation and
the ordinary Preview step needed to display the current Send command after
Exact Preview. A separate preflight review passed for the live launcher,
including credential boundaries, exact wire and budget checks and its
exclusive durable receipt. Live qualification and closeout used the
existing implementation.

Inspected `AGENTS.md`, Copilot and operational instructions, UX3-P0,
UX3-1 and UX3-1R reports, UX2-S1 historical route evidence, roadmap,
`core/llm/{state,profiles,contracts,credentials,client,assistance,ipython,config,messages,workflows}.py`,
providers, runtime preflight, Workbench profile services and editor, packaged
Help and their focal suites. The implementation commit enumerates the changed
transport, Assistant, diagnostic, Help and test files. The documentation
successor adds the report and additive roadmap entry.

The operative interpreter and editable binding matched the opening observation.
USER and PROJECT inspection was read-only. The USER settings modification
timestamp predates the campaign, and both PROJECT settings files are absent.
Credential rotation/removal tests used synthetic mocks, with the native write
round trip deselected. The canonical test wrappers verified the native
QSettings guard. Environments, fixtures and logs are in ignored scratch paths.
The primary checkout and existing worktree refs matched the opening audit.

## Author Workbench smoke follow-up (2026-11-09)

The author passed the ordinary generation truncation and remote Preview
consent checks. The Workbench connection check on `smoke-ollama` displayed
an incomplete response and opened with the full synthetic payload visible.
The follow-up started at `fc180f3b45d569d77b47db207480e8b426980b9f`.

The candidate interpreter `<candidate>/notes/ux3-2-venv/Scripts/python.exe`
resolved the Assistant and Workbench modules in the candidate. The real
check used the existing USER profile, no credential, Ollama 0.40.7 and
`phi4:latest` at `http://127.0.0.1:11434/v1/chat/completions`. The model
digest was `ac896e5b8b34a1f4efa7b14d7520725140d5512484457fab45d2a4ea14c69dba`.
Three checks with the original 32-token fixture yielded two `stop` responses
and one `length` response at 32 output tokens that reproduced the author's
message. A temporary 128-token trial still hit `length` once, so the
fixture retained its original cap.

A recognized output-limit response with actual route provenance now verifies
connectivity and explicitly reports that the answer was incomplete. Ordinary
generation still reports truncation as incomplete. The Workbench dialog shows
the configured destinations and any required remote consent, with the exact
synthetic payload available under **Show exact payload**. Three final
offscreen Workbench runs returned `length` at 32 tokens and displayed
**Connection verified** with the output-limit explanation. Each issued one
loopback generation request. The initial dialog measured 219 px high in the
offscreen run, and the checkbox displayed the exact prepared payload.

All receipts below are under `notes/agent-runs/2026-11-09/` in the candidate.

| Check | Command and result | Log |
| --- | --- | --- |
| Connection preflight | `M(ux3_2_connection_preflight, 30) $P -I -B tools/agent/preflight_runtime.py llm --llm-profile smoke-ollama --llm-user-root <USER> --llm-project-root <candidate>`, exit 0. | `ux3_2_connection_preflight_093338.log` |
| Original and experimental fixtures | `M(<label>, 80) $P -I -B notes/agent-runs/2026-11-09/ux3_2_workbench_connection.py` with case arguments recorded in each log. Original observation runs exited 0. The 128-token trial exited 0 for the complete response and 1 for the response that reached the cap while requiring completion. | `ux3_2_connection_before_093339.log`, `ux3_2_connection_before_2_093456.log`, `ux3_2_connection_before_3_093458.log`, `ux3_2_connection_after_1_093720.log`, `ux3_2_connection_after_2_093724.log` |
| Final real Workbench check | `M(ux3_2_connection_verified_<trial>, 80) $P -I -B notes/agent-runs/2026-11-09/ux3_2_workbench_connection.py --workbench --require-connectivity` with `QT_QPA_PLATFORM=offscreen`, all three exits 0. | `ux3_2_connection_verified_1_094236.log`, `ux3_2_connection_verified_2_094244.log`, `ux3_2_connection_verified_3_094247.log` |
| Offline connection regressions | `$P -I -B tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_connection.py tests/gui/test_workbench_llm_profile_editor.py --timeout 130 -- -p no:cacheprovider`, exit 0, 40 passed. The restricted Windows QSettings snapshot was denied during the initial trial. Managed execution passed with the QSettings guard unchanged. | `pytest_sandbox_tests_test_llm_connection.py_tests_gui_test_workbench_llm_profile_editor.py_094243.log` |
| Packaged Help navigation | `$P -I -B tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_info_service.py --timeout 60 -- -p no:cacheprovider -k "test_help_index_lists_every_topic_file_and_nothing_is_orphaned or test_help_cross_links_resolve_and_every_page_is_linked"`, exit 0, 2 passed. | `pytest_sandbox_tests_gui_test_workbench_info_service.py_094325.log` |

The follow-up affected the shared connection check, its Workbench dialog,
the two focal test suites and the profile and credential Help topics.
Independent review passed after one corrective cycle. The eight generation
attempts were local. Cloud requests for this follow-up total zero. The
author can reopen the same editable Workbench launcher and rerun the
generation connection check on `smoke-ollama`. The author rerun is pending.

**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**
L7 distribution and clean-host gates retain their existing scope.

## Joint author acceptance and publication authorization (2026-11-09)

**UX3-2 — AUTHOR TECHNICALLY AND FUNCTIONALLY APPROVED.**

**UX3-2R — AUTHOR TECHNICALLY AND FUNCTIONALLY APPROVED.**

**UX3-2 + UX3-2R — AUTHOR SMOKE PASS / PUBLICATION AUTHORIZED.**

The author confirmed the final functional smoke, including the corrected
Ollama **Test connection** dialog, and accepted
`14e602bb5acddde301ea6ebd32a562ac2306d555`. The smoke verdict is the
author's. The acceptance audit checked the existing receipts and sent
zero provider requests.

The following commits form the fast-forward chain from the verified
published baseline.

| Commit | Disposition |
| --- | --- |
| `3cfc11d360f4d34eaaa84f544d6c9da0a358d43a` | Published `main` and accepted UX3-1/UX3-1R baseline. |
| `0d53d7dbf7105422298326045d9992e27cf0bbb4` | UX3-2 implementation after the independent corrective review. |
| `1a1ec50de150484936272e2286113602008364ff` | Documentation successor and exact source SHA of the OpenAI live campaign. |
| `fc180f3b45d569d77b47db207480e8b426980b9f` | Documentation successor recording the completed UX3-2 campaign. |
| `14e602bb5acddde301ea6ebd32a562ac2306d555` | UX3-2R correction and joint accepted implementation. |

The independent reviewer corroborated the final corrective review against
the exact `fc180f3…14e602b` range. The production blobs were
`b61d690` for `core/llm/assistance.py` and `72f9f88` for
`llm_profile_editor.py`. The two focal test blobs `296e6f5` and `b62b52e`
and the packaged Help blobs `f030dd6` and `f836f07` also matched.
The range contains those six paths and the two additive documentation
records. The independent review found no blocking issue.

### Accepted route evidence

| Route | Real Native Assistant or Workbench evidence | Direct API evidence and boundaries |
| --- | --- | --- |
| OpenAI `smoke-openai`, `gpt-6-luna`, `POST https://api.openai.com/v1/responses`, OpenAI Python 2.44.0, httpx 0.28.1 | Plain text and the tested prompt-JSON case completed. A 32-token allowance yielded terminal `INCOMPLETE` with `max_output_tokens`. The saved `openai-api` declaration used Default reasoning. | Direct SDK JSON object and strict schema requests completed and passed local shape validation. The provider reported the requested `none` and `low` effort in the tested requests. The `low` case reported zero reasoning tokens. That count leaves the behavioral effect undetermined. Provider-native formatting is unwired in the Assistant. |
| Ollama `smoke-ollama`, Ollama 0.40.7, `phi4:latest`, digest `ac896e5b8b34a1f4efa7b14d7520725140d5512484457fab45d2a4ea14c69dba`, `POST http://127.0.0.1:11434/v1/chat/completions`, httpx 0.28.1 | Native text completed. Prompt-only JSON and Technical Review failed the recorded fixtures. Native truncation preserves the incomplete status and attempt evidence. Three corrected Workbench dialog executions verified connectivity at the 32-token cap. | Direct object and strict schema fixtures succeeded. The invalid schema returned HTTP 400. The native structured workflow still uses prompt-directed JSON and local validation. Client timeout and cancellation each began one send and returned no answer. Daemon processing after disconnect is unverified. Malformed-envelope handling and retry bounds have deterministic offline evidence. |

The retained OpenAI execution log and JSONL receipt reconcile to six
authenticated HTTP 200 responses and one attempt per case, with zero
automatic retries and zero fallback. The provider reported 1,180 input
tokens and 162 output tokens, including 46 reasoning tokens. The
standard-rate estimate from that usage is **US$0.000199** against the
author-approved **US$0.05** ceiling. Invoiced cost was unobserved.

Offline SDK serialization, fake-provider behavior, real local requests,
authenticated cloud requests and native application integration are
separate evidence classes. Scientific assumptions, units, equations and
results require independent PK/PD validation.

### Accepted connection dialog and credential operation

The original 32-token generation probe reproduced the incomplete-response
message. A 128-token experiment also hit its cap. The accepted probe retains
32 tokens. **Connection test completed** reports a completed test generation.
**Connection verified** reports a valid response from the actual route that
stopped at the output limit, with an explicit incomplete-answer explanation.
Other incomplete reasons and provider failures keep their own diagnostics.
This distinction qualifies connectivity. Authentication, completed generation
and scientific validity each retain their own evidence.

The dialog displays destinations and any required remote consent.
**Show exact payload** reveals the synthetic payload on request. The
generation fixture uses fixed text and product instructions, and the
embedding fixture uses a fixed string. Draft, Conversation, Sources and
other unselected content stay local. Authorized transport authentication
resolves the configured credential reference separately from the payload.
The three real Ollama dialog receipts and 42 focal passes support the
correction. UX3-2R sent zero OpenAI requests.

In the reproduced worktree discrepancy, redirected `LOCALAPPDATA` led to a
different USER root and failed at `selected_profile_missing`. The author's
original Workbench or kernel process was unavailable for comparison. The
ordinary Windows context or explicit existing `user_root` restored
`smoke-openai` while retaining each actual PROJECT root. The supported
precedence is REQUEST > PROJECT > USER > SHIPPED. Launch and kernel checks
separately verify the interpreter, editable origin, state roots and
credential-reference availability. The campaign used the existing symbolic
`environment` reference in an author-launched process and persisted no key in
a worktree.

The canonical guide covers Windows Credential Manager, environment references,
application-supplied `approved_store` resolvers, independent route
association, rotation and deliberate deletion, and process inheritance.
It is linked from Workbench Help and the developer operational guide.
[Provider credential guide](../../gui/pyxcybsim_workbench/resources/help/provider-credentials-worktrees.md)
[Developer operations](../guia_operativa_agentes_pyxcybsim.md)

### Acceptance checks and retained exceptions

The validation receipts above establish 1,716 core passes, 138 Workbench
passes, one actual ipykernel validation with a fake provider, and the
UX3-2R focal runs of 40 connection/Workbench and two Help passes. These
invocations overlap in scope. The two Workbench exceptions reproduced on
published main remain baseline findings. They are
`test_reasoning_help_explains_the_exact_runtime_qualification` (128 px
against 144 px) and `test_help_scope_excludes_theory_and_local_book_paths`
(existing dollar-delimited content in `assistant-workflows.md`).
The six retained Ruff findings match the baseline and both Ruff runs exited
1. The connection correction and acceptance audit retain the original
failure receipts.

The documentation-only acceptance successor is authorized for one atomic,
non-forced fast-forward to `main` and `codex/l6-ux3-2-accepted`. The
accepted source and test candidate remains the direct parent of that
successor. The published ref, object and local synchronization receipts
belong in the operational audit.
[Joint roadmap decision and UX3-2S/UX3-2E handoff](../pyxcybsim_llm_v1_roadmap.md#3752-joint-ux3-2-and-ux3-2r-author-acceptance-2026-11-09)

**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**
