# PyxCybSim Workbench UX Stabilization Backlog

**Status:** completed stabilization backlog for the current Workbench implementation. All recorded stabilization phases through Phase 7 are implemented, validated, and manually accepted; no stabilization phase remains open.
**Date:** 2026-06-29. **Completed:** 2026-07-03.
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
- Historical next phase at that point was Phase 4; later manual validation reopened the stabilization gate and the current next phase is Phase 3B.6.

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

- Status: implemented programmatically; subsequent human manual validation found remaining blockers now captured in Phase 3B.6.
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
- Python modules under `models/models_py/` route to the Model workspace by path without importing them.
- Standard/Advanced mode switching is visible and records mode state without changing scientific semantics.

Phase 3B.5 execution record, 2026-06-30:

- Status: implemented programmatically; native human UX acceptance remains required before Phase 4.
- Files changed: `gui/pyxcybsim_workbench/main_window.py`, `gui/pyxcybsim_workbench/services/external_editor_service.py`, new `gui/pyxcybsim_workbench/services/notebook_document_service.py`, `gui/pyxcybsim_workbench/services/workspace_routing.py`, `gui/pyxcybsim_workbench/widgets/project_tree.py`, `gui/pyxcybsim_workbench/widgets/source_editor.py`, `gui/pyxcybsim_workbench/widgets/experiment_workspace.py`, `gui/pyxcybsim_workbench/widgets/model_workspace.py`, `gui/pyxcybsim_workbench/widgets/monitor_workspace.py`, `gui/pyxcybsim_workbench/widgets/info_panel.py`, `gui/pyxcybsim_workbench/widgets/syntax_highlighters.py`, `tests/gui/test_workbench_import_smoke.py`, `tests/gui/test_workbench_source_status.py`, `tests/gui/test_workbench_project_service.py`, `tests/gui/test_workbench_external_editor_service.py`, and this backlog.
- Implementation summary: enabled horizontal tree scrolling while keeping interactive/elided columns; made the lower-left info panel a scroll area with compact selectable fields; added visible Max/Restore buttons for Experiment, Model, and Monitor; made maximize actions hide/show sibling panels so they visibly work; added a status-bar Standard/Advanced mode selector; added explicit Save buttons, dirty-state properties, and `*` tab markers to source editors; blocked dirty tab close with an inline warning; added a lightweight notebook cell-list/source editor for ordinary/detached notebooks; added notebook JSON save and detached-copy metadata services; routed ordinary notebooks to Experiment workspace and `models/models_py/*.py` to Model workspace without importing Python modules; improved Python highlighting; compacted editor headers; and enabled safe `Validate` for active `.experimentspec` plus `Validate`/`Lower` for active `.modelspec` through existing analysis services only.
- Preserved contracts: opening/selecting files does not execute simulations, notebooks, generated scripts, Modelica/FMU, R/PKNCA, or LLM providers. Classification remains path/status based and does not import arbitrary project Python. Generated artifacts are not edited in place; generated notebook editing requires an explicit detached copy.
- Validation:
  - `python -m py_compile gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/actions.py gui/pyxcybsim_workbench/widgets/project_tree.py gui/pyxcybsim_workbench/widgets/info_panel.py gui/pyxcybsim_workbench/widgets/source_editor.py gui/pyxcybsim_workbench/widgets/experiment_workspace.py gui/pyxcybsim_workbench/widgets/model_workspace.py gui/pyxcybsim_workbench/widgets/monitor_workspace.py gui/pyxcybsim_workbench/widgets/syntax_highlighters.py gui/pyxcybsim_workbench/services/external_editor_service.py gui/pyxcybsim_workbench/services/notebook_document_service.py gui/pyxcybsim_workbench/services/workspace_routing.py tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py`: exit code 0.
  - Import-origin check: first restricted sandbox attempt failed with Windows `conda.exe` access denied; managed-escalation rerun of `conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"`: exit code 0.
  - First focused test run: `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py`: exit code 1 due to a stale Windows-path raw JSON string assertion in the new detach metadata test.
  - Focused test rerun after fixing the stale assertion: same command exit code 0; log `notes/agent-runs/2026-06-30/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_tests_gui_test_workbench_source_status.py_tests_gui_te_125902.log`.
  - Installed command help: `conda run --no-capture-output -n om_env pyxcybsim-workbench --help`: exit code 0.
- Programmatic smoke evidence: offscreen Qt tests verified mode switching, visible Max/Restore controls, source-editor dirty marker and Save, dirty close blocking, notebook cell editing without execution, notebook JSON save, stable splitter layout, and interactive tree column policy.
- Skipped/manual caveats: physical native tree scrolling, visual panel delineation, click/resize feel, real external editor launch, generated notebook detach from the live context menu, layout persistence after close/reopen, and human judgment of action-bar polish still require manual desktop smoke.
- Next gate: execute Phase 3B.6. Do not start Phase 4 until file operations, truthful state, diagnostics, dirty-close behavior, notebook policy, session restore, and human manual UX acceptance pass.

### Phase 3B.6 - IDE file operations, truthful state, diagnostics, and workflow closure

Objective: close the remaining blocking UX defects before Phase 4 so the Workbench feels like a comfortable early IDE for creating, opening, editing, validating, and preparing model/experiment sources without crossing scientific-layer boundaries.

Human manual UX acceptance is mandatory before moving from Phase 3B.6 to Phase 4.

Observed defects to address:

- Project-tree context menus still lack common IDE file operations: rename, delete, reveal in file explorer, copy path, refresh, open externally, and open in the appropriate workspace.
- External file deletion is not clearly reflected in the tree; manual Refresh must be reliable and any automatic watcher must be safe and lightweight.
- Filtering hides most of `experiments/` and the user cannot see the active filter mode, hidden-path defaults, or project UI config location.
- The selected-artifact info panel can claim a file was opened in a workspace after mere selection.
- Placeholder tabs named `Model` or `Experiment` make empty workspaces look like fake documents.
- Context menus can show duplicate actions such as `Open in Model Workspace`.
- Python editability is too restrictive for ordinary project files; only generated/protected Python should be read-only by default.
- Large yellow editor banners consume too much space; status, validation, save, and diagnostics messages need compact destinations.
- Validation actions must not mutate editor buffers or mark documents dirty unless the user edited text.
- Dirty close must use a normal Save / Discard / Cancel dialog.
- Notebook cell display needs clearer code/markdown styling; generated notebooks still require detach-before-edit.
- Lower-right Messages, Diagnostics, Execution, and Logs tabs must start receiving workflow feedback.
- Session state should restore layout, open documents, active workspace, selected tree item, and Standard/Advanced mode safely.

Required visible behavior:

- Project tree supports rename, delete with confirmation, reveal in Explorer, copy path, refresh subtree/project, open externally, and role-aware open-in-workspace actions.
- Manual Refresh works after external deletion; if filesystem watching is not implemented, the UI clearly exposes Refresh and documents that watching is deferred.
- Filter mode is visible; Standard, Advanced, and Show All behavior is clear; `.pyxcybsim/workbench_ui.json` location and default hidden paths are discoverable.
- Lower-left info distinguishes selected artifact, previewed artifact, actually opened document, and active workspace document. It never says "opened" unless a tab/document exists.
- Empty Model and Experiment workspaces show compact empty states, not fake document tabs.
- Tab close buttons have professional hover/visual affordance.
- Context-menu construction is centralized enough to prevent duplicate actions.
- Generated/protected Python is read-only; ordinary project Python may be editable in Advanced mode or by explicit policy; detached Python remains editable. Classification must use safe provenance/path/status only, with no arbitrary imports.
- Persistent warning banners are removed except for blocking warnings; compact status labels, status bar messages, lower-right panels, and tooltips carry routine state.
- Validation reports to Messages/Diagnostics, does not rewrite buffers, and does not create dirty state unless the user changed text.
- Dirty tab close shows Save, Discard, and Cancel.
- Ordinary notebooks remain editable through the safe notebook editor; generated notebooks offer detach/copy before editing; detached notebooks preserve metadata.
- Notebook or Python cell execution, if introduced, is a GUI/tooling action only. It must not alter PyxCybSim scientific execution semantics and must never run merely from selection or opening.
- Lower-right Messages, Diagnostics, Execution, and Logs tabs receive validation, save, close, file-operation, external-open, and optional cell-execution feedback.
- Session restore is safe: it restores layout, open files, active workspace, selected item, and mode without executing notebooks, experiments, generated scripts, Modelica/FMU, R/PKNCA, LLM calls, or importing arbitrary Python; missing files are skipped with a clear message.

Architecture constraints:

- Widgets remain orchestration/inspection adapters over services/viewmodels.
- File operations must use a small controlled service boundary; destructive operations require confirmation and must not touch generated artifacts as if they were sources.
- Refresh/watch behavior must not mutate project scientific sources.
- Validation must call existing model/experiment services and report diagnostics; widgets must not implement parser, validator, lowering, execution, dataset, metric, notebook-execution, Modelica/FMU, R/PKNCA, or LLM semantics.
- Python/notebook execution, if added, must be explicit, controlled, and GUI/tooling scoped; it must not become a replacement for PyxCybSim experiment execution.
- Session state belongs in Workbench settings, not in `.modelspec`, `.experimentspec`, generated artifacts, datasets, metrics, or scientific outputs.

Likely editable files:

- `gui/pyxcybsim_workbench/main_window.py`
- `gui/pyxcybsim_workbench/actions.py`
- `gui/pyxcybsim_workbench/settings.py`
- `gui/pyxcybsim_workbench/widgets/project_tree.py`
- `gui/pyxcybsim_workbench/widgets/info_panel.py`
- `gui/pyxcybsim_workbench/widgets/source_editor.py`
- `gui/pyxcybsim_workbench/widgets/experiment_workspace.py`
- `gui/pyxcybsim_workbench/widgets/model_workspace.py`
- `gui/pyxcybsim_workbench/widgets/monitor_workspace.py`
- `gui/pyxcybsim_workbench/services/artifact_registry.py`
- `gui/pyxcybsim_workbench/services/source_status.py`
- `gui/pyxcybsim_workbench/services/external_editor_service.py`
- `gui/pyxcybsim_workbench/services/notebook_document_service.py`
- `gui/pyxcybsim_workbench/services/workbench_ui_config_service.py`
- optional new service/viewmodel for file operations or session state
- focused tests under `tests/gui/`
- this backlog for the Phase 3B.6 execution record

Validation commands:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py
conda run --no-capture-output -n om_env pyxcybsim-workbench --help
git diff --check -- gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/actions.py gui/pyxcybsim_workbench/settings.py gui/pyxcybsim_workbench/widgets/project_tree.py gui/pyxcybsim_workbench/widgets/info_panel.py gui/pyxcybsim_workbench/widgets/source_editor.py gui/pyxcybsim_workbench/widgets/experiment_workspace.py gui/pyxcybsim_workbench/widgets/model_workspace.py gui/pyxcybsim_workbench/widgets/monitor_workspace.py gui/pyxcybsim_workbench/services/artifact_registry.py gui/pyxcybsim_workbench/services/source_status.py gui/pyxcybsim_workbench/services/external_editor_service.py gui/pyxcybsim_workbench/services/notebook_document_service.py gui/pyxcybsim_workbench/services/workbench_ui_config_service.py tests/gui doc/pyxcybsim_workbench_ux_stabilization_backlog.md
```

Manual UX acceptance checklist:

- Tree context menu exposes rename, delete, reveal in Explorer, copy path, refresh, open externally, and appropriate workspace-open actions.
- Delete requires confirmation and Refresh handles externally deleted files without traceback.
- Current filter mode and config location are visible; Standard/Advanced/Show All behavior is understandable.
- `experiments/` filtering is explained or corrected, including why `experiments/tutorial` remains visible.
- Info panel truthfully separates selected, previewed, opened, and active document state.
- No fake `Model` or `Experiment` document tab is shown when the workspace is empty.
- Context menu has no duplicate `Open in Model Workspace` or equivalent duplicated actions.
- Ordinary project Python is not falsely marked generated/protected; generated Python remains read-only; detached Python remains editable.
- Routine editability/status messages are compact and no longer appear as large persistent editor banners.
- Validate Model Spec and Validate Experiment Spec do not mark buffers dirty unless the user edited text.
- Validation results appear in lower-right Messages/Diagnostics.
- Dirty close dialog offers Save, Discard, and Cancel.
- Notebook cell list visually distinguishes code and markdown cells.
- Generated notebook editing requires detach/copy; ordinary notebook editing remains available.
- Optional explicit cell execution, if implemented, runs only by user action and reports to Execution/Messages.
- Lower-right Messages/Diagnostics/Execution/Logs receive useful workflow feedback.
- Reopening the Workbench restores layout, open files, active workspace, selected item, and mode safely; missing files are skipped with a clear message.
- No scientific/runtime action is triggered merely by selecting, opening, restoring, or refreshing files.

Completion report requirements:

- root causes addressed;
- files inspected;
- files changed;
- file-operation and refresh/watch policy;
- filter/config transparency result;
- selected/opened/active state policy;
- workspace empty-state and tab-close behavior;
- Python and notebook editability policy;
- validation/dirty-state behavior;
- lower-right diagnostics/messages usage;
- session-restore behavior;
- tests and exit codes;
- installed command help result;
- manual UX acceptance result;
- skipped items and why;
- remaining blockers before Phase 4.

Ready-to-use Phase 3B.6 implementation prompt:

```text
Read and follow:
- AGENTS.md
- .github/copilot-instructions.md
- doc/guia_operativa_agentes_pyxcybsim.md
- doc/guia_prompt_files_copilot_codex.md
- doc/pyxcybsim_gui_workbench_meta_roadmap.md
- doc/pyxcybsim_workbench_ux_stabilization_backlog.md
- .github/prompts/action-execute-roadmap-phases.prompt.md

ROADMAP_EXECUTION_MODE = stop_after_each_phase

Task:
Implement Phase 3B.6 of the PyxCybSim Workbench UX stabilization backlog: IDE file operations, truthful state, diagnostics, and workflow closure.

Task classification:
Blocking GUI/UX stabilization. This is not a scientific/runtime feature phase.

Priority order:
1. Project tree file operations and refresh:
   - rename file;
   - delete with confirmation;
   - reveal in Windows File Explorer;
   - copy path;
   - refresh subtree/project;
   - safe handling of external deletion;
   - clear filter configuration location and active filter mode.
2. Truthful selected/opened/active state:
   - selected artifact;
   - previewed artifact;
   - opened document;
   - active workspace;
   - no false "opened in workspace" messages on mere selection.
3. Workspace tab cleanup:
   - no fake empty `Model` or `Experiment` document tabs;
   - compact empty-state panels;
   - improved close hover/visual affordance;
   - normal dirty-close dialog with Save, Discard, Cancel.
4. Editability policy:
   - generated/protected Python read-only;
   - ordinary Python editable in Advanced mode or by explicit policy;
   - detached Python editable;
   - no arbitrary imports for classification.
5. Status and diagnostics:
   - move bulky banners to status bar, compact tab labels, lower-right Messages/Diagnostics, or tooltips;
   - validation results to lower-right diagnostics/messages;
   - validation must not mutate buffers or mark them dirty unless the user edited text.
6. Notebook workflow:
   - improve notebook cell display and code/markdown styling;
   - keep ordinary notebooks editable;
   - keep generated notebooks detach-before-edit;
   - analyze and, only if small and safe, implement explicit selected-cell execution with stdout/stderr/errors in lower-right Execution/Messages;
   - otherwise move cell execution to Phase 5 with a precise architecture and validation plan.
7. Lower-right panel activation:
   - use Messages, Diagnostics, Execution, and Logs tabs for validation, save, close, file-operation, external-open, and optional cell-execution feedback.
8. Session restore:
   - restore layout, open files, active workspace, selected item, and Standard/Advanced mode;
   - skip missing/deleted files with a clear message;
   - never execute notebooks, experiments, generated scripts, external runtimes, R/PKNCA, LLM calls, or import arbitrary Python during restore.
9. Phase transition:
   - update this backlog with Phase 3B.6 status;
   - do not proceed to Phase 4 until human manual UX acceptance passes.

Constraints:
- Do not change core scientific code.
- Do not change parser, validator, lowering, execution, datasets, metrics, Modelica/FMU, notebook execution, R/PKNCA, or LLM semantics.
- Do not execute simulations, notebooks, generation, Modelica/FMU, R/PKNCA, or LLM actions merely by selecting, opening, validating, restoring, or refreshing files.
- Notebook or Python cell execution, if introduced, is a GUI/tooling action only and must be explicit.
- Do not import arbitrary project Python files for classification.
- Do not edit generated artifacts directly.
- Do not add heavy dependencies.
- Keep widgets as orchestration/inspection adapters over services/viewmodels.
- Keep non-GUI services importable without Qt unless explicitly GUI-only.

Validation:
Run focused tests:

conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py

Run installed command help:

conda run --no-capture-output -n om_env pyxcybsim-workbench --help

Run static hygiene on edited files:

git diff --check -- gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/actions.py gui/pyxcybsim_workbench/settings.py gui/pyxcybsim_workbench/widgets/project_tree.py gui/pyxcybsim_workbench/widgets/info_panel.py gui/pyxcybsim_workbench/widgets/source_editor.py gui/pyxcybsim_workbench/widgets/experiment_workspace.py gui/pyxcybsim_workbench/widgets/model_workspace.py gui/pyxcybsim_workbench/widgets/monitor_workspace.py gui/pyxcybsim_workbench/services/artifact_registry.py gui/pyxcybsim_workbench/services/source_status.py gui/pyxcybsim_workbench/services/external_editor_service.py gui/pyxcybsim_workbench/services/notebook_document_service.py gui/pyxcybsim_workbench/services/workbench_ui_config_service.py tests/gui doc/pyxcybsim_workbench_ux_stabilization_backlog.md

Manual UX acceptance:
Execute and report every Phase 3B.6 checklist item from the backlog. Phase 3B.6 is not complete without human manual UX acceptance or an explicit statement of what remains blocked.

Completion report:
Report root causes, visible UX changes, files inspected, files changed, validation commands and exit codes, log paths, installed help result, manual UX acceptance result, skipped items, remaining blockers, and confirmation that execution stopped after Phase 3B.6.
```

Phase 3B.6 execution record, 2026-06-30:

- Status: implemented programmatically; native human UX acceptance remains mandatory before Phase 4.
- Root causes addressed: selection reused opening messages; workspace empty states were fake document tabs; context-menu file operations were incomplete; ordinary Python was over-classified as generated by path/name alone; validation used the dirty-close warning path; lower-right diagnostics were underused; user-local session restore lacked project-root safety.
- Files changed: `gui/pyxcybsim_workbench/main_window.py`, `gui/pyxcybsim_workbench/widgets/project_tree.py`, `gui/pyxcybsim_workbench/widgets/info_panel.py`, `gui/pyxcybsim_workbench/widgets/source_editor.py`, `gui/pyxcybsim_workbench/widgets/experiment_workspace.py`, `gui/pyxcybsim_workbench/widgets/model_workspace.py`, `gui/pyxcybsim_workbench/services/artifact_registry.py`, `gui/pyxcybsim_workbench/services/source_status.py`, `gui/pyxcybsim_workbench/services/external_editor_service.py`, `gui/pyxcybsim_workbench/services/workbench_ui_config_service.py`, new `gui/pyxcybsim_workbench/services/file_operation_service.py`, `tests/gui/test_workbench_import_smoke.py`, `tests/gui/test_workbench_source_status.py`, `tests/gui/test_workbench_project_service.py`, `tests/gui/test_workbench_external_editor_service.py`, and this backlog.
- Implementation summary: added a controlled file-operation service for rename, delete, reveal, and copy-path actions; added root/folder/artifact context-menu actions for refresh, filter toggle, rename, delete, reveal, copy path, open externally, detach, and role-aware workspace opening; made manual Refresh handle deleted selections; exposed filter mode/config/default hidden paths through tree properties/tooltips and root info; made `experiments/` visible by default beyond only `experiments/tutorial`; made selected-item info say selected/planned/not opened until a real tab exists; removed fake `Model` and `Experiment` document tabs in favor of compact empty states; added Save/Discard/Cancel dirty-close prompting for tabs and Workbench close; moved routine source notices to compact labels; styled notebook code/markdown cells; forwarded validation results to the lower-right Diagnostics tab; added a Logs lower tab; made session restore project-root guarded and safe for layout, mode, selected item, open documents, and missing files; kept optional notebook/cell execution deferred.
- Source/editability policy: generated/protected Python is read-only only with safe provenance such as generated headers or explicit builder-generation metadata; ordinary project Python remains inspectable by default and becomes editable when opened with the Advanced-mode policy; detached Python/notebooks remain user-owned/editable; no Python modules are imported for classification.
- Preserved contracts: selecting, opening, refreshing, restoring, validating, or showing context menus does not execute simulations, notebooks, generated scripts, Modelica/FMU, R/PKNCA, or LLM providers. Generated artifacts are not edited directly; generated notebooks still require detach/copy before editing.
- Validation:
  - `python -m py_compile gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/actions.py gui/pyxcybsim_workbench/settings.py gui/pyxcybsim_workbench/widgets/project_tree.py gui/pyxcybsim_workbench/widgets/info_panel.py gui/pyxcybsim_workbench/widgets/source_editor.py gui/pyxcybsim_workbench/widgets/experiment_workspace.py gui/pyxcybsim_workbench/widgets/model_workspace.py gui/pyxcybsim_workbench/widgets/monitor_workspace.py gui/pyxcybsim_workbench/services/source_status.py gui/pyxcybsim_workbench/services/artifact_registry.py gui/pyxcybsim_workbench/services/external_editor_service.py gui/pyxcybsim_workbench/services/notebook_document_service.py gui/pyxcybsim_workbench/services/workbench_ui_config_service.py gui/pyxcybsim_workbench/services/file_operation_service.py tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py`: exit code 0.
  - Import-origin check: first restricted sandbox attempt failed with Windows `conda.exe` access denied; managed-escalation rerun of `conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"`: exit code 0.
  - First focused test run: `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py`: exit code 1 due to stale Qt/test expectations for empty-state visibility and explicit builder generated-script classification.
  - Focused test rerun after test updates: same command exit code 0; log `notes/agent-runs/2026-06-30/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_tests_gui_test_workbench_source_status.py_tests_gui_te_141024.log`.
  - Installed command help: `conda run --no-capture-output -n om_env pyxcybsim-workbench --help`: exit code 0.
  - Static hygiene: `git diff --check -- gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/actions.py gui/pyxcybsim_workbench/settings.py gui/pyxcybsim_workbench/widgets/project_tree.py gui/pyxcybsim_workbench/widgets/info_panel.py gui/pyxcybsim_workbench/widgets/source_editor.py gui/pyxcybsim_workbench/widgets/experiment_workspace.py gui/pyxcybsim_workbench/widgets/model_workspace.py gui/pyxcybsim_workbench/widgets/monitor_workspace.py gui/pyxcybsim_workbench/services/artifact_registry.py gui/pyxcybsim_workbench/services/source_status.py gui/pyxcybsim_workbench/services/external_editor_service.py gui/pyxcybsim_workbench/services/notebook_document_service.py gui/pyxcybsim_workbench/services/workbench_ui_config_service.py gui/pyxcybsim_workbench/services/file_operation_service.py tests/gui doc/pyxcybsim_workbench_ux_stabilization_backlog.md`: exit code 0.
- Programmatic smoke evidence: focused tests cover no fake Experiment/Model tabs, closable document tabs, source save/dirty markers, notebook cell editing without execution, provenance-based generated/user Python classification, truthful selected/not-opened info, visible experiments outside tutorial, UI config metadata, controlled file operations, injected file-manager reveal, missing-file external-open handling, and stable splitter layout.
- Skipped/manual caveats: native right-click context-menu feel, rename/delete confirmation dialogs, real Explorer reveal, real external editor launch, physical Refresh after external deletion, filter-mode discoverability, dirty close dialogs, session restore after real close/reopen, and full manual visual judgment require a human desktop smoke pass.
- Next gate: run the Phase 3B.6 human native GUI smoke checklist. Do not start Phase 4 until the manual checklist passes and any remaining blocking UX defects are recorded.

### Phase 3B.7 - Final Pre-Phase-4 Usability Closure

Objective: close the remaining manual-validation blockers before Phase 4 by making project-tree refresh/delete behavior reliable, enforcing Inspector read-only semantics, and making workspace document presentation mode explicit.

Entry context: manual validation after Phase 3B.6 found that external filesystem changes are not reflected reliably, Refresh can feel blocking, Delete/Supr is missing, internal file operations need immediate tree refresh, Inspector editability is too permissive, and tab/subwindow presentation mode is not clearly implemented or deferred.

Required visible behavior:

- Project tree reflects external create/delete/rename changes through a lightweight debounced watcher where available, plus a reliable manual Refresh.
- Refresh preserves expanded/selected tree state where practical and must not require collapse/expand hacks.
- Refresh should avoid repeated synchronous rebuilds that freeze the UI; watcher-driven refresh must be debounced and limitations must be visible through Messages/status properties.
- Delete/Supr on a selected file opens a clear confirmation dialog with the full path, file/folder distinction, and an explicit generated/protected warning when applicable.
- Confirmed delete removes only the selected file and refreshes the tree; cancel leaves the file untouched.
- Rename/delete/detach/save-as style internal file operations refresh the tree automatically and restore selection when practical.
- Any file opened in the Inspector is read-only. Editing belongs to Experiment/Model workspaces or explicit external editing, never the Inspector.
- Experiment and Model document presentation mode defaults to tabs. Subwindow/MDI mode may be deferred, but then the View menu must state that clearly and not pretend it works.
- The selected document presentation mode, at minimum tab mode, is persisted safely.
- No scientific/runtime action is triggered merely by selecting, opening, refreshing, deleting, restoring, or watching files.

Likely editable files:

- `gui/pyxcybsim_workbench/main_window.py`
- `gui/pyxcybsim_workbench/actions.py`
- `gui/pyxcybsim_workbench/widgets/project_tree.py`
- `gui/pyxcybsim_workbench/widgets/source_editor.py`
- `gui/pyxcybsim_workbench/widgets/experiment_workspace.py`
- `gui/pyxcybsim_workbench/widgets/model_workspace.py`
- `gui/pyxcybsim_workbench/services/file_operation_service.py`
- focused tests under `tests/gui/`
- this backlog for the Phase 3B.7 execution record

Validation commands:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py
conda run --no-capture-output -n om_env pyxcybsim-workbench --help
git diff --check -- gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/actions.py gui/pyxcybsim_workbench/widgets/project_tree.py gui/pyxcybsim_workbench/widgets/source_editor.py gui/pyxcybsim_workbench/widgets/experiment_workspace.py gui/pyxcybsim_workbench/widgets/model_workspace.py gui/pyxcybsim_workbench/services/file_operation_service.py tests/gui doc/pyxcybsim_workbench_ux_stabilization_backlog.md
```

Manual UX acceptance checklist:

- Creating a file externally becomes visible after automatic/debounced refresh or a reliable manual Refresh.
- Deleting a file externally is reflected after refresh without collapse/expand hacks.
- Refresh does not freeze the GUI for several seconds.
- Selected/expanded tree state is preserved where practical.
- Delete/Supr on a selected file opens a clear confirmation dialog.
- Confirmed delete removes the file and refreshes the tree; cancel leaves it untouched.
- Generated/protected artifacts show an explicit delete warning.
- Inspector opens all files read-only.
- Files can still be explicitly opened in Experiment or Model workspace for editing according to policy.
- Experiment/Model presentation mode is tab mode by default; subwindow mode is either real or explicitly deferred with a clear tooltip/status.
- Presentation mode state persists safely.
- Close is clean.
- No scientific/runtime action is triggered merely by selecting/opening/refreshing/watching files.

Ready-to-use Phase 3B.7 prompt:

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase

Read and follow:
- .github/prompts/action-execute-roadmap-phases.prompt.md
- AGENTS.md
- .github/copilot-instructions.md
- doc/guia_operativa_agentes_pyxcybsim.md
- doc/guia_prompt_files_copilot_codex.md
- doc/pyxcybsim_gui_workbench_meta_roadmap.md
- doc/pyxcybsim_workbench_ux_stabilization_backlog.md

Task:
Implement Phase 3B.7 of the PyxCybSim Workbench UX stabilization: final pre-Phase-4 usability closure.

Task classification:
Blocking GUI/UX stabilization in the Workbench tooling layer only.

Constraints:
- Do not change core scientific code or semantics.
- Do not execute simulations, notebooks, generation, external runtimes, R/PKNCA, Modelica/FMU, or LLM calls merely by selecting/opening/refreshing/watching files.
- Do not import arbitrary project Python modules.
- Do not edit generated artifacts directly.
- Do not add heavy dependencies.
- Keep widgets as orchestration/inspection adapters over services/viewmodels.
- Preserve the optional PySide6 runtime boundary.
- Do not proceed to Phase 4.

Implementation requirements:
1. Audit current Project tree refresh, filtering, selection preservation, context-menu/delete behavior, Inspector opening, and document-mode actions.
2. Implement lightweight debounced refresh, using `QFileSystemWatcher` if reliable and available; keep manual Refresh robust and document watcher limitations through Messages/status properties.
3. Preserve expanded/selected state across refresh where practical and refresh after internal rename/delete/detach/save-as operations.
4. Add Delete/Supr behavior for the selected file with a professional confirmation dialog and explicit generated/protected warning.
5. Enforce Inspector read-only policy for all files opened in the lower-right Inspector tab.
6. Make Experiment/Model document presentation mode explicit: tabs are real/default/persisted; subwindow mode is real or clearly disabled/deferred.
7. Update focused tests and record the Phase 3B.7 execution result in this backlog.

Validation:
Run focused tests:

conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py

Run installed command help:

conda run --no-capture-output -n om_env pyxcybsim-workbench --help

Run static hygiene:

git diff --check -- gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/actions.py gui/pyxcybsim_workbench/widgets/project_tree.py gui/pyxcybsim_workbench/widgets/source_editor.py gui/pyxcybsim_workbench/widgets/experiment_workspace.py gui/pyxcybsim_workbench/widgets/model_workspace.py gui/pyxcybsim_workbench/services/file_operation_service.py tests/gui doc/pyxcybsim_workbench_ux_stabilization_backlog.md

Completion:
Report root cause of stale/frozen tree refresh, refresh strategy, delete key behavior and safety policy, Inspector read-only enforcement, tab/subwindow mode behavior, files inspected, files changed, tests and exit codes, installed help result, manual UX acceptance result or explicit statement that only programmatic smoke was possible, remaining blockers before Phase 4, and confirmation that execution stopped after Phase 3B.7.
```

Phase 3B.7 execution record, 2026-06-30:

- Status: implemented programmatically; native human UX acceptance remains mandatory before Phase 4.
- Root causes addressed: Refresh still rebuilt the tree synchronously on every trigger with no debounce/watch strategy; Delete existed only as a context-menu action; delete confirmation did not expose source-protection context; the Inspector reused editable editor plans; document-mode actions were disabled placeholders without persisted state.
- Files changed: `gui/pyxcybsim_workbench/main_window.py`, `gui/pyxcybsim_workbench/actions.py`, `gui/pyxcybsim_workbench/widgets/source_editor.py`, `tests/gui/test_workbench_import_smoke.py`, `tests/gui/test_workbench_source_status.py`, and this backlog.
- Implementation summary: added a bounded `QFileSystemWatcher` over visible project folders/artifact parents with a debounced refresh timer; kept manual/internal refresh immediate but disabled tree updates during rebuild and preserved expansion/selection where practical; added Delete/Supr keyboard handling for selected file artifacts; replaced the delete prompt with a path/type/status confirmation dialog and explicit generated/protected warning; refreshed after internal rename/delete/detach operations; forced all lower-right Inspector openings through a read-only source-editor plan; made document presentation mode explicit as persisted tab mode and marked subwindow/MDI mode clearly deferred/disabled.
- Preserved contracts: selecting, opening, refreshing, watching, deleting, or restoring files does not validate, lower, execute, generate, run notebooks, import arbitrary project Python, launch Modelica/FMU, call R/PKNCA, or call LLM providers. Generated/protected artifacts are still not edited directly.
- Validation:
  - `python -m py_compile gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/actions.py gui/pyxcybsim_workbench/widgets/project_tree.py gui/pyxcybsim_workbench/widgets/source_editor.py gui/pyxcybsim_workbench/widgets/experiment_workspace.py gui/pyxcybsim_workbench/widgets/model_workspace.py gui/pyxcybsim_workbench/services/file_operation_service.py tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py`: exit code 0.
  - Import-origin check: first restricted sandbox attempt failed with Windows `conda.exe` access denied; managed-escalation rerun of `conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"`: exit code 0.
  - Focused tests: `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py`: exit code 0; log `notes/agent-runs/2026-06-30/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_tests_gui_test_workbench_source_status.py_tests_gui_te_175105.log`.
  - Installed command help: `conda run --no-capture-output -n om_env pyxcybsim-workbench --help`: exit code 0.
- Programmatic smoke evidence: focused tests verify the watcher/debounce properties, delete shortcut wiring, manual refresh visibility for an externally created file, Inspector read-only override even when Advanced mode would otherwise allow Python editing, explicit tab document mode, deferred subwindow action state, and source-editor read-only plan override.
- Skipped/manual caveats: native filesystem watcher behavior, perceived Refresh freeze duration on the full project, Delete/Supr confirmation appearance and cancel/confirm behavior, generated/protected delete warning copy, external deletion/rename observation, close/reopen presentation-mode persistence, and clean native close require a human desktop smoke pass.
- Next gate: run the Phase 3B.7 human native GUI smoke checklist. Do not start Phase 4 until the manual checklist passes and any remaining blocking UX defects are recorded.

### Phase 3B.8 - Refresh Performance and Current-Capability Audit

Objective: remove the remaining blocking project-tree refresh freeze and make the current Workbench capability boundary explicit before Phase 4.

Entry context: manual validation after Phase 3B.7 found that refresh can freeze the GUI for nearly a minute, execution/generation actions still show "deferred" broadly, MDI/subwindow mode appears selectable despite being deferred, and Standard versus Advanced mode behavior is not obvious enough.

Required visible behavior:

- Manual Refresh and watcher-triggered refresh must not freeze the GUI during normal source-tree updates.
- Refresh uses a fast Workbench-visible scan by default; heavier full repository traversal is separated as `Full Project Rescan`.
- Filesystem create/delete/rename changes become visible through debounced watcher refresh where available or through reliable manual Refresh without collapse/expand hacks.
- Refresh start/end/failure messages are reported in Messages/status, with duration and scope.
- Deferred execution, generation, external-runtime, terminal/database, and MDI/subwindow actions do not look enabled or working.
- Standard mode emphasizes stable declarative workflows; Advanced mode exposes advanced inspection surfaces and deferred advanced actions without weakening generated-artifact protection.
- Human manual UX acceptance remains mandatory before Phase 4.

Implementation requirements:

- Audit scanner cost, filtering, watcher event storms, tree rebuild cost, and expansion/selection preservation.
- Replace synchronous normal refresh with a background scan and main-thread tree update.
- Prune noisy or irrelevant roots during the fast scan; keep Show All / Full Rescan explicit.
- Hide deferred advanced actions in Standard mode; show them disabled with precise tooltips in Advanced mode.
- Keep MDI/subwindow mode hidden in Standard and disabled in Advanced until actually implemented.
- Update tests and this backlog with the current capability audit.

Current capability audit after Phase 3B.8:

- Implemented now: stable splitter-first layout; Project tree with standard/show-all filtering, tooltips, file colors/icons, context menu file operations, Delete/Supr confirmation, copy path, reveal in file manager, external open through a service, async fast refresh, explicit full rescan, Inspector read-only policy, workspace routing, closable Experiment/Model/Monitor tabs, editable/saveable authoritative `.experimentspec`, `.modelspec`, and safe source buffers, ordinary notebook cell-list editing without execution, generated notebook detach/copy, model/experiment validation/lower diagnostics where existing read-only services support it, layout/session basics, and status/messages feedback.
- Safe plan only: selected workflow buttons that need generation, execution, external runtime, notebook execution, builder generation, or richer monitor/database/terminal integrations. These must remain explicit and service-backed when later enabled.
- Disabled/deferred: experiment execution/run, experiment bind/lower as a full runtime workflow, runner/notebook generation from menus, builder validate/generate workflow, Modelica/FMU preflight and OMEdit integration, terminal/database panels, and MDI/subwindow document mode.
- Misleading UI fixed in this phase: deferred advanced actions are hidden in Standard mode and disabled with precise tooltips in Advanced mode; MDI/subwindow mode is not presented as a working Standard-mode choice; Refresh and Full Project Rescan are separated.

Standard versus Advanced mode audit:

- Standard currently shows the stable IDE shell for declarative `.modelspec` and `.experimentspec` workflows: tree, source workspaces, Inspector, monitor, refresh, layout, open externally, editable authoritative sources, save/dirty tracking, and safe validation/lower actions where already wired.
- Standard hides advanced/deferred builder, external-runtime, execution/generation, Tools, and MDI/subwindow surfaces so they do not look ready.
- Advanced exposes Python, notebook, builder/external inspection surfaces, detach/open-in-workspace paths, Tools, and deferred workflow commands, but those deferred commands remain disabled with tooltips.
- Generated artifacts are protected in both modes unless explicitly detached.
- Ordinary Python and ordinary notebooks may be edited only through explicit workspace policy; Inspector remains read-only in both modes.
- Builder JSON remains an advanced/source artifact; full builder validation/generation remains deferred.
- Planned mode separation for Phase 4/5: centralize action eligibility so mode affects visibility/enabled state consistently across top menus, context menus, workspace buttons, and session restore.

Validation commands:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py
conda run --no-capture-output -n om_env pyxcybsim-workbench --help
git diff --check -- gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/actions.py gui/pyxcybsim_workbench/docking.py gui/pyxcybsim_workbench/settings.py gui/pyxcybsim_workbench/modes.py gui/pyxcybsim_workbench/widgets/project_tree.py gui/pyxcybsim_workbench/widgets/experiment_workspace.py gui/pyxcybsim_workbench/widgets/model_workspace.py gui/pyxcybsim_workbench/widgets/monitor_workspace.py gui/pyxcybsim_workbench/widgets/info_panel.py gui/pyxcybsim_workbench/widgets/workspace_documents.py gui/pyxcybsim_workbench/services/artifact_registry.py gui/pyxcybsim_workbench/services/source_status.py gui/pyxcybsim_workbench/services/workbench_ui_config_service.py tests/gui doc/pyxcybsim_workbench_ux_stabilization_backlog.md
```

Manual UX acceptance checklist:

- Creating/deleting/renaming a file externally is reflected after watcher/manual refresh without a long freeze.
- Manual Refresh does not freeze the GUI for many seconds; Full Project Rescan is clearly labeled as heavier.
- Messages/status report refresh completion, duration, scope, and problems.
- Deferred execution/run/generation/external-runtime actions are not misleadingly enabled.
- MDI/subwindow mode is hidden or disabled when deferred.
- Standard/Advanced mode difference is visible and documented by UI behavior.
- Standard emphasizes stable declarative workflows; Advanced exposes advanced artifacts/actions without disabling generated-artifact protections.
- Close is clean.
- No scientific/runtime action is triggered merely by selecting/opening/refreshing files.

Completion report requirements:

- Report root cause of slow/frozen refresh, refresh strategy, measured refresh behavior, watcher/manual refresh policy, capability audit summary, Standard/Advanced audit summary, deferred actions hidden/disabled/renamed, MDI status, files inspected/changed, tests and exit codes, installed help result, manual UX acceptance result or programmatic-only caveat, remaining blockers before Phase 4, and confirmation that execution stopped before Phase 4.

Phase 3B.8 execution record, 2026-06-30:

- Status: implemented programmatically; native human UX acceptance remains mandatory before Phase 4.
- Root cause addressed: project refresh still scanned/rebuilt too much synchronously on the GUI thread, and the registry used a broad recursive walk before filtering, including inaccessible/noisy roots.
- Implementation summary: registry scanning now prunes irrelevant/noisy roots during fast scans; normal Refresh starts a background registry scan and applies the populated tree on the Qt main thread; watcher refresh remains debounced; Full Project Rescan is explicit; refresh messages include scope and duration; Standard mode hides advanced/deferred actions; Advanced mode shows them disabled with precise tooltips; MDI/subwindow mode remains deferred and not presented as working.
- Preserved contracts: refresh, selection, opening, mode switching, and action visibility do not validate, lower, execute, generate, run notebooks, import arbitrary Python, call external runtimes, or mutate generated artifacts.
- Measurement evidence: the pre-fix registry walk hit an inaccessible project-root child and failed with Windows `PermissionError`; after pruning, local registry timing completed with `fast_records=1258 seconds=3.319` and `full_records=1258 seconds=3.306`, and GUI Refresh now runs that scan in the background instead of blocking the event loop.
- Validation:
  - `python -m py_compile gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/actions.py gui/pyxcybsim_workbench/services/artifact_registry.py gui/pyxcybsim_workbench/widgets/project_tree.py tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_project_service.py`: exit code 0.
  - Focused tests: first restricted-sandbox attempt failed because Windows denied `conda.exe`; managed-escalation rerun of `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py`: wrapper `EXIT_CODE=0`; log `notes/agent-runs/2026-06-30/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_tests_gui_test_workbench_source_status.py_tests_gui_te_182449.log`.
  - Installed command help: `conda run --no-capture-output -n om_env pyxcybsim-workbench --help`: exit code 0.
  - Static hygiene: `git diff --check -- gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/actions.py gui/pyxcybsim_workbench/docking.py gui/pyxcybsim_workbench/settings.py gui/pyxcybsim_workbench/modes.py gui/pyxcybsim_workbench/widgets/project_tree.py gui/pyxcybsim_workbench/widgets/experiment_workspace.py gui/pyxcybsim_workbench/widgets/model_workspace.py gui/pyxcybsim_workbench/widgets/monitor_workspace.py gui/pyxcybsim_workbench/widgets/info_panel.py gui/pyxcybsim_workbench/widgets/workspace_documents.py gui/pyxcybsim_workbench/services/artifact_registry.py gui/pyxcybsim_workbench/services/source_status.py gui/pyxcybsim_workbench/services/workbench_ui_config_service.py tests/gui doc/pyxcybsim_workbench_ux_stabilization_backlog.md`: exit code 0.
- Next gate: Phase 3B.9 was opened because human validation still found blocking refresh freezes. Do not start Phase 4 until Phase 3B.9 human acceptance passes.

### Phase 3B.9 - Emergency Refresh Usability Fix and Backlog Realignment

Objective: keep the current `QTreeWidget` Workbench usable before Phase 4 by reducing normal refresh scope, disabling automatic refresh by default, separating fast refresh from full rescan, and recording precise refresh diagnostics. The proper native Qt tree model refactor is deferred to Phase 6.

Required visible behavior:

- `Refresh Visible Project` is the normal fast refresh and must not rebuild broad internal/development roots in Standard mode.
- `Full Project Rescan` remains explicit and heavier.
- Auto-refresh is disabled by default. If enabled, watcher behavior is conservative and debounced.
- Standard-mode tree is focused on user workflow artifacts: `.modelspec`, `.experimentspec`, `*.simulationbuilder.json`, relevant notebooks, detached/user-owned workflow scripts, `.pyxcybsim` config, and useful experiment/model folders.
- Advanced mode may expose broader Python/notebook/builder/generated/detached/external artifacts, but must still avoid pathological refresh cost.
- Refresh reports scope, item count, total duration, and phase timings for registry scan, tree plan build, tree clear/create/update, expansion restore, selection restore, watcher update, and total duration.
- Expansion/selection restoration is best-effort and may be skipped for large trees or full rescans to protect UI responsiveness.
- Deferred execution, generation, runtime, terminal/database, notebook/Python cell execution, and MDI/subwindow actions are hidden in Standard or disabled with precise tooltips in Advanced.

Phase 3B.9 execution record, 2026-06-30:

- Status: implemented programmatically; native human UX acceptance remains mandatory before Phase 4.
- Root cause addressed: Phase 3B.8 moved scanning to a worker but still rebuilt the full `QTreeWidget`, restored expansion/selection, and recalculated watchers on the Qt GUI thread. Broad Standard-mode roots also made normal refresh too large for day-to-day use.
- Implementation summary: Standard scan scope now targets workflow roots instead of broad dev roots; normal Refresh is `Refresh Visible Project`; Full Project Rescan is separated; auto-refresh is an explicit unchecked menu action; watcher paths are conservative and no longer derived by walking every tree item; worker refresh now builds the tree plan and signature off the GUI thread; unchanged snapshots skip full tree rebuild; large/full refreshes may skip expansion/selection restoration; Messages report item count and per-phase timings.
- Preserved contracts: selecting, opening, refreshing, watching, restoring, mode switching, and deferred action visibility do not validate, lower, execute, generate, run notebooks, import arbitrary project Python, call external runtimes, or mutate generated artifacts.
- Validation:
  - `python -m py_compile gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/actions.py gui/pyxcybsim_workbench/services/artifact_registry.py gui/pyxcybsim_workbench/widgets/project_tree.py tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_project_service.py`: exit code 0.
  - Focused tests: first restricted-sandbox attempt failed because Windows denied `conda.exe`; managed-escalation rerun of `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py`: wrapper `EXIT_CODE=0`; log `notes/agent-runs/2026-06-30/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_tests_gui_test_workbench_source_status.py_tests_gui_te_185618.log`.
  - Installed command help: `conda run --no-capture-output -n om_env pyxcybsim-workbench --help`: exit code 0.
  - Static hygiene: `git diff --check -- gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/actions.py gui/pyxcybsim_workbench/settings.py gui/pyxcybsim_workbench/modes.py gui/pyxcybsim_workbench/widgets/project_tree.py gui/pyxcybsim_workbench/widgets/info_panel.py gui/pyxcybsim_workbench/services/artifact_registry.py gui/pyxcybsim_workbench/services/workbench_ui_config_service.py tests/gui doc/pyxcybsim_workbench_ux_stabilization_backlog.md`: exit code 0.
- Next gate: run the Phase 3B.9 human native GUI smoke checklist. Do not start Phase 4 until normal refresh responsiveness, Auto-refresh policy, Standard tree reduction, timing diagnostics, and deferred-action clarity are manually accepted.

### Phase 4 - Integrated File Actions, External Tool UX, and Focus-Aware Workflows

Entry gate: start only after Phase 3B.9 human UX acceptance passes.

Objective: consolidate the now-partial context-menu, external-open, workspace-routing, diagnostics, and focus/action systems into a coherent Workbench command layer.

Editable files:

- `gui/pyxcybsim_workbench/actions.py`
- `gui/pyxcybsim_workbench/main_window.py`
- `gui/pyxcybsim_workbench/widgets/project_tree.py`
- `gui/pyxcybsim_workbench/services/external_editor_service.py`
- optional file-operation/session/action service files created in Phase 3B.6
- focused tests under `tests/gui/`

Acceptance criteria:

- File menu, top workflow menus, toolbar/workspace buttons, and project-tree context menus use the same action eligibility and source-protection policy.
- Context actions are role-aware, non-duplicated, and routed through services/viewmodels.
- External open, reveal-in-Explorer, copy path, refresh, rename, delete, detach, and workspace-open actions report success/failure in Messages/Diagnostics.
- Focus-aware action enablement follows the active document/workspace, not stale tree selection.
- Generated/output/external artifacts continue to surface read-only/provenance guidance before editing.
- Unsupported actions are disabled with precise tooltips/status tips.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py
conda run --no-capture-output -n om_env pyxcybsim-workbench --help
```

Manual validation: run the Phase 4 context/action/external-tool checklist only after the Phase 3B.9 acceptance baseline is green.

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
Implement Phase 4 of the PyxCybSim Workbench UX stabilization backlog: Integrated File Actions, External Tool UX, and Focus-Aware Workflows.

Task classification:
Implementation in the GUI/tooling layer only.

Affected layer:
Workbench action planning, file-operation adapters, project-tree context menus, main-window action glue, focus/action state, diagnostics routing, and external-editor source-protection UX. Widgets remain orchestration/inspection adapters only and must call existing services/plans; they must not own scientific, model, experiment, dataset, metric, Modelica/FMU, notebook, or LLM semantics.

Constraints:
- Do not implement new scientific features.
- Do not change core simulation, model, experiment, dataset, metric, Modelica/FMU, notebook, or LLM behavior.
- Do not edit `.modelspec` or `.experimentspec` sources except through explicit user-triggered editor Save already established by previous stabilization phases.
- Do not edit generated artifacts.
- Do not add heavy dependencies.
- Preserve the optional PySide6 runtime boundary.
- Do not execute simulations, notebooks, generation, external runtimes, R/PKNCA, Modelica/FMU, or LLM calls from context menus or external-open planning.
- Keep Phase 4 focused on integrating action surfaces, external-tool UX, focus-aware enablement, diagnostics, and source-protection behavior. Do not add new scientific execution semantics.

Editable files:
- gui/pyxcybsim_workbench/actions.py
- gui/pyxcybsim_workbench/main_window.py
- gui/pyxcybsim_workbench/widgets/project_tree.py
- gui/pyxcybsim_workbench/services/external_editor_service.py
- gui/pyxcybsim_workbench/services/source_status.py
- gui/pyxcybsim_workbench/services/artifact_registry.py
- optional file-operation/session/action service files created in Phase 3B.6
- tests/gui/test_workbench_import_smoke.py
- tests/gui/test_workbench_source_status.py
- tests/gui/test_workbench_project_service.py
- tests/gui/test_workbench_external_editor_service.py
- optional focused context-menu/action-state test under tests/gui/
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
1. Verify that Phase 3B.9 human acceptance passed; if not, stop and record Phase 4 as blocked.
2. Centralize role-aware action eligibility for root, folder, editable source, generated artifact, detached artifact, output artifact, external artifact, notebook, Python module, and unknown artifact nodes.
3. Make File menu, workflow menus, toolbar/workspace buttons, and project-tree context menu share the same eligibility, source-protection, and diagnostics policy.
4. Ensure external open, reveal-in-Explorer, copy path, refresh, rename, delete, detach, and open-in-workspace actions report results in lower-right Messages/Diagnostics.
5. Ensure focus-aware action enablement follows the active workspace document and degrades cleanly when no document is active.
6. Keep unsupported validation, generation, execution, detach, external runtime, notebook execution, and LLM actions disabled or service-backed only.
7. Add or update tests for action eligibility, focus-aware state, external-open protection, and diagnostics routing. Add optional Qt smoke coverage only if reliable; otherwise document skipped GUI interaction.

Validation:
Run focused tests through the repository wrapper:

conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py

Run installed command help:

conda run --no-capture-output -n om_env pyxcybsim-workbench --help

Run static hygiene:

git diff --check -- gui/pyxcybsim_workbench/actions.py gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/widgets/project_tree.py gui/pyxcybsim_workbench/services/external_editor_service.py gui/pyxcybsim_workbench/services/source_status.py gui/pyxcybsim_workbench/services/artifact_registry.py tests/gui doc/pyxcybsim_workbench_ux_stabilization_backlog.md

Manual or programmatic smoke:
Verify root/folder/source/generated/detached/notebook/output/external context menus, File menu external-open state, reveal/copy/refresh/rename/delete diagnostics, focus-aware action state after switching tabs, read-only/source-protection properties for generated/output/external artifacts, and clean close. Report exact command, result, and skipped items.

Completion report:
Report files inspected, files changed, affected layer, implementation summary, preserved contracts, explicit exclusions, validation commands and exit codes, log paths or output summaries, smoke result, roadmap updates, repository state, and that execution stopped after Phase 4 pending user confirmation.
```

Phase 4 blocked attempt, 2026-06-30:

- Status: blocked before implementation.
- Gate that failed: the Phase 4 ready-to-use prompt requires verifying that Phase 3B.9 human acceptance passed. The backlog currently records Phase 3B.9 as implemented programmatically, but still requiring native human UX acceptance before Phase 4.
- Files changed in this attempt: this backlog only.
- No GUI code, tests, project metadata, scientific sources, generated artifacts, parsers, validators, lowering, execution, dataset, metric, Modelica/FMU, notebook, R/PKNCA, or LLM behavior was changed.
- Required next action: run and record the Phase 3B.9 human native GUI smoke checklist. Re-run the Phase 4 prompt only after normal refresh responsiveness, Auto-refresh policy, Standard tree reduction, timing diagnostics, and deferred-action clarity are accepted.

Phase 4 execution record, 2026-06-30:

- Gate update: Phase 3B.9 human acceptance was provided by the user in chat, so Phase 4 was reopened and executed.
- Status: implemented programmatically; native manual UX smoke remains the required acceptance check before Phase 5.
- Implementation summary: added a Qt-free Workbench action policy service and applied it to project-tree selection, context menus, active workspace document focus, external-open state, workflow action enablement, and source-protection diagnostics.
- Files changed: `gui/pyxcybsim_workbench/services/action_policy.py`, `gui/pyxcybsim_workbench/main_window.py`, `tests/gui/test_workbench_import_smoke.py`, `tests/gui/test_workbench_project_service.py`, and this backlog.
- Preserved contracts: no simulation, parser, validator, lowering, dataset, metric, Modelica/FMU, notebook execution, R/PKNCA, LLM, or generated-artifact semantics changed.
- Validation: focused GUI sandbox tests passed with exit code 0; installed `pyxcybsim-workbench --help` passed with exit code 0; static hygiene passed with exit code 0.
- Stop rule: execution stopped after Phase 4. User confirmation and manual UX acceptance are required before Phase 5.

### Phase 5 - Executable Early IDE Closure

Objective: close the first executable IDE backlog as a professional early Workbench that can create/open/edit/save model and experiment sources, validate them, generate supported artifacts through existing services, execute internal `.experimentspec` studies by explicit user action, and populate Monitor with coherent execution feedback. This phase may wire existing services, but must not add new scientific semantics.

Editable files:

- `gui/pyxcybsim_workbench/main_window.py`
- `gui/pyxcybsim_workbench/actions.py`
- `gui/pyxcybsim_workbench/widgets/experiment_workspace.py`
- `gui/pyxcybsim_workbench/widgets/model_workspace.py`
- `gui/pyxcybsim_workbench/widgets/monitor_workspace.py`
- `gui/pyxcybsim_workbench/widgets/source_editor.py`
- `gui/pyxcybsim_workbench/widgets/project_tree.py`
- `gui/pyxcybsim_workbench/widgets/info_panel.py`
- Workbench settings/session/action services as needed
- `doc/pyxcybsim_workbench_ux_stabilization_backlog.md`
- focused tests under `tests/gui/`

Acceptance criteria:

- Professional visual style is restrained, consistent, and useful for repeated work.
- Menus, context menus, action bars, status bar, panel headers, and lower-right feedback are coherent.
- Layout/session restore is stable for geometry, splitters, open documents, active workspace, selected item, mode, and diagnostics without executing anything on restore.
- Model and Experiment workspaces can create/open/edit/save `.modelspec` and `.experimentspec` sources and run safe validation through existing parser/analysis services.
- Supported model/experiment generation actions call existing generator services only, with explicit user action, diagnostics, and generated-artifact protection.
- Internal `.experimentspec` execution is available only through existing execution services, only on explicit user action, and never from selection/open/restore.
- Advanced execution options for external/fake-first/real-runtime workflows are exposed only where services and preflight/runtime checks already exist; otherwise they remain disabled with precise tooltips.
- Monitor is populated with execution log, diagnostics, datasets, metrics, summaries, generated/exported artifacts, and provenance where existing services provide those outputs.
- Messages/Diagnostics/Execution/Logs are the primary workflow feedback locations.
- Notebook/Python cell execution, if introduced, is a GUI/tooling action only; it never runs on open/selection and never changes PyxCybSim scientific execution semantics.
- Real MDI/subwindow mode is implemented by the end of the extended backlog or removed from the Workbench completion claim.
- Manual smoke checklist result is recorded for the stabilization sprint.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py tests/gui/test_workbench_monitor_workspace.py tests/gui/test_workbench_result_artifacts.py
conda run --no-capture-output -n om_env pyxcybsim-workbench --help
git diff --check -- gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/actions.py gui/pyxcybsim_workbench/services/action_policy.py gui/pyxcybsim_workbench/widgets/project_tree.py gui/pyxcybsim_workbench/widgets/info_panel.py gui/pyxcybsim_workbench/widgets/experiment_workspace.py gui/pyxcybsim_workbench/widgets/model_workspace.py gui/pyxcybsim_workbench/widgets/monitor_workspace.py gui/pyxcybsim_workbench/widgets/source_editor.py tests/gui doc/pyxcybsim_workbench_ux_stabilization_backlog.md
```

Ready-to-use Phase 5 prompt:

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase

Read and follow:
- .github/prompts/action-execute-roadmap-phases.prompt.md
- AGENTS.md
- .github/copilot-instructions.md
- doc/guia_operativa_agentes_pyxcybsim.md
- doc/guia_prompt_files_copilot_codex.md
- doc/pyxcybsim_gui_workbench_meta_roadmap.md
- doc/pyxcybsim_workbench_ux_stabilization_backlog.md

Task:
Implement Phase 5 - Executable Early IDE Closure from `doc/pyxcybsim_workbench_ux_stabilization_backlog.md`.

Task classification:
GUI/tooling stabilization and workflow wiring only. Do not add scientific/runtime semantics.

Entry gate:
Start only after human manual UX acceptance confirms Phase 4 context/action/external-tool/focus behavior is acceptable. If acceptance is missing, stop and record Phase 5 as blocked.

Scope:
Close the first executable Workbench IDE backlog so the GUI can create/open/edit/save `.modelspec` and `.experimentspec` sources, validate them through existing services, generate supported artifacts through existing services, execute internal `.experimentspec` studies only by explicit user action where existing execution services support it, and populate Monitor/Messages/Diagnostics/Execution/Logs with clear feedback.

Constraints:
- Do not change core simulation, model, experiment, dataset, metric, parser, validator, lowering, Modelica/FMU, notebook execution, R/PKNCA, or LLM semantics.
- Do not execute simulations, notebooks, generation, external runtimes, or LLM calls on selection, open, restore, refresh, or watcher events.
- Do not edit generated artifacts directly; generated artifacts remain protected unless detached through the existing copy workflow.
- Keep widgets as orchestration/inspection adapters over services/viewmodels.
- Preserve PySide6 optional runtime boundary and do not add heavy dependencies.

Validation:
Run the Phase 5 validation commands recorded in the Phase 5 section, plus static hygiene for edited files. Report exact commands, exit codes, logs, manual smoke result or skipped manual items, files inspected, files changed, preserved contracts, and remaining blockers.
```

Phase 5 execution record, 2026-06-30:

- Gate update: Phase 4 human acceptance was provided by the user in chat, so Phase 5 was executed.
- Status: implemented programmatically; native manual UX smoke remains required before starting Phase 6.
- Implementation summary: made Standard mode expose stable model/experiment workflow actions, wired Model and Experiment workspace action bars and context/menu proxies to existing analysis, generation, and execution services, required confirmation before writes/execution, refreshed the project tree after successful generated-artifact writes, and routed workflow feedback into Diagnostics/Messages/Execution plus Monitor metadata where execution returns summaries.
- Files changed: `gui/pyxcybsim_workbench/services/action_policy.py`, `gui/pyxcybsim_workbench/main_window.py`, `gui/pyxcybsim_workbench/widgets/experiment_workspace.py`, `gui/pyxcybsim_workbench/widgets/model_workspace.py`, `tests/gui/test_workbench_import_smoke.py`, `tests/gui/test_workbench_project_service.py`, and this backlog.
- Preserved contracts: opening/selecting/restoring/refreshing still never validates, lowers, generates, executes, imports arbitrary project Python, runs notebooks, calls external runtimes, or edits generated artifacts; explicit generation/execution actions use existing services only.
- Validation: focused GUI sandbox tests passed with exit code 0; installed `pyxcybsim-workbench --help` passed with exit code 0; static hygiene passed with exit code 0.
- Stop rule: execution stopped after Phase 5. User confirmation and manual UX acceptance are required before Phase 6.

### Phase 5B - Monitor Artifacts, Scrollable Feedback, and Compact Status

Objective: correct the remaining pre-Phase-6 usability issues found in manual validation after Phase 5: pipeline success messages must not occupy editor space, lower feedback tabs must be scrollable, source editability/status must be visible in the IDE status area, and Monitor must expose execution result artifacts and an explicit export location.

Scope:

- Route successful pipeline feedback to the lower `Execution`/`Messages`/`Diagnostics` tabs instead of persistent banners above editors.
- Keep editor-area status compact, for example `Last execution: succeeded.`, while detailed logs stay in lower feedback tabs.
- Move source editability/status such as `Editable source`, read-only, generated, and inspect-only to a compact status-bar indicator.
- Make lower-right feedback tabs scrollable/read-only so long execution output, diagnostics, and logs remain inspectable.
- Populate Monitor tabs with already-materialized dataset, metric, summary, provenance, and artifact index details returned by existing execution services.
- Show where result artifacts currently live: in memory until the user explicitly exports them.
- Add `Save Artifacts` in Monitor to export already-materialized result tables and a manifest under project-local `.pyxcybsim/workbench_exports/...`.

Constraints:

- Do not change parser, validator, lowering, simulation, dataset, metric, Modelica/FMU, notebook execution, R/PKNCA, LLM, or scientific runtime semantics.
- Do not execute anything on selection, open, restore, refresh, or Monitor population.
- Do not edit generated artifacts directly.
- Exporting Monitor artifacts is an explicit user action that writes inspection copies only.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py tests/gui/test_workbench_monitor_workspace.py tests/gui/test_workbench_result_artifacts.py
conda run --no-capture-output -n om_env pyxcybsim-workbench --help
git diff --check -- gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/services/result_artifact_service.py gui/pyxcybsim_workbench/widgets/experiment_workspace.py gui/pyxcybsim_workbench/widgets/model_workspace.py gui/pyxcybsim_workbench/widgets/monitor_workspace.py tests/gui doc/pyxcybsim_workbench_ux_stabilization_backlog.md
```

Manual UX acceptance required before Phase 6:

- Execute experiment success details appear in `Execution`, not as a large editor banner.
- Validation/generation diagnostics and messages go to the lower feedback tabs.
- `Editable source`/read-only/generated/inspect-only status is visible compactly in the IDE status area.
- `Execution`, `Messages`, `Diagnostics`, and related lower tabs scroll when content is long.
- Monitor shows inspectable dataset/metric/summary/provenance/artifact details, not only counts.
- Monitor shows the export root and clearly states that artifacts are in memory until explicit export.
- `Save Artifacts` writes inspection copies and a manifest to `.pyxcybsim/workbench_exports/...`.
- Close remains clean and no scientific/runtime action is triggered merely by selecting/opening/refreshing/restoring.

Phase 5B execution record, 2026-06-30:

- Status: implemented programmatically; native manual UX smoke remains required before starting Phase 6.
- Implementation summary: converted lower feedback tabs to scrollable read-only text panes, added a compact source-status indicator to the status bar, routed pipeline details to lower tabs with compact editor status, exposed Monitor result-artifact tabs, and added explicit Monitor artifact export under `.pyxcybsim/workbench_exports`.
- Preserved contracts: no scientific semantics changed; execution/generation still require explicit user actions through existing services; Monitor export writes inspection copies only.
- Stop rule: execution stops after Phase 5B. User confirmation and manual UX acceptance are required before Phase 6.

### Phase 5C - Monitor Viewers and Export UX

Objective: make Monitor result artifacts genuinely inspectable and exportable before starting advanced execution and tree refactor work.

Observed defects:

- Monitor still showed metadata/counts more than the artifact contents.
- Datasets and metrics needed table viewers, not only dimension summaries.
- Plot recipes existed but there was no `Plots` tab.
- `Save Artifacts` needed a normal file dialog to select location, export name, and table format.
- After export, the user needed a direct way to reveal the saved folder.

Scope:

- Add read-only Qt table viewers for already-materialized dataset, metric, and summary result tables.
- Add a `Plots` tab with lightweight in-GUI previews based on existing monitor plot recipes and in-memory result tables.
- Keep plot previews as inspection only; no notebook execution, experiment execution, or scientific recomputation is triggered.
- Make `Save Artifacts` open a save dialog in normal GUI use, with CSV/JSON table export format selection.
- Keep non-interactive/test export path support for offscreen tests.
- Add `Open Export` to reveal the latest saved artifact folder through the existing file-operation adapter.
- Continue writing a manifest so exported folders can be inspected later.

Constraints:

- Do not change parser, validator, lowering, simulation, dataset, metric, Modelica/FMU, notebook execution, R/PKNCA, LLM, or scientific runtime semantics.
- Do not execute anything on selection, open, restore, refresh, or Monitor population.
- Table/plot viewers consume already-materialized in-memory result objects only.
- Exporting writes inspection copies only after explicit user action.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py tests/gui/test_workbench_monitor_workspace.py tests/gui/test_workbench_result_artifacts.py
conda run --no-capture-output -n om_env pyxcybsim-workbench --help
git diff --check -- gui/pyxcybsim_workbench/services/result_artifact_service.py gui/pyxcybsim_workbench/widgets/monitor_workspace.py tests/gui doc/pyxcybsim_workbench_ux_stabilization_backlog.md
```

Manual UX acceptance required before Phase 5D:

- Monitor `Datasets` tab shows actual table rows/columns for generated dataset artifacts.
- Monitor `Metrics`/`Summaries` show table viewers when such artifacts exist, or clear empty states when they do not.
- Monitor has a visible `Plots` tab and shows lightweight plot previews when recipes can be inferred.
- `Save Artifacts` opens a file dialog in normal GUI use and supports at least CSV and JSON table export choices.
- Export writes a manifest and table files to the chosen location/name.
- `Open Export` reveals the latest saved artifact folder.
- No scientific/runtime action is triggered merely by viewing Monitor artifacts.

Phase 5C execution record, 2026-06-30:

- Status: implemented programmatically; native manual UX smoke remains required before Phase 5D.
- Implementation summary: added display-ready result table extraction, CSV/JSON export selection, Monitor table viewers, Monitor plot preview tabs, export folder reveal, and tests for table extraction/export/viewer construction.
- Preserved contracts: no scientific semantics changed; Monitor viewers and exports inspect existing results only.
- Stop rule: execution stops after Phase 5C. User confirmation and manual UX acceptance are required before Phase 5D.

### Phase 5C.2 - Plot Controls and Export Dialog Clarification

Objective: correct the remaining Monitor UX problems before Phase 5D by making plot handling explicit, making export choices clear, and removing ambiguity from export-folder access.

Observed defects:

- The `Plots` surface looked like duplicated plot tabs rather than one controllable plot area.
- Plot variables were not user-selectable.
- Artifact export did not clearly ask for dataset, metric, and plot formats.
- Export needed at least dataset/metric table choices for `csv`, `xlsx`, and `mat`; JSON remains available as a practical interchange fallback.
- Plot export needs explicit image-format selection.
- `Open Export` was ambiguous; it should reveal the latest export folder directly.

Scope:

- Replace nested plot tabs with one `Plots` panel containing controls for recipe/table, X variable, Y variable, and plot kind.
- Keep plot controls as display-only configuration; do not modify scientific result artifacts.
- Extend export to choose separate formats for datasets, metrics, and summaries: `csv`, `xlsx`, `mat`, and `json`.
- Add plot image export choices: `none`, `png`, and `svg`.
- Keep export manifest generation.
- Rename/clarify the export-folder action as reveal/open latest export folder, using the controlled file-operation service.

Constraints:

- Do not change parser, validator, lowering, simulation, dataset, metric, Modelica/FMU, notebook execution, R/PKNCA, LLM, or scientific runtime semantics.
- Do not execute anything on selection, open, restore, refresh, Monitor viewing, or plot-control changes.
- Table/plot export writes inspection copies only after explicit user action.
- Optional writer failures must be reported as warnings/fallbacks, not hidden.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py tests/gui/test_workbench_monitor_workspace.py tests/gui/test_workbench_result_artifacts.py
conda run --no-capture-output -n om_env pyxcybsim-workbench --help
git diff --check -- gui/pyxcybsim_workbench/services/file_operation_service.py gui/pyxcybsim_workbench/services/result_artifact_service.py gui/pyxcybsim_workbench/widgets/monitor_workspace.py tests/gui doc/pyxcybsim_workbench_ux_stabilization_backlog.md
```

Manual UX acceptance required before Phase 5D:

- Monitor has one `Plots` tab/panel, not confusing duplicated plot tabs.
- Plot panel lets the user select X variable, Y variable, and plot kind.
- Changing plot controls updates the preview without executing scientific workflows.
- `Save Artifacts` opens a dialog with dataset, metric, summary, and plot image format choices.
- Dataset/metric/summary export offers at least `csv`, `xlsx`, and `mat`; JSON may remain available.
- Plot export offers image choices and writes selected plot image files when requested.
- `Reveal Export` opens the latest export folder in the system file explorer.
- No scientific/runtime action is triggered merely by viewing or configuring plots.

Phase 5C.2 execution record, 2026-06-30:

- Status: implemented programmatically; native manual UX smoke remains required before Phase 5D.
- Implementation summary: replaced nested plot tabs with a single controllable plot panel, added per-category table export formats, added plot image export, clarified export-folder reveal behavior, and added focused tests.
- Preserved contracts: no scientific semantics changed; all viewing/exporting uses already-materialized results and explicit user actions only.
- Stop rule: execution stops after Phase 5C.2. User confirmation and manual UX acceptance are required before Phase 5D.

### Phase 5D - Advanced Python and Notebook Cell Execution Controls

Objective: in Advanced mode only, provide explicit, controlled execution for user-owned Python snippets/files and notebook cells without changing PyxCybSim scientific execution semantics.

Phase 5D manual status, 2026-07-01:

- Status: partially implemented but not manually accepted.
- Phase 5D implemented only minimal isolated Python/cell execution controls: a bounded snippet subprocess, `Run Selection`, and `Run Cell` for editable user-owned Python/notebook documents.
- Manual UX validation rejected this as insufficient for real notebook workflows.
- The partial implementation must not be treated as an accepted gate for Phase 5E.

Root issue:

```text
The current execution model appears to execute cells as isolated snippets rather than through a persistent notebook kernel. Therefore, later cells do not see variables/imports/state created by earlier cells.
```

Observed gaps to resolve before Phase 5E:

- No persistent kernel state per notebook.
- No execution context shared across cells.
- No clear kernel/environment display.
- It is unclear whether execution uses the same `om_env` environment as the Workbench.
- No clear Run Selected Cells, Run Above, Run Below, or Run All workflow.
- Notebook outputs are not interpreted, rendered, or saved back into cell outputs as normal `.ipynb` outputs.
- Markdown cells are listed/editable but not rendered as Markdown previews.
- Execution messages are duplicated or over-broad between `Execution` and `Diagnostics`.
- Obsolete editor-header/status messages still appear, including text such as `Notebook cell editor. Safe writes notebook JSON; cells are never executed` and one-off failure banners such as `Notebook cell 4 failed with exit code 1`.

Preserved contracts from the partial implementation:

- No PyxCybSim scientific semantics changed.
- No execution occurs on selection, open, restore, refresh, autosave, or session restore.
- Generated/protected artifacts remain read-only unless detached.
- Standard mode hides or disables Python/notebook execution controls.

### Phase 5D.1 - Notebook Execution Architecture Audit

Status: completed as documentation/audit on 2026-07-01. This phase is planning/audit only.

Objective: audit the current notebook and Python execution implementation, decide the correct architecture for real notebook execution, and produce a ready-to-use implementation prompt for Phase 5D.2.

Scope:

- Inspect the current notebook editor, notebook document service, Python execution service, output routing, action policy, Experiment Workspace, Monitor/Execution/Diagnostics panels, and GUI tests.
- Determine how the current implementation executes notebook cells.
- Determine whether execution uses `sys.executable`, `om_env`, subprocesses, in-process `exec`, Jupyter kernels, or another mechanism.
- Decide whether Phase 5D.2 should use `jupyter_client`, `nbclient`, a subprocess-backed persistent Python kernel, or another explicit architecture.
- Prefer a real Jupyter kernel approach if available and appropriate, because it matches `.ipynb` semantics.
- Check optional dependency implications; do not silently add heavy dependencies.
- Verify whether `jupyter_client`, `ipykernel`, `nbformat`, `nbclient`, and `markdown` or an equivalent Markdown renderer are already available in `om_env` and/or project dependencies before requiring them.
- Preserve graceful degradation when notebook kernel support is unavailable.

Initial static dependency clue:

- `pyproject.toml` currently lists `ipykernel` under the optional `jupyter` extra through `["jupyterlab", "ipykernel", "widgetsnbextension", "jupyterlab_widgets"]`.
- `jupyter_client`, `nbformat`, `nbclient`, and `markdown` are not listed directly in `pyproject.toml`; Phase 5D.1 must verify actual `om_env` availability before treating transitive packages as reliable requirements.

Required output of Phase 5D.1:

- current implementation diagnosis;
- kernel/session architecture decision;
- dependency/preflight decision;
- notebook output model design;
- message routing policy;
- save/output persistence policy;
- Advanced/Standard mode policy;
- safety constraints;
- tests/validation plan;
- ready-to-use prompt for Phase 5D.2.

Editable files:

- `doc/pyxcybsim_workbench_ux_stabilization_backlog.md`, only if the audit records findings or updates the Phase 5D.2 prompt.

Read-only context files:

- `pyproject.toml`
- `gui/pyxcybsim_workbench/main_window.py`
- `gui/pyxcybsim_workbench/actions.py`
- `gui/pyxcybsim_workbench/services/notebook_document_service.py`
- `gui/pyxcybsim_workbench/services/python_execution_service.py`
- `gui/pyxcybsim_workbench/services/action_policy.py`
- `gui/pyxcybsim_workbench/widgets/experiment_workspace.py`
- `gui/pyxcybsim_workbench/widgets/source_editor.py`
- `gui/pyxcybsim_workbench/widgets/monitor_workspace.py`
- `tests/gui/*`

Acceptance criteria:

- The audit identifies the current execution mechanism and why it fails real notebook semantics.
- The audit chooses an explicit kernel/session architecture and records fallback behavior if dependencies are missing.
- The audit defines how outputs, execution counts, kernel state, and UI messages will be represented before implementation starts.
- No GUI code, tests, dependencies, scientific code, generated artifacts, notebooks, or runtime semantics are modified.

Phase 5D.1 audit record, 2026-07-01:

- Status: completed; documentation-only update.
- Affected layer: Workbench GUI/tooling services and widgets, not PyxCybSim scientific runtime.
- Files changed: this backlog only.
- Current implementation diagnosis:
  - `gui/pyxcybsim_workbench/services/python_execution_service.py` runs each selected snippet through `subprocess.run([sys.executable, "-c", request.code], ...)`.
  - `gui/pyxcybsim_workbench/widgets/source_editor.py` routes both `Run Selection` and notebook `Run Cell` through that snippet service.
  - `gui/pyxcybsim_workbench/services/notebook_document_service.py` intentionally only reads/writes notebook JSON and says it never executes cells or invokes a Jupyter kernel.
  - Notebook cell source edits are saved back to JSON, but outputs and `execution_count` are not modeled, captured, updated, or saved.
  - Tests currently cover isolated stdout/stderr capture, Advanced-only control enablement, safe notebook cell source editing, and generated/detached protection; they do not cover persistent notebook state or notebook output semantics.
- Root cause confirmed: the current Workbench execution model is isolated process execution via `sys.executable -c`, not a persistent notebook kernel/session. Later cells cannot see variables/imports/state from earlier cells.
- Kernel/session architecture decision:
  - Phase 5D.2 should implement a non-Qt notebook kernel/session service backed by `jupyter_client`.
  - Prefer a real Jupyter kernel over `nbclient` for interactive Workbench execution because `jupyter_client` exposes persistent session state, interrupt/restart, kernel status, execution counts, stdout/stderr, `execute_result`, `display_data`, and errors through the normal kernel messaging protocol.
  - Use `nbclient` only as a reference/fallback for full-notebook batch execution semantics, not as the primary GUI interaction engine.
  - Do not keep the current one-shot subprocess model for notebook cells except as a degraded Python-snippet fallback for `.py` text if no kernel support is available.
  - Manage one explicit kernel session per user-owned/detached notebook path. The session is created only by explicit user action and is shut down/restarted/interrupted by explicit user action.
  - Prefer the `om_env` kernelspec when available; otherwise fall back only to a clearly reported available Python kernelspec or mark notebook execution unavailable.
- Dependency/preflight decision:
  - `pyproject.toml` declares `ipykernel` only through the optional `jupyter` extra; it does not directly declare `jupyter_client`, `nbformat`, `nbclient`, or `markdown`.
  - `om_env.yml` includes `jupyterlab` and `ipykernel`, which generally bring the Jupyter kernel stack into the validated local environment.
  - `tools/agent/preflight_runtime.py jupyter` currently checks `nbformat`, `nbconvert`, `nbclient`, and `jupyter`, but not `jupyter_client` or `ipykernel`; Phase 5D.2 should either extend preflight coverage or add a Workbench-local dependency check.
  - Managed dependency evidence on 2026-07-01:
    - `conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py jupyter` passed after managed escalation for the expected Windows Conda permission symptom.
    - `jupyter_client`, `ipykernel`, `nbformat`, and `nbclient` are importable in `om_env`.
    - `markdown` is not importable in `om_env`.
    - Available kernels include `python3`, `openmodelica`, and `om_env`.
  - Required runtime for Phase 5D.2: `jupyter_client`, `ipykernel`, and `nbformat`.
  - Optional runtime for Phase 5D.2: `nbclient` for reference/full-notebook validation compatibility; `markdown` or another renderer only if richer Markdown preview is implemented.
  - Graceful degradation: if kernel dependencies or an acceptable Python kernelspec are unavailable, show a user-facing dependency/preflight failure in `Diagnostics`, keep notebook execution controls disabled, and preserve editing/detach/save behavior.
- Notebook output model design:
  - Extend the notebook document model to preserve full cell dictionaries and expose code-cell outputs and `execution_count` in addition to normalized source.
  - Convert kernel IOPub messages into nbformat-compatible output objects: stream output for stdout/stderr, `execute_result`, `display_data` when feasible, and error outputs with traceback.
  - Update only the in-memory notebook document during execution; write outputs to disk only on explicit Save.
  - Track cell-level status and kernel execution count separately from source dirty state.
- Message routing policy:
  - `Execution`: start/end, cell label/range, elapsed time, stdout, non-diagnostic stderr, kernel status changes, short result summaries.
  - `Diagnostics`: tracebacks, kernel startup failures, dependency/preflight failures, malformed notebook JSON, failed interrupt/restart, safety/protection violations, and full error details.
  - `Messages`: file open/save, detach, kernel started/restarted/interrupted, refresh/export/file-operation status, and non-error workflow information.
  - Do not duplicate full traceback/error text in both `Execution` and `Diagnostics`; put only a short failure summary in `Execution`.
  - Remove obsolete editor-header banners from the notebook execution path and use compact status bar/lower-tab feedback.
- Save/output persistence policy:
  - Opening, selecting, restoring, refreshing, autosaving, or switching cells must not execute code.
  - Execution updates in-memory cell outputs only.
  - Explicit Save writes notebook JSON, including source changes, outputs, and execution counts.
  - Clear Outputs is explicit, affects in-memory outputs first, and persists only on explicit Save.
- Advanced/Standard mode policy:
  - Standard mode hides or disables notebook kernel controls and preserves read-only/generated protection.
  - Advanced mode exposes Run Cell, Run Selected Cells, Run Above, Run Below, Run All, Restart Kernel, Interrupt Kernel, Clear Outputs, and kernel/environment status only for editable user-owned/detached notebooks.
  - Detached notebooks are user-owned/editable/executable; generated/protected notebooks must be detached first.
- Safety constraints:
  - Notebook execution is GUI/tooling functionality only.
  - It does not replace `.experimentspec` execution and must not change parser, validator, lowering, simulation, dataset, metric, Modelica/FMU, R/PKNCA, LLM, or external-runtime semantics.
  - It must clearly show Python executable, kernelspec, working directory, and kernel status.
  - It must support interruption and restart and must report dead kernels clearly.
- Phase 5D.2 validation plan:
  - Add focused GUI/service tests through `tools/agent/run_tests.py`.
  - Cover persistent kernel state, Cell 2 seeing variables/imports from Cell 1, Markdown not executing, output JSON persistence after Save, generated/protected notebook protection, no execution on open/restore/refresh, dependency-unavailable fallback, interrupt/restart state transitions where testable, `pyxcybsim-workbench --help`, and static hygiene.
- Explicit exclusions completed:
  - No GUI code changed.
  - No tests changed.
  - No dependencies changed.
  - No `pyproject.toml` or `om_env.yml` changes.
  - No notebooks, generated artifacts, scientific code, or runtime semantics changed.
- Validation:
  - `git diff --check -- doc/pyxcybsim_workbench_ux_stabilization_backlog.md`
  - Exit code: 0.
  - Output summary: no output; static diff whitespace check passed.

Validation for a documentation-only Phase 5D.1 update:

```powershell
git diff --check -- doc/pyxcybsim_workbench_ux_stabilization_backlog.md
```

Ready-to-use Phase 5D.1 prompt:

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase

Read and follow:
- .github/prompts/action-execute-roadmap-phases.prompt.md
- AGENTS.md
- .github/copilot-instructions.md
- doc/guia_operativa_agentes_pyxcybsim.md
- doc/guia_prompt_files_copilot_codex.md
- doc/pyxcybsim_gui_workbench_meta_roadmap.md
- doc/pyxcybsim_workbench_ux_stabilization_backlog.md

Task:
Execute Phase 5D.1 - Notebook Execution Architecture Audit from `doc/pyxcybsim_workbench_ux_stabilization_backlog.md`.

Task classification:
Planning/audit only. Do not implement notebook execution, edit GUI code, edit tests, modify dependencies, alter pyproject.toml, or change scientific/runtime semantics.

Scope:
Audit the current notebook editor, notebook document service, Python execution service, output routing, action policy, Experiment Workspace, Monitor/Execution/Diagnostics panels, tests, and dependency declarations. Diagnose the current isolated-snippet execution model and decide the Phase 5D.2 architecture for persistent notebook execution.

Required output:
Update the backlog with current implementation diagnosis, kernel/session architecture decision, dependency/preflight decision, output model design, message routing policy, save/output persistence policy, Advanced/Standard mode policy, safety constraints, tests/validation plan, and a ready-to-use Phase 5D.2 implementation prompt.

