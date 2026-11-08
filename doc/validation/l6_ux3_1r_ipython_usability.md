# L6-UX3-1R native notebook usability

**L6-UX3-1R — IMPLEMENTED / VALIDATED LOCALLY / INDEPENDENTLY REVIEWED.**

The local branch `codex/l6-ux3-1r-ipython-usability` was created at
`6dd7eec836ae009f0db78507d7d5ef1103c9b642`, the UX3-1 closeout. The
published main was `d9fa7e176a3b286e4278c106de9e7efd233b5bc8`. The
[UX3-1 grammar and lifecycle report](l6_ux3_1_native_ipython.md) and
[P0 characterization](l6_ux3_p0_characterization.md) retain the prior
decisions. The first UX3-1R technical commit was
`6e66f81945d91378369d61ffc6b93d572e85c234`. The independently reviewed
technical candidate is `603d4914324ec2a2fac0628e597ab7e986f42bf8`.
The local closeout commit adds this report and two historical pointers.

## Author smoke and reproduced behavior

The author prepared a two-compartment pharmacokinetics question with a local
Ollama profile and `phi4`. Preparation succeeded and printed an extensive
review. Exact Preview printed the full serialized request. An empty cell
correctly cleared the preparation. Both the empty cell and an attempt to
reopen the exact audit produced tracebacks.

The baseline probe reproduced all four observations on the UX3-1 closeout
with the same question and a deterministic fake route. Its default output
was 14 lines and 774 UTF-8 bytes. Exact output was 8,945 bytes. Empty cell
and stale audit printed 36 and 25 lines respectively. The final pending
preparation was absent, with zero provider construction attempts. These
counts describe the fixture, including its particular profile and prompt
bundle.

## Notebook interaction

| Command | Output |
| --- | --- |
| `%%pyxllm [prepare] [options]` with a question below it, or `%pyxllm prepare QUESTION` | A short summary with profile, model, destination, a question excerpt and selected context count. It confirms preparation and points to Preview. |
| `%pyxllm preview` | Question, selected destinations including frozen endpoints and fallbacks, instruction and context scope, recorded omissions or blocking diagnostics, and the operation. An eligible request has a copyable Send command containing its current preview hash. |
| `%pyxllm preview --exact` | Complete serialized request, preview identity, provenance hashes and frozen route projections. Decode the final JSON string for the immutable semantic request. The audit also includes each available exact HTTP body or adapter input, with its byte count and SHA-256. |
| `%pyxllm send HASH [--confirm-remote]` | Explicit Send through the shared authorization and execution services. A listed remote destination requires the separate confirmation flag. |
| `%pyxllm result` | The latest result. Native question answers display as plain text. |
| `%pyxllm cancel` or `%pyxllm reset` | Clear the pending preparation. Reset also clears the result view. |

Preparation shows up to 200 characters and three question lines. Preview
shows up to 1,200 characters and 16 lines. Both indicate when the question
has been shortened for display. Preview lists selected context metadata and
directs the reader to the exact audit for complete text. Text displays as
inert streams and visibly escapes terminal controls and bidirectional
formatting characters. Scientific Unicode and line breaks remain readable.
URL display suppresses user information, queries, fragments and recognized
credential-shaped paths. Projection and request identities bind the
original data.

## Expected errors and authorization

| Condition | Recovery shown in the notebook |
| --- | --- |
| `empty_magic_cell_body` | Enter a question below the cell header and run again. Any previous preparation was discarded. |
| `empty_magic_line_question` | Enter a question after `%pyxllm prepare` and run again. |
| `native_stale_preparation` on Preview | Prepare a new question. Send, cancellation or rejected replacement can clear the pending request. |
| `native_stale_preparation` on Send | The command refers to a changed or discarded preparation. Copy the current command from Preview. |
| Pre-dispatch `stale_preparation` on Send | The preview expired before sending. Prepare again and review the new request. |
| `invalid_magic_arguments` | Use the shown line or cell syntax. Quote values that contain spaces. |
| `cell_magic_only_prepares` or `cell_question_must_be_cell_body` | Use the cell body for the question and a separate line command for Preview and Send. |
| `request_state_or_selection_invalid` or `selected_persona_missing` | Inspect `%pyxllm selections` and choose a configured profile or persona. |
| `generation_route_required` or `message_serializer_unqualified` | Choose a profile that can generate answers in this installation. |
| Input or context budget failure | Shorten the supplied text and prepare again. |
| `preparation_state_policy_or_input_invalid` | Check the profile and remove sensitive input. The error does not repeat the rejected text. |
| `authorization_rejected` on remote Send without confirmation | Review the destinations. Use `--confirm-remote` only when approving the transmission. |

