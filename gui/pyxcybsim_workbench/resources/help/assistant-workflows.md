# Assistant page workflows

Related: [Using the Assistant](assistant-installed.md), [LLM profiles](assistant-profiles.md),
[Start here](start-here.md).

## Conversation
Purpose: ask questions and discuss explicitly chosen context in the current conversation.

Usual sequence:
1. Choose a profile and model. Refresh lists models only; remote listing asks permission. Manage profiles edits the existing configuration.
2. Write a question and choose the task. Optionally attach saved text, select Sources or History, or review Scientific Memory.
3. Open **Context Preview** and choose **Prepare / Review** to inspect the next request's evidence before sending. **Exact Preview** shows destinations and the serialized request.
4. For a remote stage, inspect and explicitly choose Send this request. Changed inputs require a new Preview and consent.
5. Read the answer; restore an unsent draft or inspect Review / Audit if the operation failed. Answers and scientific claims remain unvalidated.

Conversations switches among up to eight active RAM conversations. New preserves the old conversation; Close may discard unsaved work. History saving is separate and opt-in. Context status shows estimated use and any accumulated summary. Compact now summarizes eligible old complete exchanges; Automatic compaction recovers space before continuing a question when enabled. Originals remain visible. Summary and session consent live in RAM. Cancel revokes pending work; already transmitted content cannot be recalled.

The activity line beside Send shows context preparation, compaction after provider invocation, and resumption of the pending request after a summary is accepted. Generating the ordinary answer appears after its own provider invocation. A request can complete from cache without a new invocation. The status line reports completion, cancellation, declined permission or failure. Recovery options preserve the draft and any previously accepted summary.

Next: ask a follow-up or inspect Context details. Tooltips describe individual controls; Alt+Left returns here from secondary pages.

Models / favorites in Profiles saves a short list for this profile's generation
route. Conversation selection changes only the next request. Refresh remains
explicit; availability/capabilities may be unknown. Reasoning's explanation gives
the effective model, adapter, API and fallback restrictions. Default omits effort.
Response defaults to the profile maximum, or the legacy 800 for older profiles.
Choose a preset/Custom for a Conversation override; Custom stays on this page.
Select Profile default to inherit again. Exact Preview shows the effective output
budget, including reasoning where counted; visible answer length is not guaranteed.

For Explain, reviews, Create and Refine, use **Response format** in Settings.
For Explain, reviews and Refine, use **Select source file…** to identify the
saved file the task will work on. Optional context and attachments stay separate.
Create uses **Choose new destination…** to select a path for the proposal.
Prepare / Review checks these inputs locally.
Provider JSON Schema is the default and requires a qualified route. Provider
JSON object enforces JSON object generation. Explicit Prompt-only JSON requests
the same report with lower assurance. If a route or fallback is unqualified,
preparation stops and shows the reason. Settings and the prepared summary show
the format and applicable schema name. Changing the format expires the Preview
and its consent. Review / Audit preserves the complete schema identity and exact
provider payload. Workflow responses still undergo
local validation, with scientific interpretation kept separate from format
and static checks. Ordinary Question uses text.

### Supervised LINEAR source authoring

The offline A1 workflow runs in Windows Workbench with an associated project.
In Conversation, paste a complete LINEAR specification into your draft and
open **Supervised LINEAR…**. Choose Create or Modify and confirm ownership of
a single destination. Use an existing directory such as `models/models_py`.
The usual Project Tree filters apply.

**Prepare proposal** captures the saved revision or required absence. Inspect
the exact input and effective guide, then choose **Run fake turn**. The local
fake returns the source you supplied. Review the complete candidate, exact
diff and parser and dimensional checks. Each quoted diff line shows its
original line ending. Review scientific intent before applying.

**Apply reviewed source** authorizes a single write of the reviewed bytes.
Workbench checks the saved revision and open editors again, reloads compatible
editors from disk and requests a Project Tree refresh. If you decline, the
Conversation draft and the source are preserved. Find the outcome and any
recovery filename in **Review / Audit** for the current conversation.

For a modification, Windows first moves the verified original to the recovery
file before publishing the replacement. The destination may briefly be absent.
If another writer occupies it, Workbench preserves that file and retains the
original under the recovery name. Check the current disk state and close dirty
editors before manually restoring a backup. The authoring flow performs
declarative validation only. This supervised fake workflow is separate
from the Codex Agent and its account routes below.

