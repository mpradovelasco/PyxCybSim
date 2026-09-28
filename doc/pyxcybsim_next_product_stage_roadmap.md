# PyxCybSim: pre-Metrics transition and next product stage

Status: canonical transition roadmap; PM1 PASS / COMPLETE / AUTHOR APPROVED, future campaigns not executable.
Created: 2026-09-28. Authority: current code/tests, canonical design documents,
`.github/copilot-instructions.md` and `action-plan-roadmap.prompt.md`.
Executor: `.github/prompts/action-execute-roadmap-phases.prompt.md`.
Authorized mode: `ROADMAP_EXECUTION_MODE = auto_continue_until_blocked`, bounded
to PM1 and book P9-pre only. No future capability implementation is authorized.

## Context, audit and ownership

Task classification: implementation preceded by planning inheritance audit.
Primary layer: distribution/developer tooling and packaged functional help.
Secondary layer: book documentation, independently owned by
`doc/docsource_extension_external_layer.md`. No scientific flow dominates.
Scientific modules, source declarations, tests and runtime contracts are context.

Both remotes were fetched before editing. Software started clean on main at
`55274ecb26fd014d613247626991a2a9f339ac55` (also origin/main); book repository
started clean on main at `2ef59687dcd9659049fcc7bfafd726a084f4e5dc` (also origin/main).
Upstreams were origin/main. Work branches: `codex/pre-metrics-distribution-guide`
and `codex/pre-metrics-user-guide`, respectively. PyxCybSim `book/` is a symlink
to the physical `simulation_books` checkout at
`C:/DesarrolloyDatos/Areas/PublicacionesYCharlas/Libros/Simulation/pyxcybsim`.
Only the physical book tree is edited. Neither main is a publication target.

The author confirmed that no active canonical metrics-development roadmap
exists on main. This document does not invent one. It coordinates the next
stage and will be consolidated progressively by separately authorized planning.

### Relationship to earlier authorities and conflicts

- Operational Readiness: CLOSED for new execution by the author's 2026-09-28
  instruction; historical acceptance and the operational design remain binding
  where current code confirms them. Its stale opening/remaining-phase prose is
  retained as history, not repaired or reopened here.
- Workbench Phase 1–18: existing product roadmap retained. Phases 1–17 have
  closeouts; Phase 18 still belongs there and requires backend read APIs. Its
  first cycle must not be described as fully closed before that gate closes.
  Phase 19+ is explicitly outside its executable chain.
- UX stabilization: CLOSED / DO NOT REOPEN.
- `book_doc_llm_metrics_roadmap.md`: completed 2026-06-28, despite its old
  introductory “live” label. Its final closeout wins; provenance/design input
  only, not a metrics or LLM execution authority.
- `doc/design/pyxcybsim_active_design_notes.md` consolidates historical external
  designs. Old “future” statements do not override implemented external APIs
  and VERSION 1.1/1.2 support. Re-audit residuals before defining a campaign.
- At initial audit the metrics chapter called `acc.py` work in progress, but current
  `core/metrics/` contains only `ltimetrics.py`, `moments.py` and `__init__.py`.
  This was an editorial discrepancy, not proof of a software implementation.
  The author's explicit correction removes that module reference in P9-pre;
  accumulation itself remains pending, without implying a future module name.
- The archived 2026-05-05 VCLz bioavailability signature is superseded by
  current mandatory external `CLz` and depot corrections. Preserve the archive
  as provenance; never restore its API from prose.

## Planning inheritance / Future capability map

This is a planning-evidence map, not a technical design or ordered phase list.
All implementation statements below are static source/test inspection, not new
runtime validation. “Future planning” applies to the remaining work.