The magic boundary converts the known cases to IPython `UsageError` with
the original diagnostic code. The real kernel marks these cells as failed
and reports the message with an empty traceback. Unexpected exceptions and
unrecognized `AssistanceError` codes retain diagnostic tracebacks.
Python hosts retain the strict service exceptions and exact review API.

The parser, pre-parse invalidation, profile and source freshness, shared
authorization, cancellation, and execution stay on the existing paths.
An invalid replacement clears the previous preparation and grant while an
independent completed result remains available. Tests exercise stale hashes
and stored grants, a local primary with a remote fallback, and unconfirmed
remote Send. Dispatch occurs only on the explicit authorized path.

## Reproduction and evidence

`C` denotes `conda run --no-capture-output -n om_env python -B`.
`M(label, seconds)` denotes `C tools/agent/run_monitored.py --label <label> --hard-timeout <seconds> --`.
`$Scratch` was `C:/Users/usuario/AppData/Local/Temp/pyx-ux31r-20261108-201116`.
`$Native` and `$Workbench` were the corresponding `native/Scripts/python.exe`
and `workbench/Scripts/python.exe` under that root. Local logs are under
`notes/agent-runs/2026-11-08/` in the UX3-1R worktree unless marked primary.

| Check | Command | Result and log |
| --- | --- | --- |
| Published main and UX2 archive, primary | `M(ux3_1r_live_main, 90) git -c credential.interactive=never ls-remote --exit-code origin refs/heads/main refs/heads/codex/l6-ux2-global-accepted` | 0, `ux3_1r_live_main_200325.log` |
| Isolated worktree, primary | `M(ux3_1r_worktree, 90) git worktree add -b codex/l6-ux3-1r-ipython-usability notes/worktrees/ux3-1r-ipython-usability 6dd7eec836ae009f0db78507d7d5ef1103c9b642` | 0, `ux3_1r_worktree_200702.log` |
| Baseline repro | `M(ux3_1r_u1_baseline, 60) python -B notes/agent-runs/2026-11-08/ux3_1r_u1_baseline.py` | 0, `ux3_1r_u1_baseline_201119.log` |
| Native binding and dependency check | `M(ux3_1r_native_install, 220) $Native -I -B tools/agent/install_editable.py --extras llm-native`, then `M(ux3_1r_native_pip_check, 45) uv --no-config pip check --python $Native` after the ipykernel install | Both 0, `ux3_1r_native_install_201122.log`, `ux3_1r_native_ipykernel_201300.log`, `ux3_1r_native_pip_check_201304.log` |
| Terminal IPython | `M(ux3_1r_terminal_final, 70) $Native -I -B -X utf8 notes/agent-runs/2026-11-08/ux3_1r_terminal_smoke.py` | 0, `ux3_1r_terminal_final_205506.log` |
| Actual ipykernel | `M(ux3_1r_kernel_final, 115) $Native -I -B -X utf8 tools/agent/run_tests.py --scope notebook --paths tests/test_llm_ipython_kernel.py --basetemp "$Scratch/kernel-test-final" --timeout 95 -- -p no:cacheprovider` | 0, one passed, `pytest_notebook_tests_test_llm_ipython_kernel.py_205509.log` |
| Saved smoke via nbconvert | `C tools/agent/run_notebook.py experiments/tests/native_ipython_assistant_smoke.ipynb --no-inplace --clear-first --output notes/agent-runs/2026-11-08/ux3_1r_notebook_final_executed.ipynb --kernel pyx-ux31r --timeout 30 --command-timeout 120` | 0, `nbconvert_experiments_tests_native_ipython_assistant_smoke.ipynb_205507.log` |
| Core LLM regression | `C tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_ipython.py tests/test_llm_assistance.py tests/test_llm_workflows.py tests/test_llm_supervised_compaction.py tests/test_llm_source_context.py tests/test_llm_message_transport.py --timeout 180 -- -p no:cacheprovider` | 0, 434 passed, `pytest_sandbox_tests_test_llm_ipython.py_tests_test_llm_assistance.py_tests_test_llm_workflows.py_tests_test_l_205505.log` |
| Ruff | `M(ux3_1r_ruff_final, 45) python -B -m ruff check --no-cache core/llm/ipython.py core/llm/_ipython_presentation.py tests/test_llm_ipython.py tests/test_llm_ipython_kernel.py` | 0, `ux3_1r_ruff_final_205506.log` |
| Published refs, primary | `M(ux3_1r_live_main_final, 90) git -c credential.interactive=never ls-remote --exit-code origin refs/heads/main refs/heads/codex/l6-ux2-global-accepted refs/heads/codex/l6-ux3-1r-ipython-usability` | 0, main and archive match the baseline, `ux3_1r_live_main_final_205637.log` |

