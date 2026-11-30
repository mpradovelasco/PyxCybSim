# PyxCybSim Workbench GUI - Living Roadmap

**Status:** living roadmap for pre-implementation planning.  
**Roadmap file:** `doc/pyxcybsim_gui_workbench_meta_roadmap.md`.  
**Planning contract:** aligned with `.github/prompts/action-plan-roadmap.prompt.md`.  
**Primary goal:** define a robust, incremental roadmap for a professional PyxCybSim GUI / Workbench before implementation starts.

This document replaces the earlier preliminary meta-roadmap. It is intentionally a living roadmap: every implementation phase must update this file with phase status, files inspected, files changed, validation, open risks, and the next ready-to-use prompt.

---

## 1. Roadmap status

**Current roadmap phase:** Phase 17 completed for database-backed protected library and parameter DB design pass.
**Completed implementation phases:** Phase 1, Phase 2, Phase 3, Phase 4, Phase 5, Phase 6, Phase 7, Phase 8, Phase 9, Phase 10, Phase 11, Phase 12, Phase 13, Phase 14, Phase 15, Phase 16, Phase 17.
**Next implementation phase:** Phase 18 - Database browser viewmodels and GUI.
**Roadmap product boundary:** this executable Workbench product-phase roadmap ends at Phase 18.
**Post-roadmap product phase:** Phase 19+ is not part of this phase chain; it starts a different product phase and requires a fresh `action-plan-roadmap` pass before implementation.
**Default execution mode:** `ROADMAP_EXECUTION_MODE = stop_after_each_phase`.  
**Executor prompt:** `.github/prompts/action-execute-roadmap-phases.prompt.md`.

### 1.1 Completed planning evidence

Static context inspected for this roadmap:

- `AGENTS.md`
- `.github/copilot-instructions.md`
- `.github/prompts/action-plan-roadmap.prompt.md`
- `.github/prompts/flow-study.prompt.md`
- `.github/prompts/flow-sim-modelica.prompt.md`
- `.github/prompts/flow-sweeps.prompt.md`
- `.github/prompts/flow-datasets.prompt.md`
- `doc/guia_operativa_agentes_pyxcybsim.md`
- `doc/guia_prompt_files_copilot_codex.md`
- `pyproject.toml`
- `tools/agent/*`
- `scripts/modelspec_generate.py`
- `scripts/experimentspec_generate.py`
- `scripts/experimentspec_generate_real_driver.py`
- `scripts/experimentspec_py_to_notebook.py`
- relevant static file listings under `core/models_py`, `core/scenarios`, `core/models_mo`, `core/llm`, and `tests`

Repository facts that shape this roadmap:

- `pyproject.toml` currently discovers only `core*` packages; a GUI package will need explicit packaging decisions.
- Optional dependencies already exist for `jupyter`, `dev`, `excel`, `llm`, `om`, `fmi`, and `r`; there is no current `gui` optional extra.
- Canonical validation wrappers exist under `tools/agent/`.
- Declarative model specs exist under `models/models_py/` with generation support through `tools/agent/generate_model_from_spec.py` and `scripts/modelspec_generate.py`.
- Declarative experiment specs exist under `core/scenarios/experiment_specs/` with parser, IR, diagnostics, validation, model binding, lowering, execution, datasets, metrics, summaries, population, IOV, and external support.
- Internal high-level study and lower-level orchestration layers exist in `core/scenarios/study_api.py`, `study_compile.py`, `runners.py`, `sweeps.py`, `datasets.py`, `input_compiler.py`, and `engines/`.
- External Modelica/FMU support exists under `core/models_mo/`, including `OMSimulationRequest`, `FMUSimulationRequest`, external runners, dataset/export bridges, PKNCA/NONMEM helpers, and real-driver scaffolding.
- LLM support exists as a seed layer under `core/llm/` and should be treated as future infrastructure, not as a Workbench dependency for the MVP.
- Generated experiment runners and notebooks are already covered by scripts and tests that emphasize import-inert generation and no implicit execution during notebook generation.

### 1.2 Open decisions

These decisions are not blockers for Phase 1, but must be closed before the relevant phase:

- Exact GUI dependency strategy: `PySide6` optional extra versus user-installed runtime.
- Whether the top-level import path remains `gui.pyxcybsim_workbench` or moves to a top-level `pyxcybsim_workbench` package. This roadmap keeps `gui/pyxcybsim_workbench/` unless implementation audit finds a better packaging fit.
- DSL editor technology: external VSCode-first for Python/notebooks; evaluate QScintilla for embedded `.modelspec` / `.experimentspec` editing before committing to a heavier editor.
- Database implementation timing and backend: PostgreSQL is preferred for the future integrated relational database, but Phase 1 must not add DB dependencies.
- Naming of advanced builder artifacts: default is `*.simulationbuilder.json`; a schema version and exact folder convention must be finalized before Phase 3.

### 1.3 Product-phase boundary

This roadmap defines the first Workbench product phase. Its executable implementation chain is limited to **Phase 1 through Phase 18**.

Phase 18 is the intended closure point for this first product phase: at that point the Workbench should have the core GUI shell, source-of-truth handling, declarative model/experiment workflows, internal and external builder foundations, result inspection, LLM-assistance entry points, extension registry, and database browsing contract/viewmodels needed for the first mature Workbench line.

**Phase 19+** is deliberately outside the current phase chain. It represents a later product phase for estimation, optimization, reporting, tutorial/book integration, batch comparison, and database-backed study publishing. Those areas must not be started by continuing this roadmap mechanically; each requires a new or refreshed roadmap using `.github/prompts/action-plan-roadmap.prompt.md`, with its own product goals, scope boundaries, risks, source-of-truth artifacts, validation matrix, and ready-to-use first implementation prompt.

---

## 2. Current context and assumptions

PyxCybSim already has scientific, declarative, execution, dataset, external-runtime, notebook-generation, and validation layers. The GUI must expose these layers without becoming a second scientific runtime.

The Workbench must support two complementary authoring paths:

1. **Declarative standard path**
   - GUI dialogs create and edit models through the model DSL (`.modelspec`).
   - GUI dialogs create and edit experiments through the experiment DSL (`.experimentspec`).
   - The user can always inspect and edit the DSL source.
   - The declarative source remains authoritative.

2. **Advanced simulation-builder path**
   - GUI widgets configure internal or external simulations without requiring the user to write Python or `.experimentspec`.
   - The source of truth for these no-code advanced workflows is a structured artifact, default name pattern `*.simulationbuilder.json`.
   - Generated Python scripts and notebooks are derived artifacts from the builder JSON.
   - Generated Python may be inspected and used, but the builder JSON remains the editable GUI source unless the user explicitly detaches the generated script.

The initial Workbench should favor reliable orchestration, source transparency, and validation over deep IDE integration. External VSCode/Jupyter integration is acceptable for Python and notebook editing in early phases. Embedded rich notebook editing and LLM assistance are later capabilities.

---

## 3. Target capability

The target is a professional PyxCybSim Workbench that can:

- open a PyxCybSim repository/project;
- classify project artifacts by source-of-truth role;
- create, edit, validate, lower, generate, and execute declarative model and experiment artifacts through service APIs;
- present model, experiment, simulation, dataset, metric, summary, plot, external-runtime, provenance, and validation information in a dockable GUI;
- generate user-inspectable Python and notebook artifacts from `.experimentspec` and `*.simulationbuilder.json` sources;
- provide advanced GUI builders for internal simulations and external OM/FMU simulations without requiring Python or `.experimentspec`;
- keep advanced builder workflows reproducible through `*.simulationbuilder.json`;
- integrate with external VSCode/Jupyter for Python and notebook work before attempting embedded parity;
- later provide PyxCybSim-specific LLM code assistance for model, experiment, and analysis code;
- later expose a relational database-backed protected model library, physiological/biochemical parameter database, references, notes, and frozen complete studies.

---

## 4. Non-goals

The Workbench must not:

- implement independent scientific semantics in Qt widgets;
- parse or reinterpret `.modelspec`, `.experimentspec`, or external runtime declarations inside widgets;
- edit generated model modules, runners, notebooks, datasets, FMUs, or external artifacts as if they were authoritative sources;
- silently change units, time grids, solver policy, matrix orientation, state/input ordering, dose/event semantics, dataset columns, metrics definitions, or external runtime behavior;
- hide fake-first versus real-runtime evidence for external Modelica/FMU workflows;
- make PySide6, QScintilla, WebEngine, JupyterLab, PostgreSQL, or LLM providers mandatory for the base PyxCybSim install;
- introduce database-backed validation or protected-model semantics before the database layer exists;
- mutate `.modelspec`, `.experimentspec`, `*.simulationbuilder.json`, generated scripts, or notebooks without explicit save/generate/detach actions.

---

## 5. Affected layers and source-of-truth artifacts

### 5.1 Architectural layers

The roadmap touches these layers:

- **tools, documentation, packaging:** `pyproject.toml`, `doc/`, `tools/agent/`, GUI test files.
- **GUI/application services:** future `gui/pyxcybsim_workbench/services/*`, `viewmodels/*`, `widgets/*`.
- **declarative model specs:** `models/models_py/*.modelspec`, `core/models_py/specs/*`, generation tools.
- **generated model modules:** derived Python modules produced from `.modelspec`.
- **declarative experiment specs:** `core/scenarios/experiment_specs/*`, `.experimentspec` sources.
- **execution engines and runners:** `core/scenarios/engines/*`, `runners.py`, `sweeps.py`, `study_api.py`, `study_compile.py`.
- **datasets/export/metrics/summaries:** `core/scenarios/datasets.py`, experiment-spec dataset/metric/summary modules, metrics layers.
- **external Modelica/FMU:** `core/models_mo/*`.
- **notebook tooling:** `scripts/experimentspec_py_to_notebook.py`, `tools/agent/run_notebook.py`, `inspect_notebook.py`, `check_notebook_portability.py`.
- **LLM seed layer:** `core/llm/*`.
- **future database backend:** new backend layer to be planned later, outside the GUI MVP.

### 5.2 Source-of-truth table

| Artifact | Role | Workbench behavior |
|---|---|---|
| `.modelspec` | authoritative declarative model source | create/edit/validate/lower/generate through services |
| generated model `.py` | derived from `.modelspec` | read-only in standard mode; detachable in advanced mode |
| `.experimentspec` | authoritative declarative experiment source | create/edit/validate/bind/lower/execute through services |
| generated experiment runner `.py` | derived from `.experimentspec` | read-only in standard mode; detachable in advanced mode |
| generated tutorial `.ipynb` | derived scaffold | open externally or inspect; detach before direct user editing |
| `*.simulationbuilder.json` | authoritative source for advanced no-code builder workflows | create/edit/validate/generate Python/notebook through services |
| builder-generated `.py` | derived from `*.simulationbuilder.json` | read-only unless detached |
| builder-generated `.ipynb` | derived analysis scaffold | generated/opened externally; editable only as detached user artifact |
| datasets/metrics/summaries/exports | execution outputs | inspect, plot, export, compare; never back-propagate silently |
| FMU/OpenModelica artifacts | external runtime artifacts | inspect provenance and execute through explicit runtime contracts |
| DB records | future protected/source snapshots | inspect/search through viewmodels; no automatic mutation of project sources |

### 5.3 Generated and detached artifact policy

Generated files must carry provenance headers or notebook metadata describing:

- source artifact path;
- generator/service name;
- generator version or schema version when available;
- timestamp;
- whether the file is generated, detached, or user-owned;
- instruction to regenerate from the authoritative source rather than editing generated output.

Default detachment suffix:

```text
__detached
```

Examples:

```text
source:    experiments/tutorial/demo.experimentspec
runner:    experiments/tutorial/demo.py
detached:  experiments/tutorial/demo__detached.py

source:    experiments/builders/demo.simulationbuilder.json
runner:    experiments/builders/demo.py
notebook:  experiments/builders/demo.ipynb
detached:  experiments/builders/demo__detached.ipynb
```

---

## 6. Architectural contract

### 6.1 GUI is an orchestration and inspection layer

Widgets must call testable services. Services must call existing PyxCybSim APIs, scripts, or narrowly defined adapter functions.

Preferred boundary:

```text
gui/pyxcybsim_workbench/widgets/*
    -> gui/pyxcybsim_workbench/viewmodels/*
        -> gui/pyxcybsim_workbench/services/*
            -> core/*, scripts/*, tools/agent/*, or future app-service APIs
```

Services must be importable without Qt unless they are explicitly GUI-only adapters.

### 6.2 No semantics in widgets

Forbidden in widgets:

- custom parsing of `.modelspec`, `.experimentspec`, or `*.simulationbuilder.json`;
- independent unit conversion logic;
- independent solver, dosing, event, dataset, metric, or external runtime logic;
- direct OpenModelica/FMU execution without going through service contracts;
- silent repair of invalid source artifacts.

### 6.3 Simulation-builder source contract

`*.simulationbuilder.json` is the source of truth for advanced no-code builder workflows. It must be:

- schema-versioned;
- explicit about target layer: `basic_simulation`, `simulation_engine`, `sweep_runner`, `dosing_dataset`, `standard_study`, `external_om`, or `external_fmu`;
- explicit about model reference, time grid, parameters, initial states, inputs/events, outputs, execution policy, datasets, and generated artifact paths;
- validated by non-Qt services before script generation;
- able to regenerate deterministic Python without executing the simulation during generation;
- able to generate or request a notebook scaffold without importing/executing the generated script unless a later phase explicitly defines a safe execution contract.

### 6.4 Editor and notebook strategy

Initial decision:

- Use external VSCode for Python and notebook editing in early phases.
- Use an embedded simple text editor for DSL source if PySide6 is present.
- Evaluate QScintilla as the preferred embedded DSL editor candidate before adding it.
- Defer Qt WebEngine/Monaco and embedded JupyterLab until there is a clear benefit and packaging plan.

### 6.5 Startup image strategy

The Workbench must support a configurable startup/splash image:

- default image under GUI resources when provided;
- user-configurable path in settings;
- no code change required to replace the image;
- missing image must degrade gracefully.

### 6.6 Future database boundary

The future integrated database is backend/application functionality, not a GUI-only feature. The GUI should later expose it through viewmodels/services only.

Planned relational database content:

- protected validated models;
- validation state and validation reports;
- model parameters and parameter sets;
- biochemical and physiological parameters by species;
- references to publications;
- research notes;
- complete frozen studies containing copies of all source inputs used by the study, excluding output artifacts by default unless explicitly requested.

PostgreSQL is the preferred likely backend. Phase 1 must not add PostgreSQL or ORM dependencies.

---

## 7. Recommended package and file layout

Preliminary layout:

```text
gui/
  __init__.py
  pyxcybsim_workbench/
    __init__.py
    app.py
    main_window.py
    actions.py
    docking.py
    modes.py
    settings.py

    services/
      __init__.py
      project_service.py
      artifact_registry.py
      source_status.py
      external_editor_service.py
      splash_service.py
      modelspec_service.py
      experimentspec_service.py
      declarative_language_service.py
      execution_service.py
      model_generation_service.py
      experiment_generation_service.py
      notebook_service.py
      simulation_builder_schema.py
      simulation_builder_service.py
      script_generation_service.py
      external_simulation_builder_service.py
      dataset_service.py
      plot_service.py
      external_runtime_service.py
      omedit_service.py
      llm_assist_service.py
      database_browser_service.py
      protected_library_service.py
      physiology_db_service.py
      plugin_service.py

    viewmodels/
      __init__.py
      project_items.py
      diagnostics.py
      execution_state.py
      result_artifacts.py
      simulation_builder.py
      llm_assist.py
      database_browser.py

    widgets/
      __init__.py
      project_tree.py
      source_editor.py
      declarative_editor.py
      diagnostics_panel.py
      model_workspace.py
      experiment_workspace.py
      monitor_workspace.py
      simulation_builder_widgets.py
      external_model_panel.py
      dataset_viewer.py
      plot_viewer.py
      metric_viewer.py
      mode_banner.py
      splash.py

    resources/
      icons/
      styles/
      splash/
```

Tests may be placed under:

```text
tests/gui/
```

or as root-level focused tests:

```text
tests/test_workbench_*.py
```

The Phase 1 implementation must decide whether to update `pyproject.toml` package discovery to include `gui*`. It must not add PySide6 unless the roadmap phase explicitly calls for visual GUI work.

---

## 8. Workbench modes

### 8.1 Standard mode

Standard mode is default.

Capabilities:

- open project;
- browse artifacts;
- create models through GUI dialogs that generate `.modelspec`;
- create experiments through GUI dialogs that generate `.experimentspec`;
- show and edit DSL source;
- parse/validate/lower/generate through services;
- execute valid internal `.experimentspec`;
- show diagnostics, logs, datasets, metrics, summaries, plots, provenance, and generated artifacts;
- open generated Python/notebooks read-only or externally;
- open VSCode/Jupyter for user-owned Python/notebooks.

