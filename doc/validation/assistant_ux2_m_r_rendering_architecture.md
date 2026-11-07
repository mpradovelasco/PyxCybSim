# UX2-M-R — Scientific rendering architecture qualification

**Proof of concept complete. Author approval required for production integration.**
Recommend MathJax TeX to SVG in a bounded Python worker with an embedded V8
isolate. Validate and rasterize the SVG inside the worker, then reuse F6's
validated PNG transport and native Qt reader.

## Source and scope

| Source | Git object |
|---|---|
| Published main, verified by read-only ls-remote | `d7766fbd9b7efbda5fbc4e756b6536d01c3c22e6` |
| Independently reviewed F6 source and direct experimental base | `65ad10ed28d42bde23de551eebdb4a55c64e4ccb` |
| Corpus frozen before backend selection | `385b4d171ba8447e59a3a72a1abca44303a5c5ff` |
| Experimental code and build pins | `2832288f777dc166863035fedb76305061bd2ffb` |

The experimental branch is `codex/l6-ux2-m-r-architecture` in
`notes/ux2-m-r-architecture`. Inspected repository governance, the LLM roadmap,
the UX2-M, UX2-M-F and F6 reports, the independent Laplace reproduction,
the three Assistant renderer modules, the Workbench delivery and close paths,
the native GUI tests, packaging and third-party notices, and the agent wrappers.
The tracked changes are the two corpus fixtures, the experimental harness and
pins under `tools/agent/ux2_m_r/`, this report and the additive roadmap entry.
Runtime assets, logs and captures remain local operational evidence. Python
package declarations, portable manifests, production UI and scientific code
retain their reviewed source. The source of truth is the original turn Markdown.

## Failure mechanism and reusable layers

| Responsibility | Current implementation and disposition |
|---|---|
| Markdown and delimiter extraction | `assistant_rendering._window_parts` uses original offsets, recognizes math delimiters and leaves inline and fenced code literal. Reuse. Carry the existing inline/display flag to the backend. |
| Interpretation | `assistant_math.parse_equation` splits scalar leaves and grids before MathText. Its three-grid limit rejects the two long Laplace equations. A scalar leaf must balance its own scalable delimiters, so balanced delimiters around grids fail. Scripts immediately following a composite are rejected. Replace this interpreter. |
| Typesetting and layout | The custom compositor aligns grid cells and combines MathText paths under independent scalar and geometry assumptions. Replacing it permits the engine to lay out the entire TeX expression. |
| Image production | Replace the MathText/Agg raster stage with checked SVG geometry and QtSvg rasterization in the child. Preserve RGBA8 PNGs, exact dimensions and inline descent. |
| Child isolation | Reuse the isolated interpreter launch, one active child, OS memory limit, bounded pipes, shared deadline, cancellation and reap logic. |
| Transport and validation | Reuse F6's reply shape, decoded accounting, PNG checks and deferral protocol. An oversized individual image and a valid suffix that needs another batch have separate outcomes. |
| Document and residency | Keep the native QTextDocument, local QImage resources, row recycling and independent encoded LRU. |
| Reader and Copy | Keep source ranges, bidirectional navigation, settled page boundaries, style and session ownership, selection and Copy from the original turn. |

The reviewed renderer produced 18 images for the 22-expression Laplace
fixture. All 17 inline expressions and one of five display blocks rendered.
Four and five matrices hit the structural cap, cross-grid delimiters hit the
scalar balance check, and the impulse subscript hit the composite-script
restriction. These paths fail before raster allocation. The 33-expression
F6 pass exercised a different problem, admission of valid images across
batches. Expanding the grid count alone leaves the grammar failures intact.

## Corpus and comparator

The [corpus manifest](../../tests/fixtures/assistant_math_architecture.json)
contains five original pasted Copy excerpts, the F6 33-expression replay,
the new [Laplace replay](../../tests/fixtures/assistant_laplace_replay.json),
five expressions in mixed Markdown and 29 extended expressions. The extended
cases include six vectors in a single equation, nested scalable grouping,
scripts on complete matrices, a boxed aligned PK system, fractions, integrals,
PBPK and PD notation, a piecewise input and a state-transition integral.
Fenced and inline code are excluded by the production extractor. The 16
negative cases are separate. The 100-expression load repeats original
33-replay expression contents and display modes. Its synthetic document
repackages complete spans with explicit delimiters.

