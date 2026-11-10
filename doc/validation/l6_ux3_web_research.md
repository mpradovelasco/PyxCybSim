# L6 UX3-WEB permission-controlled research

**IMPLEMENTED / OFFLINE VALIDATED / INDEPENDENTLY REVIEWED.**

**EUROPE PMC `rest-v3` SEARCH — LIVE VERIFIED.**
One authorized GET on the corrected path returned HTTP 200 JSON. The
original `rest-v2` HTTP 404 remains in the audit record.

**UX3-WEB-EPMC-R — LIVE RETRIEVAL AND CITATION QUALIFIED / AUTHOR SMOKE PENDING.**
[Exact PMID live evidence](#authorized-live-qualification-for-pmid-11237011)

## WEB-0 architecture decision

Implementation campaign at baseline `0530e647bfc3a8eeb471769573a333f0deb75f15`.
The locally cached `origin/main` and `origin/codex/l6-ux3-2s-2e-accepted`
both resolve to that commit. The acceptance references were inspected offline.

- **Ownership.** Extend `core.llm.AssistanceService` with a research session
  scoped to one active Assistant owner/conversation/project. Use the existing
  state store's USER, PROJECT and selected profile intersection, state
  revisions, immutable identities and cancellation token. The operation and
  authorization types are research-specific. Provider Send, RAG, compaction,
  scientific source authority and the generic tool prohibition retain their
  existing entry points. No model, numerical, time, unit, solver, dataset or
  metrics contracts are involved.
- **Preparation.** Default to off for each session. Prepare SEARCH from typed
  terms and RETRIEVE from a selected result or a supported pasted URL. Freeze
  the decoded query, encoded request target, declared origin, effective
  settings, exact route and limits. Pasted project text is explicit query input.
  No ambient sources participate. Exact per-operation approval is the default.
  An explicitly created public-data grant is bounded by operation, recipient,
  session, settings, count and time. Each use still requires a visible Preview
  and deliberate dispatch with an explicit public-data declaration. A project
  disclosure requires its own approval. Revocation invalidates pending and
  running research and suppresses late results.
- **Backend.** Configure Europe PMC as a named discovery route independent of
  interpretation. Search uses a bounded bibliographic API response. Retrieve
  uses the same fixed HTTPS API host for a selected PubMed record's abstract.
  Support canonical Europe PMC MED article URLs. Scope covers biomedical and
  life-science references indexed by Europe PMC. Coverage includes metadata
  without available abstracts. General web, arbitrary destinations, HTML pages,
  full text and PDF have no route in this increment.
- **Transport.** Send one reviewed GET, without redirects, retries, proxies,
  credentials, cookies or automatic asset requests. Resolve the fixed host
  under a bounded wait, reject non-public IPv4 answers and connect to the
  checked numeric address with TLS hostname and certificate verification.
  Bound concurrent I/O, the total time, response bytes and rate. Record the
  request attempt at the send boundary and discard results after cancellation,
  policy changes or revocation.
- **Evidence.** Keep immutable in-memory receipts, discovery metadata and
  abstract excerpts with distinct statuses. Bind selected text, bibliographic
  metadata and provenance into the ordinary Assistant context, subject to its
  budget and independent Send consent. Treat remote content as inert untrusted
  data. Validate citation markers against exactly those excerpts. Qualify
  attribution separately from interpretation and scientific validation.
- **Interfaces and validation.** Add a compact Research page in the existing
  Workbench Assistant and expose the shared session via `NativeAssistant`.
  Exercise authorization, HTTP behavior, evidence and adapters with deterministic
  fixtures, then run focused Assistant regressions and independent review.
  Use the canonical wrappers in a disposable editable interpreter derived from
  the installed environment. Source files, tests, Help, the roadmap and the
  notebook's documentation cells are editable. Durable command logs are
  derived evidence under the candidate's ignored `notes/agent-runs/`.

### Offline capability assessment

| Route | Evidence and disposition |
| --- | --- |
| OpenAI Responses web search | The accepted P0 record and installed OpenAI 2.44.0 WebSearchTool schema expose tool options. The returned search action can report queries after dispatch. The available tool input does not fix the query and sequence ahead of time. Disabled. |
| Groq Browser Search | The installed Groq 1.5.0 SDK advertises a built-in tool type. P0 describes provider-side search driven by a generation request. No pre-dispatch contract for an exact query or all downstream requests was established. Disabled. |
| Gemini Google Search grounding | Installed Google GenAI 2.10.0 schemas expose Google Search and grounding metadata. Model-selected queries and post-call evidence do not establish prior exact-query approval. Disabled. |
| Europe PMC REST | The P0 design points to the published REST contract for search. One client-controlled request and bounded parsing can be exercised offline. Use a credential-free public bibliographic route with no new dependencies. Search terms reach Europe PMC over TLS. Review its current service terms, rate guidance and privacy notice before any live trial. |
| General web search | A candidate needs an explicit query API, fixed recipient, documented data handling, permitted use, quota/cost and a bounded response schema. Service selection, credentials and any commercial terms remain author decisions. |

Sources for the offline assessment are the [P0 characterization](l6_ux3_p0_characterization.md#d-ux3-web-shared-architecture),
the [registered design](../pyxcybsim_llm_v1_roadmap.md#ux3-web--permission-controlled-internet-research),
the accepted UX3-2/2S/2E reports and locally installed SDK declarations.
The upstream [Europe PMC REST reference](https://europepmc.org/RestfulWebService),
[terms](https://europepmc.org/terms) and provider documentation links in P0
are references for the separately gated live review. Current remote
documentation, terms and service operation have not been independently
rechecked during this offline campaign.

## Local operation and evidence

| Stage | Local contract |
| --- | --- |
| Research Preview | Review decoded search terms and the exact encoded GET. The recipient, disclosure category, profile selection, policy revision and request limits belong to that Preview. Selected results carry their discovery revision. Preparation performs no DNS, provider construction or source acquisition. |
| Authorization | Internet starts disabled. Enable it for the active conversation and satisfy the existing USER, PROJECT and selected profile intersection. Approve the exact operation. Pasted project terms can be approved explicitly without transferring the selected file or any ambient context. The existing conservative credential scanner rejects recognized credential-shaped input. |
| Public-data permission | One operation and backend route, at most five dispatch attempts in ten minutes. The grant is in-memory, owner- and conversation-bound, and expires with policy or profile changes. Declare each new exact input public to use it. Revoke or disable research to cancel ongoing operations and expire pending approvals. A transmitted request may still be processed. |
| Controlled route | Europe PMC receives one GET for the reviewed operation. Search forwards the typed terms with fixed format, page size and result fields. Retrieval accepts canonical Europe PMC MED article URLs and requests the corresponding PubMed record via the same API host. It verifies the returned PMID against the request. |
| Transport | Direct HTTPS/443 uses one checked public IPv4 address and verifies the certificate against the fixed API hostname. The limit is 256 KiB of body and 320 KiB of HTTP response including headers and framing. Zero redirects and retries. No proxy, TLS key logging or credential resolution. The 12-second deadline covers resolver wait, connect, TLS and reading. At most four transport workers and 20 locally admitted attempts per minute per process. Blocking OS resolver calls may retain one worker slot until they return. |
| Source record | Discovery metadata and retrieved abstract or missing-abstract statuses remain separate. Store canonical and actual API URLs, observed UTC time, original search provenance when available, receipt, truncation/omission markers and excerpt digest. PMID identity is checked against the indexed record. A DOI is syntactically checked, index-reported metadata. |
| Answer | Select up to four retrieved excerpts for Question. The context is data under the existing product policy and input budget. The ordinary Send Preview and authorization govern any transmission to the generation provider. Readable PMID citation markers bind to the supplied excerpts. Attribution presents the title and URL separately from generated Markdown and leaves scientific entailment unverified. Evidence and interpretation carry no source, simulation or scientific validation authority. |
| Retention | Research operations and grants use RAM, with 32 recent receipts and 48 retained source observations per active session. Discovery and retrieval never enter generation on their own. Research-grounded generation disables local prompt caching. Existing opt-in Conversation History can retain the question, model answer and context provenance, including quotes in model text. |

An expired Preview, rejected input, denied policy or missing backend fails
before query dispatch. Redirect, quota, timeout, transport, body-size,
content-type and provider schema failures stop the operation. An empty search
and a retrieved record without an abstract are ordinary distinct states.
Audit records when an attempt crossed the send guard and whether response
headers were received. The attempt timestamp cannot prove server receipt
or recall. Cancellation and revoked or stale queued results withhold evidence.

### Author smoke

1. Use the isolated candidate. Open **Research…** in Workbench and check
   that it starts off. With an authorized USER, PROJECT and profile
   intersection, enable the Europe PMC route, type a public query and
   choose **Review search**. Confirm the encoded GET matches the
   decoded text. Edit a character and verify the Preview expires. Use
   **Decline** to complete a live-route Preview-only smoke.
2. To exercise the rest of the flow offline, run the Workbench fake tests
   below or use the manually runnable fake example in the
   [native Assistant smoke notebook](../../experiments/tests/native_ipython_assistant_smoke.ipynb).
   Check the discovered versus retrieved labels. Select an abstract, verify
   the independent Send Preview, then inspect attributed sources and Audit.
3. In the fixture, create and revoke a public permission, confirm that it
   expires on a new conversation, and verify that a delayed response after
   revocation supplies no excerpt. Leave the ordinary provider profile,
   environment and credentials untouched.

### Author-approved live qualification plan

Use the read-only public Europe PMC route under the same worktree and
transport. Review the service's current permitted use, API rate guidance
and privacy terms before running the trial. This plan assumes the public
anonymous endpoint needs no account, key or billable route. The approved
cost ceiling would be zero. If any account, payment or terms acceptance
is required, stop for an explicit decision.

| Order | Exact operation | Expected receipt |
| --- | --- | --- |
| 1 | SEARCH with `"initial sequencing and analysis of the human genome" AND SRC:MED` | One GET to `https://www.ebi.ac.uk/EuropePMC/webservices/rest/search?query=%22initial+sequencing+and+analysis+of+the+human+genome%22+AND+SRC%3AMED&format=json&resultType=lite&pageSize=8`. Expect bounded JSON metadata including the record with PMID 11237011. |
| 2 | RETRIEVE selected `https://europepmc.org/article/MED/11237011` | One GET to `https://www.ebi.ac.uk/EuropePMC/webservices/rest/search?query=EXT_ID%3A11237011+AND+SRC%3AMED&format=json&resultType=core&pageSize=1`. Expect the same PMID and an inert bounded abstract or explicit missing-abstract status. |

At most two GETs, zero redirects or retries, one explicit approval each.
The service receives the public query or PMID selector, ordinary transport
metadata and client network address. No project material or interpretation
provider call is in this plan. Stop after a cancel, policy change, unexpected
destination, rate/terms concern, response rejection or absence of the
selected PMID in the discovery results. Do not substitute an unreviewed
record or provider. Record timings, attempt outcomes, observed bibliographic
identifiers and omissions. A fixture pass leaves this live trial unqualified.

The only broader coverage decision is whether to select a separate
general-web API. Evaluate a direct-query service with public-data retention
terms, fixed endpoint, bounded results and an explicit quota/cost ceiling
before adding credentials or calls. A biomedical index remains useful on
its own.

## Live qualification evidence

On 2026-11-10 the author authorized the two exact GETs above with a
US$0 ceiling. The qualification used candidate
`1f558ffe167ea73cae6fc6f3fe7a1ab72e2d3595`, the existing isolated
editable interpreter, a temporary synthetic USER profile, and the
production `rest-v2` route. The offline preflight matched both decoded
queries, encoded request URLs, HTTP request lines and headers, and the
approved limits. It exited 0 with zero network requests. Both URLs and
queries were displayed before dispatch.

| Evidence | Observed |
| --- | --- |
| Requests | One GET, the exact SEARCH in the approved plan. Send guard crossed at `2026-11-10T08:09:02.582Z`. Request SHA-256 `333b2bf8434baa7174f1a5c83c92560aa2decb93b189af21ca476b110f06e558`. |
| Transport | TLS 1.3 to the checked public IPv4 `193.62.193.80` with hostname verification for `www.ebi.ac.uk`. |
| Response | HTTP 404 with `text/html` headers at `2026-11-10T08:09:02.624Z`. The production status check rejected it as `research_http_rejected`. Search finished in 0.391 s. |
| Bounds | The 12 s deadline, 262,144-byte body limit, 327,680-byte HTTP framing limit and zero redirects were in effect. The 404 was rejected before body admission. No JSON or source text was accepted. |
| Source evidence | Zero discovered records were admitted. No RETRIEVE was attempted, so the run has no live PMID match, abstract timestamp, excerpt, or citation attribution. |
| Other activity | Zero retries, fallbacks, generation calls, credential disclosures or private context transfers. The GET used the anonymous public route without a billing account. |

The status establishes that the approved host answered this request over
TLS. The cause of the 404 is undetermined. The driver stopped at the first
failure and made no further requests. The successful end-to-end
Workbench author smoke remains gated on live search and retrieval.

The qualification used these monitored commands in the candidate.
`$P` resolves to the existing isolated Python. The driver is retained
with the receipts and refuses a second live run once the ledger exists.

```powershell
$P = (Resolve-Path './notes/ux3-web-venv/Scripts/python.exe').Path
$driver = 'notes/agent-runs/2026-11-10/ux3_web_europe_pmc_qualification.py'
& $P -I -B tools/agent/run_monitored.py --label ux3_web_europe_pmc_verify --review-after 30 --hard-timeout 60 -- $P -I -B $driver --verify-only
& $P -I -B tools/agent/run_monitored.py --label ux3_web_europe_pmc_live --review-after 30 --hard-timeout 65 -- $P -I -B $driver --execute-approved
```

The driver SHA-256 was
`e70f9f0cdd7ba777ba6d5d8fb728ad645ff26fbb2a7402eb82989f90d5011b68`
at verification and dispatch. Receipts under the candidate's
`notes/agent-runs/2026-11-10/` are
`ux3_web_europe_pmc_verify_090821.log` (exit 0),
`ux3_web_europe_pmc_live_090901.log` (exit 1), and
`ux3_web_europe_pmc_11237011_authorized.jsonl` (one guarded attempt and
one HTTP response).

## HTTP 404 investigation and path correction

On 2026-11-10 the author reported three PowerShell 7 HTTP 200 JSON
responses from the same Windows host. The reported hit counts were
427,337 for `p53`, 179 for the quoted genome search, and one for
`EXT_ID:11237011 AND SRC:MED`. The supplied command used
`Invoke-WebRequest` with the default GET, `-TimeoutSec 15`,
`-MaximumRedirection 0`, and no explicit proxy override.

The exact genome-search URLs, reconstructed from the supplied PowerShell
command and extracted from the original agent receipt, are:

```text
PowerShell (author, HTTP 200)
https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=%22initial%20sequencing%20and%20analysis%20of%20the%20human%20genome%22%20AND%20SRC%3AMED&format=json&resultType=core&pageSize=1

PyxCybSim (rest-v2, HTTP 404)
https://www.ebi.ac.uk/EuropePMC/webservices/rest/search?query=%22initial+sequencing+and+analysis+of+the+human+genome%22+AND+SRC%3AMED&format=json&resultType=lite&pageSize=8
```

| Evidence | Comparison |
| --- | --- |
| Request path | PowerShell used `/europepmc/webservices/rest/search`. The original production request used `/EuropePMC/webservices/rest/search`. The fixed path is a case-sensitive allowlist and wire component. |
| Method and query | The retained wire line was GET over HTTP/1.1. The two encodings use `%20` and `+` for spaces and decode locally to the same search text under query-parameter decoding. PowerShell used `core` with page size 1. The Assistant used `lite` with page size 8 for discovery. |
| Host and TLS | Both URLs name `www.ebi.ac.uk`. The original implementation explicitly set that Host header and TLS SNI and verified the certificate and hostname before the send guard. The retained peer was `193.62.193.80` over TLS 1.3. PowerShell peer and TLS metadata were unavailable. |
| DNS and proxy | PyxCybSim resolves only the fixed host to IPv4, validates every answer against its public-address policy, and connects to a checked numeric address without an application proxy. PowerShell did not override its proxy policy. The successful request's proxy use and DNS selection were unobserved. |
| HTTP result | The approved agent request received HTTP 404 `text/html` at `2026-11-10T08:09:02.624Z`. Both clients disallowed redirects. The author reported HTTP 200 JSON for the lowercase path. |

The confirmed integration mismatch is the case of the configured REST
path. The prior fixture derived its expected path from the implementation
constant, so it could not detect this mismatch. The new fake origin maps
the lowercase request lines to bounded JSON and returns HTTP 404 for the
old spelling. The pre-change fixture failed as expected. It also showed
that the old allowlist still accepted the superseded path. Those results
isolate path behavior locally. The live 404's sole cause remains
unproven because the author run also differed in encoding, result
projection, and page size, and did not capture peer or intermediary data.
A transient response also remains possible.

The adapter now uses the author-verified lowercase path for both
Preview and wire serialization, and identifies it as `rest-v3`.
The exact endpoint gate rejects the previous spelling and literal-IP
URLs. Search encoding and retrieval selection retain their existing
contracts. The correction retains DNS and SSRF checks, TLS hostname
verification, matching Host and SNI, direct transport, no redirects or
retries, response limits, cancellation, and separate exact consent. A
new route identity and the new request target require fresh approval.

The failed live candidate stays pinned at
`1f558ffe167ea73cae6fc6f3fe7a1ab72e2d3595`.
The original JSONL receipt and monitored log were preserved byte for
byte. Their SHA-256 hashes are
`a7b068071e5f4b9012ffc534ca45e2f98ea692494e4088386fe9bf69899ba20a`
and `b8c27cc9d0b87897e0c6565f436d1b2b39a730a2ca12c73648146e1c0c89f3ea`,
respectively. The investigation made zero live requests.

### Offline validation and independent review

The path-sensitive wire fixture and the superseded-path rejection
both failed before the production change. The final suite exercises
the corrected SEARCH and RETRIEVE lines, fixed Host and SNI, DNS
pinning, a terminal 404, forbidden URLs, and existing response,
cancellation, and research consent behavior. A focused regression
also verifies that a `rest-v2` Preview and public grant expire with
zero sends and cannot authorize a new `rest-v3` Preview.

Run from the candidate worktree with the existing isolated interpreter.
The first command records the pre-change reproduction.

```powershell
$P = './notes/ux3-web-venv/Scripts/python.exe'
& $P -I -B tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_research.py --timeout 90 --capture --maxfail 2 -- -p no:cacheprovider -k 'test_production_wire_uses_observed_europe_pmc_path or superseded-path'
$env:QT_QPA_PLATFORM = 'offscreen'
& $P -I -B tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_research.py tests/gui/test_workbench_llm_research.py tests/test_llm_ipython.py tests/test_llm_assistance.py tests/test_llm_contracts.py tests/test_llm_connection.py tests/test_llm_source_integration.py --timeout 180 --capture --maxfail 4 -- -p no:cacheprovider
$P = (Resolve-Path $P).Path
& $P -I -B tools/agent/run_monitored.py --label ux3_web_epmc_path_ruff --review-after 30 --hard-timeout 60 -- $P -I -B -m ruff check core/llm/research_europe_pmc.py tests/test_llm_research.py
```

| Check | Result | Log under candidate `notes/agent-runs/2026-11-10/` |
| --- | --- | --- |
| Pre-change path reproduction | Exit 1, two expected failures. | `pytest_sandbox_tests_test_llm_research.py_092517.log` |
| Final offline regression | Exit 0, 509 passed. Native QSettings snapshots matched. | `pytest_sandbox_tests_test_llm_research.py_tests_gui_test_workbench_llm_research.py_tests_test_llm_ipython.py_t_092830.log` |
| Scoped Ruff | Exit 0. | `ux3_web_epmc_path_ruff_092829.log` |

Independent static review passed the two-line production delta and
regression fixtures. The reviewer confirmed the old receipt and
qualification driver hashes, checked exact path and route-revision
freshness, and verified that the evidence then left the live cause
unresolved. The corrected route awaited live verification at the close
of the offline investigation.

### Authorized single-request verification

On 2026-11-10 the author approved one GET through `rest-v3` with the
same search terms, parameter encoding, result type and page size as
the recorded 404. The offline preflight matched the complete wire
request and limits on candidate `a5d821cf5433460ee6362c73457741ef37a4a142`
and exited 0 with zero requests. This exact GET was displayed before
dispatch:

```text
GET https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=%22initial+sequencing+and+analysis+of+the+human+genome%22+AND+SRC%3AMED&format=json&resultType=lite&pageSize=8
```

| Evidence | Observed |
| --- | --- |
| Attempt | One anonymous GET. The send guard crossed at `2026-11-10T08:34:53.678Z`. Request SHA-256 `d7f797bdd9d81177c38ab2f3a8193c19a6a4addd8bfab9187f38b318848ae06b`. |
| Response | HTTP 200, `application/json`, at `2026-11-10T08:34:53.963Z`. TLS 1.3 to the same checked IPv4 `193.62.193.80` as the original run. |
| Bounds | Search completed in 0.531 s. The body was 6,951 bytes and the transport read 7,390 HTTP bytes including framing. Both were within the original bounds of 262,144 and 327,680 bytes respectively. The deadline remained 12 s. |
| Discovery | Europe PMC reported 179 hits. The bounded page yielded eight records with source metadata and zero abstract excerpts. The selection gate rejected discovered metadata as evidence. PMID `11237011` was outside the eight returned records. |
| Scope | Zero redirects, retries, fallbacks, retrievals, generation calls and credential or private-context transfers. The request used the public route without a billing account. |

The recorded request lines differ only in the case of the fixed path,
and the verified HTTP headers and peer match. The HTTP 200 confirms that
the corrected path works with PyxCybSim's original query encoding and
discovery parameters. The comparison supports the path mismatch as the
explanation for the earlier failure. The two attempts occurred at
different times, so an external change between them remains unobserved.
The result qualifies SEARCH for this route and query. Live RETRIEVE and
answer citation validation require separate evidence.

The driver used the existing isolated interpreter and a temporary
synthetic USER profile. It records a one-shot ledger before dispatch.

```powershell
$P = (Resolve-Path './notes/ux3-web-venv/Scripts/python.exe').Path
$driver = 'notes/agent-runs/2026-11-10/ux3_web_epmc_rest_v3_search.py'
& $P -I -B tools/agent/run_monitored.py --label ux3_web_epmc_rest_v3_verify --review-after 30 --hard-timeout 60 -- $P -I -B $driver --verify-only
& $P -I -B tools/agent/run_monitored.py --label ux3_web_epmc_rest_v3_live --review-after 30 --hard-timeout 45 -- $P -I -B $driver --execute-approved
```

Both commands exited 0. The logs in the candidate's dated receipt
directory are `ux3_web_epmc_rest_v3_verify_093427.log` and
`ux3_web_epmc_rest_v3_live_093453.log`. The ledger
`ux3_web_epmc_rest_v3_search_authorized.jsonl` retains the recorded
request, response metadata and source provenance. Its SHA-256 is
`ef5c235be85577d8c91472549e9cb2b64508c560a7430e0e630a045dbf6ca4af`.
The driver SHA-256 at verification and dispatch was
`0fb35db27f1b103d81e6e8700d22826efe7794d1bc3cca19438a5af903af2c3a`.

## Independent review

The initial read-only reviewer worked in a separate agent context against
the candidate worktree. They traced Research Preview through transport
and queued delivery, inspected the existing authority and rendering paths,
and checked the relevant documentation and fixtures. Their static verdict
was **changes required**.

| Severity | Initial finding |
| --- | --- |
| P1 | The research query bypassed the ordinary Assistant's recognized-secret check. |
| P1 | Unscoped shared generation could accept another research owner's excerpt selection when both owners shared a state store. |
| P2 | The default TLS context could honor an ambient key log setting. |
| P2 | The byte counter covered the response body and left HTTP framing, interim responses and trailers outside the reviewed cap. |
| P2 | Changing the discovered row could leave the earlier record's retrieval Preview actionable. |
| P2 | Revoked queued responses could still expose source metadata through Audit or the evidence registry. |
| P2 | Workbench could retain abstract rows after the shared store evicted them, leaving unbounded stale selections. |
| P2 | An unclosed model Markdown fence could absorb the locally attributed citations. Copy and restored conversation presentation could differ. |

These findings were assigned to a distinct implementation agent for
corrective cycle 1. The reviewer evaluated source and policy boundaries
without executing tests, launching a notebook or accessing the Internet.
The first re-review closed all eight findings. It found a P2 edge when the
displayed **Use permission** action outlived the grant and a P3 stale-list
issue after a valid empty search. Cycle 2 binds the action to the rendered
grant identity, expires the associated Preview on loss of permission and
clears old discovery rows after a published empty result. It also uses
PMID citation markers in ordinary presentation and fits Research into the
existing Conversation action row.

The second independent static review passed. It confirmed exact grant ID
binding through dispatch and deferred publication, fail-closed expiry,
current empty-result handling, and selected PMID markers tied to the
exact capture manifest. Workbench keeps attribution separate from
provider Markdown and restores it with the owning turn in RAM.
`git diff --check` exited 0 in review. This closes two corrective cycles.

## Validation and preservation

The exact cached baseline is `0530e647bfc3a8eeb471769573a333f0deb75f15`.
The implementation uses `codex/l6-ux3-web-research` in
`notes/worktrees/ux3-web-research`. A detached `ux3-web-baseline-check`
worktree reproduces the prior Workbench exceptions. The source review
covers shared research and Europe PMC transport, AssistanceService,
the native adapter and the Workbench service, worker, research page and
conversation display. The inspection included the AGENTS and Copilot
instructions, operational guide, module/notebook prompts, roadmap,
UX3-P0 and accepted UX3-2/2S/2E reports, UX2-E and RDX3 source-context
contracts, installed provider SDK schemas and the adjacent regression tests.

Editable installation and import verification used a worktree-local
virtual environment derived from installed Python 3.12.13. The initial
restricted Conda invocation failed before project execution. A managed
candidate-only install with indexes disabled first failed when pip
requested isolated build dependencies (`install_editable_003157.log`,
exit 1). Using the already installed build tools passed
(`install_editable_003244.log`, exit 0). The operative `om_env` binding
resolved to `ux3-2s-2e-structured-effort` at opening and closeout. Both
`core` and `gui` resolved to the candidate in its isolated interpreter.

### Commands

Run the following in the candidate worktree. The canonical wrapper
selects `sandbox and not slow` and records the expanded child command.
The fixtures make no Internet or real-provider calls. The Windows
credential-store round trip and saved-notebook execution were excluded.

```powershell
$P = './notes/ux3-web-venv/Scripts/python.exe'
& $P -I -B tools/agent/env_check.py
$core = @(rg --files tests -g 'test_llm_*.py' |
    Where-Object { $_ -match '^tests[\\/]test_llm_' -and $_ -notmatch 'test_llm_ipython_kernel\.py$' } |
    Sort-Object) + @('tests/test_runtime_detection.py')
& $P -I -B tools/agent/run_tests.py --scope sandbox --paths $core --timeout 300 --capture --maxfail 8 -- -p no:cacheprovider -k 'not native_windows_synthetic_roundtrip_and_cleanup'

$env:QT_QPA_PLATFORM = 'offscreen'
& $P -I -B tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_research.py tests/gui/test_workbench_llm_research.py --timeout 150 --capture --maxfail 6 -- -p no:cacheprovider
$gui = @(
    'tests/gui/test_workbench_llm_budgeting.py'
    'tests/gui/test_workbench_llm_workflows.py'
    'tests/gui/test_workbench_llm_profile_editor.py'
    'tests/gui/test_workbench_llm_execution.py'
    'tests/gui/test_workbench_llm_r2.py'
    'tests/gui/test_workbench_info_service.py'
    'tests/gui/test_workbench_llm_sessions.py'
    'tests/gui/test_workbench_llm_semantic_history.py'
    'tests/gui/test_workbench_source_integration.py'
    'tests/gui/test_workbench_source_qualification.py'
    'tests/gui/test_workbench_llm_continuity.py'
    'tests/gui/test_assistant_context_recovery.py'
    'tests/gui/test_assistant_document_workflow.py'
    'tests/gui/test_workbench_llm_memory_ux.py'
    'tests/gui/test_workbench_llm_research.py'
)
$exceptions = 'test_precise_oversize_error_excerpt_and_failed_selection_blocks_send or test_help_scope_excludes_theory_and_local_book_paths or test_long_route_combined_state_retains_readable_conversation'
& $P -I -B tools/agent/run_tests.py --scope sandbox --paths $gui --timeout 350 --capture --maxfail 12 -- -p no:cacheprovider -k "not ($exceptions)"

& $P -I -B tools/agent/inspect_notebook.py experiments/tests/native_ipython_assistant_smoke.ipynb --errors --large-outputs
& $P -I -B tools/agent/check_notebook_portability.py experiments/tests/native_ipython_assistant_smoke.ipynb
& $P -I -B tools/agent/check_notes_lifecycle.py --today 2026-11-10
git diff --check
```

The baseline comparison ran in the detached checkout at the same commit
with `QT_QPA_PLATFORM=offscreen` and the separate offline editable
interpreter. This is the exact failing-case selection.

```powershell
$P = './notes/ux3-web-baseline-venv/Scripts/python.exe'
$exceptions = 'test_precise_oversize_error_excerpt_and_failed_selection_blocks_send or test_help_scope_excludes_theory_and_local_book_paths or test_long_route_combined_state_retains_readable_conversation'
& $P -I -B tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_r2.py tests/gui/test_workbench_info_service.py tests/gui/test_workbench_llm_continuity.py --timeout 180 --capture --maxfail 12 -- -p no:cacheprovider -k $exceptions
```

That comparison reproduced all eight pre-existing assertions (exit 1,
79 deselected). They concern the oversize attachment wording, existing
math delimiter text in Help, and six long-route tooltip cases. The
unfiltered cycle 1 candidate run recorded those same failures and 412
passes. The underlying baseline issues remain in their owning layers.
Keep the unfiltered receipts when interpreting the final scoped result.

Baseline log `pytest_sandbox_tests_gui_test_workbench_llm_r2.py_tests_gui_test_workbench_info_service.py_tests_gui_test_work_010459.log`
under the detached checkout's `notes/agent-runs/2026-11-10/`.
Candidate unfiltered log `pytest_sandbox_tests_gui_test_workbench_llm_budgeting.py_tests_gui_test_workbench_llm_workflows.py_tests_gui_t_010033.log`
under the candidate's dated log directory.

### Final saved-source results

| Scope | Outcome | Log under candidate `notes/agent-runs/2026-11-10/` |
| --- | --- | --- |
| Shared Assistant, profiles, providers, structured workflows, IPython, RAG, Sources and History | Exit 0. 1,879 passed, one native credential-store case deselected. | `pytest_sandbox_tests_test_llm_assistance.py_tests_test_llm_cache.py_tests_test_llm_capabilities.py_tests_test__010726.log` |
| Workbench offscreen, including UX3-2R connection behavior, 2S/2E, shared consent and new Research controls | Exit 0. 416 passed, eight baseline cases deselected. | `pytest_sandbox_tests_gui_test_workbench_llm_budgeting.py_tests_gui_test_workbench_llm_workflows.py_tests_gui_t_010726.log` |
| Focal research, including mocked DNS, numeric connection, TLS, HTTP framing and exact query serialization | Exit 0. 94 passed. These overlap the two regression scopes above. | `pytest_sandbox_tests_test_llm_research.py_tests_gui_test_workbench_llm_research.py_011051.log` |

Each run reported unchanged native QSettings. The initial focused core run
hit the Windows environment-variable length limit because pytest used
oversized fixture bodies as test IDs (72 passed, four setup/teardown
errors, exit 1, log ending `004922.log`). Short explicit IDs resolved
it. The initial GUI run exposed a case-sensitive expectation for a
status label (one passed, one failed, exit 1, log ending `005113.log`).
The fixture now compares the label case-insensitively.

Monitored `ruff check --output-format concise` over all changed Python
files reported one existing `I001` in a pre-existing Workbench reasoning
import block (exit 1, `ux3_web_ruff_final_011025.log`). The baseline check
on `gui/pyxcybsim_workbench/widgets/llm_assist.py` reported the same
diagnostic (exit 1, `ux3_web_ruff_baseline_010906.log` in the detached
checkout). The final candidate adds zero lint findings. The reviewed
Python files and their SHA-256 hashes are recorded in
`ux3_web_reviewed_python.sha256.txt`.

The notebook change adds one Markdown example and leaves the nine saved
code cells and outputs intact. Inspection found 14 cells, zero saved
errors and zero output bytes. Portability found zero findings. The code
in the Markdown example is user-run. The independent native Python
fixtures exercise the shared service without executing the notebook.

The edited implementation files are `core/llm/{research,research_europe_pmc,assistance,ipython}.py`
and the Workbench `llm_assist_service`, `llm_assist` viewmodel,
`assistant_research`, `assistant_transcript`, `assistant_sessions`,
`llm_assist` widget and `llm_execution_worker`. The two new fixture files,
packaged Assistant Help, saved notebook example, this report and the
additive roadmap entry accompany those sources. Source declarations,
scientific execution, time, units, solver, ZOH, observable, dataset and
metrics contracts retain their existing owners. The authority checks in
`contracts`, `client`, `state`, `workflows`, `source_context` and
`compaction_consent` retain their accepted implementation.

## Handoff

Europe PMC SEARCH is live-verified for the corrected lowercase path and
the authorized query. Live abstract retrieval and citation verification
remain open. General web service selection remains a separate increment.
A separately authorized UX3-GUI Professional Finish
can review Research in docked and floating Light/Dark layouts, keyboard
navigation, long query and excerpt readability, and attribution/Audit
discoverability. Publication, scientific result-producer work, L7 and
Jupyter AI ACP/MCP are separate phases. Jupyter AI remains an optional
post-L7 candidate.

**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**

## UX3-WEB-EPMC-R — PMID discovery, abstract retrieval and citations

Offline checkpoint before live approval.
**UX3-WEB-EPMC-R — OFFLINE READY / LIVE AUTHORIZATION REQUIRED.**

The focal campaign opened on `codex/l6-ux3-web-research` at
`782430be1506a5aac9024322e367e19a5ad368c8` in
`notes/worktrees/ux3-web-research`. The original reviewed implementation
`1f558ffe167ea73cae6fc6f3fe7a1ab72e2d3595`, 404 investigation record
`3f245e71d24f0a263028679ff917b4b6556dc3c3` and lowercase route correction
`a5d821cf5433460ee6362c73457741ef37a4a142` are ancestors. The published
baseline is `0530e647bfc3a8eeb471769573a333f0deb75f15`.

### Retained live evidence

The [historical 404](#http-404-investigation-and-path-correction) and the
[authorized broad search](#authorized-single-request-verification) stay in
their original ledgers. The first returned HTML HTTP 404. The lowercase
`rest-v3` route returned JSON HTTP 200 in 0.531 s, reported 179 matches and
admitted eight discovery records. The method, query parameters, headers
and reported IPv4 peer matched, with different path capitalization. This
supports the path-case explanation. The broad response did not contain
PMID `11237011` in its bounded page. The author's separate PowerShell
request by PMID returned one match. The focal offline checkpoint used zero
live GETs and zero real model requests. At that checkpoint, the selected
abstract and citation evidence for this PMID came from deterministic fixtures.

| Retained ledger under `notes/agent-runs/2026-11-10/` | SHA-256 |
| --- | --- |
| `ux3_web_europe_pmc_11237011_authorized.jsonl` | `a7b068071e5f4b9012ffc534ca45e2f98ea692494e4088386fe9bf69899ba20a` |
| `ux3_web_epmc_rest_v3_search_authorized.jsonl` | `ef5c235be85577d8c91472549e9cb2b64508c560a7430e0e630a045dbf6ca4af` |

### Selected publication contract

- Discovery uses `resultType=lite` on the existing lowercase REST search
  route. An exact `EXT_ID:<PMID> AND SRC:MED` query expects one matching MED
  record or an empty result. Discovery records carry metadata only, even if
  a response includes an abstract field.
- Selected retrieval prepares the same endpoint with `resultType=core` and
  `pageSize=1`. The Preview binds the selected source capture and exact GET.
  The response must agree with the requested MED identifier. A reported
  hit count is required for exact PMID discovery and retrieval. A missing
  or inconsistent count, multiple matches, duplicate records, duplicate
  JSON keys or conflicting identifiers prevent admission. General queries
  can still display returned discovery records when the count is absent.
- `ResearchSource` retains the canonical article link, source and record ID,
  PMID, API URL, originating query when present, UTC observation time,
  status, excerpt hash and limitations. `PublicationMetadata` adds the
  index-reported PMCID and bibliographic details. The adapter reads
  `authorString`, `journalInfo.journal.title` or `journalTitle`, indexed
  `firstPublicationDate` or `pubYear`, journal volume and issue, and
  `pageInfo`. DOI and PMCID are index assertions. When both captures carry
  either identifier, a conflict blocks admission. Missing optional fields
  stay absent. Bibliographic text is inert and bounded, with omissions for
  invalid or truncated fields. The excerpt has a 4,000-character cap.
- An abstract that is empty or unavailable leaves the record visible with
  its availability status and no selectable excerpt. Citations for admitted
  evidence bind the exact selected capture to its MED article. Workbench
  shows indexed bibliographic details in the source and answer views, with
  exact destinations, index identity and hashes in Research records.
- Workbench and `NativeAssistant` use the same retained captures for an
  ordinary Assistant Question. Preview shows the selected excerpt and
  indexed provenance under the existing context budget. The fake model
  fixtures prove that only that reviewed evidence reaches the model after
  independent UX2-E Send consent. Research approval applies to the research
  operation, and the interpretation is separate from source evidence and
  scientific validation.

### Focal validation

The change touches `core/llm/research_europe_pmc.py`, the shared source
record and retention check in `core/llm/research.py`, and the Workbench
research citation and Audit projection in `assistant_research.py`. The
permanent tests are `tests/test_llm_research.py` and
`tests/gui/test_workbench_llm_research.py`. One Markdown fixture line in
`experiments/tests/native_ipython_assistant_smoke.ipynb` supplies the
reported hit count. The scope uses the existing Assistant, state,
authorization and native notebook contracts, including UX2-E, and leaves
simulation and metrics outside the research path.

Run these commands from the candidate worktree. The canonical wrappers
record their expanded commands and exit codes under the dated agent-run
directory. The candidate interpreter resolves both Core and Workbench to
this worktree. The operative `om_env` resolves its editable package to
`notes/worktrees/ux3-2s-2e-structured-effort`.

```powershell
$P = './notes/ux3-web-venv/Scripts/python.exe'
& $P -I -B tools/agent/env_check.py
& $P -I -B tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_research.py --timeout 120 --capture --maxfail 4 -- -p no:cacheprovider -k 'exact_pmid_discovery or selected_retrieval_rejects or optional_bibliography or missing_selected_abstract or bind_preview_wire_and_citation'
& $P -I -B tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_research.py --timeout 90 --capture --maxfail 2 -- -p no:cacheprovider -k 'requires_the_reported_total'

$env:QT_QPA_PLATFORM = 'offscreen'
& $P -I -B tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_research.py tests/gui/test_workbench_llm_research.py --timeout 150 --capture --maxfail 5 -- -p no:cacheprovider
$paths = @(
    'tests/test_llm_research.py'
    'tests/test_llm_assistance.py'
    'tests/test_llm_contracts.py'
    'tests/test_llm_ipython.py'
    'tests/test_llm_connection.py'
    'tests/test_llm_source_integration.py'
    'tests/test_llm_workflows.py'
    'tests/test_llm_structured_outputs.py'
    'tests/test_llm_capabilities.py'
    'tests/gui/test_workbench_llm_research.py'
    'tests/gui/test_workbench_llm_workflows.py'
    'tests/gui/test_workbench_llm_budgeting.py'
)
& $P -I -B tools/agent/run_tests.py --scope sandbox --paths $paths --timeout 240 --capture --maxfail 4 -- -p no:cacheprovider
& $P -I -B tools/agent/run_monitored.py --label ux3_web_epmc_r_ruff --review-after 30 --hard-timeout 60 -- $P -I -B -m ruff check core/llm/research.py core/llm/research_europe_pmc.py gui/pyxcybsim_workbench/widgets/assistant_research.py tests/test_llm_research.py tests/gui/test_workbench_llm_research.py
$nb = 'experiments/tests/native_ipython_assistant_smoke.ipynb'
& $P -I -B tools/agent/inspect_notebook.py $nb --errors --large-outputs
& $P -I -B tools/agent/check_notebook_portability.py $nb
& $P -I -B tools/agent/run_monitored.py --label ux3_web_epmc_r_notes --review-after 30 --hard-timeout 60 -- $P -I -B tools/agent/check_notes_lifecycle.py --today 2026-11-10
git diff --check
```

The two `-k` commands record the expected failures before the corresponding
parser corrections. The other commands describe validation of the reviewed
candidate. Static notebook inspection and portability each exited 0.
The saved notebook has 14 cells, nine code cells, zero saved errors and
zero output bytes. Notebook execution was skipped for the Markdown-only
edit. NativeAssistant behavior was exercised from the saved Python tests.

| Scope | Result | Log under `notes/agent-runs/2026-11-10/` |
| --- | --- | --- |
| Initial exact-record regressions on the opening parser | Exit 1, four expected failures before `--maxfail` | `pytest_sandbox_tests_test_llm_research.py_095315.log` |
| Missing-count regression before the review correction | Exit 1, two expected failures | `pytest_sandbox_tests_test_llm_research.py_100238.log` |
| Final Core research and offscreen Workbench | Exit 0, 139 passed | `pytest_sandbox_tests_test_llm_research.py_tests_gui_test_workbench_llm_research.py_100332.log` |
| Final Assistant regressions including NativeAssistant, UX2-E, connection, source integration, structured outputs and Reasoning | Exit 0, 831 passed including the focal cases | `pytest_sandbox_tests_test_llm_research.py_tests_test_llm_assistance.py_tests_test_llm_contracts.py_tests_test__100437.log` |
| Scoped Ruff and notes lifecycle | Both exit 0 | `ux3_web_epmc_r_ruff_100331.log`, `ux3_web_epmc_r_notes_100604.log` |

The environment check exited 0 with zero required failures and an
optional Conda-hint warning for the isolated venv. Both final test
wrappers report `QT_SETTINGS_GUARD=UNCHANGED`. Candidate and operative
import provenance checks exited 0. The fixtures used synthetic profile
state. The local `main`, cached `origin/main` and cached UX3-2S/2E
acceptance archive resolve to `0530e647bfc3a8eeb471769573a333f0deb75f15`.

### Independent review

The separate reviewer examined the focal source and tests at
`b40bfecfb83a60c88730b7792bf91ff15280cddc`. They reported one P2. A core
response with `pageSize=1` and no `hitCount` could make its single visible
row selectable without establishing uniqueness. Both exact-operation
regressions reproduced the gap. One corrective cycle required an explicit
total for exact PMID operations and adjusted the notebook fixture. The
independent re-review **passed** exact source and test commit
`575b2161353ced8580a054f2d04428ac3665fcb8` with no actionable findings.
The reviewer checked fixed request identity, MED provenance, bounded inert
evidence, Workbench and NativeAssistant selection, separate Send consent,
transport bounds and cancellation. The final test logs cover those same
production and test bytes.

### Proposed live qualification and approval gate

Both operations disclose the public query `EXT_ID:11237011 AND SRC:MED`
and the shown response options to `www.ebi.ac.uk` at
`/europepmc/webservices/rest/search`. Use the fixed-host `rest-v3` transport
and approve each exact Preview separately. The second GET is conditional
on one usable discovery record for MED `11237011`.

```text
GET https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID%3A11237011+AND+SRC%3AMED&format=json&resultType=lite&pageSize=8
GET https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID%3A11237011+AND+SRC%3AMED&format=json&resultType=core&pageSize=1
```

The maximum budget is two anonymous HTTPS GETs and US$0. Each request has
a 12-second deadline, a 262,144-byte body limit and a 327,680-byte total
HTTP response limit. Expect HTTP 200 JSON with one MED discovery record
and then its indexed abstract where available. No credentials, project
sources, private conversation history or model generation enter this run.
There are zero redirects, automatic retries and fallbacks. Stop on a failed
or ambiguous discovery, changed request identity, limit, cancellation or
failed retrieval. Report a missing abstract as such.

Retain an attempt ledger with the displayed and actual request identities,
attempt count and times, HTTP status and media type, checked peer and TLS,
response bounds, returned MED/PMID and reported bibliographic fields, UTC
retrieval time, excerpt hash and omission flags. Verify that the admitted
excerpt and citation point to the same captured publication and exercise
evidence selection with a fake model. The citation URL is
`https://europepmc.org/article/MED/11237011`. The plan covers API requests
only. Opening the public article page would be a separate browser request.

### Workbench author smoke

Run the two live research steps only with their own authorized scope as
listed above. Use a fresh conversation so Research and session permission
start off. From the candidate worktree, the isolated launcher is
`./notes/ux3-web-venv/Scripts/pyxcybsim-workbench.exe`.

1. In Assistant, open **Research…**. Verify that Research starts disabled,
   then check **Enable Internet research for this conversation** and check
   that the backend says **Europe PMC**.
2. Enter `EXT_ID:11237011 AND SRC:MED` and choose **Review search**.
   Match the displayed URL to the first GET, choose **Authorize search**,
   and confirm the result appears as discovered metadata.
3. Select the record, choose **Review selected abstract**, compare with the
   second GET and choose **Authorize retrieve**. Verify that the retrieved
   excerpt and the readable citation show PMID `11237011`. **Research records**
   shows the API request and provenance if needed.
4. Check the retrieved excerpt and choose **Back to Question with selected
   excerpts**. Enter a question and prepare its ordinary Assistant Preview.
   Confirm the selected excerpt, its PMID and the model destination in
   Preview. Stop at Preview and confirm a separate Send decision would be
   required. This smoke uses no model request or article-page GET.

### Focal handoff

Europe PMC is scoped to biomedical discovery and MED abstract excerpts.
The exact PMID live qualification below and the interactive author smoke
have separate request budgets. UX3-WEB-G general-Web service selection
and qualification are a separate increment.

**C3-POLICY-01 — AUTHOR APPROVED / REGISTERED.**

**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**

## Authorized live qualification for PMID 11237011

**UX3-WEB-EPMC-R — LIVE RETRIEVAL AND CITATION QUALIFIED / AUTHOR SMOKE PENDING.**

On 2026-11-10 the author replied “Si, autorizo esos GETs.” to the two
exact GETs in the [focal plan](#proposed-live-qualification-and-approval-gate).
The authorization covered one `lite` discovery GET and, conditional on
the matching MED result, one selected `core` GET. The public query
`EXT_ID:11237011 AND SRC:MED` and displayed API options went to the
fixed host `www.ebi.ac.uk` only. The anonymous run used US$0, zero
redirects, retries or fallbacks, and zero real generation calls. It used
synthetic profile state and transmitted no credentials, project sources
or private conversation history. Each operation had its own Preview and
one-operation authorization.

```text
GET https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID%3A11237011+AND+SRC%3AMED&format=json&resultType=lite&pageSize=8
GET https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID%3A11237011+AND+SRC%3AMED&format=json&resultType=core&pageSize=1
```

The candidate was `85a6bab44dd31210a834aa0ff5a6f9cf50b21ed5`, with the
production and test bytes independently reviewed at
`575b2161353ced8580a054f2d04428ac3665fcb8`. Offline preflight used two
fixture responses and zero live requests. The live runner opened its
receipt ledger exclusively, verified the exact wire bytes before dispatch
and recorded two send-guard crossings. Both connections
used verified HTTPS with TLS 1.3 and checked IPv4 peer `193.62.193.80`.

| Operation | Attempt and response headers in UTC | Outcome | Bounds |
| --- | --- | --- | --- |
| Discovery `lite` | `09:38:15.643Z`, `09:38:15.722Z` | HTTP 200 `application/json`. `hitCount=1`. One MED `11237011` discovery record, zero abstract characters. Completed at `09:38:15.730Z`. | 0.484 s, 3,857 body bytes, 4,295 HTTP bytes. |
| Selected retrieval `core` | `09:38:15.874Z`, `09:38:15.924Z` | HTTP 200 `application/json`. `hitCount=1`. One matching abstract, observed at `09:38:15.978Z`. | 0.234 s, 34,075 body bytes, 34,567 HTTP bytes. |

The 12-second deadline, 262,144-byte body limit and 327,680-byte HTTP
limit applied per operation. The wire SHA-256 values from live dispatch
matched offline preflight for both exact requests.

| Operation | Wire SHA-256 | Response body SHA-256 |
| --- | --- | --- |
| Discovery | `ffcd26ce34da3939af62fd8e98c04d3441d96a85a022045ddaecee617eb1e801` | `e20e0eaa39d41a78052c8008483a80309c0f68d5dc0bf2884632946d987a0d71` |
| Retrieval | `13ca866dd44cb843160b5c3b482070c1a3fd4c45572c4e76c6e42c07541ef47b` | `63c3974c3512eee44e45d97b66db9e259eed03ec6930adf86633612df6e0fcb1` |

### Publication and citation evidence

The selected record was **Initial sequencing and analysis of the human
genome.** The index reported PMID `11237011`, source and record ID
`MED/11237011`, DOI `10.1038/35057062`, the indexed date `2001-02-01`,
and *Nature* 409(6822), pages 860–921. The indexed author list begins
with Lander ES, Linton LM and Birren B. The 512-character author field
was truncated and flagged. PMCID was unavailable. The admitted
abstract had 377 characters and 377 UTF-8 bytes, below its 4,000-character
cap. Its SHA-256 was
`47546b62605a5e9ffb8b782233e21037179f2970150ec6305fc91226e46d7338`.
The ledger retains that excerpt and the `abstract_only` omission flag.
[Europe PMC publication record](https://europepmc.org/article/MED/11237011)

The discovery record was ineligible for evidence selection. Retrieval
bound the selected discovery capture to the core Preview. The ordinary
NativeAssistant Preview then contained exactly the selected excerpt
and its indexed provenance. A research authorization was rejected as
Send consent, and a separate explicit Send with synthetic remote-egress
confirmation invoked one in-memory model call. The answer's
`[research:PMID-11237011]` marker resolved to the exact retained capture.
The Workbench citation formatter rendered the title, PMID, indexed DOI,
journal details, canonical article link and **Retrieved abstract** label.
Qualification matched the citation to the MED identifier in both API
responses. The request budget covered the API only. The citation page
and the interactive Workbench author smoke were outside this run.

### Execution receipts and closeout

From the candidate worktree, these monitored commands each exited 0.
The live command used the preflight-verified driver SHA-256 and an
exclusive ledger to prevent replay.

```powershell
$P = (Resolve-Path './notes/ux3-web-venv/Scripts/python.exe').Path
$driver = 'notes/agent-runs/2026-11-10/ux3_web_epmc_r_11237011.py'
& $P -I -B tools/agent/run_monitored.py --label ux3_web_epmc_r_11237011_verify --review-after 15 --hard-timeout 60 -- $P -I -B $driver --verify-only
& $P -I -B tools/agent/run_monitored.py --label ux3_web_epmc_r_11237011_live --review-after 15 --hard-timeout 45 -- $P -I -B $driver --execute-approved
& $P -I -B tools/agent/run_monitored.py --label ux3_web_epmc_r_live_notes --review-after 15 --hard-timeout 60 -- $P -I -B tools/agent/check_notes_lifecycle.py --today 2026-11-10
```

| Evidence under `notes/agent-runs/2026-11-10/` | SHA-256 |
| --- | --- |
| `ux3_web_epmc_r_11237011.py` | `add4f94b44090b85b29d8a106bf10111171df4f7a99b873855b8d50d0225ba68` |
| `ux3_web_epmc_r_11237011_verify_103719.log` | `e67c308be8755882bdd5644232cfffc164d1bc4c03a33ef9183a019bb8e0e8b1` |
| `ux3_web_epmc_r_11237011_live_103814.log` | `744c5e3c16309e0026e5794d866311485097fbb8bddee21ac9686fc4e60cab9f` |
| `ux3_web_epmc_r_11237011_authorized.jsonl` | `2c3deb5981663c3b7b66188aaaf353694cb15d79776a18a2dc8948dc4498634d` |

The historical 404 and broad-search ledger hashes matched their earlier
records. The notes lifecycle check exited 0 in
`ux3_web_epmc_r_live_notes_104128.log`. Core and Workbench imports resolved to the candidate. The
operative `om_env` continued to resolve to
`notes/worktrees/ux3-2s-2e-structured-effort`. Local `main` and the cached
published acceptance refs resolve to
`0530e647bfc3a8eeb471769573a333f0deb75f15`. This run used the prior
independent review and offline test evidence on identical production
and test bytes. Its repository changes are confined to documentation.

The [Workbench author smoke](#workbench-author-smoke) is pending. An
interactive live smoke requires the author's own two exact Research
approvals and stops at the ordinary Question Preview. Overall UX3-WEB
acceptance and UX3-WEB-G are separate decisions.

### Author smoke follow-up on permission guidance

The author encountered a blocked search with the local-only default profile.
The original message grouped user, project and profile restrictions and
appeared above the form. Workbench now shows the blocking permission next to
**Review search** and offers a shortcut to the relevant Assistant controls.
For a profile block, select an already permitted profile in the Assistant
dropdown, then review the same query again. That selection is scoped to the
request. Europe PMC is the research destination and Question Send still needs
its own approval.

The existing permission intersection and denial code remain the authority.
Independent review found that a successful permission save could leave a stale
notice visible. The correction clears the notice on save and keeps the query
for a fresh explicit Review. Independent re-review passed. The offline Core,
Research and Profile editor suite passed 158 tests with exit 0 and
`QT_SETTINGS_GUARD=UNCHANGED`. Scoped Ruff also exited 0.

```powershell
$P = './notes/ux3-web-venv/Scripts/python.exe'
$env:QT_QPA_PLATFORM = 'offscreen'
& $P -I -B tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_research.py tests/gui/test_workbench_llm_research.py tests/gui/test_workbench_llm_profile_editor.py --timeout 150 --capture --maxfail 3 -- -p no:cacheprovider
& $P -I -B tools/agent/run_monitored.py --label ux3_web_permission_notice_ruff --review-after 15 --hard-timeout 60 -- $P -I -B -m ruff check core/llm/research.py gui/pyxcybsim_workbench/widgets/assistant_research.py tests/gui/test_workbench_llm_research.py
```

Logs under `notes/agent-runs/2026-11-10/` are
`pytest_sandbox_tests_test_llm_research.py_tests_gui_test_workbench_llm_research.py_tests_gui_test_workbench_ll_111139.log`
and `ux3_web_permission_notice_ruff_111138.log`.

## UX3-WEB-EPMC-UX conversation-first correction

The author completed the interactive search, abstract, citation and
separate Send smoke. The follow-up requested fewer research approval
steps, an independent research permission decision, deliberate evidence
selection and parent-form wheel scrolling for inactive readers.

[UX3-WEB-UX-POLICY-01](../pyxcybsim_llm_v1_roadmap.md#3760-ux3-web-ux-policy-01--conversation-first-minimally-intrusive-authorized-research)
revises the mandatory per-operation click sequence for ordinary public
research. Exact request binding, USER and PROJECT restrictions,
revocation and separate model Send remain in the shared authority.
The local correction started from `a1ad9db220ecaef126bf16844cb1a28596d5cfa6`.
The reviewer passed the production and test bytes at
`079630b39696587c6c956fc5b8023d6ed3ec1139`.

The [focal validation and author smoke](l6_ux3_web_epmc_ux.md) record
fixture-based discovery, abstract and full-text behavior, Qt interaction,
authorization regressions, scoped test results and the proposed exact
live plan. The historical records above retain their original evidence
and scope. New live qualification and author acceptance remain separate.

**C3-POLICY-01 — AUTHOR APPROVED / REGISTERED.**

**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**