## Codex Agent

### Choose the connection

**Assistant** uses the Conversation profile, context and prepare/send workflow
described above. **Codex Agent** runs instructions through a Codex connection
configured for the project. The two views share the current conversation and
draft.

On Windows, install the official Codex 0.167.1 runtime separately and keep
its supplied auxiliary files together. Open **Codex › Optional Codex runtime…**
to check availability. Use **Choose local runtime…** to select the executable
from its installation directory, or **Clear selection** to remove a saved
path. Reopen the dialog after adding or removing Codex. The availability check
reads local runtime files and does not sign in.

From an unbound window, **Codex › Use Codex-managed authentication…**
opens a window for the workspace you choose. In **Codex Agent**, use
**Session › Sign in with Codex…** for the Codex-managed account and
**Connection and model…** to inspect the connection. When catalog data is
available, choose a model and a supported reasoning effort for new instructions,
or keep the thread model. **Session details…** distinguishes the requested
model, session model and any verified inference model the runtime reports.

Sign-in establishes the account connection. You start a turn explicitly and
decide any tool approval the runtime requests. Check the authorized workspace
and access in **Session details…** before submitting project content. The
runtime applies its sandbox and approval policy. The paths available for
review and Undo can be narrower than the project scope.

The separate SIWC (Sign in with ChatGPT) route is used in authorized pilot
workflows with their own consent and scope. Simulated and offline rehearsal
workflows are separate test routes. Their fixture limits do not apply to
ordinary Codex use. Installed qualification applies to the specific candidate
used in the trial.

### Start, interrupt and inspect a turn

Write an instruction and select **Run instruction** or press **Ctrl+Enter**.
The status indicator shows **Preparing turn**, **Running** and **Awaiting
approval**, then the terminal state **Completed**, **Failed** or
**Interrupted**. **Activity**
shows tool events and command output. Codex is a general agent. It can use
available command and editing tools within the effective workspace and
permissions. Scientific tools are optional. Depending on the launch profile,
policy and supported source, they can inspect or validate declarations,
bind and lower experiments, run supported studies and expose results.

**Interrupt** requests cancellation. **Interruption requested** means
the outcome is still pending. Inspect the terminal status, partial output
and any file changes. **Completed** reports the end of the turn. Check
the actual tool results, diagnostics and study outputs for each scientific
step.

### Check usage and review changes

Open the usage control for **Codex account usage** and use **Refresh usage**
when available. Read each reported limit window independently. The view shows
the remaining percentage, duration and reset time when reported, plus credits
and spend status when available. It distinguishes current data, a previous
observation and unavailable data. Reset credit details are read-only.
Consuming a reset is deferred.

**Changes in selected paths** opens the file list and diff in native Codex
sessions. Other routes may label the control **Changed files**. Wait for
the turn to end before using **Undo selected change**. Undo requires a
verifiable change in a writable scope, the reviewed disk revision and no
unsaved editor changes for that file. If the revision or attribution cannot
be verified, Undo leaves the file alone. If a collision interrupts
restoration, use the recovery files named in the error.
**Dismiss review** keeps the files as they are and closes the review. Pending
review can block the next instruction.

If a connection or catalog is unavailable, inspect **Session details…** and
the visible error or denial before retrying. On the Codex-managed route,
**Disconnect agent** closes the project connection while leaving the account signed in.
**Sign out of Codex…** is the separate account action. Retained-thread
controls appear when the configured route supports them.

## Action hierarchy
Action hierarchy on every Assistant page: primary actions have bold text and a
filled system highlight with a solid border. Secondary actions use ordinary
native buttons. Cancellation/destructive actions retain explicit labels and a
dashed border; read the label before acting. Disabled actions use muted system
colors and cannot run until prerequisites are met. Keyboard focus has a visible
outline. Review/authorization is identified by words such as Preview, Review and
Authorize, plus destination/payload explanations; highlight alone never grants
consent. Colors follow Light/Dark system palettes, not a separate safety code.

## Review / Audit
Purpose: inspect the current prepared request and distinguish it from previous results and retained records.

Usual sequence: prepare in Conversation or Settings, open Exact Preview, inspect every destination and exact serialized content, then authorize only the displayed applicable stage. Opening this page or inspecting content grants no permission.

