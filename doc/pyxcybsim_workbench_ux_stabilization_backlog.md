# PyxCybSim Workbench UX Stabilization Backlog

**Status:** focused stabilization backlog for the current Workbench implementation.
**Date:** 2026-06-29.
**Task classification:** documentation / planning with static GUI audit.
**Affected layer:** Workbench GUI shell, optional PySide6 widgets, GUI services/viewmodels, packaging/launch tooling, and manual GUI validation.
**Source-of-truth artifacts:** existing GUI code under `gui/pyxcybsim_workbench/`, tests under `tests/gui/`, `pyproject.toml`, `doc/pyxcybsim_gui_workbench_meta_roadmap.md`, `.github/copilot-instructions.md`, and `doc/guia_operativa_agentes_pyxcybsim.md`.

This backlog is intentionally scoped to stabilization. It must not implement new scientific features or change core simulation, model, experiment, dataset, metric, Modelica/FMU, notebook, or LLM semantics. Widgets remain orchestration and inspection adapters only; source ownership and scientific behavior stay in services, viewmodels, and existing core APIs.

---

## 1. Current Audit Summary

Files inspected for this backlog:

- `AGENTS.md`
- `.github/copilot-instructions.md`
- `doc/guia_operativa_agentes_pyxcybsim.md`
- `doc/pyxcybsim_gui_workbench_meta_roadmap.md`
- `.github/prompts/action-plan-roadmap.prompt.md`
- `pyproject.toml`
- `gui/pyxcybsim_workbench/app.py`
- `gui/pyxcybsim_workbench/main_window.py`
- `gui/pyxcybsim_workbench/actions.py`
- `gui/pyxcybsim_workbench/settings.py`
- `gui/pyxcybsim_workbench/services/artifact_registry.py`
- `gui/pyxcybsim_workbench/services/source_status.py`
- `gui/pyxcybsim_workbench/services/external_editor_service.py`
- `gui/pyxcybsim_workbench/services/project_service.py`
- `gui/pyxcybsim_workbench/widgets/project_tree.py`
- `gui/pyxcybsim_workbench/widgets/source_editor.py`
- `gui/pyxcybsim_workbench/widgets/experiment_workspace.py`
- `gui/pyxcybsim_workbench/widgets/model_workspace.py`
- `gui/pyxcybsim_workbench/widgets/monitor_workspace.py`
- focused tests under `tests/gui/`

Observed implementation facts:

- The package is discoverable through `include = ["core*", "gui*"]` and has optional dependency group `gui = ["PySide6>=6.6"]`.
- No console script, GUI script, PowerShell launcher, Start Menu shortcut, or documented Windows launcher exists in `pyproject.toml`.
- `gui.pyxcybsim_workbench.app.main()` is console-script compatible but not currently exposed as a command.
- The current user launch path is Python-level, for example:

  ```powershell
  conda run --no-capture-output -n om_env python -c "from pathlib import Path; from gui.pyxcybsim_workbench.app import run; raise SystemExit(run(project_root=Path.cwd()))"
  ```

- `create_project_tree()` builds a flat tree under one root item. It calls `tree.expandItem(root_item)` and does not build folder nodes, persistent expansion state, context menu policy, double-click behavior, or explicit handling for root/folder selections.
- `main_window._connect_project_tree_selection()` connects only `currentItemChanged` and the File menu `Open Externally` action. It does not connect `itemDoubleClicked`, context menu events, or folder expand/collapse behavior.
- The provided traceback points at `main_window.py` inside `on_current_item_changed()` at the `item.data(0, ARTIFACT_PATH_ROLE)` access. The first stabilization pass should guard non-artifact rows and invalid/cleared selections before trying to open a source preview.
- `source_editor.plan_source_editor()` supports `.modelspec`, `.experimentspec`, `.simulationbuilder.json`, `.py`, `.ipynb`, CSV/TSV/JSON/Markdown/TOML/YAML/text previews, but `.ipynb` is currently shown as raw JSON text.
- `external_editor_service` plans editor commands and marks generated artifacts as read-only-recommended, but the GUI action only records the planned argv on the window. It does not actually launch an editor, show a source-protection warning, or offer detach/open-source alternatives.
- The central workspaces are still compact placeholders; they expose services/viewmodel availability but need user-visible polish, layout ergonomics, and affordances.

