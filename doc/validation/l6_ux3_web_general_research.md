# UX3-WEB-UX2 and UX3-WEB-G local validation

## Baseline and scope

The isolated candidate begins at `9e31ca00a601463e11c1ef7f69df9959d979081b`.
The local `main` and `origin/main` refs both resolved to
`0530e647bfc3a8eeb471769573a333f0deb75f15` at intake. Historical Europe PMC
live receipts belong to the earlier candidates and remain in their validation
reports. The author observations and Conversation interaction contract are
recorded in [the Europe PMC UX validation report](l6_ux3_web_epmc_ux.md).
The original author screenshots were not included in the attachment or
located in the inspected baseline evidence. The interaction contract used
the author's written findings and the historical report. The local
`origin/main` ref supplied the publication baseline under the campaign's
offline constraint.

This increment covers the Assistant's research preparation, transport and
evidence presentation. Scientific execution and result provenance remain
separate. C3-POLICY-01 is registered. C3/RDX3-RESULT-PROVENANCE-01 is open,
unimplemented and not waived.

## Local capability matrix

| Route | Local evidence | Credentials and recipients | Coverage and limits |
|---|---|---|---|
| Europe PMC | Existing fake and historical live qualification, plus local regression | Keyless. Fixed HTTPS host `www.ebi.ac.uk` | Literature discovery, exact MED abstract, metadata lookup, eligible licensed Europe PMC JATS sections. |
| PubMed | Deterministic ESearch JSON and EFetch XML | Keyless. Fixed HTTPS host `eutils.ncbi.nlm.nih.gov` | Discovery returns PMIDs only. Selecting one PMID retrieves its title, available abstract and reported metadata. EFetch accepts one matching PubMed article and does not claim full article access. |
| SearXNG | Deterministic JSON response, mismatch rejection and exact request checks | Keyless with a configured, trusted HTTPS instance that permits JSON. Explicit single configured engine. | One request to the instance. The operator may forward to upstream engines. The application refuses mismatched engine labels and cannot inspect the operator's behavior. Search snippets are identified as such. |
| DDGS | Unqualified for recipient control | No adapter enabled and no automatic engine selection | The campaign lacks evidence for a pinned release that can enforce one approved engine and all of its effective network recipients. |
| Public HTML, plain text, Markdown, JSON | Deterministic byte, media, cancellation and extraction fixtures | Exact selected HTTPS URL. No credentials or subresource requests. | UTF-8 text, content hash and byte count, title, first captured HTML heading, omissions, receipt and time. Markdown and JSON are captured as text. |
| Public PDF | Deterministic MIME and PDF signature rejection | A link may be retained for separate opening by the user. | Extraction is unsupported. No qualified local PDF reader with enforced resource and processing bounds is shipped in this path. |

