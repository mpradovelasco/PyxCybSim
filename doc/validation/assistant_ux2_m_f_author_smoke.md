# UX2-M-F — Author smoke remediation

**Local successor for independent review and author smoke.** UX2-M and global
L6-UX2 acceptance are pending. The previous independent verdict remains
**PASS WITH MINOR FINDINGS** on its reviewed source. The author smoke is
separate evidence.

## Source and scope

| Source | Full Git object |
|---|---|
| Published `main`, verified with `git ls-remote` | `d7766fbd9b7efbda5fbc4e756b6536d01c3c22e6` |
| Original candidate | `36e65a9794bfdd3d423d2924ea58901de5fa27fa` |
| Independent review cycle 1 | `6869eaf373bfcb7fea2561885f9cb85a235c86e3` |
| Reviewed starting source | `4f4fb054def78a07e0c9dafca3464877c9aa0e3b` |
| Reviewed starting tree | `f533b3bd9465612a2da48533e12e544f8d553a88` |

The clean starting tree and ancestry were verified before editing. The local
branch is `codex/l6-ux2-m-f-author-smoke` in the isolated
`notes/ux2-m-f-author-smoke` worktree.

The inspected sources were `AGENTS.md`, `.github/copilot-instructions.md`, the
operational guide, documentation lifecycle, LLM roadmap including the UX1
Windows ownership history, the [UX2-M validation record](assistant_ux2_m_scientific_rendering.md),
and the final report and operational receipts from **Review UX2-M math rendering**.
The source trace covered `core/llm/providers/`, `client.py`, `assistance.py`,
`llm_assist.py`, `assistant_transcript.py`, `assistant_rendering.py` and
`assistant_math.py`. Dock investigation covered `assistant_dock.py`,
`main_window.py`, `docking.py`, the Windows diagnosis tool and the Qt 6.11.2
widget and Windows plugin sources.

The edited layer is Assistant and Workbench presentation. Its authoritative
inputs are the decoded response Markdown and the live Qt layout. Rendered
outlines, PNGs, transcript documents, screenshots and logs are derived.
The implementation touches the four `assistant_*.py` presentation modules
named above, plus the focal GUI tests and validation documents. Provider
policy, history retention and scientific computation are outside the diff.
Units, time and solver semantics, ZOH and state jumps, observables, datasets,
exports, metrics and external runtime contracts retain their existing sources.

## F1 and F2 — Reproduction and notation

The author saw some formulas render and others remain literal. Long equation
scrolling, Light and Dark appearance and ordinary geometry were satisfactory.
The menu could dock the Assistant. The right-edge drag did not show the
expected target and Display details exposed `math_unsupported_syntax`.

The complete original provider response and saved or exported turn were
unavailable. The author later supplied five blocks extracted from Copy.
`COPIED_SMOKE_BLOCKS` preserves their spacing, indentation, blank lines and
backslashes as pasted. Canonical and literal escape/entity variants are
separate fixtures. The excerpts establish those inputs for replay. Their
relationship to the original provider output is unresolved.

| Input | Reproduction on the reviewed source | Successor behavior |
|---|---|---|
| `\text{det}(A-\lambda I)=0` | Extracted as display math and rendered | Same expression and signs |
| Multiline `\lambda_{1,2} = \frac{-\text{trace}(A)\pm\sqrt{\text{trace}(A)^2-4\cdot\text{det}(A)}}{2}` | Rendered after the existing inter-token newline handling. The original scalar rejection was not reproduced with this canonical input | Same subscript, supplied minus sign, operators, fraction and root |
| `\text{trace}(A)=-(k_{10}+2k_{12})` | Rendered, including whitespace and line-ending variants | Same labels, coefficient and indices |
| `\text{det}(A)=(k_{10}+k_{12})k_{21}-k_{12}k_{21}` | Rendered, including CRLF before equality | Same terms, indices and subtraction |
| Four-row `bmatrix` with `C_1(t)`, `C_2(t)`, `\vdots`, `C_{10}(t)` followed by the sum | Extraction, row structure and equality are supported. The lexical allowlist rejected `\vdots` before MathText | MathText draws `\vdots` as U+22EE and `\vec{v}` as an accented vector. The existing grid compositor keeps four rows and places the remaining equation on the same mathematical axis |
| `\lambda\_{1,2}` and escaped trace and determinant indices | MathText draws the escaped underscore as U+005F with the following digits on the baseline | Same literal underscore. A subscript requires the standard unescaped `_` |
| `\=`, a doubled scalar backslash or an extra backslash at a row break | Literal fallback. These tokens cannot be interpreted as equality or repaired separators | Literal fallback with an escape explanation |
| `&#x20;` in trace or determinant notation | The raw ampersand is invalid in a scalar. In a grid the baseline could reach cell splitting before MathText rejected the resulting token | Numeric HTML entity text falls back before grid splitting. Hexadecimal and decimal forms retain their exact source |
| Escaped outer markers, unmatched pairs and code fences | The delimiter scanner leaves unmatched or escaped outer text literal. Fenced code owns its backslashes | Same ownership and literal display. An unbalanced inner `\left` / `\right` in an extracted formula has a delimiter explanation |

