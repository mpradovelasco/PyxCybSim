# The Standard workflow

Standard is the mode the Workbench starts in. It keeps you on the declarative path and
protects generated files from accidental edits.

## The path

1. **Write or open a model specification** (`.modelspec`) and validate it —
   [model specifications](modelspec.md).
2. **Write or open an experiment specification** (`.experimentspec`) that uses the model, and
   validate and bind it — [experiment specifications](experimentspec.md).
3. **Execute the experiment** — [running internal simulations](internal-simulation.md).
4. **Inspect and save the results** — [the Monitor](monitor.md).

Generating a Python model module, a runner or a notebook are optional steps on the same path.

## How actions find their file

The workspace buttons — *Validate*, *Lower*, *Execute* and so on — act on the **active
document of that workspace**, the tab you last brought to the front there. The matching Model
and Experiment menu items and the project-tree entries press the same buttons, so they act on
that active document too, not on a different file you may have selected.

In practice: open the file first (double-click it in the tree), then use its workspace's
buttons. A button is greyed out when the active document is not of the right kind.

Actions read the **saved file**. Save your edits before validating or executing.

## What Standard mode protects

Every open file shows its status at the right of the status bar: *Editable source*,
*Generated read-only*, *Inspect-only*, *Read-only/protected* or *Inspectable source*.

- Specifications you write are editable.
- Generated files — model modules, runners, notebooks — open read-only. Change the
  specification they came from and generate again, rather than editing the output.
- Generated files cannot be detached into editable copies: **Detach Copy** and the notebook
  **Detach** button are disabled until you switch to Advanced mode.
- Python files the Workbench cannot classify open read-only; Advanced mode makes them
  editable.
- Python and notebook execution are switched off; notebook run buttons explain that execution
  needs Advanced mode.

## Working with files in the tree

Right-click a file for **Open**, **Copy Path**, **Reveal in File Explorer**, **Rename File**,
**Delete File** and **Refresh Project**. Generated and protected files cannot be renamed, and
deleting one asks for an extra confirmation. Folders cannot be deleted from the Workbench. The
Del key deletes the selected file.

When a file has an authoritative source — a generated module and its `.modelspec`, for
example — **Open authoritative source** takes you to it.

## Further reading

When you need Python or notebooks, move on to [the Advanced workflow](advanced-workflow.md).
The PyxCybSim book, chapter *PyxCybSim Workbench*, describes the protection rules and the
difference between source and generated artifacts.
