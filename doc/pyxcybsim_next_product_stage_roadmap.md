# PyxCybSim: pre-Metrics transition and next product stage

Status: canonical transition/control roadmap; PM1 and P9-pre PASS / COMPLETE /
AUTHOR APPROVED. Metrics: **ROADMAP DEFINED / IMPLEMENTATION NOT STARTED /
AUTHOR APPROVAL REQUIRED**. This consolidation authorizes neither M0 nor implementation.
Created: 2026-09-28. Authority: current code/tests, canonical design documents,
`.github/copilot-instructions.md` and `action-plan-roadmap.prompt.md`.
Executor: `.github/prompts/action-execute-roadmap-phases.prompt.md`.
Historical authorized mode (2026-09-28):
`ROADMAP_EXECUTION_MODE = auto_continue_until_blocked`, bounded to PM1 and book
P9-pre only; that authorization is exhausted. The current handoff defaults to
`stop_after_each_phase` and requires a new author instruction to execute M0.

Metrics consolidation: 2026-10-01, planning/documentation only, dominant layer
`flow-metrics-lti`; `flow-pknca` is secondary only for sampled/NCA/bioavailability
contracts and optional R comparisons. The sole edited artifact is this roadmap.

## Historical context, audit and ownership — 2026-09-28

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

At that historical handoff the author confirmed that no active canonical Metrics
development roadmap existed on main. Metrics was the next software campaign,
but remained PLANNED / DEFINITION PENDING / NOT STARTED. The separately authorized
2026-10-01 consolidation below now defines its phases without executing them.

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

This is the retained 2026-09-28 planning-evidence map, not a technical design or
ordered phase list. The current Metrics contracts and post-V1 decisions below
supersede its future-planning status, without reopening its historical closeouts.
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

NEXT SOFTWARE CAMPAIGN: **Metrics — ROADMAP DEFINED / IMPLEMENTATION NOT STARTED /
AUTHOR APPROVAL REQUIRED**. Phase contracts are defined; scientific/API decisions
assigned to M0 are deliberately not decided by this consolidation. Every Metrics
phase, including M0, is NOT STARTED. PM1 and P9-pre remain accepted history.

### Authority, baseline and scientific sources

This document is the canonical campaign and transition authority.
`doc/SituacionMetrics_actualizado.md` supplies detailed scientific/technical
planning context, not a second roadmap or implementation authorization.
`doc/docsource_extension_external_layer.md` retains sole ownership of Book
Phases 9–12. No rule discovered requires editing either supporting document.

Instruction precedence for this consolidation was: `AGENTS.md`,
`.github/copilot-instructions.md`, `.github/prompts/action-plan-roadmap.prompt.md`,
`.github/prompts/flow-metrics-lti.prompt.md`, `.github/prompts/flow-pknca.prompt.md`,
`doc/guia_operativa_agentes_pyxcybsim.md`, and
`doc/guia_prompt_files_copilot_codex.md`. The lifecycle and execution handoff
requirements also apply; they do not authorize scientific work now.

Live provenance recorded on 2026-10-01 after `git fetch origin main`:

| Item | Observed state |
|---|---|
| Branch | `main` |
| HEAD and fetched `origin/main` | Both `cffc6d8f6e9ba8c872b9336b4732c8c407eb50c7` |
| Handoff comparison | Same as the supplied handoff SHA; commit adds the situation document |
| Starting `git status --short` | Empty, clean before the author supplied the PDFs |
| Later user additions | `?? doc/CybSimPKMetrics.pdf` and `?? doc/MainRevisitingVd.pdf`; understood, preserved user work |
| Reference tracking | Neither PDF returned by `git ls-files` or `git ls-tree origin/main` for those exact paths; local untracked sources, not remote-main evidence |
| Situation baseline | `55274ecb26fd014d613247626991a2a9f339ac55`; diff to current HEAD is empty for the audited metric/API/adapter/test/VdStudy paths |

The exact local scientific reference paths are
`C:/DesarrolloyDatos/Areas/ProyectosNoFinanciados/SciSimulationIDE/PyxCybSim/doc/CybSimPKMetrics.pdf`
and
`C:/DesarrolloyDatos/Areas/ProyectosNoFinanciados/SciSimulationIDE/PyxCybSim/doc/MainRevisitingVd.pdf`.
Both became available during consolidation and were inspected read-only. They
are not staged, modified, or assumed to be versioned by this task.

| Source | Identity and relevant locators (PDF page numbers) |
|---|---|
| `doc/CybSimPKMetrics.pdf` | 116 pages; SHA-256 `746bc50dc11b8b249ce5e88e814b4eb39312795db364c63931f90b1ae279dfb1`; S1.1.2 pp.25–31 MRT; S1.1.3 pp.31–41 accumulation; S1.1.4–6 pp.41–45 bioavailability; S1.3.2–3 p.67 sampled interpretation. MLMA and dosage sections supply context only, outside V1. |
| `doc/MainRevisitingVd.pdf` | 38 pages; SHA-256 `409dc0a2e7c2c8d51e207951e5c8f401ce561e26cc59ebcacdde655d11ad7435`; scenarios pp.4–6; observable/input-dependent volumes pp.8–11; Appendix A p.31; Appendix C pp.35–36 clearance/forced balance. |

