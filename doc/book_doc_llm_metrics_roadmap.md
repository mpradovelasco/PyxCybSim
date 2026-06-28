# PyxCybSim roadmap: tutorial path synchronization, real-driver documentation, doc cleanup, LLM chapter, prompt-file expansion, and metrics-book alignment

**Status:** live roadmap for agent execution  
**Owner:** PyxCybSim documentation, tutorial artifacts, LLM tooling, metrics, and book integration  
**Initial roadmap date:** 2026-06-28  
**Recommended execution mode:** `ROADMAP_EXECUTION_MODE = stop_after_each_phase`

This roadmap is intended as a living control document for the agent. The agent must update it after each phase with:

- files inspected and changed;
- exact validation commands;
- exit codes;
- log paths, if generated;
- whether evidence was static, sandbox, fake-first, real-runtime, notebook execution, or book compilation;
- the next ready-to-use implementation prompt.

The roadmap intentionally separates source declarations, generated artifacts, user-owned tutorial files, documentation, and book compilation. Do not collapse these layers.

---

## 1. Current context, assumptions, and target capability

### Current context and assumptions

- This is a documentation, prompt-maintenance, tutorial-path, metrics-book, and validation roadmap. It is not a runtime implementation request.
- The source-of-truth planning artifact is this roadmap: `doc/book_doc_llm_metrics_roadmap.md`.
- The roadmap must remain aligned with `.github/prompts/action-plan-roadmap.prompt.md` and must be executed through `.github/prompts/action-execute-roadmap-phases.prompt.md` unless a later user request explicitly changes the workflow.
- The user's tutorial path moves are authoritative, but every implementation phase must verify paths from disk before editing.
- Phase 0 is the first executable phase. It is a read-only audit except for updating this roadmap with findings and the next implementation prompt.
- Later phases may edit documentation, prompt files, tests, tooling, notebooks, generated tutorial artifacts, and book sources only within the explicit phase scope.
- Exact chapter numbers, prompt inventories, test filenames, and tutorial file names must be discovered from the current repository state, not inferred from this document.

### Target capability

Bring the repository and the book into a consistent post-roadmap state after recent external `.experimentspec` and tutorial reorganizations.

The work has six functional objectives:

1. Clarify the **user-owned real-runtime driver** contract after generation:
   - what is generated automatically;
   - what may require manual user customization;
   - whether the tutorial driver has been manually customized after generation;
   - why real-driver generation is separated from scaffold generation;
   - how output names are chosen and how `--output` / `--driver-name` alter them.
2. Update repository and book references after relocating the two external-model tutorial examples to:
   - `experiments/tutorial/ryu2022/`;
   - `experiments/tutorial/bicmpk/`.
3. Update repository and book references after moving the experiment-declaration chapter tutorial examples to:
   - `experiments/tutorial/specchap/`.
4. Clean `doc/` so it contains active human-facing documentation only:
   - archive implemented historical design files `pyxcybsim_*.md` when their content is implemented and already reflected in the book;
   - consolidate still-relevant design information missing from the book into one organized document under `doc/design/`.
5. Add a final book chapter on **LLMs in PyxCybSim**, centered on:
   - LLM-assisted development of models, experiments, notebooks, and possibly platform extensions;
   - future AI models that interact with or integrate into current non-AI simulation models;
   - the current seed package `core/llm/`;
   - the prompt-file ecosystem and the two human/agent guides in `doc/`.
6. Update the metrics chapter to reflect current `core/metrics/moments.py` behavior:
   - adaptive tail selection for AUC/AUMC;
   - profile-origin handling for IV bolus profiles, including exclusion of `t=0` when needed to avoid trapezoidal degradation;
   - semi-NCA `VCLz` method and related tests/contract.

The final state must be validated by focused tests, tutorial checks, notebook checks where applicable, and full book compilation.

### Non-goals

- Do not change scientific model semantics, `.modelspec` semantics, `.experimentspec` grammar, solver behavior, dose/event semantics, dataset schemas, or metric definitions unless a later phase explicitly identifies and accepts a real implementation defect.
- Do not edit generated scaffolds or generated notebooks when the declarative source or generator is the true source of change.
- Do not merge external-runtime policy into declarative specifications or regenerable scaffolds.
- Do not turn documentation cleanup into deletion of historical design knowledge; archive or consolidate instead.
- Do not claim real OpenModelica/FMU, notebook, metrics, or book evidence unless the corresponding saved-file validation command completed successfully.
- Do not broaden this roadmap into unrelated package restructuring, dependency changes, or public API redesign.

### Affected layers and files

Primary affected layers:

- OpenModelica/FMU/external model layer: tutorial examples, generated scaffolds, user-owned real-runtime drivers, external tutorial validation.
- Declarative experiment specs: `.experimentspec` tutorial sources and generated runner/notebook documentation.
- Tests, notebooks, documentation, and tooling: tutorial path tests, prompt files, guides, book source, notebook portability checks, and agent validation wrappers.
- Metrics/R/PKNCA-adjacent documentation: book description of sampled profile moments, adaptive tails, IV bolus origin handling, and semi-NCA `VCLz`.
- LLM/tooling documentation: `core/llm/`, `.github/prompts/*.prompt.md`, and human/agent guides under `doc/`.

Source-of-truth artifacts:

- `.experimentspec` files for experiment declarations.
- Generator scripts under `scripts/` and shared runtime helpers under `core/models_mo/`.
- Metrics implementation and tests under `core/metrics/` and `tests/`.
- Book sources under `DocSources/`.
- Prompt files under `.github/prompts/`.
- Human/agent guides under `doc/`.

Generated or derived artifacts:

- Generated tutorial scaffolds and notebooks.
- Generated/user-owned real-runtime driver templates after initial creation.
- Compiled book outputs.
- Validation logs under `notes/agent-runs/YYYY-MM-DD/`.

### Architectural contract

- Preserve the separation between declarative source, generated scaffold, user-owned real-runtime driver, notebook/tutorial artifact, datasets/export, metrics, book source, and validation tooling.
- Preserve `.experimentspec` as the declarative experiment source. Generated scaffolds remain regenerable and policy-free.
- Preserve real-runtime drivers as user-owned artifacts that may contain local runtime policy, selected evidence variables, plotting, and tutorial exposition.
- Preserve shared real-runtime behavior in `core/models_mo/external_real_driver.py`; do not duplicate runtime logic into every tutorial.
- Preserve metrics definitions from `core/metrics/moments.py` and describe them from implementation and tests rather than inventing pharmacokinetic assumptions.
- Preserve the prompt-file layering: base instructions, dominant `flow-*` prompt, optional artifact prompt, and action prompt.
- Preserve validation authority: only saved-file commands through canonical wrappers or the documented LaTeX route count as final evidence.

---

## 2. Global source-of-truth rules

### 2.1 Generated versus user-owned external artifacts

Keep these roles separate:

```text
.external .experimentspec source
  -> generated scaffold .py                        regenerable; no runtime policy
  -> user-owned real-runtime driver template .py   generated once; safe to edit
  -> notebook .ipynb                               generated/edited tutorial artifact
```

Rules:

- The `.experimentspec` file is the declarative source of truth.
- The scaffold generated by `scripts/experimentspec_generate.py` is regenerable and must not accumulate runtime policy, local paths, plots, or notebook narration.
- The real-runtime driver generated by `scripts/experimentspec_generate_real_driver.py` is user-owned. It can be generated automatically, but it may be edited afterwards for local runtime policy, selected evidence, plots, notebook convenience, output directories, or tutorial-specific exposition.
- The reusable shared runtime logic belongs in `core/models_mo/external_real_driver.py`, not duplicated across every tutorial driver.
- If the agent overwrites a user-owned real driver from a template, it must explicitly record that decision and the exact command used.

### 2.2 Tutorial artifact paths

The agent must treat the user's current folder moves as authoritative and verify them from disk:

```text
experiments/tutorial/ryu2022/
experiments/tutorial/bicmpk/
experiments/tutorial/specchap/
```

Do not assume that old paths still exist. Use `rg`, `Get-ChildItem`, or Python path checks to identify stale references.

### 2.3 Documentation cleanup

The `doc/` folder should contain active human-facing documentation only. The agent must not delete design knowledge irreversibly. It must classify each `doc/pyxcybsim_*.md` file as one of:

1. **Implemented and reflected in the book**: archive it.
2. **Implemented but not fully reflected in the book**: either update the book or consolidate the remaining value into `doc/design/<single-design-summary>.md`.
3. **Still active design/reference material**: consolidate it under `doc/design/` with a clear title and structure.
4. **Obsolete or superseded**: archive with a short archive note, unless project policy says to remove.

Recommended archive path, unless repository conventions indicate otherwise:

```text
doc/archive/implemented_designs/YYYY-MM-DD/
```

Recommended retained design path, if needed:

```text
doc/design/pyxcybsim_active_design_notes.md
```

### 2.4 Book source rules

The agent must verify exact book paths from disk before editing. Expected paths are:

```text
DocSources/main.tex
DocSources/chapters/
```

Do not assume chapter numbering. Detect the metrics, external-model, `.experimentspec`, and final chapters by searching labels, titles, included file names, or `main.tex` inclusions.

For LaTeX edits:

- preserve labels, references, macros, listing conventions, and chapter style;
- do not introduce undocumented commands or paths;
- use source-mode LaTeX environments such as `equation`, `align`, and existing listing macros;
- do not use `\[ ... \]` display math in book source;
- update `main.tex` only when adding the new LLM chapter or when path inclusion has changed;
- compile the full book at the end of phases that edit book source.

### 2.5 Validation rules

Use canonical wrappers when available:

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox
conda run --no-capture-output -n om_env python tools/agent/check_notebook_portability.py <path>
conda run --no-capture-output -n om_env python tools/agent/run_notebook.py <notebook.ipynb> --clear-first --inplace
conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode fake-first
```

For optional Modelica/FMU evidence:

```powershell
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode real-runtime
```

Never claim real-runtime evidence from fake-first validation.

---

## 3. Phase overview

| Phase | Status | Main result | Primary layer |
|---:|---|---|---|
| 0 | Completed 2026-06-28 | Audit current paths and classify affected files | repository/documentation audit |
| 1 | Completed 2026-06-28 | Real-driver documentation clarification and tutorial-specific customization audit | external docs/tutorials/book |
| 2 | Completed 2026-06-28 | Update external tutorial paths after move to `ryu2022/` and `bicmpk/` | tutorials/tests/book |
| 3 | Completed 2026-06-28 | Update `specchap/` paths for experiment-declaration chapter examples | tutorials/tests/book |
| 4 | Completed 2026-06-28 | Clean and reorganize `doc/pyxcybsim_*.md` design documents | documentation hygiene |
| 5 | Completed 2026-06-28 | Add final LLM chapter and update prompt-file guides | book + `core/llm` + prompts |
| 6 | Completed 2026-06-28 | Add missing prompt files for current architecture, especially `.experimentspec` workflows | `.github/prompts` + guides |
| 7 | Completed 2026-06-28 | Metrics chapter aligned with `moments.py` sampled-profile behavior | metrics/book/tests |
| 8 | Completed 2026-06-28 | Integrated validation passed across environment, tests, notebooks, external tutorials, static checks, and book compilation | final validation |
| 9 | Completed 2026-06-28 | Durable handoff note written and roadmap closed | session transfer |

### 3.1 Phase execution contract

For each phase, the local phase section below defines objective, scope, editable files, read-only context, implementation tasks, validation commands, and acceptance criteria. The following cross-phase contract fills the remaining `/action-plan-roadmap` requirements and must be preserved when the roadmap is updated:

| Phase | Rationale | Public/internal contracts | Main risks and mitigations | Dependencies |
|---:|---|---|---|---|
| 0 | Avoid editing against stale paths or guessed chapter/test names. | Read-only audit; this roadmap is the only editable artifact. | Risk: incomplete inventory. Mitigation: use both filesystem listing and `rg` searches across code, docs, prompts, notebooks, and book sources. | None. |
| 1 | Prevent confusion between generated scaffolds and user-owned real-runtime drivers. | No runtime behavior change unless a documented mismatch is explicitly accepted; driver ownership language must match generator behavior. | Risk: misclassifying customized drivers. Mitigation: compare current drivers with generated output or generator source before documenting. | Phase 0 path and file inventory. |
| 2 | Restore references after external tutorial relocation. | Preserve `.experimentspec` sources, runtime semantics, and fake-first versus real-runtime evidence boundaries. | Risk: manually editing regenerable scaffolds. Mitigation: regenerate from source when regeneration is the correct mechanism and record commands. | Phase 0 inventory; Phase 1 ownership clarification if driver docs are touched. |
| 3 | Restore references after `specchap/` relocation. | Preserve experiment declarations, generated runner semantics, dataset exports, and notebook-generation contracts. | Risk: stale tests or path-only failures mistaken for code regressions. Mitigation: classify failures before changing code. | Phase 0 inventory. |
| 4 | Keep `doc/` useful without losing historical design knowledge. | Archive or consolidate; do not delete design knowledge irreversibly. | Risk: archiving active reference material. Mitigation: classify each file with code/test/book evidence. | Phase 0 doc inventory. |
| 5 | Add a coherent final LLM chapter without overstating current LLM maturity. | Book source changes must follow local LaTeX prompt; `core/llm/` claims must be evidence-backed. | Risk: speculative claims. Mitigation: distinguish current seed capabilities from future AI-model integration. | Phase 0 book and `core/llm` inventory; Phase 4 guide cleanup when relevant. |
| 6 | Fill prompt-file gaps for the current `.experimentspec` and notebook architecture. | Prompt files must scope workflows and avoid duplicating global instructions. | Risk: prompt proliferation or contradictory guidance. Mitigation: audit existing prompts first and add only missing concrete workflows. | Phase 0 prompt inventory; Phase 5 LLM chapter context. |
| 7 | Align metrics chapter with implemented sampled-profile behavior. | Preserve current `moments.py` definitions and test-backed assumptions. | Risk: adding unsupported PK claims. Mitigation: inspect implementation and tests before editing book text. | Phase 0 metrics chapter/test inventory. |
| 8 | Provide integrated evidence after all documentation, prompt, tutorial, and book changes. | Validation evidence must state static, sandbox, fake-first, real-runtime, notebook, or book-compilation class. | Risk: optional runtime unavailable. Mitigation: preflight external runtimes and report skips separately from fake-first evidence. | Phases 1-7 complete or explicitly blocked. |
| 9 | Leave a durable closure artifact for future sessions. | Handoff must include changed files, commands, exit codes, logs, risks, and deferred work. | Risk: hidden context. Mitigation: write a self-contained note under `notes/session-compress/`. | Phase 8 validation results. |

---

## 4. Phase 0 — Repository audit and path inventory

**Status:** completed 2026-06-28

**Goal:** inspect the current repository state after the user's folder moves and produce a precise path/reference inventory before editing.

### Scope

In scope:

- locate external tutorial files now under `experiments/tutorial/ryu2022/` and `experiments/tutorial/bicmpk/`;
- locate experiment-declaration tutorial examples now under `experiments/tutorial/specchap/`;
- locate stale references to old paths in Python, tests, docs, notebooks, prompt files, and LaTeX;
- locate `doc/pyxcybsim_*.md` files and classify them preliminarily;
- locate current metrics chapter and current `moments.py` tests;
- locate current `core/llm/` modules and existing prompt files;
- locate book source `main.tex` and chapter inclusion order.

Out of scope:

- editing files;
- moving files;
- compiling the book;
- regenerating scaffolds/notebooks.

### Suggested commands

PowerShell examples:

```powershell
Get-ChildItem -Recurse -LiteralPath experiments/tutorial | Select-Object FullName
Get-ChildItem -Recurse -LiteralPath DocSources | Select-Object FullName
Get-ChildItem -Recurse -LiteralPath doc -Filter 'pyxcybsim_*.md' | Select-Object FullName
Get-ChildItem -Recurse -LiteralPath .github/prompts | Select-Object FullName
```

Search stale references:

```powershell
rg "external_om_bicmpk|external_fmu_ryu2022|external_experimentspec|01_lti|02_lti|03_dynamic|04_dynamic|05_dynamic|06_safe|experiments/tutorial/" .
rg "pyxcybsim_.*\.md|moments|VCLz|AUC|AUMC|tail|bolus|LLM|prompt" DocSources doc .github core tests
```

Environment check:

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py
```

