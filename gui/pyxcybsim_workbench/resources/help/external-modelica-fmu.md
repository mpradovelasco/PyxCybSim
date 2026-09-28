# OpenModelica and FMU workflows

PyxCybSim can drive models that live outside it: Modelica models compiled by OpenModelica, and
FMUs (Functional Mock-up Units).

## What is shipped and what is not

Reference sources from `experiments/tutorial/ryu2022/` and
`experiments/tutorial/bicmpk/` ship under `app/experiments/`. Copy the chosen
tutorial and its companion files to your external project and review its paths
and runtime requirements. The project tree does not merge these shipped sources
into your project; see [projects and where files go](project-layout.md).

- **FMU execution works out of the box.** The FMPy backend ships with every route, so running an
  existing FMU needs nothing extra.
- **The OpenModelica toolchain is not shipped.** Compiling Modelica models, exporting FMUs, and
  the direct OpenModelica route need OpenModelica, which you install yourself. Only the Python
  bridge to it (OMPython) ships.

How to install OpenModelica and make `omc` reachable is described in **`INSTALL-TOOLCHAINS.md`**,
shipped at the top of the portable folder and of the installation folder, and at the root of a
repository checkout. This help does not repeat those instructions.

## How availability is reported

In **Advanced** mode, choose **External › Preflight Modelica/FMU**. A window titled
*External runtime availability* checks this machine and lists, under *OpenModelica and FMI*:

- **OpenModelica toolchain (omc)** — the external toolchain you install yourself;
- **FMI runtime (FMPy, ships with PyxCybSim)** — the shipped runtime for running existing FMUs.

It also reports R and the PKNCA R package; see [R and PKNCA workflows](r-pknca.md).

Each row reads **✓ Available**, **✗ Not available** with what to do, or
**! Could not be checked** when a tool did not answer in time. The last is a failed check, not proof that the
toolchain is missing: use **Refresh** to try again.

The check runs only when you ask: never at startup, and never when you switch mode. It runs in
the background, so the Workbench remains responsive meanwhile. The result is kept until you close the
Workbench; **Refresh** checks again, for example after installing OpenModelica. In Standard
mode the External menu is hidden, so switch to Advanced to check.

The same check from a command prompt is listed in
[GUI actions as commands](command-reference.md).

## What the Workbench does with external artifacts

- `.mo` and `.fmu` files appear in the project tree and open for inspection.
- An external `.experimentspec` — one with `EXTERNAL_*` blocks — can be validated and can have a
  runner and notebook generated for it, as described in
  [experiment specifications](experimentspec.md). **Execute Experiment** does not run it; it
  reports external execution as out of scope.
- The **External** menu (Advanced mode) holds *Preflight Modelica/FMU*, described above, and
  *Open Modelica/FMU Artifact* and *Open in OMEdit if Supported*, which are not active in this
  release.

## Running an external experiment

Run it outside the window, from its generated runner or notebook, in a Python environment that
can reach the toolchain it needs. A runner for an external experiment refuses to run until its
backend and any required dose tables are supplied; the generated notebook has the cells for
that. See [notebooks and scripts](notebooks-scripts.md).

## Input trajectories (VERSION 1.2 EXTERNAL_INPUT_TRAJECTORIES)

An external `.experimentspec` can declare time-varying inputs in an
`EXTERNAL_INPUT_TRAJECTORIES` block. What is available depends on how far the experiment
goes:

| What | Portable and installed Workbench |
|---|---|
| Parsing, validation and lowering of the block | available |
| Turning expressions into input tables, and binding them to the model case | available |
| Running with a fake or your own injected runner (the fake-first workflow) | available |
| Real OpenModelica runs through PyxCybSim's own smoke wrapper `core/models_mo/wrappers/CombiTimeTableSmoke/package.mo` | **not built in**: that wrapper is a development test fixture and is not shipped with the portable or installed Workbench; it is available only in a repository checkout |
| Real OpenModelica runs with a wrapper package **you supply** | possible once OpenModelica itself is installed, with the conditions below |

So input trajectories are supported; the only thing not shipped is the built-in smoke wrapper
for real OpenModelica runs. To run one for real in the portable or installed Workbench:

- **Provide a drop-in copy of that wrapper.** The only registered wrapper is
  `combitimetable_smoke.table_signal`, and an experiment can name no other `wrapper_spec_id`.
  Your package must therefore be a `package CombiTimeTableSmoke` containing
  `model TableSignal`, with the same interface: the `inputFileName` and `inputTableName`
  parameters and the output `y`. The experiment's `EXTERNAL_MODEL` class must be
  `CombiTimeTableSmoke.TableSignal`.
- **Declare it with `package_path`**, absolute or relative to the experiment's project folder
  (see [experiment specifications](experimentspec.md)).
- **Declare `working_directory` in `EXTERNAL_RUNTIME`.** The input tables are written there.
- **Run it through the generated real-runtime driver.** The driver loads the package your
  `package_path` names. A runner you inject yourself receives the smoke wrapper's repository
  path instead, and must point OpenModelica at your package itself.

## Further reading

The PyxCybSim book, chapter *External Model Integration with OpenModelica and FMUs*, explains
the external model routes, the FMI backends and how external outputs become PyxCybSim datasets.
