# UX3-WEB-QF local qualification and author smoke

## Scope and architecture

Implementation on `codex/l6-ux3-web-ux2-general` starts from documentary
closeout `ed137322d4dd9329a29a1859aafcbe7c21ff4be5`, whose reviewed production
and test predecessor is `b7c8d0fe498cc6a7ab50c296885871b46a728600`. Local
`main` and the local publication reference `origin/main` both resolve to
`0530e647bfc3a8eeb471769573a333f0deb75f15`. The pre-existing author-smoke
edits in the historical report are retained.

The reviewed source, tests and launcher are commit
`cbfeece68d82e33aac47f9b2cf290b88fc1176f6`. The subsequent documentation
commit records the local closeout.

The USER StateStore holds provider preferences. The shared ResearchSession
prepares a route and exact target under the effective USER/PROJECT policy,
binds authorization and accounts for each attempted request. Its pinned direct
HTTPS transport checks public DNS answers and verifies TLS for the approved
hostname. It refuses redirects and performs no subresource requests.
A general-Web session grant also covers a deliberately selected link from a
retained discovery receipt produced by that same grant. Selected-source reads
reuse its expiry and quota. URLs outside that scope require exact approval.
Search results, downloaded documents, extracted excerpts, and evidence admitted
to a prepared Question remain separately observable. Audit preserves the exact
recipient, GET, dispatch result and source identity.