Exact preview is current only while preparation remains valid. Last result details belongs to its original request; Execution records contains older operations and diagnostics. No current prepared request means nothing is ready to authorize. Review in Conversation returns to the same preparation and consent path. Discard Preview or Cancel revokes preparation; editing requires new preparation.

Sources distinguishes local selection, actual consultation and independently recorded transmissions. Model references and citations never prove file access. Persona provenance identifies where instructions were defined, not a read source. Route provenance identifies execution/cache; technical hashes remain available in Audit.

Next: return to Conversation, or correct inputs and prepare again. Never reuse consent from an older result.

## Context Preview
Inspect the evidence already included in the next Assistant request. Opening
the page sends nothing. If no request is ready, use **Prepare / Review** after
writing the question and choosing any evidence. Scroll to read or copy the
prepared text.

For PDFs, check the physical page range, which pages yielded text, and which
pages will be included. The preview marks pages outside the range, textless
pages, and pages shortened or omitted by extraction limits. It shows the
source URL, download receipt, document hash and citation for each excerpt.
Changing the range expires the current preparation. Extract and add the new
pages, then prepare the question again. Mandatory evidence that exceeds the
request budget blocks preparation. Select a smaller excerpt and prepare again.

Scientific results show the bounded rows and fields admitted to the question,
the evidence recorded by the producer and any unknown provenance. Review the
actual included rows before Send. See [the Monitor](monitor.md) for selection.

**Exact Preview** opens the technical view for the same preparation. A
prepared or pending request still requires the applicable Send authorization.
Conversation and History hold previous messages. Review / Audit records their
execution separately from the next request.

## Settings

See [Provider credentials across worktrees](provider-credentials-worktrees.md)
for profile selection, kernel configuration and authorized connection checks.
Purpose: configure the next request and choose workflows without changing scientific sources.

Additional request text is pasted context incorporated into the next payload.
Inspect it in Exact Preview and authorize the applicable stage before sending.
It is not a persistent profile instruction. The Python/notebook ownership
confirmation appears only for Advanced Create/Refine with a concrete target;
it declares ownership for that proposal and grants no automatic write permission.
Choose the effective prompt family in Conversation.

Choose Task, source/destination, model family if required, profile/model and response controls. Manage LLM profiles opens the existing Profile Manager; inspection never starts a provider or reads credentials. Refresh is a deliberate content-free listing; remote listing requires permission.

Question needs no target. Explain/Review requires an explicit target. Create needs a new destination; Refine requires allowed ownership and mode. Attachments are separate inert text context. Select a task, review its prerequisites, prepare, inspect Exact Preview, then authorize the applicable stage in Conversation or Audit. Selecting an artifact does not authorize execution or file mutation.

Automatic response length may use less than the selected ceiling; Fixed max preserves it subject to existing checks. Reading limits, input budget, output reservation and model capacity are separate. Unknown capacity has no trustworthy occupancy percentage.

Next: return to Conversation (Alt+Left), write the question and review. Settings changes expire old preparation and consent. Saving profiles is a separate explicit local operation; credentials stay in their existing secure store.

## Sources
Purpose: discover and select saved project sources, then inspect their locally captured content.

Usual sequence: Discover lists candidates without reading bodies. Check names (Space), then Read locally to capture checked files. Highlight to inspect saved text, Related files or Technical details. Related-file selection does not read it. Recheck files detects stale or missing originals. Review in question prepares the selected, already consulted content in the existing request flow.

Selected locally, read locally, in current Preview and transmitted are different states. Reading grants no Send consent or Memory approval. Each exact remote stage needs its own authorization. Remove a source to exclude it and invalidate old preparation. No automatic provider calls, project execution or scientific validation occurs here.

Use **Attach dataset…** for supported saved result files and **Add to Assistant
Sources** in Monitor for an in-memory result table. In Sources, **Declare unit…**
records your declaration separately from producer evidence.

Next: return to Conversation, write your question, prepare/review and authorize. If a file changed, read it again before preparing.

## Research

Research starts off in each conversation. When you request a public search
or retrieval, Workbench shows the provider, destination and effective input.
Approve it to allow up to five research requests over ten minutes in the active
conversation. A general Web grant covers search and deliberate reads of
selected public links returned under that permission. A pasted URL or a
publisher PDF link outside that scope asks for approval of the exact URL.
The counter counts research requests. The permission tooltip shows expiry.
USER and PROJECT outbound policies apply.
A local Ollama profile can use approved research with model remote egress off.