| Capability | Source documents / context | Previous status | Implemented foundation | Remaining planned work / dependencies | Authority classification | Relationship to this roadmap | Future planning |
|---|---|---|---|---|---|---|---|
| Scientific boundaries | copilot instructions; flow-metrics-lti; flow-pknca; operational guide and prompt guide | Canonical | Separate model, execution, dataset, metric and R boundaries | Preserve units, observable, route, matrix and source ownership contracts in every campaign | CURRENT_BINDING_DECISION | Invariants inherited, not rewritten | No for existing contracts |
| Metrics: matrix and sampled PK | `core/metrics/{ltimetrics,moments,__init__}.py`; `tests/test_ltimetrics_terminal_mode.py`, `tests/test_moments_{adaptive_tail,iv_bolus,extended}.py`; closed docs roadmap Phase 7 | Implemented functions and tests | Matrix volumes/clearances, AUC/AUMC, terminal/flip-flop analysis; sampled moments, adaptive tails, IV origin handling and semi-NCA VCLz | Define campaign against actual current API and scientific priorities; no architecture or phases selected | IMPLEMENTED_FOUNDATION_WITH_FUTURE_WORK | Metrics development — PLANNED / DEFINITION PENDING | Yes |
| Previously discussed metric extensions | book `chapters/08_pk_metrics.tex`; book roadmap Phase 9; closed docs roadmap | Standalone MRT, accumulation and dedicated bioavailability described as future | MRT intermediates and bioavailability-aware clearance exist; these do not prove dedicated extension APIs | Reconcile each proposed capability with current code; absent `acc.py` reference removed editorially | UNCERTAIN_REQUIRES_FUTURE_REVIEW | Inherited evidence only, not an executable backlog | Yes |
| R/PKNCA integration | `core/models_r/pknca_wrapper.py`; `tests/test_pknca_helpers.py`, `test_pknca_units_resolution.py`; flow-pknca; archived `metrics_pknca_bioavailability_implementation_history.md` (2026-07-22) | Implemented boundary; older signature superseded | Pure Python table/route preparation; optional R runtime bridge | Preserve dimensional F and current CLz/depot contract; any expansion needs separate scope and R preflight | IMPLEMENTED_FOUNDATION_WITH_FUTURE_WORK | Input to metrics consolidation, no R execution now | Yes |
| Old metrics session evidence | notes audit/promotion report; April/May handoffs and July archive | Expired run/API evidence | Rationale retained by current sources/tests | No old test counts, commands or API signatures become current evidence | HISTORICAL_OR_SUPERSEDED | Provenance only | Yes before reuse |
| LLM infrastructure | `core/llm/{client,config,cache,rag,ai_helper}.py`, providers and tests; closed docs roadmap | Infrastructure exists | Provider clients, routing, caching, RAG and notebook helpers | Reassess evolution without selecting final providers/architecture here | IMPLEMENTED_FOUNDATION_WITH_FUTURE_WORK | LLM evolution track, separate planning pass | Yes |
| Workbench LLM assistance | Workbench roadmap Phase 15 closeout (2026-06-29); llm_assist service/viewmodel/widgets and prompt assembly tests | Completed review-first baseline | Deterministic bounded prompt/context and draft planning | Provider execution, insertion/writeback, richer editing/UX separate; no silent execution or mutation | CURRENT_BINDING_DECISION | Preserve baseline; no new LLM campaign | Yes |
| Extension/service registry | Workbench Phase 16; plugin_registry service/viewmodel and tests | Completed descriptive registry | Stable IDs, compatibility and availability metadata | Runtime dispatch, richer GUI integration and third-party mechanics deferred; no automatic dynamic loading | IMPLEMENTED_FOUNDATION_WITH_FUTURE_WORK | Shared input to later tools, not authorization to implement them | Yes |
| Database backend and protected library | `pyxcybsim_database_backend_design.md`; Workbench Phase 17 (2026-06-29) | Design complete, backend not delivered by that phase | Source/provenance contracts and backend-first design | PostgreSQL-first; append-only revisions, protected/locked validated models, explicit clones; stack/migrations/storage/auth/vocabularies unresolved | CURRENT_DESIGN_INPUT | Inherit design by reference; implementation planning required | Yes |
| Parameter database | Same database design: Parameter Database Semantics | Planned | Logical parameter concept/value/evidence distinction | Units, species, uncertainty, applicability, evidence and provenance; backend before GUI | PLANNED_BUT_NOT_IMPLEMENTED | Coordinated DB track; no new schema here | Yes |
| Publications, research notes and frozen studies | Same design: Frozen Study Policy, Publications, Migration/Backup/Export | Planned | File-owned sources and result manifests exist | Immutable copied inputs/source snapshots; outputs omitted by default with explicit copy policy; linked publications/notes; storage, export and access policy deferred | CURRENT_DESIGN_INPUT | Dependency for database-backed publishing | Yes |
| Database browser / Workbench integration | Workbench Phase 18 and its ready-to-use prompt | Planned, backend gate | Existing artifact/source-status services | Real importable backend read APIs for search/detail/provenance/clone planning; no fake GUI persistence | CURRENT_BINDING_DECISION | Existing roadmap retains ownership; this document coordinates only | No new roadmap for existing Phase 18 scope; gate re-audit required |
| Population/parameter estimation | Workbench Phase 19+; Phase 16 registry rationale | Candidate outside first cycle | Simulation/study execution and registry foundations | Algorithm, API, scientific contract and integration scope not chosen | PLANNED_BUT_NOT_IMPLEMENTED | Separate candidate track, no ordering imposed | Yes |
| Optimization / optimal design | Workbench Phase 19+ | Candidate | Execution and metrics foundations | Scientific/design objectives and algorithms require definition | PLANNED_BUT_NOT_IMPLEMENTED | Separate candidate track | Yes |
| Sensitivity analysis | Workbench Phase 19+ | Candidate | Sweeps and local metric diagnostic sensitivities exist | Product-level analysis is not established by those local diagnostics | PLANNED_BUT_NOT_IMPLEMENTED | Separate candidate track | Yes |
| Reporting | Workbench Phase 19+ | Candidate | Monitor plots, tables and explicit result exports | General report generation and product UX | IMPLEMENTED_FOUNDATION_WITH_FUTURE_WORK | Separate candidate track | Yes |
| Batch/comparison workflows | Workbench Phase 19+; current runners/sweeps/study API; book Phase 8 | Candidate product extension | Batch execution and validated tutorial performance evidence | User-facing comparison capability, assumptions and provenance need own scope | IMPLEMENTED_FOUNDATION_WITH_FUTURE_WORK | Do not confuse existing execution with future comparison UI | Yes |
| Database-backed study publishing | Workbench Phase 19+ and database frozen-study design | Candidate | File artifacts/manifests and design only | Depends on backend snapshot/read/write/authorization contracts | PLANNED_BUT_NOT_IMPLEMENTED | DB-dependent candidate; no order among unrelated tracks | Yes |
| Tutorial/book integration | Workbench Phase 19+; book roadmap Phases 8–12 | Phase 8 complete; later book phases gated | Tutorial outputs and manuscript | P9-pre here is bounded synchronization; metrics Phase 9 and LLM Phase 10 retain separate readiness gates; Phase 11 whole-book review and Phase 12 release closure retained | CURRENT_BINDING_DECISION | Book roadmap remains sole editorial execution authority | Yes for wider software integration; no new definition for existing book phases |
| External-layer residuals | consolidated active design notes, archived external roadmaps, current `core/models_mo` and experiment-spec sources | Mixed historical “future” statements and later implementation | Direct OM/FMU, external outcomes/datasets, declarative external workflows exist | Residual wrapper, runtime/parallel and product hardening must be reconciled against current code before selection | UNCERTAIN_REQUIRES_FUTURE_REVIEW | Preserve pointers; no inherited execution permission | Yes |
| Multi-user DB operations | Database design Product Boundary/Open Questions | Deferred beyond first product cycle | Design constraints only | Administration, deployment, regulated authorization, validation operations, backup/export and blob storage | CURRENT_DESIGN_INPUT | Additional candidate found beyond the supplied list | Yes |
| Declarative editor evolution | Workbench roadmap section 11.2 and Phase 7 closeout | Stage A/B completed; staged C/D intention | Static completions, parser diagnostics and Qt-independent service | IR-aware semantic completion and broader reusable language service require re-audit of current editor; no full LSP commitment | IMPLEMENTED_FOUNDATION_WITH_FUTURE_WORK | Additional inherited direction, not a new executable phase | Yes |
| Notebook/editor strategy | Workbench roadmap section 12; current notebook services and packaged help | Early external-editor preference, later embedded support | Persistent kernel integration and generated/detached ownership | Early preference is not a prohibition on implemented embedded notebooks; richer future UX requires a separate plan | HISTORICAL_OR_SUPERSEDED | Current product contracts supersede early implementation staging | Yes for further evolution |