The reproduction used the installed MathText 3.11.2 parser and the actual
isolated worker. Raw multiline scalar input can fail MathText directly. The
existing scalar boundary replaces line breaks and tabs with spaces only in
the derived parser input. A second replay with the verified reviewed worker
rendered the four exact pasted scalar excerpts and rejected the pasted vector.
The original cause of the reported scalar failures remains unknown.
The demonstrated vector defect required adding one MathText-supported command.
`\vec`, `\text`, subscripts and composition with scalar parts were already
implemented. The eigenvalue fixture preserves the supplied sign as display
data. [MathText notation](https://matplotlib.org/3.11.0/users/explain/text/mathtext.html)

The source boundary is the provider adapter's decoded `LLMResponse.text`.
The generation client returns that string and completed delivery retains
`result.answer` in the history turn. The transcript binds `turn.text` as its
Markdown. Copy original Markdown gives the frozen turn string directly to Qt.
The renderer slices out delimiters, derives parser input and presents safe
local images or escaped literal text. It never writes the projection back.
One fake Send tested equality from response text to turn to Copy, including
mixed LF and CRLF, and kept the exact fence body. Windows plain-text
clipboard transport can supply CRLF to a different application, which can
also apply its own paste rules. An HTML entity in a pasted excerpt has no
verified source in the original conversation.
[Qt Windows text conversion](https://github.com/qt/qtbase/blob/v6.11.2/src/plugins/platforms/windows/qwindowsmimeregistry.cpp#L398)

## F3 — Display details

The dialog explains the first visible failed formula using a plain-text
excerpt limited to 96 source characters plus an ellipsis. It distinguishes
unsupported commands and escapes, unsupported or malformed environments,
invalid grid structure, unbalanced paired delimiters, numeric HTML entities,
missing glyphs, display limits and worker availability, timeout or cancellation.
A MathText parse failure has a generic explanation. The expandable technical
details retain the distinct diagnostic codes. Retry display remains an explicit
local action. The full response and original Copy are independent of the dialog.

The established limits remain 2,000 expression characters, eight brace and
paired-delimiter levels, three matrices, six rows and six columns, 48 scalar
parts, 2,000 glyphs and rules, 200,000 vertices, 2,048 pixels per dimension,
1,048,576 pixels per image and 256 KiB aggregate decoded RGBA per render window.
The worker retains the 512 MiB process cap, 15-second deadline and separate
bounded cleanup. The reviewed reply byte cap, PNG/actual dimension validation,
inert markup and code delimiter isolation remain in place. Nested grids, empty
cells, arbitrary AMS environments, macros, executable commands and malformed
rows continue to fall back.

## F4 — Native Windows docking

The baseline received native non-client title-bar events with a regular
unowned HWND and no topmost style. At measured DPR 1.25, the pointer reached
18 logical pixels inside the right edge of the 1,040 × 750 Workbench with
Project Tree and Monitor visible. Qt offered no target and the Assistant
stayed floating. The Workbench minimum width was 892 while floating and
1,367 while docked, including 471 for the Assistant and four for the separator.
At 1,367 × 750 the same pane configuration and window flags produced the
target and docked on release. Qt's native hover code rejects a proposed layout
whose minimum dimensions exceed the available layout. This establishes the
cause in the reproduced layout. The author's original window dimensions
were unavailable. [Qt hover fit check](https://github.com/qt/qtbase/blob/v6.11.2/src/widgets/widgets/qmainwindowlayout.cpp#L2975)

The Assistant reserves the combined native minimum width while it is
visibly floating on Windows and the current screen can fit that width.
The reservation follows the current central shell and dock size hints and
clears on hide or redock. If applying it widens a normal Workbench past the
screen's right edge, the Workbench moves left to keep the drop zone reachable.
Qt still owns the hover, rubber band, drag, release and plug. The existing
right-only dock, transient-parent ordering, flags and animation are preserved.
The native caption press snapshots floating geometry because Qt temporarily
applies the docked rectangle to the still-floating HWND during plug. Successful
docking keeps the pre-drag rectangle for the next undock.

At native measured DPR 1.25, real Windows pointer input showed the right-edge
target and docked on release. Title-bar double-click undocked it. The existing
menu docked and undocked it again. The trace shows owner `0`, topmost false,
the same Assistant panel, conversation and draft, zero provider calls and
the same `490 × 589` logical-pixel floating client size on both reopens.
Activating the Workbench put it in front of the floating Assistant. Closing
the Workbench hid the floating window. Programmatic regressions separately
cover minimum-width release, active jobs, geometry and layout reopen.

The native target still needs enough screen width and Workbench height for
the docked layout. On a smaller display, maximize the Workbench or close a
side pane before dragging. Menu docking remains available.

## Validation and handoff

| Increment | Local commit |
|---|---|
| F1, author notation reproductions | `25ffb46fe2a385b54ad1d948e824491a3406a88d` |
| F2, native MathText vertical ellipsis | `18a600f8352fa021742664e38beeb5701b26f5a9` |
| F3, contextual display fallback | `aa59d93809838c0174afe0ea0ac549ef1ad9a3ce` |
| F4, native dock fit and geometry | `5a8f53a371e7db9cf28fae45b98b35b96d49c356` |
| F5, pasted excerpts and original Copy | `dca13516cc1625750bfe268c4ae5bb3ad4d14d98` |

The last row pins the validated source and tests. The next commit adds this
record and the two documentation cross-references.

All Python commands used `conda run --no-capture-output -n om_env python`.
Local receipts are under `notes/agent-runs/2026-11-06/` inside the focal
worktree. The Windows restricted token could not launch Conda because of
a DLL relocation error and could not write Git metadata. Managed execution
ran the same Conda commands and authorized local Git operations. The no-deps
install and isolated imports verified the worktree sources with Python
3.12.13, Matplotlib 3.11.2 and PySide6 6.11.2. Shared QSettings snapshots
in the pytest wrappers were unchanged.

### Test commands and receipts

Use `tools/agent/run_tests.py --scope sandbox --paths` after the Conda prefix.
The table gives the filenames under `tests/gui/` followed by the options.
Add `-- -p no:cacheprovider` and then any indicated pytest options. For the
native lanes, set `QT_QPA_PLATFORM` and `PYXCYBSIM_S3_QT_PLATFORM` to
`windows`. The second native transcript run sets `QT_SCALE_FACTOR=1.2`
against the host's 1.25 scale and measures 1.5. The separate offscreen lanes
use `offscreen` for both platform settings.

| Test files | Wrapper options and pytest arguments | Exit and result | Log |
|---|---|---|---|
| `test_assistant_scientific_rendering.py` on F1 | `--timeout 90`, `-k author_smoke` | 0, 12 passed and the expected vector failure | `pytest_sandbox_tests_gui_test_assistant_scientific_rendering.py_192408.log` |
| `test_assistant_scientific_rendering.py test_assistant_matrix_rendering.py` on F2 | `--timeout 150 --maxfail 4` | 0, 97 passed | `pytest_sandbox_tests_gui_test_assistant_scientific_rendering.py_tests_gui_test_assistant_matrix_rendering.py_192646.log` |
| `test_assistant_scientific_rendering.py test_assistant_matrix_rendering.py test_assistant_scientific_transcript.py test_assistant_long_reader.py test_workbench_assistant_polish.py` | `--timeout 220 --maxfail 4`, `-o faulthandler_timeout=45` | 0, 137 passed at native DPR 1.25, 96 logical DPI | `pytest_sandbox_tests_gui_test_assistant_scientific_rendering.py_tests_gui_test_assistant_matrix_rendering.py_t_195822.log` |
| `test_assistant_scientific_transcript.py` | `--timeout 130 --maxfail 4`, `-o faulthandler_timeout=35` | 0, 10 passed at native DPR 1.5, 96 logical DPI | `pytest_sandbox_tests_gui_test_assistant_scientific_transcript.py_200109.log` |
| `test_workbench_llm_ux1.py` | `--timeout 90`, `-k windows_floating_assistant` | 0, one native width-reservation regression passed | `pytest_sandbox_tests_gui_test_workbench_llm_ux1.py_195048.log` |
| `test_workbench_llm_ux1.py test_workbench_llm_chat.py` | `--timeout 160 --maxfail 4` | 0, 77 offscreen passed, one Windows-only skip | `pytest_sandbox_tests_gui_test_workbench_llm_ux1.py_tests_gui_test_workbench_llm_chat.py_195210.log` |
| `test_workbench_llm_ux2.py` | `--timeout 160 --maxfail 4` | 1, 62 passed and the published-baseline Reasoning tooltip assertion failed | `pytest_sandbox_tests_gui_test_workbench_llm_ux2.py_195210.log` |
| `test_workbench_import_smoke.py` | `--timeout 90 --maxfail 4`, `-k 'non_qt_services_import or gui_shell_modules_import or help_does_not_import or services_package_import'` | 0, four import boundary checks passed | `pytest_sandbox_tests_gui_test_workbench_import_smoke.py_200110.log` |

The native suite checks narrow and wide docked and floating views in Light and
Dark, keyboard scrolling to the far end of a wide display, the bounded
reader, clipboard equality, Display details, cache reuse and release,
cancellation and stale delivery. The native worker admitted a 4 KiB control
allocation, denied 512 MiB plus 4 KiB, blocked file and network egress,
and reaped cancelled or timed-out children. Reply checks reject oversized
and malformed replies, fake dimensions and invalid PNGs before projection.
The scope used the real local MathText worker and fake or blocked providers.

The first diagnostic integration run found a stale display-copy wording
assertion (exit 1, `…193334.log`). The focused rerun passed
(`…193508.log`). An early combined UX1/native command created the legacy
offscreen QApplication first (exit 1, `…194915.log`). The final native
and offscreen commands use separate processes. Two development runs timed
out waiting for a Copy popup because its overload bypassed a test monkeypatch
(exit 124, `…195208.log` and `…195451.log`). The final test selects the real
menu action in the Qt event loop. The historical mixed offscreen incident
remains unresolved. The prior independent Dark scrollbar-thumb contrast
finding remains recorded in its review.

### Other checks

For monitored checks, use `tools/agent/run_monitored.py --label <label>
--hard-timeout <seconds> --` after the Conda prefix. The log names give
the label before the final timestamp, and each receipt carries the expanded
command and exit.

| Command after `--` or standalone canonical tool | Exit and result | Log |
|---|---|---|
| `tools/agent/install_editable.py --no-deps` | 0, focal checkout installed | `install_editable_191752.log` |
| `python tools/agent/env_check.py --require llm`, 120 s | 0, required imports available | `ux2_m_f_env_192101.log` |
| `python -I -c …`, 60 s | 0, exact `core` and four presentation module origins from the focal checkout. The receipt has the command | `ux2_m_f_imports_195050.log` |
| `git ls-remote --exit-code origin refs/heads/main`, 45 s | 0, published main matched | `ux2_m_f_origin_main_194654.log` |
| `python tools/agent/_ux2_m_f_math_probe.py`, 90 s | 0, exact diagnostic fixtures, lexical extraction, glyphs and fallback on reviewed source | `ux2_m_f_f1_baseline_192101.log` |
| `python -m tools.agent._ux2_m_f_copied_probe`, 55 s | 0, four scalar images and vector fallback on verified reviewed source | `ux2_m_f_reviewed_copied_blocks_200002.log` |
| `python tools/agent/check_changed_ruff.py --base 4f4fb054def78a07e0c9dafca3464877c9aa0e3b <changed Python paths>`, 75 s | 0, zero current and new diagnostics | `ux2_m_f_ruff_final_195819.log` |
| `python tools/agent/check_notes_lifecycle.py`, 75 s | 0 | `ux2_m_f_lifecycle_195959.log` |
| `git fsck --full --no-dangling`, 100 s | 0, Git object integrity | `ux2_m_f_git_fsck_200700.log` |
| `python -m pip check`, 45 s | 1, existing `jupyterlab-dash 0.1.0a3` Windows residue | `ux2_m_f_pip_check_194915.log` |
| `python tools/agent/diagnose_assistant_windows.py --check --start-floating visible`, 60 s | 1, Windows rejected forced activation after owner and topmost assertions passed | `ux2_m_f_native_owner_visible_200223.log` |
| `python tools/agent/diagnose_assistant_windows.py --check --start-floating hidden`, 60 s | 1, same activation restriction after first native show | `ux2_m_f_native_owner_hidden_200228.log` |
| `python -m tools.agent.diagnose_assistant_windows --check --start-floating visible`, 60 s, `--cwd notes/ux2-m-independent-fix` from main | 1, same activation rejection in the reviewed source. Receipt is under main's dated logs | `ux2_m_f_reviewed_owner_compare_200328.log` |
| `tools/agent/install_editable.py --no-deps` from main, then monitored `python -I -c …`, 60 s | 0 and 0, restored the original editable binding and verified the primary checkout imports. Receipts are under main's dated logs | `install_editable_200427.log`, `ux2_m_f_restored_main_200550.log` |

These activation-probe exits are separate from the successful real pointer
and window-activation evidence below. Scientific simulations, external
Modelica/FMU/R runtimes, notebooks and real-provider execution were outside
local validation.

### Native gesture and captures

Run the monitor with a 250-second hard timeout and
`python -m tools.agent._ux2_m_f_dock_probe <mode> notes/agent-runs/2026-11-06/ux2-m-f-docking`.
The retained temporary probe uses private layout settings and records native
Qt observations. The `crowded` and `crowded-roomy` logs show the same
reviewed layout failing at 1,040 pixels and docking at 1,367 pixels
(`ux2_m_f_dock_crowded_192835.log` and `ux2_m_f_dock_crowded-roomy_193347.log`).
The native gesture receipt is `ux2_m_f_dock_candidate-final-crowded_194654.log`.
It exited 0 and records the title-bar press at `(1120, 78)`, Qt target
rectangle before release at `(1368, 250)`, HWND ownership, transitions and
close. The captured target and docked result
are `ux2-m-f-docking/candidate-final-crowded-target-1.png` and
`ux2-m-f-docking/candidate-final-crowded-redocked-1.png`. These are Workbench
widget grabs during the actual Windows test. The probe and raw logs are
retained as operational evidence. The native transcript receipts list the
Light and Dark captures and `ux2-m-f-copied-equations.png` and
`ux2-m-f-display-details.png` for each tested DPR.

### Author smoke and independent review

For author smoke, install the focal worktree using
`tools/agent/install_editable.py --no-deps` and start the installed
`pyxcybsim-workbench` entry point from that environment. Deliberately request
the five equations and a long display equation. Compare Copy original
Markdown with the displayed signs and indices, including the supplied trace
sign. Keep the original Copy if any expression fails. Open Display details
for the failed formula, check Light and Dark and scroll to the far end of
the long formula. With Project Tree and Monitor open, undock by double-click
and by menu. Drag the floating title bar until the pointer is just inside
the Workbench right edge, wait for the target, and release. Verify the draft,
conversation and floating geometry through another docking cycle. Close and
reopen to check the saved layout.

Independent review should check the exact source pin, the bounded diagnostic
excerpt and technical-code allowlist, literal escapes and entities inside
and outside code, four-row composition, source fidelity and unchanged worker
limits. Repeat native docking with both side panes, a saved floating startup
and a previously narrowed Workbench. Compare the native ownership and
geometry receipts separately from the programmatic lifecycle tests.

**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**