Validation:
git diff --check -- doc/pyxcybsim_workbench_ux_stabilization_backlog.md
```

### Phase 5D.2 - Persistent Kernel Notebook Execution

Status: partially accepted. Persistent kernel state and basic explicit execution are manually accepted enough to proceed, but rich outputs, plots, Markdown rendering, scrollable multi-cell notebook presentation, and Monitor capture/export remain incomplete until Phase 5D.2b is accepted.

Objective: implement real notebook execution semantics for user-owned/detached notebooks in Advanced mode.

Scope:

- Add a persistent kernel/session per explicitly started notebook, using a non-Qt `jupyter_client`-backed service selected in Phase 5D.1.
- Expose explicit notebook execution actions only in Advanced mode.
- Capture notebook outputs into the in-memory notebook document model and save them only through explicit Save.
- Preserve generated/protected notebook read-only behavior until the user detaches a user-owned copy.
- Keep notebook execution as GUI/tooling functionality, separate from `.experimentspec` execution and scientific runtime layers.
- Prefer the `om_env` kernelspec when available and show the selected kernel/executable/working directory before execution.
- Preserve graceful degradation if `jupyter_client`, `ipykernel`, `nbformat`, or an acceptable kernelspec is unavailable.

Acceptance criteria:

- A notebook has a persistent kernel/session when explicitly started.
- Running Cell 2 can use variables/imports/state defined by Cell 1.
- Kernel/environment is visible in the UI: Python executable path, kernel name/spec if available, working directory, and status `not started`, `starting`, `idle`, `busy`, `interrupted`, or `dead`.
- Execution is explicit only: Run Cell, Run Selected Cells, Run Above, Run Below, Run All, Restart Kernel, Interrupt Kernel, and Clear Outputs.
- No execution occurs on open, selection, restore, refresh, autosave, or session restore.
- Markdown cells render/preview Markdown and do not run as Python.
- Code cell outputs are captured and written back into the in-memory notebook document: stdout/stderr streams, `execute_result`, `display_data` when feasible, error traceback, and `execution_count`.
- Save writes updated notebook JSON including outputs.
- Generated/protected notebooks remain read-only until detached.
- Detached notebooks are user-owned, editable, and executable.
- Standard mode hides or disables notebook execution controls.
- Advanced mode exposes execution controls with clear tooltips and status.

Expected validation for Phase 5D.2:

```powershell
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py jupyter
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_notebook_kernel_service.py tests/gui/test_workbench_python_execution_service.py tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py
conda run --no-capture-output -n om_env pyxcybsim-workbench --help
git diff --check -- gui/pyxcybsim_workbench/services/python_execution_service.py gui/pyxcybsim_workbench/services/notebook_document_service.py gui/pyxcybsim_workbench/services/notebook_kernel_service.py gui/pyxcybsim_workbench/services/__init__.py gui/pyxcybsim_workbench/widgets/source_editor.py gui/pyxcybsim_workbench/main_window.py tests/gui/test_workbench_notebook_kernel_service.py tests/gui/test_workbench_python_execution_service.py tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py doc/pyxcybsim_workbench_ux_stabilization_backlog.md
```

Automated/manual validation coverage for Phase 5D.2 includes:

- persistent kernel state;
- Cell 2 seeing variables/imports from Cell 1;
- Markdown cells not executing as Python;
- outputs stored in notebook JSON;
- generated/protected notebooks staying protected;
- no execution on open/restore/refresh;
- static hygiene.

Phase 5D.2 implementation record (2026-07-01):

- Files inspected: `.github/prompts/action-execute-roadmap-phases.prompt.md`, `doc/pyxcybsim_workbench_ux_stabilization_backlog.md`, `tools/agent/preflight_runtime.py`, `gui/pyxcybsim_workbench/services/notebook_document_service.py`, `gui/pyxcybsim_workbench/services/python_execution_service.py`, `gui/pyxcybsim_workbench/services/__init__.py`, `gui/pyxcybsim_workbench/widgets/source_editor.py`, `gui/pyxcybsim_workbench/main_window.py`, `tests/gui/test_workbench_python_execution_service.py`, `tests/gui/test_workbench_import_smoke.py`, `tests/gui/test_workbench_source_status.py`, and related GUI test references.
- Files changed: `gui/pyxcybsim_workbench/services/notebook_kernel_service.py`, `gui/pyxcybsim_workbench/services/notebook_document_service.py`, `gui/pyxcybsim_workbench/services/__init__.py`, `gui/pyxcybsim_workbench/widgets/source_editor.py`, `tests/gui/test_workbench_notebook_kernel_service.py`, `tests/gui/test_workbench_import_smoke.py`, and this backlog.
- Implementation summary: added a non-Qt `jupyter_client` notebook kernel/session service with persistent state, dependency/kernelspec preflight, kernel info/status, message-to-output conversion, Execution/Diagnostics formatting, restart/interrupt/shutdown, and graceful degradation. Extended the notebook document model to carry `outputs` and `execution_count`, update code-cell execution results, clear outputs, and save output-bearing notebook JSON only through explicit Save. Wired Advanced-only notebook controls for Run Cell, Run Selected, Run Above, Run Below, Run All, Restart, Interrupt, and Clear Outputs. Added a safe Markdown preview fallback and skipped Markdown cells during execution.
- Preserved contracts: notebook execution remains Workbench GUI/tooling only; `.experimentspec` execution, parser/validator/lowering, simulation, datasets, metrics, Modelica/FMU, R/PKNCA, LLM, and external-runtime semantics were not changed. Opening, selection, restore, refresh, autosave, and save do not execute notebooks. Generated/protected notebooks remain non-executable until detached.
- Dependency/preflight decision: no project dependencies were added. Workbench-local preflight requires `jupyter_client`, `ipykernel`, `nbformat`, and a supported Python kernelspec (`om_env` preferred, then `python3`). If unavailable, kernel-backed controls are disabled with a user-facing message; Clear Outputs remains available in Advanced mode because it does not require a kernel.
- Message routing: notebook stdout/stderr/result summaries go to `Execution`; tracebacks, startup failures, dependency failures, and execution diagnostics go to `Diagnostics`; kernel start/restart/interrupt and clear-output workflow messages go to `Messages`. Obsolete notebook editor banners were removed from the editor header/status text.
- Validation: first non-escalated Conda preflight failed with Windows sandbox `NotWritableError` for `.conda_envs_dir_test`; rerun with managed escalation passed, exit 0. Focused tests first failed, exit 1, due a missing `json` import in the new test; fixed and reran successfully, exit 0, log `notes/agent-runs/2026-07-01/pytest_sandbox_tests_gui_test_workbench_notebook_kernel_service.py_tests_gui_test_workbench_python_execution_s_134908.log`. `pyxcybsim-workbench --help` passed, exit 0. Static hygiene passed, exit 0.
- Manual UX acceptance: pending. A human must still confirm kernel visibility/status, persistent state across cells, block/range actions, Markdown preview behavior, output persistence after Save, protected-notebook behavior, and non-duplicated lower-tab routing before Phase 5E can start unless notebook execution is explicitly deferred.
- Next recommended action: Phase 5D.2b addresses the rich-output, plots, scrollable UI, Markdown, and Monitor-capture gaps found during manual Phase 5D.2 validation. Phase 5E remains gated until Phase 5D.2b is manually accepted or notebook execution is explicitly deferred.

Ready-to-use Phase 5D.2 prompt:

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase

Read and follow:
- .github/prompts/action-execute-roadmap-phases.prompt.md
- AGENTS.md
- .github/copilot-instructions.md
- doc/guia_operativa_agentes_pyxcybsim.md
- doc/guia_prompt_files_copilot_codex.md
- doc/pyxcybsim_gui_workbench_meta_roadmap.md
- doc/pyxcybsim_workbench_ux_stabilization_backlog.md

Task:
Implement Phase 5D.2 - Persistent Kernel Notebook Execution from `doc/pyxcybsim_workbench_ux_stabilization_backlog.md`.

Task classification:
Implementation in the Workbench GUI/tooling layer only. Do not change PyxCybSim scientific/runtime semantics.

Entry gate:
Start only from the completed Phase 5D.1 audit record in this backlog. If the audit record is missing, stale, or contradicted by current code, stop and report the mismatch.

Affected layer:
Workbench GUI/tooling services, source editor widgets, lower feedback tabs, and focused GUI tests. Notebook execution remains separate from `.experimentspec` execution, parser/validator/lowering, simulation, datasets, metrics, Modelica/FMU, R/PKNCA, LLM, and external runtime semantics.

Editable files:
- `gui/pyxcybsim_workbench/services/python_execution_service.py`, only if the existing snippet service needs to be preserved or renamed around the new notebook kernel service.
- `gui/pyxcybsim_workbench/services/notebook_document_service.py`
- `gui/pyxcybsim_workbench/services/notebook_kernel_service.py`
- `gui/pyxcybsim_workbench/services/__init__.py`
- `gui/pyxcybsim_workbench/widgets/source_editor.py`
- `gui/pyxcybsim_workbench/main_window.py`, only if lower-tab/status/mode wiring must be updated.
- `tests/gui/test_workbench_python_execution_service.py`
- `tests/gui/test_workbench_import_smoke.py`
- `tests/gui/test_workbench_source_status.py`
- `tests/gui/test_workbench_notebook_kernel_service.py`
- `doc/pyxcybsim_workbench_ux_stabilization_backlog.md`

Read-only context files:
- `pyproject.toml`
- `om_env.yml`
- `tools/agent/preflight_runtime.py`
- `tools/agent/run_notebook.py`
- `gui/pyxcybsim_workbench/actions.py`
- `gui/pyxcybsim_workbench/services/action_policy.py`
- `gui/pyxcybsim_workbench/services/workspace_routing.py`
- `gui/pyxcybsim_workbench/services/source_status.py`
- `gui/pyxcybsim_workbench/widgets/experiment_workspace.py`
- `gui/pyxcybsim_workbench/widgets/monitor_workspace.py`
- `tests/gui/*`

Implementation requirements:
- Add a non-Qt notebook kernel/session service backed by `jupyter_client`.
- Manage one explicit kernel session per editable user-owned/detached notebook path.
- Prefer the `om_env` kernelspec when available; otherwise use a clearly reported available Python kernelspec or disable notebook execution with a dependency/preflight diagnostic.
- Show kernel/environment details in the UI: Python executable path, kernel name/spec, working directory, and status `not started`, `starting`, `idle`, `busy`, `interrupted`, or `dead`.
- Add explicit Advanced-mode notebook actions: Run Cell, Run Selected Cells, Run Above, Run Below, Run All, Restart Kernel, Interrupt Kernel, and Clear Outputs.
- Never execute on open, selection, restore, refresh, autosave, save, or session restore.
- Markdown cells render/preview as Markdown or a safe plain-text fallback and must not execute as Python.
- Convert Jupyter kernel messages into nbformat-compatible output objects: stdout/stderr stream, `execute_result`, `display_data` where feasible, error traceback, and `execution_count`.
- Store outputs and execution counts in the in-memory notebook document model; write them to notebook JSON only through explicit Save.
- Generated/protected notebooks remain read-only and non-executable until detached.
- Detached notebooks are user-owned, editable, and executable.
- Preserve the existing bounded snippet execution behavior for editable `.py` selections unless replacing it is explicitly necessary; do not regress Standard-mode protection.
- Route messages according to the backlog policy: short execution summaries to `Execution`, full tracebacks/dependency failures to `Diagnostics`, routine workflow events to `Messages`.
- Remove or replace obsolete notebook execution header/status messages with compact status bar/lower-tab feedback.
- Keep widgets as orchestration adapters; put kernel/session behavior in non-Qt services for focused tests.

Constraints:
- Do not change `.experimentspec` execution semantics.
- Do not change parser, validator, lowering, simulation, dataset/export, metrics, Modelica/FMU, R/PKNCA, LLM, or external-runtime behavior.
- Do not edit generated artifacts directly.
- Do not add new dependencies or edit `pyproject.toml`/`om_env.yml` in this phase unless the audit is explicitly reopened and the user approves dependency changes.
- If required kernel dependencies are unavailable, implement graceful degradation and stop before claiming notebook execution support.

Validation:
Run dependency preflight first:

conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py jupyter

Run focused GUI/service tests through the canonical wrapper:

conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_notebook_kernel_service.py tests/gui/test_workbench_python_execution_service.py tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py

Run installed command smoke:

conda run --no-capture-output -n om_env pyxcybsim-workbench --help

Run static hygiene:

git diff --check -- gui/pyxcybsim_workbench/services/python_execution_service.py gui/pyxcybsim_workbench/services/notebook_document_service.py gui/pyxcybsim_workbench/services/notebook_kernel_service.py gui/pyxcybsim_workbench/services/__init__.py gui/pyxcybsim_workbench/widgets/source_editor.py gui/pyxcybsim_workbench/main_window.py tests/gui/test_workbench_notebook_kernel_service.py tests/gui/test_workbench_python_execution_service.py tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py doc/pyxcybsim_workbench_ux_stabilization_backlog.md

Manual UX acceptance required after implementation:
- Cell 2 can use variables/imports/state from Cell 1.
- Kernel/environment/status are visible and update plausibly.
- Run Cell, Run Selected Cells, Run Above, Run Below, Run All, Restart Kernel, Interrupt Kernel, and Clear Outputs are explicit and Advanced-only.
- Markdown cells preview without executing.
- Outputs and execution counts appear in cells and are saved only after explicit Save.
- Generated/protected notebooks remain non-executable until detached.
- No execution occurs on open, selection, restore, refresh, autosave, save, or session restore.
- Execution/Diagnostics/Messages routing is compact and non-duplicated.

Completion:
Update this backlog with Phase 5D.2 status, files inspected, files changed, implementation summary, preserved contracts, validation commands and exit codes, output/log summaries, skipped checks, unresolved risks, manual UX acceptance status, and the next recommended phase. Stop after Phase 5D.2.
```

### Phase 5D.2b - Notebook Output Rendering, Scrollable Notebook UI, Markdown Rendering, and Monitor Capture

Status: implemented with automated validation passing; manual UX acceptance pending. This phase is not yet accepted as a Phase 5E gate.

Objective: complete the usable notebook workflow on top of the Phase 5D.2 persistent kernel execution by rendering outputs and plots inline, rendering Markdown, replacing the one-cell-only presentation with a scrollable multi-cell notebook view, and allowing notebook outputs to be captured into Monitor without changing PyxCybSim scientific runtime semantics.

Scope:

- Render notebook cell outputs inline under the producing cell, including stdout/stderr streams, `execute_result`, `display_data`, `error`, `text/plain`, `text/html`, `image/png`, and `image/svg+xml` where feasible.
- Preserve output objects in the in-memory notebook document and write them to `.ipynb` only through explicit Save.
- Show multiple editable cells in a vertical scroll area with a clear selected cell, code/Markdown distinction, cell output area, execution count/status, and compact cell-level controls.
- Render Markdown cells through Qt native Markdown APIs when available; use a safe fallback without adding a Markdown dependency unless the native API proves insufficient.
- Preserve Phase 5D.2 explicit actions: Run Cell, Run Selected Cells, Run Above, Run Below, Run All, Restart Kernel, Interrupt Kernel, and Clear Outputs.
- Add capture of selected/current notebook outputs to Monitor; an all-session capture is acceptable as an initial fallback if selective capture is clearly labeled.
- In Monitor, group notebook outputs by notebook path, session/kernel id when available, cell index, output type, timestamp, execution count, and short label.
- Add Monitor tabs/views for Notebook Outputs, Plots, and Provenance / Execution Log for captured notebook outputs.
- Make Monitor export apply to the active notebook-output artifact group and write inspection copies only: text/JSON, PNG/SVG images when present, and a provenance manifest.

Dependency decision:

- First prefer Qt native APIs: `QTextDocument`/`QTextBrowser.setMarkdown`, `QTextBrowser.setHtml`, `QLabel`/`QPixmap` for `image/png`, and Qt SVG support if available.
- Do not add a Markdown dependency if native Qt is sufficient for initial Markdown rendering.
- If a Markdown package is needed later, prefer exactly one package, `markdown-it-py`, unless the user chooses otherwise. Do not add both `markdown-it-py` and `markdown`.
- Do not add heavy dependencies such as JupyterLab embedding, WebEngine, Monaco, QScintilla, or browser views in this phase without explicit approval.

Standard/Advanced policy:

- Standard mode hides/disables notebook and Python execution controls.
- Standard mode may still show `.experimentspec` Monitor artifacts produced by established execution services.
- Advanced mode exposes notebook/Python execution and Monitor capture only for editable user-owned/detached notebooks/scripts.
- Generated/protected notebooks remain read-only and non-executable until detached.

Safety contract:

- Notebook rendering and capture are GUI/tooling functionality only.
- This phase must not change `.experimentspec` parser/validator/lowering/execution semantics, simulation semantics, dataset/metric/summaries semantics, Modelica/FMU behavior, R/PKNCA behavior, LLM behavior, or generated artifact semantics.
- Opening, selecting, refreshing, restoring, saving, or exporting a notebook must never execute code.
- Plot rendering must display already-captured outputs and must not recompute plots.
- Kernel restart/interrupt/shutdown remain explicit user actions.

Validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py jupyter
conda run --no-capture-output -n om_env python -c "import jupyter_client, ipykernel, nbformat; print('notebook kernel deps ok')"
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_notebook_kernel_service.py tests/gui/test_workbench_notebook_document_service.py tests/gui/test_workbench_monitor_workspace.py tests/gui/test_workbench_result_artifacts.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py
conda run --no-capture-output -n om_env pyxcybsim-workbench --help
git diff --check -- pyproject.toml om_env.yml gui/pyxcybsim_workbench/services/notebook_document_service.py gui/pyxcybsim_workbench/services/notebook_kernel_service.py gui/pyxcybsim_workbench/services/notebook_output_model.py gui/pyxcybsim_workbench/services/monitor_capture_service.py gui/pyxcybsim_workbench/services/result_artifact_service.py gui/pyxcybsim_workbench/services/__init__.py gui/pyxcybsim_workbench/widgets/source_editor.py gui/pyxcybsim_workbench/widgets/monitor_workspace.py tests/gui/test_workbench_notebook_kernel_service.py tests/gui/test_workbench_notebook_document_service.py tests/gui/test_workbench_monitor_workspace.py tests/gui/test_workbench_result_artifacts.py tests/gui/test_workbench_import_smoke.py doc/pyxcybsim_workbench_ux_stabilization_backlog.md
```

Manual UX acceptance required:

- notebook opens in a scrollable multi-cell view with several cells visible when space permits;
- code cells show source and outputs inline;
- Markdown cells render/preview Markdown and never execute as Python;
- executing later cells still sees earlier kernel state;
- Run Cell, Run Selected, Run Above, Run Below, Run All, Restart, Interrupt, and Clear Outputs remain explicit and Advanced-only;
- stdout/stderr/text/numeric results and plots appear under the producing cell;
- saved outputs reopen without re-execution;
- selected/current notebook outputs can be captured into Monitor;
- Monitor shows captured Notebook Outputs and Plots and exports inspection copies plus a manifest;
- Standard mode hides/disables notebook execution controls;
- no execution occurs on open, selection, restore, refresh, save, or export.

Phase 5D.2b implementation record (2026-07-01):

- Dependency decision: no Markdown/output-rendering package was added. `QTextBrowser.setMarkdown` is available in the current PySide6/Qt runtime, so native Qt Markdown rendering is sufficient for this phase. No changes were made to `pyproject.toml` or `om_env.yml`.
- Files inspected: `AGENTS.md`, `.github/copilot-instructions.md`, `.github/prompts/action-execute-roadmap-phases.prompt.md`, `doc/guia_operativa_agentes_pyxcybsim.md`, `doc/guia_prompt_files_copilot_codex.md`, `doc/pyxcybsim_gui_workbench_meta_roadmap.md`, this backlog, `pyproject.toml`, `om_env.yml`, `tools/agent/preflight_runtime.py`, `gui/pyxcybsim_workbench/widgets/source_editor.py`, `gui/pyxcybsim_workbench/widgets/monitor_workspace.py`, `gui/pyxcybsim_workbench/services/notebook_document_service.py`, `gui/pyxcybsim_workbench/services/notebook_kernel_service.py`, `gui/pyxcybsim_workbench/services/result_artifact_service.py`, and focused GUI tests.
- Files changed: `gui/pyxcybsim_workbench/services/monitor_capture_service.py`, `gui/pyxcybsim_workbench/services/__init__.py`, `gui/pyxcybsim_workbench/widgets/source_editor.py`, `gui/pyxcybsim_workbench/widgets/monitor_workspace.py`, `tests/gui/test_workbench_notebook_document_service.py`, `tests/gui/test_workbench_import_smoke.py`, `tests/gui/test_workbench_monitor_workspace.py`, and this backlog. Existing Phase 5D.2 files remain part of the dirty worktree from the prior phase.
- Implementation summary: added a scrollable multi-cell notebook view while retaining the left cell index, rendered code-cell outputs inline under each producing cell, rendered Markdown cells with native Qt Markdown preview, rendered `stream`, `error`, `text/plain`, `text/html`, `image/png`, and basic SVG/HTML outputs where Qt can display them, preserved explicit Save-only output persistence, added global and cell-level output capture controls, added a non-Qt notebook-output capture/export service, and added Monitor tabs for captured Notebook Outputs, Plots, Provenance, and explicit export.
- Monitor capture policy: capture is selected/current-cell based from the notebook editor. Captured outputs are grouped with notebook path, cell index, output index, output type, MIME type, timestamp, execution count, label, and metadata/data keys. Export writes text/HTML, PNG/SVG when available, per-output JSON, and `notebook_outputs_manifest.json` as inspection copies only.
- Preserved contracts: notebook rendering/capture remains Workbench GUI/tooling only. No changes were made to `.experimentspec` execution, parser/validator/lowering, simulation, dataset/metric/summaries semantics, Modelica/FMU, R/PKNCA, LLM, or generated artifact semantics. Opening, selection, refresh, restore, save, and export still do not execute notebooks.
- Validation: non-escalated Conda preflight failed with the known Windows sandbox `NotWritableError`; managed-escalation rerun passed, exit 0. Kernel dependency and Qt Markdown check passed, exit 0, reporting `notebook kernel deps ok` and `qt setMarkdown True`. Primary focused tests first failed, exit 1, due an incorrect test assertion that treated the tab widget itself as a child scroll area; fixed and reran successfully, exit 0, log `notes/agent-runs/2026-07-01/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_tests_gui_test_workbench_notebook_kernel_service.py_te_142703.log`. Additional GUI tests passed, exit 0, log `notes/agent-runs/2026-07-01/pytest_sandbox_tests_gui_test_workbench_source_status.py_tests_gui_test_workbench_project_service.py_tests_gui_142725.log`. `pyxcybsim-workbench --help` passed, exit 0. Static hygiene passed, exit 0.
- Manual UX acceptance: pending/partially accepted. Human validation says the notebook workflow works substantially better and is accepted as the current baseline for scrollable output rendering, plots, Markdown preview, and Monitor capture/export, but remaining UX defects were recorded after validation.
- Remaining blockers before Phase 5E: GUI blocking during long-running notebook execution is a blocker for Phase 5D.3. Notebook editor ergonomics, commands, shortcuts, configuration, and Monitor capture UX are split into Phase 5D.4. Phase 5E must not start until Phase 5D.3 and Phase 5D.4 receive manual acceptance, unless the user explicitly defers Phase 5D.4 and records that deferral.

Ready-to-use Phase 5D.2b prompt:

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase

Read and follow:
- .github/prompts/action-execute-roadmap-phases.prompt.md
- AGENTS.md
- .github/copilot-instructions.md
- doc/guia_operativa_agentes_pyxcybsim.md
- doc/guia_prompt_files_copilot_codex.md
- doc/pyxcybsim_gui_workbench_meta_roadmap.md
- doc/pyxcybsim_workbench_ux_stabilization_backlog.md

Task:
Implement Phase 5D.2b - Notebook Output Rendering, Scrollable Notebook UI, Markdown Rendering, and Monitor Capture from `doc/pyxcybsim_workbench_ux_stabilization_backlog.md`.

Task classification:
Workbench GUI/tooling notebook usability and Monitor integration only. Do not change PyxCybSim scientific/runtime semantics.

Entry gate:
Start only from Phase 5D.2 persistent kernel execution. If persistent kernel execution is missing or contradicted by code, stop and report.

Scope:
Render notebook outputs and plots inline, provide a scrollable multi-cell notebook UI, render Markdown through native Qt or safe fallback, capture selected/current notebook outputs into Monitor, and export captured notebook outputs as inspection copies.

Constraints:
No changes to `.experimentspec` execution, parser/validator/lowering, simulation, datasets/metrics semantics, Modelica/FMU, R/PKNCA, LLM, or generated artifact semantics. Do not add dependencies unless native Qt is insufficient and dependency policy is followed.

Validation:
Run the Phase 5D.2b validation block recorded in this backlog, then update the backlog with status, dependency decision, files changed, validation exit codes/logs, manual UX status, and next recommended phase. Stop after Phase 5D.2b.
```

### Phase 5D.3 - Notebook Execution Responsiveness and Feedback Policy

Status: implemented programmatically on 2026-07-01; manually accepted by the user on 2026-07-01 after follow-up fixes for Qt thread-affinity, Monitor export defaults, and redundant editor-header execution feedback. Phase 5E still requires Phase 5D.4 implementation and manual acceptance.

Objective: ensure notebook execution is asynchronous from the Workbench GUI perspective and enforce clean routing for notebook execution, kernel state, messages, diagnostics, and compact status without changing PyxCybSim scientific/runtime semantics.

Observed defects:

- Long-running notebook cells appear to block the GUI because the Qt widget calls `NotebookKernelSession.execute(...)` directly and waits for Jupyter IOPub/shell messages on the GUI thread.
- `Interrupt` and `Restart` behavior must remain clear while a cell/range is running.
- Status/header text such as `Ready. Kernel not started.`, `Notebook cell editor. Safe writes notebook JSON; cells are never executed`, and cell failure banners must not occupy bulky editor-header space.
- Feedback routing needs a complete policy pass so normal execution output, diagnostics, and workflow messages do not duplicate full content across tabs.

Architecture plan:

- Keep non-Qt services responsible for notebook document, kernel/session, execution protocol, and output conversion: `notebook_kernel_service.py`, `notebook_document_service.py`, and output/capture services.
- Add a Qt-owned worker orchestration layer using `QThread`/worker signals for long-running cell/range execution.
- The worker may call the non-Qt kernel service but must not mutate widgets directly.
- Main-thread slots receive normalized execution events and update cell outputs, execution counts, compact status, and lower feedback tabs.
- Do not run user code in the Qt GUI thread. User code remains inside the Jupyter kernel process.
- Prevent conflicting concurrent execution in the same notebook kernel. Multiple-notebook execution remains deferred unless naturally supported by separate widget/session instances.

Implementation scope:

- Make Run Cell, Run Selected, Run Above, Run Below, and Run All non-blocking from the GUI perspective.
- Emit/route execution started, per-cell started, stdout/stderr/display/error output events, per-cell completed, range completed, kernel status, interrupt/restart success/failure where testable.
- Keep `Interrupt` available during execution.
- Disable `Restart` during active execution with a precise explanation, or require safe confirmation if later implemented.
- Mark same-notebook concurrent execution as blocked with clear status.
- Clean up worker/thread state on completion and controlled widget close.
- Route normal state changes and informational messages to `Messages` or `Execution`; failures and full traceback/error detail to `Diagnostics`.
- Preserve in-memory output updates and explicit Save-only notebook JSON persistence.

Feedback-routing policy:

- `Execution`: cell/range start and end, stdout, non-diagnostic stderr, elapsed time, short result summary, and kernel busy/idle transitions relevant to execution.
- `Diagnostics`: tracebacks, kernel startup failure, kernel death, failed interrupt/restart, malformed notebook JSON, dependency/preflight failure, safety/protection violations, and full error details.
- `Messages`: kernel not started/ready/idle informational messages, notebook opened/saved/detached, successful kernel started/restarted/interrupted, output captured/exported, and non-error workflow information.
- Do not duplicate full messages across tabs. If a cell fails, `Execution` gets a short summary such as `Cell 4 failed`; `Diagnostics` gets the full traceback/error details.

Constraints:

- Do not implement Phase 5D.4, Phase 5E, or Phase 6 in this phase.
- Do not add dependencies unless an audit proves one is required; if so, stop and ask first.
- Do not edit `pyproject.toml` or `om_env.yml` unless explicitly approved.
- Do not change `.experimentspec` execution semantics, parser/validator/lowering, simulation engines, dataset/metric/summaries, Modelica/FMU, R/PKNCA, LLM, or generated artifact semantics.
- No scientific/runtime action may be triggered by notebook open, select, restore, refresh, save, or export.
- Generated/protected notebooks remain non-executable unless detached. Standard mode keeps notebook execution hidden/disabled. Detached/user-owned notebooks may execute only through explicit Advanced-mode actions.

Likely editable files:

- `doc/pyxcybsim_workbench_ux_stabilization_backlog.md`
- `gui/pyxcybsim_workbench/widgets/source_editor.py`
- `gui/pyxcybsim_workbench/widgets/notebook_execution_worker.py`
- `gui/pyxcybsim_workbench/services/notebook_kernel_service.py`
- `gui/pyxcybsim_workbench/services/notebook_document_service.py`, only if output/status update support needs adjustment
- `gui/pyxcybsim_workbench/widgets/experiment_workspace.py`, only if lower-panel routing consistency requires it
- `gui/pyxcybsim_workbench/widgets/monitor_workspace.py`, only if routing/status consistency requires it
- `tests/gui/test_workbench_notebook_kernel_service.py`
- `tests/gui/test_workbench_notebook_document_service.py`
- `tests/gui/test_workbench_import_smoke.py`
- `tests/gui/test_workbench_monitor_workspace.py`

Validation commands:

```powershell
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py jupyter
conda run --no-capture-output -n om_env python -c "import jupyter_client, ipykernel, nbformat; print('notebook kernel deps ok')"
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_notebook_kernel_service.py tests/gui/test_workbench_notebook_document_service.py tests/gui/test_workbench_monitor_workspace.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py
conda run --no-capture-output -n om_env pyxcybsim-workbench --help
git diff --check -- doc/pyxcybsim_workbench_ux_stabilization_backlog.md gui/pyxcybsim_workbench/services/notebook_kernel_service.py gui/pyxcybsim_workbench/widgets/source_editor.py gui/pyxcybsim_workbench/widgets/notebook_execution_worker.py tests/gui/test_workbench_notebook_kernel_service.py tests/gui/test_workbench_import_smoke.py
```

Manual UX acceptance checklist:

- running a slow cell does not freeze the Workbench GUI;
- while a cell runs, the notebook can still scroll;
- while a cell runs, lower panels remain inspectable;
- Interrupt remains available and reports success/failure clearly;
- Restart remains available with safe behavior or is clearly disabled with explanation;
- running a range/all cells shows progress/status;
- kernel status changes are visible and compact;
- `ready. kernel not started` and similar messages appear in Messages/status, not as a bulky editor header;
- stdout/result output appears in the producing cell as before;
- errors appear in the producing cell and route full traceback to Diagnostics;
- Execution does not duplicate full traceback text;
- Diagnostics does not duplicate normal stdout/status text;
- generated/protected notebooks still cannot execute unless detached;
- no execution occurs on open, selection, restore, refresh, save, or export;
- close is clean even if a kernel exists or a run was recently interrupted.

Completion report requirements:

- root cause of GUI blocking;
- asynchronous execution strategy and worker/thread design;
- kernel status routing and feedback-routing policy changes;
- stale editor-header messages removed or routed compactly;
- same-notebook concurrent execution policy;
- interrupt/restart behavior;
- files inspected and changed;
- dependency/preflight checks, tests, installed command help, static hygiene, exit codes, and log paths where available;
- manual UX acceptance result or explicit programmatic-only caveat;
- remaining blockers before Phase 5D.4;
- confirmation that execution stopped after Phase 5D.3.

Ready-to-use Phase 5D.3 prompt:

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase

Read and follow:
- .github/prompts/action-execute-roadmap-phases.prompt.md
- AGENTS.md
- .github/copilot-instructions.md
- doc/guia_operativa_agentes_pyxcybsim.md
- doc/guia_prompt_files_copilot_codex.md
- doc/pyxcybsim_gui_workbench_meta_roadmap.md
- doc/pyxcybsim_workbench_ux_stabilization_backlog.md

Task:
Implement Phase 5D.3 - Notebook Execution Responsiveness and Feedback Policy from `doc/pyxcybsim_workbench_ux_stabilization_backlog.md`.

Task classification:
Workbench GUI/tooling stabilization only. Improve notebook execution responsiveness and feedback routing. Do not change PyxCybSim scientific/runtime semantics.

Scope:
Move notebook cell/range execution off the Qt GUI thread with a Qt-safe worker pattern. Route normalized execution/kernel events to main-thread widget updates and lower feedback tabs. Prevent same-notebook concurrent execution. Keep Interrupt usable and Restart safe/clearly disabled while execution is active. Preserve explicit execution only and Save-only output persistence.

Constraints:
Do not implement Phase 5D.4, Phase 5E, or Phase 6. Do not change `.experimentspec`, simulation, datasets, metrics, Modelica/FMU, R/PKNCA, LLM, dependencies, generated artifact semantics, `pyproject.toml`, or `om_env.yml`.

Validation:
Run the Phase 5D.3 validation block recorded in this backlog. Update the backlog with status, files changed, validation exit codes/logs, manual UX status, and next recommended phase. Stop after Phase 5D.3.
```

Phase 5D.3 implementation record (2026-07-01):

- Root cause of GUI blocking: the notebook editor called `NotebookKernelSession.execute(...)` directly from Qt button handlers. That service waits for Jupyter IOPub and shell messages in blocking loops, so long-running cells could block the GUI thread even though user code itself runs in the separate Jupyter kernel process.
- Asynchronous execution strategy: added a Qt worker object in `gui/pyxcybsim_workbench/widgets/notebook_execution_worker.py` and moved cell/range execution to a `QThread`. The worker calls the existing non-Qt kernel service and emits Qt signals for range start, cell start, kernel info, output events, cell completion, range completion, and failure. Main-thread slots update widgets, cell outputs, compact status, and lower feedback tabs.
- Service event support: extended `notebook_kernel_service.py` with a non-Qt `NotebookKernelExecutionEvent` callback so IOPub status/stdout/stderr/display/error events can be observed without importing Qt or mutating widgets.
- Feedback policy changes: Execution receives run/cell start, stdout/stderr snippets, and final summaries; Diagnostics receives full failure details; Messages receives workflow/status information such as kernel start, skipped interrupt, and blocked concurrent execution. Full tracebacks are not duplicated into Execution.
- Stale editor-header routing: `Ready. Kernel not started.` remains compact status text and is represented by kernel/status properties; bulky execution/failure messages are routed through lower tabs via `_record_python_execution`/`_report_to_main_window_tab`.
- Same-notebook concurrency policy: if a run is active, new Run Cell/Run Selected/Run Above/Run Below/Run All requests are blocked for that notebook and reported to `Messages`/status. The current implementation does not implement cross-notebook scheduling beyond each widget owning its own session/worker.
- Interrupt/restart behavior: Interrupt remains enabled during active execution and requests kernel interrupt/worker abort. Restart is disabled while execution is active with the tooltip/status explanation `Restart is disabled while notebook execution is active; interrupt first.`
- Worker lifecycle: worker/thread references are stored in editor state, cleaned on range completion, and interrupted/waited briefly during widget destruction before kernel shutdown. Widget mutation is only performed by main-thread slots.
- Files inspected: `AGENTS.md`, `.github/copilot-instructions.md`, `.github/prompts/action-execute-roadmap-phases.prompt.md`, `doc/guia_operativa_agentes_pyxcybsim.md`, `doc/guia_prompt_files_copilot_codex.md`, `doc/pyxcybsim_gui_workbench_meta_roadmap.md`, this backlog, `gui/pyxcybsim_workbench/widgets/source_editor.py`, `gui/pyxcybsim_workbench/services/notebook_kernel_service.py`, `gui/pyxcybsim_workbench/services/notebook_document_service.py`, `tests/gui/test_workbench_import_smoke.py`, and `tests/gui/test_workbench_notebook_kernel_service.py`.
- Files changed: this backlog, `gui/pyxcybsim_workbench/services/notebook_kernel_service.py`, `gui/pyxcybsim_workbench/widgets/source_editor.py`, new `gui/pyxcybsim_workbench/widgets/notebook_execution_worker.py`, `tests/gui/test_workbench_import_smoke.py`, and `tests/gui/test_workbench_notebook_kernel_service.py`.
- Preserved contracts: no changes to `.experimentspec` execution, parser/validator/lowering, simulation engines, dataset/metric/summaries, Modelica/FMU, R/PKNCA, LLM, generated artifact semantics, dependencies, `pyproject.toml`, or `om_env.yml`. Notebook open/select/restore/refresh/save/export still do not execute code. Outputs remain in memory until explicit Save.
- Validation:
  - Import-origin check passed, exit 0; `core` resolves to this checkout.
  - `conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py jupyter` passed, exit 0.
  - `conda run --no-capture-output -n om_env python -c "import jupyter_client, ipykernel, nbformat; print('notebook kernel deps ok')"` passed, exit 0.
  - Primary focused tests first failed during development on missing `QThread` import and async smoke-test timing/render assumptions; fixed and reran.
  - `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_notebook_kernel_service.py tests/gui/test_workbench_notebook_document_service.py tests/gui/test_workbench_monitor_workspace.py` passed, exit 0, log `notes/agent-runs/2026-07-01/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_tests_gui_test_workbench_notebook_kernel_service.py_te_191413.log`.
  - `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py` passed, exit 0, log `notes/agent-runs/2026-07-01/pytest_sandbox_tests_gui_test_workbench_source_status.py_tests_gui_test_workbench_project_service.py_tests_gui_191458.log`.
  - `conda run --no-capture-output -n om_env pyxcybsim-workbench --help` passed, exit 0.
  - `git diff --check -- doc/pyxcybsim_workbench_ux_stabilization_backlog.md gui/pyxcybsim_workbench/services/notebook_kernel_service.py gui/pyxcybsim_workbench/widgets/source_editor.py gui/pyxcybsim_workbench/widgets/notebook_execution_worker.py tests/gui/test_workbench_notebook_kernel_service.py tests/gui/test_workbench_import_smoke.py` passed, exit 0.
- Manual UX acceptance: pending. A human must confirm slow-cell GUI responsiveness, notebook scrolling during execution, lower-panel inspectability, Interrupt behavior, Restart disabled/explanation behavior, progress/status for range execution, compact kernel status, correct lower-tab routing, generated/protected notebook safety, no execution on open/select/restore/refresh/save/export, and clean close after an active or interrupted run.
- Remaining blockers before Phase 5D.4: manual UX acceptance of Phase 5D.3. Phase 5D.4 remains planned and unimplemented. Phase 5E remains blocked until Phase 5D.3 and Phase 5D.4 are manually accepted, unless Phase 5D.4 is explicitly deferred and recorded.
- Stop rule: execution stops after Phase 5D.3. Do not proceed to Phase 5D.4, Phase 5E, or Phase 6 without user confirmation.

Phase 5D.3 manual-validation follow-up, 2026-07-01:

- Manual finding: `Run All` progressed through a notebook but the Workbench exited near the end. Console output showed repeated Qt thread-affinity violations: `QObject: Cannot create children for a parent that is in a different thread` involving `QTextDocument`, followed by kernel shutdown after the parent process exited.
- Classification: Workbench GUI/threading regression introduced by Phase 5D.3 worker orchestration, not a PyxCybSim scientific/runtime failure and not a Jupyter kernel execution semantic change.
- Root cause: worker signals were connected to local Python callables in `source_editor.py`. PySide did not guarantee delivery through a receiver `QObject` in the GUI thread, so those callables could run in the worker thread and touch lower-tab/editor Qt widgets.
- Fix: added a GUI-thread `QObject` bridge with `@Slot` methods and queued connections for worker range/cell/output/kernel/completion signals. Only bridge slots mutate widgets; the worker continues to call non-Qt kernel services off the GUI thread.
- Validation after fix:
  - `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_notebook_kernel_service.py` passed, exit 0, log `notes/agent-runs/2026-07-01/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_tests_gui_test_workbench_notebook_kernel_service.py_192647.log`.
  - `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_notebook_kernel_service.py tests/gui/test_workbench_notebook_document_service.py tests/gui/test_workbench_monitor_workspace.py` passed, exit 0, log `notes/agent-runs/2026-07-01/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_tests_gui_test_workbench_notebook_kernel_service.py_te_192721.log`.
  - `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py` passed, exit 0, log `notes/agent-runs/2026-07-01/pytest_sandbox_tests_gui_test_workbench_source_status.py_tests_gui_test_workbench_project_service.py_tests_gui_192758.log`.
  - `conda run --no-capture-output -n om_env pyxcybsim-workbench --help` passed, exit 0.
- Manual UX acceptance remains pending: rerun `Run All` manually and confirm the Qt thread-affinity console warnings no longer appear, the Workbench no longer exits, outputs/status still update, Interrupt remains available, and close is clean.

Phase 5D.3 manual-validation follow-up 2, 2026-07-01:

- Manual findings: Monitor dataset export wrote `.txt` files even when a table format was selected; plot/image export exposed a `none` option that should not exist in the user-facing dialog; notebook run feedback appeared correctly in the lower `Execution` tab but also appeared redundantly above the notebook editor.
- Classification: Workbench GUI/export UX and feedback-routing issues, not scientific/runtime or notebook-kernel semantic failures.
- Fixes:
  - Treat direct mapping/list/tuple result artifacts as exportable tables in `result_artifact_service.py` so selected dataset/metric/summary formats are respected instead of falling back to `str(artifact).txt`.
  - Remove the user-facing `none` option from the Monitor plot export combo and default plot image export to `png`; internal no-dialog paths may still use `none` only as explicit configuration/test control.
  - Keep notebook execution feedback in lower tabs/properties and stop writing run-cell/range messages to the upper `source_editor_save_status` label. The initial `Ready. Kernel not started.` text is no longer shown above the notebook editor.
- Validation after fix:
  - `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_monitor_workspace.py tests/gui/test_workbench_result_artifacts.py` passed, exit 0, log `notes/agent-runs/2026-07-01/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_tests_gui_test_workbench_monitor_workspace.py_tests_gu_195329.log`.
  - `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_notebook_kernel_service.py tests/gui/test_workbench_notebook_document_service.py tests/gui/test_workbench_monitor_workspace.py` passed, exit 0, log `notes/agent-runs/2026-07-01/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_tests_gui_test_workbench_notebook_kernel_service.py_te_195409.log`.
  - `conda run --no-capture-output -n om_env pyxcybsim-workbench --help` passed, exit 0.
- Manual UX acceptance remains pending: confirm Monitor exports datasets in the selected format, plot export offers only concrete formats, and notebook execution feedback appears in `Execution`/status but not as a redundant editor-header message.

### Phase 5D.4 - Notebook Editor Ergonomics, Commands, Shortcuts, Configuration, and Monitor Capture UX

Status: implemented programmatically on 2026-07-01; manual UX acceptance pending. Manual acceptance is required before Phase 5E unless the user explicitly defers this phase and records the deferral.

Objective: polish notebook editing ergonomics, commands, shortcuts, local configuration, menus, toolbar organization, and Monitor capture/selection UX after asynchronous execution is accepted.

Scope:

- Markdown cells should normally show rendered Markdown; source display is acceptable only before render/execute/preview.
- Add project-local Workbench config at `.pyxcybsim/config.json`; use it for configurable visible notebook cell width, defaulting to approximately 88 characters.
- Add document-scroll/command mode so no cell editor captures scroll focus and the whole notebook scrolls naturally.
- Add Esc command mode behavior and Enter edit mode behavior.
- Add `Experiment > Notebook > ...` submenu for notebook actions.
- Define common notebook/editor shortcuts: `Ctrl+Enter` Run Cell, `Shift+Enter` Run Cell and Advance if implemented, `Esc` command mode, `Enter` edit mode, and search/replace shortcuts where supported.
- Later document shortcuts in basic help.
- Reorganize notebook action buttons into a compact toolbar/container with important visible actions: Run All, Run Cell and Below, Run Above Cell, Restart, Interrupt. Move less common actions under a `...` menu.
- Add Split Cell action.
- Make top-level `Capture Outputs` capture all notebook outputs; per-cell capture captures only the active/current cell output.
- Add Monitor notebook selector and cell selector above tabs for captured notebook outputs.
- Clarify export wording: export applies to selected notebook and captured cells, or active Monitor tab/artifact group according to explicit UI wording.
- State clearly that captures are session-local and lost when the Workbench exits unless explicitly exported.
- Add an `Edit` menu to the right of `File` with Undo, Redo, Cut, Copy, Paste, Select All, Find, Replace, Find Next, and Find Previous. Disable unsupported items with precise tooltips if full Find/Replace is too large.

Exclusions:

- Do not change scientific/runtime semantics, generated artifact semantics, or notebook execution protocol beyond already-accepted 5D.3 behavior.
- Edit-menu work may be deferred to a later common-editor phase if it grows beyond notebook ergonomics.

Phase 5D.4 implementation record (2026-07-01):

- Implemented notebook editor ergonomics in the Qt layer only. Markdown cells now default to rendered preview, with source shown when entering edit mode. The notebook starts in document/command mode so cell editors do not retain scroll focus; `Esc` returns to command mode and `Enter` enters edit mode for the selected cell.
- Added project-local Workbench configuration reader `gui/pyxcybsim_workbench/services/workbench_config_service.py` for `.pyxcybsim/config.json`. Notebook cell width defaults to 88 characters and honors `{"notebook": {"cell_width_chars": <int>}}` within a bounded UI-only range.
- Reorganized the notebook action toolbar into a compact `notebook_action_toolbar`: visible actions are Run All, Run Below, Run Above, Restart, Interrupt, and Capture All; less common actions are available under `...`. Added Split Cell support through notebook JSON document helpers, clearing split code-cell outputs/execution counts without executing code.
- Added notebook shortcuts in the editor: `Ctrl+Enter`/`Ctrl+Return` Run Cell, `Shift+Enter`/`Shift+Return` Run Cell and Advance, `Esc` command mode, and `Enter` edit mode when the scroll/document surface has focus.
- Added `Experiment > Notebook` submenu with notebook action entries that delegate to the active notebook widget when a matching safe button is available. Added an `Edit` menu immediately after `File` with Undo, Redo, Cut, Copy, Paste, Select All, and disabled Find/Replace/Find Next/Find Previous actions carrying precise tooltips.
- Updated capture policy: the top notebook `Capture All` action captures all notebook outputs; per-cell Capture still captures only that cell.
- Added Monitor notebook/cell selectors above captured notebook-output tabs. Captures are labelled as session-local and export uses the selected notebook/cell set. Result-artifact Monitor tabs hide the notebook selector controls.
- Files inspected: `AGENTS.md`, `.github/copilot-instructions.md`, `.github/prompts/action-execute-roadmap-phases.prompt.md`, `doc/guia_operativa_agentes_pyxcybsim.md`, `doc/guia_prompt_files_copilot_codex.md`, `doc/pyxcybsim_gui_workbench_meta_roadmap.md`, this backlog, `gui/pyxcybsim_workbench/actions.py`, `gui/pyxcybsim_workbench/main_window.py`, `gui/pyxcybsim_workbench/widgets/source_editor.py`, `gui/pyxcybsim_workbench/widgets/monitor_workspace.py`, `gui/pyxcybsim_workbench/services/notebook_document_service.py`, `gui/pyxcybsim_workbench/services/workbench_ui_config_service.py`, `tests/gui/test_workbench_import_smoke.py`, `tests/gui/test_workbench_monitor_workspace.py`, and `tests/gui/test_workbench_notebook_document_service.py`.
- Files changed: this backlog, `gui/pyxcybsim_workbench/actions.py`, `gui/pyxcybsim_workbench/services/notebook_document_service.py`, new `gui/pyxcybsim_workbench/services/workbench_config_service.py`, `gui/pyxcybsim_workbench/widgets/source_editor.py`, `gui/pyxcybsim_workbench/widgets/monitor_workspace.py`, `tests/gui/test_workbench_import_smoke.py`, `tests/gui/test_workbench_monitor_workspace.py`, and `tests/gui/test_workbench_notebook_document_service.py`.
- Preserved contracts: no changes to `.experimentspec` execution, parser/validator/lowering, simulation engines, datasets/metrics semantics, Modelica/FMU, R/PKNCA, LLM, generated artifact semantics, notebook kernel execution protocol, dependencies, `pyproject.toml`, or `om_env.yml`. Notebook open/select/restore/refresh/save/export still do not execute code.
- Validation:
  - Non-escalated Conda test command failed with the known Windows sandbox `conda.exe` access-denied condition; managed-escalation rerun used the same command.
  - Initial focused tests failed during development, exit 1, log `notes/agent-runs/2026-07-01/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_tests_gui_test_workbench_notebook_document_service.py__200910.log`, because hidden toolbar menu buttons had no Qt parent after compaction; fixed by parenting hidden command buttons to the toolbar.
  - `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_notebook_document_service.py tests/gui/test_workbench_monitor_workspace.py` passed, exit 0, log `notes/agent-runs/2026-07-01/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_tests_gui_test_workbench_notebook_document_service.py__201100.log`.
  - `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_notebook_kernel_service.py tests/gui/test_workbench_notebook_document_service.py tests/gui/test_workbench_monitor_workspace.py tests/gui/test_workbench_result_artifacts.py` passed, exit 0, log `notes/agent-runs/2026-07-01/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_tests_gui_test_workbench_notebook_kernel_service.py_te_201143.log`.
  - `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py` passed, exit 0, log `notes/agent-runs/2026-07-01/pytest_sandbox_tests_gui_test_workbench_source_status.py_tests_gui_test_workbench_project_service.py_tests_gui_201225.log`.
  - `conda run --no-capture-output -n om_env pyxcybsim-workbench --help` passed, exit 0.
  - `git diff --check` passed, exit 0.
- Manual UX acceptance: pending. Human validation should confirm rendered Markdown default/source edit toggle, natural document scrolling/command mode, `Esc`/`Enter` behavior, `Ctrl+Enter` and `Shift+Enter` behavior, compact toolbar/menu actions, Split Cell, `.pyxcybsim/config.json` width behavior, top-level Capture All versus per-cell Capture, Monitor notebook/cell selectors and session-local/export wording, Edit menu presence/tooltips, and no regressions in 5D.3 asynchronous execution.
- Remaining blocker before Phase 5E: manual UX acceptance of Phase 5D.4. Do not proceed to Phase 5E until accepted or explicitly deferred and recorded.

Phase 5D.4 manual-validation follow-up, 2026-07-02:

- Manual findings: `.pyxcybsim/config.json` did not exist in the project root and notebook width did not appear constrained to the 88-character default; notebook shortcuts did not appear to respond; capturing a second notebook replaced the previously captured notebook in Monitor; cell block height could not be resized by mouse; the notebook cell-index pane could not be narrowed enough and appeared to close/collapse when dragged too far.
- Classification: Workbench GUI/tooling ergonomics and session-state defects within Phase 5D.4. No scientific/runtime, notebook execution protocol, dataset/metric, parser/lowering, Modelica/FMU, R/PKNCA, or LLM semantics were changed.
- Fixes:
  - Added default `.pyxcybsim/config.json` with `notebook.cell_width_chars = 88`, and added `ensure_workbench_config(...)` so missing project-local config is created safely before notebook UI config is loaded.
  - Tightened notebook width application by using the configured character width for cell block maximum width and centered/max-width cell layout instead of allowing all cells to stretch with the window.
  - Stored `QShortcut` objects in notebook editor state and set `WidgetWithChildrenShortcut` context for run/advance/Esc shortcuts so Python garbage collection does not drop them after widget construction.
  - Changed Monitor notebook-output capture from replacement to session accumulation. Capturing a new notebook keeps previous notebook captures selectable; recapturing a cell replaces that cell's previous captured outputs.
  - Added a draggable per-cell vertical resize handle (`notebook_cell_resize_handle`) that adjusts the cell block minimum height.
  - Lowered the notebook cell-index pane minimum width and made the notebook splitter non-collapsible so the index pane can be narrowed without disappearing.
- Files changed in this follow-up: `.pyxcybsim/config.json`, this backlog, `gui/pyxcybsim_workbench/services/workbench_config_service.py`, `gui/pyxcybsim_workbench/widgets/source_editor.py`, `gui/pyxcybsim_workbench/widgets/monitor_workspace.py`, `tests/gui/test_workbench_import_smoke.py`, and `tests/gui/test_workbench_monitor_workspace.py`.
- Validation after fix:
  - Non-escalated Conda test command failed with the known Windows sandbox `conda.exe` access-denied condition; managed-escalation rerun used the same command.
  - `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_notebook_document_service.py tests/gui/test_workbench_monitor_workspace.py` passed, exit 0, log `notes/agent-runs/2026-07-02/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_tests_gui_test_workbench_notebook_document_service.py__084137.log`.
  - `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_notebook_kernel_service.py tests/gui/test_workbench_notebook_document_service.py tests/gui/test_workbench_monitor_workspace.py tests/gui/test_workbench_result_artifacts.py` passed, exit 0, log `notes/agent-runs/2026-07-02/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_tests_gui_test_workbench_notebook_kernel_service.py_te_084224.log`.
  - `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py` passed, exit 0, log `notes/agent-runs/2026-07-02/pytest_sandbox_tests_gui_test_workbench_source_status.py_tests_gui_test_workbench_project_service.py_tests_gui_084320.log`.
  - `conda run --no-capture-output -n om_env pyxcybsim-workbench --help` passed, exit 0.
- Manual UX acceptance remains pending: repeat manual checks for config file presence/width, shortcuts, accumulated Monitor notebook captures, cell height resizing, and narrowing the cell-index pane without collapse.

Phase 5D.4 manual-validation follow-up 2, 2026-07-02:

- Manual findings: `Esc` still left the active cell consuming wheel scroll, so the notebook did not reliably return to document-scroll/command mode. Monitor notebook selectors worked, but the session-local capture policy label consumed horizontal space in the selector row.
- Classification: Workbench GUI/tooling ergonomics and Monitor layout polish within Phase 5D.4. No scientific/runtime, notebook execution protocol, dataset/metric, parser/lowering, Modelica/FMU, R/PKNCA, LLM, or export-format semantics were changed.
- Fixes:
  - Added a notebook cell editor event filter that handles `Esc` at the cell editor/viewport level, clears editor focus, returns to command mode, and routes wheel events over cell editors/previews to the notebook scroll area while command mode is active.
  - Removed the session-local policy label from the Monitor notebook selector row and moved the message to the beginning of the captured-output Overview text.
- Validation after fix:
  - Non-escalated Conda test command failed with the known Windows sandbox `conda.exe` access-denied condition; managed-escalation rerun used the same command.
  - `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_monitor_workspace.py` passed, exit 0, log `notes/agent-runs/2026-07-02/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_tests_gui_test_workbench_monitor_workspace.py_090109.log`.
  - `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_notebook_document_service.py tests/gui/test_workbench_monitor_workspace.py tests/gui/test_workbench_result_artifacts.py` passed, exit 0, log `notes/agent-runs/2026-07-02/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_tests_gui_test_workbench_notebook_document_service.py__090201.log`.
  - `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py` passed, exit 0, log `notes/agent-runs/2026-07-02/pytest_sandbox_tests_gui_test_workbench_source_status.py_tests_gui_test_workbench_project_service.py_tests_gui_090211.log`.
  - `conda run --no-capture-output -n om_env pyxcybsim-workbench --help` passed, exit 0.
  - `git diff --check` passed, exit 0.
- Manual UX acceptance remains pending: repeat manual checks for `Esc` leaving edit mode, notebook-level wheel scrolling after `Esc`, and Monitor selector width with the session-local policy visible in Overview.

Phase 5D.4 manual-validation follow-up 3, 2026-07-02:

- Manual finding: Markdown preview did not understand LaTeX/math notation in notebook Markdown cells.
- Classification: Workbench GUI/tooling Markdown preview defect within Phase 5D.4. No notebook execution, kernel protocol, scientific/runtime, dataset/metric, parser/lowering, Modelica/FMU, R/PKNCA, LLM, or generated artifact semantics were changed.
- Fixes:
  - Added a local Markdown preview preprocessing path for LaTeX math delimiters `$...$`, `$$...$$`, `\(...\)`, and `\[...\]` outside fenced code blocks.
  - Rendered detected formulas through Matplotlib MathText, which is already a base project dependency, to embedded PNG images in the `QTextBrowser` preview. No dependency was added and `pyproject.toml`/`om_env.yml` were not changed.
  - Preserved Qt native Markdown rendering by converting Markdown to HTML with safe placeholders first, then replacing placeholders with formula images. Invalid or unsupported MathText formulas fall back to legible source text instead of breaking notebook preview.
- Validation after fix:
  - Non-escalated Conda test command failed with the known Windows sandbox `conda.exe` access-denied condition; managed-escalation rerun used the same command.
  - `conda run --no-capture-output -n om_env python -c 'from matplotlib.mathtext import math_to_image; import io; b=io.BytesIO(); math_to_image("$E=mc^2$", b, format="png", dpi=144); print(len(b.getvalue()))'` passed, exit 0.
  - `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py` passed, exit 0, log `notes/agent-runs/2026-07-02/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_091350.log`.
  - A first parallel expanded validation attempt failed because two `run_tests.py` commands shared `.pytest_tmp`; this was classified as an environment/test-harness collision, not a project-code regression. The generated `.pytest_tmp` directory was removed after verifying it was inside the workspace.
  - `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_notebook_document_service.py tests/gui/test_workbench_monitor_workspace.py tests/gui/test_workbench_result_artifacts.py` passed on serial rerun, exit 0, log `notes/agent-runs/2026-07-02/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_tests_gui_test_workbench_notebook_document_service.py__091619.log`.
  - `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py` passed on serial rerun, exit 0, log `notes/agent-runs/2026-07-02/pytest_sandbox_tests_gui_test_workbench_source_status.py_tests_gui_test_workbench_project_service.py_tests_gui_091705.log`.
  - `conda run --no-capture-output -n om_env pyxcybsim-workbench --help` passed, exit 0.
- Manual UX acceptance remains pending: confirm common inline and display notebook Markdown formulas render acceptably and that non-math Markdown preview behavior remains acceptable.

Phase 5D.4 manual-validation follow-up 4, 2026-07-02:

- Manual findings: clicking a cell in the notebook index moved selection/cursor state but did not reveal the corresponding cell in the notebook view; after `Enter` or clicking a cell, wheel scroll could remain at notebook/document level instead of moving inside the active cell editor.
- Classification: Workbench GUI/tooling notebook navigation, focus, and scroll ergonomics within Phase 5D.4. No notebook execution, kernel protocol, scientific/runtime, dataset/metric, parser/lowering, Modelica/FMU, R/PKNCA, LLM, or generated artifact semantics were changed.
- Fixes:
  - Added explicit reveal behavior for notebook cell selection using the notebook scroll area so index navigation scrolls the selected cell into view.
  - Added explicit `Enter` handling through the notebook scroll-area event filter, so command mode enters edit mode reliably even when `QShortcut` focus routing is inconsistent.
  - Changed direct clicks on cell blocks and Markdown previews to enter edit mode for the clicked cell, aligning focus state with subsequent wheel scrolling.
  - Stabilized lightweight syntax highlighting by avoiding empty highlighters and detaching active highlighters from documents when editors are destroyed, after expanded GUI validation exposed a Qt highlighter teardown crash.
- Validation after fix:
  - Non-escalated Conda test command failed with the known Windows sandbox `conda.exe` access-denied condition; managed-escalation rerun used the same command.
  - First focused rerun failed, exit 1, because `QTimer` was imported in the wrong Qt scope after adding delayed cell reveal; corrected before proceeding.
  - Second focused rerun failed, exit 1, because `Enter` through `QShortcut` did not reliably switch to edit mode in the offscreen test path; corrected by handling `Enter` in the notebook scroll-area event filter.
  - `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py` passed, exit 0, log `notes/agent-runs/2026-07-02/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_092623.log`.
  - First expanded GUI rerun executed the tests but exited with a Qt `QSyntaxHighlighter.highlightBlock` teardown crash; this was classified as GUI highlighter lifecycle instability and fixed locally without changing scientific/runtime behavior.
  - `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_notebook_document_service.py tests/gui/test_workbench_monitor_workspace.py tests/gui/test_workbench_result_artifacts.py` passed after highlighter stabilization, exit 0, log `notes/agent-runs/2026-07-02/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_tests_gui_test_workbench_notebook_document_service.py__092830.log`.
  - `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py` passed, exit 0, log `notes/agent-runs/2026-07-02/pytest_sandbox_tests_gui_test_workbench_source_status.py_tests_gui_test_workbench_project_service.py_tests_gui_092934.log`.
  - `conda run --no-capture-output -n om_env pyxcybsim-workbench --help` passed, exit 0.
  - `git diff --check` passed, exit 0.
- Manual UX acceptance remains pending: confirm index clicks reveal selected cells, `Enter` enters cell edit mode, clicks on code/Markdown cells place focus into the active cell, and wheel scroll is routed to the active editor while editing and to the notebook after `Esc`.

Ready-to-use Phase 5D.4 prompt:

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase

Read and follow:
- .github/prompts/action-execute-roadmap-phases.prompt.md
- AGENTS.md
- .github/copilot-instructions.md
- doc/guia_operativa_agentes_pyxcybsim.md
- doc/guia_prompt_files_copilot_codex.md
- doc/pyxcybsim_gui_workbench_meta_roadmap.md
- doc/pyxcybsim_workbench_ux_stabilization_backlog.md

Task:
Implement Phase 5D.4 - Notebook Editor Ergonomics, Commands, Shortcuts, Configuration, and Monitor Capture UX from `doc/pyxcybsim_workbench_ux_stabilization_backlog.md`.

Entry gate:
Start only after Phase 5D.3 automated validation completes and manual UX acceptance confirms asynchronous notebook execution responsiveness and feedback routing are acceptable.

Scope:
Implement only the Phase 5D.4 notebook/editor ergonomics, menu, shortcut, config, toolbar, and Monitor selector/capture UX items recorded in the backlog.

Constraints:
Do not change PyxCybSim scientific/runtime semantics. Do not implement Phase 5E or Phase 6. Stop after Phase 5D.4.
```

### Phase 5E - Real Per-Workspace Document Presentation Modes

Objective: replace the currently deferred MDI/subwindow promise with real per-workspace document presentation modes before Phase 6.

Intent:

- Tab mode remains the stable default.
- Subwindow/MDI mode is not a global application MDI. It applies only inside the document area of each workspace:
  - Experiment Workspace: tab mode or subwindow/MDI mode.
  - Model Workspace: tab mode or subwindow/MDI mode.
  - Monitor Workspace: tab mode or subwindow/MDI mode.
- Project Tree, Messages, Diagnostics, Execution, lower panels, menu bar, status bar, mode controls, and the main Workbench layout remain outside the MDI area.
- Removing MDI is not the default path. Removal is allowed only after an explicit audit proves that even a minimal honest MDI implementation would break accepted contracts, and only after user confirmation.

Gate:

- Phase 5E.1 may start after the Phase 5D.3/5D.4 planning context is understood.
- Phase 5E.1b starts only after Phase 5E.1 documents the current notebook/presentation ownership risk and the user explicitly chooses the stable notebook session refactor before MDI.
- Phase 5E.2 starts only after Phase 5D.3 manual acceptance, Phase 5D.4 manual acceptance unless explicitly deferred by the user, Phase 5E.1b implementation and manual acceptance, and no unresolved notebook execution/responsiveness blocker remains.
- Phase 5E.2 must use the stable notebook session ownership from Phase 5E.1b when switching presentation modes.
- Phase 6 remains the native Qt project-tree refactor and must not absorb notebook UX or MDI implementation work.
- Phase 6 starts only after Phase 5E.2 is accepted, or MDI is explicitly deferred/removed by user decision after the 5E.1 audit, the Phase 5E.1b ownership decision, and user confirmation.

### Phase 5E.1 - Document Presentation Architecture Audit

Status: completed as a static documentation/design pass on 2026-07-02.

Objective: audit and design the per-workspace document presentation architecture before implementation.

Scope:

- Static code inspection and backlog update only.
- No GUI code implementation, no MDI removal, no runtime execution, and no scientific/modeling changes.

Deliverables:

- current architecture map;
- risks;
- recommended `DocumentHost` abstraction;
- mode-switching policy;
- session persistence policy;
- notebook kernel preservation policy;
- dirty/close behavior;
- focus/action policy;
- Monitor artifact behavior;
- Phase 5E.2 implementation prompt.

Current architecture map:

- `gui/pyxcybsim_workbench/widgets/workspace_documents.py` does not exist. There is no shared document-host abstraction yet.
- Experiment documents are opened by `add_experiment_document()` in `widgets/experiment_workspace.py`, which owns a workspace-local `QTabWidget` named `experiment_document_tabs`.
- Model documents are opened by `add_model_document()` in `widgets/model_workspace.py`, which owns a separate `QTabWidget` named `model_document_tabs`.
- Monitor inspection/result views are represented by `QTabWidget` tabs named `monitor_document_tabs` in `widgets/monitor_workspace.py`. Monitor can show source/editor inspection tabs, in-memory execution-result tabs, plot tabs, and session-local captured notebook output tabs.
- Tabs are implemented separately in each workspace. Experiment and Model have near-duplicate add/activate/close/sync logic; Monitor has related but different logic for result artifacts and notebook captures.
- `main_window.open_artifact_path()` routes artifacts through `plan_workspace_opening()` and calls `add_experiment_document()`, `add_model_document()`, `add_monitor_document()`, or a lower Inspector replacement.
- The current View menu exposes `Document Mode: Tabs` and a disabled `Document Mode: Subwindows` action. `_apply_document_presentation_mode()` forces all non-tabs requests back to `"tabs"` and marks subwindow mode unavailable.

Active document and focus/action policy:

- Workspace-local active document state is stored on widget properties such as `active_artifact_path`, `active_artifact_kind`, and `active_workspace_role`.
- Experiment/Model active state is updated from `QTabWidget.currentChanged` via each workspace's `_sync_active_document()`.
- Main-window focus-aware actions are updated by `_connect_workspace_focus_actions()`, which listens to `currentChanged` on the three workspace tab widgets and feeds `plan_artifact_action_policy()`.
- Phase 5E.2 must make the same action update path work for `QMdiArea.subWindowActivated`. A shared `DocumentHost.active_document_changed` signal or callback should emit the same normalized document identity used by tab mode.

Dirty/save/close behavior:

- Dirty state is stored on each source editor widget as `document_dirty`.
- Text and notebook editors call `_mark_source_dirty()`, which also updates the tab title marker.
- Save is owned by `source_editor.py`: `_save_text_source()` writes text sources, and the notebook editor uses `save_notebook_document()` after explicit Save.
- Save / Discard / Cancel is handled by `confirm_close_source_widget()`. Experiment and Model tab closes use it; `main_window._confirm_close_all_documents()` also uses it on application close.
- Monitor tab close currently uses `can_close_source_widget()`, which blocks dirty close without a Save / Discard / Cancel prompt. Phase 5E.2 should normalize Monitor close through the same close-confirmation policy for source-editor documents while keeping pure result-view tabs closeable without prompts.
- The same dirty-close logic is reusable for subwindows if each subwindow wraps the same document widget and delegates `closeEvent` through `confirm_close_source_widget()`.

Notebook safety policy:

- Notebook JSON ownership is represented by `NotebookDocument` in `services/notebook_document_service.py`, which reads/writes JSON and explicitly does not execute cells or start kernels.
- Kernel/session state is currently owned by the notebook editor widget in `source_editor.py`: `_add_notebook_editor()` stores `state["kernel_session"]`, worker/thread state, and the in-memory `NotebookDocument`; `parent.destroyed` calls `_shutdown_notebook_session()`.
- Reparenting a notebook editor widget between a `QTabWidget` and a `QMdiSubWindow` should preserve the kernel if the widget is not destroyed. Recreating the editor widget would restart the notebook UI state and lose or shut down the current kernel session.
- Phase 5E.1b is inserted before Phase 5E.2 to introduce a stable document/session owner keyed by normalized notebook path.
- Phase 5E.2 must not rely on widget survival as the only notebook-state preservation mechanism. It should avoid unnecessary widget recreation, but notebook document/kernel/output/dirty/current-cell state must be recoverable from the Phase 5E.1b session service if a visual widget is rebound or recreated.
- Mode switching must not restart kernels, shut down kernels, execute cells, save automatically, lose outputs, lose dirty state, duplicate documents, mutate notebook JSON, or trigger `.experimentspec` execution.

Monitor safety policy:

- In-memory execution result artifacts are stored on the Monitor workspace as `_last_execution_result`, `_last_result_table_data`, and `_last_monitor_plan` after `populate_monitor_with_execution_result()`.
- Notebook output captures are stored as `_last_notebook_output_captures` and represented by `NotebookOutputCapture` DTOs from `monitor_capture_service.py`.
- `result_artifact_service.py` indexes and exports already-materialized result artifacts; it must not recompute results during presentation changes.
- Phase 5E.2 should represent Monitor result tabs/captured-output tabs as documents backed by already-materialized DTOs or existing widgets. Switching presentation must not rerun experiments, re-extract notebook outputs from disk, or recompute plots beyond repainting already-materialized preview widgets.

Session persistence policy:

- Current persistence stores main-window geometry, splitter/header/lower-tab state, tools visibility, `main_window/document_presentation_mode`, selected/active artifact paths, and open document path lists for Experiment, Model, and Monitor.
- Restore reopens saved document paths through `_open_workbench_artifact_path(..., explicit=False)` and activates the saved active path. Opening/restoring creates editor widgets and previews but must not validate, lower, execute, generate, or save.
- Phase 5E.2 should extend persistence only after real subwindow mode exists:
  - per-workspace presentation mode, defaulting to tabs;
  - open document identity by normalized path or stable monitor-result key;
  - active document per workspace;
  - subwindow geometry per workspace/document;
  - z-order if feasible;
  - maximized/tiled/cascaded state if feasible.
- Restore should tolerate missing files and unsupported/older layout records by falling back to tab mode and reporting a precise message.

Recommended architecture:

- Add a shared `gui/pyxcybsim_workbench/widgets/workspace_documents.py`.
- Introduce a small document identity/model layer:
  - `DocumentRecord` or equivalent: stable id, path or monitor artifact key, title, kind, workspace target, widget factory or existing widget, dirty/close callbacks, active metadata.
  - `DocumentHost`: `add_document(...)`, `close_document(...)`, `active_document()`, `documents()`, `set_presentation_mode("tabs" | "subwindows")`, `save_layout_state()`, and `restore_layout_state()`.
  - `TabbedDocumentHost` backed by `QTabWidget`.
  - `MdiDocumentHost` backed by `QMdiArea` / `QMdiSubWindow`.
- `QMdiArea` / `QMdiSubWindow` is recommended for Phase 5E.2 because it is the native Qt widget family for internal subwindows and supports activation, tiling/cascading, and per-subwindow close events.
- The host should preserve logical document identity and preferably the live document widget across mode switches. A mode switch should move the same widget into the other backend, not create a second editor for the same path.
- A per-workspace host is recommended. Do not introduce one global Workbench-wide MDI.

Minimal Phase 5E.2 implementation plan:

- Implement the shared `DocumentHost` abstraction first, then migrate Experiment, Model, and Monitor to use it.
- Implement MDI for all three workspaces in one coherent pass because the View/action/session contracts are shared; if risk forces sequencing, complete Experiment/Model first behind the host and then adapt Monitor result views before claiming Phase 5E.2 complete.
- Keep tabs as the default and keep existing object names or compatibility adapters where tests and main-window wiring depend on them.
- Replace the disabled global subwindow action with real per-workspace mode controls and/or View menu actions. Unsupported secondary actions such as tile/cascade should be disabled with precise tooltips until implemented.
- Add tests for tab default, duplicate-open activation, dirty close in both modes, active subwindow action policy, session persistence of mode and geometry, notebook widget identity across mode switch, and Monitor artifact non-recompute behavior.

Risks:

- Duplicated document state if mode switching creates a second widget for the same path.
- Lost notebook kernels if notebook editor widgets are destroyed during presentation switching.
- Broken focus-aware actions if `QMdiSubWindow` activation is not normalized to the same active-document policy as `QTabWidget.currentChanged`.
- Broken dirty close if subwindow close bypasses `confirm_close_source_widget()`.
- Confusing restore if subwindow geometry is persisted before the open-document identity model is stable.
- Over-building MDI before Phase 6 if project-tree refactor concerns are mixed into document hosting.

Phase 5E.1 execution record:

- Files inspected: `AGENTS.md`, `.github/copilot-instructions.md`, `doc/guia_operativa_agentes_pyxcybsim.md`, `doc/guia_prompt_files_copilot_codex.md`, `doc/pyxcybsim_gui_workbench_meta_roadmap.md`, this backlog, `.github/prompts/action-execute-roadmap-phases.prompt.md`, `gui/pyxcybsim_workbench/main_window.py`, `gui/pyxcybsim_workbench/actions.py`, `gui/pyxcybsim_workbench/settings.py`, `gui/pyxcybsim_workbench/widgets/experiment_workspace.py`, `gui/pyxcybsim_workbench/widgets/model_workspace.py`, `gui/pyxcybsim_workbench/widgets/monitor_workspace.py`, `gui/pyxcybsim_workbench/widgets/source_editor.py`, `gui/pyxcybsim_workbench/services/action_policy.py`, `gui/pyxcybsim_workbench/services/notebook_kernel_service.py`, `gui/pyxcybsim_workbench/services/notebook_document_service.py`, `gui/pyxcybsim_workbench/services/monitor_capture_service.py`, `gui/pyxcybsim_workbench/services/result_artifact_service.py`, `tests/gui/test_workbench_import_smoke.py`, `tests/gui/test_workbench_monitor_workspace.py`, `tests/gui/test_workbench_notebook_kernel_service.py`, `tests/gui/test_workbench_notebook_document_service.py`, `tests/gui/test_workbench_project_service.py`, and `tests/gui/test_workbench_source_status.py`.
- Missing expected context: `gui/pyxcybsim_workbench/widgets/workspace_documents.py` and `gui/pyxcybsim_workbench/services/notebook_execution_service.py` are not present in the current tree.
- Files changed: this backlog only.
- Preserved contracts: no GUI implementation, no MDI removal, no changes to notebook execution protocol, no changes to `.experimentspec` parser/validator/lowering/execution, no changes to simulation/datasets/metrics/Modelica/FMU/R/PKNCA/LLM/generated artifact semantics, and no runtime execution from open/selection/mode/restore was introduced.
- Validation for this documentation-only phase: `git diff --check -- doc/pyxcybsim_workbench_ux_stabilization_backlog.md`.

### Phase 5E.1b - Stable Notebook Document/Session Ownership Refactor

Status: implemented programmatically on 2026-07-02; manually accepted by the user on 2026-07-02.

Objective: move notebook document/kernel/session ownership out of the visual editor widget and into a stable non-Qt session service keyed by normalized notebook path, so Phase 5E.2 can implement real per-workspace presentation switching without making notebook state depend on widget lifetime.

Why this phase was inserted:

- Phase 5E.1 found that Experiment, Model, and Monitor documents use separate `QTabWidget` instances and there is no shared `workspace_documents.py` or common document host yet.
- Phase 5E.1 also found that notebook JSON, kernel/session handle, selected cell, dirty state, execution worker state, and final kernel shutdown were effectively widget-owned in `widgets/source_editor.py`.
- A real MDI/subwindow mode would be risky if presentation switching destroyed or recreated notebook editor widgets while those widgets were the only owner of kernel/session/output/dirty state.
- The user decision is to refactor notebook ownership before Phase 5E.2, not to remove MDI and not to implement MDI yet.

Scope:

- Workbench GUI/tooling architecture only.
- No MDI/subwindow UI implementation.
- No `.experimentspec`, `.modelspec`, parser, validator, lowering, simulation, datasets, metrics, Modelica/FMU, R/PKNCA, LLM, dependency, or generated-artifact semantic changes.
- No execution on open, selection, restore, refresh, save, export, rebind, or future presentation-mode switch.

Ownership boundary before:

- `source_editor.py` loaded `NotebookDocument` directly in `_add_notebook_editor()` and kept it in widget-local `state["document"]`.
- `source_editor.py` created and owned `NotebookKernelSession` in widget-local `state["kernel_session"]`.
- Dirty state was stored only as the widget property `document_dirty`.
- Selected/current cell was stored only in widget-local `state["current_index"]`.
- Execution in progress was tracked primarily by the widget property `notebook_execution_active` and worker/thread refs stored in widget-local state.
- `parent.destroyed` called `_shutdown_notebook_session()`, which interrupted worker state and shut down the kernel as a side effect of visual widget destruction.

Ownership boundary after:

- `gui/pyxcybsim_workbench/services/notebook_session_service.py` owns notebook sessions without importing Qt.
- `NotebookSessionRegistry` is keyed by a normalized notebook path string and returns the same session for repeated opens of the same path.
- `NotebookSession` owns the session `NotebookDocument`, source/protection metadata, dirty flag, selected cell index, execution-in-progress flag, last execution summary, and optional kernel handle/status.
- The visual notebook editor binds to a `NotebookSession`, renders `session.document`, and updates the session for edits, execution outputs, output clearing, split-cell operations, save, selected cell, and Monitor capture.
- Widget destruction now releases view-local references through `_detach_notebook_view()` and does not shut down the session-owned kernel.
- Final document close goes through `confirm_close_source_widget()`, then explicitly closes the notebook session through the registry after Save / Discard / Cancel resolves.

Session registry key policy:

- Session identity is `notebook_session_key(path)`, derived from `normalize_notebook_path(path)`.
- On Windows the key is case-folded so repeated opens with case differences reuse one session.
- The registry is process-local to the Workbench. Persistent kernels across Workbench restarts are intentionally out of scope.

Duplicate-open policy:

- Existing workspace tab logic still focuses an already-open tab for the same `source_path` inside a workspace.
- If a second visual notebook view is created for the same normalized path, it binds to the existing `NotebookSession` instead of creating a second independent notebook document or kernel/session.
- Technical debt: after Phase 5E.1b, future work may support multiple simultaneous views over the same notebook session more explicitly. For now, a single active Workbench view per notebook path is acceptable.

Kernel ownership policy:

- The session owns the optional `NotebookKernelSession`.
- Session creation, rebind, restore, save, export, and Monitor capture do not start a kernel.
- The editor may request `start()`, `restart()`, `interrupt()`, or execution through the session on explicit user notebook actions only.
- The Qt `NotebookExecutionWorker` receives the stable `NotebookSession` facade instead of a widget-owned kernel handle.

Final-close/shutdown policy:

- Closing a visual notebook document calls the existing Save / Discard / Cancel dirty-close policy.
- If close is accepted, `confirm_close_source_widget()` closes the session through `NotebookSessionRegistry.close_session_by_key()`.
- Closing the session shuts down the session-owned kernel cleanly if one exists.
- If shutdown fails, the source editor records `notebook_session_close_error` and reports the failure to Diagnostics.
- Invisible kernels are not intentionally kept alive after final close; a later "keep kernel alive" option would be a separate phase.

Dirty/save policy:

- Dirty state is session-owned and mirrored to the existing widget property/tab marker for compatibility.
- Cell edits, execution output updates, output clearing, and cell splitting mark the session dirty.
- Save writes the session-owned `NotebookDocument` to disk and clears both the session dirty flag and widget/tab dirty marker.
- Discard clears the dirty flag only as part of accepted final close.

Execution-in-progress policy:

- `NotebookSession.begin_execution()` blocks same-notebook concurrent execution before the Qt worker starts.
- `NotebookSession.finish_execution()` clears the in-progress flag on normal range completion and cleanup.
- Restart is blocked while the session reports execution in progress.
- The policy is per normalized notebook path, not per visual widget.

Monitor-capture policy:

- Monitor output capture still uses `monitor_capture_service.capture_notebook_outputs()`, but the editor now passes `session.document` instead of a fragile widget-local document owner.
- Captures remain session-local/current-Workbench inspection artifacts unless exported by the user.
- Switching or rebinding visual presentation must not recompute notebook outputs or Monitor artifacts.

Files changed:

- `gui/pyxcybsim_workbench/services/notebook_session_service.py`
- `gui/pyxcybsim_workbench/services/__init__.py`
- `gui/pyxcybsim_workbench/widgets/source_editor.py`
- `tests/gui/test_workbench_notebook_session_service.py`
- `tests/gui/test_workbench_import_smoke.py`
- `doc/pyxcybsim_workbench_ux_stabilization_backlog.md`

Required automated coverage added:

- service is importable without Qt;
- same notebook path reuses one session;
- session owns `NotebookDocument`;
- dirty state, selected cell, outputs, and execution counts survive session rebind;
- kernel session is not created or started on session creation/rebind;
- same-notebook concurrent execution is blocked by session state;
- final session close performs controlled kernel shutdown;
- generated/protected policy remains represented on the session;
- Monitor capture can read session-owned outputs;
- source editor rebind can recover unsaved session-owned notebook state without starting a kernel.

Manual UX acceptance checklist:

- opening a notebook still shows the same notebook UI as before;
- executing cells still works and outputs render inline;
- dirty state and Save still write notebook JSON correctly;
- generated/protected notebooks remain protected and require detached/user-owned copies for editing/execution;
- opening the same notebook twice focuses/reuses the existing document where visible or binds to the same session without creating a second independent kernel;
- closing a notebook with an active kernel shuts it down explicitly and cleanly;
- no kernel starts on open, restore, rebind, save, export, or Monitor capture;
- no execution occurs on open, selection, restore, refresh, save, export, or rebind;
- Monitor capture still works from notebook outputs;
- Workbench close shuts notebook sessions down cleanly;
- no regressions in asynchronous execution from Phase 5D.3;
- no regressions in notebook ergonomics/capture UX from Phase 5D.4.

Updated Phase 5E.2 gate:

- Phase 5E.2 must start only after Phase 5D.3 manual acceptance, Phase 5D.4 manual acceptance unless explicitly deferred by the user, Phase 5E.1b manual acceptance, and no unresolved notebook execution/responsiveness blocker remains.
- Phase 5E.2 must use the stable notebook session ownership when moving, reparenting, or recreating notebook visual widgets.
- Phase 5E.2 still must not start/restart/execute kernels, save notebooks, duplicate sessions, mutate notebook JSON, or recompute Monitor artifacts on presentation-mode switch.

Phase 5E.1b validation record:

- Initial Conda preflight attempt in the restricted Windows sandbox failed with `NotWritableError` for `C:\Users\usuario\AppData\Local\conda\conda\envs\.conda_envs_dir_test`; the same command was rerun with Codex managed escalation as required by `AGENTS.md`.
- `conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py jupyter` exited 0 under managed escalation. Log path: none emitted by this helper. Result: `FAILURES=0`; `nbformat`, `nbconvert`, `nbclient`, and `jupyter` import checks passed.
- `conda run --no-capture-output -n om_env python -c "import jupyter_client, ipykernel, nbformat; print('notebook kernel deps ok')"` exited 0 under managed escalation. Log path: none. Result: `notebook kernel deps ok`.
- `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_notebook_session_service.py tests/gui/test_workbench_notebook_kernel_service.py tests/gui/test_workbench_notebook_document_service.py tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_monitor_workspace.py` exited 0 under managed escalation. Log path: `notes/agent-runs/2026-07-02/pytest_sandbox_tests_gui_test_workbench_notebook_session_service.py_tests_gui_test_workbench_notebook_kernel_s_123633.log`.
- `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py` exited 0 under managed escalation. Log path: `notes/agent-runs/2026-07-02/pytest_sandbox_tests_gui_test_workbench_source_status.py_tests_gui_test_workbench_project_service.py_tests_gui_123656.log`.
- `conda run --no-capture-output -n om_env pyxcybsim-workbench --help` exited 0 under managed escalation. Log path: none. Result: installed command help printed successfully.
- `git diff --check -- doc/pyxcybsim_workbench_ux_stabilization_backlog.md gui/pyxcybsim_workbench/services/__init__.py gui/pyxcybsim_workbench/services/notebook_session_service.py gui/pyxcybsim_workbench/widgets/source_editor.py tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_notebook_session_service.py` exited 0.
- Manual UX acceptance received on 2026-07-02. The user reported the system as stable and functionally correct and explicitly validated Phase 5E.1b before requesting Phase 5E.2.

### Phase 5E.2 - Minimal Real MDI/Subwindow Implementation

Objective: implement a real, usable subwindow/MDI presentation mode for Experiment, Model, and Monitor workspaces, while preserving tab mode as the default.

Minimum acceptance criteria:

- tab mode remains stable and default;
- subwindow mode opens real internal subwindows;
- mode can be selected from View and/or workspace controls;
- mode is persisted safely;
- Experiment workspace documents can appear as tabs or subwindows;
- Model workspace documents can appear as tabs or subwindows;
- Monitor workspace result views can appear as tabs or subwindows;
- active subwindow updates focus-aware actions;
- close respects dirty Save / Discard / Cancel behavior;
- dirty state is preserved across mode switching;
- notebook document/kernel/output/dirty/current-cell state is owned by the Phase 5E.1b session service, not only by the visual widget;
- notebook kernels are not restarted or duplicated by switching modes;
- notebook outputs remain attached to the same document;
- Monitor artifacts are not recomputed by switching modes;
- layout/session restore does not execute anything;
- unsupported features are disabled with precise tooltips;
- no fake/deferred MDI menu remains after 5E.2.

Status: implemented programmatically on 2026-07-02; native manual UX acceptance is pending.

Implementation record:

- Added `gui/pyxcybsim_workbench/widgets/workspace_documents.py` with a shared per-workspace `DocumentHost`.
- `DocumentHost` preserves logical document identity and the live document widget while switching between:
  - `TabbedDocumentHost` behavior backed by the existing `QTabWidget` object names;
  - `MdiDocumentHost` behavior backed by real `QMdiArea` / `QMdiSubWindow` widgets.
- Experiment, Model, and Monitor workspaces now each own their own document host. There is no global Workbench-wide MDI area.
- View > Document Mode: Tabs and View > Document Mode: Subwindows now switch real presentation modes. Tabs remain the stable default.
- The Subwindows action is no longer a fake/deferred menu item. It remains hidden/disabled in Standard mode by the existing Standard/Advanced exposure policy, and is visible/enabled in Advanced mode.
- Mode switching moves the same live document widgets between tab and subwindow presentation; it does not reload source documents, execute notebooks, start kernels, save files, or recompute Monitor artifacts.
- Notebook widgets continue to use the Phase 5E.1b `NotebookSessionRegistry`; switching presentation mode preserves the session-owned notebook document, dirty state, selected/current cell, outputs, and optional kernel handle.
- Monitor result views, plot views, and captured notebook-output views are represented as host documents backed by already-materialized widgets/DTOs. Switching presentation mode does not rerun experiments, recapture notebook outputs, or regenerate artifacts.
- Workspace active-document updates now flow from both `QTabWidget.currentChanged` and `QMdiArea.subWindowActivated`, preserving focus-aware action updates.
- Dirty title markers update both tab labels and `QMdiSubWindow` titles.
- Closing tabs and subwindows delegates through the same close policy. Source editor documents use Save / Discard / Cancel; pure Monitor result views close without source prompts; placeholder overview tabs are protected from user close.
- Session/layout persistence now records the selected presentation mode and per-host subwindow layout state as JSON through `QSettings`. Restore reopens saved documents without executing anything, then reapplies host layout state.

Files changed for Phase 5E.2:

- `gui/pyxcybsim_workbench/widgets/workspace_documents.py`
- `gui/pyxcybsim_workbench/actions.py`
- `gui/pyxcybsim_workbench/main_window.py`
- `gui/pyxcybsim_workbench/widgets/experiment_workspace.py`
- `gui/pyxcybsim_workbench/widgets/model_workspace.py`
- `gui/pyxcybsim_workbench/widgets/monitor_workspace.py`
- `gui/pyxcybsim_workbench/widgets/source_editor.py`
- `tests/gui/test_workbench_import_smoke.py`
- `tests/gui/test_workbench_monitor_workspace.py`
- `doc/pyxcybsim_workbench_ux_stabilization_backlog.md`

Validation record:

- `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_monitor_workspace.py tests/gui/test_workbench_notebook_session_service.py tests/gui/test_workbench_notebook_kernel_service.py tests/gui/test_workbench_notebook_document_service.py` exited 0 under managed escalation. Log path: `notes/agent-runs/2026-07-02/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_tests_gui_test_workbench_monitor_workspace.py_tests_gu_125555.log`.
- `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_source_status.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_external_editor_service.py` exited 0 under managed escalation. Log path: `notes/agent-runs/2026-07-02/pytest_sandbox_tests_gui_test_workbench_source_status.py_tests_gui_test_workbench_project_service.py_tests_gui_125619.log`.
- `conda run --no-capture-output -n om_env pyxcybsim-workbench --help` exited 0 under managed escalation. Log path: none. Result: installed command help printed successfully.
- `git diff --check -- doc/pyxcybsim_workbench_ux_stabilization_backlog.md gui/pyxcybsim_workbench/actions.py gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/services/__init__.py gui/pyxcybsim_workbench/services/notebook_session_service.py gui/pyxcybsim_workbench/widgets/experiment_workspace.py gui/pyxcybsim_workbench/widgets/model_workspace.py gui/pyxcybsim_workbench/widgets/monitor_workspace.py gui/pyxcybsim_workbench/widgets/source_editor.py gui/pyxcybsim_workbench/widgets/workspace_documents.py tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_monitor_workspace.py tests/gui/test_workbench_notebook_session_service.py` exited 0.

Post-5E.2 manual-validation follow-up, 2026-07-02:

- Manual findings: documents could report as loaded but disappear after switching Tab -> MDI; Markdown cells left rendered mode on single click and could shift the view on re-render; notebook source/output heights were not independently adjustable; command mode lacked `Ctrl+Home` / `Ctrl+End`; Monitor MDI mode was coupled to Experiment/Model mode; per-panel restore/maximize controls had global/overlapping behavior; the lower central panel could not be minimized/restored and did not auto-restore on new lower-tab content.
- Classification: Workbench GUI/tooling post-5E.2 stabilization. No `.experimentspec`, `.modelspec`, parser, lowering, simulation, solver, dataset/export, metrics, Modelica/FMU, R/PKNCA, LLM, generated artifact, notebook execution, or external-runtime semantics were changed.
- Fixes:
  - Stabilized `DocumentHost` Tab/MDI transitions by showing the MDI container before moving widgets, avoiding fragile `setWidget(None)` detachment, enforcing visible subwindow geometry, and syncing per-workspace mode buttons.
  - Changed Markdown notebook click semantics: single click selects without leaving rendered mode or revealing/scolling the cell; double click enters edit mode; double click while editing Markdown or `Ctrl+E` returns to rendered command mode.
  - Added command-mode `Ctrl+Home` / `Ctrl+End` navigation to first/last notebook cell.
  - Added independent source and output height handles for code cells while preserving the existing whole-cell height handle.
  - Added per-workspace Tabs/MDI controls for Experiment, Model, and Monitor. The View menu shared document mode now applies to Experiment/Model; Monitor keeps an independent presentation mode.
  - Changed Experiment/Model restore buttons to restore only their shared split, Monitor restore to restore only Monitor, and moved the global layout restore affordance to the status bar.
  - Added minimize/restore controls for the lower central panel and auto-restore when a lower tab receives new content.
- Files changed for this follow-up:
  - `gui/pyxcybsim_workbench/widgets/workspace_documents.py`
  - `gui/pyxcybsim_workbench/widgets/source_editor.py`
  - `gui/pyxcybsim_workbench/widgets/experiment_workspace.py`
  - `gui/pyxcybsim_workbench/widgets/model_workspace.py`
  - `gui/pyxcybsim_workbench/widgets/monitor_workspace.py`
  - `gui/pyxcybsim_workbench/main_window.py`
  - `tests/gui/test_workbench_import_smoke.py`
  - `doc/pyxcybsim_workbench_ux_stabilization_backlog.md`
- Validation after fix:
  - Non-escalated Conda import-origin check failed with the known Windows sandbox `conda.exe` access-denied condition; managed-escalation rerun used the same command and confirmed `core_origin` under the active worktree, exit 0.
  - `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_monitor_workspace.py` passed under managed escalation, exit 0, log `notes/agent-runs/2026-07-02/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_tests_gui_test_workbench_monitor_workspace.py_180202.log`.
  - `conda run --no-capture-output -n om_env pyxcybsim-workbench --help` passed under managed escalation, exit 0.
  - `conda run --no-capture-output -n om_env python -m ruff check '--select=E9,F63,F7,F82' gui/pyxcybsim_workbench/widgets/workspace_documents.py gui/pyxcybsim_workbench/widgets/source_editor.py gui/pyxcybsim_workbench/widgets/experiment_workspace.py gui/pyxcybsim_workbench/widgets/model_workspace.py gui/pyxcybsim_workbench/widgets/monitor_workspace.py gui/pyxcybsim_workbench/main_window.py tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_monitor_workspace.py` passed under managed escalation, exit 0. A broader touched-file Ruff run remains unsuitable as a gate here because it reports pre-existing import-order/style findings unrelated to this follow-up.
  - `git diff --check` passed, exit 0.
- Manual UX acceptance remains pending: rerun native manual validation for Tab <-> MDI document visibility, Markdown single/double-click render semantics, `Ctrl+E`, `Ctrl+Home` / `Ctrl+End`, independent code/output height handles, independent Monitor MDI mode, per-panel restore/maximize behavior, and lower central panel minimize/auto-restore.

Post-5E.2 manual-validation follow-up 2, 2026-07-02:

- Manual findings: switching an already-loaded notebook from Tab -> MDI still left the internal subwindow present and sized but visually blank; View > Tabs/MDI still looked globally selected when individual workspace controls produced mixed workspace modes; hiding/restoring the lower panel did not fully synchronize the Source/Inspector View action; quick recovery controls were needed at the top of the GUI for Project Tree, lower panel, and Monitor; Monitor also needed to be hideable/recoverable from that affordance; the previous broad Ruff pass reported import/style debt in the edited GUI/test files.
- Classification: Workbench GUI/tooling post-5E.2 stabilization and lint hygiene. No `.experimentspec`, `.modelspec`, parser, lowering, simulation, solver, dataset/export, metrics, Modelica/FMU, R/PKNCA, LLM, generated artifact, notebook execution, or external-runtime semantics were changed.
- Fixes:
  - Detached document widgets explicitly from the tab stack before assigning them to `QMdiSubWindow` and forced the live document widget visible when showing the subwindow. This preserves the Phase 5E.1b notebook session and does not reload, execute, save, or recreate notebook state.
  - Made View > Tabs/MDI represent a uniform global mode only. If Experiment, Model, and Monitor are not all in the same presentation mode, both View actions are unchecked and the window records `document_presentation_mode=mixed`.
  - Restored View > Tabs/MDI as an intentional global command: choosing either action applies that mode to Experiment, Model, and Monitor.
  - Added top quick panel controls for Project Tree, lower panel, and Monitor visibility, with compact left/bottom/right panel symbols and synchronized checked state.
  - Synchronized Source/Inspector, Project Tree, and Monitor View actions with the new quick controls and the lower-panel minimize/restore paths.
  - Resolved broad Ruff import/style findings in the touched GUI/test files, including import ordering, unused imports, constant `getattr`, `capture_output=True`, and explicit `zip(..., strict=False)`.
- Files changed for this follow-up:
  - `gui/pyxcybsim_workbench/widgets/workspace_documents.py`
  - `gui/pyxcybsim_workbench/main_window.py`
  - `gui/pyxcybsim_workbench/widgets/experiment_workspace.py`
  - `gui/pyxcybsim_workbench/widgets/model_workspace.py`
  - `gui/pyxcybsim_workbench/widgets/monitor_workspace.py`
  - `gui/pyxcybsim_workbench/widgets/source_editor.py`
  - `tests/gui/test_workbench_import_smoke.py`
  - `tests/gui/test_workbench_monitor_workspace.py`
  - `doc/pyxcybsim_workbench_ux_stabilization_backlog.md`
- Validation after fix:
  - `conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); origin=None if spec is None else Path(spec.origin).resolve(); print('repo_root=', root); print('core_origin=', origin); raise SystemExit(0 if origin is not None and str(origin).startswith(str(root)) else 1)"` passed under managed escalation, exit 0, confirming `core_origin` under the active worktree.
  - `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_monitor_workspace.py` passed under managed escalation, exit 0, log `notes/agent-runs/2026-07-02/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_tests_gui_test_workbench_monitor_workspace.py_183525.log`.
  - `conda run --no-capture-output -n om_env pyxcybsim-workbench --help` passed under managed escalation, exit 0.
  - `conda run --no-capture-output -n om_env python -m ruff check gui/pyxcybsim_workbench/widgets/workspace_documents.py gui/pyxcybsim_workbench/widgets/source_editor.py gui/pyxcybsim_workbench/widgets/experiment_workspace.py gui/pyxcybsim_workbench/widgets/model_workspace.py gui/pyxcybsim_workbench/widgets/monitor_workspace.py gui/pyxcybsim_workbench/main_window.py tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_monitor_workspace.py` passed under managed escalation, exit 0.
  - `git diff --check` passed, exit 0.
- Manual UX acceptance remains pending: rerun native manual validation for Tab -> MDI notebook visibility, mixed workspace mode action state, global View mode application to all workspaces, Source/Inspector synchronization, and top quick controls for Project Tree, lower panel, and Monitor.

Post-5E.2 manual-validation follow-up 3, 2026-07-02:

- Manual findings: per-cell notebook actions were functional but visually too far to the right; the Project Tree / lower panel / Monitor quick visibility controls worked but should be smaller and placed in the top-right menu-bar area; Monitor needed an explicit control to clear captured artifacts for the currently selected notebook.
- Classification: Workbench GUI/tooling post-5E.2 polish. No `.experimentspec`, `.modelspec`, parser, lowering, simulation, solver, dataset/export, metrics, Modelica/FMU, R/PKNCA, LLM, generated artifact, notebook execution, or external-runtime semantics were changed.
- Fixes:
  - Moved per-cell `Run`, `Clear Output`, and `Capture` controls to the left side of the notebook cell header, with the cell label immediately to their right.
  - Moved the Project Tree / lower panel / Monitor quick visibility controls into the top-right menu-bar area, stored as a stable menu-bar control group and reduced their footprint.
  - Added `Clear Notebook` to Monitor notebook-capture controls. It removes only the captured outputs for the notebook currently selected in the Monitor notebook combo, refreshes Monitor tabs/selectors, disables export when no captures remain, and does not touch files or recompute artifacts.
- Files changed for this follow-up:
  - `gui/pyxcybsim_workbench/widgets/source_editor.py`
  - `gui/pyxcybsim_workbench/widgets/monitor_workspace.py`
  - `gui/pyxcybsim_workbench/main_window.py`
  - `tests/gui/test_workbench_import_smoke.py`
  - `tests/gui/test_workbench_monitor_workspace.py`
  - `doc/pyxcybsim_workbench_ux_stabilization_backlog.md`
- Validation after fix:
  - `conda run --no-capture-output -n om_env python -m ruff check gui/pyxcybsim_workbench/widgets/source_editor.py gui/pyxcybsim_workbench/widgets/monitor_workspace.py gui/pyxcybsim_workbench/main_window.py tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_monitor_workspace.py` passed under managed escalation, exit 0.
  - `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_monitor_workspace.py` passed under managed escalation, exit 0, log `notes/agent-runs/2026-07-02/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_tests_gui_test_workbench_monitor_workspace.py_185727.log`.
  - `conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); origin=None if spec is None else Path(spec.origin).resolve(); print('repo_root=', root); print('core_origin=', origin); raise SystemExit(0 if origin is not None and str(origin).startswith(str(root)) else 1)"` passed under managed escalation, exit 0, confirming `core_origin` under the active worktree.
  - `conda run --no-capture-output -n om_env pyxcybsim-workbench --help` passed under managed escalation, exit 0.
  - `git diff --check` passed, exit 0.
- Manual UX acceptance remains pending: rerun native manual validation for per-cell header placement, top-right compact visibility controls, and Monitor `Clear Notebook` behavior for selected notebook captures.

Manual UX acceptance checklist:

- tabs remain stable/default;
- subwindows are real internal workspace subwindows in Experiment, Model, and Monitor;
- View menu switching is understandable and reversible;
- dirty Save / Discard / Cancel close works from tabs and subwindows;
- active subwindow updates focus-aware actions;
- notebook mode switching does not start/restart kernels, execute, save, lose outputs, duplicate sessions, or mutate notebook JSON;
- Monitor result/capture presentation switching does not recompute or recapture artifacts;
- session restore reopens documents without execution and restores presentation mode safely.

Historical Phase 5E.2 execution prompt retained for traceability:

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase

Read and follow:
- .github/prompts/action-execute-roadmap-phases.prompt.md
- AGENTS.md
- .github/copilot-instructions.md
- doc/guia_operativa_agentes_pyxcybsim.md
- doc/guia_prompt_files_copilot_codex.md
- doc/pyxcybsim_gui_workbench_meta_roadmap.md
- doc/pyxcybsim_workbench_ux_stabilization_backlog.md

Task:
Implement Phase 5E.2 - Minimal Real MDI/Subwindow Implementation from `doc/pyxcybsim_workbench_ux_stabilization_backlog.md`.

Task classification:
GUI/tooling stabilization only. Do not add or change scientific/runtime semantics.

Entry gate:
Start only after Phase 5D.3 manual acceptance, Phase 5D.4 manual acceptance unless explicitly deferred by the user, Phase 5E.1b manual acceptance, and no unresolved notebook execution/responsiveness blocker remains. If the gate is not met, stop and record Phase 5E.2 as blocked.

Scope:
Implement real per-workspace document presentation modes. Keep tab mode as the stable default. Implement a minimal but honest subwindow/MDI mode inside the Experiment, Model, and Monitor document areas only. Do not implement a global application-wide MDI. Do not remove MDI unless a new explicit audit proves minimal MDI would break accepted contracts and the user confirms removal.

Preferred technical direction:
- Add `gui/pyxcybsim_workbench/widgets/workspace_documents.py` or an equivalent local abstraction.
- Implement `DocumentHost` with `add_document(...)`, `close_document(...)`, `active_document()`, `documents()`, `set_presentation_mode("tabs" | "subwindows")`, `save_layout_state()`, and `restore_layout_state()`.
- Implement `TabbedDocumentHost` backed by `QTabWidget`.
- Implement `MdiDocumentHost` backed by `QMdiArea` / `QMdiSubWindow`.
- Preserve the same logical opened document across modes; switching modes must not recreate scientific/runtime state.
- Use the stable notebook session ownership from Phase 5E.1b for notebook documents. Prefer moving/reparenting the existing widget, but if a notebook visual widget must be recreated, bind it back to the existing `NotebookSession` instead of reloading or restarting notebook state.
- Keep focus/action updates compatible with `plan_artifact_action_policy()` and existing main-window actions.

Constraints:
- Do not change core simulation, parser, validator, lowering, datasets, metrics, Modelica/FMU, notebook execution, R/PKNCA, or LLM semantics.
- Do not execute simulations, notebooks, generation, external runtimes, or LLM calls merely from selection, open, refresh, restore, mode switching, or presentation-mode switching.
- Switching between tab mode and MDI/subwindow mode must not restart kernels, shutdown kernels unexpectedly, execute cells, save automatically, lose outputs, lose dirty state, duplicate documents, mutate notebook JSON, or trigger `.experimentspec` execution.
- Mode switching must not start kernels for sessions that have no live kernel.
- Monitor artifacts must remain already-materialized inspection artifacts; mode switching must not recompute result artifacts or notebook captures.
- Keep widgets as orchestration adapters over services/viewmodels.
- Do not proceed to Phase 6.

Validation:
Run focused GUI tests through `tools/agent/run_tests.py`, installed `pyxcybsim-workbench --help`, and static hygiene for edited files. Include coverage for tab default, duplicate-open activation, mode switch without document duplication, dirty Save / Discard / Cancel close, notebook widget/session preservation across mode switch using the Phase 5E.1b registry, active subwindow action updates, session restore without execution, and Monitor artifact non-recompute behavior. Manual UX acceptance must confirm that tabs remain stable, real internal subwindows are usable per workspace, close is clean, and no fake/deferred MDI menu remains.
```

### Phase 6 - Native Qt Project Tree Model

Objective: replace or deeply refactor the current `QTreeWidget` rebuild approach with a native Qt model/view architecture that supports lazy loading, incremental updates, semantic badges, source-status overlays, project filters, and fast watcher behavior.

Design options to evaluate:

- `QTreeView + QAbstractItemModel`, with a Workbench-owned project/artifact model and explicit insert/remove/data-change events.
- `QFileSystemModel + QSortFilterProxyModel + semantic/delegate layer`, with Qt-owned filesystem watching and a Workbench classification/provenance overlay.

Acceptance criteria:

- No full-tree clear/rebuild for ordinary refresh.
- Lazy folder loading and incremental updates keep the GUI responsive on large repositories.
- Standard, Advanced, Show All, and project-local `.pyxcybsim/workbench_ui.json` filters are explicit and testable.
- Semantic artifact classification stays in services/viewmodels; Qt widgets do not own scientific semantics.
- Generated/protected/detached/source/output/external status appears as badges/icons/tooltips without importing arbitrary Python or executing workflows.
- Watcher behavior is bounded, debounced, and safe on Windows.
- Existing workspace routing, source-opening, context-menu, focus/action, and diagnostics contracts survive the refactor.

Exclusions:

- Do not change core simulation, parser, validator, lowering, execution, datasets, metrics, Modelica/FMU, notebook execution, R/PKNCA, or LLM semantics.
- Do not implement this phase before Phase 4 and Phase 5 stabilize the command/workflow surfaces.
- Do not move notebook UX work into Phase 6; notebook execution responsiveness belongs to Phase 5D.3 and notebook ergonomics/capture UX belongs to Phase 5D.4.
- Do not move MDI/subwindow implementation into Phase 6; Phase 5E.2 owns real per-workspace document presentation modes unless the user explicitly defers or removes MDI after the audit and after accounting for Phase 5E.1b notebook session ownership.

Ready-to-use Phase 6 prompt:

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase

Read and follow:
- .github/prompts/action-execute-roadmap-phases.prompt.md
- AGENTS.md
- .github/copilot-instructions.md
- doc/guia_operativa_agentes_pyxcybsim.md
- doc/guia_prompt_files_copilot_codex.md
- doc/pyxcybsim_gui_workbench_meta_roadmap.md
- doc/pyxcybsim_workbench_ux_stabilization_backlog.md

Task:
Implement Phase 6 - Native Qt Project Tree Model from `doc/pyxcybsim_workbench_ux_stabilization_backlog.md`.

Task classification:
GUI/tooling stabilization and project-tree architecture refactor only. Do not add scientific/runtime semantics.

Entry gate:
Start only after human manual UX acceptance confirms Phase 5C.2 Monitor plot controls/export dialog/reveal behavior, Phase 5D.3 notebook execution responsiveness/feedback routing, Phase 5D.4 notebook ergonomics/capture UX or an explicit recorded deferral, Phase 5E.1b stable notebook ownership, Phase 5E.2 real per-workspace MDI/subwindow implementation acceptance or explicit user decision to defer/remove MDI, create/open/edit/save, validation, explicit generation, explicit execution, diagnostics routing, scrollable feedback tabs, and clean close behavior are acceptable. If acceptance is missing, stop and record Phase 6 as blocked.

Scope:
Replace or deeply refactor the current `QTreeWidget` rebuild approach with a native Qt model/view architecture that supports lazy loading, incremental updates, semantic badges, source-status overlays, project filters, and fast watcher behavior. Evaluate `QTreeView + QAbstractItemModel` versus `QFileSystemModel + QSortFilterProxyModel + semantic/delegate layer` and implement the smallest coherent option that removes full-tree synchronous rebuilds for ordinary refresh.

Constraints:
- Do not change core simulation, parser, validator, lowering, execution, datasets, metrics, Modelica/FMU, notebook execution, R/PKNCA, or LLM semantics.
- Do not execute simulations, notebooks, generation, external runtimes, or LLM calls from selection, open, refresh, watcher, or restore.
- Do not implement MDI/subwindow document presentation work in Phase 6.
- Do not import arbitrary project Python modules for classification.
- Keep artifact classification and source-status policy in services/viewmodels; Qt widgets must remain orchestration/inspection adapters.
- Do not edit generated artifacts directly.

Validation:
Run focused GUI/project-tree tests through `tools/agent/run_tests.py`, installed `pyxcybsim-workbench --help`, and static hygiene for edited files. Manual UX acceptance must report refresh responsiveness, watcher behavior, Standard/Advanced filters, semantic badges/tooltips, selection/opening preservation, and clean close.
```

Phase 6 execution record, 2026-07-02:

- Status: implemented programmatically; focused Project Tree validation passes. The full requested GUI validation batch still needs a follow-up because pytest exits with `3221225477` after the listed tests pass, with teardown traces from Qt/notebook widgets in `gui/pyxcybsim_workbench/widgets/source_editor.py`.
- Classification: Workbench GUI/tooling stabilization and project-tree architecture refactor only. No `.modelspec`, `.experimentspec`, parser, validator, lowering, execution, simulation, solver, dataset/export, metrics, Modelica/FMU, R/PKNCA, LLM, generated artifact, notebook execution, or external-runtime semantics were changed.
- Files inspected: `AGENTS.md`, `.github/copilot-instructions.md`, `.github/prompts/action-execute-roadmap-phases.prompt.md`, `doc/guia_operativa_agentes_pyxcybsim.md`, `doc/guia_prompt_files_copilot_codex.md`, `doc/pyxcybsim_gui_workbench_meta_roadmap.md`, this backlog, `gui/pyxcybsim_workbench/widgets/project_tree.py`, `gui/pyxcybsim_workbench/main_window.py`, `gui/pyxcybsim_workbench/services/artifact_registry.py`, `gui/pyxcybsim_workbench/services/source_status.py`, `gui/pyxcybsim_workbench/services/workbench_ui_config_service.py`, `tests/gui/test_workbench_project_service.py`, `tests/gui/test_workbench_import_smoke.py`, and `tests/gui/test_workbench_source_status.py`.
- Files changed: `gui/pyxcybsim_workbench/widgets/project_tree.py`, `gui/pyxcybsim_workbench/main_window.py`, `tests/gui/test_workbench_project_service.py`, `tests/gui/test_workbench_import_smoke.py`, and this backlog.
- Implementation summary:
  - Replaced the live Project Tree widget with `QTreeView + QAbstractItemModel`.
  - Preserved Qt roles for artifact path, artifact kind, source status, editable-source policy, source path, node kind, and project-relative path.
  - Kept artifact classification and source-status policy in services/viewmodels; the Qt widget/model only adapts existing `ProjectTreeNode` data for display.
  - Added lazy model branch loading through `hasChildren`, `canFetchMore`, and `fetchMore`.
  - Added incremental model synchronization for refreshes using insert/remove/move/data-change operations on the existing model instead of rebuilding `QTreeWidgetItem` trees.
  - Preserved selection restore, expansion restore, context menu behavior, Delete shortcut, open routing, watcher debounce policy, header sizing, layout persistence, Standard/Advanced/Show All filter properties, and `.pyxcybsim/workbench_ui.json` styling/filter behavior.
  - Updated focused GUI tests to assert the native model/view contract, lazy-loading property, incremental refresh, and semantic roles.
- Validation:
  - Initial sandbox attempt for the requested test command failed with Windows sandbox `conda.exe` access denied; rerun through managed escalation as instructed by `AGENTS.md`.
  - Requested command rerun through managed escalation: `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_monitor_workspace.py`.
  - Requested command result: wrapper log `notes/agent-runs/2026-07-02/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_tests_gui_test_workbench_project_service.py_tests_gui__194328.log`; pytest process exit code `3221225477`; the visible log tail lists the selected tests as `PASSED` before process termination and shows Qt/notebook teardown traces in `source_editor.py`.
  - Focused Project Tree command: `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_project_service.py`; exit code `0`; log `notes/agent-runs/2026-07-02/pytest_sandbox_tests_gui_test_workbench_project_service.py_194657.log`.
  - CLI smoke: `conda run --no-capture-output -n om_env pyxcybsim-workbench --help`; exit code `0`.
  - Ruff hygiene: `conda run --no-capture-output -n om_env python -m ruff check gui/pyxcybsim_workbench/widgets/project_tree.py gui/pyxcybsim_workbench/main_window.py tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_project_service.py`; exit code `0`.
  - Static hygiene: `git diff --check -- gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/widgets/project_tree.py tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_project_service.py doc/pyxcybsim_workbench_ux_stabilization_backlog.md`; exit code `0`.
- Manual UX acceptance required before Phase 7: native validation should confirm refresh responsiveness, watcher behavior, Standard/Advanced/Show All filters, badges/tooltips, selection/opening preservation, context menus, and clean close.
- Recommended next action: first review/resolve or explicitly accept the full GUI validation teardown issue, then perform manual UX acceptance of Phase 6. Only after Phase 6 is accepted should Phase 7 begin.

Post-Phase-6 manual-validation follow-up, 2026-07-02:

- Status: implemented and automatically validated.
- Classification: Workbench GUI/tooling polish after Phase 6. No `.modelspec`, `.experimentspec`, parser, validator, lowering, execution semantics, simulation, solver, dataset/export, metrics, Modelica/FMU, R/PKNCA, LLM, generated artifact, notebook file format, or external-runtime semantics were changed.
- Manual findings addressed:
  - Selecting a notebook code cell through the left cell index could reveal the cell with horizontal scroll offset, cutting the left side of the source text.
  - Notebook execution messages routed to `Execution` could update the lower tab without restoring the hidden lower central panel.
  - The native Qt Project Tree is much improved but still has a small perceived delay.
- Implementation summary:
  - Notebook cell reveal now resets the notebook scroll-area horizontal scrollbar and the selected cell editor horizontal scrollbar to their minimum positions after revealing a cell.
  - Source-editor feedback routing to lower Workbench tabs now restores the lower central panel, selects the relevant tab, and synchronizes the View/quick-toggle controls when `Execution`, `Diagnostics`, `Messages`, or other lower tabs receive content from the editor path.
  - Added GUI smoke coverage for horizontal-scroll reset on notebook cell reveal and lower-panel restoration from editor-routed `Execution` messages.
- Project Tree delay analysis:
  - The remaining delay is likely dominated by filesystem scanning/classification, source-status checks, and UI expansion/selection restoration rather than by `QTreeWidget` item creation, which Phase 6 already removed.
  - Low-CPU improvement options for a later pass: maintain a cached artifact snapshot keyed by relative path and mtime/size; classify only changed watcher paths instead of rescanning visible roots; defer expensive generated/stale-source checks until a branch is expanded or an artifact row becomes visible; coalesce refreshes over a slightly longer debounce window; cap expansion/selection restore for large trees; and perform chunked model updates with an idle timer so the GUI paints between batches.
  - Avoid high-CPU polling. Keep auto-refresh watcher-based and disabled by default unless the user enables it.
- Validation:
  - `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py`; exit code `0`; log `notes/agent-runs/2026-07-02/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_201153.log`.
  - `conda run --no-capture-output -n om_env python -m ruff check gui/pyxcybsim_workbench/widgets/source_editor.py tests/gui/test_workbench_import_smoke.py`; exit code `0`.
  - `git diff --check -- gui/pyxcybsim_workbench/widgets/source_editor.py tests/gui/test_workbench_import_smoke.py doc/pyxcybsim_workbench_ux_stabilization_backlog.md`; exit code `0`.
- Manual UX acceptance still required before Phase 7: confirm notebook index selection always reveals the selected code cell from its left edge, execution feedback restores/selects the lower `Execution` tab when hidden, and the current Project Tree delay is acceptable or should become a dedicated low-CPU cache/incremental-scan follow-up.

### Phase 6B - Low-CPU Incremental Project Artifact Cache and Refresh

Status: implemented programmatically on 2026-07-02; focused automated validation passes. Manual UX acceptance received from the user on 2026-07-02, which opens Phase 7.

Task classification: Workbench GUI/tooling performance stabilization and project-tree refresh architecture only. No `.modelspec`, `.experimentspec`, parser, validator, lowering, execution, simulation, solver, dataset/export, metrics, summaries, Modelica/FMU, R/PKNCA, LLM, notebook execution, generated artifact, or external-runtime semantics were changed.

Objective: reduce the remaining Project Tree refresh delay after Phase 6 by reusing a service-level artifact snapshot cache and refreshing changed paths/subtrees incrementally without aggressive polling or full rescans from watcher events.

Root-cause assessment:

- Phase 6 removed the old `QTreeWidget` rebuild architecture and introduced `QTreeView + QAbstractItemModel`, lazy loading, and incremental model synchronization.
- The remaining perceived delay is dominated by filesystem scanning, artifact classification, source-status/provenance checks, generated/stale-source checks, and best-effort expansion/selection restoration.
- The selected Phase 6B strategy reduces classification work before considering chunked Qt model updates. Chunked updates were not needed in this pass because focused smoke validation shows the existing Qt model sync remains compatible once the expensive service-side work is cached/reused.

Implementation summary:

- Added a non-Qt `ArtifactSnapshotCache` service in `gui/pyxcybsim_workbench/services/project_tree_cache_service.py`.
- Cache key policy: normalized project-relative path, with cheap file identity `(mtime_ns, size, is_dir)` plus artifact kind, source-status summary, classification version, deferred-classification flag, and last-seen refresh id.
- Invalidation policy:
  - unchanged `mtime_ns/size/is_dir` entries with the current classification version are reused;
  - changed identity invalidates and reclassifies only that entry;
  - deleted files are pruned from the cache/model for full snapshot refreshes or affected dirty-path subtrees;
  - `Full Project Rescan` forces detailed reclassification and rebuilds the cache explicitly.
- Watcher/dirty-path policy:
  - auto-refresh remains disabled by default;
  - watcher events only enqueue dirty directories/paths through the existing debounce timer;
  - dirty-path refreshes scan bounded dirty subtrees instead of triggering a full project rescan;
  - no polling loop was added.
- Deferred-classification policy:
  - normal non-full refresh can classify changed/new `.py` and `.ipynb` rows cheaply and mark detailed generated/provenance status as deferred/unknown;
  - selection/opening/context-menu planning still resolves detailed status on demand through the existing source-opening services;
  - explicit full rescan recomputes detailed status.
- Expansion/selection restore policy:
  - existing best-effort restore is preserved for normal small refreshes;
  - restore remains skipped for full rescans and large item counts according to the existing cap;
  - refresh messages report when selection restoration is skipped or fails.
- Timing diagnostics now report cache/filesystem/classification/prune timings, refresh scope, changed/reused/added/removed/deferred counts, scanned/stat counts, model update time, expansion/selection restore time, watcher update time, and total time.
- Preserved contracts:
  - `QTreeView + QAbstractItemModel` remains the Qt presentation model.
  - Qt roles for artifact path, artifact kind, source status, editable-source policy, source path, node kind, and project-relative path are preserved.
  - Artifact classification and source-status planning stay in services; widgets do not own scientific semantics.
  - Standard/Advanced/Show All filters, context menu behavior, Delete shortcut, open routing, watcher debounce, header sizing, and layout persistence remain in place.
  - Refresh, watcher events, expansion, selection, and restore do not import arbitrary project Python and do not execute simulations, notebooks, generation, external runtimes, R/PKNCA, Modelica/FMU, or LLM calls.

Files inspected:

- `AGENTS.md`
- `.github/copilot-instructions.md`
- `doc/guia_operativa_agentes_pyxcybsim.md`
- `doc/guia_prompt_files_copilot_codex.md`
- `doc/pyxcybsim_gui_workbench_meta_roadmap.md`
- this backlog
- `.github/prompts/action-execute-roadmap-phases.prompt.md`
- `gui/pyxcybsim_workbench/widgets/project_tree.py`
- `gui/pyxcybsim_workbench/main_window.py`
- `gui/pyxcybsim_workbench/services/artifact_registry.py`
- `gui/pyxcybsim_workbench/services/source_status.py`
- `gui/pyxcybsim_workbench/services/workbench_ui_config_service.py`
- `gui/pyxcybsim_workbench/actions.py`
- `tests/gui/test_workbench_project_service.py`
- `tests/gui/test_workbench_import_smoke.py`
- `tests/gui/test_workbench_source_status.py`

Files changed:

- `gui/pyxcybsim_workbench/services/project_tree_cache_service.py`
- `gui/pyxcybsim_workbench/services/artifact_registry.py`
- `gui/pyxcybsim_workbench/services/__init__.py`
- `gui/pyxcybsim_workbench/widgets/project_tree.py`
- `gui/pyxcybsim_workbench/main_window.py`
- `tests/gui/test_workbench_project_tree_cache_service.py`
- `tests/gui/test_workbench_project_service.py`
- `tests/gui/test_workbench_import_smoke.py`
- this backlog

Automated validation:

- Import-origin check: `conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"`; initial sandbox attempt failed with Windows `conda.exe` access denied, rerun with managed escalation; exit code `0`; `core_origin` resolved to this checkout.
- Ruff hygiene: `conda run --no-capture-output -n om_env python -m ruff check gui/pyxcybsim_workbench/services/artifact_registry.py gui/pyxcybsim_workbench/services/project_tree_cache_service.py gui/pyxcybsim_workbench/services/__init__.py gui/pyxcybsim_workbench/widgets/project_tree.py gui/pyxcybsim_workbench/main_window.py tests/gui/test_workbench_project_tree_cache_service.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_import_smoke.py`; exit code `0`.
- Focused cache/project-tree GUI command: `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_project_tree_cache_service.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_import_smoke.py`; exit code `0`; log `notes/agent-runs/2026-07-02/pytest_sandbox_tests_gui_test_workbench_project_tree_cache_service.py_tests_gui_test_workbench_project_service_203710.log`.
- Relevant existing GUI tests: `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_source_status.py tests/gui/test_workbench_external_editor_service.py`; exit code `0`; log `notes/agent-runs/2026-07-02/pytest_sandbox_tests_gui_test_workbench_source_status.py_tests_gui_test_workbench_external_editor_service.py_203747.log`.
- CLI smoke: `conda run --no-capture-output -n om_env pyxcybsim-workbench --help`; exit code `0`.
- Static hygiene after backlog update: `git diff --check -- doc/pyxcybsim_workbench_ux_stabilization_backlog.md gui/pyxcybsim_workbench/services/artifact_registry.py gui/pyxcybsim_workbench/services/project_tree_cache_service.py gui/pyxcybsim_workbench/services/__init__.py gui/pyxcybsim_workbench/widgets/project_tree.py gui/pyxcybsim_workbench/main_window.py tests/gui/test_workbench_project_tree_cache_service.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_import_smoke.py`; exit code `0`.

Required automated coverage added or preserved:

- unchanged files are reused from cache;
- changed `mtime_ns/size` invalidates a cache entry;
- deleted files are removed from cache/model for the affected subtree;
- new files are added incrementally;
- watcher-style dirty-path refresh does not trigger a full project rescan;
- Full Project Rescan rebuilds/recomputes detailed classification explicitly;
- expensive `.py`/`.ipynb` generated/provenance classification can be deferred;
- deferred rows preserve a safe unknown/deferred placeholder status;
- Standard/Show All filters remain distinct;
- no arbitrary project Python is imported during cache classification;
- selection/opening and existing source-status/external-open policies still pass focused GUI tests.

Manual UX acceptance checklist for Phase 6B:

- Normal Refresh Visible Project feels near-instant for ordinary source-tree changes.
- Creating a source file externally appears after watcher/manual refresh without a long freeze.
- Deleting or renaming a file externally is reflected correctly.
- Full Project Rescan is clearly heavier and explicitly labelled.
- Messages/status report refresh scope, changed/reused/added/removed/deferred counts, scanned/stat counts, and timings.
- Tree selection and expansion are preserved when practical and skipped only under the documented caps.
- Standard/Advanced/Show All filters behave as before.
- Context menus, open routing, Delete shortcut, copy path, reveal, external open, and workspace-open actions still work.
- No scientific/runtime action is triggered by refresh, watcher events, expansion, selection, or restore.
- Close is clean.

Remaining performance risks:

- A manual refresh without dirty-path information still has to stat the visible candidate paths; it avoids expensive reclassification for unchanged files but cannot avoid filesystem traversal entirely.
- Very broad Windows watcher events at high-level directories may still scan a bounded visible subtree, not individual files, because the OS event may not provide exact changed file paths.
- If future projects have very large visible source trees, chunked model update scheduling may still be worth adding, but it is intentionally deferred until cache/incremental refresh evidence shows it is needed.

Recommended next action after acceptance: proceed to Phase 7. Phase 7 remains reserved for final GUI styling, theme system, dark mode, and feedback-panel polish; it was not implemented in Phase 6B.

### Phase 7 - Final GUI Styling, Theme System, and Feedback Panel Polish

Status: implemented programmatically on 2026-07-02 after manual acceptance of **Phase 6B - Low-CPU Incremental Project Artifact Cache and Refresh**. Focused automated validation passes. Manual Phase 7 follow-up corrections were implemented on 2026-07-03 for theme coverage, appearance settings, standard file classification, About, Environment Info, Help skeleton, notebook dark-mode surfaces, and MDI chrome/cursor affordances. Native manual UX acceptance of the corrected Phase 7 was received from the user on 2026-07-03. Phase 7 is complete, and the Workbench UX stabilization backlog is closed.

Objective: refine the Workbench GUI after the core usability, notebook, MDI, and project-tree architecture phases are accepted. The target is a clean but more professional Workbench appearance, with a light theme improved beyond the current plain style and a selectable dark theme similar in spirit to VS Code.

Task classification: Workbench GUI/style/tooling refinement only. This phase must not change `.modelspec` semantics, `.experimentspec` parser/validator/lowering/execution semantics, simulation, datasets, metrics, summaries, Modelica/FMU, R/PKNCA, LLM, notebook execution semantics, or generated artifact semantics.

Dependency and placement:

- Phase 7 is intentionally after Phase 6B so that theme/style work does not distract from the native Qt project-tree model architecture or its low-CPU refresh follow-up.
- Phase 6B is implemented programmatically and was manually accepted by the user on 2026-07-02.
- Phase 5E.1b and Phase 5E.2 are treated as manually validated input context for this later refinement phase.

Scope:

1. Professional light theme refinement.

   Improve the current light-mode visual style while keeping the Workbench clean, dense, and technical:

   - preserve the current clean style and avoid decorative clutter;
   - add subtle panel delineation, soft borders, restrained beveling, and light gradients only where they improve readability;
   - approximate the professional feel of Matlab App Designer / Simulink-like workbenches without introducing large whitespace or excessive decorative cards;
   - keep active controls and blue accent states coherent within the theme rather than isolated blue highlights.

   Specific areas to review and style:

   - main workspaces;
   - Project Tree;
   - Experiment workspace;
   - Model workspace;
   - Monitor workspace;
   - lower feedback tabs;
   - Inspector;
   - menus;
   - toolbars;
   - tab bars;
   - splitters;
   - status bar;
   - document headers;
   - notebook cell blocks;
   - table viewers;
   - Monitor plot panels.

   Acceptance: the Workbench still feels clean, but no longer flat or unfinished. Panel boundaries are clear without wasting space.

2. Theme system and Tools menu.

   Add a theme system with at least:

   - `light`;
   - `dark`.

   The light theme remains the default. The dark theme should be selectable from a new top-level `Tools` menu placed to the left of `Help`.

   Initial menu structure:

   ```text
   Tools >
     Theme >
       Light
       Dark
   ```

   Equivalent clear menu structure is acceptable if it fits the existing action/menu architecture better.

   Dark theme direction:

   - similar in spirit to VS Code dark mode;
   - readable for long coding/modeling sessions;
   - no pure black unless justified;
   - good contrast for tree, editors, tabs, messages, diagnostics, and Monitor tables;
   - syntax highlighting remains readable;
   - generated/read-only/protected states remain visible;
   - diagnostics, errors, and warnings remain distinguishable.

   Tools menu policy:

   - create `Tools` to the left of `Help`;
   - initial content is theme selection only;
   - leave it as a future expansion point for tools, settings, diagnostics, environment, and optional integrations;
   - do not overload `Tools` with scientific execution semantics;
   - do not call external runtimes from theme/tool menu actions unless a later phase explicitly designs that behavior.

3. Project-local GUI configuration in `.pyxcybsim/config.json`.

   Extend project-local GUI configuration under `.pyxcybsim/config.json`. Do not create a separate config file unless a later implementation audit finds a strong reason.

   Required policy:

   - configuration must be backward-compatible with missing keys;
   - malformed config must report a warning and fall back to safe defaults;
   - theme switching must persist the selected theme without mutating scientific source files or generated artifacts;
   - the exact schema may differ if `gui/pyxcybsim_workbench/services/workbench_config_service.py` already defines a better structure, but the implemented schema must be clear and documented.

   Required configuration capabilities:

   - current theme;
   - accent color;
   - font sizes for menus;
   - font sizes for Project Tree;
   - font sizes for editors/notebook cells;
   - optional global UI font size or scale;
   - optional panel border radius / bevel strength / spacing if implemented;
   - optional tree row height;
   - optional editor line height.

   Suggested schema:

   ```json
   {
     "workbench": {
       "theme": {
         "name": "light",
         "accent_color": "#2f6db3",
         "light": {
           "panel_background": "#f7f7f7",
           "workspace_background": "#ffffff",
           "border": "#c8c8c8",
           "soft_border": "#dddddd"
         },
         "dark": {
           "panel_background": "#252526",
           "workspace_background": "#1e1e1e",
           "border": "#3c3c3c",
           "soft_border": "#2d2d30"
         }
       },
       "fonts": {
         "menu_point_size": 9,
         "tree_point_size": 9,
         "editor_point_size": 10,
         "notebook_point_size": 10
       },
       "layout": {
         "tree_row_height": 22,
         "panel_border_radius": 4,
         "panel_spacing": 4
       }
     }
   }
   ```

4. Theme service and QSS direction.

   Phase 7 should likely introduce or consolidate:

   - a theme service;
   - QSS generation/application;
   - theme persistence;
   - config loading/validation;
   - safe defaults if config is missing or malformed.

   Likely files for later implementation:

   - `gui/pyxcybsim_workbench/services/workbench_config_service.py`;
   - `gui/pyxcybsim_workbench/services/theme_service.py`;
   - `gui/pyxcybsim_workbench/resources/styles/light.qss`;
   - `gui/pyxcybsim_workbench/resources/styles/dark.qss`;
   - `gui/pyxcybsim_workbench/main_window.py`;
   - `gui/pyxcybsim_workbench/actions.py`;
   - `gui/pyxcybsim_workbench/widgets/*`;
   - focused GUI tests under `tests/gui/`.

   These were the implementation targets for the Phase 7 pass. The implementation record below lists the files actually changed.

5. Lower feedback panel auto-open behavior.

   Add UI feedback behavior so the lower central feedback panel is not missed when hidden or minimized.

   Required behavior:

   - if the lower panel is hidden and a new `Messages`, `Diagnostics`, `Execution`, or `Logs` entry is added, the lower panel should open/restore automatically according to severity and context;
   - the relevant tab should become selected if the message severity or context warrants it;
   - routine low-priority messages may restore less aggressively if the UI policy distinguishes severity;
   - errors and diagnostics should always make the feedback panel visible;
   - the behavior must not steal focus unnecessarily from text editing unless the event is an error or blocking diagnostic;
   - this behavior must not execute anything and must remain UI feedback only.

   Suggested policy:

   - `Diagnostics` error -> restore lower panel and select Diagnostics;
   - `Execution` start/failure/finish -> restore lower panel and select Execution when execution was user-triggered;
   - `Messages` informational event -> restore lower panel only if it relates to a just-triggered user action or if the panel was previously auto-opened by workflow;
   - `Logs` -> do not auto-open for routine logs unless explicitly configured.

   Suggested configuration:

   ```json
   {
     "workbench": {
       "feedback": {
         "auto_open_lower_panel": true,
         "auto_select_diagnostics_on_error": true,
         "auto_select_execution_on_run": true
       }
     }
   }
   ```

6. Implementation validation plan.

   Expected validation commands for the implementation:

   ```powershell
   conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_monitor_workspace.py
   conda run --no-capture-output -n om_env pyxcybsim-workbench --help
   git diff --check -- gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/actions.py gui/pyxcybsim_workbench/services/workbench_config_service.py gui/pyxcybsim_workbench/services/theme_service.py gui/pyxcybsim_workbench/resources/styles tests/gui doc/pyxcybsim_workbench_ux_stabilization_backlog.md
   ```

   Tests to add or preserve:

   - theme config loads from `.pyxcybsim/config.json`;
   - missing config falls back safely;
   - malformed config reports a warning and uses defaults;
   - `Tools > Theme` actions exist;
   - dark/light theme switching persists;
   - editor/tree/menu font size config applies or is represented in the theme plan;
   - lower feedback panel auto-restores on Diagnostics/Execution messages;
   - hidden lower panel does not miss errors;
   - no scientific/runtime action occurs from theme switching.

7. Manual UX acceptance checklist.

   - Light theme looks cleaner and more professional than the current flat style.
   - Panel boundaries are clear without wasting space.
   - Bevel/border styling is subtle and not decorative.
   - Menus, tree, editors, notebook cells, Monitor tables, and feedback tabs are readable.
   - Blue/active accent is coherent and configurable.
   - `.pyxcybsim/config.json` can control theme, accent color, and font sizes.
   - Tools menu appears to the left of Help.
   - Tools > Theme > Light/Dark works.
   - Dark theme is readable and similar in spirit to VS Code dark mode.
   - Theme switching does not alter project files, generated artifacts, scientific sources, or runtime state.
   - Hidden lower feedback panel auto-opens when Diagnostics/Execution receives a relevant new entry.
   - Error diagnostics are not missed.
   - Auto-open behavior does not steal focus excessively during ordinary editing.
   - Close/reopen preserves selected theme and relevant style configuration.
   - No scientific/runtime action is triggered by theme/style/menu changes.

8. Completion report requirements.

   The future Phase 7 implementation report must include:

   - theme system implemented;
   - files inspected;
   - files changed;
   - config keys added;
   - light theme changes;
   - dark theme changes;
   - Tools menu behavior;
   - lower panel auto-open behavior;
   - validation commands and exit codes;
   - manual UX acceptance result;
   - skipped items and why;
   - preserved contracts;
   - remaining post-stabilization polish items.

Implementation record on 2026-07-02:

- Theme system implemented:
  - added a Qt-free `gui/pyxcybsim_workbench/services/theme_service.py` that builds a `ThemeApplicationPlan`;
  - moved the visual skin from the old fixed `main_window.py` stylesheet into QSS resources under `gui/pyxcybsim_workbench/resources/styles/light.qss` and `gui/pyxcybsim_workbench/resources/styles/dark.qss`;
  - `main_window.py` applies the generated stylesheet and exposes selected theme, accent color, font sizes, row height, border radius, spacing, and feedback policy as Workbench window properties.
- Config keys added under `.pyxcybsim/config.json` through `workbench_config_service.py`:
  - `workbench.theme.name`;
  - `workbench.theme.accent_color`;
  - `workbench.theme.light.panel_background`;
  - `workbench.theme.light.workspace_background`;
  - `workbench.theme.light.border`;
  - `workbench.theme.light.soft_border`;
  - `workbench.theme.dark.panel_background`;
  - `workbench.theme.dark.workspace_background`;
  - `workbench.theme.dark.border`;
  - `workbench.theme.dark.soft_border`;
  - `workbench.fonts.menu_point_size`;
  - `workbench.fonts.tree_point_size`;
  - `workbench.fonts.editor_point_size`;
  - `workbench.fonts.notebook_point_size`;
  - `workbench.fonts.ui_point_size`;
  - `workbench.layout.tree_row_height`;
  - `workbench.layout.panel_border_radius`;
  - `workbench.layout.panel_spacing`;
  - `workbench.layout.editor_line_height`;
  - `workbench.feedback.auto_open_lower_panel`;
  - `workbench.feedback.auto_select_diagnostics_on_error`;
  - `workbench.feedback.auto_select_execution_on_run`.
- Backward-compatible config policy:
  - missing config or missing keys use safe defaults;
  - malformed JSON reports diagnostics and uses defaults;
  - theme switching persists only the Workbench UI theme key and preserves unrelated config keys;
  - the existing top-level `notebook.cell_width_chars` config remains supported.
- Light theme changes:
  - keeps the existing clean style but adds clearer panel borders, restrained bevel radius, denser menu/tool/button states, subtle header gradient, coherent blue active state, styled splitters, tab bars, feedback tabs, notebook cell blocks, table viewers, and status bar.
- Dark theme changes:
  - adds a VS Code-like dark palette based on `#1e1e1e`, `#252526`, and `#2d2d30`;
  - avoids pure black;
  - styles tree, menus, editors, tabs, notebook cells, feedback text areas, table viewers, and status bar for long-session readability.
- Tools menu behavior:
  - `Tools` is created immediately to the left of `Help`;
  - initial content is `Tools > Theme > Light/Dark`;
  - Light and Dark are exclusive checkable actions;
  - switching theme updates the main-window stylesheet and persists `.pyxcybsim/config.json`;
  - no simulation, generation, notebook execution, external runtime, Modelica/FMU, R/PKNCA, or LLM action is triggered by theme switching.
- Lower feedback panel behavior:
  - `Messages`, `Diagnostics`, and `Execution` updates restore/select the lower panel by default when hidden;
  - `Logs` restore only for urgent text by default;
  - `Diagnostics` and `Execution` restoration can be disabled independently through config;
  - the policy is used by both `main_window.py` lower-tab updates and `source_editor.py` notebook/execution reporting;
  - restoration updates visibility and selected tab without executing anything.

Files inspected for this implementation:

- `AGENTS.md`
- `.github/copilot-instructions.md`
- `doc/guia_operativa_agentes_pyxcybsim.md`
- `doc/guia_prompt_files_copilot_codex.md`
- `doc/pyxcybsim_gui_workbench_meta_roadmap.md`
- this backlog
- `.github/prompts/action-execute-roadmap-phases.prompt.md`
- `gui/pyxcybsim_workbench/services/workbench_config_service.py`
- `gui/pyxcybsim_workbench/actions.py`
- `gui/pyxcybsim_workbench/main_window.py`
- `gui/pyxcybsim_workbench/widgets/source_editor.py`
- `tests/gui/test_workbench_import_smoke.py`
- `tests/gui/test_workbench_project_service.py`
- `tests/gui/test_workbench_monitor_workspace.py`

Files changed:

- `gui/pyxcybsim_workbench/services/workbench_config_service.py`
- `gui/pyxcybsim_workbench/services/theme_service.py`
- `gui/pyxcybsim_workbench/resources/styles/light.qss`
- `gui/pyxcybsim_workbench/resources/styles/dark.qss`
- `gui/pyxcybsim_workbench/actions.py`
- `gui/pyxcybsim_workbench/main_window.py`
- `gui/pyxcybsim_workbench/widgets/source_editor.py`
- `tests/gui/test_workbench_theme_service.py`
- `tests/gui/test_workbench_import_smoke.py`
- this backlog

Automated validation:

- Ruff hygiene command: `conda run --no-capture-output -n om_env ruff check gui/pyxcybsim_workbench/services/workbench_config_service.py gui/pyxcybsim_workbench/services/theme_service.py gui/pyxcybsim_workbench/actions.py gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/widgets/source_editor.py tests/gui/test_workbench_theme_service.py tests/gui/test_workbench_import_smoke.py`; initial sandbox attempt hit the known Windows `conda.exe` access-denied issue, rerun with managed escalation; exit code `0`.
- Focused Phase 7 GUI tests: `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_theme_service.py tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_monitor_workspace.py`; exit code `0`; log `notes/agent-runs/2026-07-02/pytest_sandbox_tests_gui_test_workbench_theme_service.py_tests_gui_test_workbench_import_smoke.py_tests_gui_te_210953.log`.
- CLI smoke: `conda run --no-capture-output -n om_env pyxcybsim-workbench --help`; exit code `0`.
- Static hygiene after backlog update: `git diff --check -- doc/pyxcybsim_workbench_ux_stabilization_backlog.md gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/actions.py gui/pyxcybsim_workbench/services/workbench_config_service.py gui/pyxcybsim_workbench/services/theme_service.py gui/pyxcybsim_workbench/resources/styles gui/pyxcybsim_workbench/widgets/source_editor.py tests/gui/test_workbench_theme_service.py tests/gui/test_workbench_import_smoke.py`; exit code `0`.

Automated coverage added or preserved:

- theme config loads from `.pyxcybsim/config.json`;
- missing config falls back safely;
- default config creation remains backward-compatible with `notebook.cell_width_chars`;
- malformed config reports diagnostics and falls back safely;
- Light/Dark theme plans build from QSS resources;
- font sizes, accent color, tree row height, and feedback policy are represented in the theme/config plan;
- `Tools > Theme` actions exist and are exclusive;
- dark/light theme switching persists the selected theme;
- lower feedback panel auto-restores and selects `Messages`/`Execution` in focused GUI smoke;
- no scientific/runtime action is invoked by theme switching.

Manual UX acceptance completed on 2026-07-03:

- user accepted the final native GUI result after the Phase 7 follow-up corrections;
- professional light-theme polish, readable dark theme, appearance settings, standard file classification, About/Environment/Help surfaces, notebook dark-mode coverage, MDI titlebar controls, and resize cursor affordance are accepted as OK for this stabilization backlog;
- no remaining Phase 7 acceptance item is open.

Skipped or deferred items:

- no screenshot/manual native UX pass was performed by the agent; final visual acceptance was provided by the user through native manual validation;
- no syntax-highlighter contrast issue remains recorded in this backlog after manual acceptance; future contrast tuning should be tracked as new work only if a concrete defect is reported;
- no additional scientific/runtime tests were run because Phase 7 is GUI/style/tooling only.

Preserved contracts:

- no `.modelspec` or `.experimentspec` semantics changed;
- parser, validator, lowering, execution, simulation, datasets, metrics, summaries, Modelica/FMU, R/PKNCA, LLM, notebook execution, and generated artifact semantics remain untouched;
- theme/menu/style actions do not execute workflows, import arbitrary project Python, generate artifacts, or call external runtimes.

Recommended next action: none for this stabilization backlog. Keep this document as the completion record; future Workbench UX defects or enhancements should be opened as new work rather than extending this closed stabilization backlog.

Manual validation follow-up on 2026-07-03:

- Trigger:
  - user manual validation reported missing font-size configuration UI;
  - dark mode had poor enabled/disabled menu contrast;
  - several GUI surfaces remained light in dark mode;
  - top-right panel visibility symbols were hard to read;
  - standard files such as `.xlsx` and `.R` were shown as unknown in the Tree;
  - About, Environment Info, and a minimal Help surface were requested.
- Implemented theme/style corrections:
  - dark status bar now uses the dark panel palette instead of the previous blue fill;
  - menu disabled items, combo-box popups, generic item views, list widgets, scroll areas, MDI areas/subwindows, dock widgets, dialogs, message boxes, notebook cell containers, notebook index/list surfaces, lower-left selection info panel, tab-bar background, and top-right visibility controls are covered by the light/dark QSS;
  - `STANDARD`/`ADVANCED` mode banner no longer carries a hard-coded light stylesheet and is styled by the active theme;
  - top-right Project Tree / lower panel / Monitor visibility buttons get explicit background, border, text color, and weight in both themes.
- Implemented configuration UI:
  - added `Tools > Appearance Settings...`;
  - the dialog configures theme, accent color, global UI font size, menu font size, Project Tree font size, editor font size, notebook font size, Tree row height, panel border radius, panel spacing, and editor line height;
  - settings persist through `.pyxcybsim/config.json` using the existing backward-compatible Workbench config service;
  - applying appearance updates only the Workbench UI stylesheet/properties and does not trigger execution or generation.
- Implemented About / Environment / Help:
  - `Help > About PyxCybSim Workbench` is enabled and shows a branded dialog with the Workbench icon, software name, `pyproject.toml` description/version/date, author `Manuel Prado-Velasco`, contact `mpradov@us.es`, and professional free-software release-preparation wording;
  - `Help > Environment Info` is enabled and reports project root, Python executable/version, platform, Conda/virtual-env hints, PyxCybSim version, Workbench config paths, and PySide6 version;
  - `Help > Workbench Help` is enabled and shows a professional initial skeleton derived from `book/main.tex` and chapter/section headings under `book/chapters`.
- Implemented standard file classification:
  - added `r_source`, `spreadsheet`, `data_file`, `document`, `image`, and `text_file` artifact kinds;
  - `.R` / `.Rmd` are classified as editable standard source files;
  - `.xlsx` / `.xls` / `.ods` are classified as spreadsheets;
  - common data, document, image, and text formats no longer fall through to `unknown` when the file format is known;
  - Project Tree display styles now include labels/icons/colors for these standard non-PyxCybSim-specific file types.
- Files inspected for this follow-up:
  - `AGENTS.md`;
  - `.github/copilot-instructions.md`;
  - `doc/guia_operativa_agentes_pyxcybsim.md`;
  - `.github/prompts/action-execute-roadmap-phases.prompt.md`;
  - this backlog;
  - `pyproject.toml`;
  - `book/main.tex`;
  - `book/chapters/12_pyxcybsim_workbench.tex`;
  - `gui/pyxcybsim_workbench/resources/styles/light.qss`;
  - `gui/pyxcybsim_workbench/resources/styles/dark.qss`;
  - `gui/pyxcybsim_workbench/services/workbench_config_service.py`;
  - `gui/pyxcybsim_workbench/services/theme_service.py`;
  - `gui/pyxcybsim_workbench/services/artifact_registry.py`;
  - `gui/pyxcybsim_workbench/services/source_status.py`;
  - `gui/pyxcybsim_workbench/services/project_tree_cache_service.py`;
  - `gui/pyxcybsim_workbench/services/workbench_ui_config_service.py`;
  - `gui/pyxcybsim_workbench/actions.py`;
  - `gui/pyxcybsim_workbench/main_window.py`;
  - `gui/pyxcybsim_workbench/widgets/mode_banner.py`;
  - `gui/pyxcybsim_workbench/widgets/info_panel.py`;
  - focused GUI tests under `tests/gui/`.
- Files changed by this follow-up:
  - `gui/pyxcybsim_workbench/resources/styles/light.qss`;
  - `gui/pyxcybsim_workbench/resources/styles/dark.qss`;
  - `gui/pyxcybsim_workbench/services/workbench_config_service.py`;
  - `gui/pyxcybsim_workbench/services/theme_service.py`;
  - `gui/pyxcybsim_workbench/services/workbench_info_service.py`;
  - `gui/pyxcybsim_workbench/services/artifact_registry.py`;
  - `gui/pyxcybsim_workbench/services/source_status.py`;
  - `gui/pyxcybsim_workbench/services/project_tree_cache_service.py`;
  - `gui/pyxcybsim_workbench/services/workbench_ui_config_service.py`;
  - `gui/pyxcybsim_workbench/actions.py`;
  - `gui/pyxcybsim_workbench/main_window.py`;
  - `gui/pyxcybsim_workbench/widgets/mode_banner.py`;
  - `tests/gui/test_workbench_theme_service.py`;
  - `tests/gui/test_workbench_info_service.py`;
  - `tests/gui/test_workbench_project_service.py`;
  - `tests/gui/test_workbench_import_smoke.py`;
  - this backlog.
- Automated validation:
  - Ruff hygiene: `conda run --no-capture-output -n om_env ruff check gui/pyxcybsim_workbench/services/workbench_config_service.py gui/pyxcybsim_workbench/services/theme_service.py gui/pyxcybsim_workbench/services/workbench_info_service.py gui/pyxcybsim_workbench/services/artifact_registry.py gui/pyxcybsim_workbench/services/source_status.py gui/pyxcybsim_workbench/services/project_tree_cache_service.py gui/pyxcybsim_workbench/services/workbench_ui_config_service.py gui/pyxcybsim_workbench/actions.py gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/widgets/source_editor.py gui/pyxcybsim_workbench/widgets/mode_banner.py tests/gui/test_workbench_theme_service.py tests/gui/test_workbench_info_service.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_import_smoke.py`; initial sandbox attempt hit the known Windows `conda.exe` access-denied issue, rerun with managed escalation; exit code `0`.
  - Focused GUI tests: `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_theme_service.py tests/gui/test_workbench_info_service.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_import_smoke.py`; exit code `0`; log `notes/agent-runs/2026-07-03/pytest_sandbox_tests_gui_test_workbench_theme_service.py_tests_gui_test_workbench_info_service.py_tests_gui_te_091228.log`.
  - CLI smoke: `conda run --no-capture-output -n om_env pyxcybsim-workbench --help`; exit code `0`.
  - Static hygiene after backlog update: `git diff --check -- doc/pyxcybsim_workbench_ux_stabilization_backlog.md gui/pyxcybsim_workbench/resources/styles gui/pyxcybsim_workbench/services/workbench_config_service.py gui/pyxcybsim_workbench/services/theme_service.py gui/pyxcybsim_workbench/services/workbench_info_service.py gui/pyxcybsim_workbench/services/artifact_registry.py gui/pyxcybsim_workbench/services/source_status.py gui/pyxcybsim_workbench/services/project_tree_cache_service.py gui/pyxcybsim_workbench/services/workbench_ui_config_service.py gui/pyxcybsim_workbench/actions.py gui/pyxcybsim_workbench/main_window.py gui/pyxcybsim_workbench/widgets/mode_banner.py tests/gui/test_workbench_theme_service.py tests/gui/test_workbench_info_service.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_import_smoke.py`; exit code `0`.
- Manual UX acceptance completed on 2026-07-03:
  - dark-mode coverage on native Windows for menus, status bar, combo popup, notebook index/cells, tab mode, MDI mode, top controls, and lower-left selection info panel is accepted;
  - `Tools > Appearance Settings...` is accepted as understandable and persistent for font/layout changes;
  - About, Environment Info, and Help skeleton are accepted as visually acceptable;
  - `.xlsx`, `.R`, and other common file types no longer appearing as unknown in the Project Tree is accepted;
  - the native Windows title bar limitation is accepted in context after the later Workbench-owned MDI titlebar follow-ups.

Final dark-mode notebook/MDI follow-up on 2026-07-03:

- Trigger:
  - user manual validation reported that the notebook cell index column still appeared light in dark mode;
  - notebook cell frames/containers still appeared light in both tab and MDI presentation;
  - notebook MDI subwindow title styling still looked light.
- Implemented minimal corrections:
  - removed hard-coded light foreground/background item colors from the notebook cell index list so active theme QSS controls the surface;
  - removed hard-coded light `setStyleSheet` calls from notebook cell blocks and resize handles;
  - removed the remaining hard-coded light read-only source-editor stylesheet so the active theme owns that surface too;
  - added explicit dark QSS selectors for `notebook_cell_list`, selected notebook cell blocks, notebook output containers, notebook scroll-area children, and `QMdiSubWindow::titlebar`;
  - added matching light-theme selected-cell/output-container selectors so moving style ownership from inline code to QSS preserves light-mode behavior;
  - forced Qt style repolish when `selected_cell` changes so the dynamic QSS selector updates reliably.
- Files changed by this final follow-up:
  - `gui/pyxcybsim_workbench/widgets/source_editor.py`;
  - `gui/pyxcybsim_workbench/resources/styles/dark.qss`;
  - `gui/pyxcybsim_workbench/resources/styles/light.qss`;
  - `tests/gui/test_workbench_theme_service.py`;
  - this backlog.
- Added automated coverage:
  - dark theme plan contains notebook index, selected notebook-cell, notebook output-container, and MDI titlebar selectors.
- Automated validation:
  - Ruff hygiene: `conda run --no-capture-output -n om_env ruff check gui/pyxcybsim_workbench/widgets/source_editor.py tests/gui/test_workbench_theme_service.py`; initial sandbox attempt hit the known Windows `conda.exe` access-denied issue, rerun with managed escalation; exit code `0`;
  - focused theme tests: `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_theme_service.py`; initial sandbox attempt hit the known Windows `conda.exe` access-denied issue, rerun with managed escalation; exit code `0`; log `notes/agent-runs/2026-07-03/pytest_sandbox_tests_gui_test_workbench_theme_service.py_092641.log`;
  - Workbench import smoke: `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py`; exit code `0`; log `notes/agent-runs/2026-07-03/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_092713.log`;
  - static hygiene: `git diff --check -- doc/pyxcybsim_workbench_ux_stabilization_backlog.md gui/pyxcybsim_workbench/widgets/source_editor.py gui/pyxcybsim_workbench/resources/styles/dark.qss gui/pyxcybsim_workbench/resources/styles/light.qss tests/gui/test_workbench_theme_service.py`; exit code `0`.
- Preserved contracts:
  - no `.modelspec`, `.experimentspec`, parser, validator, lowering, execution, simulation, datasets, metrics, summaries, Modelica/FMU, R/PKNCA, LLM, notebook execution, generated artifact, or external-runtime semantics changed;
  - notebook cell selection/editing behavior remains unchanged except for theme-owned styling.

Final MDI chrome/usability follow-up on 2026-07-03:

- Trigger:
  - user manual validation reported that MDI window titles still looked light in dark mode;
  - minimize, maximize, restore, and close controls were not visible in MDI windows in either theme;
  - MDI window resize hit targets were too narrow and not usable.
- Implemented minimal corrections:
  - replaced reliance on platform/stylesheet-dependent `QMdiSubWindow` title chrome with a Workbench-owned MDI frame and title bar inside each document subwindow;
  - added visible title text plus minimize, maximize, restore, and close `QToolButton` controls using Qt standard title-bar icons;
  - kept document widget ownership stable by moving the existing document widget into/out of the MDI frame instead of recreating it;
  - kept `DocumentHost.active_document()` and active-subwindow routing pointed at the real document widget, not the visual frame wrapper;
  - enabled `RubberBandMove` and `RubberBandResize`;
  - added an 8 px custom resize hit margin and manual edge/corner resize handling so the cursor can stay in resize mode long enough to resize reliably;
  - increased MDI subwindow theme border to 4 px and styled the custom title bar/buttons in both light and dark themes.
- Files changed by this final follow-up:
  - `gui/pyxcybsim_workbench/widgets/workspace_documents.py`;
  - `gui/pyxcybsim_workbench/resources/styles/dark.qss`;
  - `gui/pyxcybsim_workbench/resources/styles/light.qss`;
  - `tests/gui/test_workbench_import_smoke.py`;
  - `tests/gui/test_workbench_theme_service.py`;
  - this backlog.
- Added automated coverage:
  - MDI subwindows keep the same document widget when switching between tabs and subwindows;
  - each MDI subwindow exposes the custom title bar, visible minimize/maximize/restore/close controls, resize margin metadata, and `RubberBandResize`;
  - theme plan contains custom MDI title-bar/button selectors.
- Automated validation:
  - Ruff hygiene: `conda run --no-capture-output -n om_env ruff check gui/pyxcybsim_workbench/widgets/workspace_documents.py tests/gui/test_workbench_import_smoke.py`; initial sandbox attempt hit the known Windows `conda.exe` access-denied issue, rerun with managed escalation; exit code `0`;
  - Workbench import smoke: `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py`; exit code `0`; log `notes/agent-runs/2026-07-03/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_094527.log`;
  - focused theme/Monitor tests: `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_theme_service.py tests/gui/test_workbench_monitor_workspace.py`; exit code `0`; log `notes/agent-runs/2026-07-03/pytest_sandbox_tests_gui_test_workbench_theme_service.py_tests_gui_test_workbench_monitor_workspace.py_094623.log`;
  - static hygiene: `git diff --check -- gui/pyxcybsim_workbench/widgets/workspace_documents.py gui/pyxcybsim_workbench/resources/styles/dark.qss gui/pyxcybsim_workbench/resources/styles/light.qss tests/gui/test_workbench_import_smoke.py`; exit code `0`.
- Preserved contracts:
  - no `.modelspec`, `.experimentspec`, parser, validator, lowering, execution, simulation, datasets, metrics, summaries, Modelica/FMU, R/PKNCA, LLM, notebook execution, generated artifact, or external-runtime semantics changed;
  - MDI mode switching still moves existing document widgets and must not reload, execute, save, or recreate notebook/session state.

Final MDI dark-control/cursor follow-up on 2026-07-03:

- Trigger:
  - user manual validation reported that the custom MDI minimize, maximize, and restore controls still appeared black and were not readable in dark mode;
  - MDI resize worked, but the resize cursor did not change visibly, making the affordance unintuitive.
- Implemented minimal corrections:
  - replaced Qt standard titlebar pixmap icons with text symbols on the custom MDI titlebar buttons so QSS `color` controls their appearance in light and dark modes;
  - strengthened titlebar button QSS with explicit font size and weight;
  - kept the button meanings and tooltips unchanged;
  - reserved a real 8 px resize margin inside the custom MDI frame;
  - applied the same edge/corner resize cursor from both the subwindow and its custom frame so the cursor changes while the pointer is over the usable resize margin;
  - kept manual resize handling scoped to presentation chrome only.
- Files changed by this final follow-up:
  - `gui/pyxcybsim_workbench/widgets/workspace_documents.py`;
  - `gui/pyxcybsim_workbench/resources/styles/dark.qss`;
  - `gui/pyxcybsim_workbench/resources/styles/light.qss`;
  - `tests/gui/test_workbench_import_smoke.py`;
  - this backlog.
- Added automated coverage:
  - MDI titlebar buttons expose visible theme-owned text for minimize, maximize, restore, and close;
  - MDI subwindows advertise managed resize-cursor behavior.
- Automated validation:
  - Ruff hygiene: `conda run --no-capture-output -n om_env ruff check gui/pyxcybsim_workbench/widgets/workspace_documents.py tests/gui/test_workbench_import_smoke.py`; exit code `0`;
  - Workbench import smoke: `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py`; exit code `0`; log `notes/agent-runs/2026-07-03/pytest_sandbox_tests_gui_test_workbench_import_smoke.py_095805.log`;
  - focused theme test: `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_theme_service.py`; exit code `0`; log `notes/agent-runs/2026-07-03/pytest_sandbox_tests_gui_test_workbench_theme_service.py_095803.log`;
  - static hygiene: `git diff --check -- gui/pyxcybsim_workbench/widgets/workspace_documents.py gui/pyxcybsim_workbench/resources/styles/dark.qss gui/pyxcybsim_workbench/resources/styles/light.qss tests/gui/test_workbench_import_smoke.py`; exit code `0`.
- Preserved contracts:
  - no `.modelspec`, `.experimentspec`, parser, validator, lowering, execution, simulation, datasets, metrics, summaries, Modelica/FMU, R/PKNCA, LLM, notebook execution, generated artifact, or external-runtime semantics changed;
  - MDI changes remain limited to titlebar controls, cursor affordance, and resize presentation behavior.

Historical Phase 7 prompt:

This prompt is retained only as execution history. It is not an active next step after the 2026-07-03 manual acceptance and backlog closure.

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase

Read and follow:
- .github/prompts/action-execute-roadmap-phases.prompt.md
- AGENTS.md
- .github/copilot-instructions.md
- doc/guia_operativa_agentes_pyxcybsim.md
- doc/guia_prompt_files_copilot_codex.md
- doc/pyxcybsim_gui_workbench_meta_roadmap.md
- doc/pyxcybsim_workbench_ux_stabilization_backlog.md

Task:
Implement Phase 7 - Final GUI Styling, Theme System, and Feedback Panel Polish from `doc/pyxcybsim_workbench_ux_stabilization_backlog.md`.

Task classification:
Workbench GUI/style/tooling refinement only. Do not add or change scientific/runtime semantics.

Entry gate:
Start only after Phase 6B - Low-CPU Incremental Project Artifact Cache and Refresh is implemented and manually accepted. If Phase 6B is not accepted, stop and record Phase 7 as blocked.

Scope:
Implement a professional light-theme refinement, a light/dark theme system, a Tools > Theme menu to the left of Help, backward-compatible `.pyxcybsim/config.json` theme/font/layout/feedback settings, QSS/theme-service plumbing, and lower feedback panel auto-open behavior for relevant hidden Messages/Diagnostics/Execution/Logs entries.

Constraints:
- Do not change `.modelspec`, `.experimentspec`, parser, validator, lowering, execution, simulation, datasets, metrics, summaries, Modelica/FMU, R/PKNCA, LLM, notebook execution, or generated artifact semantics.
- Do not execute simulations, notebooks, generation, external runtimes, or LLM calls from theme/menu/style actions.
- Do not move project-tree model/cache/refresh architecture work into Phase 7.
- Do not edit generated artifacts directly.

Validation:
Run focused GUI tests through `tools/agent/run_tests.py`, installed `pyxcybsim-workbench --help`, and static hygiene for edited files. Manual UX acceptance must confirm professional light theme polish, readable VS Code-like dark theme, Tools > Theme behavior, config persistence, and lower feedback panel auto-open behavior without scientific/runtime side effects.
```

---

## 8. Stabilization Backlog Completion

Phase 5E.1 is complete as a documentation/audit phase. Phase 5E.1b is implemented and manually accepted. Phase 5E.2 is implemented and manually accepted by the user. Phase 6 is implemented programmatically with focused Project Tree validation passing. Phase 6B is implemented and manually accepted by the user. Phase 7 is implemented programmatically with focused GUI/theme validation passing and was manually accepted by the user on 2026-07-03 after follow-up fixes.

Completion result: the stabilization backlog is terminated. There is no remaining planned stabilization phase, acceptance gate, or required next implementation sprint in this document.

Future Workbench UX defects or enhancements should be tracked as new work with a fresh scope. Do not reopen this stabilization backlog unless the user explicitly asks to revise its historical record.

```text
.github/prompts/action-execute-roadmap-phases.prompt.md
ROADMAP_EXECUTION_MODE = stop_after_each_phase
```

Phase 5D.1 is complete as a documentation/audit phase. Phase 5D.2 is partially accepted for persistent kernel/basic execution. Phase 5D.2b has been implemented with automated validation passing and is partially accepted as the baseline for scrollable notebook editing, inline outputs/plots, Markdown preview, and Monitor capture/export, but manual validation found remaining issues.

Phase 5D.3 is manually accepted. Phase 5D.4 remains the accepted notebook ergonomics/capture UX baseline feeding the later GUI phases unless the user reopens it. Phase 5E.1 has reformulated the MDI direction toward real per-workspace presentation modes. Phase 5E.1b has introduced stable notebook document/session ownership and is manually accepted. Phase 5E.2 has implemented real per-workspace tabs/subwindows and is manually accepted. Phase 6B has been manually accepted. Phase 7 has been manually accepted. No later stabilization polish phase remains open in this backlog.

---

## UX global de Workbench para 1.3.0

**PASS de diseño · AUTHOR APPROVED · 30-11-2026 · cierre `1c91197`.**
La [auditoría UX y los lotes](design/workbench_global_ux_1_3.md) recogen la base
nativa, las comparativas y los oráculos. La auditoría parte de la implementación
actual, del [roadmap general de Workbench](pyxcybsim_gui_workbench_meta_roadmap.md)
y de [UX-A](design/codex_authenticated_product_integration_roadmap.md#ux-a--workspace-agent-en-workbench).
La [secuencia de entrega de 1.3.0](design/assistant_agentic_roadmap_p0.md#cierre-de-pyxcybsim-130)
incorpora esta fase. Cada puerta exige su propia autorización. La lista siguiente
es un inventario inicial de revisión. Los problemas visuales deben confirmarse en Qt
nativa con datos sintéticos y capturas reproducibles.

| Superficie y puntos de entrada | Tareas a observar | Prioridad inicial, frecuencia, esfuerzo y riesgo |
| --- | --- | --- |
| Ventana principal, menús, acciones, docks y navegación en `main_window.py`, `actions.py` y preferencias | Abrir proyecto, alternar vistas, restaurar layout y recuperar foco | Alta, diaria, media, riesgo de foco o sesión al reubicar vistas |
| Árbol de proyecto e inspector | Buscar, seleccionar, abrir y distinguir archivo fuente de artefacto generado | Alta, diaria, baja a media, riesgo de ambigüedad de destino |
| Model, Experiment, Source y diálogos declarativos | Crear, editar, validar, expresar errores y pasar al siguiente paso | Alta, diaria, media, riesgo de mezclar edición con validación o ejecución |
| Editor de notebooks en `widgets/source_editor.py` y menús en `actions.py` | Editar, ajustar altura, ejecutar una celda, detener y consultar salida | Alta, diaria, media a alta, riesgo de scroll, foco, trust y persistencia |
| Monitor, datasets, resultados, métricas y exportación | Examinar resultados, seleccionar artefactos y exportar con procedencia | Alta, diaria, media, riesgo de atribución o destino de exportación |
| Assistant y Codex Agent en `widgets/llm_assist.py` y `widgets/assistant_workspace_agent.py` | Preparar turno, aprobar, interrumpir, comprobar terminal, revisar cambios | Alta, diaria, media, riesgo de despacho involuntario o estado equívoco |
| Uso y cuenta en `widgets/codex_usage.py`, conexión y diálogos de cuenta | Consultar límites, plan y restablecimientos, conectar y desconectar | Alta, frecuente, media, riesgo de privacidad o consumo |
| Herramientas, configuración, ayuda, advertencias y confirmaciones | Buscar opciones, recuperar de errores y comprender efectos antes de confirmar | Media, frecuente, baja a media, riesgo de accesibilidad o pérdida de contexto |

Aplicar la misma ficha a cada ventana, menú, diálogo, barra, dock y panel.
Registrar función principal, pasos y tiempo de tareas frecuentes, uso del ancho
y la altura, redundancia, visibilidad de acciones, iconos, textos, tooltips,
atajos, jerarquía, foco, estado deshabilitado, errores, coherencia entre flujos,
contraste y reflujo a distintos anchos, escalas DPI y temas. Priorizar cada hallazgo
por impacto, frecuencia, complejidad y riesgo. Separar cambios de presentación
pequeños de cambios estructurales y conservar símbolos con etiquetas allí donde
el significado sea ambiguo. Mantener los patrones propios de los flujos científicos.

La base de estilo será una barra compacta de acciones primarias por superficie,
con las secundarias agrupadas en menús accesibles. Unificar tamaño y alineación
de iconos, texto de acciones, espaciado y papel de los colores del tema. Dar a
cada error un mensaje de estado y un detalle bajo demanda. El color refuerza
el significado junto a un símbolo o texto accesible.

### Codex Agent, actividad y cuenta

Diseñar un indicador persistente con símbolo, tooltip y nombre accesible para
preparado, desconectado, ejecutando, esperando aprobación, interrupción solicitada,
completado, fallido e interrumpido. Derivar la actividad y el terminal de estados
y eventos correlacionados del turno. El texto parcial no determina finalización.
Dejar la animación solo en ejecución, con representación estática equivalente
en movimiento reducido. Verificar navegación por teclado, foco de aprobaciones y
anuncio accesible de transiciones, sin anunciar cada frame.

Comparar el botón compacto actual con un anillo acompañado de texto que identifique
la ventana y el porcentaje restante. El detalle debe mostrar alias o cuenta
enmascarada, plan si se conoce, ventana primaria y semanal si los datos acreditan
esa duración, reinicio previsto, créditos, resets disponibles, última lectura
correcta y frescura. Usar `account/rateLimits/read`, `account/rateLimits/updated`
y la lectura actual de cuenta de Codex 0.167.1. Etiquetar disponibilidad parcial,
conservar ventanas independientes y mantener el sondeo y las notificaciones
existentes. Validar con snapshots sintéticos, incluidos datos previos y ausentes.

El esquema estándar y experimental del app-server fijado incluye
`account/rateLimitResetCredit/consume`. Tratar la mutación como decisión de
producto separada de mostrar disponibilidad. Requiere capacidad acreditada,
crédito concreto, consecuencias conocidas, confirmación expresa inmediatamente
antes y un solo intento con la clave de idempotencia requerida. Ante resultado incierto, refrescar y reconciliar el
estado sin reintentar automáticamente. Probar confirmación, rechazo, cancelación,
fallo y resultado incierto con fixtures. El diseño y sus pruebas no consumen
créditos reales.

### Notebook editable y generado

La vista actual ya tiene un área con scroll, límite configurable
`cell_width_chars`, y tiradores de fuente, salida y celda completa. Los dos
tiradores internos se muestran en código. El diseño debe evaluar solapamientos,
anchos máximos del contenedor y sus hijos, altura automática acotada y recuperar
ajuste automático a partir de esos controles. Registrar si los tamaños deben
persistir como preferencias de vista por documento y celda, fuera del contenido
científico. Probar celdas cortas, largas, Markdown renderizadas, código, tablas,
SVG/gráficos, streams y errores. Evaluar contraer salidas sin descartar bytes,
evitar scroll anidado innecesario y mantener visible el foco al navegar.

Inventariar menús y botones reales de ejecución por celda, seleccionadas, por
encima/debajo y Run All, detener, insertar, eliminar, mover, cambiar tipo, limpiar
y capturar. Proponer iconos solo para acciones ya implementadas verificando su
cableado, atajos y feedback; registrar ausencias como decisiones, no affordances.
Mostrar celda activa, tipo, edición/comando, cola, ejecución y resultado de forma
consistente. Redimensionar, enfocar, navegar o renderizar jamás ejecuta código.
Preservar IDs, metadatos, orden, outputs, trust, guardado, propiedad y separación
editable/generado, y los servicios de documento, sesión y kernel.

### Puertas de diseño, implementación y aceptación visual

1. **Diseño UX global.** Con la recuperación offline registrada, inventariar
   superficies, medir flujos sintéticos y entregar problemas priorizados,
   estilo compartido, capturas base y prototipos comparativos, especificaciones
   de interacción y matriz de pruebas. Editables este backlog y sus evidencias
   locales. PASS con cobertura del inventario y decisiones trazables, PARTIAL
   con cobertura incompleta documentada, BLOCKED ante baseline no reproducible
   o límites de contratos sin resolver. Autorizar el diseño por separado.
2. **Implementación UX por lotes aprobados.** Depende del diseño aprobado.
   Editar solo vistas, acciones, recursos, preferencias de presentación y
   pruebas que el diseño delimite. Un cambio de cuenta, transporte, ejecución
   científica o semántica notebook exige decisión expresa. Validar Qt nativa,
   anchos reducido y normal, escalado 100/125/150 %, temas claro y oscuro,
   docks/tabs/MDI, teclado, lector de pantalla y movimiento reducido. Usar
   `run_tests.py --scope sandbox --paths` con `test_source_editor_lifecycle.py`,
   las pruebas de documento, sesión y kernel de notebook, vistas Monitor/Source
   y las suites de Codex y uso. PASS con lote y regresiones aprobados,
   PARTIAL con cobertura o ajustes acotados pendientes, BLOCKED ante regresión
   de seguridad, ejecución, ciencia o persistencia. Autorizar cada lote.
3. **Aceptación visual y de interacción.** Depende de los lotes aprobados y sus
   candidatos. Edición documental y de recibos. Comparar capturas y recorridos
   de teclado/lector, validar mensajes, estados, anchos, DPI y temas sin red
   real. PASS con revisión independiente y aceptación expresa del autor,
   PARTIAL con reparos no bloqueantes clasificados, BLOCKED ante contrato roto
   o bloqueo funcional. La aprobación visual es independiente de implementar.

### Prompt histórico de Diseño UX global

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Ejecuta solo Diseño UX global de Workbench para 1.3.0, sección UX global
de doc/pyxcybsim_workbench_ux_stabilization_backlog.md. Lee AGENTS.md,
.github/copilot-instructions.md, doc/guia_operativa_agentes_pyxcybsim.md,
.github/prompts/action-execute-roadmap-phases.prompt.md, el roadmap GUI,
UX-A, doc/design/assistant_agentic_roadmap_p0.md y la adenda de p1_d2l_live.md.
Verifica rama, HEAD limpio, om_env y origen de imports. Inspecciona superficies
Qt, Source y notebook antes de medir. Genera inventario, recorrido base,
prioridad, capturas Qt sintéticas antes y prototipos después, accesibilidad,
estados Codex, detalle de uso y controles de resize existentes. Especifica
los lotes editables y oráculos del siguiente incremento. Editables: backlog
UX, evidencia sintética local y enlace/estado del mapa de cierre A-P0.
Valida con env_check.py, check_notes_lifecycle.py y git diff --check. Registra
resolución, DPI, tema y flujos de la evidencia, y pide revisión independiente.
El diseño requiere aceptación expresa. Cero OAuth, inferencia o resets
reales. Quedan fuera implementación, cambio de versión, candidatos,
promoción, publicación y cualquier otra fase. Detente con el dictamen.
```

### Prompt ejecutado — Lote 1 Estado visual de Codex Agent

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Ejecuta solo Lote 1, estado visual de Codex Agent, después de que el autor
acepte el diseño UX global y autorice expresamente este lote. Usa como
roadmap doc/pyxcybsim_workbench_ux_stabilization_backlog.md. Lee AGENTS.md,
.github/copilot-instructions.md, doc/guia_operativa_agentes_pyxcybsim.md,
.github/prompts/action-execute-roadmap-phases.prompt.md,
doc/design/workbench_global_ux_1_3.md, UX-A del roadmap Codex y el estado
1.3.0 de doc/design/assistant_agentic_roadmap_p0.md. Verifica rama,
HEAD, trabajo limpio, om_env y orígenes. Conserva 1.2.0 como versión efectiva.

Editables: gui/pyxcybsim_workbench/widgets/assistant_workspace_agent.py,
un recurso Qt local si es imprescindible, una prueba nueva focal en
tests/gui/test_workbench_codex_turn_status.py, backlog e informe de validación.
Reusar estados y propiedad del controlador actual. Introducir un indicador
estable con icono y texto accesibles, tooltip, foco conservado y señal
estática si se solicita movimiento reducido. Cubrir preparado, desconectado,
preparación, ejecución, aprobación, interrupción solicitada y terminales
completado/fallido/interrumpido. El texto parcial no finaliza un turno.
Conservar separación del ciclo de cuenta, fallo local explícito,
propiedad de hilo/conversación, controles nativos de aprobación y cancelación,
salida parcial y bloqueo de reenvío mientras el estado de revisión lo exija.
Probar el indicador mientras Activity está contraído y el dock flotante o
acoplado, sin añadir una indicación global si su propiedad es ambigua.

Validar con tools/agent/env_check.py, tools/agent/check_notes_lifecycle.py,
git diff --check y tools/agent/run_tests.py --scope sandbox --paths con la
nueva prueba y tests/test_codex_agent.py, tests/gui/test_workbench_codex_connection.py
y tests/gui/test_workbench_codex_native.py con el runtime fijado y solo fixtures.
Registrar Qt Windows, tema, tamaño, DPR y antes/después. Incluir eventos tardíos,
cambio de conversación, revisión pendiente, teclado, contraste y movimiento
reducido. PASS con estados y regresiones verificadas; PARTIAL con evidencia
acotada; BLOCKED ante falsa finalización, cruce de sesión o regresión de
aprobación/interrupción. Solicitar revisión independiente y aceptación visual.

Cero OAuth, inferencia y resets reales. Quedan fuera cambios de
cuenta/uso, transporte, contratos científicos, notebook y demás lotes,
versionado, candidatos, D2-L Live, promoción y publicación. Commit local
y parada después de este lote.
```

### Lote 1 — Estado visual de Codex Agent

**AUTHOR APPROVED · 30-11-2026.** El autor aceptó definitivamente la
implementación `75f4984` con la validación de accesibilidad documentada en
`56c0679`. La aceptación comprende el resultado visual, los nueve estados,
su integración con el ciclo del turno, las regresiones y las comprobaciones
con Narrator. La posible repetición audible de «Running» queda como
limitación de observación no bloqueante y sin confirmación. Si se acredita
un problema de anuncios redundantes, se registrará como incidencia UX
independiente. El lote queda cerrado con la evidencia existente. El lote 2
requiere autorización expresa. El
[informe del lote](validation/workbench_ux_1_3_lot1_codex_turn_status.md)
conserva los recibos, la comparación y las limitaciones.

**Observación UX no bloqueante.** Cuando el terminal carece de causa
explícita, conviene sustituir el texto `Codex turn failed (none)` por un
diagnóstico comprensible que refleje la información disponible.

#### Prompt histórico — Cierre visual y accesible del lote 1

Se conserva como antecedente del cierre aceptado por el autor.

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Con autorización expresa del autor, completa solo la validación visual y
accesible pendiente del lote 1 en este roadmap
(doc/pyxcybsim_workbench_ux_stabilization_backlog.md). Lee AGENTS.md,
.github/copilot-instructions.md, doc/guia_operativa_agentes_pyxcybsim.md,
.github/prompts/action-execute-roadmap-phases.prompt.md,
doc/design/workbench_global_ux_1_3.md y
doc/validation/workbench_ux_1_3_lot1_codex_turn_status.md.
El producto, las pruebas y la evidencia anterior son de solo lectura.
Editables: esta sección del backlog y el informe de validación del lote.

Verifica rama, HEAD, worktree limpio y om_env con tools/agent/env_check.py.
Repite el recorrido sintético de estado con Qt Windows mediante
tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_codex_turn_status.py
y la configuración descrita en el informe. Comprueba con Narrator o NVDA
el anuncio de cambios de estado, la ausencia de repetición al animar,
el foco y el movimiento reducido. Conserva el cliente UIA como control
complementario. Para la repetición pendiente, observa una ventana estable
de ejecución. Si está disponible, consulta el historial de voz de Narrator
para aislar las frases «Codex turn» de las locuciones de foco y controles.
Compara las capturas claro/oscuro y los DPR 1,0, 1,25 y 1,5
con el diseño aprobado. Registra tecnología, recorrido, resultados
observados y limitaciones. Presenta al autor la comparación para su
aceptación visual explícita.

PASS al completar la comprobación y con aceptación visual explícita.
PARTIAL mientras falte cobertura. BLOCKED si se detecta un defecto
material en estado, foco, lectura o presentación. Ejecuta
tools/agent/check_notes_lifecycle.py y git diff --check. Conserva los
recibos, realiza solo commits documentales locales y detente.
Cero OAuth, inferencia, resets, lotes 2–5, candidatos, cambios de versión,
promoción o publicación. Cualquier corrección de producto se decide en
su propio alcance autorizado.
```

### Lote 2 — Uso, conexión y revisión

**AUTHOR APPROVED · 30-11-2026 · `18aa402`.** El indicador de uso
distingue ventana, porcentaje restante y
frescura. La cuenta aparece enmascarada con plan acreditado. Los resets
se consultan en el producto y la cancelación se calificó con un fixture
sintético. La revisión conserva su alcance y sus condiciones de Undo.
El [informe del lote](validation/workbench_ux_1_3_lot2_codex_usage.md)
registra la validación, la revisión independiente y las capturas.
La distancia entre observación y restablecimiento del fixture semanal
queda documentada como observación no bloqueante. El consumo real de
resets requiere autorización independiente.
Cualquier lote posterior requiere autorización expresa.

### Lote 3 — Editor de notebooks

**AUTHOR APPROVED · 30-11-2026.** Aceptación definitiva del lote y de su
corrección en `2e666d3`. El editor aprovecha el ancho del viewport, conserva el tope
configurable y mejora la altura y la navegación para celdas y salidas.
Se verificaron foco, tabs y MDI, dos documentos, guardado explícito y
bytes intactos durante los gestos visuales. El
[informe del lote](validation/workbench_ux_1_3_lot3_notebook_editor.md)
recoge la comparación, los recibos y las limitaciones de MDI estrecho
y SVG.

#### Corrección focal del lote 3 — Índice plegable y scroll por activación

**AUTHOR APPROVED · 30-11-2026.** Aceptación de la corrección de
`2e666d3` sobre el PASS histórico de `fa75ba8`. El índice se pliega por
completo y recuerda su anchura en la
vista. La rueda mueve el notebook hasta que se activa un área interior
desplazable. Se verificaron selección, navegación, foco, bytes y sesión.
El [informe del lote](validation/workbench_ux_1_3_lot3_notebook_editor.md#corrección-focal-del-índice-y-el-scroll)
enlaza la evidencia Qt Windows. El touchpad físico con eventos de solo
píxel conserva su condición de limitación no bloqueante.

### Lote 4 — Layout y flujos frecuentes

**AUTHOR APPROVED · 30-11-2026.** El autor acepta el PASS técnico de
`4aee406` y sus evidencias. Se compactaron las barras, los detalles de
Proyecto e Inspector y la cabecera de Source. Monitor mantiene Export
y ofrece navegación a sus vistas desde More. La presentación guarda
el layout y los documentos por host antes del cierre. El
[informe del lote](validation/workbench_ux_1_3_lot4_layout_workflows.md)
recoge la matriz nativa, las comparativas y la revisión independiente.
La detección de cambios antes de guardar conserva su alcance optimista.
La carrera entre comprobación y escritura queda para la puerta de
defectos de 1.3.0.

### Prompt propuesto para el lote 5 — Superficies auxiliares

El autor aprobó el lote 4 y autorizó ejecutar solo el lote 5 el 30-11-2026.

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Ejecuta solo UX lote 5, Superficies auxiliares, de
doc/pyxcybsim_workbench_ux_stabilization_backlog.md. Lee AGENTS.md,
.github/copilot-instructions.md y .github/prompts/action-execute-roadmap-phases.prompt.md.
Usa doc/design/workbench_global_ux_1_3.md, fila del lote 5, y el cierre del
lote 4 como contexto. Inspecciona Tools, Settings, Help y confirmaciones
existentes antes de delimitar los cambios. Edita solo la presentación
auxiliar correspondiente de gui/pyxcybsim_workbench/main_window.py, las
vistas Qt de esas superficies, las pruebas focales y el backlog/informe.
Conserva acciones y políticas, contenidos normativos, persistencia,
motor y permisos, y la aceptación de los lotes previos. Comprueba foco,
teclado, orientación, resolución reducida, temas/DPR, cierre y retorno.
Ejecuta env_check.py, run_tests.py --scope sandbox --paths con las pruebas
focales localizadas, check_notes_lifecycle.py y git diff --check. Adjunta
capturas Qt Windows, revisión independiente y commits locales. Presupuesto
OAuth, inferencia y resets reales cero. Sin versión, candidatos, D2-L Live
ni publicación. Detente para aceptación visual y funcional del autor.
```

### Lote 5 — Tools, Settings, Help y diálogos

**AUTHOR APPROVED · 30-11-2026.** El autor aceptó visual y funcionalmente
el PASS técnico de `1cc3df0`, con 149 pruebas, seis variantes Qt Windows,
capturas y revisión independiente. La comprobación hablada con Narrator
o NVDA queda como limitación de observación no bloqueante.
Tools enlaza acciones existentes. Appearance organiza
preferencias del proyecto y conserva el borrador si falla el guardado.
Help se puede consultar junto al proyecto y About y Environment
identifican el producto. Las confirmaciones muestran el efecto y respetan
la cancelación. El [informe](validation/workbench_ux_1_3_lot5_auxiliary_dialogs.md)
registra el alcance, la comparación y la validación.

### Aceptación UX integrada 1.3.0

**AUTHOR APPROVED · 30-11-2026.** El autor aceptó el PASS técnico
de los cinco lotes y de sus recorridos integrados. Cierre técnico
documental `0df29c0`, sobre el producto `1cc3df0`. La aprobación
del lote 5 está registrada en `6415239`. El
[informe integrado](validation/workbench_ux_1_3_integrated.md)
conserva 155 pruebas GUI, 49 de servicios, 28 pruebas por variante en
las seis configuraciones Qt Windows y el dictamen independiente
favorable. Los dos cruces acreditaron preferencias, notebook,
generación, Run y exportación, y el recorrido de Codex local entre
layout, interrupción, revisión y Undo. La comprobación accesible
es programática, mediante Qt y UI Automation, e incluye teclado y
foco. La salida hablada de Narrator/NVDA quedó sin observar y se
conserva como limitación no bloqueante.

| Recorrido completo | Oráculo y regresión focal |
| --- | --- |
| Abrir proyecto, seleccionar y abrir fuente, editar y confirmar guardado, inspeccionar diagnósticos | La selección no ejecuta. Se preserva la protección de generados, el dirty state, Save/Discard/Cancel y los cambios externos detectados. `test_workbench_import_smoke.py`, `test_source_editor_lifecycle.py`. |
| Ventana y paneles, foco, Tabs/MDI, cierre y reapertura, notebook abierto | Mismos documentos por host, sesión intacta al mover widgets y bytes idénticos ante cambios visuales. `test_workbench_layout_ux.py`, `test_workbench_notebook_ux.py` y pruebas de documento, sesión y kernel. |
| Validación, generación y ejecución explícitas, selección de dataset, procedencia y exportación sintética | Comandos separados. Monitor conserva datos y formatos, la navegación no recalcula, exportar requiere destino confirmado. `test_workbench_import_smoke.py`, `test_workbench_monitor_workspace.py`, `test_workbench_result_artifacts.py`. |
| Assistant/Codex con fixtures, conexión, catálogo, turno, cancelación, uso, revisión y Undo | Cuenta/modelo diferenciados y alcance nativo preservado. Ningún reset ni operación real. `test_workbench_codex_connection.py`, `test_workbench_codex_turn_status.py`, `test_workbench_codex_usage.py`, `test_workbench_workspace_agent.py`. |
| Tools, Settings, Help, About y confirmaciones | Ayuda junto al proyecto, cancelación y foco correctos, preferencias por ámbito, versión 1.2.0. `test_workbench_auxiliary_ux.py`, `test_workbench_info_service.py`, `test_workbench_theme_service.py`, `test_workbench_third_party_notices.py`. |

Cruzar los recorridos con Qt Windows, temas claro/oscuro, tamaño
reducido/normal, DPR efectivos 1,0/1,25/1,5, teclado y, cuando sea viable,
observación real de tecnología de asistencia. Registrar aparte los
oráculos de automatización Qt. Repetir la comparación visual si se
detecta una diferencia material y solicitar revisión independiente.
PASS técnico requiere recorridos y regresiones completos sin bloqueantes.
PARTIAL registra cobertura pendiente o reparos acotados. BLOCKED ante
pérdida de datos, acción implícita o regresión de ciencia, cuenta, permisos
o sesión. La aceptación visual y funcional requiere decisión del autor.

#### Prompt utilizado para la aceptación UX integrada

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Ejecuta solo Aceptación UX integrada 1.3.0 según la sección homónima de
doc/pyxcybsim_workbench_ux_stabilization_backlog.md, después de la aceptación
del lote 5 y con autorización expresa. Lee AGENTS.md,
.github/copilot-instructions.md, doc/guia_operativa_agentes_pyxcybsim.md,
.github/prompts/action-execute-roadmap-phases.prompt.md y
doc/design/workbench_global_ux_1_3.md. Coteja
doc/design/assistant_agentic_roadmap_p0.md y los informes de lotes 1–5.
Verifica rama codex/authenticated-product-integration, HEAD limpio,
om_env y procedencia. Ejecuta la matriz de recorridos de esta sección
con datos sintéticos y pruebas existentes. Usa env_check.py,
run_tests.py --scope sandbox --paths (rutas de la matriz bajo tests/gui),
Qt Windows con DPR medido, check_notes_lifecycle.py y git diff --check.
Editables backlog, informe de validación y evidencia local. Si falla
un contrato, registra su clasificación y detente antes de corregir
código. Solicita revisión independiente y conserva recibos originales.
Cero OAuth, inferencia y resets reales. Conserva versión efectiva 1.2.0,
objetivo 1.3.0 y candidatos existentes. La puerta de defectos, el cambio
de versión, D2-L Live, la promoción y la publicación requieren autoridad
separada. Presenta el dictamen y detente para aceptación del autor.
```

#### Traspaso a la puerta de defectos y release de 1.3.0

La [secuencia mínima de puertas](design/assistant_agentic_roadmap_p0.md#secuencia-mínima-de-puertas)
recibe el siguiente registro. La cobertura UX corresponde a la
versión efectiva 1.2.0. Se mantiene 1.3.0 como objetivo.
La aprobación conserva los cinco hallazgos abiertos en sus respectivas
puertas. El triage requiere autorización expresa.

| Hallazgo | Puerta y criterio |
| --- | --- |
| Carrera Source entre comprobar y escribir | Triage de defectos. Riesgo relevante de integridad, con impacto alto si coincide una escritura externa. Reproducir con fixture temporal, clasificar para los escenarios soportados y elevar a bloqueante si se acredita pérdida de datos en ellos. |
| Help desactualizada | Edición de release. Alinear Open Project y Tools, documentar los flujos efectivos de Codex Agent, Usage Details, Interrupt, revisión y notebooks, e identificar los controles diferidos. |
| Política y coherencia de idioma | Edición de release. Decidir el idioma base y revisar la coherencia de etiquetas, ayudas y recorridos en inglés y español. |
| Fecha, identidad y licencia de About con fallbacks propios | Puerta de versión. Verificar fuente de autoridad y coherencia de About, CLI, LICENSE y avisos en paquete limpio y con un proyecto externo. La fecha y versión actuales se verificaron en el checkout. |
| Diagnóstico COM intermitente de Qt Windows | Regresión nativa de release. Conservar la traza y priorizar si aparece un efecto reproducible. Las dos ejecuciones que lo registraron completaron sus comprobaciones. |

#### Prompt propuesto para el triage de defectos 1.3.0

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Tras aceptar UX integrada y autorizar este triage expresamente,
ejecuta solo la entrada de triage de la puerta Cierre de defectos
de 1.3.0, doc/design/assistant_agentic_roadmap_p0.md, sección Secuencia
mínima de puertas, y el traspaso del backlog UX, sección Aceptación UX
integrada 1.3.0. Lee AGENTS.md, .github/copilot-instructions.md,
doc/guia_operativa_agentes_pyxcybsim.md,
.github/prompts/action-execute-roadmap-phases.prompt.md y el informe
doc/validation/workbench_ux_1_3_integrated.md. Verifica rama
codex/authenticated-product-integration, HEAD limpio, om_env e imports.

Reproduce con fixture temporal el intercalado posterior a la lectura
de Source y previo a su escritura, separándolo del cambio externo
anterior que ya está cubierto. Clasifica pérdida, detectabilidad,
escenario soportado, impacto y opciones. Revisa el alcance editorial de
Help e idioma, la coherencia de About y la observación COM. Editables
solo backlog, roadmap de cierre, informe de triage y oráculos locales
bajo notes/. Usa tools/agent/env_check.py, tools/agent/run_tests.py
--scope sandbox --paths tests/gui/test_workbench_layout_ux.py
tests/gui/test_source_editor_lifecycle.py, más el oráculo localizado
al intercalado, tools/agent/check_notes_lifecycle.py y git diff --check.
Conserva causas, logs y códigos, y solicita revisión independiente.

El dictamen del triage debe identificar severidad, dueño, reproducción,
corrección propuesta y evidencia exigida. Informa cobertura incompleta
como PARTIAL y un requisito material incumplido como BLOCKED. Cero
OAuth, inferencia y resets reales. Mantén 1.2.0 efectiva y 1.3.0 como
objetivo. Las correcciones de producto, D2-L Live, versión, candidatos,
promoción y publicación requieren autorización separada. Detente tras
el dictamen de triage y presenta su propuesta de alcance.
```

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
