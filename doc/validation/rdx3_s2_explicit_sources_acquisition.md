# RDX3 S2 — Explicit Sources acquisition and UI

Date: 2026-10-29. **S2 — PASS / IMPLEMENTED AND VALIDATED / INDEPENDENT REVIEW PENDING.**
Publication is not authorized. Parent: published main
`d7c436744bae4fa00163662ced82307aa1d42330`. Branch:
`codex/rdx3-source-context-s2`. Authority: the author's bounded S1 publication /
S2 implementation instruction and roadmap §37.1. The
[source contract](../design/rdx3_traceable_scientific_source_context.md) remains normative.

## Scope and interfaces

Classification: implementation, with documentary closure. Affected layers:
inert LLM source acquisition and Workbench assistance presentation. Saved files
are the content authority; no derived scientific artifacts are edited.

`SourceSelection -> rag.acquire_source -> SourceFact/SourceContent ->
analyze_relationships -> SourceObservation -> Sources` is a local inspection
path. `WorkbenchAssistance.discover_sources` returns names/metadata only;
`consult_sources` handles exactly the checked selections and their per-source
failures. `check_sources_current` explicitly re-reads captured selections and
compares byte-bound content, including changes with equal size/timestamps.
Qt-independent DTOs carry facts; the existing local worker owns I/O. Widgets
only present results and request explicit operations.

The current Workbench `SOURCE_RELEVANT_ROOTS` supplies the discovery scope:
core, doc, experiments, gui, models, scripts, tests and tools. Sources is a
narrower surface: hidden/ignored paths and implicit symlink/junction traversal
are excluded, without changing shared attachment or RAG policy. Traversal is
additionally capped at 2,048 entries and depth 8, with incomplete-scope notices.
It never invokes artifact classification that could open candidate content.
Existing read caps remain 512,000 bytes/file and 2,000,000 bytes/selection,
including retained captures; failed selected reads consume the pass's byte
budget too. No new roots, installation census or persistent grant is introduced.

Explicit saved-file selection plus Consult is the existing caller-side local
read request, subject to OS permissions and shared UTF-8, control-content and
secret rejection. A discovery row is not a grant. Additional internal candidates
require another explicit selection and Consult; no recursion occurs. Deselecting
a consulted source retains its consultation facts without rereading it. Resetting
the conversation/project clears this ephemeral inventory. No QSettings path,
state store, permission store, cache, profile, provider or RAG system is added.

Python and declarations reuse RAG's bounded reader without structural chunking;
readable syntax errors remain consultable. `.ipynb` is already an existing
Workbench selected-artifact format; the Sources adapter extracts the explicitly
selected document's saved cells and omits outputs/attachments/metadata. The
ordinary RAG format allowlist is unchanged, including its notebook rejection.
There is no live-kernel inspection or execution. Byte hashes, extracted text
hashes, normalization, extent and omissions are displayed separately.

Declarations retain DECLARATIVE authority even with invalid syntax. A recorded
generated Python header labels a derived artifact and upstream reference;
upstream consultation/freshness is not inferred. Reading other Python grants
no ownership: it remains UNKNOWN. Internal bindings are filename candidates,
external stdlib bindings are explicitly labeled in-memory name hints, and other
dependencies remain UNKNOWN. Only observed references are copied into each
analysis; neither installed modules nor referenced bodies are loaded.

Sources has keyboard checkboxes/mnemonics, plain text details, explicit read and
currentness controls, internal-candidate selection, and Conversation navigation
with focus restoration. It uses the existing busy/cancellation/widget lifecycle.
REFERENCED rows have no content hash; actual captures are CONSULTED.
There is no TRANSMITTED fact, automatic provider operation or scientific write.

`LlmQuestionInput`, shared Preview/Send, Composition/ContextManifest,
PreparedAssistance/MessagePlan, authorization, provider and cache contracts are
unchanged. Sources captures do not enter attachments or the request context.
That integration is S3 and is not implemented. Units, time, solver, ZOH/state
jumps, observables, datasets/exports, metrics and external runtimes are unchanged.

## Files and evidence

Changed implementation/test files (eight):

- `core/llm/rag.py`
- `gui/pyxcybsim_workbench/services/llm_assist_service.py`
- `gui/pyxcybsim_workbench/viewmodels/llm_assist.py`
- `gui/pyxcybsim_workbench/widgets/llm_assist.py`
- `gui/pyxcybsim_workbench/widgets/assistant_context.py`
- `tests/test_llm_source_context.py`
- `tests/gui/test_workbench_source_context.py` (new)
- `tests/gui/test_workbench_llm_secondary_views.py`: necessary menu expectation
  update and existing keyboard/back-navigation coverage extended to Sources.

Two documentary files complete the set: this validation record and an additive
roadmap §37.2. S1's source_context.py/source_relationships.py remain unchanged.

