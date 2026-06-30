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

Phase 1 execution record, 2026-06-29:

- Status: completed.
- Files changed: `pyproject.toml`, `gui/pyxcybsim_workbench/app.py`, `gui/pyxcybsim_workbench/main_window.py`, `gui/pyxcybsim_workbench/widgets/project_tree.py`, `tests/gui/test_workbench_import_smoke.py`, `tests/gui/test_workbench_source_status.py`.
- Scope adjustment: no full hierarchical project tree was implemented; only root/non-artifact selection guards and artifact-role metadata were added.
- Validation:
  - `conda run --no-capture-output -n om_env python -c "<core import-origin check>"`: exit code 0; `core` resolved to this checkout.
  - `conda run --no-capture-output -n om_env python tools/agent/install_editable.py --no-deps`: exit code 0; editable install verified.
  - `conda run --no-capture-output -n om_env pyxcybsim-workbench --help`: exit code 0; printed help without launching Qt.
  - `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_external_editor_service.py`: exit code 0; log `notes/agent-runs/2026-06-29/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_tests_gui_test_workbench_source_status.py_tests_gui_te_191700.log`.
  - `git diff --check -- pyproject.toml gui/pyxcybsim_workbench/app.py gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/widgets/project_tree.py tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_external_editor_service.py`: exit code 0.
- Smoke evidence:
  - Exact installed launch probe: `conda run --no-capture-output -n om_env pyxcybsim-workbench --no-splash --project-root .` with `QT_QPA_PLATFORM=offscreen`; it did not traceback and timed out because the Qt event loop remained open, as expected for a GUI command without manual close.
  - Programmatic Qt smoke: temporary script under `notes/agent-runs/2026-06-29/` with `QT_QPA_PLATFORM=offscreen` and `PYTHONPATH` set to the repository root; exit code 0; temporary script deleted after execution.
  - Window opened: yes, programmatically.
  - Root node selection avoided traceback: yes.
  - `.experimentspec` selection opened/planned a source preview: yes.
  - `.py` selection opened/planned a source preview: yes.
  - Workbench closed cleanly: yes, programmatically.
  - Skipped: fully manual native click-through was not performed because this agent session cannot physically control the native Qt window; offscreen/programmatic smoke was used instead.
- Recommended next phase: Phase 2 - Real Project Tree Model.

Sprint 1 launch-failure follow-up, 2026-06-29:

- Status: fixed as a Sprint 1 stabilization correction.
- Manual validation failure addressed: `conda run --no-capture-output -n om_env pyxcybsim-workbench` failed before the GUI opened because importing `widgets.splash` executed broad package initializers, which eagerly imported experiment-generation services and attempted `from scripts import experimentspec_generate, experimentspec_generate_real_driver`.
- Root cause: `gui/pyxcybsim_workbench/widgets/__init__.py` and `gui/pyxcybsim_workbench/services/__init__.py` re-exported heavy symbols eagerly; `experiment_generation_service.py` also required the repository `scripts/` namespace at module import time.
- Files changed: `gui/pyxcybsim_workbench/widgets/__init__.py`, `gui/pyxcybsim_workbench/services/__init__.py`, `gui/pyxcybsim_workbench/services/experiment_generation_service.py`, and `tests/gui/test_workbench_import_smoke.py`.
- Import-boundary change: widget and service package-level exports are now lazy compatibility exports; importing `gui.pyxcybsim_workbench.widgets.splash` no longer imports all widgets, generation services, or script-generation tooling.
- Experiment-generation change: generator scripts are resolved lazily only when runner generation is requested, using explicit repository-root script paths instead of requiring `scripts` to be importable during GUI startup.
- Validation:
  - `conda run --no-capture-output -n om_env python -c "<core import-origin check>"`: exit code 0; `core` resolved to this checkout.
  - `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_experiment_generation_service.py`: exit code 0; log `notes/agent-runs/2026-06-29/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_tests_gui_test_workbench_experiment_generation_service_193427.log`.
  - `conda run --no-capture-output -n om_env pyxcybsim-workbench --help`: exit code 0; printed help without importing GUI widgets or launching Qt.
  - `conda run --no-capture-output -n om_env pyxcybsim-workbench`: timed out in the non-interactive agent run after startup, with no `scripts` ImportError or traceback output; this is consistent with a GUI event loop remaining open without manual close.
- Skipped: fully manual native close/click-through remains a human smoke-test item.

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

Phase 2 execution record, 2026-06-29:

- Status: completed.
- Files changed: `gui/pyxcybsim_workbench/widgets/project_tree.py`, `gui/pyxcybsim_workbench/main_window.py`, `gui/pyxcybsim_workbench/viewmodels/__init__.py`, `tests/gui/test_workbench_source_status.py`, and this backlog.
- Scope adjustment: no separate `viewmodels/project_tree.py` was added; the small Qt-independent tree plan lives in `widgets/project_tree.py`. `viewmodels/__init__.py` was made lazy because the focused validation exposed an eager package-initializer circular import while importing `viewmodels.diagnostics`.
- Implementation summary: the project tree now builds explicit project, folder, and artifact nodes from project-relative paths. Root and folder nodes carry only non-artifact metadata; only artifact leaves carry artifact path/kind/source-status/editable/source roles. First-level folders are expanded with the root, and double-click toggles root/folder expansion without opening artifacts.
- Preserved contracts: tree construction and selection do not run parsing, validation, generation, simulations, notebooks, Modelica/FMU, R/PKNCA, or LLM providers. Artifact selection still uses the existing source-editor planning path.
- Validation:
  - `conda run --no-capture-output -n om_env python -c "<core import-origin check>"`: exit code 0; `core` resolved to this checkout.
  - `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py`: first run exit code 1 due eager `viewmodels/__init__.py` circular import; fixed as part of the GUI import-boundary cleanup.
  - Same focused test command after fix: exit code 0; log `notes/agent-runs/2026-06-29/pytest_sandbox_tests_gui_test_workbench_source_status.py_tests_gui_test_workbench_project_service.py_195548.log`.
  - `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py`: exit code 0; log `notes/agent-runs/2026-06-29/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_195759.log`.
  - `git diff --check -- gui/pyxcybsim_workbench/widgets/project_tree.py gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/viewmodels/project_tree.py gui/pyxcybsim_workbench/viewmodels/__init__.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py doc/pyxcybsim_workbench_ux_stabilization_backlog.md`: exit code 0.
