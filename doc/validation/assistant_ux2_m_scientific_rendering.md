# UX2-M — Scientific mathematics in the Assistant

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

**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**
