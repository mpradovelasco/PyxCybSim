# UX2-M — Scientific mathematics in the Assistant

**Implemented and validated locally. Independent review and author smoke
pending.** The source pin is `3748ece9b77fe021ad1e0439582d9d362cf35919`.

## M1 — Baseline, corpus and renderer decision

The starting object is `d7766fbd9b7efbda5fbc4e756b6536d01c3c22e6`. Fetch
and `ls-remote` agreed with the published GitHub `main`. Both registered
worktrees were clean. The implementation uses the isolated
`notes/ux2-m-implementation` worktree on `codex/l6-ux2-m-scientific-rendering`.

The Assistant presentation layer owns this change. The original Markdown on
each turn is authoritative. Delimiter spans, math layouts, raster images and
Qt documents are derived views. The scientific examples are display inputs.
The amount coordinates, order `Ac, Ap`, transfer directions and units in the
PK fixtures follow `models/models_py/two_comp_depot.modelspec`. The corpus also
includes the author's rate-constant notation and illustrative PD/AUC examples.

[The executable corpus](../../tests/gui/test_assistant_scientific_rendering.py)
records literal input and expected presentation. This inventory distinguishes
the bare MathText parser from the baseline Assistant grammar.

| Corpus | Inputs | Expected UX2-M result | Native MathText 3.11.2 |
|---|---|---|---|
| A | `C_p`, `A_c/V_c`, derivatives, nested fractions, root, Hill response, limit, sum and AUC integral | Scientific glyphs in source order and exact original copy | Scalar paths for each case |
| B | `\mathrm{AUC}_{0-\infty}`, bold/italic/roman, `\text{L h}^{-1}`, `\left…\right`, fixed spaces, long AUC equation | Scalar paths, plus full-size horizontal access for a wide result | Scalar paths. Line breaks between tokens need whitespace normalization |
| B | `\boxed{C_p(t)=\frac{A_c(t)}{V_c}}` | One border enclosing the whole equation | Unsupported |
| C | PK rate matrix, depot row vector, state column vector, rate-matrix equation | Delimiters and source order preserved. Matrix and vector remain on the same mathematical axis | Environments unsupported. Baseline composes standalone `bmatrix` |
| D | Author's two differential equations and boxed PK system | Shared alignment marker, ordered rows and one outer border for the boxed system | Unsupported |
| E | Inline and display delimiters, headings, lists, inline table math, Python/Modelica/LaTeX fences and multi-backtick literals | Math in prose and inline table cells. Inert code and markup | Assistant responsibility |
| E | Escapes, unclosed/malformed notation, unknown commands/environments, script/link/resource probes | Literal original with diagnostic details for closed expressions that fail | Assistant responsibility |

