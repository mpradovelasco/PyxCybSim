# Using the Assistant

Open **Assistant** from the Workbench toolbar or press **Ctrl+Alt+A**.
Use **Dock / Undock Assistant** to dock or detach the panel. You can have
several turns in one conversation or switch between active conversations
with **Conversations**. Press **F1** for help on the current page.
This guide is under **Help › Workbench Help › Assistant**. See the
[Workbench launch instructions](launch.md).

## Ask a question

1. Select **Question**, a profile and a model. In **Assistant settings**,
   choose the **Persona** if needed. The advanced context settings let you
   add system instructions for the request. The Assistant records where
   those instructions came from. Open **Manage LLM profiles** to choose
   routes and save persistent changes.
2. Write the question and attach relevant evidence. Select **Prepare / Review**.
   Open **Context Preview** to inspect excerpts, tables and omissions.
   Open **Exact Preview** to see the serialized content, steps, destinations
   and effective budget. Both views describe the same prepared request.
3. Select **Send**. For a remote stage, review the destination and authorize
   the displayed transmission or choose **Do not send**. If the profile,
   model or evidence changes, prepare the request again. When the request
   finishes, check the effective route and the logs in **Review / Audit**.

Generation produces answers. *Embeddings* turn text or queries into vectors
for evidence retrieval. Configure each operation with its own provider,
model and route. **LOCAL** uses a trusted server on your computer or private
network. **CLOUD** uses remote routes. **HYBRID** combines a local operation
and a remote operation. Workbench evaluates user, project and profile
policies and asks for authorization for applicable remote stages. Configure
servers and models separately. Some providers require an optional SDK.
See [LLM profiles](assistant-profiles.md) and the
[credentials guide](provider-credentials-worktrees.md).

## Sources, results and documents

- In **Sources**, select project files and use **Read locally**. Check
  which excerpts appear in the preview. You can select explicit evidence
  for retrieval in **Show advanced context / RAG settings**. Review
  **Build index**, **Embed query** and the generation request separately.
  Inspect retrieved excerpts, references and omissions before sending.
- To discuss an existing result, select its table in **Monitor** and use
  **Add to Assistant Sources**. In **Sources**, use **Attach dataset…** to
  attach a CSV, TSV or a supported external record. **Declare unit…**
  records a unit as a user declaration. Review included rows and fields
  in **Context Preview**. Distinguish recorded metadata, user declarations,
  justified inferences and data whose origin is unknown. A capture or
  checksum records the content read from a file. Attribution to an
  earlier run requires evidence from the producer. Keep any uncertainty
  about the origin when interpreting the result. See
  [Results in the Monitor](monitor.md).
- **Research** requires separate permission for public queries and for
  retrieval outside the granted scope. Review which terms are sent and
  where they go. After downloading a public PDF, select physical pages,
  choose **Extract selected pages** and confirm which text to include.
  Viewing a page is for inspection. An image-only page may provide no
  extractable text. The reader does not perform OCR. Check included and
  omitted pages before sending to a model. See
  [Assistant page workflows](assistant-workflows.md).

## Explain, review and propose changes

In **Standard**, select a saved `.modelspec` or `.experimentspec` source
to explain, review or refine. Choose a new destination when creating a
proposal. In **Advanced**, you can also work with Python files and notebooks
you own. Confirm ownership in **Assistant settings** to create or refine
them. For a protected generated artifact, work on its declaration or use
**Detach Copy** in Advanced where available. See the
[Standard](standard-workflow.md) and [Advanced](advanced-workflow.md) workflows.

Read the candidate, diff, diagnostics and saved source status. If the
source changed, prepare a new review. Local candidate checks are static
and tied to the candidate fingerprint. Verify binding, numerical behavior
and scientific interpretation using the explicit actions and applicable
validators. The model response is a proposal for human review. Use
Workbench's explicit actions to apply changes, run tools or start simulations.

## Use the same Assistant in Python and IPython

For the Windows distribution, open PowerShell and run
`& "<PyxCybSim folder>\python\python.exe"` for Python, or append
`-m IPython` to open the included interactive interpreter. If you use
another interpreter or your own kernel, install PyxCybSim with the
`llm-native` option in that environment and select it. These interfaces
cover Python and IPython in a terminal. They do not include Jupyter AI.
Processes that use the same user state share saved profiles.

In Python, select the ID of an existing local profile. When creating a
`NativeAssistant`, you can pass the absolute path to an existing project
as `project_root`. Review the request before executing it.

```python
from core.llm.ipython import NativeAssistant

assistant = NativeAssistant()
request = assistant.request("Which assumptions should I check?",
                            profile_id="mi-perfil-local")
prepared = assistant.prepare(request)
print(assistant.review(prepared))
```

After reviewing a local request and deciding to send it, run:

```python
authorization = assistant.authorize(prepared, explicit_action=True)
result = assistant.execute(prepared, authorization)
print(result.result.answer)
print(result.result.provenance)
```

For a remote route, review the exact request with
`assistant.review(prepared, exact=True)` and pass
`remote_egress_confirmed=True` to `authorize` only if you approve
that transmission. `assistant.cancel()` invalidates the prepared request.

In IPython, load the extension in the session and prepare a question:

```ipython
%load_ext core.llm.ipython
%pyxllm selections
%pyxllm prepare --profile mi-perfil-local Which assumptions should I check?
%pyxllm preview
%pyxllm preview --exact
```

When you approve the request, copy the send command that `preview` displays
for that fingerprint. Add `--confirm-remote` only for the displayed
destinations you approve. Use `%pyxllm result` to see the result and
`%pyxllm cancel` to invalidate the prepared request. The body of a
`%%pyxllm` cell is literal text. To associate an explicit project in
IPython, see the [credentials guide](provider-credentials-worktrees.md).

## Privacy, memory and recovery

- User state lives in `%LOCALAPPDATA%\PyxCybSim\llm`. Project configuration
  lives in `<project>\.pyxcybsim\llm`. Saving history is optional.
  The active conversation, its summary and temporary permissions belong
  to the session. Importing messages from other conversations or reusing
  **Scientific Memory** requires explicit selection. Review the content,
  provenance and currency.
- **Local state management** lets you inspect or export configuration with
  credential references and review the removal of cache, index or
  configuration data within a selected scope. Local actions retain their
  user or project scope. Revoking authorization, clearing the cache and
  deleting provider records are independent operations.
- If sending fails, see **Review / Audit** and
  [Diagnostics and logs](diagnostics-logs.md). After correcting a credential,
  SDK, endpoint, model or limit, prepare another request. **Cancel** invalidates
  the operation, discards late deliveries and lets you review or recover the
  relevant draft. The destination may have received data that already left
  your computer.
- Workbench renders supported formulas offline. If an expression is outside
  the supported subset or the renderer fails, its source text appears.
  Keep and review the original notation, units and values before using a
  scientific interpretation.

## Further reading

See [Getting started with Workbench](start-here.md) for project tasks and
the independent *PyxCybSim book* for scientific methods.
