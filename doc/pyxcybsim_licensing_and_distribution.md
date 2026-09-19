# PyxCybSim Licensing and Open-Source Distribution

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

## 1. Evidence classes used in this document

Every determination below is tagged with the class of evidence supporting it. This matters:
the same component can be well evidenced in one artifact and unevidenced in another, and the
distinction is what separates a settled question from an open one.

| Class | Meaning |
|---|---|
| **[REPO]** | Read from this repository's own contents or Git history |
| **[PKG]** | Read from installed distribution metadata in `om_env` (`dist-info`, `conda-meta`, bundled licence files) |
| **[UP]** | Read from the upstream project's own published metadata or licence document |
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
| **`fmi` set remainder** (Jinja2, MarkupSafe, attrs, lark, lxml, msgpack, numpy, pywin32) | Redistributable; permissive | **[PKG]** |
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
4. The ~247 MB of Qt binaries (Essentials + Addons) is a **size budget Phase 4 must plan
   for**, and a reason to check whether `PySide6-Essentials` alone suffices, which would both
   shrink the artifact and narrow the obligation surface. Not decided here.

---

## 5. Component determinations

### 5.1 O1 — the project has no licence at all

`git ls-files` matches zero `LICENSE`/`COPYING`/`NOTICE` files; `pyproject.toml` declares no
`license`, `license-files`, `classifiers`, `authors`, or `maintainers` **[REPO]**. Absent an
express grant the work is "all rights reserved" by default **[ENG]**. **This is the first and
most basic obstacle: today PyxCybSim cannot be distributed as open source at all.**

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

**D3 is not reversed here.** PyFMI still ships. But the author may wish to reconsider shipping
an unused LGPL component that adds an obligation surface for no functionality — that is an
explicit Phase 4 task requiring approval, not a Phase 3 decision.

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

**Determination: there is no express licence grant on the CybSim Modelica sources.**
**[REPO]** Therefore any artifact derived from them — including the shipped
`CybSim_UseCases_Papers_PBPK_frmRyu2022_fullMod.fmu` — carries undeclared terms and cannot be
redistributed on the strength of available evidence. **[ENG]**

**This is highly likely to be author-resolvable rather than a third-party negotiation.** The
CybSim working copy is on a personal branch (`workingMPV`) and the roadmap records CybSim as
the author's own separate repository. If the author is the copyright holder, declaring a
licence on CybSim resolves (iii) outright and clears the whole payload. That is the single
most consequential decision this phase surfaces, and it is recorded in §9 as requiring author
action.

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

All were committed by the project author. **Commit authorship is not a licence statement and
not proof of original authorship** — an image may have been sourced, generated, or licensed
from elsewhere and committed unchanged. **[ENG]** The `.qss` files and the `.ico` are plausibly
project-authored, but nothing records it.

**Determination: asset provenance is UNRESOLVED and requires an author statement**, not
further repository search — the repository has no more to say. No font files are shipped.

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

**It is not unconditional with respect to the FMU payload.** §5.4(iii) is unresolved, and a
permissive project licence cannot grant rights over CybSim-derived content the project does not
hold. Until CybSim is licensed, the project licence and the FMU payload must be reasoned about
separately.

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
3. Whether shipping the FMU payload satisfies every embedded component's terms **once
   §5.4(iii) is resolved**; until then the question is moot because the payload is not
   distributable at all.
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
| **U3** | CybSim Modelica source licence | **UNRESOLVED — and it is the live obstacle** | Zero licence files in the `lib/CybSim` Git repo; no SPDX/licence annotation in sources; `CybSim/GNULicense/` is an FSF informational HTML page outside the repo, not a grant **[REPO]**. **Missing: an express licence declaration from the CybSim copyright holder** |
| **U4** | Splash-image and asset provenance | **UNRESOLVED** | All five assets committed by the author, 2026-06/07 **[REPO]**; no origin or licence recorded anywhere; `splash/README.md` documents a different filename. **Missing: an author statement of origin and licence per asset** |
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

## 10. What requires author approval before Phase 4

1. **Adopt a project licence** (O1) — BSD-3-Clause recommended, MIT equally acceptable.
2. **Declare a licence on the CybSim Modelica sources**, or accept the D4b fallback (U3 /
   O5(iii)). This is the single decision that determines whether the FMU payload can ship at
   all, and it is very likely the author's own to make.
3. **State the origin and licence of each asset** under `gui/pyxcybsim_workbench/resources/`
   (U4), or approve replacing or omitting the unestablished ones.
4. **Optionally reconsider shipping PyFMI** (U1) — an unused LGPL component adding obligation
   surface for no functionality. D3 currently ships it; changing that is a Phase 4 task
   requiring approval.

Phase 4 additionally carries the `tools/agent/**` authorization precondition already recorded
in the roadmap for the D3 runtime-detection refactor, which is unrelated to licensing.
