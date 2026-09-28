# Experiment specifications (.experimentspec)

An `.experimentspec` file declares an experiment on a model: dosing regimens, cohorts, arms, the
time grid, outputs, datasets and metrics. The Workbench checks it, binds it to its model, runs
it, and can turn it into a runner script and a notebook.

## Create or open

Shipped examples are in `app/experiments/tutorial/` of the portable or installed
distribution. Copy the chosen example and its required companion files to your
external project's `experiments/` tree before editing, generating or executing
work that writes output. See [projects and where files go](project-layout.md).

- **Experiment › New Experiment Spec** opens a dialog with a starter experiment and a preview.
  **Save As** writes it; an existing file is never overwritten.
- To open an existing file, double-click it in the project tree. It opens in the **Experiment
  workspace**.

## The Experiment workspace buttons

All of them act on the active document in the Experiment workspace and read the saved file.

| Button | Use it on | What it does | Result |
|---|---|---|---|
| **Validate Experiment Spec** | `.experimentspec` | Parses and checks the file on its own | Diagnostics tab |
| **Bind/Lower Experiment** | `.experimentspec` | Also checks it against its model and lowers it to runnable cases | Diagnostics tab |
| **Execute Experiment** | `.experimentspec` | Runs it — see [running internal simulations](internal-simulation.md) | Execution tab and the Monitor |
| **Generate Runner** | `.experimentspec` | After a confirmation, writes a Python runner script | Messages tab |
| **Generate Notebook** | a generated runner | After a confirmation, writes a notebook that loads the runner | Messages tab |

The same actions are in the **Experiment** menu and in the project tree's right-click menu
(*Validate*, *Bind/Lower*, *Execute*, *Generate Runner* on a specification; *Generate Notebook*
on a runner).

## Recommended order

1. **Validate** — fixes problems in the file itself.
2. **Bind/Lower** — catches mismatches with the model: unknown states, inputs or observables,
   and unit conflicts. The model module the specification names must exist, so generate it
   first if needed ([model specifications](modelspec.md)).
3. **Execute**, or **Generate Runner** if you want a reproducible script.

## Runners and notebooks

- **Generate Runner** writes `<name>.py` next to the specification. Running that script
  reproduces the experiment outside the Workbench. Generating it only reads the specification;
  nothing is run.
- **Generate Notebook** writes `<name>.ipynb` next to the runner: an editable starting point
  with cells that load the runner, execute it and inspect the result. Generating it runs
  nothing.
- Neither overwrites an existing file. Both open read-only; to edit a generated notebook,
  detach a copy in Advanced mode — see [the Advanced workflow](advanced-workflow.md).
- Both work the same from a repository checkout, the portable folder and the installed
  Workbench, without the `scripts` or `tools` folders of a checkout. Nothing is generated
  inside the Workbench's own installation folder: copy a specification or runner stored there
  into your project first.
- A runner, its notebook and the Workbench find the same model for an experiment: a model
  module generated in the experiment's project, or else a shipped one. How the module name is
  looked up, and why a clash is refused, is in [model specifications](modelspec.md).

## Paths declared in an experiment

Relative paths in an `.experimentspec` are relative to the experiment's **project folder**
(defined in [model specifications](modelspec.md)), not to the Workbench installation. This
applies to an external model's `package_path` and `fmu_path`, and to `working_directory`.
Absolute paths are used as written.

- The real-runtime driver writes its default output under the project, in
  `experiments\generated_outputs\direct_om\<driver name>\`.
- With no `package_path`, it uses `CybSim\package.mo` in the project, or the `CYBSIM_LIB`
  library folder when that environment variable is set.
- It prints the project folder it used as `PROJECT_ROOT=`.

## Internal and external experiments

An experiment is *internal* when it runs a PyxCybSim model, and *external* when it declares
`EXTERNAL_*` blocks for an OpenModelica model or an FMU. The Workbench validates both kinds and
generates runners for both, but it executes only internal experiments. For external ones, see
[OpenModelica and FMU workflows](external-modelica-fmu.md).

## Further reading

The PyxCybSim book, chapter *Declarative Experiment Specifications*, is the reference for the
language: every block, its fields and its unit handling. Chapter *Dosing events, input compilation,
and pharmacometric datasets* covers regimens and dataset declarations.
