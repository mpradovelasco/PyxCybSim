# UX2-M-R — Production MathJax integration qualification

**UX2-M-R — MATHJAX + EMBEDDED V8 ARCHITECTURE AUTHOR APPROVED.**
The [final acceptance record](#author-technical-acceptance-and-source-publication-authorization)
governs the accepted SHA and outstanding gates. The initial integration
qualification and its receipts are retained below.

Para la distribución Windows posterior, la [calificación L7-R4](l7_r4_release_qualification.md)
y sus [materiales nativos](l7_r4_native_materials.md) identifican el reemplazo
autorizado del motor por V8 15.7.112.43 e ICU 78.2 reconstruidos desde fuentes
fijadas. El pin y el lock registrados gobiernan el candidato nuevo; los hashes
y tamaños de la integración inicial conservan su alcance histórico. MathJax,
las geometrías STIX y las primitivas AppContainer mantienen sus contratos.

**Locally implemented and validated. Independent review is next.** The author
selected MathJax 4.1.3 and embedded V8 for the distributed Windows Workbench.
This report qualifies the renderer and its focused payload. L7 owns release
clearance against the final D1 and D2 artifacts.

## Source and scope

| Identity | Git object |
|---|---|
| Published main, checked by read-only ls-remote | `d7766fbd9b7efbda5fbc4e756b6536d01c3c22e6` |
| Independently reviewed F6 ancestor | `65ad10ed28d42bde23de551eebdb4a55c64e4ccb` |
| UX2-M-R proof of concept and direct starting point | `5e8e5a08bb94b6f49ca3a04e0dec9b4856dc3ab5` |
| Offline asset and third-party notices | `307303a73f771fe73e67bb20a10ae05ae1e7e6e1` |
| Production worker and transcript interface | `db4152f7f3c6b74cc1fb677ac9acfd2ff4282c82` |
| D1/D2 preflight tooling and production source tested | `1733c147588c5569fef73f04b5b71f96c2f7c6d3` |
| Test-only native replay qualification | `a419ac234dea6d5cfe2e661af5082a6a9d622feb` |

Integration branch `codex/l6-ux2-m-r-mathjax-v8-integration`, isolated
worktree `notes/ux2-m-r-mathjax-v8-integration`. Read the repository and
operational governance, UX2-M-R architecture report and prototype, F6 reader
and worker, D1 and D2 builders, equivalence and clean-host checks, and
licensing and operational-layer contracts. Production edits are limited to
Assistant presentation, the optional GUI dependency and package-data rules,
D1 staging, and associated tests, notices and documentation. The scientific
and provider layers retain their reviewed sources. The original turn Markdown
continues to own the rendered spans, stored answer and Copy actions.

## Production interface and isolation

- The existing inert Markdown extractor produces `MathExpression(tex, display)`
  with the original input string and the original mode. The transcript sends
  typed pairs through the existing isolated `-I -B` worker entry. It never
  calls MiniRacer, QtSvg or a provider to lay out math in the GUI thread.
- The Windows worker restricts its environment to basic OS/temp variables and
  its own executable and System32 search paths. The 512 MiB Windows Job Object
  process limit and one-process job restriction are in place before Qt or V8
  initialization. MiniRacer creates one private context with a 144 MiB V8 heap
  cap and JIT disabled. Startup checks that WebAssembly and host I/O globals
  are absent and string-based code generation throws. The job enforces process
  and memory limits. Windows network isolation was applied in the guest test.
- Only MathJax base, AMS and boldsymbol packages are registered. Source text
  is bounded to 2,000 characters and 64 nested groups. The input policy rejects
  HTML entities, unsafe directives, macro definition and command construction.
  TeX is passed as a string argument, and MathJax owns notation and grouping.
  The pinned engine limits the internal buffer to 4,096, macro and template
  work to 256, and layout to 0.75 seconds per expression. The Windows asyncio
  wakeup socketpair is local loopback, independently checked by the audit probe.
  No V8 host callbacks expose networking, files or subprocess creation.
- SVG is capped at 256 KiB. The child rebuilds a local viewport/group/path/rect
  subset and checks geometry, finite coordinates, transform composition,
  nodes, depth and path work. It strips original metadata and rejects DTDs,
  scripts, external references, arbitrary CSS, events and host text glyphs. QtSvg Tiny
  mode rasterizes only that reconstructed geometry. The RGBA8 PNG encoder
  emits only the permitted chunks. The parent checks geometry, CRC, inflate
  bounds, row format and ownership before registering a Qt image resource.
- Per-image and per-batch decoded budget is 256 KiB, IPC reply is 512 KiB,
  and a reader page admits 768 KiB. There are at most four sequential worker
  launches within a shared 15-second page deadline. An individually valid
  expression that exceeds the remaining batch quota stays at the next source
  boundary. The transcript keeps the 24-row pool and 2 MiB encoded LRU.
  Cancellation, request identity, style and generation checks retain F6
  ownership. A failed or unavailable renderer exposes literal source and a
  bounded diagnostic. The product has one backend with no MathText fallback.
- Tests covered malformed replies, individually oversized rasters, reaping
  after crash, timeout and cancellation, cancellation in later batches,
  conversation/style ownership, font, theme and DPI changes, narrow/floating
  readers, paging, selection, Copy original Markdown, Copy response and
  code-block Copy. The fake-provider path proved a local display retry uses
  the existing turn and leaves its provider call count unchanged.

Known syntax limits include external assets, user macro definitions, explicit
cross-formula references, unsupported packages and glyphs outside the fixed
outline set. The validated corpus covers scientific notation within the
documented bounds. Excessive input, SVG geometry or raster size falls back
individually, with following valid expressions still eligible.

## Scientific and native evidence

The frozen corpus has 94 positive expressions, including the five original
excerpts, reconstructed F6 and Laplace turns, mixed Markdown and 29 extended
cases. All 94 and eight new expressions produced native Qt resources at DPR
1.25. The reconstructed replies retained their frozen SHA-256 identities.
The Laplace case is reconstructed from pasted Markdown. Its original provider
transport was unavailable. The 100-expression workload uses complete spans
from the frozen replay. Its three reader pages admit all 100 and reverse
paging recovers every span. Scrolling within the admitted page causes no
extra render. Reverse navigation may regenerate a directional page after
eviction. The typography tests preserve mathematical signs, ordering and
grouping. They assess layout rather than scientific validity of the equations.
[Corpus](../../tests/fixtures/assistant_math_architecture.json) ·
[New expressions](../../tests/fixtures/assistant_math_integration.json)

| Workload | Native DPR | Images | Settled preview | All after expansion | Worker launches by expanded page | Peak document RGBA |
|---|---:|---:|---:|---:|---|---:|
| Laplace | 1.0 | 22/22 | 0.42 s | 0.82 s | 2 | 405,956 B |
| Laplace | 1.25 | 22/22 | 0.40 s | 1.22 s | 3 | 621,288 B |
| Laplace | 1.5 | 22/22 | 0.42 s | 1.91 s | 4, 1 | 769,904 B |
| F6 replay | 1.0 | 33/33 | 0.44 s | 0.82 s | 2 | 390,264 B |
| F6 replay | 1.25 | 33/33 | 0.80 s | 1.18 s | 3 | 589,040 B |
| F6 replay | 1.5 | 33/33 | 0.76 s | 1.87 s | 4, 1 | 753,496 B |
| Synthetic repeat | 1.25 | 100/100 | 1.18 s | 3.89 s | 4, 4, 2 | 777,952 B |

Measurements are one Windows host at 96 logical DPI and 10 pt. Preview is
the first settled mathematical projection. First text appeared in 12–24 ms.
The longest sampled 10 ms Qt heartbeat interval in the native corpus was
24.9 ms. Cold initialization was 128 ms including Qt, isolate and bundle.
A first layout in that isolate took 8.0 ms and five warm repeats of the same
formula took 1.38–1.96 ms. Cancellation was 69 ms from the signal through
acknowledgement and observed process exit in one injected live-worker trial.
The negative lane rejected 16 TeX/raster cases and 15 SVG candidates.

The standalone native transcript corpus peaked at about 92 MiB worker working set, 76 MiB worker private
commit, 106 MiB parent working set and 202 MiB simultaneous summed working
sets, including the editable venv launcher. Summed working sets can count
shared pages twice. The proof of concept measured roughly 148 MiB worker
working set and 1.87/1.82/5.09 s on the 22/33/100 workloads. Both runs are
single-host observations. The 144-turn test sampled eight recycled rows,
52,288 B decoded and 29,700 B encoded, then returned to an evicted first
turn and copied its exact Markdown. The 100-expression workload's measured
encoded cache was 384,404 B after reverse paging. The desktop captures under
`notes/agent-runs/ux2mr-int/captures-final/` include Light and Dark, five
Laplace display blocks and the first equation in the F6 “3. Simplifying”
section. Physical monitor changes and installed drag-to-dock are L7/author
checks.

The native Workbench fake-provider fixture also projected all 33 spans and
verified the actual QImages, the Copy action and scroll visibility. At DPR
1.25 the test process sampled about 348 MiB before and 355 MiB after
rendering, with one renderer at a time. Those samples include Workbench
and pytest, and are separate from the simultaneous transcript-harness peaks.

## Runtime and early license compatibility

The runtime is optional for scientific and headless imports. The Windows x64
GUI extra pins `mini-racer==0.14.1` and uses Qt 6.7 or later. The product
bundle is a static package resource, verified in compressed and decoded form.
D1 installs the wheel from a pinned artifact, and the build fails if the
embedded interpreter cannot render the startup probe using only app-local
imports. The two major binary files and compressed bundle total 41.11 MB.
The measured renderer payload including package code and notices is about
41.26 MB unpacked. Node/npm/esbuild are build tools. A locked local-cache
rebuild from a different directory reproduced both the bundle and manifest
hashes.

The compressed asset is 1,158,924 B with SHA-256
`4a517f880e01cb93d7bf38add63dfbdc83626f4f440fdf78d372c036f590a903`.
Its decoded 3,570,201 B JavaScript has SHA-256
`9e12bcc67d95f0dc9d64b53faaeba568520a74a3d4ea719a444c87e339fd24dc`.

| Component and artifact | Terms, evidence and disposition |
|---|---|
| `@mathjax/src@4.1.3` | Registry SHA-512 and acquisition URL in the runtime manifest and npm lock. Uses the direct TeX, LiteDOM, SVG, base, AMS and boldsymbol subset. `MATHJAX-LICENSE.txt` contains Apache-2.0, `NOTICE.txt` records copyright and the local adaptation. Upstream sources and lock support servicing. |
| `@mathjax/mathjax-stix2-font@4.1.3` | Exact tarball and module list in the manifest. It declares Apache-2.0 for its table code. The package definition names `STIXTwoMath-Regular.otf` and the `STIXTwoText` Regular, Bold, Italic and BoldItalic faces. The product carries 25 deferred SVG outline chunks plus the fixed outline tables. No OTF/WOFF or NewCM files enter the asset. Treat the derived outlines under OFL-1.1, retain `STIX-OFL.txt` with upstream copyright and the “TM Math” reserved name, and keep the outlines under the OFL when redistributed. The pinned npm archive identifies the actual shipped geometry. L7 still maps the upstream outline source revision and verifies exact notices. |
| MiniRacer `0.14.1` | Windows wheel `mini_racer-0.14.1-py3-none-win_amd64.whl`, SHA-256 `4abd58c62c9955988dbc0cbf5a798914334fe570d2b192f8890bec20135ab6d1`. The wheel has no Python dependencies. Actual `licenses/LICENSE` and `AUTHORS.md` stay in dist-info. ISC. Source tag points at `95b89887e74103a91747bca45a1e35ff0e1b81c3`. |
| Embedded V8 `14.4.258.23` | `mini_racer.dll`, 29,133,312 B, SHA-256 `9a63534671beffc351e025b8a53b4cfd95c172841b1b8b1cc99b40c9dc706b37`. BSD-3-Clause with third-party terms. Upstream version tag reference `d75d178c137447df1a3e8830eae86b0bd72b9ac6` and its V8, Strongtalk and fdlibm texts are retained. The MiniRacer recipe tracks the 14.4 branch. The wheel metadata does not attest the exact native build commit or every static input. Reconcile the build provenance, notices and security coverage in L7. |
| ICU and Unicode data | `icudtl.dat`, 10,822,192 B, SHA-256 `1cf67874b5a87a8363a86fb3f81e3cbbed54d389062dab8fb52308d5cf8c8612`. Unicode-3.0 and bundled third-party notices. The V8 reference tag's DEPS pins `a86a32e67b8d1384b33f8fa48c83a6079b86f8cd`, used for the retained `ICU-LICENSE.txt`. L7 reconciles the exact wheel build and data notices. |
| QtSvg, Qt/PySide6 and Shiboken | Probe used official PySide6 Essentials and Shiboken 6.11.2 win_amd64 wheels. `Qt6Svg.dll` and `QtSvg.pyd` remain replaceable alongside the existing Qt libraries. The exact wheels declare an LGPL-3.0 option and include a commercial license reference. Preserve the project's LGPL-3.0-only distribution choice, corresponding source availability, license copies and instructions in `REPLACING-QT.md`. L7 checks the native closure and exact official wheel terms including the accompanying Microsoft runtime binaries. |

The asset keeps MathJax as selected and uses STIX Two in place of the proof
of concept's New Computer Modern outlines. The NewCM generator names actual
New Computer Modern source files and an extra MathJax font, while the npm
metadata only identifies the table package as Apache-2.0. NewCM's upstream
family carries separate GUST and GPL-with-font-exception terms. Selecting
the STIX Two outlines keeps that unresolved source chain outside the product
bundle. The bounded code, outlines and discrete native components have no
known fundamental compatibility blocker for the intended BSD-3-Clause
product. The exact-artifact license and servicing gates below remain open.
[NewCM package](https://www.npmjs.com/package/@mathjax/mathjax-newcm-font) ·
[NewCM upstream terms](https://ctan.org/pkg/newcomputermodern) ·
[STIX Two source and OFL](https://github.com/stipub/stixfonts/blob/744a22a4dd626cd14d75728aef34fc8ad7c85db0/OFL.txt) ·
[MiniRacer wheel](https://pypi.org/project/mini-racer/0.14.1/) ·
[MiniRacer V8 build recipe](https://github.com/bpcreech/PyMiniRacer/blob/v0.14.1/builder/v8_build.py) ·
[Qt licensing](https://doc.qt.io/qt-6/licensing.html)

The focused probe's exact PySide6 Essentials and Shiboken wheels have
SHA-256 `c8a29def77032773a30879f7f24415b5395ad08592d147c170824ef4c735dfc1`
and `6ab0eba1c904455df621f9a6df3ca2bb896bab8670572d2bc4e37804ae91f19a`.
Their staged QtSvg DLL and binding hashes are
`1eac8f7415b311a88cb3cb4e25c3098d0e059c24c831fbbb13f43a80f0df06b7`
and `2d128bbd2839aaad93f96d4d0705912065d2dcc20c92cb028f0441979bdb7280`.
The PE dependency probe found Windows system imports in the MiniRacer DLL.
QtSvg imports Qt6Core/Gui, PySide6/Shiboken and Python bindings as applicable,
and Microsoft C/C++ runtime libraries. The Qt wheels carry redistributable
runtime DLLs. The import table covers dynamic dependencies and does not
enumerate static library contributions.

## Focused D1/D2 preflight and mandatory L7 handoff

D1 staging used the canonical CPython 3.12.7 embedded archive, its verified
SHA-256, the normal `._pth` rewrite and `sitecustomize`, a built PyxCybSim
wheel, and exact local Qt and MiniRacer wheels. Its math probe exercised
the real parent/child command. The D2 probe relocated the same tree and
used `verify_payload_equivalence.py` on its checksummed archive. All 2,934
files matched, including the manifest and licenses. The generic installer
already copies the entire accepted tree. Installer contract tests passed.
Corrupt and missing bundle and missing DLL cases preserved original formula
text and reported a controlled local failure. The network-disabled Windows
Sandbox mounted the D1 subset read-only, ran the packaged interpreter
from an unrelated CWD, rendered all 22 reconstructed Laplace formulas,
and reported zero default routes with Node, Conda and the Python launcher
unavailable. This is a focused embedded runtime test. Full Workbench
installation, upgrade, uninstall, mixed runtime closure and author approval
remain formal L7 obligations.

**MathJax + embedded V8 is an approved product dependency and must be included and qualified in both D1 and D2 distributions.**

| ID and severity | L7 owner and required closure |
|---|---|
| UX2MR-L7-01 / P1 release gate | Distribution and licensing. Build final D1, record exact CPython, QtSvg/PySide6/Shiboken, MiniRacer, V8 DLL, ICU, bundle, outlines and notices in the SBOM and build provenance. Verify all wheel and file hashes, native redistributables and the static native dependency closure. The staged hash inventory is `MATH-PROBE.json` and the eventual full builder records `BUILD-PROVENANCE.json`. |
| UX2MR-L7-02 / P1 release gate | Licensing. Reconcile the exact MathJax/STIX Two derived outline source and notices, MiniRacer/ISC, the V8 build and all compiled dependencies, ICU and Microsoft redistributables. Verify the exact Qt wheels, applicable LGPL source access and complete license texts, a user-replaceable QtSvg and matching Qt set, and the contents of `LICENSE`, `THIRD_PARTY_NOTICES.md` and `REPLACING-QT.md`. Run the canonical audit against the actual artifacts. The private Conda overlay audit exited 1 because its inherited PySide6 metadata lacks a readable license; no waiver was recorded. |
| UX2MR-L7-03 / P1 release gate | Security and distribution. Confirm V8 patch provenance and applicability of upstream security advisories to the exact shipped binary, plus MathJax, ICU and QtSvg servicing. Assign a maintainer and define a patch/rebuild/requalification process with pinned wheels, asset hashes and corpus, negative, cancellation and packaging reruns. The 14.4 tag is a version reference. It does not establish current security patch coverage. [V8 servicing evidence](https://chromereleases.googleblog.com/2026/06/long-term-support-channel-update-for.html) |
| UX2MR-L7-04 / P1 release gate | D1/D2 qualification. Exercise the final offline clean-host application with no separate Python, Conda or Node, verify the actual UI and resource origin, and record low-memory and DPI/docking smoke. Build D2 from the checksummed accepted D1 payload, verify byte equivalence against the installed tree and test upgrade/reinstall/uninstall with user state outside the installation. |

## Commands and receipts

Run from the integration root. Prefix the command lines with
`conda run --no-capture-output -n om_env`. Use `$py` as the absolute
private overlay interpreter under `notes/agent-runs/ux2mr-int/venv/Scripts/`.
Create the overlay using `python -m venv --system-site-packages` through
`run_monitored.py`, then run the canonical `install_editable.py`. The
installation with dependency resolution succeeded and shared `om_env`
retains the reviewed F6 binding. Logs below are in
`notes/agent-runs/2026-11-07/` and include expanded arguments, exit codes
and worker import provenance where applicable.

```powershell
# With the exact wheel in the local wheel staging directory
$py -I -m pip --isolated install --no-index --no-deps $miniRacerWheel
$py tools/agent/install_editable.py

# Asset build only. Stage package.json and package-lock.json under $npmStage.
$node $npmCli ci --prefix $npmStage --cache $npmCache --ignore-scripts --no-audit --no-fund
$node tools/agent/ux2_m_r/build.mjs $npmStage --product

# Production corpus and performance. Repeat native with 1.0 and 1.5.
$env:QT_QPA_PLATFORM = 'windows'
$env:QT_SCALE_FACTOR = '1'
$py tools/agent/run_monitored.py --label ux2mri_native_final_125 --hard-timeout 145 -- $py -m tools.agent.ux2_m_r.benchmark native --production --dpr 1.25 --output notes/agent-runs/ux2mr-int/captures-final
# Modes startup and negative use the same wrapper and --production.

$py tools/agent/run_tests.py --scope sandbox --maxfail 8 --timeout 240 --paths tests/gui/test_assistant_matrix_rendering.py tests/gui/test_assistant_scientific_rendering.py tests/gui/test_assistant_scientific_transcript.py tests/gui/test_assistant_progressive_rendering.py
# Native fixture tests also set PYXCYBSIM_S3_QT_PLATFORM=windows and
# PYXCYBSIM_F6_EXPECTED_DPR to the measured scale (host 1.25).
# QT_SCALE_FACTOR=.8, 1, 1.2 for DPR 1.0, 1.25, 1.5 on that host.

$py -I -m pip --isolated wheel --no-index --no-deps --no-build-isolation --wheel-dir $dist .
$py -m tools.agent.ux2_m_r.portable_probe --output $newOutput --wheels $wheelCache --project $projectWheel
pwsh -NoProfile -NonInteractive -File tools/agent/ux2_m_r/windows_sandbox_probe.ps1 -Payload $portablePath -Output $newGuestEvidence
$py tools/agent/license_audit.py --set gui --json --report $licenseReport
```

| Lane | Exit and log |
|---|---|
| Overlay and dependency setup | 0. `ux2mri_overlay_173606.log`, `ux2mri_wheel_download_173642.log`, `ux2mri_wheel_install_173730.log`, `install_editable_175219.log` |
| Build and exact offline rebuild | 0. `ux2mri_npm_ci_174105.log`, `ux2mri_build_asset_174605.log`, `ux2mri_rebuild_offline_deps_180311.log`, `ux2mri_rebuild_offline_bundle_180321.log` |
| Native production DPR 1.25/1.0/1.5 | 0 each. `ux2mri_native_final_125_180705.log`, `ux2mri_native_final_100_180749.log`, `ux2mri_native_final_150_180754.log` |
| Startup, negative, and cancellation | 0. `ux2mri_startup_180805.log`, `ux2mri_negative_180807.log` |
| Offscreen regressions, QSettings unchanged | 0. 129 passed in `pytest_sandbox_tests_gui_test_assistant_matrix_rendering.py_tests_gui_test_assistant_scientific_rendering.py_t_180311.log`. A separate selected lane had 96 passed, one native-docking skip and 88 deselected in `pytest_sandbox_tests_gui_test_workbench_llm_ux1.py_tests_gui_test_workbench_llm_ux2.py_tests_gui_test_assistan_180417.log`. |
| First packaged preflight and Windows Sandbox | 0. `ux2mri_build_wheel_final_180021.log`, `ux2mri_portable_final_180027.log`, `ux2mri_windows_sandbox_180451.log` |
| Committed production wheel, staging and Windows Sandbox | 0 each. `ux2mri_committed_wheel_181022.log`, `ux2mri_committed_portable_181029.log`, `ux2mri_committed_offline_181107.log` |
| PE imports of exact staged native components | 0. `ux2mri_native_imports_181116.log` |
| Optional imports and shared binding | 0. `ux2mri_origins_180847.log`, `ux2mri_shared_env_180850.log` |
| GUI license metadata | 1, inherited PySide6 metadata gap. MiniRacer ISC resolved. `ux2mri_license_inventory_180848.log` |
| Changed Python Ruff | 0. `ux2mri_ruff_final_180702.log` |
| Native Workbench reader and scientific transcript | 0 each, 20 passed per lane at DPR 1.25/1.0/1.5. `pytest_sandbox_tests_gui_test_assistant_progressive_rendering.py_tests_gui_test_assistant_scientific_transcrip_181628.log`, `pytest_sandbox_tests_gui_test_assistant_progressive_rendering.py_tests_gui_test_assistant_scientific_transcrip_181707.log`, `pytest_sandbox_tests_gui_test_assistant_progressive_rendering.py_tests_gui_test_assistant_scientific_transcrip_181913.log` |
| Final synthetic crossing fixture at DPR 1.25/1.0 | 0 each, one passed per lane. `pytest_sandbox_tests_gui_test_assistant_progressive_rendering.py_181959.log`, `pytest_sandbox_tests_gui_test_assistant_progressive_rendering.py_182006.log` |
| Native Windows dock fit | 0, one passed. `pytest_sandbox_tests_gui_test_workbench_llm_ux1.py_182012.log` |
| Lifecycle, native-test Ruff, Git connectivity | 0 each. `ux2mri_notes_181728.log`, `ux2mri_replay_ruff_181731.log`, `ux2mri_git_integrity_181728.log` |

Early receipts recorded a wrong timeout flag in the invocation, an inline
fixture that contained newlines, a rejected V8 flag that suppressed subsequent
arguments, the MiniRacer loopback wakeup socket and the wheel's purelib layout.
The first run with the native fixture flag used an F6 assertion for MathText's
exact pixel dimensions. The updated replay test verifies all native images,
source identities and visibility across the pages the current font needs.
The separate synthetic crossing fixture retains its source-boundary crossing
and uses fewer repeated terms so that it stays inside the individual
256 KiB cap at DPR 1.5.
The validated commands use the corrected timeout option, assert V8 behavior
at startup, reject non-loopback sockets in the audit probe, and install the
hash-verified wheel locally through pip.

## Independent review and author smoke

Review the exact production SHA and resource manifest. Re-run the 22/33/100
native workloads and the no-network payload probe. Inspect SVG validation,
worker caps and cancellation in later batches, raw Copy, cached-resource
ownership, and the D1 wheel and notice inventory. Compare native capture
geometry at the composite matrices, paired delimiters and grouped subscript.
Treat the open release items above as L7 gates.

For author smoke, start the candidate from the private editable overlay or a
separately installed candidate environment. Expand the Laplace reply, inspect
all five display blocks, scroll forward and back in a long response, switch
Light/Dark and float/redock the Assistant. Copy original Markdown and compare
it with the pasted source, then inspect a deliberately unsupported command's
literal fallback. Record the branch, Qt version, effective DPR and test
source. The shared author environment remains on the reviewed F6 worktree.

**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**

## Author technical acceptance and source publication authorization

**UX2-M — AUTHOR TECHNICALLY APPROVED / SOURCE PUBLICATION AUTHORIZED.**

**UX2-M / UX2-M-F / UX2-M-F6 / UX2-M-R — AUTHOR SMOKE PASS.**

On 2026-11-07 the author confirmed the native smoke, including drag-to-dock,
and accepted the technical and functional UX2-M campaign at exact reviewed
SHA `a8c8bf5872e80931df9cc509c83a41e5efeb3815`. The author separately
approved MathJax with embedded V8 for D1 self-contained portable and D2
installed distribution from the accepted D1 payload. The author's manual
smoke and the independent technical evidence are separate records.

### Reviewed lineage and evidence

| Milestone | Exact Git object |
|---|---|
| Published baseline | `d7766fbd9b7efbda5fbc4e756b6536d01c3c22e6` |
| Initial UX2-M qualified implementation | `3748ece9b77fe021ad1e0439582d9d362cf35919` |
| UX2-M independent rendering and worker corrections | `4f4fb054def78a07e0c9dafca3464877c9aa0e3b` |
| UX2-M-F author-smoke remediation submission | `d187e53262417f0635e412ce82fdc8e981e1f5c6` |
| UX2-M-F independent correction | `1afbc18aa053e12eb39318b61eb781ae8dfb5e13` |
| Reviewed F6 budget and page-boundary successor | `65ad10ed28d42bde23de551eebdb4a55c64e4ccb` |
| MathJax/V8 architectural qualification | `5e8e5a08bb94b6f49ca3a04e0dec9b4856dc3ab5` |
| Initial production integration review candidate | `0c4871fe4d869e0a829a12cac4af3b67da882f57` |
| Final independent and author-smoked implementation | `a8c8bf5872e80931df9cc509c83a41e5efeb3815` |

The [UX2-M report](assistant_ux2_m_scientific_rendering.md),
[UX2-M-F report](assistant_ux2_m_f_author_smoke.md),
[F6 report](assistant_ux2_m_f6_progressive_rendering.md) and
[architecture qualification](assistant_ux2_m_r_rendering_architecture.md)
retain their original provenance. The initial independent review reproduced
worker termination during unbounded table expansion and a matrix alignment
change caused by an earlier formula in the same batch. The separate
implementer commit bounds table expansion before allocation, prevents column
definitions from changing a later formula, and tightens SVG viewport and
inherited stroke bounds. The reviewer verified the saved commit with ordinary
formulas and small boundary cases. The original extreme input was outside
the scope of the corrective rerun. The final independent verdict was
**PASS WITH MINOR FINDINGS** after one corrective cycle.

The accepted pipeline sends original TeX and its inline or display mode to
MathJax 4.1.3 in an isolated V8 worker with offline assets. It reconstructs
validated SVG geometry, rasterizes in QtSvg and verifies bounded RGBA8 PNG
transport. The native progressive transcript keeps bounded batches and
page navigation in both directions, cancellation and process reaping,
stale-result rejection and image/cache ownership. Copy original Markdown
and fenced-code copy preserve their source, alongside the native Copy
response action. Existing conversation identity, source selection and
provider authorization retain their contracts.

Native Windows Qt 6.11.2 rendered Laplace 22/22 and F6 33/33 at measured
DPR 1.0, 1.25 and 1.5. At DPR 1.25 it rendered all 94 frozen positive
expressions, eight integration cases, eight reviewer-supplied scientific
formulas and the 100-formula bidirectional replay. Laplace and F6 are
reconstructed from pasted Markdown. This evidence verifies rendering of
those sources. Provider-authorization and delivery checks used test
doubles. Scientific correctness and general real-provider qualification
retain their own evidence gates.

The independent run used `tools/agent/run_monitored.py` for the native
benchmarks and `tools/agent/run_tests.py --scope sandbox` for the focal
GUI cases. The corrected worktree's `notes/agent-runs/2026-11-07/`
contains native receipts `ux2mrr_ind_native_100_191458.log`,
`ux2mrr_ind_native_125_191413.log` and `ux2mrr_ind_native_150_191504.log`.
Each exited 0. The native focal lanes exited 0 with 144, 20 and 20
passing cases at DPR 1.25, 1.0 and 1.5 respectively. Five cases were
deselected in the larger lane. Native programmatic dock fit also passed.
The original report and independent receipts retain the underlying raw
logs and visual captures as local operational evidence.

### Retained findings

- **P3 — Tagged math.** A formula using `\tag` can produce a responsive
  viewport outside the validated SVG geometry subset. It falls back to
  its original TeX.
- **P3 — Dark scrollbar contrast.** The horizontal thumb has limited
  contrast at rest in Dark mode.
- **Separate existing findings.** The historical mixed Qt offscreen issue
  remains unresolved. The [Reasoning-tooltip mismatch](assistant_ux2_m_scientific_rendering.md)
  retains its published-baseline test/contract disposition. The
  `jupyterlab-dash` Windows residue retains its existing environment
  disposition. [F2 maintenance](f2_jupyterlab_dash_maintenance.md) qualified
  its cleanup separately in a disposable environment.
- **Platform qualification.** The declared Qt 6.7 minimum and physical
  multi-monitor DPI transitions remain subject to further qualification.

### Source redistribution disposition

The prepublication audit inspected the complete linear history after the
published baseline. Its only new binary-format Git blobs are the original
and corrected gzip versions of the JavaScript bundle. Both match their
committed manifests and contain the MathJax adaptation notice. The exact
MathJax and STIX Two npm archives match their pinned SHA-512 values. The
repository carries the Apache-2.0 text, adaptation and copyright notices,
and the OFL-1.1 terms and attribution for the derived STIX Two outlines.
The corrected offline rebuild matches the committed bundle and manifest
byte for byte. MiniRacer, V8, ICU and Qt native binaries and wheels enter
payload staging from separate distributions. The Git history carries
their relevant notices and build references.

The tracked-asset check exited 0 in
`ux2m_accept_source_assets_195424.log`. The GUI metadata audit rerun
exited **1** in `ux2m_accept_gui_license_195425.log` because the inherited
PySide6 metadata gap remains. MiniRacer resolved as ISC. The source asset
review found no unresolved violation in the files being published. The
exact Qt redistribution review remains an L7 blocker. No licensing issue
is waived.

### L7 binary distribution gates

The focused D1/D2 preflight verified the same 2,934 files by hash across
the D1 archive and relocated D2 layout. The read-only payload ran with
embedded Python 3.12.7 in a network-disabled Windows Sandbox guest.
The exact corrective evidence is retained in `ux2mrr_ind_inventory_191617.log`
and `ux2mrr_ind_offline_191623.log`, both exit 0.

The worker has verified bounded process and V8 execution, controlled
SVG geometry and validated PNG transport. **OS-level containment of
arbitrary filesystem or network access after a hypothetical native-runtime
compromise is NOT VERIFIED.** The ordinary worker inherits the operating
system token and does not use AppContainer. Compromised native code could
exercise the host access available to that token. The Windows Job Object limits
commit to 512 MiB and allows one active process. The worker uses a 144 MiB
V8 heap limit and the transcript enforces a shared 15-second page deadline.
Offline execution in Windows Sandbox qualifies the staged payload in that
guest. Before binary distribution, L7 must establish
the native-runtime threat model and verify the shipped process boundary
against that model, including filesystem and network access, and resolve
any required containment and residual risk in the release decision.

L7 must produce the exact D1/D2 SBOM, hashes and license inventory, reconcile
the PySide6/Qt license gap and prove corresponding-source access and
library replaceability. Map the shipped V8/ICU build and all native inputs
to source revisions and applicable notices. Verify MathJax/STIX Two outline
provenance and attribution for the final artifacts. Assign a maintainer and
qualify vulnerability monitoring, update, rebuild and regression procedures
for the renderer stack. Prove installed-payload equivalence and clean-host
startup, installer, upgrade and uninstall behavior. Close applicable Qt and
platform checks against the exact product.

### Publication scope

The author authorizes a single atomic, non-forced fast-forward publication
of the documentation-only acceptance successor to `refs/heads/main` and
`refs/heads/codex/l6-ux2-m-accepted` from the verified baseline. Global
L6-UX2 approval, UX3 implementation and L7 binary release retain their
separate gates.

**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**
