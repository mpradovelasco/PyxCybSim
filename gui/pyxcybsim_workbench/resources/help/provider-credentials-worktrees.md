# Provider credentials across worktrees

Open **Assistant → Details / settings → Settings / workflows → Manage LLM profiles**.
For profile fields, model favorites and retention controls, see [LLM profiles](assistant-profiles.md).

## Locate and select the existing profile

USER profiles are shared by Workbench and the native IPython Assistant when
both processes resolve the same USER state root. On Windows the default is
`%LOCALAPPDATA%\PyxCybSim\llm`. When `LOCALAPPDATA` is absent, PyxCybSim uses
`~/.local/share/PyxCybSim/llm`. A restricted launcher can redirect
`LOCALAPPDATA` even when it reports the same Windows user. Check the
effective path in the process that will prepare and send the request.

An explicitly associated project has its own `<project-root>\.pyxcybsim\llm`
settings. Each checkout can have a different PROJECT selection and policy.
Selection uses **request → project → user → shipped** precedence. For a
single native request use `--profile PROFILE`. Workbench **Use profile**
also changes the USER default. Remote permission intersects the USER,
PROJECT and profile policies before operation-specific consent. A request
override still inherits its project's restrictions.

Launch Workbench and the kernel under the intended Windows account and USER
state location. Select the interpreter bound to the intended checkout or
installation and pass the actual project root. In a trusted native
integration, `NativeAssistant(user_root=..., project_root=...)` can select an
existing absolute USER state directory explicitly. Use the directory that
contains the intended `settings.json`. Use the ordinary account and state
path for Workbench. Keep one USER state directory and one external credential
reference per shared route. Keep PROJECT state scoped to its own checkout.

### Check the active kernel

Select the intended Python environment in Jupyter or VS Code, then restart
the kernel. Use an isolated editable installation for candidate worktrees
when the operative Python environment is bound to another checkout. Run the
following in that kernel. The paths and Boolean are metadata.

```python
import os
import sys
from pathlib import Path

import core.llm.state as llm_state
from core.llm.ipython import NativeAssistant, register_magics

assistant = NativeAssistant(project_root=Path(r"C:\path\to\your\project"))
register_magics(get_ipython(), assistant)
print(sys.executable, llm_state.__file__, sep="\n")
print(assistant.service.state.locations)
print("OPENAI_API_KEY" in os.environ)  # Only for this environment reference
```

Run `%pyxllm selections` to check the available IDs. Match the source path
against the intended checkout independently of the USER and PROJECT roots.
With `%load_ext core.llm.ipython` alone the native Assistant uses the default
USER root with no project association. Use the explicit setup above when
the request belongs to a project.

## A. Windows Credential Manager

Prefer `os_store` on Windows when the Workbench and kernel run under the
same Windows account on the same workstation. Each route stores a symbolic
reference. Choose a stable name such as `author-openai` or use the existing
name if it already identifies the intended API account and project.

1. In the generation route choose **OpenAI**, its explicit model and the
   official service endpoint. Choose `os_store` and enter the symbolic name
   in **Credential reference**. For an embedding route select the provider,
   model and reference independently. Reuse the name only when both routes
   are meant to authenticate to the same API project.
2. To create or rotate the secret, open **Credentials → Save / update Windows
   credential** beside the route. Enter it in the masked control and click
   **Save credential**. This writes the generic credential
   `PyxCybSim/LLM/<name>` for the signed-in Windows user with local-machine
   persistence. The control accepts up to 2,560 UTF-8 bytes. This save takes
   effect immediately. Click **Save** separately to save the profile reference.
3. In Windows Credential Manager, check that the exact generic target exists
   under **Windows Credentials** without opening the value. The Workbench
   form reports OS-store availability without resolving the value. A
   separately authorized connection test verifies that the referenced
   credential can authenticate for the chosen operation.
4. To rotate in place, save the new key under the same name through the
   masked control. Review which routes share that name, test the intended
   operations with consent, then revoke the old key with the provider. For
   intentional local removal, delete the exact generic target in Windows
   Credential Manager after checking its consumers. Provider revocation
   and local deletion are separate operations.

Profile exports and settings contain references. A profile can share a
reference with other profiles or projects, so profile or reference deletion
leaves the external credential intact. Credentials created by this adapter
do not roam to another Windows account or machine. Non-Windows platforms
report the store unavailable. When the target is missing or inaccessible,
execution fails at credential resolution before provider construction on
that route.

## B. Environment reference

Choose `environment` and enter the exact variable name, such as
`OPENAI_API_KEY` for OpenAI. The resolver reads that name from the executing
process at authorized use. The profile can also refer to a different
explicit name. A Boolean name check establishes inheritance only.