Hashes match the identities recorded by the situation document. Text inspection
and rendered checks of the accumulation/bioavailability equations and general
observable volume expression establish source locations, not approved derivations.
M0 must recheck source availability and hashes; missing sources block dependent
scientific acceptance unless the author explicitly defers that capability.

### Live implementation evidence and reconciliation

All evidence here is static inspection of saved files. No scientific tests or
VdStudy notebooks were executed, and no historical test counts are current evidence.

| Classification | Current evidence and consequence for planning |
|---|---|
| Implemented: input direction | `core/metrics/ltimetrics.py` already implements `B`, one-based `j`, `u`, and `_u_direction(...)`, including mutually exclusive selection, L2 normalization of `u`, and `B @ u_hat`. Forced `CLz_general_matrix` also accepts the input direction. Arbitrary effective input direction is not missing. |
| Implemented / architectural debt: observable | Public general volume/clearance/moment matrix routes still select central concentration through `V1`/`Vc` and `central_idx`. Private `_sanitize_KBC(..., C=...)` and model `Cs` metadata do not establish a public general scalar `C` API. M0C addresses the approved public boundary. |
| Implemented: structural metrics | AUC/AUMC, Vss, terminal/flip-flop Vz and CL/CLz routes exist. Intrinsic and forced terminal balances differ. Existing mode-selection options are not evidence that all stability, excitation and observability conditions have been proved. |
| Implemented: sampled metrics | `core/metrics/moments.py` provides LULD integration, moment/clearance/volume estimators, tail policies and diagnostics. `Vss_moments` returns `(Vss, AUC_inf, AUMC_inf, MRTsys, CL)` with optional extensions; its `MRTsys` is the observable moment ratio minus the infusion correction, not proof of general amount-based MRT_system. Preserve tuple order and existing behavior. |
| Implemented: IV and semi-NCA contracts | `iv_bolus=True` excludes the initial near-zero sample and its first segment; it does not reconstruct the missing origin interval. `VCLz_moments` requires external keyword-only `CLz` and has its current depot/anchor corrections. Old dose/tail/bioavailability signatures must not return. |
| Implemented / integration debt: declarative MRT | `core/scenarios/experiment_specs/metrics.py` computes `mrt_matrix` as an inline AUMC/AUC ratio from core impulse moments. Its central selector requires the eligible single-state positive `Cp` observable. Dynamic `mrt_moments` uses finite-profile trapezoidal AUMC/AUC; the non-dynamic moment dispatcher only handles CL/Vss and rejects MRT. Inclusion in accepted metric-kind lists alone is not complete execution support. |
| Implemented: export boundaries | `core/metrics/__init__.py` and `core/api.py` expose different selected subsets. A function in the implementation module is not automatically exported by both facades. M0 inventories each surface before promising new exports. |
| Proposed / unresolved | Standalone MRT, distinct Rbar and R(t), dedicated identifiable Frel/Fabs and optional auxiliaries are campaign candidates. Names and signatures in the situation document are proposals for M0, not frozen public APIs. |
| Historical / superseded | The situation baseline and inherited book `acc.py` discrepancy predate the accepted P9-pre correction. Preserve that closeout; do not reopen it. Older API descriptions do not override the current required `CLz` signature. |

The live audit supports the proposed phase split. Its material qualifications to
the situation document are the path-dependent declarative MRT support, precise
finite-window versus extrapolated estimators, export differences, and the current
P9-pre closeout. These are migration constraints, not defects repaired here.

Inspected science/API files: `core/metrics/ltimetrics.py`,
`core/metrics/moments.py`, `core/metrics/__init__.py`, `core/api.py`, and
`core/scenarios/experiment_specs/metrics.py`. Test evidence:
`tests/test_ltimetrics_terminal_mode.py`, `tests/test_moments_extended.py`,
`tests/test_moments_adaptive_tail.py`, `tests/test_moments_iv_bolus.py`,
`tests/test_experiment_spec_metrics.py`, and the directly relevant dynamic-MRT
case in `tests/test_experiment_spec_nonlinear_hybrid.py`.
`pyproject.toml`, `tests/conftest.py` and the canonical test/notebook/lifecycle
wrappers were checked for validation selection and output behavior.

### Binding scientific and architectural invariants

- **Ownership:** exact/structural LTI metrics stay in
  `core/metrics/ltimetrics.py`; sampled profiles, moments, NCA and semi-NCA stay
  in `core/metrics/moments.py`. No new production metric modules in V1:
  no `acc.py`, `accumulation.py`, or `mrt.py`. Export facades only expose approved APIs.
- **Layering:** model/source declarations and simulation execution produce
  systems, datasets and provenance; `core.metrics` owns scientific definitions.
  The `.experimentspec` adapter binds, validates and delegates. It must not
  develop independent MRT, R or bioavailability formulas. No model/parser/runtime
  workaround for an invalid source or a metric assumption.
- **Matrices and amounts:** retain `K[dest, origin]`, state ordering, amount/balance
  definitions, unit conversions, rate/time conventions, dose scaling, subsystem
  and depot boundaries. M0 specifies stability/invertibility, finite moments,
  positivity and nonzero denominators per estimand. A general scalar output is
  not automatically a concentration with volume/clearance dimensions.
- **Input direction:** preserve `B`, `j`, `u`, `_u_direction(...)` and their current
  compatibility/normalization behavior unless a later approved phase demonstrates
  a defect. Distinguish the helper's L2 direction convention from a paper's
  system-normalized `1^T b = 1`; retain effective dose factors in nonhomogeneous
  AUC/AUMC calculations. No redesign of `b` is planned.