1. Ask in **Conversation**, for example “Search publications about PBPK model
   calibration”, “Summarize the abstract of PMID 11237011” or “Busca
   documentación sobre la API de OpenModelica.” The selected provider
   receives the search terms or publication identifier you enter. If more than
   one article could match, choose a publication or specify one PMID.
2. Choose **View sources**, select a publication if needed, then choose
   **Get abstract**, **Get full text**, **Read public page** or **Download public PDF**
   for the displayed result.
   An abstract request retrieves the bibliographic record and abstract. A
   full-text request checks the indexed availability and may retrieve eligible
   open-access XML. The reader shows bounded body sections and their license.
   Europe PMC's XML coverage and publisher access are separate. A DOI link
   may lead to the publisher. Its presence does not establish access or
   confirm that a PDF was read. Opening a link uses your browser. If the index
   reports a public publisher PDF, **Download publisher PDF** requests its exact URL.
3. Open **View sources** to read the capture and citation. Choose **Add abstract to
   question**, **Add section to question** or **Add page excerpt to question**.
   For a PDF, follow the reader procedure below. Then
   edit the draft, then choose
   **Send answer**. For a remote model, inspect the exact prepared content
   and authorize its Send separately. The answer identifies recognized
   citations alongside the model's interpretation. If the model server
   cannot be reached, the failed question returns to the editor if it is
   empty. Choose **Send answer** again when the server is reachable.
   The provider permission applies to new retrievals. Attached evidence
   stays available after the grant ends. Choose **Remove evidence** to
   return the question box to research mode for a new typed request.
4. After a completed answer, Conversation shows a compact sources-used
   summary and retains attribution on the answer. The next question
   uses the ordinary Conversation history policy. To include a capture again,
   open **View sources** and choose **Reuse source**, or select it in
   **Research…**.
5. Open **Research…** for detailed selection. Check abstracts, body sections or page excerpts
   to stage multiple excerpts. The selection summary estimates context usage
   and shows when the prepared Question admits the evidence. Choose
   **Add selected evidence to question** to return to Conversation. The normal
   Question budget also accounts for other selected context and model limits.
   **Details / Audit** shows exact queries, requests, identifiers and receipts.

Open **Research settings…** from Research to select Europe PMC or PubMed
for scientific search. For general Web search, select **Marginalia (public API)**,
**Mwmbl (public API)**, or a trusted SearXNG HTTPS instance with JSON enabled and one engine.
Marginalia uses its own index and shared non-commercial public test access.
Repeated live checks hit the shared quota. A refusal stops the search.
Mwmbl has an anonymous quota per IP address and may forward query text to sources
such as Wikipedia and index results with matching keywords. Its search result
metadata is subject to CC BY-NC-SA 4.0. The privacy policy address is
`https://mwmbl.org/privacy`.
The SearXNG instance operator can forward the query upstream. Its behavior is
outside Workbench's control. Provider choices and result preferences are
saved in USER settings. A save cancels pending research and revokes its grant.

General search snippets describe discovery results. Select a result and use
its read action. Workbench reads bounded UTF-8 HTML or text without executing
scripts or loading page resources. Redirects require a fresh URL selection.
The PDF reader is included in the portable and Windows installed Workbench.
A source installation needs the `pdf-viewer` extra. **Download**
validates the file and enumerates its physical pages. **Open downloaded PDF**
displays the document and allows page navigation and zoom. Choose
**Entire document** or an inclusive, one-based **Page range**, then
**Extract selected pages**. Review the readable text and uncheck any pages
you want to leave out. **Add selected text to Conversation** stages only the
checked text for the next question. Opening, viewing and extracting do not
stage evidence. Changing the interval invalidates its previous extraction
and staged evidence. Open **Context Preview** and choose **Prepare / Review**
to see the included pages and actual excerpts. **Send answer** remains a
separate action.

**Assistant settings → Research and documents → PDF processing limits…**
sets USER download, page, character, time and evidence limits. PROJECT
permission still governs Internet access. The question's context budget
applies independently of local extraction. Review any notices about
shortened or omitted pages. Image-only pages can be visible without
extractable text. The reader performs no OCR. Research Audit retains
retrieval URLs, timestamps, document hashes and coverage limits.