- Programmatic smoke:
  - Command: `$env:QT_QPA_PLATFORM='offscreen'; $env:PYTHONPATH=(Get-Location).Path; conda run --no-capture-output -n om_env python notes\agent-runs\2026-06-29\workbench_phase2_tree_smoke.py`.
  - Result: exit code 0 before the temporary script was deleted.
  - Verified: root selection, folder selection, folder double-click toggle and restore, `.experimentspec` source preview, `.py` source preview, and clean close.
- Skipped: fully manual native click-through remains a human smoke-test item because the agent cannot physically operate the native Qt window.
- Recommended next phase: Phase 3 - Role-Aware Source Opening.

Ready-to-use Phase 2 prompt:

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase

Read and follow:
- .github/prompts/action-execute-roadmap-phases.prompt.md
- AGENTS.md
- .github/copilot-instructions.md
- doc/guia_operativa_agentes_pyxcybsim.md
- doc/pyxcybsim_workbench_ux_stabilization_backlog.md

Task:
Implement Phase 2 of the PyxCybSim Workbench UX stabilization backlog: Real Project Tree Model.

Task classification:
Implementation in the GUI/tooling layer only.

Affected layer:
Workbench project tree widget/viewmodel planning and main-window selection glue. Widgets remain orchestration/inspection adapters only and must not own scientific, model, experiment, dataset, metric, Modelica/FMU, notebook, or LLM semantics.

Constraints:
- Do not implement new scientific features.
- Do not change core simulation, model, experiment, dataset, metric, Modelica/FMU, notebook, or LLM behavior.
- Do not edit generated artifacts.
- Do not add heavy dependencies.
- Preserve the optional PySide6 runtime boundary.
- Do not execute simulations, notebooks, generation, external runtimes, R/PKNCA, Modelica/FMU, or LLM calls from tree construction or selection.
- Keep Phase 2 focused on root/folder/artifact tree structure, expand/collapse behavior, and selection safety. Do not implement full context menus, external-open UX, notebook UX redesign, or visual polish from later phases.

Editable files:
- gui/pyxcybsim_workbench/widgets/project_tree.py
- gui/pyxcybsim_workbench/main_window.py
- optional new non-Qt tree viewmodel, for example gui/pyxcybsim_workbench/viewmodels/project_tree.py
- tests/gui/test_workbench_source_status.py
- tests/gui/test_workbench_project_service.py
- optional focused GUI/tree smoke test under tests/gui/
- doc/pyxcybsim_workbench_ux_stabilization_backlog.md, only for the Phase 2 execution record and next prompt

Read-only context files:
- AGENTS.md
- .github/copilot-instructions.md
- doc/guia_operativa_agentes_pyxcybsim.md
- doc/pyxcybsim_workbench_ux_stabilization_backlog.md
- pyproject.toml
- gui/pyxcybsim_workbench/app.py
- gui/pyxcybsim_workbench/actions.py
- gui/pyxcybsim_workbench/settings.py
- gui/pyxcybsim_workbench/services/artifact_registry.py
- gui/pyxcybsim_workbench/services/source_status.py
- gui/pyxcybsim_workbench/widgets/source_editor.py
- tests/gui/test_workbench_import_smoke.py
- tests/gui/test_workbench_external_editor_service.py

Implementation requirements:
1. Build a real project tree from project-relative paths with root, folder, and artifact nodes.
2. Keep root and folder nodes explicitly non-artifact; only artifact leaves may carry artifact path/kind/status/editable/source roles.
3. Preserve the Phase 1 artifact selection/opening behavior for `.modelspec`, `.experimentspec`, `*.simulationbuilder.json`, `.py`, generated, detached, output, external, and unknown artifacts.
4. Add deterministic expand/collapse behavior for root/folder nodes without implementing full context menus.
5. Preserve stable row ordering and source-status labels.
6. Add or update non-Qt tests for tree-node planning, folder grouping, non-artifact guards, and artifact-role preservation. Add optional Qt smoke coverage only if reliable; otherwise document skipped GUI interaction.

Validation:
Run focused tests through the repository wrapper:

conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py

Run static hygiene:

git diff --check -- gui/pyxcybsim_workbench/widgets/project_tree.py gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/viewmodels/project_tree.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py doc/pyxcybsim_workbench_ux_stabilization_backlog.md

Manual or programmatic smoke:
Verify root selection, folder selection, folder expand/collapse, `.experimentspec` artifact selection, `.py` artifact selection, and clean close. Report exact command, result, and skipped items.