- **Observable:** explicit scalar `C` is the public architectural debt. M0 freezes
  shape, dimensional/physical admissibility, compound/non-central outputs,
  nonfinite/zero output rejection, and ambiguous combinations with legacy
  `V1`/`Vc`/`central_idx`. Exact signatures, defaults and errors remain M0 decisions.
  Legacy central-observable calls remain compatible within justified numerical
  tolerance, including forced-terminal and depot conventions.
- **MRT:** distinguish `MRT_system` (amount/balance residence), `MRT_y`
  (observable moments), `MRT_y,system` (observable moments corrected for input),
  and `MRT_u` (input timing). Final function names are not selected here.
  Input correction requires its stated convolution/initial-state assumptions;
  a finite-window ratio must not silently become an infinite-horizon estimate.
- **Volume identity:** under the stated stable LTI amount/balance definitions,
  `Vss^(C)(b) = CL^(C)(b) * MRT_system(b)` is distinct from replacing
  `MRT_system` with `AUMC_y/AUC_y`. Peripheral elimination alone is not a blanket
  reason to reject the former identity. M0 must reconcile the PDF's restricted
  observable-MRT statements (pp.30–31) with this distinction, without rewriting
  either scientific source in this campaign.
- **Accumulation:** Rbar compares interval-average exposure; R(t) compares
  steady-state and single-dose outputs at a fixed common phase. Peak ratios,
  trough/pre-dose ratios and extrema of R(t) are not interchangeable. M0 decides
  phase endpoints and jump sides, zero denominators, extrema timing, and finite
  versus infinite single-dose input support. Do not truncate input at tau silently.
- **Bioavailability:** conventional identifiable Frel/Fabs only after M0 approval.
  Known-F scaling in an existing estimator is not estimation of F. Require
  compatible dose, route, observable, clearance assumptions and independent
  identifying information; deriving CL from the same dose/AUC cannot identify F.
  Frel may exceed one; conventional Fabs is distinct from cumulative regional
  passage counts. MLMA is CybSim-only: no components, regional tracking,
  Modelica mechanisms or mechanistic tissue Fabs port.
- **Scope:** Metrics precedes LLM. Dosage prescription, regimen design and
  optimization are not `core.metrics` V1 completion criteria. Scientific papers
  motivate reproducible software foundations; manuscript editing/publication
  is not authorized and is not a software acceptance gate.

### M0 scientific decision register

All seven entries remain **UNRESOLVED — OWNER M0**. The locators below are
evidence to audit, not formula approval or expected numerical test values.

| ID | Decision required | Source/acceptance evidence to establish in M0 | Downstream gate |
|---|---|---|---|
| Q-01 | R(t) matrix sign / geometric-series consistency: audit `I - exp(K tau)` versus `I - exp(-K tau)` | `CybSimPKMetrics.pdf` pp.39–40, equations (221), (223), (225), (227); reconcile matrix series, scalar limit and causal response | M2 exact R(t) |
| Q-02 | Rbar asymptotic expansion and tau/MRT regime assignment | Same PDF pp.34–37, especially (210) and its following regime statement; derive the domain and remainder/approximation policy | M2 approximations |
| Q-03 | Dimensional/conceptual rederivation of proposed Fabs matrix expression | Same PDF p.44, (239)–(240); distinguish stock, flow, integrated mass and dimensionless fraction; establish identifiability or defer | M3 Fabs |
| Q-04 | Rigorous separation of MRT_system, MRT observable, MRT observable corrected for input, MRT_input | Same PDF pp.25–31 and p.67; current matrix/sample/adapter semantics; reconcile the volume identity and elimination-observable assumptions | M1 and consumers |
| Q-05 | Fixed-phase R(t) versus peak/trough/extrema definitions | Same PDF pp.38–41; different peak times, pre-dose side, interval and phase conventions must be explicit | M2 estimands/API |
| Q-06 | Limits of MRT-based accumulation approximations | Same PDF pp.34–37; input, modal weights, observation/elimination restrictions and counterexamples; no universal MRT surrogate | M2 optional approximation paths |
| Q-07 | Recalculation/validation of relevant infusion examples before test-oracle use | Situation document examples and PDF S1.2 infusion material (starting pp.47–50); M0 derives/checks assumptions and dimensions on paper and specifies independent later numerical validation | Any affected M1/M2/M3 expected values |

M0 may resolve an entry or propose an explicit author-approved deferral with its
dependent capability excluded. A necessary unresolved contract is a blocker,
not a PASS hidden behind M4. M0 remains static/read-only for scientific/runtime
artifacts: it specifies later numerical checks for Q-07 and cannot claim those
checks have run. Their successful validation is required before such values
become test expectations. No conjectural numbers are frozen here.

### Declarative integration and VdStudy preservation

M0 records a migration row for each `mrt_matrix` / `mrt_moments` path: mathematical
meaning, integration method, horizon, input correction, units, supported route,
option defaults, error behavior and result/provenance schema. Delegation must
preserve these contracts, including existing unsupported-path errors, until an
explicit approved extension is introduced. Existing names cannot silently switch
from observable MRT to amount-based MRT_system. Preserve finite trapezoidal
dynamic behavior separately from LULD/tail-based sampled estimates. Formula
extraction or new shared helpers belong in `core.metrics`, even when an adapter
first needs them. Any declarative naming/deprecation strategy is an M0 decision;
new syntax or changed source semantics needs explicit scope approval.

