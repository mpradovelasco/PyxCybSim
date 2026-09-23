# Experiment specifications (.experimentspec)

An `.experimentspec` file declares an experiment on a model: dosing regimens, cohorts, arms, the
time grid, outputs, datasets and metrics. The Workbench checks it, binds it to its model, runs
it, and can turn it into a runner script and a notebook.

## Create or open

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
- An experiment still finds its model by module name. In the portable and installed Workbench
  that means the models shipped with the Workbench — see
  [model specifications](modelspec.md).

## Internal and external experiments

An experiment is *internal* when it runs a PyxCybSim model, and *external* when it declares
`EXTERNAL_*` blocks for an OpenModelica model or an FMU. The Workbench validates both kinds and
generates runners for both, but it executes only internal experiments. For external ones, see
[OpenModelica and FMU workflows](external-modelica-fmu.md).

## Further reading

The PyxCybSim book, chapter *Declarative Experiment Specifications*, is the reference for the
language: every block, its fields and its unit handling. Chapter *Dosing events, input compilation,
and pharmacometric datasets* covers regimens and dataset declarations.
