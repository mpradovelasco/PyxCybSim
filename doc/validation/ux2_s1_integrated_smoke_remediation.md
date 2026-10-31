# UX2-S1 — Integrated Assistant usability and responsiveness

2026-10-31. Implementation campaign authorized in chat; three bounded local
increments, no publication. Global L6-UX2 acceptance and independent review are
separate. C3 / RDX3-RESULT-PROVENANCE-01 remains OPEN / UNIMPLEMENTED / NOT WAIVED.
UX2-D, UX3, L7 and Book Phase 10 have no execution authorization.

## Authority and baseline

Classification: implementation, GUI debugging and focal native validation.
Layer: Workbench presentation; one listing-only diagnostic normalization in the
existing client. Source authority remains the saved widgets and shared services;
no generated artifacts or scientific sources are edited.

Live GitHub main and clean local main both verified at
`5769f209f7fbc4c9331521a1038b937c07b59f2a`. Created the requested local branch
`codex/l6-ux2-s1-smoke-usability`. No fetch/push or private state mutation is
needed. Restricted Git credential-helper execution failed with access denial;
the unchanged remote query passed through managed escalation. env_check exited
0, required failures 0. om_env resolves to
`C:\DesarrolloyDatos\Areas\Working\Python\om_env\python.exe`; core and sessions
resolve to this checkout (provenance log `ux2s1_profile_provenance_231016.log`).
The two author images are unavailable; only the exact supplied descriptions
are reproduction references. Synthetic captures are new evidence, not recreated
author screenshots or author acceptance.

Inspected authorities: AGENTS, canonical Copilot instructions, operational guide,
LLM roadmap current RDX/UX2 dispositions, UX2-A/B/C reports and Sources S0–S4
interfaces, documentation lifecycle, test/monitor/settings/source-manifest tools.
The roadmap execution prompt was inspected as context; this explicit campaign's
three-increment autonomy supersedes its generic per-phase invocation protocol.

## S1-A — models, conversations and source evidence

Read-only allowlisted inspection of the existing profiles found:

| Profile | Effective configured generation route | Listing route |
|---|---|---|
| smoke-openai | OpenAI / Responses / openai-api / remote / gpt-6-luna | https://api.openai.com/v1/models |
| smoke-ollama | local / chat-completions / Ollama / local / phi4 | http://127.0.0.1:11434/api/tags |

No credential value was read or resolved; no provider was constructed or started.
The author's phi4-mini may be a transient session choice, not the stored phi4.
These distinct names are not a defect. Both adapters implement listing. The
historical generic error cannot establish whether access, transport, incompatible
endpoint or another failure caused that episode. No historical cause is invented
and no remote listing was run. Editing remains in the existing Profile Manager.

Previously all unknown listing failures suggested unsupported listing. Now an
allowlisted diagnostic distinguishes operation unavailable, HTTP 404/405/501 at
the listing endpoint, access/credential, transport, timeout, malformed response,
server/rate/quota and unclassified failure. Success and successful-empty listing
are separate; both explicitly retain selection. A visible Manage profiles action
opens RDX-4. Raw vendor errors never enter ordinary presentation. Authorization,
single primary GET, payload, cancellation, no retry/fallback/cache are unchanged.

Previously Conversations competed with navigation and New in one header row.
It now owns a labelled expanding row with active count, ordinal/saved-state/title,
full title/project tooltip and accessible text, up to eight items and native
keyboard navigation. Session identities, RAM quotas, History receipts and busy
switch restrictions remain authoritative in assistant_sessions.py.

The exact literal `source: core/llm/assistance.py` originates in DEFAULT_PERSONA's
Provenance, the shipped instruction definition. Preview explains this separately
from selected source fragments. result.provenance is RouteProvenance (actual,
attempted, cache origin), not file access. Structured references are model claims;
matching a supplied citation locator also does not prove reading. Current Sources
selection/local consultation/current Preview counts are separate from retained
transmission receipts and previous-result text. Audit retains every hash/identity.
A synthetic model claims it read an unselected file: its unknown citation is
diagnosed, not admitted, and creates zero source_transmissions.

Changed: client.py (listing-only HTTP diagnostic), llm_assist_service.py (readable
provenance boundaries), widgets llm_assist.py, assistant_sessions.py, new
assistant_guidance.py, new tests/gui/test_workbench_ux2_s1.py and this report.
No declaration, simulation, solver, units, ZOH/state-jump, dataset, metrics,
external scientific runtime, budget, consent or persistence contract changes.

S1-A saved-file gate: 114 PASS / exit 0, canonical run_tests scope sandbox, paths
`test_workbench_ux2_s1.py`, `test_workbench_llm_sessions.py`,
`test_workbench_llm_workflows.py`, `test_workbench_source_integration.py` under
tests/gui plus tests/test_llm_discovery.py; timeout 300, maxfail 2, private cache.
Log `pytest_sandbox_tests_gui_test_workbench_ux2_s1.py_tests_gui_test_workbench_llm_sessions.py_tests_test_llm_disc_231254.log`.
Native Windows gate: same wrapper with PYXCYBSIM_S3_QT_PLATFORM=windows, new test
module, `-k conversations_narrow`: 4 PASS / 10 deselected / exit 0, log
`pytest_sandbox_tests_gui_test_workbench_ux2_s1.py_231341.log`. Light/Dark,
docked/floating, narrow long titles and keyboard; original PNGs retained in the
log's private pytest temp directory. Both QSettings/HKCU guards UNCHANGED.

