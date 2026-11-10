# UX3-WEB-UX2 and UX3-WEB-G local validation

## Baseline and scope

The isolated candidate begins at `9e31ca00a601463e11c1ef7f69df9959d979081b`.
The local `main` and `origin/main` refs both resolved to
`0530e647bfc3a8eeb471769573a333f0deb75f15` at intake. Historical Europe PMC
live receipts belong to the earlier candidates and remain in their validation
reports. The author observations and Conversation interaction contract are
recorded in [the Europe PMC UX validation report](l6_ux3_web_epmc_ux.md).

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
result count. PROJECT retains its existing outbound-policy authority.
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
