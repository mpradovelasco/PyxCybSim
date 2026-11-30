# LLM profiles

For a first question and native interfaces, see [Using the Assistant](assistant-installed.md).
For the surrounding project workflow, see [Start here](start-here.md) and
[Diagnostics and logs](diagnostics-logs.md).

Use [Assistant page workflows](assistant-workflows.md) for F1 guidance on Conversation,
Review / Audit, Sources, History, Context and manual compaction.

Open **Assistant → Details / settings → Assistant settings → Models and providers → Manage LLM profiles**.
You can configure providers in Standard or Advanced mode; scientific source permissions
remain separate. Opening the editor, typing, saving and selecting never contact a provider.

## Create and use a profile

Project association must not point to the PyxCybSim installation or a folder
inside it. In Settings → Project association, select an external project folder,
or leave the field blank to use the Assistant without a project. Click
**Use this project association** before reopening **Manage LLM profiles**.

Choose **New**, enter a unique name and select LOCAL, CLOUD or HYBRID. Enable
generation (answers), embeddings (vectors for evidence), or both. Each operation has
its own provider, explicit model, endpoint and credential reference. An embedding
model is not automatically a generation model. Groq embeddings are unsupported.

LOCAL uses a trusted loopback/private-IP server with no cloud forwarding. CLOUD
uses remote routes. HYBRID requires one local and one remote operation. Review
the destination declaration for each route; this is your declaration, not verified
model capability. Cloud adapters use their declared service endpoint. No runtime
or model is downloaded or started by configuration.

Click **Save** explicitly. **Use profile** sets the user default and selects that
profile for the next request. Precedence is request, explicit project, user, then
shipped configuration. A project selection remains stored independently.
**Duplicate** opens an unsaved copy: give it a new name and Save. Existing identities
cannot be renamed in place. **Cancel / close** discards the current unsaved form;
earlier completed saves remain. Reload checks for external changes and discards
unsaved changes only after confirmation. A concurrent update blocks Save rather
than replacing somebody else's settings.

Deletion requires confirmation. A profile used by the current request, user default
or current project must first be deselected there. Other projects cannot be
enumerated; a deleted profile's selection there will need repair. Deletion never
removes conversations, credentials, cache or provider-side records.

## Models and persistent favorites

Use **Models / favorites** after saving the generation route. The explicit model
in Profile remains its default. Check up to 32 favorites, then Save. Space toggles
the highlighted row. Add a manual identifier when listing is unavailable; it
remains unverified. Cancel discards unsaved checks. Refresh runs only on your
explicit action; remote listing asks approval for the displayed destination and
content-free GET. Opening, selecting and saving never refresh automatically.

Favorites belong to this user/profile and exact generation destination, adapter
and credential reference. Changing the route asks you to save it first; previous
route shortlists remain stored (at most 16 per profile). An empty/failed listing
does not remove favorites. Missing entries mean availability unknown or absent
from this bounded page, not a verified deletion. When more pages exist, this
adapter reports that only its bounded first page was returned; type another
identifier manually. No full provider catalog/response is saved.

Conversation shows the active default/favorite identifiers near Reasoning and
offers Profiles. Choosing a favorite affects only the next request and expires
Preview/consent; it does not change the saved default. Existing explicitly
labelled compatible profile choices still select their entire profile. Listing
or favoriting establishes no model capability, output capacity or qualification.

If Reasoning shows only Default, inspect the explanation beside the selector and
Privacy / capabilities. Every configured fallback must support an explicit
choice. The reviewed GPT-6 Luna route uses the official OpenAI Responses
endpoint and supports the existing `openai-api` runtime declaration for that
exact transport. LocalHTTP, Groq and Gemini have no explicit effort control.

Default omits the parameter. The documented Luna default is `medium`.
Explicit `none` is a transmitted setting. Temperature and top-p conflict
with the Luna default and with active effort. With sampling configured, the
selector offers only a compatible explicit choice and Preview checks every
route. Changing the profile, favorite or effort expires the previous Preview
and consent. The Reasoning help separates documented support, offline SDK
serialization, historical acceptance of `none` and `low`, and behavioral
evidence. Selecting a value sends no request.

## Credentials without configuration secrets

Enter the symbolic lookup name in **Credential reference**. On Windows select
`os_store`, then open **Credentials → Save / update Windows credential**.
Enter the secret in the masked control and click **Save credential**. Click
**Save** separately to persist the profile reference.

In the main Workbench Help window, open **Assistant → Provider credentials
across worktrees**. The [provider credential guide](provider-credentials-worktrees.md)
covers USER and PROJECT selection, Windows and environment setup, rotation
and removal, the approved resolver extension point and connection troubleshooting.

Credentials are resolved only when an authorized operation needs authentication.
Windows/native temporary buffers are cleared and freed, but Python and provider
libraries cannot guarantee erasure of every temporary copy in process memory.

