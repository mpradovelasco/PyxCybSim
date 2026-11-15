# Installing the external toolchains

PyxCybSim ships the Python bridge to OpenModelica and the FMI backends. OpenModelica,
R and the optional in-process R bridge are installed independently when a workflow
requires them.

Everything here is optional. PyxCybSim starts and runs without any of it — the workflows that
need a missing toolchain report it and tell you what to install, rather than failing.

## What ships, and what you install

| | Shipped with PyxCybSim | You install |
|---|---|---|
| OpenModelica | the `OMPython` bridge | the **OpenModelica toolchain** (`omc`) |
| FMI / FMU | the `FMPy` backend (primary) and `PyFMI` (alternative) | nothing — FMU workflows work out of the box |
| R / PKNCA | nothing in-process | the **R runtime**, the **PKNCA** package, and optionally **rpy2** |

## Asistente del Workbench en Windows

D1 y D2 incluyen el Asistente, Python integrado, IPython nativo, HTTPX y el visor PDF.
Abre la ayuda del Workbench y selecciona **Asistente instalado** para configurar
un perfil LOCAL, HYBRID o CLOUD, abrir IPython y revisar qué datos se enviarán.

Los servidores de inferencia y sus pesos se preparan por separado. Los servicios
cloud requieren su propia cuenta, credenciales y el SDK que indique el perfil.
Las rutas de generación y embeddings pueden tener requisitos distintos. El
instalador solo copia el payload y la aplicación nunca instala un SDK ni descarga
un modelo al activar un perfil.

### SDK opcional de OpenAI

Para una ruta OpenAI, usa Python del producto y un conjunto revisado de
ruedas para Windows x64. El conjunto calificado sin red añade
OpenAI 2.44.0, distro 1.9.0, jiter 0.13.0, sniffio 1.3.1 y tqdm 4.67.3.
Se instala por separado del candidato, primero en una copia desechable.
La carpeta de ruedas y su índice de hashes son insumos del ensayo.

```powershell
& "$product\python\python.exe" -I -B -m pip --isolated --disable-pip-version-check install --no-index --no-deps --no-compile --require-hashes --find-links "$wheelhouse" --target "$product\app" -r "$wheelLock"
```

Usa una referencia de credencial de tu entorno para el perfil. Revisa el
destino y los datos en la vista previa antes de autorizar la transmisión.
El SDK añadido pertenece a esa copia. Antes de actualizar D2, guarda
tus añadidos. El instalador comprueba el contenido de la carpeta de
destino y puede pedir una instalación limpia cuando encuentre archivos
ajenos a la versión.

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

**3. R and rpy2 both present — full bridge.** Adding rpy2 is an **optional step you take
yourself**, after installing R. PyxCybSim never downloads or installs it for you.

Detection and the full in-process bridge have **different requirements on Windows**, and it is
worth keeping the two separate:

- **Detection** — whether PyxCybSim can *find* R and report it — needs only what state 1 above
  already asked for: `Rscript` on your `PATH`, or `RSCRIPT` pointing at it. That is enough for
  D3 availability reporting and for any subprocess-based probe.
- **The in-process bridge (rpy2)** additionally needs R's **native DLLs** to be discoverable by
  the Windows loader, because rpy2 embeds R inside PyxCybSim's own process rather than starting
  a separate `Rscript`. `RSCRIPT` alone does not provide this: it tells PyxCybSim which
  executable to run, not where R's shared libraries live. For that, put your R installation's
  own `bin\x64` directory on `PATH` — normally

  ```
  <R_HOME>\bin\x64
  ```

  where `<R_HOME>` is wherever you installed R, for example `C:\Program Files\R\R-4.6.1`. A
  standard R installation already has this directory; the requirement is that it be on `PATH`,
  not merely that R be installed.

  Without it, simple expressions can still evaluate correctly, because base R is already loaded
  — but a package with a compiled component, such as **PKNCA**, fails to load with an error
  naming a `.dll` under `library\stats\libs\x64` that the loader could not find.

From a command prompt, with `<installation>` replaced by your installation directory —
by default `%LOCALAPPDATA%\Programs\PyxCybSim Workbench`:

```
"<installation>\python\python.exe" -m pip install --target "<installation>\app" rpy2
```

You do **not** need to install Python: PyxCybSim carries its own runtime, and `pip` ships with
it for exactly this purpose. `--target` is required, and it is what keeps the bridge local:
rpy2 is placed in this installation's own `app` folder and nowhere else on your machine. It
affects no other Python you may have. The uninstaller removes files owned by
the original installation and preserves later additions, including
user-installed optional packages. Review those remaining files before
removing them manually.

> **Why rpy2 is not shipped.** rpy2 is licensed **GPL-2.0-or-later**. PyxCybSim is
> BSD-3-Clause, and shipping rpy2 inside the product would extend GPL terms to the distributed
> work. Installing it yourself creates a combined work on your own machine, which is outside
> this distribution and imposes nothing on PyxCybSim's licence. See `THIRD_PARTY_NOTICES.md`.

## Checking what PyxCybSim can see

The Workbench reports toolchain availability on demand rather than at startup, so launching
stays fast and never blocks on a probe. In **Advanced** mode, choose **External › Preflight
Modelica/FMU**: it checks OpenModelica, the FMI runtime, R (and whether the optional rpy2
bridge is installed) and the PKNCA R package, and shows what to do for anything missing.
**Refresh** checks again after you install something. From a development checkout you can
also ask directly:

```
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py r pknca
```