### Deliverable

Update this roadmap with an audit table containing:

- current external tutorial paths;
- current `specchap` tutorial paths;
- stale references found;
- candidate docs to archive/consolidate;
- metrics chapter path;
- LLM chapter insertion point;
- prompt files potentially missing for the current architecture.

### Phase 0 audit findings - 2026-06-28

Evidence class: static filesystem/search audit plus environment check.

| Area | Finding | Evidence / next action |
|---|---|---|
| External tutorial paths | The moved real-runtime examples exist under `experiments/tutorial/ryu2022/` and `experiments/tutorial/bicmpk/`. | `ryu2022/`: `external_fmu_ryu2022_single_run.experimentspec`, `external_fmu_ryu2022_single_run.py`, `external_fmu_ryu2022_real_demo.py`, `external_fmu_ryu2022_real_demo.ipynb`. `bicmpk/`: `external_om_bicmpk_single_run.experimentspec`, `external_om_bicmpk_single_run.py`, `external_om_bicmpk_real_demo.py`, `external_om_bicmpk_real_demo.ipynb`. |
| External fake-first paths | The fake-first tutorial now has a subfolder, but the source `.experimentspec` remains in the tutorial root. | `experiments/tutorial/external_experimentspec_single_run_example.experimentspec` remains at root; generated fake-first driver/notebook are under `experiments/tutorial/fake_first/`. |
| `specchap` paths | The six experiment-declaration chapter examples exist under `experiments/tutorial/specchap/`, each with `.experimentspec`, `.py`, and `.ipynb`. | `01_lti_fixed_dose_datasets`, `02_lti_population_iov_summary`, `03_dynamic_nonlinear_baseline`, `04_dynamic_population_residual_summary`, `05_dynamic_exports_pknca_nonmem`, `06_safe_population_expressions`. |
| Stale external tutorial references | Several active files still reference old root-level `external_fmu_ryu2022_*` and `external_om_bicmpk_*` paths. | Active candidates were resolved in Phases 1-2. The completed source roadmap is now archived at `doc/archive/implemented_designs/2026-06-28/pyxcybsim_external_driver_notebook_roadmap.md`. |
| Stale `specchap` references | Phase 3 resolved active tests/book/docs that still referenced the pre-relocation chapter-example folder layout. | Resolved active candidates included `tests/test_experimentspec_tutorial_examples.py`, `DocSources/chapters/11_experimentspec_dsl.tex`, and now-archived audits/source roadmap under `doc/archive/implemented_designs/2026-06-28/`. Archive references under `doc/archive/` can remain historical. |
| Notebook-internal stale candidates | Moved real-driver notebooks still include fallback candidates pointing to old root-level driver paths. | `experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.ipynb` and `experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.ipynb` include `Path("experiments/tutorial/<driver>.py")` candidates; update in Phase 2 with notebook-aware tooling if notebooks are edited. |
| Book source and chapter order | `DocSources/main.tex` includes chapters `00` through `12`; current final chapter is `DocSources/chapters/12_pyxcybsim_workbench.tex`. | Metrics chapter: `DocSources/chapters/08_pk_metrics.tex`. External chapter: `DocSources/chapters/10_modelica_integration.tex`. `.experimentspec` chapter: `DocSources/chapters/11_experimentspec_dsl.tex`. Likely LLM chapter insertion point is after current chapter 12 or as a new final chapter replacing/renumbering the final slot, to be decided in Phase 5. |
| LaTeX operational prompt | Local LaTeX prompt exists. | `.github/prompts/latex-operational-local.prompt.md` must be read before substantive book editing or compilation. |
| Metrics implementation/tests | Current metrics code and relevant tests exist. | Implementation: `core/metrics/moments.py`. Tests: `tests/test_moments_adaptive_tail.py`, `tests/test_moments_iv_bolus.py`, `tests/test_moments_extended.py`. These cover adaptive tail selection, IV bolus `t=0` handling, and semi-NCA `VCLz_moments`. |
| LLM package | `core/llm/` is present as a seed LLM package with providers and local smoke tests. | Key files: `core/llm/config.py`, `client.py`, `cache.py`, `rag.py`, `ai_helper.py`, `providers/*.py`, `core/llm/tests/test_local_provider_smoke.py`. |
| Prompt inventory | Existing prompts include roadmap execution/planning, create-experiment-spec, model-spec prompts, notebook prompts, and flow prompts. | No prompt resembling `create-experimentspec-baseline.prompt.md`, `experimentspec-baseline-from-model.prompt.md`, or `create-experiment-spec-baseline-from-module.prompt.md` was found; Phase 6 should confirm whether this is a real gap before adding anything. |
| `doc/pyxcybsim_*.md` cleanup candidates | Root `doc/` contains many historical design, audit, roadmap, and handoff files; archived experiment-spec notes already exist under `doc/archive/experimentspec_dev_notes/`. | Preliminary classes below. Phase 4 must verify against book/code before moving files. |

Preliminary `doc/pyxcybsim_*.md` classification:

| Preliminary classification | Files |
|---|---|
| implemented/book-reflected or closure-report archive candidates | `pyxcybsim_book_v1_0_phase5l0_nomenclature_latex_audit.md`, `pyxcybsim_book_v1_0_phase5l5_final_compile_report.md`, `pyxcybsim_experimentspec_v1_0_handoff_report.md`, `pyxcybsim_experimentspec_v1_0_phase5i_strict_version_doc_cleanup_audit.md`, `pyxcybsim_external_layer_final_handoff_report.md`, `pyxcybsim_sources_bundle_repo_wide_audit.md`. |
| implemented-not-book-reflected or consolidation candidates | `pyxcybsim_external_driver_notebook_roadmap.md`, `pyxcybsim_external_experimentspec_runner_semantics.md`, `pyxcybsim_external_layer_book_integration.md`, `pyxcybsim_external_layer_documentation_index.md`, `pyxcybsim_external_model_api_status.md`, `pyxcybsim_external_layer_future_technical_debt.md`. |
| active-design/reference candidates | `pyxcybsim_cybsim_openmodelica_access_roadmap.md`, `pyxcybsim_cybsim_openmodelica_model_knowledge_design.md`, `pyxcybsim_direct_om_bicmpk_dose_override_wrapper_comparison.md`, `pyxcybsim_direct_openmodelica_execution_options_inputs_batch_design.md`, `pyxcybsim_direct_openmodelica_input_trajectory_design.md`, `pyxcybsim_direct_openmodelica_metadata_result_extraction_design.md`, `pyxcybsim_direct_openmodelica_parallel_safety_design.md`, `pyxcybsim_direct_openmodelica_real_input_wrapper_design.md`, `pyxcybsim_direct_openmodelica_runtime_design.md`, `pyxcybsim_explicit_modelica_wrapper_authoring_guide.md`, `pyxcybsim_external_dataset_bridge_design.md`, `pyxcybsim_external_experimentspec_expansion_design.md`, `pyxcybsim_external_experimentspec_integration_design.md`, `pyxcybsim_external_layer_vnext_expression_inputs_plan.md`, `pyxcybsim_external_layer_vnext_roadmap.md`, `pyxcybsim_external_model_expression_inputs_design.md`, `pyxcybsim_external_model_scenario_adapter_design.md`, `pyxcybsim_external_model_standalone_workflow_roadmap.md`, `pyxcybsim_external_pknca_nonmem_export_design.md`, `pyxcybsim_external_population_ensemble_design.md`, `pyxcybsim_external_stochastic_population_design.md`, `pyxcybsim_external_timeseries_analysis_design.md`, `pyxcybsim_modelica_input_wrappers.md`. |
| obsolete/superseded candidates | None classified as safely obsolete from Phase 0 static evidence alone. |

Phase 0 validation:

| Command | Exit code | Result |
|---|---:|---|
| `Get-Content` / `rg --files` / `rg -n` static inventory commands listed in the Phase 0 prompt | `0` for successful inventory commands | Static evidence gathered for tutorial paths, stale references, docs, prompts, book source, metrics, and LLM package. |
| `conda run --no-capture-output -n om_env python tools/agent/env_check.py` | `1` | First sandboxed attempt failed with Windows `Acceso denegado` launching `C:\anaconda3\Scripts\conda.exe`; classified as sandbox/permission symptom. |
| `conda run --no-capture-output -n om_env python tools/agent/env_check.py` with managed escalation | `0` | Environment OK; `core` importable from repo root; required failures `0`; Python `C:\DESARROLLOYDATOS\Areas\Working\Python\om_env\python.exe`. |

### Acceptance criteria

- No code or documentation outside this roadmap was changed.
- The roadmap records the audit findings.
- Phase 1 is moved to `ready to implement` with an updated prompt if the audit reveals path differences.

---

## 5. Phase 1 — Clarify real-driver template generation and manual customization in docs/book

**Status:** completed 2026-06-28

**Goal:** make the documentation explicit about what the generated real driver does automatically, what may require manual customization, whether the tutorial driver was customized, and why scaffold and real-driver generation are separate phases.

### Scope

In scope:

- inspect `scripts/experimentspec_generate_real_driver.py`;
- inspect generated/user-owned real drivers for `ryu2022` and `bicmpk`;
- determine whether tutorial drivers exactly match generator output or include manual/tutorial-specific edits;
- update relevant documentation and book sections describing the external examples;
- clarify output naming rules for `experimentspec_generate_real_driver.py`.

Out of scope:

- changing generator behavior unless a documentation/code mismatch is detected and accepted as a small fix;
- changing external runtime helper behavior;
- changing `.experimentspec` grammar;
- regenerating tutorial artifacts unless necessary to verify exact output.

### Required content clarifications

Documentation must explain:

1. **What is automatic**:
   - driver source is generated by `scripts/experimentspec_generate_real_driver.py`;
   - generation parses enough to confirm an external `.experimentspec` and classify backend;
   - generation does not import scaffolds, lower, validate, execute OpenModelica/FMU, or export.
2. **What may be manual after generation**:
   - selected evidence variables and aliases;
   - tutorial-specific constants;
   - plots and notebook convenience helpers;
   - output directories and result prefixes;
   - `build_exports=True` plus explicit dose tables;
   - environment-specific path/running policy.
3. **Whether current tutorial drivers were manually adapted**:
   - compare exact generated output from dry-run or temp output with checked-in tutorial driver;
   - state clearly if the tutorial driver is pure generated template, generated then customized, or manually maintained but template-compatible.
4. **Why scaffold and real driver are separate**:
   - scaffold is regenerable from `.experimentspec` and must remain policy-free;
   - real driver is user-owned and may hold local runtime policy;
   - regeneration of scaffold must not erase user plots or local runtime choices;
   - runtime checks and skip/fail/pass policy belong outside declarative codegen.
