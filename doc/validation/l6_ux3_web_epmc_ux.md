# UX3-WEB-EPMC-UX Conversation-first Europe PMC research

The follow-up campaign's native inspection, final candidate and reproduction
commands are recorded in [the UX3-WEB-UX2 and UX3-WEB-G report](l6_ux3_web_general_research.md).

## Baseline and ownership

The correction branch `codex/l6-ux3-web-epmc-ux` starts at
`a1ad9db220ecaef126bf16844cb1a28596d5cfa6` in
`notes/worktrees/ux3-web-research`. The clean starting worktree includes
the live qualification at `8218dfeb3cdc062e966f0cce437da3f73dfc7311` and
two subsequent permission-guidance commits. The published baseline is
`0530e647bfc3a8eeb471769573a333f0deb75f15`. The author confirmed that
search, abstract retrieval, citations and separate Send consent worked in
the Workbench smoke. The number of steps, interaction limit and nested
reader behavior prompted this correction.

The affected layers are shared Assistant research policy, bibliographic
transport and capture, ordinary Assistant request preparation, native
Python/IPython and Workbench Qt presentation. The authoritative artifacts
are the source modules and tests. The historical notebook and its saved
state remain baseline evidence.

| Inspected area | Source of truth |
| --- | --- |
| Governance and phase | `AGENTS.md`, `.github/copilot-instructions.md`, `doc/guia_operativa_agentes_pyxcybsim.md`, roadmap, historical [research validation](l6_ux3_web_research.md) and UX2-E consent record |
| Shared research and permission | `core/llm/research.py`, `research_europe_pmc.py`, `state.py`, `profiles.py`, `contracts.py`, `assistance.py`, `client.py`, `prompts.py`, `context.py` and `ipython.py` |
| Workbench and native entry points | `llm_assist_service.py`, `assistant_research.py`, `llm_assist.py`, `assistant_continuity.py`, `assistant_sessions.py`, `assistant_transcript.py`, `llm_execution_worker.py` and `safe_wheel.py` |
| Evidence and regressions | `tests/test_llm_research.py`, `tests/gui/test_workbench_llm_research.py`, Assistant execution, context, workflow, profile and native kernel tests |

The existing campaign-local `notes/ux3-web-venv/Scripts/python.exe` uses
Python 3.12.13 and PySide6 6.11.2. Isolated imports for
`core.llm.research` and `gui.pyxcybsim_workbench.widgets.assistant_research`
resolved to this worktree. The operative `om_env` imports resolved to
`notes/worktrees/ux3-2s-2e-structured-effort`. The read-only settings check
found USER outbound enabled and `smoke-ollama` configured with model egress
off. Neither repository checkout had a saved PROJECT settings file.
Managed escalation was needed for the Git metadata and the native Qt
settings guard. The installed environment and saved settings were
preserved.

## Policy and request flow