## Privacy, capabilities and fallback

**Privacy / capabilities** shows inherited project restrictions, raw profile/user
permissions and adapter evidence. Remote access requires the intersection of
profile, user and project permission, followed by consent for the actual operation.
Enabling the user/profile flag cannot override PROJECT denial. An inaccessible
project lock blocks a configuration write; explicitly close the operation and
resolve project access rather than bypassing its restrictions.

Retained payloads additionally require user/project storage permission. Use
**Configure local content storage** after saving the profile; History opt-in,
cache settings and reuse as context remain independent. Revocation expires prior
preparation but does not erase already stored content or provider records.

SUPPORTED describes the stated adapter contract, not successful execution of
your chosen model. UNKNOWN means evidence is missing; UNSUPPORTED means the
operation or parameter is unavailable. A model identifier or connection success
never upgrades capability evidence. Optional temperature/top-p values are user
defaults, subject to known route restrictions; blank leaves provider defaults.
Profile parameter defaults include an optional maximum total output allowance.
Zero/legacy preserves 800 for old profiles; enable profile parameter defaults and
set a value to save it. Conversation's explicit response maximum overrides this
default. The application ceiling remains 100,000; a route's evidenced output
limit and headroom can restrict it further. Preparation shows the effective
budget. Automatic length may reserve less than the selected maximum. Reasoning
may consume this same allowance, so the ceiling never guarantees that many
visible answer tokens. Incomplete output is reported separately, never accepted
as a completed answer or automatically retried with a larger limit.
Reasoning effort and capacity declarations remain request controls in Assistant.
Incompatible combinations are rejected without silently
removing parameters. Time limits apply to generation and embedding requests.

Existing explicitly configured fallback routes are shown with their destinations.
Keep or disable them when editing. New profiles have none; this editor does not
add or infer alternative destinations. Authorization covers the displayed routes.

## Remote model confirmation

In **Assistant settings → Privacy and permissions**, **Remote model confirmation** defaults to
**Ask for every request**. **Allow approved requests during this conversation**
offers a separate affirmative choice on an eligible remote Send. That choice
allows up to five deliberate public questions within fifteen minutes for the
approved conversation, project, profile, model and endpoint. The composer shows
the remaining model requests and **Revoke**. The grant lives in memory.

Use **Send public question** for a question you are willing to disclose. A new
attachment, private source, research excerpt, protected context or unapproved
recipient requires a fresh review of the exact payload. A LOCAL model uses its
ordinary Send flow. Research and remote compaction have separate permissions.

## Deliberate connection tests and recovery

Save the form, choose **generation** or **embedding**, then **Test connection**.
Review the model and destinations, including fallback. Open **Show exact
payload** to inspect the synthetic request when needed.
Generation sends fixed test text plus the shared product instructions; embeddings
send one fixed string. Your draft, Conversation and Sources are not included.
Cache is disabled. Confirm any remote transmission, then choose **Run connection
test**. Authentication uses the configured reference. No paid provider or real
model qualification is implied by automated tests.

**Cancel / close** cancels the test and discards late results; a request already
sent cannot be recalled. Success establishes connectivity only. If generation
reaches the test's output limit, the result confirms the connection and reports
that the answer was incomplete. Missing credentials,
denied access, wrong model, unreachable server or changed settings require fixing
the named configuration and reviewing a new test. Nothing automatically retries
with another account or installs a runtime.

Changes preserve the open Conversation and draft but expire Preview and consent.
Prepare again before sending. Settings changes from another process also invalidate
an old authorized Preview through the shared state snapshot.

**Local state management** contains expert reference import/export and scoped
deletion tools. They are not needed for ordinary profile editing. **Offline prompt
plan** explains local prompt composition; it is not an authorized provider request.
F1 opens this help in the editor; Tab/Shift+Tab navigate controls, Escape cancels,
and Enter defaults to closing without saving.

## History storage recommendations

History quotas describe local storage, independent of provider/model token
capacity. Settings shows read-only Light, Usual and Intensive suggestions within
the effective retention days, conversation count, total bytes and single-record
bytes. Suggestions apply nothing. The 128 KiB average is an explicitly hypothetical
example: fewer large conversations may fit. Measure local History storage reads
a bounded physical inventory without reading message bodies, enabling saving,
deleting, migrating or sending anything. It includes expired/attributable temporary
copies and reports both this association and all USER associations, which share
the existing USER ceiling. It is a snapshot, not a reservation or valid-context
count. Refresh the measurement after changes. No quota maximum/default is raised.
History does not save RAM manual compactions. Cleanup/deletion remains explicit.

## Further reading

The PyxCybSim book describes the wider Workbench workflow; the book is a separate
document and is not needed to configure a profile. Return to [Start here](start-here.md)
or see [Diagnostics and logs](diagnostics-logs.md) for other configuration issues.