Completion report:
Report files inspected, files changed, affected layer, implementation summary, preserved contracts, explicit exclusions, validation commands and exit codes, log paths or output summaries, smoke result, roadmap updates, repository state, and that execution stopped after Phase 2 pending user confirmation.
```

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

Phase 3 execution record, 2026-06-29:

- Status: completed.
- Files changed: `gui/pyxcybsim_workbench/widgets/source_editor.py`, `gui/pyxcybsim_workbench/main_window.py`, `tests/gui/test_workbench_source_status.py`, `tests/gui/test_workbench_external_editor_service.py`, and this backlog.
- Implementation summary: added a central non-Qt `SourceOpeningPlan` in `source_editor.py` that wraps the existing `plan_source_editor()` authority and records artifact kind, default target, read-only recommendation, external-edit recommendation, authoritative source path, and a user-facing message. Main-window selection and artifact double-click now use this plan consistently; external-editor action planning now uses artifact-aware read-only/source metadata.
- Preserved contracts: source opening does not execute simulations, generation, notebooks, Modelica/FMU, R/PKNCA, or LLM providers; generated/output/external artifacts remain protected; detached artifacts remain user-owned; notebook opening remains external-recommended and non-executing.
- Validation:
  - `conda run --no-capture-output -n om_env python -c "<core import-origin check>"`: exit code 0; `core` resolved to this checkout.
  - `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_source_status.py tests/gui/test_workbench_external_editor_service.py`: exit code 0; log `notes/agent-runs/2026-06-29/pytest_sandbox_tests_gui_test_workbench_source_status.py_tests_gui_test_workbench_external_editor_service.py_201235.log`.
  - `git diff --check -- gui/pyxcybsim_workbench/widgets/source_editor.py gui/pyxcybsim_workbench/widgets/project_tree.py gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/services/external_editor_service.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_external_editor_service.py doc/pyxcybsim_workbench_ux_stabilization_backlog.md`: exit code 0.
- Programmatic smoke:
  - Command: `$env:QT_QPA_PLATFORM='offscreen'; $env:PYTHONPATH=(Get-Location).Path; conda run --no-capture-output -n om_env python notes\agent-runs\2026-06-29\workbench_phase3_source_opening_smoke.py`.
  - Result: exit code 0 before the temporary script was deleted.
  - Verified: root selection, folder selection, `.modelspec`, `.experimentspec`, `*.simulationbuilder.json`, generated `.py`, detached `.py`, `.ipynb`, output CSV, `.fmu`, `.mo`, generated external-open read-only recommendation with source path, and clean close.
- Skipped: fully manual native click-through remains a human smoke-test item because the agent cannot physically operate the native Qt window.
- Recommended next phase: Phase 4 - Context Menus and External Open UX.

Ready-to-use Phase 3 prompt:

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase

Read and follow:
- .github/prompts/action-execute-roadmap-phases.prompt.md
- AGENTS.md
- .github/copilot-instructions.md
- doc/guia_operativa_agentes_pyxcybsim.md
- doc/pyxcybsim_workbench_ux_stabilization_backlog.md

Task:
Implement Phase 3 of the PyxCybSim Workbench UX stabilization backlog: Role-Aware Source Opening.

Task classification:
Implementation in the GUI/tooling layer only.

Affected layer:
Workbench source-opening planning, project-tree interaction glue, source-editor planning, and external-editor request planning. Widgets remain orchestration/inspection adapters only and must not own scientific, model, experiment, dataset, metric, Modelica/FMU, notebook, or LLM semantics.

Constraints:
- Do not implement new scientific features.
- Do not change core simulation, model, experiment, dataset, metric, Modelica/FMU, notebook, or LLM behavior.
- Do not edit `.modelspec` or `.experimentspec` sources.
- Do not edit generated artifacts.
- Do not add heavy dependencies.
- Preserve the optional PySide6 runtime boundary.
- Do not execute simulations, notebooks, generation, external runtimes, R/PKNCA, Modelica/FMU, or LLM calls from source opening.
- Keep Phase 3 focused on one role-aware source-opening plan for selection/double-click/menu plumbing. Do not implement full context menus, external editor launching, notebook UX redesign, visual polish, or Phase 4 workflows.

Editable files:
- gui/pyxcybsim_workbench/widgets/source_editor.py
- gui/pyxcybsim_workbench/widgets/project_tree.py
- gui/pyxcybsim_workbench/main_window.py
- gui/pyxcybsim_workbench/services/external_editor_service.py
- optional new source-opening viewmodel/controller file under gui/pyxcybsim_workbench/viewmodels/ or gui/pyxcybsim_workbench/services/
- tests/gui/test_workbench_source_status.py
- tests/gui/test_workbench_external_editor_service.py
- optional focused source-opening test under tests/gui/
- doc/pyxcybsim_workbench_ux_stabilization_backlog.md, only for the Phase 3 execution record and next prompt

Read-only context files:
- AGENTS.md
- .github/copilot-instructions.md
- doc/guia_operativa_agentes_pyxcybsim.md
- doc/pyxcybsim_workbench_ux_stabilization_backlog.md
- pyproject.toml
- gui/pyxcybsim_workbench/app.py
- gui/pyxcybsim_workbench/actions.py
- gui/pyxcybsim_workbench/settings.py
- gui/pyxcybsim_workbench/services/artifact_registry.py
- gui/pyxcybsim_workbench/services/source_status.py
- gui/pyxcybsim_workbench/widgets/project_tree.py
- gui/pyxcybsim_workbench/widgets/source_editor.py
- tests/gui/test_workbench_import_smoke.py
- tests/gui/test_workbench_project_service.py

Implementation requirements:
1. Centralize source-opening decisions in one non-Qt plan that can be used consistently by single-click selection, future double-click behavior, and future context-menu actions.
2. Preserve `plan_source_editor()` as the authority for embedded preview/editability, or wrap it without duplicating source-status semantics in Qt widgets.
3. Ensure `.modelspec`, `.experimentspec`, `*.simulationbuilder.json`, `.py`, `.ipynb`, generated, detached, output, external, and unknown artifacts resolve to the expected preview/edit/external recommendation.
4. Generated artifacts must remain read-only by default and expose their authoritative source path when known.
5. Detached artifacts must remain user-owned/editable when text-like.
6. Output and external artifacts must remain inspect-only by default.
7. Notebook opening must remain safe: no execution, no output mutation, no embedded Jupyter requirement.
8. Add or update focused non-Qt tests for the source-opening matrix and external-editor recommendations. Add optional Qt smoke coverage only if reliable; otherwise document skipped GUI interaction.

Validation:
Run focused tests through the repository wrapper:

conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_source_status.py tests/gui/test_workbench_external_editor_service.py

Run static hygiene:

git diff --check -- gui/pyxcybsim_workbench/widgets/source_editor.py gui/pyxcybsim_workbench/widgets/project_tree.py gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/services/external_editor_service.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_external_editor_service.py doc/pyxcybsim_workbench_ux_stabilization_backlog.md

Manual or programmatic smoke:
Verify `.modelspec`, `.experimentspec`, `*.simulationbuilder.json`, `.py`, generated `.py`, detached `.py`, `.ipynb`, output CSV/JSON, external `.fmu`/`.mo`, folder selection, root selection, and clean close. Report exact command, result, and skipped items.

Completion report:
Report files inspected, files changed, affected layer, implementation summary, preserved contracts, explicit exclusions, validation commands and exit codes, log paths or output summaries, smoke result, roadmap updates, repository state, and that execution stopped after Phase 3 pending user confirmation.
```

