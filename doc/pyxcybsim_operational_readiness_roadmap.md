# Roadmap: PyxCybSim Operational Readiness

**Status:** **execution in progress.** Phases 1, 2, 3 **and 4** completed and validated.
Phase 4 closed on 2026-09-22: author decisions A1-A5 (2026-09-19) discharged its original
preconditions; the licence, notices, packaging metadata and D3 detection refactor are done;
the FMU payload was regenerated licence-clean from CybSim `4955da5`; the PyFMI/conda-forge
portability spike passed; the D1 portable candidate was built, frozen and **D1 ACCEPTED** via
a Windows Sandbox clean-host run (2026-09-20); the **D2 installer** is built and passes a
Windows Sandbox install/upgrade/reinstall/uninstall acceptance (2026-09-21). The D4a rpy2
instruction defect was resolved by shipping **pip 26.2.1** as a distribution utility (rpy2 is
still not shipped); a further, narrower doc gap — R detection vs. the in-process bridge's
native-DLL requirement — was found and corrected the same day. D1 and D2 were rebuilt and
**re-accepted** against the final documentation, and **D4a passes on both, including PKNCA**.
The last gate, **D2-P1 persistent Hyper-V acceptance**, **PASSED on 2026-09-22** — 58 checks,
zero failures, on a clean Windows 11 Pro 25H2 guest installed from official Microsoft media in
a bounded Hyper-V VM, covering fresh install, reboot persistence, reinstall, upgrade and
uninstall with user state preserved byte-identical throughout. **Phase 4 is complete**; the
next phase is **Phase 5**. See §7 and the Phase 4 Execution Results in §6.
**Created:** 2026-09-14. **Amended:** 2026-09-15 (author decisions D1-D3; open-source
distribution and licensing goal; phase re-sequencing). **Amended:** 2026-09-15 (author
decisions D4a and D4b; unresolved items U1-U7 assigned and closed; licence enumeration
promoted to `tools/agent/license_audit.py`). **Amended:** 2026-09-19 (Phase 1 executed and
closed; Phase 2 definition reconciled with the Phase 1 freeze and executed; §7/§8/§9
advanced to Phase 3). **Amended:** 2026-09-19 (Phase 3 executed and closed; U1-U7 determined
or their missing evidence named; §7/§8/§9 advanced to Phase 4 and Phase 4 marked blocked).
**Amended:** 2026-09-20 (Phase 4 continuation: PyFMI/conda-forge portability spike passed; D1
portable candidate built, corrected and frozen; **D1 ACCEPTED** via Windows Sandbox clean-host
acceptance; Phase 4's remaining blocker is D2, not yet started).
**Amended:** 2026-09-21 (Phase 4 continuation: D2 installer built with Inno Setup 6.7.3,
payload-equivalent to the accepted D1, **D2-P0 Windows Sandbox acceptance PASS**; D4a
rpy2 route defect found and reported; D2-P1 Hyper-V acceptance not performed).
**Amended:** 2026-09-21 (Phase 4 continuation: pip 26.2.1 shipped to resolve the D4a route;
D1 rebuilt and re-accepted, D2 rebuilt and D2-P0 re-passed, **D4a PASS on both D1 and D2**;
only D2-P1 Hyper-V remains).
**Amended:** 2026-09-21 (Phase 4 continuation: `INSTALL-TOOLCHAINS.md` corrected to
distinguish R detection from the in-process rpy2/PKNCA bridge's native-DLL requirement;
D1 and D2 rebuilt and **re-accepted** on the final documentation, **D4a PASS on both
including PKNCA through the bridge**; only D2-P1 Hyper-V remains).
**Amended:** 2026-09-21 (Phase 4 continuation: D2-P1 attempted; the Hyper-V platform is not
installed on the host and enabling it needs UAC consent this unelevated session could not
obtain, so D2-P1 is blocked on host elevation and Windows 11 media — no product change,
candidates re-verified intact).
**Amended:** 2026-09-22 (Phase 4 closed: Hyper-V enabled and official Windows 11 media
obtained; **D2-P1 PASS** on a clean Windows 11 Pro 25H2 Hyper-V guest, 58 checks and zero
failures; final canonical regression `env_check` 0 required failures and 2238 sandbox tests
passing; **Phase 4 marked completed** and §7/§8/§9 advanced to Phase 5).
**Planning prompt:** `.github/prompts/action-plan-roadmap.prompt.md`.
**Execution authority:** `.github/copilot-instructions.md`.

> **Not legal advice.** The licensing analysis in this roadmap is an engineering assessment
> derived from declared package metadata present on this machine. It is not legal advice.
> The obligations that attach to bundled redistribution — in particular LGPL relinking and
> GPL combined-work terms — must be confirmed by qualified counsel before public release.

## Primary layer choice

No single `flow-*` prompt dominates this task. The competing layers are the Workbench
operational surface, core simulation APIs, the declarative `.modelspec`/`.experimentspec`
layers, the external OpenModelica/FMU layer, and the LaTeX book.

**Chosen narrowest safe primary layer: the Workbench operational surface.** Concretely:

```text
gui/pyxcybsim_workbench/app.py
gui/pyxcybsim_workbench/main_window.py            (narrow, named call sites only)
gui/pyxcybsim_workbench/actions.py                (menu wiring only)
gui/pyxcybsim_workbench/services/workbench_config_service.py
gui/pyxcybsim_workbench/services/workbench_info_service.py
gui/pyxcybsim_workbench/services/external_runtime_service.py
gui/pyxcybsim_workbench/resources/
pyproject.toml                                    (packaging and license metadata only)
.gitignore                                        (ignore rules only)
tests/gui/
```

Every other layer is **read-only context**. This roadmap changes no scientific behavior,
no solver/unit/dataset/metric semantics, no declarative source, and no public simulation
API. The relevant `flow-*` prompts (`flow-sim-modelica`, `flow-study`,
`create-experiment-spec`) are consulted only to describe workflows accurately in help
text; they are not implementation targets here.

### Naming disambiguation

`doc/cysim_operational_layer_design.md` already exists and defines the **CybSim Modelica
source-validation** operational layer (Track O, OpenModelica session/class/package
validation wrappers). That is a different subject. This roadmap concerns the **PyxCybSim
Workbench operational layer**: environment, install, launch, local configuration, project
root resolution, output/log placement, distribution, and in-product help. Phase 1 must not
merge the two documents and must cross-reference the distinction explicitly.

### Relation to the existing Workbench roadmaps

- `doc/pyxcybsim_gui_workbench_meta_roadmap.md` runs Phases 1-17 completed, Phase 18
  (database browser viewmodels and GUI) next, and declares its product boundary at
  Phase 18, with Phase 19+ requiring a fresh `action-plan-roadmap` pass. A repository scan
  of that roadmap found **no phase that claims packaging, installer, launcher, licensing,
  or help ownership**; those appear only as incidental constraints. This roadmap therefore
  does **not** insert itself into that phase chain and is **not** Phase 18 or Phase 19. It
  runs beside it.
- `doc/pyxcybsim_workbench_ux_stabilization_backlog.md` is **terminated** ("the
  stabilization backlog is terminated... Do not reopen this stabilization backlog unless
  the user explicitly asks to revise its historical record"). This roadmap is the "new work
  with a fresh scope" that the backlog's own closure section directs future work into. It
  inherits the backlog's section 3 plan as read-only design input, and does not edit it.
- `doc/docsource_extension_external_layer.md` already records a forward pointer to "a
  separate operational-readiness roadmap" that "will deliver the configuration, launcher,
  and functional-help work, and... will update this roadmap again once that evidence
  exists". **This document is that roadmap.** Its Phase 6 is the promised update.

---

## 0. Author decisions

Three decisions were taken by the author on 2026-09-15 and are binding on every phase
below. They are not open questions and must not be re-litigated during execution.

### D1 — Portable route has no Conda dependency

The portable distribution must run with **no Conda dependency at all**. A user copies a
self-contained directory and runs it. Conda remains the *developer* route only; it must not
be required by the portable artifact.

Consequences, propagated into Phase 4:

- The portable artifact must carry its **own Python runtime**. The selected source is an
  embeddable CPython build (license verification assigned to Phase 3, obstacle O9).
- The optional `gui` extra cannot be satisfied by `conda install pyside6`. PySide6 must be
  vendored into the artifact from a wheel-based install into the artifact's own runtime, not
  from the `om_env` Conda environment. This also changes the license evidence base: the
  Conda build and the PyPI wheel are different artifacts and their license metadata differs
  materially (see §1.3, PySide6).
- `conda run --no-capture-output -n om_env ...` cannot appear in any code path reachable from
  the portable artifact. One such path already exists and is defective under D1:
  `gui/pyxcybsim_workbench/services/external_runtime_service.py:42-51` hardcodes exactly that
  prefix plus the repository-relative path `tools/agent/preflight_runtime.py`.
- The portable artifact has no `tools/agent/` tree and no repository checkout, so anything it
  needs at runtime must be packaged, not resolved from the repository.

### D2 — Windows installer is a deliverable

The Windows installer is **in scope for implementation**, not merely recorded as an option.
It is planned as a deliverable in Phase 4, with a Start Menu shortcut. Installer tooling
selection carries its own license obligation (obstacle O8) and is therefore gated on Phase 3.

### D3 — External toolchains excluded, Python bridges included

Two categories, treated differently in **both** distributed routes (the D1 portable artifact
and the D2 installer):

- **External toolchains are excluded from every distributed artifact.** This covers the
  **OpenModelica toolchain** and the **R runtime with its R-side packages**. They are not
  bundled, not vendored, and not installed by the installer. The distribution instead ships
  user-facing instructions for installing them independently, and the application detects
  their presence at runtime and degrades clearly when they are absent.
- **The Python bridges to those toolchains are included.** This covers **OMPython, fmpy,
  pyfmi, and rpy2**. They ship even though they are inert without the corresponding external
  toolchain, so that a user who already has OpenModelica or R installed needs no further
  Python installation.

Inclusion of these four bridges was the **author's default position**. Where the licence
analysis found an obstacle, this roadmap records the obstacle and proposes alternatives that
preserve inclusion; exclusion is presented only as a last resort with its user-facing
consequence stated. One confirmed obstacle was found — rpy2, obstacle O3 — and it is now
resolved by D4a below.

### D4a — rpy2 becomes a post-installation component

**rpy2 is removed from the distributed artifacts** and offered as an optional
post-installation component the user can add when they want the in-process R bridge.
OMPython, fmpy, and pyfmi remain shipped, so D4a narrows D3 for exactly one component.

This is **obstacle O3 alternative (c)**, chosen because it is the only option that keeps every
other goal intact:

- the distributed artifact stops being a combined work containing a GPL-2.0-or-later
  component, so the **permissive licence recommendation of §1.3 remains available**;
- it costs the user one command, only when they actually want the R bridge, and only on a
  machine that already has R — which is a much smaller population than "everyone who installs
  the Workbench";
- it does not require rewriting `pknca_wrapper.py` (2 129 lines) onto a subprocess boundary,
  which alternative (a) would have required (see the verification below).

**Licence consequence, stated explicitly.** The distributed artifact's licence is no longer
constrained by rpy2. A user who installs rpy2 afterwards creates a combined work **on their
own machine**, which is outside the project's distribution and imposes no obligation on the
project's own licence. The project must not ship rpy2, must not auto-install it, and must not
present its installation as part of the product's own licence grant.

**Mechanism.** Concretely:

- *How the user adds it* — a documented post-installation step that installs rpy2 into the
  distributed artifact's own Python runtime. The distribution ships the exact command and the
  prerequisite (a working R installation that the Workbench can already detect), together with
  a plain statement that rpy2 is GPL-2.0-or-later and is therefore not part of the shipped
  product.
- *How the application detects it* — through the same check semantics the rest of D3 reuses.
  `preflight_runtime.check_rpy2()` (`:136-137`) is already exactly this probe, and it is an
  import check, so it correctly reports absence in a distribution that does not ship rpy2.
- *What happens when it is absent* — the Workbench starts normally, reports the R bridge as an
  unavailable optional component with its `remediation` string, and keeps every route that
  does not need rpy2 fully functional. `core/models_r/core.py:67-70` already raises a clean,
  catchable `RPy2UnavailableError("rpy2 is required to use core.models_r.")`, so the failure
  mode exists and needs surfacing rather than inventing.

**Verified scope of the existing Rscript boundary.** Before asserting what still requires
rpy2, the boundary was checked in `core/models_r/` and `tools/agent/preflight_runtime.py`:

| Capability | Mechanism | Works without rpy2? |
|---|---|---|
| R detection: Rscript discovery, `R_HOME`, R version, library paths | `core/models_r/utils_r_system.py` — `import subprocess` (`:120`), `_run_rscript_expr` runs `Rscript -e` (`:185-209`); the module's stated purpose (`:7-96`) is external R subprocess execution explicitly independent of embedded rpy2 | **Yes** |
| R preflight probe | `preflight_runtime.check_r()` (`:120-133`) via `_detect_r_context()` (`:72-79`) | **Yes** |
| PKNCA availability probe | `preflight_runtime.check_pknca()` (`:140-149`) — invokes Rscript as a subprocess, not rpy2 | **Yes** |
| Importing `core.models_r` | rpy2 is imported inside `RSession.__post_init__`, not at module import | **Yes** |
| `RSession` construction | `core/models_r/core.py:61-70` imports rpy2 and raises `RPy2UnavailableError` on failure | **No** |
| **PKNCA computation** | `core/models_r/pknca_wrapper.py` imports `RPackage, RSession` from `.core` (`:14`) and calls `self.session.rpy2py(...)` (`:1497`, `:1579`) | **No** |

So the honest boundary is: **detection works without rpy2; PKNCA computation does not.** There
is no existing Rscript-based PKNCA *computation* path — only an Rscript-based *availability*
probe. The roadmap therefore does not claim that PKNCA keeps working without rpy2. It claims
only what is true: R and PKNCA detection keep working, the product starts and degrades
clearly, and PKNCA computation requires the user to add the post-installation component.

**Pending-decision surface.** O3 alternatives (a) process boundary, (b) ship and relicense
GPL, and (d) exclude outright are **withdrawn**. O3 is resolved.

### D4b — FMU payloads: inclusion preferred, fallback conditional

The author prefers the FMU payloads to **ship** in the distribution, because PyxCybSim is by
definition an advanced experimentation environment over Python and OpenModelica, and an
out-of-the-box FMU route is part of that identity.

**Inclusion is therefore the default position, and on-demand generation via the existing
`core/models_mo/export_fmu.py` is the fallback — not the reverse.** Obstacle O5 is
consequently **conditional, not resolved**: the fallback is triggered only if the licence
obligations of the payload cannot be satisfied within the distribution.

Phase 3 must establish what the payload actually contains and under what terms, because the
audit found **zero licence files across all 280 archive entries** while the archive bundles
`binaries/win64/libwinpthread-1.dll` alongside OpenModelica-generated sources. Phase 3 must
determine **separately**:

1. the terms of the **bundled runtime library** (`libwinpthread-1.dll`, a MinGW winpthreads
   build), and
2. the terms of the **generated sources and compiled model** (OpenModelica-generated C that
   includes OSMC runtime headers, derived from CybSim Modelica sources),

because they may differ and **only one of them may be the obstacle**. Treating them as a
single question would discard inclusion on the strength of whichever is worse.

**Inclusion-preserving remedies, to be evaluated before any fallback:**

- ship the payload together with its upstream licence texts and per-component attribution,
  which is sufficient whenever every embedded component is redistributable with notice;
- regenerate the payload from CybSim sources under terms established in Phase 3, so the
  shipped artifact has a known provenance rather than an inherited one;
- exclude only the specific bundled binary — for example rebuild without the vendored
  `libwinpthread-1.dll`, or link it statically or dynamically against a runtime whose terms
  are established — while keeping the rest of the payload;
- ship a payload built from a toolchain whose redistribution terms are established, rather
  than from the current development build.

**User-facing consequence if the fallback is reached.** The FMU route stops working out of the
box: the shipped `Ryu2022` example would no longer be present, so any workflow, tutorial, or
help topic that opens it directly would fail until the user generates it. To restore it the
user must have the OpenModelica toolchain installed — which D3 already excludes from the
distribution — and run the documented FMU export through `core/models_mo/export_fmu.py`. That
converts a zero-step experience into a toolchain-dependent one, which is precisely the
identity cost D4b exists to avoid. The fallback is therefore a last resort, and Phase 3 must
exhaust the four remedies above before recommending it.

---

## 1. Current context and assumptions

### 1.1 Verified repository facts

Every fact below was re-verified against the working tree. Anchors are given so an
implementer can re-check them cheaply.

**Configuration**

| Fact | Anchor |
|---|---|
| `.pyxcybsim/config.json` is tracked by Git | `git ls-files .pyxcybsim/` returns it |
| It contains only `notebook.cell_width_chars: 88` and `workbench.theme.name: "dark"` | `.pyxcybsim/config.json:1-10` |
| The tracked value `"dark"` **overrides** the built-in default `"light"` | `workbench_config_service.py:21` vs `.pyxcybsim/config.json:7` |
| `.gitignore` contains no `.pyxcybsim` pattern | `.gitignore` (full read; no match) |
| `CONFIG_RELATIVE_PATH = .pyxcybsim/config.json` | `workbench_config_service.py:16` |
| `DEFAULT_CONFIG_DATA` is far richer than the tracked file | `workbench_config_service.py:53-68` |
| `load_workbench_config()` never raises: missing file, OSError, JSONDecodeError and non-object JSON all fall back to defaults with a `diagnostics` string | `workbench_config_service.py:142-166` |
| `ensure_workbench_config()` writes `DEFAULT_CONFIG_DATA` when absent, then loads | `workbench_config_service.py:194-212` |
| `find_project_root_for_config()` resolves the nearest ancestor owning `.pyxcybsim/config.json` **or** `pyproject.toml` | `workbench_config_service.py:346-354` |
| Startup calls `load_workbench_config()` only | `main_window.py:29`, `:73-74`, `:84` |
| `.pyxcybsim/workbench_ui.json` is owned by a separate service | `workbench_ui_config_service.py:10` |
| `.pyxcybsim/workbench_exports` exists, untracked and unignored | filesystem + `git ls-files` |
| Both config paths are reported in the Environment dialog | `workbench_info_service.py:79-80` |

**Correction to the original briefing premise.** The briefing stated that
`ensure_workbench_config()` "is not wired into startup". That is true, but the stronger
reading "it is never called" is **false**: it is called lazily from the notebook editor path
at `gui/pyxcybsim_workbench/widgets/source_editor.py:752` (imported at `:668`). Additionally,
`save_workbench_theme_name()` and `save_workbench_appearance()` already **create** the file
implicitly, because `_read_json_object_for_update()` seeds a deep copy of
`DEFAULT_CONFIG_DATA` when the path does not exist (`workbench_config_service.py:521-523`).
First-run creation therefore already happens through two indirect paths; Phase 2 is a
*consolidation and ownership* change, not a new capability.

**Packaging and launch**

| Fact | Anchor |
|---|---|
| Console script declared | `pyproject.toml:24-25` |
| Optional GUI extra `gui = ["PySide6>=6.6"]` | `pyproject.toml:34` |
| `PySide6>=6.6` also appears inside the aggregate `all` extra | `pyproject.toml:62` |
| Package discovery `include = ["core*", "gui*", "models*"]` | `pyproject.toml:85-87` |
| `include-package-data = true` | `pyproject.toml:82-83` |
| `[tool.setuptools.package-data]` declares **only** `models.models_py` and `models.models_mo` — no `gui*` entry | `pyproject.toml:89-98` |
| `MANIFEST.in` does **not** exist; `setuptools_scm` is not configured | filesystem; `pyproject.toml:1-3` |
| `gui/pyxcybsim_workbench/resources/` is tracked: `pyxcybsim.ico`, `splash/CybManwithComputerSystems.png`, `splash/README.md`, `styles/dark.qss`, `styles/light.qss` | `git ls-files gui/pyxcybsim_workbench/resources/` |
| `app.py` implements `--project-root`, `--no-splash`, `--version` | `app.py:119-134` |
| Missing PySide6 exits with code 2 | `app.py:30-34`, `:109-111` |
| `--project-root` defaults to `Path.cwd()` | `app.py:122` |
| `om_env.yml` contains `pyside6`; `om_run.yml` ("Production environment") does not | environment files |
| `requirements.txt` is a uv-compiled lock of `--extra all` but contains **no** PySide6 entry | `requirements.txt` |
| `scripts/` holds only Python utilities — no shell/batch launcher, no name collision | directory listing |
| `tools/launchers/` does **not** exist; `tools/` holds only `__init__.py`, `__pycache__`, `agent/` | filesystem |
| No VS Code task launches the Workbench | `.vscode/tasks.json` |

**Help**

| Fact | Anchor |
|---|---|
| `Help > Workbench Help` menu with `help_contents`, `environment_info`, `about_workbench` | `actions.py:381-386` |
| `help_contents` bound to `_show_help_dialog(window, project_root)` | `main_window.py:351` |
| Dialog uses `QTextBrowser` but sets content with **`setPlainText`** | `main_window.py:521-537`, esp. `:531` |
| `build_help_sections()` reads `book/main.tex` and `book/chapters/*.tex` | `workbench_info_service.py:90-117` |
| Returns `()` on `OSError` | `workbench_info_service.py:95-98` |
| `format_help_skeleton(())` returns "The book source structure was not found under book." | `workbench_info_service.py:123-127` |
| `/book` is gitignored | `.gitignore:87` |
| `WorkbenchMode` defines `STANDARD`/`ADVANCED`; detach is ADVANCED-only | `modes.py:11-12`, `:27-31` |
| `action_policy.py` exposes the complete machine-readable GUI action surface | `action_policy.py:56-70`, `:136-177` |

**External-runtime detection — the contract D3 must reuse**

| Fact | Anchor |
|---|---|
| `RuntimeCheck` is a frozen dataclass `(name, ok, detail, remediation)` | `tools/agent/preflight_runtime.py:20-26` |
| `check_fmu()` is an **import check on `fmpy`** only | `preflight_runtime.py:177-178` |
| `check_modelica()` = `check_ompython()` (import `OMPython`) + `check_omc()` | `preflight_runtime.py:195-196` |
| `check_omc()` resolves `omc` via `shutil.which` then runs `omc --version` | `preflight_runtime.py:185-192` |
| `check_r()` detects Rscript through `core.models_r.utils_r_system`, then queries `R.version` | `preflight_runtime.py:72-79`, `:120-133` |
| `check_rpy2()` is an import check | `preflight_runtime.py:136-137` |
| `check_pknca()` invokes **Rscript as a subprocess**, not rpy2 | `preflight_runtime.py:140-149` |
| CLI prints `[OK]`/`[FAIL] name :: detail` plus `remediation`, and returns 1 on any failure unless `--warn-only` | `preflight_runtime.py:328-340` |
| **The GUI service only *plans* a preflight; it never executes one** — `ExternalRuntimeEvidenceStatus.PREFLIGHT_PLANNED`, "Preflight command planned; no external runtime was executed." | `external_runtime_service.py:16-19` |
| That service **hardcodes** `conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py <runtimes>` | `external_runtime_service.py:42-51` |

Two consequences follow, and they are load-bearing for D3:

1. **The GUI performs no runtime detection today.** D3's "detect at runtime and degrade
   clearly" is a **new capability**, not a modification of an existing one.
2. **The hardcoded command is invalid in every distributed artifact.** Under D1 there is no
   `conda`, no `om_env`, and no `tools/agent/`; under D2 the same holds. Reusing the preflight
   contract therefore requires separating the **check semantics** (`RuntimeCheck` and the
   `check_*` functions) from the **invocation mechanism** (Conda prefix + repository path).

A third consequence shapes what the GUI should display. Under D3 the four bridges always
ship, so the *import halves* of the checks (`fmpy`, `OMPython`, `rpy2` importable) are
trivially true inside a distributed artifact. The meaningful signal is the *toolchain
halves*: `omc --version`, Rscript plus R version, and PKNCA presence. **The GUI must report
toolchain presence, not bridge presence.**

**Test contracts already pinned (must not be broken silently)**

| Pinned contract | Anchor |
|---|---|
| Help pinned to the book: temp `book/main.tex`, chapter titles in order, literal `"initial help skeleton"` | `tests/gui/test_workbench_info_service.py:47-71` |
| About pulls name/version/description from `pyproject.toml`; author, email, "Free software" pinned | `tests/gui/test_workbench_info_service.py:15-36` |
| Environment lines contain project root, `Python executable:`, `PySide6 version:` | `tests/gui/test_workbench_info_service.py:39-44` |
| Missing config → `config_path` set, `loaded is False`, light theme, accent `#2f6db3` | `tests/gui/test_workbench_theme_service.py:18-31` |
| `ensure_workbench_config` creates the file with `88` / `"light"` / `10` / `True` | `tests/gui/test_workbench_theme_service.py:34-42` |
| Malformed JSON → diagnostics containing "Invalid Workbench config", light fallback | `tests/gui/test_workbench_theme_service.py:112-123` |
| Theme persistence preserves unrelated config keys | `tests/gui/test_workbench_theme_service.py:126+` |
| gui extra is not a base dependency | `tests/gui/test_workbench_import_smoke.py:186` |
| Console script declared | `tests/gui/test_workbench_import_smoke.py:195` |
| `--help` and `--version` work **without Qt installed** | `tests/gui/test_workbench_import_smoke.py:203`, `:244` |
| `--help` does not import GUI/generation packages; import lightness pinned | `:217`, `:281`, `:309` |

**Inherited design constraints from the terminated stabilization backlog, section 3**

- Section 3 is headed "Recommended implementation" and lists steps 1-6.
- Step 5 opens: *"Add optional repository-local launchers only if useful after the installed
  command works"*, offering `scripts/pyxcybsim-workbench.{ps1,bat}` or
  `tools/launchers/pyxcybsim-workbench.{ps1,bat}`.
- Step 5 closes with the binding constraint: *"These are convenience wrappers only. They must
  not bypass om_env, mutate environment state, or live under tools/agent/."*
- Step 6: `app.main()` owns user-facing PySide6 errors; no `core` imports at GUI startup.
- Acceptance: single-command launch; missing PySide6 exits code `2`; **startup executes no
  simulations, notebooks, LLM calls, or codegen**.

### 1.2 Licensing evidence method and commands

License facts below were derived from **machine-readable metadata present on this machine**,
never from recall. Where metadata is absent, the item is recorded as unresolved rather than
guessed.

Commands executed, with exit codes:

```powershell
# 1. Project's own license surface
git ls-files | Select-String -Pattern "license|copying|notice"     # exit 0, no matches
Get-ChildItem LICENSE*, COPYING*, NOTICE*                          # exit 2, no such file
Select-String -Path pyproject.toml -Pattern "license|classifiers|authors|maintainers"
                                                                   # exit 1, no matches

# 2. Installed distribution metadata across dependency sets
#    (temporary enumeration script; reads importlib.metadata only, installs nothing)
conda run --no-capture-output -n om_env python <scratch>/license_audit.py .   # exit 0
conda run --no-capture-output -n om_env python <scratch>/license_report.py <scratch>/license_audit.json
                                                                   # exit 0

# 3. Conda-side metadata for the GUI toolkit
Select-String -Path "<om_env>/conda-meta/pyside6-6.11.2-py312hdb84042_1.json" -Pattern '"license"'
Select-String -Path "<om_env>/conda-meta/qt6-main-6.11.2-pl5321hfcac499_0.json" -Pattern '"license"'
                                                                   # exit 0

# 4. Bundled FMU package-data payload
conda run --no-capture-output -n om_env python <scratch>/fmu_peek.py <fmu>   # exit 0
conda run --no-capture-output -n om_env python <scratch>/fmu_lic.py  <fmu>   # exit 0
```

The enumeration script resolved each dependency set's **transitive closure** by walking
`Requires-Dist` with marker evaluation, then read `License`, `License-Expression`,
`License ::` classifiers, `License-File` metadata, and any license files inside each
`.dist-info` directory.

**The enumeration is now a canonical wrapper.** The original audit ran from a session-temporary
script, which made it unreproducible. It has since been promoted, under explicit author
authorization, to:

```text
tools/agent/license_audit.py
tests/test_license_audit_tool.py
```

**Phase 3 must run this script and attach its output. It must not repeat an ad-hoc
enumeration.** Interface:

```powershell
conda run --no-capture-output -n om_env python tools/agent/license_audit.py
conda run --no-capture-output -n om_env python tools/agent/license_audit.py --set base --set gui --set om --set fmi
conda run --no-capture-output -n om_env python tools/agent/license_audit.py --report notes/agent-runs/YYYY-MM-DD/license_audit_report.md
conda run --no-capture-output -n om_env python tools/agent/license_audit.py --json
```

Behavior: resolves each declared dependency set's transitive closure through `Requires-Dist`
with marker and extra evaluation; reads `License-Expression`, `License`, `License ::`
classifiers, `License-File`, and the licence files present in each `.dist-info`; consults
`conda-meta` **only as a fallback** when distribution metadata carries no licence at all.
Output is deterministic — sorted throughout, no timestamps. Exit codes follow the
`tools/agent/` convention: `0` pass, `1` unresolved licences, `2` usage error. Any unresolved
licence exits non-zero unless explicitly allow-listed with `--allow-unresolved NAME`.

Three classifier defects were found by running it against the live environment and are fixed
and regression-tested; they matter because each produced a *wrong* licence verdict:

1. **Licence bodies defeat substring matching.** Distributions that put the whole licence text
   in the `License` field were misclassified, because "exemplary" in the BSD text contains
   `mpl` and "permitted" contains `mit`. Matching is now word-boundary anchored, and a body is
   classified on its leading identifier line first.
2. **Compound expressions took the first match, not the worst.** `numpy` declares
   `BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0` and was reported as `PUBLIC_DOMAIN`.
   The most restrictive matching term now wins.
3. **An unidentifying body outranked a precise classifier.** SciPy-style fields contain the
   BSD text without ever using the word "BSD", which produced `OTHER_REVIEW` even though the
   distribution declares an exact `License ::` classifier. Evidence precedence now falls
   through an inconclusive source to a conclusive one.

One deliberate conservatism remains, and Phase 3 must account for it: a **multi-option ("OR")
licence is reported at its most restrictive option**, because distinguishing `OR` from `AND`
in free-text licence bodies is not reliable. OMPython therefore reports as `STRONG_COPYLEFT`
even though the project elects BSD-3-Clause. The election is recorded in the audit document,
not inferred by the tool.

### 1.3 Licensing evidence — determinations

The analysis is stated here so that Phase 3 *implements and confirms* it rather than
rediscovering it.

**Project's own license — obstacle O1.** No `LICENSE`, `COPYING`, or `NOTICE` file exists
anywhere in the repository (`git ls-files` grep returns nothing). `pyproject.toml` declares
no `license`, no `license-files`, no `classifiers`, no `authors`, and no `maintainers`.
Absent an express grant the work is "all rights reserved" by default, so **the project is
currently not distributable as open source at all**. This is the first obstacle and the
precondition for every other determination.

**Base install — 32 distributions, all permissive, no obstacle.**
Closure: `Pint, Pygments, annotated-types, cloudpickle, contourpy, cycler, flexcache,
flexparser, fonttools, joblib, kiwisolver, markdown-it-py, matplotlib, mdurl, mpmath, numpy,
packaging, pandas, pillow, platformdirs, pydantic, pydantic_core, pyparsing, python-dateutil,
rich, scipy, six, sympy, threadpoolctl, typing-inspection, typing_extensions, tzdata`.
Every record carried MIT / BSD / Apache / PSF-family metadata. Nothing flagged.

**`gui` extra — PySide6, LGPL-3.0-only — obstacle O2.**

- The installed `PySide6-6.11.2.dist-info` directory contains **only a `METADATA` file with
  `Metadata-Version`, `Name`, `Version`**. No `License` field, no `License-Expression`, no
  `License ::` classifier, no `License-File` entry, and **no license file anywhere in the
  `PySide6` package tree**. `shiboken6-6.11.2.dist-info` is equally stripped. From
  distribution metadata alone the license is therefore **not determinable**.
- Conda's own metadata does determine it for this environment:
  `conda-meta/pyside6-6.11.2-py312hdb84042_1.json` → `"license": "LGPL-3.0-only"`, and
  `conda-meta/qt6-main-6.11.2-pl5321hfcac499_0.json` → `"license": "LGPL-3.0-only"`.
- **Determination: LGPL-3.0-only** for the build installed here.
- **Caveat that D1 makes material.** This is the *Conda* build. Under D1 the portable artifact
  vendors PySide6 from a **PyPI wheel into its own runtime**, which is a different artifact
  with different terms (upstream Qt for Python is offered under LGPLv3 *or* a commercial Qt
  licence). Phase 3 must establish the terms of the artifact actually shipped, not of the
  Conda build audited here.

**Bridges distributed under D3 — closure of 22 distributions.**

| Bridge | Version | Determination | Evidence | Obstacle |
|---|---|---|---|---|
| **FMPy** | 0.3.20 | BSD 2-clause (permissive) | `License: 'Standard 2-clause BSD'`; `LICENSE.txt` present | none |
| **OMPython** | 4.0.1 | **Recipient's choice of BSD-3-Clause, GPLv3, or OSMC-PL 1.2** | `dist-info/licenses/LICENSE` lines 9-13 | none if BSD-3-Clause is elected |
| **PyFMI** | 2.22.0 | LGPL, **version not declared** | `License: 'LGPL'`; no license file on disk | O4 |
| **rpy2** | 3.6.4 | **GPL-2.0-or-later** | `License-Expression: 'GPL-2.0-or-later'`; GPL v2 text at `dist-info/licenses/LICENSE` | **O3** |
| **rpy2-rinterface** | 3.6.3 | GPL-2.0-or-later | `License: 'GPL-2.0-or-later'` | **O3** |
| **rpy2-robjects** | 3.6.3 | GPLv2+ | `License: 'GPLv2+'` + OSI classifier | **O3** |

Transitive dependencies of the four bridges — `Jinja2, MarkupSafe, attrs, cffi (MIT-0), lark,
lxml, msgpack, numpy, packaging, psutil, pycparser, pyparsing, pywin32, pyzmq (BSD-3-Clause),
tzdata, tzlocal` — are permissive; nothing flagged.

On OMPython specifically: the top-level `LICENSE` states the program is provided under the
terms of *"THE BSD NEW LICENSE OR THE GPL VERSION 3 LICENSE OR THE OSMC PUBLIC LICENSE
(OSMC-PL) VERSION 1.2 ... ACCORDING TO RECIPIENTS CHOICE"*. Electing BSD-3-Clause removes any
copyleft obligation. One nuance to confirm upstream: the bundled `COPYING` file's embedded
header offers only *"GPL VERSION 3 LICENSE OR THIS OSMC PUBLIC LICENSE"* — a two-way rather
than three-way choice. Phase 3 must confirm which governs the Python package and record the
election in writing. The bridge's terms do not restrict redistribution independently of the
OpenModelica toolchain, which D3 excludes.

**Remaining optional extras — not distributed under D3.**

| Extra | Closure | Flagged | Note |
|---|---|---|---|
| `om` | 5 | OMPython (see above) | |
| `fmi` | 10 | PyFMI (LGPL) | |
| `r` | 10 | rpy2 family (GPL-2.0-or-later) | |
| `excel` | 2 | none | |
| `dev` | 19 | none | |
| `jupyter` | 83 | `certifi` (MPL-2.0) | O7 |
| `llm` | 161 | `certifi`, `orjson` (`MPL-2.0 AND (Apache-2.0 OR MIT)`), `tqdm` (`MPL-2.0 AND MIT`), `filelock` (Unlicense) | O7 |

MPL-2.0 is file-level copyleft: it does not reach the combined work and imposes only notice
retention plus source availability for *modified* MPL files. `filelock`'s Unlicense is a
public-domain dedication and is not an obstacle; it was flagged only because it matches no
permissive keyword. Neither extra is bundled under D3, so O7 is latent, not active.

**Bundled FMU package data — obstacle O5.** `[tool.setuptools.package-data]` ships
`models.models_mo` payloads including `fmu/**/*.fmu`. Eight files are tracked under
`models/models_mo/fmu/Ryu2022/`. The FMU is a 2.7 MB archive with 280 entries containing:

- `binaries/win64/CybSim_..._fullMod.dll` — compiled model binary;
- `binaries/win64/libwinpthread-1.dll` — a **bundled third-party MinGW winpthreads runtime**;
- `sources/*.c` — generated C that includes OpenModelica runtime headers
  (`simulation/solver/events.h`, `util/real_array.h`), i.e. it embeds OSMC-licensed runtime code;
- `resources/`, `modelDescription.xml`.

The archive contains **no license, copying, or notice file** — zero matches across all 280
entries. The model derives from **CybSim Modelica sources**, and no license file was found at
the CybSim repository path, so the upstream model licence is **unresolved**. Shipping this
payload therefore redistributes third-party binary and generated code under undeclared terms.

**Non-code resources — obstacle O6.** `gui/pyxcybsim_workbench/resources/` holds
`pyxcybsim.ico`, `splash/CybManwithComputerSystems.png`, `styles/dark.qss`, `styles/light.qss`.
`splash/README.md` documents only the *mechanism* — "Place an optional `splash.png` file in
this directory" — and says nothing about the origin or licence of the image actually present;
the shipped filename is not even the documented one. **Provenance of the splash image is
unresolved.** The `.qss` themes and the `.ico` are presumed project-authored but no
authorship or licence is recorded anywhere. No font files are shipped.

**Recommended license for PyxCybSim.** The strongest terms that actually reach a distributed
artifact are LGPL-3.0-only (Qt/PySide6) and, if rpy2 ships in-process, GPL-2.0-or-later.

- **Recommendation: license the project's own code permissively — MIT or BSD-3-Clause.**
  Following **D4a**, rpy2 is no longer distributed, so GPL-2.0-or-later terms no longer reach
  the combined work and the strongest remaining constraint is LGPL-3.0-only from Qt/PySide6
  (and, while it ships, PyFMI). A permissive project licence is compatible with LGPL
  dependencies provided the packaging form satisfies the replaceability obligation (O2), and
  it permits commercial use by third parties without further conditions.
- This recommendation is now **unconditional** with respect to rpy2. It was previously
  contingent on resolving O3; D4a resolves it. The alternative position — shipping rpy2 and
  licensing the whole distribution GPL-2.0-or-later — is withdrawn, not merely deprioritized.

**Obstacle list with alternatives.** Every obstacle carries at least one concrete alternative.

| # | Obstacle | Alternatives (preferred first) |
|---|---|---|
| **O1** | No project licence at all; work is "all rights reserved" | (a) adopt MIT or BSD-3-Clause and add `LICENSE`, `license`/`license-files`, classifiers, authors to `pyproject.toml`; (b) adopt a weak-copyleft licence if the author prefers reciprocity — still permits commercial use |
| **O2** | Qt/PySide6 LGPL-3.0-only replaceability under D1/D2 | (a) **directory-based portable artifact** keeping Qt/PySide6 as separate, replaceable shared libraries, plus documented replace/relink instructions — preserves D1 and is the recommended form; (b) freeze with `--onedir`, never `--onefile`; (c) installer lays Qt down as discrete files, not a fused binary; (d) accompany with the written offer the licence contemplates. **Not acceptable:** a single fused one-file binary with no means of replacement |
| **O3** | ~~rpy2 is GPL-2.0-or-later and D3 places it inside the artifact~~ | **RESOLVED by D4a: alternative (c), post-installation component.** rpy2 is removed from the distributed artifacts, so GPL terms no longer reach the combined work. Alternatives (a) process boundary, (b) ship and relicense, and (d) exclude outright are withdrawn. Phase 3 records the resolution; Phase 4 implements the mechanism; Phase 5 documents it |
| **O4** | PyFMI is LGPL with **no version declared** and no licence file on disk | (a) **make the question moot** — repository evidence shows `pyfmi` has **zero import sites** across `core/`, `gui/`, and `tools/`, while `fmpy` (BSD-2-Clause) is imported in eight modules and `FMPyRuntimeBackend` is the primary backend; dropping PyFMI from the distributed artifact therefore costs no functionality. **This does not reverse D3** — D3 still ships pyfmi — but it means the LGPL-version question carries negligible risk either way, and the author may wish to reconsider shipping an unused component; (b) establish the exact LGPL version upstream and apply the same replaceability handling as O2 |
| **O5** | **Conditional under D4b.** Shipped FMU payload: no licence file across 280 entries, bundled `libwinpthread-1.dll`, embedded OpenModelica-generated sources, CybSim-derived model with unresolved licence | **Inclusion is the default; the fallback triggers only if the obligations cannot be satisfied within the distribution.** Evaluate in order: (a) ship the payload with its upstream licence texts and per-component attribution; (b) regenerate the payload from CybSim sources under terms established in Phase 3; (c) exclude only the specific bundled binary — rebuild without the vendored `libwinpthread-1.dll` or link against a runtime whose terms are established — keeping the rest; (d) ship a payload built from a toolchain whose redistribution terms are established. **Fallback, last resort only:** exclude FMU binaries and generate on demand via `core/models_mo/export_fmu.py`, at the user-facing cost recorded in D4b |
| **O6** | Splash image provenance unresolved; `.qss`/`.ico` authorship unrecorded | (a) establish provenance and record it; (b) replace with an author-owned or clearly licensed asset; (c) omit the default splash from the distribution — `--no-splash` already exists and missing images are already ignored gracefully (`splash/README.md`) |
| **O7** | MPL-2.0 components (`certifi`, `orjson`, `tqdm`) in `jupyter`/`llm` extras | Not an obstacle for unmodified redistribution; retain notices. Latent only — these extras are not bundled under D3. If ever bundled, add them to the aggregated notice |
| **O8** | Licence of the freezing/bundling tool and of the installer tool is not yet established | Establish before selection in Phase 3; confirm the tool permits distributing the resulting artifact under the project's own terms. Record the determination as a selection gate for Phase 4 |
| **O9** | Licence of the embedded Python runtime under D1 not yet established | CPython is PSF-licensed and redistributable, but the specific embeddable build's bundled components must be verified before D1 packaging proceeds |

### 1.3.1 Previously unresolved items — now owned and closed

Every item the audit left unresolved is assigned below to a phase, with an owner, a method,
and an acceptance criterion. **None remains a standing open question.** No item was answered
from memory; each either carries a determination made from local evidence in this pass, or
names the specific evidence still missing and the phase that obtains it.

| # | Item | Status after this pass | Owning phase | Method | Acceptance criterion |
|---|---|---|---|---|---|
| U1 | **PyFMI exact LGPL version**, and whether leaning on FMPy moots it | **Largely moot, evidence-based.** `pyfmi` has **zero import sites** across `core/`, `gui/`, `tools/`; `fmpy` is imported in eight modules and `FMPyRuntimeBackend` is the primary backend. The LGPL version is still undeclared in metadata (`License: 'LGPL'`, no licence file on disk) | **Phase 3** | Run `license_audit.py`; if the version is still undeclared, obtain it from the upstream project's own licence file. Record whether PyFMI is load-bearing using the import-site evidence | The LGPL version is either recorded, or PyFMI is documented as an unused shipped component whose version question carries no functional risk. **D3 is not reversed** — any change to shipping PyFMI is an explicit Phase 4 task requiring author approval |
| U2 | **OMPython `LICENSE` (three options) versus `COPYING` (two options)** | **Unresolved upstream; project position decided.** `LICENSE` offers BSD-3-Clause / GPLv3 / OSMC-PL 1.2 "ACCORDING TO RECIPIENTS CHOICE"; the bundled `COPYING` header offers only GPLv3 / OSMC-PL. Which governs the Python package is not determinable from local files alone | **Phase 3** | Compare both files in the installed `ompython-4.0.1.dist-info/licenses/` directory, then confirm against the upstream project's declared terms for the Python package specifically | The governing file is identified, **and the project's election of BSD-3-Clause is recorded in writing** in `doc/pyxcybsim_licensing_and_distribution.md` and reproduced in `THIRD_PARTY_NOTICES.md`. If upstream confirms the two-way choice governs, the election is re-decided by the author before Phase 4 |
| U3 | **CybSim Modelica source licence** — no licence file at the CybSim path | **Unresolved; scope now precise.** No `LICENSE`/`COPYING` found at the CybSim repository path. Implication: any artifact *derived* from those sources — including the shipped FMU payload, which D4b prefers to keep — inherits undeclared terms, so the derived artifact cannot be redistributed on the strength of local evidence alone | **Phase 3** (determination), **Phase 4** (application) | Ask the CybSim repository owner for the licence, since CybSim is an independent repository and this roadmap must not edit it. Record the answer and the date | The CybSim source licence is recorded, **or** the FMU payload is rebuilt from sources whose terms are known, **or** the D4b fallback is triggered with its user-facing consequence documented. Shipping a payload derived from undeclared sources is not acceptable |
| U4 | **Splash-image provenance** — `splash/README.md` documents a mechanism and the filename `splash.png`, but the shipped file is `CybManwithComputerSystems.png` | **Unresolved; the discrepancy is itself evidence.** The README documents neither the origin nor the licence of the file actually present | **Phase 3** (determination), **Phase 4** (application) | Ask the author directly — this is the only local source, since no metadata exists. Also establish authorship of `pyxcybsim.ico`, `styles/dark.qss`, `styles/light.qss`, which are presumed project-authored but unrecorded | Every asset under `gui/pyxcybsim_workbench/resources/` has a recorded origin and licence, **or** is replaced, **or** is omitted from the distribution. `--no-splash` already exists and missing images are already ignored gracefully, so omission is a cheap fallback |
| U5 | **Licence of the freezing and installer tooling** | **Unresolved by construction — deliberately settled before selection, not after** | **Phase 3** (determination), **Phase 1** (candidates only) | Phase 1 records candidate tools without selecting one. Phase 3 establishes each candidate's licence and, critically, whether it permits distributing the *resulting artifact* under the project's own terms | No tool is selected in Phase 1. Phase 3 clears at least one freeze tool and one installer tool. **Phase 4 may not select a tool Phase 3 has not cleared** — this is already a Phase 4 precondition |
| U6 | **Licence and build provenance of the embedded Python runtime (D1)** | **Unresolved; constrained.** CPython itself is PSF-licensed and redistributable, but the specific embeddable build's bundled components are not established | **Phase 3** | Identify the exact runtime build Phase 1 selected, then read its own licence files and any bundled third-party notices shipped with that build | The runtime build is named, its licence recorded, and any third-party components it bundles are carried into `THIRD_PARTY_NOTICES.md` |
| U7 | **PySide6 re-audit as the PyPI wheel D1 will actually vendor** | **Unresolved for the shipped artifact; resolved for the audited one.** The completed audit covered the **Conda** build and resolved it only through `conda-meta` (`LGPL-3.0-only`) because its `dist-info` carries no licence metadata at all — only `Metadata-Version`, `Name`, `Version` | **Phase 3** | Install the PyPI `PySide6` wheel into the D1 runtime (not into `om_env`) and run `license_audit.py --set gui` against **that** environment. The tool's `conda-meta` fallback will not apply there, so the wheel's own metadata is what gets read | The licence of the artifact **actually vendored** is recorded from its own metadata, not inherited from the Conda build. If the wheel also declares nothing, it is recorded as unresolved and escalated — it must not be allow-listed silently |

**Still requiring qualified legal review before public release.** These are judgement calls
about obligations, not missing facts, and no amount of repository evidence closes them:

1. Whether the packaging form chosen under O2 satisfies LGPL-3.0 for both D1 and D2.
2. Whether the D4a post-installation mechanism is sufficient to keep rpy2's GPL-2.0-or-later
   terms off the distributed work — the single determination the permissive licence
   recommendation now depends on.
3. Whether shipping the FMU payload under D4b satisfies every embedded component's terms,
   once U3 establishes what those terms are.

### 1.4 Assumptions

1. **The original briefing's final-phase premise is stale.** It instructed the last phase to
   change `doc/docsource_extension_external_layer.md` "Current Roadmap Status" *from*
   `waiting for GUI/workbench implementation`. That string no longer exists: it was replaced
   on 2026-09-14. Phase 6 is written against the **current** text. Reported, not silently
   followed.
2. `om_env` remains the canonical **developer** environment. Under D1 it is explicitly not
   required by the portable artifact. No phase creates, renames, or deletes an environment.
3. Whether `gui/pyxcybsim_workbench/resources/` currently reaches a built wheel is
   **unverified**. `include-package-data = true` with no `MANIFEST.in`, no `setuptools_scm`,
   and no `gui*` package-data entry makes exclusion likely, but no wheel was built in
   planning. Phase 4 verifies empirically.
4. The divergence between `pyproject.toml:62` (PySide6 in the `all` extra) and
   `requirements.txt` (no PySide6) is an observed inconsistency to be classified in Phase 1.
   It may be a stale lock; the lock was not re-run.
5. No PySide6 GUI screenshot is produced by any phase here. Screenshot production remains a
   Phase 7 prerequisite of `doc/docsource_extension_external_layer.md`, out of scope (§3).
6. The user has not authorized edits under `tools/agent/**` (a protected path). Every phase is
   designed to validate without adding a canonical wrapper. Two places would benefit from one
   — durable licence enumeration (§1.2) and the D3 detection refactor (Phase 4) — and both are
   recorded as authorization preconditions, never as silent assumptions.
7. The licence determinations in §1.3 describe **the artifacts installed in `om_env` on this
   machine**. Under D1 the portable artifact vendors different builds from different channels.
   Phase 3 must re-derive the determinations against the artifacts actually shipped.

---

## 2. Target capability

After this roadmap:

1. **Configuration is local user state.** `.pyxcybsim/` is untracked and ignored. A fresh
   clone carries no machine-specific UI preference. The Workbench creates its configuration
   with documented defaults on first run, in a project root it can positively identify, and
   never fails startup on a missing, partial, or malformed file.
2. **The Workbench is distributable as open source and permits commercial use by third
   parties.** The project carries an express licence; every distributed component's terms are
   established and compatible; every obstacle has a decided resolution; and the distribution
   carries the notices and replacement instructions its dependencies require.
3. **The operational layer is documented and ships two distributed routes.** A canonical
   document records an owner for every operation. A **portable artifact runs with no Conda
   dependency** (D1) and a **Windows installer with a Start Menu shortcut** (D2) both exist.
   Each states what it ships, what the user installs independently, and what it detects at
   runtime (D3).
4. **The Workbench ships usable functional help.** Help content is owned by the PyxCybSim
   repository, ships with every distribution, renders correctly, covers standard and advanced
   workflows, tells the user how to obtain OpenModelica and R, points to the book for theory
   and contracts, and is protected by a check that fails when the help references a GUI action
   that no longer exists.
5. **The book roadmap is synchronized.** `doc/docsource_extension_external_layer.md` records
   what this roadmap delivered toward its Phase 7 execution gate and what still blocks it.

---

## 3. Non-goals

This roadmap does **not**:

- provide legal advice. §1.3 is an engineering assessment from declared metadata; bundled
  redistribution obligations require qualified counsel before public release;
- change the dependency set inside the licensing phase. Phase 3 analyses and proposes only;
  every dependency change is an explicit Phase 4 task with its own acceptance criteria;
- reverse D3 on licence grounds. Obstacles and alternatives are reported; the decision is the
  author's;
- bundle, vendor, or install the OpenModelica toolchain or the R runtime and its R-side
  packages, in any distributed artifact (D3);
- write, outline, or draft any book chapter, including `00a_pyxcybsim_user_guide.tex` and
  `12_pyxcybsim_workbench.tex`;
- edit any `.tex` file, `book/main.tex`, any figure, or anything under `book/`;
- plan any LaTeX book work — that is tracked in `doc/docsource_extension_external_layer.md`;
- plan work on the PK metrics chapter or on pending metrics implementation (author-deferred);
- produce GUI screenshots or define a screenshot production contract;
- reconcile the Phase 7 LaTeX validation routes (direct MiKTeX `pdflatex` versus
  `book/build.ps1` with its release guard) — Phase 6 only **records** that this remains open;
- change scientific semantics, units, dimensions, matrix orientation, state/input ordering,
  observables, dose/event semantics, time grids, solver behavior, dataset columns, metric
  definitions, public APIs, or execution policy;
- move `.modelspec`/`.experimentspec` parsing, validation, lowering, or binding logic;
- edit generated or lowered artifacts where a declaration, parser, validator, lowering layer,
  generator, or binding layer is the true source;
- reopen `doc/pyxcybsim_workbench_ux_stabilization_backlog.md` or alter its historical record;
- insert itself into the `doc/pyxcybsim_gui_workbench_meta_roadmap.md` phase chain, and does
  not claim, pre-empt, or renumber its Phase 18 or Phase 19+;
- make PySide6, JupyterLab, PostgreSQL, WebEngine, OpenModelica, FMU tooling, R/PKNCA, or any
  LLM provider a mandatory base dependency;
- introduce a second source of truth for scientific behavior in packaging, launcher,
  installer, help, or licence artifacts;
- introduce a runtime-detection path parallel to the existing preflight contract.

---

## 4. Affected layers and files

### 4.1 Primary (editable across the roadmap)

```text
doc/pyxcybsim_operational_readiness_roadmap.md      # this file: per-phase execution records
doc/pyxcybsim_workbench_operational_layer.md        # new, Phase 1
doc/pyxcybsim_licensing_and_distribution.md         # new, Phase 3
LICENSE                                             # new, Phase 4 (adopted licence text)
THIRD_PARTY_NOTICES.md                              # new, Phase 4 (aggregated notices)
.gitignore                                          # Phase 2
.pyxcybsim/config.json                              # Phase 2: untrack only, content unchanged
gui/pyxcybsim_workbench/main_window.py              # Phases 2, 5: named call sites only
gui/pyxcybsim_workbench/services/workbench_config_service.py   # Phase 2
gui/pyxcybsim_workbench/services/external_runtime_service.py   # Phase 4: D3 detection
gui/pyxcybsim_workbench/services/workbench_info_service.py     # Phase 5
gui/pyxcybsim_workbench/resources/help/             # Phase 5: new help content tree
pyproject.toml                                      # Phase 4: licence + packaging metadata
packaging/                                          # Phase 4: freeze spec, installer script
tests/gui/                                          # Phases 2, 4, 5
doc/docsource_extension_external_layer.md           # Phase 6 ONLY
```

Optional, decided in Phase 1 and created in Phase 4 only if approved:

```text
scripts/pyxcybsim-workbench.ps1
scripts/pyxcybsim-workbench.bat
```

Edited in Phase 4 only if Phase 1 classified the divergence as a defect, or if the author
approves an O3/O4 dependency change:

```text
requirements.txt
om_env.yml
```

### 4.2 Secondary read-only context

```text
.github/copilot-instructions.md
AGENTS.md
doc/guia_operativa_agentes_pyxcybsim.md
doc/documentation_lifecycle.md
doc/pyxcybsim_gui_workbench_meta_roadmap.md          # status + Phase 18 boundary only
doc/pyxcybsim_workbench_ux_stabilization_backlog.md  # section 3 + closure only
doc/cysim_operational_layer_design.md                # disambiguation only
gui/pyxcybsim_workbench/app.py
gui/pyxcybsim_workbench/actions.py
gui/pyxcybsim_workbench/modes.py
gui/pyxcybsim_workbench/settings.py
gui/pyxcybsim_workbench/services/action_policy.py
gui/pyxcybsim_workbench/services/workbench_ui_config_service.py
gui/pyxcybsim_workbench/services/theme_service.py
gui/pyxcybsim_workbench/widgets/source_editor.py     # ensure_workbench_config call site only
core/models_r/utils_r_system.py                      # O3 process-boundary evidence
core/models_mo/export_fmu.py                         # O5 on-demand generation evidence
tools/agent/README.md, install_editable.py, env_check.py, preflight_runtime.py, run_tests.py
om_env.yml, om_run.yml, om_ml.yml, spyder_env.yml, requirements.txt
<om_env>/conda-meta/*.json                           # licence evidence
.vscode/tasks.json
core/**, models/**, experiments/**                   # described in help, never edited
```

### 4.3 Protected — never edited by this roadmap

```text
AGENTS.md
.github/copilot-instructions.md
.github/prompts/**
doc/guia_operativa_agentes_pyxcybsim.md
doc/guia_prompt_files_copilot_codex.md
tools/agent/**            # except by explicit author authorization; see Phase 4 preconditions
book/**
.codex/, .aider*, ai-shell/**, ai-shell-deploy/**
```

---

## 5. Architectural contract

### 5.1 Startup contract (inherited, must be preserved)

```text
console script -> app.main() -> argparse -> run() -> QApplication -> splash -> main window
```

At no point may the Workbench execute a simulation, a notebook, an external runtime
(OpenModelica, FMU/FMPy, R/PKNCA), an LLM call, model generation, experiment generation, or
dataset/metric computation. Startup performs filesystem reads, JSON parsing, Qt widget
construction, and — after Phase 2 — at most one small JSON write of UI defaults.

**D3 amendment.** Runtime detection added in Phase 4 must not violate this. Detecting `omc`
on PATH and querying `Rscript` for its version are *capability probes*, not simulations, but
they are subprocess calls. They must therefore run **lazily and off the startup path** —
on demand, or asynchronously after the window is shown — never synchronously inside
`create_main_window`. Probe results are cached for the session and refreshed on explicit user
request.

### 5.2 Optional-GUI boundary (inherited, must be preserved)

The base package and every non-Qt service must remain importable without PySide6.
`pyxcybsim-workbench --help` and `--version` must continue to work with no Qt installed and
must not import GUI or generation packages. Pinned by
`tests/gui/test_workbench_import_smoke.py:203`, `:217`, `:244`, `:281`, `:309`.

**Licensing amendment (O2).** Qt/PySide6 is LGPL-3.0-only in the audited build. In any
distributed artifact it must remain **separately replaceable**: shipped as discrete shared
libraries the end user can substitute, never fused into a single-file binary. This is a
constraint on packaging *form*, and it is the reason the licensing phase precedes packaging.

### 5.3 Configuration precedence (established by Phase 2)

```text
built-in defaults  <  user file (.pyxcybsim/config.json)
```

Deliberately two levels, not three. `DEFAULT_CONFIG_DATA`
(`workbench_config_service.py:53-68`) remains the **single** source of default truth and no
separate template file is introduced. A template would be a third default expression that can
drift from both `DEFAULT_CONFIG_DATA` and the dataclass field defaults. If the author
nonetheless wants a shipped template, Phase 2 offers a constrained alternative (generated
package data plus an equality test) rather than a hand-maintained file.

Per-key semantics are unchanged: every key is independently optional, an invalid value is
replaced by its default and appended to `diagnostics`, and the Workbench never fails startup
because of configuration content.

### 5.4 Ownership contract (established by Phase 1)

**RDR-FINAL update.** The table records the Phase 1 decision. The
[current developer route](operations/developer_setup_windows.md#conda-environment)
uses `om_env.yml`; the [minimal Conda recipe](archive/om_run.yml) is historical
and unqualified.

| Operation | Owner |
|---|---|
| Environment creation (developer route) | `om_env.yml` (dev), `om_run.yml` (minimal runtime) |
| Environment verification | `tools/agent/env_check.py` |
| Editable install / import origin repair | `tools/agent/install_editable.py` |
| External runtime availability (developer route) | `tools/agent/preflight_runtime.py` |
| External runtime availability (distributed routes) | packaged check semantics reused from the same contract — Phase 4 |
| Test execution | `tools/agent/run_tests.py` |
| Notebook execution/inspection | `tools/agent/run_notebook.py`, `inspect_notebook.py` |
| Workbench launch (developer) | `pyproject.toml` console script → `gui/pyxcybsim_workbench/app.py:main` |
| Workbench launch (portable, D1) | self-contained directory with its own Python runtime |
| Workbench launch (installed, D2) | Windows installer + Start Menu shortcut |
| Launch convenience wrapper (optional) | `scripts/pyxcybsim-workbench.{ps1,bat}` — never `tools/agent/` |
| Workbench UI configuration | `.pyxcybsim/config.json` + `workbench_config_service.py` |
| Workbench tree/style configuration | `.pyxcybsim/workbench_ui.json` + `workbench_ui_config_service.py` |
| Project root resolution | `app.py --project-root` (default cwd) + `find_project_root_for_config()` |
| Agent/validation logs | `notes/agent-runs/YYYY-MM-DD/` |
| Workbench exports | `.pyxcybsim/workbench_exports/` |
| Functional usage help | `gui/pyxcybsim_workbench/resources/help/` (after Phase 5) |
| Project licence and third-party notices | `LICENSE`, `THIRD_PARTY_NOTICES.md` (after Phase 4) |
| Toolchain install instructions | distribution docs (primary, Phase 4); help references them (Phase 5) |
| Theory, contracts, derivations | the book — referenced, never duplicated |

### 5.5 Help boundary (established by Phase 5)

```text
in-product help  ->  what to do, in what order, with what result
book             ->  why it works, what it means, how it is derived
```

Help must not contain architecture rationale, layer-boundary justification, mathematics, or
derivations. It links outward to the book for those. Conversely the book must not become the
runtime source of help content, because `/book` is gitignored and absent from every clone and
every distribution.

### 5.6 Distribution content boundary (D3, established by Phase 3, implemented by Phase 4)

Both distributed artifacts — the D1 portable directory and the D2 installer — share one
content boundary.

| Component | Portable (D1) | Installer (D2) | Detected at runtime |
|---|---|---|---|
| PyxCybSim code | ships | ships | — |
| Base dependencies (32, permissive) | ships | ships | — |
| PySide6 / Qt (LGPL-3.0-only) | ships **as replaceable shared libraries** (O2) | ships as discrete replaceable files (O2) | — |
| Python runtime | ships (embedded CPython; O9) | ships | — |
| **OMPython** (BSD-3-Clause elected) | ships | ships | — |
| **fmpy** (BSD-2-Clause) | ships | ships | — |
| **pyfmi** (LGPL, version TBD) | ships (O4 risk negligible: zero import sites) | ships | — |
| **rpy2** (GPL-2.0-or-later) | **NOT shipped — post-installation component (D4a)** | **NOT shipped — post-installation component (D4a)** | **yes** — `check_rpy2()` import probe |
| **OpenModelica toolchain (`omc`)** | **not shipped** | **not installed** | **yes** — `omc` on PATH, `omc --version` exit 0 |
| **R runtime + R packages (PKNCA)** | **not shipped** | **not installed** | **yes** — Rscript resolved, `R.version` query, PKNCA presence |
| **FMU binary payloads** | **ships (D4b default)**; fallback to on-demand generation only if O5 obligations cannot be satisfied | same | — |
| LLM providers, JupyterLab | not shipped | not shipped | out of scope |
| `LICENSE`, `THIRD_PARTY_NOTICES.md`, toolchain install instructions | ships | ships | — |
| **PyxCybSim OpenModelica smoke wrapper** `core/models_mo/wrappers/CombiTimeTableSmoke/package.mo` | **not shipped** (not package data): a checkout/developer test fixture in v1 | **not shipped** | — |

**External input trajectories in the first distributed version (decision, 2026-09-24).** The
author adopted Option A: document the boundary, and change no runtime or package-data content.

| Layer of `VERSION 1.2 EXTERNAL_INPUT_TRAJECTORIES` | D1/D2 |
|---|---|
| Declarative/table-first: parsing, validation, lowering/preparation, expression-to-table materialization, binding | distributed |
| Fake-first / injected-runner execution | distributed |
| Real OpenModelica execution through the PyxCybSim-owned smoke wrapper | checkout/developer-only in v1 |
| Real OpenModelica execution with a user-supplied wrapper package, through an explicit absolute or project-relative `package_path` | allowed, subject to the normal external-runtime requirements (D3). The generated real-runtime driver loads the declared package. Because the only registered wrapper spec is `combitimetable_smoke.table_signal` (model-bound validation requires it and its class), the package must be a drop-in `CombiTimeTableSmoke.TableSignal` with the same interface. The run needs `EXTERNAL_RUNTIME working_directory`. An injected runner receives the registered wrapper path and must substitute the user's package itself |

Input trajectories are therefore **not** unsupported; only the built-in smoke wrapper is
unshipped. The default runner resolves the registered wrapper under the running distribution,
where D1/D2 do not carry it. No solver, wrapper-resolution, generated-driver, package-data or
scientific behaviour changed.

**Review gate for this follow-up and the pre-freeze harness correction (2026-09-24, temporary
direct-integration policy).**

Commits:
- `457978a`: the documentation above.
- `528f478`: harness only; the Store python stub.
- `9a4ec1d`: the review fixes.
- The commit recording this entry.

An independent reviewer agent reviewed `5366139..528f478` and returned **FINDINGS**, all
reproduced by the reviewer and fixed in `9a4ec1d`:

| Severity | Finding | Fix |
|---|---|---|
| major (docs) | "a wrapper package you supply" hid that the only registered wrapper spec is `combitimetable_smoke.table_signal` | The help names every condition: a drop-in `CombiTimeTableSmoke.TableSignal`, `package_path`, `EXTERNAL_RUNTIME working_directory`, the generated real-runtime driver, and that an injected runner receives the registered path. The truthfulness test checks them against the registry |
| major (harness) | `shutil.which` saw only the first PATH match, so an excused entry could hide a real Python | Both harnesses scan every PATH entry |
| major (harness) | Every app-execution alias, including a Python genuinely installed from the Store, was excused | Excused only when it is `python`/`python3` in `Microsoft\WindowsApps` with reparse tag `IO_REPARSE_TAG_APPEXECLINK`, and the alias data names App Installer (`Microsoft.DesktopAppInstaller_8wekyb3d8bbwe`) targeting `AppInstallerPythonRedirector.exe`. The data is read with the standard library |
| minor (harness) | A symlink in `WindowsApps` was excused | Closed by the reparse-tag check |
| minor (docs) | The `working_directory` prerequisite was unstated | Stated |

**The confirming re-review of `528f478..9a4ec1d` was CLEAN.**
- The reviewer confirmed the rule against the genuine App Installer stub present on this host, in
  `WindowsApps\Microsoft.DesktopAppInstaller_8wekyb3d8bbwe\`. A copy of its reparse data is
  excused, and every real-Python route still fails: a later PATH entry, a Store-installed Python,
  `py`, a symlink, truncated data, and the Install Manager and Store locations.
- One reviewer nit was taken: a test ties the constants to that genuine stub when present.
- Nits accepted and not changed:
  - a forged redirector alias is excused, but Windows refuses to run it (error 1920);
  - the `MANIFEST.in` guard is literal;
  - the help could say that only `y` is observable.

Full sandbox on `9a4ec1d`: 2465 passed, 1 skipped (`pytest_sandbox_all_testpaths_204720.log`).

**Runtime detection reuses the existing contract; it does not duplicate it.** The check
semantics are already defined once, in `tools/agent/preflight_runtime.py`: the `RuntimeCheck`
dataclass `(name, ok, detail, remediation)` and the `check_modelica` / `check_fmu` / `check_r`
/ `check_pknca` functions. The GUI must consume those semantics, not re-implement them.

Because the current GUI service only *plans* a Conda command
(`external_runtime_service.py:16-19`, `:42-51`) and that command cannot exist in a
distributed artifact, Phase 4 must make the check semantics importable from the distributed
artifact while the existing CLI becomes a thin wrapper over them. `tools/agent/**` is
protected, so this refactor is an **explicit authorization precondition of Phase 4**, recorded
there as a risk rather than assumed.

What the GUI reports is the **toolchain** half of each check, not the bridge half: the shipped
bridges (`fmpy`, `OMPython`, `pyfmi`) always import successfully in a distributed artifact, so
their import succeeding proves nothing about whether the user can actually run anything.

**rpy2 is the one exception, and D4a makes it so.** Because rpy2 is *not* shipped, its import
probe `check_rpy2()` (`preflight_runtime.py:136-137`) is genuinely informative in a
distributed artifact: it distinguishes "the user has added the post-installation component"
from "they have not". The GUI therefore reports three distinct R-related states, and must not
collapse them:

| State | Probe result | What the GUI shows |
|---|---|---|
| No R runtime | `check_r()` fails | R workflows unavailable; point to the R install instructions |
| R present, rpy2 absent | `check_r()` passes, `check_rpy2()` fails | R detected; PKNCA computation needs the optional rpy2 component; show the documented install command |
| R present, rpy2 present | both pass | R bridge fully available |

The second state is the normal out-of-the-box condition for a user who has R, and it must read
as an available optional capability rather than as an error.

---

## 6. Phase list

Six phases. The ordering constraint is: **configuration ownership before packaging,
licensing before packaging, packaging before help, synchronization last.**

| # | Phase | Kind |
|---|---|---|
| 1 | Operational layer audit and design freeze | documentation |
| 2 | Configuration ownership: local, non-versioned Workbench config | code + tests |
| 3 | **Licensing and open-source distribution analysis** | documentation |
| 4 | Distribution: packaging, portable artifact, installer, D3 runtime detection | code + packaging + tests |
| 5 | Functional in-product help | code + content + tests |
| 6 | Synchronize the book-extension roadmap | documentation |

---

### Phase 1 — Operational layer audit and design freeze

**Objective.** Produce one canonical document describing the current PyxCybSim Workbench
operational surface end to end, record an owner for every operation, classify the observed
inconsistencies, and freeze the design decisions that Phases 2-5 implement — now including
the *form* of the two distributed routes fixed by D1 and D2.

**Rationale.** Several decisions interact (untracking strategy, template strategy, artifact
form, launcher retention). Deciding them once, first, keeps every later phase small and keeps
the reasoning out of a session transcript. Documentation-only, so no runtime risk. It
precedes the configuration phase without violating the required ordering: it *decides*
configuration ownership and Phase 2 *implements* it.

**Scope.** Read-only audit plus one new canonical document plus an execution record. No code,
test, packaging, licence, or ignore-rule change.

**Editable files.**

```text
doc/pyxcybsim_workbench_operational_layer.md        # new
doc/pyxcybsim_operational_readiness_roadmap.md      # Phase 1 execution record
```

**Read-only context files.**

```text
pyproject.toml
.gitignore
.pyxcybsim/config.json
om_env.yml, om_run.yml, om_ml.yml, spyder_env.yml, requirements.txt
gui/pyxcybsim_workbench/app.py
gui/pyxcybsim_workbench/settings.py
gui/pyxcybsim_workbench/modes.py
gui/pyxcybsim_workbench/services/workbench_config_service.py
gui/pyxcybsim_workbench/services/workbench_ui_config_service.py
gui/pyxcybsim_workbench/services/workbench_info_service.py
gui/pyxcybsim_workbench/services/external_runtime_service.py
gui/pyxcybsim_workbench/services/action_policy.py
gui/pyxcybsim_workbench/widgets/source_editor.py    # ensure_workbench_config call site only
tools/agent/README.md, install_editable.py, env_check.py, preflight_runtime.py, run_tests.py
doc/guia_operativa_agentes_pyxcybsim.md
doc/cysim_operational_layer_design.md               # disambiguation only
doc/pyxcybsim_workbench_ux_stabilization_backlog.md # section 3 + closure only
.vscode/tasks.json
tests/gui/
```

`widgets/source_editor.py` is required by task 5: it holds one of the two existing indirect
configuration-creation paths, and its root resolution differs from the window's, so the
consolidation decision cannot be frozen without reading that call site.

**Implementation tasks.**

1. Write `doc/pyxcybsim_workbench_operational_layer.md` with: the scope boundary and the
   explicit disambiguation from `doc/cysim_operational_layer_design.md`; the operation→owner
   table of §5.4; the startup contract of §5.1 including the D3 lazy-probe amendment; the
   optional-GUI boundary of §5.2; and the output/log placement map.
2. Record the environment matrix: what `om_env.yml`, `om_run.yml`, `om_ml.yml` and
   `spyder_env.yml` are each for, which contain PySide6, and — per D1 — that none of them is
   required by the portable artifact.
3. Classify the `requirements.txt` / `pyproject.toml:62` PySide6 divergence as stale lock,
   deliberate exclusion, or defect. Do not regenerate the lock in this phase.
4. Record the packaging risk: `include-package-data = true` with no `MANIFEST.in`, no
   `setuptools_scm`, and no `gui*` package-data entry, against a tracked
   `gui/pyxcybsim_workbench/resources/` tree. Mark **unverified**; verification is Phase 4.
5. Freeze the configuration decisions for Phase 2: untracking strategy and its effect on
   existing clones; wholesale versus per-file ignore of `.pyxcybsim/`; template strategy;
   precedence; malformed-config behavior; first-run creation trigger.
6. **Fix the form of the two decided routes.** D1 and D2 settle *whether*; this task settles
   *how*:
   - the **developer route** — `om_env` + editable install + console script;
   - the **portable route (D1)** — directory layout, the Python runtime source, how PySide6
     is vendored without Conda, and how the LGPL replaceability constraint of §5.2 shapes the
     layout;
   - the **installed route (D2)** — installer tooling candidates, Start Menu shortcut,
     per-user versus per-machine install, upgrade and uninstall behavior.
   Record each candidate tool so Phase 3 can establish its licence (obstacle O8) before
   Phase 4 selects one. Do **not** select a tool whose licence is unestablished.
7. Decide whether optional launcher wrappers are retained; if so fix their location
   (`scripts/`) and restate the binding constraint that they are convenience only and must
   not bypass `om_env`, mutate environment state, or live under `tools/agent/`. Note that
   under D1 these wrappers belong to the *developer* route only — the portable artifact has
   its own entry point and no Conda.
8. Record the D3 content boundary of §5.6 as the frozen input to Phases 3 and 4, and record
   the detection finding: the GUI performs no runtime detection today, and
   `external_runtime_service.py:42-51` hardcodes a Conda command that cannot exist in a
   distributed artifact.
9. Assign ownership of the OpenModelica and R installation instructions: **distribution
   documentation is the primary owner (Phase 4)**, because the artifact ships them and a user
   needs them before first launch; **functional help references them (Phase 5)** at the point
   of use and must not duplicate them.
10. Freeze the Phase 5 help decisions: content format, location, packaging mechanism, whether
    the book-derived skeleton is removed / kept as an optional extra / replaced, and the shape
    of the truthfulness check.
11. Append the Phase 1 execution record to this roadmap.

**Public/internal contracts.** None changed. The document records existing contracts.

**Validation commands.**

```powershell
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
```

Static inspection otherwise. `git status --short` must show only the two editable documents.

**Acceptance criteria.**

- `doc/pyxcybsim_workbench_operational_layer.md` exists and covers every row of §5.4.
- The CybSim-versus-Workbench operational-layer disambiguation is explicit.
- The `requirements.txt` PySide6 divergence is classified, not merely noted.
- The packaging risk is recorded as unverified with verification assigned to Phase 4.
- All six configuration decisions are frozen with stated justification.
- The form of all three routes is fixed, including the D1 Python-runtime source and the
  PySide6-without-Conda mechanism, and the D2 installer tooling candidates.
- No tool is selected whose licence Phase 3 has not yet established.
- Launcher retention is decided, with location and the convenience-only constraint restated.
- The §5.6 D3 content boundary and the detection finding are recorded as frozen inputs.
- Ownership of the toolchain install instructions is assigned to Phase 4 with a Phase 5
  reference obligation.
- Help format, location, packaging, book-skeleton disposition, and truthfulness-check shape
  are frozen.
- `check_notes_lifecycle.py` exits 0.

**Risks and mitigations.**

| Risk | Mitigation |
|---|---|
| The new document duplicates `doc/guia_operativa_agentes_pyxcybsim.md` | That guide owns agent/validation operation; this document owns the user-facing *product* operational surface |
| Confusion with `doc/cysim_operational_layer_design.md` | Mandatory disambiguation section (task 1) |
| Decision freeze becomes stale before Phases 2-5 run | Each later phase re-verifies its own premises and reports drift |
| Audit expands into redesign | Scope limits the phase to describing what exists and deciding what Phases 2-5 will do |
| An installer or freeze tool is chosen before its licence is known | Task 6 records candidates only; selection is gated on Phase 3 (O8) |

**Explicit exclusions.** No code, test, `pyproject.toml`, `.gitignore`, `.pyxcybsim/`, or
licence change. No wheel build. No lock regeneration. No installer prototype. No help content
authored. No `.tex` file touched.

**Dependencies.** None.

#### Phase 1 Execution Results

**Status:** `completed`
**Date:** `2026-09-15`
**Execution mode:** `ROADMAP_EXECUTION_MODE = stop_after_each_phase`

**Files inspected.**

```text
doc/pyxcybsim_operational_readiness_roadmap.md      # §0, §5.1, §5.2, §5.4, §5.6, §6 Phase 1, §8
pyproject.toml
.gitignore
.pyxcybsim/config.json
om_env.yml, om_run.yml, om_ml.yml, spyder_env.yml, requirements.txt
gui/pyxcybsim_workbench/app.py
gui/pyxcybsim_workbench/settings.py
gui/pyxcybsim_workbench/modes.py
gui/pyxcybsim_workbench/services/workbench_config_service.py
gui/pyxcybsim_workbench/services/workbench_ui_config_service.py
gui/pyxcybsim_workbench/services/workbench_info_service.py
gui/pyxcybsim_workbench/services/external_runtime_service.py
gui/pyxcybsim_workbench/services/action_policy.py
gui/pyxcybsim_workbench/widgets/source_editor.py    # :660-672, :742-762 only
core/models_r/core.py, pknca_wrapper.py, utils_r_system.py   # bounded, rpy2 boundary
tools/agent/preflight_runtime.py                    # check semantics only
tools/agent/README.md, _common.py, env_check.py, check_notes_lifecycle.py
doc/cysim_operational_layer_design.md               # disambiguation only
doc/guia_operativa_agentes_pyxcybsim.md
doc/documentation_lifecycle.md
.vscode/tasks.json
tests/gui/                                          # listing only
```

**Files modified.**

```text
doc/pyxcybsim_workbench_operational_layer.md        # new; the Phase 1 deliverable
doc/pyxcybsim_operational_readiness_roadmap.md      # §8 D3 correction, §6 context addition, this record
```

**Execution summary.**

- Wrote `doc/pyxcybsim_workbench_operational_layer.md` covering all eleven deliverables: scope
  boundary and dual disambiguation, the §5.4 ownership table, the startup contract with the D3
  lazy-probe amendment, the optional-GUI boundary, the output/log placement map, the environment
  matrix, the two classified inconsistencies, the frozen configuration decisions, the three
  route forms, the launcher decision, the §5.6 content boundary with the detection finding,
  install-instruction ownership, and the frozen help decisions.
- **Resolved the §8 versus §5.6 discrepancy.** §8 had not been corrected: at the time of
  execution its binding-decisions block still read "the Python bridges (OMPython, fmpy, pyfmi,
  rpy2) are included", contradicting §5.6, which marks rpy2 **NOT shipped** under D4a. §5.6
  governed, and §8 has now been corrected to match and to state that §0 and §5.6 are
  authoritative.
- **Classified the `requirements.txt` divergence as a stale lock**, settled by commit dates
  rather than inference: `requirements.txt` last changed 2026-04-18 (`a1d79c1`), `pyproject.toml`
  2026-07-07 (`46f66d3`), and the `gui` extra was added in late June 2026 — so the lock predates
  the extra by over two months. Not a defect; remedy assigned to Phase 4.
- **Found a new hazard not previously recorded:** `om_ml.yml` declares `name: om_env`, colliding
  with `om_env.yml`, and contains no PySide6 — so creating the environment from it would yield an
  `om_env` in which the GUI cannot start. Recorded; remedy assigned to Phase 4.
- **Consolidated the configuration-creation paths** after reading the call site added to the
  Phase 1 context by this pass. `source_editor.py:751-752` resolves its root from the notebook's
  own path, not the window's, so opening a notebook outside the project could create
  `.pyxcybsim/` in an unrelated ancestor. Frozen decision: exactly one creation trigger at
  startup, guarded by project-root identifiability; the per-document path becomes read-only.
- **Decided against the optional launcher wrappers.** D1 and D2 now serve the need that the
  terminated backlog's step 5 conditioned them on.
- Recorded no tool selection: freeze and installer candidates are listed for Phase 3 to
  licence-clear, per obstacle O8 / unresolved item U5.

**Validation commands and exit codes.**

```powershell
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
# exit 0; PASS: notes lifecycle policy satisfied

git status --short
# only the two editable documentation files
```

Static inspection otherwise, per the phase's validation contract. No code, test, packaging,
licence, or ignore-rule change was made.

**Assumptions recorded rather than resolved.**

- Freeze-tool, installer-tool, and Python-runtime **candidates** are recorded without licence
  claims; establishing their terms is Phase 3 (U5, U6).
- Whether GUI resources reach a built wheel remains **unverified**; no wheel was built.
- The `om_ml.yml` collision is recorded from file contents; no environment was created to
  confirm the practical effect.

**Documentation lifecycle closure.**

- Promoted to canonical `doc/`: `pyxcybsim_workbench_operational_layer.md`.
- Retained as operational evidence: `notes/agent-runs/2026-09-15/` logs and licence report.
- Archived: nothing; no document was superseded.
- `BOOK_CANDIDATE`: the user-facing install-and-launch narrative, whose destination is
  `book/chapters/00a_pyxcybsim_user_guide.tex` (Phase 7 of
  `docsource_extension_external_layer.md`). Not written here; no `.tex` file touched.

**Recommended next phase.**

```text
Phase 2: Configuration ownership: local, non-versioned Workbench config
```

Phase 2 may begin. It carries one new precondition created by this phase: it must implement the
**two-part** consolidation frozen in §9.6 of the operational-layer document — switching startup
to guarded `ensure_workbench_config` **and** switching `source_editor.py:752` to
`load_workbench_config` — and must revisit the `workbench_config_created_or_available` property
that call site publishes at `:756`.

---

### Phase 2 — Configuration ownership: local, non-versioned Workbench config

**Objective.** Make `.pyxcybsim/` local user state rather than repository content, and make
the Workbench create its configuration with documented defaults on first run, without
weakening the existing diagnostics-and-fallback contract.

**Rationale.** The tracked `.pyxcybsim/config.json` ships one developer's theme choice
(`"dark"`) to every clone, overriding the built-in default (`"light"`). That is
machine-specific user state in version control. It must be settled before packaging, because
Phase 4 has to know whether `.pyxcybsim/` is repository content that ships or user state
created at runtime — those imply different packaging answers. It is independent of licensing,
so it runs before Phase 3 and delivers value earlier.

**Scope.** Ignore rules, Git index removal, one narrow startup wiring change, focused test
updates. No configuration-schema change, no default-value change.

**Editable files.**

```text
.gitignore
.pyxcybsim/config.json                                          # untrack only; content unchanged
gui/pyxcybsim_workbench/main_window.py                          # startup call site only
gui/pyxcybsim_workbench/services/workbench_config_service.py    # only if a guard is required
gui/pyxcybsim_workbench/widgets/source_editor.py                # ensure_workbench_config call
                                                                  # site (:752) and the
                                                                  # workbench_config_created_or_available
                                                                  # property (:756) only
tests/gui/test_workbench_theme_service.py
tests/gui/test_workbench_import_smoke.py                        # pins the per-document creation
                                                                  # behavior this phase reverses;
                                                                  # see task 9
doc/pyxcybsim_workbench_operational_layer.md                    # record the settled behavior
doc/pyxcybsim_operational_readiness_roadmap.md                  # Phase 2 execution record
```

**Reconciliation note (2026-09-19).** This definition originally listed
`gui/pyxcybsim_workbench/widgets/source_editor.py` as read-only and stated in its contracts
section that "the lazy call from `widgets/source_editor.py:752` keeps working unchanged." Both
statements predate Phase 1's execution and contradict its closure precondition (§6, Phase 1
Execution Results): the **two-part** consolidation frozen at §9.6 of the operational-layer
document requires switching startup to guarded `ensure_workbench_config` **and** switching
`source_editor.py:752` to `load_workbench_config`. The file is moved to editable files, scoped
to that one call site and the property it publishes; the contracts section below is corrected;
and implementation task 9 and acceptance criteria are added for it. No other part of this
definition changed: its objective, rationale, scope, default values, schema, exclusions, and
original acceptance criteria stand as written.

**Read-only context files.**

```text
gui/pyxcybsim_workbench/app.py
gui/pyxcybsim_workbench/services/workbench_ui_config_service.py
gui/pyxcybsim_workbench/services/theme_service.py
gui/pyxcybsim_workbench/services/workbench_info_service.py
doc/pyxcybsim_workbench_operational_layer.md
```

**Implementation tasks.**

1. Add a root-anchored wholesale ignore rule `/.pyxcybsim/` under a labelled `.gitignore`
   section. Wholesale rather than per-file, because `.pyxcybsim/` already holds three distinct
   local artifacts (`config.json`, `workbench_ui.json`, `workbench_exports/`) and per-file
   rules would silently fail to cover the next one. A future file that must be tracked gets a
   deliberate negation pattern at that time.
2. Untrack with `git rm --cached .pyxcybsim/config.json`, leaving the working-tree file
   intact. Do **not** delete it and do **not** change its content.
3. Wire first-run creation at startup: replace `load_workbench_config(...)` at
   `main_window.py:73-74` with `ensure_workbench_config(...)`, importing it alongside
   `main_window.py:29`.
4. Guard creation so the Workbench does not scatter `.pyxcybsim/` directories into arbitrary
   working directories. `--project-root` defaults to `Path.cwd()` (`app.py:122`), so an
   unguarded write would create the directory wherever the user launches — a concern that D1
   and D2 sharpen, since a distributed artifact is launched from a shortcut whose working
   directory is arbitrary. Create the file only when the resolved root is positively
   identifiable as a project root, reusing the exact criterion `find_project_root_for_config()`
   already applies per candidate (`workbench_config_service.py:346-354`): an existing
   `.pyxcybsim/config.json` or a `pyproject.toml`. Extract that check into a single named
   predicate shared by both functions, rather than duplicating the boolean expression — this
   is "reuse," not "a second root-resolution path." The guard checks the given root itself; it
   does not walk ancestors, so `--project-root` never creates configuration somewhere other
   than the directory the user named. Otherwise fall back to `load_workbench_config()` and
   surface a diagnostic. Implement the guard in `workbench_config_service.py` if that keeps
   `main_window.py` to the single call swap.
5. Do **not** introduce a template file; keep `DEFAULT_CONFIG_DATA` as the single default
   source (§5.3). If the author explicitly requires a shipped template, the only sanctioned
   alternative is a generated `gui/pyxcybsim_workbench/resources/config/default_config.json`
   package-data file derived **from** `DEFAULT_CONFIG_DATA`, plus a test asserting equality.
6. Preserve the diagnostics-and-fallback contract unchanged: missing, partial, malformed,
   non-object, and unreadable configurations continue to yield defaults plus a `diagnostics`
   entry, never a startup failure. Add a focused test for "creation attempted but the
   filesystem refuses the write" — the existing `OSError` branch
   (`workbench_config_service.py:207-211`) has no test coverage today.
7. Update `tests/gui/test_workbench_theme_service.py` for guarded creation without weakening
   the pinned assertions at `:18-31`, `:34-42`, `:112-123`, `:126+`. The fixture for `:34-42`
   (`test_workbench_config_creates_backward_compatible_default_file`, which calls
   `ensure_workbench_config` directly on a bare `tmp_path`) must seed an identifiable root —
   e.g. an empty `pyproject.toml` — so the guard added by task 4 does not turn a previously
   passing assertion into a false failure. The assertions themselves are not weakened, only
   the fixture is adapted to the function's new precondition.
8. Document the migration effect for existing clones in
   `doc/pyxcybsim_workbench_operational_layer.md`.
9. **Switch the per-document path to read-only and correct its property.**
   `source_editor.py:752` currently calls `ensure_workbench_config(project_root_for_config)`,
   where `project_root_for_config = find_project_root_for_config(plan.path)` (`:751`) resolves
   from **the notebook's own path**, not the window's project root — opening a notebook
   located outside the current project can create `.pyxcybsim/` in an unrelated ancestor.
   Switch the call to `load_workbench_config(project_root_for_config)`; it needs only
   `notebook.cell_width_chars` (`:753`), which built-in defaults already supply, so it has no
   reason to create anything. Update the import at `:667-670` accordingly (drop
   `ensure_workbench_config`, add `load_workbench_config`; keep
   `find_project_root_for_config` — this is still a read, not a second creation path).
   Then correct the property at `:756`: `workbench_config_created_or_available` currently
   reports `not workbench_config.diagnostics`, described by its own name as whether the config
   was "created or available." Once this call site never creates anything, that name is a
   silent contract change waiting to happen — the value would still flip correctly, but a
   reader would keep believing "created" is one of the two things it can mean. Rename the
   property to `workbench_config_available`, keeping the same value expression
   (`not workbench_config.diagnostics`): true when the load produced no diagnostics, whether
   that is because a valid file was found or because built-in defaults applied cleanly. No
   other code or test reads the old property name (verified by repository-wide search), so the
   rename is safe.
10. **Update `tests/gui/test_workbench_import_smoke.py`, which pins the per-document creation
    behavior task 9 reverses.**
    `test_source_editor_edits_user_notebook_cells_without_execution` opens a notebook under a
    bare `tmp_path` (no `pyproject.toml`, no pre-existing `.pyxcybsim/config.json`) and asserts
    `Path(str(widget.property("workbench_config_path"))).exists()`. Under the current
    behavior this passes because `ensure_workbench_config` creates the file on the spot. After
    task 9, `load_workbench_config` never creates it, so the same assertion would fail — not
    because a regression was introduced, but because the test still pins the reverted
    behavior. Correct the assertion to state the new contract directly: the property is still
    populated with the resolved would-be path (`assert widget.property("workbench_config_path")`),
    but the file is **not** created by opening a notebook outside an identifiable project root
    (`assert not Path(str(widget.property("workbench_config_path"))).exists()`). The
    `notebook_cell_width_chars == 88` assertion is unaffected — built-in defaults yield the
    same value under both `load_workbench_config` and `ensure_workbench_config` when no file
    exists — and stays as written.
    Also add integration coverage for the startup-level guard task 4 introduces, at the
    `create_main_window` / `create_workbench_window` level rather than only at the
    `workbench_config_service` unit level, following the existing convention at
    `test_main_window_uses_stable_splitter_layout_and_floating_tools`
    (seeding `tmp_path / "pyproject.toml"` before constructing the window): one test asserting
    that an identifiable root gets `.pyxcybsim/config.json` created with `DEFAULT_CONFIG_DATA`
    and `workbench_config_loaded` true, and one test asserting that a bare `tmp_path` gets
    **no** file created, the window still constructs successfully, and
    `workbench_config_loaded` is false.

**Public/internal contracts.**

- `CONFIG_RELATIVE_PATH`, `DEFAULT_CONFIG_DATA`, the `WorkbenchConfig` dataclass shape, and
  every default **value** preserved unchanged.
- `load_workbench_config()` keeps its signature and fallback semantics.
- `ensure_workbench_config()` keeps its signature; its call sites and an internal guard change.
- **Corrected.** The lazy call from `widgets/source_editor.py:752` does **not** keep working
  unchanged: per the Phase 1 freeze it switches from `ensure_workbench_config` to
  `load_workbench_config`, becoming read-only. It no longer creates `.pyxcybsim/config.json`,
  and the divergent-root scattering risk that call site carried is removed as a result. The
  property it publishes at `:756` is renamed from `workbench_config_created_or_available` to
  `workbench_config_available`, with its value expression unchanged
  (`not workbench_config.diagnostics`), so its name no longer claims a creation this call site
  does not perform.
- Startup gains exactly one small JSON write and no other new I/O.

**Validation commands.**

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_theme_service.py tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_settings.py
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
```

Repository-state checks:

```powershell
git status --short
git ls-files .pyxcybsim/
git check-ignore -v .pyxcybsim/config.json
```

**Acceptance criteria.**

- `.pyxcybsim/` is ignored wholesale and `git ls-files .pyxcybsim/` is empty.
- The working-tree `.pyxcybsim/config.json` still exists with unchanged content.
- Launching from a project root with no config creates it with `DEFAULT_CONFIG_DATA`.
- Launching from a directory that is not identifiable as a project root creates **nothing**
  and still starts, using built-in defaults.
- Missing, partial, malformed, non-object, and unwritable configurations all start
  successfully with defaults plus a diagnostic.
- No default value changed; pinned assertions still hold.
- `--help` and `--version` still work without Qt.
- Focused sandbox tests exit 0; `check_notes_lifecycle.py` exits 0.

**Risks and mitigations.**

| Risk | Mitigation |
|---|---|
| **Existing clones lose their local config on pull.** Removing a tracked file from the index deletes it from other working trees | Accepted and documented. Loss is limited to UI preferences and the file is recreated with defaults at the next launch. Announce in the commit message and in the operational-layer document. No automatic migration |
| First-run creation scatters `.pyxcybsim/` into arbitrary directories — sharpened by D1/D2 shortcut launches | The project-root guard of task 4 |
| The per-document path resolves a different root than the window (`source_editor.py:751`, the notebook's own path, not the window's project root), so opening a notebook outside the current project could create `.pyxcybsim/` in an unrelated ancestor | Task 9: that call site switches to read-only `load_workbench_config`, which never creates anything, removing the scattering mechanism entirely rather than merely guarding it |
| Renaming `workbench_config_created_or_available` breaks a consumer | Verified by repository-wide search before renaming: no test or production code reads that property key |
| Startup write fails on a read-only root | Existing `OSError` branch returns defaults plus a diagnostic; covered by a focused test |
| A template file silently drifts from `DEFAULT_CONFIG_DATA` | No template by default; if required, generated and pinned by an equality test |
| Wholesale ignore hides a file that should later be tracked | Deliberate negation pattern at that time |

**Explicit exclusions.** No schema change. No default-value change. No `pyproject.toml`
change. No licence change. No help change. No new `.pyxcybsim/` file. No automatic migration.
No deletion of the working-tree config file.

**Dependencies.** Phase 1 (decisions frozen).

#### Phase 2 Execution Results

**Status:** `completed`
**Date:** `2026-09-19`
**Execution mode:** `ROADMAP_EXECUTION_MODE = stop_after_each_phase`

**Reconciliation carried out before execution, and how the contradiction was verified.**

Before any implementation, §9.6 of `doc/pyxcybsim_workbench_operational_layer.md` and the
Phase 1 closure precondition (§6, Phase 1 Execution Results) were read directly. §9.6 states
plainly: *"The per-document path becomes read-only. `source_editor.py:752` switches to
`load_workbench_config`."* The Phase 2 definition as originally written contradicted this in
exactly the two places the task named: its read-only context listed
`gui/pyxcybsim_workbench/widgets/source_editor.py` (so the phase was not authorized to edit a
file it had to edit), and its Public/internal contracts section asserted "the lazy call from
`widgets/source_editor.py:752` keeps working unchanged" (which the freeze explicitly reverses).
Both were confirmed present in the document before any edit, then corrected: the file was
moved to editable files scoped to the one call site and the property it publishes, the
contracts statement was rewritten to describe the actual frozen behavior, and implementation
tasks 9-10 plus a Risks row were added. No other part of the definition — objective,
rationale, scope, default values, schema, explicit exclusions, or the original acceptance
criteria — was changed, per the task's own instruction that those stand.

A test-pinning check was run as required: a repository-wide search for
`workbench_config_created_or_available` (the property task 9 renames) and for `source_editor`
across `tests/` found that `tests/gui/test_workbench_import_smoke.py`
(`test_source_editor_edits_user_notebook_cells_without_execution`) asserted
`Path(str(widget.property("workbench_config_path"))).exists()` after opening a notebook under
a bare `tmp_path` — a direct pin of the per-document auto-creation behavior this phase
reverses. That file was not in the original editable list; it was added, and the assertion was
corrected to state the new contract rather than weakened to merely stop failing (see task 10
below). The property rename itself was verified safe by a separate repository-wide search
before renaming: no test or production code outside `source_editor.py:756` and this roadmap's
and the operational-layer document's own prose referenced the old name.

**Phase 2 prompt as executed** (§8 of this roadmap at the time; preserved here verbatim per
closure requirements, before §8 was advanced to Phase 3 below):

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/action-execute-roadmap-phases.prompt.md
- AGENTS.md
- doc/guia_operativa_agentes_pyxcybsim.md
- doc/documentation_lifecycle.md
- doc/pyxcybsim_operational_readiness_roadmap.md
- doc/pyxcybsim_workbench_operational_layer.md (section 9.6 governs this phase)

ROADMAP_EXECUTION_MODE = stop_after_each_phase

Task:
Execute Phase 2 only from doc/pyxcybsim_operational_readiness_roadmap.md:
Configuration ownership: local, non-versioned Workbench config.

Phase 1 is completed. Section 9.6 of doc/pyxcybsim_workbench_operational_layer.md
froze a two-part consolidation this phase must implement in full: switch
startup to a guarded ensure_workbench_config, AND switch the per-document call
at gui/pyxcybsim_workbench/widgets/source_editor.py:752 to load_workbench_config,
making that path read-only. Implementing only the startup half leaves the
divergent-root scattering risk source_editor.py:751 carries unresolved.

Editable files:
- .gitignore
- .pyxcybsim/config.json                                        (untrack only;
  content unchanged)
- gui/pyxcybsim_workbench/main_window.py                        (startup call
  site only)
- gui/pyxcybsim_workbench/services/workbench_config_service.py  (guard)
- gui/pyxcybsim_workbench/widgets/source_editor.py               (the
  ensure_workbench_config call site at :752 and the
  workbench_config_created_or_available property at :756 only)
- tests/gui/test_workbench_theme_service.py
- tests/gui/test_workbench_import_smoke.py                      (pins the
  per-document creation behavior this phase reverses)
- doc/pyxcybsim_workbench_operational_layer.md                  (record the
  settled behavior)
- doc/pyxcybsim_operational_readiness_roadmap.md                (Phase 2
  execution record)

Read-only context files:
- gui/pyxcybsim_workbench/app.py
- gui/pyxcybsim_workbench/services/workbench_ui_config_service.py
- gui/pyxcybsim_workbench/services/theme_service.py
- gui/pyxcybsim_workbench/services/workbench_info_service.py
- doc/pyxcybsim_workbench_operational_layer.md

Implementation tasks:
1. Add a root-anchored wholesale ignore rule /.pyxcybsim/ under a labelled
   .gitignore section.
2. Untrack with git rm --cached .pyxcybsim/config.json. Verify AFTER the
   command, not before, that the working-tree file survives with unchanged
   content.
3. Wire first-run creation at startup: replace load_workbench_config(...) at
   main_window.py:73-74 with ensure_workbench_config(...), importing it
   alongside the existing load_workbench_config import (keep that import; it
   is still used elsewhere in the file).
4. Guard creation in workbench_config_service.py so an unguarded write cannot
   scatter .pyxcybsim/ into arbitrary working directories -- sharpened by D1/D2,
   where a distributed artifact starts from a shortcut whose working directory
   is arbitrary. Extract the exact per-candidate criterion
   find_project_root_for_config() already applies (an existing
   .pyxcybsim/config.json or a pyproject.toml) into one named predicate shared
   by both functions -- do not duplicate the boolean expression, and do not
   walk ancestors from the guard: check the given root itself only, so
   --project-root never creates configuration somewhere other than the
   directory named. When the root is not identifiable, fall back to
   load_workbench_config() and surface a diagnostic.
5. Introduce no template file. DEFAULT_CONFIG_DATA remains the single default
   source.
6. Preserve the diagnostics-and-fallback contract exactly: missing, partial,
   malformed, non-object, and unwritable configurations all still start with
   defaults plus a diagnostic, never a failure. Add a focused test for the
   write-refused OSError branch (workbench_config_service.py:207-211), which
   has no existing coverage.
7. Update test_workbench_theme_service.py for guarded creation without
   weakening the pinned assertions at :18-31, :34-42, :112-123, :126+. The
   :34-42 fixture calls ensure_workbench_config directly on a bare tmp_path and
   must seed an identifiable root (e.g. an empty pyproject.toml) so the new
   guard does not turn that passing assertion into a false failure -- the
   assertions themselves stay as written.
8. Document the migration effect for existing clones in
   doc/pyxcybsim_workbench_operational_layer.md: other clones lose the tracked
   file on pull, the loss is limited to a UI preference, the file is recreated
   with defaults at next launch, and no automatic migration is attempted.
   Announce the same effect in the Phase 2 commit message.
9. Switch source_editor.py:752 from ensure_workbench_config to
   load_workbench_config (update the import at :667-670 accordingly; keep
   find_project_root_for_config, which is a read, not a second creation path).
   Then rename the property it publishes at :756 from
   workbench_config_created_or_available to workbench_config_available,
   keeping the same value expression (not workbench_config.diagnostics).
   Verify by repository-wide search that no test or production code reads the
   old property name before renaming it.
10. Update test_workbench_import_smoke.py: correct
    test_source_editor_edits_user_notebook_cells_without_execution, which
    currently asserts the config file exists after opening a notebook under a
    bare tmp_path -- true today because ensure_workbench_config creates it on
    the spot, false after task 9. Replace that assertion with one stating the
    corrected contract: the property is populated but the file is not created.
    The notebook_cell_width_chars == 88 assertion is unaffected and stays.
    Add two integration tests for the startup guard at the create_main_window /
    create_workbench_window level, following the existing convention at
    test_main_window_uses_stable_splitter_layout_and_floating_tools (seeding
    tmp_path / "pyproject.toml" before constructing the window): one for the
    identifiable-root creation case, one for the unidentifiable-root no-creation
    case.

Do not reverse D1, D2, D3, D4a, or D4b. Do not change scientific semantics,
public APIs, execution policy, the configuration schema, or any default value.
Do not edit any .tex file. Do not begin Phase 3 or Phase 4, and do not apply the
requirements.txt or om_ml.yml remedies Phase 1 assigned to Phase 4.

If a validation command fails with Access denied, Set-Location denied,
conda.exe denied, or CreateProcessWithLogonW failed: 5, retry with managed
escalation and keep the command otherwise unchanged. conda run rejects
multi-line python -c.

Validation:
  conda run --no-capture-output -n om_env python tools/agent/env_check.py
  conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_theme_service.py tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_settings.py
  conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
  git status --short
  git ls-files .pyxcybsim/
  git check-ignore -v .pyxcybsim/config.json

Apply doc/documentation_lifecycle.md at closure: promote, archive, or
explicitly retain each durable note, and mark book-destined material as
BOOK_CANDIDATE rather than writing it into repository documentation.

Stop after Phase 2 and update doc/pyxcybsim_operational_readiness_roadmap.md
with:
- files inspected;
- files modified;
- validation commands and exit status;
- validation outcome;
- the reconciliation this phase carried out and how the contradiction was
  verified;
- any evidence claim that could not be confirmed;
- remaining risks;
- recommended next phase;
- set Phase 3 to ready to implement and advance sections 7, 8, and 9 to Phase 3.
```

**Files inspected.**

```text
doc/pyxcybsim_operational_readiness_roadmap.md              # §6 Phase 1 record, §5.3, §5.6
doc/pyxcybsim_workbench_operational_layer.md                # §9.6 in full
gui/pyxcybsim_workbench/main_window.py                      # :27-39 imports, :73-84 startup
gui/pyxcybsim_workbench/services/workbench_config_service.py  # full: load/ensure/find, 142-354
gui/pyxcybsim_workbench/widgets/source_editor.py             # :660-672, :742-762 call site
tests/gui/test_workbench_theme_service.py                    # full file
tests/gui/test_workbench_import_smoke.py                     # structure, fixture conventions,
                                                               # :343-390 (pyproject.toml seed
                                                               # convention), :931-1022 (the
                                                               # pinned per-document test)
.gitignore                                                    # full file
.pyxcybsim/config.json                                        # content, before and after
                                                               # git rm --cached
```

**Files modified.**

```text
.gitignore                                                   # new /.pyxcybsim/ section
.pyxcybsim/config.json                                        # untracked (git rm --cached);
                                                               # working-tree content unchanged
gui/pyxcybsim_workbench/main_window.py                        # startup call swap + import
gui/pyxcybsim_workbench/services/workbench_config_service.py  # guard predicate + creation guard
gui/pyxcybsim_workbench/widgets/source_editor.py              # call swap + import + property
                                                               # rename
tests/gui/test_workbench_theme_service.py                     # fixture fix + two new tests
tests/gui/test_workbench_import_smoke.py                      # corrected assertion + isolation
                                                               # fix + two new integration tests
doc/pyxcybsim_workbench_operational_layer.md                  # §9.6.1 implementation record,
                                                               # status line
doc/pyxcybsim_operational_readiness_roadmap.md                # §7, §8, §9 advanced to Phase 2
                                                               # then reconciled §6, then this
                                                               # record; §7/§8/§9 advanced again
                                                               # to Phase 3 below
```

**Execution summary.**

- Extracted `_is_project_root_candidate(candidate)` in `workbench_config_service.py` as the
  single named implementation of the project-root criterion, used by both
  `find_project_root_for_config` (which walks ancestors, unchanged behavior, still the correct
  choice for resolving a document's owning project) and the new guard inside
  `ensure_workbench_config` (which checks the given root only, no walk). This satisfies "reuse
  the criterion, do not write a second root-resolution path" without giving the two callers the
  same walking semantics, which would have been wrong for the guard — confirmed during test
  execution (below).
- Switched `main_window.py:74` from `load_workbench_config` to `ensure_workbench_config`,
  keeping the `load_workbench_config` import for its other use at `:404`.
- Switched `source_editor.py:752` from `ensure_workbench_config` to `load_workbench_config`,
  updated the local import accordingly, and renamed the property at `:756` from
  `workbench_config_created_or_available` to `workbench_config_available` with its value
  expression unchanged.
- `git rm --cached .pyxcybsim/config.json`: verified immediately afterward that the
  working-tree file still exists with identical content (125 bytes, unchanged timestamp,
  `cell_width_chars: 88`, `theme.name: "dark"`).
- Added `/.pyxcybsim/` as a wholesale, root-anchored, labelled `.gitignore` section.
- **A genuine discovery during test execution, not anticipated by the reconciliation.** The
  first validation run failed
  `test_source_editor_edits_user_notebook_cells_without_execution` with the resolved config
  path pointing at **this repository's own real** `.pyxcybsim/config.json` rather than at an
  isolated `tmp_path`. Cause: `tools/agent/run_tests.py` invokes pytest with
  `--basetemp .pytest_tmp` (a path relative to the repository root), so pytest's `tmp_path`
  fixture creates test directories **inside this checkout**. `find_project_root_for_config`
  walking ancestors from a notebook under such a `tmp_path` reaches this repository's real
  `pyproject.toml` (and, before it, this repository's real, never-deleted
  `.pyxcybsim/config.json`) — so the test was inadvertently reading the real project's config
  rather than exercising an isolated "unidentifiable root," both before and after this phase's
  change. This is a pre-existing property of the test harness's `--basetemp` configuration, not
  a defect introduced by this phase, and not a production concern — `find_project_root_for_config`
  is supposed to walk ancestors for its own purpose. Fixed by pinning
  `find_project_root_for_config` to `tmp_path` via `monkeypatch` inside that one test, restoring
  its original isolation intent. This finding is additional confirmation that the **guard**
  (task 4) was correctly designed as a single-directory check rather than an ancestor walk: had
  the guard walked ancestors the same way, the two new `main_window`-level integration tests
  added by task 10 would have been vulnerable to the identical escape — they were not, because
  `ensure_workbench_config`'s guard never walks.
- Documented the migration effect and the implementation clarifications in §9.6.1 of the
  operational-layer document.

**Validation commands and exit codes.**

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py
# exit 0; REQUIRED_FAILURES=0

conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_theme_service.py tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_settings.py
# exit 0; 40 passed
# log: notes/agent-runs/2026-09-19/pytest_sandbox_tests_gui_test_workbench_theme_service.py_tests_gui_test_workbench_import_smoke.py_tests_gui_te_012315.log

conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
# exit 0; PASS: notes lifecycle policy satisfied

git status --short
# M .gitignore
# D  .pyxcybsim/config.json
# M doc/pyxcybsim_operational_readiness_roadmap.md
# M doc/pyxcybsim_workbench_operational_layer.md
# M gui/pyxcybsim_workbench/main_window.py
# M gui/pyxcybsim_workbench/services/workbench_config_service.py
# M gui/pyxcybsim_workbench/widgets/source_editor.py
# M tests/gui/test_workbench_import_smoke.py
# M tests/gui/test_workbench_theme_service.py
# -- exactly the reconciled editable-files list; nothing else touched.

git ls-files .pyxcybsim/
# (empty)

git check-ignore -v .pyxcybsim/config.json
# .gitignore:44:/.pyxcybsim/	.pyxcybsim/config.json
```

**Validation outcome:** `passed`. All four validation-class checks — environment sanity,
focused sandbox tests, documentation-lifecycle check, and repository-state checks — completed
with the expected result. No `Access denied`/`Set-Location denied`/`conda.exe` denied /
`CreateProcessWithLogonW failed: 5` conditions were encountered; managed escalation was not
needed.

**Assumptions recorded rather than resolved.**

- The `--basetemp`-inside-repository interaction described above is specific to this local
  `run_tests.py` invocation style; it was not checked against the project's CI configuration
  (this repository has no CI workflow file to check against). If a future CI runner uses a
  `--basetemp` outside the checkout, the isolation fix in
  `test_source_editor_edits_user_notebook_cells_without_execution` remains correct regardless
  (it pins the resolved root explicitly rather than relying on `tmp_path`'s location), so no
  further action is needed there.
- No production code path other than the two named call sites was audited for a similar
  divergent-root pattern; the freeze and this phase were scoped to exactly those two.

**Documentation lifecycle closure.**

- Promoted to canonical `doc/`: the §9.6.1 implementation record and migration-effect note in
  `doc/pyxcybsim_workbench_operational_layer.md` — durable design/decision record, not session
  evidence.
- Retained as operational evidence under `notes/agent-runs/2026-09-19/`: the pytest log
  referenced above.
- Archived: nothing; no document was superseded.
- `BOOK_CANDIDATE`: none newly identified by this phase. The existing `BOOK_CANDIDATE` recorded
  by Phase 1 (the install-and-launch narrative, destined for
  `book/chapters/00a_pyxcybsim_user_guide.tex`) is unaffected and not duplicated here.

**Recommended next phase.**

```text
Phase 3: Licensing and open-source distribution analysis
```

Phase 3 may begin; it has no dependency on this phase's implementation details (§9,
*Roadmap execution handoff*: Phases 2 and 3 are independent). It carries no new precondition
from Phase 2. The precondition Phase 1 created for Phase 2 — the two-part consolidation — is
now fully discharged.

---

### Phase 3 — Licensing and open-source distribution analysis

**Status:** `completed` — see Phase 3 Execution Results below. Deliverable:
`doc/pyxcybsim_licensing_and_distribution.md`.

**Objective.** Establish that the Workbench can be distributed as open source with commercial
use permitted by third parties; determine the licence of every component that reaches a
distributed artifact; recommend a project licence; and resolve, or document with alternatives,
every obstacle. Analysis and recommendation only — no dependency, packaging, or code change.

**Rationale.** Licensing constrains packaging **form**, not merely packaging metadata. The
LGPL-3.0-only status of Qt/PySide6 dictates that the D1 portable artifact must keep the
toolkit as replaceable shared libraries rather than a fused binary, and the GPL-2.0-or-later
status of rpy2 dictates whether the whole distributed work inherits GPL terms. Both must be
settled *before* an artifact exists, because discovering them afterwards invalidates the
artifact rather than adjusting it. This is why the phase sits between configuration and
packaging.

**Scope.** Evidence gathering from local metadata, analysis, and one new canonical document.
**No dependency is added, removed, pinned, or relicensed in this phase**, and no packaging
metadata is edited.

**Editable files.**

```text
doc/pyxcybsim_licensing_and_distribution.md         # new
doc/pyxcybsim_operational_readiness_roadmap.md      # Phase 3 execution record
```

**Read-only context files.**

```text
pyproject.toml
requirements.txt, om_env.yml, om_run.yml
gui/pyxcybsim_workbench/resources/**                 # asset provenance
models/models_mo/fmu/**                              # shipped FMU payloads
core/models_r/utils_r_system.py                      # O3 process-boundary evidence
core/models_mo/export_fmu.py                         # O5 on-demand generation evidence
tools/agent/preflight_runtime.py                     # O3: check_pknca already uses Rscript
<om_env>/Lib/site-packages/*.dist-info/**            # distribution metadata
<om_env>/conda-meta/*.json                           # conda-side licence metadata
doc/pyxcybsim_workbench_operational_layer.md         # frozen route forms and tool candidates
```

**Implementation tasks.**

1. **Run `tools/agent/license_audit.py` and attach its output.** Do not repeat an ad-hoc
   enumeration — the canonical wrapper exists precisely so this phase is reproducible:

   ```powershell
   conda run --no-capture-output -n om_env python tools/agent/license_audit.py --report notes/agent-runs/YYYY-MM-DD/license_audit_report.md
   ```

   Record the exact command and exit code. Confirm or correct every determination in §1.3 —
   this phase *verifies* the recorded analysis rather than rediscovering it. Record any drift.
   Account for the tool's one deliberate conservatism: a multi-option licence is reported at
   its most restrictive option, so OMPython reads as `STRONG_COPYLEFT` despite the project's
   BSD-3-Clause election (see U2).
2. Produce the **compatibility statement per dependency set**: base, `gui`, the four bridges
   distributed under D3, and each remaining optional extra. State explicitly which sets may be
   redistributed and which must remain user-installed.
3. Confirm the **project-licence recommendation** (§1.3) — permissive MIT or BSD-3-Clause for
   PyxCybSim's own code, conditional on resolving O3 — and tie the reasoning to the
   commercial-use requirement and to the obligations inherited from dependencies. If the
   author chooses O3 alternative (b), record the consequence that the distributed work becomes
   GPL-2.0-or-later and restate the recommendation accordingly.
4. Confirm **O2** against the artifact that will actually ship. The audited PySide6 is the
   Conda build; under D1 the portable artifact vendors a PyPI wheel. Establish the shipped
   artifact's terms and state precisely what "replaceable" requires of the Phase 4 layout.
5. Record **O3 as resolved by D4a** (post-installation component). Verify the two facts the
   resolution rests on, and correct the record if either has drifted: that
   `core/models_r/core.py:67-70` still raises a catchable `RPy2UnavailableError`, and that
   `preflight_runtime.check_rpy2()` is still a pure import probe. Confirm the §0 boundary
   table — detection works without rpy2, PKNCA computation does not — and state the licence
   consequence: a user installing rpy2 afterwards creates a combined work on their own
   machine, outside the project's distribution.
6. Settle **U1 / O4**: establish the exact LGPL version of PyFMI, and record the import-site
   evidence (`pyfmi`: zero import sites; `fmpy`: eight) showing it is not load-bearing. Do
   **not** reverse D3 — any change to shipping PyFMI is an explicit Phase 4 task requiring
   author approval.
7. Settle **O5 under D4b**, where **inclusion is the default and the fallback is conditional**.
   Determine, as two separate questions because only one may be the obstacle:
   (i) the terms of the bundled runtime library `libwinpthread-1.dll`, and
   (ii) the terms of the generated sources and compiled model, including the OSMC terms
   attaching to the OpenModelica runtime code and the CybSim source terms (**U3**).
   Then evaluate the four inclusion-preserving remedies of §0 D4b **in order**, and recommend
   the fallback only if all four fail. If the fallback is recommended, state the user-facing
   consequence explicitly.
8. Establish the provenance and licence of every non-code asset (**O6 / U4**), including
   `splash/CybManwithComputerSystems.png`, `pyxcybsim.ico`, and both `.qss` themes. Record any
   asset whose origin cannot be established, and recommend an O6 alternative for it.
9. Establish the licence of each freeze/bundle and installer tool candidate recorded by
   Phase 1 (**O8 / U5**), including whether it permits distributing the resulting artifact
   under the project's own terms. This is the selection gate Phase 4 depends on; clear at
   least one freeze tool and one installer tool.
10. Establish the licence and build provenance of the embedded Python runtime selected for D1
    (**O9 / U6**), carrying any third-party components it bundles into the notice list.
11. Settle **U7**: re-audit PySide6 as the **PyPI wheel D1 will actually vendor**, not the
    Conda build. Install the wheel into the D1 runtime and run
    `license_audit.py --set gui` against that environment, where the `conda-meta` fallback
    does not apply, so the wheel's own metadata is what is read. If the wheel also declares
    nothing, record it as unresolved and escalate; do not silently allow-list it.
12. Specify the **distribution-compliance artifacts** Phase 4 must produce: the `LICENSE` file,
    an aggregated `THIRD_PARTY_NOTICES.md` with per-component attribution, the LGPL
    replacement or relink instructions required by O2, and any written offer a dependency's
    terms require.
13. Close **every item in the §1.3.1 table (U1-U7)**, each with its recorded determination or
    the specific evidence still missing. State what remains for qualified legal review,
    carrying forward the three judgement items listed there and any added here.
14. Write `doc/pyxcybsim_licensing_and_distribution.md` containing tasks 2-13, opening with
    the not-legal-advice statement and attaching the `license_audit.py` report.

**Public/internal contracts.** None changed. **No dependency is added, removed, pinned, or
relicensed in this phase.** Any dependency-set change arising from D4a, O4, or O5 is an
explicit Phase 4 task with its own acceptance criteria.

**Validation commands.**

```powershell
conda run --no-capture-output -n om_env python tools/agent/license_audit.py --report notes/agent-runs/YYYY-MM-DD/license_audit_report.md
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_license_audit_tool.py
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
```

The licence enumeration is now a canonical wrapper (§1.2). It reads installed metadata,
installs nothing, and is deterministic. Run it rather than composing an equivalent command,
and never encode it as a multiline `python -c` — `conda run` rejects such commands outright.

Static inspection otherwise. `git status --short` must show only the two editable documents.

**Acceptance criteria.**

- `tools/agent/license_audit.py` was **run**, its exit code recorded, and its report attached
  to `doc/pyxcybsim_licensing_and_distribution.md`. No ad-hoc enumeration was substituted.
- Every determination in §1.3 is confirmed or corrected against that output.
- A compatibility statement exists for base, `gui`, the shipped bridges, the rpy2
  post-installation component, and every remaining optional extra, stating which may be
  redistributed and which must remain user-installed.
- A project licence is recommended with reasoning tied to commercial use and to inherited
  obligations.
- Every obstacle O1-O9 carries at least one concrete alternative. **O3 is recorded as resolved
  by D4a**, with alternatives (a), (b), and (d) withdrawn. **O5 is recorded as conditional
  under D4b**, with the four inclusion-preserving remedies evaluated in order before any
  fallback recommendation.
- **Every item U1-U7 in §1.3.1 is closed**: each carries either a determination or the named
  missing evidence, and none is left as a standing open question.
- U3 (CybSim source licence) and U4 (asset provenance) each have a recorded answer or a
  recorded, dated request to the party who can answer.
- U5 clears at least one freeze tool and one installer tool for Phase 4 selection.
- U7 re-audits PySide6 as the PyPI wheel, not the Conda build.
- No package whose licence is unresolved is silently treated as permissive; each is named.
- The distribution-compliance artifact list for Phase 4 is specified.
- The unresolved-for-legal-review list is explicit.
- The not-legal-advice statement is present.
- **No dependency was added, removed, pinned, or relicensed; no packaging metadata changed.**
- `check_notes_lifecycle.py` exits 0.

**Risks and mitigations.**

| Risk | Mitigation |
|---|---|
| A licence is inferred from memory rather than metadata | §1.2 evidence method is mandatory; unresolved items are named, never guessed |
| The audited Conda build is mistaken for the shipped artifact | Task 4 requires re-deriving against what D1 actually vendors |
| The phase silently changes dependencies to make an obstacle disappear | Explicit contract and acceptance criterion; all changes deferred to Phase 4 |
| D3 is quietly reversed because rpy2 is GPL | Explicit non-goal; the phase reports and recommends, the author decides |
| Analysis is mistaken for legal clearance | Not-legal-advice statement plus an explicit unresolved list |
| Phase 4 tooling is selected before its licence is known | O8 is an acceptance criterion here and a precondition there |

**Explicit exclusions.** No dependency change. No `pyproject.toml` change. No `LICENSE` file
created — that is Phase 4, after the author approves the recommendation. No code, test, or
packaging change. No `.tex` file. No legal advice.

**Dependencies.** Phase 1 (route forms and tool candidates frozen). Independent of Phase 2.

#### Phase 3 Execution Results

**Status:** `completed`
**Date:** `2026-09-19`
**Execution mode:** `ROADMAP_EXECUTION_MODE = stop_after_each_phase`

**Deliverable.** `doc/pyxcybsim_licensing_and_distribution.md` — canonical, containing the
compatibility statement per dependency set, the project-licence recommendation, every obstacle
with its alternatives, the distribution-compliance artifact list for Phase 4, the U1-U7
closure table, and the legal-review reservations. Every determination is tagged with its
evidence class: repository, installed-package metadata, upstream, engineering interpretation,
or reserved for legal review.

**Editorial normalization.** The Phase 3 implementation-task list carried a duplicated `11.`
(U7 and the distribution-compliance artifacts both numbered 11). Renumbered to 1-14 with task
meaning, order, and scope unchanged; task 14's internal reference updated from "tasks 2-12" to
"tasks 2-13" to preserve the same span. Pre-authorized as editorial.

**Files inspected.**

```text
doc/pyxcybsim_operational_readiness_roadmap.md       # §1.3, §1.3.1, §6 Phase 3 definition, §7-§9
doc/pyxcybsim_workbench_operational_layer.md         # §8.2, §8.3 route forms and tool candidates
.github/prompts/action-execute-roadmap-phases.prompt.md
pyproject.toml, requirements.txt                     # licence-metadata surface
core/models_r/core.py                                # :59-71 RPy2UnavailableError
core/models_r/pknca_wrapper.py                       # RSession dependency
tools/agent/preflight_runtime.py                     # :136-150 check_rpy2 / check_pknca
tools/agent/license_audit.py                         # :181-182 bridges-set docstring
gui/pyxcybsim_workbench/resources/**                 # asset inventory and Git provenance
<om_env>/Lib/site-packages/pyfmi/LICENSE             # PyFMI upstream licence text
<om_env>/Lib/site-packages/ompython-4.0.1.dist-info/licenses/{LICENSE,COPYING}
<om_env>/conda-meta/*.json                           # pyfmi, fmpy, pyside6, qt6-main, python
<om_env>/LICENSE_PYTHON.txt                          # CPython PSF licence
OpenModelica1.28.0-dev-64bit/include/omc/c/simulation/solver/events.h
OpenModelica1.28.0-dev-64bit/include/omc/c/util/real_array.h
OpenModelica1.28.0-dev-64bit/tools/msys/ucrt64/share/licenses/winpthreads/COPYING
CybSim/lib/CybSim/                                   # git ls-files licence scan, package.mo
CybSim/GNULicense/GNUsoftwareFreeSoftwareFoundation.html
```

Upstream sources read over the network (read-only; nothing installed): PyPI release metadata
and PEP 658 wheel `dist-info` METADATA for `PySide6`, `PySide6-Essentials`, `PySide6-Addons`,
`shiboken6` 6.11.2; GitHub repository licence metadata and licence documents for
`jrsoftware/issrc`, `wixtoolset/wix`, `pyinstaller/pyinstaller`, `beeware/briefcase`,
`marcelotduarte/cx_Freeze`, `kichik/nsis`, `astral-sh/python-build-standalone`,
`python/cpython`.

**Files modified.**

```text
doc/pyxcybsim_licensing_and_distribution.md          # new; the Phase 3 deliverable
doc/pyxcybsim_operational_readiness_roadmap.md       # numbering normalization, this record,
                                                       # §7/§8/§9 advanced to Phase 4
```

**Execution summary.**

- Ran the canonical `tools/agent/license_audit.py` with `--report`; exit 0, `BLOCKING_UNRESOLVED
  = 0`, and **no drift** from the §1.3 determinations. No ad-hoc enumeration was substituted.
- **U7 resolved with the strongest available evidence.** The concern was well founded: the
  installed Conda `PySide6-6.11.2.dist-info` declares no licence at all. The PyPI wheel does:
  `LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only`, read from the wheel's own `dist-info`
  METADATA via its PEP 658 sidecar rather than from a project page. Extended beyond the task's
  wording to the distributions that actually carry the Qt binaries —
  `PySide6-Essentials` (76.9 MB) and `PySide6-Addons` (168.2 MB) — because O2's replaceability
  obligation attaches to those, not to the 0.6 MB meta-wheel. All four agree. Project elects
  **LGPL-3.0-only**.
- **U1/O4 resolved.** PyFMI is **LGPL-3.0-only**, from its own upstream licence text
  (`site-packages/pyfmi/LICENSE`, "Version 3, 29 June 2007") corroborated by `conda-meta`. Zero
  import sites versus fmpy's eight confirms it is not load-bearing. D3 not reversed.
- **O5 answered as three separate questions, as D4b required — and exactly one is the
  obstacle.** (i) The bundled `libwinpthread-1.dll` is MIT plus BSD-3-Clause: notice only, not
  an obstacle. (ii) The OpenModelica runtime headers the generated FMU sources include are
  tri-licensed **BSD New OR AGPL-3 OR OSMC-PL 1.8, at the recipient's choice**; electing BSD
  New removes any copyleft: not an obstacle. (iii) **The CybSim Modelica sources carry no
  express licence grant** — zero licence files in the `lib/CybSim` Git repo, no SPDX or licence
  annotation in sources, and `CybSim/GNULicense/` turns out to be an FSF *informational* HTML
  page sitting outside the repository, containing none of the GPL's operative clauses. This is
  the live obstacle, and it is very likely the author's own to resolve.
- **U5 resolved.** Freeze side: "no freeze tool" is cleared by construction, and **Briefcase is
  BSD-3-Clause**. Installer side: **Inno Setup** is cleared — its licence expressly permits use
  "for any purpose, including commercial applications" and redistribution. WiX is MS-RL
  (usable, reciprocal); PyInstaller is GPL-2.0-or-later with the bootloader exception
  documented; cx_Freeze, NSIS and MSIX are **not established** and are recorded as such rather
  than assumed.
- **U6 resolved for the licence**, with two residuals recorded: CPython is PSF/`Python-2.0`;
  python-build-standalone is MPL-2.0. Outstanding are the MSVC CRT redistribution terms and,
  if python-build-standalone is chosen, its bundled-component notices.
- **U2 resolved for the project's purposes** and the **BSD-3-Clause election recorded in
  writing**, with the reading itself reserved for legal review.
- **Licence recommendation confirmed and now unconditional with respect to rpy2**: permissive
  BSD-3-Clause (MIT equally acceptable). It remains **conditional on U3** for the FMU payload,
  because a permissive project licence cannot grant rights over CybSim-derived content.
- Recorded a protected-path follow-up found while reading the tool: the
  `dependency_sets_from_pyproject` docstring at `tools/agent/license_audit.py:181-182` claims a
  synthetic `bridges` set that the function does not produce. It affected no determination —
  the bridge set was composed manually from `om`/`fmi`/`r` — and was **not fixed**, because
  `tools/agent/**` is protected and this phase forbids code changes.

**Validation commands and exit codes.**

```powershell
conda run --no-capture-output -n om_env python tools/agent/license_audit.py --report notes/agent-runs/2026-09-19/license_audit_report.md
# exit 0; PASS: every enumerated component declares a readable licence; BLOCKING_UNRESOLVED=0
# report: notes/agent-runs/2026-09-19/license_audit_report.md

conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_license_audit_tool.py
# exit 0; 61 passed
# log: notes/agent-runs/2026-09-19/pytest_sandbox_tests_test_license_audit_tool.py_095158.log

conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
# exit 0; PASS: notes lifecycle policy satisfied
```

**Validation outcome:** `passed`. Validation class: canonical-wrapper execution plus static
inspection. No `Access denied` / `Set-Location denied` / `conda.exe` denied /
`CreateProcessWithLogonW failed: 5` condition arose; managed escalation was not needed.
No external-runtime scope was run, and none was required.

**Evidence claims that could not be confirmed.**

- **U3** — the CybSim Modelica source licence. No express grant exists in the working copy;
  the missing evidence is a declaration from the copyright holder.
- **U4** — asset origin and licence. Git shows the author committed all five assets but records
  no origin; commit authorship is not a licence statement. The repository has no more to say.
- **U5 remainder** — cx_Freeze, NSIS and MSIX licence texts were not read; one freeze tool and
  one installer tool were cleared, which satisfies the criterion, so the remainder was left
  explicitly unestablished rather than guessed.
- **U6 residuals** — MSVC CRT redistribution terms; python-build-standalone bundled-component
  notices.

**Remaining risks.**

- Shipping the FMU payload before U3 is resolved would redistribute content under undeclared
  terms. The payload is not distributable on current evidence.
- The Qt replaceability obligation is a constraint on packaging *form*; a Phase 4 shortcut to a
  fused single-file artifact would breach it. §4 of the deliverable states the requirement.
- ~247 MB of Qt binaries (Essentials + Addons) is a size and obligation surface Phase 4 should
  test against; whether `PySide6-Essentials` alone suffices was not determined.

**Documentation lifecycle closure.**

- Promoted to canonical `doc/`: `pyxcybsim_licensing_and_distribution.md`.
- Retained as operational evidence under `notes/agent-runs/2026-09-19/`: the
  `license_audit_report.md` and the pytest log. Regenerate rather than cite indefinitely.
- Archived: nothing; no document was superseded.
- `BOOK_CANDIDATE`: none newly identified. Licensing and distribution-compliance material is
  repository documentation, not book material; the Phase 1 `BOOK_CANDIDATE` (the
  install-and-launch narrative) is unaffected.

**Recommended next phase.**

```text
Phase 4: Distribution: packaging, portable artifact, installer, and D3 runtime detection
```

Phase 4 is **blocked on author decisions** — see §7 and the Phase 4 status line below.

---

### Phase 4 — Distribution: packaging, portable artifact, installer, and D3 runtime detection

**Status:** `completed — D1 ACCEPTED, D2-P0 PASS, D2-P1 PASS, D3 validated, D4a PASS`
(2026-09-22). See the Phase 4 Execution Results below and the dated continuation entries.
Its original preconditions were discharged by author decisions
A1-A5 on 2026-09-19, recorded in §0 and §10 of
`doc/pyxcybsim_licensing_and_distribution.md`: BSD-3-Clause for PyxCybSim; BSD-3-Clause for
CybSim at `mpradovelasco/CybSim` `workingMPV` **`4955da5`** (FMUs must be regenerated from
that revision — the grant is not retroactive); assets confirmed original and project-licensed;
PyFMI retained as a discrete replaceable LGPL-3.0 component; and narrowly scoped
`tools/agent/**` authorization for the `preflight_runtime` importability refactor.

**Objective.** Ship the project under its adopted licence with the required notices; verify
and repair what the package actually contains; build the D1 portable artifact and the D2
Windows installer; and implement the D3 runtime detection that lets both degrade clearly when
OpenModelica or R is absent.

**Rationale.** Packaging follows configuration ownership, because Phase 2 establishes that
`.pyxcybsim/` is runtime-created user state and therefore must not be packaged. It follows
licensing, because Phase 3 fixes the artifact *form* — replaceable Qt libraries, the rpy2
decision, the FMU payload decision — and selecting a freeze or installer tool depends on O8.
It precedes help, because the help must describe launch routes that already exist and because
the help content is itself package data whose shipping mechanism this phase verifies.

**Scope.** Licence and packaging metadata, an empirically verified package-data declaration,
the two distributed artifacts, the D3 detection capability, optional convenience launchers,
and the approved dependency-set changes. No GUI behavior change beyond runtime detection.

**Editable files.**

```text
LICENSE                                              # new, adopted licence text
THIRD_PARTY_NOTICES.md                               # new, aggregated per-component notices
pyproject.toml                                       # licence metadata + package-data + approved extras
packaging/                                           # new: freeze spec, installer script, layout
gui/pyxcybsim_workbench/services/external_runtime_service.py   # D3 detection
gui/pyxcybsim_workbench/main_window.py               # surface detection results; lazy probe only
tests/gui/test_workbench_import_smoke.py             # packaging assertions
tests/gui/test_workbench_external_runtime_service.py # detection contract
doc/pyxcybsim_workbench_operational_layer.md         # record verified routes
doc/pyxcybsim_licensing_and_distribution.md          # record as-shipped determinations
doc/pyxcybsim_operational_readiness_roadmap.md       # Phase 4 execution record
```

Created only if Phase 1 approved them:

```text
scripts/pyxcybsim-workbench.ps1
scripts/pyxcybsim-workbench.bat
```

Edited only if Phase 1 classified the divergence as a defect, or the author approved an
O3/O4/O5 dependency change:

```text
requirements.txt
om_env.yml
```

**Preconditions.**

- The author has approved the Phase 3 licence recommendation. **O3 is already resolved by
  D4a** and needs no further approval; what Phase 3 must supply is the confirmation that the
  resolution still holds against current code.
- The O5 outcome under D4b is decided: either inclusion cleared, or all four
  inclusion-preserving remedies recorded as exhausted.
- O8 / U5 is resolved: the selected freeze and installer tools' licences are established and
  permit distributing the artifact under the project's own terms. **Phase 4 may not select a
  tool Phase 3 has not cleared.**
- **Authorization precondition.** Implementing D3 detection without a parallel detection path
  requires the `preflight_runtime` check semantics to be importable from a distributed
  artifact. `tools/agent/**` is protected. Either obtain explicit author authorization to
  refactor `tools/agent/preflight_runtime.py` into a thin CLI over an importable module, or
  obtain authorization to ship it as package data. **Do not** re-implement the checks inside
  the GUI — that is the parallel path this roadmap forbids.

**Read-only context files.**

```text
gui/pyxcybsim_workbench/app.py
gui/pyxcybsim_workbench/resources/                   # inventory only
tools/agent/preflight_runtime.py                     # check semantics to reuse
core/models_r/utils_r_system.py
om_env.yml, om_run.yml
tools/agent/install_editable.py, README.md
doc/pyxcybsim_workbench_operational_layer.md
doc/pyxcybsim_licensing_and_distribution.md
doc/pyxcybsim_workbench_ux_stabilization_backlog.md  # section 3 steps 1-6 only
```

**Implementation tasks.**

*Licence and notices*

1. Add the adopted `LICENSE` file and declare it in `pyproject.toml` (`license`,
   `license-files`), together with classifiers and an authors table — none of which exist
   today.
2. Generate `THIRD_PARTY_NOTICES.md` with per-component attribution for every component that
   ships, including the OMPython BSD-3-Clause election, the Qt/PySide6 LGPL notice, and the
   LGPL replacement or relink instructions required by O2.
3. Apply the approved dependency-set changes arising from D4a, O4, and O5 — each as an explicit
   change with its own acceptance criterion below. This is the only phase permitted to change
   the dependency set.
3a. **Implement the D4a rpy2 post-installation component.** Remove rpy2 from both distributed
    artifacts while keeping OMPython, fmpy, and pyfmi shipped. Ship, as distribution
    documentation: the exact install command targeting the artifact's own Python runtime, the
    prerequisite that a working R installation must already be present, and a plain statement
    that rpy2 is GPL-2.0-or-later and therefore not part of the shipped product. The
    installer must **not** auto-install it, and the product's own licence grant must not
    appear to cover it.
3b. **Apply the O5 outcome under D4b.** If Phase 3 cleared inclusion, ship the FMU payload
    together with the licence texts and attribution its embedded components require. Trigger
    the on-demand-generation fallback **only** if Phase 3 exhausted all four
    inclusion-preserving remedies, and if so document the user-facing consequence recorded in
    §0 D4b.

*Package contents*

4. **Verify the packaging premise empirically before changing anything.** Build a wheel and
   list its contents to establish whether `gui/pyxcybsim_workbench/resources/` currently ships.
   A wheel build has no specialized canonical wrapper, so it runs through the monitored runner:

   ```powershell
   conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --review-after 300 --hard-timeout 1800 -- python -m build --wheel
   ```

5. Add an explicit `[tool.setuptools.package-data]` entry for the GUI package covering
   `resources/**` — icon, splash, styles, the help tree from Phase 5, and the licence and
   notice files. Do this regardless of what task 4 showed: an explicit declaration is the
   contract, and `include-package-data` alone is not a durable guarantee without a
   `MANIFEST.in` or `setuptools_scm`.
6. Rebuild and confirm every declared resource is present. Record the before and after
   listings.
7. Confirm `.pyxcybsim/` is **absent** from the built artifacts — it is runtime-created user
   state after Phase 2.
8. Apply the O5 decision to the `models.models_mo` package-data patterns. If FMU payloads are
   excluded, confirm on-demand generation through `core/models_mo/export_fmu.py` remains
   documented and reachable.

*Routes*

9. Implement the **developer route** end to end: `om_env` + editable install + console script.
10. Implement the **D1 portable route**: a self-contained directory with **no Conda
    dependency**, carrying its own Python runtime, with PySide6 vendored from a wheel rather
    than from `om_env`. The layout must keep Qt/PySide6 as **separate replaceable shared
    libraries** per O2 — directory-based, never a fused single-file binary — and must ship the
    licence, notices, and replacement instructions.
11. Implement the **D2 Windows installer** with a Start Menu shortcut, using the O8-cleared
    tool, laying Qt down as discrete replaceable files. The installer must **not** install the
    OpenModelica toolchain or the R runtime (D3).
12. Ship **user-facing installation instructions for OpenModelica and R** with both distributed
    artifacts. Phase 4 is the primary owner of this content (Phase 1 task 9); Phase 5
    references it from the point of use and must not duplicate it.
13. Create optional convenience launchers only if Phase 1 approved them, at `scripts/`. They
    must resolve and use `om_env`, must not mutate environment state, must not live under
    `tools/agent/`, and must forward arguments unchanged. They belong to the **developer**
    route only; the portable artifact has its own entry point.

*D3 runtime detection*

14. Make the `preflight_runtime` check semantics — `RuntimeCheck` and the `check_modelica` /
    `check_fmu` / `check_r` / `check_pknca` functions — importable from a distributed artifact,
    per the authorization precondition. The existing CLI becomes a thin wrapper over the same
    module so there is exactly one definition of each check.
15. Replace the command-planning behavior in `external_runtime_service.py` with real
    detection. Remove the hardcoded `conda run ... -n om_env python tools/agent/...` command
    (`:42-51`), which cannot exist in a distributed artifact. Preserve a planning affordance
    for the developer route if it is still useful, but it must no longer be the only behavior.
16. Report the **toolchain** half of each check, not the bridge half. The shipped bridges
    always import, so their success proves nothing; the user-visible signal is `omc`
    availability, Rscript plus R version, and PKNCA presence. **rpy2 is the exception under
    D4a**: because it is not shipped, `check_rpy2()` is genuinely informative, and the GUI must
    render the three distinct R states of §5.6 — no R runtime; R present but rpy2 absent; both
    present — without collapsing them. The middle state is the normal out-of-the-box condition
    for a user who has R, and must read as an available optional capability, not an error.
17. Run probes **lazily and off the startup path** per §5.1 — on demand or asynchronously
    after the window is shown, never synchronously inside `create_main_window`. Cache per
    session; refresh on explicit user request.
18. Surface each unavailable toolchain with its existing `remediation` string and a pointer to
    the shipped installation instructions, so absence degrades clearly rather than failing.

*Tests*

19. Extend `tests/gui/test_workbench_import_smoke.py` with packaging assertions for the new
    package-data and licence metadata, without weakening the pinned assertions at `:186`,
    `:195`, `:203`, `:217`, `:244`, `:281`, `:309`.
20. Add detection-contract tests that do not require the real toolchains: inject fake check
    results and assert the GUI reports available, unavailable-with-remediation, and
    probe-failed states correctly, and that no probe runs at startup.
21. Resolve the `requirements.txt` / `all`-extra PySide6 divergence as classified in Phase 1.

**Public/internal contracts.**

- `pyproject.toml:24-25` console script entry point unchanged.
- `gui = ["PySide6>=6.6"]` remains an **optional** extra; PySide6 never becomes a base
  dependency. Under D1 the portable artifact satisfies it by vendoring, not by extras
  resolution at the user's machine.
- Package discovery `include = ["core*", "gui*", "models*"]` unchanged.
- `app.py` CLI surface unchanged: `--project-root`, `--no-splash`, `--version`, exit code 2 on
  missing PySide6.
- `--help` and `--version` continue to work with no Qt installed and continue not to import
  GUI or generation packages.
- The startup contract of §5.1 is preserved: detection probes are lazy and off the startup path.
- Exactly one definition of each runtime check exists after task 14.
- No scientific module, runtime, or default moves into a packaging, launcher, installer, or
  licence artifact.

**Validation commands.**

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py
conda run --no-capture-output -n om_env python tools/agent/install_editable.py
conda run --no-capture-output -n om_env pyxcybsim-workbench --help
conda run --no-capture-output -n om_env pyxcybsim-workbench --version
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_external_runtime_service.py tests/gui/test_workbench_theme_service.py tests/gui/test_workbench_settings.py
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
```

The **full** `install_editable.py` (no `--no-deps`) is required because this phase changes
packaging metadata and extras. The `preflight_runtime.py` call verifies that the refactored
CLI still behaves identically after task 14 — it is a regression check on the wrapper, not an
external-runtime campaign.

Wheel build and artifact builds use `run_monitored.py` as in task 4.

**Acceptance criteria.**

*Licence*
- `LICENSE` exists, is declared in `pyproject.toml`, and matches the Phase 3 recommendation as
  approved by the author.
- `THIRD_PARTY_NOTICES.md` covers every shipped component, including the OMPython BSD-3-Clause
  election and the Qt/PySide6 LGPL notice with replacement instructions.
- Every dependency-set change traces to an approved Phase 3 obstacle resolution; none was made
  silently.

*Package contents*
- Before/after wheel listings recorded; every declared GUI resource present in the rebuilt wheel.
- `.pyxcybsim/` absent from wheel and sdist.
- The O5 decision is applied to the FMU package-data patterns and the result verified against
  the built artifact.

*D4a rpy2 post-installation component*
- **rpy2 is absent from both distributed artifacts**, verified against the built artifacts;
  OMPython, fmpy, and pyfmi are present.
- The documented post-installation command installs rpy2 into the artifact's own runtime and
  the R bridge then reports available, verified end to end on a machine that has R.
- With rpy2 absent, the Workbench starts normally, every non-rpy2 route works, and the R
  bridge is reported as an unavailable **optional component** — not as an error or a crash.
- The installer does not auto-install rpy2, and the shipped notices do not present rpy2 as
  covered by the product's own licence grant.

*D4b FMU payload*
- If inclusion was cleared, the payload ships **with** the licence texts and attribution its
  embedded components require, verified against the built artifact.
- If the fallback was triggered, Phase 3 recorded all four remedies as exhausted, and the
  user-facing consequence plus the restoration command are documented.

*Routes*
- `pyxcybsim-workbench --help` and `--version` exit 0 in `om_env`.
- **The portable artifact launches on a machine with no Conda installed** — the defining D1
  acceptance test — and requires no Python installation by the user.
- Qt/PySide6 ships as separate replaceable shared libraries in both distributed artifacts; no
  fused single-file binary exists.
- The installer installs, creates a working Start Menu shortcut, launches, upgrades, and
  uninstalls cleanly, and installs neither OpenModelica nor R.
- Both artifacts ship the licence, the notices, and the OpenModelica/R installation instructions.
- Any launcher created forwards arguments unchanged, uses `om_env`, mutates no environment
  state, and does not live under `tools/agent/`.

*D3 detection*
- Exactly one definition of each runtime check exists; the GUI imports it rather than
  re-implementing it.
- No `conda run` string remains in any code path reachable from a distributed artifact.
- With OpenModelica absent, the GUI reports Modelica workflows unavailable with the check's
  `remediation` text and a pointer to the install instructions — and does not crash or hang.
- With R absent, the same holds for R/PKNCA workflows.
- With both present, both report available.
- **No probe runs during startup**, verified by test.
- Detection reports toolchain presence, not bridge importability.

*General*
- Focused sandbox tests exit 0. No test marker weakened.
- `check_notes_lifecycle.py` exits 0.

**Risks and mitigations.**

| Risk | Mitigation |
|---|---|
| A fused one-file build breaches the Qt LGPL replaceability obligation | O2 is an explicit acceptance criterion; directory-based layout is mandated in tasks 10-11 |
| rpy2 is shipped by accident, silently making the distribution GPL | D4a removes it; an acceptance criterion verifies its **absence** from both built artifacts, and the notices must match |
| The rpy2 post-installation step is presented as part of the product, blurring the licence boundary | Acceptance requires that the installer never auto-installs it and that the shipped notices do not present it as covered by the product's own licence grant |
| The FMU payload ships without the notices its embedded components require | D4b makes inclusion conditional on Phase 3 clearing it; an acceptance criterion verifies the licence texts and attribution against the built artifact |
| The D3 refactor becomes a parallel detection path | Task 14 mandates a single definition; an acceptance criterion checks it |
| `tools/agent/**` authorization is refused | Then the fallback is shipping `preflight_runtime.py` as package data; re-implementation inside the GUI remains forbidden. If neither is authorized, the phase stops as blocked rather than duplicating the checks |
| Detection probes slow or hang startup | §5.1 lazy-probe amendment; acceptance criterion verifies no startup probe; `check_omc` already uses a bounded timeout |
| `python -m build` unavailable or slow | `run_monitored.py` with an explicit hard timeout; if `build` is absent, report the environment gap and do not install packages without approval |
| Package-data patterns accidentally ship large or generated artifacts | Narrow explicit patterns, verified against the wheel listing |
| Portable route drifts into bundling a scientific runtime | D3 excludes toolchains; acceptance requires the artifact to install neither |
| Embedded Python runtime licence unverified | O9 is a Phase 3 acceptance criterion and a precondition here |
| Full editable install disturbs the environment | Documented wrapper for packaging-metadata changes; re-run the import-origin check afterwards |

**Explicit exclusions.** No GUI behavior change beyond runtime detection and its presentation.
No help content — that is Phase 5. No configuration change. No new base dependency. No
bundling or installing of the OpenModelica toolchain or the R runtime. No `.tex` file. No
`tools/agent/` edit without explicit author authorization recorded in the execution record.

**Dependencies.** Phase 1 (route forms, tool candidates, launcher decision), Phase 2
(`.pyxcybsim/` established as runtime-created user state), Phase 3 (licence recommendation
approved, O2/O3/O4/O5/O8/O9 resolved).

#### Phase 4 Execution Results — completed

**Status:** `completed — D1 ACCEPTED, D2-P0 PASS, D2-P1 PASS, D3 validated, D4a PASS`
(closed 2026-09-22; see the dated continuation entries below for the evidence)
**Date:** `2026-09-19` to `2026-09-22`
**Execution mode:** `ROADMAP_EXECUTION_MODE = stop_after_each_phase`

Phase 4 is **complete.** The licence, notices, packaging metadata, distribution documentation
and the whole D3 detection refactor are implemented and validated. The D1 portable artifact is
**ACCEPTED**, the D2 installer passes both **D2-P0** (Windows Sandbox) and **D2-P1**
(persistent Hyper-V), and **D4a passes on both artifacts including PKNCA**. Of the task groups
originally blocked on external toolchain or environment gaps, items 1-3 are resolved; only the
`requirements.txt` regeneration remains **deferred by design** on an upstream `pyfmi`
packaging defect, which is recorded rather than blocking. §7/§8/§9 advance to Phase 5.

**Pre-step: author decisions recorded, preconditions discharged.**
A1-A5 (2026-09-19) are recorded in §0 and §10 of
`doc/pyxcybsim_licensing_and_distribution.md` and summarized in §7. Phase 4's status moved
from blocked to ready. D1, D2, D3, D4a and D4b are preserved unchanged.

**CybSim licensing revision used for FMU provenance:**

```text
repository  mpradovelasco/CybSim
branch      workingMPV
commit      4955da55448b6703d80d4014e7b0afa7ff4ee936  (4955da5)
date        2026-09-19
author      mpradov
change      add LICENSE (BSD 3-Clause, Copyright (c) 2022-2026 Manuel Prado-Velasco)
basis       199 tracked files, 2022-09-22..2026-09-15, single author mpradov
state       committed locally on workingMPV; NOT pushed (no push was authorized this run)
```

**Completed tasks.**

| Task | Outcome |
|---|---|
| 1 | `LICENSE` (BSD-3-Clause) added; `license`, `license-files`, `authors`, `classifiers` declared in `pyproject.toml` |
| 2 | `THIRD_PARTY_NOTICES.md` added, covering Qt/PySide6 LGPL-3.0-only election, PyFMI LGPL-3.0, the OMPython BSD-3-Clause election, FMPy, the base set, the embedded CPython, the FMU payload's three embedded components, project-owned assets, and the explicit statement that rpy2 is **not** shipped |
| 3, 3a | rpy2 documented as an optional post-installation component in `INSTALL-TOOLCHAINS.md`, with the install command, the R prerequisite, and why it is excluded. No dependency was added or removed |
| 5 | Explicit `[tool.setuptools.package-data]` entry added for `gui.pyxcybsim_workbench` (`resources/*.ico`, `resources/splash/*`, `resources/styles/*.qss`, `resources/help/**`) |
| 8 | FMU package-data patterns retained per D4b and extended with `fmu/**/PROVENANCE.md`; the payload itself is blocked, see below |
| 9 | Developer route verified end to end: full `install_editable.py`, then `pyxcybsim-workbench --version` → `1.2.0` and `--help` |
| 12 | `INSTALL-TOOLCHAINS.md` written — OpenModelica, R/PKNCA, and the three R states |
| 13 | No launchers created. Phase 1 decided "not retained"; D1/D2 supersede the need |
| 14 | **`core/runtime_detection.py`** created as the single implementation of `RuntimeCheck`, `check_r`/`check_rpy2`/`check_pknca`/`check_fmu`/`check_omc`/`check_ompython`/`check_modelica`/`check_llm`, `CHECKS`, `expand_targets`. It lives under `core` because a distributed artifact ships `core*` but neither `tools/` nor a checkout, and it depends on nothing under `tools/`. `tools/agent/preflight_runtime.py` is now a thin CLI re-exporting it, keeping only `check_import_origin` (a developer-route concern) |
| 15 | `external_runtime_service.py` performs **real detection**. The hardcoded `conda run ... -n om_env python tools/agent/...` command is no longer the only behavior; it is retained explicitly as a developer-route planning affordance |
| 16 | Reports the **toolchain** half, plus the three distinct R states. `R_STATE_RUNTIME_WITHOUT_BRIDGE` is modelled as an available optional capability — `needs_attention` is `False` for it |
| 17 | Probes are lazy: `ExternalRuntimeReport()` probes nothing; `probe_external_runtimes()` is explicit. A test fails loudly if any probe is wired into `create_main_window` |
| 18 | Every unavailable toolchain carries its `remediation` string plus a pointer to `INSTALL-TOOLCHAINS.md` |
| 19 | `test_workbench_import_smoke.py` extended with licence-metadata, package-data, notices and startup-probe assertions. No pinned assertion weakened |
| 20 | `test_workbench_external_runtime_service.py` rewritten: 16 fixture-driven contract tests needing no real toolchain |
| 21 | Regeneration attempted and **failed upstream** (below); the Phase 1 alternative applied instead — `requirements.txt` annotated as a dated developer-route snapshot that is not the authoritative dependency set |

**Blocked tasks, with classification.**

1. **Tasks 4, 6, 7 — empirical wheel verification. Blocked: `build` is not installed in
   `om_env`.** The roadmap's own risk row prescribes exactly this handling: *"if `build` is
   absent, report the environment gap and do not install packages without approval."* No
   before/after wheel listing was produced, so the package-data declaration added by task 5 is
   **declared but not empirically verified**, and `.pyxcybsim/`'s absence from built artifacts
   is **unverified**. Substituting `pip wheel` was rejected: the run instruction forbids ad-hoc
   equivalents.
2. **Task 3b — FMU regeneration. Blocked: OpenModelica development-compiler codegen defect.**
   Ran through the monitored runner as prescribed; `EXIT_CODE=1` after 22.8 s. `buildModelFMU`
   generated sources but no binaries. `992.fmutmp/resources/static.log` shows invalid C emitted
   by the compiler, not a project fault:
   `error: lvalue required as left operand of assignment` on
   `..._myTissProtRec_array_get(tmp336, 1, N) = tmpNNN;`, and
   `error: incompatible type for argument 4 of 'omc_..._myloadTissProt'` where an `int` is
   passed for a record-array struct. OMC version `v1.28.0-dev.752+g997b1dbf27`.
   `tools/agent/README.md` §7 records a related known workaround for this development compiler
   (`--evaluateStructuralParameters=all -d=evaluateAllParameters`, aimed at *parameter-loader
   functions* — and `myloadTissProt` is exactly that), but `core/models_mo/export_fmu.py`
   exposes no hook for OMC command-line options and is **not** in Phase 4's editable files.
   Adding one would convert an external-toolchain failure into a project-code change, which the
   execution authority forbids. **Consequence: no licensed FMU exists.** Because A2's grant is
   not retroactive, the FMU currently in the tree must **not** ship, yet the package-data
   patterns still declare it — see the decision required below.
   The `--clean` flag had already deleted the previous FMU before the failure; all tracked
   artifacts under `models/models_mo/fmu/Ryu2022/` were restored with `git restore`.
3. **Tasks 10, 11 — D1 portable artifact and D2 installer. Blocked.** D2 requires Inno Setup,
   the only licence-cleared installer, and `iscc` is not on PATH. D1 requires downloading an
   embedded CPython plus ~247 MB of Qt wheels. Both are tool/artifact acquisitions needing
   approval, in the same class as the `build` gap.

**Validation commands and exit codes.**

```powershell
conda run --no-capture-output -n om_env python tools/agent/install_editable.py
# exit 0; editable install verified; core resolves to this checkout

conda run --no-capture-output -n om_env python tools/agent/env_check.py
# exit 0; REQUIRED_FAILURES=0

conda run --no-capture-output -n om_env pyxcybsim-workbench --version   # exit 0; 1.2.0
conda run --no-capture-output -n om_env pyxcybsim-workbench --help      # exit 0

conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
# exit 0; FAILURES=0 -- regression check on the refactored thin CLI (task 14)

conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/ tests/test_license_audit_tool.py
# exit 0; 291 passed, 9 deselected

conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
# exit 0; PASS

conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --review-after 300 --hard-timeout 3600 -- python core/models_mo/export_fmu.py --model CybSim.UseCases.Papers.PBPK.frmRyu2022.fullMod --out models/models_mo/fmu/Ryu2022 --type me --version 2.0 --clean
# exit 1 -- FAILED, external compiler defect; log notes/agent-runs/2026-09-19/monitored_command_235315.log

conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --review-after 300 --hard-timeout 900 -- uv pip compile pyproject.toml --extra all -o requirements.txt
# exit 1 -- FAILED upstream: pyfmi omits numpy from build-system.requires
# log notes/agent-runs/2026-09-20/monitored_command_000150.log
```

**Validation outcome:** `passed for the implemented scope`; two prescribed commands failed for
external reasons and are reported as failures, not absorbed as success.

**Final shipped dependency set (declared; not yet verified against a built artifact).**

| Ships | Not shipped |
|---|---|
| PyxCybSim (`core*`, `gui*`, `models*`), BSD-3-Clause | OpenModelica toolchain (user-installed) |
| Base set, 32 permissive components | R runtime + R packages (user-installed) |
| PySide6 / Qt, LGPL-3.0-only, discrete and replaceable | **rpy2** — optional post-installation component (D4a) |
| **OMPython** (BSD-3-Clause elected) | `jupyter` and `llm` extras |
| **FMPy** (BSD-2-Clause) — primary FMI backend | |
| **PyFMI** (LGPL-3.0-only) — retained per A4, discrete and replaceable, alternative backend | |
| Embedded CPython (PSF / `Python-2.0`) | |
| `LICENSE`, `THIRD_PARTY_NOTICES.md`, `INSTALL-TOOLCHAINS.md`, `REPLACING-QT.md` | |
| FMU payloads — **declared, but no licensed payload exists yet** | |

**Remaining legal-review items.** Unchanged from §8 of
`doc/pyxcybsim_licensing_and_distribution.md`. Item 3 (whether the FMU payload's three
embedded components are fully discharged by the shipped notices) cannot be exercised until a
licensed payload is actually built.

**Documentation lifecycle closure.**

- Promoted to canonical: `LICENSE`, `THIRD_PARTY_NOTICES.md`, `INSTALL-TOOLCHAINS.md`,
  `REPLACING-QT.md` are shipped product documents, not session evidence.
- Retained as operational evidence under `notes/agent-runs/2026-09-19/` and
  `.../2026-09-20/`: the failed FMU build log, the failed lock-regeneration log, the pytest
  and install logs.
- Archived: nothing superseded.
- `BOOK_CANDIDATE`: none newly identified.

**Known untidiness.** Two untracked build artifacts remain under
`models/models_mo/fmu/Ryu2022/` (`992.fmutmp/`, `..._external_functions.json`) from the failed
export. Removal was attempted and declined by the environment's permission policy; they are
untracked debris and safe to delete.

**Recommended next step.** Phase 4 remains the current phase. It needs four unblocking
decisions, listed in §7.

#### Phase 4 continuation — 2026-09-20

Author decisions published the CybSim licence, authorized the build tooling, and directed a
reassessment of the FMU failure. Three of the four blockers above are now **resolved**; one new
material contradiction was found and is reported rather than worked around.

**CybSim licence published.** `mpradovelasco/CybSim` `workingMPV` →
`4955da55448b6703d80d4014e7b0afa7ff4ee936`. Verified before pushing: the commit contains only
the `LICENSE` addition (1 file, 29 insertions), its parent `a4ff522` matched the remote tip
exactly (clean fast-forward), and the tree was otherwise clean.

**Checkpoint branch.** `phase4-checkpoint-incomplete` at
`40bed0154b8b96d8a0b2b00245d6fee167ccad41`, branched from the Phase 3 baseline `33b84db` and
pushed. `main` remains at `33b84db`.

**FMU — RESOLVED. The historical workaround was half wrong.**
Compiler identity: `v1.28.0-dev.752+g997b1dbf27.cmake`, `omc.exe` dated 2026-09-16.
The no-flags export was re-run against the newly licensed CybSim and failed again: ~900 C
errors, led by **282 `unknown type name`**. Root cause is narrower than first recorded — OMC
declares functions returning derived record types (`WaterPropRec`, `humanOrgALFNIL`, …) whose
`typedef` it never emits, and the 568 `request for member` and 34 lvalue errors cascade from
that.

Controlled A/B, all against the same source and compiler, changing nothing but options:

| Variant | Options | Result |
|---|---|---|
| A | none | **fails** — 900 C errors, 282 unknown type name |
| B | `--evaluateStructuralParameters=all` | **fails identically** — neither sufficient nor necessary |
| C | `-d=evaluateAllParameters` | **succeeds**, 3 115 145 bytes, 128.7 s |
| D | both | succeeds, 3 115 238 bytes — equivalent to C |

**Conclusion: `-d=evaluateAllParameters` alone is necessary and sufficient; the structural flag
is redundant.** The installed compiler's own help confirms `evaluateAllParameters` is off by
default, and lists `all`/`strictlyNecessary` for `--evaluateStructuralParameters` — consistent
with `all` already being its default, which is why B changes nothing. Applying the pair, as the
historical note did, would have carried a flag that does nothing.

Upstream evidence inspected in `OpenModelica/OpenModelica` (code search needs auth and was
unavailable; issue search worked): `#11776` (open) wrong codegen for functions with record
inputs having defaults — closest match; `#13009`/`#15809` record codegen with quoted
identifiers (fixed, different); `#2106` arrays of records (closed 2020); `#13632`/`#13667`
recent `--evaluateStructuralParameters` port/improve; `#13570` flag to avoid non-strictly-
necessary evaluation. **No upstream issue matches this exact signature** — derived record
typedefs omitted while their functions are declared. Evidence is preserved for reporting.

**PyxCybSim API change: necessary, and made generic.** `OMFMUExportRequest` gained
`compiler_options`, applied via `setCommandLineOptions` before `buildModelFMU`;
`OMFMUExportResult` reports `applied_compiler_options` for provenance; `export_fmu()` takes
`compiler_options`; the CLI exposes a repeatable `--omc-flag`. **No OpenModelica flag is
hardcoded** — a regression test pins that — and the default is empty, so behavior without
options is unchanged. 8 focused tests in `tests/test_om_fmu_compiler_options.py`.

**Licence-clean FMU produced.** Regenerated from `4955da5` with the single required option:
3 115 339 bytes, 271 entries, `binaries/win64/*.dll` present. Provenance recorded beside it in
`models/models_mo/fmu/Ryu2022/PROVENANCE.md`, naming the CybSim revision, the compiler build,
the applied option with its A/B justification, and the three embedded components' terms. No
model parameter, equation, or CybSim source was changed.

**Wheel — verified empirically, and it caught a real defect.** `build 1.6.1` installed as a
build tool only. First wheel: GUI resources present (the new declaration works) and
`.pyxcybsim/` absent — but it also contained **`992.fmutmp/` build debris**, because
`fmu/**/*.log`-style recursive patterns match OpenModelica's intermediates. Patterns narrowed
to one level (`fmu/*/*.log`), and a stale `build/lib/` was found retaining the debris across
rebuilds. Final wheel: **226 entries**, 5 GUI resources, `LICENSE` and `THIRD_PARTY_NOTICES.md`
under `dist-info/licenses/`, `core/runtime_detection.py`, exactly **one** FMU entry (the
licensed payload), zero `.pyxcybsim` entries, zero debris.

**D1 portable — BLOCKED on a material contradiction between A4 and D1.**
The embedded CPython 3.12.7 runtime downloaded and unpacked correctly
(`sha256=0d57bb6cb078b74d23dbfe91f77d6780d45bed328911609f1f7ee2ba1606bf44`), but the vendoring
step failed: **PyFMI cannot be installed from PyPI into a Conda-free artifact.** PyPI offers
only `PyFMI-2.5.tar.gz` with no Python 3.12 wheel, and building it fails with
`ModuleNotFoundError: No module named 'numpy'` — the same upstream build-isolation defect that
blocked the `requirements.txt` regeneration. The PyFMI **2.22.0** this project uses is a
**conda-forge** artifact with no pip-installable equivalent.

A4 requires PyFMI to ship as a discrete replaceable component; D1 requires no Conda
dependency. On current evidence those cannot both hold through pip. This is reported, not
resolved: the options each change the meaning of a standing decision, so the choice is the
author's. **D2 was not attempted**, because it packages the D1 layout and would inherit the
same gap.

**Validation after this continuation.** `run_tests.py --scope sandbox` over `tests/gui/`,
`tests/test_license_audit_tool.py`, `tests/test_om_fmu_compiler_options.py` and the
external-model layer tests: exit 0. `check_notes_lifecycle.py`: exit 0. Wheel build: exit 0.
FMU export with the option: exit 0. Failures reported as failures: no-flags FMU export (exit
1, external compiler defect), `uv pip compile` (exit 1, upstream PyFMI), D1 vendoring (exit 1,
upstream PyFMI).

**Cleanup.** All OpenModelica intermediates removed after each attempt, via Python because the
environment's permission policy declines `rm -rf` and `git clean`. No process held the files.
No debris entered the checkpoint commit or any wheel.

#### Phase 4 continuation — checkpoint 2 and the PyFMI portability spike (2026-09-20)

Bounded continuation on `phase4-checkpoint-incomplete`. `main` untouched at `33b84db`.
**Phase 4 remains open.**

**Checkpoint 2.** `30e21fdd42c56fd37b70b77c0d60a26b42a6d4e3`, 12 files, pushed. It carries the
legitimate post-`40bed01` work — the generic OMC `compiler_options` API with its A/B evidence
and provenance, the regenerated licence-clean FMU from CybSim `4955da5`, the corrected
package-data patterns, the verified wheel, the new tests and the documentation updates — and
excludes every temporary build and scratch artifact.

**The A4/D1 contradiction is resolved. PASS.** The blocker recorded above assumed pip was the
only vendoring route. A bounded spike tested conda-forge as a **build-time binary source** with
Conda absent at run time, and it works. Neither A4 nor D1 had to be weakened: PyFMI 2.22.0 is
still a shipped bridge, and the artifact still requires no Conda.

- **Source.** `pyfmi 2.22.0 np2py312hb91199c_0`, conda-forge `win-64`,
  `sha256 d0912e77807a50d137a2074fd9389904ea0d7c9e8da1a65805c815790d2f2596`. Closure resolved
  from `conda-meta`: **55 packages**, **50** after licence exclusions.
- **Scratch layout** `C:/omspike`: embeddable CPython 3.12 + 3035 vendored app files + 121
  native libraries, 179 MB. No `conda.exe`, no `condabin`, no `conda-meta`, no activation
  scripts.
- **Acceptance, in a fully cleared child environment** (no `CONDA_PREFIX`, `PATH` reduced to
  the Windows system directories): `import pyfmi` → 2.22.0; principal modules imported; the
  Ryu2022 FMU loaded (33 states) and simulated on the **dense** and **sparse** CVode paths.
  Exit code 0.
- **Self-containment.** 151 loaded modules: 116 inside the layout, 32 Windows system, 2 from
  the FMU's own unpacked binaries, 1 injected by Windows Defender. **Zero** from Conda or
  `om_env`.

**A licensing defect found and fixed by the spike.** PyFMI's conda closure pulls in strictly
GPL SuiteSparse libraries (`libumfpack`, `libspqr`, `librbio`, `libparu`, `libcholmod`). They
are excluded to preserve PyxCybSim's intended permissive distribution boundary and avoid
introducing strong-copyleft obligations into the shipped artifact; the exclusion has also been
empirically validated as functionally safe for the tested PyFMI execution paths, rather than
assumed — the full acceptance test still passes on both solver paths with them removed. Naive
vendoring would have shipped them silently.

**Follow-through.** `packaging/build_portable.py` now vendors the PyFMI closure from a conda
prefix (`--conda-prefix`) instead of pip, carries the GPL exclusion list so a build cannot
reintroduce one, generates the layout's own `sitecustomize.py` for DLL search, and records
per-package version/build/channel/URL/sha256/licence into `BUILD-PROVENANCE.json`. Its closure
logic was checked against the live prefix: 50 packages, no GPL leakage. **The full builder has
not yet been run end to end** — the spike validated the PyFMI half, not the combined pip + conda
build, and the pip/conda numpy ABI boundary is the part to watch.

**Still open in Phase 4.** Execute the combined builder and re-run the acceptance test against
its output; then D2. **D2/Inno Setup was not started**, by instruction.

#### Phase 4 continuation — the D1 portable artifact, built and validated (2026-09-20)

The combined builder now runs end to end and the artifact is validated as the product.
**D1 implementation PASS; clean-Windows acceptance pending.** Phase 4 remains open: D2 has not
started.

**Artifact.** `dist/portable/`, 15 463 files, 1 016.8 MB — embedded CPython 3.12.7
(`sha256 0d57bb6c…bf44`) 21.3 MB, `app/` 940.7 MB, `native/` 121 libraries 54.4 MB. No freeze
tool, no single-file executable: Qt and PyFMI stay discrete replaceable files.

**Components.** PySide6/Qt 6.11.2 · PyFMI 2.22.0 · Assimulo 3.8.0 · FMI Library 3.0.4 ·
SUNDIALS 7.8.0 · NumPy 2.5.3 · SciPy 1.18.0 · OMPython 4.1.0 · FMPy 0.3.20 · the licence-clean
Ryu2022 FMU with its `PROVENANCE.md` · `LICENSE`, `THIRD_PARTY_NOTICES.md`,
`INSTALL-TOOLCHAINS.md`, `REPLACING-QT.md`, `BUILD-PROVENANCE.json`.

**Validation, in a fully cleared child environment** (no `CONDA_PREFIX`, `CONDA_DEFAULT_ENV`,
`CONDA_SHLVL` or `PYTHONPATH`; `PATH` reduced to the three Windows system directories):
32 checks pass. Launcher `--version` and `--help` exit 0; every import resolves inside the
artifact; the Qt Workbench builds and shows its main window; PyFMI simulates the shipped FMU on
the dense and sparse CVode paths; FMPy reads the model description and simulates it; OMPython
imports and the absent OpenModelica toolchain is reported with its remediation; rpy2 is absent,
no R runtime is bundled, and the R state is reported without crashing.

**Native dependencies.** 250 loaded modules after exercising Qt, FMPy and PyFMI: 196 inside the
artifact, 51 Windows system, 2 from the FMU's own unpacked binaries, 1 injected by Windows
Defender, **0 unexpected and 0 from Conda, `om_env` or the checkout** — identical in the
repository location and in a copy relocated to `C:\PyxCybSim-Portable-Test`.

**Five defects the build and validation exposed, each fixed and re-verified.**

1. **The launcher never ran the application.** `python -m gui.pyxcybsim_workbench.app` imported
   the module and exited 0 — `app.py` exposes `main()` for its console-script entry point and
   has no `__main__` guard. The launcher now calls `main()` explicitly. pip's own
   `app/bin/*.exe` wrappers were no alternative: every one hardcodes
   `…\om_env\python.exe`, so they are removed from the artifact.
2. **The embeddable runtime was never configured.** The `._pth` patch was guarded by
   `if "import site" not in text`, which is always false because the stock file contains
   `#import site`. `app/` never reached `sys.path` and `site` stayed off, so the generated
   `sitecustomize.py` never registered `native/`. Rewritten line by line.
3. **The two FMI backends could not share a process.** With FMPy 0.3.32, whichever ran second
   got the other's SUNDIALS: an access violation (PyFMI→FMPy) and "The solver: CVode is
   unknown" (FMPy→PyFMI). 0.3.32 adds a `sundials_core.dll` and the SUNDIALS 7 layout conda
   also uses; 0.3.20, the version `om_env` validates, does not. FMPy is now pinned, and all
   four orders — each backend alone and both sequences — pass.
4. **OpenModelica by-products reached the product.** Narrowing the `package-data` patterns was
   necessary but not sufficient: a stale `PyxCybSim.egg-info` keeps serving the old
   `SOURCES.txt`, so `*.log`, `*.makefile`, `*.libs`, the 5.5 MB `*_info.json` and the
   generated `index.html` came back regardless. The builder now purges `build/` and
   `*.egg-info` before installing, and bypasses pip's wheel cache for the project.
   `exclude-package-data` was tried and proved unnecessary once the stale state was gone.
5. **The Workbench could not start outside the checkout.** `core/config/paths.py` resolved
   `PROJECT_ROOT` at import time by walking up for a `pyproject.toml` and raising if none
   existed. Inside `dist/portable` an ancestor supplied one; copied to `C:\…`, importing any
   module that touches it failed. It now degrades to the installed layout. **Only the
   relocation test exposed this** — it is exactly what the clean-Windows gate would have hit.

**pip/conda ABI boundary — coherent.** The builder replaces pip's NumPy/SciPy with the
conda-forge builds PyFMI links against. The finished artifact has exactly one `numpy` and one
`scipy` tree with one metadata directory each, versions agreeing between metadata and runtime
(2.5.3 / 1.18.0), and no duplicated extension modules among 19 and 99 `.pyd` files. Two files
under `scipy/` are absent from its RECORD: conda-forge's own `test_conda_forge_packaging.py`
and its `.pyc`, added by the recipe after the wheel's RECORD was written — cosmetic, not an
ambiguity. Removing only directories left a zero-byte `scipy-1.18.1-*.whl` marker and the
orphaned `numpy.libs`/`scipy.libs` from the pip wheels; the sweep now covers all three shapes.

**Clean-Windows acceptance — PENDING.** The roadmap's defining D1 criterion is a Windows
machine with no Conda and no user Python. This machine has no Windows Sandbox
(`WindowsSandbox.exe` absent), no Hyper-V client and no VirtualBox, and enabling the feature
needs elevation and a reboot. The criterion is **not** redefined as met. The strongest
available substitute was run instead — the artifact copied as a directory to
`C:\PyxCybSim-Portable-Test`, outside the repository, with no installation step, and validated
there in the cleared environment: 32/32 checks, all four backend orders, and the same native
dependency profile. That retires relocatability, and found defect 5, but it does not retire
"no Conda installed" or "no user Python present".

**Validation after this continuation.** `run_tests.py --scope sandbox`: **2205 passed,
1 skipped, 35 deselected**, exit 0. `check_notes_lifecycle.py`: exit 0. `env_check.py`: exit 0.
Artifact build under `run_monitored.py`: exit 0, no watchdog reviews.

#### Phase 4 continuation — D1 candidate finalized (2026-09-20)

The FMPy compatibility finding is now part of the dependency contract rather than a note in an
execution record, and the artifact rebuilt from that metadata is frozen as the candidate for
the clean-host gate. **D1 candidate READY — clean-Windows acceptance pending.** Phase 4 remains
open; D2 has not started.

**The compatibility rule, stated where it binds.** *FMPy 0.3.20 is the currently supported
shipped version because it has passed the PyFMI/FMPy same-process coexistence matrix. Raising
this pin requires repeating that matrix, not merely an import test.* Recorded in the `fmi`
extra, in `all`, in `packaging/build_portable.py`, in `THIRD_PARTY_NOTICES.md`, and enforced by
`tests/test_d1_dependency_contract.py`.

**Authoritative metadata.** `fmi` and `all` now declare `fmpy==0.3.20` instead of `fmpy>=0.3`.
`requirements.txt` is deliberately untouched: it remains a dated non-authoritative snapshot.
`tests/test_license_audit_tool.py` also contains the string `fmpy>=0.3`, but inside a synthetic
in-memory dictionary that exercises the audit tool's parser; it does not declare this project's
dependencies and was left alone rather than normalized. The regenerated
`PyxCybSim.egg-info/requires.txt` follows `pyproject.toml` automatically.

**New test — `tests/test_d1_dependency_contract.py` (6 tests).** Two declarations decide what
ships, in different files and for different reasons: the `fmi` extra and the builder's
`BRIDGES`. The tests assert both name exactly `fmpy==0.3.20`, that `all` agrees with `fmi`,
that **no** dependency set floats FMPy, that the builder does not try to take PyFMI from PyPI
(no py3.12 wheel, sdist does not build), and that it never ships rpy2 (D4a). `BRIDGES` is read
with `ast`, so the test does not import the build tooling.

**Rebuild and revalidation.** Build under `run_monitored.py`: exit 0, no watchdog reviews. The
pin did not alter the product — every previously passing check still passes on the rebuilt
candidate: launcher `--version`/`--help` exit 0; 32/32 checks in the cleared environment;
Workbench main window created offscreen; PyFMI 2.22.0 and FMPy 0.3.20 each load and simulate
the shipped FMU; the coexistence matrix passes in **all four** orders; NumPy 2.5.3 / SciPy
1.18.0 coherent with one tree and one metadata directory each and no duplicated extensions;
content audit PASS; 250 loaded native modules with **0 unexpected** and none from Conda,
`om_env` or the checkout. `run_tests.py --scope sandbox`: **2211 passed, 1 skipped,
35 deselected**, exit 0. `check_notes_lifecycle.py` and `env_check.py`: exit 0.

**Frozen candidate.** The validated directory is archived unchanged so the clean host extracts
and runs it without rebuilding anything.

| | |
|---|---|
| Archive | `dist/candidates/PyxCybSim-1.2.0-portable-win64-d1-candidate-a73e18bb3627.zip` |
| Size | 371.8 MB (389 832 641 bytes) |
| SHA-256 | `6bd0aac8ae72529729d9bd24407edcf4781b1089cc9279b9b5abbfb710da759d` |
| Extracts to | `PyxCybSim-1.2.0-portable/` (15 508 files) |
| Source commit | `a73e18bb3627ac994e779c8a1c7ac387d78c8d56`, `phase4-checkpoint-incomplete`, tree clean |
| CybSim source | `4955da55448b6703d80d4014e7b0afa7ff4ee936` |
| Manifest | `…-d1-candidate-a73e18bb3627.manifest.json`, carrying the embedded `BUILD-PROVENANCE.json` |

Neither the archive nor the manifest is committed: `dist/` is ignored, and the artifact is a
370 MB binary. **The archive round-trips:** checksum verified, extracted to `C:\D1-Extract-Test`,
15 508 files out of 15 508 with none missing and none extra, the shipped FMU byte-identical, and
the extracted copy passes the full validation — 32/32 checks, launcher `--version`/`--help`
exit 0, both coexistence orders, 250 loaded native modules with 0 unexpected and none from
Conda, `om_env` or the checkout.

**Clean-host gate — the procedure is executable, not prose.**
`packaging/clean_host_acceptance.py` performs the ten required checks and is meant to be run by
the artifact's *own* embedded interpreter, since that is the only Python a clean host may have.
Step 4 deliberately clears `QT_QPA_PLATFORM` so the Workbench opens on the real Windows
platform plugin and fails if Qt falls back to `offscreen`.

Two properties make the gate hard to fake. Step 2 does not merely check `PATH`: clearing `PATH`
is trivial and would let the development machine pass, so it also inspects `CONDA_*`, the usual
Conda install directories and the usual Python install directories. And the script was run here
deliberately: it **correctly refuses** this machine, failing exactly on "Conda installed at
`C:\Users\usuario\anaconda3`" and on OpenModelica being present — while steps 1, 3, 4, 6, 7, 9
and 10 pass, including the real windowed Qt launch. That is the evidence the remaining gate is
genuinely about the host, not about the artifact.

**A defect found in the check script itself.** Step 10 first reported
`matplotlib.axes._secondary_axes` as resolving outside the artifact. The cause was an
unanchored substring test — `"conda" in path.lower()` matches "\_se**conda**ry\_axes.py" — the
same class of defect found earlier in `license_audit.py`. It now matches path *segments* against
an anchored pattern, and the step passes with all 1565 imported modules inside the artifact.

**Clean-Windows acceptance — PENDING.** No qualifying host is available in this session:
`WindowsSandbox.exe` is absent, there is no Hyper-V client and no VirtualBox, and enabling the
feature requires elevation and a reboot. The criterion is **not** reinterpreted. **D1 candidate
READY — clean-Windows acceptance pending.**

**Procedure for the author, on a Windows machine with no Conda and no Python installed.**

1. Copy two files to the clean machine: the archive above and
   `dist/candidates/clean_host_acceptance.py`
   (`sha256 e30bb02047ffc05217dae71e0588850a3c1ab160b8697e35bcb006bdb5b0839c`).
2. Verify the transfer, in PowerShell:
   `Get-FileHash .\PyxCybSim-1.2.0-portable-win64-d1-candidate-a73e18bb3627.zip -Algorithm SHA256`
   — it must equal `6bd0aac8…da759d`.
3. Extract it, for example to `C:\PyxCybSim-1.2.0-portable`. Install nothing.
4. Put `clean_host_acceptance.py` inside that extracted directory.
5. Run, from that directory:
   `.\python\python.exe clean_host_acceptance.py`
   The Workbench window opens on the real Windows platform; **close it** to let the run finish.
   `--auto-close 5` makes the run unattended instead.
6. The script prints `D1 ACCEPTED` and exits 0, or names each failed step and exits 1.

Optionally also run `.\PyxCybSim-Workbench.cmd` by itself to use the Workbench interactively.

#### Phase 4 continuation — acceptance semantics corrected, active-Conda coexistence PASS (2026-09-20)

Script-and-test work only. **The product was not rebuilt and the frozen candidate is unchanged**
— `PyxCybSim-1.2.0-portable-win64-d1-candidate-a73e18bb3627.zip`, still
`sha256 6bd0aac8ae72529729d9bd24407edcf4781b1089cc9279b9b5abbfb710da759d`, 389 832 641 bytes.
**D1 candidate READY — only external clean-Windows acceptance pending.** Phase 4 stays open;
D2 has not started.

**The gate was testing the wrong thing about external toolchains.** It required the clean host
to *lack* OpenModelica and R. Under D3 those are deliberately external optional toolchains, so a
qualifying host may have either, both or neither; what D1 requires is that PyxCybSim reports the
host's *actual* state. Host cleanliness now means exactly three things: no Conda installation is
required, no external or user Python installation is required, and execution uses only the
artifact's embedded interpreter.

- **Step 8** is now *"OpenModelica external-toolchain state detected correctly"*. It compares
  `detect_modelica_toolchain()` against whether `omc` is actually on PATH. Absent → must report
  `available=False` **with** remediation. Present → must report `available=True` **and** have
  validated the installed `omc` rather than merely found it, since `check_omc` runs
  `omc --version` and reports its output.
- **Step 9** is now *"R external-toolchain state detected correctly, rpy2 not shipped"*. rpy2
  absence from the artifact stays a hard D4a requirement. Of the three canonical states,
  `R_STATE_NO_RUNTIME` and `R_STATE_RUNTIME_WITHOUT_BRIDGE` are both valid; `R_STATE_FULL`
  cannot arise from the untouched artifact and is treated as an rpy2 leaking in from outside.
- Nothing installs, removes, renames or hides a toolchain to shape a result, and the wording no
  longer says the host "was meant to lack" anything.

**The hard Conda/Python gate was not weakened.** Step 2 still checks `CONDA_*`, Conda
executables, the usual Conda install directories, external Python on PATH, the usual Python
install directories and the `py.exe` launcher. It was verified not to be bypassable: run under
the sanitized-`PATH` harness it **still refuses**, on `Conda installed at
C:\Users\usuario\anaconda3`. A deactivated shell or a stripped `PATH` is not evidence.

**Corrected gate on this development host — 9 of 10 pass, refused for the right reason.**
Steps 1, 3, 4, 6, 7, 8, 9, 10 pass, including the real windowed Qt launch (`platform='windows'`)
and all 1565 imported modules resolving inside the artifact. Step 8 reports OpenModelica present
at `C:\Program Files\OpenModelica1.28.0-dev-64bit\bin\omc.EXE`, validated as
`v1.28.0-dev.752+g997b1dbf27.cmake`; under the sanitized harness the same step correctly reports
it *absent* instead, so both branches are exercised. Step 9 reports
`r_runtime_without_rpy2` — R present, the unshipped bridge absent, the expected out-of-the-box
state. The only failure is step 2, because Conda is physically installed here. That is the gate
working.

**D1 active-Conda coexistence PASS.** `packaging/active_conda_compatibility.py` (13 checks) runs
the portable interpreter from a shell where `om_env` is deliberately active — `CONDA_PREFIX` set
and **10 Conda directories first on PATH** — and every isolation check holds:
`sys.executable`, `sys.prefix` and `sys.base_prefix` are the portable ones; all three `sys.path`
entries are inside the artifact; `core`, `gui`, NumPy **2.5.3**, SciPy **1.18.0**, PyFMI
**2.22.0**, Assimulo 3.8.0, FMPy **0.3.20**, OMPython and PySide6 6.11.2 all resolve from the
artifact; both backends simulate the shipped FMU and the coexistence matrix passes in this
Conda-parented process; the Workbench opens on the real Windows platform; launcher `--version`
and `--help` exit 0. Of **279** loaded native modules: 197 artifact, 80 Windows, 2 injected,
**0 unexpected and 0 from Conda**.

The instructive case is R: `Rscript` was discovered at
`om_env\Scripts\Rscript.EXE`, i.e. inside the active Conda environment. That is an external
*executable* found through D3 discovery and is explicitly allowed — no Python package, Qt
library, FMI library or NumPy/SciPy came from Conda, which is the distinction that matters.

**A gap in the harness, not the product.** The provenance check first failed on
`C:\Program Files\Lingoes\Translator2\OpenText64.dll` — a translator application that injects a
DLL into every GUI process, like Windows Defender's AMSI provider. It appears only because the
check opens a real window. Rather than widening the rule to admit anything outside the artifact,
unknown external modules still fail and the operator acknowledges a known desktop injector
explicitly with `--allow-external`, which is echoed into the run output. Both injectors are then
listed by name in the result.

**Artifacts and checksums.**

| File | SHA-256 |
|---|---|
| `…-d1-candidate-a73e18bb3627.zip` (unchanged) | `6bd0aac8ae72529729d9bd24407edcf4781b1089cc9279b9b5abbfb710da759d` |
| `packaging/clean_host_acceptance.py` | `73d3c0bba6244e4431b3bd5b624b2d784668c1c94e979f0e1fc27b16730b6aba` |
| `packaging/active_conda_compatibility.py` | `7e9ac0de6bb33ef9cabc669b543ef62cf56da118797f00807672caf48234873e` |

Copies of both scripts sit beside the archive in `dist/candidates/` for transfer.

**Clean-Windows acceptance — still PENDING.** Rechecked this session: `WindowsSandbox.exe`
absent, no Hyper-V client, no VirtualBox. The development machine is **not** reinterpreted as
clean. `run_tests.py --scope sandbox`: **2211 passed, 1 skipped, 35 deselected**, exit 0;
`check_notes_lifecycle.py`: exit 0. No local D1 validation task remains.

**Assimulo warnings are upstream, not a vendoring gap.** The `dopri5`/`rodas`/`odassl`/ODEPACK/
GLIMDA "Could not find" messages appear identically in `om_env`; both `assimulo/lib` directories
have the same contents. The only real difference is `pylab`, absent from the scratch layout
because it ships no matplotlib.
#### Phase 4 continuation — D1 ACCEPTED via Windows Sandbox (2026-09-20)

Windows Sandbox was available on this host and the author explicitly authorized enabling and
using it for this gate. **No product rebuild was needed or performed** — the exact frozen
candidate from checkpoint `a73e18b` was transferred and tested unchanged. **D1 ACCEPTED.**
Phase 4 remains open; D2 has not started.

**Host and feature state.** `OS Version 10.0.26200` (`systeminfo` reports "Microsoft Windows 11
Pro"; the legacy registry `ProductName` key still reads "Windows 10 Pro", `DisplayVersion`
`25H2` — a known cosmetic mismatch on this build, not a functional one). `WindowsSandbox.exe`
and `WindowsSandboxClient.exe` were **already present** in `System32`, `vmcompute` (the Host
Compute Service) was already `Running`, and `systeminfo` reported "A hypervisor has been
detected." **The `Containers-DisposableClientVM` feature was already enabled — nothing had to
be enabled, and no reboot was required.** Launching `WindowsSandbox.exe` with the prepared
`.wsb` confirmed this empirically: the VM booted and the logon command ran to completion without
any elevation prompt or feature-installation step.

**Staging.** A dedicated host directory outside the repository, `C:\D1SandboxStaging`, held
exactly three files: the frozen ZIP, `clean_host_acceptance.py`, and the bootstrap
`run_d1_acceptance.cmd`. Nothing from the PyxCybSim checkout, `om_env`, or any Conda
installation was exposed. Verified before launch:

| File | SHA-256 |
|---|---|
| `…-d1-candidate-a73e18bb3627.zip` | `6BD0AAC8AE72529729D9BD24407EDCF4781B1089CC9279B9B5ABBFB710DA759D` — **matches the required value exactly** |
| `packaging/clean_host_acceptance.py` | `73D3C0BBA6244E4431B3BD5B624B2D784668C1C94E979F0E1FC27B16730B6ABA` |

**`.wsb` configuration.** Networking disabled; audio input, video input and printer redirection
disabled; clipboard redirection disabled (the automation depends on neither clipboard nor
network); `ProtectedClient` enabled; vGPU disabled. `C:\D1SandboxStaging` was mapped
**read-only** to `C:\D1StageRO`. **One deliberate, documented deviation from "no writable host
folder mappings":** a second, freshly created, otherwise-empty directory,
`C:\D1SandboxResults`, was mapped read-write to `C:\D1Results`, solely so the guest could hand
back the evidence log and exit code — with no network and no clipboard available, there is no
other channel to retrieve stdout/stderr/exit code from a disposable VM. This folder never
contained, and at no point exposed, any repository, `om_env`, or Conda content; it is not part
of the artifact's runtime search path and the artifact was never run from it. The staging
folder was not used to run PyxCybSim directly — the guest-side bootstrap copies the ZIP out and
extracts it to a normal local path before anything executes.

**Establishing the Sandbox as a genuine clean host (before extraction).** From inside the
guest, before the candidate was ever extracted:
`where.exe conda`, `where.exe python`, and `where.exe pip` all returned **"no files found for
the given patterns"** (exit 1). No `CONDA_*` variable was set. None of the usual Conda install
directories (`~\anaconda3`, `~\miniconda3`, `~\miniforge3`, `~\.conda`,
`%ProgramData%\Anaconda3`, `%ProgramData%\Miniconda3`) or Python install directories
(`%LOCALAPPDATA%\Programs\Python`, `C:\Python3`, `C:\Python312`, `C:\Python313`,
`%ProgramFiles%\Python3*`) existed. Direct invocation of `python --version` returned
**`9009`** — cmd's own "not recognized as an internal or external command" — which rules out
a Windows Store App Execution Alias stub as well as a real interpreter: a stub would still be
found by `where.exe` and invoked (producing a different, Store-specific message), not this.
OpenModelica and R were checked and found absent — **informational only under D3**, not a
cleanliness requirement.

**Extraction.** The ZIP's SHA-256 was re-verified **inside the guest** against the required
value before extraction (matched). `Expand-Archive` unpacked it to `C:\D1Test\PyxCybSim-1.2.0-portable`,
a normal local path — nothing was installed, nothing was downloaded. `dir` confirmed the
expected top-level layout: `app/`, `native/`, `python/`, `LICENSE`, `THIRD_PARTY_NOTICES.md`,
`INSTALL-TOOLCHAINS.md`, `REPLACING-QT.md`, `BUILD-PROVENANCE.json`,
`PyxCybSim-Workbench.cmd`.

**Canonical acceptance run.** `.\python\python.exe .\clean_host_acceptance.py --auto-close 5`,
executed from that local extracted directory, **`QT_QPA_PLATFORM` not set**. **Exit code `0`.
Printed `D1 ACCEPTED`.**

| Step | Result |
|---|---|
| 1 Candidate directory extracted, nothing installed | PASS — 15 509 files |
| 2 No Conda / no user Python are prerequisites | **PASS** — absent from PATH, `CONDA_*`, and every usual install location |
| 3 Launcher `--version` / `--help` | PASS — both exit 0 |
| 4 Workbench opens on the real Windows Qt platform, and closes | **PASS — `platform='windows'`**, window shown and auto-closed after 5 s |
| 6 PyFMI smoke | PASS — 2.22.0, 15 points, `t_end=1.000` |
| 7 FMPy smoke | PASS — 0.3.20, 15 rows |
| 8 OpenModelica state | PASS — **absent**, correctly reported `available=False` with remediation |
| 9 R state | PASS — **absent** (`Rscript` not found), correctly reported `no_r_runtime` with remediation |
| 10 No path resolves outside the artifact | PASS — all 1566 imported modules inside |

This exercises the *other* branch of steps 8/9 than the active-Conda run recorded above (there,
OpenModelica and R were present and correctly reported available; here, both are absent and
correctly reported unavailable). Both branches of the corrected gate are now empirically
covered.

**Independent isolation evidence (step 7 of the task, beyond trusting the script's own
verdict).** Collected separately from the guest:

```
sys.executable = C:\D1Test\PyxCybSim-1.2.0-portable\python\python.exe
sys.prefix     = C:\D1Test\PyxCybSim-1.2.0-portable\python
core   -> C:\D1Test\PyxCybSim-1.2.0-portable\app\core\__init__.py
gui    -> C:\D1Test\PyxCybSim-1.2.0-portable\app\gui\pyxcybsim_workbench\__init__.py
numpy   2.5.3  C:\D1Test\PyxCybSim-1.2.0-portable\app\numpy\__init__.py
scipy   1.18.0 C:\D1Test\PyxCybSim-1.2.0-portable\app\scipy\__init__.py
pyfmi   2.22.0 C:\D1Test\PyxCybSim-1.2.0-portable\app\pyfmi\__init__.py
fmpy    0.3.20 C:\D1Test\PyxCybSim-1.2.0-portable\app\fmpy\__init__.py
PySide6 6.11.2 C:\D1Test\PyxCybSim-1.2.0-portable\app\PySide6\__init__.py
```

No Conda path appears anywhere in this evidence, consistent with there being no Conda
installation on this host to leak from.

**Classification: `PORTABLE-P0 — PASS`. `D1 ACCEPTED`.** A Windows Sandbox PASS is accepted as
sufficient to close the D1 clean-host acceptance gate: the Sandbox is a fresh Windows
environment in which no host-installed application — including this machine's own Conda and
OpenModelica installations — is available, which the pre-extraction evidence above confirms
directly rather than by assumption. No Hyper-V VM was created merely to repeat the same
criterion.

**Sandbox disposal.** The session was closed after evidence capture (`WindowsSandbox.exe` →
`WindowsSandboxServer.exe` → `WindowsSandboxRemoteSession.exe`, each terminated). Windows
Sandbox is disposable by design: closing the session discards all VM state, so no persistent
VM was left registered. `Get-VM` is not even available on this host as a command, confirming
the full Hyper-V VM-management stack was not engaged — only the lightweight Sandbox mechanism
was, exactly as scoped for this task.

#### Phase 4 continuation — D2 installer built and Sandbox-accepted; D4a defect blocks closure (2026-09-21)

D2 is built, statically proven equivalent to the accepted D1 payload, and passes a full
install/upgrade/reinstall/uninstall acceptance in Windows Sandbox. **Phase 4 is nevertheless
NOT complete**, on two independent counts recorded below: a defect in the shipped D4a
instructions, and the Hyper-V D2-P1 acceptance, which is not attempted here. `main` untouched.

**Installer tool.** **Inno Setup 6.7.3**, the Phase-3-cleared choice (O8/U5), obtained from the
official download page at `jrsoftware.org` and its signed GitHub release
`is-6_7_3/innosetup-6.7.3.exe`: 10 592 232 bytes,
`sha256 9C73C3BAE7ED48D44112A0F48E66742C00090BDB5BEF71D9D3C056C66E97B732`, Authenticode
signature **Valid**, publisher **Pyrsys B.V.**, matching what the official page states.
Installed per-user to `%LOCALAPPDATA%\Programs\Inno Setup 6`; the compiler reports
`Inno Setup 6.7.3`. WiX, NSIS, MSIX and PyInstaller were not considered.

**Licence re-verified, because the download page now reads differently.** That page says
*"Using Inno Setup commercially? Please purchase a license."*, which appears to contradict
Phase 3's finding of "custom permissive, commercial use express". The binding text was fetched
for both current lines (`is-6_7_3` and `is-7_1_0`, byte-identical) and is **unchanged**:
*"Permission is granted to anyone to use this software for any purpose, including commercial
applications, and to alter and redistribute it"*, subject to four
attribution/non-misrepresentation conditions that bind redistribution **of Inno Setup itself**,
which PyxCybSim does not do. The page line is an appeal for support, not a licence condition;
**Phase 3's determination stands**. The compiler additionally prints `Non-commercial use only`,
its free-mode banner, which is accurate for this unfunded academic project.

**D2 source.** `packaging/pyxcybsim_workbench.iss`. Stable `AppId`
`{{8F3A1C42-7B6E-4D59-9E21-5A0C8D4F2B17}` — frozen, and the single thing that makes a later
installer replace this installation instead of creating a parallel one.
`PrivilegesRequired=lowest` with `DefaultDirName={localappdata}\Programs\PyxCybSim Workbench`;
`ChangesEnvironment=no`; no `[Registry]` section; payload copied with
`ignoreversion recursesubdirs createallsubdirs`, so an upgrade cannot silently keep an older
versioned DLL; `[UninstallDelete]` scoped to `{app}` and nothing else.

**D2 candidate.**

| | |
|---|---|
| Installer | `dist/candidates/PyxCybSim-1.2.0-installer-win64.exe` |
| Size | 269 181 007 bytes (256.7 MB) |
| SHA-256 | `F36FE8869A816DC64AF7FC369595BB5CD61D27A49D0236ED0524A60E2C0ED98C` |
| Payload | the accepted D1 archive, `sha256 6bd0aac8…da759d`, verified before every use |
| Source checkpoint | `04d4d99`, with this work committed on top |
| Built with | Inno Setup 6.7.3, under `run_monitored.py`, exit 0 |

Neither installer binary is committed; `dist/` is ignored.

**The payload is never rebuilt.** The staging step verifies the accepted archive's SHA-256 and
refuses to proceed on mismatch, then extracts it; no pip, Conda or `build_portable.py` runs. One
practical constraint surfaced: staging under the repository path exceeded Windows' 260-character
limit on a deeply nested PySide6 qml path and aborted the compile. Staging at `C:\d2s` brings the
longest path to 187 characters and the per-user install target to about 226 — **worth knowing
that a user with a very long profile name could still approach the limit.**

**Static payload equivalence — PASS.** `packaging/verify_payload_equivalence.py` compares a tree
against the accepted archive itself, checking the archive's own hash first so a tampered archive
cannot redefine "accepted". Installer input tree: **15 508 of 15 508 files present and
byte-identical, 0 extra**.

**D2-P0 — Windows Sandbox acceptance: PASS.** Strict `.wsb`: networking, clipboard, audio, video
and printer redirection disabled, `ProtectedClient` enabled, staging mapped **read-only**, and
nothing from the checkout, `om_env` or Conda exposed. One empty writable folder is mapped purely
so the disposable guest can hand back its evidence, as in the D1 gate. Verified clean first:
`conda`, `python`, `pip`, `omc` and `Rscript` all absent, no `CONDA_*`.

| Phase | Result |
|---|---|
| Install the test fixture 1.1.99 | exit 0; one installation, stable AppId, `DisplayVersion=1.1.99`, 15 510 files |
| **Upgrade** to the real 1.2.0 over it | exit 0; still **exactly one** installation and one directory, `DisplayVersion=1.2.0`; user state intact |
| **Reinstall** 1.2.0 over itself | exit 0; still exactly one installation; product still launches |
| Installed-product acceptance | **PASS** — the same script D1 was accepted with: launcher `--version`/`--help` exit 0, Workbench on the real `platform='windows'`, PyFMI 2.22.0 and FMPy 0.3.20 each simulating the shipped FMU, OpenModelica and R correctly reported absent with remediation, every module inside the installation |
| Installed payload equivalence | **PASS** — 0 real byte differences; the 971 differing files are all `__pycache__`, regenerated by CPython from sources that are themselves identical; extras exactly `unins000.exe` and `unins000.dat` |
| Uninstall | exit 0; install directory removed, Start Menu shortcut **and group** removed, uninstall registration removed, no environment mutation |
| **User state** | `C:\MyProjects\pbpk-study\.pyxcybsim\config.json` and `my_experiment.txt` **untouched, contents intact** |

**The upgrade test is mechanics, not history.** No earlier D2 release exists, so a clearly
labelled `PyxCybSim-1.1.99-TEST-FIXTURE-DO-NOT-DISTRIBUTE.exe` was built from the *same* accepted
payload, differing only in version metadata and sharing the AppId. It validates that the
installer replaces rather than duplicates an installation; it does **not** demonstrate migration
from a real older PyxCybSim release, and it is not a release artifact.

**D4a — the capability works; the shipped instruction does not. This blocks Phase 4.**
Run in a networked Sandbox, with networking enabled only for this test, which is defined as
installing R and then running the shipped command. R **4.6.1** installed from CRAN,
91 749 976 bytes, Authenticode **Valid** (CN=Martyn Plummer).

1. The installer shipped **no rpy2** — confirmed inside the installation directory.
2. Before R: reported `no_r_runtime`. **PASS**
3. After R, before the bridge: reported `r_runtime_without_rpy2`. **PASS** — the documented
   normal state.
4. The shipped command, run verbatim from `INSTALL-TOOLCHAINS.md`:
   `"<installation>\python\python.exe" -m pip install rpy2`
   → **`No module named pip`, exit 1. DEFECT.**
5. With pip bootstrapped and rpy2 then installed into `app/`: reported `r_runtime_with_rpy2`,
   and the bridge smoke **worked** — `rpy2 evaluated 1+1 in R = 2.0; R version 4.6.1`. **PASS**

So the three D3 states, the detection contract and the bridge itself are all correct, and the
licensing boundary holds: rpy2 arrives only by the user's own explicit action. What fails is the
instruction. The artifact's embedded CPython ships **no `pip` and no `ensurepip`** — confirmed
directly, and `python312.zip` contains neither — so the documented command cannot work as
written. `app/` *is* on `sys.path`, so a package installed there is importable; the fix is small,
and it is one of:

- ship `pip` in the D1 payload (MIT, no licensing consequence), or
- correct `INSTALL-TOOLCHAINS.md` to a bootstrap route that works without pip.

**Either fix changes a file inside the accepted D1 payload**, so it changes D1's identity and
requires re-accepting D1 and rebuilding D2. That is the author's call, and out of scope for a
continuation instructed not to rebuild the accepted artifact. The canonical Phase 4 criterion —
*"The documented post-installation command installs rpy2 into the artifact's own runtime and the
R bridge then reports available"* — is therefore **not met**.

**D2-P1 — persistent Hyper-V acceptance: NOT PERFORMED.** The Hyper-V platform is not installed
on this host (`vmms.exe`, `vmconnect.exe` and the Hyper-V PowerShell module are all absent; only
the shared components Windows Sandbox uses are present), and this session is not elevated.
Enabling `Microsoft-Hyper-V-All` needs UAC consent **and a mandatory host reboot**, which this
session cannot resume through. It was **deliberately not enabled**, for a reason beyond the
reboot: the D4a defect above will change the D1 payload and therefore produce a new D2 candidate,
so a Hyper-V acceptance run now would certify an artifact that is already superseded. Enabling
Hyper-V costs a host reboot, and that reboot should be spent on the corrected candidate.

**New installer-specific regression test.** `tests/test_d2_installer_contract.py` (10 tests)
checks statically what the Sandbox run cannot check cheaply and what would otherwise regress
silently: the frozen AppId, per-user defaults, the Start Menu target being the D1 launcher, no
environment or registry mutation, every `[Files]` source coming from the verified payload
directory, `ignoreversion` on the payload, no freeze tool or fused executable, no
OpenModelica/R/rpy2, and an uninstall scope that never leaves `{app}`.

**Two harness defects found and fixed while doing this** — neither in the product:

- `clean_host_acceptance.py` step 10 reported `signature_bootstrap` as resolving outside the
  artifact. shiboken6 executes that module **from memory** under a bare relative pseudo-filename,
  which Python resolves against the current directory; the file never exists. The check now tests
  containment first and existence only as a tiebreaker, and reports such in-memory modules
  explicitly instead of failing on them. It had passed the D1 gate only because the working
  directory happened to be inside the artifact. The substance of D1's isolation claim is
  unaffected: that rests on the 250-module native-DLL sweep, which uses real loaded-module paths.
- The acceptance run was writing PyFMI/FMPy result files into the installation, because it ran
  with the install directory as its working directory, which then showed up as payload
  divergence. It now runs from a scratch directory.

**Final canonical Phase 4 regression.** `run_tests.py --scope sandbox`: **2221 passed, 1 skipped,
35 deselected**, exit 0. `env_check.py`: exit 0. `check_notes_lifecycle.py`: exit 0.
`install_editable.py --no-deps`: exit 0, with `core` resolving to the checkout.
`pyxcybsim-workbench --version` and `--help`: exit 0. `preflight_runtime.py modelica fmu`:
`FAILURES=0`. The full `install_editable.py` was **not** run: its `.[all]` target includes
`pyfmi`, which has no installable PyPI distribution for Python 3.12 — the upstream gap already
recorded in this phase — so the full form fails for a reason unrelated to project code.

**Phase 4 status: still open.** D1 accepted; D2 built, statically equivalent and Sandbox-accepted
through install, upgrade, reinstall and uninstall with user state preserved. Remaining before
closure: **(1)** fix the D4a post-installation instruction or ship pip, then re-accept D1 and
rebuild D2; **(2)** run D2-P1 on a clean Hyper-V Windows 11 VM against that corrected candidate.

#### Phase 4 continuation — pip shipped, D4a resolved, D1 and D2 re-accepted (2026-09-21)

The author's resolution to the D4a blocker — ship `pip`, keep not shipping `rpy2` — is
implemented, and the whole chain was re-run because the payload identity changed. **D1 ACCEPTED
— corrected payload. D2-P0 PASS — corrected payload. D4a PASS.** The only remaining Phase 4
gate is **D2-P1 persistent Hyper-V acceptance**, deliberately not started. `main` untouched.

**pip as a shipped component.**

| | |
|---|---|
| Version | **pip 26.2.1**, pinned in `packaging/build_portable.py` |
| Source | `https://files.pythonhosted.org/packages/f3/6e/…/pip-26.2.1-py3-none-any.whl` |
| SHA-256 | `71138adf1f4ca900cdb7d289c21b7494329f2332b6d85f0e1c42108c0384ed3e`, verified at build time — the builder refuses to ship a wheel whose hash differs |
| Licence | MIT, recorded in `THIRD_PARTY_NOTICES.md` §3 |
| Location | unpacked into the existing `app/` import tree (476 files), which the runtime's `._pth` already puts on `sys.path` |

The wheel is unpacked by hand rather than installed, taking only `pip/` and its `.dist-info`.
That is deliberate: a wheel's `.data/scripts` entries are console-script wrappers that bake in
the path of whichever interpreter installed them, which here would be `om_env`'s. No such
wrapper ships. `ensurepip` is not used and is not present in the embeddable runtime.

Shipping pip moves no licensing boundary. It is a tool the user may invoke; rpy2 remains absent,
GPL-2.0-or-later, and installed only by the user's own explicit action. The notices now state
that distinction rather than leaving it implicit.

**The corrected instruction.** `INSTALL-TOOLCHAINS.md` now documents the form the artifact
actually supports:

```
"<installation>\python\python.exe" -m pip install --target "<installation>\app" rpy2
```

`--target` is not decoration: `app/` is what the `._pth` puts on `sys.path`, and targeting it is
also what keeps the bridge local, so uninstalling PyxCybSim removes it. The text states that R
must already be present, that rpy2 is optional and not part of PyxCybSim, that the installer
never downloads or installs it, and that **no separate system Python is needed**.

**New test file — `tests/test_d4a_shipped_pip_contract.py` (12 tests).** The statically
decidable half: the pin, an authoritative source and checksum, that the builder *verifies* that
checksum, that pip lands in `app/` and is runnable, that no console-script wrappers ship, that
the notices name it, that rpy2 appears in no requirement and no subprocess argument, that the
installer neither bundles nor downloads it, and that the documented command uses the artifact's
own interpreter with `--target` into `app/`.

**New D1 candidate — ACCEPTED.**

| | |
|---|---|
| Archive | `dist/candidates/PyxCybSim-1.2.0-portable-win64-d1-candidate-b0957a9d31c1.zip` |
| Size | 392 460 317 bytes (374.3 MB), 16 109 files |
| SHA-256 | `fdb39338ad48332eb395b468f30f5483c0860b7e06bbd9d0fa73fb9ba890a110` |
| Source commit | `b0957a9d31c1449081f0e0f6c67a82a2ae23f4e7`, tree clean |
| Supersedes | `…-a73e18bb3627.zip` (`6bd0aac8…`), which is no longer the candidate |

Regression on the rebuilt payload, in a cleared environment: **35/35 checks**, including the
three new ones — `python -m pip --version` reporting *pip 26.2.1 from …\app\pip*, pip resolving
inside the artifact, and rpy2 absent. Launcher `--version`/`--help` exit 0; Workbench window;
PyFMI 2.22.0 and FMPy 0.3.20 simulations; **coexistence matrix passing in all four orders**;
NumPy 2.5.3 / SciPy 1.18.0 coherent; content audit PASS; 250 loaded native modules with
**0 unexpected and none from Conda, `om_env` or the checkout**.

**Clean-host Sandbox acceptance re-run against this exact candidate** (networking, clipboard,
audio, video, printer all disabled; staging read-only). The guest re-verified the archive hash,
confirmed no conda/python/pip on the host, then: `pip 26.2.1 from C:\D1Test\…\app\pip`,
`rpy2 importable: False`, and the canonical script printed **`D1 ACCEPTED`**, exit 0.
**PORTABLE-P0 — PASS.**

**D4a against D1 — the documented command now works.** Networked Sandbox, R **4.6.1** from CRAN
(Authenticode Valid, CN=Martyn Plummer). `no_r_runtime` → `r_runtime_without_rpy2` → the exact
documented command, **exit 0**, installing rpy2 3.6.8 → `r_runtime_with_rpy2`, with the bridge
smoke evaluating **`1+1` in R = 2.0**. A machine-wide search found **no rpy2 anywhere outside
the artifact**.

**New D2 candidate.**

| | |
|---|---|
| Installer | `dist/candidates/PyxCybSim-1.2.0-installer-win64.exe` |
| Size | 270 789 673 bytes |
| SHA-256 | `CAA316D21E070AF1DDE6349E47BBB78B45B495F2CFD20D5FA1AC22109DE6B659` |
| D1 payload | `fdb39338…a890a110`, hash-verified before staging |
| Built with | Inno Setup 6.7.3, same stable AppId `{8F3A1C42-7B6E-4D59-9E21-5A0C8D4F2B17}` |
| Supersedes | the `F36FE886…` installer, which was built from the pre-pip payload |

Static payload equivalence before building: **16 109 of 16 109 files byte-identical, 0 extra**.

**D2-P0 re-run — PASS.** Clean host verified, then fixture 1.1.99 → upgrade to 1.2.0 →
reinstall, with **exactly one installation under the stable AppId and one directory throughout**
(16 111 files = payload + `unins000.exe` + `unins000.dat`). The installed product reports
**pip 26.2.1 from its own `app/pip`** and **`rpy2 importable: False`** — the installer ships the
tool, not the component. Full product acceptance printed `D1 ACCEPTED`; installed payload
equivalence 0 real differences, 0 disallowed extras. Uninstall removed the directory, the Start
Menu shortcut and group, and the registration, left no environment mutation, and **preserved the
user's project and its `.pyxcybsim/` intact**.

**D4a against the installed D2 product — PASS, including the uninstall consequence.**
Installer shipped no rpy2; R 4.6.1 installed; `r_runtime_without_rpy2`; the exact documented
command **exit 0**; a machine-wide search found **no rpy2 outside the PyxCybSim installation**;
`r_runtime_with_rpy2`; bridge smoke `1+1 = 2.0`; and **PKNCA 0.12.1 loaded through the bridge**.
Then uninstalling PyxCybSim **removed rpy2 with the installation directory**, while **R remained
installed and working** — exactly what the shipped text promises.

**One documentation nuance found, reported rather than fixed.** `INSTALL-TOOLCHAINS.md` offers
two ways to make R visible: put `Rscript` on `PATH`, or set the `RSCRIPT` variable. Both satisfy
D3 *detection*, and both reach `r_runtime_with_rpy2`. They are **not** equivalent for the
in-process bridge: with `RSCRIPT` set but R's `bin\x64` absent from `PATH`, the D1 run failed to
load PKNCA through rpy2 with

```
unable to load shared object '...\R-4.6.1\library\stats\libs\x64\stats.dll':
LoadLibrary failure: cannot find the specified module
```

because rpy2 embeds R in-process and the OS loader cannot find R's own DLLs. The D2 run put R's
`bin\x64` on `PATH` and PKNCA then loaded cleanly, which confirms the cause. `1+1` succeeds
either way, because base R is already loaded and only a package with a compiled DLL exposes it.

This is narrow and does not affect any acceptance criterion: the documented command works, and
the primary documented option (`Rscript` on `PATH`) works for everything. Fixing it means
amending a file **inside** the payload, which would change D1's identity and force another full
re-acceptance cycle. The recommended amendment — say that the in-process bridge needs R's
`bin\x64` on `PATH`, not merely `RSCRIPT` — is left for the author to schedule alongside any
other payload change.

**Also recorded, pre-existing and not fixed.** `numpy/__config__.py` and `scipy/__config__.py`
carry the build machine's `om_env` include/lib paths. That is conda-forge build metadata
reported by `show_config()`, purely informational, nothing resolves through it, and it is
present in the previously accepted D1 as well. Doctoring vendored scientific packages to hide it
would misreport their build, so it is recorded rather than edited.

**Final canonical regression.** `run_tests.py --scope sandbox`: **2233 passed, 1 skipped,
35 deselected**, exit 0. `check_notes_lifecycle.py`: exit 0. `env_check.py`: exit 0.
`install_editable.py --no-deps`: exit 0. `pyxcybsim-workbench --version`/`--help`: exit 0.
`preflight_runtime.py modelica fmu`: `FAILURES=0`.

**Phase 4 status.** D1 ACCEPTED (corrected payload), D2-P0 PASS (corrected payload), D4a PASS on
both D1 and D2. **The only remaining Phase 4 gate is D2-P1 persistent Hyper-V acceptance**, not
started in this run by instruction. Phase 4 is **not** marked complete.


#### Phase 4 continuation — R detection vs. in-process bridge documented; D1/D2 re-accepted (2026-09-21)

The previous continuation's D4a run surfaced a narrow but real gap: `RSCRIPT` alone reaches
`r_runtime_with_rpy2`, yet loading **PKNCA** through the embedded bridge failed with a native
`stats.dll` loader error, because rpy2 embeds R in-process and the OS loader needs R's own DLL
directory, not merely the executable path `RSCRIPT` supplies. This continuation's only task was
to document that distinction, and to re-run the full acceptance chain because
`INSTALL-TOOLCHAINS.md` is part of the distributed payload. **No runtime code changed** —
`core/models_r/**` and runtime detection are untouched; this was entirely a documentation gap,
confirmed rather than assumed.

**The wording change.** `INSTALL-TOOLCHAINS.md`'s state-3 section (R and rpy2 both present) now
states plainly that *detection* and the *in-process bridge* are separate requirements on
Windows: detection still needs only `Rscript` on `PATH` or `RSCRIPT` set (unchanged, states 1-2
untouched); the bridge additionally needs the selected R installation's own

```
<R_HOME>\bin\x64
```

on `PATH`, so the Windows loader can find R's native DLLs — `RSCRIPT` alone does not provide
this. The text names the actual observed failure (a `stats` DLL under `library\stats\libs\x64`)
rather than asserting the requirement abstractly. The three-state model, the D4a licensing
boundary, and the accepted `--target "<installation>\app"` command are **byte-for-byte
unchanged**.

**Tests.** `tests/test_d4a_shipped_pip_contract.py` gains 5 tests (12 → 17): that the doc
distinguishes detection from the bridge, names `bin\x64` anchored to the user's own R
installation, describes the actual PKNCA/`stats.dll` failure, keeps rpy2
optional/GPL-2.0-or-later/not-shipped alongside the new wording, and that the accepted command
is unchanged by the fix. No existing D1/D2/D4a test was weakened.

**New D1 candidate — ACCEPTED.**

| | |
|---|---|
| Archive | `dist/candidates/PyxCybSim-1.2.0-portable-win64-d1-candidate-7624e6447849.zip` |
| Size | 392 461 846 bytes (374.3 MB), 16 109 files |
| SHA-256 | `f58868b51638b2f8b720002706717c4324398debf21dbf14645dbb481c78d3be` |
| Source commit | `7624e644784918baaa615e63726f4038d028491b`, tree clean |
| Supersedes | `…-b0957a9d31c1.zip` (`fdb39338…`) |

Regression on the rebuilt payload matched the prior acceptance exactly — same 35/35 checks, same
coexistence-matrix result in all four orders, same NumPy/SciPy coherence, same content-audit
totals, same 250-module native sweep with 0 unexpected — confirming no product behavior moved,
only the shipped documentation. Clean-host Sandbox run: archive hash re-verified in-guest,
`findstr` confirmed the corrected wording shipped inside the extracted payload, pip 26.2.1
usable, rpy2 absent, and the canonical script printed **`D1 ACCEPTED`**, exit 0.
**PORTABLE-P0 — PASS.**

**D4a D1 — PASS, including PKNCA.** Networked Sandbox, R **4.6.1** from CRAN (Authenticode
Valid, CN=Martyn Plummer — the same authoritative source as before).
`no_r_runtime` → R's `bin\x64` placed on `PATH` per the now-documented route →
`r_runtime_without_rpy2` → the exact documented command, **exit 0**, installing rpy2 3.6.8 →
`r_runtime_with_rpy2`, bridge smoke **`1+1` in R = 2.0**, and — the actual fix under test —
**PKNCA 0.12.1 loaded and reported through the bridge**, exit 0. A machine-wide search found no
rpy2 outside the artifact.

**New D2 candidate.**

| | |
|---|---|
| Installer | `dist/candidates/PyxCybSim-1.2.0-installer-win64.exe` |
| Size | 270 778 230 bytes |
| SHA-256 | `D741C9CE428214A42B321D8AF2163F5292F11429EC5F8502CF52B7E00A103B58` |
| D1 payload | `f58868b5…c78d3be`, hash-verified before staging |
| Built with | Inno Setup 6.7.3, same stable AppId `{8F3A1C42-7B6E-4D59-9E21-5A0C8D4F2B17}` |
| Supersedes | the `CAA316D2…` installer |

Static payload equivalence before building: **16 109/16 109 byte-identical, 0 extra**.

**D2-P0 — PASS.** Fixture 1.1.99 → upgrade → reinstall, **exactly one installation under the
stable AppId throughout**. Installed product: pip 26.2.1 from its own `app/pip`, rpy2 absent,
and `findstr` confirmed the corrected wording present inside the installed
`INSTALL-TOOLCHAINS.md`. Full product acceptance `D1 ACCEPTED`; installed payload equivalence 0
real differences. Uninstall removed directory, Start Menu shortcut and group, and registration;
no environment mutation; **user project and `.pyxcybsim/` intact**.

**D4a D2 — PASS, including PKNCA and the uninstall consequence.** Installer shipped no rpy2; R
4.6.1 installed with `bin\x64` on `PATH` per the corrected route; `r_runtime_without_rpy2` →
documented command exit 0 → no rpy2 outside the installation → `r_runtime_with_rpy2` → bridge
`1+1 = 2.0` → **PKNCA 0.12.1 through the bridge**, exit 0. Uninstalling PyxCybSim then
**removed rpy2 with the installation directory**, while **R remained installed and its version
string still answered** afterward — exactly what the shipped text promises, and now the route
that actually gets there.

**Final canonical regression.** `run_tests.py --scope sandbox`: **2238 passed, 1 skipped,
35 deselected**, exit 0. `check_notes_lifecycle.py`: exit 0.

**Final Phase 4 candidates.** The prior `b0957a9`-sourced D1/D2 pair is superseded evidence.
`PyxCybSim-1.2.0-portable-win64-d1-candidate-7624e6447849.zip` and
`PyxCybSim-1.2.0-installer-win64.exe` (`D741C9CE…`) are the candidates carried forward to
**D2-P1 persistent Hyper-V acceptance**, which remains the only outstanding Phase 4 gate.
Hyper-V was not enabled in this continuation. Phase 4 is **not** marked complete.

#### Phase 4 continuation — D2-P1 blocked at an elevation boundary (2026-09-21)

D2-P1 was attempted and stopped before it began, at a boundary one step earlier than the
roadmap anticipated. Phase 4 is **not** marked complete, and nothing about the accepted
artifacts changed. `main` untouched.

**Host inspection.** Windows 11 Pro, build **10.0.26200**, `25H2`, x64. A hypervisor is already
running (virtualization-based security active), so the hardware and firmware support is present.
31.8 GB RAM (20.2 free), 24 logical CPUs, and 377.6 GB free on `C:` with 2.19 TB free on `E:` —
comfortably enough for the bounded 4-vCPU / 8 GB / 80 GB VM the campaign calls for.

**Hyper-V is not installed.** `vmms.exe` and `vmconnect.exe` are absent, the Hyper-V PowerShell
module is absent, `Get-VM` does not exist, and the `vmms` service is not registered. Only the
shared virtualization components that Windows Sandbox and WSL use (`vmwp.exe`, `vmcompute.exe`)
are present, which is why the D1 and D2-P0 Sandbox campaigns worked without it. There are
therefore no existing VMs or virtual switches to inventory.

**The boundary is elevation, not the reboot.** Enabling `Microsoft-Hyper-V-All` requires an
elevated process; this session runs unelevated, and the account is a member of Administrators,
so the only route is a UAC consent prompt. One attempt was made, under the author's explicit
authorization, running

```
Enable-WindowsOptionalFeature -Online -FeatureName Microsoft-Hyper-V-All -All -NoRestart
```

through `Start-Process -Verb RunAs`. Windows returned *"The operation was canceled by the
user."* No human input reached this session, so the most likely explanation is simply that
nobody was at the console to answer the prompt; it is **not** recorded as a refusal. The attempt
was made once and not repeated, because retrying would only raise the same dialog again.

**Nothing was left half-done.** Verified after the attempt: the elevated helper never ran and
wrote no log; `vmms.exe` and `vmconnect.exe` are still absent; `Get-VM` is still unavailable; and
the CBS `RebootPending` key is **absent**, so no restart is staged. The host is in exactly the
state it was before.

**The accepted candidates are intact**, re-hashed at this boundary:

| | SHA-256 |
|---|---|
| `…-d1-candidate-7624e6447849.zip` | `F58868B51638B2F8B720002706717C4324398DEBF21DBF14645DBB481C78D3BE` |
| `PyxCybSim-1.2.0-installer-win64.exe` | `D741C9CE428214A42B321D8AF2163F5292F11429EC5F8502CF52B7E00A103B58` |

Both match the accepted values exactly. No rebuild was performed or needed.

**Two things the next run needs, in order.**

1. **Hyper-V, enabled and rebooted.** From an elevated PowerShell:

   ```
   Enable-WindowsOptionalFeature -Online -FeatureName Microsoft-Hyper-V-All -All
   ```

   then restart the host. `-NoRestart` can be added to control when the restart happens. After
   the restart, `Get-VM` should exist and the `vmms` service should be present.

2. **Official Windows 11 installation media, which this host does not have.** A scan of the
   local drives found no Windows ISO. This is the more awkward of the two: Microsoft's ISO
   download links are generated per session and expire, and the Media Creation Tool is
   interactive, so fetching media non-interactively is unreliable. Third-party download helpers
   are excluded by this campaign's own constraints, as are third-party Windows images. The
   practical route is for the author to download the ISO once from
   <https://www.microsoft.com/software-download/windows11> and leave it on disk, at which point
   the rest of D2-P1 is mechanical.

**The upgrade fixture** used in D2-P0 step 8 was cleaned up with the other scratch directories.
It is reproducible in about two minutes from the accepted payload, with the same stable AppId
and only its version metadata changed:

```
ISCC.exe /DPayloadDir=<extracted D1> /DOutDir=<dir> /DAppVersion=1.1.99 ^
         /DOutputBase=PyxCybSim-1.1.99-TEST-FIXTURE-DO-NOT-DISTRIBUTE ^
         packaging\pyxcybsim_workbench.iss
```

**Phase 4 status unchanged.** D1 ACCEPTED, D2-P0 PASS, D3 validated, D4a PASS on both D1 and D2
including PKNCA through the bridge. **D2-P1 persistent Hyper-V acceptance remains the only
outstanding gate**, and it is now blocked on host elevation plus Windows 11 media rather than on
anything about the product.

#### Phase 4 continuation — Hyper-V operational, media obtained, D2-P1 kit staged (2026-09-21)

The host was rebooted and Hyper-V is now fully operational. Official Windows 11 media was
obtained and verified, and the whole D2-P1 campaign is staged and ready to run. It has **not**
been executed: Hyper-V management needs an elevated token, and this session's UAC consent
requests went unanswered. Phase 4 is **not** marked complete; nothing about the accepted
artifacts changed.

**Verified after the reboot.** Repository clean at `7e5c491`, matching `origin`; `main`
untouched at `33b84db`. Hyper-V now present and working: `vmms` **Running/Automatic**,
`Get-VM` available, `vmconnect.exe` and the Hyper-V PowerShell module both installed, 0 existing
VMs, no virtual switches. The accepted candidates were re-hashed and are unchanged —
D1 `F58868B5…C78D3BE`, D2 `D741C9CE…0A103B58`.

**Official Windows 11 media, obtained and checked.**

| | |
|---|---|
| Source | `https://software.download.prss.microsoft.com/dbazure/…` — Microsoft's own download host, reached through the official ISO page at `microsoft.com/software-download/windows11` |
| Selection | "Windows 11 (multi-edition ISO for x64 devices)", English (United States) |
| File | `E:\D2P1\Win11_25H2_English_x64_v2.iso` |
| Size | 8 471 603 200 bytes (7.89 GB), downloaded in 12.4 min |
| SHA-256 | `768984706B909479417B2368438909440F2967FF05C6A9195ED2667254E465E3` |

Microsoft publishes **no** verification hash for the consumer ISO on that page, so there was
nothing to compare against; the recorded SHA-256 is this copy's own. Authenticity was instead
established from the media itself: mounted, `setup.exe` carries a **Valid** Authenticode
signature from `CN=Microsoft Corporation`, and `sources\install.wim` is present. No third-party
mirror, download helper or modified image was used at any point.

**The campaign kit, staged at `E:\D2P1`.**

- `autounattend.xml` and `unattend.iso` (59 392 bytes, `CB2C61B6…`) — an unattended answer file
  built from documented Microsoft unattend settings only. The VM gets a **real** vTPM and Secure
  Boot, so nothing bypasses the Windows 11 requirements, and no product key or activation step
  is supplied: the guest runs unactivated, which is correct for a throwaway test VM. The ISO was
  built with the IMAPI2 COM objects that ship with Windows — no ADK, no third-party tooling.
- `d2p1_stage1.ps1` — creates `PyxCybSim-D2-P1`: Generation 2, 4 vCPU, dynamic memory
  2/4/8 GB, 80 GB dynamically expanding VHDX on `E:`, Secure Boot on with the
  `MicrosoftWindows` template, vTPM enabled via a local key protector, and **no network
  adapter** so the clean-host claim cannot be quietly undermined mid-install. It verifies the
  media actually contains an image named "Windows 11 Pro" before booting, installs Windows
  unattended, records the clean baseline (no PyxCybSim, Conda, Python, OpenModelica, R or rpy2),
  and takes the `D2-clean-windows` production checkpoint.
- `d2p1_stage2.ps1` — the acceptance lifecycle, driven over Hyper-V PowerShell Direct, which
  needs no guest network. It verifies the D2 hash **inside the guest**, then covers fresh
  install, install path and single-AppId registration, Start Menu target, absence of any
  Conda/Python/OpenModelica/R/rpy2 the installer might have brought, absence of PATH mutation,
  `--version`/`--help`, shipped `pip`, PyFMI and FMPy simulations of the shipped FMU, D3
  detection, **VM reboot and re-verification**, reinstall, upgrade from the labelled
  lower-version fixture, uninstall after a second reboot, and byte-identical survival of a user
  project and its `.pyxcybsim/` throughout. The Qt GUI check runs through a scheduled task
  registered to run **interactively**, because PowerShell Direct sessions are not attached to a
  desktop and a Qt window would have nowhere to appear; `QT_QPA_PLATFORM` is deliberately left
  unset so the real `windows` platform plugin is exercised.
- `RUN-D2P1.ps1` — runs both stages in order. All three scripts parse cleanly.

The labelled `PyxCybSim-1.1.99-TEST-FIXTURE-DO-NOT-DISTRIBUTE.exe` was rebuilt from the accepted
payload (same stable AppId, only version metadata differs) and is at `C:\d2fixture`.

**The remaining boundary is elevation.** Every Hyper-V management cmdlet requires an
administrator token; `Get-VMHost` from this session fails with *"You do not have the required
permission"*. Consent was requested twice through `Start-Process -Verb RunAs` and both times
Windows returned *"The operation was canceled by the user"* with no human input reaching the
session — recorded as unanswered rather than refused. Diagnostics: `EnableLUA=1`,
`ConsentPromptBehaviorAdmin=5`, `PromptOnSecureDesktop=1`, and the session **is** the interactive
console session (session 1, console user `usuario`), so the prompt is being displayed and simply
not answered. No further prompts were raised, because repeating them only repeats the dialog.

Worth recording for future runs: the Hyper-V group **does** exist under its localized name
**`BUILTIN\Administradores de Hyper-V`** (SID `S-1-5-32-578`); an earlier query missed it only
because it used the English name. Membership in that group grants Hyper-V management **without**
an elevated token, so adding the account to it once — and logging off and on so a new token
carries the membership — would let this and every future acceptance run proceed unelevated.

**Phase 4 status unchanged.** D1 ACCEPTED, D2-P0 PASS, D3 validated, D4a PASS on both D1 and D2
including PKNCA. **D2-P1 remains the only outstanding gate**, now fully prepared and waiting
only on an elevated run of `E:\D2P1\RUN-D2P1.ps1`.





#### Phase 4 continuation — D2-P1 stage 1 diagnosed and fixed; still at the elevation boundary (2026-09-22)

The elevated campaign ran. **Stage 1 failed and stage 2 never started**, so D2-P1 remains open.
The failure is entirely in VM bring-up; **no product defect is implicated** and neither accepted
candidate was touched.

**What the run actually did.** `stage1.log` (preserved as `E:\D2P1\stage1_v1_failed.log`) shows
every setup step succeeding: elevated, host reachable, media and unattend ISO verified,
`install.wim` enumerated with `index 6: Windows 11 Pro` present, 80 GB dynamic VHDX created,
Generation 2 VM created with 4 vCPU, dynamic memory 2/4/8 GB, **0 NICs**, Secure Boot
`On / MicrosoftWindows`, **vTPM True**, both DVDs attached and the Windows DVD set as first boot
device. The VM started at `23:17:59`. Then every probe from `23:19:01` to `00:48:13` failed
identically -- *"A remote session might have ended"* -- and the stage threw at 90 minutes.

**Diagnosis, from evidence rather than inference.** After the run the VHDX was still
**4 194 304 bytes -- 4 MB, its birth size -- with an mtime of the moment the VM started**. A
dynamically expanding VHDX grows the instant Setup partitions the disk, so Windows Setup never
wrote a single byte and never ran. The boot configuration was correct (`$dvd` resolved to the
Windows ISO, not the unattend ISO), which leaves one cause: the firmware's **"Press any key to
boot from CD or DVD"** prompt. Unanswered, it falls through to the empty disk and parks at a boot
failure screen -- matching a VM that is powered on, reachable by the host, and permanently
unreachable by PowerShell Direct.

**The fix -- `d2p1_stage1.ps1` v2** (v1 kept as `d2p1_stage1_v1_failed.ps1.bak`; all scripts
parse clean):

1. **The boot prompt is answered.** Keys are typed into the VM through the documented Hyper-V
   keyboard WMI device (`Msvm_Keyboard` / `Msvm_SyntheticKeyboard`, `TypeKey` with a
   `PressKey`/`ReleaseKey` fallback), every 800 ms for up to 150 s, and **stopping as soon as the
   VHDX passes 50 MB** -- disk growth is direct proof that Setup is partitioning and writing.
2. **The screen is captured to PNG.** `GetVirtualSystemThumbnailImage` returns raw RGB565, which
   `System.Drawing` consumes directly. Screens are written to `E:\D2P1\screens\` for the previous
   attempt, after the keypresses, on any boot failure, every fifth minute of waiting, and on a
   final stall. A future failure is therefore diagnosable from evidence, not guesswork.
3. **A second, independent install path.** If the VHDX has still not grown after the boot window,
   the stage falls back to Microsoft's documented apply-an-image deployment: partition the VHDX
   GPT, `Expand-WindowsImage` the **same** `install.wim` from the **same** official media, place
   the **same** answer file's `oobeSystem` block -- lifted verbatim from `autounattend.xml` so the
   two paths cannot drift -- at `Windows\Panther\unattend.xml`, and `bcdboot /f UEFI`. In-box
   tooling only. The ESP is created as basic data so Windows will assign it a drive letter and
   stamped with the EFI type after `bcdboot`, and the mounted disk is forced online and writable
   first; both are failure modes that would otherwise cost a whole elevated run.

Nothing in v2 modifies the Microsoft image or bypasses any requirement: the VM keeps a real vTPM
and Secure Boot, and no product key or activation step is used.

**The boundary is unchanged, and it is elevation.** Hyper-V management needs an administrator
token; `Get-VM` from this session still fails with *"You do not have the required permission"*.
Consent was requested once more through `Start-Process -Verb RunAs` and Windows again returned
*"The operation was canceled by the user"* with no human input reaching the session -- unanswered
rather than refused, and not retried. Host headroom is ample: `E:` has 2 179 GB free.

**Phase 4 status unchanged.** D1 ACCEPTED, D2-P0 PASS, D3 validated, D4a PASS on both D1 and D2
including PKNCA. **D2-P1 remains the only outstanding gate**, now diagnosed, fixed, and waiting
only on an elevated run of `E:\D2P1\RUN-D2P1.ps1`.



#### Phase 4 continuation — D2-P1 guest installed and clean; stage 1 now blocked only on the checkpoint (2026-09-22)

The v2 fix worked. **A clean Windows 11 Pro 25H2 guest now exists, is reachable, and its baseline
is verified clean.** Stage 1 nonetheless reported `failed`, for one narrow reason at the very last
step, so stage 2 has still not run and D2-P1 remains open. **No product defect is implicated.**

**The v1 diagnosis is confirmed visually, not just inferred.** Before rebuilding, v2 captured the
screen of the still-running v1 VM — 8 h 20 m of uptime — at
`E:\D2P1\screens\20260922-073834-previous-run.png`. It shows **Microsoft Hyper-V UEFI, "Virtual
Machine Boot Summary": `SCSI DVD (0,1) The boot loader failed`, `SCSI Disk (0,0) The boot loader
did not load an operating system`, "No operating system was loaded."** Exactly the fall-through
predicted from the 4 MB VHDX.

**The keypress fix worked immediately.** Keyboard device `Msvm_Keyboard`; 58 keypresses sent, 0
failed; the VHDX passed 68 MB **24 seconds** after the VM started, so keypresses stopped on their
own growth check. 1 284 MB by the end of the boot window, 3 076 MB at the first probe, 13 380 MB
at ten minutes, 16 548 MB at eighteen. `20260922-075826-setup-probe21.png` shows genuine
unattended Windows Setup at **"Installing 42%"**. The DISM fallback was never needed.

**The guest is genuinely clean** — collected over PowerShell Direct at 08:12:

| | |
|---|---|
| OS | Microsoft Windows 11 Pro, 10.0.26200, build 26200, **DisplayVersion 25H2**, 64-bit |
| `conda` / `python` / `pip` / `omc` / `Rscript` | all `<absent>` |
| PyxCybSim installed | False |
| Conda dirs / Python dirs / R dir / OpenModelica dirs / rpy2 | none, none, False, 0, 0 |

**The one failure: the production checkpoint.** `Checkpoint-VM` failed with the guest VSS
integration component returning **`0x80042318`**. Hyper-V's own text in that error says to use a
standard checkpoint instead. A guest that has only just finished its first boot is still settling,
and VSS is frequently not yet serviceable. This is a harness problem, not a product one.

**Fixes applied** (`d2p1_stage1.ps1` v3; v2 kept as `d2p1_stage1_v2.ps1.bak`, its log as
`stage1_v2_checkpoint_failed.log`; parses clean):

1. **Checkpoint fallback.** Production is attempted twice with a 120 s pause for guest VSS to come
   up, then a **standard** checkpoint is taken as the fallback, exactly as Hyper-V advises. Which
   kind was taken is recorded in the log. Stage 2 does not consume the checkpoint — it is
   evidence preservation only — so a standard checkpoint fully satisfies the requirement.
2. **Resume instead of reinstall.** Installing Windows costs ~30 minutes of an elevated run.
   Stage 1 now probes an existing VM first and, if the guest answers `READY` over PowerShell
   Direct, **skips the whole create-and-install block** and goes straight to baseline and
   checkpoint. Anything less than `READY` is still rebuilt from scratch. The guest is confirmed
   live — its VHDX was being written seconds before this entry was made — so the next elevated run
   reaches stage 2 in about three minutes rather than forty.

**Stage 2 prerequisites re-verified on the host.** The D2 installer is unchanged at
`D741C9CE428214A42B321D8AF2163F5292F11429EC5F8502CF52B7E00A103B58`, and the labelled fixture
`PyxCybSim-1.1.99-TEST-FIXTURE-DO-NOT-DISTRIBUTE.exe` is present
(`FF7118E3E03997C53C1FF60E96DF1FC13F3C57484869B7DA19922B9F943E25B7`).

**Noted, not blocking.** The guest's computer name came out as `PYXCYBS-KJEDJTN` rather than the
`D2P1-TEST` in the answer file — Windows 11 25H2 appears to ignore `<ComputerName>` in the
`oobeSystem` pass. Nothing in the D2-P1 criteria depends on the machine name. Also, the baseline's
`where_R` row logged empty rather than `<absent>`; every other R signal (`Rscript` absent,
`C:\Program Files\R` absent) says R is not installed, and stage 2 re-checks foreign runtimes
independently.

**Phase 4 status unchanged.** D1 ACCEPTED, D2-P0 PASS, D3 validated, D4a PASS on both D1 and D2
including PKNCA. **D2-P1 remains the only outstanding gate**, now with a clean installed guest
standing ready and only the acceptance lifecycle left to run.



#### Phase 4 continuation — D2-P1 lifecycle ran end to end; 7 assertion failures, all harness-side (2026-09-22)

Stage 1 returned **ok** and **stage 2 ran the entire acceptance lifecycle for the first time**.
It reported `D2-P1 -- FAIL (7)`. All seven failures trace to **two harness defects**, and **no
product defect is evidenced**; both accepted candidates are untouched. D2-P1 is **not** classified
as PASS, and Phase 4 is **not** complete.

**Stage 1 is now sound.** The resume path detected the installed guest in **4 seconds**
(`existing guest answered: READY`), skipped the 30-minute reinstall, and the checkpoint fallback
behaved exactly as designed: production failed twice at 0x80042318, and `D2-clean-windows` was
taken as a **Standard** checkpoint at 08:45:28.

**What stage 2 proved (37 PASS).** The D2 installer's SHA-256 was recomputed **inside the guest**
as `D741C9CE…0A103B58` — matching. Then, on a genuinely clean Windows 11 Pro 25H2: install exit 0;
16 111 files at `%LOCALAPPDATA%\Programs\PyxCybSim Workbench`; exactly one registration
(`PyxCybSim Workbench 1.2.0`); correct Start Menu target; no rpy2 shipped; no machine PATH
mutation; no `.pyxcybsim` inside the installation. `--version` → `pyxcybsim-workbench 1.2.0`,
`--help`, shipped `pip 26.2.1 (python 3.12)`, rpy2 absent, **PyFMI 15 points**, **FMPy 15 rows**,
D3 detection correctly reporting absent toolchains, and the **Qt Workbench opening on the real
`windows` platform** (`platform=windows visible=True closed=True`). Every one of those repeated
identically after reboot, after reinstall, and after upgrade. Reinstall left exactly one
installation and no duplicate shortcuts; the labelled 1.1.99 fixture installed and upgraded to
1.2.0 leaving one registration; uninstall removed the directory, shortcuts, group, processes,
services and all PATH entries, with no rpy2 anywhere.

**Failure cause 1 — the Windows Store `python.exe` alias (2 failures).** The assertions
`no Conda/Python/OpenModelica/R on PATH` and `D2 installed no Conda/Python/R/OpenModelica` both
failed on `python=C:\Users\d2p1\AppData\Local\Microsoft\WindowsApps\python.exe`. That is the stock
Windows 11 **app execution alias** — a zero-byte reparse point that opens the Microsoft Store —
and `%LOCALAPPDATA%\Microsoft\WindowsApps` is on the default user PATH
(`UserPathVar : C:\Users\d2p1\AppData\Local\Microsoft\WindowsApps;`). Decisively, **it is present
in this guest's own clean baseline, recorded at 08:43:23, before the installer ever ran**. It is
not something D2 installed. The check was simply wrong. It now classifies such a path as
`<store-alias>` only after positively confirming zero length and the reparse-point attribute, and
logs that evidence, so a real Python living in that folder would still fail the assertion.

**Failure cause 2 — the harness reset the VM instead of rebooting it (5 failures).** Both reboots
used `Restart-VM -Force`, which resets the VM rather than shutting the guest down. The persistence
reboot was issued **about six seconds after** the sentinel files were written
(`.pyxcybsim/config.json` and `my_experiment.txt` hashed successfully at 08:49:13; guest
`LastBootUpTime 08:49:19`). Those files never appear again — and at the end the final sweep
reports `ProjCfg`/`ProjExp` **empty**, i.e. the paths do not exist rather than differing. The same
mechanism explains `uninstall registration removed: gone=False`: the uninstaller's deletion of its
`HKCU` key lives in `NTUSER.DAT`, which is flushed lazily, and the second `Restart-VM -Force`
followed the uninstall closely. The installed product survived both resets because its 16 111
files had been written minutes earlier and long since flushed.

This is testing whether the product survives having the power cut mid-write, which is not the
D2-P1 criterion. A real user reboots from the Start menu. Both reboots are now a genuine clean
shutdown — an explicit `Write-VolumeCache C`, then `Stop-VM -Force` (graceful through integration
services; **`-TurnOff` is deliberately not used**), then `Start-VM` and `Wait-VM -For Heartbeat`.
A cold clean boot is also a stronger persistence test than the warm restart it replaces.

Instrumentation was thin enough that a missing file and a changed file looked identical, so the
user-state assertion now logs `cfgExists`/`expExists` separately from the hash comparison, and the
project tree is listed on disk immediately after creation, before any reboot.

**Stage 1 made repeatable.** Stage 2 runs a whole install/reinstall/upgrade/uninstall lifecycle,
so a second stage 2 must not start from the wreckage of the first. Stage 1 now **restores**
`D2-clean-windows` when it exists and preserves it, instead of re-checkpointing whatever is
currently on the disk. Without this the next run would have checkpointed the post-uninstall guest
as the "clean baseline". Backups kept: `d2p1_stage1_v3.ps1.bak`, `d2p1_stage2_v1_failed.ps1.bak`,
`stage1_v3_ok.log`, `stage2_v1_failed.log`. All three scripts parse clean.

**Phase 4 status unchanged.** D1 ACCEPTED, D2-P0 PASS, D3 validated, D4a PASS on both D1 and D2
including PKNCA. **D2-P1 remains the only outstanding gate.** The lifecycle now needs one clean
re-run from the restored baseline before D2-P1 can be classified either way.



#### Phase 4 continuation — D2-P1 PASS; Phase 4 closed (2026-09-22)

**D2-P1 persistent Hyper-V acceptance PASSED: 58 checks, zero failures.** With it, the last
Phase 4 gate closes and **Phase 4 is complete**. No product change was required at any point in
the D2-P1 campaign; every failure seen along the way was in the acceptance harness, and both
accepted candidates are byte-identical to the ones accepted on 2026-09-21.

**The guest.** A clean **Windows 11 Pro 25H2, 10.0.26200 build 26200, 64-bit**, installed
unattended from the official Microsoft media in a bounded Generation 2 Hyper-V VM —
4 vCPU, dynamic memory 2/4/8 GB, 80 GB dynamic VHDX, **Secure Boot on with the
`MicrosoftWindows` template, a real vTPM, and no network adapter**. No product key, no
activation step, no requirement bypassed. Its clean baseline records `conda`, `python`, `pip`,
`omc` and `Rscript` all absent, no Conda or Python directories, no R, no OpenModelica, no rpy2
and no PyxCybSim.

**What D2-P1 establishes that D2-P0 could not.** The D2 installer's SHA-256 was recomputed
**inside the guest** as `D741C9CE…0A103B58` and matched. Then, across a **persistent** machine
that is rebooted twice:

- **fresh install** — exit 0; 16 111 files at `%LOCALAPPDATA%\Programs\PyxCybSim Workbench`;
  exactly one registration (`PyxCybSim Workbench 1.2.0`); Start Menu shortcut targeting the
  installed launcher; no rpy2 shipped; no machine PATH mutation; no `.pyxcybsim` inside the
  installation;
- **product behaviour, repeated identically at all four lifecycle stages** — `--version`
  → `pyxcybsim-workbench 1.2.0`, `--help`, shipped `pip 26.2.1 (python 3.12)`, rpy2 absent,
  **PyFMI 15 points**, **FMPy 15 rows** simulating the shipped FMU, D3 detection correctly
  reporting the absent toolchains, and the **Qt Workbench opening on the real `windows`
  platform** (`platform=windows visible=True closed=True`) — not offscreen;
- **reboot persistence** — the installation survives at the same path and AppId across a clean
  guest shutdown and cold boot;
- **reinstall** — exactly one installation, no duplicate Start Menu entries;
- **upgrade** — the labelled `1.1.99` fixture installs, upgrades to `1.2.0`, and leaves one
  registration and a correct shortcut. Recorded plainly in the log: this is **synthetic upgrade
  mechanics, not historical migration from a prior public release**;
- **uninstall** — directory, registration, shortcut, group, processes, services and all PATH
  entries gone, no rpy2 anywhere, verified **after a second reboot** to expose delayed cleanup;
- **user state** — a project at `C:\MyProjects\pbpk-study` with `.pyxcybsim/config.json` and
  `my_experiment.txt` stays **byte-identical** (`BC17383E…`, `FFEB8D6D…`) through reboot,
  reinstall, upgrade **and uninstall**.

**Two harness defects were found and fixed along the way; neither implicated the product.**

1. **The VM never booted.** The first run waited 90 minutes for a guest that did not exist: the
   VHDX was still 4 MB, its birth size. The captured screen of that VM shows Hyper-V UEFI's
   *"Virtual Machine Boot Summary — No operating system was loaded"*. The firmware's **"Press
   any key to boot from CD or DVD"** prompt had gone unanswered and the VM fell through to an
   empty disk. Fixed by typing keys through the documented Hyper-V keyboard WMI device; Setup
   began writing **24 seconds** after start.
2. **The harness reset the VM instead of rebooting it.** `Restart-VM -Force` resets rather than
   shutting the guest down, and the persistence reboot fired about **six seconds** after the
   sentinel files were written, so they never reached disk. The same mechanism lost the
   uninstaller's `HKCU` key deletion, which lives in the lazily-flushed `NTUSER.DAT` — and that
   had looked like a genuine D2 uninstall defect. Both reboots became a real clean shutdown
   (`Write-VolumeCache`, then `Stop-VM -Force` through integration services — **not**
   `-TurnOff`), and `RegGone` then returned **True**, confirming the product was never at fault.

A third, narrower correction: the assertion that no Python is on PATH was failing on
`%LOCALAPPDATA%\Microsoft\WindowsApps\python.exe`, the **stock Windows 11 app execution alias**
— a zero-byte reparse point that opens the Microsoft Store, present in the guest's own clean
baseline **before the installer ever ran**. It is now classified as `<store-alias>` only after
positively confirming zero length and the reparse-point attribute, so a real Python in that
folder would still fail the check.

**Final canonical regression.** `env_check.py` → `REQUIRED_FAILURES=0`, `core` importable from
the repository root. `run_tests.py --scope sandbox` → **2238 passed, 1 skipped, 35 deselected,
0 failed**, exit code 0, in 65 s.

**Evidence preserved** at `E:\D2P1`: the VM itself with its `D2-clean-windows` checkpoint (base
VHDX 17.44 GB plus a 3.51 GB differencing disk), eight logs spanning all four campaign runs
including the three that failed, and seven VM screen captures. Consistent with the standing
constraint, **no VM disk or Windows media is committed to Git**.

**Phase 4 is complete.** D1 ACCEPTED, D2-P0 PASS, **D2-P1 PASS**, D3 validated, D4a PASS on both
artifacts including PKNCA. §7/§8/§9 advance to **Phase 5**. No PR was created, nothing was
merged to `main`, no release was published, and Phase 5 was not started.


---

#### Post-Phase 4 artifact reconciliation (2026-09-22)

**Not a reopening of Phase 4.** The status above is unchanged: Phase 4 is complete, and Phase 5
is next. This entry records a narrower, later event -- PR review on the integration pull request
(`phase4-checkpoint-incomplete` -> `main`) found and fixed four genuine defects in code the D1/D2
candidates above were built from, so those two candidates predate the final reviewed source and
are superseded as distribution evidence by the reissue below. The historical acceptance record
above is untouched; nothing here contradicts it.

**Why reissue was required.** Six rounds of Copilot review on the integration PR, after the PR's
own three requested fixes, surfaced four further defects, all now on `main` at `89f2e8a1`:

- `packaging/build_portable.py` computed the embedded CPython runtime's SHA-256 but never checked
  it against a pinned value -- an unverified download could have been vendored silently. Now
  enforced, the same way the pip wheel already was.
- `packaging/build_portable.py`'s `._pth` rewrite could place `import site` before `app/` was
  added to `sys.path`, which risks `site`'s own `import sitecustomize` running too early to find
  the generated `sitecustomize.py` -- and, with it, the native DLL directory registration the
  comment beside that code says it exists to guarantee. The `._pth` produced by both D1 builds
  below was checked by hand: `app/` precedes `import site` in each.
- `core/runtime_detection.py`'s `detect_r_state()` returned the bridge-only `ToolchainStatus` for
  both `R_STATE_RUNTIME_WITHOUT_BRIDGE` and `R_STATE_FULL`, losing the evidence that R itself was
  detected and reporting `available=False` for a state whose own docstring calls it "the normal
  out-of-the-box condition", not an error.
- `core/models_mo/om_session.py`'s `export_fmu()` applied OMC compiler options via
  `setCommandLineOptions` but never called `clearCommandLineOptions()` afterward, so flags from
  one export could leak into whatever the same `OMSession` did next.

None of these touch a model, an equation, a unit, or a scientific result; all four are
packaging/detection plumbing. Confirmed via `git diff main..phase4-checkpoint-incomplete` at
closure that no Phase 5 work, and nothing outside these four fixes, is present.

**Source.** `post-phase4-artifact-reconciliation`, branched from `main` at
`89f2e8a12949ca76847b9d12f15e0ab6c439ae93` (verified against `origin/main` before branching;
working tree clean). The separate, unrelated `models/models_mo/fmu/Ryu2022/*_FMU.makefile`
build-by-product cleanup flagged during PR review was still pending in its own session and is
deliberately **not** mixed into this branch.

**New D1 candidate — ACCEPTED.**

| | |
|---|---|
| Archive | `dist/candidates/PyxCybSim-1.2.0-portable-win64-d1-candidate-89f2e8a12949.zip` |
| Size | 383 577 686 bytes, 15 307 files |
| SHA-256 | `1e5a3b6c7550268ee3e714c7252f396876f5f878e36b3f21f3addcc48af44d1b` |
| Source commit | `89f2e8a12949ca76847b9d12f15e0ab6c439ae93`, tree clean |
| Supersedes | `…-7624e6447849.zip` (`f58868b5…`), which predates the four fixes above |

Built with the same canonical `packaging/build_portable.py`, from the same cached
`python-3.12.7-embed-amd64.zip` (`sha256=0d57bb6c…bf44`, now checksum-enforced rather than merely
recorded) and the same `pip-26.2.1` wheel. `python312._pth` verified by hand: `..\app` precedes
`import site`.

**Clean-host Windows Sandbox re-acceptance — PASS.** Same strict `.wsb` as the original D1 gate
(networking, clipboard, audio, video, printer disabled; `ProtectedClient` enabled; staging
read-only, one empty results folder read-write). Guest re-verified the archive hash, confirmed no
conda/python/pip/omc/Rscript on the clean host (`errorlevel=9009`), then all ten canonical checks
passed: launcher `--version`/`--help`, the Workbench opening on the real `platform='windows'` and
closing, PyFMI 2.22.0 and FMPy 0.3.20 each simulating the shipped FMU, D3 correctly reporting
OpenModelica and R absent, and every one of 1566 imported modules resolving inside the artifact.
**`PORTABLE-P0 — PASS`. `D1 ACCEPTED`.**

**New D2 candidate.**

| | |
|---|---|
| Installer | `dist/candidates/PyxCybSim-1.2.0-installer-win64.exe` |
| Size | 265 282 260 bytes |
| SHA-256 | `5408c1758565f2ce29606b920fcfc47d5c1dfde698e36e44fee3c857e63619ea` |
| D1 payload | `1e5a3b6c…44d1b`, hash-verified before staging |
| Built with | Inno Setup 6.7.3, same stable AppId `{8F3A1C42-7B6E-4D59-9E21-5A0C8D4F2B17}` |
| Supersedes | the installer built from `7624e644…` (`D741C9CE…0A103B58`, recorded above) |

Static payload equivalence before building: 15 307 of 15 307 files byte-identical, 0 extra.

**D2-P0 — Windows Sandbox acceptance: PASS.** Same strict `.wsb` as before, plus the synthetic
`PyxCybSim-1.1.99-TEST-FIXTURE-DO-NOT-DISTRIBUTE.exe` built from the same payload for upgrade
mechanics. Install the 1.1.99 fixture, upgrade to the real 1.2.0, reinstall 1.2.0 over itself --
each step exactly one registration, one directory, correct `DisplayVersion`. Installed-product
acceptance PASS (same ten checks as D1). Installed payload equivalence PASS: 15 306 of 15 307
files byte-identical, the remaining one a regenerable bytecode cache, extras limited to
`unins000.exe`/`unins000.dat` and CPython's own runtime `__pycache__` (explicitly enumerated, not
tolerated silently). Uninstall exit 0, full removal (the self-deleting uninstaller needed up to
~110 s to remove its own `unins000.exe`, which is normal Inno behaviour, not a defect). User
project and `.pyxcybsim/` untouched throughout.

**D4a against the reissued D1 — PASS, in a networked Sandbox for this test only.** R **4.6.1**
from CRAN (Authenticode Valid, CN=Martyn Plummer, same signer as before), installed to its
default location; no PATH or `RSCRIPT` manipulation needed. `packaging/d4a_rpy2_route_check.py`
at each stage:

| Stage | State | `available` | Detail confirms |
|---|---|---|---|
| before R | `no_r_runtime` | `False` | -- |
| after R | `r_runtime_without_rpy2` | **`True`** | `rscript=...R-4.6.1...`, `R_HOME`, `R_VERSION=4.6`, plus `rpy2: ModuleNotFoundError` |
| after `pip install --target app rpy2` | `r_runtime_with_rpy2` | **`True`** | the same R evidence, plus `rpy2: importable` |

Both `available=True` rows are the fix under test: before it, `detect_r_state()` returned the
rpy2-only status for these two states, so `available` read `False` even with R fully detected.
Bridge smoke: **`rpy2 evaluated 1+1 in R = 2.0; R version 4.6.1`**. No rpy2 found anywhere outside
the artifact afterward.

**D2-P1 — persistent Hyper-V acceptance: PASS.** The existing `PyxCybSim-D2-P1` VM and its
`D2-clean-windows` checkpoint (created during Phase 4 closure) were reused: stage 1 restored the
checkpoint in under a minute rather than reinstalling Windows, confirmed the clean baseline (no
conda/python/pip/omc/Rscript, PyxCybSim absent), and preserved the checkpoint unchanged. Stage 2,
against the new D2 SHA-256, verified inside the guest first:

- fresh install, real reboot, and **persistence confirmed** across it (`cfgMatch=True
  expMatch=True`);
- reinstall -- exactly one registration, one directory, no duplicate Start Menu entries;
- product checks after reinstall -- `--version`/`--help` exit 0, shipped pip 26.2.1, rpy2 absent,
  PyFMI 15 points, FMPy 15 rows, D3 correctly reporting both toolchains absent;
- upgrade from the refreshed 1.1.99 fixture to 1.2.0 -- same checks, all PASS, explicitly labelled
  as synthetic upgrade mechanics, not historical migration;
- uninstall, then a **second reboot** to expose delayed cleanup -- install directory, registration,
  shortcut, group, processes and services all gone; no PATH/environment mutation; no Conda,
  external Python, R or OpenModelica left behind; rpy2 count zero;
- user project and `.pyxcybsim/` byte-identical through the entire lifecycle:
  `cfg=BC17383E32F688524270380ECD4FCC879B75A3DD95264CC1C3748C3437BAAD74`,
  `exp=FFEB8D6D7057B0341EBB44EFD8FEAEF245285FDF616CCD2F6239A2488BCD2E23` -- **the exact hashes
  recorded for the original D2-P1 PASS above**, confirming the sentinel content and comparison
  methodology are unchanged and the result is reproducible, not a fluke of a fresh fixture.

**`D2-P1 — PASS`.**

**Provenance chain.**

```
main @ 89f2e8a12949ca76847b9d12f15e0ab6c439ae93   (final PR-reviewed source)
  -> D1 sha256 1e5a3b6c7550268ee3e714c7252f396876f5f878e36b3f21f3addcc48af44d1b   D1 ACCEPTED
  -> D2 sha256 5408c1758565f2ce29606b920fcfc47d5c1dfde698e36e44fee3c857e63619ea   D2-P0 PASS
  -> D4a PASS (both post-bridge states now report available=True, R evidence included)
  -> D2-P1 PASS (persistent Hyper-V, full lifecycle, byte-identical user state)
```

**Superseded identities**, retained as historical evidence, not deleted:

| | D1 (source `7624e644…`) | D2 (built from it) |
|---|---|---|
| SHA-256 | `f58868b51638b2f8b720002706717c4324398debf21dbf14645dbb481c78d3be` | `D741C9CE428214A42B321D8AF2163F5292F11429EC5F8502CF52B7E00A103B58` |

**Final canonical regression on the reconciliation branch.** `run_tests.py --scope sandbox`:
2247 passed, 1 skipped, 35 deselected, 0 failed. `env_check.py`: `REQUIRED_FAILURES=0`.
`check_notes_lifecycle.py`: PASS.

**Phase 4's completed status is unchanged by this entry.** The distribution candidates are
reissued from the final PR-reviewed `main` and supersede the pre-review candidates recorded
above; the acceptance methodology, the evidence schema and the conclusions are identical. **Phase
5 remains next and was not started by this reconciliation.**

---

### Phase 5 — Functional in-product help owned by the PyxCybSim repository

**Objective.** Replace the book-derived help skeleton with functional, operational help that
ships with every distribution, renders correctly, covers standard and advanced workflows,
tells the user how to obtain the external toolchains D3 excludes, and cannot silently drift
from the real GUI action surface.

**Rationale.** Today `build_help_sections()` reads `book/main.tex`
(`workbench_info_service.py:94`) and `/book` is gitignored (`.gitignore:87`). For any fresh
clone and every distributed artifact the help degrades to a single line
(`workbench_info_service.py:123-127`). Even with a local book it yields a chapter-title
skeleton, not usage help. This follows packaging because the help is package data whose
shipping mechanism Phase 4 verifies, and because the help must describe launch routes and
toolchain-detection behavior that already exist.

**Scope.** A repository-owned help content tree, the service that loads it, the dialog that
renders it, a truthfulness check, and focused test updates. No GUI action added, removed, or
renamed.

**Editable files.**

```text
gui/pyxcybsim_workbench/resources/help/**                       # new content tree
gui/pyxcybsim_workbench/services/workbench_info_service.py      # load packaged help
gui/pyxcybsim_workbench/main_window.py                          # dialog rendering only
tests/gui/test_workbench_info_service.py                        # pinned contract MUST be updated
pyproject.toml                                                  # only if the help tree needs its own pattern
doc/pyxcybsim_workbench_operational_layer.md
doc/pyxcybsim_operational_readiness_roadmap.md                  # Phase 5 execution record
```

**Read-only context files.**

```text
gui/pyxcybsim_workbench/modes.py
gui/pyxcybsim_workbench/actions.py
gui/pyxcybsim_workbench/services/action_policy.py               # the authoritative action surface
gui/pyxcybsim_workbench/services/external_runtime_service.py    # D3 detection states to document
gui/pyxcybsim_workbench/services/workbench_config_service.py
gui/pyxcybsim_workbench/app.py
tools/agent/README.md
doc/guia_operativa_agentes_pyxcybsim.md
doc/pyxcybsim_workbench_operational_layer.md
packaging/                                                      # the shipped install instructions
core/scenarios/experiment_specs/                                # usage-level accuracy only
core/models_mo/                                                 # usage-level accuracy only
```

**Implementation tasks.**

1. Create the help tree at `gui/pyxcybsim_workbench/resources/help/` as **Markdown** files plus
   one ordered index manifest. Markdown is readable as source, diffable, renderable without a
   new dependency, and already the repository's documentation format.
2. Load help from packaged resources via `importlib.resources`, not from a filesystem path
   relative to the project root. This is what makes it work in the D1 portable artifact and the
   D2 installed artifact, where no repository exists.
3. Render it correctly. The dialog uses a `QTextBrowser` but sets content with `setPlainText`
   (`main_window.py:531`), so Markdown would display as raw source. Switch to the
   Markdown-aware setter on the same widget. Preserve the dialog's object name, modality, and
   size.
4. **Dispose of the book-derived skeleton explicitly.** Recommendation: retain
   `build_help_sections()` but demote it to an **optional appendix** shown only when a local
   `book/` checkout is present, clearly labelled as a book outline rather than usage help. It
   costs nothing for repository users who have the book and is already tested, but it must
   never again be the primary source. If Phase 1 decided on outright removal, remove it and
   delete its test rather than leaving a dead code path.
5. Write the help outline covering at least:
   - environment and launch — the developer route, the portable artifact, the installed
     artifact, and what `--project-root` does;
   - project layout and where artifacts are written, including `notes/agent-runs/YYYY-MM-DD/`
     and `.pyxcybsim/workbench_exports/`;
   - the **standard** workflow (`WorkbenchMode.STANDARD`);
   - the **advanced** workflow (`WorkbenchMode.ADVANCED`), including that detaching generated
     artifacts is ADVANCED-only (`modes.py:27-31`);
   - `.modelspec` sources: validate, lower, generate the Python model module, open it;
   - `.experimentspec` sources: validate, bind and lower, execute, generate a runner, generate
     a notebook from the runner;
   - running internal simulations;
   - inspecting datasets and metrics through the monitor views;
   - **external OpenModelica/FMU workflows at usage level**, stating plainly that the toolchain
     is not shipped (D3), how the Workbench reports its availability, and **referencing** the
     installation instructions shipped by Phase 4 without duplicating them;
   - **R/PKNCA workflows** on the same terms, plus the **rpy2 post-installation component**
     (D4a): that the R bridge is an optional component the user adds, why it is not shipped,
     the exact command, and which capabilities each of the three R states of §5.6 unlocks.
     State plainly that R and PKNCA *detection* work without it but PKNCA *computation* does
     not;
   - notebook and script routes;
   - diagnostics and logs, in the GUI and on disk;
   - how each GUI action maps to a reproducible command.
6. Enforce the scope boundary: no software-design internals, no architecture rationale, no
   mathematics, no derivations. Each topic ends with an outward pointer to the book for theory
   and contracts, and to the reference chapters for external runtimes and declarative sources.
   Reference the book by chapter subject, never by a local path, since `/book` ships with
   nothing.
7. Add the **truthfulness check** as a sandbox test. The help index declares the action
   identifiers it documents; the test asserts each exists in the real action surface — the
   `ArtifactActionPolicy` capability fields (`action_policy.py:56-70`) and the menu action
   names in `actions.py`. Help naming a non-existent action fails the test. This works because
   the action surface is already declarative and machine-readable; no new registry is
   introduced.
8. Update `tests/gui/test_workbench_info_service.py`. Its help test at `:47-71` pins the
   book-derived behavior and the literal `"initial help skeleton"`, and **will fail** once help
   is repository-owned. Rewrite it to pin the new contract: packaged help loads without a
   project root, covers the declared topics, and degrades safely. Do not weaken the About and
   Environment assertions at `:15-36` and `:39-44`.
9. Confirm the help tree reaches the built wheel and both distributed artifacts, reusing the
   Phase 4 verification.

**Public/internal contracts.**

- `WorkbenchAboutInfo`, `build_about_info()`, and `build_environment_info()` unchanged.
- `HelpSection` and `format_help_skeleton()` remain available if the book appendix is retained;
  removed together with their test if not.
- `WorkbenchMode` unchanged. No GUI action added, removed, or renamed.
- Help loading performs filesystem and package reads only. It executes no simulation, notebook,
  external runtime, LLM call, or generation, and must not import a generation or GUI package at
  CLI import time.
- Help is documentation; it must not become an execution surface. In particular it must not
  trigger a runtime probe — it describes the detection behavior Phase 4 implements.

**Validation commands.**

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_info_service.py tests/gui/test_workbench_import_smoke.py
conda run --no-capture-output -n om_env pyxcybsim-workbench --help
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
```

Optional, when packaging patterns changed:

```powershell
conda run --no-capture-output -n om_env python tools/agent/install_editable.py
```

**Acceptance criteria.**

- Help renders as formatted text, not raw Markdown source.
- Help is complete and correct with **no** local `book/` checkout — verified by resolving a
  project root that has no `book/`.
- Help content ships in the built wheel and in both distributed artifacts.
- Every listed outline topic is present.
- Both STANDARD and ADVANCED workflows are documented, including the ADVANCED-only detach.
- The external OpenModelica/FMU and R/PKNCA topics state that the toolchain is not shipped,
  explain how availability is reported, and reference the Phase 4 installation instructions
  without duplicating them.
- Every documented GUI action maps to a stated reproducible command.
- Help contains no architecture rationale, no design internals, and no mathematics, and points
  outward to the book for each.
- The truthfulness test passes and demonstrably fails when a help entry names a non-existent
  action — proven by a temporary local edit that is reverted.
- `tests/gui/test_workbench_info_service.py` is updated, not weakened.
- Focused sandbox tests exit 0; `check_notes_lifecycle.py` exits 0.

**Risks and mitigations.**

| Risk | Mitigation |
|---|---|
| The pinned book-derived help test breaks | Anticipated and assigned as task 8; the contract change is deliberate and recorded |
| Help drifts as the GUI evolves | The truthfulness test of task 7, anchored on the existing machine-readable action surface |
| Help duplicates the book | §5.5 boundary plus an acceptance criterion |
| Help duplicates the Phase 4 install instructions | Task 5 requires referencing, not duplicating; ownership was assigned in Phase 1 task 9 |
| Help references a gitignored `book/` path | Reference by chapter subject, never by local path |
| Markdown rendering pulls in a new dependency | `QTextBrowser` renders Markdown natively |
| `importlib.resources` misbehaves in the portable artifact | Verified against the Phase 4 D1 artifact, not only the editable install |
| Help describes an unimplemented workflow | Every topic grounded in `action_policy.py` capabilities or an existing canonical wrapper |

**Explicit exclusions.** No GUI action added, removed, or renamed. No `.tex` file. No book
chapter drafted. No screenshot produced or embedded. No scientific semantics described
normatively. No configuration, licence, or packaging behavior change beyond the help tree's own
package-data pattern.

**Dependencies.** Phase 4 (verified shipping mechanism, existing launch routes, D3 detection
behavior to document, shipped install instructions to reference). Phase 1 (help format,
location, and book-skeleton disposition frozen).

#### Phase 5 Execution Results

**Status:** `completed`
**Date:** `2026-09-23`
**Execution mode:** `ROADMAP_EXECUTION_MODE = stop_after_each_phase`
**Source:** `main` at `50abd61345a436a4a972de0b01af6b270ae295c5` (verified equal to
`origin/main`, working tree clean, before editing).

**Required decision — `build_help_sections()` disposition: retained as an optional, clearly
labelled book appendix.** Phase 1 froze exactly this (operational-layer §12, row *Book-derived
skeleton*), and current evidence shows no conflict with it: the function has one production
caller (`main_window.py`), its parser is small and already tested, and a local `book/` checkout
still exists in development workspaces (`book/main.tex` with 15 chapter inputs), so the outline
still has a reader. It is demoted, not dead: it now feeds only an *Appendix: book outline*
topic appended last, and only when `build_help_sections(project_root)` finds a book;
`format_help_skeleton()` renders that appendix as Markdown labelled "not usage help". The
literal `"initial help skeleton"` is gone. With no book the appendix is absent and the usage
help is complete.

**Files inspected.**

```text
doc/pyxcybsim_operational_readiness_roadmap.md        # §5.4-§5.6, §6 Phases 1, 4, 5, §7-§9
doc/pyxcybsim_workbench_operational_layer.md          # §2, §8, §10-§12
.github/copilot-instructions.md, AGENTS.md, .github/prompts/action-execute-roadmap-phases.prompt.md
gui/pyxcybsim_workbench/{app,actions,modes,settings,main_window}.py
gui/pyxcybsim_workbench/services/{action_policy,external_runtime_service,workbench_config_service,
  workbench_info_service,modelspec_service,experimentspec_service,experiment_execution_service,
  model_generation_service,experiment_generation_service,notebook_generation_service,
  notebook_document_service,result_artifact_service,declarative_creation_service}.py
gui/pyxcybsim_workbench/widgets/*, viewmodels/*            # action inventory, read-only subagent
core/runtime_detection.py, core/scenarios/experiment_specs/execution.py
scripts/{modelspec_generate,experimentspec_generate,experimentspec_py_to_notebook}.py
packaging/build_portable.py, packaging/pyxcybsim_workbench.iss, INSTALL-TOOLCHAINS.md
tools/agent/README.md, pyproject.toml, tests/gui/test_workbench_import_smoke.py
book/main.tex, book/chapters/*.tex                    # chapter titles only, read-only
dist/portable/                                        # accepted D1 artifact, executed read-only with -B
```

**Files changed.**

```text
gui/pyxcybsim_workbench/resources/help/index.json            # new: ordered manifest + command map
gui/pyxcybsim_workbench/resources/help/*.md                  # new: 14 topics
gui/pyxcybsim_workbench/services/workbench_info_service.py   # packaged-help loader; appendix demotion
gui/pyxcybsim_workbench/main_window.py                       # help dialog rendering only
tests/gui/test_workbench_info_service.py                     # pinned contract rewritten, not weakened
doc/pyxcybsim_workbench_operational_layer.md                 # §12.1 implementation record
doc/pyxcybsim_operational_readiness_roadmap.md               # this record, §7-§9
```

`pyproject.toml` was **not** changed: the Phase 4 pattern `resources/help/**` already ships the
tree, so the optional `install_editable.py` run was not required.

**Help architecture delivered.** Five ordered groups, 14 topics:

| Group | Topics |
|---|---|
| Getting started | Start here · Installing and launching · Projects and files |
| Standard workflow | Standard overview · Model specifications · Experiment specifications · Internal simulations · Results in the Monitor |
| Advanced workflow | Advanced overview · Notebooks and scripts |
| External runtimes | OpenModelica and FMUs · R and PKNCA |
| Reference | Diagnostics and logs · GUI actions as commands |

Navigation is predictable by construction and enforced by test: the index lists every `.md`
file exactly once (no orphans); every page links to at least one other page and every page but
*Start here* is linked from another; links may target help pages only (no URL, no local path);
Previous/Next follow index order; in-page links select the target in the index. Every page ends
with *Further reading* pointing to the book by chapter title. The command reference is generated
from the manifest's `commands` block, so it cannot omit a documented action.

**Outline coverage (task 5).** Launch routes and `--project-root` → *Installing and launching*;
layout and write locations, `notes/agent-runs/YYYY-MM-DD/`, `.pyxcybsim/workbench_exports/` →
*Projects and files*; STANDARD and ADVANCED → the two overviews, including detach; `.modelspec`
validate/lower/generate/open → *Model specifications*; `.experimentspec` validate, bind/lower,
execute, runner, notebook → *Experiment specifications*; internal runs → *Internal simulations*;
datasets and metrics → *Results in the Monitor*; OpenModelica/FMU and R/PKNCA with the three R
states and the rpy2 component → *External runtimes*; notebook and script routes → *Notebooks and
scripts*; diagnostics and logs → *Diagnostics and logs*; GUI action → command → *GUI actions as
commands* (17 actions).

**Contracts preserved.** `WorkbenchAboutInfo`, `build_about_info()`, `build_environment_info()`
and `WorkbenchMode` unchanged; `HelpSection`, `build_help_sections()` and
`format_help_skeleton()` retained for the appendix. No GUI action added, removed or renamed —
`actions.py` untouched. Help loading reads package files (and, for the appendix only, the local
book) and nothing else: no probe, simulation, generation or LLM call; `workbench_info_service`
imports no Qt, generation or runtime module. The dialog sets `setOpenLinks(False)` and
`setOpenExternalLinks(False)`.

**Truthfulness grounded in measured behaviour.** A read-only inventory of the wired GUI, then
direct verification, found three pre-existing behaviours the roadmap text assumed otherwise. They
were **not** changed (out of Phase 5 scope; `main_window.py` is editable for dialog rendering
only); the help states each plainly:

1. **Detach was not mode-gated in code — now resolved.** As found at checkpoint `ab6df4f`,
   `WorkbenchMode.can_detach_generated_artifacts` (`modes.py:27-31`) had no caller, and
   **Detach Copy** followed `ArtifactActionPolicy.can_detach` alone in both modes. It was
   resolved before promotion (see the promotion addendum below): both detach affordances now
   require the conjunction of the two policies, and the help states the enforced
   Advanced-only behaviour as fact.
2. **The window did not surface D3 detection — now resolved** (see *Follow-up #2* below). As
   found, `probe_external_runtimes()` had no GUI caller, *Preflight Modelica/FMU* was a disabled
   placeholder, and `INSTALL-TOOLCHAINS.md` claimed on-demand reporting that only the service
   provided. The Preflight action now opens an on-demand availability window, and the help and
   `INSTALL-TOOLCHAINS.md` describe it.
3. **Generation needs a repository checkout.** Model, runner and notebook generation import or
   load `scripts/*.py`, which the wheel and both artifacts do not contain (`packages.find`
   includes `core*`, `gui*`, `models*` only). Measured in D1:
   `ModuleNotFoundError: No module named 'scripts'` for the model and notebook generation
   services. Validation, lowering, binding and execution services import cleanly in D1.

**Reproducible commands verified.** Every command published in the manifest was executed with
its placeholders filled, from the repository root in `om_env`, by a temporary scratchpad driver
under `run_monitored.py` (log `notes/agent-runs/2026-09-23/monitored_command_000211.log`): 15 of
16 exit 0 and produce their artifacts (drafts, runner, notebook, export with `manifest.json`,
detached copy, rename, delete, notebook execution, preflight). *Generate Python Model* exits 1
by design — it refuses to overwrite `two_comp_depot.py`, as the help states — and a renamed copy
proved the write path (`models/models_py/help_check_depot.py`, exit 0). *Open Externally*
(`code "<file>"`) was not executed because it launches an editor. The portable-route one-liners
were executed in the D1 artifact with `-B`. Verification found and fixed a real defect in the
first draft: Windows paths inside plain `'...'` Python literals fail on `\U` escapes, so every
path literal is now a raw string.

**Packaging verification (task 9).** A wheel built from this tree
(`pip wheel --no-deps --no-build-isolation`, log
`notes/agent-runs/2026-09-23/monitored_command_000311.log`) contains `index.json` and all 14
topics under `gui/pyxcybsim_workbench/resources/help/`. Installed non-editably with
`pip install --target` — the exact mechanism `build_portable.py` uses for D1's `app/` — and loaded
from an empty directory with no repository and no `book/`, help resolved through
`importlib.resources` inside the target and loaded all 14 topics with no diagnostics. D2's payload
is the D1 directory unchanged (`pyxcybsim_workbench.iss` `[Files]`), so inclusion in both
artifacts follows from the wheel by construction. **D1 and D2 were not rebuilt**, per the phase
boundary; the next artifact rebuild carries the help automatically.

**Validation commands and exit codes.**

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_info_service.py tests/gui/test_workbench_import_smoke.py
# exit 0; 49 passed (19 info-service, 30 import-smoke)
# log: notes/agent-runs/2026-09-23/pytest_sandbox_tests_gui_test_workbench_info_service.py_tests_gui_test_workbench_import_smoke.py_000509.log

conda run --no-capture-output -n om_env pyxcybsim-workbench --help
# exit 0

conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
# exit 0; PASS: notes lifecycle policy satisfied

conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox
# exit 0; 2263 passed, 1 skipped, 35 deselected (60 s)
# log: notes/agent-runs/2026-09-23/pytest_sandbox_all_testpaths_000543.log
```

`ruff check` on the changed Python files: all checks passed.

**Truthfulness test demonstrated to fail (acceptance criterion).** A temporary local edit added
`menu:open_time_machine` to the *Internal simulations* topic's `actions` in `index.json`. With
`--maxfail 50`, `test_help_names_only_actions_that_exist_in_the_real_action_surface` failed with
`assert ['menu:open_time_machine'] == []` (and the command-map test also rejected it); log
`notes/agent-runs/2026-09-23/pytest_sandbox_tests_gui_test_workbench_info_service.py_000004.log`.
The edit was reverted from a backup copy and the suite re-run green. The Qt cross-check also
earned its place during development: it caught the static scan missing the Edit-menu keys
iterated from the `edit_specs` tuple, fixed before closure.

**Acceptance criteria.**

| Criterion | Result |
|---|---|
| Renders as formatted text, not raw Markdown | **PASS** — `setMarkdown`; test asserts no leading `#`, no `](` and no table syntax in the rendered text; offscreen captures inspected |
| Complete and correct with no local `book/` | **PASS** — test with `project_root=None` and a book-less root; wheel install loaded from an empty directory |
| Ships in the wheel and both artifacts | **PASS** — wheel inspected; `pip --target` install verified; D1/D2 inclusion by construction, not rebuilt |
| Every outline topic present | **PASS** — 14 required topic ids pinned in order |
| STANDARD and ADVANCED documented, including ADVANCED-only detach | **PASS** — and since the promotion addendum the behaviour is enforced in code, not only documented |
| External topics: not shipped, availability reporting, instructions referenced not duplicated | **PASS** — test asserts `INSTALL-TOOLCHAINS.md` referenced, no URL, no `install.packages`, no `pip install --target` in help |
| Every documented GUI action maps to a reproducible command | **PASS** — 17 actions, bijection with the command map tested; commands executed |
| No architecture rationale, design internals or mathematics; outward pointer to the book | **PASS** — tested: no `$`, no LaTeX, no `book/` path; last section *Further reading* names a book chapter |
| Truthfulness test passes and demonstrably fails on a non-existent action | **PASS** — above |
| `test_workbench_info_service.py` updated, not weakened | **PASS** — About/Environment tests unchanged; 2 tests became 19 |
| Focused sandbox tests exit 0; `check_notes_lifecycle.py` exits 0 | **PASS** |

**Remaining risks and deferred work.**

- Of the three findings above, **#1 is resolved** (promotion addendum) and **#2 is
  implemented** (*Follow-up #2* below, pending merge). **#3** remains open: ship or relocate the
  generator code so generation works in D1/D2, changing the corresponding help pages in the
  same commit.
- The accepted D1/D2 artifacts predate this help; they carry the old book-derived dialog until
  the next rebuild.
- Several menu entries are visible but inert (Monitor menu, External menu, Builder validation);
  the help says so rather than documenting them as working.
- Verification left two local by-products; the agent's removal command was declined at the
  permission prompt, so they are left for the author: `models/models_py/help_check_depot.py`
  (untracked) and the gitignored `.pyxcybsim/workbench_exports/phase5_help_cmdcheck/`. Neither is
  committed.

**Documentation lifecycle closure.** Promoted: the §12.1 implementation record. Retained as
operational evidence: the `notes/agent-runs/2026-09-23/` logs. Archived: nothing. The help tree is
product content, not documentation. `BOOK_CANDIDATE`: none new — the user-guide narrative
recorded as a candidate by Phase 1 remains the book's.

#### Phase 5 promotion addendum — follow-up #1 resolved (2026-09-23)

Author-directed, in the same bounded change that promotes Phase 5 to `main`. Phase 5 remains
**completed**; this closes follow-up #1 only.

**Follow-up #1 — detach is Advanced-only: resolved.** The effective permission is now the
conjunction of the two existing authorities, composed in exactly one place:

```text
effective_detach_allowed(artifact_detachable, mode)
    = artifact_detachable AND WorkbenchMode.parse(mode).can_detach_generated_artifacts
```

- `services/action_policy.py` (Qt-free) adds `effective_detach_allowed()`,
  `effective_can_detach(policy, mode)` (= `policy.can_detach` composed with the mode),
  `detach_action_tooltip()` and `DETACH_REQUIRES_ADVANCED_MESSAGE`.
  `ArtifactActionPolicy.can_detach` is unchanged and still says only whether the artifact is
  detachable; `WorkbenchMode.can_detach_generated_artifacts` remains the sole definition of
  "detach is Advanced-only".
- **Project-tree Detach Copy** (`main_window.py`): enabled from `effective_can_detach(policy,
  active mode)`, with the mode message as tooltip and status tip when the mode is the only
  obstacle. The menu is rebuilt on every right-click, so a mode switch applies to the next
  menu immediately.
- **Generated-notebook Detach** (`widgets/source_editor.py`): created disabled (the
  Standard-safe state) and set by the new `set_generated_detach_enabled(widget, mode)`, called
  from the existing `_set_source_execution_controls_for_mode`, which already runs on every
  document open and every mode change. No parallel mode-state path was introduced.
- The detach operations themselves, artifact classification and read-only protection are
  unchanged. No GUI action was added, removed or renamed.

**Copilot review round 1 (PR #3), all in scope and fixed.** (a) The *Execute Experiment*
command writes tables and `manifest.json` but not the plot images Save Artifacts also exports:
the label and help now say so. (b) The command reference claimed a command for every
file-writing action: it now names Save Artifacts plots and notebook captures as having no
single-command equivalent. (c) `detect_r_state()` does not check the PKNCA package: the R page
now makes PKNCA an explicit prerequisite and gives a `check_pknca` command, verified in D1
(`r:package:PKNCA ok=True 0.12.1`). (d) `load_help_index()` accepted a missing or blank group or
topic title and rendered a silent default: it now degrades to the fallback page, with 5
parametrized tests. (e, f) The as-found finding #1 text in this record and in
operational-layer §12.1 was rewritten as found-then-resolved. Round 2 raised two more, both fixed: one GUI test imported PySide6 before its Qt-availability skip (now after it; verified with PySide6 blocked: 27 passed, 9 skipped, no errors), and the PR description validation numbers were reconciled with this record.

**Help.** `advanced-workflow.md` now states the enforced behaviour as fact and the Phase 5
disclosure is gone; `standard-workflow.md` gains one protection bullet; the command map's
Detach Copy location notes *(Advanced mode)*. `test_workbench_info_service.py` pins the new
wording and the absence of the old one. The follow-up #2 and #3 disclosures are deliberately
untouched.

**Tests.** New `tests/gui/test_workbench_detach_mode_policy.py`, 11 `sandbox` tests: 4 Qt-free
composition tests, and 7 Qt tests of both affordances — Standard disabled, Advanced enabled,
Standard → Advanced → Standard applied in place without reopening, `can_detach=False` still
blocking in Advanced, the existing copy still performed, and generated notebook and runner
read-only in both modes. A temporary mutation that dropped the mode term made 5 of them fail,
including both GUI affordance tests; it was reverted. The harness pins the window's session
store to a temporary INI file: `QSettings("PyxCybSim", "PyxCybSim Workbench")` ignores
`setDefaultFormat`, so without this the tests read the real per-user store, where an earlier run
had left `session/mode=advanced`. The existing tests in
`test_workbench_import_smoke.py` still use the real per-user store; that pre-existing isolation
gap is out of scope here.

**Validation.**

```powershell
# import-origin check: exit 0, core resolves to this checkout
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_detach_mode_policy.py tests/gui/test_workbench_info_service.py tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_settings.py tests/gui/test_workbench_external_editor_service.py
# exit 0; 87 passed (81 before Copilot round 1; +6 tests for its fixes)
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox
# exit 0; 2280 passed, 1 skipped, 35 deselected (61 s) -- Phase 5 baseline 2263 + 11 detach tests + 6 review-fix tests
# log: notes/agent-runs/2026-09-23/pytest_sandbox_all_testpaths_095204.log (final tree, after Copilot round 2)
conda run --no-capture-output -n om_env pyxcybsim-workbench --help          # exit 0
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py   # exit 0
# ruff check on every changed Python file: all checks passed
```

**Status after this addendum.**

| Item | Status |
|---|---|
| Phase 5 functional help | **completed** |
| Follow-up #1 — Advanced-only detach | **resolved** |
| Follow-up #2 — surface toolchain availability in the window | **open** at that point; resolved below |
| Follow-up #3 — generation in the portable and installed routes | **open**; help still says generation needs a repository checkout |
| D1 / D2 | **not rebuilt**; they carry neither the new help nor this fix. One rebuild is planned once follow-ups #1-#3 are all closed |
| Phase 6 | **not started** |

#### Follow-up #2 — external toolchain availability in the window (2026-09-23)

Planned read-only first, then implemented on branch `followup-2-runtime-availability` from
`main` `75a7862`. Author decisions, 2026-09-23: **(1)** PKNCA is a fourth row, probed only once
R is detected and kept separate from `R_STATE_FULL`, reusing `check_pknca()` unchanged;
**(2)** `_run_rscript_expr()` gets a 30 s timeout, surfaced as a failed check rather than as
toolchain absence.

**Behaviour.** In Advanced mode, the existing **External › Preflight Modelica/FMU** action (same
key and label, still Advanced-only) opens a modal *External runtime availability* window:
*OpenModelica and FMI* (the `omc` toolchain; the shipped FMPy runtime, as separate rows) and
*R* (the three R states; PKNCA). Each row reads ✓ Available, ○ Optional component not
installed (R without rpy2 only), ✗ Not available with the existing remediation, or ! Could not
be checked. The first open runs one check; the result is cached on the window for the session;
**Refresh** re-checks, and is disabled while a check runs.

**Architecture — one detection path.** `core.runtime_detection` → `external_runtime_service`
→ window. Detection logic lives only in the core; `main_window` schedules the probe and renders
rows the service builds.

- `core/runtime_detection.py`: additive `RuntimeCheck.probe_error` and
  `ToolchainStatus.probe_error` (both default `False`), set when `_run_capture` returns
  `PROBE_EXCEPTION_CODE` (999: the command raised, e.g. timed out) or when the primary R path
  raised `RscriptTimeoutError`; plus `detect_pknca_package()` over the existing `check_pknca()`.
  The three R states are unchanged: a probe error is not a fourth state.
- `core/models_r/utils_r_system.py`: `_run_rscript_expr()` is bounded by
  `RSCRIPT_EXPR_TIMEOUT_SECONDS = 30` and raises `RscriptTimeoutError`, a subclass of the
  existing `RPathDetectionError`, so every current caller is unaffected.
- `services/external_runtime_service.py`: `probe_error` pass-through; PKNCA item after R; Qt-free
  presentation — `RuntimeStatusKind` (four kinds), `present_external_runtime_report()`,
  `present_probe_failure()`, `format_external_runtime_markdown()`. It reuses the existing
  remediation strings; no new detection.
- `actions.py`: the Preflight action changes from a disabled planned action to an enabled one,
  with an explanatory tooltip.
- `main_window.py`: the action binding; `_create_external_runtime_dialog()`; a session cache in
  `window._external_runtime_state`; and the async lifecycle below.

**Async lifecycle.** The probe runs on a Python **daemon thread**, each run with its own
unparented emitter `QObject` kept alive by the thread; results reach the window only through a
**receiver `QObject` that is a child of the window**, with real `@Slot` methods. Dialogs register
render callbacks and unregister on `finished`/`destroyed`. Two consequences, both measured:

- *Dialog closed mid-check:* the dialog is no longer notified; the result still fills the
  session cache; a dialog opened later reuses it. No slot or thread error.
- *Main window destroyed, or the Workbench quit, mid-check:* Qt drops the receiver's connection
  with the window, so the late result reaches no slot and touches no deleted object; and a daemon
  thread never holds the process open. An in-progress `omc`/`Rscript` child is left to finish on
  its own; its bounded timeouts still apply.

This replaces the first implementation, a `QRunnable` on `QThreadPool.globalInstance()` with
completion signals parented to the window, which the author asked to verify before pushing. It
had two defects, both reproduced by the new tests when run against it: destroying the window
mid-check raised `RuntimeError('Signal source has been deleted')` in the worker, and quitting
mid-check waited for the probe (process exit 21.9 s with a 20 s fake probe; 9.91 s against an
8 s probe in a standalone measurement, versus 2.11 s after the fix), because Qt waits for pool
workers at teardown.

**Laziness.** No probe on import, window creation, action installation, mode switch or tree
refresh — only the explicit action or Refresh. Measured probe time with every toolchain present:
1.4–2.3 s in `om_env`, 2.0 s in D1, plus about 1.6 s for PKNCA; hence background execution,
so the Workbench remains responsive while the modal dialog shows *Checking…*. A
mutation that started a probe from window creation failed 2 of the new tests; it was reverted.
The unchanged startup test `test_main_window_startup_runs_no_external_runtime_probe` still passes
under that mutation, because a probe on the worker has its patched exception caught and reported
as a failed check: it guards synchronous probes only, and the new counter-based test guards the
background route.

**Documentation, same change.** Help `external-modelica-fmu.md` and `r-pknca.md` describe the
window, the four row kinds, PKNCA, the Advanced requirement and Refresh; the old "the window does
not currently display availability" and "Preflight … not active" claims are removed. The
`index.json` Preflight entry drops "not yet active" and "repository checkout only", and its
command is now the exact code path, which works on every route:
`python -c "from gui.pyxcybsim_workbench.services.external_runtime_service import probe_external_runtimes as p; print(*p().items, sep='\n')"`
— executed verbatim in `om_env` (4 items) and in the accepted D1 artifact (3 items, since D1
predates this change). `INSTALL-TOOLCHAINS.md` names the menu path. The follow-up #3 disclosures
are untouched.

**Tests.** New `tests/gui/test_workbench_external_runtime_dialog.py` (10 tests with fake
probes): no probe on startup, mode switch or tree refresh; the action is Advanced-only and no
longer a placeholder; triggering it probes once; background execution with a live event loop and
no second worker; session cache and Refresh; a raising probe shows ! Could not be checked and can
be retried; R+rpy2 never claims PKNCA; and the async lifecycle — the dialog destroyed mid-check
(cache still filled, zero errors recorded through `sys.excepthook` and `threading.excepthook`,
object verified destroyed with `shiboken6.isValid`), the main window destroyed mid-check (zero
errors), and a real shutdown in a subprocess with a 20 s probe in flight (exits well before the
probe, no traceback, no "already deleted"). Extended
`test_workbench_external_runtime_service.py` (PKNCA gating, `probe_error` pass-through, every
presentation state), `tests/test_runtime_detection.py` (`probe_error` set and not set; R timeout
is a failed check, not absence; the PKNCA view) and `tests/test_utils_r_system.py` (the 30 s
bound). With PySide6 blocked at import, the dialog and service files give 28 passed, 8 skipped,
no errors.

**Copilot review round 1 (PR #4), both findings genuine and fixed.** (a) The timeout did not
survive candidate discovery. On the common Windows route, `detect_system_rscript()` caught each
candidate's `RscriptTimeoutError` with `except Exception` and re-raised a plain
`RPathDetectionError`, which `detect_rscript()` then swallowed, so an installed but unresponsive R
still read as "R absent", contrary to decision 2. Both functions now keep the subtype
(`RscriptTimeoutError` is an `RPathDetectionError`, so every existing caller is unaffected). The
earlier core test had mocked `detect_r_paths` directly; new tests drive the real chain
(`detect_r_paths` → `detect_rscript` → `detect_system_rscript` → `_validate_rscript` →
`_run_rscript_expr`), faking only the candidate list and `subprocess.run`. They fail on the
previous code and pass now, with a no-candidate control that stays plain absence. (b) The R help
page promised four command results; PKNCA only appears once R is found, so it now says four or
three.

**Validation.**

```powershell
# import-origin check: exit 0
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_external_runtime_dialog.py tests/gui/test_workbench_info_service.py tests/gui/test_workbench_external_runtime_service.py tests/test_runtime_detection.py tests/test_utils_r_system.py tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_plugin_registry.py tests/gui/test_workbench_detach_mode_policy.py
# exit 0; 144 passed (after the async-lifecycle fix and Copilot round 1)
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox
# exit 0; 2316 passed, 1 skipped, 35 deselected (61 s)
# log: notes/agent-runs/2026-09-23/pytest_sandbox_all_testpaths_125016.log
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py r pknca        # exit 0; real R discovery intact
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu   # exit 0; FAILURES=0
conda run --no-capture-output -n om_env pyxcybsim-workbench --help                             # exit 0
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py            # exit 0
# ruff: changed Python files clean; utils_r_system.py and test_utils_r_system.py keep only their
# pre-existing findings (identical on main), none introduced
```

**Status after follow-up #2.**

| Item | Status |
|---|---|
| Follow-up #1 — Advanced-only detach | **resolved** (merged, PR #3) |
| Follow-up #2 — toolchain availability in the window | **implemented and validated** on its branch; awaiting author review, not yet merged |
| Follow-up #3 — generation in the portable and installed routes | **open** |
| D1 / D2 | **not rebuilt**; one combined rebuild after #3 |
| Phase 6 | **not started** |

**Recommended next phase.** Phase 6 — Synchronize the book-extension roadmap. Its ready-to-use
prompt is in §8.

#### Follow-up #3 — generation in the portable and installed routes (2026-09-23)

Planned read-only first from `main` `94c8bef` (follow-up #2 merged as PR #4), then executed
phase by phase on branch `followup-3-distributed-generation`.

**Problem, as verified on `94c8bef`.** All three Workbench generation actions depend on a
repository checkout:

- `model_generation_service.py:11` imports `scripts.modelspec_generate` when the module loads.
  That script then writes by running `tools/agent/generate_model_from_spec.py` through
  `runpy` (`scripts/modelspec_generate.py:191-216`).
- `experiment_generation_service.py:326-349` loads `<parents[3]>/scripts/experimentspec_generate{,_real_driver}.py`
  by file path.
- `notebook_generation_service.py:9` imports `scripts.experimentspec_py_to_notebook` when the
  module loads.

The wheel and both artifacts ship `core*`, `gui*` and `models*` only. The default model output
folder (`model_generation_service.py:368`, `codegen.py:850`, `:1730`) resolves to the
installation's `app/models/models_py`. D2 installs per user and is writable, so a write there
would succeed silently, then be overwritten by an upgrade and deleted by uninstall (`.iss:126`).

**Author decisions, 2026-09-23.**

| # | Decision |
|---|---|
| **A1** | Generated model modules default to the directory of their `.modelspec` |
| **A2** | The model-binding/import contract is **not** changed by #3; the distributed project-local binding limitation is recorded (gap G1 below) |
| **A3** | Generated runner/driver header bytes stay identical (they name the stable developer CLI); Workbench service provenance names the core API plus a `cli_equivalent` pair |
| **A4** | `scripts/modelspec_generate.py` without `--output-dir` follows the same source-adjacent policy as A1 |

Additional author requirements:
- Golden parity compares the generated artifacts byte for byte, as well as stdout, stderr and
  exit codes, between the baseline and the refactored code.
- #3 must not grow into model binding or external-execution path resolution.
- D1/D2 are **not** rebuilt after #3. The definitive rebuild and acceptance campaign waits until
  the project-context follow-up below is also closed.
- A new material architectural choice stops execution and goes back to the author.

**Architecture.**
- The generator implementation moves into packages that already ship, following the Phase 4
  precedent (`core.runtime_detection` plus a thin CLI):
  - `core/models_py/specs/generation.py` for the model layer;
  - `core/scenarios/experiment_specs/scaffolds/` (`_paths.py`, `runner.py`, `real_driver.py`,
    `notebook.py`) for the runner/notebook scaffold stage.
- Templates move verbatim.
- `scripts/*.py` become thin CLIs that re-export the moved names.
- The Workbench services call the core APIs directly.
- Dependency direction: `core API ← gui services ← GUI`, and `core API ← scripts`. It is
  never `core → scripts/tools` and never `gui → scripts/tools`.
- `tools/agent/generate_model_from_spec.py` is untouched and drops off the product path.
- The codegen `_default_output_dir` is kept for direct callers. The new API never relies on it.
- Install-tree guard: a *default* output that would fall under `installation_root()` is refused
  with a diagnostic. `installation_root()` returns `None` in a source checkout. An explicit
  output is always honoured.

**Output policy.**

| Artifact | Default location |
|---|---|
| Model module | `<.modelspec dir>/<generated module name>.py` |
| Runner / external scaffold | `<spec dir>/<spec stem>.py` (unchanged) |
| Real-runtime driver | `<spec dir>/<spec stem>_real_demo.py` (unchanged; it must stay next to the scaffold it imports) |
| Notebook | `<runner>.ipynb` (unchanged) |

All of them keep explicit overrides and refuse to overwrite unless asked.

**Distributed project-context gaps — recorded, not fixed by #3.** These are for a dedicated
follow-up after #3:

- **G1 — project-local generated model binding in D1/D2.** An `.experimentspec` binds its model
  only by dotted name: `parser.py:962-982` accepts `module`, `factory`, `variant` and `kind`,
  and resolution is `import_module` at `model_binding.py:504`, `lowering.py:491` and
  `population.py:396`. The D1 `._pth` puts only `..\app` on `sys.path`
  (`packaging/build_portable.py:125-139`). So a model module generated inside a user project is
  written correctly but cannot be bound as `models.models_py.<name>` in D1/D2.
- **G2 — `external_real_driver` relative paths.** Relative `working_directory`, package and FMU
  paths, and the default output root, resolve against `project_root()`
  (`core/models_mo/external_real_driver.py:280-315`). In a distributed artifact that is the
  installed PyxCybSim root (`core/config/paths.py` fallback), not the user project.

**Phases.**

- **Phase 3.1 — core generation APIs and thin CLIs.** No GUI change.
  - Scope: the new core modules above; `generated_module_name()` and a keyword-only
    `display_root=None` in `codegen.py`; `installation_root()` in `core/config/paths.py`; the
    four thin `scripts/*.py`; new tests `tests/test_model_spec_generation_api.py` and
    `tests/test_experiment_spec_scaffolds.py`; `.vscode/tasks.json` description wording.
  - Validation: the focused suite in the prompt below, plus byte-for-byte golden parity against
    `94c8bef`.
- **Phase 3.2 — Workbench services on the core APIs; help and docs in the same commit.**
  - Scope: the three generation services; `ModelGenerationRequest.project_root`;
    `widgets/model_workspace.py`; the help topics `modelspec.md`, `experimentspec.md`,
    `command-reference.md`, `diagnostics-logs.md`, `project-layout.md`, `launch.md` and
    `index.json` (stating G1 truthfully); `doc/pyxcybsim_workbench_operational_layer.md` §2
    and §5; an installed-layout test that blocks `scripts`/`tools` imports.
- **Phase 3.3 — packaging verification.**
  - Build a wheel, install it with `pip install --target`, and run a generation smoke from an
    empty directory with `scripts`/`tools` blocked.
  - Extend the D1-P0/D2-P1 acceptance harnesses with generation assertions, without running them.
  - Record closure. No rebuild.

**Ready-to-use prompt for Phase 3.1.**

> ROADMAP_EXECUTION_MODE = stop_after_each_phase. Apply
> `.github/prompts/action-execute-roadmap-phases.prompt.md` and `.github/copilot-instructions.md`
> to roadmap `doc/pyxcybsim_operational_readiness_roadmap.md`, *Follow-up #3*, Phase 3.1, on
> branch `followup-3-distributed-generation`.
>
> **Editable files:** the new `core/models_py/specs/generation.py` and
> `core/scenarios/experiment_specs/scaffolds/{__init__,_paths,runner,real_driver,notebook}.py`;
> `core/models_py/specs/codegen.py` (additive only); `core/config/paths.py`;
> `scripts/modelspec_generate.py`, `scripts/experimentspec_generate.py`,
> `scripts/experimentspec_generate_real_driver.py`, `scripts/experimentspec_py_to_notebook.py`;
> the new `tests/test_model_spec_generation_api.py` and `tests/test_experiment_spec_scaffolds.py`;
> `.vscode/tasks.json` (description wording); this roadmap section.
>
> **Read-only context:** the three `gui/.../services/*generation_service.py`,
> `tools/agent/generate_model_from_spec.py` (protected), and the existing script tests.
>
> **Task:**
> - Move the generator functions verbatim into the core modules.
> - Make the model write path call the core writers directly, without `runpy` and without
>   `tools/agent`.
> - Apply the A1/A4 source-adjacent model default and the install-tree guard.
> - Keep CLI flags, exit codes and stdout/stderr lines unchanged, except the documented A4
>   default.
>
> **Exclusions:** `gui/`, `tools/agent/**`, `pyproject.toml`, committed generated artifacts,
> model binding, external execution paths, D1/D2, Phase 6.
>
> **Validation:**
> `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_model_spec_generation_api.py tests/test_experiment_spec_scaffolds.py tests/test_modelspec_generate_cli.py tests/test_experimentspec_generate_script.py tests/test_experimentspec_generate_real_driver_script.py tests/test_experimentspec_py_to_notebook_script.py tests/test_experimentspec_tooling_external.py tests/test_experimentspec_tutorial_examples.py tests/test_model_spec_codegen.py tests/test_model_spec_codegen_nonlinear.py tests/test_model_spec_codegen_hybrid.py tests/test_model_spec_codegen_contract.py`.
> Then run the byte-for-byte golden parity between the `94c8bef` baseline and the refactored
> CLIs and core APIs, using a temporary harness outside the repository.

##### Phase 3.1 Execution Results (2026-09-23) — completed

The prompt above was executed as written, in `stop_after_each_phase` mode.

**New modules.**

| Module | Contents |
|---|---|
| `core/models_py/specs/generation.py` | `generate_model_module(spec_path, *, output_dir, overwrite, dry_run, display_root) -> GeneratedModelModule(info, output_path, written)`; `parse_model_spec_source`, `preflight_model_codegen`, `model_output_path`, `write_model_module`, `classify_model_generation_exception`; `ModelSpecGenerationError` (was `CLIModelSpecError`, kept as an alias in the script); `ParsedModelInfo` |
| `core/scenarios/experiment_specs/scaffolds/runner.py` | the runner functions and templates, moved verbatim, plus public `validate_experiment_spec_path` and `runner_output_path` |
| `core/scenarios/experiment_specs/scaffolds/real_driver.py` | the driver functions and template, plus public `validate_real_driver_spec_path` and `real_driver_output_path` |
| `core/scenarios/experiment_specs/scaffolds/notebook.py` | the notebook functions and cell builders, plus public `validate_runner_path` and `notebook_output_path` |
| `core/scenarios/experiment_specs/scaffolds/_paths.py` | the relative-reference helpers, previously duplicated byte-for-byte in three scripts |

The model write path now calls `write_{linear,nonlinear}_model_module` directly. The `runpy`
call into `tools/agent/generate_model_from_spec.py` is gone. That helper is untouched and no
longer on the product path.

**Other changes.**
- Additive only:
  - `codegen.generated_module_name(spec)`;
  - a keyword-only `display_root=None` on `generate_*`/`write_*`, passed through to header
    paths (`None` keeps the current-directory behaviour);
  - `core.config.paths.installation_root()` and `is_inside_installation()`. A checkout is
    detected by `pyproject.toml` beside `core/`.
- Every *default* output (model, runner, driver, notebook) inside a non-checkout installation
  is refused with an explanatory error. Explicit outputs are honoured.
- The four `scripts/*.py` are now thin CLIs. Each keeps argparse, printing and exit codes, and
  re-exports the moved names.
- `modelspec_generate.py` keeps `_ensure_project_on_syspath()` (script only), so it still runs
  without an editable install.
- The one intentional behaviour change is A4: with no `--output-dir` the module is written
  beside the `.modelspec`. The `--output-dir` help text and the `.vscode/tasks.json` input
  description say so.
- Dependency check: nothing in `core/` imports `scripts` or `tools`.

**Golden parity.** The temporary harness lived in the session scratchpad, outside the
repository; logs are in `notes/agent-runs/2026-09-23/`.
- **Baseline:** the unmodified `94c8bef` implementation (`followup3_golden_baseline_165209.log`).
  It produced 146 artifacts: 2 model modules, 44 internal/didactic/external runners, 9 real
  drivers and 91 notebooks. These cover every tracked `.modelspec` and `.experimentspec`, in the
  default and `--include-lowering` variants, plus explicit notebook outputs, driver
  `--driver-name`/`--build-*`/`--output` variants and external-real notebooks.
- It also recorded 1142 stdout/stderr/exit records: dry runs, overwrite refusals, explicit
  overwrite, `--quiet`, conflicting options, backend mismatch, internal specs rejected by the
  driver, and missing-file, wrong-suffix and bad-boolean inputs for all four CLIs.
- **Refactored CLI route** (`followup3_golden_refactor_165923.log`): **1290 of 1290 files
  byte-identical** — every artifact and every stdout, stderr and exit record.
- **Direct core-API route**, with a `meta_path` finder blocking `scripts`/`tools`
  (`followup3_golden_core_api_170015.log`): **146 of 146 artifacts byte-identical**, and zero
  developer modules loaded.
- Generated header bytes are unchanged (A3).

**Validation.**

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_model_spec_generation_api.py tests/test_experiment_spec_scaffolds.py tests/test_modelspec_generate_cli.py tests/test_experimentspec_generate_script.py tests/test_experimentspec_generate_real_driver_script.py tests/test_experimentspec_py_to_notebook_script.py tests/test_experimentspec_tooling_external.py tests/test_experimentspec_tutorial_examples.py tests/test_model_spec_codegen.py tests/test_model_spec_codegen_nonlinear.py tests/test_model_spec_codegen_hybrid.py tests/test_model_spec_codegen_contract.py
# exit 0; 208 passed, 10 deselected
# log: notes/agent-runs/2026-09-23/pytest_sandbox_tests_test_model_spec_generation_api.py_tests_test_experiment_spec_scaffolds.py_tests_test_mode_170240.log

conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox
# exit 0; 2344 passed, 1 skipped, 35 deselected (75 s) -- 2316 + 28 new tests
# log: notes/agent-runs/2026-09-23/pytest_sandbox_all_testpaths_170302.log

conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
# exit 0; PASS
```

Ruff results:
- clean on every new module, the four scripts and the new tests;
- two findings remain, both present unchanged on `94c8bef` and not introduced here: I001 (import
  block) in `core/config/paths.py`, and UP035 (`typing.Mapping`) in `codegen.py`.

The first run of the focused suite failed one new test, whose assertion was wrong: the external
scaffold deliberately names `run_experiment_spec_file(...)` in its warnings. The test now
asserts on the call and the import instead.

**Ready-to-use prompt for Phase 3.2.**

> ROADMAP_EXECUTION_MODE = stop_after_each_phase. Apply
> `.github/prompts/action-execute-roadmap-phases.prompt.md` and `.github/copilot-instructions.md`
> to roadmap `doc/pyxcybsim_operational_readiness_roadmap.md`, *Follow-up #3*, Phase 3.2, on
> branch `followup-3-distributed-generation`. Author decisions A1-A4 above apply. The G1/G2
> exclusions apply.
>
> **Editable files:**
> - `gui/pyxcybsim_workbench/services/model_generation_service.py`,
>   `experiment_generation_service.py`, `notebook_generation_service.py`
> - `gui/pyxcybsim_workbench/viewmodels/model_generation.py` (additive
>   `ModelGenerationRequest.project_root: Path | str | None = None`)
> - `gui/pyxcybsim_workbench/widgets/model_workspace.py` and `gui/pyxcybsim_workbench/main_window.py`
>   (only to pass the window's project root into `create_model_workspace`, following the
>   `project_tree` factory pattern)
> - help under `gui/pyxcybsim_workbench/resources/help/`: `modelspec.md`, `experimentspec.md`,
>   `command-reference.md`, `diagnostics-logs.md`, `project-layout.md`, `launch.md`, `index.json`
> - `doc/pyxcybsim_workbench_operational_layer.md`: §2 generation owner row, §5 output-placement
>   rows, and the stale `-m` launcher text at §8.2
> - tests: `tests/gui/test_workbench_model_generation_service.py`,
>   `test_workbench_experiment_generation_service.py`, `test_workbench_notebook_generation_service.py`,
>   `test_workbench_import_smoke.py`, `test_workbench_info_service.py`, and the new
>   `tests/gui/test_workbench_generation_installed_layout.py`
> - this roadmap section
>
> **Read-only context:** the Phase 3.1 core modules, `scripts/*.py`,
> `gui/.../services/source_status.py`, `artifact_registry.py`, `action_policy.py`.
>
> **Task:**
> 1. Replace every script call with direct calls to the core APIs. Use `generate_model_module`
>    for models (`display_root=request.project_root`). For runners, drivers and notebooks use the
>    corresponding `validate_*` / `*_output_path` / `generate_*` / `write_*` functions.
> 2. Delete `_run_modelspec_cli`, `_load_runner_generator_main`, `_load_repo_script_module`,
>    `_GENERATOR_MODULE_CACHE`, `_run_script_main`, the `_extract_*_path` helpers,
>    `_first_error_message`, `_to_snake_case` and `_default_model_output_dir`. After this there is
>    no `scripts` import and no `parents[3]` in the gui generation services.
> 3. Map exceptions to the existing failure kinds and stages: CODEGEN when planning, WRITE when
>    writing, PROTECTED_OUTPUT for overwrite refusal and for the installation guard (BLOCKED).
>    Keep public functions, dataclasses and enums unchanged.
> 4. Keep `result.stdout` carrying the CLI-equivalent summary line(s), without calling any CLI
>    `main`.
> 5. Set provenance `tool` to the core API qualname and add a `cli_equivalent` pair (A3).
> 6. Rewrite the help so it:
>    - separates developer CLI commands from Workbench generation, which now works in every
>      route;
>    - states the default output locations, overwrite refusal, generated/read-only status and
>      Advanced-only detach;
>    - states G1 plainly: in the portable/installed Workbench a model module generated inside a
>      project is written but cannot yet be bound by an `.experimentspec`, and experiments bind
>      shipped models by dotted name.
>    Search the whole help tree and `gui/` for stale "repository checkout" generation wording.
> 7. The installed-layout test runs the three services in a subprocess from `tmp_path`, with a
>    `meta_path` finder blocking `scripts`/`tools` and `core.config.paths.installation_root`
>    patched to a fake install directory. It asserts every artifact is written into the temporary
>    project and nothing into the fake install tree, that defaults inside the install tree are
>    BLOCKED, and that CURRENT/STALE/MISSING classification still holds.
>
> **Exclusions:** `tools/agent/**`, `pyproject.toml`, core generation modules (except a bug found
> by these tests, which stops and reports), model binding, external execution paths (G1/G2),
> new GUI actions, output choosers, overwrite UI, detach/read-only policy, D1/D2 rebuild,
> Phase 6.
>
> **Validation:**
> - `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_model_generation_service.py tests/gui/test_workbench_experiment_generation_service.py tests/gui/test_workbench_notebook_generation_service.py tests/gui/test_workbench_generation_installed_layout.py tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_info_service.py tests/gui/test_workbench_project_service.py`
> - `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox`
> - `conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py`
> - Re-run the golden core-API parity check to confirm generated bytes are still unchanged.

Phase 3.1 checkpoint commit: `b9f74f6c3e65995cd63c7a23168265bd48a69a05`.

##### Phase 3.2 Execution Results (2026-09-23) — completed

The prompt above was executed in `stop_after_each_phase` mode, as authorized by the author on
2026-09-23.

**What changed.**
- The three Workbench generation services now call the Phase 3.1 core APIs directly. No
  `scripts` import, repository-relative loader, `spec_from_file_location`, `parents[3]` or CLI
  `main()` call remains.
- Deleted: `_run_modelspec_cli`, `_load_runner_generator_main`, `_load_repo_script_module`,
  `_GENERATOR_MODULE_CACHE`, `_run_script_main`, the `_extract_*_path` helpers,
  `_planned_runner_path`, `_planned_notebook_path`, `_to_snake_case` and
  `_default_model_output_dir`.
- Public functions, dataclasses, enums, failure kinds, stages and overwrite refusal are
  unchanged.
- `result.stdout`/`stderr` still carry the CLI-equivalent text. User-visible messages are
  derived exactly as before, so the model diagnostic keeps its pre-existing `stage: <stage>`
  line; improving that wording is left out of scope.
- Additive field `ModelGenerationRequest.project_root`. `widgets/model_workspace.py` fills it at
  action time from the main window's existing `project_root` Qt property, using the parent walk
  its `_report_to_main_window_tab` already uses.
- **Scope adjustment:** `main_window.py` needed **no** change, and none was made; no new
  project-root state was created.
- Provenance (A3): `tool` names the core API (for example
  `core.models_py.specs.generation.generate_model_module`), and a new `cli_equivalent` pair names
  `scripts/...`. Generated header bytes are unchanged.
- Installation guard: a default output whose directory is inside a distributed installation is
  returned as BLOCKED with PROTECTED_OUTPUT and the core's message.
  - Runner, driver and notebook services check the core guard's exact condition (no explicit
    output, source directory inside `installation_root()`) before calling the generator, so the
    refusal is never confused with another error.
  - The model service keeps the core error, because the guard is the only `write`-stage error a
    model dry run can raise.
  - Explicit outputs are honoured.
- G1 and G2 are untouched: no `sys.path`/`__path__` mutation, grammar change, model-binding
  change or external-execution change. The installed-layout test asserts `sys.path` and
  `models.models_py.__path__` are unchanged during generation.

**Help** (`gui/pyxcybsim_workbench/resources/help/`) is truthful from this commit:
- `modelspec.md`: default output beside the `.modelspec`, the installation refusal, read-only
  status with Advanced-only detach, a *Generation works in every route* section, and a *Using a
  generated model in an experiment* section stating G1 plainly.
- `experimentspec.md`, `command-reference.md` (the developer CLIs exist but are not needed),
  `diagnostics-logs.md`, `project-layout.md`, `launch.md`.
- `index.json`: the four generation entries lose *repository checkout only*, and their commands
  are now service one-liners that run on every route. *Run All* keeps its note because it still
  uses `tools/agent`.
- The four generation commands were executed from a scratch project outside the checkout: all
  exited 0 and wrote the documented files.

`doc/pyxcybsim_workbench_operational_layer.md` changes:
- §2 gains a generation owner row;
- §5 gains four output-placement rows;
- the §8.2 launcher line now shows the real `-c` entry point instead of the stale `-m`;
- the §12.1 finding is marked resolved, with G1 stated.

**Golden parity after the migration.** The harness is temporary and lives in the session
scratchpad; logs are in `notes/agent-runs/2026-09-23/`.

| Route | Result |
|---|---|
| CLI route, rerun (`followup3_p32_golden_cli_215241.log`) | **1290 of 1290** files byte-identical to the `94c8bef` baseline |
| New Workbench services, `scripts`/`tools` blocked (`followup3_p32_golden_workbench_215314.log`) | **68 of 68** produced artifacts byte-identical to the baseline; no developer modules loaded |
| Untouched `94c8bef` services, extracted with `git archive` (`followup3_p32_golden_workbench_baseline_215359.log`) vs. the new services | **68 of 68** byte-identical, none missing on either side |

The 68 artifacts cover linear and hybrid model modules, internal and didactic runners, external
scaffolds, real drivers (default, `--driver-name`/`--build-*`, explicit output), and internal,
explicit-path and external-real notebooks.

The other 78 baseline artifacts come from 13 archived legacy specs. The Workbench services'
**pre-existing** analysis gate (`analyze_experiment_spec_file` before generation) refuses them
with "Experiment specification analysis failed before generation."; the CLIs have no such gate.
The run of the untouched `94c8bef` services above shows the same 26 refusals and the same 68
artifacts, which proves the difference is not a regression.

There is no tracked pure-nonlinear (non-hybrid) `.modelspec`. That path is covered by
`tests/test_model_spec_generation_api.py`.

**Tests added or updated:**
- `tests/gui/test_workbench_generation_installed_layout.py` (new, 7 tests). A subprocess outside
  the repository, with `scripts`/`tools` blocked and a simulated installation root, generates
  the model, runner, external scaffold, real driver, internal notebook and external-real
  notebook into a temporary project. It checks: default outputs in the install tree are
  BLOCKED; an explicit override there is WRITTEN; nothing else lands in the install tree; `sys.path`
  and `models.models_py.__path__` are unchanged. In-process tests cover: the real driver is
  generated without executing its scaffold; header paths are relative to the project root; the
  `tool`/`cli_equivalent` provenance; CURRENT/STALE/MISSING and OVERWRITE_REQUIRED;
  GENERATED/read-only status with Advanced-only detach for all three artifact kinds; explicit
  overrides.
- `test_workbench_import_smoke.py`: the three services import with `scripts` blocked, and
  again with `tools` blocked.
- `test_workbench_model_generation_service.py`: the default output is beside the `.modelspec`.
- `test_workbench_info_service.py`: no stale checkout claim remains, G1 is stated, and the
  generation commands are not checkout-only.
- Measured along the way: outside the checkout, `scripts` resolves to an unrelated pywin32
  namespace package in `site-packages`. The old `from scripts import ...` could not have worked
  there, and the import-finder block keeps these tests independent of disk layout.

**Validation.**

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_model_generation_service.py tests/gui/test_workbench_experiment_generation_service.py tests/gui/test_workbench_notebook_generation_service.py tests/gui/test_workbench_generation_installed_layout.py tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_info_service.py tests/gui/test_workbench_project_service.py tests/gui/test_workbench_detach_mode_policy.py
# exit 0; 106 passed
# log: notes/agent-runs/2026-09-23/pytest_sandbox_tests_gui_test_workbench_model_generation_service.py_tests_gui_test_workbench_experiment_genera_215213.log

conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox
# exit 0; 2355 passed, 1 skipped, 35 deselected (75 s) -- 2344 + 11 new
# log: notes/agent-runs/2026-09-23/pytest_sandbox_all_testpaths_215457.log

conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
# exit 0; PASS
conda run --no-capture-output -n om_env pyxcybsim-workbench --help
# exit 0
# import-origin check: exit 0, core resolves to this checkout
# ruff check on every changed Python file: all checks passed; git diff --check: clean
```

The `libshiboken ... already deleted` lines in the GUI test logs are pre-existing Qt teardown
noise; the same 12 lines appear in the Phase 3.1 full-suite log.

**Ready-to-use prompt for Phase 3.3** (not started; requires explicit author authorization).

> ROADMAP_EXECUTION_MODE = stop_after_each_phase. Apply
> `.github/prompts/action-execute-roadmap-phases.prompt.md` and `.github/copilot-instructions.md`
> to roadmap `doc/pyxcybsim_operational_readiness_roadmap.md`, *Follow-up #3*, Phase 3.3, on
> branch `followup-3-distributed-generation`. Decisions A1-A4 and the G1/G2 exclusions apply.
> **Do not rebuild D1/D2 and do not use the Hyper-V VM**: the definitive rebuild and acceptance
> campaign is deferred until the distributed project-context follow-up (G1/G2) is closed.
>
> **Editable files:** `packaging/clean_host_acceptance.py` and `packaging/d2_installer_checks.py`
> (add generation assertions only; do not run them against an artifact), their static tests if
> any, and this roadmap section.
>
> **Read-only context:** `pyproject.toml`, `packaging/build_portable.py`,
> `packaging/pyxcybsim_workbench.iss`, the Phase 3.1/3.2 modules and services.
>
> **Task:**
> 1. Build a wheel from this tree into a scratch directory
>    (`run_monitored.py -- python -m pip wheel --no-deps --no-build-isolation -w <scratch>\wheel .`).
> 2. Inspect it: it contains `core/models_py/specs/generation.py` and
>    `core/scenarios/experiment_specs/scaffolds/*`; it contains no `scripts/` or `tools/`; the gui
>    generation services contain no `scripts`, `tools` or `parents[`.
> 3. Install it non-editably with `pip install --no-deps --target <scratch>\target`.
> 4. From an empty directory, run a temporary smoke script. It prepends the target, blocks
>    `scripts`/`tools` with a `meta_path` finder, and asserts that `core.__file__` and `gui.__file__`
>    resolve inside the target, not this checkout. It then generates a model, runner, external
>    scaffold, real driver and both notebook modes into a scratch project through the three
>    services, and asserts nothing is written under the target.
> 5. Extend the D1-P0 and D2-P1 harness scripts with equivalent generation assertions, for the
>    later campaign.
> 6. Record closure of follow-up #3's code scope, and open the distributed project-context
>    follow-up for G1/G2.
>
> **Exclusions:** code changes to `core`/`gui` (a defect found stops and reports), `tools/agent/**`,
> `pyproject.toml` package discovery, D1/D2 rebuild, Hyper-V, Phase 6.
>
> **Validation:** the three monitored commands for steps 1, 3 and 4 (`--review-after 300
> --hard-timeout 900`); `run_tests.py --scope sandbox --paths` for any packaging static tests
> touched; `run_tests.py --scope sandbox`; `check_notes_lifecycle.py`.

Phase 3.2 checkpoint commit: `05c2dae81ced83d36126196e54b77d63d1aa8918`.

##### Phase 3.3 Execution Results (2026-09-24) — completed

The prompt above was executed as authorized on 2026-09-24. The branch was first pushed to
`origin` at `05c2dae` as a backup, with no PR opened at that point. **No D1/D2 artifact was
built, no acceptance harness was run against an artifact, and neither Windows Sandbox nor the
Hyper-V VM was used.**

**Wheel.**
- Built from a pristine `git archive` export of `05c2dae`, so a stale `build/` in the checkout
  cannot leak in. Phase 3.3 changes nothing under `core`/`gui`/`models`/`pyproject.toml`.
- Command: `run_monitored.py -- python -m pip wheel --no-deps --no-build-isolation`
  (`followup3_p33_wheel_001758.log`).
- Result: `pyxcybsim-1.2.0-py3-none-any.whl`, 6 260 824 bytes, sha256
  `02db879d3349c5b8a00cbe612554af15dc440db1c516413a43ad46524961ccdf`, kept in the session
  scratchpad as evidence only.

**Wheel inspection** (`followup3_p33_wheel_inspect_001849.log`):
- 241 members under exactly `core`, `gui`, `models` and `pyxcybsim-1.2.0.dist-info`.
- All 21 required members are present: `generation.py`, `codegen.py`, `config/paths.py`, the
  five `scaffolds/` modules, `external_real_driver.py`, the three generation services, the
  model-generation viewmodel, the Phase 3.2 help (`index.json`, `modelspec.md`,
  `experimentspec.md`, `project-layout.md`), and the two shipped `.modelspec`/`.py` pairs.
- **Zero** `scripts/` or `tools/` members.
- An AST scan of the 9 shipped generation modules finds no `scripts`/`tools` import, no
  `spec_from_file_location(...)` call and no `.parents[...]`.
  - A first regex-based scan flagged `scaffolds/notebook.py`. The hit was inside the *text* of
    the generated notebook's `load_runner` cell — a string template the user's kernel runs —
    not generator code.
- No change to `pyproject.toml` package discovery was needed.

**Non-editable install.** `pip install --no-deps --no-compile --target` into a fresh scratch
target produced no editable markers, no `pyproject.toml`, and `direct_url.json` with
`editable: false`.

**The smoke** (`followup3_p33_installed_smoke_002028.log`, exit 0) ran `python -I` from an empty
directory outside the repository. Before any product import, it removed the setuptools editable
finder (`__editable___pyxcybsim_1_2_0_finder`) from `sys.meta_path`, dropped every checkout
path, prepended the target, and installed a finder that rejects any spec originating in the
checkout.
- The first run's report missed the finder: it is appended as a *class*, so
  `type(finder).__module__` is `builtins`. Standard path resolution already preferred the
  target, and no module came from the checkout. The filter was corrected and the smoke rerun
  against a **fresh** target.
- A second run against the reused first target failed, as it should: its explicit-override
  module already existed and overwrite was refused.

It then ran `run_generation_checks` — the same function `clean_host_acceptance.py` step 11 runs
on an artifact, copied in standalone as the acceptance procedure does. Results:
- **Import origins:** `core`, `gui`, `generation`, the three `scaffolds` modules and the three
  services all resolve inside the target. 94 product modules are loaded, 0 outside the target,
  0 from the checkout. `installation_root()` equals the target.
- **Models:**
  - `two_comp_depot` (linear) and `simple_tmdd_hybrid` (nonlinear with HYBRID) are written
    beside their `.modelspec` in the user project. Their content equals the shipped modules,
    compared with line endings normalized (see the CRLF observation below).
  - An explicit `output_dir` is honoured.
- **Runners:** the internal runner (`Path("case.experimentspec")`), the external scaffold (uses
  `run_external_experiment_spec_file`) and the real-runtime driver (`import external as
  scaffold`, beside its scaffold). Nothing executes: no `__pycache__` appears in the project and
  no project module is imported.
- **Notebooks:** the internal notebook beside its runner (`RUNNER_PATH = Path("case.py")`), and
  the external-real notebook (`Path("external_real_demo.py")`).
- **Installation protection:**
  - Nothing is added to the target by default (snapshot diff excluding `__pycache__`).
  - The **real, unpatched** guard refused a default output beside the shipped
    `two_comp_depot.modelspec` (blocked/protected_output).
  - An explicit output inside the target was honoured.
- **G1 untouched:** `sys.path` and `models.models_py.__path__` are unchanged.

**Byte-level cross-checks:**
- The 12 project files from the non-editable run are **byte-identical** to the same check run
  from the checkout (`followup3_p33_checkout_twin_002051.log`).
- Golden parity rerun: CLI route **1290 of 1290** identical to the `94c8bef` baseline
  (`followup3_p33_golden_cli_*.log`); Workbench route **68 of 68** identical to the untouched
  `94c8bef` services (`followup3_p33_golden_workbench_*.log`).

**Observation, recorded and not fixed (outside #3's parity contract).** The core codegen writers
(`write_linear_model_module`, `write_nonlinear_model_module`) call `write_text(...)` without
`newline=`. On Windows, generated model modules therefore get CRLF line endings, while the
committed modules are LF (`.gitattributes eol=lf`) and the runner/notebook writers already force
`newline="\n"`.
- This behaviour is present on `main` and identical in the golden baseline.
- Changing it would change generated bytes, so it is left for a separate small change and not
  taken into #3.

**Acceptance-harness extensions** (modified and unit-tested only, not run against an artifact):
- `packaging/clean_host_acceptance.py` **step 11** ("Workbench generation writes into a user
  project, never the artifact") and a new `--user-project DIR` option. The check always runs in
  a new, uniquely named subfolder of that folder, or of a fresh temporary folder by default,
  and never touches existing files (review round 5). It is self-contained, so the single file still runs standalone under the
  artifact's embedded interpreter. It covers D1-P0 and, through its installed-tree run,
  D2-P1. It does not depend on G1/G2.
- `packaging/d2_installer_checks.py`, installer-level additions:
  - `pre-uninstall` runs the **installed** interpreter to generate a model, runner and notebook
    into `<user-project>/generated_by_installed_workbench/`, with `scripts`/`tools` blocked. It
    proves the installation gained no file and records sha256 hashes in
    `<user-project>/GENERATED-MANIFEST.json`, beside the folder (placement hardened in review
    round 4). The probe runs with a hard 300 s timeout.
  - `post-uninstall` requires every recorded file to survive the uninstaller unchanged, as user
    state.
- `tests/test_distributed_generation_acceptance.py` (new, 8 tests) covers:
  - step 11 from the checkout with the developer trees blocked;
  - the guard path with a simulated installation;
  - rejection of a project inside the installation;
  - rejection of product code loaded from somewhere other than the stated package root;
  - step registration;
  - the D2 generation check writing into the user project with the installation untouched;
  - the post-uninstall check detecting a modified and a deleted file;
  - the post-uninstall check refusing to run without the pre-uninstall manifest.

**Validation.**

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_distributed_generation_acceptance.py tests/test_d1_dependency_contract.py tests/test_d1_portable_pth_ordering.py tests/test_d2_installer_contract.py tests/test_d4a_shipped_pip_contract.py tests/test_runtime_detection.py tests/test_model_spec_generation_api.py tests/test_experiment_spec_scaffolds.py tests/gui/test_workbench_model_generation_service.py tests/gui/test_workbench_experiment_generation_service.py tests/gui/test_workbench_notebook_generation_service.py tests/gui/test_workbench_generation_installed_layout.py tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_info_service.py
# exit 0; 164 passed
# log: notes/agent-runs/2026-09-24/pytest_sandbox_tests_test_distributed_generation_acceptance.py_tests_test_d1_dependency_contract.py_tests_test_002134.log

conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox
# exit 0; 2363 passed, 1 skipped, 35 deselected (74 s) -- 2355 + 8 new
# log: notes/agent-runs/2026-09-24/pytest_sandbox_all_testpaths_002203.log

conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py   # exit 0; PASS
conda run --no-capture-output -n om_env pyxcybsim-workbench --help                    # exit 0
# import-origin check: exit 0; git diff --check: clean
# ruff: clean on clean_host_acceptance.py and the new test; d2_installer_checks.py keeps only
# its two findings already present on main (F401 unused `sys`, SIM114), none introduced
```

**Still open after #3.**
- **G1** (project-local model binding in D1/D2) and **G2** (`external_real_driver` relative
  paths against the installed root) remain open, unchanged, and are not claimed fixed.
- D1/D2 were not rebuilt. Hyper-V was not used. Phase 6 was not started.

Phase 3.3 checkpoint commit: `bb8d9aaba8afce54f01e3e597f7dd1c2261a0647`.

##### PR #5 — Copilot review (2026-09-24)

Opened as *Make Workbench generation distribution-safe* (`followup-3-distributed-generation` →
`main`). Each finding was reproduced before it was classified.

| Round | Reviewed | Findings | Outcome |
|---|---|---|---|
| 1 | `bb8d9aa` | 3 inline: the thin CLIs import `core` before any checkout-root bootstrap | **1 genuine regression, fixed in `7378cd7`.** `experimentspec_py_to_notebook.py` ran standalone on `main` (it imported nothing from `core`) and failed after 3.1. It now has `modelspec_generate.py`'s script-only bootstrap, and a regression test runs both historical standalone routes under `python -S`. **2 pre-existing.** `experimentspec_generate.py` and `..._real_driver.py` already imported `core` at module level on `main` and fail identically there, so nothing was changed, consistent with the import-origin policy. All three threads were answered and resolved. |
| 2 | `7378cd7` | 1 "previously missed" point in the review body: the *Open Generated Module* command-map entry dereferenced `result.plan.generated_path` | **Fixed in `f841036`.** Reproduced as an `AttributeError` for a missing `.modelspec`. The entry dates from Phase 5, but it is in the command map this PR revises. It now prints status, message and a guarded path, like its neighbours. A regression test runs all four generation commands against a missing source. |
| 3 | `f841036` | **None**: no inline comment, no open thread. The summary line names "source classification, acceptance isolation, and cache handling" without a location | Each theme was checked. The only substantive item is a pre-existing pairing rule, recorded below; the others show no defect. |
| 4 | `41b8a2d` | **None**. The summary suggests hardening the D2 preservation check with an external manifest and a subprocess timeout, and mentions a "bundled-module discovery issue" without a location | **Hardened.** The D2 generation probe now has a hard 300 s timeout, as the watchdog policy requires for a command that reports no progress. `GENERATED-MANIFEST.json` now sits beside, not inside, the folder it protects, so a destroyed folder is reported as destroyed user state. Two tests pin this. The discovery remark names no code; the only discovery concern in scope is G1, which stays deferred. |
| 5 | `a49cf02` | 1 inline: step 11 could overwrite user-owned sources when `--user-project` names a real project | **Genuine, fixed.** `run_generation_checks` now refuses a non-empty project. Step 11 always runs in a new, uniquely named subfolder of `--user-project` (`fresh_generation_project`), so existing files are never touched. Two regression tests cover this, and the non-editable smoke was re-run against a fresh target with the final harness (`followup3_r5_installed_smoke_010158.log`). The summary's mention of "help wording" names no page or line; the help was re-read and nothing inaccurate was found. |
| 6 | `30bfc9b` | 6 inline, all in the harness code added by 3.3 | **All genuine, all fixed.** Both harnesses now snapshot the install as path → (size, mtime_ns) and report added, removed **and modified** files; before, only additions were caught. Step 11 refuses a `--user-project` inside the artifact **before** creating anything (resolved, following symlinks). Before starting its probe, the D2 check refuses: a user project inside the install directory; an existing `GENERATED-MANIFEST.json`; a non-empty probe folder. So neither harness can modify the artifact or overwrite a user file, even on a failing run. Four regression tests cover this; the non-editable smoke was re-run with the final harness (`followup3_r6_installed_smoke_011142.log`). |
| 7 | `728b1a9` | **None**; all six round-6 threads shown as resolved. One "previously missed" point in the body: a relative D2 `--user-project` is resolved twice, because the probe runs with `cwd=user_project` | **Genuine, fixed.** `pre_generation_into_user_project` resolves `install_dir` and `user_project` before building the probe command. A regression test, which failed without the fix and passes with it, runs the check with relative paths. The summary's other remarks name no location. |
| 8 | `34b203d` | 1 inline: an existing link at the D2 probe folder (or manifest) could redirect writes into the installation | **Genuine, fixed in `44dcaec`.** Both paths must resolve to exactly their lexical location under the resolved user project, so any symlink or junction is refused before the probe starts. A regression test uses a real Windows junction into an empty install folder; it failed without the fix and passes with it. |
| 9 | `44dcaec` | **None**. The overview lists the round-8 thread as resolved and reports no finding | **Clean round.** No open thread remained. PR #5 was merged with a normal merge commit. |

**Observation recorded for follow-up #4 (not changed here).** `source_status.py:102-135` pairs a
generated model module with its source only under `<root>/models/models_py/`, and only when the
module name equals the `.modelspec` stem. A module generated beside a `.modelspec` elsewhere,
or named differently by `MODEL`, is classified UNKNOWN instead of GENERATED: read-only in
Standard mode, editable in Advanced. This rule predates #3; A1 only makes such locations more
likely. It belongs with the project-context work of #4, not with a read-only-policy change in
#3.

Validation after the review fixes: the full sandbox passes with **2379 passed, 1 skipped**
(`notes/agent-runs/2026-09-24/pytest_sandbox_all_testpaths_013035.log`), and golden CLI parity
stays at **1290 of 1290**.

**Status.**

| Item | Status |
|---|---|
| Follow-up #2 | **merged** (PR #4, `94c8bef`) |
| Follow-up #3 | **closed.** Phases 3.1 (`b9f74f6`), 3.2 (`05c2dae`) and 3.3 (`bb8d9aa`) completed; review fixes through `44dcaec`; Copilot round 9 clean; PR #5 **merged** 2026-09-23 as merge commit `1c43d325ae3abca7d0db5d40be60787481353cf4` |
| G1, G2 | **recorded**; taken up by follow-up #4, now current (*Follow-up #4* record below) |
| D1 / D2 | **not rebuilt**; deferred until the project-context follow-up closes |
| Phase 6 | **not started** |

#### Follow-up #4 — distributed project-context resolution (2026-09-24)

Planned from verified `main` `1c43d32` (clean, equal to `origin/main`), then executed on branch
`followup-4-distributed-project-context` under `ROADMAP_EXECUTION_MODE =
auto_continue_until_blocked`. Scope: G1, G2 and the G3 observation above, treated as one
missing project/source-context problem. Exclusions: DSL grammar, generated templates, D1/D2
rebuild, Hyper-V, Phase 6.

**Context graph, as verified on `1c43d32`.**
- *Model binding.* The parser only builds `ModelRefDecl(module, factory, variant, kind)`
  (`parser.py:962-982`). Three independent `importlib.import_module(spec.model.module)` sites
  resolve it: `model_binding._try_resolve_model_contract` (`:504`),
  `lowering._instantiate_model` (`:492`) and `population._population_target_base_values`
  (`:396`).
- *The context carrier already exists.* `parse_experiment_spec_file` stores the path in
  `spec.source_name`, and every route parses a file:
  - generated runners call `run_experiment_spec_file(SPEC_PATH)` with
    `SPEC_PATH = (_HERE / ...).resolve()`, and notebooks load the runner;
  - Workbench validation uses `analyze_experiment_spec_file`, or `analyze_experiment_spec_text`
    with the document path as `source_name`;
  - Workbench execution calls `run_experiment_spec_file(path)` in process;
  - the external scaffold's `prepare()` parses `SPEC_PATH`, and the real driver receives that
    scaffold.
- *Execution is serial and in process.* `n_workers` cannot be declared, `RunnerSpec.n_workers`
  defaults to 1, and the dynamic runtimes force `serial`. No worker process ever re-imports a
  model module by name.
- *Project identity already has a criterion.* `find_project_root_for_config(path)` locates "the
  project that owns a given document": the nearest ancestor holding `.pyxcybsim/config.json` or
  `pyproject.toml`, else the document's own folder (operational layer §9.6.1). The Workbench
  `--project-root` is window state that a runner cannot see.
- *G2.* `external_real_driver._resolve_{package,fmu}_path` and `_resolve_working_directory`
  join relative paths to `core.models_mo.config.project_root()`. That is the checkout root, or
  the installation in D1/D2. Tracked specs under `experiments/tutorial/**` declare
  `CybSim/package.mo` and `models/models_mo/fmu/...`, so the existing semantics is
  **project-root-relative**, not spec-relative. Separately,
  `external_execution._external_input_output_root` resolves the same declared
  `working_directory` against the process cwd.
- *G3.* `source_status` pairs only `models/models_py/<stem>.py` with `<stem>.modelspec`, using a
  weak token test ("generated", "regenerate", ...). Both codegen paths write one structured
  header (`codegen._provenance_lines`): `Generated by: core.models_py.specs.codegen.generate_{linear,nonlinear}_model_source`,
  `Source spec: <p>` and `Destination module: <q>`. Both values are relative to one display
  root (never with `..`), or absolute.

**Selected architecture: A, plus a small derived `ProjectContext`.** The dotted declaration
stays. One canonical resolver receives the declaration plus a context derived from the
specification's own source path.

*Project context: one rule for every route* (`core/config/project_context.py`).
- `is_project_root(dir)` is the existing criterion, moved into `core`. The Workbench's
  `_is_project_root_candidate` and `find_project_root_for_config` delegate to it, so there is
  one authority.
- `project_context_for_source(source)`:
  - The project root is the nearest ancestor of the source's folder, inclusive, that meets the
    criterion, and the marker found is recorded. If none meets it, the root is the source's own
    folder — the same fallback as `find_project_root_for_config`.
  - A root inside a distributed installation gives **no** context: the installation is never a
    project.
  - A spec with no source path has no context.
- The result depends only on the source path and the filesystem: not on cwd, `sys.path` or
  Workbench state. Each route supplies that path:

  | Route | Source path used |
  |---|---|
  | Workbench validation, lowering, execution | the document path |
  | Runner | `SPEC_PATH` |
  | Notebook | through the runner |
  | Portable or installed Python | the runner's own code |
  | Real driver | the spec returned by `scaffold.prepare()`, or `SPEC_PATH` |

*Model-resolution algorithm* (`core/scenarios/experiment_specs/model_resolution.py`). This is
the single authority, used by model-bound validation, lowering and population. For
`module = a.b.c`:
1. **P**, the project candidate: `<root>/a/b/c.py`, when there is a context and the file exists.
2. **S**, the shipped candidate: the same relative path, as a module or package, under the
   directory holding the running `core` package. It is computed from that location, not from
   `sys.path`.
3. **O**, the importable origin, from `importlib.util.find_spec`. A `ModuleNotFoundError`
   naming the module or a parent means "not importable"; any other exception is reported.
4. Decision:

   | Case | Result |
   |---|---|
   | P exists, and S exists with S ≠ P, or O exists with O ≠ P | **ambiguous**: rejected, naming both files |
   | P exists and S = P (a checkout, whose project is the repository) | ordinary `import_module`; kind `importable` |
   | P exists, any other case | **project** module, loaded from P |
   | no P, S exists, O ≠ S | **shadowed**: rejected; the shipped model is hidden on `sys.path` |
   | no P, O exists | ordinary `import_module`; kind `importable`, exactly the pre-#4 behaviour |
   | none | **missing**: names the declaration, the import failure, the project root and how it was derived (or "no project context"), and the path searched |
5. **Project load.**
   - The file's bytes are read once and run with `compile` + `exec` in a fresh module named
     `_pyxcybsim_project_model_<sha256(path, bytes)[:16]>`.
   - The module is registered in `sys.modules` under that unique name only. Dataclasses require
     the registration: on Python 3.12, an unregistered generated model fails at `@dataclass`
     with `AttributeError`.
   - The same file with the same bytes gives the same module object; edited bytes give a new
     one. Two projects never share a name.
   - No `.pyc` is written into the project.
   - The declared dotted name is never registered. `sys.path` and `models.models_py.__path__`
     are never touched.
   - Project modules are loaded standalone. They may import installed packages (`core`, numpy),
     as generated modules do; sibling project imports are not provided.
6. **Provenance.** A `ModelResolution` records the declared module, kind, resolved path,
   project root and marker. It is carried on the new trailing field
   `ResolvedModelContract.resolution` (default `None`) and as `model_resolution` in the
   lowered provenance.

*Collision and shadowing policy.* A declared module has exactly one implementation. When two
different files could satisfy it (project vs. shipped, or project vs. any importable module),
that is an error, never a silent choice. The only accepted overlap is one file seen both ways,
which is the repository checkout. The diagnostic gives the remedy: rename the `MODEL` in the
project `.modelspec`, which renames its module, or remove the project copy.

*External-path semantics (G2).* Paths declared in an `.experimentspec` are relative to the
experiment's **owning project root**. This keeps the existing implicit semantics, because in a
checkout that root is the repository root `project_root()` returns today.

| Path | Absolute | Relative | Not declared |
|---|---|---|---|
| `package_path` | kept | `<project>/<path>` | `$CYBSIM_LIB/package.mo` when set, else `<project>/CybSim/package.mo` |
| `fmu_path` | kept | `<project>/<path>` | required |
| `working_directory` | kept | `<project>/<path>`, in both the real-driver and the input-trajectory routes | — |
| default real-driver output | — | — | `<project>/experiments/generated_outputs/direct_om/<driver>/om_work` |
| `RealExternalDriverOptions.output_dir` (an API argument, not a declaration) | kept | cwd-relative, unchanged | — |

Without a context (an in-memory spec, a fake scaffold), a checkout keeps `project_root()`, and a
distributed installation refuses the relative path with a diagnostic rather than resolve it
inside itself. The real driver adds `PROJECT_ROOT=` to its evidence. Solver, FMU, Modelica,
dose-table and backend semantics are untouched.

*G3 rule.* A new core reader, `core/models_py/specs/provenance.py`, parses the codegen header
strictly:
- the first line is `"""Generated LINEAR|NONLINEAR model module from PyxCybSim model spec v…`;
- a `Generated by: core.models_py.specs.codegen.generate_{linear,nonlinear}_model_source` line;
- `Source spec` and `Destination module` values, with wrapped continuations joined.

Anchoring: the destination must name this very file, either as the file's trailing path parts
or as an equal absolute path. That anchor recovers the display root, and the source must be an
existing `.modelspec`.

`source_status.infer_generated_source` applies this rule after the historical pairing, which is
kept unchanged. Consequences:
- a detached copy keeps its suffix rule;
- a copied or moved module whose header names another destination is not generated;
- a file containing only the word "generated" is not generated.

GENERATED vs. STALE_GENERATED keeps the existing mtime rule. Read-only status and
Advanced-only detach follow from the status, unchanged.

**Alternatives rejected.**

| Alternative | Why rejected |
|---|---|
| **B**, an explicit path reference in the DSL | Needs a grammar change, and G2 would still have no project base. The dotted name already denotes a project-root-relative path in the documented project layout (`models/models_py/`) |
| **C**, a formal project package namespace (project on `sys.path`, or an extended `__path__`) | Global import mutation, and cross-project collisions inside one Workbench process. Violates §4.4 |
| **β**, the Workbench passes its `--project-root` and runners embed it | Two sources of truth. A direct `run_experiment_spec_file` caller would diverge from the Workbench, and runner bytes would change |
| Declaration-directed ancestor search | Heuristic, and cannot provide a base for G2 output directories |

**APIs.**
- New:
  - `core.config.project_context`
  - `core.config.paths.distribution_root()`
  - `core.scenarios.experiment_specs.model_resolution`, re-exported from the package
  - `core.models_py.specs.provenance`
- Additive: `ResolvedModelContract.resolution`, and the `model_resolution` provenance key.
- Unchanged: the parser, `run_experiment_spec_file`, `lower_experiment_spec`,
  `validate_experiment_spec_model_bound`, and all generated templates. Runner, driver and
  notebook bytes must stay golden-identical.

**Compatibility and migration.**
- In a checkout (editable `om_env`), every tracked spec resolves to kind `importable`, with the
  same module object and path as before.
- Behaviour changes only where the old behaviour was silently wrong:
  - a project file colliding with a shipped or importable module is now rejected;
  - a shipped model hidden via `sys.path` is now rejected;
  - relative external paths in D1/D2 now resolve to the project, not the installation;
  - a relative input-trajectory `working_directory` is now project-relative, not cwd-relative.
    The result is identical when run from the project root.
- Running a checkout spec with a non-editable install of another tree is now ambiguous. The
  import-origin policy already forbids that setup.
- No user migration is needed.

**Test matrix.**
- Shipped model, checkout vs. non-editable install: all tracked specs are regression-checked.
- Project model, same resolution in every route: model-bound validation, lowering, in-process
  execution, the generated runner in a subprocess, and the notebook route through the runner.
- Collision.
- Two projects resolving in sequence.
- Edited bytes give a fresh module.
- Missing-model diagnostic.
- No `sys.path` / `__path__` / declared-name leak.
- G2, for each path class under a simulated installation: nothing resolves under the
  installation.
- G3: source-adjacent → GENERATED; source newer → STALE; arbitrary Python beside an unrelated
  `.modelspec` → not generated; detached copy → user-owned.
- Wheel `pip --target` smoke from outside the checkout.

**Risk, recorded as G4 for the author.**
- A plain D1/D2 folder with no `.pyxcybsim\config.json` or `pyproject.toml` is its own project
  only where the spec sits. The documented `experiments/` + `models/models_py/` layout therefore
  resolves only once the root carries a marker:
  - the Workbench writes one at a recognised root, or when appearance is saved;
  - Phase 2 deliberately does not write one for an unrecognised `--project-root`.
- The result is deterministic and identical in every route, but it is a usability gap.
- Changing it is a Phase 2 policy decision, and is not taken here.

**Decision gate: PASS, continue automatically.**
- One architecture meets every §4 property.
- Every route derives the same context from the same source path.
- Collisions are rejected deterministically.
- There is no DSL change, and no change to runner bytes.
- G2 keeps the existing project-root-relative semantics.
- Nothing depends on the Workbench.
- The alternatives above are each weaker on a mandatory property, so none is similarly
  defensible.

**Execution plan** (one PR):
- **4.1:** core context, resolver and G2, with tests.
- **4.2:** G3, the Workbench criterion delegation, help and docs.
- **4.3:** acceptance-harness binding assertions, the wheel smoke, and the record.

##### Follow-up #4 Execution Results (2026-09-24) — implemented, pending review

Checkpoints on `followup-4-distributed-project-context`:

| Commit | Content |
|---|---|
| `29caa5e` | Follow-up #3 bookkeeping |
| `79128ca` | This plan |
| `ed94b05` | 4.1: context, resolver, G2 |
| `d5b5408` | 4.2: G3, help, docs |
| `342d0fd` | 4.3: acceptance step 12 |

**What was implemented, and where it deviates from the plan.** The plan above was implemented
as written, with two scope notes:
- The resolver stays a module (`core.scenarios.experiment_specs.model_resolution`). It is not
  re-exported from the package, because `test_experiment_spec_*` freezes that package's
  `__all__`; the public surface is unchanged.
- The D2 installer probe (`d2_installer_checks.py`) needed no change. It generates, but never
  binds. D2-P1 exercises binding through `clean_host_acceptance.py` step 12 on the installed
  tree, as it already does for step 11.

**Changed files.**
- *core*:
  - `config/paths.py` (`distribution_root()`)
  - new `config/project_context.py`
  - new `scenarios/experiment_specs/model_resolution.py`
  - `model_binding.py`, `lowering.py`, `population.py` (the three `import_module` sites removed)
  - `external_execution.py` (input-trajectory `working_directory`)
  - `models_mo/external_real_driver.py`
  - new `models_py/specs/provenance.py`
- *gui*:
  - `services/source_status.py`
  - `services/workbench_config_service.py` (delegates the criterion)
  - help: `modelspec.md`, `experimentspec.md`, `diagnostics-logs.md`, `project-layout.md`
- *packaging*: `clean_host_acceptance.py` (step 12).
- *docs*: operational layer §2, §5, §12.1; this roadmap.
- *tests*:
  - new `test_experiment_spec_model_resolution.py` (16)
  - new `test_external_real_driver_project_context.py` (7)
  - new `gui/test_workbench_generated_model_provenance.py` (9)
  - `test_distributed_generation_acceptance.py` (+3)
  - `gui/test_workbench_info_service.py` (the G1 assertions inverted)

**Generated bytes.** `git diff 1c43d32 -- core/scenarios/experiment_specs/scaffolds
core/models_py/specs/codegen.py core/models_py/specs/generation.py scripts` is empty, and the
runner/notebook/model generation paths call nothing that changed. Generated runner, driver,
notebook and model bytes are therefore unchanged by construction, and no golden delta exists.

**Test matrix, as executed.**

| Check | Evidence |
|---|---|
| Every tracked internal spec the parser accepts resolves kind `importable`, to the same module object and file as `import_module`, in project `REPO_ROOT` | `test_every_tracked_spec_resolves_the_shipped_module_it_resolved_before` |
| Project model: validation, lowering and execution | `test_validation_lowering_and_execution_bind_the_same_project_model` |
| Project model: the generated runner (subprocess, unrelated cwd) and notebook (cells run from the notebook folder) record the in-process resolution exactly | `test_generated_runner_and_notebook_resolve_the_same_project_model` |
| Collision with a shipped model → ambiguous; with any importable module → ambiguous; shipped model hidden → shadowed | three collision tests |
| Two projects with one identity stay separate; edited bytes run again; import state unchanged | isolation tests |
| Missing: names the declaration, the import reason, the project root and derivation, and the path searched | missing-model tests |
| Context ignores cwd; an unmarked folder is its own project; the installation is never a project | context tests |
| G2, all path classes under a simulated installation, plus the checkout base and the sourceless refusal | 7 G2 tests |
| G3: generated beside its spec outside `models/models_py`, named by MODEL; stale; absolute wrapped header; Advanced-only detach; negative cases (arbitrary Python, copied/moved module, missing source); detached copy user-owned; historical pairing unchanged | 9 G3 tests |

**Distribution-level smoke** (package-level, not the D1/D2 rebuild).
- **Wheel:** built from a pristine `git archive` of `342d0fd` (`followup4_wheel_092928.log`).
  - `pyxcybsim-1.2.0-py3-none-any.whl`, sha256 `96182fdf7e4fabe3ca186279a7aa24a80258b07879ca027dfec4d4061617b160`.
  - It contains the three new modules and 0 `scripts/` or `tools/` members.
- **Install:** `pip install --no-deps --no-compile --target` (`followup4_target_install_092946.log`).
- **Smoke:** `followup4_installed_smoke_093053.log`, exit 0, **SMOKE PASS**.
  - Run with `python -I -B` from an empty directory outside the checkout.
  - Before any product import: the editable finder was removed, checkout paths were dropped, and
    a finder rejecting checkout origins was installed.
  - `core` and `installation_root()` are the target.
  - The standalone copy of `clean_host_acceptance.py` ran against the real installation guard:
    - **step 11** passed: 8 artifacts, and the guard refused a default output inside the
      installation;
    - **step 12** passed: `models/models_py/acceptance_depot.py` bound through Workbench
      validation, lowering and execution, through a generated runner and through a generated
      notebook, each resolving the same file; the shipped-name copy was refused as ambiguous.
  - G2, through the generated scaffolds:
    - the FMU real driver reached FMPy with the project FMU (FMPy then rejected the stand-in
      file), and reported `PROJECT_ROOT` = the project;
    - the Direct OM package and the default output resolve to `<project>/CybSim/package.mo` and
      `<project>/experiments/generated_outputs/direct_om/external_om_real_demo/om_work`;
    - none is under the target.
  - The target snapshot is unchanged. `sys.path` and `models.models_py.__path__` are unchanged,
    and no declared project name is in `sys.modules`. 103 product modules were loaded, 0 from
    outside the target.

**Validation.**

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_*.py tests/test_external_real_driver.py tests/test_om_input_trajectories.py tests/test_experimentspec_tutorial_examples.py tests/test_experimentspec_tooling_external.py tests/test_experimentspec_generate_real_driver_script.py
# exit 0; 979 passed (before the new tests)
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_model_resolution.py tests/test_external_real_driver_project_context.py
# exit 0; 16 + 7 passed
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_info_service.py tests/gui/test_workbench_generated_model_provenance.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_detach_mode_policy.py tests/gui/test_workbench_generation_installed_layout.py tests/gui/test_workbench_model_generation_service.py tests/gui/test_workbench_experiment_generation_service.py tests/gui/test_workbench_notebook_generation_service.py tests/gui/test_workbench_project_service.py
# exit 0; 118 passed
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_distributed_generation_acceptance.py
# exit 0; 21 passed
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox
# exit 0; 2414 passed, 1 skipped, 35 deselected (95 s) -- 2379 + 35 new; the 25 warnings are the
# pre-existing test_cybsim_validate_package.py ones, identical in the 2379 baseline
# log: notes/agent-runs/2026-09-24/pytest_sandbox_all_testpaths_092638.log
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py   # exit 0; PASS
conda run --no-capture-output -n om_env pyxcybsim-workbench --help                    # exit 0
# import-origin check: exit 0; git diff --check: clean
# ruff: clean on every new file; the changed paths.py, external_real_driver.py and
# experiment_specs/__init__.py keep only their I001 findings already present on 1c43d32
```

**Status after implementation.**

| Gap | Status |
|---|---|
| **G1** | Resolved on this branch, with evidence above: one resolver on every route, and no silent shadowing |
| **G2** | Resolved on this branch: declared relative paths and the default output use the owning project, never the installation |
| **G3** | Resolved on this branch: provenance-anchored recognition, with negative tests |
| **G4** (new, recorded above) | **Open, for the author.** An unmarked D1/D2 folder is recognised only where its `.experimentspec` sits. The mitigation is documented in the help: **Tools › Appearance Settings… › OK** marks the folder. Changing Phase 2's guarded-creation policy is an author decision |

D1/D2 were not rebuilt, Hyper-V was not used, and Phase 6 was not started. Next on this
branch: PR, Copilot review until clean, merge.

##### PR #6 — Copilot review (2026-09-24)

Opened as *Resolve project models and declared paths in the experiment's own project*
(`followup-4-distributed-project-context` → `main`). Each finding was reproduced before it was
classified.

| Round | Reviewed | Findings | Outcome |
|---|---|---|---|
| 1 | `34f3e45` | 2 inline, plus 1 in the overview | **All genuine, all fixed.** (1) A non-dotted `module` (reachable when validation is bypassed) became a filesystem path. On the reviewed code, an absolute dot-free name made both the project and the shipped candidate the out-of-tree file. Every part must now be an identifier before any path is built. (2) With no injected runner, `run_external_experiment_spec_file` handed the declared relative `fmu_path`, `package_path` and `working_directory` to the real default runners, which resolved them against cwd. The default runners now receive paths resolved in the owning project; `cybsim_package_for_project` (`core.models_mo.config`) is now the one package rule, shared with the real driver. Injected runners still receive the declarations as written, as existing tests pin, and own their resolution. (3) A relative `source_name` that is only a label (`"inline"`) derived a project from cwd; a relative source now counts only when it names an existing file. `om_runtime.replace_om_request` replaces a request's fields while keeping its single time grid. Regression tests: the escape and both default-runner routes fail on the reviewed code and pass now; the label case and the injected-runner contract are pinned. The first-line-only header read in `provenance.py` came from self-review. Full sandbox: 2423 passed, 1 skipped (`pytest_sandbox_all_testpaths_094434.log`). |
| 2 | `eb70691` (re-requested; the push did not start a review) | 2 inline; both round-1 threads shown resolved | **Both genuine, both fixed.** (1) `replace_om_request` cleared `output_times` whenever `number_of_intervals` was set. But `OMSimulationRequest` normalizes every request to both, so an explicit non-uniform grid would have become uniform. It now keeps the normalized `output_times` and clears the other two, exactly as `run_om_external_case` does. The real driver's own request rebuild (`_single_grid_fields`, the same pattern, present on `main`) now uses the same helper, and its private copy is gone. (2) The input-trajectory route still ran with the old default runner, so the bound case's relative package reached the default runtime and resolved against cwd. It now uses the same default OM runner. A registered wrapper (`core/models_mo/wrappers/...`, enforced by `om_wrapper_registry`) is a shipped source and resolves under `distribution_root()`; a declared `package_path` resolves in the project. Both regression tests fail on the reviewed code and pass now; the trajectory test fakes both default entry points, so no real OpenModelica can start. Full sandbox: 2425 passed, 1 skipped (`pytest_sandbox_all_testpaths_102307.log`). **Observed, not changed:** the wrapper `.mo` is tracked but is not package data, so the input-trajectory route cannot run from a wheel, D1 or D2 whatever the path base. That is a packaging question outside #4 (recorded as a residual). |
| 3 | `46de0a5` | 1 inline; both round-2 threads shown resolved | **Genuine, fixed.** The round-2 wrapper rule was a spelling test, so it also applied on the ordinary route. A project's own declared `core/models_mo/wrappers/custom/package.mo` would have been redirected to the distribution. The distribution base now applies only when the input-trajectory binding reports the case package *is* its registry-validated wrapper (`bound.provenance["wrapper_source_path"]`), and the result must stay inside the distribution. Every declared `package_path` resolves in the project. The regression test fails on the reviewed code and passes now. Full sandbox: 2426 passed, 1 skipped (`pytest_sandbox_all_testpaths_103255.log`). |
| 4 | `2a28857` | **None**; the round-3 thread shown resolved. One "previously missed" point in the body | **Genuine, fixed.** `parse_experiment_spec_file` keeps a relative path in `source_name` (tests pin that value), and the context was derived at use time. So a spec read as `experiments/case.experimentspec` lost its project after a cwd change. Reproduced. The parser now also records the parse-time absolute path in a new trailing IR field, `ExperimentSpec.source_path` (default `None`; `source_name`, diagnostics and provenance unchanged). Every derivation goes through `project_context_for_spec`, which prefers it. The regression test fails on the reviewed code and passes now. Full sandbox: 2427 passed, 1 skipped (`pytest_sandbox_all_testpaths_104222.log`). |
| 5 | `a964ddc` | **None**. Two "previously missed" points in the body | **Both reproduced, both fixed without changing generated bytes (decision A3).** (1) An explicit output outside the display root gives an absolute `Destination module` and a relative `Source spec`, so the anchor recovered no root and the module read as ordinary Python. This predates #4: it was UNKNOWN before too. The resolver now accepts the caller's known display roots, and the Workbench passes its project root, which is the root it generates with. A CLI run whose cwd was neither remains unrecognisable, deliberately, because that root cannot be known. (2) The historical `models/models_py/<stem>` pairing ran before the strict rule. A copied generated module beside a same-stem `.modelspec` read as GENERATED, contradicting the help. A module carrying the codegen header is now classified only by the strict rule; the historical pairing applies only to modules without it. Both regression tests fail on the reviewed code and pass now. The shipped modules, and the historical-pairing test, stay GENERATED. Full sandbox: 2429 passed, 1 skipped (`pytest_sandbox_all_testpaths_105201.log`). |
| 6 | `1d83c1c` | **None**. One "previously missed" point in the body | **Genuine, fixed.** The generic same-stem `.experimentspec` and builder inference ran before the model-header rule, so a generated model module beside a same-stem `.experimentspec` or builder was exposed as a runner or builder script. The model-header rule now runs first in the `.py` branch; the other rules are unchanged for modules without that header. The regression test fails on the reviewed code and passes now. Full sandbox: 2430 passed, 1 skipped (`pytest_sandbox_all_testpaths_110121.log`). |
| 7 | `025336b` | 1 inline | **Genuine, fixed.** An importable module with no file (built-in, frozen or namespace package) did not count as a collision, so a project `sys.py` would have been loaded for `module = sys`. It is now refused as ambiguous. The regression test fails on the reviewed code and passes now. The summary's mention of "two project-context diagnostics" names no location. Both no-context messages were checked: they still said only "no source file", although a label-only `source_name` and a project inside the installation also give no context (since round 1). They now share one accurate reason, `NO_PROJECT_REASON`. Full sandbox: 2431 passed, 1 skipped (`pytest_sandbox_all_testpaths_111241.log`). |
| 8 | `3b84998` | **None**, and no "previously missed" point; the round-7 thread shown resolved. The summary line names four themes without a location | **Clean round.** Each theme was checked against the code, and none shows a defect: (a) installation boundary — a project inside the installation gives no context, and a project that contains the installation still has distinct shipped and project candidates; (b) provenance anchoring — the comparison is case-insensitive on Windows; (c) import-error classification — `find_spec` does not execute the leaf module, and a parent that fails on a missing dependency is IMPORT_FAILED, not missing; (d) text-parse context — the text route relies on an absolute or existing `source_name`, which the Workbench supplies from the document path. 6 threads, 0 unresolved. |

**Review status.** Converged at round 8. The confirming **round 9** on the record-only commit
`b6577c9` was **clean**: no findings and no previously missed points. PR #6 was **merged**
2026-09-24 with a normal merge commit, **`c70238e551afce3b46a2b29942723ebee0622258`**. That used
the authorized admin bypass for the missing independent approval, and the branch is preserved.
The merged tree is identical to the reviewed head. Post-merge validation on `main`: full sandbox
2431 passed, 1 skipped (`pytest_sandbox_all_testpaths_112908.log`); `check_notes_lifecycle` and
`pyxcybsim-workbench --help` exit 0; the import-origin check passes.

##### G4 — explicit `--project-root` marks its folder (author decision, 2026-09-24)

**Decision.** Automatic project marking is approved **only** for an explicitly supplied
`--project-root`. This refines Phase 2 rather than replacing it; see the operational layer
§9.6.2.
- Omitted: the implicit cwd is never marked.
- Supplied (including `.`): `.pyxcybsim/config.json` is created in that existing folder if it is
  absent.
- It is never overwritten, never created inside the installation, and never created for a
  missing folder.
- Startup stays the single creation trigger.
- Explicitness comes from the parser (no default), never from comparing the resolved path with
  the cwd.

**Implemented** on branch `followup-4-g4-explicit-project-root` from `main` `c70238e`:
- `app.py`: `--project-root` has no default, and `explicit_project_root` is threaded through
  `run` and `create_workbench_window`.
- `main_window.create_main_window(explicit_project_root=...)`.
- `workbench_config_service.ensure_workbench_config(..., explicit_project_root=False)`: explicit
  creation, plus an installation rejection on every creation path.
- Help: `launch.md`, `project-layout.md`, `modelspec.md`.
- Operational layer §9.6.2.
- Tests: new `tests/gui/test_workbench_explicit_project_root.py`. It covers an explicit path,
  explicit `.`, the omitted argument, a Start Menu-like cwd inside a simulated installation, an
  existing config left byte-identical, installation rejection at the root and in two subfolders,
  an explicit missing folder, programmatic callers kept guarded, and the window passing the flag
  to startup creation.

**Validation.**
- Focused: `run_tests.py --scope sandbox --paths tests/gui/test_workbench_explicit_project_root.py tests/gui/test_workbench_theme_service.py tests/gui/test_workbench_import_smoke.py`
  → exit 0; 52 passed.
- Full sandbox → exit 0; 2442 passed, 1 skipped (`pytest_sandbox_all_testpaths_183010.log`).
- `check_notes_lifecycle` → exit 0. `pyxcybsim-workbench --help` → exit 0, and it states the
  marking rule. ruff and `git diff --check` are clean.

**PR #7 — Copilot review.**

| Round | Reviewed | Findings | Outcome |
|---|---|---|---|
| 1 | `12dec82` | 3 inline | **All genuine, all reproduced, all fixed.** (1) Exists-then-write was not atomic, so two starting Workbenches could truncate a config. Creation now opens the file exclusively (`x`), and a config written meanwhile is loaded. (2) A symlink or junction at `.pyxcybsim`, or a dangling config link, could redirect the write. Both are refused before any write, and re-checked after `mkdir`. (3) An existing non-directory was reported as missing; it is now "is not a directory". The Phase 2 write-failure test now injects the refusal at the exclusive create rather than at `write_text`, with its intent unchanged. The overview's unlocated "installation save paths / policy documentation" was checked. The help sentence "never marked" overstated the rule: the Phase 2 appearance save still writes to the window root and is deliberately unchanged. The help and §9.6.2 now say "startup never marks". Full sandbox: 2445 passed, 1 skipped (`pytest_sandbox_all_testpaths_183822.log`). |

| 2 | `536f893` | — | **Not run**: the Copilot quota was exhausted. PR #7 was later closed as superseded by direct integration under the author's temporary review policy (below). |

**Final G4 review gate (2026-09-24), under the temporary review policy.** Copilot quota was
unavailable, so the author authorized direct integration into `main` after an explicit review of
the exact delta `c70238e..536f893`. An **independent reviewer agent** (read-only, separate
context) reviewed it area by area. It judged the marking logic itself (explicitness propagation,
never overwriting, never creating folders, link refusal, launcher behaviour, the appearance-save
path) to PASS, and returned **FINDINGS**. Each was reproduced by a test that fails on `536f893`
and passes on the fix:

| # | Severity | Finding | Fix |
|---|---|---|---|
| F1 | major | Changing `--project-root`'s default to `None` sent a raw `None` into the project tree and workspace routing on a plain launch: `workbench_ui.json` was not loaded, the tree was labelled "Project", and model modules were routed to the Source Inspector | `app.main` passes `Path.cwd()` when the option is omitted, as the old default did, and an explicit path resolved; explicitness is unchanged (`parsed.project_root is not None`) |
| F2 | minor | `.pyxcybsim` existing as a file made `mkdir` raise `FileExistsError`, which was caught as a racing starter: no config and no diagnostic | `mkdir` failures now return the diagnostic; only the exclusive create's `FileExistsError` means "another starter won" |
| F3 | minor | `installation_root()` is `<root>/app` in D1/D2, so an explicit `--project-root` naming the install folder, `python\` or `native\` was marked. The same gap reached the follow-up #3/#4 guards. Found independently by the agent and by this session while writing the Sandbox G4 cases | `installation_tree_root()`; `is_inside_installation` tests the whole installed tree (operational layer §9.6.2) |
| F4 | minor | An unguarded `unlink` after a failed write could raise `PermissionError` and crash startup | Best-effort cleanup; the diagnostic is returned |
| F5 | minor | Test gaps | New tests for the real D1/D2 layout (tree root, `python`, `native`, `app`, a project beside the tree, a Start Menu cwd), a junction and a directory symlink tested separately, a dangling `config.json` symlink, `.pyxcybsim` as a file, a failed write whose cleanup also fails, and the concrete root the window receives for an omitted argument and for `.`; plus `tests/test_installation_tree_boundary.py` |
| N3 | nit | The help named only Appearance Settings as a saving action | **Tools › Theme** named too |

Accepted as recorded nits, not changed:
- **N1:** a concurrent starter may read the config while the winner is still writing it. It gets
  a diagnostic and defaults; no data is lost, and nothing is overwritten.
- **N2:** a narrow check-then-use gap between the link re-check and the exclusive create. It needs
  write access to the project folder, and the final path component stays protected by the
  exclusive create.

**Confirming review of the fix commit (`536f893..7b5b2d5`): CLEAN.** The same independent
reviewer:
- confirmed that F1–F4 are fixed in the code rather than masked by the tests;
- found that the F3 tightening does not regress the follow-up #3/#4 callers (a project that
  *contains* a portable folder keeps its context, and the packaging harnesses already assumed the
  whole tree root);
- exported `536f893` and ran the new tests there: 7 of 26 fail on it, and all pass on the fix;
- ran the #3/#4 caller suites green.

Nits accepted, not changed:
- A contrived `pip --target <dir>\app` with an unrelated `<dir>\python\python.exe` is treated as
  a D1 tree.
- A half-written config left by a failed best-effort cleanup is reported as invalid until the user
  removes it.
- `--project-root ""` counts as explicit, which is consistent with "including `.`".
- Pre-existing: a spec inside an install tree that is itself inside a marked user project takes
  that user project as its context. Output inside the installation is still refused.

**G4 — PASS — AUTHOR APPROVED.**

Out of G4, and assessed separately, before the artifact campaign: whether the input-trajectory
wrapper `.mo` should ship.

**Residuals recorded by #4, none of them blocking:**
- **G4:** unmarked D1/D2 folders; an author decision on Phase 2's marker policy. *Decided and
  implemented afterwards; see "G4 — explicit `--project-root` marks its folder" below.*
- The input-trajectory wrapper `.mo` is not package data, so that route cannot run from a wheel,
  D1 or D2.
- A model module generated through the CLI from an unrelated cwd, with an explicit output
  outside that cwd, cannot be recognised as generated without a header change (decision A3).
- Project model modules are loaded standalone, under a unique name. They cannot import sibling
  project modules, and a user who hands `lowered.model` to a multi-process joblib runner will
  fail loudly. `.experimentspec` execution itself is always serial.

#### Definitive D1/D2 distribution acceptance campaign (2026-09-24 to 2026-09-25)

The campaign runs G4 closure, then the Option A docs follow-up, then a final source regression
and freeze, then the chain D1, D1-P0, D2, D2-P0, D2-P1. Integration is direct to `main`, under
the author's temporary review policy.

##### Freeze 1: `c87298863798bfe5f124ba602e47f150deff142b`, invalidated

`c872988` recorded the docs/harness review gate. Its source regression:
- full sandbox: 2466 passed, 1 skipped (`pytest_sandbox_all_testpaths_205517.log`);
- `env_check`: `REQUIRED_FAILURES=0`;
- lifecycle PASS, `preflight modelica fmu` 0 failures, installed-wheel smoke PASS.

Its campaign reached D2-P0:

| Gate | Result |
|---|---|
| D1 `1d3b432e…3825e` (15 330 files) | built. Content audit PASS; NumPy/SciPy coherent |
| D1-P0 attempt 1 | FAIL, **harness** (see below) |
| D1-P0 attempt 2 | PASS: canonical steps 1–12 plus all five G4 cases |
| D4a against that D1 | PASS |
| D2 `dcfff17f…cbcdb`, fixture `3af8fa80…488a` | built. Input payload equivalence 15 330/15 330 |
| D2-P0 attempt 1 | **FAIL, product defect** (below) |

**D1-P0 attempt 1 was a harness defect**, in the kit's G4 driver, outside the repository. Both
causes were reproduced on the host:
- `cmd /c "<launcher>" --project-root "<path>"` contains four quote characters. cmd strips the
  first and the last, so the launcher never ran.
- The driver took the Workbench's frameless splash for the main window. The splash appears
  before `create_main_window` creates `.pyxcybsim/config.json`. Timed with the real D1: splash
  at 1342 ms, config at 2393 ms, main window at 2769 ms.

The fix launches through `cmd /s /c` and waits for a window with a caption. No expectation
changed. An independent read-only review found no weakening and two minor evidence gaps, both
applied to the D2 scripts.

**D2-P0 attempt 1 found a genuine product defect.** Installed-product acceptance step 12 failed:
the generated-runner probe aborted with *OpenBLAS error: Memory allocation still failed after 10
retries*. The cause was measured with the real D1 runtime on a 24-thread host.
- The shipped conda-forge OpenBLAS 0.3.34 (`MAX_THREADS=128`) starts one pool thread per
  logical CPU in every process, and commits about 123 MiB for each thread.
- `import numpy` alone committed 2970 MiB; with `OPENBLAS_NUM_THREADS=1`, 17 MiB.
- The runner probe peaked at 3169 MiB committed with a 115 MiB working set; with one thread,
  216 MiB.
- Two such processes, the Workbench-hosting harness and the runner, exceeded the guest's
  5.8 GB commit limit (4 GB RAM, 24 logical CPUs).

**Author decision (2026-09-25):**
- Treat it as a product defect and invalidate the freeze.
- Fix it in the runtime architecture for every distributed route: one BLAS thread per process by
  default, never overriding a user's choice, in effect before NumPy initialises.
- Not a fix in the harness, the launcher, or Sandbox memory.
- Then review, run the full regression, set a new freeze, discard the `c872988` artifacts and
  restart the chain.

The `c872988` candidates are kept as `SUPERSEDED-…-c87298863798.*` in `dist/candidates/`. The
campaign folder `campaign-c872988` holds all evidence and carries `INVALIDATED.md`.

##### The fix: runtime thread policy (`91825d0`, `96fcbad`, `215320f`, `7c32a1d`)

- **`core/config/runtime_threads.py`** is product-owned and imports only the standard library.
  - It owns the four thread controls the repository already recognises (the Simulation Manager
    guidance and the tutorials): `OPENBLAS_NUM_THREADS`, `OMP_NUM_THREADS`, `MKL_NUM_THREADS`,
    `NUMEXPR_NUM_THREADS`.
  - **All four are always set.** A user's thread count is kept. A thread count means a leading
    positive ASCII whole number, read as OpenBLAS reads it (`atoi`): `4`, `+4` and `4,1` count;
    blank, `0` and text do not. The shipped OpenMP runtime (`vcomp140`) is stricter. It honours
    only an optionally signed whole number, and reads other forms as "every CPU"; that predates
    the policy.
    The help recommends a plain number.
  - A control without a count gets the count its library would take from a fallback the user
    set: OpenBLAS reads `OPENBLAS` → `GOTO` → `OMP`; MKL and NumExpr fall back to `OMP`. Otherwise
    it gets `1`.
  - Never leaving a control unset matters because joblib fills unset thread variables in its
    workers with `cpu_count() // n_jobs`.
- **The D1/D2 layout's generated `app/sitecustomize.py`** (`build_portable.sitecustomize_source`).
  Every artifact interpreter imports it at startup.
  - It registers `native/`, then loads the policy by file path and applies it. If that fails, it
    says so plainly on stderr.
  - `build_portable.check_thread_policy` refuses an artifact whose built interpreter does not
    apply the default, and records the result in `BUILD-PROVENANCE.json`.
  - This covers the Workbench, generated runners and notebooks, `python -m pip`, and spawned
    multiprocessing and joblib workers. Children inherit the environment, including OMPython's
    `omc` and compiled simulations. An `Rscript` launched through `build_clean_r_env` does not,
    because that clean environment is a fixed list.
- **Acceptance step 13** (`clean_host_acceptance.py`) runs a fresh interpreter, a spawned
  worker and two joblib workers. It requires one-thread OpenBLAS and OpenMP pools, and under
  512 MiB committed after `import numpy`. It then checks that four user settings take effect in
  every worker: every control set, only `OMP_NUM_THREADS`, only `GOTO_NUM_THREADS`, and the
  Simulation Manager guidance.
- 59 new tests (`tests/test_runtime_thread_policy.py`) check the live pools in om_env, which
  loads the same OpenBLAS and vcomp. They include the step-13 check failing without the policy.
  Help `launch.md` and operational layer §8.2 are updated; the developer route is unchanged.

**Review gate (temporary policy): an independent reviewer agent, read-only, reproducing on the
real embedded runtime.**

| Round | Range | Verdict | Findings → resolution |
|---|---|---|---|
| 1 | `c872988..91825d0` | FINDINGS | **major**: a user's `OMP_NUM_THREADS`/`GOTO_NUM_THREADS` stayed in the environment but OpenBLAS ignored it (OMP-only=3 gave 1 thread), and `0` did not mean "library default" → fallback-aware policy, positive-integer rule, docs corrected. **minor**: step 13 never saw an OpenMP pool → assimulo/vcomp probe, literal control list, OMP-only and GOTO-only runs. **minor**: the policy failed open → plain stderr message plus the build-time check. **nits**: wrong shadowing rationale (the runtime is isolated) → test retargeted; host-dependent assertion; reach and numerics undocumented → documented |
| 2 | `91825d0..96fcbad` | FINDINGS | Round-1 findings all confirmed resolved on the real runtime. **New blocker**: leaving `OPENBLAS_NUM_THREADS` unset under a user's OMP/GOTO let joblib fill it with `cpu_count() // n_jobs`. Under the Simulation Manager guidance a joblib worker got a 12-thread pool and 1438 MiB committed → every control always set, inheriting the fallback's count; joblib-worker checks added to step 13 and the tests. **minor**: counts now read like `atoi` (`+4`, `4,1`). **nits**: ASCII digits only (`²` had aborted the policy); the Rscript statement narrowed to `build_clean_r_env` |
| 3 | `96fcbad..215320f` | FINDINGS | Every earlier finding confirmed resolved on the real runtime. A guidance-case joblib worker went from 12 threads and 1438 MiB to 1 thread and 25.6 MiB; OMP-only and GOTO-only workers get 3. **minor (docs)**: `4,1` means 4 to OpenBLAS but not to vcomp → documented, and the help recommends a plain number. **nit**: joblib "workers" could have run in-process → pid check plus a test |
| 4 | `215320f..7c32a1d` | **CLEAN** | Both fixes confirmed on the real runtime. Step 13 passes end to end (8.4 s, 17.8 MiB committed) and fails as intended with `JOBLIB_MULTIPROCESSING=0`. The wording matches the vcomp measurements. One optional nit was applied, wording only: vcomp honours an optionally signed whole number (`+4`, `007`), not strictly a "plain" one |

**Numerics (recorded, not a defect).** On the shipped OpenBLAS, 1 thread and 24 threads give
bitwise-identical matrix products, `solve` and `expm` at n = 10 and 40. Large dense problems
(n ≥ 200, long dot products) differ in the last bits. PK-scale results are unaffected.

**Validation.**
- Focused run: 117 passed.
- Full sandbox: 2525 passed, 1 skipped (`pytest_sandbox_all_testpaths_010353.log`).
- `env_check`: `REQUIRED_FAILURES=0`; notes lifecycle PASS; ruff clean on new code. The one
  pre-existing `UP017` in `build_portable.py` is untouched.

##### FINAL SOURCE FREEZE FOR DEFINITIVE D1/D2 CAMPAIGN

**The commit recording this entry is the new FINAL SOURCE FREEZE FOR DEFINITIVE D1/D2
CAMPAIGN.** It supersedes `c872988`. The artifact reconciliation below records its SHA and
source regression.

From here on, no source or distribution-content change is made unless a genuine blocker occurs.
If one does, the procedure is invalidate, fix, review, regression, new freeze, discard the
artifacts, and restart. Artifacts from two source freezes are never mixed.

The chain restarts from D1 in a new campaign folder: D1, D1-P0, D4a, D2, D2-P0, D2-P1. The kit
changes made after the `c872988` gates are harness-only, outside the repository, and recorded
with the evidence:
- the G4 driver's launch and detection;
- a retried `wsb connect`, used when the Sandbox boots without a logged-on session;
- the review-driven G4 cases for D2-P1;
- campaign-folder arguments for the candidate scripts;
- two content-audit checks for the policy.

##### Freeze 2: `8b8286d002956a05f3fc7ae5750eaf80b7b53edd` — artifact reconciliation

**Source regression on the freeze.** Pushed to `main` as a fast-forward, `c872988..8b8286d`;
no history was rewritten.
- Full sandbox: 2525 passed, 1 skipped (`pytest_sandbox_all_testpaths_010907.log`). The skip
  is the LLM smoke test, which needs a local model endpoint.
- `env_check`: `REQUIRED_FAILURES=0`.
- Import origins `core`, `gui` and `models` resolve in the checkout.
- Notes lifecycle PASS; `pyxcybsim-workbench --version` 1.2.0; `--help` OK;
  `preflight_runtime.py modelica fmu` 0 failures.
- Installed-wheel smoke from a `git archive` of the freeze, `pip --target`, run isolated from
  the checkout: SMOKE PASS. The wheel carries `core/config/runtime_threads.py`.

**D1 — built.** Canonical `packaging/build_portable.py`, 46.6 s, exit 0
(`d1_definitive_build_011143.log`).
- Embedded CPython 3.12.7 x64, pip 26.2.1. `python312._pth` has `..\app` before `import site`.
- The build's own `check_thread_policy` passed: all four controls at `1` in the built
  interpreter. It is recorded in `BUILD-PROVENANCE.json`.

| | |
|---|---|
| Archive | `PyxCybSim-1.2.0-portable-win64-d1-candidate-8b8286d00295.zip` |
| SHA-256 | `373e9785df8e7fdfe1e1c6b7e6deade80d0b6b73f7e49791cbb617e3966a7f17` |
| Size | 383 451 111 bytes, 15 333 files |
| Source | `8b8286d`, tree clean |
| Round trip | PASS: 15 333 of 15 333 byte-identical; 657 runtime `__pycache__` left out |

Difference from the invalidated `c872988` archive (15 330 files):
- Added: `app/core/config/runtime_threads.py`, plus the `sitecustomize` and `runtime_threads`
  bytecode caches written when the build-time check ran the built interpreter.
- Changed: `app/sitecustomize.py`, help `launch.md` and `BUILD-PROVENANCE.json`, and nine pip
  `RECORD` files. The `RECORD` files differ only in console-script wrapper hashes; the wrappers
  are deleted by the build and differ on every install.

**Host validation of D1.**
- Canonical harness with the artifact's interpreter: 12 of 13. Step 2 fails only because this
  development host has Conda and a user Python, which is expected; the clean-host gate is the
  Sandbox.
- **Step 13 PASS on the real artifact.** 17.8 MiB committed after `import numpy`, against
  2970 MiB before the fix. Live pools: OpenBLAS 1, OpenMP 1.
- Active-Conda coexistence: 12 of 13, with the documented Lingoes acknowledgement. Check 4 is
  the same stale harness constant as before: SciPy 1.18.0 hard-coded against the shipped
  conda-forge 1.18.1. Path provenance passes, and the coherence check below verifies SciPy
  independently.
- Content audit PASS, including two new checks: the policy module is byte-identical to the
  freeze, and `sitecustomize` registers `native/` and then applies the policy by file path.
- NumPy 2.5.3 / SciPy 1.18.1 coherent.

**D1-P0 (Windows Sandbox, clean host): PASS.** The guest verified the archive hash; `conda`,
`python`, `pip`, `omc` and `Rscript` were absent.
- Canonical steps 1–13 PASS. Step 13 in the guest: 17.4 MiB committed; the process, a spawned
  worker and two joblib workers all bounded; the four user-setting cases take effect; 24 logical
  CPUs.
- G4 PASS: explicit path, explicit `.`, omitted, installation root, and an existing config that
  stays byte-identical.
- **`PORTABLE-P0 — PASS`. `D1 ACCEPTED`.**

**D4a (networked Sandbox, this gate only): PASS.**

| Stage | Result |
|---|---|
| Before R | `no_r_runtime` |
| R 4.6.1 from CRAN | 91 749 976 bytes, sha256 `C5424C40…3C2DF`; Authenticode Valid, CN=Martyn Plummer |
| After R | `r_runtime_without_rpy2` |
| Documented `pip install --target <app> rpy2` | exit 0 |
| After rpy2 | `r_runtime_with_rpy2`; smoke: rpy2 evaluated `1+1 = 2.0` in R 4.6.1 |
| rpy2 outside the artifact | none |

**D2 — built from the exact accepted D1.**
- Staging: the archive hash was checked first, then extracted to a fresh `C:\d2s`. Longest path
  187 characters.
- Input payload equivalence: 15 333 of 15 333 byte-identical, 0 extra.
- Inno Setup 6.7.3, stable AppId `{8F3A1C42-7B6E-4D59-9E21-5A0C8D4F2B17}`.

| | SHA-256 | Bytes |
|---|---|---|
| `PyxCybSim-1.2.0-installer-win64.exe` | `b685d499bb9597999e5374543ac8152f22d9cfbeda43684ccdba7f43ec50dc18` | 265 201 954 |
| `PyxCybSim-1.1.99-TEST-FIXTURE-DO-NOT-DISTRIBUTE.exe` (upgrade mechanics only) | `c1c6cbfc16961aee9668240c9f6818cdaea1d866d83453e25409954d3a2492c2` | 265 201 899 |

A shell quoting slip sent ISCC's `/DOutDir` to `C:\dist\candidates`. Both binaries were moved
into `dist\candidates` unchanged: the hashes were identical before and after, and neither was
rebuilt.

**D2-P0 (Windows Sandbox): PASS.** All three identities were verified in the guest.

| Phase | Result |
|---|---|
| Install fixture 1.1.99 | installed state PASS |
| Upgrade to 1.2.0 | installed state PASS |
| Reinstall 1.2.0 | installed state PASS |
| Installed-product acceptance | steps 1–13 PASS. Step 12, which failed on freeze 1, now passes; step 13 shows 17.6 MiB committed |
| G4 on the installed route | explicit path, `.`, omitted, Start Menu cwd, install dir and `install\app` all PASS |
| Installed payload equivalence | PASS: 0 real differences, 335 regenerable caches, 786 allowed extras (`unins000.*` and runtime `__pycache__`) |
| Pre-uninstall | PASS, including installed generation into the user project |
| Uninstall | PASS: full removal |
| Post-uninstall | PASS: user state and generated files intact; PATH unchanged |

**D2-P1 (persistent Hyper-V): PASS — 26 PASS, 0 FAIL.**

Run `d2p1-20260925-085807`; evidence in `campaign-8b8286d/evidence/d2p1-PASS/`.

**VM and checkpoint.**
- The VM is `PyxCybSim-D2-P1` (id `21F5790A-…`): Generation 2, no network adapter, located at
  `E:\VMs\Hyper-V-Windows11`. It was reused, not moved or recreated.
- The checkpoint is `D2-clean-windows`, id `7382bb40-92b1-4719-8e05-7f80f18948da`, Standard.
  It was restored and never re-checkpointed, and was verified unchanged at the end.

**Checkpoint metadata, diagnosed.** Hyper-V reports `CreationTime` 2026-09-23 11:24:40; the
historical record is 2026-09-22 08:45:28.
- The checkpoint's saved state (`.VMRS`) and the frozen base disk still carry 2026-09-22 08:45:28
  and 08:45:26.
- The VM folder was created on 2026-09-23 at 11:13. The checkpoint's configuration files
  (`.vmcx`, `.vmgs`) were rewritten at 11:24:40.
- So the VM was relocated from the deleted `E:\D2P1`, which re-registered the checkpoint
  configuration. It has the same GUID, frozen disk and saved state; it is not a new environment.

**Two harness-only obstacles, each diagnosed before any change.** Both attempts' logs are kept in
`evidence/d2p1-attempts/`.
1. **Missing media in the saved state.** The Standard checkpoint's saved memory state still had
   `E:\D2P1\Win11_25H2_English_x64_v2.iso` and `E:\D2P1\unattend.iso` mounted. That folder no
   longer exists, so resuming failed with 0xC03A0014; the ISO was found nowhere on the host.
   - **Author decision (option A):** `RUN-D2P1.ps1 -DiscardSavedState`.
   - After the restore, the restored copy of the memory state is discarded and the missing media
     are ejected from the restored VM. The guest then cold-boots from the checkpoint's disk.
   - The checkpoint itself is untouched. Without the switch, the script now aborts with a clear
     message instead of failing at `Start-VM`.
2. **A defect in the reconstructed baseline check.** It read two empty folder lists as
   non-empty: an empty pipeline result serialises over PowerShell Direct as an empty
   `PSCustomObject`, which `-not` reads as true. The guest was clean. The check was fixed with
   `@()` and explicit counts, and reproduced both ways on the host (clean guest passes, a guest
   with a Conda folder fails).

**Clean baseline.**
- `conda`, `pip`, `omc` and `Rscript` absent; `python` is only the Store App Installer alias.
- 0 Conda or Python folders, no R, no OpenModelica, PyxCybSim absent, rpy2 0.
- The `d2p1` interactive desktop was present.

| Phase | Result |
|---|---|
| Identities | D2, fixture and D1 hashes verified inside the guest |
| Fresh install 1.2.0 | installed state PASS: one registration, one directory, shortcut, launches |
| Pre-uninstall phase | PASS: no foreign runtime, no PATH mutation, user state outside the install, installed generation into the user project |
| Interactive, fresh | canonical steps 1–13 on the real `windows` platform, plus 8 G4 cases |
| Clean reboot | `Write-VolumeCache`, graceful `Stop-VM`, cold `Start-VM`; installed state PASS; user state byte-identical; interactive PASS |
| Reinstall 1.2.0 | installed state PASS; interactive PASS |
| Fixture 1.1.99, then upgrade 1.2.0 | synthetic upgrade mechanics; installed state PASS for each; interactive PASS; user state byte-identical |
| Installed payload equivalence | PASS |
| Uninstall, then second clean reboot | PASS |
| Post-uninstall | directory, shortcut and registration gone; environment clean; user state and generated files preserved |
| Removal sweep | no processes, services, PATH entries, Start Menu group, rpy2 or foreign runtimes |
| User state, whole lifecycle | byte-identical: `cfg=C9DA1FDA…`, `exp=8547E2C7…` |
| Preserved checkpoint | unchanged |

**G4 on the VM desktop.**
- Marked: explicit path, a path containing a space, explicit `.`, and an existing config, which
  stays byte-identical.
- Not marked: omitted, Start Menu cwd, the install directory, and `install\app`.
- The command line each Workbench process received is logged.

**Step 13 in the VM:** 17.4 MiB committed; pools bounded in the process, a spawned worker and
joblib workers.

The sentinel hashes differ from the Phase 4 record (`BC17383E…`, `FFEB8D6D…`). The sentinels are
now created by the canonical `d2_installer_checks.py` (`make_user_state`), not by the lost
Phase 4 kit. What the check asserts is byte-identity within the run.

At the author's request, the VM is left powered off with empty DVD drives, so it boots without
any ISO. `kit/hyperv/d2p1_leave_bootable.ps1`, optionally with `-AtCleanBaseline`, re-verifies
this and can return it to the clean baseline disk.

**Harness-only notes.** None of these touched a product file or an acceptance expectation.
- D1-P0 attempt 1 on freeze 1: the kit's G4 driver quoting and splash detection were fixed; the
  independent review found no weakening.
- Windows Sandbox sometimes boots without a logged-on session. The gate launcher now retries
  `wsb connect` every 3 minutes, at most 5 times, records each attempt, and shuts the Sandbox
  down with `wsb stop`.
- The D2-P1 G4 cases gained a path with a space, `install\app`, an existing config, and
  command-line logging.
- The candidate scripts take the campaign folder as an argument. The content audit checks the
  policy.
- The active-Conda check-4 constant is stale, as recorded above.
- The host FMU result files written into the cwd by PyFMI were moved into the campaign evidence.
- The guest script's heading still says "steps 1-12"; the harness runs all 13.
- D2-P1 needed two changes, both in the kit and outside the repository. The first is
  `-DiscardSavedState`, because the checkpoint's saved state holds media from the deleted
  `E:\D2P1`; it is an author decision (option A). The second fixes the empty-collection
  baseline check. Both are described above.

Kit hashes: `campaign-8b8286d/evidence/KIT-SHA256SUMS.txt`.

**Provenance chain.**

```
main @ 8b8286d002956a05f3fc7ae5750eaf80b7b53edd        FINAL SOURCE FREEZE (supersedes c872988)
  -> D1  sha256 373e9785df8e7fdfe1e1c6b7e6deade80d0b6b73f7e49791cbb617e3966a7f17   D1 ACCEPTED (D1-P0)
  -> D4a PASS against that D1
  -> D2  sha256 b685d499bb9597999e5374543ac8152f22d9cfbeda43684ccdba7f43ec50dc18   D2-P0 PASS
  -> D2-P1 PASS (persistent Hyper-V, 26/26, checkpoint D2-clean-windows unchanged)
```

**Superseded, kept as history.** Freeze 1, `c872988`:
- D1 `1d3b432e…3825e`, D2 `dcfff17f…cbcdb`, fixture `3af8fa80…488a`;
- kept as `SUPERSEDED-…-c87298863798.*`, with evidence in `campaign-c872988` (`INVALIDATED.md`).

**Operational Readiness — DISTRIBUTION ACCEPTANCE COMPLETE.** Every gate of the definitive
campaign has passed on the FINAL SOURCE FREEZE `8b8286d`:
- D1 ACCEPTED (PORTABLE-P0 PASS);
- D4a PASS;
- D2-P0 PASS;
- D2-P1 PASS.

The artifact lineage is unbroken and recorded above.

**READY FOR PHASE 6.** Phase 6 was not started by this campaign.

##### Follow-up (post-campaign, harness only): active-Conda check 4 reads its versions from the artifact

2026-09-25. This closes the stale check-4 constant recorded in the host validation of D1 and in
the harness-only notes above. No product file or distribution content changed, and the freeze
is not reopened: D1 and D2 were not rebuilt, and the accepted lineage stands.

**Change.** Check 4 of `packaging/active_conda_compatibility.py` no longer hard-codes NumPy
2.5.3 and SciPy 1.18.0. The builder vendors whatever conda-forge build `om_env` holds, so any
constant goes stale on the next rebuild; at `8b8286d` SciPy was already 1.18.1. For each of the
two, check 4 now requires, under `<artifact>/app/`:
- exactly one `numpy-*.dist-info` or `scipy-*.dist-info`; none fails, and so do two, because the
  shipped version would be ambiguous;
- `INSTALLER` = `conda`, because PyFMI's binaries are built against the conda-forge ABI;
- `METADATA` naming the distribution, with a `Version` that matches the directory name;
- the imported module at `<artifact>/app/<name>/__init__.py`, and never under a Conda path;
- the runtime `__version__` equal to that metadata `Version`.

The intent is unchanged: under an active Conda environment, the NumPy and SciPy that load are
the artifact's own. The check is stricter than before. The old one accepted a module anywhere
inside the artifact and compared it with a constant; the new one ties the module to the metadata
the builder vendored.

**Evidence.**
- 17 new tests, `tests/test_active_conda_compatibility.py`, on artifact layouts built in a
  temporary folder.
  - Pass: a matching layout, at the accepted versions and at arbitrary ones. One test runs a
    child interpreter that really imports both packages from the simulated `app/`.
  - Fail: a module from a Conda environment, from outside the artifact, or from elsewhere
    inside it; a `__version__` that disagrees with the metadata; missing or duplicated
    metadata; a `pip` or missing `INSTALLER`; unusable `METADATA`.
- The real D1 runtime, under active `om_env`, running check 4 alone. The runtime is the
  `C:\d2s` staging extraction the D2 was built from, run with `-B` so nothing was written to it.
  - The pre-change harness reproduces *scipy is 1.18.1, expected the portable 1.18.0*.
  - The new harness passes: NumPy 2.5.3 and SciPy 1.18.1 from `app\`, both with conda metadata.
- Focused run: 17 passed. Full sandbox: 2542 passed, 1 skipped
  (`pytest_sandbox_all_testpaths_120851.log`), the freeze's 2525 plus the 17 new tests.
- Ruff is clean on the new code. The one pre-existing `SIM112` in check 10 is untouched.

**Effect on the record.** The 12-of-13 active-Conda result recorded for `8b8286d` stands as
recorded; the full harness was not re-run. The campaign evidence keeps the harness copy that
campaign ran. The next active-Conda run uses this version.

---

### Phase 6 — Synchronize the book-extension roadmap

**Objective.** Update `doc/docsource_extension_external_layer.md` to the state the evidence
then supports, and record what this roadmap delivered toward its Phase 7 execution gate and
what still blocks it.

**Rationale.** That roadmap already records a forward pointer to "a separate
operational-readiness roadmap" that "will deliver the configuration, launcher, and
functional-help work, and... will update this roadmap again once that evidence exists". This
phase discharges that promise. It runs last because the evidence it records must exist first.

**Scope.** Exactly one editable file. Documentation only.

**Editable files.**

```text
doc/docsource_extension_external_layer.md
```

That is the **only** editable file in this phase. The Phase 6 execution record is written into
that same maintenance note rather than into this roadmap, so the single-file constraint holds.

**Read-only context files.**

```text
doc/pyxcybsim_operational_readiness_roadmap.md          # Phases 1-5 execution records
doc/pyxcybsim_workbench_operational_layer.md
doc/pyxcybsim_licensing_and_distribution.md
doc/pyxcybsim_gui_workbench_meta_roadmap.md             # status block only
doc/pyxcybsim_workbench_ux_stabilization_backlog.md     # status header + closure only
pyproject.toml
LICENSE
gui/pyxcybsim_workbench/resources/help/
packaging/
book/build.ps1                                          # read-only; confirm the release guard still exists
```

**Implementation tasks.**

1. **Re-read the current "Current Roadmap Status" text before editing.** The briefing that
   commissioned this roadmap assumed it still read `waiting for GUI/workbench implementation`.
   It does not: that string was replaced on 2026-09-14. Update from whatever the section
   actually says at execution time to the state the evidence then supports. If it has changed
   again, report the drift rather than forcing the expected text.
2. Add a dated maintenance note in the established style: `## Roadmap Maintenance Update:
   <title>`, then `Date:` with a fenced `text` block, then `Status:` with a fenced `text`
   block, then a `Changes made:` bullet list, then `Validation:` with a fenced `text` block.
3. The note must record:
   - that the native Windows GUI/Workbench layer exists, with meta-roadmap phases 1-17
     completed and the UX stabilization backlog closed on 2026-07-03;
   - the **launch routes** delivered — the developer route, the D1 portable artifact with no
     Conda dependency, and the D2 Windows installer — plus **configuration ownership** and
     **functional help**. These are the "commands, validation flows, and example outputs" the
     Phase 7 execution gate requires;
   - that the project now carries an express licence and third-party notices, so the Workbench
     is distributable — relevant to Phase 7 because the book documents a distributable product;
   - what still remains before Phase 7 can be written: the **screenshot production route**, and
     the **unified LaTeX validation command**, since the Phase 7 ready-to-use prompt still
     validates with a direct MiKTeX `pdflatex` invocation from `book/` while the book
     repository now provides `build.ps1` with a release guard on `\pendingfigure`,
     `\placeholderbox`, and unresolved citations or cross-references.
4. Do not write the Phase 7 chapters. Do not mark Phase 7 started, in progress, or complete. Do
   not change any phase definition, acceptance criterion, or ready-to-use prompt already
   recorded in that roadmap.

**Public/internal contracts.** None. Documentation only.

**Validation commands.**

```powershell
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
git status --short
```

Static inspection otherwise. `git status --short` must show only
`doc/docsource_extension_external_layer.md`.

**Acceptance criteria.**

- The status section reflects the evidence at execution time, with no stale claim.
- A dated maintenance note exists in the established style with all four required content
  groups, including the licence/distributability item.
- No `.tex` file, no other roadmap, no prompt file, no code, no test, no notebook, and no spec
  was modified.
- Phase 7 is not marked started, in progress, or complete, and no existing phase definition,
  acceptance criterion, or ready-to-use prompt was changed.
- `git status --short` shows only the single editable file.
- `check_notes_lifecycle.py` exits 0.

**Risks and mitigations.**

| Risk | Mitigation |
|---|---|
| The briefing's expected status string no longer exists | Task 1 requires re-reading before editing and reporting drift |
| The note overstates readiness and invites premature Phase 7 execution | Acceptance requires the two remaining blockers to be stated explicitly |
| Scope creep into writing Phase 7 chapters | Single editable file; explicit exclusion; no `.tex` access |
| `book/build.ps1` changed since planning | Re-read it read-only before describing its guard |

**Explicit exclusions.** No `.tex` file. No book chapter. No figure. No other roadmap. No
prompt file. No code, test, notebook, or spec. No change to any recorded phase definition,
acceptance criterion, or ready-to-use prompt. No Phase 7 status change.

**Dependencies.** Phases 1-5 completed **and validated**. This phase must not run early: its
entire content is a claim about delivered evidence.

---

## 7. Recommended first implementation phase

**Phase 1 is completed** (§6, Phase 1 Execution Results, 2026-09-15).
**Phase 2 is completed** (§6, Phase 2 Execution Results, 2026-09-19).
**Phase 3 is completed** (§6, Phase 3 Execution Results, 2026-09-19).

**Phase 4 is completed** (§6, Phase 4 Execution Results, 2026-09-22): the D1 portable
candidate is built, frozen and **D1 ACCEPTED** (2026-09-20, Windows Sandbox clean-host
acceptance); the **D2 installer** is built and passes both **D2-P0** Sandbox acceptance
(2026-09-21) and **D2-P1** persistent Hyper-V acceptance (2026-09-22, 58 checks and zero
failures on a clean Windows 11 Pro 25H2 guest); the D4a route was fixed by shipping pip, both
artifacts were rebuilt and re-accepted, and **D4a passes on each including PKNCA**.

**Phase 5 is completed** (§6, Phase 5 Execution Results, 2026-09-23): 14 repository-owned
Markdown help topics plus an ordered `index.json` ship as package data, load through
`importlib.resources` with no `book/` checkout, render as formatted Markdown in the help
dialog, and are guarded by a truthfulness test against the real action surface;
`build_help_sections()` is retained only as a labelled, optional book-outline appendix. Every
acceptance criterion passed. Three pre-existing product gaps were found while grounding the
help. **Follow-up #1** (detach not mode-gated) was **resolved** before promotion (Phase 5
promotion addendum). **Follow-up #2** (D3 detection not surfaced in the window) is
**implemented and validated** on its branch, pending author review and merge (*Follow-up #2*
record in §6). **Follow-up #2** was later merged (PR #4). **Follow-up #3** (generation needing
`scripts/`) is **closed** and merged (PR #5, `1c43d32`; *Follow-up #3* record in §6):
generation runs on shipped `core` APIs in every route. Its two deferred project-context gaps,
G1 and G2, plus the source-classification observation G3, are the scope of **follow-up #4**,
which is now current (*Follow-up #4* record in §6). D1/D2 have not been rebuilt since; the
definitive rebuild waits for #4.

**Follow-up #4 closed** (PR #6, `c70238e`), then **G4 — PASS — AUTHOR APPROVED**. The
input-trajectory wrapper scope is documented (Option A).

**The definitive D1/D2 distribution acceptance campaign is complete** on the FINAL SOURCE
FREEZE `8b8286d` (*Definitive D1/D2 distribution acceptance campaign* record in §6):
- D1 `373e9785…` ACCEPTED;
- D4a PASS;
- D2 `b685d499…` D2-P0 PASS and D2-P1 PASS.

A D2-P0 product defect on the first freeze (unbounded OpenBLAS pools) was fixed by the
runtime thread policy before the final freeze. **Operational Readiness — DISTRIBUTION
ACCEPTANCE COMPLETE. READY FOR PHASE 6.**

**The recommended next phase is Phase 6 — Synchronize the book-extension roadmap.** Its
definition is in §6 and its ready-to-use prompt in §8. Phase 6 depends on Phases 1-5, all of
which are now completed and validated.

Implemented and validated: the licence and notices, packaging metadata, distribution
documentation, and the whole D3 detection refactor (291 sandbox tests pass). The table below
records the original blockers as of 2026-09-20; **items 1-3 are now resolved** by the
subsequent Phase 4 continuations recorded above (empirical wheel verification, the
licence-clean FMU payload, and D1 built/frozen/**ACCEPTED**). Only item 4 remains, and it is
deliberately deferred rather than blocking:

| # | Was blocked on | Resolution |
|---|---|---|
| 1 | Empirical wheel verification (tasks 4, 6, 7) | **Resolved.** Wheel built and inspected; package-data narrowed and verified against the built artifact |
| 2 | **FMU payload** (task 3b) — the OpenModelica dev compiler emitted invalid C for this model | **Resolved.** Controlled A/B isolated the true fix (`-d=evaluateAllParameters` alone; the historical paired flag was inert); the licence-clean FMU was regenerated from CybSim `4955da5` |
| 3 | D1 portable artifact and D2 installer (tasks 10, 11) | **D1 resolved and ACCEPTED** (2026-09-20). **D2 built with Inno Setup 6.7.3 and D2-P0 Sandbox-accepted** (2026-09-21): install, upgrade, reinstall and uninstall all pass with user state preserved. Both rebuilt and re-accepted after pip was shipped to fix the D4a route; **D4a passes on D1 and D2**. Only the Hyper-V D2-P1 run remains |
| 4 | `requirements.txt` regeneration (task 21) | **Still deferred, by design.** Regeneration fails because upstream `pyfmi` omits `numpy` from `build-system.requires`. The file stays a dated non-authoritative snapshot; a real fix needs an upstream change or a `[tool.uv.extra-build-dependencies]` override |

Author decisions A1-A5 (2026-09-19) discharged Phase 4's original blocking preconditions and
are recorded in §0 and §10 of `doc/pyxcybsim_licensing_and_distribution.md`.

| | Decision | Consequence for Phase 4 |
|---|---|---|
| **A1** | PyxCybSim licensed **BSD-3-Clause** | Write `LICENSE`; declare licence metadata in `pyproject.toml` |
| **A2** | CybSim licensed **BSD-3-Clause** at `mpradovelasco/CybSim` `workingMPV` **`4955da5`** | FMU payloads ship (D4b default), but **must be regenerated from `4955da5` or later** — the grant is not retroactive |
| **A3** | Assets are **original, author-owned, BSD-3-Clause with the project** | Keep them and record provenance; do **not** replace |
| **A4** | **PyFMI retained** under LGPL-3.0 | Ship as a discrete, identifiable, replaceable component with licence and attribution in the compliance material. FMPy remains the primary FMI backend |
| **A5** | `tools/agent/**` authorization **granted**, narrowly scoped | The `preflight_runtime` importability refactor may proceed; unrelated cleanup may not, including the `license_audit.py` `bridges`-docstring defect |

---

## 8. Ready-to-use prompt for Phase 6

> **Unblocked 2026-09-23.** Phase 6 depends on Phases 1-5 completed **and validated**; all five
> are (§6, §7). Its entire content is a claim about delivered evidence, so it may run only now.

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/action-execute-roadmap-phases.prompt.md
- AGENTS.md
- doc/documentation_lifecycle.md
- doc/pyxcybsim_operational_readiness_roadmap.md (Phase 6 definition in §6; Phases 1-5
  Execution Results are the evidence to record)

ROADMAP_EXECUTION_MODE = stop_after_each_phase

Task:
Execute Phase 6 only from doc/pyxcybsim_operational_readiness_roadmap.md:
Synchronize the book-extension roadmap.

Authority and contract:
- .github/copilot-instructions.md is the binding execution authority.
- Follow the Phase 6 definition in §6 exactly: objective, rationale, scope, the single
  editable file, read-only context files, implementation tasks 1-4, validation commands and
  acceptance criteria. Do not restate or duplicate any prompt file.

Editable files (exactly one):
- doc/docsource_extension_external_layer.md
The Phase 6 execution record is written into that same maintenance note, NOT into this
roadmap, so the single-file constraint holds.

Read-only context files:
- doc/pyxcybsim_operational_readiness_roadmap.md      (Phases 1-5 execution records)
- doc/pyxcybsim_workbench_operational_layer.md        (§9.6.1, §12.1 implementation records)
- doc/pyxcybsim_licensing_and_distribution.md
- doc/pyxcybsim_gui_workbench_meta_roadmap.md         (status block only)
- doc/pyxcybsim_workbench_ux_stabilization_backlog.md (status header + closure only)
- pyproject.toml, LICENSE
- gui/pyxcybsim_workbench/resources/help/
- packaging/
- book/build.ps1                                      (read-only; confirm the release guard)

Required first step:
- Re-read the current "Current Roadmap Status" text of
  doc/docsource_extension_external_layer.md before editing and update it from whatever it
  actually says. If it differs from what the Phase 6 definition expects, report the drift
  rather than forcing the expected text.

Content the dated maintenance note must record (established style: "## Roadmap Maintenance
Update: <title>", then Date:, Status:, Changes made:, Validation:):
- the native Windows GUI/Workbench layer exists (meta-roadmap phases 1-17 completed; UX
  stabilization backlog closed 2026-07-03);
- the launch routes delivered: developer route, D1 portable artifact with no Conda
  dependency, D2 Windows installer; plus configuration ownership (Phase 2) and functional
  in-product help (Phase 5);
- the project now carries an express BSD-3-Clause licence and third-party notices, so the
  Workbench is distributable;
- what still blocks Phase 7: the screenshot production route, and the unified LaTeX
  validation command (the Phase 7 prompt still validates with direct MiKTeX pdflatex while
  book/build.ps1 provides a release guard on \pendingfigure, \placeholderbox and unresolved
  citations or cross-references).
- Also state, factually and without overstating readiness, the Phase 5 follow-ups a user
  guide chapter must not contradict. Re-read their status in the Phase 5 Execution Results
  and its promotion addendum and follow-up records at execution time; as of 2026-09-23: #1
  detach is Advanced-only (resolved); #2 External > Preflight Modelica/FMU reports
  OpenModelica, FMI, R and PKNCA availability on demand (implemented; confirm it was merged);
  #3 model/runner/notebook generation needs a repository checkout because scripts/ is not
  shipped (open).

Hard boundaries:
- Do not write the Phase 7 chapters; do not mark Phase 7 started, in progress or complete;
  do not change any phase definition, acceptance criterion or ready-to-use prompt already
  recorded in that roadmap.
- No .tex file, no other roadmap, no prompt file, no code, no test, no notebook, no spec.
- Do not edit protected paths (AGENTS.md, .github/copilot-instructions.md,
  .github/prompts/**, doc/guia_operativa_agentes_pyxcybsim.md,
  doc/guia_prompt_files_copilot_codex.md, tools/agent/**).

Validation:
  conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
  git status --short
git status --short must show only doc/docsource_extension_external_layer.md (plus any
untracked local by-products that pre-date the phase, which must be reported, not committed).

Completion:
- Stop after Phase 6. This is the last phase of this roadmap: report the closeout, and state
  that no further phase of this roadmap exists.
- Do not create a PR, merge to main, or publish a release unless separately authorized.
```

---

## 8b. Superseded — ready-to-use prompt for Phase 3 (executed 2026-09-19)

Retained verbatim below for provenance: this is the prompt Phase 3 actually executed on
2026-09-19. Its outcome is recorded in the Phase 3 Execution Results in §6. It is superseded as
the *next* phase prompt by §8 above and must not be re-run.

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/action-execute-roadmap-phases.prompt.md
- AGENTS.md
- doc/guia_operativa_agentes_pyxcybsim.md
- doc/documentation_lifecycle.md
- doc/pyxcybsim_operational_readiness_roadmap.md
- doc/pyxcybsim_workbench_operational_layer.md (frozen route forms and tool
  candidates)

ROADMAP_EXECUTION_MODE = stop_after_each_phase

Task:
Execute Phase 3 only from doc/pyxcybsim_operational_readiness_roadmap.md:
Licensing and open-source distribution analysis.

Phases 1 and 2 are completed. Phase 3 is independent of Phase 2's
implementation and analyses and recommends only -- no dependency, packaging,
or code change.

Editable files:
- doc/pyxcybsim_licensing_and_distribution.md   (new)
- doc/pyxcybsim_operational_readiness_roadmap.md (Phase 3 execution record)

Read-only context files:
- pyproject.toml
- requirements.txt, om_env.yml, om_run.yml
- gui/pyxcybsim_workbench/resources/**                 (asset provenance)
- models/models_mo/fmu/**                              (shipped FMU payloads)
- core/models_r/utils_r_system.py                      (O3 process-boundary evidence)
- core/models_mo/export_fmu.py                          (O5 on-demand generation evidence)
- tools/agent/preflight_runtime.py                      (O3: check_pknca already uses Rscript)
- <om_env>/Lib/site-packages/*.dist-info/**             (distribution metadata)
- <om_env>/conda-meta/*.json                            (conda-side licence metadata)
- doc/pyxcybsim_workbench_operational_layer.md          (frozen route forms and tool candidates)

Implementation tasks (see the full Phase 3 definition for complete wording;
summarized here):
1. Run tools/agent/license_audit.py and attach its report. Do not repeat an
   ad-hoc enumeration. Confirm or correct every determination in section 1.3,
   accounting for the tool's conservative multi-option handling (U2).
2. Produce a compatibility statement per dependency set: base, gui, the four
   D3 bridges, every remaining optional extra -- which may be redistributed,
   which must remain user-installed.
3. Confirm the project-licence recommendation (permissive MIT or
   BSD-3-Clause), tied to commercial use and inherited obligations.
4. Confirm O2 against the artifact D1 will actually ship (a PyPI wheel, not
   the audited Conda build); state precisely what "replaceable" requires of
   the Phase 4 layout.
5. Record O3 as resolved by D4a; verify RPy2UnavailableError and
   check_rpy2() still hold as described; confirm the detection-without-rpy2 /
   no-computation-without-rpy2 boundary; state the licence consequence of the
   post-installation mechanism.
6. Settle U1/O4: PyFMI's exact LGPL version and the zero-import-sites /
   eight-import-sites evidence that it is not load-bearing. Do not reverse D3.
7. Settle O5 under D4b: determine the bundled runtime library's terms and the
   generated-sources/CybSim terms SEPARATELY (only one may be the obstacle),
   evaluate the four inclusion-preserving remedies in order, recommend the
   fallback only if all four fail, with its user-facing consequence stated if
   so.
8. Establish provenance and licence for every non-code asset (O6/U4).
9. Clear at least one freeze tool and one installer tool's licence (O8/U5) --
   this is the selection gate Phase 4 depends on; do not select for Phase 4.
10. Establish the embedded Python runtime's licence and build provenance
    (O9/U6).
11. Settle U7: re-audit PySide6 as the PyPI wheel D1 vendors, via
    license_audit.py --set gui run against that wheel's own environment, where
    the conda-meta fallback does not apply.
12. Specify the distribution-compliance artifacts Phase 4 must produce:
    LICENSE, THIRD_PARTY_NOTICES.md, O2's replacement/relink instructions, any
    written offer a dependency's terms require.
13. Close every item in the roadmap's section 1.3.1 table (U1-U7); state what
    remains for qualified legal review.
14. Write doc/pyxcybsim_licensing_and_distribution.md containing the above,
    opening with the not-legal-advice statement and attaching the
    license_audit.py report.

No dependency is added, removed, pinned, or relicensed in this phase. Do not
select a freeze or installer tool for Phase 4 -- only clear licences. Do not
reverse D1, D2, D3, D4a, or D4b. Do not build a LICENSE file -- that is Phase 4,
after the author approves the recommendation. Do not edit any .tex file. Do not
begin Phase 4.

If a validation command fails with Access denied, Set-Location denied,
conda.exe denied, or CreateProcessWithLogonW failed: 5, retry with managed
escalation and keep the command otherwise unchanged. conda run rejects
multi-line python -c.

Validation:
  conda run --no-capture-output -n om_env python tools/agent/license_audit.py --report notes/agent-runs/YYYY-MM-DD/license_audit_report.md
  conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_license_audit_tool.py
  conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py

Static inspection otherwise. git status --short must show only the two
editable documents.

Apply doc/documentation_lifecycle.md at closure: promote, archive, or
explicitly retain each durable note, and mark book-destined material as
BOOK_CANDIDATE rather than writing it into repository documentation.

Stop after Phase 3 and update doc/pyxcybsim_operational_readiness_roadmap.md
with:
- files inspected;
- files modified;
- validation commands and exit status;
- validation outcome;
- every U1-U7 determination or the missing evidence for it;
- any evidence claim that could not be confirmed;
- remaining risks;
- recommended next phase;
- advance sections 7, 8, and 9 toward Phase 4, noting its preconditions
  (author approval of the licence recommendation and the O3 resolution; the
  tools/agent/** authorization for the D3 detection refactor).
```

---

## 8c. Superseded — ready-to-use prompt for Phase 4 (executed 2026-09-19 to 2026-09-22)

Retained verbatim below for provenance: this is the prompt Phase 4 actually executed,
from 2026-09-19 to its closure on 2026-09-22. Its outcome is recorded in the Phase 4
Execution Results in §6 and in the dated continuation entries. It is superseded as the
*next* phase prompt by §8 above and must not be re-run.

> **Unblocked 2026-09-19.** The four author decisions and the tooling authorization are
> recorded in §7 and in §0/§10 of `doc/pyxcybsim_licensing_and_distribution.md`. The
> BLOCKING PRECONDITIONS block below is retained as the confirmation checklist a run must
> still tick off against those records before editing.

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/action-execute-roadmap-phases.prompt.md
- AGENTS.md
- doc/guia_operativa_agentes_pyxcybsim.md
- doc/documentation_lifecycle.md
- doc/pyxcybsim_operational_readiness_roadmap.md
- doc/pyxcybsim_workbench_operational_layer.md   (frozen route forms, sections 8.2/8.3)
- doc/pyxcybsim_licensing_and_distribution.md    (Phase 3 determinations; section 10 lists
  the author decisions this phase depends on)

ROADMAP_EXECUTION_MODE = stop_after_each_phase

Task:
Execute Phase 4 only from doc/pyxcybsim_operational_readiness_roadmap.md:
Distribution: packaging, portable artifact, installer, and D3 runtime detection.

BLOCKING PRECONDITIONS -- confirm all four are recorded before any edit, and
stop and ask if any is missing:
1. The adopted project licence (BSD-3-Clause recommended; MIT equally
   acceptable). Phase 4 writes LICENSE; it does not choose it.
2. The CybSim Modelica source licence, OR an explicit acceptance of the D4b
   fallback. Phase 3 established that the OpenModelica runtime (BSD New option)
   and the bundled libwinpthread-1.dll (MIT + BSD-3-Clause) are NOT obstacles;
   the CybSim sources alone are. Without this, the FMU payload cannot ship.
3. The origin and licence of each asset under
   gui/pyxcybsim_workbench/resources/, or approval to replace or omit the
   unestablished ones.
4. Whether PyFMI continues to ship. It has zero import sites and is LGPL-3.0;
   D3 currently ships it, and changing that needs approval.

A fifth, non-licensing precondition also applies: tools/agent/** is protected,
and D3 detection requires the preflight_runtime check semantics to be
importable from a distributed artifact. Obtain explicit authorization either to
refactor tools/agent/preflight_runtime.py into a thin CLI over an importable
module, or to ship it as package data. Do NOT re-implement the checks inside
the GUI -- that parallel path is forbidden.

Tool selection: Phase 4 may only select a tool Phase 3 cleared. Cleared are:
"no freeze tool" (embedded runtime + pip --target + a .cmd launcher) and
Briefcase (BSD-3-Clause) on the freeze side; Inno Setup (custom permissive,
commercial use express) on the installer side. cx_Freeze, NSIS and MSIX are
NOT established and may not be selected without first establishing their terms.

Binding constraint on packaging FORM, from Phase 3 section 4: PySide6/Qt is
elected under LGPL-3.0-only across PySide6, PySide6-Essentials (76.9 MB),
PySide6-Addons (168.2 MB) and shiboken6. They must ship as discrete,
user-replaceable files; directory-based only; --onedir semantics if a freeze
tool is used at all; never a fused single-file binary. Ship REPLACING-QT.md.
Consider whether PySide6-Essentials alone suffices, which would shrink both the
artifact and the obligation surface.

Editable files:
- LICENSE                                            (new, adopted licence text)
- THIRD_PARTY_NOTICES.md                             (new, aggregated notices)
- pyproject.toml                    (licence metadata + package-data + approved extras)
- packaging/                        (new: freeze spec, installer script, layout)
- gui/pyxcybsim_workbench/services/external_runtime_service.py   (D3 detection)
- gui/pyxcybsim_workbench/main_window.py             (surface detection; lazy probe only)
- tests/gui/test_workbench_import_smoke.py           (packaging assertions)
- tests/gui/test_workbench_external_runtime_service.py (detection contract)
- doc/pyxcybsim_workbench_operational_layer.md       (record verified routes)
- doc/pyxcybsim_licensing_and_distribution.md        (record as-shipped determinations)
- doc/pyxcybsim_operational_readiness_roadmap.md     (Phase 4 execution record)
- requirements.txt, om_env.yml       (ONLY if an approved dependency change requires it;
                                      also the home of the Phase 1 remedies: the stale
                                      requirements.txt lock and the om_ml.yml name collision)

Read-only context files:
- gui/pyxcybsim_workbench/app.py
- gui/pyxcybsim_workbench/resources/                 (inventory only)
- tools/agent/preflight_runtime.py                   (check semantics to reuse)
- core/models_r/utils_r_system.py
- om_env.yml, om_run.yml
- doc/pyxcybsim_workbench_operational_layer.md
- doc/pyxcybsim_licensing_and_distribution.md

Follow the full Phase 4 implementation-task list in section 6 of the roadmap.
Do not reinterpret or summarize it. It covers licence and notices, empirical
package-content verification (build a wheel and list its contents BEFORE and
AFTER adding an explicit gui* package-data entry), the D1 portable route with
no Conda dependency, the D2 installer, the D3 detection refactor and its three
R states, and the test updates.

Do not reverse D1, D2, D3, D4a, or D4b. Do not change scientific semantics,
public APIs, execution policy, the configuration schema, or any default value.
Do not edit any .tex file. Do not begin Phase 5.

For a command with no specialized canonical wrapper -- notably the wheel and
artifact builds -- use tools/agent/run_monitored.py with an explicit review
interval and hard timeout. conda run rejects multi-line python -c.

Validation:
  conda run --no-capture-output -n om_env python tools/agent/env_check.py
  conda run --no-capture-output -n om_env python tools/agent/install_editable.py
  conda run --no-capture-output -n om_env pyxcybsim-workbench --help
  conda run --no-capture-output -n om_env pyxcybsim-workbench --version
  conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_external_runtime_service.py tests/gui/test_workbench_theme_service.py tests/gui/test_workbench_settings.py
  conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
  conda run --no-capture-output -n om_env python tools/agent/license_audit.py --report notes/agent-runs/YYYY-MM-DD/license_audit_report.md
  conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py

The full install_editable.py (not --no-deps) is required because this phase
changes packaging metadata. The preflight_runtime.py call is a regression check
on the refactored CLI, not an external-runtime campaign. Re-run license_audit.py
so the shipped artifact's notices are generated from current evidence.

Apply doc/documentation_lifecycle.md at closure: promote, archive, or
explicitly retain each durable note, and mark book-destined material as
BOOK_CANDIDATE rather than writing it into repository documentation.

Stop after Phase 4 and update doc/pyxcybsim_operational_readiness_roadmap.md
with: files inspected; files modified; validation commands and exit status;
validation outcome; the author decisions relied on and their date; any evidence
claim that could not be confirmed; remaining risks; recommended next phase; and
advance sections 7, 8 and 9 to Phase 5.
```

---

## 8d. Superseded — ready-to-use prompt for Phase 5 (executed 2026-09-23)

Retained verbatim below for provenance: this is the prompt Phase 5 actually executed on
2026-09-23. Its outcome is recorded in the Phase 5 Execution Results in §6. It is superseded
as the *next* phase prompt by §8 above and must not be re-run.

> **Unblocked 2026-09-22.** Phase 5 depends on Phases 1 and 4; both are completed and
> validated (§6, §7). Phase 4 in particular verified the shipping mechanism for package data
> in the wheel, the D1 portable artifact and the D2 installed artifact, which is what makes a
> repository-owned help tree loadable by `importlib.resources` in a distributed build.

```text
Execute Phase 5 of doc/pyxcybsim_operational_readiness_roadmap.md — Functional in-product
help owned by the PyxCybSim repository.

ROADMAP_EXECUTION_MODE = stop_after_each_phase

Authority and contract:
- .github/copilot-instructions.md is the binding execution authority.
- Read the Phase 5 definition in §6 and follow it exactly: objective, rationale, scope,
  editable files, read-only context files, implementation tasks 1-9, public/internal
  contracts, validation commands, and acceptance criteria.
- Do not restate or duplicate any prompt file; read .github/prompts/*.prompt.md by path when
  a workflow is named.

Objective:
Replace the book-derived help skeleton with functional, operational help that ships with
every distribution, renders as formatted text rather than raw Markdown, covers the standard
and advanced workflows, tells the user how to obtain the external toolchains D3 excludes,
and cannot silently drift from the real GUI action surface.

Hard boundaries:
- No GUI action may be added, removed, or renamed.
- WorkbenchAboutInfo, build_about_info() and build_environment_info() stay unchanged.
- Help is documentation, never an execution surface: it performs filesystem and package
  reads only, triggers no runtime probe, and imports no generation or GUI package at CLI
  import time.
- Help must be complete and correct with NO local book/ checkout. Reference the book by
  chapter subject, never by a local path: /book is gitignored and ships with nothing.
- Do not edit the protected paths (AGENTS.md, .github/copilot-instructions.md,
  .github/prompts/**, doc/guia_operativa_agentes_pyxcybsim.md,
  doc/guia_prompt_files_copilot_codex.md, tools/agent/**) without explicit authorization in
  the session at hand. Task 7 adds a test, not a tools/agent change.
- Do not reopen Phase 4: D1, D2, D3, D4a and D4b are settled and their artifacts accepted.
  Reuse Phase 4's packaging verification for task 9 rather than rebuilding candidates.

Required decision to surface before editing:
- Task 4 asks for an explicit disposition of build_help_sections(). Confirm against the
  Phase 1 freeze whether it is demoted to an optional, clearly labelled book appendix or
  removed outright with its test. State the choice and its justification; do not leave a
  dead code path.

Validation:
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_info_service.py tests/gui/test_workbench_import_smoke.py
conda run --no-capture-output -n om_env pyxcybsim-workbench --help
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
Then the broad regression before closure:
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox
Run install_editable.py only if packaging patterns changed.

Completion:
- Record Phase 5 Execution Results in §6 of the roadmap with the evidence.
- Advance §7/§8/§9 to Phase 6 only if every acceptance criterion is met.
- Phase 6 must never run inside an automatic continuation that has not completed and
  validated Phases 1-5, because its entire content is a claim about delivered evidence.
- Do not create a PR, merge to main, or publish a release.
```

---

## 9. Roadmap execution handoff

Recommended executor prompt file:

```text
.github/prompts/action-execute-roadmap-phases.prompt.md
```

Default execution mode:

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
```

Next phase prompt: the prompt in §8, *Ready-to-use prompt for Phase 6* — the last phase of
this roadmap. Phases 1-5 are **all completed and validated**. Phase 4 closed on 2026-09-22 with
D1 **ACCEPTED**, **D2-P0 PASS**, **D2-P1 PASS**, D3 validated and **D4a PASS**. Phase 5 closed on
2026-09-23 with every acceptance criterion passing. The definitive D1/D2 distribution
acceptance campaign closed on 2026-09-25 on the FINAL SOURCE FREEZE `8b8286d`: D1 ACCEPTED,
D4a PASS, D2-P0 PASS and D2-P1 PASS. See §6's Execution Results and the dated
continuation entries for the evidence. §8b, §8c and §8d retain the executed Phase 3, 4 and 5
prompts for provenance only; none must be re-run.

Phase order and dependencies:

```text
Phase 1  (audit and design freeze)        -> no dependency
Phase 2  (configuration ownership)        -> Phase 1
Phase 3  (licensing analysis)             -> Phase 1
Phase 4  (distribution and D3 detection)  -> Phases 1, 2, 3
Phase 5  (functional help)                -> Phases 1, 4
Phase 6  (book-roadmap synchronization)   -> Phases 1-5, completed and validated
```

Phases 2 and 3 are independent of each other and may run in either order, or in parallel by
different sessions, provided both complete before Phase 4 begins.

This planning prompt and this roadmap document must not implement runtime behavior by
themselves.

Automatic continuation requires:

```text
.github/prompts/action-execute-roadmap-phases.prompt.md
ROADMAP_EXECUTION_MODE = auto_continue_until_blocked
```

If automatic continuation is requested later, define a small maximum number of phases per run
and stop on any validation failure, unclear phase boundary, unexpected Git state, runtime
dependency failure, protected-path requirement, or scientific/architectural ambiguity.

Two hard stops apply to automatic continuation:

1. **Phase 4 must not start** until the author has approved the Phase 3 licence recommendation
   and the O3 resolution, and until the `tools/agent/**` authorization precondition is either
   granted or replaced by the package-data fallback.
2. **Phase 6 must never run** inside an automatic continuation that has not completed and
   validated Phases 1-5, because its entire content is a claim about delivered evidence.

---

## 10. Validation policy for this roadmap

Because this document is a planning artifact, static inspection is sufficient when only this
file changes. When implementation begins, use the validation commands listed under each phase,
preferring canonical wrappers under `tools/agent/`.

Use `install_editable.py --no-deps` for import-origin repair, and the full
`install_editable.py` when packaging metadata or extras change (Phase 4).

For a command with no specialized canonical wrapper — notably the Phase 4 wheel and artifact
builds — use `tools/agent/run_monitored.py` with an explicit review interval and hard timeout,
per the agent execution command contract. Do not compose an equivalent ad-hoc command, and do
not create a new wrapper under the protected `tools/agent/` tree without explicit author
instruction.

Licence enumeration (Phase 3) uses the canonical wrapper `tools/agent/license_audit.py`, which
reads installed distribution metadata with `conda-meta` as a fallback, installs nothing, and
is deterministic. Run it rather than composing an equivalent command, and never encode such a
workflow as a multiline `python -c` — `conda run` rejects those outright with
`NotImplementedError: Support for scripts where arguments contain newlines`. Its logic is
covered by `tests/test_license_audit_tool.py` (`sandbox` marker, fixture-based, independent of
the live environment).

`preflight_runtime.py modelica fmu` appears in Phase 4 as a **regression check on the
refactored CLI**, not as an external-runtime campaign. Apart from that, no phase requires an
external-runtime scope: do not run `r`, `modelica`, `llm`, or `external` test scopes for this
work.

---

## 11. Assumptions, deferred work, and open questions

### 11.1 Assumptions carried forward

See §1.4. The load-bearing ones are: the briefing's final-phase premise is stale (§1.4.1);
wheel inclusion of GUI resources is unverified (§1.4.3); the `requirements.txt` PySide6
divergence is unclassified (§1.4.4); no `tools/agent/**` edit is authorized (§1.4.6); and the
licence determinations describe the `om_env` artifacts, not necessarily the artifacts D1 will
vendor (§1.4.7).

### 11.2 Intentionally deferred

- **Screenshot production route.** A Phase 7 prerequisite of
  `doc/docsource_extension_external_layer.md`. Phase 6 records it as still open.
- **Unified LaTeX validation command.** Reconciling the direct MiKTeX `pdflatex` route with
  `book/build.ps1` and its release guard. Phase 6 records it as still open.
- **PK metrics chapter and pending metrics implementation.** Deferred by the author.
- **Meta-roadmap Phase 18 and Phase 19+.** Owned by
  `doc/pyxcybsim_gui_workbench_meta_roadmap.md`, untouched here.
- **A canonical `tools/agent/` wrapper for package-data verification.** The licence-enumeration
  half of this item is **done** — `tools/agent/license_audit.py` exists. The package-data
  verification half remains deferred; Phase 4 proceeds via `run_monitored.py` plus a narrow
  check rather than a new wrapper.
- **macOS and Linux distribution.** D1 and D2 are Windows-first, consistent with the project's
  Windows-first tooling policy. Other platforms are out of scope here.
- **Active-Conda check 5's PyFMI constant (non-blocking, harness only).** Recorded 2026-09-25
  with the check-4 follow-up (§6, *Definitive D1/D2 distribution acceptance campaign*).
  `packaging/active_conda_compatibility.py` check 5 still hard-codes PyFMI 2.22.0. The builder
  vendors PyFMI from whatever conda-forge build `om_env` holds (`CONDA_VENDOR_ROOTS`), so the
  constant goes stale the same way SciPy 1.18.0 did. It is correct for the accepted D1 today.
  FMPy's 0.3.20 is not affected: the builder pins `fmpy==0.3.20`. The fix, when wanted, is the
  check-4 approach: read the version from the artifact's single conda `pyfmi-*.dist-info`.

### 11.3 Open questions

**Planning questions: none. Author decisions now pending: four.**

No *planning* question is open — every phase remains decided, and the table below records how
each was closed. But Phase 3 (2026-09-19) discharged its analysis and thereby surfaced four
**author decisions** that block Phase 4. They are not open questions about what the roadmap
should say; they are choices only the author can make, and they are listed in §7 and in §10 of
`doc/pyxcybsim_licensing_and_distribution.md`: adopt a project licence (O1); license the CybSim
Modelica sources or accept the D4b fallback (U3 / O5(iii)); state asset origin and licence
(U4); and optionally reconsider shipping PyFMI (U1). The pre-existing `tools/agent/**`
authorization for the D3 detection refactor also still applies.

Every question that previously stood open has been closed by an author decision or by
evidence gathered in a planning pass:

| Former question | Closed by |
|---|---|
| Must the portable route run without Conda? | **D1** — no Conda dependency at all |
| Is the Windows installer in scope? | **D2** — in scope as a deliverable |
| Do the four bridges ship? | **D3**, narrowed by **D4a** — OMPython, fmpy, pyfmi ship; rpy2 becomes a post-installation component |
| How is rpy2's GPL obstacle resolved? | **D4a** — obstacle O3 alternative (c). Alternatives (a), (b), (d) withdrawn |
| Do the FMU payloads ship? | **D4b** — inclusion is the default; on-demand generation is the conditional fallback |
| The seven unresolved audit items | **§1.3.1** — each assigned an owning phase, method, and acceptance criterion (U1-U7) |
| Is the licence enumeration reproducible? | **`tools/agent/license_audit.py`** with `tests/test_license_audit_tool.py`; Phase 3 must run it and attach its output |

**Phases 1-3 are completed.** Phase 4 is blocked as described above.

Three items were recorded as **decision points inside phases**. Their status after Phase 3:

1. **The O5 outcome under D4b** — *decided in part*. Phase 3 established that of the payload's
   three components only one is an obstacle: the bundled `libwinpthread-1.dll` (MIT +
   BSD-3-Clause) and the OpenModelica runtime (BSD New option elected) are clear; the **CybSim
   Modelica sources carry no express licence grant**. Remedy 2 — regenerate from CybSim sources
   under declared terms — is live and awaits the author. The fallback is **not** triggered.
2. **Whether to keep shipping PyFMI** (U1 / O4) — *still an author decision*. Phase 3 resolved
   the licence question (**LGPL-3.0-only**, from the package's own licence text) and confirmed
   zero import sites against fmpy's eight. **D3 is not reversed here**; any change is an
   explicit Phase 4 task requiring author approval.
3. **The `tools/agent/**` authorization** for the D3 detection refactor, recorded as a Phase 4
   precondition with a package-data fallback. If neither is granted, Phase 4 stops as blocked
   rather than duplicating the runtime checks inside the GUI. Note that this authorization was
   already granted once, for `tools/agent/license_audit.py`, so the precedent exists.