`experiments/VdStudy/` is regression/scientific evidence, not an editable fixture
to make a new API pass. Static inspection covered its inventory, `readme.md`,
`results/readme.md`, and source cells of `Vdis_LTIStraubeFull.ipynb`,
`Vdis_LTIStraubeLymphFull.ipynb`, `Vdis_LTIStraubeLymphStrVal.ipynb`, and
`Vdis_BjornssonFull.ipynb`. The results directory contains accepted/manual
consolidations and notebook copies; stale saved outputs are not new runtime proof.

In the Lymph case preserve **simulation input direction == metric input direction**
while observation remains central (free central concentration). The initial
Lymph bolus and event metadata must not become duplicate administration. Keep
core/depot subsystem boundaries and sampled all-amount versus central-profile
estimators distinct. Do not change accepted scientific inputs, doses, observables,
datasets or article results to fit explicit C or a renamed metric.

M0 defines source hashes, comparison fixtures, independent oracles, tolerances and
safe output destinations for later regressions. Static checks precede execution.
Future notebook execution requires canonical wrappers in an isolated/staged
evidence workspace with export destinations checked: `--no-inplace` protects the
notebook file but does not by itself protect relative XLSX/other exports. Never
run accepted studies in place if their outputs could be overwritten. Optional
R-dependent branches must be reported as static, fake-first, skipped or real
runtime, as applicable; no skipped result is real-runtime evidence.

### Campaign overview and common validation contract

The situation document's sequence is retained because explicit C is a bounded
compatibility prerequisite, followed by distinct MRT, accumulation and
bioavailability contracts. M0C is not part of M0 and is not Book Phase 9.

| Phase | Objective | Entry/exit control | Current status |
|---|---|---|---|
| M0 | Scientific/API contract audit | Fresh execution authorization; complete decision/traceability record and author approval before M0C | NOT STARTED |
| M0C | Backward-compatible explicit scalar C | Approved M0 signatures/scope; central and general-observable regression acceptance | NOT STARTED |
| M1 | MRT | Approved terminology/input contracts and M0C; structural/sample/declarative semantics accepted | NOT STARTED |
| M2 | Accumulation Rbar / R(t) | M1 and disposition of Q-01/02/05/06/07 as applicable; exact and sampled paths distinguished | NOT STARTED |
| M3 | Bioavailability and approved auxiliaries | M2; Q-03/04/07 disposition as applicable; identifiable scope only | NOT STARTED |
| M4 | Integration/regression/code-readiness closure | Accepted prior phases; evidence package ready for author's Metrics code-readiness decision | NOT STARTED |

Every future phase requires a fresh authorized start under the default mode and
records inspected/changed files, preserved contracts, actual commands, exit
codes/logs, evidence type, failures and deferrals. The editable sets below are
future planning bounds, not permission to edit them in this consolidation.
M0 chooses exact additional test files from the stated categories before
implementation; no new production module follows from a new test category.

Canonical validation selections available at consolidation:

```powershell
# V-static: documentation/scope checks, no scientific execution
git diff --check
git status --short
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py

# V-terminal: this existing file has no sandbox marker; bounded marker override
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --marker "not (r or modelica or llm or slow)" --paths tests/test_ltimetrics_terminal_mode.py

# V-profile: existing sandbox profile contracts
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_moments_extended.py tests/test_moments_adaptive_tail.py tests/test_moments_iv_bolus.py

# V-adapter: these cross-layer cases currently carry sandbox, not integration
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_metrics.py tests/test_experiment_spec_nonlinear_hybrid.py
```

These are planned scientific commands, not execution evidence. M0 adds narrow
`--scope sandbox --paths` selections for the new test categories. Use
`--scope sandbox-integration` only for selected tests actually marked both
`sandbox` and `integration`; the scope does not automatically select all adapter
tests. Check collection/selection and unexplained skips, rather than inferring
coverage from a zero exit code with relevant cases deselected.

Acceptance principles: retain existing justified tolerances, separate algebraic
roundoff/conditioning from time-grid quadrature, finite-window truncation and
tail-fit uncertainty; specify unit/scale transformations, independent analytic or
balance-based references, and invalid-domain errors. The function under test
cannot be its only oracle. M0 sets per-test tolerances after derivation, without
inventing study expected values or widening tolerances to hide regressions.

No OpenModelica/FMU dependency is established for these matrix/profile phases.
R/PKNCA is optional comparison evidence only where the same estimand, units,
route, horizon and estimator can be matched. Before any approved real-R check,
use `conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py r rpy2 pknca`,
then the canonical R test selection approved in M0. Unavailable optional runtime
is classified separately from a production regression. Environment/import-origin,
permission, stale-test/API, missing-source and scientific/modeling failures must
also be classified before changing code. Worktree execution must obey the
repository editable-install rule. Do not alter sandbox policy or dependencies
to validate this document.

### M0 — Scientific/API contract audit

- **Objective:** freeze executable scientific/API decisions and acceptance tests
  before any Metrics implementation.
- **Rationale:** public C debt, MRT naming/adapter differences and unresolved PDF
  formulas make direct implementation premature.
- **Scope:** static reconstruction of current contracts, Q-01–Q-07 disposition,
  exact signatures, compatibility and approved V1 capability boundaries.