Restrictions:

- generated Python and notebooks are not directly editable in the Workbench;
- external real-runtime execution requires explicit preflight and runtime evidence;
- no hidden mutation of sources or outputs.

### 8.2 Advanced mode

Advanced mode is explicit and visually marked.

Capabilities:

- create/edit `*.simulationbuilder.json`;
- use advanced simulation-builder widgets;
- generate Python scripts from builder JSON;
- convert or generate notebooks from generated scripts where supported;
- detach generated Python/notebooks into user-owned artifacts;
- open detached Python/notebooks in external VSCode/Jupyter;
- later, request PyxCybSim-specific LLM code assistance.

Restrictions:

- builder-generated scripts remain derived artifacts unless detached;
- LLM output is always review-first and never auto-executed;
- generated code must not silently change scientific/source semantics.

---

## 9. Default dock layout

The default layout should prioritize practical experiment work:

```text
+--------------------------------------------------------------------------------+
| Menu / toolbar / active project / active environment / mode / validation status |
+----------------------+---------------------------------------+-----------------+
| Project tree         | Experiment workspace                  | Monitor         |
|                      | - .experimentspec editor/source       | - run log       |
|                      | - experiment creation dialogs         | - diagnostics   |
|                      | - execution controls                  | - plots/tables  |
|                      +---------------------------------------+ - provenance    |
|                      | Model workspace                       |                 |
|                      | - .modelspec editor/source            |                 |
|                      | - model creation dialogs              |                 |
|                      | - model summary/generated preview     |                 |
+----------------------+---------------------------------------+-----------------+
| Optional dock tabs: service builders, logs, diagnostics history, DB browser      |
+--------------------------------------------------------------------------------+
```

Rules:

- Monitor is docked on the right by default.
- Experiment workspace is above Model workspace because day-to-day work will focus more on experiments.
- Project tree stays on the left.
- Builder widgets open floating by default and can be docked.
- Layout is saved/restored per user settings.

---

## 10. Simulation-builder widget families

The advanced builder path must be service-first, widget-second.

### 10.1 Internal model builders

Five internal widget categories are planned:

1. **Basic Simulation Builder**
   - model selection;
   - time grid;
   - parameters;
   - initial states;
   - inputs;
   - generated Python ultimately calls the appropriate direct simulation path, including `simulate()` when that is the correct low-level route.

2. **Simulation Engines Builder**
   - select available internal execution engine or manager layer;
   - expose engine-specific settings only through service metadata;
   - no engine semantics in the widget.

3. **Parametric and Monte Carlo Sweeps Builder**
   - case grids;
   - random/Monte Carlo declarations;
   - runner specs;
   - generated code targets `runners.py` / `sweeps.py` APIs.

4. **Dosing Events and Datasets Builder**
   - regimen/event definitions;
   - hierarchy/cohort/subject/therapy structures where supported;
   - dataset artifact choices;
   - generated code targets existing dosing/dataset APIs.

5. **Standard Studies Builder**
   - high-level Study API workflow;
   - standard studies without `.experimentspec`;
   - generated code targets `study_api.py` and related compile/run layers.

### 10.2 External model builders

At least one external builder is required; it may split into two widgets if implementation clarity demands:

- **External OpenModelica Builder**
  - model class/package path;
  - wrapper/package policy;
  - variables;
  - parameter overrides;
  - input trajectories;
  - generated code uses `OMSimulationRequest` and existing OM runtime/adapters.

- **External FMU Builder**
  - FMU path;
  - variable metadata;
  - parameters/start values;
  - time grid and solver options;
  - generated code uses `FMUSimulationRequest` / FMU runtime contracts.

Both external builders must distinguish fake-first, skipped, and real-runtime evidence.

---

## 11. Declarative authoring and diagnostics strategy

### 11.1 GUI creation dialogs

Model and experiment creation dialogs are standard-mode features:

- Model dialog collects structured fields and generates a `.modelspec`.
- Experiment dialog collects structured fields and generates a `.experimentspec`.
- Each dialog has a source preview tab.
- Saving writes the DSL source, not generated Python.
- The source editor remains available for expert adjustment.

The dialogs must use non-Qt services for draft generation, validation, and diagnostics.

### 11.2 Autocomplete stages

Autocomplete remains staged:

- Stage A: static snippets and keyword/block completion.
- Stage B: parser/validator diagnostics with line/column where available.
- Stage C: context-aware completions from parsed/lowered IR: states, inputs, observables, regimens, datasets, units, variables.
- Stage D: reusable language-service-like layer independent of Qt.

If diagnostics lack reliable source positions, fix or extend parser/diagnostics services rather than inventing GUI heuristics.

---

## 12. External editor and notebook strategy

Initial policy:

- External VSCode is preferred for Python and notebooks in early phases.
- The Workbench should provide "Open in VSCode" or "Open externally" actions.
- Notebook generation should rely on existing script/service behavior and preserve the no-import/no-execute generation contract.
- The Workbench may inspect notebook structure through `nbformat` in advanced mode later, but full embedded notebook editing is not an MVP blocker.

Notebook validation remains canonical:

```powershell
conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py <notebook.ipynb> --errors --large-outputs
conda run --no-capture-output -n om_env python tools/agent/run_notebook.py <notebook.ipynb> --clear-first --inplace
```

---

## 13. LLM assistance strategy

The roadmap renames "LLM-assisted cell creation" to **PyxCybSim LLM code assistance**.

Future scope:

- generate Python code drafts for models, experiments, simulation builders, analysis, plotting, and notebook cells;
- use current PyxCybSim prompt files as structured context;
- include selected model/experiment/dataset schema and provenance;
- present drafts for user review before insertion;
- never auto-execute generated code;
- validate accepted code through canonical wrappers.

The Workbench should add an LLM viewmodel/service later, but Phase 1 must not depend on LLM providers.

---

## 14. Future database-backed capabilities

The future integrated database should be planned as backend infrastructure exposed by Workbench viewmodels.

Required DB domains:

- protected validated model library;
- validation states and validation reports;
- model parameters and parameter-set provenance;
- biochemical and physiological parameters by species;
- publication references;
- research notes;
- complete frozen studies with copies of all source inputs used by the study;
- optional storage of output artifacts only when explicitly requested.

Expected GUI affordances:

- search;
- inspect records and fields;
- inspect model validation status;
- inspect parameter values, units, species, and provenance;
- inspect publications/notes;
- clone protected models or studies into a user workspace without mutating protected records.

The DB design is deliberately deferred until the backend is ready. PostgreSQL is the likely target; tests should use an isolated fixture strategy defined in the DB roadmap.

---

## 15. Incremental phase list

### Phase 0 - Repository audit and roadmap consolidation

**Status:** completed for this document; repeat or extend if implementation context changes.

**Objective:** produce this living roadmap and identify the first safe implementation slice.  
**Rationale:** avoid implementing GUI code before source-of-truth, services, validation, and dependency boundaries are explicit.  
**Scope:** static audit of docs, prompts, package metadata, wrappers, scripts, and relevant source/test layout.  
**Editable files:** `doc/pyxcybsim_gui_workbench_meta_roadmap.md`.  
**Read-only context files:** instructions, prompts, `pyproject.toml`, `tools/agent/*`, `scripts/*`, relevant `core/*` and `tests/*` listings.  
**Implementation tasks:** none beyond documentation update.  
**Contracts:** no runtime/scientific changes; no generated artifacts touched.  
**Validation:** static review. Optional:

```powershell
git diff --check -- doc/pyxcybsim_gui_workbench_meta_roadmap.md
```

**Acceptance criteria:** roadmap contains context, target, non-goals, affected layers, architecture contract, phase list, first implementation prompt, and roadmap execution handoff.  
**Risks and mitigations:** incomplete repository audit; mitigated by requiring Phase 1 to reread listed context before edits.  
**Exclusions:** no GUI package, no dependencies, no tests.  
**Dependencies:** none.

---

### Phase 1 - GUI package skeleton and non-Qt service baseline

**Status:** completed on 2026-06-28.

**Objective:** create the minimal Workbench package and non-Qt service primitives.  
**Rationale:** establish importable, testable foundations before visual GUI work.  
**Scope:**

- package skeleton;
- mode enum/policy;
- project root detection;
- artifact classification;
- source status model;
- artifact registry;
- settings DTO, including external editor command and optional splash image path;
- no PySide6 imports in services.

**Editable files:**

```text
pyproject.toml
gui/__init__.py
gui/pyxcybsim_workbench/__init__.py
gui/pyxcybsim_workbench/modes.py
gui/pyxcybsim_workbench/settings.py
gui/pyxcybsim_workbench/services/__init__.py
gui/pyxcybsim_workbench/services/project_service.py
gui/pyxcybsim_workbench/services/artifact_registry.py
gui/pyxcybsim_workbench/services/source_status.py
gui/pyxcybsim_workbench/services/external_editor_service.py
gui/pyxcybsim_workbench/services/splash_service.py
tests/gui/test_workbench_project_service.py
tests/gui/test_workbench_source_status.py
tests/gui/test_workbench_settings.py
```

**Read-only context files:**

```text
pyproject.toml
.github/copilot-instructions.md
doc/guia_operativa_agentes_pyxcybsim.md
doc/pyxcybsim_gui_workbench_meta_roadmap.md
tools/agent/run_tests.py
```

**Implementation tasks:**

- decide package discovery update for `gui*`;
- define artifact kinds for `.modelspec`, `.experimentspec`, generated runners, generated model modules, notebooks, detached artifacts, `*.simulationbuilder.json`, external artifacts, datasets, and unknown files;
- define source status values: `source`, `generated`, `stale_generated`, `detached`, `output`, `external_artifact`, `unknown`;
- implement conservative project root discovery;
- implement settings data structures without reading global IDE state;
- add tests using temporary fixture trees.

**Contracts:**

- services import without PySide6;
- no scientific imports unless strictly needed for classification;
- no filesystem writes outside test temp dirs;
- no runtime execution.