---

## 2. Prioritized UX Stabilization Backlog

### P0 - Launch and Crash-Free Shell

1. **Add a non-Python Windows launch path**
   - During stabilization, provide `pyxcybsim-workbench` through `pyproject.toml` `[project.scripts]` so console diagnostics and tracebacks remain visible.
   - Optional repository-local launchers may live under `scripts/` or `tools/launchers/`; `tools/agent/` remains reserved for canonical validation and agent wrappers.
   - Acceptance: user can launch from repo root with one command, without writing Python import code.

2. **Make shell startup robust against project-tree selection edge cases**
   - Guard root item, folder item, missing data, stale/deleted paths, and cleared selection in `main_window._connect_project_tree_selection()`.
   - Selection of non-artifact rows must clear/disable source actions and update status without traceback.
   - Acceptance: selecting root, folders, blank space, and artifacts does not crash.

3. **Add a focused Qt smoke harness that creates the main window without entering `app.exec()`**
   - Use `QT_QPA_PLATFORM=offscreen` only for construction-level smoke when available.
   - Keep a manual checklist authoritative when offscreen behavior diverges from real Qt.
   - Acceptance: smoke confirms the shell can construct, locate main widgets, and select representative rows without event-loop launch.

### P1 - Project Tree Behavior

4. **Replace flat artifact list with a real tree model**
   - Build folder nodes from relative paths and leaf nodes from `ProjectTreeRow`.
   - Folder nodes must carry an explicit non-artifact role, not source artifact metadata.
   - Acceptance: expand/collapse affects nested folders predictably and does not trigger source opening for folders.

5. **Define selection behavior**
   - Single-click artifact: update source preview and status.
   - Single-click folder/root: show folder summary or keep source dock unchanged with action disabled.
   - Keyboard navigation must behave the same as mouse selection.
   - Acceptance: no artifact action is enabled for folder/root rows.

6. **Define double-click behavior**
   - Folder/root: toggle expand/collapse.
   - Editable source artifact: open in Source dock.
   - Generated/output/external artifact: open read-only preview or source/provenance summary.
   - Python/notebook artifacts: plan external open when embedded editing is not the right default.
   - Acceptance: double-click is deterministic and never silently mutates files.

7. **Add context menu behavior**
   - Root/folder: expand all, collapse all, refresh project.
   - Editable sources: open in Source dock, open externally, reveal source status, validate when supported.
   - Generated artifacts: open read-only, open authoritative source, detach copy when supported, reveal provenance.
   - Outputs/external artifacts: preview, reveal file, open externally, show provenance.
   - Acceptance: context menu items are role-aware and disabled when unsupported.

### P1 - Source Opening and Protection

8. **Make `.py` and `.experimentspec` clicks reliably open the source view**
   - Route all artifact clicks through one source-opening controller/service boundary.
   - Preserve `plan_source_editor()` as the non-Qt planning authority.
   - Acceptance: `.py`, `.experimentspec`, `.modelspec`, and `*.simulationbuilder.json` all open previews from tree selection.

9. **Surface generated/detached/output status clearly**
   - Generated Python/notebooks must be read-only by default and link back to source.
   - Detached Python/notebooks must be editable.
   - Outputs must be inspect-only.
   - Acceptance: title/status/action availability matches `SourceStatusInfo`.

10. **Improve notebook handling without embedding Jupyter**
    - In the embedded preview, show metadata summary and a safe text/raw preview option rather than presenting raw JSON as a normal editor.
    - Default notebook editing should remain external VSCode/Jupyter until a later roadmap explicitly adds embedded notebook support.
    - Acceptance: `.ipynb` opening is understandable and does not imply hidden execution.

### P2 - Visual Polish and Workflow Ergonomics