### Phase 3B - User-Visible Source Opening and Project Tree Usability

Objective: reopen Phase 3 to make source opening and tree behavior visibly useful to a human user before Phase 4 begins.

Editable files:

- `gui/pyxcybsim_workbench/main_window.py`
- `gui/pyxcybsim_workbench/widgets/project_tree.py`
- `gui/pyxcybsim_workbench/widgets/source_editor.py`
- `gui/pyxcybsim_workbench/widgets/splash.py`
- `gui/pyxcybsim_workbench/services/artifact_registry.py`
- focused tests under `tests/gui/`

Acceptance criteria:

- Splash uses an available resource image when one exists.
- Single-click selection updates preview/status and never treats root or folders as artifacts.
- Double-click on root/folders toggles expand/collapse; double-click on artifacts visibly opens the Source dock.
- Authoritative `.modelspec`, `.experimentspec`, and `*.simulationbuilder.json` files open editable in the Source dock.
- Generated `.py` and `.ipynb` artifacts open read-only with a visible source-of-truth warning when known.
- Detached `.py` opens editable; ordinary `.py` follows `SourceOpeningPlan`.
- `.ipynb` files show a notebook-safe summary or external recommendation, not ordinary raw JSON editing.
- Output and external artifacts are inspect-only.
- Default project scan hides noisy cache/build/agent/generated-smoke folders while preserving source-relevant directories.
- Main-window geometry, dock state, and practical splitter state persist in user-local Qt settings.
- Minimal context menu exists for root/folders and artifacts; it may plan external opening but must not launch external processes.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py
conda run --no-capture-output -n om_env pyxcybsim-workbench --help
git diff --check -- gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/widgets/project_tree.py gui/pyxcybsim_workbench/widgets/source_editor.py gui/pyxcybsim_workbench/widgets/splash.py gui/pyxcybsim_workbench/services/artifact_registry.py tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py doc/pyxcybsim_workbench_ux_stabilization_backlog.md
```

Manual validation: run the full native GUI smoke checklist for Phase 3B. Phase 3B is not complete until the report explicitly covers launch command, window opens, default tree noise level, root/folder selection, folder double-click, `.experimentspec` double-click, `.py` double-click, generated `.py`, detached `.py`, `.ipynb`, output/external artifacts, layout persistence, context menu, and clean close.

Phase 3B execution record, 2026-06-29:

- Status: implemented; native programmatic smoke passed, with full human click-through still required before Phase 4.
- Scope note: context menu was pulled into Phase 3B only to unblock visible UX acceptance; external process launching and Phase 4 workflows remain out of scope.
- Files changed: `gui/pyxcybsim_workbench/main_window.py`, `gui/pyxcybsim_workbench/widgets/project_tree.py`, `gui/pyxcybsim_workbench/widgets/source_editor.py`, `gui/pyxcybsim_workbench/widgets/splash.py`, `gui/pyxcybsim_workbench/services/artifact_registry.py`, `tests/gui/test_workbench_source_status.py`, `tests/gui/test_workbench_project_service.py`, and this backlog.
- Implementation summary: the Source dock now shows title/path/type/status, visible editable vs read-only mode, read-only reasons, and generated source-of-truth paths. Double-click opens artifacts visibly in the Source dock while root/folder double-click toggles expansion. Default tree scanning hides cache/build/agent-run/source-bundle noise and non-source-heavy roots while preserving source-relevant roots and `experiments/tutorial`. Window geometry, dock state, and the central splitter state persist through user-local Qt settings. The splash helper now uses the available resource image when `splash.png` is absent.
- Validation:
  - `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py`: exit code 0; log `notes/agent-runs/2026-06-29/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_tests_gui_test_workbench_source_status.py_tests_gui_te_203531.log`.
  - `conda run --no-capture-output -n om_env pyxcybsim-workbench --help`: exit code 0.
  - Native GUI smoke with a temporary agent-run script: exit code 0; observed splash image created, window opened, default tree visible entries reduced to 529 with no hidden-noise paths, root selection did not crash, folder double-click toggled, `.experimentspec` opened editable, generated `.py` opened read-only with source path, ordinary `.py` opened according to source status, `.ipynb` opened as notebook summary, external artifact opened inspect-only, context-menu policy was installed, layout restored after close/reopen, and both closes were clean.
  - `git diff --check -- gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/widgets/project_tree.py gui/pyxcybsim_workbench/widgets/source_editor.py gui/pyxcybsim_workbench/widgets/splash.py gui/pyxcybsim_workbench/services/artifact_registry.py tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py doc/pyxcybsim_workbench_ux_stabilization_backlog.md`: exit code 0.
- Skipped manual smoke items: no `*__detached.py` file and no output-classified artifact were visible in the default current-project tree; their policies remain covered by focused tests. A human right-click inspection of the native context menu remains required because the agent verified context-menu installation programmatically, not by physical native interaction.
- Next gate: run a human native GUI smoke pass for Phase 3B. Do not start Phase 4 until that pass confirms context-menu labels/actions and any detached/output artifacts available in the user's project.

### Phase 3B.2 - Workspace-Aware Opening and Workflow Menus

Objective: correct the remaining visible UX mismatch by routing source artifacts to semantic workspaces, bounding the splash image, and exposing workflow-oriented menus and contextual panels.

Acceptance criteria:

- Splash is scaled to a conventional bounded size while preserving aspect ratio.
- Default layout remains Project left, Experiment above Model, Monitor right, Source/Inspector bottom.
- `.experimentspec` opens in the Experiment workspace with editable source and experiment workflow controls.
- `.modelspec` opens in the Model workspace with editable source and model workflow controls.
- Generated Python routes by source provenance and remains read-only with source-of-truth path visible.
- Notebooks show notebook-safe summaries and never raw JSON by default.
- Ordinary Python opens read-only in Source/Inspector unless detached/user-owned.
- Top menus expose File, Model, Experiment, Builder, Monitor, External, View, and Help workflows.
- Project-tree context menu is role-aware, with unsupported workflow actions disabled and explained.

Phase 3B.2 execution record, 2026-06-29:

- Status: implemented; native programmatic smoke passed, with final human click-through acceptance still required before any next phase.
- Files changed: `gui/pyxcybsim_workbench/actions.py`, `gui/pyxcybsim_workbench/main_window.py`, `gui/pyxcybsim_workbench/settings.py`, `gui/pyxcybsim_workbench/services/artifact_registry.py`, new `gui/pyxcybsim_workbench/services/workspace_routing.py`, `gui/pyxcybsim_workbench/widgets/experiment_workspace.py`, `gui/pyxcybsim_workbench/widgets/model_workspace.py`, `gui/pyxcybsim_workbench/widgets/monitor_workspace.py`, `gui/pyxcybsim_workbench/widgets/splash.py`, `tests/gui/test_workbench_import_smoke.py`, `tests/gui/test_workbench_source_status.py`, and this backlog.
- Implementation summary: added non-Qt workspace routing for Experiment, Model, Builder, Monitor, and Source/Inspector targets; routed artifact double-click through that policy; made Experiment and Model workspaces contextual panels with active path/status/source editor and disabled planned workflow controls; added Monitor artifact inspection; expanded top menus; improved context-menu role actions; added Reset Layout and layout versioning; bounded splash pixmap size through settings; added safe GUI Python classification by path without imports.
- Menu structure implemented: File, Model, Experiment, Builder, Monitor, External, View, Help. Workflow actions that are not wired yet are disabled with tooltips/status tips rather than pretending to execute.
- Context menu matrix implemented: root/folder refresh/expand/collapse/recursive expand/collapse; experiment/model/builder source open plus disabled planned workflow actions; generated artifacts open read-only with source/provenance affordances; notebooks show notebook summary; output/external/unknown artifacts inspect/open externally where applicable.
- Preserved contracts: opening/selecting files does not run parser validation, lowering, execution, generation, notebook execution, Modelica/FMU, R/PKNCA, or LLM providers. Python classification uses only path/provenance/adjacent-source heuristics and never imports arbitrary project modules.
- Validation:
  - First sandboxed `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py`: exit code 1 due to Windows sandbox `conda.exe` access denied.
  - Managed-escalation rerun of the same focused test command: exit code 0; log `notes/agent-runs/2026-06-29/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_tests_gui_test_workbench_source_status.py_tests_gui_te_211557.log`.
  - `conda run --no-capture-output -n om_env pyxcybsim-workbench --help`: exit code 0.
  - Native GUI smoke with a temporary agent-run script: exit code 0; observed splash size `480x360`, Project dock left, Monitor dock right, Source/Inspector bottom, Experiment above Model, menus `File,Model,Experiment,Builder,Monitor,External,View,Help`, `.experimentspec` routed editable to Experiment workspace, `.modelspec` routed editable to Model workspace, notebook showed safe summary, generated `.py` routed read-only to Experiment workspace with authoritative `.experimentspec`, ordinary `.py` opened read-only in Source/Inspector, and close was clean.
  - `git diff --check -- gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/actions.py gui/pyxcybsim_workbench/docking.py gui/pyxcybsim_workbench/settings.py gui/pyxcybsim_workbench/widgets/project_tree.py gui/pyxcybsim_workbench/widgets/source_editor.py gui/pyxcybsim_workbench/widgets/experiment_workspace.py gui/pyxcybsim_workbench/widgets/model_workspace.py gui/pyxcybsim_workbench/widgets/monitor_workspace.py gui/pyxcybsim_workbench/widgets/splash.py gui/pyxcybsim_workbench/services/artifact_registry.py gui/pyxcybsim_workbench/services/source_status.py gui/pyxcybsim_workbench/services/workspace_routing.py tests/gui doc/pyxcybsim_workbench_ux_stabilization_backlog.md`: exit code 0.
- Skipped/manual caveats: detached `.py`, output artifact, and physical right-click context-menu inspection still require a human project-specific pass. The agent verified context-menu policy and routing programmatically, but not a physical right-click in the native GUI.
- Next gate: run the Phase 3B.2 human native GUI smoke checklist. Do not start another stabilization phase until manual UX acceptance confirms the context menu and any detached/output artifacts available in the user's project.

### Phase 3B.3 - IDE-Like Interaction and Layout Control

Objective: make the Workbench feel like an early professional IDE by refining tree interaction, layout resizing, file identity, focus behavior, document tabs, lower information panels, and lightweight editor styling.

Acceptance criteria:

- Single-click selects only and updates the lower-left selected-item information panel.
- Double-click opens artifacts through the workspace-aware routing policy.
- Project tree rows have tooltips plus file-type colors/icons, with project-local UI configuration under `.pyxcybsim/workbench_ui.json`.
- The Project area is vertically split into tree and selected-item info; the lower-right dock is a tabbed Messages/Diagnostics/Execution/DB/Terminal area.
- Experiment, Model, and Monitor workspaces support tabbed opened documents.
- View actions can maximize/restore Experiment, Model, and Monitor focus areas.
- Main-window geometry, dock state, central splitter state, project/info splitter state, and lower tab selection persist.
- Editors apply lightweight syntax display for Python, `.modelspec`, `.experimentspec`, JSON/`*.simulationbuilder.json`, and notebook summaries.
- The `STANDARD` mode indicator is compact, the application window uses `pyxcybsim.ico` when present, and splitter/dock/tab divisions are clearer.

Phase 3B.3 execution record, 2026-06-30:

- Status: implemented programmatically; human native UX acceptance remains pending before Phase 4.
- Files changed: `gui/pyxcybsim_workbench/actions.py`, `gui/pyxcybsim_workbench/main_window.py`, `gui/pyxcybsim_workbench/services/workbench_ui_config_service.py`, `gui/pyxcybsim_workbench/widgets/experiment_workspace.py`, `gui/pyxcybsim_workbench/widgets/info_panel.py`, `gui/pyxcybsim_workbench/widgets/mode_banner.py`, `gui/pyxcybsim_workbench/widgets/model_workspace.py`, `gui/pyxcybsim_workbench/widgets/monitor_workspace.py`, `gui/pyxcybsim_workbench/widgets/project_tree.py`, `gui/pyxcybsim_workbench/widgets/source_editor.py`, `gui/pyxcybsim_workbench/widgets/syntax_highlighters.py`, `tests/gui/test_workbench_import_smoke.py`, `tests/gui/test_workbench_project_service.py`, and this backlog.
- Implementation summary: added selected-item info planning, split Project tree/info layout, lower-right tabbed information area, tabbed document handling in Experiment/Model/Monitor, View menu maximize/restore actions, active artifact/workspace focus properties, project-local file style config, tree tooltips/icons/colors/visibility filtering, compact status-bar mode badge, Workbench icon use, lightweight QSyntaxHighlighter support, and clearer dock/splitter/tab styling.
- Preserved contracts: opening/selecting files does not validate, lower, execute, generate, run notebooks, import arbitrary project Python, launch Modelica/FMU, call R/PKNCA, or call LLM providers. Generated artifacts remain read-only previews linked to authoritative source status.
- Validation:
  - Import-origin check: `conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"`: first sandbox attempt failed with Windows `conda.exe` access denied; managed-escalation rerun exit code 0.
  - First focused test run: `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py`: exit code 1 because a new test expected only the experiment spec while the registry also correctly kept `pyproject.toml` visible; classified as stale test assertion and fixed.
  - Focused test rerun of the same command: exit code 0; log `notes/agent-runs/2026-06-30/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_tests_gui_test_workbench_source_status.py_tests_gui_te_104930.log`.
  - `conda run --no-capture-output -n om_env pyxcybsim-workbench --help`: exit code 0.
  - Offscreen programmatic GUI smoke with a temporary agent-run script: exit code 0; observed bounded splash, non-empty window icon, professional tree scrollbar policy, Project tree/info splitter, lower-right tabs, root selection without artifact open, single-click info-only behavior, `.experimentspec` double-click to Experiment tabs, `.modelspec` double-click to Model tabs, Python and notebook syntax markers, external-open command planning, View maximize/restore actions, expected File/Model/Experiment/Builder/Monitor/External/View/Help menus, and clean close. The temporary smoke script was removed after execution.