The context control beside **Send** summarizes the active model, selected
files and research sources, and important capacity or permission notices.
Open **Advanced context and budget** for History, Scientific Memory, context
budget and exact context inspection. To select an open Workbench artifact,
use **Select open artifact as source** in **Assistant settings** when one
is available.

Use public terms with the session grant. For a deliberately pasted project
excerpt or project-derived query, expand **Details / Audit**, enable
individually reviewed research and choose **Includes project-derived or
confidential text**. Approve the exact disclosure separately. Conversation
history, Sources, attachments and notebook state supply no automatic query
terms. Saved settings changes can expire the grant. **Revoke research**
ends it and discards late research results. A request that already left the
app may still be processed by the recipient.

In **Conversation**, the source details share one scrollbar. Tab to the
excerpt or select text with the mouse to copy it. In **Research**, click
the reader or Tab to it to scroll within the text. Moving away returns
wheel scrolling to the form.
Europe PMC covers biomedical literature. Captures contain inert text and
omit figures, supplements and other assets. Treat them as external evidence
with their own limitations. Scientific validation remains a separate step.

Research receipts and selected excerpts stay in RAM. Generation with
research excerpts skips the local prompt cache. If Conversation History
is enabled, its existing policy applies to the question and model's
answer, including any material quoted by the answer. Research grants
and excerpts are never restored from saved History.

Native Python and IPython hosts can configure the backend explicitly and use
`NativeAssistant.research.grant_public`, `prepare_research_request`, and
`prepare_research_answer`. The research session binds each request to its
grant. The ordinary Assistant authorizes and executes the prepared model
request separately.

## History
Purpose: manage saved conversations and explicitly choose original messages or spans for a new question.

Usual sequence: refresh/search titles or dates, select a row, then Open (or double-click) to inspect it without transmission. Save current conversation is allowed only by effective local storage policy. Rename changes the title with the existing conflict check. Delete selected requires a reviewed scope; active RAM content is separate. Recover/restore unsent text when available.

History is never silently provider context. Choose original messages/excerpts explicitly; optionally create a manual compaction, review its text, origin references and omissions, then select reuse. Opening, saving, renaming or inspecting sends nothing. RAM sessions and RAM compactions are not made durable by saving History.

Next: return to Conversation, inspect Context details and prepare a new request. Send consent is always separate. Configure local storage only if you want opt-in persistence.

Settings offers local storage recommendations and Measure local History storage.
Suggestions change nothing and remain within current effective limits. The sample
average is hypothetical; the measured physical snapshot includes expired and
temporary copies and all USER associations. Provider/model quotas do not determine
History storage. No additional automatic deletion or RAM-compaction persistence.

## Context

Long messages start with a compact preview. Show more opens a bounded scrolling
reader; use the mouse wheel, Page Up/Down or the message-position scrollbar to
read onward, and Show less to collapse. Only a small window is rendered at a
time. Select visible text normally; a selection is retained during display
updates. Copy offers the complete response, original Markdown and code blocks,
even beyond the visible window. Notation spanning a window boundary can remain
literal; original source is preserved.

The conversation renders common scientific notation in `$…$` and `\(…\)`
inline, and `$$…$$` and `\[…\]` on their own lines. This includes fractions,
scientific units, small `bmatrix` and `pmatrix` grids, and small `aligned`
systems, with one optional outer `\boxed{…}`. Use the message's horizontal
scrollbar for a wide equation at its original display size. The scrollbar
supports arrow keys when focused. In a long answer, select **Show more**
and scroll through the reader to reach additional formulas. Unsupported
notation appears as text. **Display details** explains a local display
problem and offers a retry for transient failures. Use **Copy original
Markdown** to recover exact source, including the math delimiters.

Purpose: understand the local selection for the next request and what the prepared payload actually includes.

The summary distinguishes selected Sources and local reads, attachments/pasted text, eligible recent conversation, explicit History, selected/available RAM compactions and requested/approved Scientific Memory. Before preparation, eligibility is not confirmed inclusion. Refresh selected text reads only explicitly selected sources locally. Choose/clear History changes the next request and invalidates old consent.

Prepare to quantify admitted context, omitted elements and reasons, complete input estimate and effective output allowance. Local read cap, selected text budget, input budget, output reservation and model window are different quantities. Declared capacity is not verified real-model capacity. Unknown capacity means no occupancy percentage or invented remaining tokens. Budget details and Exact Preview retain exact measures.