11. **Move from placeholder workspaces to useful overview panels**
    - Experiment, Model, Monitor, Source, and Tools panels should show concise state derived from services/viewmodels.
    - Avoid large decorative UI; prioritize dense, scannable workbench controls.
    - Acceptance: first screen communicates project state and available actions without becoming a landing page.

12. **Add refresh and status feedback**
    - Refresh project tree after file creation/generation/detachment.
    - Status bar should show action result, source role, and safe next action.
    - Acceptance: after source creation, the new file appears without relaunch.

13. **Add source-protection warnings for external editor planning**
    - If opening generated/output/external artifacts externally, show a read-only recommendation and offer to open source/detach where applicable.
    - Acceptance: user cannot accidentally treat generated artifacts as authoritative through the GUI.

### P3 - Regression Coverage and Documentation

14. **Add focused tests for non-Qt tree/source planning**
    - Cover folder-node plans, artifact roles, generated/detached/output policies, and source-opening decisions.
    - Acceptance: these pass under `tools/agent/run_tests.py --scope sandbox`.

15. **Add optional Qt widget smoke tests**
    - Keep these narrow: create application, create window, inspect object names, select root/folder/artifact rows, trigger menu action planning.
    - Mark or skip cleanly when PySide6/offscreen is unavailable.
    - Acceptance: failures are classified as Qt/offscreen/environment versus production GUI regression.

16. **Document manual smoke test procedure**
    - Keep this file as the checklist authority until automated GUI tests are reliable enough.
    - Acceptance: each release candidate records manual smoke result, environment, and known skips.

---

## 3. Launch-Without-Python Plan for Windows / `om_env`

Goal: make Workbench launchable without requiring users to type Python import snippets.

Recommended implementation:

1. Add an entry point to `pyproject.toml`:

   ```toml
   [project.scripts]
   pyxcybsim-workbench = "gui.pyxcybsim_workbench.app:main"
   ```

   Prefer `[project.scripts]` during stabilization so console diagnostics and tracebacks remain visible. Reconsider `[project.gui-scripts]` only after the GUI is stable and launch failures are no longer a primary diagnostic path.

2. Ensure the current checkout is installed into `om_env` after packaging changes:

   ```powershell
   conda run --no-capture-output -n om_env python tools/agent/install_editable.py --no-deps
   ```

3. Validate that the installed command resolves without launching the GUI:

   ```powershell
   conda run --no-capture-output -n om_env pyxcybsim-workbench --help
   ```

   Sprint 1 must add minimal `argparse` support if needed so these options are safe and do not launch the GUI when help/version is requested:

   - `--help`
   - `--project-root`
   - `--version`
   - `--no-splash`

4. Launch from the repository root:

   ```powershell
   conda run --no-capture-output -n om_env pyxcybsim-workbench
   ```

5. Add optional repository-local launchers only if useful after the installed command works:

   ```text
   scripts/pyxcybsim-workbench.ps1
   scripts/pyxcybsim-workbench.bat
   ```

   A cleaner separated location is also acceptable:

   ```text
   tools/launchers/pyxcybsim-workbench.ps1
   tools/launchers/pyxcybsim-workbench.bat
   ```

   These are convenience wrappers only. They must not bypass `om_env`, mutate environment state, or live under `tools/agent/`.

6. Keep `app.main()` responsible for user-facing PySide6 errors. Do not import `core` simulation paths during GUI startup unless a service explicitly needs them after user action.

Acceptance criteria:

- User can launch with a single command from PowerShell after editable install.
- Missing PySide6 exits with code `2` and a clear message.
- Startup does not execute simulations, notebooks, external runtimes, LLM calls, model generation, experiment generation, or dataset/metric computations.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py
conda run --no-capture-output -n om_env python tools/agent/install_editable.py --no-deps
conda run --no-capture-output -n om_env pyxcybsim-workbench --help
```

---

## 4. Project-Tree Behavior Plan

### Tree structure

- Root node: project name, non-artifact.
- Folder nodes: relative directory segments, non-artifact.
- Leaf nodes: classified artifacts only.
- Each node must carry an explicit node kind such as `project`, `folder`, or `artifact`.
- Only artifact leaves may carry `ARTIFACT_PATH_ROLE`, `ARTIFACT_KIND_ROLE`, `SOURCE_STATUS_ROLE`, `EDITABLE_SOURCE_ROLE`, and `SOURCE_PATH_ROLE`.

### Expand/collapse

- Initial state: root expanded, first-level source folders visible, deep output/generated folders collapsed.
- Single-click folder/root: select only; do not toggle.
- Double-click folder/root: toggle expand/collapse.
- Context menu root/folder actions: expand all, collapse all, refresh.
- Preserve expansion state across refresh by relative directory path where practical.

### Selection

- Artifact single-click opens or refreshes the Source dock preview through a source-opening plan.
- Folder/root single-click disables file-specific actions and optionally shows a folder/project summary.
- Missing/deleted artifact selection shows an explicit missing-file preview and disables mutation actions.
- Selection must not execute parse, validate, generation, simulation, notebook, or external runtime workflows unless the user triggers a specific action.

### Double-click

- Editable source leaf: open in embedded Source dock.
- Python/notebook leaf: plan external open by default unless it is a small detached source and embedded text preview is acceptable.
- Generated leaf: open read-only preview and expose "Open source" / "Detach copy" actions.
- Output/external leaf: open inspect-only preview or external viewer plan.

### Context menu

Minimum context-menu matrix:

| Node | Actions |
|---|---|
| project root | Refresh project, expand all, collapse all |
| folder | Expand, collapse, refresh subtree |
| `.modelspec` | Open source, open externally, validate, generate model module |
| `.experimentspec` | Open source, open externally, validate/bind/lower, generate runner, execute if valid |
| `*.simulationbuilder.json` | Open source, open externally, validate builder, generate script |
| generated `.py` | Open read-only, open source artifact, generate notebook if supported, detach copy |
| generated `.ipynb` | Open read-only summary, open source/script, detach copy, open externally |
| detached `.py` / `.ipynb` | Open/edit, open externally |
| output datasets/metrics/summaries | Preview/inspect, open externally, show provenance |
| `.fmu`, `.mo`, `package.mo` | Inspect provenance, open externally/OMEdit plan, preflight where supported |
| unknown | Open read-only preview if text-like, open externally |

---

## 5. Source-Opening Plan

All source-opening decisions should be centralized in a non-Qt plan, then adapted by Qt widgets. The existing `plan_source_editor()` is the right foundation, but the tree and actions should call a single controller/viewmodel path so click, double-click, menu actions, and tests agree.

| Artifact | Default open behavior | Editable? | Notes |
|---|---|---|---|
| `.modelspec` | embedded Source dock text editor | yes | Source of truth. Validation/generation actions call services only. |
| `.experimentspec` | embedded Source dock text editor | yes | Source of truth. Must open reliably on click. |
| `*.simulationbuilder.json` | embedded Source dock text editor | yes | Source of truth for no-code builder workflows. |
| ordinary `.py` | embedded text preview or external editor plan | unknown by policy | If generated, read-only. If detached, editable. If ordinary unknown Python, default to preview plus external edit option. |
| `.ipynb` | notebook summary plus external editor/Jupyter plan | only detached/user-owned | Do not execute or hand-edit outputs. Avoid implying raw JSON is the normal UX. |
| generated model `.py` | read-only preview | no | Open source `.modelspec` as primary edit path. |
| generated experiment runner `.py` | read-only preview | no | Open source `.experimentspec` as primary edit path. |
| generated builder `.py` | read-only preview | no | Open source `*.simulationbuilder.json` as primary edit path. |
| generated notebook `.ipynb` | read-only summary/external open | no | Detach before direct editing. |
| detached `.py` | embedded/external editable source | yes | User-owned copy. |
| detached `.ipynb` | external Jupyter/VSCode plan | yes | Notebook-aware editing remains external. |
| output datasets/metrics/summaries | inspect-only preview | no | Never back-propagate edits to sources. |
| external `.fmu`, `.mo`, `package.mo` | inspect/open external plan | no by default | Runtime evidence must remain fake-first/skipped/real explicit. |
| unknown text artifact | read-only preview by default | no unless explicitly detached/source-classified | Avoid accidental mutation. |

Required source-opening safeguards:

- Never infer scientific meaning in Qt widgets.
- Never mutate generated artifacts from a preview.
- Never execute notebooks when opening them.
- Never run Modelica/FMU/LLM providers from source-opening actions.
- Always distinguish source, generated, stale-generated, detached, output, external, and unknown status in the UI.

---

## 6. Minimal Manual GUI Smoke-Test Checklist

Use this checklist when Qt offscreen tests are unavailable, flaky, or insufficient. Record the exact environment, command, date, tester, and result.

### Setup

1. Start from a clean worktree or record known unrelated changes.
2. Verify `om_env` can import the current checkout.
3. Launch through the intended user command, not a Python import snippet.

Recommended commands after the launch work is implemented:

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py
conda run --no-capture-output -n om_env python tools/agent/install_editable.py --no-deps
conda run --no-capture-output -n om_env pyxcybsim-workbench
```