The native venv used Python 3.12.13, IPython 9.17.1, ipykernel 7.3.0 and
jupyter-client 8.10.0. Both interactive runtimes resolved `core/__init__.py`
and `core/llm/ipython.py` inside the UX3-1R worktree. Jupyter AI was absent.
The private kernel used `ZMQInteractiveShell`. It decoded the full audit
to the prepared UTF-8 bytes, recorded zero traceback lines for expected
errors, and made exactly two explicit fake Sends, one local and one
configured remote. The HTTP transport guard was untouched. The terminal
used `TerminalInteractiveShell` and made one explicit fake Send. The
nbconvert run used the saved cells and made zero Sends. The kernel test
reported the Windows pyzmq selector-thread warning with a successful exit.

The Workbench regression reused the established UX2-E, UX2-SF and MathJax/V8
selection from the UX3-1 report. The private Workbench venv inherited shared
site packages, had an editable binding for UX3-1R and used the declared
`mini-racer==0.14.1` pin. The run used `QT_QPA_PLATFORM=offscreen`.

```powershell
$Cases = 'remote_normal_send_exact_preview_confirmation or r2_delivery_failure_preserves_answer_and_can_reproject or frozen_history_survives_each_separately_authorized_rag_stage or explicit_loss_and_remote_permission_are_separate or failed_reduced_result_preserves_previous_summary or baseline_scientific_scalars_render or real_child_renders_scientific_corpus'
& $Workbench -I -B tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_ux2.py tests/gui/test_assistant_context_recovery.py tests/gui/test_assistant_scientific_rendering.py --timeout 150 -- -p no:cacheprovider -k $Cases
```

The Workbench wrapper exited 0 with 33 passed and 162 deselected.
See `ux3_1r_workbench_final_205504.log` and
`pytest_sandbox_tests_gui_test_workbench_llm_ux2.py_tests_gui_test_assistant_context_recovery.py_tests_gui_test_205505.log`.
The Qt settings guard matched.

## Independent review and corrective cycle

The fresh-context reviewer blocked the first technical candidate. The
terminal probe found expected input and route errors that still used
tracebacks, including one that repeated rejected credential-shaped text.
It also found that Preview labeled a configured URL as the endpoint and
Exact Preview omitted the frozen route body, that a shared stale request
reported a successful cell despite rejection, and that the new tests
imported optional IPython during collection. Both the terminal and actual
kernel probes used synthetic data. The latter reproduced the rejected-text
and stale-cell protocol defects without dispatch.

The independent terminal and kernel commands ran through
`tools/agent/run_monitored.py` using `$Native -I -B -X utf8` with
`ux3_1r_independent_candidate_probe.py` and
`ux3_1r_independent_kernel_probe.py` in the dated run directory.
The reproducibility runs exited 0 with the defects observed. See
`ux3_1r_independent_candidate_probe_203409.log` and
`ux3_1r_independent_kernel_probe_203725.log`.
The separate canonical saved-kernel test passed at the initial candidate
in `pytest_notebook_tests_test_llm_ipython_kernel.py_203533.log`.

The separate implementer committed cycle 1 at
`4e0ab6d5e332b3235dd10f66c47308c0fe42cb81` in
`notes/worktrees/ux3-1r-cycle-1`. It added the expected-error mappings,
projected destinations and complete body audit, and reported a concise
failed cell for an exact Send rejected by the shared pre-dispatch freshness
check. The existing outcome remains available to the result API. Shell-only
cases now load optional IPython through their fixtures. The corrective
worktree ran `C tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_ipython.py --timeout 160 -- -p no:cacheprovider`
with 121 passed and exit 0. The same selection with
`-p notes.ux3_1r_cycle_1_no_ipython` and plugin autoload disabled passed
57 host cases and skipped 64 shell cases with exit 0. Logs are
`pytest_sandbox_tests_test_llm_ipython.py_204538.log` and
`pytest_sandbox_tests_test_llm_ipython.py_204637.log` in that worktree's
dated run directory. Both native QSettings guards matched.

Re-review of cycle 1 found one remaining presentation gap. The configured
route URL in the legacy audit prefix could display a percent-encoded
credential-shaped path even when the projected URL was redacted. The
offline reproduction at that exact SHA is in
`ux3_1r_independent_cycle1_base_path_205011.log` with exit 0.

The separate implementer committed the second correction at
`603d4914324ec2a2fac0628e597ab7e986f42bf8` in the same corrective
worktree. The magic audit now uses the same endpoint formatter for configured
and projected URLs. The Python review retains its original output. The
canonical focal command above exited 0 with 122 passed. Changed-file Ruff
also exited 0. The corrective worktree logs are
`pytest_sandbox_tests_test_llm_ipython.py_205258.log` and
`ux3_1r_cycle_2_ruff_205257.log`. The main UX3-1R worktree fast-forwarded to
each corrective commit with exit 0. See `ux3_1r_cycle1_fast_forward_204807.log`
and `ux3_1r_cycle2_fast_forward_205414.log`.

