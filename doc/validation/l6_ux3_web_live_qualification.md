# UX3-WEB final live qualification attempt (2026-11-12)

**Acceptance gate: FAIL. No publication. UX3-GUI not started.**

## Candidate and evidence baseline

GitHub reported its default branch as main and both remote HEAD and main at
`0530e647bfc3a8eeb471769573a333f0deb75f15`. This is the merge base and an
ancestor of local candidate `d00b63d816bf24c251250748cf322fe7806b32a9`
on `codex/l6-ux3-web-ux2-general`. Since reviewed source and tests
`cbfeece68d82e33aac47f9b2cf290b88fc1176f6`, the candidate has documentary
changes only. The pre-existing author change to
`doc/validation/l6_ux3_web_general_research.md` was preserved byte for byte
(SHA-256 `db7940619876dcd9ede65a309bccc635c080316c2257a2c4e6e615ab4bdf7bf3`).

The QF interpreter at `notes/ux3-web-qf-venv/Scripts/python.exe` imported
Core and Workbench from the exact candidate worktree (PySide6 6.11.3,
pypdf 6.21.4). No installation change was needed. Inspection covered repository
instructions and the operational guide, the roadmap, the four UX3-WEB
reports, Assistant Profiles and Workflows Help, the shared research adapters,
direct HTTPS, PDF worker, permission and provenance paths, the fixture
launcher and relevant saved test receipts. The affected layers are shared
Assistant research, native Workbench verification and documentation. No
production or test source changed. Scientific models, simulation, metrics and
external runtimes were outside this qualification.

The [QF report](l6_ux3_web_qf.md) retains the route and policy matrix and
historical results: 2,030 broad Core, 257 research/PDF, 199 structured-output
and Reasoning, 155 offscreen Workbench, 78 native Windows Qt, and one private
IPython-kernel pass. These scopes overlap and are not additive. Exclusions,
the optional MathJax-runtime failure and the historical wording-assertion
failure remain in that report. A broad rerun was unnecessary.

## A1 — Marginalia: one GET, HTTP 429