- **Editable files:** this roadmap only, with an M0 decision/traceability and
  acceptance-specification section. Another required deliverable location is a
  scope conflict to report, not permission to create a competing roadmap.
- **Read-only context:** all instruction layers, situation document, both local
  PDFs, live code/tests and VdStudy evidence listed above; book roadmap for gates.
- **Tasks:** inventory every relevant function/helper and export; distinguish
  implemented behavior from proposals; derive/check scientific assumptions on
  paper; disposition each Q; freeze C ambiguity rules, B/j/u preservation, MRT
  vocabulary, Rbar/R(t), phase/extrema semantics, allowed temporal inputs,
  Frel/Fabs identifiability, adapter migration, errors and public exports; specify
  independent test oracles and later numerical validation of infusion examples.
- **Public/internal contracts:** classify each proposed function as public,
  internal helper, diagnostic or deferred. Freeze exact names/signatures here,
  including return shapes/metadata and deprecation policy; no suggested name in
  the situation document is adopted implicitly. Scope input forms explicitly
  (impulse, rectangular infusion, first-order depot, or other approved fixed-
  direction profiles); do not generalize scalar convolution to arbitrary
  independently varying multichannel inputs without proof.
- **Required deliverable:** a traceability matrix containing at least definition;
  scientific assumptions; units/dimensions; matrix or sampled formulation;
  current function/helper; proposed function/helper; tests; `.experimentspec`
  adapter; VdStudy/example evidence; paper relevance; public/internal/deferred
  status. Add source page/equation, Q disposition, compatibility and approval
  columns. Include exact planned validation selections and output protections.
- **Validation:** V-static plus source/path/signature/marker inspection only;
  sandbox and sandbox-integration execution are not appropriate in M0. No
  notebooks, simulation, numeric test execution, R preflight or external runtime.
- **Acceptance:** complete traceability and decision record; all required
  unresolved items resolved or explicitly proposed for author-approved deferral;
  test categories/oracles/tolerance principles defined; no artifacts changed
  except this roadmap. **Author approval of M0 is mandatory before M0C starts.**
- **Risks/mitigations:** missing references, conflicting terminology or insufficient
  identifiability block affected scope; preserve source statements and record the
  reasoned disposition. Q-07 runtime checks remain specified future evidence.
- **Exclusions:** code/tests/notebook edits or execution, scientific source edits,
  generated outputs, book and LLM work. This consolidation is not M0 execution.
- **Dependencies:** explicit later M0 authorization and live baseline audit;
  author acceptance of decisions, then separate M0C execution authorization.

### M0C — Backward-compatible explicit C

- **Objective:** add the scalar observable boundary approved by M0.
- **Rationale:** later general metrics need consistent observables while accepted
  central calls and existing input-direction behavior must survive unchanged.
- **Scope:** approved relevant general LTI APIs and required internal helpers.
- **Editable files:** `core/metrics/ltimetrics.py`; export facades only if M0
  explicitly requires them; focused terminal/observable tests (existing
  `tests/test_ltimetrics_terminal_mode.py` and M0-selected additional cases), and
  this roadmap's closeout. No new production metric module.
- **Read-only context:** moments and adapter contracts/tests, both PDFs, VdStudy
  source cells and accepted data/results, M0 decisions.
- **Implementation tasks:** implement approved C selection/validation and central
  compatibility path; exercise non-central/compound observables and non-central
  inputs independently; document errors and unchanged defaults.
- **Public/internal contracts:** use exactly the approved signatures and scalar
  output units; preserve V1/Vc/central_idx calls, B/j/u/_u_direction normalization,
  tuple/metadata behavior, intrinsic versus forced/depot boundaries.
- **Validation:** V-terminal; sandbox tests for equivalent explicit central C,
  admissible non-central/compound C, incompatible C and ambiguous selections,
  non-central input and VdStudy-derived direction/central-observable regressions;
  V-adapter for legacy behavior. No sandbox-integration requirement unless M0
  adds a real integration-marked case. Static VdStudy evidence; no R/OM/FMU gate.
- **Acceptance:** legacy versus equivalent-C agreement within predeclared
  tolerances; independent expected values for new C cases; invalid/ambiguous
  combinations behave as specified; unchanged study sources and input direction.
- **Risks/mitigations:** accidental double scaling or C/central precedence changes
  block acceptance; isolate observable mapping and test unit/shape failures.
- **Exclusions:** new MRT/R/F algorithms, input-direction redesign, study edits.
- **Dependencies:** approved M0 and explicit phase authorization; accepted M0C
  is the implementation prerequisite for M1.

### M1 — MRT

- **Objective:** deliver approved structural and sampled MRT contracts as a
  reproducible software foundation for the future MRT paper.
- **Rationale:** current intermediates/adapter ratios do not distinguish all four
  residence-time concepts in a coherent public boundary.
- **Scope:** M0-approved MRT_system, MRT_y, MRT_y,system and MRT_u capabilities;
  matrix/profile formulations and declarative delegation.
- **Editable files:** `core/metrics/ltimetrics.py`, `core/metrics/moments.py`,
  `core/scenarios/experiment_specs/metrics.py`, approved exports in
  `core/metrics/__init__.py` / `core/api.py`, relevant existing profile/adapter
  test files plus M0-selected MRT test cases, and this roadmap.
- **Read-only context:** PDF MRT/balance material, M0/M0C decisions, VdStudy and
  model/spec/runtime sources; old MRT return labels are compatibility evidence.