Inspected planning sources also include `doc/guia_operativa_agentes_pyxcybsim.md`,
`doc/guia_prompt_files_copilot_codex.md`, `.github/prompts/` inventory,
`doc/notes_audit_and_promotion_report.md` and `doc/documentation_lifecycle.md`.
Archived designs and ignored handoffs remain subordinate to current code/tests.

## PM1 — Pre-Metrics distribution/help synchronization

Status: PASS / COMPLETE / AUTHOR APPROVED (2026-09-28). This is the only newly executed software phase.

Author decision — 2026-09-28: PM1 and P9-pre are PASS / COMPLETE / AUTHOR APPROVED.
The reviewed software commit is `11c4c07d3bb041e6530ebf569219332057eb5e91`;
the reviewed book commit is `2a6f532d4e134d8d520b5ee2fedba0e6346213a0`.
The author authorizes status/provenance-only approval commits followed by
fast-forward-only promotion, physical book first and orchestration second.
This supersedes the original feature-branch-only publication boundary below,
without authorizing any later phase. Detailed approval scope and the unchanged
approved PDF identity are recorded in `pre_metrics_distribution_book_closeout.md`.

Objective: ship tracked experiments with the portable and installed product and
teach installation, shipped reference material and external user projects accurately.
Rationale: users need tutorial sources without a developer checkout before the
metrics campaign and the book's Phase 9; upgrades must not own their work.