**Validation:**

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_project_service.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_settings.py
```

**Acceptance criteria:**

- tests pass;
- package imports from repo root;
- artifact classification covers DSL, builder JSON, generated, detached, output, and unknown artifacts;
- settings support an override splash image path and external editor command;
- no Qt dependency is required.

**Risks and mitigations:**

- packaging ambiguity; keep package discovery change minimal and tested by import.
- over-classification; classify conservatively and expose `unknown`.

**Exclusions:** no widgets, no PySide6, no DSL parsing, no script generation.  
**Dependencies:** Phase 0.

**Phase 1 closeout:**

- Files inspected:
  - `.github/copilot-instructions.md`
  - `.github/prompts/action-execute-roadmap-phases.prompt.md`
  - `doc/guia_operativa_agentes_pyxcybsim.md`
  - `doc/pyxcybsim_gui_workbench_meta_roadmap.md`
  - `pyproject.toml`
  - `tools/agent/run_tests.py`
  - `scripts/modelspec_generate.py`
  - `scripts/experimentspec_generate.py`
  - `scripts/experimentspec_py_to_notebook.py`
  - `gui/` and `tests/gui/` path existence
- Files changed:
  - `pyproject.toml`
  - `gui/__init__.py`
  - `gui/pyxcybsim_workbench/__init__.py`
  - `gui/pyxcybsim_workbench/modes.py`
  - `gui/pyxcybsim_workbench/settings.py`
  - `gui/pyxcybsim_workbench/services/__init__.py`
  - `gui/pyxcybsim_workbench/services/project_service.py`
  - `gui/pyxcybsim_workbench/services/artifact_registry.py`
  - `gui/pyxcybsim_workbench/services/source_status.py`
  - `gui/pyxcybsim_workbench/services/external_editor_service.py`
  - `gui/pyxcybsim_workbench/services/splash_service.py`
  - `tests/gui/test_workbench_project_service.py`
  - `tests/gui/test_workbench_source_status.py`
  - `tests/gui/test_workbench_settings.py`
  - `doc/pyxcybsim_gui_workbench_meta_roadmap.md`
- Design decisions:
  - package discovery was minimally extended from `["core*"]` to `["core*", "gui*"]`;
  - no PySide6, QScintilla, PostgreSQL, LLM, notebook, or external-runtime dependency was added;
  - services are importable without Qt and do not import scientific runtime layers;
  - external editor support only builds command arguments and does not launch a process;
  - splash support resolves an existing configured/default file path and degrades to `None`;
  - new tests are explicitly marked `sandbox`.
- Validation:
  - Initial command:

    ```powershell
    conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_project_service.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_settings.py
    ```

    Wrapper completed, but pytest reported `EXIT_CODE=5` because all new tests were deselected by the `sandbox and not slow` marker filter. This was a test-marker contract issue, not a project-code/runtime failure.

  - Final command:

    ```powershell
    conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_project_service.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_settings.py
    ```

    Exit code: `0`.

  - Final log:

    ```text
    notes/agent-runs/2026-06-28/pytest_sandbox_tests_gui_test_workbench_project_service.py_tests_gui_test_workbench_source_status.py_tests_gui_202112.log
    ```

- Known risks:
  - generated-artifact detection is intentionally conservative and based on adjacent source/path conventions;
  - model-module generated status is inferred only when a same-stem `.modelspec` exists under `models/models_py/`;
  - Phase 2 must confirm actual parser/diagnostic DTO shapes before wrapping them.
- Next phase: Phase 2 - Declarative services and diagnostics DTOs.

---

### Phase 2 - Declarative services and diagnostics DTOs

**Status:** completed on 2026-06-28.

**Objective:** wrap existing `.modelspec` and `.experimentspec` APIs behind non-Qt services.  
**Rationale:** widgets and dialogs must not parse or validate directly.  
**Scope:**

- `modelspec_service.py`;
- `experimentspec_service.py`;
- normalized diagnostics viewmodel/DTO;
- summary DTOs for model and experiment panels.

**Editable files:**

```text
gui/pyxcybsim_workbench/services/modelspec_service.py
gui/pyxcybsim_workbench/services/experimentspec_service.py
gui/pyxcybsim_workbench/viewmodels/__init__.py
gui/pyxcybsim_workbench/viewmodels/diagnostics.py
tests/gui/test_workbench_declarative_services.py
```

**Read-only context files:**

```text
core/models_py/specs/*
models/models_py/*.modelspec
core/scenarios/experiment_specs/*
tests/test_modelspec_generate_cli.py
tests/test_experiment_spec_*.py
```

**Implementation tasks:**

- expose parse/validate/lower/generate-readiness operations;
- preserve raw diagnostic messages and stage;
- map diagnostics to GUI-friendly severities without losing source cause;
- report whether line/column is available.

**Contracts:** no custom DSL interpretation in GUI services; no generated artifact writes unless a later generation phase invokes a generator explicitly.  
**Validation:**

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_declarative_services.py
```

**Acceptance criteria:** valid sample specs produce summaries; invalid specs produce categorized diagnostics; no Qt required.  
**Risks and mitigations:** diagnostics may lack positions; record as parser-service enhancement, not GUI heuristic.  
**Exclusions:** no editor widget, no autocomplete, no execution.  
**Dependencies:** Phase 1.

**Phase 2 closeout:**

- Files inspected:
  - `AGENTS.md`
  - `.github/copilot-instructions.md`
  - `.github/prompts/action-execute-roadmap-phases.prompt.md`
  - `doc/guia_operativa_agentes_pyxcybsim.md`
  - `doc/pyxcybsim_gui_workbench_meta_roadmap.md`
  - `core/models_py/specs/__init__.py`
  - `core/models_py/specs/diagnostics.py`
  - `core/models_py/specs/ir.py`
  - `core/models_py/specs/parser.py`
  - `core/models_py/specs/validator.py`
  - `core/models_py/specs/lowering.py`
  - `models/models_py/two_comp_depot.modelspec`
  - `core/scenarios/experiment_specs/__init__.py`
  - `core/scenarios/experiment_specs/diagnostics.py`
  - `core/scenarios/experiment_specs/ir.py`
  - `core/scenarios/experiment_specs/parser.py`
  - `core/scenarios/experiment_specs/validator.py`
  - `core/scenarios/experiment_specs/model_binding.py`
  - `core/scenarios/experiment_specs/lowering.py`
  - `experiments/tutorial/specchap/01_lti_fixed_dose_datasets.experimentspec`
  - representative `tests/test_experiment_spec_*.py` and model-spec tests
  - `tools/agent/run_tests.py`
- Files changed:
  - `gui/pyxcybsim_workbench/services/__init__.py`
  - `gui/pyxcybsim_workbench/services/modelspec_service.py`
  - `gui/pyxcybsim_workbench/services/experimentspec_service.py`
  - `gui/pyxcybsim_workbench/viewmodels/__init__.py`
  - `gui/pyxcybsim_workbench/viewmodels/diagnostics.py`
  - `tests/gui/test_workbench_declarative_services.py`
  - `doc/pyxcybsim_gui_workbench_meta_roadmap.md`
- Design decisions:
  - diagnostics are normalized through Qt-independent DTOs that preserve stage, severity, message, section, code, hint, source name, line, column, and raw type when exposed by the source layer;
  - source positions are never invented; `.modelspec` parse errors currently expose line but not column, while `.experimentspec` validation diagnostics expose synthetic source positions from the existing validator;
  - `.modelspec` analysis wraps parse, validation, summary, and requested lowering without writing generated modules;
  - `.experimentspec` analysis always performs static validation, while model-bound validation and lowering are explicit opt-in stages because they may import/instantiate model code;
  - summary DTOs are intentionally shallow and source-level; widgets must request richer details from services instead of re-parsing sources.
- Validation:
  - Initial command:

    ```powershell
    conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_declarative_services.py
    ```

    Wrapper completed, but pytest reported `EXIT_CODE=1` because one test used an unsupported `VERSION: 9.9` fixture that failed during parse instead of static validation. The service behavior was correct; the test fixture was adjusted to create a parser-valid but statically invalid model module path.

  - Final command:

    ```powershell
    conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_declarative_services.py
    ```

    Exit code: `0`.

  - Final log:

    ```text
    notes/agent-runs/2026-06-28/pytest_sandbox_tests_gui_test_workbench_declarative_services.py_204309.log
    ```

- Known risks:
  - summaries do not yet expose full DSL structure for future editors or dialogs;
  - diagnostics are limited by current parser/validator source-position support;
  - experiment lowering remains opt-in and must continue to be clearly marked as a stage that can cross into model binding/import behavior;
  - Phase 3 must keep simulation-builder validation structural and must not generate script bodies or execute simulations.
- Next phase: Phase 3 - Simulation-builder schema and generation service baseline.

---

### Phase 3 - Simulation-builder schema and generation service baseline

**Status:** completed on 2026-06-28.

**Objective:** define the non-Qt source artifact for advanced no-code simulation workflows.  
**Rationale:** generated Python should not become the only editable source for advanced widgets.  
**Scope:**

- schema DTO for `*.simulationbuilder.json`;
- validation service;
- no-op/dry-run script planning service;
- deterministic generation metadata contract;
- no widgets yet.

**Editable files:**

```text
gui/pyxcybsim_workbench/services/simulation_builder_schema.py
gui/pyxcybsim_workbench/services/simulation_builder_service.py
gui/pyxcybsim_workbench/services/script_generation_service.py
gui/pyxcybsim_workbench/viewmodels/simulation_builder.py
tests/gui/test_workbench_simulation_builder_schema.py
tests/gui/test_workbench_simulation_builder_generation_plan.py
```

**Read-only context files:**

```text
core/scenarios/engines/*
core/scenarios/runners.py
core/scenarios/sweeps.py
core/scenarios/study_api.py
core/scenarios/study_compile.py
core/scenarios/datasets.py
core/models_mo/om_runtime.py
core/models_mo/fmu_runtime.py
```

**Implementation tasks:**

- define builder kinds: `basic_simulation`, `simulation_engine`, `sweep_runner`, `dosing_dataset`, `standard_study`, `external_om`, `external_fmu`;
- define source/generation metadata;
- validate required fields without invoking scientific runtime;
- plan generated output paths.

**Contracts:** builder validation is structural only until each backend builder phase binds it to concrete APIs; no simulation during generation planning.  
**Validation:**

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_simulation_builder_schema.py tests/gui/test_workbench_simulation_builder_generation_plan.py
```

**Acceptance criteria:** builder JSON round-trips through DTO/schema; invalid builder source returns diagnostics; generation plan is deterministic.  
**Risks and mitigations:** schema may be too broad; start minimal but versioned.  
**Exclusions:** no generated script body yet; no GUI.  
**Dependencies:** Phase 1.

**Phase 3 closeout:**

- Files inspected:
  - `AGENTS.md`
  - `.github/copilot-instructions.md`
  - `.github/prompts/action-execute-roadmap-phases.prompt.md`
  - `doc/guia_operativa_agentes_pyxcybsim.md`
  - `doc/pyxcybsim_gui_workbench_meta_roadmap.md`
  - `gui/pyxcybsim_workbench/services/project_service.py`
  - `gui/pyxcybsim_workbench/services/artifact_registry.py`
  - `gui/pyxcybsim_workbench/services/source_status.py`
  - `gui/pyxcybsim_workbench/services/modelspec_service.py`
  - `gui/pyxcybsim_workbench/services/experimentspec_service.py`
  - `gui/pyxcybsim_workbench/viewmodels/diagnostics.py`
  - `core/scenarios/engines/*` public class/function surface
  - `core/scenarios/runners.py`
  - `core/scenarios/sweeps.py`
  - `core/scenarios/study_api.py`
  - `core/scenarios/study_compile.py`
  - `core/scenarios/datasets.py`
  - `core/models_mo/om_runtime.py`
  - `core/models_mo/fmu_runtime.py`
  - `tools/agent/run_tests.py`
  - `pyproject.toml` pytest marker configuration
- Files changed:
  - `gui/pyxcybsim_workbench/services/simulation_builder_schema.py`
  - `gui/pyxcybsim_workbench/services/simulation_builder_service.py`
  - `gui/pyxcybsim_workbench/services/script_generation_service.py`
  - `gui/pyxcybsim_workbench/viewmodels/simulation_builder.py`
  - `tests/gui/test_workbench_simulation_builder_schema.py`
  - `tests/gui/test_workbench_simulation_builder_generation_plan.py`
  - `doc/pyxcybsim_gui_workbench_meta_roadmap.md`
- Design decisions:
  - `*.simulationbuilder.json` Phase 3 schema version is `0.1`;
  - supported builder kinds are `basic_simulation`, `simulation_engine`, `sweep_runner`, `dosing_dataset`, `standard_study`, `external_om`, and `external_fmu`;
  - validation is structural only and does not import models, instantiate systems, call solvers, call OpenModelica/FMU runtimes, generate notebooks, or write generated artifacts;
  - kind-specific validation checks only source-level references such as internal model reference, `model_class` for direct OM, `fmu_path` for FMU, `execution.engine` for simulation-engine builders, `sweep` for sweep runners, and `study` for standard studies;
  - generation planning returns deterministic Python and optional notebook artifact paths plus provenance metadata, with script/notebook body generation explicitly deferred.
- Validation:
  - Import-origin check:

    ```powershell
    conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"
    ```

    Exit code: `0`; `core` resolved to the current checkout.

  - Final command:

    ```powershell
    conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_simulation_builder_schema.py tests/gui/test_workbench_simulation_builder_generation_plan.py
    ```

    Exit code: `0`.

  - Final log:

    ```text
    notes/agent-runs/2026-06-28/pytest_sandbox_tests_gui_test_workbench_simulation_builder_schema.py_tests_gui_test_workbench_simulation_build_205814.log
    ```

- Known risks:
  - schema `0.1` is intentionally minimal and may need extension before Phase 11 internal script generation or Phase 13 external runtime builders;
  - generated Python and notebook body templates are deliberately absent;
  - no GUI widgets consume the builder viewmodels yet;
  - relative generated-artifact path policy is deterministic but may need project-convention refinement once builder files are saved from widgets.
- Next phase: Phase 4 - Minimal PySide6 shell, startup image, and dock layout.

---

### Phase 4 - Minimal PySide6 shell, startup image, and dock layout

**Status:** completed on 2026-06-29.

**Objective:** create the first visual Workbench shell with the agreed default layout.  
**Rationale:** validate window layout and docking before adding scientific widgets.  
**Scope:**

- optional GUI dependency strategy;
- app entrypoint;
- main window;
- project tree placeholder;
- Experiment workspace above Model workspace;
- Monitor dock on the right;
- floating/dockable Tools area;
- mode banner;
- startup/splash image path support.

**Editable files:**

```text
pyproject.toml
gui/pyxcybsim_workbench/app.py
gui/pyxcybsim_workbench/main_window.py
gui/pyxcybsim_workbench/actions.py
gui/pyxcybsim_workbench/docking.py
gui/pyxcybsim_workbench/widgets/__init__.py
gui/pyxcybsim_workbench/widgets/project_tree.py
gui/pyxcybsim_workbench/widgets/model_workspace.py
gui/pyxcybsim_workbench/widgets/experiment_workspace.py
gui/pyxcybsim_workbench/widgets/monitor_workspace.py
gui/pyxcybsim_workbench/widgets/mode_banner.py
gui/pyxcybsim_workbench/widgets/splash.py
gui/pyxcybsim_workbench/resources/splash/README.md
tests/gui/test_workbench_import_smoke.py
```

**Read-only context files:** Phase 1 services and settings; PySide6 availability in environment.  
**Implementation tasks:**

- add optional `gui` extra only if implementation decision is explicit;
- keep non-Qt services importable without PySide6;
- implement graceful failure message if GUI runtime is missing;
- support configurable splash image path.

**Contracts:** visual shell must not import or execute scientific runtime.  
**Validation:**

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py
```

If PySide6 is available, add an offscreen smoke command through tests only if reliable on Windows.  
**Acceptance criteria:** shell imports; manual launch is possible when PySide6 is installed; docks match default layout.  
**Risks and mitigations:** Qt offscreen fragility; keep service tests primary and manual GUI smoke documented.  
**Exclusions:** no real editors, no execution, no DB, no LLM.  
**Dependencies:** Phase 1.

**Phase 4 closeout:**

- Files inspected:
  - `AGENTS.md`
  - `.github/copilot-instructions.md`
  - `.github/prompts/action-execute-roadmap-phases.prompt.md`
  - `doc/guia_operativa_agentes_pyxcybsim.md`
  - `doc/pyxcybsim_gui_workbench_meta_roadmap.md`
  - `pyproject.toml`
  - `gui/pyxcybsim_workbench/__init__.py`
  - `gui/pyxcybsim_workbench/settings.py`
  - `gui/pyxcybsim_workbench/modes.py`
  - `gui/pyxcybsim_workbench/services/splash_service.py`
  - `gui/pyxcybsim_workbench/services/project_service.py`
  - `gui/pyxcybsim_workbench/services/artifact_registry.py`
  - `gui/pyxcybsim_workbench/services/source_status.py`
  - `gui/pyxcybsim_workbench/services/modelspec_service.py`
  - `gui/pyxcybsim_workbench/services/experimentspec_service.py`
  - `gui/pyxcybsim_workbench/services/simulation_builder_schema.py`
  - `gui/pyxcybsim_workbench/services/simulation_builder_service.py`
  - `gui/pyxcybsim_workbench/services/script_generation_service.py`
  - existing `tests/gui/test_workbench_*.py`
  - `tools/agent/run_tests.py`
- Files changed:
  - `pyproject.toml`
  - `gui/pyxcybsim_workbench/app.py`
  - `gui/pyxcybsim_workbench/actions.py`
  - `gui/pyxcybsim_workbench/docking.py`
  - `gui/pyxcybsim_workbench/main_window.py`
  - `gui/pyxcybsim_workbench/widgets/__init__.py`
  - `gui/pyxcybsim_workbench/widgets/project_tree.py`
  - `gui/pyxcybsim_workbench/widgets/experiment_workspace.py`
  - `gui/pyxcybsim_workbench/widgets/model_workspace.py`
  - `gui/pyxcybsim_workbench/widgets/monitor_workspace.py`
  - `gui/pyxcybsim_workbench/widgets/mode_banner.py`
  - `gui/pyxcybsim_workbench/widgets/splash.py`
  - `gui/pyxcybsim_workbench/resources/splash/README.md`
  - `tests/gui/test_workbench_import_smoke.py`
  - `doc/pyxcybsim_gui_workbench_meta_roadmap.md`
- Design decisions:
  - PySide6 was detected in `om_env`, but remains optional through a new `gui` extra and is not a base dependency;
  - GUI modules import without constructing `QApplication`; runtime loading is isolated behind `app.require_qt_runtime()`;
  - missing PySide6 raises `MissingGuiRuntimeError` with a user-facing message;
  - `main_window.py` builds the agreed placeholder layout: project dock left, Experiment workspace above Model workspace, Monitor dock right, floating/dockable Tools placeholder, and mode/status banner;
  - placeholder widgets do not parse DSL sources, execute simulations, generate artifacts, or import scientific runtime modules;
  - splash creation reuses `resolve_splash_image()` and returns `None` when no configured/default image exists.
- Validation:
  - PySide6 availability check:

    ```powershell
    conda run --no-capture-output -n om_env python -c "import importlib.util; spec=importlib.util.find_spec('PySide6'); print('pyside6_available=', spec is not None); print('pyside6_origin=', None if spec is None else spec.origin)"
    ```

    Exit code: `0`; PySide6 was available from `om_env`.

  - Import-origin check:

    ```powershell
    conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"
    ```

    Exit code: `0`; `core` resolved to the current checkout.

  - Final command:

    ```powershell
    conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py
    ```

    Exit code: `0`.

  - Final log:

    ```text
    notes/agent-runs/2026-06-29/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_084014.log
    ```

- Known risks:
  - offscreen Qt smoke was intentionally not added to the default sandbox tests because Qt offscreen behavior can be fragile on Windows; the current validation is import-boundary focused;
  - project tree and source editor behavior remain placeholders until Phase 5;
  - no real launch/manual visual QA was claimed in this phase;
  - the optional `gui` extra records packaging intent but no dependency was installed by the agent.
- Next phase: Phase 5 - Project tree, source editor adapters, and external VSCode actions.

---

### Phase 5 - Project tree, source editor adapters, and external VSCode actions

**Objective:** connect artifact registry to a project tree and provide source-opening workflows.  
**Rationale:** users need to inspect sources before creation/execution workflows matter.  
**Scope:**

- project tree populated from registry;
- source status badges;
- read-only preview for generated artifacts;
- external VSCode open action;
- embedded simple source viewer/editor for DSL files if PySide6 is present.

**Editable files:** project tree widget, source editor widget, external editor service tests.  
**Read-only context files:** Phase 1 registry/settings; generated artifact policy.  
**Implementation tasks:**

- bind selection to workspaces;
- support opening `.modelspec`, `.experimentspec`, `*.simulationbuilder.json`, generated `.py`, and `.ipynb`;
- protect generated files in standard mode.

**Contracts:** opening externally does not validate or execute.  
**Validation:**

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_external_editor_service.py tests/gui/test_workbench_source_status.py
```

**Acceptance criteria:** project artifacts are selectable and source status is visible; generated files are clearly marked.  
**Risks and mitigations:** VSCode path may vary; make command configurable.  
**Exclusions:** no rich IDE/LSP features.  
**Dependencies:** Phase 1 and Phase 4.

**Phase 5 closeout:**

- Files inspected:
  - `AGENTS.md`
  - `.github/copilot-instructions.md`
  - `.github/prompts/action-execute-roadmap-phases.prompt.md`
  - `doc/guia_operativa_agentes_pyxcybsim.md`
  - `doc/pyxcybsim_gui_workbench_meta_roadmap.md`
  - `tools/agent/run_tests.py`
  - `gui/pyxcybsim_workbench/__init__.py`
  - `gui/pyxcybsim_workbench/actions.py`
  - `gui/pyxcybsim_workbench/app.py`
  - `gui/pyxcybsim_workbench/docking.py`
  - `gui/pyxcybsim_workbench/main_window.py`
  - `gui/pyxcybsim_workbench/modes.py`
  - `gui/pyxcybsim_workbench/settings.py`
  - `gui/pyxcybsim_workbench/services/artifact_registry.py`
  - `gui/pyxcybsim_workbench/services/external_editor_service.py`
  - `gui/pyxcybsim_workbench/services/project_service.py`
  - `gui/pyxcybsim_workbench/services/script_generation_service.py`
  - `gui/pyxcybsim_workbench/services/simulation_builder_schema.py`
  - `gui/pyxcybsim_workbench/services/simulation_builder_service.py`
  - `gui/pyxcybsim_workbench/services/source_status.py`
  - `gui/pyxcybsim_workbench/viewmodels/simulation_builder.py`
  - `gui/pyxcybsim_workbench/widgets/__init__.py`
  - `gui/pyxcybsim_workbench/widgets/experiment_workspace.py`
  - `gui/pyxcybsim_workbench/widgets/model_workspace.py`
  - `gui/pyxcybsim_workbench/widgets/monitor_workspace.py`
  - `gui/pyxcybsim_workbench/widgets/project_tree.py`
  - `tests/gui/test_workbench_import_smoke.py`
  - `tests/gui/test_workbench_project_service.py`
  - `tests/gui/test_workbench_settings.py`
  - `tests/gui/test_workbench_source_status.py`
- Files changed:
  - `gui/pyxcybsim_workbench/actions.py`
  - `gui/pyxcybsim_workbench/main_window.py`
  - `gui/pyxcybsim_workbench/services/external_editor_service.py`
  - `gui/pyxcybsim_workbench/widgets/__init__.py`
  - `gui/pyxcybsim_workbench/widgets/project_tree.py`
  - `gui/pyxcybsim_workbench/widgets/source_editor.py`
  - `tests/gui/test_workbench_external_editor_service.py`
  - `tests/gui/test_workbench_source_status.py`
  - `doc/pyxcybsim_gui_workbench_meta_roadmap.md`
- Implementation summary:
  - project-tree rows are built from `ArtifactRegistry` with stable artifact/status labels and Qt item data roles;
  - source preview/editor planning is Qt-independent and uses `SourceStatusInfo.is_editable_source` to protect generated/output/external artifacts;
  - a simple PySide6 `QPlainTextEdit` source widget is available when the optional GUI runtime is present;
  - the main window now wires project-tree selection to a floating source dock and enables an external-editor action;
  - external-editor behavior remains command planning only and does not launch a process.
- Contracts preserved:
  - no `.modelspec`, `.experimentspec`, `*.simulationbuilder.json`, generated Python, notebooks, datasets, metrics, FMUs, or external artifacts were generated or edited as data artifacts;
  - generated Python/notebook artifacts are read-only by default unless detached;
  - non-Qt services and widget adapters remain importable without constructing `QApplication`;
  - opening or planning external editor access does not validate, execute, generate, or mutate artifacts;
  - no scientific runtime, units, solver, dosing, dataset, metric, or external-runtime semantics were changed.
- Validation:
  - Import-origin check:

    ```powershell
    conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"
    ```

    Exit code: `0`; `core` resolved to the current checkout.

  - Required Phase 5 command:

    ```powershell
    conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_external_editor_service.py tests/gui/test_workbench_source_status.py
    ```

    Exit code: `0`.

    Log:

    ```text
    notes/agent-runs/2026-06-29/pytest_sandbox_tests_gui_test_workbench_external_editor_service.py_tests_gui_test_workbench_source_status.py_085910.log
    ```

  - Additional import-boundary command:

    ```powershell
    conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py
    ```

    Exit code: `0`.

    Log:

    ```text
    notes/agent-runs/2026-06-29/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_090503.log
    ```

- Skipped checks:
  - no GUI event-loop launch, offscreen visual QA, manual VSCode launch, notebook rendering, or source save workflow was executed;
  - no external runtime, database, LLM, Modelica/FMU, R, or notebook validation was relevant to this phase.
- Known risks:
  - the embedded source widget is a simple text buffer/preview; persistent save/edit workflows belong to later declarative source phases;
  - the external editor action currently plans and records argv on the window property only; actual process-launching remains deferred to a platform adapter phase;
  - project-tree scans use the current registry classification and may need filtering/grouping as project size grows.
- Next phase: Phase 6 - Declarative creation dialogs for models and experiments.

---

### Phase 6 - Declarative creation dialogs for models and experiments

**Objective:** add standard-mode GUI dialogs that create `.modelspec` and `.experimentspec` sources.  
**Rationale:** the primary user workflow starts with managed DSL creation, not hand-written Python.  
**Scope:**

- model creation dialog backed by `.modelspec` draft service;
- experiment creation dialog backed by `.experimentspec` draft service;
- source preview tab;
- save-as behavior;
- immediate diagnostics.

**Editable files:** declarative draft services, dialog widgets, tests for services and source generation.  
**Read-only context files:** model-spec and experiment-spec parser/validator tests and sample specs.  
**Implementation tasks:**

- generate minimal valid sources from GUI field DTOs;
- preserve explicit units/time/state/input names;
- provide source preview before save;
- route validation through Phase 2 services.

**Contracts:** dialogs generate DSL sources only; no Python generation or execution.  
**Validation:**

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_declarative_creation.py tests/gui/test_workbench_declarative_services.py
```

**Acceptance criteria:** minimal model and experiment sources can be drafted, previewed, saved, and validated.  
**Risks and mitigations:** DSL coverage too ambitious; start with minimal valid templates and expose source editing.  
**Exclusions:** no model codegen, no execution.  
**Dependencies:** Phase 2 and Phase 5.

**Phase 6 closeout:**

- Status: completed on 2026-06-29.
- Files inspected:
  - `AGENTS.md`
  - `.github/copilot-instructions.md`
  - `.github/prompts/action-execute-roadmap-phases.prompt.md`
  - `doc/guia_operativa_agentes_pyxcybsim.md`
  - `doc/pyxcybsim_gui_workbench_meta_roadmap.md`
  - `gui/pyxcybsim_workbench/actions.py`
  - `gui/pyxcybsim_workbench/main_window.py`
  - `gui/pyxcybsim_workbench/services/modelspec_service.py`
  - `gui/pyxcybsim_workbench/services/experimentspec_service.py`
  - `gui/pyxcybsim_workbench/services/source_status.py`
  - `gui/pyxcybsim_workbench/viewmodels/diagnostics.py`
  - `gui/pyxcybsim_workbench/widgets/source_editor.py`
  - `gui/pyxcybsim_workbench/widgets/__init__.py`
  - `models/models_py/two_comp_depot.modelspec`
  - `models/models_py/simple_tmdd_hybrid.modelspec`
  - `experiments/tutorial/specchap/01_lti_fixed_dose_datasets.experimentspec`
  - representative model-spec and experiment-spec parser/validator tests
  - `tests/gui/test_workbench_declarative_services.py`
  - `tests/gui/test_workbench_import_smoke.py`
  - `tools/agent/run_tests.py`
- Files changed:
  - `gui/pyxcybsim_workbench/actions.py`
  - `gui/pyxcybsim_workbench/main_window.py`
  - `gui/pyxcybsim_workbench/services/__init__.py`
  - `gui/pyxcybsim_workbench/services/declarative_creation_service.py`
  - `gui/pyxcybsim_workbench/viewmodels/__init__.py`
  - `gui/pyxcybsim_workbench/viewmodels/declarative_creation.py`
  - `gui/pyxcybsim_workbench/widgets/__init__.py`
  - `gui/pyxcybsim_workbench/widgets/declarative_creation_dialogs.py`
  - `tests/gui/test_workbench_declarative_creation.py`
  - `tests/gui/test_workbench_declarative_services.py`
  - `tests/gui/test_workbench_import_smoke.py`
  - `doc/pyxcybsim_gui_workbench_meta_roadmap.md`
- Design decisions:
  - declarative draft generation lives in non-Qt services and remains importable without PySide6;
  - `.modelspec` and `.experimentspec` drafts are validated through the Phase 2 analysis services;
  - dialog widgets are optional PySide6 adapters with lazy Qt imports;
  - save-as behavior refuses overwrite by default and creates parent directories only when explicitly requested;
  - saved files are authoritative DSL sources, not generated Python or notebooks.
- Preserved contracts:
  - no model code generation, experiment lowering, simulation execution, notebook generation, database access, LLM integration, external runtime handling, QScintilla/WebEngine/LSP behavior, or dependency change;
  - units, time fields, state/input names, model references, and DSL diagnostics remain delegated to existing parser/validator services.
- Validation:
  - Import-origin command:

    ```powershell
    conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"
    ```

    Exit code: `0`.

  - Focused declarative creation command:

    ```powershell
    conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_declarative_creation.py tests/gui/test_workbench_declarative_services.py
    ```

    Exit code: `0`.

    Log:

    ```text
    notes/agent-runs/2026-06-29/pytest_sandbox_tests_gui_test_workbench_declarative_creation.py_tests_gui_test_workbench_declarative_services._091530.log
    ```

  - Import-boundary smoke command:

    ```powershell
    conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py
    ```

    Exit code: `0`.

    Log:

    ```text
    notes/agent-runs/2026-06-29/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_091603.log
    ```

- Skipped checks:
  - no GUI event-loop launch, offscreen visual QA, manual save dialog operation, code generation, execution, notebook validation, external runtime validation, database access, LLM provider call, or package install was relevant to this phase.
- Known risks:
  - dialogs currently expose conservative minimal fields and rely on source preview for deeper customization;
  - the embedded source preview remains a simple text widget, with persistent editing/autocomplete deferred to later declarative source phases;
  - Qt dialog behavior is wired but not interactively validated in a running desktop session.
- Next phase: Phase 7 - Declarative autocomplete Stage A/B.

---

### Phase 7 - Declarative autocomplete Stage A/B

**Objective:** provide low-risk DSL authoring support.  
**Rationale:** useful autocomplete is feasible if staged.  
**Scope:**

- static snippets;
- section/block keyword completion;
- parser-driven diagnostics on demand or debounce;
- QScintilla evaluation decision for DSL editor maturity.

**Editable files:** declarative language service, editor integration, tests.  
**Read-only context files:** parser/diagnostics modules and prompt examples.  
**Implementation tasks:** implement completion service independent of Qt; integrate if editor widget supports it.  
**Contracts:** no semantic inference in widget code; parser remains authority.  
**Validation:**

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_declarative_language_service.py
```

**Acceptance criteria:** static completions and diagnostics work without runtime execution.  
**Risks and mitigations:** editor dependency uncertainty; keep service independent.  
**Exclusions:** no full LSP, no semantic completion unless cheap.  
**Dependencies:** Phase 2 and Phase 5.

**Phase 7 closeout:**

- Status: completed on 2026-06-29.
- Files inspected:
  - `AGENTS.md`
  - `.github/copilot-instructions.md`
  - `.github/prompts/action-execute-roadmap-phases.prompt.md`
  - `doc/guia_operativa_agentes_pyxcybsim.md`
  - `doc/pyxcybsim_gui_workbench_meta_roadmap.md`
  - `gui/pyxcybsim_workbench/services/declarative_creation_service.py`
  - `gui/pyxcybsim_workbench/services/modelspec_service.py`
  - `gui/pyxcybsim_workbench/services/experimentspec_service.py`
  - `gui/pyxcybsim_workbench/services/__init__.py`
  - `gui/pyxcybsim_workbench/viewmodels/diagnostics.py`
  - `gui/pyxcybsim_workbench/viewmodels/__init__.py`
  - `gui/pyxcybsim_workbench/widgets/source_editor.py`
  - `gui/pyxcybsim_workbench/widgets/__init__.py`
  - `models/models_py/two_comp_depot.modelspec`
  - `models/models_py/simple_tmdd_hybrid.modelspec`
  - `experiments/tutorial/specchap/01_lti_fixed_dose_datasets.experimentspec`
  - model-spec and experiment-spec parser section definitions
  - `tests/gui/test_workbench_declarative_creation.py`
  - `tests/gui/test_workbench_declarative_services.py`
  - `tests/gui/test_workbench_import_smoke.py`
  - `tools/agent/run_tests.py`
- Files changed:
  - `gui/pyxcybsim_workbench/services/__init__.py`
  - `gui/pyxcybsim_workbench/services/declarative_language_service.py`
  - `gui/pyxcybsim_workbench/viewmodels/__init__.py`
  - `gui/pyxcybsim_workbench/viewmodels/declarative_language.py`
  - `gui/pyxcybsim_workbench/widgets/source_editor.py`
  - `tests/gui/test_workbench_declarative_language_service.py`
  - `tests/gui/test_workbench_import_smoke.py`
  - `doc/pyxcybsim_gui_workbench_meta_roadmap.md`
- Design decisions:
  - language assistance is a non-Qt service with DTOs for source kind, snippets, completion requests/items/responses, and diagnostic responses;
  - snippets are static and reuse the Phase 6 declarative draft renderers;
  - completions are conservative section/block keyword candidates, filtered only by source kind and current line prefix;
  - diagnostics are delegated to the Phase 2 `.modelspec` and `.experimentspec` analysis services;
  - `source_editor.py` exposes only plan/widget properties for declarative language kind and assistance availability; no popup UI, QScintilla, WebEngine, or LSP was introduced.
- Preserved contracts:
  - no Python generation, lowering, simulation execution, notebook generation, database access, LLM integration, external runtime handling, dependency change, or parser rewrite;
  - parser/validator services remain the diagnostic authority;
  - model-bound validation remains opt-in for `.experimentspec` diagnostics.
- Validation:
  - Import-origin command:

    ```powershell
    conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"
    ```

    Exit code: `0`.

  - Focused declarative language command:

    ```powershell
    conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_declarative_language_service.py
    ```

    Exit code: `0`.

    Log:

    ```text
    notes/agent-runs/2026-06-29/pytest_sandbox_tests_gui_test_workbench_declarative_language_service.py_092804.log
    ```

  - Import-boundary smoke command:

    ```powershell
    conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py
    ```

    Exit code: `0`.

    Log:

    ```text
    notes/agent-runs/2026-06-29/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_092836.log
    ```

- Skipped checks:
  - no GUI event-loop launch, interactive editor popup QA, QScintilla/WebEngine evaluation, LSP behavior, model-bound validation by default, code generation, execution, notebooks, external runtime, database, or LLM provider call was relevant to this phase.
- Known risks:
  - completions are intentionally static and do not enumerate live model symbols, imported model contracts, or full parser grammar;
  - source editor integration is a plan/property marker only; actual completion UI remains deferred;
  - static snippets follow Phase 6 minimal drafts and may need richer templates as authoring workflows mature.
- Next phase: Phase 8 - Internal `.experimentspec` execution and Monitor MVP.

---

### Phase 8 - Internal `.experimentspec` execution and Monitor MVP

**Objective:** execute valid internal `.experimentspec` sources and display artifacts.  
**Rationale:** standard declarative workflow must produce observable results.  
**Scope:**

- execution service wrapper around `run_experiment_spec_file`;
- execution state viewmodel;
- diagnostics/log panel;
- result artifact indexing;
- dataset/metrics/summaries table viewers.

**Editable files:** execution service, result viewmodels, monitor widgets, tests.  
**Read-only context files:** `core/scenarios/experiment_specs/execution.py`, dataset/metric/summary tests.  
**Implementation tasks:** run only explicit user execution; capture result metadata; classify failures.  
**Contracts:** no GUI computation of metrics/datasets; no external runtime unless explicitly supported later.  
**Validation:**

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_execution_service.py tests/gui/test_workbench_result_artifacts.py
```

**Acceptance criteria:** valid internal experiment produces indexed result artifacts; invalid source shows diagnostics.  
**Risks and mitigations:** execution can be slow; start with minimal sandbox specs.  
**Exclusions:** no external Modelica/FMU real-runtime; no plot builder yet.  
**Dependencies:** Phase 2 and Phase 4.

**Implementation status:** completed on 2026-06-29.

- Files inspected:
  - `AGENTS.md`
  - `.github/copilot-instructions.md`
  - `.github/prompts/action-execute-roadmap-phases.prompt.md`
  - `doc/guia_operativa_agentes_pyxcybsim.md`
  - `doc/pyxcybsim_gui_workbench_meta_roadmap.md`
  - `gui/pyxcybsim_workbench/services/__init__.py`
  - `gui/pyxcybsim_workbench/services/declarative_language_service.py`
  - `gui/pyxcybsim_workbench/services/experimentspec_service.py`
  - `gui/pyxcybsim_workbench/viewmodels/__init__.py`
  - `gui/pyxcybsim_workbench/viewmodels/diagnostics.py`
  - `gui/pyxcybsim_workbench/widgets/__init__.py`
  - `gui/pyxcybsim_workbench/widgets/monitor_workspace.py`
  - `gui/pyxcybsim_workbench/widgets/source_editor.py`
  - `gui/pyxcybsim_workbench/main_window.py`
  - `core/scenarios/experiment_specs/execution.py`
  - `core/scenarios/experiment_specs/datasets.py`
  - `core/scenarios/experiment_specs/metrics.py`
  - `core/scenarios/experiment_specs/summaries.py`
  - `tests/test_experiment_spec_execution.py`
  - `tests/test_experiment_spec_datasets.py`
  - `tests/test_experiment_spec_external_parser.py`
  - `tests/gui/test_workbench_import_smoke.py`
- Files changed:
  - `gui/pyxcybsim_workbench/services/__init__.py`
  - `gui/pyxcybsim_workbench/services/experiment_execution_service.py`
  - `gui/pyxcybsim_workbench/services/result_artifact_service.py`
  - `gui/pyxcybsim_workbench/viewmodels/__init__.py`
  - `gui/pyxcybsim_workbench/viewmodels/diagnostics.py`
  - `gui/pyxcybsim_workbench/viewmodels/execution.py`
  - `gui/pyxcybsim_workbench/viewmodels/results.py`
  - `gui/pyxcybsim_workbench/widgets/__init__.py`
  - `gui/pyxcybsim_workbench/widgets/monitor_workspace.py`
  - `tests/gui/test_workbench_execution_service.py`
  - `tests/gui/test_workbench_result_artifacts.py`
  - `tests/gui/test_workbench_import_smoke.py`
  - `doc/pyxcybsim_gui_workbench_meta_roadmap.md`
- Design decisions:
  - internal experiment execution is exposed through an explicit non-Qt service request/result boundary;
  - the service performs path preflight, static analysis, external-source blocking, model-bound analysis, and then delegates to `run_experiment_spec_file`;
  - external `.experimentspec` sources are classified as out of scope for this phase before internal execution is attempted;
  - result, dataset, metric, and summary artifacts are indexed from the in-memory core `ExperimentRunResult` without recomputing simulation, datasets, metrics, or summaries;
  - the Monitor receives a minimal Qt-independent plan with status and artifact counts; rich tables, plots, job control, cancellation, background execution, and artifact export remain deferred.
- Preserved contracts:
  - `.experimentspec` remains the authoritative experiment source;
  - parser, validation, model-binding, lowering, execution, dataset, metric, and summary semantics remain owned by `core/scenarios/experiment_specs/*`;
  - no GUI-side scientific computation, unit conversion, solver policy, dose/event interpretation, dataset column definition, metric definition, summary definition, external runtime handling, notebook generation, Python runner generation, database integration, LLM integration, dependency change, or generated artifact edit was introduced.
- Validation:
  - Import-origin command:

    ```powershell
    conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); origin=None if spec is None else Path(spec.origin).resolve(); print('repo_root=', root); print('core_origin=', origin); raise SystemExit(0 if origin is not None and str(origin).startswith(str(root)) else 1)"
    ```

    Exit code: `0`.

  - Focused execution/result command:

    ```powershell
    conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_execution_service.py tests/gui/test_workbench_result_artifacts.py
    ```

    Exit code: `0`.

    Log:

    ```text
    notes/agent-runs/2026-06-29/pytest_sandbox_tests_gui_test_workbench_execution_service.py_tests_gui_test_workbench_result_artifacts.py_094627.log
    ```

  - Import-boundary smoke command:

    ```powershell
    conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py
    ```

    Exit code: `0`.

    Log:

    ```text
    notes/agent-runs/2026-06-29/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_094658.log
    ```

  - Resolved validation note:

    ```text
    notes/agent-runs/2026-06-29/pytest_sandbox_tests_gui_test_workbench_execution_service.py_tests_gui_test_workbench_result_artifacts.py_094526.log
    ```

    This initial run exited with wrapper `EXIT_CODE=1` because a new test expected a validation classification for a deliberately incomplete spec; the source layer correctly reported the missing sections as parse diagnostics. The test expectation was narrowed to the parser/validator boundary and the final run passed.

- Skipped checks:
  - no GUI event-loop launch, rich table rendering, plot QA, background job/cancellation behavior, generated Python, notebook generation, external Modelica/FMU runtime, database, or LLM provider call was relevant to this phase.
- Known risks:
  - execution is synchronous and intentionally minimal; long-running execution, cancellation, progress, and job history require a later execution-manager phase;
  - Monitor output is metadata/count oriented only; table viewers and plot builders remain deferred;
  - external experiment execution is explicitly blocked until the external runtime/builder phases define fake-first and real-runtime evidence handling.
- Next phase: Phase 9 - Model generation workflow.

---

### Phase 9 - Model generation workflow

**Objective:** expose `.modelspec -> generated Python model` safely.  
**Rationale:** model generation is part of the declarative standard path.  
**Scope:**

- generation service using existing generator/tooling;
- stale/missing generated status;
- generated module read-only preview;
- advanced detach action.

**Editable files:** model generation service, source status tests, generated preview widget.  
**Read-only context files:** `tools/agent/generate_model_from_spec.py`, `scripts/modelspec_generate.py`, model-spec tests.  
**Implementation tasks:** avoid manual generated-module edits; record provenance.  
**Contracts:** `.modelspec` remains source of truth; generated module is derived.  
**Validation:**

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_model_generation_service.py tests/gui/test_workbench_source_status.py
```

**Acceptance criteria:** generation plan and write path are explicit; existing output is protected unless overwrite is explicit.  
**Risks and mitigations:** generator side effects; use dry-run/planning tests first.  
**Exclusions:** no model scientific changes.  
**Dependencies:** Phase 2 and Phase 5.

**Implementation status:** completed on 2026-06-29.

- Files inspected:
  - `AGENTS.md`
  - `.github/copilot-instructions.md`
  - `.github/prompts/action-execute-roadmap-phases.prompt.md`
  - `doc/guia_operativa_agentes_pyxcybsim.md`
  - `doc/pyxcybsim_gui_workbench_meta_roadmap.md`
  - `tools/agent/generate_model_from_spec.py`
  - `scripts/modelspec_generate.py`
  - `core/models_py/specs/codegen.py`
  - `models/models_py/two_comp_depot.modelspec`
  - `models/models_py/simple_tmdd_hybrid.modelspec`
  - `gui/pyxcybsim_workbench/services/__init__.py`
  - `gui/pyxcybsim_workbench/services/artifact_registry.py`
  - `gui/pyxcybsim_workbench/services/modelspec_service.py`
  - `gui/pyxcybsim_workbench/services/source_status.py`
  - `gui/pyxcybsim_workbench/viewmodels/__init__.py`
  - `gui/pyxcybsim_workbench/viewmodels/diagnostics.py`
  - `gui/pyxcybsim_workbench/widgets/source_editor.py`
  - `tests/test_model_spec_codegen.py`
  - `tests/gui/test_workbench_source_status.py`
  - `tests/gui/test_workbench_import_smoke.py`
- Files changed:
  - `gui/pyxcybsim_workbench/services/__init__.py`
  - `gui/pyxcybsim_workbench/services/model_generation_service.py`
  - `gui/pyxcybsim_workbench/viewmodels/__init__.py`
  - `gui/pyxcybsim_workbench/viewmodels/diagnostics.py`
  - `gui/pyxcybsim_workbench/viewmodels/model_generation.py`
  - `gui/pyxcybsim_workbench/widgets/source_editor.py`
  - `tests/gui/test_workbench_model_generation_service.py`
  - `tests/gui/test_workbench_source_status.py`
  - `tests/gui/test_workbench_import_smoke.py`
  - `doc/pyxcybsim_gui_workbench_meta_roadmap.md`
- Design decisions:
  - model generation is exposed through Qt-independent request/plan/result DTOs;
  - `plan_model_generation` performs source preflight, reuses Phase 2 `.modelspec` analysis, and delegates codegen preflight to `scripts.modelspec_generate` with `--dry-run true`;
  - `generate_model_from_spec` writes only after an explicit service call and blocks existing generated modules unless `overwrite=True`;
  - tests write generated modules only under temporary `output_dir` folders, not into repository model packages;
  - the implementation follows the actual generator contract: generated model modules are written under `models/models_py/` by default, even where older roadmap wording mentioned `core/models_py/specs/`;
  - source-editor plans now expose minimal generation metadata for `.modelspec` sources and generated-origin metadata for protected generated modules.
- Preserved contracts:
  - `.modelspec` remains the authoritative editable source;
  - parser, validation, lowering, codegen, and generated module write semantics remain owned by `core/models_py/specs/*`, `scripts/modelspec_generate.py`, and `tools/agent/generate_model_from_spec.py`;
  - generated modules are not imported, executed, hand-edited, or package-registered by GUI services;
  - no experiment execution, notebooks, external runtime, database, LLM, plot builder, dependency change, or scientific model behavior change was introduced.
- Validation:
  - Import-origin command:

    ```powershell
    conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); origin=None if spec is None else Path(spec.origin).resolve(); print('repo_root=', root); print('core_origin=', origin); raise SystemExit(0 if origin is not None and str(origin).startswith(str(root)) else 1)"
    ```

    Exit code: `0`.

  - Focused model-generation/source-status command:

    ```powershell
    conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_model_generation_service.py tests/gui/test_workbench_source_status.py
    ```

    Exit code: `0`.

    Log:

    ```text
    notes/agent-runs/2026-06-29/pytest_sandbox_tests_gui_test_workbench_model_generation_service.py_tests_gui_test_workbench_source_status.py_101137.log
    ```

  - Import-boundary smoke command:

    ```powershell
    conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py
    ```

    Exit code: `0`.

    Log:

    ```text
    notes/agent-runs/2026-06-29/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_101210.log
    ```

- Skipped checks:
  - no repository model generation, generated-module import/build, GUI event-loop launch, notebook generation/execution, experiment runner generation, external runtime, database, or LLM provider call was relevant to this phase.
- Known risks:
  - the service infers the planned generated module path using the same snake-case convention as current codegen; if the core generator later exposes a public resolver, the GUI service should switch to it;
  - source-editor integration is metadata-only; no generate button, overwrite dialog, or detached-copy workflow is implemented yet;
  - generated module package registration remains outside this phase, matching the existing codegen contract.
- Next phase: Phase 10 - Experiment runner and notebook generation workflow.

---

### Phase 10 - Experiment runner and notebook generation workflow

**Objective:** expose `.experimentspec -> generated runner -> notebook scaffold` safely.  
**Rationale:** existing scripts already support reproducible runner and notebook scaffolds.  
**Scope:**

- service wrappers around `scripts/experimentspec_generate.py`, `experimentspec_generate_real_driver.py`, and `experimentspec_py_to_notebook.py`;
- generated runner read-only in standard mode;
- generated notebook external-open workflow;
- detach generated notebook before direct user editing.

**Editable files:** experiment generation service, notebook service, tests.  
**Read-only context files:** scripts and tests for experiment generation and notebook generation.  
**Implementation tasks:** preserve no-import/no-execute generation contract; expose internal versus external-real modes.  
**Contracts:** generation is not execution; notebooks must be validated through canonical wrappers when executed.  
**Validation:**

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_experiment_generation_service.py tests/gui/test_workbench_notebook_generation_service.py
```

**Acceptance criteria:** runner/notebook generation is planned or written explicitly; generated files carry provenance.  
**Risks and mitigations:** notebook scope explosion; external VSCode remains the default editor.  
**Exclusions:** no embedded notebook editor.  
**Dependencies:** Phase 2, Phase 5, and Phase 8.

**Implementation status:** completed on 2026-06-29.

- Files inspected:
  - `AGENTS.md`
  - `.github/copilot-instructions.md`
  - `.github/prompts/action-execute-roadmap-phases.prompt.md`
  - `doc/guia_operativa_agentes_pyxcybsim.md`
  - `doc/pyxcybsim_gui_workbench_meta_roadmap.md`
  - `scripts/experimentspec_generate.py`
  - `scripts/experimentspec_generate_real_driver.py`
  - `scripts/experimentspec_py_to_notebook.py`
  - `gui/pyxcybsim_workbench/services/__init__.py`
  - `gui/pyxcybsim_workbench/services/experimentspec_service.py`
  - `gui/pyxcybsim_workbench/services/model_generation_service.py`
  - `gui/pyxcybsim_workbench/services/source_status.py`
  - `gui/pyxcybsim_workbench/viewmodels/__init__.py`
  - `gui/pyxcybsim_workbench/viewmodels/diagnostics.py`
  - `gui/pyxcybsim_workbench/widgets/source_editor.py`
  - `tests/test_experimentspec_generate_script.py`
  - `tests/test_experimentspec_generate_real_driver_script.py`
  - `tests/test_experimentspec_py_to_notebook_script.py`
  - `tests/test_experimentspec_tooling_external.py`
  - `tests/gui/test_workbench_source_status.py`
  - `tests/gui/test_workbench_import_smoke.py`
- Files changed:
  - `gui/pyxcybsim_workbench/services/__init__.py`
  - `gui/pyxcybsim_workbench/services/experiment_generation_service.py`
  - `gui/pyxcybsim_workbench/services/notebook_generation_service.py`
  - `gui/pyxcybsim_workbench/viewmodels/__init__.py`
  - `gui/pyxcybsim_workbench/viewmodels/experiment_generation.py`
  - `gui/pyxcybsim_workbench/widgets/source_editor.py`
  - `tests/gui/test_workbench_experiment_generation_service.py`
  - `tests/gui/test_workbench_notebook_generation_service.py`
  - `tests/gui/test_workbench_source_status.py`
  - `tests/gui/test_workbench_import_smoke.py`
  - `doc/pyxcybsim_gui_workbench_meta_roadmap.md`
- Design decisions:
  - experiment runner, external real-driver, and notebook generation share Qt-independent generation DTOs for request, plan, result, artifact status, overwrite policy, and provenance;
  - planning delegates to existing scripts with `--dry-run` and never imports generated runners, executes experiments, or executes notebooks;
  - writing delegates to existing scripts and blocks existing outputs unless `overwrite=True`;
  - external real-driver generation is exposed through an explicit `ExperimentRunnerKind.EXTERNAL_REAL_DRIVER` route and is blocked for internal `.experimentspec` sources;
  - source-editor plans now expose separate properties for experiment runner generation and notebook generation, distinct from `.modelspec` model generation.
- Preserved contracts:
  - `.experimentspec` remains the authoritative editable experiment source;
  - runner, external real-driver, and notebook source generation remain owned by `scripts/experimentspec_generate.py`, `scripts/experimentspec_generate_real_driver.py`, and `scripts/experimentspec_py_to_notebook.py`;
  - generated runners and notebooks are not imported, executed, hand-edited, or converted into authoritative sources by GUI services;
  - no experiment execution, notebook execution, model generation, simulation-builder generation, external runtime execution, database integration, LLM integration, dependency change, or scientific behavior change was introduced.
- Validation:
  - Import-origin command:

    ```powershell
    conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); origin=None if spec is None else Path(spec.origin).resolve(); print('repo_root=', root); print('core_origin=', origin); raise SystemExit(0 if origin is not None and str(origin).startswith(str(root)) else 1)"
    ```

    Exit code: `0`.

  - Focused experiment-generation/notebook/source-status command:

    ```powershell
    conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_experiment_generation_service.py tests/gui/test_workbench_notebook_generation_service.py tests/gui/test_workbench_source_status.py
    ```

    Exit code: `0`.

    Log:

    ```text
    notes/agent-runs/2026-06-29/pytest_sandbox_tests_gui_test_workbench_experiment_generation_service.py_tests_gui_test_workbench_notebook_gen_102731.log
    ```

  - Import-boundary smoke command:

    ```powershell
    conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py
    ```

    Exit code: `0`.

    Log:

    ```text
    notes/agent-runs/2026-06-29/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_102810.log
    ```

- Skipped checks:
  - no generated runner execution, notebook execution, GUI event-loop launch, external runtime preflight, database, LLM provider, or repository-local generated artifact write was relevant to this phase.
- Known risks:
  - generated notebook scaffolds are structurally validated by service tests but not executed in this phase;
  - UI integration remains metadata-only; no generate button, overwrite dialog, detached-copy workflow, or external VSCode launch was added here;
  - external real-driver generation is exposed as file generation only; real OpenModelica/FMU runtime evidence remains a later explicit runtime/preflight workflow.
- Next phase: Phase 11 - Internal simulation-builder script generation.

---

### Phase 11 - Internal simulation-builder script generation

**Objective:** generate Python from `*.simulationbuilder.json` for internal model workflows.  
**Rationale:** advanced users need GUI access to execution layers without Python or `.experimentspec`.  
**Scope:**

- basic simulation;
- simulation engines;
- sweeps/runners;
- dosing/datasets;
- standard Study API;
- deterministic Python generation;
- generated script preview and external-open workflow.

**Editable files:** simulation builder service, internal script generation templates/helpers, tests.  
**Read-only context files:** engines, runners, sweeps, datasets, study API tests.  
**Implementation tasks:** bind each builder kind to existing APIs; generate scripts without executing.  
**Contracts:** builder JSON remains source; generated Python is derived; no scientific semantics in templates beyond explicit API calls.  
**Validation:**

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_internal_simulation_builder_generation.py
```

**Acceptance criteria:** representative builder JSON artifacts generate deterministic Python for each internal category.  
**Risks and mitigations:** API coverage uneven; implement one category at a time behind explicit builder kind.  
**Exclusions:** no external OM/FMU; no actual execution unless a separate execution service phase adds it.  
**Dependencies:** Phase 3 and Phase 5.

**Implementation status:** completed on 2026-06-29.

- Files inspected:
  - `AGENTS.md`
  - `.github/copilot-instructions.md`
  - `.github/prompts/action-execute-roadmap-phases.prompt.md`
  - `doc/guia_operativa_agentes_pyxcybsim.md`
  - `doc/pyxcybsim_gui_workbench_meta_roadmap.md`
  - `gui/pyxcybsim_workbench/services/simulation_builder_schema.py`
  - `gui/pyxcybsim_workbench/services/simulation_builder_service.py`
  - `gui/pyxcybsim_workbench/services/script_generation_service.py`
  - `gui/pyxcybsim_workbench/services/source_status.py`
  - `gui/pyxcybsim_workbench/widgets/source_editor.py`
  - `gui/pyxcybsim_workbench/services/model_generation_service.py`
  - `gui/pyxcybsim_workbench/services/experiment_generation_service.py`
  - `gui/pyxcybsim_workbench/services/notebook_generation_service.py`
  - `core/scenarios/engines/simulation_manager.py`
  - `core/scenarios/engines/simulation_manager_nl.py`
  - `core/scenarios/runners.py`
  - `core/scenarios/sweeps.py`
  - `core/scenarios/datasets.py`
  - `core/scenarios/study_api.py`
  - `core/scenarios/study_compile.py`
  - `tests/gui/test_workbench_simulation_builder_schema.py`
  - `tests/gui/test_workbench_simulation_builder_generation_plan.py`
  - `tests/gui/test_workbench_source_status.py`
  - `tests/gui/test_workbench_import_smoke.py`
- Files changed:
  - `gui/pyxcybsim_workbench/services/__init__.py`
  - `gui/pyxcybsim_workbench/services/simulation_builder_generation_service.py`
  - `gui/pyxcybsim_workbench/services/simulation_builder_schema.py`
  - `gui/pyxcybsim_workbench/services/source_status.py`
  - `gui/pyxcybsim_workbench/viewmodels/__init__.py`
  - `gui/pyxcybsim_workbench/viewmodels/simulation_builder_generation.py`
  - `gui/pyxcybsim_workbench/widgets/source_editor.py`
  - `tests/gui/test_workbench_internal_simulation_builder_generation.py`
  - `tests/gui/test_workbench_simulation_builder_schema.py`
  - `tests/gui/test_workbench_source_status.py`
  - `tests/gui/test_workbench_import_smoke.py`
  - `doc/pyxcybsim_gui_workbench_meta_roadmap.md`
- Design decisions:
  - generation is implemented as a Qt-independent service over the existing builder schema and Phase 3 path-planning service;
  - five internal builder kinds render deterministic Python API-call scripts for basic simulation, simulation engines, sweeps/runners, dosing/datasets, and standard Study API;
  - planning returns script preview/provenance and never writes by default;
  - writing is explicit and blocks existing scripts unless `overwrite=True`;
  - external OM/FMU builders are explicitly blocked by the internal generation service;
  - source-status inference can identify generated builder scripts declared by adjacent builder JSON files even when the script stem differs from the builder stem.
- Preserved contracts:
  - `*.simulationbuilder.json` remains the authoritative editable source;
  - generated scripts are derived artifacts and are read-only by default in source-editor planning;
  - services do not import generated scripts, execute simulations, execute notebooks, launch platforms, call external runtimes, or reinterpret scientific semantics beyond explicit core API-call templates;
  - no `.modelspec`, `.experimentspec`, model generation, experiment runner generation, notebook generation, database, LLM, or dependency change was introduced.
- Validation:
  - Import-origin command:

    ```powershell
    conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); origin=None if spec is None else Path(spec.origin).resolve(); print('repo_root=', root); print('core_origin=', origin); raise SystemExit(0 if origin is not None and str(origin).startswith(str(root)) else 1)"
    ```

    Exit code: `0`.

  - Focused internal-builder/source-status command:

    ```powershell
    conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_internal_simulation_builder_generation.py tests/gui/test_workbench_simulation_builder_schema.py tests/gui/test_workbench_source_status.py
    ```

    Exit code: `0`.

    Log:

    ```text
    notes/agent-runs/2026-06-29/pytest_sandbox_tests_gui_test_workbench_internal_simulation_builder_generation.py_tests_gui_test_workbench_sim_104232.log
    ```

  - Import-boundary smoke command:

    ```powershell
    conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py
    ```

    Exit code: `0`.

    Log:

    ```text
    notes/agent-runs/2026-06-29/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_104311.log
    ```

- Skipped checks:
  - no generated script execution, notebook generation/execution, GUI event-loop launch, external OM/FMU runtime preflight, database, or LLM provider call was relevant to this phase.
- Known risks:
  - generated scripts are conservative scaffolds over current core APIs; richer unit-aware builders and model-spec/model-id resolution remain later work;
  - source-status builder provenance inference is intentionally local/static and does not scan the full repository for every Python file;
  - UI integration remains metadata-only until Phase 12 adds actual builder widgets and actions.
- Next phase: Phase 12 - Simulation-builder widgets for internal workflows.

---

### Phase 12 - Simulation-builder widgets for internal workflows

**Objective:** add dockable/floating GUI widgets for internal builder categories.  
**Rationale:** once services exist, the GUI can expose no-code configuration.  
**Scope:**

- Basic Simulation widget;
- Simulation Engines widget;
- Sweeps/Monte Carlo widget;
- Dosing Events and Datasets widget;
- Standard Studies widget;
- save/load `*.simulationbuilder.json`;
- generate script/notebook actions.

**Editable files:** simulation builder widgets, viewmodels, tests where practical.  
**Read-only context files:** Phase 11 services.  
**Implementation tasks:** bind controls to DTOs; support floating/docking; source preview for builder JSON.  
**Contracts:** widgets call services only; generated Python is not authoritative.  
**Validation:**

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_simulation_builder_schema.py tests/gui/test_workbench_internal_simulation_builder_generation.py
```

**Acceptance criteria:** widgets can create/update builder JSON and request script generation.  
**Risks and mitigations:** UI complexity; start with compact forms and stable dimensions.  
**Exclusions:** no custom scientific execution code.  
**Dependencies:** Phase 11 and Phase 4.

**Implementation status:** completed on 2026-06-29.

- Files inspected:
  - `AGENTS.md`
  - `.github/copilot-instructions.md`
  - `.github/prompts/action-execute-roadmap-phases.prompt.md`
  - `doc/guia_operativa_agentes_pyxcybsim.md`
  - `doc/pyxcybsim_gui_workbench_meta_roadmap.md`
  - `gui/pyxcybsim_workbench/app.py`
  - `gui/pyxcybsim_workbench/main_window.py`
  - `gui/pyxcybsim_workbench/docking.py`
  - `gui/pyxcybsim_workbench/services/simulation_builder_generation_service.py`
  - `gui/pyxcybsim_workbench/services/simulation_builder_schema.py`
  - `gui/pyxcybsim_workbench/viewmodels/simulation_builder_generation.py`
  - `gui/pyxcybsim_workbench/widgets/__init__.py`
  - `gui/pyxcybsim_workbench/widgets/declarative_creation_dialogs.py`
  - `gui/pyxcybsim_workbench/widgets/experiment_workspace.py`
  - `gui/pyxcybsim_workbench/widgets/model_workspace.py`
  - `tests/gui/test_workbench_import_smoke.py`
- Files changed:
  - `gui/pyxcybsim_workbench/viewmodels/__init__.py`
  - `gui/pyxcybsim_workbench/viewmodels/simulation_builder_widgets.py`
  - `gui/pyxcybsim_workbench/widgets/__init__.py`
  - `gui/pyxcybsim_workbench/widgets/experiment_workspace.py`
  - `gui/pyxcybsim_workbench/widgets/model_workspace.py`
  - `gui/pyxcybsim_workbench/widgets/simulation_builder_widgets.py`
  - `tests/gui/test_workbench_import_smoke.py`
  - `tests/gui/test_workbench_simulation_builder_widgets.py`
  - `doc/pyxcybsim_gui_workbench_meta_roadmap.md`
- Design decisions:
  - Phase 12 adds a Qt-independent widget plan layer for drafting internal builder JSON, validating it through the existing schema, and surfacing Phase 11 generation status;
  - optional PySide6 widgets are thin adapters over the non-Qt plan and Phase 11 generation services;
  - Experiment Workspace exposes a compact Simulation Builders placeholder because internal builders are most naturally used while configuring experiments and execution workflows;
  - Model Workspace exposes only an availability property for now to avoid duplicating the same compact builder surface.
- Preserved contracts:
  - `*.simulationbuilder.json` remains the authoritative editable source;
  - generated Python remains derived/read-only and is only requested through Phase 11 services;
  - widgets do not execute simulations, import generated scripts, generate notebooks, launch platforms, add dependencies, or implement external OM/FMU behavior.
- Validation:
  - Import-origin command:

    ```powershell
    conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); origin=None if spec is None else Path(spec.origin).resolve(); print('repo_root=', root); print('core_origin=', origin); raise SystemExit(0 if origin is not None and str(origin).startswith(str(root)) else 1)"
    ```

    Exit code: `0`.

  - Focused Phase 12 command:

    ```powershell
    conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_simulation_builder_widgets.py tests/gui/test_workbench_simulation_builder_schema.py tests/gui/test_workbench_internal_simulation_builder_generation.py tests/gui/test_workbench_source_status.py
    ```

    Exit code: `0`.

    Log:

    ```text
    notes/agent-runs/2026-06-29/pytest_sandbox_tests_gui_test_workbench_simulation_builder_widgets.py_tests_gui_test_workbench_simulation_buil_110402.log
    ```

  - Import-boundary smoke command:

    ```powershell
    conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py
    ```

    Exit code: `0`.

    Log:

    ```text
    notes/agent-runs/2026-06-29/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_110431.log
    ```

- Skipped checks:
  - no Qt event-loop launch, generated script execution, simulation execution, notebook generation/execution, external runtime preflight, database, or LLM provider call was relevant to this phase.
- Known risks:
  - widgets are compact adapters with stable properties rather than a full polished builder workbench;
  - save/load is represented through deterministic JSON text and source paths, but full file dialogs and overwrite UX remain intentionally minimal;
  - generated-script write is reachable only through the widget adapter/service path and still requires source-path context.
- Next phase: Phase 13 - External OM/FMU builder services and widgets.

---

### Phase 13 - External OM/FMU builder services and widgets

**Objective:** provide advanced no-code access to external Modelica/FMU layers without `.experimentspec`.  
**Rationale:** external models require explicit runtime boundaries and request objects such as `OMSimulationRequest`.  
**Scope:**

- external OM builder service;
- external FMU builder service;
- optional split widgets for OM and FMU;
- request preview;
- fake-first/real-runtime status;
- preflight action;
- optional OMEdit open action.

**Editable files:** external simulation builder service, external runtime service, OMEdit service, external model panel/widget tests.  
**Read-only context files:** `core/models_mo/*`, external tests, `tools/agent/preflight_runtime.py`.  
**Implementation tasks:** generate Python requests without executing; expose preflight; classify runtime evidence.  
**Contracts:** opening OMEdit is not validation; real runtime requires preflight; fake-first evidence is labelled.  
**Validation:**

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_external_simulation_builder.py tests/gui/test_workbench_external_runtime_service.py
```

For real runtime only when explicitly requested and preflight passes:

```powershell
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
```

**Acceptance criteria:** OM/FMU builder JSON can generate explicit request-oriented scripts; runtime status is visible.  
**Risks and mitigations:** external runtime fragility; separate fake-first, skipped, and real evidence.  
**Exclusions:** no hidden direct OpenModelica/FMU execution from widgets.  
**Dependencies:** Phase 3, Phase 5, and Phase 11.

**Phase 13 implementation closeout (2026-06-29):**

- Status: completed.
- Files inspected:
  - `AGENTS.md`
  - `.github/copilot-instructions.md`
  - `doc/guia_operativa_agentes_pyxcybsim.md`
  - `.github/prompts/action-execute-roadmap-phases.prompt.md`
  - `doc/pyxcybsim_gui_workbench_meta_roadmap.md`
  - `gui/pyxcybsim_workbench/services/simulation_builder_schema.py`
  - `gui/pyxcybsim_workbench/services/simulation_builder_service.py`
  - `gui/pyxcybsim_workbench/services/simulation_builder_generation_service.py`
  - `gui/pyxcybsim_workbench/services/script_generation_service.py`
  - `gui/pyxcybsim_workbench/viewmodels/simulation_builder_generation.py`
  - `gui/pyxcybsim_workbench/viewmodels/simulation_builder_widgets.py`
  - `gui/pyxcybsim_workbench/widgets/simulation_builder_widgets.py`
  - `gui/pyxcybsim_workbench/widgets/source_editor.py`
  - `gui/pyxcybsim_workbench/widgets/experiment_workspace.py`
  - `core/models_mo/om_runtime.py`
  - `core/models_mo/fmu_runtime.py`
  - `core/models_mo/external_runner.py`
  - `tools/agent/preflight_runtime.py`
  - `tests/test_om_runtime.py`
  - `tests/test_fmu_runtime.py`
  - `tests/test_external_runner.py`
  - `tests/test_om_external_runner.py`
  - existing GUI tests under `tests/gui/`.
- Files changed:
  - `gui/pyxcybsim_workbench/services/external_simulation_builder_service.py`
  - `gui/pyxcybsim_workbench/services/external_runtime_service.py`
  - `gui/pyxcybsim_workbench/services/omedit_service.py`
  - `gui/pyxcybsim_workbench/services/__init__.py`
  - `gui/pyxcybsim_workbench/viewmodels/external_simulation_builder.py`
  - `gui/pyxcybsim_workbench/viewmodels/__init__.py`
  - `gui/pyxcybsim_workbench/widgets/external_simulation_builder_widgets.py`
  - `gui/pyxcybsim_workbench/widgets/__init__.py`
  - `gui/pyxcybsim_workbench/widgets/experiment_workspace.py`
  - `gui/pyxcybsim_workbench/widgets/source_editor.py`
  - `tests/gui/test_workbench_external_simulation_builder.py`
  - `tests/gui/test_workbench_external_runtime_service.py`
  - `tests/gui/test_workbench_source_status.py`
  - `tests/gui/test_workbench_import_smoke.py`
  - `doc/pyxcybsim_gui_workbench_meta_roadmap.md`
- Implementation summary:
  - added Qt-independent external-builder DTOs for OM/FMU request previews, evidence status, generation plans/results, and widget plans;
  - added deterministic draft JSON generation for `external_om` and `external_fmu` builders;
  - added safe planning/writing services for request-oriented generated Python scripts that construct `OMSimulationRequest` or `FMUSimulationRequest` but do not execute external runtimes;
  - added preflight command planning and OMEdit command planning services without process launch;
  - added optional PySide6 widget adapters and Experiment Workspace entry point while preserving non-Qt import boundaries;
  - extended source-editor planning with an explicit external-builder generation flag.
- Preserved contracts:
  - `*.simulationbuilder.json` remains the authoritative source;
  - generated Python remains derived and protected unless overwrite is explicit;
  - no OpenModelica/FMU runtime, generated script, notebook, database, LLM, plot, or OMEdit process is executed by the services/widgets/tests;
  - fake-first, preflight-planned, skipped, and real-runtime-required evidence labels remain explicit;
  - non-Qt services and viewmodels import without PySide6.
- Validation:
  - import-origin check:

    ```powershell
    conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"
    ```

    Exit code: 0. `core` resolved to the current checkout.
  - first focused validation attempt failed because the external widget plan kept the default `external_om` kind when reading an existing FMU source. Classified as a Phase 13 implementation bug and fixed in `build_external_simulation_builder_widget_plan(...)`.
  - focused validation after fix:

    ```powershell
    conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_external_simulation_builder.py tests/gui/test_workbench_external_runtime_service.py tests/gui/test_workbench_simulation_builder_schema.py tests/gui/test_workbench_source_status.py
    ```

    Exit code: 0. Log: `notes/agent-runs/2026-06-29/pytest_sandbox_tests_gui_test_workbench_external_simulation_builder.py_tests_gui_test_workbench_external_runti_135721.log`.
  - import-boundary smoke:

    ```powershell
    conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py
    ```

    Exit code: 0. Log: `notes/agent-runs/2026-06-29/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_135752.log`.
  - whitespace check:

    ```powershell
    git diff --check
    ```

    Exit code: 0.
- Skipped checks:
  - no real `preflight_runtime.py modelica fmu`, OpenModelica/FMU simulation, generated script execution, notebook generation/execution, database, LLM provider call, or Qt event-loop launch was run, by phase contract.
- Known risks:
  - generated scripts are request-oriented and intentionally conservative; richer external batch/study generation remains future work;
  - OMEdit integration is command planning only, not platform launch management;
  - widgets are compact adapters with stable properties, not the final polished external-model workbench.
- Next phase: Phase 14 - Plot builder and monitor visualizations.

---

### Phase 14 - Plot builder and monitor visualizations

**Objective:** provide reproducible visual inspection of result artifacts.  
**Rationale:** Monitor should help inspect results without becoming a computation engine.  
**Scope:**

- long dataset plot recipes;
- group-by metadata;
- compare cohorts/arms/regimens;
- export figures;
- optional insertion of plot code into detached notebooks.

**Editable files:** plot service, dataset service, plot viewer, tests.  
**Read-only context files:** dataset/export modules and tests.  
**Implementation tasks:** create recipe objects; render through existing plotting stack; save recipes as user-owned artifacts if useful.  
**Contracts:** no GUI-only metrics; plots derive from stored result artifacts.  
**Validation:**

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_plot_service.py
```

**Acceptance criteria:** plots are reproducible from datasets and recipes.  
**Risks and mitigations:** plotting backend issues; keep service tests headless.  
**Exclusions:** no statistical/model inference.  
**Dependencies:** Phase 8.

**Phase 14 implementation closeout (2026-06-29):**

- Status: completed.
- Files inspected:
  - `AGENTS.md`
  - `.github/copilot-instructions.md`
  - `doc/guia_operativa_agentes_pyxcybsim.md`
  - `.github/prompts/action-execute-roadmap-phases.prompt.md`
  - `doc/pyxcybsim_gui_workbench_meta_roadmap.md`
  - `gui/pyxcybsim_workbench/services/result_artifact_service.py`
  - `gui/pyxcybsim_workbench/viewmodels/results.py`
  - `gui/pyxcybsim_workbench/widgets/monitor_workspace.py`
  - `gui/pyxcybsim_workbench/services/__init__.py`
  - `gui/pyxcybsim_workbench/viewmodels/__init__.py`
  - `gui/pyxcybsim_workbench/widgets/__init__.py`
  - `core/scenarios/datasets.py`
  - `tests/gui/test_workbench_result_artifacts.py`
  - `tests/gui/test_workbench_import_smoke.py`
  - existing GUI Monitor/result tests under `tests/gui/`.
- Files changed:
  - `gui/pyxcybsim_workbench/services/plot_service.py`
  - `gui/pyxcybsim_workbench/services/result_artifact_service.py`
  - `gui/pyxcybsim_workbench/services/__init__.py`
  - `gui/pyxcybsim_workbench/viewmodels/plots.py`
  - `gui/pyxcybsim_workbench/viewmodels/results.py`
  - `gui/pyxcybsim_workbench/viewmodels/__init__.py`
  - `gui/pyxcybsim_workbench/widgets/plot_viewer.py`
  - `gui/pyxcybsim_workbench/widgets/monitor_workspace.py`
  - `gui/pyxcybsim_workbench/widgets/__init__.py`
  - `tests/gui/test_workbench_plot_service.py`
  - `tests/gui/test_workbench_monitor_workspace.py`
  - `tests/gui/test_workbench_result_artifacts.py`
  - `tests/gui/test_workbench_import_smoke.py`
  - `doc/pyxcybsim_gui_workbench_meta_roadmap.md`
- Implementation summary:
  - added Qt-independent plot DTOs for plot kinds, column summaries, recipes, render plans/results, figure status, failure classification, and Monitor plot previews;
  - added a non-Qt plot service that plans deterministic recipes from stored CSV/TSV result artifacts and from already-indexed result summaries;
  - added explicit, protected figure writing through an optional matplotlib backend, returning `skipped` when the backend is unavailable instead of adding a dependency;
  - extended result table summaries with numeric-column metadata;
  - extended Monitor planning with plot recipe previews and counts without re-running simulations, metrics, notebooks, or datasets;
  - added a compact optional PySide6 plot-viewer adapter with stable properties and textual recipe preview.
- Preserved contracts:
  - stored result artifacts and dataset/export contracts remain the source of truth;
  - plot recipes and figures are derived/user-owned artifacts;
  - no GUI-only metrics, statistical inference, simulation execution, generated script execution, notebook execution, database operation, LLM call, external runtime call, or background scheduling was introduced;
  - non-Qt services and viewmodels import without PySide6.
- Validation:
  - import-origin check:

    ```powershell
    conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"
    ```

    Exit code: 0. `core` resolved to the current checkout.
  - focused validation:

    ```powershell
    conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_plot_service.py tests/gui/test_workbench_monitor_workspace.py tests/gui/test_workbench_result_artifacts.py tests/gui/test_workbench_import_smoke.py
    ```

    Exit code: 0. Log: `notes/agent-runs/2026-06-29/pytest_sandbox_tests_gui_test_workbench_plot_service.py_tests_gui_test_workbench_monitor_workspace.py_tests_gu_142012.log`.
  - whitespace check:

    ```powershell
    git diff --check
    ```

    Exit code: 0.
- Skipped checks:
  - no notebook generation/execution, simulation execution, generated script execution, external runtime preflight, LLM provider call, database operation, or Qt event-loop launch was run, by phase contract.
- Known risks:
  - plot inference is intentionally conservative and optimized for existing long-form result tables (`TIME`, `VAR`, `VALUE`) plus simple CSV/TSV artifacts;
  - figure rendering is optional and backend-dependent; sandbox tests accept `skipped` when matplotlib is unavailable;
  - Monitor currently previews recipes and counts, not a final polished interactive plotting workspace.
- Next phase: Phase 15 - PyxCybSim LLM code assistance (completed).

---

### Phase 15 - PyxCybSim LLM code assistance

**Objective:** add review-first LLM assistance for Python code related to models, experiments, simulation builders, and analysis.  
**Rationale:** the Workbench should offer project-specific value beyond generic code generation.  
**Scope:**

- LLM assistance viewmodel;
- prompt assembly service using current prompt files;
- selected context extraction from source artifacts, schema, datasets, and provenance;
- reviewable draft-plan previews only, with provider execution disabled by default.

**Editable files:** LLM assist service/viewmodel/widgets and tests.  
**Read-only context files:** `core/llm/*`, `.github/prompts/*`, selected artifact services.  
**Implementation tasks:** assemble prompts; produce reviewable drafts; require user acceptance before any future provider call or source write.
**Contracts:** no auto-execution; no silent source mutation; optional runtime preflight for real provider tests.  
**Validation:**

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_prompt_assembly.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_import_smoke.py
```

Optional provider validation only when requested:

```powershell
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py llm
```

**Acceptance criteria:** prompt assembly is deterministic and provider-independent in sandbox tests.  
**Risks and mitigations:** LLM layer still seed-stage; keep this phase optional and late.  
**Exclusions:** no requirement for real LLM providers in default GUI.  
**Dependencies:** Phase 10 or Phase 11.

**Phase 15 closeout status:** completed on 2026-06-29.

- Files inspected: `AGENTS.md`, `.github/copilot-instructions.md`, `doc/guia_operativa_agentes_pyxcybsim.md`, `.github/prompts/action-execute-roadmap-phases.prompt.md`, this roadmap, selected `.github/prompts/*.prompt.md`, `core/llm/__init__.py`, `core/llm/config.py`, `core/llm/client.py`, `gui/pyxcybsim_workbench/services/source_status.py`, `gui/pyxcybsim_workbench/widgets/source_editor.py`, and current GUI import/source-status tests.
- Files changed: `gui/pyxcybsim_workbench/viewmodels/llm_assist.py`, `gui/pyxcybsim_workbench/services/llm_assist_service.py`, `gui/pyxcybsim_workbench/widgets/llm_assist.py`, GUI package `__init__.py` exports, `gui/pyxcybsim_workbench/widgets/source_editor.py`, `tests/gui/test_workbench_llm_prompt_assembly.py`, `tests/gui/test_workbench_source_status.py`, `tests/gui/test_workbench_import_smoke.py`, and this roadmap.
- Design decisions: LLM assistance is a deterministic, review-first prompt/draft planning layer; real providers remain disabled by default; `tools/agent/preflight_runtime.py llm` is exposed only as a planned command; source snippets and prompt layers are bounded; generated artifacts are reviewable but remain read-only/provenance-protected in the source editor.
- Validation command: `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_prompt_assembly.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_import_smoke.py`
- Validation exit code: 0.
- Validation log: `notes/agent-runs/2026-06-29/pytest_sandbox_tests_gui_test_workbench_llm_prompt_assembly.py_tests_gui_test_workbench_source_status.py_tests_144317.log`
- Additional hygiene: `python -m py_compile ...` on the edited Phase 15 modules/tests exited 0; `git diff --check` exited 0.
- Skipped checks: real LLM provider/preflight was not run; no notebook generation/execution, simulations, external OM/FMU/R runtimes, database, or GUI event-loop tests were run.
- Open issues: provider execution, source insertion/writeback, richer prompt editing, and final LLM UX remain future explicit phases.
- Next phase: Phase 16 - Service/plugin registry for future tools.

---

### Phase 16 - Service/plugin registry for future tools

**Objective:** formalize extension points before estimation, optimization, DB, and reporting grow.  
**Rationale:** avoid hard-coding future tools into `main_window.py`.  
**Scope:**

- service protocol;
- tool protocol;
- artifact selection protocol;
- tool result protocol;
- registration for built-in services.

**Editable files:** plugin service, protocols, tests.  
**Read-only context files:** existing services.  
**Implementation tasks:** implement minimal registry; add dummy plugin tests.  
**Contracts:** no external marketplace; no dynamic code loading unless explicitly planned.  
**Validation:**

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_plugin_registry.py tests/gui/test_workbench_import_smoke.py
```

**Acceptance criteria:** future services can be discovered without main-window rewrites.  
**Risks and mitigations:** over-engineering; keep protocol minimal.  
**Exclusions:** no third-party plugin system.  
**Dependencies:** Phase 1 and at least one real service phase.

**Phase 16 closeout status:** completed on 2026-06-29.

- Files inspected: `AGENTS.md`, `.github/copilot-instructions.md`, `doc/guia_operativa_agentes_pyxcybsim.md`, `.github/prompts/action-execute-roadmap-phases.prompt.md`, this roadmap, `gui/pyxcybsim_workbench/services/artifact_registry.py`, `gui/pyxcybsim_workbench/services/source_status.py`, `gui/pyxcybsim_workbench/services/__init__.py`, `gui/pyxcybsim_workbench/viewmodels/__init__.py`, `gui/pyxcybsim_workbench/widgets/__init__.py`, `gui/pyxcybsim_workbench/actions.py`, `gui/pyxcybsim_workbench/main_window.py`, `gui/pyxcybsim_workbench/services/external_runtime_service.py`, `gui/pyxcybsim_workbench/services/omedit_service.py`, `gui/pyxcybsim_workbench/viewmodels/diagnostics.py`, `gui/pyxcybsim_workbench/widgets/llm_assist.py`, `tests/gui/test_workbench_import_smoke.py`, and `tests/gui/test_workbench_llm_prompt_assembly.py`.
- Files changed: `gui/pyxcybsim_workbench/viewmodels/plugin_registry.py`, `gui/pyxcybsim_workbench/services/plugin_registry.py`, `gui/pyxcybsim_workbench/widgets/tool_registry.py`, GUI package `__init__.py` exports, `tests/gui/test_workbench_plugin_registry.py`, `tests/gui/test_workbench_import_smoke.py`, and this roadmap.
- Design decisions: the registry is descriptive and deterministic, not a runtime dispatcher; built-in tools have stable ids, categories, capability kinds, availability labels, ownership notes, and artifact/source-status compatibility; duplicate ids produce diagnostics; external runtime and OMEdit commands are represented only as planned command metadata.
- Validation command: `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_plugin_registry.py tests/gui/test_workbench_import_smoke.py`
- Validation exit code: 0.
- Validation log: `notes/agent-runs/2026-06-29/pytest_sandbox_tests_gui_test_workbench_plugin_registry.py_tests_gui_test_workbench_import_smoke.py_145712.log`
- Additional hygiene: `python -m py_compile ...` on the edited Phase 16 modules/tests exited 0; `git diff --check` exited 0.
- Skipped checks: no dynamic plugin loading, third-party marketplace, provider calls, simulations, notebook generation/execution, database access, external runtime execution, GUI event-loop tests, QScintilla/WebEngine, or LSP workflows were run or implemented.
- Open issues: actual tool dispatch, richer UI integration into `main_window.py`, user-triggered execution gates, and third-party plugin mechanics remain deferred.
- Next phase: Phase 17 - Database-backed protected library and parameter DB design pass.

---

### Phase 17 - Database-backed protected library and parameter DB design pass

**Objective:** design the backend database architecture and GUI browsing contract.  
**Rationale:** protected validated models and parameter databases are backend concerns that the GUI will expose.  
**Scope:**

- relational schema proposal;
- PostgreSQL strategy;
- test fixture strategy;
- validation/provenance requirements;
- protected model locking/clone policy;
- complete frozen study storage policy;
- publication/reference/note model.

**Editable files:** new design doc under `doc/` and possibly this roadmap.  
**Read-only context files:** protected model, parameter, study, dataset, provenance conventions existing at that time.  
**Implementation tasks:** documentation only unless user explicitly requests backend implementation.  
**Contracts:** DB does not silently mutate project sources; frozen studies copy inputs and omit outputs unless requested.  
**Validation:** static review.  
**Acceptance criteria:** backend implementation roadmap is ready and GUI viewmodel expectations are defined.  
**Risks and mitigations:** premature DB coupling; keep this as design until backend is approved.  
**Exclusions:** no DB code in this phase by default.  
**Dependencies:** stable MVP services and user approval.

**Phase 17 closeout status:** completed on 2026-06-29.

- Files inspected: `AGENTS.md`, `.github/copilot-instructions.md`, `doc/guia_operativa_agentes_pyxcybsim.md`, `.github/prompts/action-execute-roadmap-phases.prompt.md`, this roadmap, `pyproject.toml`, `gui/pyxcybsim_workbench/services/artifact_registry.py`, `gui/pyxcybsim_workbench/services/source_status.py`, `gui/pyxcybsim_workbench/services/result_artifact_service.py`, `gui/pyxcybsim_workbench/services/plugin_registry.py`, `gui/pyxcybsim_workbench/services/experiment_generation_service.py`, `gui/pyxcybsim_workbench/services/model_generation_service.py`, `gui/pyxcybsim_workbench/services/notebook_generation_service.py`, `gui/pyxcybsim_workbench/services/simulation_builder_generation_service.py`, `gui/pyxcybsim_workbench/services/external_simulation_builder_service.py`, `gui/pyxcybsim_workbench/services/external_runtime_service.py`, `gui/pyxcybsim_workbench/services/modelspec_service.py`, `gui/pyxcybsim_workbench/services/experimentspec_service.py`, `gui/pyxcybsim_workbench/services/plot_service.py`, `gui/pyxcybsim_workbench/services/experiment_execution_service.py`, `gui/pyxcybsim_workbench/viewmodels/plugin_registry.py`, `gui/pyxcybsim_workbench/viewmodels/results.py`, `gui/pyxcybsim_workbench/viewmodels/simulation_builder_generation.py`, `tests/gui/test_workbench_plugin_registry.py`, `tests/gui/test_workbench_result_artifacts.py`, and `tests/gui/test_workbench_source_status.py`.
- Files changed: `doc/pyxcybsim_database_backend_design.md` and this roadmap.
- Design decisions: the database target is PostgreSQL-first but dependency-free in this phase; protected models are revisioned and locked by validation state; frozen studies copy all source/input artifacts and preserve result manifests while omitting output payloads unless requested; parameter values carry species, unit, uncertainty, evidence, provenance, and applicability fields; Phase 18 is gated on real backend read APIs and must not fabricate persistence or GUI-only database stubs.
- Validation command: `git diff --check -- doc/pyxcybsim_database_backend_design.md doc/pyxcybsim_gui_workbench_meta_roadmap.md`
- Validation exit code: 0.
- Validation output summary: no output; static diff whitespace check passed for the edited roadmap lines. Additional scan found no trailing whitespace in the new database design document; pre-existing trailing whitespace elsewhere in the roadmap was left untouched to avoid broad formatting churn.
- Skipped checks: no pytest, simulations, notebook generation/execution, database connection, migration, PostgreSQL dependency, GUI event-loop test, external runtime, or LLM provider call was run or implemented because Phase 17 is documentation/design only.
- Open issues: the actual database implementation stack, migrations, service APIs, artifact blob storage, authorization model, controlled vocabularies, and backend read APIs for Phase 18 remain deferred.
- Next phase: Phase 18 - Database browser viewmodels and GUI, gated on an implemented backend read API.

---

### Phase 18 - Database browser viewmodels and GUI

**Objective:** expose database content in the Workbench after backend read APIs exist and close the first Workbench product phase.
**Rationale:** users need to search and inspect protected models, parameters, references, notes, and frozen studies.  
**Scope:**

- backend-read-API integration gate;
- database browser service/viewmodel;
- search/filter UI;
- record inspection;
- clone-to-workspace planning where supported;
- first-product-phase closure review against this roadmap.

**Editable files:** DB services/viewmodels/widgets/tests after backend exists.  
**Read-only context files:** DB backend modules and schema, completed Phase 1-17 roadmap records, validation logs.
**Implementation tasks:** first verify that importable backend read APIs exist; if they do not, record Phase 18 as blocked and stop without GUI stubs; if they do, bind GUI services/viewmodels/widgets to backend read APIs, expose clone planning through backend services, and record a final Phase 1-18 closure note in this roadmap.
**Contracts:** read-only inspection by default; protected records remain locked.  
**Validation:** backend-provided focused tests plus GUI service tests.  
**Acceptance criteria:** DB records can be searched and inspected; clone workflows preserve provenance; Phase 1-18 closure status, remaining risks, and handoff boundary to the next product phase are recorded.
**Risks and mitigations:** backend not ready; this phase remains blocked until backend roadmap completes.  
**Exclusions:** no schema design changes in GUI phase.  
**Dependencies:** Phase 17 and implemented DB backend.

---

### Phase 19+ - Next product phase candidates, outside this roadmap

**Objective:** define later product-phase candidate areas after the Phase 1-18 Workbench product phase is complete.
**Status:** out of scope for the executable phase chain in this roadmap. Phase 19+ is a product-phase boundary, not the next automatic implementation phase.
**Candidate areas:**

- population estimation;
- optimization/design;
- sensitivity analysis;
- report generation;
- tutorial/book integration;
- batch execution comparison;
- database-backed study publishing.

Each area must receive its own `action-plan-roadmap` planning pass before implementation. A future roadmap may decide whether these candidates become a second Workbench product roadmap, several independent feature roadmaps, or backend-first plans. The current roadmap should be considered complete once Phase 18 is closed and its final Phase 1-18 closure evidence has been recorded.

---

## 16. Key risks and mitigations

| Risk | Consequence | Mitigation |
|---|---|---|
| GUI becomes a second runtime | scientific divergence | services only; no semantics in widgets |
| Generated scripts become hidden sources | non-reproducible workflows | `*.simulationbuilder.json` and DSL sources are authoritative |
| Editor scope explodes | MVP delay | external VSCode first; QScintilla evaluation for DSL only |
| Notebook scope explodes | GUI stalls | external VSCode/Jupyter first; embedded editor later |
| External runtime fragility leaks into UI | false validation claims | explicit fake-first/skipped/real evidence and preflight |
| Database gets coupled into GUI too early | fragile architecture | backend design phase before GUI browser |
| LLM adds unsafe code paths | silent mutation/execution | review-first drafts; no auto-execution |
| Optional dependencies break base install | adoption problem | optional extras; non-Qt services tested by default |
| Builder JSON schema overreaches | maintenance burden | versioned minimal schema, one builder kind at a time |

---

## 17. Recommended next implementation phase

Continue with **Phase 18 - Database browser viewmodels and GUI**.

Reasons:

- Phase 1 created the non-Qt Workbench package, settings, splash path support, external editor request planning, and artifact/status foundation.
- Phase 2 added declarative `.modelspec` and `.experimentspec` analysis services with normalized diagnostics.
- Phase 3 added the non-Qt simulation-builder source and generation-plan baseline.
- Phase 4 added the optional PySide6 shell and placeholder dock layout.
- Phase 5 connected artifact registry/source status to the shell and source-opening workflows without validating, executing, or generating artifacts.
- Phase 6 added the first standard-mode source creation workflow, with non-Qt draft services, save-as protection, source preview, and optional PySide6 dialog adapters.
- Phase 7 added low-risk DSL authoring assistance on top of existing parser diagnostics and source preview/editor adapters without committing to full LSP or QScintilla/WebEngine integration.
- Phase 8 added explicit internal `.experimentspec` execution and Monitor-facing result summaries while preserving the core execution, dataset, metric, and summary layers as the authority.
- Phase 9 added safe `.modelspec -> generated Python model` planning/writing while keeping `.modelspec` authoritative and generated modules read-only by default.
- Phase 10 added `.experimentspec -> generated runner -> notebook scaffold` services while preserving the no-import/no-execute generation contract and keeping generated scripts/notebooks derived by default.
- Phase 11 added internal `*.simulationbuilder.json -> generated Python` planning/writing services for the five internal builder categories, while keeping builder JSON authoritative and generated scripts derived/read-only by default.
- Phase 12 added compact internal simulation-builder widget plans and optional PySide6 adapters for creating/updating builder JSON text and requesting safe script generation without executing simulations.
- Phase 13 added external OM/FMU builder DTOs, safe request-preview and generated-script planning/writing services, preflight/OMEdit command planning, compact optional widget adapters, and source-editor external-builder flags while keeping fake-first/preflight/real-runtime evidence clearly separated.
- Phase 14 added reproducible plotting recipes, stored CSV/TSV artifact planning, optional protected figure writing, result-table numeric metadata, Monitor plot previews, and compact optional plot-viewer adapters without turning the GUI into a computation or metrics engine.
- Phase 15 added deterministic, review-first LLM prompt assembly, bounded context extraction, draft-management DTOs, provider/preflight status planning, source-editor LLM availability flags, and compact optional prompt-preview widgets while keeping real provider calls optional and outside default sandbox validation.
- Phase 16 formalized a small deterministic registry for built-in Workbench tools/services so future estimation, optimization, database, reporting, and richer LLM surfaces can be discovered without hard-coding each tool directly into the main window.
- Phase 17 produced `doc/pyxcybsim_database_backend_design.md`, defining the PostgreSQL-first backend architecture, protected-library semantics, parameter DB semantics, frozen-study policy, and Phase 18 GUI browser/viewmodel contract before any DB code is coupled into the GUI.
- Phase 18 is the closure phase for this first Workbench product roadmap. It is executable only if backend read APIs exist; otherwise it must be recorded as blocked/deferred rather than replaced by fake GUI persistence.

---

## 18. Ready-to-use Phase 18 implementation prompt

```text
Read and follow:
- .github/copilot-instructions.md
- doc/guia_operativa_agentes_pyxcybsim.md
- doc/pyxcybsim_gui_workbench_meta_roadmap.md
- .github/prompts/action-execute-roadmap-phases.prompt.md

ROADMAP_EXECUTION_MODE = stop_after_each_phase

Task:
Implement Phase 18 of the PyxCybSim Workbench roadmap: Database browser viewmodels and GUI.

Task classification:
Implementation only after an integration gate. First classify the task as validation/integration-gate work and verify whether importable backend read APIs already exist for database-backed protected models, parameters, publications, research notes, frozen studies, and clone planning. If those APIs do not exist, record Phase 18 as blocked/deferred in this roadmap and stop without implementing GUI stubs, fake persistence, migrations, SQL/ORM code, database dependencies, simulations, notebooks, external runtimes, or LLM provider calls.

Affected layer:
GUI-facing database browser services, viewmodels, optional widgets, and final first-product-phase roadmap closure. The GUI must consume backend read/clone-planning APIs through a narrow service boundary; it must not own database semantics, validation-state transitions, schema design, migrations, SQL connections, or protected-library write policy.

Source-of-truth artifacts:
- This roadmap document.
- `doc/pyxcybsim_database_backend_design.md`.
- Existing project files on disk.
- `.github/copilot-instructions.md` and `doc/guia_operativa_agentes_pyxcybsim.md` remain the project and validation authority.
- Existing backend database service/repository modules discovered on disk, if present, are the source of truth for available database read APIs.
- Existing Workbench services, viewmodels, widgets, source-status classification, artifact registry, result-artifact summaries, simulation-builder provenance, and plugin registry remain the GUI-side context.
- Existing source/derived ownership rules for `.modelspec`, `.experimentspec`, `*.simulationbuilder.json`, generated scripts/notebooks, result artifacts, external artifacts, and LLM draft plans remain authoritative.
- Existing model, experiment, dataset/export, metrics, and study API conventions on disk define what database records and frozen-study manifests must preserve.

Generated or derived artifacts:
No simulation, notebook, generated model, generated runner, external-runtime artifact, provider response, migration, schema file, or real DB record should be produced. GUI DTOs, service/viewmodel code, optional widgets, tests, and roadmap updates are the only expected code/doc artifacts when the backend gate passes.

Blocked-path editable files if backend read APIs are absent:
- doc/pyxcybsim_gui_workbench_meta_roadmap.md

Implementation-path editable files if backend read APIs exist:
- gui/pyxcybsim_workbench/services/database_browser_service.py
- gui/pyxcybsim_workbench/viewmodels/database_browser.py
- gui/pyxcybsim_workbench/widgets/database_browser.py
- gui/pyxcybsim_workbench/services/__init__.py
- gui/pyxcybsim_workbench/viewmodels/__init__.py
- gui/pyxcybsim_workbench/widgets/__init__.py
- gui/pyxcybsim_workbench/services/plugin_registry.py, only if a database-browser tool descriptor is needed
- gui/pyxcybsim_workbench/main_window.py, only if a compact optional browser dock can be integrated without broad shell churn
- tests/gui/test_workbench_database_browser.py
- tests/gui/test_workbench_import_smoke.py
- doc/pyxcybsim_gui_workbench_meta_roadmap.md

Read-only context files:
- AGENTS.md
- .github/copilot-instructions.md
- doc/guia_operativa_agentes_pyxcybsim.md
- doc/pyxcybsim_gui_workbench_meta_roadmap.md
- doc/pyxcybsim_database_backend_design.md
- .github/prompts/action-execute-roadmap-phases.prompt.md
- gui/pyxcybsim_workbench/__init__.py
- gui/pyxcybsim_workbench/app.py
- gui/pyxcybsim_workbench/actions.py
- gui/pyxcybsim_workbench/main_window.py
- gui/pyxcybsim_workbench/docking.py
- gui/pyxcybsim_workbench/services/artifact_registry.py
- gui/pyxcybsim_workbench/services/source_status.py
- gui/pyxcybsim_workbench/services/result_artifact_service.py
- gui/pyxcybsim_workbench/services/plugin_registry.py
- gui/pyxcybsim_workbench/services/llm_assist_service.py
- gui/pyxcybsim_workbench/services/experiment_execution_service.py
- gui/pyxcybsim_workbench/services/experiment_generation_service.py
- gui/pyxcybsim_workbench/services/model_generation_service.py
- gui/pyxcybsim_workbench/services/notebook_generation_service.py
- gui/pyxcybsim_workbench/services/simulation_builder_generation_service.py
- gui/pyxcybsim_workbench/services/external_simulation_builder_service.py
- gui/pyxcybsim_workbench/services/external_runtime_service.py
- gui/pyxcybsim_workbench/services/modelspec_service.py
- gui/pyxcybsim_workbench/services/experimentspec_service.py
- gui/pyxcybsim_workbench/services/plot_service.py
- gui/pyxcybsim_workbench/viewmodels/plugin_registry.py
- gui/pyxcybsim_workbench/viewmodels/results.py
- gui/pyxcybsim_workbench/viewmodels/simulation_builder_generation.py
- tests/gui/test_workbench_plugin_registry.py
- tests/gui/test_workbench_result_artifacts.py
- tests/gui/test_workbench_source_status.py
- pyproject.toml
- any backend database modules discovered on disk by `rg`, treated as read-only unless their own backend roadmap explicitly authorizes edits

Implementation requirements:
- Inspect the listed read-only context and use it to align names, provenance concepts, source/derived ownership, result artifacts, generated artifacts, external artifacts, and plugin-registry descriptors.
- Run a backend integration gate by searching for implemented database backend service/repository modules and importable read APIs. Design documents, placeholders, or roadmap text do not count as implemented APIs.
- If the backend gate fails:
  - do not add GUI code, tests, stubs, fake records, in-memory persistence, SQL/ORM scaffolding, dependencies, migrations, or widget placeholders;
  - update this roadmap with Phase 18 blocked/deferred status, files inspected, gate evidence, validation command, exit code, open issue, and the fact that the first Workbench product phase remains open until backend read APIs exist;
  - stop after this single phase attempt.
- If the backend gate passes:
  - implement a small non-Qt database-browser service facade that adapts backend read APIs into Workbench DTOs without direct SQL in GUI code;
  - add viewmodels for search query state, record summaries, record details, validation/provenance display, linked notes/publications, artifact snapshots/references, and clone-to-workspace planning;
  - add compact optional PySide6 widget adapters for search/filter, summary list, detail inspection, and clone-plan preview, preserving read-only default behavior;
  - integrate a database-browser tool descriptor into the registry only if it follows the existing deterministic descriptor pattern;
  - optionally add a main-window dock only if it stays compact and does not require broad shell redesign;
  - protect validated records and frozen studies from direct GUI mutation;
  - show missing connection or unavailable backend diagnostics through service/viewmodel state, not fake data;
  - do not implement migrations, schema changes, protected-library writes, validation-state transitions, database administration, or Phase 19 product features.
- Preserve all source-of-truth contracts for `.modelspec`, `.experimentspec`, `*.simulationbuilder.json`, generated scripts/notebooks, result artifacts, and external artifacts.
- Preserve the roadmap boundary: successful Phase 18 closes the current Phase 1-18 product roadmap; Phase 19+ remains outside this phase chain and requires a fresh `action-plan-roadmap` pass before implementation.

Validation:
If the backend gate fails and only the roadmap is edited, run static hygiene:

git diff --check -- doc/pyxcybsim_gui_workbench_meta_roadmap.md

If the backend gate passes and GUI/viewmodel code is implemented, run focused validation through the repository wrapper:

conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_database_browser.py tests/gui/test_workbench_import_smoke.py

Also run static hygiene on the edited files:

git diff --check -- gui/pyxcybsim_workbench/services/database_browser_service.py gui/pyxcybsim_workbench/viewmodels/database_browser.py gui/pyxcybsim_workbench/widgets/database_browser.py gui/pyxcybsim_workbench/services/__init__.py gui/pyxcybsim_workbench/viewmodels/__init__.py gui/pyxcybsim_workbench/widgets/__init__.py gui/pyxcybsim_workbench/services/plugin_registry.py gui/pyxcybsim_workbench/main_window.py tests/gui/test_workbench_database_browser.py tests/gui/test_workbench_import_smoke.py doc/pyxcybsim_gui_workbench_meta_roadmap.md

If executable code is modified, do not claim success unless the wrapper command completes successfully or the failure is clearly classified as environment/permission/backend-unavailable rather than a production-code regression.

Completion:
- If blocked: update this roadmap with Phase 18 blocked/deferred status, gate evidence, files inspected, files changed, validation command, exit code, output summary, skipped checks, open issue, and next required work: backend database implementation/read APIs before retrying Phase 18.
- If implemented: update this roadmap with Phase 18 completed status, files inspected, files changed, validation command, exit code, log path or output summary, open risks, and a final Phase 1-18 product-phase closure note. Set the next implementation phase to none within this roadmap and state that Phase 19+ requires a fresh `.github/prompts/action-plan-roadmap.prompt.md` planning pass.
- Report files inspected, files changed, affected layer, validation command, exit code, validation result, skipped checks, unresolved risks, and whether the first Workbench product phase is closed or still blocked at Phase 18.
```

---
## 19. Roadmap execution handoff

Use this planning roadmap with:

```text
.github/prompts/action-execute-roadmap-phases.prompt.md
```

Default mode:

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
```

The next implementation phase prompt is in section 18.

This roadmap/planning document must not itself implement runtime or GUI behavior. Automatic continuation across phases requires:

```text
.github/prompts/action-execute-roadmap-phases.prompt.md
ROADMAP_EXECUTION_MODE = auto_continue_until_blocked
```

and an explicit user request allowing automatic continuation.

Every completed phase must update this document with:

```text
Phase status
Files inspected
Files changed
Design decisions
Validation commands and exit codes
Log paths or output summaries
Known risks
Next phase
Ready-to-use next prompt
```

## 20. Assistant documentary-context planning addendum — 2026-11-04

This is an orthogonal Assistant design receipt; it does not advance or replace
the database-browser/product phases above. Current published baseline is
`26310124733bc83eac528631e270f8f847688d13`. Independent F2 maintenance is locally
validated at `e426fa9603cd68ec399b6edab329d233b87855c2`; operative `om_env` packages
remain unchanged. UX2-R-F candidate `eb504eea1ffe25f87e0fcea91da975734ade45ba`
has not been independently accepted/integrated and remains the explicit dependency
for feature production edits.

The [D1–D4 design](design/assistant_document_context_and_recovery.md) covers
bounded model-aware documentary context, expanded scrollable long-message reading,
service/viewmodel recovery decisions, deliberate scoped reduced-fidelity approval,
and an integration/performance/author-smoke matrix. It reuses the corrected
UX2-R-F recovery and owner isolation contracts; no Assistant runtime or renderer
is edited on this planning successor. Mandatory document excess must not loop
conversation compaction; no accepted strict summary is silently downgraded.

Status: **DESIGN COMPLETE / D1–D4 PRODUCTION GATED** by revised author instruction
6. Validation here is static contract/source inspection plus documentary
lifecycle/whitespace, not feature tests. Inspect actual accepted integration SHA
before using the design handoff. UX2-E general consent, UX2-M advanced LaTeX,
UX3/provider qualification/Internet and real scientific-functional acceptance
remain separate. No remote writes, merge/rebase or global L6-UX2 acceptance.
**C3 / RDX3-RESULT-PROVENANCE-01 — WITHDRAWN BY AUTHOR / NOT REQUIRED · 30-11-2026.**
The [author decision](pyxcybsim_llm_v1_roadmap.md#rdx3-result-provenance-01--obligación-residual-de-productores)
withdraws the systematic producer extension and keeps accepted provenance.

## 21. Global Workbench UX for PyxCybSim 1.3.0

The [UX stabilization backlog](pyxcybsim_workbench_ux_stabilization_backlog.md#ux-global-de-workbench-para-130)
owns the new inventory, design, implementation and visual acceptance gates.
The [1.3.0 closure map](design/assistant_agentic_roadmap_p0.md#cierre-de-pyxcybsim-130)
sets their release dependencies. Prior stabilization receipts describe their
original scope.