Current pre-launch command, until the installed command exists:

```powershell
conda run --no-capture-output -n om_env python -c "from pathlib import Path; from gui.pyxcybsim_workbench.app import run; raise SystemExit(run(project_root=Path.cwd()))"
```

### Smoke checklist

- Workbench opens without traceback.
- Missing PySide6 error is clear when run in an environment without PySide6.
- Main window title is `PyxCybSim Workbench`.
- Project dock is visible and populated from the selected project root.
- Root node can be selected without traceback.
- Folder nodes expand and collapse.
- `Collapse all` and `Expand all` actions work from context menu or toolbar/menu once implemented.
- Clicking a `.modelspec` opens it in Source dock.
- Clicking a `.experimentspec` opens it in Source dock.
- Clicking a `.simulationbuilder.json` opens it in Source dock.
- Clicking an ordinary `.py` file opens preview or external-open plan according to source status.
- Clicking a generated `.py` opens read-only preview and exposes source/detach path.
- Clicking a detached `.py` is editable.
- Clicking a `.ipynb` shows notebook-safe summary/preview and external-open option.
- Clicking generated notebook does not mark it editable.
- Clicking output CSV/TSV/JSON shows inspect-only status.
- Clicking `.fmu`, `.mo`, or `package.mo` shows external artifact status.
- Double-click folder toggles expand/collapse.
- Double-click artifact follows the source-opening plan.
- Context menu contents match artifact role.
- File menu `Open Externally` is disabled for folder/root and enabled for valid artifact selections.
- Opening externally for generated/output artifacts gives a read-only recommendation or detach/source alternative.
- No action triggers simulation, generation, notebook execution, Modelica/FMU runtime, R/PKNCA, or LLM calls unless explicitly selected.
- Status bar updates with artifact name and source status.
- Closing the Workbench exits cleanly.

Sprint 1 is not complete unless the completion report includes:

- exact launch command used;
- whether the Workbench window opened;
- whether selecting the root node avoids traceback;
- whether clicking a `.experimentspec` opens or plans a source preview;
- whether clicking a `.py` opens or plans a source preview;
- whether the Workbench closes cleanly;
- any skipped smoke items and why.

Manual smoke result for this backlog creation: **not executed**. This task produced a planning document from static inspection only.

---

## 7. Short Implementation Roadmap

### Phase 1 - Crash-Free Launch and Selection

Objective: make Workbench launchable by command and stop project-tree selection crashes.

Scope clarification: Phase 1 must not attempt to implement the full hierarchical project tree. It may add guards, explicit non-artifact handling for the current root item, minimal selection/opening fixes, and entrypoint parsing. The real root/folder/artifact tree model remains Phase 2.

Editable files:

- `pyproject.toml`
- `gui/pyxcybsim_workbench/app.py`
- `gui/pyxcybsim_workbench/main_window.py`
- `gui/pyxcybsim_workbench/widgets/project_tree.py`
- `tests/gui/test_workbench_import_smoke.py`
- new focused test file if needed, for example `tests/gui/test_workbench_project_tree_qt.py`

Acceptance criteria:

- `pyxcybsim-workbench` entry point exists.
- `pyxcybsim-workbench --help` exits without launching the GUI.
- Root/folder/non-artifact selections do not call artifact open logic.
- `.py` and `.experimentspec` artifact selections open or plan opening consistently.
- No scientific runtime, notebook execution, Modelica/FMU, R/PKNCA, or LLM path is invoked.

Validation:

```powershell
conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"
conda run --no-capture-output -n om_env python tools/agent/install_editable.py --no-deps
conda run --no-capture-output -n om_env pyxcybsim-workbench --help
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_external_editor_service.py
git diff --check -- pyproject.toml gui/pyxcybsim_workbench/app.py gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/widgets/project_tree.py tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_external_editor_service.py
```

Manual validation: run the manual smoke checklist through launch, root selection, `.experimentspec` click, `.py` click, and close. Report every required Sprint 1 smoke item explicitly.

### Phase 2 - Real Project Tree Model

Objective: replace the flat artifact list with stable root/folder/artifact nodes.

Editable files:

- `gui/pyxcybsim_workbench/widgets/project_tree.py`
- optional new non-Qt tree viewmodel, for example `gui/pyxcybsim_workbench/viewmodels/project_tree.py`
- `gui/pyxcybsim_workbench/main_window.py`
- focused tests under `tests/gui/`

Acceptance criteria:

- Folder hierarchy mirrors project-relative paths.
- Folder/root nodes cannot be mistaken for artifacts.
- Expand/collapse and selection behavior is deterministic.
- Refresh can preserve expansion state where practical.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py
```

Manual validation: run project-tree expand/collapse checklist.

### Phase 3 - Role-Aware Source Opening

Objective: implement one source-opening plan for click, double-click, and context menu actions.

Editable files:

- `gui/pyxcybsim_workbench/widgets/source_editor.py`
- `gui/pyxcybsim_workbench/widgets/project_tree.py`
- `gui/pyxcybsim_workbench/main_window.py`
- `gui/pyxcybsim_workbench/services/external_editor_service.py`
- optional viewmodel/controller file for source opening
- focused tests under `tests/gui/`

Acceptance criteria:

- All artifact classes in the source-opening table resolve to the expected preview/edit/external plan.
- Generated artifacts remain protected.
- Detached artifacts are user-owned.
- `.ipynb` opening is notebook-safe and does not execute or rewrite notebooks.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_source_status.py tests/gui/test_workbench_external_editor_service.py
```

Manual validation: run all source-opening checklist items.

### Phase 4 - Context Menus and External Open UX

Objective: add role-aware context menus and make external-open planning visible and safe.

Editable files:

- `gui/pyxcybsim_workbench/actions.py`
- `gui/pyxcybsim_workbench/main_window.py`
- `gui/pyxcybsim_workbench/widgets/project_tree.py`
- `gui/pyxcybsim_workbench/services/external_editor_service.py`
- focused tests under `tests/gui/`

Acceptance criteria:

