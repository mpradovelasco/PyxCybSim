# Running internal simulations

An *internal* simulation runs a PyxCybSim model entirely inside the Workbench, with no external
toolchain. You start one by executing an internal `.experimentspec`.

## Run an experiment

1. Open the `.experimentspec` in the Experiment workspace and save it.
2. Press **Validate Experiment Spec**, then **Bind/Lower Experiment**, and clear any errors —
   see [experiment specifications](experimentspec.md).
3. Press **Execute Experiment** and confirm.

Execution checks the file again before running: if validation or binding fails, it stops and
reports why in the Diagnostics tab. It does not run external experiments; those are reported
as out of scope.

## What you get

- The **Execution** tab reports the outcome.
- The **Monitor** opens on the result: an overview, the datasets, metrics and summaries the
  experiment declares, plots and provenance — see [the Monitor](monitor.md).
- **Nothing is written to disk yet.** Results stay in memory until you press **Save
  Artifacts** in the Monitor, which saves the latest result.

## Running the same experiment without the window

Two reproducible routes produce the same result:

- **Generate Runner**, then run the runner script with Python. This is the route to keep for
  a record of how a result was produced.
- The one-line command for *Execute Experiment* in
  [GUI actions as commands](command-reference.md), which also writes the result tables and
  their `manifest.json` as Save Artifacts does. Plot images are exported only from the Monitor.

## Further reading

The PyxCybSim book, chapter *Simulation Engines*, explains how simulations are executed, and
chapter *Parametric and Monte Carlo Sweeps* covers experiments with many cases.