Ruff GUI/service/tests exit 0, `ux2s1_a_ruff_gui_231403.log`. Full changed-file
Ruff exit 1 retains eight preexisting client findings; baseline/current exact
code/message comparison passes, `ux2s1_a_lint_delta_231400.log`, no new finding.
Initial test collection exit 2 (`231152`) was invalid synthetic ProviderDiagnostic
construction; exit 1 (`231206`) exposed a new init-order missing Sources guard,
corrected. Focal 39 PASS (`231220`) predates final HTTP classification; the 114
gate qualifies the final increment. No failures are retroactively called passes.
All logs are under notes/agent-runs/2026-10-31, retained operational evidence.

S1-A local commit: `1de1b12`. S1-B/S1-C follow under the same bounded authority.

## S1-B — guided interaction and context comprehension

F1 now opens a small accessible workflow dialog for the visible page, independent
of the focused control. Each page explains purpose, currently available actions,
the usual sequence, principal controls, local retention/transmission and next
steps. The bundled assistant-workflows.md is shared with the existing help
catalog. Conversation, Settings, Review/Audit, Sources, History, Context and
Compaction are covered; expert State/Offline pages have bounded guidance too.
Memory keeps focused-control help; standalone History/Compaction and Request
details receive specific F1. Tooltips/accessibility descriptions remain available.

Primary actions use static, widget-local QSS with Qt palette highlight/text roles;
secondary actions remain neutral. Cancel and destructive actions have dashed
borders and explicit labels. Focus, hover and disabled styles do not require
event-time recomputation. No default consent action, global stylesheet or fixed
Light/Dark color is introduced. Local-button tooltips now survive busy-state
refresh instead of being replaced by empty text. Current profile/model are named
in the effective route line even when the combo selects the effective default.

The old "Context: auto" control is labelled "Recent: auto" to identify its actual
scope. The compact context summary now combines sources, eligible recent messages,
explicit History, compaction and approved requested Memory, plus preparation
state. Request details and Context progressively distinguish selected/locally
read/admitted sources, pasted text, pending eligibility, requested/approved Memory,
selected/available compactions and RAM loss on closing the session. Selected
target/attachment counts retain their existing manifest admission contract.
Prepared measures use the existing BudgetAssessment; DECLARED capacity remains
an estimate and UNKNOWN has no fabricated percentage or remaining tokens.
Omissions have readable reasons with exact records retained in Audit. Technical
selection-identity records are not counted as omitted content. Review/compaction
is discoverable from Recent; automatic compaction and durable compaction remain
unimplemented. No automatic inclusion, budget or consent changed.

Additional inspected/changed sources: assistant_context.py (summary presentation),
assistant_history.py (dialog help), new bundled assistant-workflows.md and help
catalog/profile cross-links; existing assistant polish, Memory UX, secondary-view
and help-catalog tests adapt their presentation expectations while preserving
wire, source count, authorization and no-transmission assertions. No generated
artifact, scientific source, new dependency or persistence exists.

Validation (all canonical om_env wrappers; QSettings/HKCU UNCHANGED):

- 187 PASS / exit 0, `pytest_sandbox_tests_gui_test_workbench_ux2_s1.py_tests_gui_test_workbench_assistant_polish.py_tests_gui_test__231842.log`:
  new module, assistant polish, Memory UX, compaction and secondary views;
  scope sandbox, timeout 300, maxfail 3, private cache.
- Windows native: 7 PASS / 18 deselected / exit 0,
  `pytest_sandbox_tests_gui_test_workbench_ux2_s1.py_tests_gui_test_workbench_llm_compaction.py_231934.log`;
  new module + compaction, `-k 'f1 or action_hierarchy or context_overview or native'`.
  Actual Light/Dark PNGs inspected; unchanged originals remain in private temp.
- Final new-module/help-catalog gate uses scope sandbox, timeout 120, maxfail 1,
  private cache; its final receipt is recorded below.
- Ruff changed GUI/tests PASS / exit 0, `ux2s1_b_final_ruff_232559.log`.

Intermediate evidence is retained: `231747` exit 1 (85 PASS/3 FAIL: showEvent
overwrote the new summary and old tests expected identical compact/detail text).
`232131` exit 124: the new capacity fixture patched getInt instead of the actual
QDialog, blocked on input and was terminated by the 180-second watchdog. Product
was not changed for this fixture failure. `232508` exit 1 (24 PASS/2 FAIL) and
`232544` exit 1 (51 PASS/1 FAIL) identified a DECLARED spelling expectation and
missing help-catalog cross-links/Further reading; `232629` exit 1 required the
catalog's outward book reference. Corrected the actual resource/fixture, not
the canonical help checks. These are not successful final qualification runs.

Final gate: 52 PASS / exit 0,
`pytest_sandbox_tests_gui_test_workbench_ux2_s1.py_tests_gui_test_workbench_info_service.py_232648.log`.
S1-B commit follows this passing receipt; S1-C performance work is separate.