Inspected: AGENTS.md, Copilot instructions, operational guide, contract,
roadmap §37, documentation lifecycle and execute-roadmap prompt; all changed
files; S1 modules; shared contracts/context/profiles/assistance interfaces;
artifact_registry/source_status and generated-model provenance; execution worker;
the focused context/assistance/RAG and five existing GUI regression files below;
tests/gui/conftest.py and canonical run_tests/run_monitored/lifecycle wrappers.
No unavailable source was approximated or historical implementation imported.

Environment check and import-origin check: exit 0; interpreter
`C:\DesarrolloyDatos\Areas\Working\Python\om_env\python.exe`, core from the
authorized checkout. No environment or dependency modification was needed.
All following commands run from the repository root through
`conda run --no-capture-output -n om_env python`.
Tests use `QT_QPA_PLATFORM=offscreen` and the canonical private-settings guards.

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_source_context.py tests/gui/test_workbench_source_context.py --timeout 180 --maxfail 0 -- -p no:cacheprovider

conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_source_context.py tests/test_llm_context.py tests/test_llm_assistance.py tests/test_llm_rag.py tests/gui/test_workbench_source_context.py tests/gui/test_workbench_llm_execution.py tests/gui/test_workbench_llm_secondary_views.py tests/gui/test_workbench_llm_details_focus.py tests/gui/test_workbench_llm_attachment_recovery.py --timeout 240 --maxfail 0 -- -p no:cacheprovider

conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label rdx3_s2_ruff --hard-timeout 120 -- python -m ruff check core/llm/rag.py gui/pyxcybsim_workbench/services/llm_assist_service.py gui/pyxcybsim_workbench/viewmodels/llm_assist.py gui/pyxcybsim_workbench/widgets/llm_assist.py gui/pyxcybsim_workbench/widgets/assistant_context.py tests/test_llm_source_context.py tests/gui/test_workbench_source_context.py tests/gui/test_workbench_llm_secondary_views.py

conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label rdx3_s2_lifecycle --hard-timeout 120 -- python tools/agent/check_notes_lifecycle.py
git diff --check
git diff --cached --check
git fsck --no-reflogs
```

Operational logs remain under `notes/agent-runs/2026-10-29/`:

| Check | Result / exit | Log |
|---|---|---|
| Focal before final extra negative-budget case | 55 PASS / 0 | pytest_sandbox_tests_test_llm_source_context.py_tests_gui_test_workbench_source_context.py_210059.log |
| Final combined (includes all 56 focal cases) | 402 PASS, no skips/warnings / 0 | pytest_sandbox_tests_test_llm_source_context.py_tests_test_llm_context.py_tests_test_llm_assistance.py_tests_t_210216.log |
| Ruff, all eight affected Python files | PASS / 0 | rdx3_s2_ruff_210239.log |
| Documentation lifecycle | PASS / 0 | rdx3_s2_lifecycle_210550.log |

The combined run includes native Windows symlinks/junction rejection, byte
currentness, unselected-read traps, invalid syntax/UNKNOWN references, notebook
saved-cell identities, declaration/generated authority, aggregate caps including
invalid reads and retained captures, no provider/network/execution/write traps,
keyboard/back navigation and close during a worker. Both Qt settings snapshots
are unchanged. Native Windows execution with the offscreen QPA plugin is not
human visual acceptance or qualification of the Windows desktop QPA plugin.

Earlier failures remain in their original logs: restricted Conda/Git operations
were permission failures and succeeded under managed escalation; oversized
pytest parameter IDs exceeded the Windows environment limit (test fixture);
binary diagnostic expectation/CRLF byte accounting were test-contract issues;
the new callbacks initially omitted the existing worker token (S2 integration
defect, corrected); the old exact-menu expectation was stale after adding
Sources. One unused test import was corrected. The repository's existing pytest
cache ACL warning was avoided with `-p no:cacheprovider`; no ACL was changed.
The `_205808` combined run's 399 PASS / 1 menu failure is not relabeled as PASS.

## Limits and promotion gate

Discovery is intentionally partial and constrained to the existing Workbench
source roots. Notebook consultation selects all saved cells of the checked file;
there is no new partial-cell/range editor. Static bindings/header hints do not
certify runtime resolution, provenance or generator freshness. Recheck is an
explicit point-in-time observation, not a live filesystem monitor. Existing
native hardlink/file semantics are retained; this increment does not claim a
new adversarial filesystem security contract.

No full general suite, real provider/network, embedding, solver, FMU,
OpenModelica, R/PKNCA, notebook execution/export or scientific validation was
run or claimed. S3/S4, old OA-1/FS-1, C3 producers, L7 and Book Phase 10 were not
executed. C3 remains **OPEN / UNIMPLEMENTED / NOT WAIVED**; no LLM Code Readiness.
No new book candidate or transient canonical handoff is introduced.

Next step: independent review of the exact local S2 commit and this evidence;
then an explicit author decision on acceptance and promotion. S2 publication
and S3 implementation require separate authority. **STOP after local S2 commit.**
