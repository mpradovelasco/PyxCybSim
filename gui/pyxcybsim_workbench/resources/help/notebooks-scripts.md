# Notebooks and scripts

Use notebooks and scripts for explicit Python work. Running them inside
Workbench needs [Advanced mode](advanced-workflow.md). Running notebook cells
starts or uses a Python kernel. To run a declared study directly, open its
`.experimentspec` and use the Experiment workspace's **Run** action. See
[Experiment specifications](experimentspec.md).

Advanced is available in both distributed products; it does not imply a developer
checkout. Copy shipped scripts/notebooks from `app/experiments/` into your external
project before adapting or running them with output. Keep their companion files
and relative layout. See the kernel requirements below before trying to run a
notebook.

## Notebooks in the Workbench

Own and detached notebooks (`.ipynb`) open for editing in the Experiment
workspace. Generated notebooks open read-only. In Advanced mode, use
**Detach** or **Detach Copy** on an eligible generated notebook to create a
separate editable copy. See [the Advanced workflow](advanced-workflow.md).

### Navigation and layout

- Use **Hide cell index** to give cells more space and **Show cell index**
  to restore its width. In command mode, use the arrow keys to select a
  cell when the index is hidden. **Ctrl+Home** and **Ctrl+End** go to the
  first and last cell.
- Use **Enter** or click in an editable cell to enter edit mode. **Esc** or
  **Ctrl+E** returns to command mode. The notebook scrolls as a whole by
  default. Click inside a code editor or a scrollable output to activate
  its inner scrolling. **Esc**, a change of cell or document, or loss of
  focus returns wheel control to the notebook.
- Resize code, outputs or the whole cell with their handles. A focused
  handle responds to the arrow keys. **Home** or a double-click on the
  handle restores automatic sizing. Collapse and expand outputs with
  their toggle. These controls affect the view.
- Use **View › Document Mode: Tabs** or **View › Document Mode: Subwindows**
  (MDI) where available. Use **View › Maximize Experiment Workspace** to
  focus the notebook and **View › Restore Workspace Layout** to restore
  the split.

Opening, navigating, resizing, changing presentation and restoring saved
workspace context leave code execution to explicit actions.

### Running and saving

The toolbar gives **Run All**, **Interrupt** and **Capture All**. Its
**...** menu contains **Run Cell**, **Run Selected**, **Run Below**,
**Run Above**, **Clear Outputs**, **Split Cell** and **Restart Kernel**.
**Run Below** and **Run Above** exclude the current cell. Each code cell
has **Run**, **Clear Output** and **Capture**. With focus in the notebook,
**Ctrl+Enter** runs the current cell and **Shift+Enter** runs it and advances.
Available **Experiment › Notebook** actions target the focused notebook
or the active notebook in Experiment.

Choose **Save** to write source edits and the current notebook document,
including its outputs and metadata. **Clear Outputs** clears code-cell
outputs in the document. Save to persist the change. To inspect recorded
outputs separately, use **Capture** or **Capture All** and open
**Notebook Outputs** in [Monitor](monitor.md). Use **Export** there to
write captured outputs to disk.

## The notebook kernel

The running Workbench Python must be able to import `jupyter_client`,
`ipykernel` and `nbformat` and find an `om_env` or `python3` kernelspec,
in that order. The developer route normally uses `om_env`. The portable
and installed runtimes do not provide Jupyter by default. If **Kernel:
unavailable** is shown, check its tooltip for the missing requirement.
Saved outputs remain available for inspection.

An eligible notebook uses a persistent kernel within its open session.
Variables remain available between cell runs. **Interrupt** targets the
running kernel. If a run is active, interrupt first and wait for it to
end before using **Restart Kernel** to start with a fresh kernel. Run
controls are disabled in Standard mode and when the notebook or runtime
does not meet the requirements.

## Python scripts

- **Run Selection** runs the selected text of an editable Python file, or the whole file, with
  a 5-second limit. It is meant for quick checks: longer work stops at the limit.
- Run longer scripts — including generated runners — from a terminal with Python. The
  equivalent command for each GUI action is in [GUI actions as commands](command-reference.md).

## Opening files in another editor

**File › Open Externally** and the tree's **Open externally** open the file in Visual Studio
Code, using the `code` command. If `code` is not on your `PATH`, the Workbench says so.

## Further reading

The PyxCybSim book, chapter *Using PyxCybSim: System Guide*, shows notebook and script use of
PyxCybSim, and chapter *Declarative standard studies with the Study API* covers the Python API
that scripts and notebooks call.