- Context menus match node/artifact role.
- File menu and context actions use the same source-opening/action eligibility logic.
- External open is either clearly planned or safely launched through an explicit adapter.
- Generated/output artifacts show protection guidance before external editing.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_external_editor_service.py
```

Manual validation: run context-menu and external-open checklist items.

### Phase 5 - Visual Polish and Manual Release Checklist

Objective: make the current Workbench feel coherent without adding new scientific workflows.

Editable files:

- `gui/pyxcybsim_workbench/main_window.py`
- `gui/pyxcybsim_workbench/widgets/experiment_workspace.py`
- `gui/pyxcybsim_workbench/widgets/model_workspace.py`
- `gui/pyxcybsim_workbench/widgets/monitor_workspace.py`
- `gui/pyxcybsim_workbench/widgets/source_editor.py`
- `doc/pyxcybsim_workbench_ux_stabilization_backlog.md`
- focused tests under `tests/gui/`

Acceptance criteria:

- First screen shows useful project/source state, not only placeholders.
- Status text and action states are consistent.
- No nested decorative card-heavy redesign.
- Manual smoke checklist result is recorded for the stabilization sprint.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_monitor_workspace.py tests/gui/test_workbench_result_artifacts.py
git diff --check -- gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/widgets/experiment_workspace.py gui/pyxcybsim_workbench/widgets/model_workspace.py gui/pyxcybsim_workbench/widgets/monitor_workspace.py gui/pyxcybsim_workbench/widgets/source_editor.py doc/pyxcybsim_workbench_ux_stabilization_backlog.md
```

---

## 8. Recommended First Implementation Sprint

Start with **Phase 1 - Crash-Free Launch and Selection**.

Reason: it addresses the two highest-friction user-visible failures: Python-only launch and a crash during project-tree selection. It is also the smallest safe change set because it touches packaging/entrypoint and GUI selection guards without changing scientific layers or introducing new feature semantics.

Expected editable files for Sprint 1:

- `pyproject.toml`
- `gui/pyxcybsim_workbench/app.py`
- `gui/pyxcybsim_workbench/main_window.py`
- `gui/pyxcybsim_workbench/widgets/project_tree.py`
- `tests/gui/test_workbench_import_smoke.py`
- optional focused Qt smoke test under `tests/gui/`

Sprint 1 must not implement the full hierarchical tree. Keep root/folder/artifact tree modeling for Phase 2; Sprint 1 is for launch, CLI parsing, crash guards, and minimal source-opening reliability.

Do not edit:

- `core/`
- `.modelspec` sources
- `.experimentspec` sources
- generated Python modules
- generated runners
- notebooks
- datasets/metrics/summaries/exports
- Modelica/FMU artifacts
- LLM provider code

---

## 9. Ready-to-Use Sprint 1 Prompt