- Skipped/manual caveats: physical native right-click context-menu inspection, freehand splitter resizing, taskbar icon visibility, real human visual polish judgment, detached `.py`, output artifacts, and close/reopen layout persistence still require a human GUI smoke pass in the user's environment.
- Next gate: run the Phase 3B.3 human native GUI smoke checklist. Do not start Phase 4 until that pass confirms the context menu, resizing ergonomics, layout persistence, detached/output artifact behavior when available, and no scientific/runtime action on selection/open.

### Phase 3B.4 - Blocking Layout, Docking, Resizing, Opening, and Editor Usability Fix

Objective: fix the blocking usability defects found after Phase 3B.3 before any later UX phase or Phase 4 work proceeds.

Acceptance criteria:

- Project tree width and columns remain user-controllable; clicking files does not auto-resize, shift, or lock the tree.
- Main layout uses stable resizable splitters without overlapping panels or dock/splitter conflicts.
- Lower-left selected-item info remains compact under the Project tree; lower-right tabs remain separate from the tree and workspaces.
- Experiment, Model, and Monitor opened documents are tabbed and closable.
- Tools has a deterministic dock/floating policy with a stable View menu action.
- `Open externally` launches through a controlled service adapter or reports an actionable failure.
- Generated notebooks and generated scripts remain protected; generated notebooks offer detached copy before editing; ordinary/detached notebooks are externally editable.
- Experiment Builder placeholder tabs are not shown as confusing active documents.
- Focus/action state follows the active document where practical and never executes scientific/runtime workflows on selection/open.