Context status compares the UTF-8 byte lengths of the last accepted compaction's historical input and summary. The input can contain speaker labels, protected quotations and a prior summary. The separate admission estimate uses budget units for estimated occupancy, framing and safety margins, and tokens for the output reservation and applicable qualified window. A qualified window supports an estimate of fit. When model capacity is unknown, application input is shown in characters and the output reservation in tokens after preparation.

Use Compact now to compact older exchanges without selecting technical spans, or enable Automatic compaction for context-budget recovery. Both use the same continuity mechanism. Originals remain available and accepted summaries become operational context automatically. Summaries remain in RAM until the session closes.

**Remote compaction consent** in Settings offers **Ask each time** for the exact prepared strict compaction, or **Offer session approval** for permission scoped to this active conversation. The saved choice controls when the Assistant asks. Approval is a separate action. Ordinary questions, files, Sources, RAG, Scientific Memory, attachments, tools and reduced fidelity retain their own decisions.

Next: inspect exact content in Review / Audit, authorize only the current stage, or return to Conversation with Alt+Left. No request is sent by opening this page.

Compaction reduces old conversation history only. It cannot shrink attachments, Sources or Scientific Memory under conversation permission. If mandatory documents exceed their selection or request budget, choose smaller explicit excerpts, reduce the response allowance where appropriate, or select a route with more capacity. A larger model window does not increase application selection limits.

## Compaction

Strict scientific compaction remains preferred. Recovery offers actions for the
actual constraint: document options for mandatory-document exhaustion, model /
output settings for capacity, and a strict retry for incomplete or invalid output.
Conversation compaction cannot shrink mandatory documents.

When strict retention cannot fit, Review reduced fidelity offers a separate
one-operation alternative. Read the affected history, potential loss and known
prior omissions. You may protect unique exact quotations from original turns;
these pins must fit and remain verbatim. Unpinned scientific detail can be lost,
and a complete inventory of semantic loss cannot be guaranteed. Originals remain
available. Continue with reduced-fidelity compaction explicitly accepts loss;
remote transmission additionally requires its separate unchecked permission.
Closing, Escape, refusal or Cancel grants neither. Input, route, session or pin
changes expire the proposal. Another request or reopened History session cannot
inherit the decision.

Accepted summaries are labeled reduced fidelity in Context / the optional summary
inspector and subsequent operational context. Strict recompression cannot restore
previously lost information. Pins cannot be waived; invented quantities, malformed
and incomplete summaries are rejected. Scientific meaning and parameter attribution
still require author verification. Review Send independently to continue the
preserved pending question. History restores originals without transient summaries
or permission.

Document strategies are available from the Conversation context menu. The
Documents selection preset admits up to 512,000 selected characters in total,
subject to the complete request and every effective route's budget. Physical
reads are bounded separately (8 MiB per file, 16 MiB per selected collection).
Model capacity remains unknown unless qualified evidence is available; larger
application limits do not establish a model fit.

Select exact excerpts to retain mandatory ranges. Partial retrieval uses the
existing RAG workflow, acquisition/chunk limits and separate embedding/query/
generation reviews; relevant hits are not exhaustive analysis. Staged reading
plans up to 64 exact ranges locally. Choose one stage as a mandatory excerpt,
then review and Send it independently. Your question remains available. Other
stages are not implicitly sent, and a range plan is not proof of completed or
scientifically verified analysis. Changed files require a new plan. No file is
summarized under conversational compaction permission.

Purpose: preserve conversation continuity while recovering request context space.

If compaction stops, the recovery message distinguishes provider/incomplete output, summary format/length, missing numeric values or units, and insufficient old history. Audit retains the exact diagnostic and finish evidence. Choose Light under Assistant settings → Context and memory for a more detailed summary, then choose Compact now; this is a fresh explicit attempt, including recompression of an existing summary when all old exchanges are already covered. An unchanged failed request does not retry automatically. Changing explicit selections allows one new automatic attempt; repeated failures remain bounded. A complete fitting ordinary context can continue without repeating a failed proactive compaction. Originals, the previous valid summary and the pending draft are retained on failure.

Use Compact now, or enable Automatic compaction to recover space before a pending question continues. The Conversation activity and status lines track the operation. **Context status** opens the optional **Conversation context summary** inspector. The RAM summary condenses eligible older completed exchanges. Recent exchanges stay intact and separate, and original messages remain available in Conversation and any opt-in saved History.