The general provider defaults to disabled. An approved SearXNG instance with
an enabled JSON API can be used without a second account. The app does not
provision an instance. The same research backend protocol is the extension
point for future provider adapters. The first additional scholarly route uses
PubMed's public E-utilities shape and avoids an API key, ESearch history
tokens, or a second discovery request. Provider documentation pointers for
separate qualification are listed below. No source documentation or API was
fetched during this offline increment.
[NCBI E-utilities reference](https://www.ncbi.nlm.nih.gov/books/NBK25499/),
[SearXNG Search API](https://docs.searxng.org/dev/search_api.html).

## Preferences and source semantics

The versioned `research` block in USER `StateStore` settings holds the
scientific portal, general backend, SearXNG origin and engine, language and
result count. Its preferences schema is version 1 and the block revision
increments on a changed save. The result preference is 1 to 8 and language
applies to SearXNG. PROJECT retains its existing outbound-policy authority.
The ordinary USER location is
`%LOCALAPPDATA%\PyxCybSim\llm\settings.json`. Fixtures use a disposable
state root. Session permissions and review decisions stay in memory.
Changing settings invalidates pending reviews and approvals.

Bibliographic discovery, abstract evidence, licensed Europe PMC XML,
publisher links, and text extracted from a selected public document are
separate facts. A reported DOI can supply a DOI resolver link. Resolving
the DOI, identifying the actual publisher destination, and reading the
publisher PDF require separate evidence. Europe PMC XML availability applies
to the Europe PMC route. PDF extraction failure applies to the selected
file and leaves the link and the available abstract intact.

## Recipient and content controls

Each approved adapter constructs one exact GET and rechecks it before I/O.
The direct HTTPS transport validates DNS answers as public IPv4 addresses,
pins one checked address, and verifies TLS against the approved hostname.
It rejects redirects, non-identity content encoding, conflicting length
and transfer headers, unsupported media and excessive response bytes.
Connection and read deadlines are absolute. Cancellation is checked before
dispatch and during reception and extraction. There is no proxy routing,
credential lookup, provider fallback or subresource fetching.

Selected document URLs require HTTPS DNS names on the default port with no
userinfo, query or fragment. The current path excludes IPv6-only hosts,
redirected URLs, signed URLs and authenticated sessions. It does not fetch
`robots.txt`; qualify the site's terms and applicable robots/access rules
before proposing any live fixture. HTML extraction skips scripts, styles,
templates and other hidden blocks. Extracted text, titles and index snippets
remain untrusted evidence. A source prompt cannot authorize a new fetch,
local file access, command execution or generation. Model egress is reviewed
separately under the existing Assistant rules.

## Offline adapter validation

```powershell
& './notes/ux3-web-ux2-venv/Scripts/python.exe' tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_research_adapters.py
```

The managed execution exited 0 with 32 passing tests and
`QT_SETTINGS_GUARD=UNCHANGED`. Log
`notes/agent-runs/2026-11-10/pytest_sandbox_tests_test_llm_research_adapters.py_210833.log`.
The first restricted attempt exited 1 while checking the native Qt settings
snapshot with `[WinError 5] Access is denied`. The managed run used the same
wrapper and disposable interpreter. All provider bodies were fixture bytes.

## Proposed live qualification, separately authorized

Each row requires authorization of the exact effective URL before dispatch.
Keep the default body, deadline, result and request bounds. Use a disposable
USER root, public test terms and no model calls. Record the prepared request,
one attempted request and its outcome, including a refused redirect or
unsupported media. A new URL requires a fresh review. Stop on provider
limits or access restrictions.

| Step | Proposed exact request or gate | Expected evidence |
|---|---|---|
| PubMed discovery | `https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&term=11237011%5Buid%5D&retmode=json&retmax=1` | One matching PMID from ESearch, one request, no key or history token. |
| PubMed abstract | `https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pubmed&id=11237011&retmode=xml` | One matching article, actual abstract presence and bounded metadata. |
| SearXNG | User specifies the trusted origin and engine first. Prepare one exact `/search` request with `q=OpenModelica+Scripting+API`, `format=json`, the approved `engines` value and `language=en-US`. | Confirm JSON availability, reported engine and result count. Record upstream behavior as unverified unless the instance operator provides separate evidence. |
| Public HTML | Select and review the exact URL `https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/scripting_api.html` after confirming the public link and its retrieval terms. | Check media type, text, digest, excerpt limits and one host request. If redirected, retain the link and review the new URL separately. |
| Europe PMC regression, if needed | `https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID%3A11237011+AND+SRC%3AMED&format=json&resultType=core&pageSize=1` | Exact MED abstract result or typed diagnostic. Earlier live receipts remain the evidence for the previously validated candidate. |

No live calls, publisher resolution, external account access or paid
generation are part of this validation.

## Candidate and ownership

The final implementation and test candidate is
`b7c8d0fe498cc6a7ab50c296885871b46a728600` on
`codex/l6-ux3-web-ux2-general`. Its worktree is
`C:\DesarrolloyDatos\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\notes\worktrees\ux3-web-ux2-general`.
The subsequent closeout commit records evidence and roadmap status.

| Commit | Increment and source ownership |
|---|---|
| `acf17d9` | U0 baseline and interaction contract in the historical UX report. |
| `17292fc` | U3 versioned USER preferences, StateStore ownership and Research Settings UI. |
| `795ba6e` | U2/U4–U7 shared intent, route-specific approval, Europe PMC/PubMed/SearXNG, transport and bounded documents, NativeAssistant and Core fixtures. |
| `1ea55b8` | U1/U7 Conversation evidence lifecycle, Workbench integration and Help, U8 fixture coverage and offline launcher. |
| `1afe1ae` | U8/U9 exact-source safeguards, one Conversation reader, compact Context count and corrected synthetic citation marker. |
| `fe9bb46` | U9 dark contrast for research summary and controls, and visible Context in a narrow Assistant. |
| `b7c8d0f` | U9 test-only closure binding for the visual regression. |

Reviewed governance and baseline sources included `AGENTS.md`,
`.github/copilot-instructions.md`, `doc/guia_operativa_agentes_pyxcybsim.md`,
the roadmap, both prior UX3-WEB validation reports, StateStore and policy,
the Assistant, NativeAssistant, Workbench widgets, tests and the canonical
wrappers under `tools/agent/`. The change list is reproducible with
`git diff --name-status 9e31ca00 fe9bb46`. Scientific source declarations,
simulation, input, solver, dataset, metric and external-runtime contracts
are outside this implementation.

## Independent review and UX corrections

The independent read-only review passed the production and test candidate
`1ea55b8f3fc45d8e4218f6eef2b746d76b74fa08` against `9e31ca00` before native
inspection. The review led to fixes for named-provider binding during
synthesis, PMID versus exact URL routing, stale grants, repeated captures,
full-text coverage wording, preservation of URL punctuation, and SearXNG
query and response engine controls. The reviewer traced shared consent,
USER/PROJECT ownership, transport and inert content, evidence reuse, and
the unchanged model execution path.

Native inspection showed two scrollbars when viewing a capture and a
context summary that reported zero sources while one was staged. The first
correction moved selection and copy into one source viewport and displayed
the staged source count. The reopen verified the single scrollbar by
moving the wheel over a PubMed extract. It also showed poor contrast
after a live Dark theme switch and a compact Context control that collapsed
in Conversation. The final correction uses the Assistant surface, themed
checkboxes and a text-bearing Context button. The reviewer rechecked
production and test bytes after each round.

The first correction passed independent review on
`1afe1ae4fa67d06216eec0e02c408c421f0ca829`. The second passed on
`fe9bb467a7f5715ee7eb93f93cf80eb7377304c4`. The independent reviewer
also inspected the test-only closure binding committed as `b7c8d0f`.
All independent reviews were static. Runtime evidence is listed below.

## Saved-source validation

The broad run used all root-level `tests/test_llm_*.py` except the private
kernel test, with the sandbox marker and the real Windows credential-store
round trip deselected. It passed 2,000 tests with exit 0 on the integrated
candidate before the visual corrections. The final focused run passed 445
tests with exit 0 on the final production and test bytes. All wrappers
reported `QT_SETTINGS_GUARD=UNCHANGED`.

```powershell
$PyxCandidate = (Resolve-Path './notes/ux3-web-ux2-venv/Scripts/python.exe').Path
$PyxCore = @(rg --files tests -g 'test_llm_*.py' |
    Where-Object { $_ -match '^tests[\\/]test_llm_' -and $_ -notmatch 'test_llm_ipython_kernel\.py$' } |
    Sort-Object)
& $PyxCandidate -I -B tools/agent/run_tests.py --scope sandbox --paths @PyxCore --timeout 180 --capture --maxfail 8 -- -p no:cacheprovider -k 'not native_windows_synthetic_roundtrip_and_cleanup'

$env:QT_QPA_PLATFORM = 'offscreen'
$PyxFocal = @(
    'tests/test_llm_research.py',
    'tests/test_llm_research_adapters.py',
    'tests/test_llm_research_configured.py',
    'tests/test_llm_research_settings.py',
    'tests/test_llm_ipython.py',
    'tests/gui/test_workbench_llm_research_configured.py',
    'tests/gui/test_workbench_llm_research.py',
    'tests/gui/test_workbench_llm_research_settings.py',
    'tests/gui/test_workbench_llm_execution.py',
    'tests/gui/test_workbench_llm_sessions.py',
    'tests/gui/test_workbench_llm_details_focus.py'
)
& $PyxCandidate -I -B tools/agent/run_tests.py --scope sandbox --paths @PyxFocal --timeout 180 --capture --maxfail 5 -- -p no:cacheprovider
& $PyxCandidate -I -B tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_research.py tests/gui/test_workbench_llm_research_configured.py tests/gui/test_workbench_llm_research_settings.py tests/gui/test_workbench_llm_details_focus.py tests/gui/test_workbench_llm_memory.py tests/gui/test_workbench_llm_memory_ux.py --timeout 180 --capture --maxfail 5 -- -p no:cacheprovider
& $PyxCandidate -I -B tools/agent/run_tests.py --scope notebook --paths tests/test_llm_ipython_kernel.py --timeout 120 --capture --maxfail 1 -- -p no:cacheprovider

$PyxChanged = @(git diff --name-only 9e31ca00 -- '*.py')
& $PyxCandidate -I -B tools/agent/run_monitored.py --label ux3_web_final_ruff --review-after 30 --hard-timeout 60 -- $PyxCandidate -I -B -m ruff check --no-cache --per-file-ignores 'gui/pyxcybsim_workbench/widgets/llm_assist.py:I001' @PyxChanged
git diff --check 9e31ca00
```

| Check | Exit and result | Log under `notes/agent-runs/2026-11-10/` |
|---|---|---|
| Disposable editable install | 0, candidate import verified | `install_editable_210203.log` |
| Broad Core | 0, 2,000 passed and 1 deselected | `pytest_sandbox_tests_test_llm_assistance.py_tests_test_llm_cache.py_tests_test_llm_capabilities.py_tests_test__211302.log` |
| Final Core and Workbench focus | 0, 445 passed | `pytest_sandbox_tests_test_llm_research.py_tests_test_llm_research_adapters.py_tests_test_llm_research_configur_213015.log` |
| Research, Context and Scientific Memory regressions | 0, 147 passed | `pytest_sandbox_tests_gui_test_workbench_llm_research.py_tests_gui_test_workbench_llm_research_configured.py_te_212930.log` |
| Final theme and Context focus | 0, 9 passed | `pytest_sandbox_tests_gui_test_workbench_llm_research_configured.py_tests_gui_test_workbench_llm_details_focus._213010.log` |
| Private IPython kernel | 0, fixture regression passed | `pytest_notebook_tests_test_llm_ipython_kernel.py_214133.log` |
| Scoped Ruff and diff check | 0, historical `llm_assist.py:I001` excluded from Ruff | `ux3_web_final_ruff_213015.log` |

The first offline editable install exited 1 because pip tried to resolve
build dependencies with its index disabled. The successful retry disabled
build isolation and used the installed local tooling. The editable
installation lives in the candidate's disposable venv. No package was
installed into operative `om_env`. Earlier failing integration receipts
record the transport test seam migration, stale interface assertions,
wheel forwarding and import formatting corrected by the final runs.

## Native Computer Use evidence

Three actual Windows Workbench sessions used the disposable state at
`notes/ux3-web-smoke-visual`. All closed normally with exit 0. The monitored
first and second sessions reported `PROGRESSING` at the five-minute
checkpoint with fresh fixture events. The final session completed before
that threshold. The transcripts contain fixture calls and contain no blocked
socket, credential or browser attempts.

| Run | Visible checks and observed fixture calls | Log |
|---|---|---|
| Light, docked | Empty and off, Europe PMC abstract, attributed answer, follow-up with zero attached excerpts, Research and Audit, configuration save, general search, exact HTML approval, HTML citation and PDF refusal. One Europe PMC record, one SearXNG search, one HTML, one PDF attempt and three generations with 1/0/1 research excerpts. | `ux3_web_native_smoke_211511.log` |
| Reopen, Dark, docked and floating | PubMed and SearXNG persisted and grant off. One PubMed abstract. Verified wheel movement, Context details, grant revocation and a new empty Conversation. After switching to Europe PMC, two metadata requests and one XML for the two availability cases. No generation. | `ux3_web_native_reopen_212403.log` |
| Final Dark | Readable Research/Audit labels, dock widened by native drag, narrow floating Assistant, single reader scrolled, visible Context (1), recognized citation, clean composer and redocking. One Europe PMC record and one local generation with one research source. | `ux3_web_native_final_213127.log` |

Selected screenshots from the actual runs are in the disposable evidence
directory. [Light completed answer](../../notes/ux3-web-smoke-visual/evidence/04-completed-answer-light.jpg),
[retained provider preferences](../../notes/ux3-web-smoke-visual/evidence/15-persisted-providers-reopened.jpg),
[separate model consent](../../notes/ux3-web-smoke-visual/evidence/11-separate-simulated-model-consent.jpg),
[PDF diagnostic](../../notes/ux3-web-smoke-visual/evidence/13-pdf-limitation.jpg),
[wide docked Dark](../../notes/ux3-web-smoke-visual/evidence/29-final-wide-docked-dark.jpg),
[one reader](../../notes/ux3-web-smoke-visual/evidence/30-final-dark-floating-single-scroll.jpg),
[staged Context](../../notes/ux3-web-smoke-visual/evidence/31-final-dark-context-one.jpg),
[final floating answer](../../notes/ux3-web-smoke-visual/evidence/33-final-dark-completed-answer.jpg).

## Author smoke on native Windows

Use the existing disposable candidate interpreter. Its base is `om_env`
Python 3.12.13, its isolated site contains the editable candidate, and it
uses PySide6 6.11.2. The native launcher verifies the candidate import path.
To verify it independently and open the fixture Workbench, run the following
commands in PowerShell. Use a fresh directory name on the first launch.

```powershell
Set-Location -LiteralPath 'C:\DesarrolloyDatos\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\notes\worktrees\ux3-web-ux2-general'
$PyxCandidate = (Resolve-Path './notes/ux3-web-ux2-venv/Scripts/python.exe').Path
& $PyxCandidate -I -B -c "import core, sys; print(sys.executable, core.__file__)"
$PyxSmoke = Join-Path (Get-Location) 'notes/ux3-web-author-smoke'
& $PyxCandidate -I -B tools/agent/run_monitored.py --label ux3_web_author_smoke --review-after 300 --hard-timeout 1800 -- $PyxCandidate -I -B tools/agent/ux3_web_research_smoke.py --state-dir $PyxSmoke
```

The expected import is the candidate's `core/__init__.py`. The launcher
includes the JSON and HTML responses and a PDF rejection fixture. Europe
PMC XML uses `tests/fixtures/epmc_oa_article.xml`. The launcher opens actual
Workbench, redirects USER/PROJECT and Qt settings to the disposable root,
blocks Python sockets and external browser opening, and refuses credential
resolution. Both generation profiles use in-process fixtures. Requests
to cloud models, paid endpoints and real search providers are excluded
from this smoke.

1. In an empty Conversation with research off, enter
   **Summarize the abstract of PMID 11237011**. Approve the displayed
   Europe PMC recipient. Expect one simulated record GET and no model call
   yet. Open **View sources**, attach the abstract and choose **Send answer**.
   Expect one local generation with one source, an attributed PMID, and a
   clean composer showing **1 source used**. Ask **Who were the authors?**
   for one further local generation with zero attached research excerpts.
   The fixture reports continuity separately. The Workbench regression
   checks that a prior answer naming an author enters ordinary context.
2. Open **Research… → Research settings…**. Choose PubMed and SearXNG,
   enter `https://search.example.org` and engine `duckduckgo`, and save.
   Exit Workbench and repeat the launch with `--reopen` after the state
   directory argument. Expect the same choices and inactive research
   permission. Ask for PMID 11237011's abstract again to observe one
   PubMed EFetch fixture and zero Europe PMC calls for this request.
3. Type **Busca documentación sobre la API de OpenModelica**. Approve
   the SearXNG recipient after reading its upstream disclosure. Expect
   one search and two fixture results. Open **View sources**, select
   **OpenModelica API · HTML fixture**, and choose **Read public page**.
   Approve `https://docs.example.org/openmodelica/omc-api`. Expect one HTML
   capture with the Python API heading and `OMCSessionZMQ` text. Attach it
   and send an answer. For the `fixture-remote` profile, observe that
   generation waits for **Send this request** after the separate model
   destination is shown. Expect one simulated generation with one excerpt.
4. Try `Read https://docs.example.org/openmodelica/manual.pdf` and approve
   its exact URL. Expect one simulated response, a PDF limitation notice,
   the original URL in the preserved draft, and zero evidence/model calls
   for this PDF. In Europe PMC mode, ask for full text of PMID 11237011
   and then PMID 654321. Expect one record and one XML fixture for the first,
   one record and zero XML attempts for the second, and distinct XML and
   publisher wording. The records and answers in the smoke are synthetic.
5. Open **Context (1)** while a source is staged and open **Advanced
   context and budget**. Inspect **Details / Audit** in Research. Use
   the wheel and keyboard in the expanded reader, change Light/Dark,
   undock and redock Assistant, then revoke the research grant. The capture
   remains selectable inside the current Conversation. A new Conversation
   has no staged evidence or grant.

The command prints per-route counts and an exit summary when Workbench
closes. The first three generation events in the sequence should have
research source counts `1, 0, 1`. Actual Internet qualification follows
the separate route table above.

**UX3-WEB-UX2 and UX3-WEB-G — IMPLEMENTED / VALIDATED LOCALLY /
INDEPENDENTLY REVIEWED / COMPUTER USE INSPECTED.**

The candidate is ready for the separate author smoke. Live qualification
remains pending by route. Publication, UX3-GUI Professional Finish and
UX3-FINAL retain their own gates. C3-POLICY-01 remains registered and
C3/RDX3-RESULT-PROVENANCE-01 remains open.

## UX3-WEB-QF follow-up

The [QF local qualification and author smoke](l6_ux3_web_qf.md) cover the
new keyless Marginalia route, selected public PDF text, permission reuse
and the focal Assistant corrections. The historical scope and receipts
above apply to the earlier candidate.