Phase 3B.4 execution record, 2026-06-30:

- Status: implemented programmatically; native human UX acceptance remains required before Phase 4.
- Root causes addressed: prior `QDockWidget`-heavy layout plus persisted `QMainWindow.saveState()` could restore locked or overlapping geometry; tree columns used automatic stretch/resize modes; Tools was a floating dock with broad docking permissions; workspace document tabs lacked close behavior; external-open only planned command argv and never launched; notebook policy over-protected ordinary/detached notebooks.
- Files changed: `gui/pyxcybsim_workbench/actions.py`, `gui/pyxcybsim_workbench/main_window.py`, `gui/pyxcybsim_workbench/services/external_editor_service.py`, `gui/pyxcybsim_workbench/widgets/experiment_workspace.py`, `gui/pyxcybsim_workbench/widgets/info_panel.py`, `gui/pyxcybsim_workbench/widgets/model_workspace.py`, `gui/pyxcybsim_workbench/widgets/monitor_workspace.py`, `gui/pyxcybsim_workbench/widgets/project_tree.py`, `gui/pyxcybsim_workbench/widgets/source_editor.py`, `tests/gui/test_workbench_external_editor_service.py`, `tests/gui/test_workbench_import_smoke.py`, `tests/gui/test_workbench_project_service.py`, `tests/gui/test_workbench_source_status.py`, and this backlog.
- Implementation summary: replaced the primary shell layout with a splitter-first central layout; stopped restoring stale `QMainWindow` dock state; versioned/sanitized layout persistence for geometry, splitter states, tree header state, lower tab selection, and Tools visibility; made Project tree columns interactive/elided with resettable default widths; made lower-left info compact; kept lower-right Inspector/Messages/Diagnostics/Execution/Tools/DB/Terminal tabs separate; made Experiment/Model/Monitor document tabs closable; removed confusing builder placeholder tabs from Experiment; made Tools floating-only and hidden by default; implemented controlled external-editor launch and diagnostic result handling; added detached-copy service support for generated artifacts; treated ordinary/detached notebooks as externally editable while keeping generated notebooks read-only until detached.
- Preserved contracts: selecting/opening files does not validate, lower, execute, generate, run notebooks, import arbitrary project Python, launch Modelica/FMU, call R/PKNCA, or call LLM providers. Generated artifacts are not edited in place; detachment copies the artifact to a user-owned `__detached` file.
- Validation:
  - `python -m py_compile gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/actions.py gui/pyxcybsim_workbench/widgets/project_tree.py gui/pyxcybsim_workbench/widgets/info_panel.py gui/pyxcybsim_workbench/widgets/source_editor.py gui/pyxcybsim_workbench/widgets/experiment_workspace.py gui/pyxcybsim_workbench/widgets/model_workspace.py gui/pyxcybsim_workbench/widgets/monitor_workspace.py gui/pyxcybsim_workbench/services/external_editor_service.py tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py`: exit code 0.
  - Import-origin check: first restricted sandbox attempt failed with Windows `conda.exe` access denied; managed-escalation rerun of `conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"`: exit code 0.
  - Focused tests: `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py`: exit code 0; log `notes/agent-runs/2026-06-30/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_tests_gui_test_workbench_source_status.py_tests_gui_te_114303.log`.
  - Installed command help: `conda run --no-capture-output -n om_env pyxcybsim-workbench --help`: exit code 0.
