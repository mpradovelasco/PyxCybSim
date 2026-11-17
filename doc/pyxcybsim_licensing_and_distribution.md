# PyxCybSim Licensing and Open-Source Distribution

## Actualización L7-LC, 17-11-2026

La autoridad jurídica suministrada actual es el
[dictamen consolidado íntegro](legal/LicYDist.md), designado por el autor.
Su [registro de condiciones](legal/rc9_licensing_compliance_decision.md)
conserva las seis decisiones, el ámbito RC9, el emisor declarado y la
separación entre opinión, verificación documental y aceptación/publicación.
No se atribuyen credenciales verificadas al emisor ni se emite otra opinión.

RC10 conserva todos los 656 nativos RC9 y sus 70 distribuciones; cambia
únicamente siete archivos documentales/GUI/metadata. Entrega LICENSE BSD
intacto, avisos Microsoft acotados y salvaguarda LGPL, About offline y aviso
previo en D2. El SOURCE compañero añade índice legible, fuentes/patches,
recetas, headers y relink real de libiconv conforme a Sección 6.a. Los
hashes, inventarios, estados y verificaciones definitivos se conservan en la
[calificación RC10](validation/l7_lc_rc10_qualification.md) y el
[ledger L7](validation/l7_windows_release_qualification.md).

El aviso D2 se observó íntegro; la cancelación interactiva de esa sonda no
quedó confirmada y sigue en el checklist manual del autor. Las opiniones
anteriores de interpretación pendiente se conservan abajo como historia de
R4, no sustituyen el dictamen ahora recibido. **No hay autorización operativa
de publicación**, ni aceptación manual del candidato, ni aprobación de
Code-Readiness en nombre del autor. Cualquier entrega futura debe acompañar
D1/D2 de su SOURCE exacto, sin coste adicional, con sus fuentes y avisos.

## Registro histórico R4 y análisis de distribución

