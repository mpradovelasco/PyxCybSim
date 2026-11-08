# L6-UX3-1 native IPython and Jupyter qualification

2026-11-08. **IMPLEMENTED / VALIDATED LOCALLY / INDEPENDENTLY REVIEWED.**

## Scope and lineage

UX3-1 covers the native Assistant frontend and preparation lifecycle,
dependency declarations, and focal regression evidence. The source authorities
are [AGENTS.md](../../AGENTS.md), [Copilot instructions](../../.github/copilot-instructions.md),
the [operational guide](../guia_operativa_agentes_pyxcybsim.md), and
[roadmap §37.45 and P0](l6_ux3_p0_characterization.md). The author's separate
authorization covers this one phase. U1–U6 are its internal increments.

- Live GitHub and primary local `main` were
  `d9fa7e176a3b286e4278c106de9e7efd233b5bc8`.
- Start of implementation was P0
  `e2e468a7c5391a67e655f397e3dd0ad2c735fd8e`, its direct child.
- Branch `codex/l6-ux3-1-native-ipython` is checked out at
  `notes/worktrees/ux3-1-native-ipython`. The initial registry contained
  primary, retained F6 and P0 worktrees. The desktop inventory showed this
  task as the sole active task for this repository.
- `4af7d6889921fad647af855b6b69b06f6b003628` changes the native adapter and
  its focal tests. `7f199aa5bbf848cfda5d7ff8ea39f42f54d2ce97` changes the
  four dependency and active guidance files. Corrective cycle 1 is
  `ca3ad338c99ab5f6833b21228ac8ffa154f3221a`. Corrective cycle 2 is
  `dad28b8fdf75c5884a822908e7835149b1c67706`, the final technical candidate.
  The closeout commit records this report and the additive roadmap disposition.

Production changes are confined to [core/llm/ipython.py](../../core/llm/ipython.py).
Read-only contracts inspected include AssistanceService, WorkflowService,
profile and state selection, `contracts.py`, the notebook example and the
existing provider, consent and rendering boundaries. The test source is
[tests/test_llm_ipython.py](../../tests/test_llm_ipython.py). Dependency changes
are in `pyproject.toml`, `om_env.yml`, `om_ml.yml` and [README.md](../../README.md).
The declarations are authoritative. `requirements.txt`, disposable venvs,
kernels, diagnostic scripts and logs are derived artifacts.

## Grammar and preparation

Load the extension with `%load_ext core.llm.ipython`. The Assistant registers
`pyxllm` as a `line_cell` magic with `no_var_expand`. For literal cell syntax,
put the magic header first, apart from leading blank lines or whitespace.

| Form | Meaning |
|---|---|
| `%pyxllm prepare --profile local-profile Explain the model` | Explicit line preparation. The remaining arguments form the question. |
| `%%pyxllm prepare --profile local-profile` followed by a body | Explicit cell preparation. |
| `%%pyxllm --profile local-profile` followed by a body | Implicit cell preparation with options. |
| `%%pyxllm` followed by a body | Implicit cell preparation with the selected defaults. |
| `%pyxllm preview [--exact]`, `%pyxllm selections`, `%pyxllm result` | Inspect pending, selected or completed state. |
| `%pyxllm send HASH [--confirm-remote]` | Explicit line dispatch of the current reviewed preparation. The remote confirmation is required by the existing route policy. |
| `%pyxllm cancel`, `%pyxllm reset` | Cancel pending work. Reset also clears the adapter's result view. |

Both preparation forms support `--profile`, `--persona`, `--system` and
`--context`. Header tokens accept spaces and tabs. Quoting and escaping of
option values follow `shlex`. The cell body is passed as literal data,
including indentation, blank-line whitespace, Unicode, and the normal IPython
terminal newline. No namespace variables, Python statements or shell commands
are evaluated. Cell commands other than `prepare`, unknown or abbreviated
flags, missing option values, bad quoting and conflicting positional question
text are rejected. Empty and whitespace-only bodies raise
`empty_magic_cell_body`.