- Programmatic smoke evidence: offscreen Qt tests verified splitter-first layout, absence of old Project/Monitor/Source docks, floating-only Tools policy, resettable tree column widths, interactive/elided tree column policy, compact project/info splitter reset, and closable Experiment/Model document tabs.
- Skipped/manual caveats: physical native splitter dragging, tree click/column resizing feel, no-overlap visual inspection, actual VS Code/Jupyter external launch, generated notebook detach via context menu, ordinary notebook external editing, close/reopen layout persistence, taskbar icon, and clean native close still require a human smoke pass in the user's desktop environment.
- Next gate: run the Phase 3B.4 human native GUI smoke checklist. Do not start Phase 4 until the blocking layout/resizing/opening/document-close/external-open acceptance items pass.

### Phase 3B.5 - Editor Usability, Notebook Editing, Workspace Actions, and Final Pre-Phase-4 Polish

Objective: make the Workbench usable for real inspection/editing before Phase 4 by finishing safe editor save/dirty behavior, ordinary notebook editing, generated notebook detachment metadata, workspace action clarity, model-related Python routing, and compact panel controls.

Acceptance criteria:

- Project tree preserves stable user-controlled columns while allowing horizontal inspection of long names.
- Selected-item info panel scrolls and avoids text overlap in compact sizes.
- Experiment, Model, and Monitor panels have visible maximize/restore controls that work alongside View menu actions.
- Editable authoritative sources and user-owned detached sources have explicit Save and dirty-state tracking.
- Ordinary/detached notebooks open in a safe cell-source editor and can be saved as notebook JSON without execution.
- Generated notebooks remain protected and offer detach/copy before editing; detached copies carry Workbench metadata.
- Experiment and Model action bars are compact, meaningful, and only enable safe service-backed actions.
- Python modules under `core/models_py/models/` route to the Model workspace by path without importing them.
- Standard/Advanced mode switching is visible and records mode state without changing scientific semantics.

Phase 3B.5 execution record, 2026-06-30:

- Status: implemented programmatically; native human UX acceptance remains required before Phase 4.
- Files changed: `gui/pyxcybsim_workbench/main_window.py`, `gui/pyxcybsim_workbench/services/external_editor_service.py`, new `gui/pyxcybsim_workbench/services/notebook_document_service.py`, `gui/pyxcybsim_workbench/services/workspace_routing.py`, `gui/pyxcybsim_workbench/widgets/project_tree.py`, `gui/pyxcybsim_workbench/widgets/source_editor.py`, `gui/pyxcybsim_workbench/widgets/experiment_workspace.py`, `gui/pyxcybsim_workbench/widgets/model_workspace.py`, `gui/pyxcybsim_workbench/widgets/monitor_workspace.py`, `gui/pyxcybsim_workbench/widgets/info_panel.py`, `gui/pyxcybsim_workbench/widgets/syntax_highlighters.py`, `tests/gui/test_workbench_import_smoke.py`, `tests/gui/test_workbench_source_status.py`, `tests/gui/test_workbench_project_service.py`, `tests/gui/test_workbench_external_editor_service.py`, and this backlog.
- Implementation summary: enabled horizontal tree scrolling while keeping interactive/elided columns; made the lower-left info panel a scroll area with compact selectable fields; added visible Max/Restore buttons for Experiment, Model, and Monitor; made maximize actions hide/show sibling panels so they visibly work; added a status-bar Standard/Advanced mode selector; added explicit Save buttons, dirty-state properties, and `*` tab markers to source editors; blocked dirty tab close with an inline warning; added a lightweight notebook cell-list/source editor for ordinary/detached notebooks; added notebook JSON save and detached-copy metadata services; routed ordinary notebooks to Experiment workspace and `core/models_py/models/*.py` to Model workspace without importing Python modules; improved Python highlighting; compacted editor headers; and enabled safe `Validate` for active `.experimentspec` plus `Validate`/`Lower` for active `.modelspec` through existing analysis services only.
- Preserved contracts: opening/selecting files does not execute simulations, notebooks, generated scripts, Modelica/FMU, R/PKNCA, or LLM providers. Classification remains path/status based and does not import arbitrary project Python. Generated artifacts are not edited in place; generated notebook editing requires an explicit detached copy.
- Validation:
  - `python -m py_compile gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/actions.py gui/pyxcybsim_workbench/widgets/project_tree.py gui/pyxcybsim_workbench/widgets/info_panel.py gui/pyxcybsim_workbench/widgets/source_editor.py gui/pyxcybsim_workbench/widgets/experiment_workspace.py gui/pyxcybsim_workbench/widgets/model_workspace.py gui/pyxcybsim_workbench/widgets/monitor_workspace.py gui/pyxcybsim_workbench/widgets/syntax_highlighters.py gui/pyxcybsim_workbench/services/external_editor_service.py gui/pyxcybsim_workbench/services/notebook_document_service.py gui/pyxcybsim_workbench/services/workspace_routing.py tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py`: exit code 0.
  - Import-origin check: first restricted sandbox attempt failed with Windows `conda.exe` access denied; managed-escalation rerun of `conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"`: exit code 0.
  - First focused test run: `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py`: exit code 1 due to a stale Windows-path raw JSON string assertion in the new detach metadata test.
  - Focused test rerun after fixing the stale assertion: same command exit code 0; log `notes/agent-runs/2026-06-30/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_tests_gui_test_workbench_source_status.py_tests_gui_te_125902.log`.
  - Installed command help: `conda run --no-capture-output -n om_env pyxcybsim-workbench --help`: exit code 0.
