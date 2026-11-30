# Projects and where files go

## Installation, examples and your project

The portable distribution and Windows installed distribution contain the same
application and reference material. They are separate from your writable project:

```text
PyxCybSim distribution / installation
  python/                  supplied runtime
  app/core/                framework
  app/gui/                 Workbench
  app/models/              shipped models
  app/experiments/          shipped experiments/tutorials
              | copy selected sources and required companion files
              v
External user project (--project-root)
  .pyxcybsim/              project settings and exports
  models/models_py/        user model sources and generated modules
  experiments/             user sources and copied/adapted tutorials
    generated_outputs/     generated results where the workflow uses this path
```

Treat shipped material as read-only reference/tutorial material. Preserve the
relative structure and required companion files when copying, for example
`experiments/tutorial/specchap/`, `experiments/tutorial/ryu2022/` or
`experiments/tutorial/bicmpk/`. Review each tutorial's runtime and path requirements:
shipping its source does not install OpenModelica, Jupyter or R.

Use **File › Open Project** to open an existing external folder in a new Workbench
window. Use `--project-root` to select it at launch. The active project is the folder
shown in that window's tree. It can be separate from the checkout used to launch
Workbench on the developer route. See [Installing and launching](launch.md).

**File › Installed LTI Example…** shows the shipped model
and experiment paths and opens each source for inspection. **Edit as Working
Copy** creates a project in the parent folder you choose and opens both editable
declarations. The copied experiment binds to the model generated from its
copied declaration. The project records both original file paths and hashes in
`.pyxcybsim/working_copy.json`. Its `pyproject.toml` marks the project root for
scientific tools that run without access to Workbench's local settings.
For an existing external project, the same `pyproject.toml` convention lets
tools find the project even when its Workbench settings are protected.

Upgrades may replace shipped examples and uninstall removes them.
The working copy stays in the external folder you choose. The project tree is **not a merged view**
of the installation and your project: it shows only the selected project's files.
Shipped model resolution remains available without copying every shipped model.

## What the project tree shows

The project tree lists the source folders of the project root. What it shows depends on the
mode:

| Mode | Folders shown |
|---|---|
| Standard | `experiments`, `models/models_py`, `.pyxcybsim` |
| Advanced | `core`, `experiments`, `models`, `scripts`, `tools`, `.pyxcybsim` |

These are filters on folders that exist in your project, not folders imported from
the installation. A modeler can use either mode; Advanced does not mean developer.

Right-click the project node and choose **Show All Project Files** to see everything, or
**Use Standard Filter** to return. **File › Refresh Visible Project** re-reads the tree;
**File › Full Project Rescan** is a slower, complete re-read for when a file seems missing.
**Auto-refresh Project Tree** (off by default) watches the folders for changes.

Selecting a file updates the information panel. Press **Enter** or double-click
to open the item. Files routed to **Inspector** open there read-only. Opening a
file or project leaves validation, generation and execution to their explicit
actions.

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

`.pyxcybsim\config.json` can be created when you explicitly open the folder or when
you launch from an already recognised project. Workbench preserves existing settings
when opening the project and keeps installation folders protected. To save appearance
settings in a writable project, choose **Apply** in **Tools › Appearance Settings...**
or select a theme under **Tools › Theme**.
- The same two marker files decide which project an experiment belongs to. That project is
  where its model module and its relative paths are looked up, whether it runs in the Workbench,
  from a runner, or from a notebook — see [model specifications](modelspec.md).
- All three `.pyxcybsim` entries are your local state: they are not meant to be shared, and
  upgrading or uninstalling the Workbench never touches them.

Window geometry and mode are remembered for the Windows user. When a saved layout
is available for the same project, Workbench can reopen its saved documents and
restore the recorded workspace presentation. Save edits explicitly before closing.
Reopening documents leaves kernels and experiments idle until you start them.

## Where commands write

Workbench displays local feedback in **Messages**, **Diagnostics** and **Execution**.
The canonical developer commands of a repository checkout listed in
[GUI actions as commands](command-reference.md) write their logs to
`notes/agent-runs/YYYY-MM-DD/` in the checkout. See
[diagnostics and logs](diagnostics-logs.md).

## Further reading

For the layout of the PyxCybSim source tree and what each package contains, see the PyxCybSim
book, chapter *Software Architecture*. To learn what each mode shows and why, continue with
[the Standard workflow](standard-workflow.md).