The inspector shows the covered pair count, first and last covered message positions, compaction level, fidelity and number of recorded lexical omissions. The boundary describes the first and last covered messages and can include gaps. Strict, Reduced and User-edited describe the summary and its lineage. Semantic omissions cannot be fully determined. Attachments, explicitly selected documents, Sources, RAG and Scientific Memory have independent context. A document mention reflects the discussion only. Review the separate document selection to establish what content was included. You can inspect, edit or discard the summary while retaining the originals. Technical details stay in Review / Audit.

Settings offers Light (more rationale and detail, up to 6,000 summary characters), Normal (default, material specifics and concise rationale, up to 4,000), and Strong (material specifics with minimal explanation, up to 2,500). Strict admission checks recognized scientific quantities and protected quotations. Summaries prioritize decisions, assumptions and unresolved contradictions and remain unverified. Incomplete or invalid generation preserves the previous summary and pending question.

Local compaction uses current route permissions. Remote approval shows the effective profile, models and destinations, including fallbacks, before any provider dispatch. **Ask each time** requires a new confirmation for each prepared compaction. **Offer session approval** permits repeated strict compaction within the displayed scope after explicit approval. A session grant expires when its project, profile, model, routes or effective policy change. Turn off Automatic compaction or choose **Revoke session grant** in Settings to revoke it. Closing the conversation or Workbench clears the grant. Reopening saved History starts a fresh session with the saved prompting preference and no grant. Ordinary remote requests still require confirmation of their prepared payload, and reduced fidelity has its own loss and transmission decisions.

Summary and grant disappear when the session closes or the app restarts. Opt-in History saves original messages only. Reopen History and use Compact now to regenerate; no automatic cross-restart summary continuity is provided. Opening Assistant performs no remote query.

Advanced legacy explicit compactions remain available under History's Advanced option. The older workflows below retain their independent review/selection contract; they are not accumulated continuity summaries.

Usual sequence: choose original messages or exact spans in History, create manual compaction, choose extractive text or your own synthesis, review the exact derived content, origin references and omissions, check the review checkbox, then Keep in this session. Review / select / delete RAM compaction lets you explicitly choose reuse for the next question. Selection replaces the explicitly selected original spans, not the whole conversation.

Supervised LLM summary: a bounded local notice may suggest summarizing old exchanges. Not now dismisses it; History → Review LLM compaction remains available manually. Review the checked complete exchanges or your explicit spans, omissions and project. Set the summary output maximum; Conversation supplies the chosen profile/model, effort and fixed/automatic budget policy. Prepare shows the exact payload, routes, output and estimates without sending. Authorize generation separately, including explicit remote consent where required. Sources, attachments, Memory, RAG and private instructions are excluded. Cancellation, failure and incomplete output require a fresh prepared and authorized operation; no automatic repair runs.

Review/edit the unverified generated proposal and inspect its original generated text and available response provenance. Check the review checkbox and Accept to retain it in RAM, or Reject; Review a new generation request starts another deliberate operation. Editing revokes previous acceptance and context selection. Acceptance does not select the summary or send a question. Review / select / delete RAM compaction offers explicit future reuse and editing of LLM summaries.

Originals remain unchanged. Fidelity and scientific meaning remain unverified. Changed/missing originals block acceptance and reuse. Compactions exist only in RAM and disappear when their conversation/session closes; saving History does not persist them. Provider-side retention remains governed by the provider, without a product guarantee.

Next: return to Conversation, inspect the new Exact Preview and give fresh Send consent. Keep, review and reuse selection never authorize transmission.

## Local state management
Purpose: expert inspection/export/import of reference settings and explicitly reviewed local deletion. Use ordinary Manage LLM profiles and History for normal work. Review the displayed exact scope before any write or deletion; these operations do not send conversation content. Return to Conversation with Alt+Left.

## Offline prompt plan
Purpose: inspect a static composition plan. It is not the current executable provider payload and authorizes no operation. Choose the intended workflow in Settings, return to Conversation, prepare and inspect Exact Preview before consent.

## Further reading
See [LLM profiles](assistant-profiles.md) for configuration and [Start here](start-here.md) for the Workbench usage guide. For scientific background consult the separate PyxCybSim book.
