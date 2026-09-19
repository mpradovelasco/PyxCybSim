# Installing the external toolchains

PyxCybSim ships the Python bridges to OpenModelica and R, but **not the toolchains
themselves**. This is deliberate: they are large, platform-specific, and separately
maintained, and bundling them would tie your installation to whichever versions we happened to
ship.

Everything here is optional. PyxCybSim starts and runs without any of it — the workflows that
need a missing toolchain report it and tell you what to install, rather than failing.

## What ships, and what you install

| | Shipped with PyxCybSim | You install |
|---|---|---|
| OpenModelica | the `OMPython` bridge | the **OpenModelica toolchain** (`omc`) |
| FMI / FMU | the `FMPy` backend (primary) and `PyFMI` (alternative) | nothing — FMU workflows work out of the box |
| R / PKNCA | nothing in-process | the **R runtime**, the **PKNCA** package, and optionally **rpy2** |

## OpenModelica

Needed for: compiling Modelica models, exporting FMUs, and the direct OpenModelica execution
route. Not needed to *run* an FMU that already exists — that uses FMPy, which ships.

1. Install OpenModelica from <https://openmodelica.org/download/>.
2. Ensure `omc` is on your `PATH`. Check it with:

   ```
   omc --version
   ```

PyxCybSim reports the toolchain as available once `omc` answers `--version`.

## R, PKNCA, and the optional rpy2 bridge

R support has **three distinct states**, and it is worth knowing which one you are in.

**1. No R runtime.** R workflows are unavailable. Install R from
<https://cran.r-project.org/> and make sure `Rscript` is on your `PATH`, or set the `RSCRIPT`
environment variable to it.

**2. R present, rpy2 absent — the normal state after installing R.** PyxCybSim detects R and
PKNCA, so availability reporting and diagnostics work. What does *not* work is in-process
PKNCA **computation**, which needs the rpy2 bridge. This is an available optional capability,
not an error.

To install PKNCA, from an R session:

```r
install.packages("PKNCA")
```

**3. R and rpy2 both present — full bridge.** To add rpy2, install it into **this
installation's own Python runtime**:

```
<installation>\python\python.exe -m pip install rpy2
```

> **Why rpy2 is not shipped.** rpy2 is licensed **GPL-2.0-or-later**. PyxCybSim is
> BSD-3-Clause, and shipping rpy2 inside the product would extend GPL terms to the distributed
> work. Installing it yourself creates a combined work on your own machine, which is outside
> this distribution and imposes nothing on PyxCybSim's licence. See `THIRD_PARTY_NOTICES.md`.

## Checking what PyxCybSim can see

The Workbench reports toolchain availability on demand rather than at startup, so launching
stays fast and never blocks on a probe. From a development checkout you can also ask directly:

```
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py r pknca
```
