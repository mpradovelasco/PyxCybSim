# Diagnostics and logs

## In the Workbench window

The lower panel collects feedback in tabs:

| Tab | Shows |
|---|---|
| **Inspector** | Read-only view of the selected file |
| **Messages** | Results of generation actions: what was written, and where |
| **Diagnostics** | Validation, binding and lowering errors and warnings |
| **Execution** | The outcome of **Execute Experiment** |
| **Tools** | Placeholder for future tools |

The lower panel opens by itself when an action reports something. To stop that, set
`workbench.feedback.auto_open_lower_panel` to `false` in `.pyxcybsim\config.json`.

Elsewhere:

- The **status bar** shows short messages, the status of the active file (*Editable source*,
  *Generated read-only* and so on), and the current mode.
- The **information panel** under the project tree shows the selected file's path, type,
  status and workspace.
- **Help › Environment Info** lists the project root, the Python executable and version, the
  platform, any active Conda or virtual environment, the PyxCybSim and PySide6 versions, and
  where the two `.pyxcybsim` settings files are.
- **Help › About PyxCybSim Workbench** shows the version.

## On disk

- The Workbench window **writes no log files**.
- Its settings live in `.pyxcybsim\config.json` and `.pyxcybsim\workbench_ui.json` in the
  project root. A damaged or incomplete settings file does not stop the Workbench: it uses
  the defaults for whatever it cannot read.
- On the developer route, the canonical `tools/agent` commands write a log of every run under
  `notes/agent-runs/YYYY-MM-DD/` in the checkout.

## First checks when something is wrong

1. **Environment Info** — is the Python and PyxCybSim version the one you expect?
2. **The Diagnostics tab** — most failed actions explain themselves there.
3. **A toolchain missing?** See [OpenModelica and FMU workflows](external-modelica-fmu.md) or
   [R and PKNCA workflows](r-pknca.md).
4. **On the developer route**, verify the environment:
   `conda run --no-capture-output -n om_env python tools/agent/env_check.py`
5. **A generation action was refused?** The Messages tab says why: an existing file is never
   overwritten, and nothing is generated inside the Workbench's installation folder — see
   [model specifications](modelspec.md).
6. **An experiment cannot find a model you generated?** The Diagnostics tab names the project
   folder that was searched and the file it expected. Check that the module sits at that path
   and that the project folder is recognised. An *ambiguous* error means your project's module
   has the same name as a shipped one: rename the `MODEL`. See
   [model specifications](modelspec.md).

## Further reading

The PyxCybSim book, chapter *PyxCybSim Workbench*, describes the feedback panels. To repeat a
failing action outside the window, where its full output is visible, use its command from
[GUI actions as commands](command-reference.md).