For unpublished L7 Windows candidates, use the
[R4 native source and distribution materials](validation/l7_r4_native_materials.md),
the [R4 candidate qualification](validation/l7_r4_release_qualification.md), and
the maintained [release and servicing procedure](operations/release_candidate_windows.md#mantenimiento-de-los-componentes-distribuidos).
They distinguish native rebuilds from reuse, technical completion from legal
interpretation, and prepared materials from publication. The
[R3 record](validation/l7_r3_native_compliance.md) and the decisions and
investigations below remain historical evidence for their stated scope.

Actualización L7-R4, 17-11-2026: RC9 procede de
`6df098059d2f2d2fdc2871e97f0d18db7f1b30d5`; su dossier compañero
`PyxCybSim-1.2.0-l7-rc9-source-compliance-v2.zip` tiene SHA-256
`f949c88653b15f7ebbffe92dc168ce50a73e2730f9f723761cfadca56f93c51f`.
Incluye 2.174 materiales y dos generaciones idénticas verificadas.
**TECHNICAL LICENSING MATERIALS COMPLETE / LEGAL INTERPRETATION PENDING**:
la correspondencia técnica, fuentes/modificaciones/avisos y reemplazo/relink
están preparados para el candidato exacto. Las seis preguntas Microsoft/LGPL
del [dossier nativo](validation/l7_r4_native_materials.md#entrega-de-fuentes-mantenimiento-y-preguntas-jurídicas)
siguen reservadas al revisor cualificado. Ese estado no concede aprobación
jurídica, derechos de redistribución ni permiso de publicación; el §11 del
roadmap conserva esa puerta separada antes de Code-Readiness colectivo.

**Status:** canonical. Produced by Phase 3 of
[`pyxcybsim_operational_readiness_roadmap.md`](pyxcybsim_operational_readiness_roadmap.md).
Analysis and recommendation only — Phase 3 changed no dependency, packaging metadata, or code.
**Date:** 2026-09-19.
**Scope:** whether the PyxCybSim Workbench can be distributed as open source with commercial
use permitted by third parties; the licence of every component that reaches a distributed
artifact; the recommended project licence; and every obstacle with its alternatives.

> **Not legal advice.** This is an engineering assessment derived from repository contents,
> installed distribution metadata, and upstream project metadata. It is not legal advice, and
> it does not establish that any particular distribution form is compliant. The obligations
> that attach to bundled redistribution — in particular LGPL-3.0 relinking and the terms of
> derived model artifacts — must be confirmed by qualified counsel before public release.
> §8 lists what is explicitly reserved for that review.

---

## 0. Author decisions (2026-09-19)

Phase 3 surfaced four decisions only the author could take, plus one authorization. All are
now taken and recorded here. They discharge the blocking preconditions that held Phase 4.

| # | Decision | Effect |
|---|---|---|
| **A1** | **PyxCybSim is licensed BSD-3-Clause** | Discharges O1. §6's recommendation is adopted |
| **A2** | **CybSim is licensed BSD-3-Clause.** The author confirms sole authorship and copyright ownership of CybSim and authority to license it | Resolves U3 / O5(iii). D4b's default stands: FMU payloads remain in scope |
| **A3** | **The splash image, application icon and the `dark`/`light` themes are original project assets** owned by the author and licensed with the project under BSD-3-Clause | Resolves U4 / O6. The assets are **not** replaced |
| **A4** | **PyFMI is retained** in the distributed bridge set under LGPL-3.0, as a discrete, identifiable and replaceable third-party component | Closes the U1 decision point. D3 unchanged |
| **A5** | **Authorization granted** for narrowly scoped `tools/agent/**` changes needed to make the `preflight_runtime` detection semantics importable, leaving the CLI a thin wrapper | Discharges Phase 4's authorization precondition |

**A2 carries a non-retroactivity condition set by the author.** Licensing CybSim today does
not retroactively clear the FMU that was generated before the grant existed. **Any FMU
distributed by Phase 4 must be regenerated from a CybSim revision that carries the express
BSD-3-Clause grant.** The licensing revision is:

```text
repository  mpradovelasco/CybSim
branch      workingMPV
commit      4955da55448b6703d80d4014e7b0afa7ff4ee936  (4955da5)
date        2026-09-19
author      mpradov
change      add LICENSE (BSD 3-Clause, Copyright (c) 2022-2026 Manuel Prado-Velasco)
```

**A4's scope limit.** Retaining PyFMI does not change PyxCybSim's own BSD-3-Clause licence.
PyFMI remains a third-party LGPL-3.0 component whose licence and attribution must be carried
into the distribution-compliance material, and to which the same replaceability handling as
Qt applies. FMPy remains the **primary FMI backend currently used**; PyFMI is retained
deliberately as an alternative/future backend, not as an oversight.

**A5's scope limit.** The authorization covers only the `preflight_runtime` importability
refactor. It does **not** extend to unrelated cleanup, and specifically **not** to the
`license_audit.py` `bridges`-docstring defect recorded in §2, which remains outstanding.

---

## 1. Evidence classes used in this document

Every determination below is tagged with the class of evidence supporting it. This matters:
the same component can be well evidenced in one artifact and unevidenced in another, and the
distinction is what separates a settled question from an open one.

| Class | Meaning |
|---|---|
| **[REPO]** | Read from this repository's own contents or Git history |
| **[PKG]** | Read from installed distribution metadata in `om_env` (`dist-info`, `conda-meta`, bundled licence files) |
| **[UP]** | Read from the upstream project's own published metadata or licence document |
| **[BUILD]** | Measured from a build artifact produced for this assessment (file counts, sizes, presence or absence of a component) |
| **[RUN]** | Observed by executing the artifact and recording the result (imports, simulations, loaded native modules) |
| **[ENG]** | Engineering interpretation by the author of this document, not a quoted source |
| **[LEGAL]** | Explicitly reserved for qualified legal review; not decided here |

---

## 2. Attached audit evidence

The enumeration was produced by the canonical wrapper, not by an ad-hoc script:

```powershell
conda run --no-capture-output -n om_env python tools/agent/license_audit.py --report notes/agent-runs/2026-09-19/license_audit_report.md
# exit 0; PASS: every enumerated component declares a readable licence
# BLOCKING_UNRESOLVED = 0
```

Report: `notes/agent-runs/2026-09-19/license_audit_report.md` (retained as operational
evidence; regenerate rather than cite indefinitely).

Set-level summary as produced:

| Set | Components | Worst verdict | Unresolved |
|---|---:|---|---:|
| `all` | 185 | STRONG_COPYLEFT | 0 |
| `base` | 32 | PERMISSIVE | 0 |
| `dev` | 19 | PERMISSIVE | 0 |
| `excel` | 2 | PERMISSIVE | 0 |
| `fmi` | 10 | WEAK_COPYLEFT | 0 |
| `gui` | 1 | WEAK_COPYLEFT | 0 |
| `jupyter` | 83 | FILE_COPYLEFT | 0 |
| `llm` | 161 | FILE_COPYLEFT | 0 |
| `om` | 5 | STRONG_COPYLEFT | 0 |
| `r` | 10 | STRONG_COPYLEFT | 0 |

**No drift** from the determinations recorded in §1.3 of the roadmap: every component
classification is unchanged. **[PKG]**

Two properties of the tool must be read alongside its output:

1. **Multi-option licences are reported at their most restrictive option** (roadmap U2). This
   is deliberate: distinguishing `OR` from `AND` in free-text licence bodies is not reliable.
   `OMPython` therefore reads `STRONG_COPYLEFT` even though BSD-3-Clause is one of its
   options. The election is recorded in §4, not inferred by the tool. **[ENG]**
2. **The tool emits no `bridges` set.** Its `dependency_sets_from_pyproject` docstring
   (`tools/agent/license_audit.py:181-182`) states that a synthetic `bridges` set "is added",
   but the function returns only `base` plus the declared extras, and the run produced 10 sets
   with no `bridges` among them. The D3 bridge set in §3 is therefore composed manually from
   the `om`, `fmi`, and `r` sets. This is a **docstring/behaviour defect in a protected
   `tools/agent/` file**; Phase 3 forbids code changes, so it is recorded here and carried to
   §9 as a follow-up. **[REPO]**

---

## 3. Compatibility statement per dependency set

"Redistributable" below means: may be included in the D1 portable artifact and the D2
installer under the recommended project licence, subject to the notice obligations stated.

| Set | Disposition | Basis |
|---|---|---|
| **base** (32 components) | **Redistributable.** No copyleft. Notices retained as a matter of course | All 32 carry MIT / BSD / Apache / PSF-family metadata; `PERMISSIVE`, 0 unresolved **[PKG]** |
| **gui** — PySide6 + Qt | **Redistributable under LGPL-3.0-only**, conditional on the replaceability form of §4 | Wheel `dist-info` METADATA, see §4 **[UP]** |
| **D3 shipped bridges** — OMPython, fmpy, pyfmi | **Redistributable.** OMPython under its BSD-3-Clause option; fmpy BSD-2-Clause; pyfmi LGPL-3.0 with the same replaceability handling as Qt | §4, §5 **[PKG][UP]** |
| **rpy2 family** (`rpy2`, `rpy2-rinterface`, `rpy2-robjects`) | **NOT redistributed.** Optional post-installation component (D4a) | GPL-2.0-or-later **[PKG]** |
| **`om` set remainder** (numpy, psutil, pyparsing, pyzmq) | Redistributable; permissive | **[PKG]** |
| **`fmi` set remainder** (Jinja2, MarkupSafe, attrs, lark, msgpack, numpy, pywin32) | Redistributable; permissive | **[PKG]** |
| **lxml 6.1.3 selected native closure, L7-R4** | The frontend is BSD; embedded GNU libiconv/libcharset has LGPL-2.1-or-later obligations. Technical source/relink materials and legal interpretation must be assessed separately; package metadata alone does not clear this closure. | [Exact native materials](validation/l7_r4_native_materials.md), [replacement procedure and executed component evidence](../REPLACING-LXML.md) **[UP]** |
| **`excel`** (2), **`dev`** (19) | Redistributable if ever bundled; permissive. Not bundled today | **[PKG]** |
| **`jupyter`** (83) | **Not bundled** under D3. If ever bundled: `certifi` MPL-2.0 requires notice retention only | **[PKG]** |
| **`llm`** (161) | **Not bundled** under D3. If ever bundled: `certifi`, `orjson`, `tqdm` MPL-2.0 (notice only); `filelock` Unlicense (public-domain dedication, no obligation) | **[PKG]** |

**The four bridges named by D3 are not a set the tool emits.** Composed manually: OMPython
(from `om`), fmpy and PyFMI (from `fmi`), rpy2 (from `r`, and excluded from shipping by D4a).

---

## 4. The GUI toolkit — O2 and U7, resolved against the artifact that will actually ship

Roadmap U7 required re-auditing PySide6 as **the PyPI wheel D1 vendors**, not the Conda build
the original audit could only reach through `conda-meta`. That concern was well founded: the
installed Conda `PySide6-6.11.2.dist-info` contains only `Metadata-Version`, `Name`, `Version`
— no licence field at all **[PKG]**.

The wheel is different, and it declares its terms. Read from the wheel's own `dist-info`
METADATA via its PEP 658 sidecar, so this is the wheel's metadata, not a project-page summary:

```text
Metadata-Version: 2.4
Name: PySide6
Version: 6.11.2
License: LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only
License-File: LicenseRef-Qt-Commercial.txt
```

**[UP]** The `PySide6` wheel is a 0.6 MB meta-package; the Qt binaries that O2's obligation
actually attaches to live in separate distributions, which were checked individually:

| Distribution | 6.11.2 win_amd64 wheel | Declared licence |
|---|---|---|
| `PySide6` | 0.6 MB (meta) | `LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only` |
| `PySide6-Essentials` | **76.9 MB** | same |
| `PySide6-Addons` | **168.2 MB** | same |
| `shiboken6` | 1.2 MB | same |

**[UP]** All four agree, and all four agree with the Conda build's `conda-meta`
(`LGPL-3.0-only`) **[PKG]**.

**Determination.** The project **elects LGPL-3.0-only**. The GPL options are not taken; the
Qt Commercial option referenced by `License-File` is not taken. **[ENG]**

**What "replaceable" then requires of the Phase 4 layout** — this is the operative consequence
for packaging form, and the reason licensing had to precede packaging **[ENG]**:

1. Qt/PySide6 must ship as **discrete files the end user can substitute** — the
   `PySide6/`, `PySide6-Essentials`-derived, `PySide6-Addons`-derived and `shiboken6/` trees
   remain separate, loadable-by-path libraries.
2. **No single-file fused binary.** If a freeze tool is used at all, `--onedir` semantics only.
3. The artifact ships **`REPLACING-QT.md`**, documenting how a user substitutes their own Qt
   build — the practical discharge of the relinking obligation.
4. The historical Phase 4 selection considered Essentials and Addons. L7 selects
   the exact `PySide6-Essentials` and `shiboken6` 6.11.2 Windows wheels.
   Their actual binary and notice hashes are in the candidate inventory.

L7's exact inventory and corresponding-source obligations are separate gates.
The upstream [Qt source archive](https://download.qt.io/archive/qt/6.11/6.11.2/single/)
and [Qt for Python source tag](https://code.qt.io/cgit/pyside/pyside-setup.git/tag/?h=v6.11.2)
are release inputs for the correspondence review. Upstream links alone do not
establish the distributor's source offer or the binary-to-source correspondence.
See [Qt's published LGPL obligations](https://www.qt.io/development/open-source-lgpl-obligations)
and the [L7 Windows release procedure](operations/release_candidate_windows.md).

---

## 5. Component determinations

### 5.1 O1 — the project has no licence at all

`git ls-files` matches zero `LICENSE`/`COPYING`/`NOTICE` files; `pyproject.toml` declares no
`license`, `license-files`, `classifiers`, `authors`, or `maintainers` **[REPO]**. Absent an
express grant the work is "all rights reserved" by default **[ENG]**. As Phase 3 found it,
this was the first and most basic obstacle: PyxCybSim could not be distributed as open source
at all.

**RESOLVED by author decision A1 (2026-09-19): PyxCybSim is licensed BSD-3-Clause.** Phase 4
materializes this by adding the `LICENSE` file and declaring `license`, `license-files`,
`classifiers` and `authors` in `pyproject.toml`.

### 5.2 O3 / D4a — rpy2, verified still resolved

The three facts D4a's resolution rests on were re-verified against current code **[REPO]**:

| Fact | Status |
|---|---|
| `core/models_r/core.py:67-70` raises a catchable `RPy2UnavailableError("rpy2 is required to use core.models_r.")` | holds |
| `preflight_runtime.check_rpy2()` is a pure `_import_check("rpy2", ...)` | holds |
| `preflight_runtime.check_pknca()` probes via an `Rscript` subprocess (`requireNamespace("PKNCA")`), not rpy2 | holds |

The boundary recorded in roadmap §0 is unchanged: **R and PKNCA *detection* work without
rpy2; PKNCA *computation* does not**, because `pknca_wrapper.py` routes through `RSession`.

**Licence consequence.** Because rpy2 is not shipped, GPL-2.0-or-later terms do not reach the
distributed work. A user who installs rpy2 afterwards creates a combined work **on their own
machine**, outside the project's distribution, imposing no obligation on the project's own
licence **[ENG]**. The distribution must not ship rpy2, must not auto-install it, and must not
present it as covered by the product's own licence grant.

### 5.3 O4 / U1 — PyFMI, exact version now established

Two independent sources agree, and the first is the upstream licence document itself:

- `site-packages/pyfmi/LICENSE`, lines 1-2: *"GNU LESSER GENERAL PUBLIC LICENSE / Version 3,
  29 June 2007"* **[PKG/UP]**
- `conda-meta/pyfmi-2.22.0-np2py312hb91199c_0.json` → `"license": "LGPL-3.0-only"` **[PKG]**

**Determination: PyFMI 2.22.0 is LGPL-3.0-only** — the same family as Qt, so the same
replaceability handling of §4 applies to it if it ships.

**It is not load-bearing.** `pyfmi` has **zero import sites** across `core/`, `gui/`, `tools/`,
`models/`, `scripts/`; `fmpy` has **eight** **[REPO]**, and `FMPyRuntimeBackend` is the primary
FMU backend. fmpy itself is BSD-2-Clause (`License: 'Standard 2-clause BSD'` **[PKG]**,
corroborated by `conda-meta` `"license": "BSD-2-Clause"` **[PKG]**).

**D3 is not reversed. RESOLVED by author decision A4 (2026-09-19): PyFMI is retained**, and
deliberately so — it is kept as an alternative/future FMI backend, not left in by oversight.
FMPy remains the primary backend currently used. Retention obliges Phase 4 to ship PyFMI as a
**discrete, identifiable and replaceable** component with its LGPL-3.0 licence and attribution
carried into the distribution-compliance material, under the same replaceability handling as
Qt (§4). It does not affect PyxCybSim's own BSD-3-Clause licence.

#### 5.3.1 A4 against D1 — the portable-runtime feasibility spike (2026-09-20)

A4 (retain PyFMI) and D1 (portable artifact with no Conda dependency) appeared to conflict.
PyPI has **no Python 3.12 wheel** for PyFMI, and the `PyFMI-2.5.tar.gz` sdist does not build
because its `build-system.requires` omits numpy, so `pip` cannot supply the version the project
actually uses. A bounded spike tested whether conda-forge could serve as a **build-time binary
source** while leaving Conda absent at run time.

**Result: PASS.** Both decisions stand unchanged; neither had to be weakened.

- **Closure.** PyFMI's transitive runtime closure resolved from `conda-meta` to **55 packages /
  8961 files**; after the licence exclusions below, **50 packages**. **[PKG]**
- **Layout.** A scratch runtime was built at `C:/omspike` from the python.org embeddable
  CPython 3.12 plus vendored conda-forge *contents*: **3035 app files, 121 native libraries,
  179 MB**. It contains **no `conda.exe`, no `condabin`, no `conda-meta`, no activation
  scripts** (all verified absent). **[BUILD]**
- **Acceptance.** Run with a **fully cleared child environment** — no `CONDA_PREFIX`, no
  `CONDA_DEFAULT_ENV`, `PATH` reduced to the three Windows system directories — `import pyfmi`
  succeeded at **2.22.0**, the principal runtime modules imported, the licence-clean Ryu2022
  FMU loaded (33 continuous states), and it simulated on both the **dense** and **sparse**
  CVode linear-solver paths. Exit code 0. **[RUN]**
- **Self-containment.** Enumerating the process's loaded modules gave **151**: 116 inside the
  portable layout, 32 Windows system DLLs, 2 from the FMU's own unpacked `binaries/win64`, and
  1 injected by Windows Defender's AMSI provider. **Zero modules resolved from any Conda or
  `om_env` path.** **[RUN]**

**Licence exclusions established by the spike.** PyFMI's conda closure drags in SuiteSparse
components under strictly GPL terms: `libumfpack`, `libspqr`, `librbio` (GPL-2.0-or-later),
`libparu` (GPL-3.0-or-later) and `libcholmod` (a conjunction including GPL-2.0-or-later)
**[PKG]**. They are **excluded from the artifact** to preserve PyxCybSim's intended permissive
distribution boundary and avoid introducing strong-copyleft obligations into the shipped
artifact. The exclusion has also been empirically validated as functionally safe for the tested
PyFMI execution paths, rather than assumed: with those five libraries removed, the full
acceptance test still passes on both solver paths. The retained
copyleft pieces are LGPL (SUNDIALS' KLU/BTF/CXSparse/LDL/SPEX support, MPFR), GMP under its
**LGPL-3.0-or-later** option, and the GCC runtime under its **GCC-exception-3.1**.

**Confirmed against the built artifact (2026-09-20).** The D1 portable artifact was built and
audited on disk: the five GPL libraries are absent, `conda.exe`, `condabin`, `conda-meta` and
activation scripts are absent, rpy2 is absent and no R runtime is bundled **[BUILD]**. Running
it in a cleared environment loaded 250 native modules, of which 196 came from the artifact,
51 from Windows, 2 from the FMU's own unpacked binaries and 1 from Windows Defender — none from
Conda or `om_env` **[RUN]**. One further permissive component is now shipped and recorded in
`THIRD_PARTY_NOTICES.md`: **pywin32** (Python Software Foundation License), a declared Windows
dependency of FMPy.

Two consequences for Phase 4: conda-forge is **approved as the build-time binary source** for
the PyFMI closure, and `packaging/build_portable.py` carries the exclusion list so a build
cannot silently reintroduce a GPL library.

### 5.4 O5 / U3 / D4b — the FMU payload, answered as three separate questions

D4b required the payload's components to be assessed **separately, because only one may be the
obstacle**. That is exactly what the evidence shows.

**(i) The bundled runtime library — NOT an obstacle.**
`binaries/win64/libwinpthread-1.dll` comes from the MinGW-w64 toolchain shipped with the local
OpenModelica install. Its licence document
(`OpenModelica1.28.0-dev-64bit/tools/msys/ucrt64/share/licenses/winpthreads/COPYING`) contains
two grants **[UP]**:

- mingw-w64 project portion — **MIT** ("Permission is hereby granted, free of charge, ... to
  deal in the Software without restriction");
- Lockless Inc. derived portion — **BSD-3-Clause**, whose binary-form clause requires
  reproducing the copyright notice "in the documentation and/or other materials provided with
  the distribution".

Both are permissive and discharged by **notice retention plus attribution** in
`THIRD_PARTY_NOTICES.md`. **[ENG]**

**(ii) The OpenModelica-generated sources and embedded runtime — NOT an obstacle.**
The generated C in the FMU includes OpenModelica Run-Time System headers. Those headers carry
an explicit grant **[UP]** (`include/omc/c/simulation/solver/events.h`,
`include/omc/c/util/real_array.h`):

> *"THIS PROGRAM IS PROVIDED UNDER THE TERMS OF THE BSD NEW LICENSE OR THE AGPL VERSION 3
> LICENSE OR THE OSMC PUBLIC LICENSE (OSMC-PL) VERSION 1.8. ANY USE, REPRODUCTION OR
> DISTRIBUTION OF THIS PROGRAM CONSTITUTES RECIPIENT'S ACCEPTANCE OF THE BSD NEW LICENSE OR
> THE OSMC PUBLIC LICENSE OR THE AGPL VERSION 3, ACCORDING TO RECIPIENTS CHOICE."*

The project **elects the BSD New (BSD-3-Clause) option**, which removes any copyleft
obligation from the embedded runtime code and reduces it to notice retention. **[ENG]**

**(iii) The CybSim Modelica sources — THIS is the obstacle.**
The compiled model and the model-specific generated C derive from CybSim's `.mo` sources. The
CybSim working copy was examined **[REPO]**:

- the Git repository at `CybSim/lib/CybSim` (branch `workingMPV`) contains **zero**
  `LICENSE`/`COPYING`/`NOTICE` files;
- no source file carries an SPDX header, a "licensed under" statement, or a
  "this program is free software" notice;
- `CybSim/package.mo` carries no licence or copyright annotation;
- the only licence-adjacent artifact is `CybSim/GNULicense/`, which sits **outside** the Git
  repository and contains a single saved HTML page,
  `GNUsoftwareFreeSoftwareFoundation.html` (2021). It is an FSF **informational page**, not a
  licence grant: it contains none of the operative clauses of the GPL (zero matches for
  "TERMS AND CONDITIONS FOR COPYING, DISTRIBUTION AND MODIFICATION" or "You may copy and
  distribute verbatim copies").

**Determination as Phase 3 found it: there was no express licence grant on the CybSim Modelica
sources.** **[REPO]** Any artifact derived from them — including the previously shipped
`CybSim_UseCases_Papers_PBPK_frmRyu2022_fullMod.fmu` — therefore carried undeclared terms and
could not be redistributed. **[ENG]**

**RESOLVED by author decision A2 (2026-09-19).** The author confirmed sole authorship and
copyright ownership of CybSim and licensed it **BSD-3-Clause**. The grant is materialized at
`mpradovelasco/CybSim`, branch `workingMPV`, commit **`4955da5`**
(`4955da55448b6703d80d4014e7b0afa7ff4ee936`), which adds a root `LICENSE` file carrying
`Copyright (c) 2022-2026, Manuel Prado-Velasco`. Repository evidence supports the sole-
authorship basis: all 199 tracked files, across commits from 2022-09-22 to 2026-09-15, carry
the single author `mpradov <mpradov@cambriangap.com>` **[REPO]**.

**The grant is not retroactive, by the author's own condition.** A previously generated FMU is
not cleared by a licence that did not exist when it was built. **Any FMU Phase 4 distributes
must be regenerated from commit `4955da5` or a later revision carrying the grant** (§0 A2).
This is D4b's **remedy 2** — regenerate from CybSim sources under declared terms — which
Phase 3 identified as the recommended route. The D4b fallback is **not** triggered.

**Condition satisfied (2026-09-20).** The shipped payload was regenerated from `4955da5` and
its provenance recorded in `models/models_mo/fmu/Ryu2022/PROVENANCE.md`: CybSim revision,
compiler build (`v1.28.0-dev.752+g997b1dbf27.cmake`), the single compiler option required
(`-d=evaluateAllParameters`, with its A/B justification), and the terms of all three embedded
components. The pre-licence payload was replaced, not reused.

**Against D4b's four inclusion-preserving remedies**, evaluated in order **[ENG]**:

| # | Remedy | Verdict |
|---|---|---|
| 1 | Ship the payload with upstream licence texts and attribution | **Sufficient for (i) and (ii); insufficient for (iii)** — there is no upstream text to ship for CybSim |
| 2 | Regenerate the payload from CybSim sources under terms established in Phase 3 | **The recommended route** — becomes available the moment CybSim declares a licence |
| 3 | Exclude only the bundled binary, keep the rest | **Does not help** — (i) was never the obstacle |
| 4 | Build from a toolchain whose redistribution terms are established | **Already true** — the OpenModelica terms are established in (ii); it does not address (iii) |

**The D4b fallback is not yet triggered.** Remedy 2 is live and depends on an author decision,
not on a dead end. The fallback (exclude FMU binaries, generate on demand via
`core/models_mo/export_fmu.py`) should be invoked only if the author declines to license
CybSim, and carries the user-facing cost recorded in D4b: the shipped `Ryu2022` example
disappears, and restoring it requires the OpenModelica toolchain that D3 deliberately excludes
from the distribution.

### 5.5 O6 / U4 — non-code assets

Five tracked assets under `gui/pyxcybsim_workbench/resources/` **[REPO]**:

| Asset | Git provenance | Licence/origin |
|---|---|---|
| `pyxcybsim.ico` | committed `61ef00b`, 2026-06-30, `mpradov` | **not recorded** |
| `splash/CybManwithComputerSystems.png` | committed `f8afcc3`, 2026-06-29, `mpradov` | **not recorded** |
| `styles/dark.qss` | committed `21d10c5`, 2026-07-03, `mpradov` | **not recorded** |
| `styles/light.qss` | tracked | **not recorded** |
| `splash/README.md` | tracked | documents a *mechanism* and the filename `splash.png` — not the file actually shipped |

All were committed by the project author. Phase 3 correctly declined to treat that as a
licence statement: **commit authorship is not proof of original authorship** — an image may
have been sourced, generated, or licensed from elsewhere and committed unchanged. **[ENG]**
The repository had no more to say, so the question was referred to the author.

**RESOLVED by author decision A3 (2026-09-19).** The author states that the splash image, the
application icon, and both `dark` and `light` themes are **original project assets** that he
owns, **licensed with the project under BSD-3-Clause**. They are therefore covered by the
project's own `LICENSE` and need no separate third-party notice. They are **not** replaced:
Phase 3's lack of evidence was an absence of recorded provenance, not evidence of a problem,
and replacing sound assets on that basis would have been the wrong remedy.

The general rule this establishes, recorded so the question does not reopen: **ordinary
project-authored resource files follow the project licence unless repository evidence
establishes otherwise.** `splash/README.md` should be corrected in passing to name the file
actually shipped, but that is documentation hygiene, not a licence matter. No font files are
shipped.

### 5.6 O7 — MPL components, latent

`certifi` (MPL-2.0), `orjson` (`MPL-2.0 AND (Apache-2.0 OR MIT)`), `tqdm` (`MPL-2.0 AND MIT`),
`filelock` (Unlicense) **[PKG]**. MPL-2.0 is file-level copyleft: it does not reach the
combined work and requires notice retention plus source availability for *modified* MPL files.
All appear only in the `jupyter` and `llm` extras, which D3 does not bundle. **Latent, not
active.** If ever bundled, add them to the aggregated notice.

### 5.7 O8 / U5 — freeze and installer tooling

Phase 1 recorded candidates without selecting. Phase 3 clears licences; **Phase 4 selects**.
None of the candidates is installed locally **[REPO]**, so this rests on upstream evidence.

**Freeze candidates:**

| Candidate | Licence | Cleared? |
|---|---|---|
| **No freeze tool** (embedded runtime + `pip --target` + `.cmd` launcher) | *no tool, therefore no terms* | **Yes, by construction** — and it satisfies §4's replaceability requirement structurally **[ENG]** |
| **Briefcase** | **BSD-3-Clause** (GitHub SPDX, `beeware/briefcase`) **[UP]** | **Yes** |
| PyInstaller | **GPL-2.0-or-later with an explicit additional permission**: *"the authors give you unlimited permission to link or embed compiled bootloader..."* (`COPYING.txt`, `pyinstaller/pyinstaller`) **[UP]** | Usable, but the exception's scope should be read against the chosen output form before adoption |
| cx_Freeze | GitHub reports `NOASSERTION`; licence text **not read** | **Not established** |

**Installer candidates:**

| Candidate | Licence | Cleared? |
|---|---|---|
| **Inno Setup** | Custom permissive (`jrsoftware/issrc`, `LICENSE.TXT`): *"Permission is granted to anyone to use this software for any purpose, **including commercial applications**, and to alter and redistribute it"*, subject to notice-retention conditions **[UP]** | **Yes** |
| WiX Toolset | **Microsoft Reciprocal License (MS-RL)** (`wixtoolset/wix`, `LICENSE.TXT`) **[UP]** — file-level reciprocal, governs the tool | Usable; second choice to Inno Setup on obligation surface |
| NSIS | GitHub reports `NOASSERTION`; licence text **not read** | **Not established** |
| MSIX packaging | Not a repository-hosted tool; terms **not established** | **Not established** |

**U5's acceptance criterion is met: at least one freeze tool and one installer tool are
cleared** — "no freeze tool" and Briefcase on the freeze side, Inno Setup on the installer
side. **[ENG]** Note the distinction the phase insisted on: each licence above governs **the
tool**, and none of the cleared options asserts terms over the *installer artifact the project
produces*, which remains the project's own work under the project's own licence. That claim is
flagged **[LEGAL]** for confirmation for whichever tool Phase 4 actually selects.

### 5.8 O9 / U6 — the embedded Python runtime

| Candidate | Licence | Basis |
|---|---|---|
| **Official CPython** (Windows embeddable package; or a copied full install) | **PSF / `Python-2.0`** | `conda-meta` python entry `"license": "Python-2.0"`; `LICENSE_PYTHON.txt` present in the `om_env` prefix **[PKG]**. GitHub reports `NOASSERTION` for `python/cpython` because the PSF licence is non-standard, which is consistent **[UP]** |
| **python-build-standalone** | **MPL-2.0** (GitHub SPDX, `astral-sh/python-build-standalone`) **[UP]** | Governs the build tooling; the produced distributions bundle further components under their own terms |

The PSF licence is permissive and expressly permits redistribution **[ENG]**. Two residuals
are **not** settled and are carried to §8:

1. The Windows embeddable package bundles the **MSVC C runtime** (`vcruntime140.dll`), whose
   redistribution is governed by Microsoft's redistributable terms, not by the PSF licence.
2. If python-build-standalone is chosen, its **bundled component notices** (OpenSSL and
   others) must be enumerated and carried into `THIRD_PARTY_NOTICES.md`.

### 5.9 U2 — OMPython's two licence documents

The installed `ompython-4.0.1.dist-info/licenses/` holds two files that do not offer the same
choice **[PKG]**:

- `LICENSE`: *"THIS PROGRAM IS PROVIDED UNDER THE TERMS OF THE **BSD NEW LICENSE** OR THE GPL
  VERSION 3 LICENSE OR THE OSMC PUBLIC LICENSE (OSMC-PL) VERSION 1.2 ... ACCORDING TO
  RECIPIENTS CHOICE"* — a **three-way** choice including BSD New;
- `COPYING`: the OSMC-PL 1.2 text, whose embedded header offers only *"GPL VERSION 3 LICENSE
  OR THIS OSMC PUBLIC LICENSE (OSMC-PL) VERSION 1.2"* — a **two-way** choice.

**[ENG]** The top-level `LICENSE` file is the grant accompanying the Python distribution, and
`COPYING` is the referenced text of one of the options it lists; reading `COPYING`'s internal
header as narrowing `LICENSE` would make the bundled option text override the grant that
points at it. On that reading the three-way choice governs.

**The project elects BSD-3-Clause for OMPython, recorded here in writing** as U2 requires, to
be reproduced in `THIRD_PARTY_NOTICES.md`. The same election is made for the OpenModelica
runtime code embedded in FMU payloads (§5.4(ii)), where the current toolchain offers BSD New /
AGPL-3 / OSMC-PL **1.8** — a different option set from OMPython's, showing OSMC versions its
terms per component and per release, so each component's own document governs.

Confirming that the three-way reading is correct is **[LEGAL]**.

---

## 6. Recommended licence for PyxCybSim

**Recommendation: a permissive licence for the project's own code — BSD-3-Clause, with MIT
equally acceptable.** **[ENG]**

**Reasoning, tied to the two requirements that drive it:**

1. *Commercial use by third parties must be permitted.* Both BSD-3-Clause and MIT permit it
   without further condition, including proprietary derivative works.
2. *The obligations actually inherited must be compatible.* After D4a removed rpy2 from the
   distribution, the strongest terms reaching a distributed artifact are **LGPL-3.0-only**
   (Qt/PySide6, and PyFMI while it ships). LGPL-3.0 does not impose its terms on the combined
   work provided the library remains replaceable — which §4 makes a binding constraint on the
   Phase 4 packaging form. Every other shipped component is permissive or notice-only.

**Why BSD-3-Clause over MIT as the default suggestion:** its non-endorsement clause prevents
third parties from using the project's or the institution's name to promote derived products,
which is a mild but real benefit for research software carrying an academic affiliation. The
difference is small and the choice is the author's; nothing in this analysis depends on it.

**This recommendation is now unconditional with respect to rpy2.** It was previously contingent
on resolving O3; D4a resolved it. The alternative position — shipping rpy2 and licensing the
whole distribution GPL-2.0-or-later — is withdrawn.

**The FMU-payload condition is now also discharged.** Phase 3 recorded that a permissive
project licence could not grant rights over CybSim-derived content the project did not hold.
Author decision **A2** licensed CybSim BSD-3-Clause at `4955da5`, so the project licence and
the FMU payload now rest on the same permissive basis — provided the payload is regenerated
from that revision, which the grant's non-retroactivity requires.

**Adopted: BSD-3-Clause** (author decision A1, §0).

---

## 7. Distribution-compliance artifacts Phase 4 must produce

| Artifact | Content | Driver |
|---|---|---|
| **`LICENSE`** | The adopted project licence text | O1 |
| **`pyproject.toml` metadata** | `license`, `license-files`, `classifiers`, `authors` — none declared today | O1 |
| **`THIRD_PARTY_NOTICES.md`** | Per-component attribution for every shipped component, including: the **OMPython BSD-3-Clause election** (§5.9); the **OpenModelica runtime BSD New election** (§5.4(ii)); the **Qt/PySide6 LGPL-3.0-only notice** covering `PySide6`, `PySide6-Essentials`, `PySide6-Addons`, `shiboken6`; **PyFMI LGPL-3.0**; **fmpy BSD-2-Clause**; **winpthreads MIT + BSD-3-Clause** (§5.4(i)) if the payload ships; the base set's permissive notices; and the embedded Python runtime's PSF notice plus any bundled-component notices (§5.8) | O2, O5, O9, §3 |
| **`REPLACING-QT.md`** | How the end user substitutes their own Qt/PySide6 build — the practical discharge of the LGPL-3.0 replaceability obligation | O2 |
| **rpy2 post-installation note** | The install command, the R prerequisite, and a plain statement that rpy2 is GPL-2.0-or-later and **not part of the shipped product** | D4a |
| **Written offer** | Only if a selected component's terms require one. None identified among currently cleared components | O2 |

---

## 8. Reserved for qualified legal review

These are judgement calls about obligations, not missing facts. No further repository or
upstream evidence closes them. **[LEGAL]**

1. Whether the directory-based, discrete-library packaging form of §4 satisfies LGPL-3.0-only
   for both the D1 portable artifact and the D2 installer.
2. Whether the D4a post-installation mechanism is sufficient to keep rpy2's GPL-2.0-or-later
   terms off the distributed work — the determination the permissive recommendation depends on.
3. Whether shipping the FMU payload satisfies every embedded component's terms now that
   §5.4(iii) is resolved by A2 — that is, whether the combination of CybSim BSD-3-Clause, the
   OpenModelica runtime's elected BSD New option, and winpthreads MIT + BSD-3-Clause is fully
   discharged by the notices Phase 4 ships. The three components are individually clear; the
   combination in one binary artifact is the reviewable question.
4. Whether OMPython's three-way `LICENSE` choice governs over `COPYING`'s two-way internal
   header (§5.9), and whether the BSD-3-Clause election is correctly documented.
5. Whether the selected freeze and installer tools assert any term over the **artifact they
   produce** (§5.7) — verified for whichever tool Phase 4 actually selects.
6. Whether the MSVC C runtime redistribution terms are satisfied by the chosen Python runtime
   packaging (§5.8).

---

## 9. Status of every unresolved item (roadmap §1.3.1, U1-U7)

| # | Item | Status after Phase 3 | Evidence or what is still missing |
|---|---|---|---|
| **U1** | PyFMI exact LGPL version; whether FMPy moots it | **RESOLVED** | **LGPL-3.0-only**, from `site-packages/pyfmi/LICENSE` ("Version 3, 29 June 2007") and `conda-meta` **[PKG/UP]**. Not load-bearing: 0 import sites vs fmpy's 8 **[REPO]**. D3 not reversed |
| **U2** | OMPython `LICENSE` (3 options) vs `COPYING` (2) | **RESOLVED for the project's purposes** | Both texts read **[PKG]**; three-way reading adopted and **BSD-3-Clause elected in writing** (§5.9). Confirmation of the reading is **[LEGAL]** item 4 |
| **U3** | CybSim Modelica source licence | **RESOLVED by author decision A2** | CybSim licensed **BSD-3-Clause** at `mpradovelasco/CybSim` `workingMPV` **`4955da5`**. Sole-authorship basis corroborated: 199 tracked files, 2022-09-22 to 2026-09-15, single author **[REPO]**. **Condition: FMUs must be regenerated from `4955da5` or later; the grant is not retroactive** |
| **U4** | Splash-image and asset provenance | **RESOLVED by author decision A3** | Splash image, icon and both themes are original project assets owned by the author, licensed with the project under **BSD-3-Clause**. Not replaced. Rule recorded: project-authored resources follow the project licence unless repository evidence says otherwise |
| **U5** | Freeze and installer tooling licences | **RESOLVED (criterion met)** | Freeze: "no freeze tool" cleared structurally; **Briefcase BSD-3-Clause** **[UP]**. Installer: **Inno Setup**, custom permissive, commercial use express **[UP]**. Not established: cx_Freeze, NSIS, MSIX. PyInstaller documented (GPL-2.0+ with bootloader exception) |
| **U6** | Embedded Python runtime licence and provenance | **RESOLVED for the licence; two residuals recorded** | CPython **PSF/`Python-2.0`** **[PKG]**; python-build-standalone **MPL-2.0** **[UP]**. Residuals: MSVC CRT redistribution terms; bundled-component notices if python-build-standalone is chosen (§5.8) |
| **U7** | PySide6 re-audit as the PyPI wheel | **RESOLVED** | Wheel `dist-info` METADATA via PEP 658: `LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only`, identical across `PySide6`, `PySide6-Essentials`, `PySide6-Addons`, `shiboken6` 6.11.2 **[UP]**. The wheel **does** declare a licence, so the "declares nothing" escalation branch did not arise |

**Obstacle status:** O1 open (adopt a licence); **O2 resolved** with a binding packaging
constraint; **O3 resolved** by D4a and re-verified; **O4 resolved**; **O5 resolved for (i) and
(ii), open for (iii) = U3**; **O6 open** (= U4); O7 latent; **O8 resolved**; **O9 resolved**
with two residuals.

**Follow-up not owned by any current phase:** the `bridges`-set docstring/behaviour defect in
`tools/agent/license_audit.py:181-182` (§2). It affected no determination here — the bridge set
was composed manually — but it is a protected-path code defect that should be corrected when
`tools/agent/**` is next authorized for editing.

---

## 10. Author approvals required before Phase 4 — all discharged

All four decisions Phase 3 referred to the author, plus the tooling authorization, were taken
on **2026-09-19** and are recorded in §0.

| Was pending | Now |
|---|---|
| Adopt a project licence (O1) | **A1 — BSD-3-Clause** |
| Licence the CybSim sources, or accept the D4b fallback (U3 / O5(iii)) | **A2 — BSD-3-Clause at `4955da5`**, FMUs regenerated from that revision; fallback not triggered |
| State asset origin and licence (U4) | **A3 — original project assets, BSD-3-Clause with the project**, not replaced |
| Reconsider shipping PyFMI (U1) | **A4 — retained** under LGPL-3.0 as a discrete, replaceable component |
| `tools/agent/**` authorization for the D3 detection refactor | **A5 — granted**, narrowly scoped |

**Phase 4's blocking preconditions are therefore discharged.** What remains open is not a
decision but the standing legal-review list in §8, which is unaffected by these approvals and
should be read before public release.