The Laplace replay is reconstructed from the author paste recorded in the
native `65ad10e` reproduction. A targeted search of local Workbench history
under `%LOCALAPPDATA%/PyxCybSim/llm/history/v1` and the known worktree
evidence found no matching saved provider turn. The local reconstruction is
3,898 characters with SHA-256
`97916b1f1d79647a868a565955a5bf264a26edcd5a80d34fbf73ce54ad8a7e77`.
The F6 reconstruction is 3,869 characters with SHA-256
`4908dd33b1049559489788ec83da743ddbe74992bcade3857b7c42913fe06`.
Neither fixture is a transport receipt.

| Candidate | Measured scope | Decision |
|---|---|---|
| MathJax 4.1.3, TeX and SVG | Both V8 hosts produced standalone SVG. The embedded worker accepted all 94 positive cases. All 94 also reached native Qt at DPR 1.25. | **Recommend.** A path-only asset with a bounded QtSvg-to-PNG stage fits the existing native image interface. |
| KaTeX 0.19.1 | The same 94 cases succeeded with strict parsing and HTML plus MathML output. Layout was faster and smaller. | Keep as comparator. It needs an additional layout host for its CSS, fonts and MathML to become equivalent native images. Qt's rich-text subset provides no qualified path for that output. |
| Qt WebEngine | Static deployment review only. Its Chromium helper, resource packs, network/navigation controls and third-party notices would add a separate browser process and packaging surface. | Defer under the WebEngine gate. Isolated SVG generation met the corpus and image-interface needs. |
| Existing MathText compositor | Reference F6. It covers the historical bounded grammar and has good native performance. | Retain as the comparison baseline. An approved replacement should use one deterministic backend per installation. A missing asset or failed expression yields a diagnostic and literal source. No per-expression switch or notation rewrite. |