The operative environment is `C:\DesarrolloyDatos\Areas\Working\Python\om_env`
with Matplotlib **3.11.2** and PySide6 **6.11.2**. Isolated Python resolved
`core` and the renderer into this worktree. The Windows parser probe observed
native glyphs for `\dfrac`, `\operatorname` and `\boldsymbol`. It rejected
`\tfrac`. An unsupported Unicode character produced the currency dummy
glyph, which the Assistant must treat as a rendering failure. The Qt probe
observed DPR 1.0 and a horizontal scrollbar range for an oversized image.
See the [MathText reference](https://matplotlib.org/3.11.2/users/explain/text/mathtext.html)
and the [Qt inline image layout](https://github.com/qt/qtbase/blob/v6.11.2/src/gui/text/qtextdocumentlayout.cpp#L3557).

**Decision.** Keep the existing isolated, non-TeX MathText worker. Normalize
inter-token line breaks inside each scalar component while preserving the
original source for display fallback and copy. Extend only the allowlist of
directly supported scientific symbols and fixed spaces. Compose one optional
outer box, small matrix/vector grids and a small aligned system from bounded
MathText paths. Alignment uses the supplied `&` column boundary. The grammar
excludes nested environments, repeated boxes, macros, arbitrary spacing or
sizing, row directives, AMS alignment variants and file or execution commands.
It keeps the existing expression, image, worker and residency budgets and
applies glyph/path budgets across each composed expression.

### M1 receipts

All wrapper commands use `conda run --no-capture-output -n om_env python`
from the implementation worktree. Logs are under `notes/agent-runs/2026-11-06/`.
The restricted token produced a Windows DLL relocation error starting Conda.
Managed escalation ran the existing commands.

| Command following the prefix | Exit | Log |
|---|---:|---|
| `tools/agent/install_editable.py --no-deps` | 0 | `install_editable_142306.log` |
| `tools/agent/run_monitored.py --label ux2_m_imports --hard-timeout 90 -- python -I -c …` | 0 | `ux2_m_imports_142422.log` contains the exact import command |
| `tools/agent/run_monitored.py --label ux2_m_env_initial --hard-timeout 120 -- python tools/agent/env_check.py --require llm` | 0 | `ux2_m_env_initial_142421.log` |
| `tools/agent/run_monitored.py --label ux2_m_capability_probe --hard-timeout 90 -- python tools/agent/_ux2_m_probe.py` | 0 | `ux2_m_capability_probe_142814.log`. The probe source is retained beside the log |
| `tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_assistant_scientific_rendering.py tests/gui/test_assistant_matrix_rendering.py --timeout 120 -- -p no:cacheprovider` | 0 | `pytest_sandbox_tests_gui_test_assistant_scientific_rendering.py_tests_gui_test_assistant_matrix_rendering.py_142814.log`, 16 passed |

## M2 — Scientific layout

M1 is `54f5bf13bc5d1328f808a3b8ffd1207170aa115f`. The worker validates
scalar commands, control symbols and group depth, then measures MathText
paths in typographic points. An expression can contain scalar parts and up
to three adjacent or scalar-separated `bmatrix` / `pmatrix` grids. Each
rectangular grid has 1–6 rows and 1–6 columns with nonempty scalar cells.
Cells in a row share a baseline. Column centers and the vertical mathematical
axis govern placement, with stroked brackets or curved parentheses.

`aligned` is one standalone grid of 1–6 rows. Each row has exactly one
top-level `&` and two nonempty scalar parts. The left column is right
aligned and the right column starts at a shared position. A typical
`&=` therefore aligns the equals signs. Source order and content of
both columns are kept. `\boxed{...}` wraps the complete scalar, matrix
expression or aligned grid in one thin rectangle with a fixed em inset.
The worker passes the scalar leaves to MathText and draws the enclosing
geometry with Agg paths. It returns PNGs and a baseline measurement.

Limits are 2,000 source characters, eight brace levels and eight paired
delimiter levels, 48 scalar leaves per composed expression, 2,000 glyphs
and rules, and 200,000 path vertices. Dimensions are bounded to 2,048 pixels
per axis and 1,048,576 pixels per image, with a tighter **256 KiB aggregate
decoded RGBA** allowance per render window. The worker uses the existing
512 MiB OS limit and a 15-second parent deadline. It starts with isolated
Python imports and retains `usetex=False` and explicit cancellation. A
MathText dummy glyph produces `math_unsupported_glyph` and original notation.

The same two test paths as M1, with `--timeout 160 --maxfail 4`, exited 0.
See `pytest_sandbox_tests_gui_test_assistant_scientific_rendering.py_tests_gui_test_assistant_matrix_rendering.py_143534.log`
for real renderer outcomes, alignment/box raster assertions and the
unchanged QSettings guard.

## M3 — Conversation projection

M2 is `1d557850b3c3b9fad048bafd20b2bcc6183ab58e`. The transcript uses a
linear delimiter scan with escape parity and distinct single/double dollar
runs. Fenced code and paired inline backticks take precedence. Bounded
reader windows use the original Markdown to identify code and math across
the window edges. Spans cut by a window boundary appear as text. Headings,
lists and tables support inline math, and display blocks between paragraphs
are centered. Math that exceeds the expression bound leaves adjacent valid
formulas eligible for rendering.

Qt lays out inline rasters with the worker's measured baseline and the
effective text surface font. Math glyphs use the worker's fixed DejaVu Sans
math font at the effective Qt point size. The cache key distinguishes the
actual foreground, background, font, logical DPI and measured DPR. Style
changes cancel old work and clear stale cached images. Row eviction, clear,
and rebinding release decoded rasters. The 24-row and 24-result caps remain.

The message's native horizontal scrollbar shows a wide result at its
original display size. A cue appears for overflow. Arrow keys work on the
focused scrollbar, and Shift+wheel can scroll the message horizontally.
Measurement reserves space for the effective Qt frame and scrollbar. A
compact math preview can use up to twelve text lines before **Show more**
opens the bounded reader. Selection within a visible window survives
ordinary width changes. Copy response preserves literal code and math,
Copy original Markdown returns the complete source, and code-block copy
uses the frozen fence body. Copy menus retain the source captured when
opened, including across nested UI events and row reuse.

Failures show literal notation in place. **Display details** exposes the
diagnostic codes and offers a local retry. Manual cancellation retains the
existing pause/resume action. The stored conversation and provider request
state are independent of the projection.

| M3 validation | Exit | Receipt |
|---|---:|---|
| Native Windows transcript, polish, and bounded reader, measured DPR 1.0 | 0 | `pytest_sandbox_tests_gui_test_assistant_scientific_transcript.py_tests_gui_test_workbench_assistant_polish.py__145344.log`, 30 passed |
| Native Windows scientific transcript, measured DPR 1.5 | 0 | `pytest_sandbox_tests_gui_test_assistant_scientific_transcript.py_145412.log`, 6 passed |
| Dedicated offscreen chat regressions before final viewport adjustments | 0 | `pytest_sandbox_tests_gui_test_workbench_llm_chat.py_144727.log`, 36 passed |

Development receipts `…144500.log` and `…144730.log` (exit 1) exposed a
compact preview overflow and a two-pixel horizontal range caused by the
styled frame width. `…144814.log` (exit 1) verified the corrected viewport
geometry and exposed Qt's default inverted horizontal key direction.
The final captures use the corrected measurement and keyboard direction.
The first Ruff run `ux2_m_ruff_initial_144500.log` found import ordering and
a missing explicit `zip` policy in test code. These were corrected.

## M4 — Qualification and review handoff

| Increment | Local commit |
|---|---|
| M1 — Corpus and architecture | `54f5bf13bc5d1328f808a3b8ffd1207170aa115f` |
| M2 — Bounded math composition | `1d557850b3c3b9fad048bafd20b2bcc6183ab58e` |
| M3 — Native conversation presentation | `0ce83983c614edb4c4570f9df747bdb9c47526c2` |
| M4 — Worker and delivery qualification | `3748ece9b77fe021ad1e0439582d9d362cf35919` |

The isolated worker starts from its installed module directory and excludes
project and `PYTHONPATH` module shadowing. The process uses installed
Matplotlib and font resources. The native audit probe exercised an allowed
boxed system and refused file input, remote asset and shell commands. It
observed no selected-file open, subprocess launch or socket connection from
those inputs. The Windows Job Object admitted a 4 KiB commit and denied an
allocation exceeding its 512 MiB process limit. Real child termination and
reaping were exercised both on cancellation and on a shortened test deadline.
The production worker deadline is 15 seconds. POSIX address-space enforcement
is retained and was outside the native Windows run.

The GUI accepts local image resources under generated keys. Qt resource
loaders return no external assets and links open an inspection dialog.
The HTML/Markdown regression probes scripts, remote images and file links.
The failure/retry case sent one explicitly requested fake generation and
kept the same conversation through original-text fallback, Copy, resize
and successful real local math retry. The long-reader and chat tests exercise
scrolling, row reuse, frozen Copy, cancellation and stale style/session
deliveries. Provider policy remains in the existing request coordinator.

### Saved-file validation

Use `conda run --no-capture-output -n om_env python` from the implementation
worktree. The following commands use `tools/agent/run_tests.py --scope sandbox
--paths`, followed by the listed paths under `tests/gui/` and the listed
options. Each command ends with `-- -p no:cacheprovider`, with any shown
`-k` filter after `--`. The native runs set both `QT_QPA_PLATFORM` and
`PYXCYBSIM_S3_QT_PLATFORM` to `windows`, with `QT_SCALE_FACTOR` set to `1`
or `1.5`. Qt measured the effective DPR. The two dedicated offscreen suites
use their existing offscreen fixture. All listed QSettings guards passed.

| Run | Test paths under `tests/gui/` | Wrapper options and pytest filter | Exit / outcome | Log under `notes/agent-runs/2026-11-06/` |
|---|---|---|---|---|
| Worker and corpus | `test_assistant_scientific_rendering.py test_assistant_matrix_rendering.py` | `--timeout 180 --maxfail 4` | 0 / 64 passed | `pytest_sandbox_tests_gui_test_assistant_scientific_rendering.py_tests_gui_test_assistant_matrix_rendering.py_150229.log` |
| Native DPR 1.0 | `test_assistant_scientific_transcript.py test_workbench_assistant_polish.py test_assistant_long_reader.py test_workbench_context_continuity.py` | `--timeout 190 --maxfail 4` | 0 / 82 passed | `pytest_sandbox_tests_gui_test_assistant_scientific_transcript.py_tests_gui_test_workbench_assistant_polish.py__150626.log` |
| Native DPR 1.5 | `test_assistant_scientific_transcript.py` | `--timeout 120 --maxfail 3` | 0 / 8 passed | `pytest_sandbox_tests_gui_test_assistant_scientific_transcript.py_150229.log` |
| Offscreen chat | `test_workbench_llm_chat.py` | `--timeout 160 --maxfail 4` | 0 / 36 passed | `pytest_sandbox_tests_gui_test_workbench_llm_chat.py_150227.log` |
| Offscreen UX2, full file | `test_workbench_llm_ux2.py` | `--timeout 180 --maxfail 4` | 1 / 62 passed, 1 failed on the Reasoning tooltip | `pytest_sandbox_tests_gui_test_workbench_llm_ux2.py_150411.log` |
| Offscreen UX2, scoped rerun | `test_workbench_llm_ux2.py` | `--timeout 180 --maxfail 4 -- -k 'not test_model_selector_uses_whole_compatible_profile_without_discovery'` | 0 / 62 passed, 1 deselected | `pytest_sandbox_tests_gui_test_workbench_llm_ux2.py_150627.log` |
| Workbench import boundary | `test_workbench_import_smoke.py` | `--timeout 90 --maxfail 4 -- -k 'non_qt_services_import or gui_shell_modules_import or help_does_not_import or services_package_import'` | 0 / 4 passed, 28 deselected | `pytest_sandbox_tests_gui_test_workbench_import_smoke.py_150411.log` |

The two native runs overlap. The real MathText tests validate presentation
and the provider integration uses synthetic responses. The first M4 native
run at `150019.log` also passed 82 tests before the command table was expressed
as an equivalent set literal. Ruff caught that literal-style issue in
`ux2_m_ruff_150017.log`, exit 1.

Each static command below uses the same Conda prefix and
`tools/agent/run_monitored.py --label <label> --hard-timeout <seconds> --`.
The exact expanded command is in each receipt.

| Label / timeout | Monitored command | Exit / outcome | Log |
|---|---|---|---|
| `ux2_m_ruff_final` / 90 s | `python tools/agent/check_changed_ruff.py --base d7766fbd9b7efbda5fbc4e756b6536d01c3c22e6 <all changed Python paths>` | 0 / zero new diagnostics | `ux2_m_ruff_final_150229.log` |
| `ux2_m_env_candidate` / 120 s | `python tools/agent/env_check.py --require llm` | 0 / zero required failures | `ux2_m_env_candidate_150411.log` |
| `ux2_m_candidate_origins` / 90 s | `python -I -c <interpreter and import-origin check>` | 0 / candidate `core` and Assistant renderer | `ux2_m_candidate_origins_150627.log` |
| `ux2_m_pip_check` / 100 s | `python -m pip check` | 1 / `jupyterlab-dash 0.1.0a3 is not supported on this platform` | `ux2_m_pip_check_150411.log` |
| `ux2_m_git_integrity` / 180 s | `git fsck --full --no-dangling` | 0 | `ux2_m_git_integrity_150626.log` |
| `ux2_m_lifecycle` / 100 s | `python tools/agent/check_notes_lifecycle.py` | 0 | `ux2_m_lifecycle_151246.log` |
| `ux2_m_remote_verification` / 75 s | `git -c http.lowSpeedLimit=1000 -c http.lowSpeedTime=30 ls-remote --exit-code origin refs/heads/main refs/heads/codex/l6-ux2-m-scientific-rendering` | 0 / published main remains at the starting object | `ux2_m_remote_verification_151250.log` |

The initial `git fetch --no-tags origin main` and
`git ls-remote --exit-code origin refs/heads/main` exited 0 and returned the
same baseline object. `git merge-base --is-ancestor <baseline> <source-pin>`
and `git diff --check <baseline>` exited 0. The closeout commit changes
only this report and the roadmap above the tested source pin.
The local handoff and raw captures remain operational notes.

### Published-baseline comparison and operative environment

After qualifying the candidate, the original main checkout's editable install
was restored with `tools/agent/install_editable.py --no-deps`, exit 0.
The restored `python -I` import check resolves `core` and the Assistant
renderer to that checkout and reports the same Python, Matplotlib and
PySide6 versions. Commands use the same Conda prefix, now from the original
main worktree. The receipts below are in **that worktree's**
`notes/agent-runs/2026-11-06/`.

| Command following the Conda prefix | Exit / outcome | Main log |
|---|---|---|
| `tools/agent/install_editable.py --no-deps` | 0 / restored original checkout | `install_editable_150918.log` |
| `tools/agent/run_monitored.py --label ux2_m_restored_main_origins --hard-timeout 90 -- python -I -c <interpreter and import-origin check>` | 0 / exact command and origins in receipt | `ux2_m_restored_main_origins_151132.log` |
| `tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_ux2.py --timeout 100 --maxfail 1 -- -k test_model_selector_uses_whole_compatible_profile_without_discovery -p no:cacheprovider` | 1 / same tooltip assertion, 62 deselected | `pytest_sandbox_tests_gui_test_workbench_llm_ux2.py_151139.log` |
| `tools/agent/run_monitored.py --label ux2_m_main_pip_check --hard-timeout 100 -- python -m pip check` | 1 / same `jupyterlab-dash 0.1.0a3` platform diagnostic | `ux2_m_main_pip_check_151139.log` |

The published Reasoning-tooltip test expects the selected model in the
Context-budget tooltip. The route detail reports that model on both
checkouts. This is a baseline test/contract mismatch, separately retained
from the 62 passing UX2 cases. The Dash package diagnostic is a baseline
environment issue. Both are outside the rendering change. The candidate
environment check passed its required imports. Reinstall the candidate
editable package before reproducing the isolated worker from this worktree.

### Native visual evidence

The native tests recorded logical DPI 96 and browser widths of 417/768
logical pixels at DPR 1.0 and 419/768 at DPR 1.5. Each run covers Light and
Dark, docked and floating, with narrow and wide viewports. The raw
`QWidget.grab()` PNGs stay in the dated operational log directory. The
`UX2M_CAPTURE` entries give the full matrix and exact paths. The images
below were inspected directly. The narrow message offers keyboard scroll
to both ends without scaling the formula, and the boxed system keeps its
shared equals column and full border.

| Capture under `notes/agent-runs/2026-11-06/pytest-temp/` | SHA-256 |
|---|---|
| `pytest-o8bm999_/test_native_scientific_convers0/ux2-m-light-False-820.png`, Light docked wide, DPR 1.0 | `76c69cafe232bcfe4acaef5d7eedd98400035619c024232ff33686898284794b` |
| `pytest-g7giw1xq/test_native_scientific_convers3/ux2-m-dark-True-425.png`, Dark floating narrow, DPR 1.5 | `608bca757be9e8426b02d5a5c7dd2be0a6fbe31626ca4b59febee8436b03cb4a` |
| `pytest-g7giw1xq/test_native_scientific_convers3/ux2-m-dark-True-narrow-right.png`, same message at the right edge | `9d57f9d03d0e9d317b74cfe04abd4e486b13ada714704961ca98ebf43df29819` |

### Supported notation and edges

| Family | Supported forms | Text fallback cases |
|---|---|---|
| Delimiters | Unescaped `$…$` and `\(…\)` on one line, `$$…$$` and `\[…\]` across lines | Unmatched spans stay literal. Longer dollar runs stay literal. Use a separator between adjacent single-dollar formulas |
| Scalar MathText | Fractions including `\dfrac`, roots, Greek symbols, superscripts, multi-character indices, sums, integrals, limits, differentials, operators and comparison signs | Unknown or malformed commands, missing glyphs, `\tfrac` in the qualified backend, arbitrary sizing or spacing |
| Scientific labels | `\mathrm`, `\mathit`, `\mathbf`, `\boldsymbol`, `\text`, `\operatorname`, fixed spaces and paired `\left` / `\right` | Package-defined units and macros such as `\si`, custom fonts and executable directives |
| Grids and box | `bmatrix`, `pmatrix`, row/column vectors, short matrix equations, standalone `aligned` with one marker per row, one optional outer `\boxed` | Nested grids/boxes, composite subscripts or enclosing stretchy delimiters, empty/ragged rows, multiple alignment columns, `cases`, `array`, `align`, `alignedat`, tags and row spacing directives |
| Mixed conversation | Prose, headings, lists, inline math in tables, exact fenced code and inline literals | Display math uses a separate block. An expression spanning a reader window can appear as literal text |

The command allowlist in `assistant_math.py` gives the full lexical boundary.
MathText can still reject an allowed command combination. The window caps
eligible formulas at 64 and uses at most 200,000 characters of lexical context
to identify delimiters and fences. Beyond that context the reader displays
its bounded source slice literally. Wide content scrolls within the message,
including its prose. The bounded reader gives tall formulas a keyboard and
wheel path. Explicit Copy actions preserve the underlying math source
independently of selection in the rendered document.

### Inspection and editable scope

Reviewed the repository instructions, operational guide, documentation
lifecycle, LLM roadmap and UX2-A/R, D1–D4, UX2-E and UX2-SF closeouts.
Reviewed the active renderer, transcript, `llm_assist.py`, Assistant help and
`assistant_guidance.py`. The `source_editor.py` MathText preview was a
read-only comparison. The TwoCompDepot declaration provided the amount
coordinates, units and transfer coefficients for presentation fixtures.

Changed `assistant_math.py`, `assistant_rendering.py` and
`assistant_transcript.py` in the Assistant presentation layer, bundled
`assistant-workflows.md`, two scientific rendering/transcript test files,
three focal existing GUI test files, this report and the additive roadmap
entry. Scientific model declarations, unit/time/solver and ZOH semantics,
observables, datasets, exports, metrics, notebook execution and external
Modelica/FMU/R contracts are outside this Git diff. Dependencies and the
rendering engine follow the published baseline.

### Independent review and author smoke

Review the exact M4 source pin and the docs-only closeout on top of it.
Focus on control-token rejection and resource checks before raster allocation,
ordered matrix/row layout and alignment geometry, renderer import provenance
and Job enforcement, native viewport and baseline placement, and message/style
ownership through cancellation, recycling and a nested Copy or details menu.
Reproduce the two native DPR runs and the worker security probe.

For a short author smoke, install the review worktree using the repository's
no-dependency editable command. Use one deliberate question to show the
two-compartment equations as a boxed aligned system with inline `C_p`, a
PK matrix and a long AUC equation. Check signs, indices and the equals column
in Light and Dark, then narrow and float the dock and traverse the wide
equation with the keyboard. Copy original Markdown and a code fence, and
check a literal unsupported expression plus Display details. Resize and
retry the display with the provider idle.

Evidence qualifies local presentation. Real-provider/model scientific
qualification, installed distribution, hardware multi-monitor DPI moves,
scientific runtime suites and the historical mixed Qt offscreen stress
incident are outside these receipts. UX2-E and UX2-SF retain published
technical acceptance. Global L6-UX2 acceptance is pending.

**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**

## UX2-M-F — Author smoke successor (2026-11-06)

The subsequent independent verdict was **PASS WITH MINOR FINDINGS** on
`4f4fb054def78a07e0c9dafca3464877c9aa0e3b`. The author's real-provider smoke
added separate evidence about mathematical display, diagnostic detail and
native docking. The [UX2-M-F validation record](assistant_ux2_m_f_author_smoke.md)
contains the focal successor's reproductions, native Windows gesture evidence,
receipts and independent-review handoff. UX2-M and global L6-UX2 acceptance
remain pending.
