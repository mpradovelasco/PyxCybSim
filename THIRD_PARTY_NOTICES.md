# Third-party notices

PyxCybSim itself is licensed BSD-3-Clause; see [`LICENSE`](LICENSE). This file records the
third-party components distributed **with** PyxCybSim and the notices their terms require.

Microsoft runtime conditions below apply only to those Microsoft components,
not to PyxCybSim's BSD-3-Clause source, nor to the rights granted by the LGPL
over covered libraries. They do not impose additional conditions on that source.

## Microsoft runtime components: recipient terms and attribution

Microsoft Corporation. All rights reserved. The Microsoft runtime components
remain governed by the applicable Microsoft Visual Studio and Windows SDK
license terms; they are not licensed under PyxCybSim's BSD-3-Clause license.
The distribution's accepted licensing opinion identifies Visual Studio
Community as the distributor's basis for the qualified MSVC/SDK use and
redistribution. The compiler and SDK themselves are not distributed here.

The exact-artifact inventory records 35 discrete Microsoft DLL copies:
12 originating in the Conda runtime closure (v14.51), two accompanying CPython
(v14.44), twenty supplied through the official Qt/PySide6/Shiboken wheels
(v14.24/v14.44), and the byte-identified Microsoft DLL supplied by pandas
through Eclipse Temurin, renamed for loader isolation. The renamed file
retains its Microsoft terms; OpenJDK's GPL/Classpath terms do not relicense it.
Supplier copyright notices and license texts retain their own scope and remain
with the respective component and companion source/compliance materials.

MiniRacer/V8 additionally incorporates statically linked MSVC CRT/UCRT
(`libcmt`, `libvcruntime`, `libucrt`) and Windows SDK support. Their exact
origins and retained contributions are recorded in the build/link/PDB evidence;
they are distinct from the discrete DLL inventory. No Microsoft proprietary
source or independent SDK is offered as part of SOURCE.

These Microsoft runtime components are licensed for execution of PyxCybSim;
they must not be extracted and redistributed as independent runtime products.
Reverse engineering, decompilation, disassembly and removal of copyright
notices on the proprietary Microsoft binaries are prohibited except to the
extent applicable law permits otherwise. This paragraph applies exclusively
to those proprietary binaries, subject to their applicable terms.

**LGPL rights safeguard:** these proprietary-runtime conditions do not restrict
modification, replacement, relinking, or reverse engineering/disassembly for
debugging modifications to LGPL-covered libraries to the extent permitted by
LGPL-2.1 or LGPL-3.0 and applicable law. Compatible replacement of Qt/PySide6,
Shiboken, PyFMI/Assimulo and the documented libiconv/lxml unit does not require
producer signatures or producer-approved replacement hashes. Preserve the
applicable license notices and follow `REPLACING-QT.md` / `REPLACING-LXML.md`.

Authoritative terms: Microsoft Visual Studio Community license terms,
the Visual Studio 2022 REDIST list, and the Windows SDK REDIST terms:
https://visualstudio.microsoft.com/license-terms/ ;
https://learn.microsoft.com/en-us/visualstudio/productinfo/2022-redistribution-vs ;
https://learn.microsoft.com/en-us/legal/windows-sdk/redist .
The present notice is available offline at the product root and through About;
D2 also presents it before installation. The project LICENSE remains unchanged.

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
- **Assistant integrations.** Ollama and other compatible servers, cloud services,
  optional cloud SDKs, model weights, Jupyter AI and agent runtimes are outside the
  D1/D2 base payload.
- **rpy2.** The in-process R bridge is **GPL-2.0-or-later** and is **not part of this
  product**. It is offered as an optional post-installation component the user may add to this
  installation's own Python runtime. Installing it creates a combined work on the user's
  machine, outside this distribution, and is not covered by PyxCybSim's licence grant. The
  installer never installs it automatically, and neither artifact downloads it. The product
  ships `pip` (§3) so that a user *can* run that installation themselves; shipping the tool is
  not shipping rpy2, and the distinction is the whole point of the boundary.

## 2. Components under copyleft or reciprocal terms

These require more than attribution and are called out individually.

### Qt for Python — PySide6-Essentials and shiboken6

Upstream offers these under `LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only`, at the
recipient's choice, plus a separate commercial Qt option. **PyxCybSim elects LGPL-3.0-only.**

To honour that election, the distribution ships Qt and PySide6 as **discrete, user-replaceable
files** — never fused into a single-file binary. Instructions for substituting your own build
are in `REPLACING-QT.md`.

