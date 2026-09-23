# GUI actions as commands

Each Workbench action listed on this page has a command that does the same work. Use them to
repeat a result without the window, to script it, or to see an action's full output when
something goes wrong. Actions that only change the window — views, layout, theme, Copy Path,
the help itself — have no command.

Two Monitor actions that write files have **no single-command equivalent**:

- **Save Artifacts** after an experiment: the *Execute Experiment* command below writes the
  same tables and `manifest.json`, but plot images (`png`/`svg`) are exported only from the
  Monitor.
- **Capture** / **Capture All** of notebook outputs, and saving those captures: they exist only
  inside the Workbench window. To keep notebook results outside it, save the notebook itself.

## How to run these commands

- Run them from the **project root**, and replace each `<...>` placeholder with a real path.
- `python` means the Python that runs your Workbench:
  - **developer route**: activate `om_env` first, or prefix each command with
    `conda run --no-capture-output -n om_env`;
  - **portable or installed Workbench**: `"<installation>\python\python.exe"`, where
    `<installation>` is the portable folder or the installation folder.
- Entries marked *repository checkout only* use the `scripts` or `tools/agent` folders of a
  PyxCybSim checkout. Those folders are not part of the portable or installed Workbench, which
  is also why the corresponding GUI actions cannot complete there.
- `copy`, `ren` and `del` work in both Command Prompt and PowerShell.

The commands call exactly what the buttons call, so they give the same diagnostics and write
the same files in the same places, with the same no-overwrite rule. For what each action does,
see [model specifications](modelspec.md), [experiment specifications](experimentspec.md),
[running internal simulations](internal-simulation.md) and
[the Advanced workflow](advanced-workflow.md).

## Checking external toolchains

This is not a GUI action, but it answers the most common question. See
[OpenModelica and FMU workflows](external-modelica-fmu.md) and
[R and PKNCA workflows](r-pknca.md) for the command on each route.

## The commands

Each entry names the action, where it appears in the window, and its reproducible command.

## Further reading

The PyxCybSim book, chapter *Using PyxCybSim: System Guide*, describes the command-line and
library routes these commands belong to.