5. **Output naming**:
   - default name is based on `<spec-stem>_real_demo.py` unless the implementation says otherwise;
   - `--output` overrides the full path;
   - `--output-dir` chooses directory;
   - `--driver-name` chooses filename;
   - `--overwrite` is required to replace an existing user-owned driver.

### Candidate editable files

Actual paths must be confirmed in Phase 0. Likely candidates:

```text
DocSources/chapters/10_modelica_integration.tex
DocSources/chapters/11_experimentspec_dsl.tex
doc/archive/implemented_designs/2026-06-28/pyxcybsim_external_driver_notebook_roadmap.md
```

If there is an external tutorial README under `experiments/tutorial/ryu2022/` or `experiments/tutorial/bicmpk/`, it may also be edited.

### Validation

Static/reference validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py
rg "experimentspec_generate_real_driver|real-runtime driver|Generated by|user-owned|--driver-name|--output" DocSources doc experiments/tutorial
```

If only documentation is changed, focused tests may be optional. If generator or tests are changed:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experimentspec_generate_real_driver_script.py tests/test_experimentspec_tooling_external.py
```

If book source is changed, compile the book according to the local LaTeX prompt.

### Acceptance criteria

- The external-model tutorial documentation explains automatic versus manual real-driver responsibilities.
- The current tutorial drivers are classified honestly.
- The rationale for separating scaffold and real-driver generation is emphasized.
- Output naming behavior is documented accurately.
- The roadmap records validation commands and Phase 2 prompt.

### Completion note - 2026-06-28

Evidence class: static documentation/runtime-contract inspection plus book compilation. No generator, external runtime helper, `.experimentspec`, generated scaffold, generated notebook, dataset/export, metrics, parser, validator, lowering, or tutorial runtime behavior was changed.

Files inspected:

- `.github/copilot-instructions.md`
- `.github/prompts/action-execute-roadmap-phases.prompt.md`
- `.github/prompts/flow-sim-modelica.prompt.md`
- `.github/prompts/flow-study.prompt.md`
- `.github/prompts/module-review-python.prompt.md`
- `.github/prompts/latex-operational-local.prompt.md`
- `doc/guia_operativa_agentes_pyxcybsim.md`
- `doc/guia_prompt_files_copilot_codex.md`
- `doc/book_doc_llm_metrics_roadmap.md`
- `scripts/experimentspec_generate_real_driver.py`
- `scripts/experimentspec_generate.py`
- `scripts/experimentspec_py_to_notebook.py`
- `core/models_mo/external_real_driver.py`
- `experiments/tutorial/ryu2022/external_fmu_ryu2022_single_run.experimentspec`
- `experiments/tutorial/ryu2022/external_fmu_ryu2022_single_run.py`
- `experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.py`
- `experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.ipynb`
- `experiments/tutorial/bicmpk/external_om_bicmpk_single_run.experimentspec`
- `experiments/tutorial/bicmpk/external_om_bicmpk_single_run.py`
- `experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.py`
- `experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.ipynb`
- `tests/test_experimentspec_generate_real_driver_script.py`
- `tests/test_external_fmu_ryu2022_real_demo.py`
- `tests/test_external_om_bicmpk_real_demo.py`
- `tests/test_external_real_driver.py`
- `DocSources/chapters/10_modelica_integration.tex`
- `DocSources/chapters/11_experimentspec_dsl.tex`
- `doc/archive/implemented_designs/2026-06-28/pyxcybsim_external_driver_notebook_roadmap.md`

Files changed:

- `DocSources/chapters/10_modelica_integration.tex`: updated the external declarative tutorial references touched by Phase 1 to `experiments/tutorial/ryu2022/` and `experiments/tutorial/bicmpk/`.
- `DocSources/chapters/11_experimentspec_dsl.tex`: documented the real-driver generator's automatic responsibilities, manual/user-owned responsibilities, output naming rules, current driver classification, and current tutorial paths.
- `doc/archive/implemented_designs/2026-06-28/pyxcybsim_external_driver_notebook_roadmap.md`: added a current path note, updated visible current workflow paths, and added the implemented generator/manual-customization contract to ADR-2 before Phase 4 archived it.
- `doc/book_doc_llm_metrics_roadmap.md`: recorded Phase 1 completion, moved Phase 2 to ready, and replaced the current implementation prompt.

Driver classification:

- `experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.py`: manually maintained but template-compatible. Comparison against the current generated source differed from the first docstring line; the checked-in driver preserves helper-based entry points and adds Ryu2022 tutorial constants/prose.
- `experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.py`: manually maintained but template-compatible. Comparison against the current generated source differed from the first docstring line; the checked-in driver preserves helper-based entry points and adds biCmpPK tutorial constants/prose.

Validation:

| Command | Exit code | Result |
|---|---:|---|
| `conda run --no-capture-output -n om_env python notes\agent-runs\2026-06-28\compare_phase1_real_drivers.py` with managed escalation | `0` | Temporary comparison script reported `DIFF` for both checked-in drivers from line 1, classifying them as manually maintained but template-compatible; the temporary script was deleted afterwards. |
| `conda run --no-capture-output -n om_env python tools\agent\env_check.py` with managed escalation | `0` | Environment OK; `REQUIRED_FAILURES=0`; `core` importable from repo root; Python `C:\DESARROLLOYDATOS\Areas\Working\Python\om_env\python.exe`. |
| `rg "experimentspec_generate_real_driver|real-runtime driver|user-owned|--driver-name|--output|ryu2022|bicmpk" DocSources doc experiments\tutorial\ryu2022 experiments\tutorial\bicmpk scripts tests` | `0` | Static contract/path evidence found. The output also confirms remaining stale root-level references in tests/notebook internals, which are Phase 2 scope. |
| `pdflatex --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex`; `biber main`; `pdflatex --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex`; `pdflatex --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex` from `DocSources/` with managed escalation | `0`, `0`, `0`, `0` | Book compilation succeeded. Output: `DocSources/main.pdf`, `330` pages, `2,583,180` bytes. Logs: `DocSources/main.log`, `DocSources/main.blg`. Log inspection: LaTeX warnings `0`, biblatex warnings `0`, overfull hbox `10`, underfull hbox `145`. |
| `git diff --check` | `0` | Diff hygiene OK for tracked files. |

Deferred to Phase 2:

- Update active tests, tutorial validation tooling, and notebook-internal fallback paths that still reference old root-level `external_fmu_ryu2022_*` and `external_om_bicmpk_*` paths.
- Re-run notebook portability after notebook-aware edits if Phase 2 changes notebooks.

---

## 6. Phase 2 — Update external tutorial paths after move to `ryu2022/` and `bicmpk/`

**Status:** completed 2026-06-28
**Goal:** update all repository and book references to the relocated external examples.

### Scope

In scope:

- update imports and path references in tests, tools, docs, notebooks, and LaTeX;
- update any tutorial validation inventory;
- update scaffold generation commands in documentation;
- check relative imports inside the moved tutorial driver/scaffold files;
- ensure scripts still work from new folder locations.

Out of scope:

- changing scientific declarations;
- changing runtime semantics;
- editing generated scaffold contents manually instead of regenerating them if needed.

### Expected target folders

```text
experiments/tutorial/ryu2022/
experiments/tutorial/bicmpk/
```

Candidate files under each folder may include:

```text
*.experimentspec
*_single_run.py
*_real_demo.py
*_real_demo.ipynb
README.md
```

### Candidate editable files

Actual list must come from Phase 0 audit. Likely:

```text
tools/agent/run_external_tutorials.py
tests/test_external_*real_demo*.py
tests/test_experimentspec_tutorial_examples.py
tests/test_experimentspec_tooling_external.py
scripts documentation examples, if paths are embedded
DocSources/chapters/10_modelica_integration.tex
DocSources/chapters/11_experimentspec_dsl.tex
```

### Implementation rules

- Use path abstractions where practical, but do not over-engineer.
- Keep per-example tests clear: Ryu2022 under `ryu2022/`; biCmpPK under `bicmpk/`.
- If relative imports break due to subfolders, fix the driver/scaffold execution context carefully.
- If generated scaffolds need path updates due to colocation with moved `.experimentspec`, regenerate them from source and record the command.

### Validation

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py

conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experimentspec_tutorial_examples.py tests/test_experimentspec_tooling_external.py tests/test_external_tutorial_validation_tool.py

conda run --no-capture-output -n om_env python tools/agent/check_notebook_portability.py experiments/tutorial/ryu2022 experiments/tutorial/bicmpk
```

Optional fake-first/real-runtime tutorial validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode fake-first
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode real-runtime
```

If book files are edited, compile the book.

### Acceptance criteria

- No stale references remain to old external tutorial paths, except historical archive notes.
- Tests and tutorial validation refer to `experiments/tutorial/ryu2022/` and `experiments/tutorial/bicmpk/`.
- Book examples and commands use the new paths.
- The roadmap records validation and Phase 3 prompt.

### Completion note - 2026-06-28

Evidence class: static path audit, sandbox tests, notebook portability, and real-runtime tutorial validation. No `.experimentspec` source, generated scaffold, user-owned real driver, scientific variable/alias, time grid, dataset/export, metric definition, runtime helper behavior, or generator behavior was changed.

Files inspected:

- `.github/copilot-instructions.md`
- `.github/prompts/action-execute-roadmap-phases.prompt.md`
- `.github/prompts/flow-sim-modelica.prompt.md`
- `.github/prompts/flow-study.prompt.md`
- `.github/prompts/module-review-python.prompt.md`
- `.github/prompts/latex-operational-local.prompt.md`
- `doc/guia_operativa_agentes_pyxcybsim.md`
- `doc/guia_prompt_files_copilot_codex.md`
- `doc/book_doc_llm_metrics_roadmap.md`
- `tools/agent/run_external_tutorials.py`
- `scripts/experimentspec_generate_real_driver.py`
- `scripts/experimentspec_generate.py`
- `scripts/experimentspec_py_to_notebook.py`
- `core/models_mo/external_real_driver.py`
- `experiments/tutorial/ryu2022/external_fmu_ryu2022_single_run.experimentspec`
- `experiments/tutorial/ryu2022/external_fmu_ryu2022_single_run.py`
- `experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.py`
- `experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.ipynb`
- `experiments/tutorial/bicmpk/external_om_bicmpk_single_run.experimentspec`
- `experiments/tutorial/bicmpk/external_om_bicmpk_single_run.py`
- `experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.py`
- `experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.ipynb`
- `tests/test_experimentspec_tutorial_examples.py`
- `tests/test_experimentspec_generate_real_driver_script.py`
- `tests/test_experimentspec_tooling_external.py`
- `tests/test_experimentspec_py_to_notebook_script.py`
- `tests/test_external_tutorial_validation_tool.py`
- `tests/test_external_fmu_ryu2022_real_demo.py`
- `tests/test_external_om_bicmpk_real_demo.py`
- `tests/test_external_real_driver.py`
- `DocSources/chapters/10_modelica_integration.tex`
- `DocSources/chapters/11_experimentspec_dsl.tex`
- `doc/archive/implemented_designs/2026-06-28/pyxcybsim_external_driver_notebook_roadmap.md`

Files changed:

- `tools/agent/run_external_tutorials.py`: updated real-runtime tutorial command and artifact inventory to `experiments/tutorial/ryu2022/` and `experiments/tutorial/bicmpk/`.
- `tests/test_external_fmu_ryu2022_real_demo.py`: updated spec/scaffold paths and module names to `experiments.tutorial.ryu2022`.
- `tests/test_external_om_bicmpk_real_demo.py`: updated spec/scaffold paths and module names to `experiments.tutorial.bicmpk`.
- `tests/test_experimentspec_generate_real_driver_script.py`: updated real external `.experimentspec` paths to the new subfolders.
- `tests/test_experimentspec_tooling_external.py`: updated the biCmpPK real-driver path.
- `tests/test_experimentspec_py_to_notebook_script.py`: updated repo-relative runner candidate expectations for the moved biCmpPK driver.
- `tests/test_experimentspec_tutorial_examples.py`: updated external-real tutorial inventory and traceability checks to use per-example folders.
- `tests/test_external_tutorial_validation_tool.py`: updated real-runtime plan and summary artifact expectations.
- `experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.ipynb`: updated notebook fallback runner candidate from the old root-level path to `experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.py` using notebook-aware tooling.
- `experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.ipynb`: updated notebook fallback runner candidate from the old root-level path to `experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.py` using notebook-aware tooling.
- `doc/archive/implemented_designs/2026-06-28/pyxcybsim_external_driver_notebook_roadmap.md`: normalized active roadmap references for the moved external tutorials to the new subfolder paths before Phase 4 archived it.
- `doc/book_doc_llm_metrics_roadmap.md`: recorded Phase 2 completion, moved Phase 3 to ready, and replaced the current implementation prompt.

Validation:

| Command | Exit code | Result |
|---|---:|---|
| `rg "experiments/tutorial/external_fmu_ryu2022|experiments/tutorial/external_om_bicmpk|experiments\.tutorial\.external_fmu_ryu2022|experiments\.tutorial\.external_om_bicmpk|Path\(\"experiments/tutorial/external_fmu_ryu2022|Path\(\"experiments/tutorial/external_om_bicmpk" tools tests scripts DocSources doc experiments\tutorial\ryu2022 experiments\tutorial\bicmpk` | `1` | No stale active references found; exit `1` is ripgrep's no-match status. |
| `conda run --no-capture-output -n om_env python tools/agent/env_check.py` with managed escalation | `0` | Environment OK; `REQUIRED_FAILURES=0`; `core` importable from repo root; Python `C:\DESARROLLOYDATOS\Areas\Working\Python\om_env\python.exe`. |
| `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experimentspec_tutorial_examples.py tests/test_experimentspec_tooling_external.py tests/test_experimentspec_generate_real_driver_script.py tests/test_experimentspec_py_to_notebook_script.py tests/test_external_tutorial_validation_tool.py tests/test_external_fmu_ryu2022_real_demo.py tests/test_external_om_bicmpk_real_demo.py` with managed escalation | `1` inside wrapper log | Failed at `tests/test_experimentspec_tutorial_examples.py::test_book_prefixed_tutorial_paths_resolve_to_existing_artifacts` because the chapter-example files had already been relocated to `experiments/tutorial/specchap/`; classified as known Phase 3 `specchap/` relocation work, not a Phase 2 external-real regression. Log: `notes/agent-runs/2026-06-28/pytest_sandbox_tests_test_experimentspec_tutorial_examples.py_tests_test_experimentspec_tooling_external.py_te_120618.log`. |
| `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experimentspec_tooling_external.py tests/test_experimentspec_generate_real_driver_script.py tests/test_experimentspec_py_to_notebook_script.py tests/test_external_tutorial_validation_tool.py tests/test_external_fmu_ryu2022_real_demo.py tests/test_external_om_bicmpk_real_demo.py` with managed escalation | `0` | Phase 2 focused external-real tests passed. Log: `notes/agent-runs/2026-06-28/pytest_sandbox_tests_test_experimentspec_tooling_external.py_tests_test_experimentspec_generate_real_driver_sc_120716.log`. |
| `conda run --no-capture-output -n om_env python tools/agent/check_notebook_portability.py experiments/tutorial/ryu2022 experiments/tutorial/bicmpk` with managed escalation | `0` | Scanned 2 notebooks; found 0 portability findings. |
| `conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode real-runtime --only external_fmu_ryu2022_real_demo --only external_om_bicmpk_real_demo` with managed escalation | `0` | Preflight Modelica/FMU passed and both affected real-runtime tutorials passed. Summary: `notes/agent-runs/2026-06-28/external_tutorials_real-runtime_summary_120946.json`; logs: `notes/agent-runs/2026-06-28/external_tutorials_preflight_modelica_fmu_120919.log`, `notes/agent-runs/2026-06-28/external_tutorial_external_fmu_ryu2022_real_demo_120920.log`, `notes/agent-runs/2026-06-28/external_tutorial_external_om_bicmpk_real_demo_120923.log`. |
| `git diff --check -- tools tests doc` | `0` | Diff hygiene OK for changed text/test/tool files. |

Notebook edit note:

- Notebook-aware tooling via `nbformat` updated the two moved notebooks. `nbformat` emitted `MissingIDFieldWarning` and normalized missing cell IDs while writing.

Deferred to Phase 3:

- The six chapter-example references still needed Phase 3 normalization because those artifacts now live under `experiments/tutorial/specchap/`.
- Book compilation was not rerun in Phase 2 because no `DocSources/` files were changed in this phase; Phase 1 already compiled the book after its book-source edits.

---

## 7. Phase 3 — Update `specchap/` paths for experiment-declaration chapter examples

**Status:** completed 2026-06-28
**Goal:** synchronize all references after moving the `.experimentspec` chapter tutorial examples to `experiments/tutorial/specchap/`.

### Scope

In scope:

- update references to the chapter examples in tests, docs, book, notebooks, and tooling;
- update generation commands and tutorial paths;
- check whether generated `.py` runners are still colocated with their `.experimentspec` sources;
- update tutorial test parametrization if it assumes old filenames or folder layout.

Out of scope:

- changing `.experimentspec` declarations unless path relocation reveals a genuine source-relative path issue;
- changing model/scenario semantics;
- changing generated files manually.

### Expected target folder

```text
experiments/tutorial/specchap/
```

Candidate examples may include formerly root-level tutorial examples such as:

```text
01_lti_fixed_dose_datasets.*
02_lti_population_iov_summary.*
03_dynamic_nonlinear_baseline.*
04_dynamic_population_residual_summary.*
05_dynamic_exports_pknca_nonmem.*
06_safe_population_expressions.*
```

The agent must verify actual files from disk.

### Candidate editable files

Likely candidates:

```text
tests/test_experimentspec_tutorial_examples.py
tests/test_experimentspec_generate_script.py
tests/test_experimentspec_py_to_notebook_script.py
DocSources/chapters/11_experimentspec_dsl.tex
DocSources/chapters/<any chapter referencing tutorial examples>
tools/agent/run_external_tutorials.py only if it references these examples
README/tutorial indexes if present
```

### Validation

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py

conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experimentspec_tutorial_examples.py tests/test_experimentspec_generate_script.py tests/test_experimentspec_py_to_notebook_script.py

