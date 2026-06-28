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
| 0 | Ready | Audit current paths and classify affected files | repository/documentation audit |
| 1 | Planned | Real-driver documentation clarification and tutorial-specific customization audit | external docs/tutorials/book |
| 2 | Planned | Update external tutorial paths after move to `ryu2022/` and `bicmpk/` | tutorials/tests/book |
| 3 | Planned | Update `specchap/` paths for experiment-declaration chapter examples | tutorials/tests/book |
| 4 | Planned | Clean and reorganize `doc/pyxcybsim_*.md` design documents | documentation hygiene |
| 5 | Planned | Add final LLM chapter and update prompt-file guides | book + `core/llm` + prompts |
| 6 | Planned | Add missing prompt files for current architecture, especially `.experimentspec` workflows | `.github/prompts` + guides |
| 7 | Planned | Update metrics chapter for `moments.py` improvements | metrics/book/tests |
| 8 | Planned | Full book compilation and cross-layer validation | final validation |
| 9 | Planned | Handoff report and roadmap closure | session transfer |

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

**Status:** ready to implement  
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

### Acceptance criteria

- No code or documentation is changed.
- The roadmap records the audit findings.
- Phase 1 is moved to `ready to implement` with an updated prompt if the audit reveals path differences.

---

## 5. Phase 1 — Clarify real-driver template generation and manual customization in docs/book

**Status:** planned  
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
doc/pyxcybsim_external_driver_notebook_roadmap.md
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

---

## 6. Phase 2 — Update external tutorial paths after move to `ryu2022/` and `bicmpk/`

**Status:** planned  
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

---

## 7. Phase 3 — Update `specchap/` paths for experiment-declaration chapter examples

**Status:** planned  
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

---

## 8. Phase 4 — Clean and reorganize `doc/pyxcybsim_*.md`

**Status:** planned  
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

---

## 9. Phase 5 — Add final LLM chapter to the book

**Status:** planned  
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

---

## 10. Phase 6 — Add or update prompt files for current architecture

**Status:** planned  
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

---

## 11. Phase 7 — Update metrics chapter for `moments.py` improvements

**Status:** planned  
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

---

## 12. Phase 8 — Full book compilation and cross-layer validation

**Status:** planned  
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

---

## 13. Phase 9 — Final handoff report and roadmap closure

**Status:** planned  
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

## 15. Recommended first implementation phase

Recommended first implementation phase: **Phase 0 - Repository audit and path inventory**.

Phase 0 is intentionally read-only except for updating this roadmap. It is the necessary first phase because later edits depend on verified tutorial paths, exact book chapter paths, prompt inventory, metrics tests, LLM module state, and `doc/pyxcybsim_*.md` classifications.

Do not skip directly to Phase 1 unless Phase 0 has already been completed and this roadmap records the audit table, validation evidence, and a Phase 1 prompt based on actual paths discovered from disk.

---

## 16. Roadmap execution handoff

- Recommended executor prompt file: `.github/prompts/action-execute-roadmap-phases.prompt.md`.
- Default execution mode: `ROADMAP_EXECUTION_MODE = stop_after_each_phase`.
- First implementation phase prompt: use the `Current implementation prompt - Phase 0` section below.
- This planning/roadmap maintenance prompt must not implement runtime, tutorial, prompt-file, book, metrics, or code changes outside the roadmap itself.
- Automatic continuation across phases requires `.github/prompts/action-execute-roadmap-phases.prompt.md` and an explicit `ROADMAP_EXECUTION_MODE = auto_continue_until_blocked`.
- After each phase, replace the current implementation prompt with the next phase prompt and preserve the execution mode unless the user explicitly changes it.

---

## 17. Current implementation prompt — Phase 0

Use this prompt for the next agent run.

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase

Read and follow:
- .github/copilot-instructions.md
- .github/prompts/action-execute-roadmap-phases.prompt.md
- .github/prompts/flow-sim-modelica.prompt.md
- .github/prompts/flow-study.prompt.md
- .github/prompts/flow-metrics-lti.prompt.md
- .github/prompts/module-review-python.prompt.md
- doc/guia_operativa_agentes_pyxcybsim.md
- doc/guia_prompt_files_copilot_codex.md
- doc/book_doc_llm_metrics_roadmap.md

Task:
Implement Phase 0 of doc/book_doc_llm_metrics_roadmap.md as a read-only audit.

Goal:
Build a precise inventory after the user's path reorganizations before editing files.

Do not edit files except:
- doc/book_doc_llm_metrics_roadmap.md, to record the audit findings and the Phase 1 prompt.

Audit requirements:
1. Locate the external tutorial examples now under:
   - experiments/tutorial/ryu2022/
   - experiments/tutorial/bicmpk/
2. Locate the experiment-declaration chapter examples now under:
   - experiments/tutorial/specchap/
3. Search for stale references to old tutorial paths in Python, tests, docs, notebooks, prompt files, and LaTeX.
4. Locate all doc/pyxcybsim_*.md files and classify them preliminarily as implemented/book-reflected, implemented-not-book-reflected, active-design, or obsolete.
5. Locate the current metrics chapter and current tests for moments.py, adaptive tail, IV bolus profile origin, and semi-NCA VCLz.
6. Locate current core/llm modules and all prompt files under .github/prompts/.
7. Locate book main.tex and chapter inclusion order.

Suggested commands:
- Get-ChildItem -Recurse -LiteralPath experiments/tutorial | Select-Object FullName
- Get-ChildItem -Recurse -LiteralPath DocSources | Select-Object FullName
- Get-ChildItem -Recurse -LiteralPath doc -Filter 'pyxcybsim_*.md' | Select-Object FullName
- Get-ChildItem -Recurse -LiteralPath .github/prompts | Select-Object FullName
- rg "external_om_bicmpk|external_fmu_ryu2022|01_lti|02_lti|03_dynamic|04_dynamic|05_dynamic|06_safe|experiments/tutorial/" .
- rg "pyxcybsim_.*\.md|moments|VCLz|AUC|AUMC|tail|bolus|LLM|prompt" DocSources doc .github core tests
- conda run --no-capture-output -n om_env python tools/agent/env_check.py

Completion requirements:
- Update doc/book_doc_llm_metrics_roadmap.md with the audit table.
- Mark Phase 0 completed or blocked.
- Move Phase 1 to ready to implement.
- Add a concrete Phase 1 prompt using the actual paths discovered.
- Report exact commands and exit codes.
```