- **Implementation tasks:** add approved structural/sample helpers; preserve
  dose/input/observable distinction; support only approved temporal corrections;
  extract/delegate adapter science with explicit legacy method/horizon behavior;
  retain errors or introduce approved separately named extensions for previously
  unsupported paths; document the four concepts with reproducible test examples.
- **Public/internal contracts:** names/signatures from M0; no silent reinterpretation
  of `MRTsys`, `mrt_matrix` or `mrt_moments`; distinguish uncorrected, corrected,
  finite-window and tail-extrapolated results and required assumptions.
- **Validation:** sandbox MRT categories for independent amount/balance and
  observable solutions, bolus/approved infusion/depot corrections, non-central
  input/C, units, singular/unstable/zero-denominator cases; V-profile and V-adapter.
  Use sandbox-integration only for M0-selected marked end-to-end cases. Static
  VdStudy comparisons; optional R preflight/comparison only for matched NCA
  contracts, never required to establish matrix identities.
- **Acceptance:** all four terms documented and distinguished; approved Q-04
  disposition implemented; applicable Q-07 numerical checks completed before
  expected values are used; adapter delegates without estimator drift; numerical
  agreement meets M0's separate algebraic and sampling/tail tolerances.
- **Risks/mitigations:** observable ratio mislabeled as system residence or changed
  IV-origin behavior blocks acceptance; test explicit counterexamples and legacy
  tuples. Unsupported convolution assumptions are rejected/deferred.
- **Exclusions:** accumulation/F estimation, generic nonlinear residence inference,
  manuscript edits, mandatory R implementation or published-paper acceptance.
- **Dependencies:** accepted M0C, approved Q-04/input/adapter contracts and M1 start.

### M2 — Accumulation Rbar / R(t)

- **Objective:** deliver two distinct exposure accumulation objects as a software
  foundation for the future accumulation paper.
- **Rationale:** average exposure and fixed-phase ratios answer different questions;
  neither a terminal half-life nor MRT alone supplies a universal substitute.
- **Scope:** M0-approved exact structural and sampled-profile paths for Rbar and
  R(t); explicit related phase/peak/trough/extrema estimands and input support.
- **Editable files:** the two existing metric implementation modules, approved
  export facades and declarative adapter, existing profile/adapter tests plus
  M0-selected accumulation test cases, and this roadmap.
- **Read-only context:** PDF accumulation sections, M0 Q dispositions, accepted
  MRT/C contracts, saved VdStudy sources and execution/dataset semantics.
- **Implementation tasks:** implement approved exact solutions and profile
  integration/evaluation; handle tau between sample points by the approved
  interval integration rule; record dose/phase/time origins and jump sides;
  delegate declarative formulas; expose approximation diagnostics only if approved.
- **Public/internal contracts:** distinct Rbar and R(t) names/results; fixed-phase
  ratio is not ratio of separate maxima or cycle extrema. Define denominator-zero
  behavior, cycle alignment, tail sufficiency, grids and input extending beyond
  tau. Final signatures and approximation availability come from M0.
- **Validation:** sandbox categories for independently derived scalar and
  multicompartment limits, geometric-series consistency, phase-varying ratios,
  peak/trough differences, non-central inputs/C, off-grid tau, infusion/depot
  support, unit/scaling invariance and invalid domains; V-profile/V-adapter for
  touched paths. Marked cross-layer cases use sandbox-integration. Static study
  evidence; isolated saved-profile/notebook checks only if specified by M0.
  No R/OM/FMU prerequisite; any optional comparator must match the estimand.
- **Acceptance:** Q-01/02/05/06 and applicable Q-07 dispositions satisfied;
  exact versus sampled agreement follows declared grid/tail tolerances; limits
  and counterexamples establish approximation scope; no conjectural PDF formula
  or copied unvalidated infusion number serves as an oracle.
- **Risks/mitigations:** sign errors, false steady state, off-grid truncation and
  peak-time substitution block acceptance; independent definitions and convergence
  evidence test each separately. Undefined ratios must not become plausible values.
- **Exclusions:** regimen/loading-dose prescription, optimization, MLMA,
  universal MRT-based approximation and manuscript editing.
- **Dependencies:** accepted M1, approved accumulation scientific contracts and
  explicit M2 start; unresolved required Qs prevent implementation of that path.

### M3 — Bioavailability and approved auxiliaries

- **Objective:** provide conventional identifiable Frel/Fabs capabilities and only
  auxiliary metrics demonstrated by M0 to be necessary for V1.
- **Rationale:** existing known-F scaling and semi-NCA corrections are not a
  dedicated inference API; arbitrary matrix expressions cannot identify F.
- **Scope:** approved dose-normalized reference comparisons or independently
  identified Fabs contracts. Vd/Vc/instantaneous-clearance/terminal helpers enter
  only with M0's explicit necessity and public/internal classification.
- **Editable files:** the two existing metric modules, approved export facades,
  declarative adapter, `tests/test_moments_extended.py` and relevant profile/
  adapter files plus M0-selected Frel/Fabs/auxiliary tests, and this roadmap.
- **Read-only context:** PDF pp.41–45, MainRevisitingVd observable/clearance
  boundaries, existing known-F/CLz behavior, optional PKNCA boundary and VdStudy.