[UX3-WEB-UX-POLICY-01](../pyxcybsim_llm_v1_roadmap.md#3760-ux3-web-ux-policy-01--conversation-first-minimally-intrusive-authorized-research)
supersedes mandatory per-operation Review and Authorize clicks for
ordinary public research. The new grant starts off, requires an explicit
activation, covers up to five GETs for ten minutes, and belongs to the
active conversation and configured Europe PMC route. The grant displays
the remaining count and supports revocation. Search, abstract, full-text
availability and eligible XML retrieval each consume one dispatch.
USER and PROJECT outbound policy and its saved revision bind every
operation. A saved settings change can invalidate queued permission.
Selecting a model for the request and the LOCAL profile's egress flag
are separate from research authority.

Conversation recognizes bounded English and Spanish request forms using
the current draft. Examples include `Busca el artículo PMID 11237011`,
`Search publications about PBPK model calibration`, and
`Summarize the abstract of PMID 11237011`. A clear retrieval request
specifies abstract or full text and a PMID or a deliberately selected
publication. An ambiguous record or content choice stops locally.
Public search terms are taken from the explicit phrase. Project and
private cues and compound or restricted requests require correction or
the exact disclosure review. The public grant relies on the user's
declaration for otherwise unmarked typed terms.

The frontend shows the service and effective query or record selector in
activity before dispatch. The shared session binds the exact GET to the
current request, route, disclosure and applicable grant. It rechecks at
dispatch and queued result publication. Details / Audit retains the
wire destination, query, policy, timestamps, permission identity and
source capture. Browser links are separate explicit actions. Revocation
cancels queued work and suppresses late results. Evidence captured before
revocation remains available for explicit local review and separate
model authorization.

The detailed Research page supports individual exact public reviews and
project-derived disclosure approval. Both frontends construct research
queries solely from current explicit public terms or a deliberate
publication choice. Interpretation and operation selection run locally
with deterministic rules.

## Abstract and full text

Discovery still uses the bounded `lite` response and admits metadata.
Abstract-only retrieval uses one exact MED `core` query and admits an
abstract up to 4,000 characters with explicit clipping status. Full text
uses a retained eligible record or an exact MED metadata lookup that
admits bibliographic fields only. The PMCID, index open-access status and
Europe PMC full-text availability determine whether the fixed
`/{PMCID}/fullTextXML` route can be used. The lookup and XML request bind
separately. The XML stage requires permission to remain current with a
request left. [Europe PMC API guide](https://dev.europepmc.org/RestfulWebService),
[Europe PMC field reference](https://europepmc.org/docs/EBI_Europe_PMC_Web_Service_Reference.pdf),
[Europe PMC full-text route](https://groups.google.com/a/ebi.ac.uk/g/epmc-webservices/c/-TlfsM-t3g0)

The transport keeps the fixed host, HTTPS peer checks, zero redirects
and zero retries. Per operation it allows 12 seconds, 256 KiB JSON and
320 KiB total HTTP framing, or 2 MiB XML and 2,112 KiB total HTTP framing.
The XML parser limits depth to 48 and elements to 24,000. It treats
external DTD identifiers as inert and rejects entity declarations and
resolution. XML PMCID, reported PMID and DOI must agree with the indexed
record where present. The capture retains the index DOI and the XML
license. It admits the supported explicit Creative Commons attribution,
attribution-share-alike or CC0 license URLs. A nested license link
requires an explicit open-access license declaration. Unconfirmed licenses,
unavailable XML and mismatched records yield explicit availability or
integrity diagnostics. The abstract and publisher link are deliberate
alternatives.

The capture shows up to 24 bounded body sections. Each section retains
its heading and up to 4,000 characters of prose with omissions and clipping
visible. Figures, tables, formulas, references, supplements and linked
assets are outside the capture. The reader presents inert text. Its
embedded wheel scrolls the outer form until a click or keyboard focus
activates it. Leaving the reader or changing focus restores form
scrolling.

## Evidence and Send

The former four-item limit applied to selected abstract excerpts in a
model request. Search pages have their own unchanged result bounds.
Selections can now contain multiple abstracts or individual sections of
the same document. Each section binds its citation marker to the parent
capture, ordinal, heading and exact excerpt. The standard, expanded and
document presets use the existing Assistant context budget. The selection
summary reports sources, excerpts, estimated context characters, capture
clipping and staged or admitted state. If a new excerpt exceeds capacity,
the UI leaves it out with a diagnostic. Ordinary preparation checks the
aggregate with other selected context and model limits.

**Use in answer** runs ordinary preparation, freshness and cancellation
checks. For a local model the explicit action can authorize one prepared
generation. For a remote model the consent surface lists the admitted
evidence and exact destination and gives access to the complete prepared
payload. The research grant cannot authorize model Send. Research-backed
answers use the primary prepared model route for one attempt. The prompt
treats external evidence as data and binds recognized citation markers
to the supplied captures. Research capture and permission stay in the
session. The existing History policy applies to the ordinary question and
answer. Sources, attachments, structured output, Reasoning Effort,
Scientific Memory, manual context recovery and unrelated Sends use their
existing contracts.

## Deterministic author smoke

Run from the correction worktree. The smoke uses the fixture transport
and synthetic local and remote model profiles. The XML fixture's PMID
and PMCID pairing is synthetic.

```powershell
$env:QT_QPA_PLATFORM = 'offscreen'
$PyxCandidate = './notes/ux3-web-venv/Scripts/python.exe'
& $PyxCandidate -I -B tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_research.py tests/gui/test_workbench_llm_research.py --timeout 180 --capture --maxfail 10 -- -p no:cacheprovider
```

1. Start a fresh Conversation. Check that Europe PMC research is off and
   the fixture has recorded zero requests.
2. Ask for the abstract of PMID `11237011`. Choose **Allow Europe PMC**
   once at the pending request. The effective MED query appears in
   activity, then the fixture receives one abstract GET.
3. Read the abstract and citation in Conversation. Verify that the
   capture is labeled abstract and the XML route has zero calls.
4. Ask for publications about PBPK calibration. Choose the second record,
   request its abstract and choose **Use in answer**. The fake local
   `smoke-ollama` profile receives the admitted evidence and produces a
   citation. Its model egress flag remains off.
5. Ask for the full text of the eligible fixture record. Check the
   separate metadata and XML requests, license and body-section chooser.
   With restricted metadata, verify that the XML request is absent and
   the abstract action and publisher link are visible.
6. Select a section for a fake remote model. Read the separate Send
   consent and inspect the exact prepared evidence. Confirm that leaving
   consent pending produces zero model calls.
7. Wheel over an inactive reader and verify form scrolling. Click or Tab
   into the reader, scroll and copy selected text. Move away and verify
   form scrolling again. The Qt test covers docked and floating layouts.
8. Open **Research…**, then **Details / Audit** and **Research records**.
   Check the effective selector, exact destination, request status and
   capture identity. Revoke an in-flight fixture grant and verify that a
   late result is discarded.

### Separate live authorization plan

For a future live follow-up, authorize the following ordered requests
explicitly. Each is an anonymous GET to the fixed host. The third is
conditional on the exact PMID/PMCID match and eligibility from the
second. Use one attempt per listed URL, with zero redirects, retries,
browser opens or model requests. Stop on cancellation, policy changes,
wrong identifiers, unsupported license or response bounds. Record the
receipts, status, identity, license and omissions. The independent
publication mapping is PMID `22253597` to PMCID `PMC3257301`.
[PubMed record](https://pubmed.ncbi.nlm.nih.gov/22253597/)

```text
GET https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID%3A11237011+AND+SRC%3AMED&format=json&resultType=core&pageSize=1
GET https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID%3A22253597+AND+SRC%3AMED&format=json&resultType=core&pageSize=1
GET https://www.ebi.ac.uk/europepmc/webservices/rest/PMC3257301/fullTextXML
```

The earlier live receipts qualify the historical discovery and abstract
workflow. This campaign's full-text and Conversation evidence is
fixture-based. Live testing and publication require their own author
approval.

## Saved-source validation and independent review

The policy was recorded in `b7b30e93fbcb6145e248104c5fb5b604fea0e198`.
The main implementation is `a0a125f5ac07bea5f0d21144ca20315aee11c6cd`.
Review corrections are `c2c6e53fc28394bbf993c7f4e17f07fcf9bcfdc0` and
`079630b39696587c6c956fc5b8023d6ed3ec1139`.

| Changed layer | Files |
| --- | --- |
| Shared policy, intent and retrieval | `core/llm/research.py`, `research_request.py`, `research_europe_pmc.py`, `research_full_text.py` |
| Shared Assistant and native adapter | `core/llm/assistance.py`, `ipython.py` |
| Workbench | `gui/pyxcybsim_workbench/services/llm_assist_service.py`, `widgets/assistant_research.py`, `widgets/assistant_continuity.py`, `widgets/llm_assist.py`, `widgets/safe_wheel.py`, `resources/help/assistant-workflows.md` |
| Deterministic fixtures | `tests/test_llm_research.py`, `tests/gui/test_workbench_llm_research.py`, `tests/fixtures/epmc_oa_article.xml` |
| Closeout | Roadmap, historical research validation addendum and this report |

The separate read-only reviewer examined the exact production, Help and
test bytes at `079630b39696587c6c956fc5b8023d6ed3ec1139` against
`a1ad9db220ecaef126bf16844cb1a28596d5cfa6`. The preliminary audit and
two corrective re-reviews traced explicit public consent, the USER and
PROJECT guards, exact dispatch, no hidden tool or model requests,
revocation, current capture eligibility, evidence identity, the single
model attempt, and remote Send. Findings closed included explicit
offline instructions, polite and ambiguous requests, private cues,
effective-query visibility in scrolled layouts, stale eligibility,
ordinary attachment-backed Questions, and contradictory or oversized
XML license/identity fields. The reviewer reported **PASS** and
`git diff --check` exit 0. Runtime tests were run separately.

The following receipts are under the correction worktree's
`notes/agent-runs/2026-11-10/` except the detached baseline receipt.
Test wrappers confirmed `QT_SETTINGS_GUARD=UNCHANGED`.

| Check | Exit and result | Log |
| --- | --- | --- |
| Candidate environment | 0 | `ux3_epmc_ux_env_123314.log` |
| Broad Core, including consent and context | 0, 1,952 passed and one Windows credential-store test deselected | `pytest_sandbox_tests_test_llm_assistance.py_tests_test_llm_cache.py_tests_test_llm_capabilities.py_tests_test__123555.log` |
| Final deterministic author smoke | 0, 189 passed | `pytest_sandbox_tests_test_llm_research.py_tests_gui_test_workbench_llm_research.py_124654.log` |
| Final research, execution consent, Conversation and profiles | 0, 287 passed and five baseline math cases deselected | `pytest_sandbox_tests_test_llm_research.py_tests_gui_test_workbench_llm_research.py_tests_gui_test_workbench_ll_124657.log` |
| Context, sessions, History and Scientific Memory | 0, 222 passed and six baseline long-route cases deselected | `pytest_sandbox_tests_gui_test_workbench_llm_budgeting.py_tests_gui_test_workbench_llm_continuity.py_tests_gui__124346.log` |
| Native Qt, workflows, document/source integration and Help | 0, 154 passed and one baseline Help case deselected | `pytest_sandbox_tests_gui_test_workbench_llm_workflows.py_tests_gui_test_assistant_document_workflow.py_tests_g_124346.log` |
| Private Jupyter kernel, saved source and fake sends | 0, one passed with a Jupyter event-loop warning | `pytest_notebook_tests_test_llm_ipython_kernel.py_124347.log` |
| Scoped Ruff | 0, existing import-order finding in `llm_assist.py` excluded | `ux3_epmc_ux_ruff_124656.log` |
| Notes lifecycle | 0 | `ux3_epmc_ux_notes_125000.log` |

The broad Core run preceded the final narrow review corrections. The
context, native Qt and kernel groups preceded the final parser and XML
license-only correction. The final smoke and research groups include
every new and corrected research fixture on the independently reviewed
bytes. Docked and floating wheel tests send actual Qt wheel, mouse and
keyboard events, verify selection and clipboard behavior, and check
scrolling in the correct viewport. Qt tests use the offscreen platform.
Interactive author acceptance is a separate gate.

The initial all-Workbench run reached the 350-second hard cap at 53%
while progressing (exit 124,
`pytest_sandbox_tests_gui_test_workbench_llm_attachment_recovery.py_tests_gui_test_workbench_llm_budgeting.py_t_123555.log`).
The focused groups above completed. The unfiltered focused chat run
exited 1 with five math-renderer availability failures and 285 passes
(`pytest_sandbox_tests_test_llm_research.py_tests_gui_test_workbench_llm_research.py_tests_gui_test_workbench_ll_124346.log`).
The detached published baseline reproduced all five with exit 1 in
`notes/worktrees/ux3-web-baseline-check/notes/agent-runs/2026-11-10/pytest_sandbox_tests_gui_test_workbench_llm_chat.py_124630.log`.
The other scoped exclusions follow the [historical validation](l6_ux3_web_research.md#validation-and-preservation).

### Reproduction commands

Use the correction worktree and existing isolated interpreter. The wrapper
logs the expanded paths, pytest options and private temporary directories.
The author smoke command appears above.

```powershell
$PyxCandidate = './notes/ux3-web-venv/Scripts/python.exe'
$PyxCorePaths = @(rg --files tests -g 'test_llm_*.py' |
    Where-Object { $_ -match '^tests[\\/]test_llm_' -and $_ -notmatch 'test_llm_ipython_kernel\.py$' } |
    Sort-Object) + @('tests/test_runtime_detection.py')
& $PyxCandidate -I -B tools/agent/run_tests.py --scope sandbox --paths $PyxCorePaths --timeout 300 --capture --maxfail 8 -- -p no:cacheprovider -k 'not native_windows_synthetic_roundtrip_and_cleanup'

$env:QT_QPA_PLATFORM = 'offscreen'
& $PyxCandidate -I -B tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_research.py tests/gui/test_workbench_llm_research.py tests/gui/test_workbench_llm_execution.py tests/gui/test_workbench_llm_chat.py tests/gui/test_workbench_llm_profile_editor.py --timeout 230 --capture --maxfail 8 -- -p no:cacheprovider -k 'not (test_math_theme_cancellation_and_copy or test_chat_surface_attachment_audit_and_native_themes or test_math_fallback_reasons_and_original)'
& $PyxCandidate -I -B tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_budgeting.py tests/gui/test_workbench_llm_continuity.py tests/gui/test_assistant_context_recovery.py tests/gui/test_workbench_llm_prompt_assembly.py tests/gui/test_workbench_llm_sessions.py tests/gui/test_workbench_llm_semantic_history.py tests/gui/test_workbench_llm_memory_ux.py --timeout 260 --capture --maxfail 8 -- -p no:cacheprovider -k 'not test_long_route_combined_state_retains_readable_conversation'
& $PyxCandidate -I -B tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_workflows.py tests/gui/test_assistant_document_workflow.py tests/gui/test_workbench_detach_mode_policy.py tests/gui/test_assistant_long_reader.py tests/gui/test_workbench_source_integration.py tests/gui/test_workbench_source_qualification.py tests/gui/test_workbench_info_service.py --timeout 260 --capture --maxfail 8 -- -p no:cacheprovider -k 'not test_help_scope_excludes_theory_and_local_book_paths'
& $PyxCandidate -I -B tools/agent/run_tests.py --scope notebook --paths tests/test_llm_ipython_kernel.py --timeout 120 --capture --maxfail 1 -- -p no:cacheprovider
```

```powershell
$PyxCandidate = (Resolve-Path './notes/ux3-web-venv/Scripts/python.exe').Path
& $PyxCandidate -I -B tools/agent/run_monitored.py --label ux3_epmc_ux_env --review-after 30 --hard-timeout 90 -- $PyxCandidate -I -B tools/agent/env_check.py
$PyxLint = @('core/llm/assistance.py','core/llm/ipython.py','core/llm/research.py','core/llm/research_europe_pmc.py','core/llm/research_full_text.py','core/llm/research_request.py','gui/pyxcybsim_workbench/services/llm_assist_service.py','gui/pyxcybsim_workbench/widgets/assistant_continuity.py','gui/pyxcybsim_workbench/widgets/assistant_research.py','gui/pyxcybsim_workbench/widgets/llm_assist.py','gui/pyxcybsim_workbench/widgets/safe_wheel.py','tests/test_llm_research.py','tests/gui/test_workbench_llm_research.py')
& $PyxCandidate -I -B tools/agent/run_monitored.py --label ux3_epmc_ux_ruff --review-after 30 --hard-timeout 60 -- $PyxCandidate -I -B -m ruff check --no-cache --per-file-ignores 'gui/pyxcybsim_workbench/widgets/llm_assist.py:I001' $PyxLint
& $PyxCandidate -I -B tools/agent/run_monitored.py --label ux3_epmc_ux_notes --review-after 30 --hard-timeout 60 -- $PyxCandidate -I -B tools/agent/check_notes_lifecycle.py --today 2026-11-10
git diff --check
```

Baseline math reproduction from `notes/worktrees/ux3-web-baseline-check`.

```powershell
$env:QT_QPA_PLATFORM = 'offscreen'
$PyxBaseline = './notes/ux3-web-baseline-venv/Scripts/python.exe'
& $PyxBaseline -I -B tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_chat.py --timeout 120 --capture --maxfail 8 -- -p no:cacheprovider -k 'test_math_theme_cancellation_and_copy or test_chat_surface_attachment_audit_and_native_themes or test_math_fallback_reasons_and_original'
```

**UX3-WEB-EPMC-UX — LOCAL IMPLEMENTATION / FIXTURE VALIDATION / INDEPENDENT REVIEW COMPLETE.**
UX3-WEB-G remains the next independent increment.

## Author smoke follow-up

The author retrieved PMID 11237011's abstract through Conversation and
reported that the completed retrieval draft, research permission and model
actions were hard to distinguish. The screenshots show the retained abstract
and a separate configured-model connection failure after **Use in answer**.
The revised flow clears a completed retrieval draft and labels the result in
its own research panel. Known full-text unavailability appears alongside the
record. The public approval button appears when there is a pending research
request.

**Add abstract to question** or **Add section to question** attaches evidence.
An explicit interpretation request can become the editable draft. For a
retrieval-only request, the user writes the question in the cleared editor.
With evidence attached, **Send answer** always prepares the ordinary model
request, including when the edited question mentions retrieval. **Remove
evidence** returns the editor to typed research requests. Remote model
consent still covers the exact prepared payload separately.

If the model server is unreachable, the evidence stays attached. The
failed question returns to an empty editor so **Send answer** can retry.
A newer draft stays in place. The failed question remains recoverable
through the existing Restore action. Grant expiry affects new Europe PMC
requests. The model retry uses the retained capture.

The follow-up edits the Workbench research and Assistant widgets, Assistant
Help, and `tests/gui/test_workbench_llm_research.py`. The initial correction
is `ea82e42119bc92d1014abc9e08a142ce7645180d`. Independent review found
that an edited draft could still enter public retrieval under **Send answer**.
The reviewer passed the corrected production, Help and test bytes at
`6f903e3e9bb1b2518aa48e0e775bed91e84ef100`. The newer-draft guard was
checked by inspection. The fixture covers an unavailable local model, an
expired research grant, successful retry using the same evidence, and
separate remote confirmation after editing.

```powershell
$env:QT_QPA_PLATFORM = 'offscreen'
$PyxCandidate = './notes/ux3-web-venv/Scripts/python.exe'
& $PyxCandidate -I -B tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_research.py tests/gui/test_workbench_llm_execution.py tests/gui/test_workbench_llm_sessions.py tests/test_llm_research.py --timeout 180 --capture --maxfail 5 -- -p no:cacheprovider
```

The final run passed 251 tests with exit 0 and
`QT_SETTINGS_GUARD=UNCHANGED`. The log is
`notes/agent-runs/2026-11-10/pytest_sandbox_tests_gui_test_workbench_llm_research.py_tests_gui_test_workbench_llm_execution.py_tests_gui_te_181154.log`.
Scoped Ruff and `git diff --check` exited 0. All follow-up execution
used deterministic fixtures. The updated visual smoke and live model
connectivity remain for the author.

**C3-POLICY-01 — AUTHOR APPROVED / REGISTERED.**

**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**

## UX3-WEB-UX2 preliminary interaction contract

The author reported that research remained expanded beneath the editor
after a completed answer, that the consumed abstract still looked ready
to attach, and that the context disclosure opened at full technical
detail. The campaign attachment and the historical follow-up above
describe the screenshots. The original author screenshots are absent
from the supplied attachment and the inspected validation evidence.

| State | Primary action | Conversation | Draft and evidence |
| --- | --- | --- | --- |
| No research active | Send a question, or Search when the question explicitly requests research | Editor and a Research entry point | Ordinary draft and context policy apply |
| Explicit research awaiting permission | Allow and search or retrieve | Provider and requested action, with Cancel and detailed review available | Keep the draft and keep existing captures available |
| Research permission active | Search for the explicitly requested public material | Selected provider and concise permission state | A grant authorizes only eligible public research |
| Searching or retrieving | Cancel | Short progress indicator, with exact input and destination in Research | Keep the draft until a result is published |
| Results available | View sources | Source count and content type, with a source reader available on request | Clear the completed retrieval text only if it still matches the draft |
| Evidence staged | Send answer | Attached source and excerpt counts, with removal and source review available | Keep the editable question and include only the selected captures |
| Preparing or sending an answer | Review and send if model consent is required | Existing preparation and consent surfaces | Keep the recoverable question and exact staged evidence |
| Answer completed | Ask a follow-up | Compact sources-used summary and attribution on the completed turn | Clear consumed selection, retain captures for deliberate reuse and apply ordinary History policy |
| New question in the same conversation | Send the question | Editor and compact summary, with source reuse inside Research details | Send no new research excerpts unless the user explicitly stages them |
| Research unavailable, cancelled or revoked | Continue the question or review the permission issue | Short status with diagnostics on request | Preserve current draft and eligible captures; discard late results from stale work |

Context opens with the model, context status, selected evidence and
important warnings. Advanced disclosure retains route, History, Memory,
capacity and audit details. Current-artifact selection belongs to an
applicable source workflow. The research reader and source controls are
available on demand and the Conversation editor keeps its ordinary
space when they are closed.

### Implemented Conversation behavior

**View sources** reveals available records and captured excerpts. Staging
evidence returns focus to the editable question and closes the reader.
A completed generation consumes the capture identities in the prepared
request and marks them as used. The completed answer retains its
attribution, while eligible captures remain available inside the
source details for deliberate reuse. An ordinary follow-up includes
the eligible earlier exchange under the existing History policy.
It can refer to authors or other information stated in the earlier
answer. Use **Reuse source** for source material beyond the earlier
exchange. The attribution distinguishes sources cited by the model
from other admitted evidence supplied with that question.

The ordinary context disclosure shows the model, selected material,
and significant capacity or permission messages. Advanced disclosure
retains the previous History, Memory, budget and exact context views.
**Select open artifact as source** is available in Assistant settings
when the Workbench exposes a current artifact.

### Workbench fixture validation

The GUI tests use an in-process literature transport and fake model
generation. The literature suite rejects use of the live transport.
The PMID 11237011 test covers a failed Send, preserved draft and
selection, retry after research grant expiry, an author follow-up with
ordinary dialogue context, deliberate reuse, source attribution and
isolation in a new conversation.

```powershell
$env:QT_QPA_PLATFORM = 'offscreen'
$PyxCandidate = './notes/ux3-web-ux2-venv/Scripts/python.exe'
& $PyxCandidate -I -B tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_research.py tests/gui/test_workbench_llm_details_focus.py tests/gui/test_assistant_context_recovery.py tests/gui/test_workbench_llm_memory_ux.py --timeout 165 --capture --maxfail 6 -- -p no:cacheprovider
& $PyxCandidate -I -B tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_research.py tests/gui/test_workbench_llm_details_focus.py tests/gui/test_workbench_llm_workflows.py tests/gui/test_workbench_llm_ux1.py --timeout 165 --capture --maxfail 5 -- -p no:cacheprovider
& $PyxCandidate -I -B tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_research.py --timeout 120 --capture --maxfail 4 -- -p no:cacheprovider
```

Logs are under `notes/agent-runs/2026-11-10/` in the campaign worktree.

| Group | Result | Log |
| --- | --- | --- |
| Research, disclosure focus, context recovery and Memory | Exit 0, 129 passed | `pytest_sandbox_tests_gui_test_workbench_llm_research.py_tests_gui_test_workbench_llm_details_focus.py_tests_gu_210933.log` |
| Research, disclosure focus, workflows and UX | Exit 0, 100 passed, 1 skipped | `pytest_sandbox_tests_gui_test_workbench_llm_research.py_tests_gui_test_workbench_llm_details_focus.py_tests_gu_211108.log` |
| Focused research and Conversation | Exit 0, 17 passed | `pytest_sandbox_tests_gui_test_workbench_llm_research.py_211238.log` |

All three wrappers reported `QT_SETTINGS_GUARD=UNCHANGED`. The skip
requires native Windows docking and the group used offscreen Qt.
Native desktop inspection is a separate campaign gate.

## Selected public PDF follow-up

The [UX3-WEB-QF report](l6_ux3_web_qf.md) records fixture-qualified
selected public PDF retrieval and page extraction. The historical PMID
`11237011` abstract and Europe PMC XML observations retain their original
scope. Exact publisher PDF qualification remains a separate live gate.