On the P0 lineage the callback's literal-space split misclassified a tab
after `prepare`. The baseline probe also found options-only rejection, a tab
after the magic name being interpreted as part of that name by IPython, and
IPython rejecting a truly empty body before calling the registered function.
All four paths retained the earlier pending preview. The original historical
cell and kernel traceback remain unavailable.

The adapter now splits the command on whitespace, parses a bounded header
grammar and uses the existing shared preparation services. A shell-owned
cleanup transform normalizes the cell header for IPython's interactive
completion check. The execution transform emits the normal IPython cell
magic call from quoted literal strings before dedent and trailing-space
stripping. An empty literal cell reaches the owned callback for rejection.
A scoped IPython token transform takes precedence over trailing `?`
introspection for the owned line magic, including inside an indented code
block or in an IPython assignment. It accepts spaces and tabs after the
magic name and keeps the assignment target. Exact `%pyxllm?` still uses
IPython help. Unload removes only the owned registration and transforms.
Another extension's replacement and unrelated cells are preserved.

### Replacement, results and authorization

Every new cell preparation enters the existing `NativeAssistant` lock before
header parsing. This invalidates the pending object and authorization and
signals any active cancellation token. A rejected preparation cannot reuse a
previous hash or approval. Magic invocations receive new request identities
even for the same source text. Programmatic preparations also require the
current object and authorization identity when hashes happen to be equal.
An epoch check rejects reentrant cancellation or replacement during preparation.

Completed results remain visible across replacement and cancellation.
Reset and unload clear the adapter view. Existing host-owned history and
results remain governed by their own state contracts. A request already
dispatched before cancellation can finish externally, while stale completion
is suppressed by the existing token and epoch guards. Preparation and
invalid replacements generated zero provider calls. Shared exact payload and
remote-egress policy, Workbench consent, Source disclosure, RAG authorization,
and Standard/Advanced ownership retain their existing authorities.

## Runtime evidence

The baseline and source tests used `om_env` Python 3.12.13 and a process-local
checkout selection. The installed editable binding remained on F6. The U4
probe instead used a new venv with its own editable install through the
canonical installer and no inherited site packages. It verified import
origins with isolated Python. The first run included `llm-native` with
IPython 9.17.1 and httpx 0.28.1, and the second added ipykernel 7.3.0
and jupyter-client 8.10.0. The shell-only stage verified ipykernel was absent.
Both stages verified Jupyter AI, JupyterLab, Qt and cloud SDKs were absent
from that venv.

The harness executed literal cells through `InteractiveShell.run_cell` and
an actual `ZMQInteractiveShell` via matching Jupyter `execute_request`,
IOPub and `execute_reply` messages. The disposable kernel used the venv
interpreter with `-I -B -m ipykernel_launcher`, a private kernelspec, disabled
IPython history and loopback transport. The harness asserted exact prepared
content and `%pyxllm preview --exact`, remote approval invalidation, stale
Send, cancel, reset, unload and re-registration. Each run allowed one explicit
fake Send and observed zero unintended dispatches, Python socket attempts
or shell execution. Its environment excluded provider credentials.

The first disposable shell run reached valid parsing but stopped while its
CP1252 output stream tried to log the Unicode fixture. The retry used
`-X utf8` with `-I`. This was an output-encoding issue in the probe, with no
production change. The repo's saved example notebook was checked by the
focal test and was not executed as a scientific notebook.

The core focal suite passed 393 tests before review, 409 after cycle 1 and
413 at the final technical SHA. The initial offscreen Workbench run
passed seven consent, recovery and RAG cases before the first real MathJax
case failed with `math_process_failed`. The child intentionally uses isolated
Python and ignored the checkout overlay. An isolated import lookup confirmed
the renderer module was absent at the inherited F6 binding. A disposable
editable install corrected the child import. The next run reached the renderer
and exposed the absent MiniRacer dependency as `math_renderer_unavailable`.
With the declared MiniRacer 0.14.1 installed in that venv, all 33 selected
Workbench cases passed. These were import-origin and environment failures.
The corrective runs changed no renderer code.