- **Implementation tasks:** implement approved reference pairing, unit/dose/
  observable checks and identifiable estimation; delegate adapter science;
  document unavailable-information errors and apparent-versus-absolute results;
  add only approved auxiliaries without changing accepted VCLz behavior.
- **Public/internal contracts:** M0 defines naming, estimand bounds, equal-clearance
  assumptions, independent identifying information and provenance. Do not clamp
  valid Frel above one or present cumulative tissue passage as conventional Fabs.
- **Validation:** sandbox F categories for matched references, dose/unit scaling,
  Frel above one, reference assumptions, nonidentifiability/circular information,
  zero exposure, invalid denominators and current known-F/CLz regressions;
  V-profile/V-adapter and M0-selected marked sandbox-integration cases. Static
  VdStudy evidence; R preflight only for an approved equivalent PKNCA comparison,
  with runtime status reported separately and no wrapper expansion assumed.
- **Acceptance:** Q-03 and applicable Q-04/07 disposition approved; dimensions
  and information sufficiency explicit; independent oracles and predeclared
  tolerances pass; any omitted auxiliary is recorded as deferred, not implied done.
- **Risks/mitigations:** confounding F with CL, concentration with amount, or
  repeated circulation with first-pass mass blocks acceptance; reject unsupported
  inference instead of adding mechanisms or fitting to study results.
- **Exclusions:** MLMA port/regional tracking, mechanistic tissue Fabs, dosage or
  regimen optimization, R/PKNCA campaign and merely interesting auxiliaries.
- **Dependencies:** accepted M2, author-approved identifiable scope and M3 start.

### M4 — Integration / regression / code-readiness closure

- **Objective:** assemble an accepted, reproducible Metrics V1 evidence package
  for the author's code-readiness decision.
- **Rationale:** individually passing functions do not prove consistent public
  exports, declarative delegation, units/provenance or scientific regressions.
- **Scope:** closure of the M0 traceability matrix, approved exports, adapter
  behavior, focused/cross-layer evidence, examples and explicit deferred items.
- **Editable files:** approved export facades, adapter and focused integration/
  regression tests; this roadmap for examples, API usage and closeout. The two
  existing metric modules may receive bounded integration corrections only within
  approved contracts. A newly required documentation/example location needs an
  explicit bounded scope decision; accepted VdStudy files remain read-only.
- **Read-only context:** prior phase closeouts, scientific sources, VdStudy inputs/
  outputs/article evidence and book Phase 9 gate; separate future-track roadmaps.
- **Implementation tasks:** audit exports and core ownership; verify no adapter
  formula fork; confirm units, method/horizon and provenance; execute the
  approved regression matrix and protected example workflow; record exact source
  revisions, commands/logs, optional-runtime status and remaining deferrals.
- **Public/internal contracts:** only previously approved APIs and migration policy;
  documentation examples agree with saved-file execution. No retroactive
  interpretation of ambiguous science to obtain PASS.
- **Validation:** V-terminal, V-profile, V-adapter and all M0-approved new focused
  categories, followed by selected sandbox-integration cases actually marked for
  that scope. VdStudy static/source-hash checks and approved isolated saved-file
  regressions through `tools/agent/run_notebook.py` with protected exports; no
  live-kernel or historical-output evidence. Optional R preflight/real comparisons
  only for approved cases; no required OM/FMU. V-static closes documentation.
- **Acceptance:** traceability rows closed or explicitly author-approved deferred;
  legacy and new APIs pass their justified tolerances; VdStudy directions,
  observables and accepted artifacts preserved; examples reproducible; no silent
  skips or duplicated science; author can assess code readiness from saved evidence.
- **Risks/mitigations:** source/output mutation or insufficient regression evidence
  blocks closeout; guard inputs and destinations. A contract ambiguity returns
  to an author-approved decision, not a late undocumented implementation change.
- **Exclusions:** declaring author code readiness on their behalf, completing
  Book Phase 9, LLM/DB work, manuscript or accepted scientific-input changes.
- **Dependencies:** accepted M0C–M3, approved M0 dispositions and explicit M4
  authorization. Exit is ready for author decision, not automatic book execution.

### Book gate, LLM handoff and post-V1 ownership

The ordered transition is:

```text
Metrics M0–M4
  -> author Metrics code-readiness confirmation
  -> Book Phase 9 (separate execution authorization)
  -> LLM planning/execution
  -> Book Phase 10 (after its LLM code-readiness gate)
  -> Book Phase 11
  -> Book Phase 12
```

Book Phase 9 remains **NOT STARTED / AUTHOR CODE-READINESS CONFIRMATION REQUIRED**.
M4 cannot mark it complete. P9-pre remains PASS / COMPLETE / AUTHOR APPROVED;
it was preliminary synchronization, not Metrics code readiness or Book Phase 9.
The book roadmap retains its own later review/release gates.

The LLM handoff is non-executable future context, inherited from the situation
document and existing ownership evidence, not a new technical audit:
`context/prompt selection -> explicit provider invocation -> response with provenance -> human review`.
The modern path uses `LLMClient/providers`; `ai_helper.py` is historical/
experimental and requires a later audit rather than assumed deletion. Workbench
currently assembles deterministic LLM-assist prompts/context with provider
execution disabled there. No L0–L7 audit, implementation or provider invocation
is authorized by this consolidation. LLM receives a separately authorized plan
after Metrics and Book Phase 9; do not activate it from this pointer.

