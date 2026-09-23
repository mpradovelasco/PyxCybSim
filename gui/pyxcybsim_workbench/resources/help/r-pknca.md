# R and PKNCA workflows

PyxCybSim can hand simulated data to R and the PKNCA package for non-compartmental analysis.

## What is shipped and what is not

**R is not shipped, PKNCA is not shipped, and the rpy2 bridge is not shipped.** All three are
optional and are added by you:

- **R** and the **PKNCA** R package are separate products with their own installers.
- **rpy2**, the bridge that lets PyxCybSim run R inside its own process, is an **optional
  post-installation component**. It is not shipped because it is licensed GPL-2.0-or-later,
  and PyxCybSim is BSD-3-Clause. PyxCybSim never downloads or installs it for you.

The installation steps — including the exact command that adds rpy2 to a portable or installed
Workbench, and the Windows `PATH` requirement for R's libraries — are in
**`INSTALL-TOOLCHAINS.md`**, shipped at the top of the portable folder and of the installation
folder. This help does not repeat them.

## The three R states

| State | What works |
|---|---|
| **No R runtime** | R workflows are unavailable. Install R. |
| **R present, rpy2 absent** | R is *detected*, and so is PKNCA if it is installed in R: availability reporting and diagnostics work. In-process PKNCA *computation* does not. This is the normal state after installing R, and an available optional capability, not an error. |
| **R and rpy2 present** | The full R bridge. PKNCA computation from Python notebooks and scripts works **once the PKNCA package is also installed in R**. |

In short: **Detection works without rpy2; PKNCA computation does not.** The R state does not
tell you whether PKNCA itself is installed — that is a separate check, below.

## How availability is reported

As for OpenModelica, the Workbench window does not currently display R availability, and it
never probes at startup. Check it from a command prompt:

- **Portable or installed Workbench**:
  `"<installation>\python\python.exe" -c "from core.runtime_detection import detect_r_state; print(detect_r_state())"`
  The first word of the answer is the state: `no_r_runtime`, `r_runtime_without_rpy2` or
  `r_runtime_with_rpy2`. It covers R and rpy2 only. To check the PKNCA package:
  `"<installation>\python\python.exe" -c "from core.runtime_detection import check_pknca; print(*check_pknca(), sep='\n')"`
  The `r:package:PKNCA` line reads `ok=True` with the installed version, or `ok=False`.
- **Repository checkout**: `conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py r pknca`
  checks R and PKNCA together.

## What you can do in each state

- **In any state**, an `.experimentspec` can declare a dataset of kind `pknca_tables`. Executing
  the experiment produces PKNCA-ready concentration and dose tables, and **Save Artifacts**
  writes them — no R involved. See [the Monitor](monitor.md).
- **With R, rpy2 and the PKNCA package**, run PKNCA on those tables from a notebook or script — see
  [notebooks and scripts](notebooks-scripts.md). Running notebook cells inside the Workbench
  also needs a Jupyter kernel, which the developer route provides.

## Further reading

The PyxCybSim book, chapter *R integration and PKNCA workflows*, explains the R bridge and the
PKNCA workflow, and chapter *Pharmacokinetic Metrics* explains what the metrics mean. OpenModelica
and FMUs are covered in [OpenModelica and FMU workflows](external-modelica-fmu.md).