The Windows release builder selects PySide6 Essentials and shiboken6 6.11.3.
The product includes a selected subset of the reviewed Essentials wheel:
the QtCore, QtGui, QtWidgets, QtSvg and QtTest bindings and shared libraries,
with their selected platform, image, icon and style plugins. QML,
Quick, Designer, Network, Xml and the other unused Qt modules and tools
are removed. `BUILD-PROVENANCE.json` records the selection and each removed
file's original path and hash. The source-compliance package retains the
complete matching Qt sources as a declared superset of the delivered modules.
The distribution includes the upstream LGPL v3 and GPL v3 texts under
`licenses/qt/`. The matching upstream [Qt source release](https://download.qt.io/official_releases/qt/6.11/6.11.3/single/)
and [Qt for Python source release](https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.11.3-src/)
have distinct archive identities. The candidate records its exact wheel and file hashes.
Qt Addons and QtWebEngine are outside this selection.

Copyright © The Qt Company Ltd and the Qt for Python contributors.

### PyFMI — LGPL-3.0-only

PyFMI is retained as an alternative/future FMI backend. It ships as a **discrete, identifiable
and replaceable** component under the same replaceability handling as Qt, and may be
substituted or removed without rebuilding PyxCybSim.

**FMPy is the primary FMI backend currently used by PyxCybSim.**

Copyright © Modelon AB and the PyFMI contributors.

The Python package and data of **PyFMI 2.22.0** come from conda-forge
`win-64`, build `np2py312hb91199c_0`. The release builder recompiles
the matching `.pyd` paths from PyFMI 2.22.0 with the two applicable
Conda recipe changes. The extensions statically link FMI Library 3.0.4
with Expat 2.10.0. `BUILD-PROVENANCE.json` records the original package,
source archives, build recipe and hashes of all rebuilt native files.
The portable layout contains the package files and runs independently
of a Conda installation.

### Assimulo — LGPL-3.0-only

Assimulo is PyFMI's ODE/DAE solver layer and is shipped with it, as **Assimulo 3.6.0** from
conda-forge. It is subject to the same discrete, identifiable and replaceable handling as
PyFMI and Qt.

Copyright © the Assimulo contributors.

The conda-forge Windows build statically incorporates **SuperLU_MT 4.0.1**
in `app/assimulo/lib/radau5ode.cp312-win_amd64.pyd`. Its BSD-3-Clause
copyright notice, conditions and disclaimer accompany the product at
`licenses/assimulo/LICENSE.SuperLU_MT-4.0.1.txt`. Copyright (c) 2003,
The Regents of the University of California, through Lawrence Berkeley
National Laboratory.

### GNU libiconv in lxml — LGPL-2.1-or-later

The selected **lxml 6.1.3** native closure links **GNU libiconv/libcharset**
statically into its parser extensions. The Winlibs source labels its build
**1.17.1**, based on GNU **1.17**; the exact producer revision is recorded
separately from that upstream release. This is GNU libiconv, not
the separately licensed win-iconv implementation. lxml's own BSD metadata
does not replace the terms of that embedded library. libxml2, libxslt/libexslt
and zlib retain their separate notices.

The product keeps the original lxml frontend and five auxiliary extensions;
the reviewed local build replaces the compatible `etree` and `objectify`
pair and the corresponding `includes/libxslt/xsltInternals.h` header.
`app/lxml/NATIVE-BUILD.json` identifies the selected sources, corrections,
static libraries, build configuration and extension hashes. Accompanying
native notices and license texts are under `app/lxml/licenses/`. The matching
source, modifications and build materials are delivered in the exact
candidate's companion source package. See `REPLACING-LXML.md` for rebuilding
GNU libiconv, relinking the pair and substituting the complete Python package
and metadata. The recipient's replacement is loaded through normal Python
imports; no producer signature is required.

The chosen compliance route for statically linked GNU libiconv/libcharset is
**LGPL-2.1 Section 6.a**, as stated in the supplied final licensing opinion.
The companion SOURCE master index maps the complete library/frontend sources,
effective modifications, headers, scripts and qualified recipient relink
mechanism. This statement does not rely on source archives alone.

The complete GNU source archive also contains the iconv command-line program
and documentation under their own GPL terms. These are source materials;
the product does not deliver that command-line program as a binary.
Copyright notices remain with the corresponding upstream source and license
files. The candidate's compliance dossier separates technical source delivery
from any outstanding legal interpretation of redistribution obligations.

### SUNDIALS and FMI Library

The L7 native closure carries **SUNDIALS 7.1.1** and **FMI Library 3.0.4**, both
BSD-3-Clause. The exact Conda build metadata, notices and DLL hashes are recorded
in `BUILD-PROVENANCE.json`. The separate FMI Library DLL is rebuilt from
the reviewed 3.0.4 source with Expat 2.10.0 and the recorded minizip reader
and path-handling patches. The selected FMI/Python closure uses the system
UCRT on Windows 10/11 and retains its selected Visual C++ and OpenMP runtime
libraries as discrete files. The rebuilt MiniRacer DLL separately incorporates
static MSVC/SDK runtime members and LLVM compiler-rt builtins, identified by
the actual link and PDB contribution records. Updating a system redistributable
does not update that static code. Consult the bundled license texts and the
candidate's exact-artifact redistribution dossier for those origins and terms.

**Strictly GPL components are excluded from the artifact.** The SuiteSparse libraries
`libumfpack`, `libspqr`, `librbio` (GPL-2.0-or-later), `libparu` (GPL-3.0-or-later) and
`libcholmod` (a conjunction including GPL-2.0-or-later) are present in the conda-forge
environment but are **not** vendored. GPL components are excluded to preserve PyxCybSim's
intended permissive distribution boundary and avoid introducing strong-copyleft obligations
into the shipped artifact. Their exclusion has also been empirically validated as functionally
safe for the tested PyFMI execution paths: with those libraries absent, PyFMI loads, and an FMU
simulates on both the dense and the sparse CVode linear-solver paths.

## 3. Components under permissive terms

### Offline scientific typesetting

The Windows Workbench math renderer uses **MathJax 4.1.3** (Apache-2.0),
including the direct TeX, LiteDOM, SVG, AMS and boldsymbol code. The locally
adapted bundle and its source inventory live under
`app/gui/pyxcybsim_workbench/resources/mathjax/` in the D1/D2 payload.
That directory includes the Apache license, the upstream MathJax Consortium
copyright notices and the details of the local adaptation.

The bundle includes the **MathJax STIX Two 4.1.3** SVG outline tables. The
table package declares Apache-2.0. The underlying STIX Two glyph outlines
retain **OFL-1.1**, copyright 2001–2021 The STIX Fonts Project Authors.
The bundle is distributed with the upstream OFL text and its attribution.
The geometry comes from the pinned outline package. D1/D2 carry no
separate STIX OpenType or web-font files for this renderer.

**MiniRacer 0.14.1** (ISC, copyright Sqreen and contributors) supplies the
Python frontend. PyxCybSim rebuilds its discrete native DLL with
**V8 15.7.112.43**, revision `307108153d1e35e6e74528ee55f97b0cd59bf182`
(BSD-3-Clause with third-party terms), and **ICU 78.2**, revision
`c670d124c9b6aa92c0b492cf543808300e0e6103` (Unicode-3.0 and accompanying
notices). Three frontend C++ files have the recorded compatibility adaptation;
the Python modules retain their upstream source identity. This DLL and its
ICU data are not the original wheel's native payload. The original frontend
ISC license remains under `.dist-info/licenses/`; the rebuilt native closure's
151 accompanying notice/source-material files are under
`app/py_mini_racer/licenses/` (a conservative superset, not 151 distinct licenses).
`app/py_mini_racer/NATIVE-BUILD.json` identifies sources, patches, build
configuration, toolchain, exact DLL/data and accompanying materials. The
reviewed lock is `packaging/math_native_runtime.json` in the source delivery.
The renderer resource directory also carries the exact V8 and ICU license
texts. D1 records these identities and D2 preserves its bytes. Source delivery,
static support libraries and remaining entitlement interpretations are detailed
in the candidate's companion redistribution dossier.

QtSvg is part of the existing replaceable Qt/PySide6 runtime under the
LGPL-3.0-only distribution option. The renderer requires Qt 6.7 or later.
See [Replacing the Qt libraries](REPLACING-QT.md) for replacement details.

The upstream PySide6 Essentials Windows wheel contains a Mesa/LLVM software
OpenGL fallback. This product excludes `opengl32sw.dll` and uses raster
graphics for Workbench. Mesa/LLVM source and provenance records retained
for earlier candidates are historical materials, not a runtime component
of this selected payload. The unused ICU data file from the original PySide6 wheel
is excluded from the selected Qt payload. The MiniRacer data file is
from the ICU 78.2 build. Its corresponding
text is in `app/gui/pyxcybsim_workbench/resources/mathjax/ICU-LICENSE.txt`.

### OMPython

OMPython 4.1.0 is offered under the recipient's choice of **BSD New (BSD-3-Clause)**,
AGPL v3, or the OSMC Public License (OSMC-PL) 1.8. **PyxCybSim elects BSD-3-Clause.**

Copyright © 1998-present, Open Source Modelica Consortium (OSMC), c/o Linköpings universitet,
Department of Computer and Information Science, SE-58183 Linköping, Sweden.

### FMPy — BSD-2-Clause

Copyright © Dassault Systèmes and the FMPy contributors.

FMPy ships as **exactly 0.3.20**, which is a compatibility constraint rather than a licensing
one: **FMPy 0.3.20 is the currently supported shipped version because it has passed the
PyFMI/FMPy same-process coexistence matrix. Raising this pin requires repeating that matrix,
not merely an import test.** FMPy and PyFMI each carry their own SUNDIALS build, and from
FMPy 0.3.32 the two are confused for each other inside one process.

### Scientific and runtime base dependencies

The base install comprises components under MIT, BSD, Apache-2.0 and PSF-family terms:
NumPy, SciPy, pandas, Matplotlib, Pint, SymPy, joblib, threadpoolctl, Rich, Pydantic and their
transitive dependencies. Each retains its own copyright notice and licence text within its
installed distribution metadata, which ships with the artifact.

Among these, **pywin32** is called out because it is a sizeable native component rather than a
pure-Python one: it is a declared Windows dependency of FMPy and is distributed under the
**Python Software Foundation License**. Copyright © Mark Hammond and contributors.

### Native Assistant and PDF

The Windows payload selects **HTTPX** (BSD-3-Clause) and **IPython** (BSD-3-Clause)
for the shared Assistant transport and its native shell interface. **pypdf**
(BSD-3-Clause) supplies PDF text extraction. **pypdfium2** supplies the local PDF
viewer with a discrete **PDFium** library. The builder selects pypdf 7.1.0 and pypdfium2
5.15.2. The wheel carries the pypdfium2, PDFium and third-party license
notices. The PDFium 8149 source pins ICU 78.2. Its corresponding notice
is supplied at `licenses/pdfium/ICU-78.2-LICENSE.txt`. Keep these texts
with the exact wheel and native-file identities in the release audit.

### pip — MIT

The distributed artifacts carry **pip 26.2.1**, shipped as a *distribution utility* rather than
as something PyxCybSim imports. The embedded CPython provides neither `pip` nor `ensurepip`, so
without it the optional-component instruction in `INSTALL-TOOLCHAINS.md` could not be carried
out at all. Copyright © 2008-present, The pip developers.

Its presence changes no licence position: pip is MIT, and it is a tool the user may choose to
run. In particular **it is not a route by which this product ships rpy2** — see §1. Nothing in
the product invokes pip, and neither artifact downloads or installs anything at install time.

### Embedded Python runtime

The portable and installed artifacts carry a CPython runtime under the **Python Software
Foundation License (`Python-2.0`)**. The builder applies CPython 3.12.16's Windows
embed layout to the verified x86-64 Windows MSVC binaries from Astral's
[20261110 release](https://github.com/astral-sh/python-build-standalone/releases/tag/20261110).
`python/LICENSE.txt` accompanies the runtime. `licenses/python/` contains the upstream
license texts for Python and the bundled open-source native dependencies, including
OpenSSL 3.5.9 (Apache-2.0). The build receipt records the pinned input and generated
runtime identities. The Windows build compiles `pyexpat.pyd` and `_elementtree.pyd`
with the CPython 3.12 backport of Expat 2.10.0 and records each binary and patch hash.
Copyright © Python Software Foundation.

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

## 6. Certificate data and optional components

The D1/D2 payload includes **certifi 2026.10.23** under MPL-2.0. Its
copyright and license text accompany the unchanged certificate package
at `app/certifi-2026.10.23.dist-info/licenses/LICENSE`. pip also carries
its vendored certifi data and accompanying notices under `app/pip/_vendor/`.
Retain those texts and review the applicable source obligations when
modifying MPL-covered files.

The full `jupyter` and `llm` optional dependency graphs are excluded from
the base payload. Separately installed optional components retain their
own license texts, source terms and dependency inventories.