Marginalia v2 uses the existing transport and one fixed Web index. The
persisted general route defaults to disabled until selected. Europe PMC,
PubMed and the configured SearXNG instance with one explicit engine remain
available. The candidate interpreter had neither DDGS nor duckduckgo_search
installed. The offline DDGS 9.16.1 source probe exercised the engine selector
with an inert registry. An invalid-only selection activates `auto`. The
library also has environment proxy and transport-impersonation behavior.
The direct API adapter binds one HTTPS recipient and one query without
DDGS, proxy routing or a fallback. [DDGS 9.16.1 engine selection](https://github.com/deedy5/ddgs/blob/v9.16.1/ddgs/ddgs.py#L79-L117)

Public PDF processing uses the existing selected-document route and a
disposable pypdf 6.21.4 worker. The transport and parser bound the body
to 512 KiB and HTTP response to 576 KiB. The operation has a 12-second
deadline, with up to four seconds of worker wall time, three seconds of
worker CPU and 128 MiB of process memory. The worker takes bytes through
stdin, blocks external I/O and produces at most 12 inspected pages with
4,000 characters per page. Strict header and end-of-file checks precede
parsing. The worker rejects encryption and never evaluates PDF actions.
Text-layer extraction can omit equations, tables, figures or pages.
An image-only PDF can be downloaded with no readable text. The original URL,
final retrieval URL, SHA-256, receipt time and page headings stay bound to
the evidence. The existing context budget governs admission.

Ordinary remote generation uses its existing exact prepared-stage
authorization. An opt-in USER preference offers a separate conversation
permission for eligible public questions. The affirmative Send binds the
in-memory permission to the owner, conversation, project, effective policy,
profile, model, API and endpoint. It lasts up to fifteen minutes and five
approved model requests. Eligible follow-ups can use only the approved
conversation context. New protected context and other stages retain exact
review. LOCAL Send and the distinct remote-compaction permission retain their
existing paths.

The focal validation plan covers adapter requests, malformed results, stale
policy, research permission reuse, recipient changes, PDF worker failure and
page identity, evidence admission, the remote-generation boundary, and
Conversation/History isolation. Native Workbench inspection uses disposable
fixtures and observes the actual title-bar control, layout, theme, keyboard
and wheel handling. Scientific execution and provenance contracts are outside
this change.

## Inspection and change inventory

Inspection covered `AGENTS.md`, `.github/copilot-instructions.md`,
`doc/guia_operativa_agentes_pyxcybsim.md`, the roadmap and three UX3-WEB
reports, Workbench Help, research adapters and direct HTTPS transport,
ResearchSession, source selection, NativeAssistant, StateStore, existing
model execution and compaction consent, Assistant docks and widgets,
project tests and canonical validation wrappers. The source-of-truth
changes are application code, tests, Help and the optional PDF extra.
The synthetic PDF is the only new binary fixture. Scientific declarations,
solver behavior, units, exports, metrics and external runtimes were outside
this change.

| Layer | Files in the source commit |
| --- | --- |
| Shared LLM and research | `core/llm/{contracts,generation_consent,research,research_documents,research_europe_pmc,research_pdf,research_pdf_worker,research_providers,research_request,research_settings,state}.py` |
| Workbench | `gui/pyxcybsim_workbench/services/llm_assist_service.py`, `gui/pyxcybsim_workbench/widgets/{assistant_dock,assistant_generation_consent,assistant_research,assistant_research_settings,assistant_sessions,llm_assist,safe_wheel}.py` |
| Help and package | `gui/pyxcybsim_workbench/resources/help/{assistant-profiles,assistant-workflows}.md`, `pyproject.toml` |
| Core tests | `tests/test_llm_research_{adapters,configured,pdf,settings}.py` |
| Workbench tests | `tests/gui/test_workbench_llm_{details_focus,generation_consent,research,research_configured,research_settings,sessions}.py` |
| Fixture and launcher | `tests/fixtures/research_manual.pdf`, `tools/agent/ux3_web_research_smoke.py` |

Reproduce the inventory with `git diff --name-status ed137322 cbfeece`.
The documentation closeout adds this report and links it from the roadmap
and historical UX3-WEB validation records.

## Independent review and native Computer Use

The independent reviewer passed the exact source commit. Review required
an explicit opt-in for linked document permission and binding the expected
PDF media type to the prepared request. An extensionless explicit PDF
request now rejects sign-in HTML. A PMID without an exact PDF URL requires
clarification. The reviewer traced authorization through the Workbench
and guarded provider call, including protected context, policy and endpoint
changes, revocation, and the one-invocation cap.

Native Computer Use reproduced a disabled floating X, faint combo arrows,
and clipped Advanced context text on `ed13732`. An integrated fixture run
then exposed an initial parser import error and excess compact-layout
height. Both were corrected. At native Qt device pixel ratio 1.25,
Computer Use observed Light and Dark surfaces, docked and floating windows,
closed and expanded combos, keyboard selection and wheel protection,
native X and Escape, the first visible Advanced context line, and
conversation switching. The integrated flow returned one HTML and one PDF
capture and visibly cited the exact PDF page in a LOCAL answer. The
follow-up left the research count unchanged. Remote preference selection
created no grant. The first affirmative fixture Send left four model
requests, the next public Send left three, and Revoke ended the grant.
The fixture transcript records one search, one HTML read, one PDF read and
five model calls, of which three are LOCAL and two are remote fixtures.

The exact reviewed source was reopened in a fresh process. Computer Use
confirmed the Dark floating PDF page selector was visible without
scrolling and the Assistant reopened after the native close shortcut.
The CUA captures are retained in the interaction transcript. The native
Qt matrix additionally exercises a long saved-title projection, a short
unsaved title, keyboard focus, and both theme and docking combinations.
The visual inspection used the available 125% desktop scale. Supplemental
native Qt captures show the [Light docked selector](../../notes/agent-runs/2026-11-12/ux3_web_qf_evidence/light-docked-selector.png)
and [Dark floating selector](../../notes/agent-runs/2026-11-12/ux3_web_qf_evidence/dark-floating-selector.png).

| Native receipt | Result |
| --- | --- |
| `ux3_web_qf_baseline_native_185342.log` | Exit 0, actual X failure and Advanced clipping reproduced |
| `ux3_web_qf_native_190239.log` | Exit 0, X correction verified and initial PDF parser import failure retained |
| `ux3_web_qf_candidate_native_191240.log` | Exit 0, full fixture interaction with five model calls and three research calls |
| `ux3_web_qf_reviewed_native_193223.log` | Exit 0, exact reviewed candidate, one search and one PDF read |

## Saved-source validation

Validation used Python 3.12.16, PySide6 6.11.3 and pypdf 6.21.4 in the
disposable editable QF environment. Managed Windows execution was required
for the canonical read-only Qt settings snapshot. All successful pytest
wrappers reported `QT_SETTINGS_GUARD=UNCHANGED`.

The inherited HTTPX 0.28.0 failed the existing serialization evidence
check for OpenAI SDK 2.44.0. The exact accepted UX3-2S/2E baseline reproduced
the same 82 failing cases. A disposable-only path binding selected the
cached, verified HTTPX 0.28.1 distribution and its mock serialization probe
passed. The attempted offline uv install had failed with Windows cache
permissions before making an installation. Operative `om_env` and earlier
candidate interpreters were preserved.

Commands use the interpreter in the author smoke below. The full pytest
command and settings snapshots are in each log. The focused research and
Reasoning runs and native matrix use the committed source.

```powershell
$PyxCore = @(rg --files tests -g 'test_llm_*.py' | Where-Object {
    $_ -match '^tests[\\/]test_llm_' -and $_ -notmatch 'test_llm_ipython_kernel\.py$'
} | Sort-Object)
$env:QT_QPA_PLATFORM = 'offscreen'
& $PyxQf -I -B tools/agent/run_tests.py --scope sandbox --paths @PyxCore --timeout 240 --capture --maxfail 8 -- -p no:cacheprovider -k 'not native_windows_synthetic_roundtrip_and_cleanup'
& $PyxQf -I -B tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_research.py tests/test_llm_research_configured.py tests/test_llm_research_adapters.py tests/test_llm_research_pdf.py tests/test_llm_research_settings.py --timeout 180 --capture --maxfail 5 -- -p no:cacheprovider
& $PyxQf -I -B tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_capabilities.py tests/test_llm_structured_outputs.py tests/gui/test_workbench_llm_budgeting.py tests/gui/test_workbench_llm_workflows.py --timeout 180 --capture --maxfail 4 -- -p no:cacheprovider
& $PyxQf -I -B tools/agent/run_tests.py --scope notebook --paths tests/test_llm_ipython_kernel.py --timeout 120 --capture --maxfail 1 -- -p no:cacheprovider
$env:QT_QPA_PLATFORM = 'windows'
$env:PYXCYBSIM_S3_QT_PLATFORM = 'windows'
& $PyxQf -I -B tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_sessions.py tests/gui/test_workbench_llm_generation_consent.py tests/gui/test_workbench_llm_details_focus.py tests/gui/test_workbench_llm_budgeting.py --timeout 180 --maxfail 5 -- -p no:cacheprovider -s
```

| Scope | Exit and result | Log under `notes/agent-runs/2026-11-12/` |
| --- | --- | --- |
| Broad Core | 0, 2,030 passed, one native credential-store round trip deselected | `pytest_sandbox_tests_test_llm_assistance.py_tests_test_llm_cache.py_tests_test_llm_capabilities.py_tests_test__192922.log` |
| Research, PDF and policy | 0, 257 passed | `pytest_sandbox_tests_test_llm_research.py_tests_test_llm_research_configured.py_tests_test_llm_research_adapte_193540.log` |
| Workbench offscreen | 0, 155 passed, one platform-dependent case skipped | `pytest_sandbox_tests_gui_test_workbench_llm_research.py_tests_gui_test_workbench_llm_research_configured.py_te_192922.log` |
| UX3-2S/2E structured outputs and Reasoning | 0, 199 passed | `pytest_sandbox_tests_test_llm_capabilities.py_tests_test_llm_structured_outputs.py_tests_gui_test_workbench_ll_193221.log` |
| Windows Qt consent, Context, session and budgeting matrix | 0, 78 passed with `qpa=windows` captures | `pytest_sandbox_tests_gui_test_workbench_llm_sessions.py_tests_gui_test_workbench_llm_generation_consent.py_tes_193840.log` |
| Private native IPython kernel | 0, one passed | `pytest_notebook_tests_test_llm_ipython_kernel.py_190654.log` |
| Offscreen fixture launch probe | 0, HTML and PDF extraction and native-service fixture routes | `ux3_web_qf_launch_probe_191240.log` |
| Scoped Ruff and diff check | 0, existing `llm_assist.py:I001` excluded | `ux3_web_qf_final_ruff_193223.log` |
| DDGS source probe | 0, observed invalid-only engine selection activating `auto` | `ux3_web_qf_ddgs_selection_185940.log` |

An exploratory broader UX2 GUI run stopped after 91 passes at the
optional MathJax rendering check. The disposable and historical
interpreters lack the pinned MiniRacer package. The failure remains recorded
in the receipt ending `191146.log`. The renderer contract is unchanged and
the required QF native inspection used synthetic plain-text replies.
An earlier exploratory UX2 run stopped after 63 passes at the unchanged
missing-workflow-source wording assertion. Its receipt ends in
`190624.log`. The final focal workflow and Reasoning suite passed.
The native matrix logged a recoverable Windows COM message
`0x8001010d` during fixture activation. The test completed and the
wrapper exited 0.

## Author smoke on Windows

Use the QF worktree and its disposable Python 3.12.16 interpreter with
PySide6 6.11.3 and pypdf 6.21.4. The launcher verifies the candidate
`core` import, uses isolated Qt settings, and blocks live sockets, browser
launches and credential access. The `--check` variant runs the same fixtures
as a launch probe without opening a visible window.

```powershell
Set-Location -LiteralPath 'C:\DesarrolloyDatos\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\notes\worktrees\ux3-web-ux2-general'
$PyxQf = (Resolve-Path './notes/ux3-web-qf-venv/Scripts/python.exe').Path
git rev-parse HEAD
& $PyxQf -I -B -c "import sys, core, gui.pyxcybsim_workbench, PySide6, pypdf; print(sys.executable, core.__file__, gui.pyxcybsim_workbench.__file__, PySide6.__version__, pypdf.__file__, sep=chr(10))"
$PyxQfState = Join-Path (Get-Location) ('notes/ux3-web-qf-author-' + [guid]::NewGuid().ToString('N'))
Write-Output $PyxQfState
& $PyxQf -I -B tools/agent/run_monitored.py --label ux3_web_qf_author --review-after 300 --hard-timeout 1800 -- $PyxQf -I -B tools/agent/ux3_web_research_smoke.py --state-dir $PyxQfState
```

For a resumed smoke, reuse the printed state path and append `--reopen`.
The candidate imports `core` and the Workbench package directly from this
worktree and pypdf from the disposable environment.

1. Open **Research… → Research settings…** and choose **Marginalia (public
   API)** with at least two results. Save, return to Conversation, and send
   “Search the web for OpenModelica Scripting API”. Before approval the
   fixture count is zero. Approve the search. Expect two links and
   **4 research requests left**.
2. Open **View sources**, select the HTML result and choose **Read public
   page**. Expect `OMCSessionZMQ`, no extra permission step, and **3 research
   requests left**. Add the page excerpt to the question and send
   “How do I inspect the version?” with `fixture-local`. Expect a matching
   citation and **1 source used · 3 research requests left**.
3. Open **View sources** and select the PDF result. Verify the link is
   identified before retrieval. Choose **Read public PDF**. Expect a download
   and text extraction, two available pages, and **2 research requests left**.
   Choose **PDF page 1**, add it to a question, and send “Which setting does
   the manual describe?” Expect a citation with the exact PDF URL and page.
   Send “What else should I remember?” for one ordinary follow-up. To send a
   specific page excerpt again, choose **Reuse source** and send explicitly.
4. Open **Context → Advanced context and budget** and read the first line
   immediately. Try Light and Dark, the closed conversation and research
   selectors and their keyboard popups. Scroll over a closed selector and
   verify its value stays fixed. Float the Assistant, click the Windows
   title-bar X and reopen using **Ctrl+Alt+A**. Repeat with Escape. Resize
   and dock again. The conversation and remaining research permission should
   survive hiding.
5. Start a new conversation, select `fixture-remote` and set **Remote model
   confirmation** to **Allow approved requests during this conversation** in
   **Settings / workflows**. Send “What is OpenModelica?” and choose
   **Allow public questions and send** at the explicit review. Expect four
   model requests left. Send “What is a Modelica class?” as a public question.
   Expect three model requests left. Choose **Revoke**, then Send again to
   see a fresh review. Decline to keep the count at two remote fixture calls.

A cancelled approved Send or a cache hit can use a model request allowance
without a provider invocation. This smoke disables the cache and uses
deterministic providers.

The numbered path expects one Marginalia search, one HTML read, one PDF read,
three LOCAL generations and two remote fixture generations. Reusing an
excerpt adds one LOCAL generation and zero research requests. Switching a
setting, selecting a result, opening Context, or choosing a permission
preference sends nothing. The launcher writes one structured line per
fixture call and reports totals on exit.

## Live qualification proposals

The local campaign uses deterministic bytes and makes no provider requests.
Each live step requires approval of its exact GET.

| Step | Request and bounds | Evidence |
| --- | --- | --- |
| General search | One `GET https://api2.marginalia-search.com/search?query=OpenModelica+Scripting+API&count=5` with the documented shared `API-Key: public`. Twelve seconds, zero redirects or retries, 256 KiB body and 320 KiB wire. Discloses the public query and ordinary connection metadata. No personal account, key purchase or paid service. The public key has shared test quota and the public terms apply to non-commercial use. | Record exact request, recipient, HTTP result, query echo, reported license and up to five unique public HTTPS results. Require at least one relevant discovery record. Rate limiting or access refusal ends the run. Result links alone provide discovery attribution. |
| Publisher PDF | Obtain the exact author-selected public publisher URL and applicable access conditions first. Review one direct HTTPS GET, zero redirects, the bounds above for PDFs, and no cookies, authentication or linked downloads. The recipient gets the URL and ordinary connection metadata. | Record download and signature result, exact URL and digest, coverage and omission diagnostics, PDF page excerpt, and the citation through a local fixture generation. Stop if access or extraction fails. |

The historical Europe PMC record for PMID `11237011` establishes an
abstract and indexed DOI `10.1038/35057062`. The available local evidence
does not establish an exact public publisher PDF or automatic access.
Unavailable Europe PMC XML is a separate outcome. A publisher link can be
opened by the user or, once an exact public PDF URL is confirmed, submitted
as a selected-source read. [Historical PMID receipt](l6_ux3_web_research.md#authorized-live-qualification-for-pmid-11237011)

[Marginalia API access and license](https://about.marginalia-search.com/article/api/)
· [Pinned provider request contract](https://github.com/MarginaliaSearch/MarginaliaSearch/blob/2575b752b0d5289a772666854f32b9d03323d850/code/services-application/api-service/java/nu/marginalia/api/ApiV2.java)

**C3-POLICY-01 — AUTHOR APPROVED / REGISTERED.**

**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**