conda run --no-capture-output -n om_env python tools/agent/check_notebook_portability.py experiments/tutorial/specchap
```

If book source is edited, compile the book.

### Acceptance criteria

- All current `.experimentspec` chapter examples resolve under `experiments/tutorial/specchap/`.
- Generated runners are reproducible or explicitly classified.
- Book and tests no longer point to stale root-level tutorial example paths.
- The roadmap records validation and Phase 4 prompt.

### Completion note - 2026-06-28

Evidence class: static path audit, sandbox tests, notebook portability scan, and book compilation. No `.experimentspec` declaration, generated `.py` runner, notebook JSON, parser, validator, lowering logic, model/scenario semantics, solver behavior, units, time grid, dataset/export, metric definition, or runtime helper behavior was changed.

Files inspected:

- `.github/copilot-instructions.md`
- `.github/prompts/action-execute-roadmap-phases.prompt.md`
- `.github/prompts/flow-sim-modelica.prompt.md`
- `.github/prompts/flow-study.prompt.md`
- `.github/prompts/module-review-python.prompt.md`
- `.github/prompts/latex-operational-local.prompt.md`
- `doc/guia_operativa_agentes_pyxcybsim.md`
- `doc/guia_prompt_files_copilot_codex.md`
- `doc/book_doc_llm_metrics_roadmap.md`
- `scripts/experimentspec_generate.py`
- `scripts/experimentspec_py_to_notebook.py`
- `tests/test_experimentspec_tutorial_examples.py`
- `tests/test_experimentspec_generate_script.py`
- `tests/test_experimentspec_py_to_notebook_script.py`
- `DocSources/chapters/11_experimentspec_dsl.tex`
- `doc/archive/implemented_designs/2026-06-28/pyxcybsim_book_v1_0_phase5l0_nomenclature_latex_audit.md`
- `doc/archive/implemented_designs/2026-06-28/pyxcybsim_experimentspec_v1_0_phase5i_strict_version_doc_cleanup_audit.md`
- `doc/archive/implemented_designs/2026-06-28/pyxcybsim_external_driver_notebook_roadmap.md`
- `experiments/tutorial/specchap/*.experimentspec`
- `experiments/tutorial/specchap/*.py`
- `experiments/tutorial/specchap/*.ipynb`

Files changed:

- `tests/test_experimentspec_tutorial_examples.py`: added `SPECCHAP_DIR`, moved the six internal tutorial examples to `experiments/tutorial/specchap/` in inventory, import, notebook-shape, and execution tests, and preserved the Phase 2 external-real subfolder handling.
- `DocSources/chapters/11_experimentspec_dsl.tex`: updated the worked example paths and golden-example tables/narrative to show `experiments/tutorial/specchap/` or `specchap/<stem>` for the six V1.0 chapter examples.
- `doc/archive/implemented_designs/2026-06-28/pyxcybsim_book_v1_0_phase5l0_nomenclature_latex_audit.md`: updated the active `.experimentspec` chapter-path audit to `experiments/tutorial/specchap/` before Phase 4 archived it.
- `doc/archive/implemented_designs/2026-06-28/pyxcybsim_experimentspec_v1_0_phase5i_strict_version_doc_cleanup_audit.md`: updated the six active V1.0 tutorial paths to `experiments/tutorial/specchap/` before Phase 4 archived it.
- `doc/archive/implemented_designs/2026-06-28/pyxcybsim_external_driver_notebook_roadmap.md`: updated the active tutorial artifact inventory for the fixed-dose chapter example to `experiments/tutorial/specchap/` before Phase 4 archived it.
- `doc/book_doc_llm_metrics_roadmap.md`: recorded Phase 3 completion, moved Phase 4 to ready, and replaced the current implementation prompt.

Scope adjustment:

- `doc/archive/implemented_designs/2026-06-28/pyxcybsim_external_driver_notebook_roadmap.md` was edited even though it was not in the initial Phase 3 editable list, because it was an active root `doc/pyxcybsim_*.md` roadmap and the Phase 3 static search found live chapter-example paths there. Phase 4 later archived it after consolidating current knowledge.
- The six `experiments/tutorial/specchap/*.ipynb` notebooks were inspected and scanned for portability, but not edited. Their runner candidates are colocated relative paths and remained valid after the move.

Validation:

| Command | Exit code | Result |
|---|---:|---|
| `conda run --no-capture-output -n om_env python tools/agent/env_check.py` with managed escalation | `0` | Environment OK; `REQUIRED_FAILURES=0`; `core` importable from repo root; Python `C:\DESARROLLOYDATOS\Areas\Working\Python\om_env\python.exe`. |
| `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experimentspec_tutorial_examples.py tests/test_experimentspec_generate_script.py tests/test_experimentspec_py_to_notebook_script.py` with managed escalation | `0` | Focused sandbox tests passed. Log: `notes/agent-runs/2026-06-28/pytest_sandbox_tests_test_experimentspec_tutorial_examples.py_tests_test_experimentspec_generate_script.py_tes_122137.log`. |
| `conda run --no-capture-output -n om_env python tools/agent/check_notebook_portability.py experiments/tutorial/specchap` with managed escalation | `0` | Scanned 6 notebooks; found 0 portability findings. |
| `rg "experiments/tutorial/(01_lti|02_lti|03_dynamic|04_dynamic|05_dynamic|06_safe)|Path\(\"experiments/tutorial/(01_lti|02_lti|03_dynamic|04_dynamic|05_dynamic|06_safe)" tools tests scripts DocSources doc experiments/tutorial/specchap --glob "!doc/archive/**" --glob "!doc/book_doc_llm_metrics_roadmap.md"` | `1` | No stale active non-archive references found; exit `1` is ripgrep's no-match status. The original prompt command was narrowed to avoid historical archive hits and roadmap self-matches. |
| `pdflatex --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex`; `biber main`; `pdflatex --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex`; `pdflatex --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex` from `DocSources/` with managed escalation | `0`, `0`, `0`, `0` | Book compilation succeeded. Output: `DocSources/main.pdf`, `330` pages, `2,583,238` bytes. Logs: `DocSources/main.log`, `DocSources/main.blg`. Log inspection: LaTeX warnings `0`, biblatex warnings `0`, overfull hbox `10`, underfull hbox `147`. |
| `git diff --check -- tests doc DocSources` | `0` | Diff hygiene OK for changed text/test/book files. |

Deferred to Phase 4:

- Classify and reorganize root `doc/pyxcybsim_*.md` files using the Phase 0 preliminary table plus the Phase 1-3 path cleanup evidence.
- Keep `doc/archive/` historical references historical unless Phase 4 intentionally archives or annotates them.

---

## 8. Phase 4 — Clean and reorganize `doc/pyxcybsim_*.md`

**Status:** completed 2026-06-28
**Goal:** reduce `doc/` to active human-facing documentation, archiving implemented design files and consolidating still-relevant design knowledge.

### Scope

In scope:

- inspect all `doc/pyxcybsim_*.md` files;
- compare their content against implemented code, tests, and book chapters;
- archive implemented/superseded design docs;
- consolidate still-relevant material missing from the book into one organized design note under `doc/design/`;
- update references in guides/book if docs move.

Out of scope:

- deleting historical content without archive unless repository policy explicitly requires deletion;
- changing code behavior;
- large book rewrites to absorb every historical design detail.

### Classification table to add to roadmap

For each `doc/pyxcybsim_*.md`:

| File | Classification | Evidence | Action |
|---|---|---|---|
| `doc/pyxcybsim_...md` | implemented/book-reflected / implemented-not-book-reflected / active-design / obsolete | code/tests/book paths | archive / consolidate / keep under design |

### Archive/consolidation policy

Recommended archive path:

```text
doc/archive/implemented_designs/YYYY-MM-DD/
```

Recommended retained design summary:

```text
doc/design/pyxcybsim_active_design_notes.md
```

The retained summary must be structured by topic, for example:

```text
# PyxCybSim active design notes not yet fully represented in the book

## External Modelica/FMU layer
## Experiment DSL evolution
## Notebook generation and tutorial workflow
## LLM/agent tooling
## Pending or deferred design items
```

### Validation

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py
rg "pyxcybsim_.*\.md|doc/design|doc/archive" .
```

If only docs are moved/edited, static validation may be sufficient. If tests/docs reference moved files, run focused tests:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_external_tutorial_validation_tool.py tests/test_experimentspec_tutorial_examples.py
```

If book docs are edited, compile the book.

### Acceptance criteria

- `doc/` root contains only active human-facing documents or clearly intentional subfolders.
- Implemented historical design docs are archived, not silently lost.
- Still-relevant design material missing from the book is consolidated into one `doc/design/*.md` file with coherent sections.
- Stale references to moved docs are updated or intentionally left as archive references.
- The roadmap records validation and Phase 5 prompt.

### Phase 4 completion note - 2026-06-28

Evidence class: static documentation audit, non-destructive repository-local
moves, and documentation diff hygiene.

Scope adjustment: the phase kept genuinely active external-design/reference
documents in root `doc/` because they are still current technical authorities.
It archived closed reports, audits, handoffs, and completed source roadmaps,
then created one compact retained design note under `doc/design/`.

Classification and actions:

| File | Classification | Evidence | Action |
|---|---|---|---|
| `doc/archive/implemented_designs/2026-06-28/pyxcybsim_book_v1_0_phase5l0_nomenclature_latex_audit.md` | implemented/book-reflected archive | Local LaTeX prompt and Phase 3 book compilation supersede the audit; book sources are current. | archived |
| `doc/archive/implemented_designs/2026-06-28/pyxcybsim_book_v1_0_phase5l5_final_compile_report.md` | closure-report archive | Final compile report for a completed book stabilization pass; retained for traceability. | archived |
| `doc/design/pyxcybsim_active_design_notes.md` | active-design/reference | Early OpenModelica access rationale still cited by current external design docs; book chapter 10 reflects implemented subset. | keep in root |
| `doc/design/pyxcybsim_active_design_notes.md` | active-design/reference | Anchored by `core/models_mo/om_model_knowledge.py`, tests, and external `.experimentspec` model-knowledge validation. | keep in root; updated archived path reference |
| `doc/design/pyxcybsim_active_design_notes.md` | active-design/reference | Real Direct OM scalar override/wrapper comparison remains useful tutorial evidence. | keep in root |
| `doc/design/pyxcybsim_active_design_notes.md` | active-design/reference | Direct OM options/case/batch design maps to current `core/models_mo/om_external_runner.py` and tests. | keep in root |
| `doc/design/pyxcybsim_active_design_notes.md` | active-design/reference | Current trajectory/table/wrapper contract source for Direct OM input work. | keep in root |
| `doc/design/pyxcybsim_active_design_notes.md` | active-design/reference | Metadata/result-file extraction behavior remains an implementation reference. | keep in root |
| `doc/design/pyxcybsim_active_design_notes.md` | active-design/reference | Process-isolated Direct OM policy remains current for optional real-runtime work. | keep in root |
| `doc/design/pyxcybsim_active_design_notes.md` | active-design/reference | Wrapper/table and generated-wrapper evidence remains current technical traceability. | keep in root |
| `doc/design/pyxcybsim_active_design_notes.md` | active-design/reference | Direct OM runtime boundary remains current for external-layer maintenance. | keep in root |
| `doc/archive/implemented_designs/2026-06-28/pyxcybsim_experimentspec_v1_0_handoff_report.md` | implemented/book-reflected archive | Internal `.experimentspec` V1.0 is now book-covered in chapter 11 and tests/tutorials. | archived |
| `doc/archive/implemented_designs/2026-06-28/pyxcybsim_experimentspec_v1_0_phase5i_strict_version_doc_cleanup_audit.md` | implemented/book-reflected archive | Strict-version cleanup is reflected in current chapter 11 and tutorial paths. | archived |
| `doc/design/pyxcybsim_active_design_notes.md` | active-design/reference | Expert-facing wrapper authoring source still referenced by book-extension material. | keep in root |
| `doc/design/pyxcybsim_active_design_notes.md` | active-design/reference | External dataset bridge remains current design for external outcome table conversion. | keep in root |
| `doc/archive/implemented_designs/2026-06-28/pyxcybsim_external_driver_notebook_roadmap.md` | closure-report archive | Phase 1-3 path and real-driver updates are complete; active knowledge summarized in `doc/design/pyxcybsim_active_design_notes.md`. | archived and consolidated |
| `doc/design/pyxcybsim_active_design_notes.md` | active-design/reference | External `.experimentspec` expansion policy remains current for V1.2 and future DSL work. | keep in root |
| `doc/design/pyxcybsim_active_design_notes.md` | active-design/reference | External V1.1 integration boundary remains current implementation context. | keep in root |
| `doc/design/pyxcybsim_active_design_notes.md` | active-design/reference | Runner injection and `dose_tables` semantics remain current and were summarized in the active design note. | keep in root and consolidate key points |
| `doc/archive/implemented_designs/2026-06-28/pyxcybsim_external_layer_book_integration.md` | implemented/book-reflected archive | User-facing content is now reflected in chapters 10 and 11; retained as source trace. | archived and consolidated |
| `doc/design/pyxcybsim_active_design_notes.md` | active-design/reference | Still the external-layer navigation authority; updated to point at archived files and active design note. | keep in root |
| `doc/archive/implemented_designs/2026-06-28/pyxcybsim_external_layer_final_handoff_report.md` | closure-report archive | Final handoff for a closed external-layer cycle; active references now point to archive. | archived |
| `doc/design/pyxcybsim_active_design_notes.md` | active-design/reference | Current external-layer debt register and future-work authority. | keep in root and summarize |
| `doc/design/pyxcybsim_active_design_notes.md` | active-design/reference | Closed but still useful expression-input planning authority for W/X phases. | keep in root |
| `doc/design/pyxcybsim_active_design_notes.md` | active-design/reference | Closed vNext roadmap still referenced for phase sequencing; archived handoff path updated. | keep in root |
| `doc/design/pyxcybsim_active_design_notes.md` | active-design/reference | Intended-public API/status reference for `core.models_mo`; archived path references updated. | keep in root |
| `doc/design/pyxcybsim_active_design_notes.md` | active-design/reference | Current V1.2 external expression-input contract. | keep in root |
| `doc/design/pyxcybsim_active_design_notes.md` | active-design/reference | Scenario-adapter boundary remains useful to prevent accidental internal-scenario coupling. | keep in root |
| `doc/design/pyxcybsim_active_design_notes.md` | active-design/reference | Historical traceability plus external workflow roadmap; archived path references updated. | keep in root |
| `doc/design/pyxcybsim_active_design_notes.md` | active-design/reference | Table-only PKNCA/NONMEM export design remains current external-layer reference. | keep in root |
| `doc/design/pyxcybsim_active_design_notes.md` | active-design/reference | Population/ensemble materialization design remains current traceability. | keep in root |
| `doc/design/pyxcybsim_active_design_notes.md` | active-design/reference | Fake-first stochastic population execution design remains current traceability. | keep in root |
| `doc/design/pyxcybsim_active_design_notes.md` | active-design/reference | External time-series analysis over bridged tables remains current reference. | keep in root |
| `doc/design/pyxcybsim_active_design_notes.md` | active-design/reference | Human-facing explanation of table inputs and wrappers remains useful. | keep in root |
| `doc/archive/implemented_designs/2026-06-28/pyxcybsim_sources_bundle_repo_wide_audit.md` | closure-report archive | Source-bundle audit was a completed tooling/report pass; retained as traceability. | archived |

Files inspected:

- `doc/book_doc_llm_metrics_roadmap.md`
- `.github/copilot-instructions.md`
- `.github/prompts/action-execute-roadmap-phases.prompt.md`
- `.github/prompts/flow-sim-modelica.prompt.md`
- `.github/prompts/flow-study.prompt.md`
- `.github/prompts/module-review-python.prompt.md`
- `.github/prompts/latex-operational-local.prompt.md`
- `doc/guia_operativa_agentes_pyxcybsim.md`
- `doc/guia_prompt_files_copilot_codex.md`
- all root `doc/pyxcybsim_*.md` files
- `DocSources/chapters/10_modelica_integration.tex`
- `DocSources/chapters/11_experimentspec_dsl.tex`
- `DocSources/chapters/12_pyxcybsim_workbench.tex`
- external-layer code/test/prompt anchors discovered with `rg`

Files changed:

- `doc/book_doc_llm_metrics_roadmap.md`
- `doc/design/pyxcybsim_active_design_notes.md`
- archived files under `doc/archive/implemented_designs/2026-06-28/`

Validation:

| Command | Exit code | Result |
|---|---:|---|
| `conda run --no-capture-output -n om_env python tools/agent/env_check.py` with managed escalation | `0` | Environment OK; `REQUIRED_FAILURES=0`; `core` importable from repo root; Python `C:\DESARROLLOYDATOS\Areas\Working\Python\om_env\python.exe`. |
| `Get-ChildItem -LiteralPath doc -Filter 'pyxcybsim_*.md' \| Sort-Object Name \| Select-Object Name, FullName` | `0` | At the Phase 4 stop point, root `doc/` contained 27 active `pyxcybsim_*.md` reference/design documents after archiving 8 closed reports/source roadmaps. Phase 4B later consolidated those 27 files. |
| `rg -n "doc/pyxcybsim_\|pyxcybsim_.*\\.md" .github DocSources doc tests tools --glob "!doc/archive/**"` | `0` | Active references were inspected. Remaining non-archive references point to active root docs, the new design note, or archived paths where appropriate. |
| `rg -n "pyxcybsim_active_design_notes\|implemented_designs/2026-06-28" doc .github DocSources tests tools` | `0` | New design summary and archive paths are discoverable from active documentation. |
| `rg -n "<moved pyxcybsim document paths>" doc .github DocSources tests tools --glob "!doc/archive/**"` | `1` | No active non-archive references remain to the old root paths for the 8 archived documents. |
| `git diff --check -- doc` | `0` | Documentation diff has no whitespace errors. |

Skipped validation:

- Focused pytest was skipped because Phase 4 changed only documentation paths
  and markdown files under `doc/`; no code, tests, notebooks, prompts, or
  executable docs were edited.
- Book compilation was skipped because no `DocSources/` files were edited in
  Phase 4.

### Phase 4B intermediate consolidation note - 2026-06-28

Evidence class: static documentation consolidation, repository-local file
moves, and documentation reference hygiene.

User-requested stop point before Phase 5: after Phase 4, the remaining active
root-level `doc/pyxcybsim_*.md` files were still numerous. Before adding the
LLM chapter, those active design/reference files were consolidated into a
single active design document and the standalone sources were archived.

The Phase 4 classification table above is retained as the audit input. Its
`keep in root` actions for active design/reference files are superseded by this
Phase 4B consolidation.

Result:

- `doc/design/pyxcybsim_active_design_notes.md` is now the single active design
  document for the former root-level `doc/pyxcybsim_*.md` files. It preserves
  the complete source content with demoted headings plus a consolidation map.
- The 27 former root-level active design/reference files were archived under
  `doc/archive/consolidated_design_sources/2026-06-28/`.
- Root `doc/` no longer contains `pyxcybsim_*.md` files.
- Active references to the former standalone root files were redirected to
  `doc/design/pyxcybsim_active_design_notes.md`; archive references remain
  historical where intentional.
- Phase 5 remains ready to implement and was not executed in this intermediate
  phase.

Files changed in Phase 4B:

- `doc/book_doc_llm_metrics_roadmap.md`
- `doc/design/pyxcybsim_active_design_notes.md`
- `doc/docsource_extension_external_layer.md`
- archived standalone files under
  `doc/archive/consolidated_design_sources/2026-06-28/`

Validation:

| Command | Exit code | Result |
|---|---:|---|
| `conda run --no-capture-output -n om_env python tools/agent/env_check.py` with managed escalation | `0` | Environment OK; `REQUIRED_FAILURES=0`; `core` importable from repo root; Python `C:\DESARROLLOYDATOS\Areas\Working\Python\om_env\python.exe`. |
| `Get-ChildItem -LiteralPath doc -Filter 'pyxcybsim_*.md' \| Sort-Object Name \| Select-Object Name, FullName` | `0` | No remaining root-level `doc/pyxcybsim_*.md` files. |
| `Get-ChildItem -LiteralPath doc/archive/consolidated_design_sources/2026-06-28 -Filter 'pyxcybsim_*.md' \| Measure-Object` | `0` | Confirms 27 archived consolidated source files. |
| `rg -n "doc/pyxcybsim_[a-zA-Z0-9_-]+\\.md" .github DocSources doc tests tools --glob "!doc/archive/**" --glob "!doc/design/pyxcybsim_active_design_notes.md"` | `1` | No active non-archive references to former standalone root docs. |
| `rg -n "doc/design/pyxcybsim_active_design_notes.md\|consolidated_design_sources/2026-06-28" doc .github DocSources tests tools` | `0` | Active design document and archive path are discoverable from active documentation. |
| `git diff --check -- doc` | `0` | Documentation diff has no whitespace errors. |

Skipped validation:

- Focused pytest was skipped because Phase 4B changed only markdown
  documentation and moved documentation files; no runtime code, tests,
  notebooks, `.modelspec`, `.experimentspec`, or executable docs were edited.
- Book compilation was skipped because no `DocSources/` files were edited in
  Phase 4B.

---

## 9. Phase 5 — Add final LLM chapter to the book

**Status:** completed 2026-06-28
**Goal:** add a final book chapter describing the role of LLMs in PyxCybSim.

### Chapter mission

The chapter must organize two LLM roles:

1. **LLM support for developing models, experiments, notebooks, and platform extensions.**
2. **Future AI models that interact with and integrate into current non-AI simulation models.**

The second role must be described as pending/future work. The first role is the substantive near-term content.

### Required technical anchors

The chapter must inspect and accurately reference:

```text
core/llm/
doc/guia_prompt_files_copilot_codex.md
doc/guia_operativa_agentes_pyxcybsim.md
.github/prompts/*.prompt.md
```

The chapter should describe `core/llm/` as a seed capability, not necessarily a mature public API unless the code/tests support that claim.

### Required workflow descriptions

The chapter must include at least these workflows:

#### Workflow A — LLM-assisted internal model creation

Describe how a user can create or revise an internal model using prompt files and validation:

- choose model type: linear `.modelspec`, nonlinear/hybrid `.modelspec`, or direct Python model only when appropriate;
- use prompt files such as `create-model-linear-spec`, `create-model-nonlinear-hybrid-spec`, `flow-model-*`, and validation wrappers;
- generate derived Python modules from `.modelspec` only through the canonical generator/wrapper;
- validate parser, validator, lowering, codegen, and import/build contract.

#### Workflow B — LLM-assisted experiment creation directly in a notebook

Describe two paths:

1. Create a notebook from scratch without `.experimentspec` when exploratory Python analysis is appropriate.
2. Start from a notebook generated from an `.experimentspec`, then grow it with additional scenarios, plots, visualizations, and analysis cells while preserving the source declaration as the reproducible baseline.

This section must clearly distinguish exploratory notebook growth from source declarative experiment generation.

#### Workflow C — LLM-assisted `.experimentspec` creation

Describe creation and validation of an `.experimentspec` source file and its generated runner/notebook, including the new or existing prompt-file support. This should lead into Phase 6 if a prompt file is missing.

### Candidate editable files

The agent must detect exact chapter numbering. Candidate paths:

```text
DocSources/chapters/12_llm_support.tex
DocSources/main.tex
DocSources/chapters/<previous final chapter>.tex
```

Also likely:

```text
doc/guia_prompt_files_copilot_codex.md
doc/guia_operativa_agentes_pyxcybsim.md
```

Only update guides in this phase if no new prompt files are added; otherwise defer guide updates to Phase 6.

### Validation

Static checks:

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py
rg "LLM|core/llm|guia_prompt_files_copilot_codex|guia_operativa_agentes_pyxcybsim|prompt" DocSources doc .github/prompts core/llm
```

Book compilation is required after adding a chapter:

```powershell
# Use the route documented in .github/prompts/latex-operational-local.prompt.md.
# If unavailable, verify DocSources/main.tex and use the project-local MiKTeX route.
```

### Acceptance criteria

- A final LLM chapter is included in `main.tex` or the book's chapter inclusion mechanism.
- The chapter is an organized skeleton with enough substantive text for role A and a clearly pending role B.
- The chapter references the two human/agent guides in `doc/`.
- The chapter describes the two requested workflows: internal model creation and experiment creation/growth in notebooks.
- No unsupported claims are made about `core/llm/` maturity.
- Book compilation is attempted and reported.
- The roadmap records validation and Phase 6 prompt.

### Phase 5 completion note - 2026-06-28

Evidence class: static documentation/code inspection, LaTeX book source update,
and full local book compilation.

Implementation summary:

- Added final book chapter
  `DocSources/chapters/13_llm_support.tex`.
- Included the new chapter after `DocSources/chapters/12_pyxcybsim_workbench.tex`
  in `DocSources/main.tex`.
- Described current LLM-assisted workflows for model specs, experiment specs,
  notebooks, documentation, prompt maintenance, and validation wrappers.
- Described `core/llm/` as a seed/helper package with provider clients, cache,
  RAG helpers, notebook helpers, and optional local-provider smoke tests; it is
  not presented as a mature public simulation API.
- Recorded the Phase 6 prompt gap: the repository has a general
  `create-experiment-spec.prompt.md`, but no narrow baseline prompt dedicated to
  creating a minimal valid `.experimentspec` from an existing model contract.

Files inspected:

- `.github/copilot-instructions.md`
- `.github/prompts/action-execute-roadmap-phases.prompt.md`
- `.github/prompts/flow-sim-modelica.prompt.md`
- `.github/prompts/flow-study.prompt.md`
- `.github/prompts/module-review-python.prompt.md`
- `.github/prompts/latex-operational-local.prompt.md`
- `.github/prompts/*.prompt.md` inventory and prompt-family search
- `doc/book_doc_llm_metrics_roadmap.md`
- `doc/guia_operativa_agentes_pyxcybsim.md`
- `doc/guia_prompt_files_copilot_codex.md`
- `doc/design/pyxcybsim_active_design_notes.md`
- `DocSources/main.tex`
- `DocSources/preamble.tex`
- `DocSources/macros.tex`
- `DocSources/chapters/02_software_architecture.tex`
- `DocSources/chapters/10_modelica_integration.tex`
- `DocSources/chapters/11_experimentspec_dsl.tex`
- `DocSources/chapters/12_pyxcybsim_workbench.tex`
- `core/llm/__init__.py`
- `core/llm/config.py`
- `core/llm/client.py`
- `core/llm/cache.py`
- `core/llm/rag.py`
- `core/llm/ai_helper.py`
- `core/llm/providers/*.py`
- `core/llm/tests/test_local_provider_smoke.py`

Files changed:

- `DocSources/main.tex`
- `DocSources/chapters/13_llm_support.tex`
- `doc/book_doc_llm_metrics_roadmap.md`

Contracts preserved:

- No runtime code, tests, notebooks, `.modelspec`, `.experimentspec`, model
  semantics, simulation semantics, dataset/export behavior, metrics definitions,
  or external-runtime policy were changed.
- The new chapter keeps `.modelspec` and `.experimentspec` as source
  declarations and treats generated Python modules, runners, and notebooks as
  derived/operational artifacts.
- Optional LLM provider behavior remains explicitly runtime-dependent and is
  not described as always available.

Validation:

| Command | Exit code | Result |
|---|---:|---|
| `conda run --no-capture-output -n om_env python tools/agent/env_check.py` with managed escalation | `0` | Environment OK; `REQUIRED_FAILURES=0`; `core` importable from repo root; Python `C:\DESARROLLOYDATOS\Areas\Working\Python\om_env\python.exe`. |
| `rg -n "LLM\|llm\|core/llm\|guia_prompt_files_copilot_codex\|guia_operativa_agentes_pyxcybsim\|prompt" DocSources doc .github/prompts core/llm` | `0` | Static references to LLM, prompt guides, prompt files, and `core/llm` were discoverable; output included the new chapter and existing guides/prompts. |
| `git diff --check -- doc` | `0` | Documentation diff has no whitespace errors. |
| `git diff --check -- DocSources` | `0` | Book-source diff has no whitespace errors. |
| `pdflatex --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex` from `DocSources/` with managed escalation | `0` | First book pass completed; generated `DocSources/main.pdf`; requested normal rerun after new labels/page breaks. Log: `DocSources/main.log`. |
| `biber main` from `DocSources/` with managed escalation | `0` | Bibliography pass completed. Log: `DocSources/main.blg`. |
| `pdflatex --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex` from `DocSources/` with managed escalation | `0` | Second book pass completed. Log: `DocSources/main.log`. |
| `pdflatex --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex` from `DocSources/` with managed escalation | `0` | Final book pass completed; `DocSources/main.pdf` generated with 334 pages. Log: `DocSources/main.log`. |
| `rg -n "undefined\|Undefined\|Rerun\|Please rerun\|Citation.*undefined\|Reference.*undefined\|Package biblatex Warning" DocSources/main.log DocSources/main.blg` | `0` | No unresolved reference/citation/rerun warnings found; the only match was the loaded `rerunfilecheck` package line. |

Skipped validation:

- Focused pytest was skipped because Phase 5 changed only book/docs and the
  phase prompt made pytest optional when only book/docs are edited.
- LLM runtime tests were not run because the change did not modify `core/llm/`
  and those tests require optional local-provider runtime environment variables.

---

## 10. Phase 6 — Add or update prompt files for current architecture

**Status:** completed 2026-06-28
**Goal:** audit the prompt-file ecosystem and add missing prompt files needed for the current `.experimentspec` and notebook architecture.

### Rationale

Many older `flow-*` prompts may have been designed when notebooks were the main tutorial artifact. The current architecture includes `.modelspec`, `.experimentspec`, generated runners, user-owned real drivers, and generated notebooks. Prompt files should reflect this.

The user specifically expects at least one prompt analogous to a notebook baseline prompt, but for creating a baseline `.experimentspec` file.

### Scope

In scope:

- audit `.github/prompts/*.prompt.md`;
- identify missing or obsolete prompts for `.experimentspec` creation and generated-notebook workflows;
- add one or more prompt files if justified;
- update `doc/guia_prompt_files_copilot_codex.md`;
- update `doc/guia_operativa_agentes_pyxcybsim.md`;
- reference these prompt files from the new LLM chapter if appropriate.

Out of scope:

- large rewrite of all prompt files;
- changing agent global instructions unless the audit proves a mismatch;
- implementing new runtime features.

### Expected prompt-file addition

The agent should consider adding a prompt such as one of the following names, choosing the one that best fits current naming conventions:

```text
.github/prompts/experimentspec-baseline-from-model.prompt.md
.github/prompts/create-experimentspec-baseline.prompt.md
.github/prompts/create-experiment-spec-baseline-from-module.prompt.md
```

Required intent:

- create a minimal valid `.experimentspec` from an existing internal model or generated `.modelspec` module;
- include time, units, initial states, regimen, study, execution, and at least one long dataset;
- avoid notebooks, plotting, metrics, or external runtime logic unless explicitly requested;
- validate parse/validate/model-bound/lower and optionally execute if requested;
- document follow-on path to generate a `.py` runner and, optionally, a notebook.

The agent may also add a prompt for growing a notebook from an `.experimentspec`-generated notebook if no existing prompt covers this cleanly.

### Candidate editable files

```text
.github/prompts/<new-prompt>.prompt.md
doc/guia_prompt_files_copilot_codex.md
doc/guia_operativa_agentes_pyxcybsim.md
DocSources/chapters/<LLM chapter>.tex
```

### Validation

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py
rg "experimentspec-baseline|create-experiment-spec|notebook.*experimentspec|prompt" .github/prompts doc DocSources
```

If there are tests validating prompt inventory or docs links, run them. Otherwise static validation plus book compilation after chapter updates is acceptable.

### Acceptance criteria

- Missing prompt files are added only when a real gap exists.
- The new prompt files do not duplicate global instructions; they scope a concrete artifact/workflow.
- The two doc guides mention the new prompts and when to use them.
- The LLM chapter references the updated prompt ecosystem accurately.
- The roadmap records validation and Phase 7 prompt.

### Phase 6 completion record

Prompt inventory and guide audit confirmed one concrete gap: the repository had a general `.github/prompts/create-experiment-spec.prompt.md` prompt, but no narrow prompt dedicated to creating a minimal valid `.experimentspec` baseline from an existing internal model module or a module generated from `.modelspec`.

Added:

- `.github/prompts/create-experiment-spec-baseline-from-module.prompt.md`

No generated-notebook growth prompt was added. Existing `notebook-edit.prompt.md` plus `action-extend.prompt.md` cover focused growth of an existing generated notebook when the `.experimentspec` remains the reproducible source declaration. The guides and LLM chapter now document that combination explicitly.

Files inspected:

- `.github/copilot-instructions.md`
- `.github/prompts/action-execute-roadmap-phases.prompt.md`
- `.github/prompts/flow-study.prompt.md`
- `.github/prompts/create-experiment-spec.prompt.md`
- `.github/prompts/notebook-edit.prompt.md`
- `.github/prompts/action-start.prompt.md`
- `.github/prompts/action-extend.prompt.md`
- `.github/prompts/notebook-baseline-evaluation-from-module.prompt.md`
- `.github/prompts/notebook-model-evaluation-from-module.prompt.md`
- `.github/prompts/latex-operational-local.prompt.md`
- prompt inventory under `.github/prompts/`
- `doc/guia_prompt_files_copilot_codex.md`
- `doc/guia_operativa_agentes_pyxcybsim.md`
- `DocSources/chapters/13_llm_support.tex`
- `DocSources/main.tex`
- `doc/book_doc_llm_metrics_roadmap.md`

Files changed:

- `.github/prompts/create-experiment-spec-baseline-from-module.prompt.md`
- `doc/guia_prompt_files_copilot_codex.md`
- `doc/guia_operativa_agentes_pyxcybsim.md`
- `DocSources/chapters/13_llm_support.tex`
- `doc/book_doc_llm_metrics_roadmap.md`

Validation:

| Command | Exit code | Result |
|---|---:|---|
| `conda run --no-capture-output -n om_env python tools/agent/env_check.py` with managed escalation | `0` | Environment OK; `REQUIRED_FAILURES=0`; `core` importable from repo root; Python `C:\DESARROLLOYDATOS\Areas\Working\Python\om_env\python.exe`. |
| `rg -n "experimentspec-baseline\|create-experiment-spec\|notebook.*experimentspec\|generated notebook\|prompt" .github/prompts doc DocSources` | `0` | Static references found across prompts, guides, roadmap, active docs, archive docs, and book sources; output included the new baseline prompt and updated guide references. |
| `rg -n "prompt inventory\|guia_prompt\|docs links\|markdown links\|create-experiment-spec\|experimentspec-baseline" tests tools` | `1` | No tests or tools validating prompt inventory or documentation links were found; static validation was used. |
| `git diff --check -- .github/prompts` | `0` | No whitespace errors in tracked prompt diffs. The new untracked prompt was also checked separately for trailing whitespace. |
| `Select-String -Path .github/prompts/create-experiment-spec-baseline-from-module.prompt.md -Pattern '[ \t]+$'` | `0` | No trailing whitespace matches in the new prompt file. |
| `git diff --check -- doc` | `0` | Documentation diff has no whitespace errors. |
| `git diff --check -- DocSources` | `0` | Git diff check completed; `DocSources/` is ignored in this checkout, so the edited chapter was also checked directly. |
| `Select-String -Path DocSources/chapters/13_llm_support.tex -Pattern '[ \t]+$'` | `0` | No trailing whitespace matches in the edited LLM chapter. |
| `pdflatex --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex` from `DocSources/` with managed escalation | `0` | First book pass completed after the final chapter wording adjustment. Log: `DocSources/main.log`. |
| `biber main` from `DocSources/` with managed escalation | `0` | Bibliography pass completed. Log: `DocSources/main.blg`. |
| `pdflatex --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex` from `DocSources/` with managed escalation | `0` | Second book pass completed. Log: `DocSources/main.log`. |
| `pdflatex --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex` from `DocSources/` with managed escalation | `0` | Final book pass completed; `DocSources/main.pdf` generated with 334 pages. Log: `DocSources/main.log`. |
| `rg -n "undefined\|Undefined\|Citation.*undefined\|Reference.*undefined\|There were undefined\|Rerun\|Please rerun\|Package biblatex Warning\|LaTeX Warning" main.log main.blg` from `DocSources/` | `0` | No unresolved reference/citation/rerun warnings found; the only match was the loaded `rerunfilecheck` package line in `main.log`. |

Skipped validation:

- No runtime tests were run because Phase 6 changed only prompts, documentation guides, the LLM chapter wording, and this roadmap.
- No prompt-inventory or documentation-link tests were run because none were found under `tests/` or `tools/`.

---

## 11. Phase 7 — Update metrics chapter for `moments.py` improvements

**Status:** completed 2026-06-28
**Goal:** align the metrics chapter with current `core/metrics/moments.py` behavior.

### Scope

In scope:

- inspect `core/metrics/moments.py`;
- inspect related tests, especially candidate files such as:
  - `tests/test_moments_adaptive_tail.py`;
  - `tests/test_moments_iv_bolus.py`;
  - `tests/test_moments_extended.py`;
  - any `VCLz` or moment-profile tests;
- locate the metrics chapter in `DocSources/chapters/`;
- update the book to describe:
  - sampled moment definitions;
  - finite interval integration rule;
  - adaptive tail selection for AUC/AUMC;
  - how profile origin is represented and how IV bolus origin affects trapezoidal approximation;
  - semi-NCA `VCLz` method, assumptions, and limitations;
  - differences between fully matrix-based LTI metrics and sampled-profile NCA/semi-NCA metrics.

Out of scope:

- changing `moments.py` unless documentation reveals a genuine code/doc mismatch and the user accepts the scope change;
- changing metrics definitions for LTI matrix functions in `ltimetrics.py` unless needed for consistency;
- adding new scientific claims unsupported by code/tests.

### Scientific/documentation requirements

The metrics chapter must distinguish:

1. **Matrix/theoretical metrics**: computed from model matrices and structural definitions.
2. **Sampled-profile NCA metrics**: computed from observed/simulated time-concentration profiles.
3. **Semi-NCA `VCLz`**: a hybrid sampled-profile method that estimates terminal behavior from sampled profiles but must be described with its assumptions and failure modes.

The chapter must explain why an IV bolus profile may require special handling at `t=0`: including the instantaneous bolus value in a sampled trapezoidal approximation can degrade numerical approximation depending on what the profile represents and how sampling is defined. The wording must follow the implementation and tests, not infer beyond them.

### Candidate editable files

The agent must locate exact metrics chapter. Likely candidates:

```text
DocSources/chapters/<metrics chapter>.tex
DocSources/main.tex only if chapter structure changes
```

Optional if tests reveal missing documentation examples:

```text
DocSources/chapters/<appendix or tutorial chapter>.tex
```

### Validation

Focused metrics tests:

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py

conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_moments_adaptive_tail.py tests/test_moments_iv_bolus.py tests/test_moments_extended.py
```

If any of those test files do not exist, the agent must search for actual moment/VCLz tests and run the appropriate files.

Book compilation is required after editing the metrics chapter.

### Acceptance criteria

- The metrics chapter describes current `moments.py` behavior accurately.
- The adaptive tail, IV bolus profile-origin handling, and semi-NCA `VCLz` are included.
- Claims match code/tests.
- Focused metrics tests pass or non-existing test paths are replaced by actual discovered tests.
- Book compilation is attempted and reported.
- The roadmap records validation and Phase 8 prompt.

### Completion note - 2026-06-28

Phase 7 aligned the metrics chapter with the current implementation and tests in
`core/metrics/moments.py`.

Files inspected:

- `AGENTS.md`;
- `.github/copilot-instructions.md`;
- `.github/prompts/action-execute-roadmap-phases.prompt.md`;
- `.github/prompts/flow-metrics-lti.prompt.md`;
- `.github/prompts/module-review-python.prompt.md`;
- `.github/prompts/latex-operational-local.prompt.md`;
- `doc/guia_operativa_agentes_pyxcybsim.md`;
- `doc/guia_prompt_files_copilot_codex.md`;
- `doc/book_doc_llm_metrics_roadmap.md`;
- `DocSources/main.tex`;
- `DocSources/chapters/08_pk_metrics.tex`;
- `core/metrics/moments.py`;
- `tests/test_moments_adaptive_tail.py`;
- `tests/test_moments_iv_bolus.py`;
- `tests/test_moments_extended.py`;
- `tests/test_ltimetrics_terminal_mode.py`.

Files changed:

- `DocSources/chapters/08_pk_metrics.tex`:
  - described sampled moment definitions and finite-window LULD integration;
  - documented fixed-fraction versus adaptive terminal-tail behavior;
  - documented explicit IV bolus origin handling with `iv_bolus=True`;
  - documented sampled-profile `CL_moments`, `Vss_moments`, and semi-NCA `VCLz_moments`;
  - distinguished matrix LTI metrics from sampled-profile NCA and semi-NCA metrics;
  - updated MRT status and the metric summary table.
- `doc/book_doc_llm_metrics_roadmap.md`:
  - recorded Phase 7 completion and validation;
  - moved Phase 8 to ready;
  - replaced the current implementation prompt with Phase 8.

Note: `DocSources/` is ignored by `.gitignore` (`/DocSources`), so the book-source
edit and compiled artifacts do not appear in `git status --short`, even though
they were edited in the workspace and compiled successfully.

Preserved contracts:

- No runtime, model, metrics, test, notebook, `.experimentspec`, `.modelspec`, or dataset behavior was changed.
- Matrix-based LTI metric definitions were left unchanged.
- Sampled-profile claims were based on `moments.py` and the focused tests.
- Semi-NCA `VCLz_moments` was documented as requiring externally supplied `CLz`; no internal AUC/dose clearance inference was claimed.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py
```

- Exit code: 0.
- Evidence class: environment.

```powershell
rg -n "adaptive|tail|AUC|AUMC|VCLz|bolus|origin|moment|trapezoid" core/metrics tests DocSources/chapters
```

- Exit code: 0.
- Evidence class: static.

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_moments_adaptive_tail.py tests/test_moments_iv_bolus.py tests/test_moments_extended.py
```

- Exit code: 0.
- Evidence class: sandbox tests.
- Log: `notes/agent-runs/2026-06-28/pytest_sandbox_tests_test_moments_adaptive_tail.py_tests_test_moments_iv_bolus.py_tests_test_moments_extended._134037.log`.

```powershell
git diff --check -- DocSources
Select-String -Path DocSources/chapters/08_pk_metrics.tex -Pattern '[ \t]+$'
```

- Exit code: 0 for both commands.
- Evidence class: static formatting.

Book compilation:

```powershell
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\biber.exe" main
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
```

- Working directory: `DocSources/`.
- Exit codes: 0, 0, 0, 0.
- Evidence class: book compilation.
- Output PDF: `DocSources/main.pdf`.
- Logs: `DocSources/main.log`, `DocSources/main.blg`.

Post-compilation log inspection:

```powershell
rg -n "undefined|Undefined|Citation.*undefined|Reference.*undefined|There were undefined|Rerun|Please rerun|Package biblatex Warning|LaTeX Warning" main.log main.blg
```

- Exit code: 0.
- Result: only the package-identification line for `rerunfilecheck`; no undefined references, undefined citations, real rerun warnings, hard errors, or `biblatex` warnings were found.

Skipped validation:

- Notebook portability, external fake-first tutorials, real-runtime tutorials, and the full sandbox suite are deferred to Phase 8, whose purpose is integrated cross-layer validation.

---

## 12. Phase 8 — Full book compilation and cross-layer validation

**Status:** completed 2026-06-28
**Goal:** validate all updated documentation, prompts, tutorial paths, and book compilation as an integrated change.

### Required validation matrix

Environment:

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py
```

Focused tutorial/path tests:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experimentspec_tutorial_examples.py tests/test_experimentspec_tooling_external.py tests/test_external_tutorial_validation_tool.py
```

Focused metrics tests:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_moments_adaptive_tail.py tests/test_moments_iv_bolus.py tests/test_moments_extended.py
```

If exact files differ, use the discovered metrics tests and record the substitution.

Notebook portability:

```powershell
conda run --no-capture-output -n om_env python tools/agent/check_notebook_portability.py experiments/tutorial
```

External fake-first tutorials:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode fake-first
```

Optional real-runtime tutorials:

```powershell
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode real-runtime
```

Full safe suite if time/scope allows:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox
```

Book compilation:

1. Read `.github/prompts/latex-operational-local.prompt.md` if present.
2. Verify `DocSources/main.tex`.
3. Use the documented local route.
4. Stop if MiKTeX requests package installation and user approval is required.

Expected direct MiKTeX route from prior roadmap, to be verified before use:

```powershell
Set-Location -LiteralPath "C:\DESARROLLOYDATOS\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\DocSources"
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\biber.exe" main
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
```

### Acceptance criteria

- All stale tutorial references are gone or intentionally archived.
- `doc/` cleanup is complete and documented.
- The LLM chapter is included in the book.
- Prompt-file additions are documented in both guides.
- Metrics chapter is aligned with `moments.py` and tests.
- Book compilation is attempted with exit code and log paths recorded.
- Fake-first and real-runtime evidence are clearly distinguished.
- The roadmap records Phase 9 prompt.

### Completion note - 2026-06-28

Phase 8 validated the integrated documentation, prompt, tutorial-path, metrics,
external-runtime, notebook-portability, and book-compilation state after Phases
1-7.

Files inspected:

- `AGENTS.md`;
- `.github/copilot-instructions.md`;
- `.github/prompts/action-execute-roadmap-phases.prompt.md`;
- `.github/prompts/flow-study.prompt.md`;
- `.github/prompts/flow-sim-modelica.prompt.md`;
- `.github/prompts/flow-metrics-lti.prompt.md`;
- `.github/prompts/latex-operational-local.prompt.md`;
- `doc/guia_operativa_agentes_pyxcybsim.md`;
- `doc/guia_prompt_files_copilot_codex.md`;
- `doc/book_doc_llm_metrics_roadmap.md`;
- `tools/agent/env_check.py`;
- `tools/agent/run_tests.py`;
- `tools/agent/check_notebook_portability.py`;
- `tools/agent/run_external_tutorials.py`;
- `tools/agent/preflight_runtime.py`;
- `tests/test_experimentspec_tutorial_examples.py`;
- `tests/test_experimentspec_tooling_external.py`;
- `tests/test_external_tutorial_validation_tool.py`;
- `tests/test_moments_adaptive_tail.py`;
- `tests/test_moments_iv_bolus.py`;
- `tests/test_moments_extended.py`;
- `DocSources/main.tex`;
- `DocSources/chapters/08_pk_metrics.tex`;
- `DocSources/chapters/10_modelica_integration.tex`;
- `DocSources/chapters/11_experimentspec_dsl.tex`;
- `DocSources/chapters/13_llm_support.tex`;
- `experiments/tutorial/`.

Files changed in Phase 8:

- `doc/book_doc_llm_metrics_roadmap.md`: recorded Phase 8 completion,
  validation evidence, and the Phase 9 implementation prompt.

No runtime code, tests, notebooks, `.experimentspec`, `.modelspec`, datasets,
generated scaffolds, user-owned drivers, prompt files, guides, or book source
were changed during Phase 8. `DocSources/` remains ignored by `.gitignore`; the
book compilation refreshed ignored build artifacts such as `main.pdf`,
`main.log`, `main.blg`, and auxiliary files.

Preserved contracts:

- declarative source, generated scaffold, user-owned real-runtime driver,
  notebook/tutorial artifact, dataset/export, metrics, book source, and
  validation-tooling boundaries were preserved;
- fake-first evidence and real-runtime evidence were kept separate;
- `core/metrics/moments.py` definitions, IV bolus profile-origin behavior,
  adaptive-tail behavior, and semi-NCA `VCLz_moments` contracts were not
  changed;
- no environment, Conda, Windows sandbox, MiKTeX, OpenModelica, or FMU issue was
  converted into a project-code change.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py
```

- Exit code: 0.
- Evidence class: environment.
- Result: required imports passed; `core` import origin was then verified from
  this repository root.

```powershell
conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"
```

- Exit code: 0.
- Evidence class: environment/import-origin.
- Result: `core` resolved to `core/__init__.py` inside this workspace.

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experimentspec_tutorial_examples.py tests/test_experimentspec_tooling_external.py tests/test_external_tutorial_validation_tool.py
```

- Exit code: 0.
- Evidence class: sandbox tests.
- Log: `notes/agent-runs/2026-06-28/pytest_sandbox_tests_test_experimentspec_tutorial_examples.py_tests_test_experimentspec_tooling_external.py_te_135430.log`.

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_moments_adaptive_tail.py tests/test_moments_iv_bolus.py tests/test_moments_extended.py
```

- Exit code: 0.
- Evidence class: sandbox tests.
- Log: `notes/agent-runs/2026-06-28/pytest_sandbox_tests_test_moments_adaptive_tail.py_tests_test_moments_iv_bolus.py_tests_test_moments_extended._135429.log`.

```powershell
conda run --no-capture-output -n om_env python tools/agent/check_notebook_portability.py experiments/tutorial
```

- Exit code: 0.
- Evidence class: notebook portability.
- Result: scanned 25 notebooks; found 0 portability findings.

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode fake-first
```

- Exit code: 0.
- Evidence class: fake-first external tutorials.
- Summary: `notes/agent-runs/2026-06-28/external_tutorials_fake-first_summary_135521.json`.
- Logs:
  - `notes/agent-runs/2026-06-28/external_tutorial_external_experimentspec_single_run_demo_135516.log`;
  - `notes/agent-runs/2026-06-28/external_tutorial_external_expression_input_trajectory_wrapper_demo_135518.log`.
- Result: `OVERALL_STATUS=passed`; `COUNTS=passed:2,skipped:0,failed:0,total:2`.

```powershell
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
```

- Exit code: 0.
- Evidence class: real-runtime preflight.
- Result: OMPython importable, OpenModelica `v1.28.0-dev-65-ga31662a52e`,
  FMPy `0.3.20`, `FAILURES=0`.

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode real-runtime
```

- Exit code: 0.
- Evidence class: real-runtime external tutorials.
- Preflight log: `notes/agent-runs/2026-06-28/external_tutorials_preflight_modelica_fmu_135616.log`.
- Summary: `notes/agent-runs/2026-06-28/external_tutorials_real-runtime_summary_135709.json`.
- Logs:
  - `notes/agent-runs/2026-06-28/external_tutorial_external_fmu_ryu2022_real_demo_135616.log`;
  - `notes/agent-runs/2026-06-28/external_tutorial_external_om_bicmpk_real_demo_135619.log`;
  - `notes/agent-runs/2026-06-28/external_tutorial_external_expression_input_trajectory_runtime_smoke_135632.log`;
  - `notes/agent-runs/2026-06-28/external_tutorial_direct_om_combitimetable_wrapper_demo_135645.log`;
  - `notes/agent-runs/2026-06-28/external_tutorial_external_fmu_roundtrip_demo_135705.log`.
- Result: `OVERALL_STATUS=passed`; `COUNTS=passed:5,skipped:0,failed:0,total:5`.

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox
```

- Exit code: 0.
- Evidence class: sandbox tests.
- Log: `notes/agent-runs/2026-06-28/pytest_sandbox_all_testpaths_135746.log`.

Static reference checks:

```powershell
rg -n "experiments/tutorial/external_fmu_ryu2022|experiments/tutorial/external_om_bicmpk|experiments\.tutorial\.external_fmu_ryu2022|experiments\.tutorial\.external_om_bicmpk|Path\(\"experiments/tutorial/external_fmu_ryu2022|Path\(\"experiments/tutorial/external_om_bicmpk" tools tests scripts DocSources doc experiments/tutorial/ryu2022 experiments/tutorial/bicmpk --glob "!doc/archive/**" --glob "!doc/book_doc_llm_metrics_roadmap.md"
```

- Exit code: 1.
- Evidence class: static.
- Result: no stale active references to old external tutorial root paths.

```powershell
rg -n "experiments/tutorial/(01_lti|02_lti|03_dynamic|04_dynamic|05_dynamic|06_safe)|Path\(\"experiments/tutorial/(01_lti|02_lti|03_dynamic|04_dynamic|05_dynamic|06_safe)" tools tests scripts DocSources doc experiments/tutorial/specchap --glob "!doc/archive/**" --glob "!doc/book_doc_llm_metrics_roadmap.md"
```

- Exit code: 1.
- Evidence class: static.
- Result: no stale active references to old root-level `specchap` tutorial paths.

```powershell
Get-ChildItem -LiteralPath doc -Filter 'pyxcybsim_*.md' | Sort-Object Name | Select-Object Name,FullName
```

- Exit code: 0.
- Evidence class: static.
- Result: no root-level `doc/pyxcybsim_*.md` files remain.

```powershell
rg -n "doc/pyxcybsim_[a-zA-Z0-9_-]+\.md" .github DocSources doc tests tools --glob "!doc/archive/**" --glob "!doc/design/pyxcybsim_active_design_notes.md" --glob "!doc/book_doc_llm_metrics_roadmap.md"
```

- Exit code: 1.
- Evidence class: static.
- Result: no active non-archive references to root-level `doc/pyxcybsim_*.md` files.

```powershell
rg -n "create-experiment-spec-baseline-from-module|notebook-edit|action-extend|flow-study|flow-sim-modelica|flow-metrics-lti" .github/prompts doc/guia_operativa_agentes_pyxcybsim.md doc/guia_prompt_files_copilot_codex.md DocSources/chapters/13_llm_support.tex
```

- Exit code: 0.
- Evidence class: static.
- Result: expected prompt references are present.

```powershell
rg -n "CL_moments|Vss_moments|VCLz_moments|tail_method|iv_bolus|semi-NCA|adaptive terminal|adaptive selector" DocSources/chapters/08_pk_metrics.tex core/metrics/moments.py tests/test_moments_adaptive_tail.py tests/test_moments_iv_bolus.py tests/test_moments_extended.py
```

- Exit code: 0.
- Evidence class: static.
- Result: metrics-book references align with implementation/test vocabulary.

```powershell
git diff --check -- doc .github
```

- Exit code: 0.
- Evidence class: static diff hygiene.

Book compilation:

```powershell
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\biber.exe" main
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
```

- Working directory: `DocSources/`.
- Exit codes: 0, 0, 0, 0.
- Evidence class: book compilation.
- Output PDF: `DocSources/main.pdf`, 337 pages.
- Logs: `DocSources/main.log`, `DocSources/main.blg`.

Post-compilation log inspection:

```powershell
rg -n "undefined|Undefined|Citation.*undefined|Reference.*undefined|There were undefined|Rerun|Please rerun|Package biblatex Warning|LaTeX Warning" main.log main.blg
```

- Exit code: 0.
- Evidence class: book-compilation log inspection.
- Result: only the package-identification line for `rerunfilecheck`; no
  undefined references, undefined citations, real rerun warnings, hard errors,
  or `biblatex` warnings were found.

Skipped validation:

- None required. Real-runtime validation was run because Modelica/FMU preflight
  passed.

Open state carried into Phase 9:

- `git status --short` still shows pre-existing changes from earlier phases:
  `doc/guia_operativa_agentes_pyxcybsim.md`,
  `doc/guia_prompt_files_copilot_codex.md`, and
  `.github/prompts/create-experiment-spec-baseline-from-module.prompt.md`.
- `DocSources/` source/build changes remain invisible to `git status --short`
  because `/DocSources` is ignored.

---

## 13. Phase 9 — Final handoff report and roadmap closure

**Status:** completed 2026-06-28
**Goal:** produce a final durable report after all implementation phases.

### Deliverable

Create or update a handoff note under:

```text
notes/session-compress/
```

Suggested name:

```text
notes/session-compress/pyxcybsim_docs_llm_metrics_handoff_YYYY-MM-DD.md
```

### Report contents

The handoff must include:

- changed files grouped by layer;
- tutorial path changes;
- generated versus user-owned artifacts;
- doc files archived and retained;
- new LLM chapter path and inclusion mechanism;
- prompt files added or updated;
- metrics chapter changes;
- validation commands, exit codes, and log paths;
- skipped optional validations and reasons;
- remaining risks or deferred work.

### Acceptance criteria

- The roadmap marks all completed phases accurately.
- Any blocked phase has a clear blocker and next action.
- The handoff is usable by a new agent session without hidden context.

### Completion note - 2026-06-28

Phase 9 produced the final durable handoff and closed this roadmap.

Files inspected:

- `AGENTS.md`;
- `.github/copilot-instructions.md`;
- `.github/prompts/action-execute-roadmap-phases.prompt.md`;
- `.github/prompts/flow-study.prompt.md`;
- `.github/prompts/flow-sim-modelica.prompt.md`;
- `.github/prompts/flow-metrics-lti.prompt.md`;
- `.github/prompts/latex-operational-local.prompt.md`;
- `.github/prompts/create-experiment-spec-baseline-from-module.prompt.md`;
- `doc/guia_operativa_agentes_pyxcybsim.md`;
- `doc/guia_prompt_files_copilot_codex.md`;
- `doc/design/pyxcybsim_active_design_notes.md`;
- `doc/archive/implemented_designs/2026-06-28/`;
- `doc/book_doc_llm_metrics_roadmap.md`;
- `DocSources/main.tex`;
- `DocSources/chapters/08_pk_metrics.tex`;
- `DocSources/chapters/13_llm_support.tex`;
- `notes/agent-runs/2026-06-28/`;
- `notes/session-compress/`.

Files changed in Phase 9:

- `notes/session-compress/pyxcybsim_docs_llm_metrics_handoff_2026-06-28.md`:
  new self-contained handoff note covering changed files by layer, tutorial path
  changes, generated versus user-owned artifact boundaries, archived and
  retained documentation, LLM chapter inclusion, prompt updates, metrics chapter
  changes, validation commands, exit codes, log paths, skipped checks, risks,
  and deferred work.
- `doc/book_doc_llm_metrics_roadmap.md`: marked Phase 9 completed, recorded this
  completion note, updated the recommended next phase to roadmap complete, and
  replaced the active implementation prompt with a closure note.

Preserved contracts:

- No runtime code, tests, notebooks, generated artifacts, user-owned drivers,
  `.experimentspec`, `.modelspec`, datasets, metrics definitions, prompt
  layering, book-source conventions, or scientific semantics were changed in
  Phase 9.
- Phase 9 did not rerun tests, notebooks, external tutorials, or book
  compilation because it was a documentation/session-transfer phase and no
  factual closure mismatch required executable validation.
- `DocSources/` remains ignored by `.gitignore`; future agents must inspect it
  directly when book-source state matters.

Validation:

```powershell
git status --short
```

- Exit code: 0.
- Evidence class: static repository state.

```powershell
git diff -- doc/book_doc_llm_metrics_roadmap.md doc/guia_operativa_agentes_pyxcybsim.md doc/guia_prompt_files_copilot_codex.md .github/prompts/create-experiment-spec-baseline-from-module.prompt.md
```

- Exit code: 0.
- Evidence class: static diff inspection.

```powershell
git diff --check -- doc notes .github
```

- Exit code: 0.
- Evidence class: static diff hygiene.

```powershell
rg -n "Phase 9|roadmap complete|pyxcybsim_docs_llm_metrics_handoff" doc/book_doc_llm_metrics_roadmap.md notes/session-compress
```

- Exit code: 0.
- Evidence class: static closure-reference check.

```powershell
Get-Content notes/session-compress/pyxcybsim_docs_llm_metrics_handoff_2026-06-28.md
```

- Exit code: 0.
- Evidence class: static handoff readback.

Skipped validation:

- No tests, notebooks, external runtimes, or book compilation were required for
  Phase 9 because only the roadmap and handoff note were edited.

---

## 14. Roadmap live-update protocol

At the end of each phase, the agent must:

1. Change that phase status to `completed` or `blocked`.
2. Add a dated completion note.
3. Record exact commands, exit codes, and log paths.
4. State validation class: static, sandbox, fake-first, real-runtime, notebook, or book compilation.
5. Update the next phase status to `ready to implement`.
6. Replace the `Current implementation prompt` section with the next phase prompt.
7. Preserve any scope adjustments.

---

## 15. Recommended next implementation phase

Recommended next implementation phase: **none - roadmap complete**.

Phases 0-9 are completed as of 2026-06-28. The final handoff is:

```text
notes/session-compress/pyxcybsim_docs_llm_metrics_handoff_2026-06-28.md
```

No active implementation phase remains in this roadmap. Future work should start
from a new explicit user request and, if needed, a new roadmap.

---

## 16. Roadmap execution handoff

- Recommended executor prompt file: `.github/prompts/action-execute-roadmap-phases.prompt.md`.
- Default execution mode: `ROADMAP_EXECUTION_MODE = stop_after_each_phase`.
- Current implementation phase prompt: none; the roadmap is complete.
- This planning/roadmap maintenance prompt must not implement runtime, tutorial, prompt-file, book, metrics, or code changes outside the roadmap itself.
- Automatic continuation across phases requires `.github/prompts/action-execute-roadmap-phases.prompt.md` and an explicit `ROADMAP_EXECUTION_MODE = auto_continue_until_blocked`.
- After each phase, replace the current implementation prompt with the next phase prompt and preserve the execution mode unless the user explicitly changes it.

---

## 17. Current implementation prompt — closed

No active implementation prompt remains. This roadmap is complete as of
2026-06-28.

For continuation context, read:

```text
notes/session-compress/pyxcybsim_docs_llm_metrics_handoff_2026-06-28.md
```