### Scope and smallest coherent editable set

- `packaging/build_portable.py`: deterministic explicit tracked-file copying to
  `app/experiments`, with sorted path/size/hash provenance. No Python package or
  generic wheel contract change. No ignored/untracked files copied.
- `packaging/clean_host_acceptance.py`, `packaging/d2_installer_checks.py` only
  as necessary, focused packaging/help tests, and bounded acceptance helper(s).
- Affected topics in `gui/pyxcybsim_workbench/resources/help/`; index only if
  navigation changes. Audit every topic, preserve command/action truthfulness.
- This roadmap and a durable closeout report. Book phase contract is recorded
  separately before PM1 starts.

Read-only: packaging `.iss`, payload-equivalence checker, pyproject package data,
operational design/history, all experiment/model scientific sources, core,
generation/project-context services and their existing regression tests.
Derived artifacts: portable tree/archive, installer, manifests, logs and reports;
never hand-patch an accepted payload or generated scientific Python.

### Invariants and acceptance

D2 = accepted D1 copied byte-for-byte. No Conda runtime dependency; no install-local
user state; external project and model binding semantics unchanged; no licensing
boundary change. Standard/Advanced are independent of modeler/developer status.
The project tree shows one selected project, not a merged installation view.
Examples are reference/tutorial material: copy to an external project before
editing or generating output; upgrades may replace shipped copies.

Ship all 122 currently tracked experiment files (28,009,806 bytes at audit),
including tracked study/result/reference material. No authoritative exclusion
policy was found; tracked results are retained, not confused with ignored
developer runtime output. Recompute inventory at build time.

Acceptance requires representative specchap, ryu2022 and bicmpk paths; complete
inventory/hash equality; unchanged shipped models; help loads; actual Workbench
launch with an external project; no `.pyxcybsim` under installation; existing
project-local and shipped model resolution checks; real installer install,
upgrade/reinstall and uninstall with external project preserved. Unit/static
checks alone cannot close this phase. No scientific source changes for packaging.

### Validation and dependencies

Use `conda run --no-capture-output -n om_env python tools/agent/` for
`env_check.py`, import-origin verification, `run_tests.py --scope sandbox --paths
tests/test_portable_experiments.py tests/test_d2_installer_contract.py
tests/gui/test_workbench_info_service.py tests/gui/test_workbench_explicit_project_root.py
tests/gui/test_workbench_generation_installed_layout.py`, then `run_tests.py --scope sandbox`.
Static: `git diff --check`, focused Ruff and `check_notes_lifecycle.py`.

