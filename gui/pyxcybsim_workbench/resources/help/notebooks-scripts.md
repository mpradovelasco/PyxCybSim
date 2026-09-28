# Notebooks and scripts

Notebooks and Python scripts are how you go beyond what a specification declares. Running them
inside the Workbench needs [Advanced mode](advanced-workflow.md).

Advanced is available in both distributed products; it does not imply a developer
checkout. Copy shipped scripts/notebooks from `app/experiments/` into your external
project before adapting or running them with output. Keep their companion files
and relative layout. Notebook execution needs a separately available Jupyter
environment; it is not enabled merely by shipping notebook sources.

## Notebooks in the Workbench

Editable notebooks (`.ipynb`) open in the Experiment workspace. The notebook toolbar has
**Run All**, **Run Below**, **Run Above**, **Restart**, **Interrupt** and **Capture All**, and
its **...** menu adds **Run Cell**, **Run Selected**, **Clear Outputs** and **Split Cell**. Each
cell has **Run**, **Clear Output** and **Capture**. **Experiment › Notebook** repeats the
toolbar actions. Press **Save** to write the notebook to disk.

Keyboard: **Ctrl+Enter** runs the cell, **Shift+Enter** runs it and moves on, **Esc** or
**Ctrl+E** leaves the cell, **Enter** edits it, and **Ctrl+Home** / **Ctrl+End** jump to the
first and last cell.

In Standard mode the run controls are disabled and explain that execution needs Advanced mode.

## The notebook kernel

Cells run in a Jupyter kernel, shown as *Kernel: ...* above the notebook. The Workbench looks
for a kernel named `om_env`, then `python3`.

- On the **developer route**, `om_env` provides the kernel.
- The **portable and installed** Workbench do not include Jupyter, so the label reads
  *Kernel: unavailable* and cells cannot run there. You can still read notebooks and their
  saved outputs.

## Generated notebooks

A notebook produced by **Generate Notebook** opens read-only. Detach a copy to edit and run it
— see [the Advanced workflow](advanced-workflow.md).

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