## Dependency disposition

The beta was removed from active `llm` and `all` extras and both default
developer Conda declarations. `llm-native` and `llm-providers` retain their
previous requirements. The `jupyter` extra remains independent. The separate
`jupyter-ai` extra is exactly `jupyter-ai==3.2.0` with no upstream optional
subextras selected.

PyPI lists 3.2.0 as stable, released 2026-09-03, with Python `>=3.9`.
The exact wheel SHA-256 is
`b207302b3a452f5eb2457626e9d5473ac74dafe5ea0f1c890f28ef76009bc675`.
Its base metadata includes ACP client `>=0.3.0,<0.4.0`, router
`>=0.1.1,<0.2.0`, persona manager `>=0.2.0,<0.3.0`, tools
`>=0.7.0,<0.8.0`, Jupyter Server MCP `>=0.3.0,<0.4.0` and
JupyterLab Chat `>=0.25.0,<0.26.0`. The separately selectable `magics` and
`jupyternaut` extras include their own LiteLLM dependency.
[PyPI release](https://pypi.org/project/jupyter-ai/3.2.0/) ·
[Upstream release notes](https://jupyter-ai.readthedocs.io/en/latest/releases/v3.2.0.html)

A wheel-only resolver/install in a disposable Windows Python 3.12.13 venv
passed with JupyterLab 4.6.4, Jupyter Server 2.21.1, ipykernel 7.3.0,
IPython 9.17.1, httpx 0.28.1, OpenAI 2.44.0, Google GenAI 2.10.0 and
Groq 1.5.0. The 169-package install resolved ACP client 0.3.4, Server MCP
0.3.0 and JupyterLab Chat 0.25.3. `uv pip check` passed and the isolated
JupyterLab extension listing reported the relevant frontend components
enabled and compatible. This qualifies installation and extension discovery
for that tuple. It does not exercise agent, tool, browser or server-session
behavior. Project opt-in resolution selected the same stable pin. Installed
PyxCybSim metadata places the requirement exclusively behind the `jupyter-ai`
extra. The native install had no Jupyter AI distribution.

The historical `65fdc16` dependency edit describes Jupyter AI debugging
and replaced a separate beta magic package with the `jupyter-ai[all]`
spelling. It provides no attributable Groq request trace. The native Groq
adapter and SDK have a separate runtime and authorization path. Groq SDK
coinstallation is evidence for package compatibility. Provider/model
availability and real Jupyter AI/Groq behavior remain unqualified.

**Jupyter AI adapter — OPTIONAL / DEFERRED — POST-L7 AGENTIC CANDIDATE.**
Future ACP-compatible agents, MCP and notebook-aware interactions may
justify a separately designed adapter. Its authority would remain the
existing PyxCybSim source, execution, permission and provenance boundaries.
No adapter or provider request was part of this phase.

`requirements.txt` retains its existing dated-snapshot warning and bytes,
including the historical beta entry, with SHA-256
`5fcaf3f0ae5f8dad78e4f245fab9e379543bcd399a08b8afd9fcbbc4e1fcd9a8`. The canonical
`uv pip compile pyproject.toml --extra all -o requirements.txt` requires
resolving PyFMI. The repository records the upstream build-isolation issue.
Current PyPI metadata still lists a source archive and legacy Linux eggs for
PyFMI 2.5, with no Windows CPython 3.12 wheel. Resolving that build is a
separate scope. The current opt-in resolver receipt was written to a
disposable file. [Dependency history](../pyxcybsim_operational_readiness_roadmap.md) ·
[PyFMI release](https://pypi.org/project/PyFMI/2.5/)

## Commands and logs

`C` denotes `conda run --no-capture-output -n om_env python`. `M(label, seconds)`
denotes `C tools/agent/run_monitored.py --label <label> --hard-timeout <seconds> --`.
Commands run from the implementation worktree unless marked primary. Logs and
retained probe scripts are under `notes/agent-runs/2026-11-08/` in that checkout.
The temporary scratch root was
`C:\Users\usuario\AppData\Local\Temp\pyx-ux31-20261108`. `$Native`, `$Stable`
and `$Workbench` refer to `native/Scripts/python.exe`, `stable/Scripts/python.exe`
and `workbench/Scripts/python.exe` under that root. The `uv` version was 0.11.5.

| Check | Command | Exit and log |
|---|---|---|
| Live baseline, primary | `M(ux3_1_u1_live_main, 90) git -c credential.interactive=never ls-remote --exit-code origin refs/heads/main` | 0, `ux3_1_u1_live_main_105159.log` |
| Worktree, primary | `M(ux3_1_u1_worktree, 120) git worktree add -b codex/l6-ux3-1-native-ipython notes/worktrees/ux3-1-native-ipython e2e468a7c5391a67e655f397e3dd0ad2c735fd8e` | 0, `ux3_1_u1_worktree_105538.log` |
| Jupyter preflight | `M(ux3_1_u1_jupyter_preflight, 90) python tools/agent/preflight_runtime.py jupyter` | 0, `ux3_1_u1_jupyter_preflight_105734.log` |
| U1 baseline | `M(ux3_1_u1_baseline, 60) python -B notes/agent-runs/2026-11-08/ux3_1_u1_baseline.py` | 0, four negative cases reproduced, `ux3_1_u1_baseline_105929.log` |
| Shared state before | `M(ux3_1_shared_before, 75) python -I -B notes/agent-runs/2026-11-08/ux3_1_shared_state.py` | 0, `ux3_1_shared_before_105928.log` |
| Shared state after | `M(ux3_1_shared_after, 75) python -I -B notes/agent-runs/2026-11-08/ux3_1_shared_state.py` | 0, exact match to the before record, `ux3_1_shared_after_112404.log` |
| Native focal tests | `C tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_ipython.py --timeout 160 -- -p no:cacheprovider` | 0, 81 passed, `pytest_sandbox_tests_test_llm_ipython.py_110438.log` |
| Ruff | `M(ux3_1_u23_ruff_final, 45) python -m ruff check --no-cache core/llm/ipython.py tests/test_llm_ipython.py` | 0, `ux3_1_u23_ruff_final_110840.log`. Initial `ux3_1_u23_ruff_110728.log` exited 1 for B007, corrected by restructuring the first-line search. |
| Native install | `M(ux3_1_native_install, 240) $Native -I -B tools/agent/install_editable.py --extras llm-native` | 0, `ux3_1_native_install_111027.log` and `install_editable_111027.log` |
| Native shell | `M(ux3_1_u4_native_shell_utf8, 120) $Native -I -B -X utf8 notes/agent-runs/2026-11-08/ux3_1_native_runtime.py shell $Scratch` | 0, `ux3_1_u4_native_shell_utf8_111518.log`. Initial `ux3_1_u4_native_shell_111337.log` exited 1 on CP1252 log encoding. |
| Kernel addition | `M(ux3_1_u4_ipykernel_install, 120) uv --no-config pip install --python $Native --index-url https://pypi.org/simple --only-binary :all: ipykernel==7.3.0` | 0, `ux3_1_u4_ipykernel_install_111522.log` |
| Native dependency check | `M(ux3_1_u4_native_pip_check, 50) uv --no-config pip check --python $Native` | 0, `ux3_1_u4_native_pip_check_111525.log` |
| Actual kernel | `M(ux3_1_u4_native_kernel, 150) $Native -I -B -X utf8 notes/agent-runs/2026-11-08/ux3_1_native_runtime.py kernel $Scratch` | 0, `ux3_1_u4_native_kernel_111527.log` |
| Stable install | `M(ux3_1_stable_install, 240) uv --no-config pip install --python $Stable --index-url https://pypi.org/simple --only-binary :all: jupyter-ai==3.2.0 jupyterlab==4.6.4 jupyter-server==2.21.1 ipykernel==7.3.0 ipython==9.17.1 httpx==0.28.1 openai==2.44.0 google-genai==2.10.0 groq==1.5.0` | 0, `ux3_1_stable_install_110258.log` |
| Stable dependency check | `M(ux3_1_stable_check, 45) uv --no-config pip check --python $Stable` | 0, `ux3_1_stable_check_110557.log` |
| Stable frontend discovery | `M(ux3_1_stable_labextensions, 75) $Stable -I -B -m jupyterlab.labextensions list` | 0, `ux3_1_stable_labextensions_110601.log` |
| Opt-in project resolution | `M(ux3_1_opt_in_resolve, 100) uv --no-config pip compile pyproject.toml --extra jupyter --extra jupyter-ai --python $Stable --index-url https://pypi.org/simple --only-binary :all: -o $Scratch/jupyter-ai-opt-in.txt` | 0, stable pin only, `ux3_1_opt_in_resolve_111337.log` |
| Declaration and installed metadata | `M(ux3_1_dependency_native, 60) $Native -I -B -X utf8 notes/agent-runs/2026-11-08/ux3_1_dependency_check.py native` and `M(ux3_1_dependency_stable, 60) $Stable -I -B -X utf8 notes/agent-runs/2026-11-08/ux3_1_dependency_check.py stable` | 0 each, `ux3_1_dependency_native_111633.log` and `ux3_1_dependency_stable_111636.log` |
| Core integrated tests | `C tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_ipython.py tests/test_llm_assistance.py tests/test_llm_workflows.py tests/test_llm_supervised_compaction.py tests/test_llm_source_context.py tests/test_llm_message_transport.py --timeout 180 -- -p no:cacheprovider` | 0, 393 passed, `pytest_sandbox_tests_test_llm_ipython.py_tests_test_llm_assistance.py_tests_test_llm_workflows.py_tests_test_l_111335.log` |
| Final core tests | Same core integrated command at `dad28b8fdf75c5884a822908e7835149b1c67706` | 0, **413 passed**, `pytest_sandbox_tests_test_llm_ipython.py_tests_test_llm_assistance.py_tests_test_llm_workflows.py_tests_test_l_113915.log` |
| Final Ruff | `M(ux3_1_cycle2_ruff, 45) python -m ruff check --no-cache core/llm/ipython.py tests/test_llm_ipython.py` | 0, `ux3_1_cycle2_ruff_113811.log` |
| Final native-only shell | `M(ux3_1_cycle2_shell, 120) $Scratch/cycle1-shell/native/Scripts/python.exe -I -B -X utf8 notes/agent-runs/2026-11-08/ux3_1_native_runtime.py shell $Scratch/cycle1-shell` | 0, `ux3_1_cycle2_shell_113917.log` |
| Final actual kernel | `M(ux3_1_cycle2_kernel, 150) $Native -I -B -X utf8 notes/agent-runs/2026-11-08/ux3_1_native_runtime.py kernel $Scratch` | 0, `ux3_1_cycle2_kernel_113920.log` |
| Final shared-state comparison | `M(ux3_1_shared_final, 75) python -I -B notes/agent-runs/2026-11-08/ux3_1_shared_state.py` | 0, before/after records match, `ux3_1_shared_final_114105.log` |

The source runs set `PYTHONPATH` to the selected checkout for those processes
and disabled user-site and bytecode writes. Native installation used isolated
pip config and cache, the PyPI index, wheel-only dependencies, and test
constraints `ipython==9.17.1` and `httpx==0.28.1`. Only the disposable
Workbench test venv inherited `om_env` site packages, using a private
`install_editable.py --no-deps --extras=` binding.

The selected Workbench command used `QT_QPA_PLATFORM=offscreen` and the
following selection with `tools/agent/run_tests.py`. The outer wrapper
selected the appropriate interpreter.

```powershell
$Cases = 'remote_normal_send_exact_preview_confirmation or r2_delivery_failure_preserves_answer_and_can_reproject or frozen_history_survives_each_separately_authorized_rag_stage or explicit_loss_and_remote_permission_are_separate or failed_reduced_result_preserves_previous_summary or baseline_scientific_scalars_render or real_child_renders_scientific_corpus'
& $Workbench -I -B tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_ux2.py tests/gui/test_assistant_context_recovery.py tests/gui/test_assistant_scientific_rendering.py --timeout 150 -- -p no:cacheprovider -k $Cases
```

The shared-interpreter attempt logged
`pytest_sandbox_tests_gui_test_workbench_llm_ux2.py_tests_gui_test_assistant_context_recovery.py_tests_gui_test_111518.log`
with exit 1. The isolated worker import was diagnosed by
`ux3_1_u6_worker_binding_111727.log`. The disposable binding command and
verified isolated origin are in `ux3_1_u6_workbench_binding_111814.log` and
`ux3_1_u6_workbench_worker_origin_111824.log`, both exit 0. A second test
attempt, `ux3_1_u6_workbench_focal_111826.log`, exited 1 because the inherited
environment also lacked MiniRacer. The existing `mini-racer==0.14.1` GUI pin
was installed only into the Workbench venv, with exit 0 in
`ux3_1_u6_workbench_miniracer_112127.log`. The corrected environment passed
the same selection in `ux3_1_u6_workbench_focal_final_112131.log`. The final
technical SHA repeated the selection using `M(ux3_1_cycle2_workbench, 180)`.
It exited 0 with **33 passed** and 162 deselected. The final wrapper and
pytest logs are `ux3_1_cycle2_workbench_113914.log` and
`pytest_sandbox_tests_gui_test_workbench_llm_ux2.py_tests_gui_test_assistant_context_recovery.py_tests_gui_test_113914.log`.
The wrapper's QSettings guard matched. The before/after state comparison
also matched the F6 editable origin, 297 distribution identities, 416 Conda
metadata records and the native QSettings snapshot.

## Independent review

The fresh-context reviewer failed the initial technical candidate
`7f199aa5bbf848cfda5d7ff8ea39f42f54d2ce97`. Their actual shell and loopback
kernel reproduced `%pyxllm prepare What is ux31_probe[0]?` being transformed
to IPython `pinfo`. The synthetic namespace object's `__getitem__` ran and
the previous preparation remained pending. The review classified this as
P1. It also reproduced three P2 cases involving tabs in mixed cells,
escaped trailing spaces, and terminal completion for an indented header.
The independent before-fix receipts are
`ux3_1_independent_review_shell_complete_112745.log` and
`ux3_1_independent_review_kernel_escalated_112811.log`. Both exited 0 while
asserting the defects. An earlier un-escalated kernel teardown failed with
Windows invalid-handle status before the managed retry passed.

Cycle 1 corrected those cases in the native adapter and added literal input
regressions. The reviewer confirmed those corrections but failed cycle 1
because the separate, supported IPython assignment form
`assigned = %pyxllm prepare What is ux31_probe[0]?` still reached `pinfo`.
It also rejected a tab after the assigned magic name. The independent
receipts were `ux3_1_independent_cycle1_shell_113525.log` and
`ux3_1_independent_cycle1_kernel_113529.log`, both exit 0 while asserting
the remaining P1 defect.

Cycle 2 uses IPython's `MagicAssign` recognition for the owned magic and
gives that request precedence at the start of the statement. The assignment
target is retained. The implementation and review remained separate.

**Independent review PASS** at `dad28b8fdf75c5884a822908e7835149b1c67706`.
Two corrective cycles were used. The reviewer independently exercised
ordinary, tab-delimited, indented, annotated and multiline assignment
forms and continued arguments. Their namespace sentinel observed zero
lookups. Invalid replacements revoked prior remote approval and stale
Send failed. Exact current-hash Send still required remote confirmation.
The probes checked neighboring help, quoted Python, modulo expressions,
foreign magics and unload ownership. Both ran via the canonical monitored
runner with a 90-second hard timeout and command
`$Native -I -B -u -X utf8 notes/agent-runs/2026-11-08/ux3_1_independent_review_cycle2.py <shell|kernel> $Scratch`.
They exited 0 with zero provider calls or egress attempts.
Receipts are `ux3_1_independent_cycle2_shell_114022.log` and
`ux3_1_independent_cycle2_kernel_114025.log`. Author smoke and acceptance
remain separate.

## Author smoke

1. Use a candidate kernel or start IPython with the disposable `$Native`
   interpreter, with a private `IPYTHONDIR`. Select a configured safe local
   profile and execute `%load_ext core.llm.ipython`.
2. Run a cell beginning `%%pyxllm --profile local-profile` with
   `Explain the λ² term.` on the next line. Check that it shows **PREVIEW ONLY**.
   Repeat with `prepare` and a literal tab before `--profile`.
3. Run `%pyxllm preview --exact` in a separate cell and note the hash.
   Submit a cell containing only `%%pyxllm`. Expect `empty_magic_cell_body`.
   The old preview is gone and a Send with its previous hash is stale.
4. Prepare again, then run `%pyxllm cancel` and
   `%unload_ext core.llm.ipython`. Reload and confirm a new preparation is
   available. This smoke needs no actual Send or provider credential.

## Preserved boundaries

The native Assistant and its shared authorization remain authoritative.
Declarative source, validation/binding, lowering and scientific execution
remain separate. Scientific Memory, source provenance, simulation inputs,
units, time and solver semantics, datasets and metrics retain their existing
owners. UX3-2, UX3-WEB, L7 and post-L7 agentic implementation remain separate.
UX3-WEB retains default-off, separately scoped research permissions.

**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**

## UX3-1R presentation follow-up

The author confirmed the grammar in a manual notebook smoke and requested
shorter output and recovery messages. The [UX3-1R report](l6_ux3_1r_ipython_usability.md)
records the revised presentation, saved smoke and independent validation.
Use its smoke for the current output. The grammar, invalidation and Send
contracts in this report still apply.

## Joint author acceptance (2026-11-08)

**UX3-1 — AUTHOR TECHNICALLY APPROVED / SOURCE PUBLICATION AUTHORIZED.**

**UX3-1 + UX3-1R — AUTHOR SMOKE PASS.**

The author confirmed the native notebook smoke and accepted the UX3-1
grammar, literal cell handling and preview invalidation in the joint source
candidate `be9e3e47440304c3ce870732f8e1ad81553146a8`, which includes the
UX3-1 closeout `6dd7eec836ae009f0db78507d7d5ef1103c9b642`. Explicit Send
and independent remote consent remain part of the accepted interface.

**Jupyter AI — OPTIONAL / DEFERRED.** The declared `jupyter-ai` extra pins
`jupyter-ai==3.2.0`. The installation and discovery evidence above
qualifies that dependency contract. Native notebook assistance and provider
SDK selection are independent. The beta entry in the generated
`requirements.txt` is historical. Real Groq compatibility remains
unqualified. **Jupyter AI ACP/MCP adapter — OPTIONAL / DEFERRED — POST-L7
AGENTIC CANDIDATE.** See the
[joint decision](../pyxcybsim_llm_v1_roadmap.md#3748-joint-ux3-1-and-ux3-1r-author-acceptance-2026-11-08)
and [final validation](l6_ux3_1r_ipython_usability.md#joint-author-acceptance-2026-11-08).

**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**