Build through `run_monitored.py --review-after 300 --hard-timeout 1800 -- python
packaging/build_portable.py --out dist/pre-metrics/portable --conda-prefix
C:/DesarrolloyDatos/Areas/Working/Python/om_env`. Use a fresh, checked workspace
output path. Freeze/archive and verify the accepted portable payload; run the
canonical `packaging/clean_host_acceptance.py --auto-close 3` on a clean Windows
guest. Build Inno Setup 6 with `/DPayloadDir=<accepted extracted payload>` and
`/DOutDir=<campaign output>`; run existing clean-host and installer lifecycle
harnesses, including payload equivalence and external project sentinels.
Record actual full commands, exit codes, logs, hashes and all skips at closeout.
An unavailable required acceptance host leaves PM1 BLOCKED, never PASS.

Dependencies: initial audit, current portable/installer toolchain and usable clean
Windows acceptance environment. Risks: tracked reference results increase size;
path-sensitive external tutorials may require supplied external libraries/toolchains;
shipping a source is not a guarantee that every tutorial runs without preparation.
Mitigation: preserve paths/content, record inventory, and explain runtime boundaries.

Exclusions: metrics/LLM/DB implementation, GUI expansion, scientific values,
units/order/events/ZOH/solver/schema/DSL grammar and external runtime changes.
No merge, rebase or promotion to main.

### Ready-to-use PM1 execution prompt

Read current AGENTS/copilot instructions, action-execute-roadmap-phases and this
roadmap. Execute PM1 only with `ROADMAP_EXECUTION_MODE = auto_continue_until_blocked`.
Inspect the named editable/read-only files. Implement explicit tracked experiment
copying and provenance, focused acceptance and help updates. Run all validation
above; do not weaken unavailable clean-host gates. Record evidence and status here.
After PM1 PASS, re-read this roadmap and the book roadmap, then execute only
P9-pre under its complete contract. Stop before Metrics and Book Phase 9.

### PM1 execution closeout — 2026-09-28

Implemented explicit tracked experiment copying/provenance in
`packaging/build_portable.py`; full experiment/help/state verification in
`packaging/clean_host_acceptance.py`; focused tests in
`tests/test_portable_experiments.py` and `tests/gui/test_workbench_info_service.py`.
Changed six help topics: launch, project-layout, start-here, experimentspec,
notebooks-scripts and external-modelica-fmu. Added source-fingerprinted archive
helper `tools/agent/freeze_portable_candidate.py`. Wheel contract, installer
recipe, scientific sources and runtime semantics unchanged.

All validation exits below are 0. Exact expanded commands and artifact hashes
are retained in the named logs and `pre_metrics_distribution_book_closeout.md`.
Log root: `notes/agent-runs/2026-09-28/`.

| Class | Canonical command / result | Log or report |
|---|---|---|
| Environment | `conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label pre_metrics_environment --hard-timeout 180 -- python tools/agent/env_check.py`; required failures 0 | `pre_metrics_environment_132040.log` |
| Focused | `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_portable_experiments.py tests/test_d2_installer_contract.py tests/gui/test_workbench_info_service.py tests/gui/test_workbench_explicit_project_root.py tests/gui/test_workbench_generation_installed_layout.py`; 77 passed | `pytest_sandbox_tests_test_portable_experiments.py_tests_test_d2_installer_contract.py_tests_gui_test_workbench_131222.log` |
| Sandbox | `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox`; 2742 passed, 1 optional local LLM skip | `pytest_sandbox_all_testpaths_131306.log` |
| Static | Focused Ruff with inherited UP017 excluded; notes lifecycle; diff hygiene | `pre_metrics_new_code_hygiene_131624.log`; final static record in integrated report |
| Portable build | `python packaging/build_portable.py --out dist/pre-metrics/portable --conda-prefix C:/DesarrolloyDatos/Areas/Working/Python/om_env`, through run_monitored | `pre_metrics_portable_build_131317.log` |
| Freeze | `python tools/agent/freeze_portable_candidate.py dist/pre-metrics/portable dist/pre-metrics/artifacts`, through run_monitored | `pre_metrics_freeze_131533.log`; `dist/pre-metrics/artifacts/portable-manifest.json` |
| Clean-host portable | Existing `d1p0_guest.ps1` through the staged `run_sandbox_gate.ps1`, `pwsh`, gate `pre-metrics-d1p0` | `pre_metrics_d1_clean_host_pwsh_131824.log`; `C:/PyxAcc/pre-metrics-d1p0-20260928-131824-results/` |
| Installer input | Accepted ZIP extraction by existing `stage_d2_payload.py`; `packaging/verify_payload_equivalence.py`: 14,360 identical files, no extras | `pre_metrics_d2_staging_132316.log`; `pre_metrics_d2_input_equivalence_132401.log` |
| Installer build | Inno Setup 6 ISCC, `/DPayloadDir=C:/PyxAcc/pm1-payload/PyxCybSim-1.2.0-portable`, current `.iss`; separately labelled upgrade fixture | `pre_metrics_installer_build_132611.log`; `pre_metrics_installer_upgrade_fixture_132720.log` |
| Installer acceptance | Existing `d2p0_guest.ps1` through `run_sandbox_gate.ps1`, `pwsh`, gate `pre-metrics-d2p0`: PASS | `pre_metrics_d2_acceptance_132922.log`; `C:/PyxAcc/pre-metrics-d2p0-20260928-132922-results/` |