**Independent verdict PASS** at `603d4914324ec2a2fac0628e597ab7e986f42bf8`.
The final checks verified both persisted and host-supplied encoded URLs,
stable preview identity, exact semantic and projected bytes, independent
remote consent, and byte-identical Python review output. The terminal and
loopback ipykernel probes also checked literal input, rejected credential-shaped
text, pre-dispatch stale Send, completed-result preservation and unexpected
exception diagnostics. No HTTP transport was used. The optional-import
check passed the selected host case and skipped the shell-only case, exit 0
in `pytest_sandbox_tests_test_llm_ipython.py_205611.log`.

For the independent probes, the reviewer used
`$Native -I -B -X utf8 tools/agent/run_monitored.py --label <label> --hard-timeout <seconds> -- $Native -I -B -X utf8 notes/agent-runs/2026-11-08/<script> 603d4914324ec2a2fac0628e597ab7e986f42bf8`.

| Label and timeout | Script | Exit and log |
| --- | --- | --- |
| `ux3_1r_independent_cycle2_base_path`, 55 s | `ux3_1r_independent_cycle2_base_path.py` | 0, `ux3_1r_independent_cycle2_base_path_205520.log` |
| `ux3_1r_independent_cycle2_terminal`, 70 s | `ux3_1r_independent_cycle_terminal.py` | 0, `ux3_1r_independent_cycle2_terminal_205520.log` |
| `ux3_1r_independent_cycle2_kernel`, 90 s | `ux3_1r_independent_cycle_kernel.py` | 0, `ux3_1r_independent_cycle2_kernel_205520.log` |

## Environment preservation

The live `om_env` import origin at the start of UX3-1R was the previous
UX3-1 worktree. The older phase's environment probe assumed the earlier F6
binding and exited 1. The live read-only baseline in
`ux3_1r_shared_actual_before_201237.log` captured the actual binding and
matched the final check in `ux3_1r_shared_final_205636.log` byte for byte.
Both ran `python -I -B notes/agent-runs/2026-11-08/ux3_1r_shared_state.py`
under the canonical monitor with a 60-second timeout and exited 0.
The compared record covered the
editable origin, 297 installed distribution records, 416 Conda metadata
records and both native QSettings registry views. Test isolation used
process-local settings and the two disposable editable bindings.

## Author smoke

1. Open the [offline smoke notebook](../../experiments/tests/native_ipython_assistant_smoke.ipynb)
   in a fresh kernel bound to the UX3-1R checkout. Run setup and the
   pharmacokinetics question. Check the destination and prepared status.
2. Run Preview. Check the question and selected context. Exact Preview
   is optional and contains all prepared text.
3. Run the empty cell and then its Preview. Both should give a short recovery
   message. Prepare again and check the new explicit Send instruction.
4. To see a fake answer, copy that Send command into a new cell and run it.
   Then run `%pyxllm result`. The saved smoke ends with zero calls.

The UX3-1 dependency declarations and optional Jupyter AI disposition still
apply. Real-provider qualification belongs to UX3-2. UX3-WEB remains planned
and disabled by default. The source, scientific execution and provenance
contracts retain their existing owners.

**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**

## Joint author acceptance (2026-11-08)

**UX3-1R — AUTHOR TECHNICALLY APPROVED / SOURCE PUBLICATION AUTHORIZED.**

**UX3-1 + UX3-1R — AUTHOR SMOKE PASS.**

The author confirmed successful completion of the native notebook smoke and
accepted the short preparation summary, readable Preview, full Exact Preview,
current copyable Send command, concise usage and stale-preview errors, and
completed-result lifecycle at `be9e3e47440304c3ce870732f8e1ad81553146a8`.
The independent verdict at `603d4914324ec2a2fac0628e597ab7e986f42bf8`
stands after two corrective cycles. Only these validation records and the
roadmap changed between that reviewed implementation and the accepted tip.
The 434 core and 33 Workbench passes, terminal IPython, real ipykernel, saved
notebook, Ruff, documentation lifecycle and Git integrity receipts support
acceptance. The runtime dispatch evidence uses deterministic fake providers.

This documentation-only successor records the decision and the authorized
atomic publication to `main` and `codex/l6-ux3-1-accepted`. Provider and
model qualification remains pending for UX3-2. UX3-WEB and the deferred
post-L7 Jupyter AI ACP/MCP adapter retain separate implementation gates.
[Joint roadmap decision and UX3-2 handoff](../pyxcybsim_llm_v1_roadmap.md#3748-joint-ux3-1-and-ux3-1r-author-acceptance-2026-11-08)

**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**
