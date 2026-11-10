# Assistant page workflows

Related: [LLM profiles](assistant-profiles.md), [Start here](start-here.md).

## Conversation
Purpose: ask questions and discuss explicitly chosen context in the current conversation.

Usual sequence:
1. Choose a profile and model. Refresh lists models only; remote listing asks permission. Manage profiles edits the existing configuration.
2. Write a question and choose the task. Optionally attach saved text, select Sources or History, or review Scientific Memory.
3. Send prepares the request. Prepare / Review and Exact Preview let you inspect content, destinations and effective output first.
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

Next: return to Conversation, write your question, prepare/review and authorize. If a file changed, read it again before preparing.

## Research

Open **Research…** in Conversation. The page starts off for each active
conversation. Enable it deliberately to use **Europe PMC**, a biomedical
and life-science literature index. Research uses the existing USER, PROJECT
and selected profile remote-access settings. The generation profile still
determines who answers your question.

1. Enter search terms and choose **Review search**. Read the exact query and
   recipient before choosing **Authorize search** or **Decline**. For a
   deliberately pasted project excerpt or project-derived query, choose
   **Includes project-derived or confidential text** and explicitly approve
   the displayed disclosure. Conversation, Sources, attachments and notebook
   state contribute no automatic search terms.
2. Select a discovered title and choose **Review selected abstract**. You
   can also paste a canonical Europe PMC article URL of the form
   `https://europepmc.org/article/MED/<PMID>`. Approve the retrieval after
   checking its Preview. Search shows bibliographic metadata. Retrieval
   may return a bounded abstract or report that the record has no abstract.
3. Review the text and check up to four retrieved excerpts. Return to
   **Question**, write what you want to know, and prepare or Send. The
   ordinary Preview shows the selected excerpts. Remote generation asks
   for separate consent for its own destination. Research permission
   applies only to research.
4. Read the interpretation alongside its attributed research sources.
   The source links identify the cited abstracts. **Open record in
   default browser…** hands the selected public link to your browser by explicit
   action. Audit shows the recipient, observed time, identifiers and
   recorded attempt. A bibliographic DOI is supplied by the index.

For repeated searches, declare that the exact input is public, review it
and choose **Allow 5 public requests for 10 min**. The permission applies
to the reviewed operation and destination in the current conversation.
Each use still displays its exact Preview and requires a deliberate
dispatch. A changed query requires a fresh public-data declaration.
**Revoke research permission**, turning research off or leaving the
active conversation clears permission. **Cancel research** discards late
results. The recipient may still process a request that already left the
application.

The research page works with Europe PMC metadata and PubMed abstracts.
General web search, arbitrary URLs, full text and PDF are unavailable.
Provider-native search tools are disabled. The app reads bounded inert
text and fetches no page assets. Treat abstracts and generated
interpretations as external evidence with their own limitations. They
carry no scientific validation or authority over PyxCybSim sources and
simulation results.

Research receipts and selected excerpts stay in RAM. Generation with
research excerpts skips the local prompt cache. If Conversation History
is enabled, its existing policy applies to the question and model's
answer, including any material quoted by the answer. Research grants
and excerpts are never restored from saved History.

Native IPython exposes the same workflow through `NativeAssistant.research`
and `prepare_research_answer`. Configure the backend explicitly when
constructing the Assistant. The repository's native Assistant smoke
notebook contains a manually runnable offline fixture.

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

If compaction stops, the recovery message distinguishes provider/incomplete output, summary format/length, missing numeric values or units, and insufficient old history. Audit retains the exact diagnostic and finish evidence. Try Light in Settings for a dense scientific summary, then Compact now; this is a fresh explicit attempt, including recompression of an existing summary when all old exchanges are already covered. An unchanged failed request does not retry automatically. Changing explicit selections allows one new automatic attempt; repeated failures remain bounded. A complete fitting ordinary context can continue without repeating a failed proactive compaction. Originals, the previous valid summary and the pending draft are retained on failure.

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
