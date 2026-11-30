# Installing and launching

There are three ways to run the Workbench. All three open the same window; they differ in what
you install and in which Python runs it.

As a modeler, obtain the portable distribution or Windows installed distribution.
You do not build either product and do not need Conda or `om_env` to use them.
Both support Standard and Advanced mode. Optional external tools depend on your
workflow, not on whether you are a developer.

## Portable folder

A self-contained folder with its own Python. Nothing else needs to be installed, and Conda is
not used.

1. Copy or extract the folder anywhere you can write, for example your Documents folder.
2. Run `PyxCybSim-Workbench.cmd` from inside it.

The folder also contains `INSTALL-TOOLCHAINS.md`, `LICENSE`, `THIRD_PARTY_NOTICES.md` and
`REPLACING-QT.md`.

Shipped models are under `app/models/` and reference experiments/tutorials under
`app/experiments/`. Copy the examples you want to adapt into an external project;
see [projects and where files go](project-layout.md). Upgrades can replace the
shipped copies. The installation is not your project.

## Installed with the Windows installer

The installer copies the same portable folder to
`%LOCALAPPDATA%\Programs\PyxCybSim Workbench` by default and adds a Start Menu shortcut. It
needs no administrator rights for a per-user install.

- **Update** using the instructions for your existing installation and the installer
  you are about to run.
- **Uninstall** from Windows Settings. Only the installation folder is removed; your projects
  and their `.pyxcybsim` folders are never touched.

## From a repository checkout (developer route)

Use this when you work on PyxCybSim itself, or need the canonical developer commands that only
a checkout provides. The Workbench's own actions, generation included, work on every route.

1. Create the `om_env` Conda environment from `om_env.yml`.
2. From the repository root, install PyxCybSim into it:
   `conda run --no-capture-output -n om_env python tools/agent/install_editable.py`
3. Launch: `conda run --no-capture-output -n om_env pyxcybsim-workbench`

## Choosing the active project

The Workbench opens **one project folder**, the *project root*. It is the folder shown at the
top of the project tree and the place where the Workbench keeps its settings and exports.

- Choose **File › Open Project** and select an existing folder. Workbench opens it in
  a separate window. The previous window stays open. Opening another project requests
  cancellation of an isolated experiment and disconnects the agent in the previous
  window. Save any edits you want to keep before switching.
- To choose a project at launch, pass `--project-root`. For example,
  `PyxCybSim-Workbench.cmd --project-root "D:\work\my_project"`.
- Without `--project-root`, Workbench starts from the launch directory. The Start Menu
  shortcut starts in the installation folder. Choose an external folder to start work on
  a writable project.

A folder is recognised as a project when it contains `pyproject.toml` or
`.pyxcybsim\config.json`.
- **File › Open Project** and `--project-root` explicitly select the folder. Workbench
  can create a missing `.pyxcybsim\config.json` there. Use an existing folder outside the
  installation. An existing configuration is preserved.
- An implicit launch directory is eligible for a default configuration only if it is
  already recognised as a project.

Opening or restoring a project displays its files and saved workspace context. Use the
appropriate action to validate, generate or run its contents. See
[projects and where files go](project-layout.md).

## Native thread pools (portable and installed routes)

Every process that runs on the folder's own Python starts with **one** BLAS/OpenMP thread. That
covers the Workbench and every runner, notebook or worker started with that Python.
`OPENBLAS_NUM_THREADS`, `OMP_NUM_THREADS`, `MKL_NUM_THREADS` and `NUMEXPR_NUM_THREADS` default
to `1`.

PyxCybSim parallelises by running several processes. A pool of one thread per CPU in each of
them would only oversubscribe the machine. On a computer with many cores, each such pool also
reserves a large amount of memory as soon as NumPy loads.

- **A thread count you set yourself is kept.** To allow more threads, set a positive number
  before launching, for example `set OPENBLAS_NUM_THREADS=4` in the command prompt before
  running `PyxCybSim-Workbench.cmd`.
- `OMP_NUM_THREADS` on its own also works. OpenBLAS, MKL and NumExpr fall back to it, so
  PyxCybSim sets their own variables to the same number. OpenBLAS also honours
  `GOTO_NUM_THREADS`, and `OPENBLAS_NUM_THREADS` is then set to match.
- **Use a plain whole number**, such as `4`. The OpenMP runtime used by the solvers honours
  only a whole number; forms like `4,1`, `2.5` or a leading space make it use every CPU.
- A blank value, `0`, or text without a leading number counts as unset and becomes `1`,
  because the libraries would otherwise use every CPU.
- Programs the Workbench starts inherit these settings, for example OpenModelica's `omc`, the
  simulations it builds, and an external editor.
- The developer route leaves these variables as your environment sets them.

## Other launch options

- `--no-splash` starts without the splash screen.
- `--version` prints the version and exits.
- `--help` lists the options and exits.

`--help` and `--version` work even where the window itself cannot start.

## If the window does not open

If the Qt libraries (PySide6) are missing, the Workbench prints *PySide6 is required to launch
the PyxCybSim Workbench GUI* and exits with code 2. The portable and installed routes always
include Qt; on the developer route, reinstall the environment from `om_env.yml`. See
[diagnostics and logs](diagnostics-logs.md) for other checks.

## Further reading

The PyxCybSim book, chapter *Using PyxCybSim: System Guide*, covers installing PyxCybSim for
library and notebook use outside the Workbench. External toolchains are not installed by any
route — see [OpenModelica and FMU workflows](external-modelica-fmu.md) and
[R and PKNCA workflows](r-pknca.md).