The [official Marginalia v2 API guide](https://about.marginalia-search.com/article/api/)
agrees with the adapter: `api2.marginalia-search.com`, `/search`,
`query` and `count`, with the shared `API-Key: public`
test header. The service warns that the shared key frequently encounters
rate limits. The test was non-commercial; the guide identifies
CC BY-NC-SA 4.0 terms for non-commercial access. The rejected response
contained no accepted search license metadata or search records.

The disposable monitor prepared the request through the shared production
NativeAssistant, used explicit application authorization for the exact public
request, and delegated to the original Marginalia adapter and HTTPS transport.
An exclusive on-disk marker was written before exchange. The actual request
was compared byte for byte to this preflight contract (CRLF, final blank line):

```http
GET /search?query=OpenModelica+Scripting+API&count=5 HTTP/1.1
Host: api2.marginalia-search.com
Accept: application/json
Accept-Encoding: identity
Connection: close
User-Agent: PyxCybSim-Research/1
API-Key: public

```

| Field | Receipt |
| --- | --- |
| Exact URL | `https://api2.marginalia-search.com/search?query=OpenModelica+Scripting+API&count=5` |
| Request ID | `b3e1a952f9e04e819c56d061b5943fa2` |
| Preview identity | `063c006eb5d414a89fc662fd47ae504813aa5b2482b1ee5fe546a81cd29cf165` |
| Authorization | `07522848640a4ed0850845239cfcefe4` (exact request; no session grant) |
| Request SHA-256 | `5fa73072c1160af6734433bedbe09b648c668d987f120473155a69eb9ec052a7` |
| Effective destination | `193.183.0.162:443`, pinned public IPv4, SNI `api2.marginalia-search.com` |
| TLS | 1.3, `TLS_CHACHA20_POLY1305_SHA256`, `CERT_REQUIRED` and hostname verification |
| Peer certificate DER SHA-256 | `a3d008611f8493a6cbbd271dcb457e4c96e6d52787a8807f8d0df1cb21ce82f6` |
| HTTP | `429 Too Many Requests`, `text/plain;charset=utf-8`, no Location or Retry-After |
| Size and elapsed | 345 HTTP bytes read including framing; declared body 18 bytes; 0.453 s for authorization and execution |
| Body hash and citations | No accepted body or body digest: production rejects HTTP 429 before body extraction. Zero normalized rows, zero citations. |
| Application result | `research_quota_or_rate_limit`; exact scope and verified transport confirmed; functional live search failed. |

The production limits were 12 s, 262,144 body bytes, 327,680 HTTP response
bytes, five results, one GET, zero redirects and no retry or fallback.
The upstream throttle mechanism and quota reset time were not established.
No result link or subresource was fetched. No source change can be justified
by this provider response. Any later Marginalia GET needs fresh authorization.

## A2 — Nature PDF: blocked before dispatch

The [historical Europe PMC receipt](l6_ux3_web_research.md#publication-and-citation-evidence)
establishes *Initial sequencing and analysis of the human genome*, PMID
`11237011`, DOI `10.1038/35057062`, *Nature* 409(6822), 860–921.
The [QF report](l6_ux3_web_qf.md#live-qualification-proposals) does not establish
publisher PDF access. The exact URL supplied for preflight,
`https://www.nature.com/articles/35057062.pdf`, is accepted syntactically
by the production selected-document route with explicit PDF expectation.
The isolated parser was available. The prepared request SHA-256 was
`b485e5d2da0909f9fc76861019bcc36779d9180d14585315d00021388beaf370`.

The available metadata does not independently establish that the exact URL
serves this PDF for automated public retrieval, or that the document fits the
524,288-byte body and 589,824-byte HTTP response caps. The cited journal page
range is not evidence of file size. No HEAD or GET was made. No access
restriction, HTTP status, signature, digest, document page count, text
extraction, admission or model input was observed for the publisher document.
The authorized publisher GET remains unconsumed. A later dispatch requires
attribution, public access and compatible size evidence, or a separately
authorized revision to the preflight scope. The synthetic PDF below does not
substitute for any of this evidence.

## A3/A4 — Workbench and model use

Computer Use opened the native Windows Workbench at Qt device pixel ratio
1.0 from the isolated candidate. The transcript retains actual captures.
Research Settings listed the scientific and general backends separately;
the Marginalia setting disclosed non-commercial test access and shared
quota. Saving it in the disposable USER profile left research permission
off. The Conversation query opened a compact permission review identifying
Marginalia, the exact public query and the selected-link scope. Cancellation
returned to Conversation, preserving the draft. The independent
`fixture-remote` profile opened a different approval flow with its
destination, zero selected sources, no fallback, and an exact payload
view. Review did not authorize sending. The launcher blocked sockets,
browser launches and credential resolution; its native exit ledger was
`counts: {}`. No live search results, publisher PDF, or source reuse
could be inspected in this native run. The 429 came from the shared
production route outside the GUI, not from the GUI fixture.

The separate saved-file `--check` probe verified synthetic Europe PMC,
PubMed, Marginalia discovery, public HTML, public PDF page extraction and a
LOCAL fixture answer citing a selected abstract. This is offscreen fixture
evidence. Prior native fixture evidence for PDF page selection and citation,
conversational follow-up and explicit reuse remains in the QF report.

Actual OpenAI API requests: **0**; tokens: **0**; expenditure: **US$0.00**.
No publisher bytes or project-private inputs were sent to a model.

## Receipts, independent review and publication decision

From the candidate root, with `$PyxQf` pointing to the isolated interpreter:

| Validation command (after the interpreter's `-I -B`) | Exit | Log under `notes/agent-runs/2026-11-12/` |
| --- | --- | --- |
| `tools/agent/run_monitored.py --label ux3_web_marginalia_preflight --review-after 300 --hard-timeout 60 -- $PyxQf -I -B notes/agent-runs/2026-11-12/ux3-web-live-qualification/marginalia_once.py` | 0 | `ux3_web_marginalia_preflight_213236.log` |
| Same probe with label `ux3_web_marginalia_live` and `--dispatch` | 3 (429; attempt consumed) | `ux3_web_marginalia_live_213310.log` |
| `tools/agent/run_monitored.py --label ux3_web_live_qualification_native --review-after 300 --hard-timeout 1200 -- $PyxQf -I -B tools/agent/ux3_web_research_smoke.py --state-dir <fresh-native-state>` | 0 | `ux3_web_live_qualification_native_213022.log` |
| Same launcher with label `ux3_web_live_qualification_offline`, hard timeout 90, fresh state and `--check` | 0 | `ux3_web_live_qualification_offline_213622.log` |

The independent reviewer inspected candidate security and source identity,
the exact live receipt and persisted marker, and the historical test
results. The reviewer found no material source regression and confirmed
that 429 demonstrates bounded failure behavior, not a successful search.
The independent PDF preflight confirmed the missing access and size
evidence. The acceptance result is **FAIL**, even though TLS and the local
consent walkthrough worked. There is no accepted or published UX3-WEB SHA.
No PR, push, merge, or UX3-GUI branch was started.

**C3-POLICY-01 — AUTHOR APPROVED / REGISTERED.**

**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**

## Resumed qualification (2026-11-13)

**Decision: live PDF qualified by captured-byte replay after correction.
Live general Web search remains unqualified. Publication and UX3-GUI remain gated.**

The resumed work started from candidate SHA d00b63d816bf24c251250748cf322fe7806b32a9
and GitHub main SHA 0530e647bfc3a8eeb471769573a333f0deb75f15. The tested
PDF correction and regression are in f952be5fa1f0f2e4e7434b5db4557b693753ccd5.
The editable interpreter is notes/ux3-web-qf-venv/Scripts/python.exe,
Python 3.12.16, PySide6 6.11.3 and pypdf 6.21.4. Core and Workbench resolve
to this candidate worktree. The author's smoke edit retained SHA-256
db7940619876dcd9ede65a309bccc635c080316c2257a2c4e6e615ab4bdf7bf3.

### Request ledger

The monitored launchers used NativeAssistant and the original direct HTTPS
transport. Each exact Preview received an explicit application authorization.
The launcher compared the outgoing request to the prepared wire bytes and
persisted one exclusive attempt marker per slot. The receipts have one send
per slot, TLS 1.3 with certificate and hostname verification, and zero
redirect following, automatic retry or provider fallback. Times below are
Europe/Madrid. Byte counts in the HTTP column include framing.

| Slot and exact GET | Result | Peer | HTTP bytes / time | Log suffix |
| --- | --- | --- | --- | --- |
| Marginalia 1, https://api2.marginalia-search.com/search?query=OpenModelica+Scripting+API&count=5 | 429, declared text/plain body 18 bytes, no Retry-After, no results or citations | 193.183.0.162:443 | 345 / 0.468 s | marginalia_1_002832 |
| Nature PDF, https://www.nature.com/articles/35057062.pdf | 303, text/html, Location on idp.nature.com, rejected before following | 151.101.0.95:443 | 744 / 0.281 s | pdf_1_002844 |
| JOSS static publisher PDF, https://www.theoj.org/joss-papers/joss.05480/10.21105.joss.05480.pdf | 200, application/pdf, 218,207 bytes, production parser initially denied | 172.67.201.104:443 | 219,287 / 0.813 s | pdf_2_002907 |
| JOSS publisher PDF, https://joss.theoj.org/papers/10.21105/joss.05480.pdf | 200, application/pdf, identical 218,207 bytes, production parser initially denied | 13.248.131.213:443 | 219,363 / 1.625 s | pdf_3_003110 |
| Marginalia 2, identical request to Marginalia 1 | 429, declared text/plain body 18 bytes, no Retry-After, no results or citations | 193.183.0.162:443 | 345 / 0.266 s | marginalia_2_003424 |

All five monitored live invocations exited 3 for the documented unsuccessful
application result. The historical 429 above is separate. The resumed
Marginalia requests were 5 minutes 52 seconds apart while PDF work advanced.
The [official Marginalia v2 guide](https://about.marginalia-search.com/article/api/)
documents the shared development key and frequent rate limiting. These
requests used the non-commercial public test route. The 429 bodies were
rejected before production body extraction. The exact wire SHA-256 for both
was 5fa73072c1160af6734433bedbe09b648c668d987f120473155a69eb9ec052a7.
Request IDs were 3eb43f9bacd04eda814c4672548a8328 and
f8aaa23d992a470384d0e8eac5296aab.

The current USER preferences showed general search disabled and no configured
SearXNG instance and engine. Operator documentation did not establish a
public origin compatible with keyless automated JSON and one explicit
engine. [PrivAU](https://priv.au/api) requires a key.
[Utilibre](https://github.com/mycelibre/utilibre/blob/main/docs/searxng-engine-review.md)
documents anonymous HTML access only. The
[Kairosys configuration](https://github.com/kairosys/searxng/blob/main/README.md)
locks categories, so the [SearXNG query adapter](https://raw.githubusercontent.com/searxng/searxng/de722ab1b/searx/webadapter.py)
will not honor engines= as required. The
[official Search API guide](https://docs.searxng.org/dev/search_api.html)
makes JSON an instance-level setting. No search or API probe was sent to a
SearXNG instance. Remaining allowance is 0 of 2 Marginalia, 2 of 2 SearXNG,
and 0 of 3 PDF GETs. OpenAI usage is 0 requests and 0 tokens, US$0.00 against
the cumulative US$0.50 ceiling.

### PDF source, correction and evidence

[Crossref's publisher deposit](https://api.crossref.org/works/10.1038/35057062)
establishes the exact Nature version-of-record PDF URL. Its 303 response
supplied no PDF. The alternative is *PAS: a Python Anesthesia Simulator for
drug control* by Aubouin-Pairault, Fiacchini and Dang, JOSS 8(88), 5480, DOI
10.21105/joss.05480, CC BY 4.0. The [editorial record](https://joss.theoj.org/papers/10.21105/joss.05480)
and [publisher's source metadata](https://api.github.com/repos/openjournals/joss-papers/contents/joss.05480)
bind the title and DOI to the served bytes. Both official delivery URLs
served %PDF-1.5 and SHA-256
ed5d05b1d7f6dfe1c7aa96b947b1e8bc30d68425d00e8e1e6361faed221dcf71.
The final retained download also matched the publisher's Git blob ID
d25e310ac7eb14b98a36b8a2fb2bf4829159ac1d. The Nature and JOSS wire bytes,
exact request and authorization identities, headers, and TLS certificate
digests are in the corresponding raw logs.

Both live JOSS downloads passed HTTP, MIME and size, then the initial
worker rejected a lazy standard-library file open. The monitor retained
the final bounded download, and isolated offline diagnosis identified
UTF-16BE decoding in pypdf's embedded ToUnicode handling. A synthetic
one-byte source map also requires the charmap codec. The regression
reproduced the original worker error. The correction preloads those two
fixed standard codecs before installing the same deny hook. The HTTP limits,
PDF resource ceilings, input-driven I/O restrictions, provenance and model
authorization contracts are unchanged. There are no new dependencies.

Saved-file replay of the digest-verified publisher capture ran the corrected
production worker and Assistant preparation. It verified six physical pages
with 4,000, 3,648, 3,420, 3,226, 3,821 and 3,318 characters respectively.
Page 1 hit the per-page cap. The capture is text-layer only, with partial
capture and no OCR claim. Explicitly selected page 2 entered Preview as
research:a42420375d03afcf-S2 with excerpt SHA-256
08ff1418f1f79a5a6d9f1b67af260748b10f32b938051e772878b8cdda3ca152.
The input bytes and receipt are retained only under ignored notes.

The Windows Workbench walkthrough used the same captured bytes with sockets,
credential resolution and browser opening blocked. Screenshots are in the
native Computer Use transcript. A deterministic Marginalia fixture exercised
the permission and discovery UI. The panel marked the result as a search
snippet and indicated that the page had not been retrieved. The unrelated
JOSS URL was deliberately submitted and approved separately. The native
walkthrough verified six extracted pages, explicit page 2 admission, exact
Preview URL, page, digest and handle, and citation after LOCAL fixture Send.
The local follow-up preserved the conversation and sent no newly attached
research excerpt. Reuse attached the page again without another retrieval.
The remote fixture review identified the destination and selected excerpt,
required a separate confirmation, and preserved the draft on decline.
The ledger records one synthetic search, one real-byte replay, and two local
fixture invocations carrying one and then zero research sources. No actual
remote model received the PDF or its extracted text.

### Validation and publication gate

Commands below used the isolated editable interpreter with -I -B. Logs are
under notes/agent-runs/2026-11-13/. Each live launch used
tools/agent/run_monitored.py with review-after 300 and hard-timeout 60,
followed by the same interpreter and
notes/agent-runs/2026-11-13/ux3-web-resumed/live_once.py ROUTE SLOT
--dispatch, with --url for the two JOSS routes. The exact commands and exit
codes are recorded in ux3_web_resumed_LOG_SUFFIX.log.

| Check | Exit and result | Log |
| --- | --- | --- |
| Canonical run_tests.py, sandbox, tests/test_llm_research_pdf.py, -k embedded_unicode_map, before correction | 1, reproduced worker denial | pytest_sandbox_tests_test_llm_research_pdf.py_003224.log |
| Canonical run_tests.py, sandbox, the PDF, adapters, configured research, configured Workbench research and generation-consent files | 0, 76 passed, QSettings unchanged | pytest_sandbox_tests_test_llm_research_pdf.py_tests_test_llm_research_adapters.py_tests_test_llm_research_conf_003442.log |
| run_monitored.py, replay_workbench.py with disposable state and --check | 0, captured bytes, six physical pages and page 2 admitted, no model call | ux3_web_resumed_final_pdf_probe_003817.log |
| run_monitored.py, replay_workbench.py with disposable native state | 0, Windows at device pixel ratio 1.0 and walkthrough above | ux3_web_resumed_captured_pdf_native_003508.log |
| run_monitored.py, Ruff on the two changed Python files | 0 | ux3_web_resumed_ruff_003908.log |

The full regression selection and exact options are in the wrapper receipt.
The interim UTF-16BE-only version had one test failure in the same suite,
recorded in the log ending 003257. The existing full campaign test matrix
was not repeated. Its historical exclusions and failures remain above and
in the QF report. Scientific computation and external simulation runtimes
were outside the changed layer.

Independent review passed the focal source correction, saved regression,
captured PDF extraction and native evidence. The overall acceptance gate
remains unmet because the two permitted search backends produced no live
general Web results. GitHub main is protected and remains at
0530e647bfc3a8eeb471769573a333f0deb75f15. An eventual publication uses an
ordinary PR with an eligible GitHub approval. The independent source review
is separate. No branch was pushed, no PR was opened, and UX3-GUI did not
start. To resume general Web qualification, provide an eligible HTTPS
SearXNG origin with the operator's automated JSON allowance and one enabled
engine, or authorize a revised search route.

## General Web recovery (2026-11-13)

**Technical acceptance passed with Mwmbl and the previously qualified JOSS PDF.**

Starting source was the local qualification closeout
bb214812d688e154984a3da45a9d75dd8c78d81f. The tested optional Mwmbl
adapter, USER preference, Workbench, Help and tests are
8fce0e1d03e0c171b67e2b1cd8b72da3a041e690. The original author-owned
edit to the general research report remains unstaged and excluded. Core
and Workbench were imported from this worktree by the isolated Windows
Python 3.12.16 interpreter under notes/ux3-web-qf-venv, with PySide6 6.11.3
and pypdf 6.21.4.

The [official developer API](https://developer.mwmbl.org/) documents one
anonymous GET with the q parameter, 1 request per second and 1,000 per month
per IP. No credential or payment method is needed. Its [terms](https://developer.mwmbl.org/terms/)
identify CC BY-NC-SA 4.0 for API result metadata, subject to original rights.
The [privacy policy](https://mwmbl.org/privacy) describes possible forwarding
to external sources and keyword indexing. This is disclosed before consent.
The preference remains opt-in. No automatic provider fallback is added.

One actual production request was sent under a freshly bound, explicit
application authorization. The persisted one-attempt marker and raw
receipt give this evidence:

| Field | Value |
| --- | --- |
| Exact GET | https://api.mwmbl.org/api/v2/search/?q=OpenModelica%20Scripting%20API |
| Application route | mwmbl / api-v2-anonymous-v1 |
| Preview / request ID | d499a17abf80044c35cfaa497bb83b6c1d9b65f0bdb2d09cfebaa5ef16b0462a / 9ea23d60d7ee4e4daada0a8ac6ad4395 |
| Authorization | 64c0e5d88d9940a495c584f5d6621d54 |
| Exact wire SHA-256 | a04e0ae4f7c02f84e9e3b59fe71e02ce903f84bb4781e4d904386051f5e8d879 |
| Transport | Pinned 185.34.32.175:443, TLS 1.3, certificate and hostname verified, no redirect or retry |
| HTTP | 200, application/json, 8,561 body bytes, 9,173 bytes with framing, 0.688 s |
| Response SHA-256 | 0d6209e0f51f4834a90b580089970e45527bf999b4e69d83408998a0932fa5be |
| Result | 21 provider-reported rows, five normalized distinct HTTPS discoveries. First is the exact official OpenModelica Scripting API guide. |

The [top result](https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/scripting_api.html)
was displayed as discovered metadata. Source records preserve URL,
title, provider, query, receipt ID and snippet-only omissions. Four other
displayed results shared general scripting terminology. The search did not
download any linked page. Result metadata licensing is labeled separately
from any target page's terms. The anonymous response did not report a
remaining quota. No credentials, paid requests, further searches, new
PDF requests or OpenAI calls were used. Search usage in this recovery
is 1 of 20 requests, US$0.00. The cumulative OpenAI total is zero
requests, zero tokens and US$0.00.

The actual Windows Workbench at 125% scale replayed the hash-verified
JSON offline. Computer Use confirmed the provider/query approval, five
results, the official URL and the distinction between discovery and evidence.
After independent review, a fresh process verified the final disclosure
about possible forwarding and indexing. The paired offscreen probe also
replayed the previously qualified PDF and bound physical page 2 and its
3,648 characters to the expected source digest and Preview without a model
call. The preceding native PDF qualification already exercised explicit
add, follow-up, reuse and separate remote consent. No PDF was downloaded
again. All captures and fixtures used for replay remained under ignored notes.

| Saved validation | Exit and result | Log under notes/agent-runs/2026-11-13/ |
| --- | --- | --- |
| run_monitored.py with live_search.py mwmbl 1, no dispatch | 0 | ux3_web_recovery_mwmbl_preflight_091740.log |
| run_monitored.py with live_search.py mwmbl 1 --dispatch | 0, one real HTTP 200 | ux3_web_recovery_mwmbl_live_091805.log |
| run_tests.py --scope sandbox, shared research, adapters, settings and native fixture paths | 0, 249 passed, QSettings unchanged | pytest_sandbox_tests_test_llm_research.py_tests_test_llm_research_adapters.py_tests_test_llm_research_settings_091813.log |
| run_tests.py --scope sandbox, adapters and USER/Workbench settings after disclosure correction | 0, 92 passed, QSettings unchanged | pytest_sandbox_tests_test_llm_research_adapters.py_tests_test_llm_research_settings.py_tests_gui_test_workbenc_092055.log |
| run_monitored.py with replay_workbench.py --check | 0, paired capture replay | ux3_web_recovery_replay_probe_092054.log |
| run_monitored.py with replay_workbench.py on native Windows | 0, initial results and final consent | ux3_web_recovery_mwmbl_native_092020.log and ux3_web_recovery_mwmbl_final_native_092148.log |
| Scoped Ruff | 0 | ux3_web_mwmbl_final_ruff_092054.log |

Tests overlap. The receipts contain complete interpreter paths, options
and source provenance. Independent review passed the adapter, the live
receipt, the native verification and the revised disclosure and license
attribution. The author then explicitly authorized a direct fast-forward
push to main. GitHub's existing administrator exemption permits this
route. The pre-publication main and merge base were
0530e647bfc3a8eeb471769573a333f0deb75f15. Publication requires subsequent
verification of the remote ref against this acceptance commit.