| Track | Binding disposition | Retained authority |
|---|---|---|
| Database backend / Workbench DB integration | **DEFERRED POST-V1 by author decision** | Existing database design and Workbench Phase 18 backend gate; no backend implementation or fake persistence here |
| Dynamic optimization / regimen design | **POST-V1** | Existing optimization/design intentions; dosage prescription is not Metrics completion |
| Population estimation/optimization | **POST-V1** | Existing Workbench Phase 19+ / estimation design context |
| Advanced later Workbench development | **POST-V1** | Existing Workbench roadmap, preserving completed phases and separate residual ownership |

No separate roadmap is modified or deleted. Other inherited tracks retain their
owners and dependency gates; this ordering is not permission to reopen them.

### Consolidation validation — 2026-10-01

This is documentation evidence only, not an M0 closeout. `git diff --check`
completed with exit 0. The canonical documentation check,
`conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py`,
completed with exit 0: `PASS: notes lifecycle policy satisfied`. Neither command
produced a persistent log file; output was captured in the task transcript.
Static path/phase-field checks passed, the PM1/P9-pre historical block matched
HEAD exactly after newline normalization, and both PDF hashes remained unchanged.
Focused searches confirmed the module/input/C/MLMA/book/LLM/post-V1 boundaries.
Only this roadmap is a tracked-file modification; the two untracked PDFs are
the author's additions. No scientific suite, notebook, external preflight or
runtime workflow was executed. No commit, push, promotion or book edit occurred.

### Ready-to-use M0 execution prompt

The prompt below is a future handoff only. It requires the author's explicit
instruction to execute it; its presence is not that instruction.

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase

Use .github/prompts/action-execute-roadmap-phases.prompt.md to execute ONLY
M0 — Scientific/API contract audit from
doc/pyxcybsim_next_product_stage_roadmap.md, section
"M0 — Scientific/API contract audit".

Read AGENTS.md, .github/copilot-instructions.md,
.github/prompts/action-plan-roadmap.prompt.md,
.github/prompts/flow-metrics-lti.prompt.md (dominant),
.github/prompts/flow-pknca.prompt.md (secondary only where relevant),
doc/guia_operativa_agentes_pyxcybsim.md and
doc/guia_prompt_files_copilot_codex.md; follow the executor's phase gates.

Fetch/inspect current main; record branch, HEAD, origin/main and git status.
Understand and preserve all user work; do not reset, clean, stash, merge,
rebase or overwrite it. The sole editable file is the canonical roadmap.
Stop and report any rule requiring another planning document to change.

Read the canonical roadmap, doc/SituacionMetrics_actualizado.md, and the
Book Phase 9 dependency in doc/docsource_extension_external_layer.md.
Inspect doc/CybSimPKMetrics.pdf and doc/MainRevisitingVd.pdf; record exact
paths, hashes and tracking status. They were local untracked user additions
at consolidation, not files known to exist on remote main. Report missing
sources; do not substitute memory or a bundle for them.

Re-audit the roadmap's listed live core.metrics, core/api.py, declarative
adapter, test files and VdStudy source cells read-only. Resolve or propose
explicit author-approved deferral of Q-01 through Q-07. Reconstruct
definitions, assumptions and dimensions; do not execute numerical tests or
infusion examples. Specify the later independent numerical checks required
before any proposed infusion values become test expectations.

Freeze scalar C signatures/admissibility/ambiguity rules; preserve existing
B/j/u/_u_direction and normalization. Distinguish MRT_system, MRT_y,
MRT_y,system and MRT_u; preserve the amount-based Vss/CL/MRT identity without
substituting an arbitrary observable moment ratio. Freeze Rbar versus R(t),
fixed phase versus peaks/troughs/extrema, allowed temporal input forms,
identifiable Frel/Fabs scope, compatibility, public exports and the
.experimentspec delegation/migration strategy. No separate production
metric modules, MLMA port, regimen optimization or changed study science.

Record the M0 traceability matrix in this roadmap: definition, scientific
assumptions, units/dimensions, matrix or sampled formulation, current helper,
proposed helper, tests, .experimentspec adapter, VdStudy/example evidence,
paper relevance, and public/internal/deferred status. Include source
locators, Q dispositions, exact proposed signatures, acceptance oracles,
tolerance principles, marker-aware test selections, protected regression
outputs and blockers. Preserve existing MRT path/horizon/method semantics.

Validate only documentation scope, references and static contracts:
git diff --check
git status --short
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py

Do not edit or execute tests, notebooks, models/specifications, scientific
sources, runtime code, generated artifacts or the book. Do not run external
preflight or start M0C, M1, LLM or DB work. Do not commit, push or promote.
Report inspected/changed files, decisions, unresolved/deferred items,
validation commands/exits/logs and Git status. Stop for author approval
of M0. Automatic continuation is not authorized.
```

### Roadmap execution handoff

```text
recommended executor:
.github/prompts/action-execute-roadmap-phases.prompt.md

default:
ROADMAP_EXECUTION_MODE = stop_after_each_phase

first executable phase:
M0 — Scientific/API contract audit

automatic continuation:
NOT authorized by this consolidation
```

Current execution state: no Metrics phase started. Use the M0-only prompt after
explicit author authorization. At each later authorized phase closeout, record
evidence and a bounded next-phase prompt; stop under the default mode. The old
PM1 automatic mode grants no continuation rights. M0 approval, Metrics code
readiness and the independent book gates cannot be bypassed by an executor mode.