In PowerShell, `Test-Path Env:OPENAI_API_KEY` reports the name's presence in
the current process. Use the Boolean check above in the actual notebook
kernel. Prefer your existing secure launcher or secret injection mechanism.
A process-scoped value reaches that process and children launched with its
environment. Persistent Windows user variables can reach later logon
sessions and freshly launched processes. An already-running Workbench,
Jupyter server or kernel keeps its own environment. Restart the launcher
or server that supplies the environment, then restart its Workbench or
kernel child and repeat the name check there.

Environment values can be inherited by unrelated child programs, while
Credential Manager keeps a per-user target outside the launch environment.
Keep secrets out of notebooks, saved outputs, shell command arguments and
history, transcripts, repository files and profile exports. Prefer user
scope over machine-wide settings if you use persistent variables.

## C. Application-supplied resolver

`approved_store` names a lookup owned by a trusted host application. The
host supplies `credential_resolver` through `AssistanceService` or
`LLMClient` and resolves the reference after the execution guard. The
ordinary Workbench and default native Assistant do not configure a resolver
for this store. Choose this method only when your host already provides it.

## Review before any connection test

Select the saved profile and the generation or embedding operation in
Workbench, then click **Test connection**. Review the endpoint, model,
destination scope and any listed fallback. **Show exact payload** reveals
the fixed synthetic request on demand. The form and Preview work offline.
Remote connection tests and model listing require separate confirmation for
the displayed operation.
Remote generation and embedding can incur charges. A request already
transmitted may still be processed or billed after cancellation.

For a bounded qualification campaign, agree on the account, route, fixture
data, call count, output-token and cost ceilings before sending. Use
`max_retries=0` for the campaign and select a profile with no fallback.
Treat output-token ceilings as total output, including reasoning where
applicable. A successful test establishes that operation's connectivity.
JSON shape, reasoning controls and scientific validity each need their own
evidence.

## Troubleshoot in this order

| What you see | Check or action |
| --- | --- |
| Profile missing from the list | Compare the Windows account, effective USER root and `core.llm.state` import path in each process. Resolve an incorrect launch or interpreter before editing profiles. |
| Profile listed, different profile selected | Check the request option, explicit PROJECT selection and USER default in precedence order. Use the intended profile explicitly for the next request. |
| Credential reference missing | Inspect **generation** or **embedding** in Manage LLM profiles. Associate the intended external lookup name with the actual route. |
| Credential unavailable | Check environment name inheritance, the exact Windows generic target under the same account, or the host's approved resolver. Prepare again after correcting the lookup. |
| Permission denied before transmission | Review **Privacy / capabilities**, including PROJECT restrictions, and approve the exact operation only if appropriate. Prepare a fresh Preview after settings or route changes. |
| Provider rejected authentication or access | The service returned a response. Confirm the key belongs to the intended API project and has access to this operation. Rotate through the credential mechanism if required. |
| Provider rejected model or capability | Check the exact model, revision, API flavor and operation. Choose a different route only after reviewing and approving the change. When Reasoning shows only Default, review the route-specific explanation. |
| Network or runtime failure | Check the destination, service status, TLS or local runtime, then the timeout and attempt diagnostics. Cancellation and timeout can discard a late answer while leaving server-side processing uncertain. |

Preparation and Preview send zero requests. Send consumes the current
preparation even if credential resolution fails. A changed profile or
policy expires the old approval. Use a fresh preparation after correcting
the underlying condition.

## Author smoke checks

- **Native notebook with Ollama.** Use the kernel setup above. Run
  `%%pyxllm --profile smoke-ollama` with the body
  `State the unit of a first-order rate constant when time is measured in hours.`
  Run `%pyxllm preview` in a separate cell. Check the installed model, trusted
  loopback endpoint and selected context, then use the displayed Send
  command. Read the result with `%pyxllm result`.
- **Native notebook with the existing OpenAI profile.** First check
  `%pyxllm selections` and the profile's credential reference. Use the same
  synthetic question with `%%pyxllm --profile smoke-openai`. Inspect
  `%pyxllm preview --exact` for the official Responses endpoint, model,
  output ceiling, payload and consent requirement. Run `%pyxllm preview`
  to display the current Send command. Stop at Preview until you have approved
  those exact terms and possible charges. Then use the command with
  `--confirm-remote`. For a strict call or token
  budget, use `LLMConfig(max_retries=0, use_cache=False, use_embed_cache=False)`
  in the host's AssistanceService and pass the approved `max_output_tokens`
  to `assistant.request(...)` before preparing.
- **Workbench.** Open the intended project and inspect the same profile ID,
  generation and embedding references, and **Privacy / capabilities**.
  Prepare **Test connection** and check the destination. Use **Show exact
  payload** if you want to inspect the fixture. Run the reviewed local test
  when ready. Approve any separate remote test deliberately, including its
  destination and potential charges.

## Further reading

See [Assistant page workflows](assistant-workflows.md) for Preview and
conversation behavior and [Installing and launching](launch.md) for choosing
the Workbench project. The separate PyxCybSim book covers the wider
scientific workflow.