```text
Read and follow:
- AGENTS.md
- .github/copilot-instructions.md
- doc/guia_operativa_agentes_pyxcybsim.md
- doc/pyxcybsim_gui_workbench_meta_roadmap.md
- doc/pyxcybsim_workbench_ux_stabilization_backlog.md

Task:
Implement Sprint 1 of the PyxCybSim Workbench UX stabilization backlog: crash-free launch and project-tree selection.

Task classification:
Implementation in the GUI/tooling layer only.

Affected layer:
Workbench packaging/launch entry point, optional PySide6 shell, project tree widget adapter, and source-opening selection glue. Widgets must remain orchestration/inspection only and must call services/viewmodels for source status and editor planning.

Constraints:
- Do not implement new scientific features.
- Do not change core simulation, model, experiment, dataset, metric, Modelica/FMU, notebook, or LLM semantics.
- Do not edit generated artifacts.
- Do not add heavy dependencies.
- Preserve the PySide6 optional runtime boundary.
- Do not execute simulations, notebooks, generation, external runtimes, R/PKNCA, Modelica/FMU, or LLM calls from startup or selection.

Editable files:
- pyproject.toml
- gui/pyxcybsim_workbench/app.py, only if needed for entrypoint argument handling or help-safe startup
- gui/pyxcybsim_workbench/main_window.py
- gui/pyxcybsim_workbench/widgets/project_tree.py
- tests/gui/test_workbench_import_smoke.py
- optional new focused GUI smoke test under tests/gui/

Read-only context files:
- AGENTS.md
- .github/copilot-instructions.md
- doc/guia_operativa_agentes_pyxcybsim.md
- doc/pyxcybsim_gui_workbench_meta_roadmap.md
- doc/pyxcybsim_workbench_ux_stabilization_backlog.md
- gui/pyxcybsim_workbench/actions.py
- gui/pyxcybsim_workbench/settings.py
- gui/pyxcybsim_workbench/services/artifact_registry.py
- gui/pyxcybsim_workbench/services/source_status.py
- gui/pyxcybsim_workbench/services/external_editor_service.py
- gui/pyxcybsim_workbench/widgets/source_editor.py
- tests/gui/test_workbench_source_status.py
- tests/gui/test_workbench_external_editor_service.py

Implementation requirements:
1. Add this canonical user-facing launch command through `pyproject.toml`:

   [project.scripts]
   pyxcybsim-workbench = "gui.pyxcybsim_workbench.app:main"

   Use `[project.scripts]` during stabilization so console diagnostics and tracebacks remain visible. Do not use `[project.gui-scripts]` in Sprint 1; it may be reconsidered after the GUI is stable.
2. Keep `gui.pyxcybsim_workbench.app:main` as the entrypoint unless inspection shows a better already-existing entrypoint.
3. Add minimal `argparse` support in `app.main()` so these options are safe:
   - `--help`: print help and exit without launching Qt.
   - `--project-root`: choose the project root passed to `run()`.
   - `--version`: print version and exit without launching Qt.
   - `--no-splash`: launch without splash.
4. Do not add repository-local launchers in Sprint 1 unless explicitly requested after the installed command works. If later added, use `scripts/pyxcybsim-workbench.ps1`, `scripts/pyxcybsim-workbench.bat`, or the same names under `tools/launchers/`; never place launchers under `tools/agent/`, which is reserved for canonical validation and agent wrappers.
5. Guard project-tree selection so root/non-artifact/missing-path selections cannot call artifact opening logic or crash.
6. Do not implement the full hierarchical root/folder/artifact tree in Sprint 1. Preserve that work for Phase 2.
7. Ensure artifact leaves still carry stable path/kind/status/editable/source roles.
8. Ensure `.py` and `.experimentspec` artifact selections open or plan the Source dock preview through existing source-editor planning.
9. Keep external editor behavior as planning only unless this sprint explicitly adds a safe launch adapter.
10. Add or update focused tests for import/entrypoint metadata and selection-role behavior. If Qt offscreen is unreliable, keep Qt tests skipped with a clear environment reason and rely on the manual checklist for visual evidence.

Validation:
First verify import origin:

conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"

Then run/update editable install if packaging changed:

conda run --no-capture-output -n om_env python tools/agent/install_editable.py --no-deps

Validate the installed command without launching the GUI:

conda run --no-capture-output -n om_env pyxcybsim-workbench --help

Run focused tests:

conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_external_editor_service.py

Run static hygiene:

git diff --check -- pyproject.toml gui/pyxcybsim_workbench/app.py gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/widgets/project_tree.py tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_external_editor_service.py

Manual smoke:
Run the checklist in `doc/pyxcybsim_workbench_ux_stabilization_backlog.md` at least through launch, root selection, `.experimentspec` click, `.py` click, and close.

Sprint 1 is not complete unless you report:
- exact launch command used;
- whether the Workbench window opened;
- whether selecting the root node avoids traceback;
- whether clicking a `.experimentspec` opens or plans a source preview;
- whether clicking a `.py` opens or plans a source preview;
- whether the Workbench closes cleanly;
- any skipped smoke items and why.

Completion report:
Report files inspected, files changed, affected layer, exact commands, exit codes, log paths if generated, validation result, manual smoke result, skipped checks, and unresolved risks.
```

---

## 10. Roadmap Execution Handoff

Use this stabilization backlog with:

```text
.github/prompts/action-execute-roadmap-phases.prompt.md
```

Default mode:

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
```

This backlog must not be used to continue automatically into scientific/runtime feature work. Automatic continuation across stabilization phases requires an explicit user request and:

```text
.github/prompts/action-execute-roadmap-phases.prompt.md
ROADMAP_EXECUTION_MODE = auto_continue_until_blocked
```

Each completed phase must record:

- phase status;
- files inspected;
- files changed;
- preserved contracts;
- validation commands and exit codes;
- log paths or output summaries;
- manual smoke result when applicable;
- known risks;
- next recommended phase.
