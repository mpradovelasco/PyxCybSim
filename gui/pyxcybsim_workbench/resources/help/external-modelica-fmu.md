# OpenModelica and FMU workflows

PyxCybSim can drive models that live outside it: Modelica models compiled by OpenModelica, and
FMUs (Functional Mock-up Units).

## What is shipped and what is not

- **FMU execution works out of the box.** The FMPy backend ships with every route, so running an
  existing FMU needs nothing extra.
- **The OpenModelica toolchain is not shipped.** Compiling Modelica models, exporting FMUs, and
  the direct OpenModelica route need OpenModelica, which you install yourself. Only the Python
  bridge to it (OMPython) ships.

How to install OpenModelica and make `omc` reachable is described in **`INSTALL-TOOLCHAINS.md`**,
shipped at the top of the portable folder and of the installation folder, and at the root of a
repository checkout. This help does not repeat those instructions.

## How availability is reported

The Workbench never probes for toolchains at startup, so launching stays fast even when
OpenModelica is absent. The Workbench window does not currently display toolchain
availability: nothing on the Tools menu, status bar or External menu shows it. Check it
yourself from a command prompt instead:

- **Portable or installed Workbench** — with `<installation>` being the portable folder or the
  installation folder:
  `"<installation>\python\python.exe" -c "from core.runtime_detection import detect_modelica_toolchain, detect_fmu_runtime; print(detect_modelica_toolchain()); print(detect_fmu_runtime())"`
- **Repository checkout** — the preflight command in
  [GUI actions as commands](command-reference.md).

Each result reads `available=True` or `available=False`; when OpenModelica is missing, its
`remediation` text says what to do and points to `INSTALL-TOOLCHAINS.md`.

## What the Workbench does with external artifacts

- `.mo` and `.fmu` files appear in the project tree and open for inspection.
- An external `.experimentspec` — one with `EXTERNAL_*` blocks — can be validated and can have a
  runner and notebook generated for it, as described in
  [experiment specifications](experimentspec.md). **Execute Experiment** does not run it; it
  reports external execution as out of scope.
- The **External** menu (Advanced mode) holds *Open Modelica/FMU Artifact*, *Open in OMEdit if
  Supported* and *Preflight Modelica/FMU*. They are not active in this release; the preflight's
  command equivalent is in [GUI actions as commands](command-reference.md).

## Running an external experiment

Run it outside the window, from its generated runner or notebook, in a Python environment that
can reach the toolchain it needs. A runner for an external experiment refuses to run until its
backend and any required dose tables are supplied; the generated notebook has the cells for
that. See [notebooks and scripts](notebooks-scripts.md).

## Further reading

The PyxCybSim book, chapter *External Model Integration with OpenModelica and FMUs*, explains
the external model routes, the FMI backends and how external outputs become PyxCybSim datasets.