The direct MathJax API uses LiteDOM and explicit TeX packages. The KaTeX
comparison uses `renderToString`, `strict: 'error'`, throwing errors,
a trust handler that rejects privileged commands, and a fresh macro map.
Only the layout probe sees KaTeX markup. The underlying 140-em rule is
legal syntax and is rejected by the MathJax raster budget. KaTeX HTML was
never projected, so it has no measured raster limit.
[MathJax direct API](https://docs.mathjax.org/en/latest/server/direct.html),
[MathJax SVG options](https://docs.mathjax.org/en/latest/options/output/svg.html),
[KaTeX API](https://katex.org/docs/api.html),
[KaTeX options](https://katex.org/docs/options.html),
[Qt rich-text subset](https://doc.qt.io/qt-6/richtext-html-subset.html),
[Qt WebEngine deployment](https://doc.qt.io/QT-6/qtwebengine-deploying.html),
[Qt WebEngine licensing](https://doc.qt.io/qt-6/qtwebengine-licensing.html)

The portable builder uses a directory of replaceable PySide6 files, and
the Windows installer copies that payload. A WebEngine option would need
to qualify the Chromium helper, resource and locale paths in both forms.
It would add browser-process residency and require an owned profile, an
interceptor that denies resource requests, explicit navigation denial and
separation of provider text from executable markup. Qt and Chromium
redistribution and notice requirements would apply. No WebEngine latency,
memory or installed payload measurements were made under this gate.
[Qt WebEngine request interception](https://doc.qt.io/qt-6/qwebengineurlrequestinterceptor.html),
[Qt WebEngine deployment](https://doc.qt.io/QT-6/qtwebengine-deploying.html),
[Qt WebEngine licensing](https://doc.qt.io/qt-6/qtwebengine-licensing.html)

## Isolated design and limits

The [experimental worker](../../tools/agent/ux2_m_r/worker.py) uses
MiniRacer 0.14.1 with V8 14.4.258.23 and static bundles built with
Node 24.19.0, npm 11.17.0 and esbuild 0.28.2. QJSEngine was also tested
because QtQml and QtSvg are already importable on the host. The Qt host
ran KaTeX after build lowering, but MathJax failed during construction
of its SVG wrappers even with the JIT disabled. The standalone Node
host completed the grouped-vector smoke in roughly 95 ms to load the
bundle and 14 ms to lay it out, with 74.5 MB working set at load. It
would require a runtime executable and a raster integration path.
Embedding V8 puts layout and rasterization in one Python worker.
The native build still uses QtSvg already present in the host Qt stack.
[Qt JavaScript host](https://doc.qt.io/qt-6.11/qtqml-javascript-hostenvironment.html),
[MiniRacer architecture](https://bpcreech.com/PyMiniRacer/architecture/)

- TeX is a string argument to a fixed function. The allowlisted MathJax
  packages are base, AMS and boldsymbol. A capability filter rejects file,
  network, HTML, extension, definition and command-construction primitives.
  The engine has no Python callbacks, DOM, file or network bindings. Static
  bundle hashes are checked, and 39 lazy font chunks resolve within a
  fixed build-time map. The build rejects runtime imports. The child
  receives an allowlisted process environment without provider settings.
- Per expression, the experiment caps input at 2,000 characters, MathJax
  buffer at 4,096 characters, macro and array-template work at 256,
  layout time at 0.75 s, and output at 256 KiB. The V8 heap has a
  144 MiB cap. The Windows Job Object applies the existing 512 MiB
  process cap before renderer initialization. Node is absent from the
  benchmark runtime PATH and the isolated asset directory contains only
  the two prebuilt bundles. The proof exercises absence of host resource
  capabilities and offline assets under ordinary Windows networking.
  A Job Object by itself provides process and resource containment.
- The SVG boundary at the proof-of-concept commit checks
  byte size, rejects XML declarations and DTDs, and rebuilds only local
  SVG viewport, group, path and rectangle geometry. It removes metadata,
  bounds tree depth, nodes, path tokens, coordinates and composed transforms,
  and rejects references, links, scripts, event attributes, arbitrary CSS,
  text fallback and nonfinite geometry. QtSvg runs in Tiny 1.2 mode in
  the child. Image size and 256 KiB individual RGBA cost are checked
  before allocation. The renderer returns PNG with a measured descent.
  Its maintained implementation is now the
  [production SVG boundary](../../gui/pyxcybsim_workbench/widgets/assistant_math_svg.py).
- The F6 host checks a 512 KiB reply ingress, validates the PNG format,
  dimensions, CRC and exact bounded inflate, and admits at most 256 KiB
  decoded per reply. The worker defers a valid image that exceeds the
  remaining batch capacity. The existing page scheduler uses up to
  four children sequentially on one 15-second clock. The 768 KiB page,
  24-row pool and 2 MiB encoded LRU retain their existing ownership.
  The existing background render job owns the exchange. The child has no
  provider interface. The production UI uses the reviewed implementation.

The negative lane rejected 16 TeX or raster cases and 14 invalid SVG
payloads. A valid formula after the negatives rendered. Injected timeout,
cancellation and crash produced their distinct F6 outcomes and the
observed worker processes exited. Current limits intentionally exclude
user macros, external assets, cross-equation references, HTML and style
commands, unsupported packages and missing outline glyphs. Arbitrarily
large individual output remains subject to raster and time bounds.
[MathJax TeX options](https://docs.mathjax.org/en/latest/options/input/tex.html),
[Qt SVG options](https://doc.qt.io/qt-6/qtsvg.html)

## Measurements

The layout lanes used a fresh worker for each batch and repeated its
layout in the same isolate. The 100-formula layout used two launches
of 64 and 36 inputs. The durations are sums across those launches.
IPC wall time includes launch, setup, both passes and exit. Layout output
sizes count emitted markup before any image production.

| Layout | Count | Isolate and bundle setup | First / warm layout | IPC wall | Layout bytes |
|---|---:|---:|---:|---:|---:|
| MathJax | 33 | 102 ms | 59 / 37 ms | 377 ms | 233,377 |
| MathJax | 100 | 204 ms | 159 / 100 ms | 832 ms | 701,757 |
| KaTeX | 33 | 21 ms | 25 / 15 ms | 234 ms | 83,996 |
| KaTeX | 100 | 43 ms | 62 / 42 ms | 490 ms | 252,994 |

The native prototype substitutes the experimental child at the test
boundary and otherwise uses the existing reader, source identities, F6
batching, image resources and clipboard. Times are from one Windows host at
96 logical DPI and 10 pt. Preview timing starts at append. Expansion timing
includes moving between pages where applicable. The launch column excludes
compact preview and reverse navigation.

| Corpus | DPR | Images | Preview | All after expansion | Expanded launches by page | Peak document RGBA |
|---|---:|---:|---:|---:|---|---:|
| Laplace | 1.0 | 22/22 | 0.51 s | 0.98 s | 2 | 458,684 B |
| Laplace | 1.25 | 22/22 | 0.49 s | 1.87 s | 4 | 701,992 B |
| Laplace | 1.5 | 22/22 | 0.91 s | 2.70 s | 4, 2 | 685,920 B |
| F6 replay | 1.0 | 33/33 | 0.50 s | 1.02 s | 2 | 434,828 B |
| F6 replay | 1.25 | 33/33 | 0.92 s | 1.82 s | 4 | 661,372 B |
| F6 replay | 1.5 | 33/33 | 1.36 s | 2.27 s | 4, 1 | 677,124 B |
| Synthetic repeat | 1.25 | 100/100 | 1.82 s | 5.09 s | 4, 4, 3 | 770,932 B |

All five excerpts and the 29 extended expressions also reached native Qt at
DPR 1.25. Mixed Markdown passed at all three DPRs. Original Markdown Copy
matched each input. Reverse paging revisited every source span. It used a
different directional page key and could rerender on return. Scrolling
within an admitted page did not launch more workers. The DPR 1.25 replay's
largest reply was 37,590 B and parent reply validation peaked at 0.65 ms.
First source text in the replay and Laplace lanes appeared within 22 ms.
The largest measured 10 ms Qt heartbeat gap across the listed workloads was
27.5 ms. The largest native worker sample in those workloads was about
148 MiB working set and 135 MiB private commit, including engine and raster
libraries. The earlier F6 DPR 1.25 reference used 470,264 B of decoded
images, two expansion launches, about 1.57 s after expansion and about
61 MiB worker working set. The new font/layout geometry increased decoded
residency and launches on that corpus. This is a cost to qualify on a clean
installed target and a lower-memory host.

The local `ux2mr-captures` directory contains native Light and Dark
transcript grabs and the five rendered Laplace blocks at each DPR. Block 2
shows all five grids, block 4 shows the enclosing paired delimiters and
block 5 shows the script on the complete vector. These are typography
checks. The benchmark does not validate the equations as PK models.

## Runtime, license and approval gate

The recommended MathJax asset is 10,981,013 B uncompressed, about 3.43 MB
gzip. It includes the NewCM SVG outlines and no runtime imports. The Windows
x64 MiniRacer wheel is 15,515,732 B compressed. Its DLL is 29,133,312 B
and ICU data is 10,822,192 B. The principal uncompressed runtime additions
would be about 50.9 MB before packaging overhead. Node, npm, esbuild and
KaTeX are experiment or build inputs. The Conda developer specification
contains Node. The portable Python/PySide6 payload supplies no approved
Node runtime contract. QtSvg Tiny options require Qt 6.7 or later. This
host ran 6.11.2 and the current GUI extra permits 6.6, so an approved
integration must settle the minimum or fail closed on unsupported builds.

MathJax and the pinned NewCM npm package declare Apache-2.0. MathJax
identifies the outlines as derived from New Computer Modern. CTAN lists
GUST Font License and GPL with font exception terms for portions of that
upstream font family. The exact outline provenance, notices and applicable
font terms need a packaging audit before redistribution. MiniRacer is ISC.
The shipped wheel includes V8 and ICU and needs their notices and any other
compiled-component notices from its exact build, plus a security update
policy for the embedded engine. QtSvg remains under the existing
replaceable Qt distribution boundary. KaTeX is MIT and the font build
repository has an MIT license. A browser-based KaTeX product would need
its CSS and font payload and a separate audit of the exact shipped fonts.
[MathJax release](https://github.com/mathjax/MathJax/releases/tag/4.1.3),
[NewCM package](https://www.npmjs.com/package/@mathjax/mathjax-newcm-font),
[Upstream font record](https://ctan.org/pkg/newcomputermodern),
[MiniRacer wheel and license](https://pypi.org/project/mini-racer/0.14.1/),
[V8 license](https://chromium.googlesource.com/v8/v8/+/refs/heads/main/LICENSE),
[ICU license](https://github.com/unicode-org/icu/blob/main/icu4c/LICENSE),
[KaTeX font repository license](https://github.com/KaTeX/katex-fonts/blob/master/LICENSE)

Author approval is required to introduce the embedded V8 wheel, font
bundle and their redistribution obligations. After approval, the first
integration step should qualify the package and asset identity, license
notices, supported Qt and platform matrix, security servicing and
installed offline behavior. Then use a typed batch input carrying original
TeX and display mode, with the existing style, deadline and cancellation
arguments. Reuse F6's reply, progressive paging and Copy ownership. Test
local failure diagnostics, stale results, decoded eviction and real
installed Windows docking, and repeat the adversarial corpus and native
DPR matrix. The experiment does not authorize production changes,
publication or acceptance of the broader UX work.

## Reproduction and receipts

Run from the experimental worktree. `$py` is the absolute path to
`notes/agent-runs/ux2mr-venv/Scripts/python.exe` in that worktree.
The overlay was created with the canonical monitored
`python -m venv --system-site-packages` command and bound with
`tools/agent/install_editable.py --no-deps`. It shares the host Qt
dependencies and keeps its own editable binding. Stage the checked-in
experimental package manifest and lock under `notes/agent-runs/ux2mr-js`
and use two distinct empty workspace-local npm configuration files.

```powershell
conda run --no-capture-output -n om_env $py tools/agent/run_monitored.py --label ux2mr_v8_overlay --hard-timeout 135 -- $py -I -m pip --isolated install --no-cache-dir --index-url https://pypi.org/simple --disable-pip-version-check --only-binary=:all: --no-deps --require-hashes -r tools/agent/ux2_m_r/windows-v8.txt
conda run --no-capture-output -n om_env $py tools/agent/run_monitored.py --label ux2mr_npm_ci --hard-timeout 140 -- $node $npmCli ci --prefix $deps --cache "$deps/npm-cache" --userconfig "$deps/empty.npmrc" --globalconfig "$deps/empty-global.npmrc" --registry https://registry.npmjs.org --ignore-scripts --no-audit --no-fund --no-progress --fetch-retries 1 --fetch-timeout 40000
conda run --no-capture-output -n om_env $py tools/agent/run_monitored.py --label ux2mr_bundle_final --hard-timeout 60 -- $node tools/agent/ux2_m_r/build.mjs notes/agent-runs/ux2mr-js
```

`$node` and `$npmCli` are the absolute paths to the developer Node
executable and its npm CLI script. Copy the two bundle files only to
`notes/agent-runs/ux2mr-offline`. To reproduce a lane, run the following
command with mode `coverage`, `negative`, or `native --dpr 1.25`.
For native DPR 1.0 and 1.5 change the expected DPR and set
`QT_SCALE_FACTOR` to .8 and 1.2 against the 1.25 host. Use Windows QPA.
The harness removes directories containing `node.exe` from its own PATH
after Conda activation and asserts that Node does not resolve.

```powershell
conda run --no-capture-output -n om_env $py tools/agent/run_monitored.py --label ux2mr_native_saved --hard-timeout 115 -- $py -m tools.agent.ux2_m_r.benchmark native --dpr 1.25 --assets notes/agent-runs/ux2mr-offline --output notes/agent-runs/2026-11-07/ux2mr-captures
```

| Lane | Exit and receipt under `notes/agent-runs/2026-11-07/` |
|---|---|
| Overlay and exact isolated imports | 0 each. `ux2mr_create_overlay_131427.log`, `install_editable_131435.log`, `ux2mr_origins_131446.log` |
| Corpus freeze | 0. `ux2mr_corpus_131810.log` |
| Pinned dependency staging and bundle | 0 each. `ux2mr_npm_ci_131639.log`, `ux2mr_v8_overlay_132613.log`, `ux2mr_bundle_final_134610.log` |
| Standalone Node and Qt host diagnostic | 0 each. `ux2mr_node_esm_fonts_132818.log`, `ux2mr_qjs_exact_bundle_134944.log`. The Qt host diagnostic records the MathJax call errors. |
| Layout and fault injection without Node on PATH | 0 each. `ux2mr_coverage_offline_134846.log`, `ux2mr_negative_offline_134854.log` |
| Native DPR 1.0, 1.25 and 1.5 without Node on PATH | 0 each. `ux2mr_native_offline_100_134923.log`, `ux2mr_native_offline_125_134859.log`, `ux2mr_native_offline_150_134930.log` |
| Final saved native harness and changed-file Ruff | 0 each. `ux2mr_native_saved_135022.log`, `ux2mr_ruff_final_135019.log` |
| Unchanged F6 native regression selection | 0, 38 passed and 139 deselected, QSettings unchanged. `pytest_sandbox_tests_gui_test_assistant_progressive_rendering.py_tests_gui_test_assistant_scientific_transcrip_134710.log` |
| Published baseline | 0. `ux2mr_origin_main_134817.log` |
| Shared `om_env` imports from reviewed F6, notes lifecycle | 0 each. `ux2mr_final_env_135705.log`, `ux2mr_notes_lifecycle_135638.log` |

The F6 receipt uses `tools/agent/run_tests.py --scope sandbox --paths` on
the progressive, scientific transcript, matrix, scientific rendering and
UX1 GUI files. It selects the native reader, docking fit, Job Object and
egress, malformed-product, and later-batch failure tests. Each receipt has
the expanded executable, arguments, timeout and exit. Initial prototype
receipts document the Qt language and wrapper errors, the ESM font-loader
correction, SVG no-ink paths, and correction of the benchmark's Windows PID
check. The first offline run removed system Node but still saw Conda Node.
The listed offline runs check the process PATH after activation and record
`node_on_path: null`. POSIX, portable and installed distributions, a live
provider, and physical cross-monitor changes were outside the experiment.

**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**
