# Third-party notices

PyxCybSim itself is licensed BSD-3-Clause; see [`LICENSE`](LICENSE). This file records the
third-party components distributed **with** PyxCybSim and the notices their terms require.

The determinations behind it, with their evidence, are in
[`doc/pyxcybsim_licensing_and_distribution.md`](doc/pyxcybsim_licensing_and_distribution.md).
That document is an engineering assessment, not legal advice.

---

## 1. What is *not* shipped

Two categories are deliberately excluded, so nothing below grants rights over them:

- **External toolchains.** The **OpenModelica toolchain** and the **R runtime with its R-side
  packages** are not bundled, not vendored, and not installed by the installer. The user
  installs them independently; see `INSTALL-TOOLCHAINS.md`. PyxCybSim detects them at runtime
  and degrades clearly when they are absent.
- **rpy2.** The in-process R bridge is **GPL-2.0-or-later** and is **not part of this
  product**. It is offered as an optional post-installation component the user may add to this
  installation's own Python runtime. Installing it creates a combined work on the user's
  machine, outside this distribution, and is not covered by PyxCybSim's licence grant. The
  installer never installs it automatically.

## 2. Components under copyleft or reciprocal terms

These require more than attribution and are called out individually.

### Qt for Python — PySide6, PySide6-Essentials, PySide6-Addons, shiboken6

Upstream offers these under `LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only`, at the
recipient's choice, plus a separate commercial Qt option. **PyxCybSim elects LGPL-3.0-only.**

To honour that election, the distribution ships Qt and PySide6 as **discrete, user-replaceable
files** — never fused into a single-file binary. Instructions for substituting your own build
are in `REPLACING-QT.md`.

Copyright © The Qt Company Ltd and the Qt for Python contributors.

### PyFMI — LGPL-3.0-only

PyFMI is retained as an alternative/future FMI backend. It ships as a **discrete, identifiable
and replaceable** component under the same replaceability handling as Qt, and may be
substituted or removed without rebuilding PyxCybSim.

**FMPy is the primary FMI backend currently used by PyxCybSim.**

Copyright © Modelon AB and the PyFMI contributors.

## 3. Components under permissive terms

### OMPython

OMPython is offered under the recipient's choice of **BSD New (BSD-3-Clause)**, GPL v3, or the
OSMC Public License (OSMC-PL) 1.2. **PyxCybSim elects BSD-3-Clause.**

Copyright © 1998-present, Open Source Modelica Consortium (OSMC), c/o Linköpings universitet,
Department of Computer and Information Science, SE-58183 Linköping, Sweden.

### FMPy — BSD-2-Clause

Copyright © Dassault Systèmes and the FMPy contributors.

### Scientific and runtime base dependencies

The base install comprises components under MIT, BSD, Apache-2.0 and PSF-family terms:
NumPy, SciPy, pandas, Matplotlib, Pint, SymPy, joblib, threadpoolctl, Rich, Pydantic and their
transitive dependencies. Each retains its own copyright notice and licence text within its
installed distribution metadata, which ships with the artifact.

### Embedded Python runtime

The portable and installed artifacts carry a CPython runtime under the **Python Software
Foundation License (`Python-2.0`)**. Copyright © Python Software Foundation.

---

## 4. FMU payloads

FMU payloads distributed with PyxCybSim are compiled artifacts that embed code from three
sources. All three are permissively licensed, and each is represented here.

| Embedded component | Terms | Notice |
|---|---|---|
| **CybSim Modelica model sources** | **BSD-3-Clause** | Copyright © 2022-2026, Manuel Prado-Velasco |
| **OpenModelica Run-Time System** (generated C and linked runtime) | Offered as **BSD New** / AGPL-3 / OSMC-PL 1.8, at the recipient's choice. **PyxCybSim elects BSD New (BSD-3-Clause).** | Copyright © 1998-present, Open Source Modelica Consortium (OSMC) |
| **`libwinpthread-1.dll`** (MinGW-w64 winpthreads) | **MIT** for the mingw-w64 portion; **BSD-3-Clause** for the Lockless Inc. derived portion | Copyright © 2011 mingw-w64 project; Copyright © 2010 Lockless Inc. |

> **Provenance requirement.** A distributed FMU must be built from a CybSim revision that
> carries the express BSD-3-Clause grant — that is, `mpradovelasco/CybSim` `workingMPV`
> commit `4955da5` or later. The grant is **not retroactive**: an FMU built before it existed
> is not cleared by it. Each shipped payload records its source revision in a `PROVENANCE.md`
> beside it.

---

## 5. Project-owned assets

The splash image, the application icon, and the `dark` and `light` themes under
`gui/pyxcybsim_workbench/resources/` are original assets of this project, owned by the author
and licensed with PyxCybSim under BSD-3-Clause. They are not third-party material and require
no separate notice; they are listed here so their status is not left ambiguous.

---

## 6. Components not shipped, listed for completeness

The `jupyter` and `llm` optional extras are not bundled in any distributed artifact. Were they
ever bundled, `certifi`, `orjson` and `tqdm` carry MPL-2.0 terms requiring notice retention and
source availability for modified MPL files, and `filelock` is an Unlicense public-domain
dedication. They are recorded here so a future packaging change does not miss them.