Portable archive SHA-256:
`21e38e3b06f4c2780681f820e42d60df947f9be4b475044797d8d6ffd4d52706`.
Installer SHA-256:
`e2e54577e56b612c742d3a14d3ec90baefc8cd0405b4b02475638d626c680f2f`.
Artifacts: `dist/pre-metrics/artifacts/PyxCybSim-1.2.0-portable-win64-d1-pre-metrics.zip`
and `PyxCybSim-1.2.0-installer-win64.exe` in that same directory.
Experiments: 122 files / 28,009,806 bytes, no exclusions; specchap fixed-dose,
ryu2022 FMU and bicmpk OpenModelica source families verified in both products.

Real clean-host evidence includes Qt launches, packaged help, both shipped FMU
backends, model resolution, external-project generation, full installed-payload
equivalence, upgrade/reinstall and uninstall. The entire installation including
experiments was removed; external configuration, sentinel and generated sources
remained byte-identical. No installation `.pyxcybsim` or PATH mutation.
Persistent Hyper-V/reboot and optional R bridge checks were not rerun and are
not claimed. Sources still need their documented optional external dependencies.
Initial PowerShell host module resolution and pre-existing Ruff warning are
classified explicitly in the integrated report, not hidden as product failures.

Continuation gate: PASS. P9-pre may now execute under the book roadmap; scientific
and architectural exclusions remain intact. After the two bounded phases, the
next software campaign is Metrics definition/consolidation, never implementation
from the inheritance table alone.
Subsequent integrated closeout: P9-pre also PASS / COMPLETE on 2026-09-28,
with both canonical book builds and PDF QA. No further execution is authorized
by this transition phase; the next handoff below requires fresh planning.

## Next-stage handoff

NEXT SOFTWARE CAMPAIGN: **Metrics development — PLANNED / DEFINITION PENDING — NOT STARTED**.
After PM1, use `action-plan-roadmap.prompt.md` with `flow-metrics-lti.prompt.md`
and/or `flow-pknca.prompt.md` as the selected scope requires. Read this inheritance
map, current code/tests, scientific sources and book Phase 9 gate. Consolidate
inherited intentions into a fresh read-only plan; do not infer APIs or implement
anything from this entry. Write the resulting precise phase contracts before a
later authorized execution. No technical phase sequence is defined here.

OTHER FUTURE TRACKS: LLM evolution; database backend implementation (existing
design inherited); existing Workbench Phase 18 backend-dependent integration;
estimation, optimization/design, sensitivity, reporting, batch comparison,
study publishing and wider tutorial/product integration. Each preserves its
existing ownership and requires the planning stated in the table. No relative
ordering is imposed except documented dependencies.

NEXT BOOK PHASE: Phase 9 — Metrics Chapter v1 Completion,
NOT STARTED, subject to its existing author code-readiness gate.