- Programmatic smoke evidence: offscreen Qt tests verified mode switching, visible Max/Restore controls, source-editor dirty marker and Save, dirty close blocking, notebook cell editing without execution, notebook JSON save, stable splitter layout, and interactive tree column policy.
- Skipped/manual caveats: physical native tree scrolling, visual panel delineation, click/resize feel, real external editor launch, generated notebook detach from the live context menu, layout persistence after close/reopen, and human judgment of action-bar polish still require manual desktop smoke.
- Next gate: run the Phase 3B.5 human native GUI smoke checklist. Do not start Phase 4 until editor save/dirty behavior, notebook editing/detachment, model/experiment routing, mode switching, maximize/restore, and tree/info-panel acceptance pass.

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

Ready-to-use Phase 4 prompt:

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase

Read and follow:
- .github/prompts/action-execute-roadmap-phases.prompt.md
- AGENTS.md
- .github/copilot-instructions.md
- doc/guia_operativa_agentes_pyxcybsim.md
- doc/pyxcybsim_workbench_ux_stabilization_backlog.md

Task:
Implement Phase 4 of the PyxCybSim Workbench UX stabilization backlog: Context Menus and External Open UX.

Task classification:
Implementation in the GUI/tooling layer only.

Affected layer:
Workbench action planning, project-tree context menu adapters, main-window action glue, and external-editor source-protection UX. Widgets remain orchestration/inspection adapters only and must call existing services/plans; they must not own scientific, model, experiment, dataset, metric, Modelica/FMU, notebook, or LLM semantics.

Constraints:
- Do not implement new scientific features.
- Do not change core simulation, model, experiment, dataset, metric, Modelica/FMU, notebook, or LLM behavior.
- Do not edit `.modelspec` or `.experimentspec` sources.
- Do not edit generated artifacts.
- Do not add heavy dependencies.
- Preserve the optional PySide6 runtime boundary.
- Do not execute simulations, notebooks, generation, external runtimes, R/PKNCA, Modelica/FMU, or LLM calls from context menus or external-open planning.
- Keep Phase 4 focused on role-aware context menus and visible/safe external-open planning. Do not implement actual external process launching, detach-copy writing, validation/generation/execution actions, notebook UX redesign, or visual polish from later phases.

Editable files:
- gui/pyxcybsim_workbench/actions.py
- gui/pyxcybsim_workbench/main_window.py
- gui/pyxcybsim_workbench/widgets/project_tree.py
- gui/pyxcybsim_workbench/services/external_editor_service.py
- tests/gui/test_workbench_import_smoke.py
- tests/gui/test_workbench_external_editor_service.py
- optional focused context-menu/source-action test under tests/gui/
- doc/pyxcybsim_workbench_ux_stabilization_backlog.md, only for the Phase 4 execution record and next prompt

Read-only context files:
- AGENTS.md
- .github/copilot-instructions.md
- doc/guia_operativa_agentes_pyxcybsim.md
- doc/pyxcybsim_workbench_ux_stabilization_backlog.md
- pyproject.toml
- gui/pyxcybsim_workbench/app.py
- gui/pyxcybsim_workbench/settings.py
- gui/pyxcybsim_workbench/services/artifact_registry.py
- gui/pyxcybsim_workbench/services/source_status.py
- gui/pyxcybsim_workbench/widgets/source_editor.py
- tests/gui/test_workbench_source_status.py
- tests/gui/test_workbench_project_service.py

Implementation requirements:
1. Add role-aware context-menu planning for project root, folder, editable source, generated artifact, detached artifact, output artifact, external artifact, and unknown artifact nodes.
2. Keep the context-menu plan non-Qt where practical, then adapt it in the project tree/main window.
3. Context menus may expose planned/disabled actions only; unsupported validation, generation, execution, detach, or external launch actions must not execute in this phase.
4. File menu `Open Externally` and context-menu external-open actions must use the same artifact-aware external-editor planning boundary and read-only/source-protection metadata.
5. Generated/output/external artifacts must surface read-only recommendations or authoritative-source hints before external editing.
6. Root/folder context actions may include expand/collapse/refresh planning but must not rebuild or mutate sources unless an explicit existing refresh path is already safe.
7. Add or update tests for role-aware action eligibility and external-open protection. Add optional Qt smoke coverage only if reliable; otherwise document skipped GUI interaction.

Validation:
Run focused tests through the repository wrapper:

conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_external_editor_service.py

Run static hygiene:

git diff --check -- gui/pyxcybsim_workbench/actions.py gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/widgets/project_tree.py gui/pyxcybsim_workbench/services/external_editor_service.py tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_external_editor_service.py doc/pyxcybsim_workbench_ux_stabilization_backlog.md

Manual or programmatic smoke:
Verify root context menu, folder context menu, editable source context menu, generated artifact context menu, detached artifact context menu, output artifact context menu, external artifact context menu, File menu external-open state, read-only/source-protection properties for generated/output/external artifacts, and clean close. Report exact command, result, and skipped items.

Completion report:
Report files inspected, files changed, affected layer, implementation summary, preserved contracts, explicit exclusions, validation commands and exit codes, log paths or output summaries, smoke result, roadmap updates, repository state, and that execution stopped after Phase 4 pending user confirmation.
```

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

## 8. Recommended Next Implementation Sprint

Run the **Phase 3B.2 human native GUI smoke pass** first.

Phase 3B.2 implementation is present, but Phase 4 or any next stabilization phase must not start until a human confirms native context-menu behavior, workspace routing, splash sizing, layout persistence, and any project-specific detached/output artifact behavior. User confirmation is required before Phase 4 starts because the active execution mode is `ROADMAP_EXECUTION_MODE = stop_after_each_phase`.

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
