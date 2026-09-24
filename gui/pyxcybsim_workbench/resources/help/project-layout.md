# Projects and where files go

## What the project tree shows

The project tree lists the source folders of the project root. What it shows depends on the
mode:

| Mode | Folders shown |
|---|---|
| Standard | `experiments`, `models/models_py`, `.pyxcybsim` |
| Advanced | `core`, `experiments`, `models`, `scripts`, `tools`, `.pyxcybsim` |

Right-click the project node and choose **Show All Project Files** to see everything, or
**Use Standard Filter** to return. **File › Refresh Visible Project** re-reads the tree;
**File › Full Project Rescan** is a slower, complete re-read for when a file seems missing.
**Auto-refresh Project Tree** (off by default) watches the folders for changes.

Selecting a file shows its path, type and status in the information panel below the tree.

## Where the Workbench writes

| What | Where |
|---|---|
| Appearance and panel settings | `.pyxcybsim\config.json` in the project root |
| Tree and style settings | `.pyxcybsim\workbench_ui.json` in the project root |
| Saved results from the Monitor | `.pyxcybsim\workbench_exports\` in the project root, one folder per save |
| Generated experiment runner | next to its `.experimentspec`, as `<name>.py` |
| Generated notebook | next to its runner, as `<name>.ipynb` |
| Generated Python model module | next to its `.modelspec`, named after its `MODEL` |
| Real-runtime driver output (default) | `experiments\generated_outputs\direct_om\<driver name>\` in the experiment's project |
| Detached copy | next to the original, as `<name>__detached<suffix>` |

Generated files belong to your project: the Workbench never generates into its own
installation folder, which an upgrade replaces and an uninstall removes. Keep your
`.modelspec` and `.experimentspec` files in your project so their generated files land there
too.

A generated model module shows as *generated* (or *stale* when its `.modelspec` is newer)
wherever it sits in the project. The module is recognised by the header the generator writes:
that header names its own location and its `.modelspec`. Such a module opens read-only; detach
a copy in Advanced mode to edit it. A copied or moved module no longer matches its header, and
counts as an ordinary Python file.

`.pyxcybsim\config.json` is created automatically at first launch in two cases, and it is never
overwritten:
- when you name the folder with `--project-root`, which marks it as a project;
- or, without `--project-root`, when the folder you start in is already a recognised project
  (it contains `pyproject.toml` or `.pyxcybsim\config.json`).

Startup never marks a folder inside the Workbench installation, including the installation
folder itself. Saving your settings is a separate, explicit action: **Tools › Appearance
Settings…** › **OK** and **Tools › Theme** both write the file in the window's project root,
whatever that folder is.
- The same two marker files decide which project an experiment belongs to. That project is
  where its model module and its relative paths are looked up, whether it runs in the Workbench,
  from a runner, or from a notebook — see [model specifications](modelspec.md).
- All three `.pyxcybsim` entries are your local state: they are not meant to be shared, and
  upgrading or uninstalling the Workbench never touches them.

The window position, the current mode and the visibility of the Tools panel are remembered
per Windows user, not per project.

## Where commands write

The Workbench window writes no log files. The canonical developer commands of a repository
checkout — the `tools/agent` commands listed in [GUI actions as commands](command-reference.md)
— write their logs to `notes/agent-runs/YYYY-MM-DD/` in the checkout. That folder is hidden
from the project tree. See [diagnostics and logs](diagnostics-logs.md).

## Further reading

For the layout of the PyxCybSim source tree and what each package contains, see the PyxCybSim
book, chapter *Software Architecture*. To learn what each mode shows and why, continue with
[the Standard workflow](standard-workflow.md).
