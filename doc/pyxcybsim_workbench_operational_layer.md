# PyxCybSim Workbench Operational Layer

LLM provider configuration is available in **Assistant → Settings / workflows →
Manage LLM profiles**. The [bundled profile help](../gui/pyxcybsim_workbench/resources/help/assistant-profiles.md)
covers independent generation/embedding routes, explicit save/use/duplicate/delete,
inherited restrictions, credentials and deliberate tests. The GUI uses the shared
`ResolvedProfile`, `StateStore` conditional writes, capability and assistance/client
contracts. It does not import/export whole settings for ordinary edits.
Windows OS_STORE references use the native Credential Manager through `ctypes`;
other platforms fail closed without a plaintext fallback. No dependencies or
scientific contracts are changed. L7 retains installed help and D1/D2 acceptance.

**Status:** canonical. Design frozen by Phase 1 of
[`pyxcybsim_operational_readiness_roadmap.md`](pyxcybsim_operational_readiness_roadmap.md);
Phases 2-5 implement it. §9.6 is implemented (Phase 2, 2026-09-19, see §9.6.1); §10-§11 were
implemented by Phases 3-4 (see the roadmap's execution records); §12 is implemented (Phase 5,
2026-09-23, see §12.1).
**Date:** 2026-09-15. **Amended:** 2026-09-19 (Phase 2 implementation record, §9.6.1);
2026-09-23 (Phase 5 implementation record, §12.1).
**Scope:** the user-facing product operational surface — environment, install, launch,
distribution, local configuration, project-root resolution, output and log placement, runtime
detection, and in-product help.

This document records what exists and freezes what Phases 2-5 will build. It is a design
freeze, not an implementation record. Where it states a decision, that decision is binding on
later phases unless the author revises it.

---

## 1. Scope boundary

### 1.1 What this document owns

The **PyxCybSim Workbench operational layer**: how a user obtains, installs, launches,
configures, and gets help with the Workbench, and how the product tells them what external
tooling they still need.

### 1.2 Disambiguation from the CybSim operational layer

[`cysim_operational_layer_design.md`](cysim_operational_layer_design.md) already uses the term
"operational layer" for a **different subject**: the CybSim Modelica *source-validation* layer
(Track O — OpenModelica session handling, class and package validation wrappers, source
fingerprints). That document governs `tools/agent/cybsim_*.py` and the independent CybSim
repository.

The two do not overlap and must not be merged:

| | CybSim operational layer | Workbench operational layer (this document) |
|---|---|---|
| Subject | Validating CybSim Modelica **source** | Distributing and running the **Workbench product** |
| Governs | `tools/agent/cybsim_*.py`, CybSim repo access | Packaging, launch, config, help, runtime detection |
| Audience | Agents validating `.mo` sources | End users installing and running PyxCybSim |
| Document | `doc/cysim_operational_layer_design.md` | this file |

### 1.3 Disambiguation from the agent operational guide

[`guia_operativa_agentes_pyxcybsim.md`](guia_operativa_agentes_pyxcybsim.md) owns **agent and
validation operation**: which canonical wrapper an agent invokes, which marker scope to use,
how logs are written. This document owns the **product** surface. Where both mention the same
artifact — `tools/agent/env_check.py`, for instance — the guide says how an agent uses it and
this document says what it owns in the product's operational contract.

### 1.4 ChatGPT connection in the provisioned D1 Codex workspace

Choose **Continue with ChatGPT** to connect your account. The Codex workspace
shows the account, ChatGPT plan and available model. In **Session**, choose
**Authorize project for this session** to review the files and operations Codex can
use. Open **Details and privacy** to see the full project path, dependencies,
destination and Windows privacy conditions.

**ChatGPT connection duration** is available in **Session** and in the
Assistant's **Settings / workflows**. The default is four hours of inactivity,
adjustable in 30-minute steps. Typing or sending an instruction and using the
session controls restart the idle period. An active turn can finish before an
expired connection closes. You can change the duration while the turn is running.

**Keep me signed in** uses protected Windows storage to recover the account
after Workbench restarts, subject to continued access from ChatGPT. Workbench
closes its Codex and scientific worker processes when it shuts down. Approve
the project again when starting a new Workbench session. Selecting a finite
duration clears the saved renewable credential and keeps the current account
connection in memory.

Codex processes requests within the approved project scope automatically.
When it asks to append a note to `README.md`, the dialog shows the exact text,
the diff and the affected revision. Choose **Allow this change** or **Keep
read-only**. **Review each POST** is an optional diagnostic control in
**Details and privacy**.

**Disconnect Codex from this project** closes the agent and removes the project
permission. **Sign out of ChatGPT** also clears the account connection and
requests revocation from the provider. Use **Continue with ChatGPT** the next
time you open the provisioned workspace to connect an account again.

---

## 2. Operation ownership

Each operation has exactly one owner. This table is the authority; a later phase that needs a
new operation adds a row rather than overloading an existing owner.

| Operation | Owner |
|---|---|
| Environment creation (developer route) | `om_env.yml` (dev), `om_run.yml` (minimal runtime) |
| Environment verification | `tools/agent/env_check.py` |
| Editable install / import-origin repair | `tools/agent/install_editable.py` |
| External runtime availability (developer route) | `tools/agent/preflight_runtime.py` |
| External runtime availability (distributed routes) | packaged check semantics reused from the same contract — Phase 4 |
| Licence enumeration and third-party audit | `tools/agent/license_audit.py` |
| Test execution | `tools/agent/run_tests.py` |
| Notebook execution / inspection | `tools/agent/run_notebook.py`, `inspect_notebook.py` |
| Workbench launch (developer) | `pyproject.toml` console script → `gui/pyxcybsim_workbench/app.py:main` |
| Workbench launch (portable, D1) | self-contained directory with its own Python runtime |
| Workbench launch (installed, D2) | Windows installer + Start Menu shortcut |
| Launch convenience wrappers | **not retained** — see §8 |
| Workbench UI configuration | `.pyxcybsim/config.json` + `workbench_config_service.py` |
| Workbench tree/style configuration | `.pyxcybsim/workbench_ui.json` + `workbench_ui_config_service.py` |
| Project-root resolution | `app.py --project-root` (default cwd) + `find_project_root_for_config()` |
| Project that owns an `.experimentspec`; model-module and declared-path resolution (all routes) | `core/config/project_context.py` (the shared project-root criterion) + `core/scenarios/experiment_specs/model_resolution.py` — follow-up #4 |
| Agent/validation logs | `notes/agent-runs/YYYY-MM-DD/` |
| Workbench exports | `.pyxcybsim/workbench_exports/` |
| Model / runner / driver / notebook generation (all routes) | `core/models_py/specs/generation.py`, `core/scenarios/experiment_specs/scaffolds/` (shipped); `scripts/*.py` are thin developer CLIs over them — follow-up #3 |
| Functional usage help | `gui/pyxcybsim_workbench/resources/help/` (after Phase 5) |
| Project licence and third-party notices | `LICENSE`, `THIRD_PARTY_NOTICES.md` (after Phase 4) |
| Toolchain install instructions | distribution docs (primary, Phase 4); help references them (Phase 5) |
| Theory, contracts, derivations | the book — referenced, never duplicated |

---

## 3. Startup contract

```text
console script -> app.main() -> argparse -> run() -> QApplication -> splash -> main window
```

At no point may the Workbench execute a simulation, a notebook, an external runtime
(OpenModelica, FMU/FMPy, R/PKNCA), an LLM call, model generation, experiment generation, or
dataset/metric computation. Startup performs filesystem reads, JSON parsing, Qt widget
construction, and — after Phase 2 — at most one small JSON write of UI defaults.

**Verified as currently true.** `create_main_window` constructs widgets, splitters, docks,
actions and connections only. A search for `subprocess`, `Popen`, `QProcess`, `start_kernel`,
`requests.`, and `llm` in `main_window.py` returns no hits on the startup path.

**Lazy-probe amendment (D3).** The runtime detection Phase 4 adds must not violate this.
Detecting `omc` on PATH and querying `Rscript` for its version are *capability probes*, not
simulations, but they are subprocess calls. They must run **lazily and off the startup path** —
on demand, or asynchronously after the window is shown — never synchronously inside
`create_main_window`. Probe results are cached for the session and refreshed only on explicit
user request.

---

## 4. Optional-GUI boundary

The base package and every non-Qt service must remain importable without PySide6.
`pyxcybsim-workbench --help` and `--version` must work with no Qt installed and must not
import GUI or generation packages. Pinned by `tests/gui/test_workbench_import_smoke.py:203`,
`:217`, `:244`, `:281`, `:309`.

`app.py` already owns the user-facing failure: `MissingGuiRuntimeError` is raised at
`app.py:30-34` and converted to **exit code 2** at `app.py:109-111`.

**Licensing amendment.** Qt/PySide6 is LGPL-3.0-only in the audited build. In any distributed
artifact it must remain **separately replaceable**: shipped as discrete shared libraries the
end user can substitute, never fused into a single-file binary. This is a constraint on
packaging *form*, and it is why licensing (Phase 3) precedes packaging (Phase 4).

---

## 5. Output and log placement

| Artifact class | Location | Tracked? |
|---|---|---|
| Canonical wrapper logs | `notes/agent-runs/YYYY-MM-DD/` | no — `.gitignore:37` ignores `/notes/*` except `README.md` |
| Session handoffs | `notes/session-compress/` | no |
| Workbench UI configuration | `.pyxcybsim/config.json` | **currently yes — Phase 2 untracks it** |
| Workbench tree/style configuration | `.pyxcybsim/workbench_ui.json` | no (untracked, currently unignored) |
| Workbench exports | `.pyxcybsim/workbench_exports/` | no (untracked, currently unignored) |
| Generated experiment outputs | `experiments/generated_outputs` | no — `.gitignore:33` |
| Real-runtime driver default output | `<owning project>/experiments/generated_outputs/direct_om/<driver>/`; never under the installation (follow-up #4) | project-owned |
| Generated model module | next to its `.modelspec`, named from `MODEL` (unless an explicit output directory is given) | project-owned, versionable |
| Generated runner / external scaffold | next to its `.experimentspec`, as `<stem>.py` | project-owned, versionable |
| Generated real-runtime driver | next to its `.experimentspec` and scaffold, as `<stem>_real_demo.py` | project-owned, user-editable |
| Generated notebook | next to its runner, as `<stem>.ipynb` | project-owned, versionable |
| Source bundles | `artifacts/txt`, `artifacts/sources_bundles`, `artifacts/cybsim_sources_bundles` | no — `.gitignore:34-36` |
| FMU payloads | `models/models_mo/fmu/` | **yes** — shipped as package data; see §7.3 |
| LaTeX book | `book/` | no — `.gitignore:87`; absent from every clone and distribution |

The three `.pyxcybsim/` entries are all local user state. That `config.json` alone is tracked
while its two siblings are not is the inconsistency Phase 2 resolves (§9).

---

## 6. Environment matrix

| File | Declared name | Purpose | PySide6 |
|---|---|---|---|
| `om_env.yml` | `om_env` | Canonical **developer** environment: scientific stack, JupyterLab, R/rpy2, ruff/pytest, GUI | **yes** |
| `om_run.yml` | `om_run` | Minimal **production runtime**: numpy/scipy/pandas/pint/joblib/pydantic/rich, OMPython, fmpy | no |
| `om_ml.yml` | **`om_env`** | ML/LLM variant: adds scikit-learn, pytorch, torchvision, torchaudio, and LLM pip deps | no |
| [Archived `spyder_env.yml`](archive/spyder_env.yml) | `spyder_env` | Optional recipe for reproducing the historical Spyder IDE setup. Current development uses `om_env.yml`. | no |

**Per D1, none of these is required by the portable artifact.** They describe the developer
route only. The portable artifact carries its own Python runtime and its own site-packages.

> **Hazard — name collision.** `om_ml.yml` declares `name: om_env`, the same name as
> `om_env.yml`. Creating an environment from `om_ml.yml` therefore targets the canonical
> `om_env`, and because `om_ml.yml` contains **no PySide6**, doing so would produce an `om_env`
> in which the Workbench GUI cannot start — failing at `app.py:30-34` with exit code 2. This is
> recorded as an observed hazard, not fixed here: editing environment files is outside Phase 1's
> scope. **Phase 4 owns the remedy** (rename to `om_ml`, or document the collision explicitly),
> as an explicit task with its own acceptance criterion.

---

## 7. Observed inconsistencies and risks

### 7.1 `requirements.txt` versus the `all` extra — classified: **stale lock**

This is the historical Phase 1 comparison. For current dependency declarations,
see [`pyproject.toml`](../pyproject.toml) and [`om_env.yml`](../om_env.yml).
At the time, the aggregate `all` extra listed `PySide6>=6.6`, while the
[archived requirements snapshot](archive/requirements-2026-04-18.txt) contained
zero Qt-related lines across its 210 pinned entries. Its header records the
original command `uv pip compile pyproject.toml --extra all -o requirements.txt`.

Classification is settled by dates, not inference:

| File | Last commit | Date |
|---|---|---|
| `requirements.txt` | `a1d79c1` "Rename PKMetrics -> PyxCybSim and refactor package to core" | **2026-04-18** |
| `pyproject.toml` | `46f66d3` "Near completed refactoring for models organization." | 2026-07-07 |

The `gui` extra was introduced during the Workbench work in late June 2026, more than two
months **after** `requirements.txt` was last regenerated. The lock therefore predates the
extra it is supposed to cover.

**Verdict: stale lock.** Not a deliberate exclusion, and not a defect in `pyproject.toml`.
**Remedy, owned by Phase 4:** regenerate the lock, or demote it to a documented developer-route
snapshot with its generation date recorded. Not regenerated here — Phase 1 changes no
packaging artifact.

### 7.2 GUI resources may not reach a built wheel — **UNVERIFIED**

`gui/pyxcybsim_workbench/resources/` is tracked and holds `pyxcybsim.ico`,
`splash/CybManwithComputerSystems.png`, `splash/README.md`, `styles/dark.qss`,
`styles/light.qss`. But:

- `pyproject.toml:82-83` sets `include-package-data = true`;
- `pyproject.toml:89-98` declares `[tool.setuptools.package-data]` for **only**
  `models.models_py` and `models.models_mo` — there is **no `gui*` entry**;
- there is **no `MANIFEST.in`**;
- `setuptools_scm` is neither configured nor required.

Without a `MANIFEST.in` or an SCM plugin, `include-package-data` alone does not reliably carry
arbitrary data files into a wheel. Exclusion is therefore **likely but unproven**: no wheel was
built in this phase.

**Recorded as UNVERIFIED. Empirical verification is assigned to Phase 4**, which builds a wheel
and lists its contents before and after adding an explicit `gui*` package-data entry. This
matters beyond the icon: the Phase 5 help tree ships by the same mechanism.

### 7.3 FMU payloads ship with no declared licence

`[tool.setuptools.package-data]` ships `models.models_mo` payloads including `fmu/**/*.fmu`.
The tracked `Ryu2022` payload is a 2.7 MB archive of 280 entries containing compiled
`binaries/win64/*.dll`, a bundled `libwinpthread-1.dll`, and OpenModelica-generated `sources/*.c`
that include OSMC runtime headers — and **no licence, copying, or notice file anywhere inside**.

Per **D4b** these payloads **ship by default**; on-demand generation via
`core/models_mo/export_fmu.py` is a conditional fallback triggered only if Phase 3 cannot
satisfy the obligations. Phase 3 owns the determination (obstacle O5, unresolved item U3).

---

## 8. Route forms

D1 and D2 settle *whether* each route exists. This section settles *how*.

### 8.1 Developer route — exists today

`om_env` + editable install + console script:

```powershell
conda run --no-capture-output -n om_env python tools/agent/install_editable.py
conda run --no-capture-output -n om_env pyxcybsim-workbench
```

`app.py` already provides `--project-root`, `--no-splash`, `--version`, and exit code 2 when
PySide6 is missing. No change is needed for this route.

### 8.2 Portable route (D1) — no Conda dependency

**Frozen layout.** A directory the user copies and runs:

```text
PyxCybSim-Workbench-<version>-win64/
  python/                       embedded CPython runtime
  app/                          PyxCybSim packages + site-packages
    PySide6/  shiboken6/        discrete, replaceable Qt libraries
  PyxCybSim-Workbench.cmd       entry point -> python\python.exe -c "from gui.pyxcybsim_workbench.app import main; ..."
  LICENSE
  THIRD_PARTY_NOTICES.md
  INSTALL-TOOLCHAINS.md         OpenModelica and R instructions (D3)
  REPLACING-QT.md               LGPL replaceability instructions (O2)
```

**Python runtime source — candidates, not selected.** Licence and build provenance are
unresolved item U6 / obstacle O9, cleared by Phase 3 before Phase 4 selects:

1. the official CPython **Windows embeddable package**;
2. `python-build-standalone` redistributable builds;
3. a copied full CPython installation.

**How the `gui` extra is satisfied without Conda.** PySide6 is installed **from its PyPI wheel
into the artifact's own runtime**, not from the Conda channel:

```text
python\python.exe -m pip install --target app PySide6>=6.6
```

This is a material change of evidence base, not a packaging detail. The completed licence audit
covered the **Conda** build and could resolve it only through `conda-meta`, because
`PySide6-6.11.2.dist-info` carries no licence metadata at all. The wheel is a different artifact
with potentially different terms. **Unresolved item U7 requires Phase 3 to re-audit PySide6 as
the wheel actually vendored**, by running `tools/agent/license_audit.py --set gui` inside the D1
runtime, where the `conda-meta` fallback does not apply.

**LGPL replaceability shapes the layout (O2).** Qt and PySide6 remain **discrete files** the
user can substitute. Consequences, binding on Phase 4:

- directory-based distribution only; **no single-file fused binary**;
- if a freeze tool is used at all, `--onedir` semantics only, never `--onefile`;
- `REPLACING-QT.md` ships with the artifact and documents how to substitute the libraries.

**Freeze tooling — candidates, not selected** (licence cleared by Phase 3, obstacle O8 / U5):

1. **no freeze tool at all** — embedded runtime + `pip --target` + a `.cmd` launcher;
2. PyInstaller, `--onedir` only;
3. cx_Freeze;
4. Briefcase.

Candidate 1 is noted as **licence-minimising**: it introduces no additional tool whose terms
must be cleared, and it satisfies the LGPL replaceability constraint by construction. Phase 3
establishes the terms; Phase 4 selects. No selection is made here.

**Runtime startup and the native thread policy (implemented, 2026-09-25).** The embedded
runtime's `._pth` puts `app/` on `sys.path` and then enables `site`. `site` imports the generated
`app/sitecustomize.py` at the start of **every** interpreter of the artifact, before any product
or user code runs. That covers the Workbench launcher, generated runners and notebooks run with
the artifact's Python, `python -m pip`, and spawned multiprocessing or joblib workers. D2 installs
the same layout, so the same applies there. `sitecustomize.py` does two things:

1. It registers `native/` as a DLL directory.
2. It applies the product's thread policy, `core/config/runtime_threads.py`.
   - `OPENBLAS_NUM_THREADS`, `OMP_NUM_THREADS`, `MKL_NUM_THREADS` and `NUMEXPR_NUM_THREADS` are
     the controls the repository already recognises. All four are **always set**. A control the
     user set to a thread count keeps its value.
   - A thread count is read as OpenBLAS reads it (`atoi`): a leading positive ASCII whole
     number. To OpenBLAS, `4`, `+4` and `4,1` all mean 4. A blank value, `0`, a negative number,
     or text without a leading number counts as unset; OpenBLAS reads each as "not set" and would
     start one thread per CPU.
   - The user's own value is kept verbatim. The shipped MSVC OpenMP runtime (`vcomp140.dll`) is
     stricter than OpenBLAS: it honours only an optionally signed whole number (`4`, `+4`,
     `007`), and reads `4,1`, `2.5` or `" 4"` as "use every CPU". That was measured, and it
     predates the policy. The help therefore recommends a plain whole number.
   - A user's choice must take effect in the library, not merely survive in the environment.
     So a control without a count gets the count its library would have taken from a fallback
     the user set, in the library's own order: OpenBLAS reads `OPENBLAS_NUM_THREADS`, then
     `GOTO_NUM_THREADS`, then `OMP_NUM_THREADS`; MKL and NumExpr fall back to `OMP_NUM_THREADS`.
     Otherwise the control gets `1`.
   - A control is never left unset. joblib fills every thread variable it finds unset in its
     workers with `cpu_count() // n_jobs`, and OpenBLAS reads its own variable first. With
     `OMP_NUM_THREADS=1` alone (the Simulation Manager guidance), an unset
     `OPENBLAS_NUM_THREADS` gave a joblib worker a 12-thread pool and 1438 MiB committed on a
     24-thread host. That was measured during the fix review.
   - The policy runs before NumPy can load OpenBLAS, and before assimulo, PyFMI or FMPy load the
     shipped OpenMP runtime (`vcomp140.dll`). Each pool is sized once, bounded.
   - The module is loaded by file path, so startup runs that one standard-library file and never
     imports the product's `core` package. The embedded runtime is isolated: the script folder
     and the cwd are not on `sys.path`, so a user's `sitecustomize.py` cannot replace it.
   - If the policy cannot be applied, startup prints a plain message and carries on unbounded.
     `packaging/build_portable.py` refuses an artifact whose built interpreter does not apply it
     (`check_thread_policy`) and records the result in `BUILD-PROVENANCE.json`.

**Reach.** Every child process inherits the resulting environment, not only interpreters of the
artifact. That includes:
- spawned multiprocessing and joblib workers. joblib 1.6 keeps the values it finds set; it fills
  only unset ones.
- OpenModelica's `omc` and the compiled simulations. The shipped OMPython starts both with a copy
  of `os.environ`.
- external editors and their terminals.
- R reached through rpy2 in the same process, and the R detection probes.

The exception is an `Rscript` launched through `core/models_r/utils_r_system.build_clean_r_env`.
It deliberately passes only a fixed set of system variables, so that R keeps its own threading.

Without the policy, the shipped OpenBLAS (conda-forge 0.3.34, `MAX_THREADS=128`) starts one
thread per logical CPU in every process and commits about 123 MiB per thread at `import numpy`.
On a 24-thread machine that is about 2970 MiB per process, against 17 MiB with one thread. Two
such processes exhausted a clean 4 GB, 24-CPU guest in D2-P0 (2026-09-24).

PyxCybSim parallelises by process, so one BLAS thread per process is the conservative default.
The developer route is deliberately unchanged.

**Numerics.** The thread count can change the order of floating-point sums inside multithreaded
BLAS/LAPACK kernels.
- Measured on the shipped OpenBLAS: matrix products, `solve` and `expm` on 10×10 and 40×40
  matrices are bitwise identical with 1 and 24 threads.
- Large dense problems (n ≥ 200, long dot products) differ in the last bits.
- PK-scale problems are unaffected. For large dense problems, the distributed route (1 thread)
  and the developer route (unbounded) may differ at that level.

Acceptance step 13 of `packaging/clean_host_acceptance.py` proves:
- the default, and the committed-memory bound;
- a spawned worker and two joblib workers, bounded the same way;
- that a user's setting takes effect in the live OpenBLAS and OpenMP pools of every worker:
  every control set, only `OMP_NUM_THREADS`, only `GOTO_NUM_THREADS`, and the Simulation Manager
  guidance.

### 8.3 Installed route (D2) — Windows installer

**Frozen behavior.**

| Aspect | Decision | Rationale |
|---|---|---|
| Install scope | **Per-user by default**, to `%LOCALAPPDATA%\Programs\PyxCybSim Workbench`; per-machine optional | Avoids requiring admin rights for the common case |
| Payload | The D1 portable layout, unchanged | One artifact to build, test, and licence-clear |
| Start Menu | Shortcut to the same `.cmd`/executable entry point | Same launch path as D1, so one code path is tested |
| Upgrade | Updates a registered compatible installation in place; the incoming D1 inventory constrains the files allowed in that tree | Setup checks the installer generation and refuses incompatible trees before writing. Project and user state live outside the installation |
| Uninstall | Removes files owned by the installer and directories when empty | User-added files, user settings and external projects are preserved |
| External toolchains | Installs **neither** OpenModelica **nor** R (D3) | Toolchains are excluded from every distributed artifact |
| rpy2 | **Never auto-installed** (D4a) | It is GPL-2.0-or-later and not part of the shipped product |

**Installer tooling.** Inno Setup 6 builds D2 from the verified D1 archive.
For candidate preparation and clean-host acceptance see the
[Windows release procedure](operations/release_candidate_windows.md).

### 8.4 Launcher convenience wrappers — **decision: not retained**

The terminated stabilization backlog proposed `scripts/pyxcybsim-workbench.{ps1,bat}` at its
section 3 step 5, explicitly conditioned: *"Add optional repository-local launchers only if
useful after the installed command works."*

**They are not created.** Rationale:

- the need they addressed — launching without typing Python — is now fully served by D1 and D2,
  which are real distributed artifacts rather than developer conveniences;
- for the developer route the console script already exists, so a wrapper would add a second
  launch path that must be maintained and tested for no new capability;
- fewer launch paths means the one that ships is the one that gets exercised.

Should the author later want them, the backlog's binding constraint stands unchanged and is
restated here: they are **convenience only**, and must **not bypass `om_env`, must not mutate
environment state, and must not live under `tools/agent/`**. Under D1 they would belong to the
developer route only — the portable artifact has its own entry point and no Conda.

---

## 9. Frozen configuration decisions (Phase 2 implements)

### 9.1 Untracking strategy and its effect on existing clones

**Decision.** `git rm --cached .pyxcybsim/config.json`, leaving the working-tree file intact
and its content unchanged.

**Effect on existing clones, accepted and to be announced.** Removing a tracked file from the
index deletes it from other working trees on their next pull. The loss is bounded: it is UI
preference only, and the file is recreated with documented defaults at the next launch. **No
automatic migration** is attempted — a migration would be more machinery than the loss
justifies. Phase 2 announces this in the commit message and in this document's revision.

Evidence that the current state is machine-specific: the tracked file sets
`workbench.theme.name = "dark"` (`.pyxcybsim/config.json:7`), overriding the built-in default
`"light"` (`workbench_config_service.py:21`). One developer's preference currently ships to
every clone.

### 9.2 Wholesale versus per-file ignore — **wholesale**

**Decision.** A root-anchored `/.pyxcybsim/`.

**Rationale.** The directory already holds three distinct local artifacts — `config.json`,
`workbench_ui.json`, `workbench_exports/` — of which only one is tracked. Per-file rules would
silently fail to cover the fourth. If a future file must be tracked, it gets a deliberate
negation pattern at that time.

### 9.3 Template strategy — **no template file**

**Decision.** `DEFAULT_CONFIG_DATA` (`workbench_config_service.py:53-68`) remains the single
source of default truth. No `.pyxcybsim/config.template.json` and no packaged template.

**Rationale.** The project already carries two expressions of the defaults — `DEFAULT_CONFIG_DATA`
and the dataclass field defaults. A template would be a third, able to drift from both, and JSON
cannot carry the explanatory comments that would be its only advantage. The schema is documented
in the Phase 5 help instead.

**Constrained alternative if the author requires a shipped template:** generate
`gui/pyxcybsim_workbench/resources/config/default_config.json` **from** `DEFAULT_CONFIG_DATA` as
package data, plus a test asserting equality, so the third source cannot drift.

### 9.4 Precedence — two levels

```text
built-in defaults  <  user file (.pyxcybsim/config.json)
```

Every key is independently optional. A missing key takes its default; an invalid key takes its
default and appends a `diagnostics` entry.

### 9.5 Malformed or partial configuration — contract preserved unchanged

The existing diagnostics-and-fallback behavior is preserved exactly
(`workbench_config_service.py:142-166`): missing file, `OSError`, `JSONDecodeError`, and
non-object JSON each yield built-in defaults plus a `diagnostics` string. **The Workbench never
fails startup because of configuration content.** Phase 2 adds no new failure mode; it adds a
focused test for the write-refused case (`workbench_config_service.py:207-211`) if not already
covered.

### 9.6 First-run creation trigger — startup, guarded, and consolidated to one path

This is the decision the audit's evidence most changes, so it is stated in full.

**Current state — two indirect creation paths already exist:**

1. **Per-document.** `gui/pyxcybsim_workbench/widgets/source_editor.py:752` calls
   `ensure_workbench_config(project_root_for_config)` when a notebook editor is built, where
   `project_root_for_config = find_project_root_for_config(plan.path)` (`:751`) — resolved from
   **the notebook's own path**, not from the window's project root. It consumes only
   `workbench_config.notebook.cell_width_chars` (`:753`) and publishes
   `workbench_config_created_or_available` (`:756`).
2. **On save.** `save_workbench_theme_name()` and `save_workbench_appearance()` create the file
   implicitly, because `_read_json_object_for_update()` seeds a deep copy of
   `DEFAULT_CONFIG_DATA` when the path does not exist (`workbench_config_service.py:521-523`).

Startup itself calls only `load_workbench_config` (`main_window.py:29`, `:73-74`, `:84`).

**Two problems follow.** First, creation is a side effect of opening a notebook or changing a
theme rather than a deliberate first-run step. Second, and more seriously, path 1 resolves a
**different root** than the window uses: opening a notebook located outside the current project
can create a `.pyxcybsim/` directory in an unrelated ancestor of that notebook.

**Frozen decision.**

- **Exactly one creation trigger: startup.** `main_window.py:73-74` switches from
  `load_workbench_config` to `ensure_workbench_config`, using the window's resolved project root.
- **The creation is guarded.** Because `--project-root` defaults to `Path.cwd()`
  (`app.py:122`) — and under D2 a Start Menu shortcut supplies an arbitrary working directory —
  the file is created **only** when the resolved root is positively identifiable as a project
  root, reusing the existing criterion in `find_project_root_for_config()`
  (`workbench_config_service.py:346-354`): an existing `.pyxcybsim/config.json` or a
  `pyproject.toml`. When it is not identifiable, the Workbench falls back to
  `load_workbench_config`, starts normally on built-in defaults, and surfaces a diagnostic.
- **The per-document path becomes read-only.** `source_editor.py:752` switches to
  `load_workbench_config`. It needs only `notebook.cell_width_chars`, which built-in defaults
  supply, so it has no reason to create anything — and this removes the divergent-root
  scattering risk entirely. Phase 2 must also revisit the semantics of the
  `workbench_config_created_or_available` property it publishes at `:756`, which no longer
  describes a creation this path performs.
- **The implicit save-path creation is left alone.** Saving a preference is an explicit user
  act, and seeding defaults at that moment is correct behavior.

**Rationale.** One deliberate creation trigger, guarded by an existing and already-tested root
criterion, is easier to reason about than three incidental ones — and it is the only version of
the behavior that stays correct when the Workbench is launched from a shortcut rather than from
a project directory.

### 9.6.1 Implementation record (Phase 2, 2026-09-19)

The freeze above is now implemented as designed, with two clarifications worth recording for
later phases.

**The guard is a single-directory check, not an ancestor walk.** `ensure_workbench_config`
gained a new predicate, `_is_project_root_candidate(candidate)`, which is the exact per-directory
test `find_project_root_for_config` already applied while walking ancestors — extracted into
one named function so both use the identical criterion rather than a duplicated boolean
expression. The guard checks only the resolved root itself; it does not walk that root's
ancestors. This was a deliberate choice, confirmed correct during implementation: the test
suite's own `pytest --basetemp .pytest_tmp` places temporary test directories **inside this
repository's own checkout**, so a walking guard would have found this repository's real
`pyproject.toml` from almost any test fixture and "identified" directories that were never
meant to be identifiable. `find_project_root_for_config` itself keeps its walking behavior
unchanged — that is correct for its own purpose, locating the project that owns a given
document — but the startup guard answers a narrower question (is *this exact* directory a
project root) and must not conflate the two.

**`workbench_config_created_or_available` is renamed to `workbench_config_available`.**
Per the frozen decision, `source_editor.py:752` now calls `load_workbench_config` instead of
`ensure_workbench_config`, so that call site never creates anything. Keeping the old property
name while its meaning changed would have been a silent contract change: the property would
still report the same boolean, but its name would keep claiming a creation this path no longer
performs. The value expression is unchanged (`not workbench_config.diagnostics`); only the name
changed. Verified before renaming that no other production code or test reads the old name.

**Migration effect, as announced to users.** `.pyxcybsim/config.json` is untracked
(`git rm --cached`) with its working-tree content unchanged. On the next `git pull`, every
other existing clone loses its own tracked copy of this file — that copy carried only a UI
preference (`workbench.theme.name`), and the Workbench recreates it with built-in defaults the
next time it starts from an identifiable project root. No automatic migration is attempted; a
migration would be more machinery than a UI-preference reset justifies. This is announced in
the Phase 2 commit message and recorded here as the durable explanation for why the file
reappears with different content after an upgrade.

### 9.6.2 Refinement: an explicit `--project-root` marks its folder (follow-up #4, G4, 2026-09-24)

Author decision. This refines the frozen decision above; it does not replace it.

- **`--project-root` omitted.** Unchanged. The implicit cwd (a shortcut's working directory,
  or an unrelated prompt) is never marked. The config is created only at an already
  identifiable root.
- **`--project-root` supplied** (including `.`). That is explicit intent to make the existing
  folder a project, so startup creates `.pyxcybsim/config.json` there if it is absent.
- In every startup case:
  - an existing config is never overwritten; creation is exclusive (`open(mode="x")`), so a
    config written by a concurrently starting Workbench is loaded, not truncated;
  - a missing folder is never created, and an existing non-directory is reported as such;
  - a link (symlink or junction) at `.pyxcybsim` or at the config is refused before any write;
  - a folder inside the PyxCybSim installation (`is_inside_installation`) is never marked,
    whichever way it was chosen.
- The explicit save-path creation of §9.6 (saving appearance settings writes the window
  root's config) is unchanged.
- **The installation boundary is the whole installed tree** (`core.config.paths.installation_tree_root`).
  In D1/D2, `installation_root()` is `<root>/app` (the directory holding `core/`), but upgrades
  replace and uninstall removes all of `<root>`: the embedded `python/`, `native/`, the
  launcher and the install folder itself. `is_inside_installation` therefore tests against
  `<root>` when `<root>/python/python.exe` sits beside `app/`, and against `installation_root()`
  otherwise (a wheel in site-packages, a `pip --target` folder). This one definition serves
  every guard that uses it: G4 marking, the follow-up #3 default-output refusal and the
  follow-up #4 owning-project rule.
- **The window always receives a concrete folder.** With `--project-root` omitted, `app.main`
  passes `Path.cwd()`, as the pre-G4 default did. An explicit path is passed resolved.
  Explicitness is still only `parsed.project_root is not None`.
- Startup remains the single creation trigger: `ensure_workbench_config(..., explicit_project_root=...)`
  from `create_main_window`.
- Explicitness is carried from the parser. `--project-root` now has no default, and
  `app.main` passes `explicit_project_root=parsed.project_root is not None`; it is never inferred
  by comparing the resolved path with the cwd. Programmatic callers of
  `create_workbench_window` (for example the acceptance harnesses) are not explicit and keep the
  guarded policy.
- The shipped shortcuts pass no arguments, so they are unaffected.
- **Why.** A plain D1/D2 folder had no reliable way to become a project. The owning-project rule
  of §12.1 (follow-up #4) therefore found it only where the `.experimentspec` itself sat.

---

## 10. Distribution content boundary (frozen input to Phases 3 and 4)

This is the boundary defined in §5.6 of the roadmap, which is authoritative. It reflects
**D4a** (rpy2 narrowed out of D3) and **D4b** (FMU payloads ship by default).

| Component | Portable (D1) | Installer (D2) | Detected at runtime |
|---|---|---|---|
| PyxCybSim code | ships | ships | — |
| Base dependencies (32, permissive) | ships | ships | — |
| PySide6 / Qt (LGPL-3.0-only) | ships **as replaceable shared libraries** (O2) | ships as discrete replaceable files | — |
| Python runtime | ships (embedded CPython; U6/O9) | ships | — |
| **OMPython** (BSD-3-Clause elected) | ships | ships | — |
| **fmpy** (BSD-2-Clause) | ships | ships | — |
| **pyfmi** (LGPL, version TBD) | ships (O4 risk negligible: zero import sites) | ships | — |
| **rpy2** (GPL-2.0-or-later) | **NOT shipped — optional post-installation component (D4a)** | **NOT shipped — optional post-installation component (D4a)** | **yes** — `check_rpy2()` import probe |
| **OpenModelica toolchain (`omc`)** | **not shipped** | **not installed** | **yes** — `omc` on PATH, `omc --version` exit 0 |
| **R runtime + R packages (PKNCA)** | **not shipped** | **not installed** | **yes** — Rscript resolved, `R.version` query, PKNCA presence |
| **FMU binary payloads** | **ships (D4b default)**; fallback to on-demand generation only if O5 obligations cannot be satisfied | same | — |
| LLM providers, JupyterLab | not shipped | not shipped | out of scope |
| `LICENSE`, `THIRD_PARTY_NOTICES.md`, toolchain install instructions | ships | ships | — |
| PyxCybSim OpenModelica smoke wrapper `core/models_mo/wrappers/CombiTimeTableSmoke/package.mo` | **not shipped** — checkout/developer test fixture in v1 | **not shipped** | — |

The input-trajectory boundary this row implies is recorded in the roadmap's §5.6. The
declarative/table-first layer and the fake-first/injected-runner workflows are distributed. Real
OpenModelica execution through the PyxCybSim smoke wrapper is checkout-only in v1. Real execution
with a user-supplied wrapper package, through an explicit `package_path`, remains allowed. It
must go through the generated real-runtime driver, with a drop-in
`CombiTimeTableSmoke.TableSignal` package (the only registered wrapper spec) and a declared
`working_directory`. The Workbench help states the same in *OpenModelica and FMU workflows*.

### 10.1 The three R states the GUI must not collapse

Because rpy2 is **not** shipped, its import probe becomes genuinely informative in a distributed
artifact: it distinguishes "the user has added the optional component" from "they have not".
The GUI must render three distinct states:

| State | Probe result | What the GUI shows |
|---|---|---|
| No R runtime | `check_r()` fails | R workflows unavailable; point to the R install instructions |
| **R present, rpy2 absent** | `check_r()` passes, `check_rpy2()` fails | R detected; PKNCA computation needs the optional rpy2 component; show the documented install command |
| R present, rpy2 present | both pass | R bridge fully available |

The middle state is the **normal out-of-the-box condition** for a user who has R, and must read
as an available optional capability, not as an error.

### 10.2 Verified scope of what rpy2 actually gates

| Capability | Mechanism | Works without rpy2? |
|---|---|---|
| R detection: Rscript discovery, `R_HOME`, version, library paths | `core/models_r/utils_r_system.py` — `subprocess` (`:120`), `Rscript -e` (`:185-209`) | **yes** |
| R preflight probe | `preflight_runtime.check_r()` (`:120-133`) | **yes** |
| PKNCA availability probe | `preflight_runtime.check_pknca()` (`:140-149`) — Rscript subprocess | **yes** |
| Importing `core.models_r` | rpy2 imported inside `RSession.__post_init__`, not at module import | **yes** |
| `RSession` construction | `core/models_r/core.py:61-70`, raises `RPy2UnavailableError` | **no** |
| **PKNCA computation** | `pknca_wrapper.py` imports `RSession` (`:14`), calls `session.rpy2py` (`:1497`, `:1579`) | **no** |

**Detection works without rpy2; PKNCA computation does not.** There is no existing Rscript-based
PKNCA *computation* path — only an Rscript-based *availability* probe. Help and distribution
docs must say exactly this and must not imply PKNCA keeps working.

### 10.3 Runtime detection finding

**The GUI performs no runtime detection today.**
`gui/pyxcybsim_workbench/services/external_runtime_service.py` only *plans* a command:
`ExternalRuntimeEvidenceStatus.PREFLIGHT_PLANNED` with the message
*"Preflight command planned; no external runtime was executed."* (`:16-19`).

Worse for D1 and D2, it **hardcodes** `conda run --no-capture-output -n om_env python
tools/agent/preflight_runtime.py <runtimes>` (`:42-51`). In a distributed artifact there is no
`conda`, no `om_env`, and no `tools/agent/` — so that command cannot run.

Consequences, frozen as input to Phase 4:

- D3 detection is a **new capability**, not a modification;
- the check **semantics** (`RuntimeCheck` and `check_modelica` / `check_fmu` / `check_r` /
  `check_pknca`) must become importable from a distributed artifact, with the existing CLI a
  thin wrapper, so exactly one definition of each check exists;
- `tools/agent/**` is protected, so that refactor is an **explicit authorization precondition of
  Phase 4**. Re-implementing the checks inside the GUI is forbidden — it is the parallel path
  this design rejects;
- the GUI reports the **toolchain** half of each check, not the bridge half, because the shipped
  bridges always import. rpy2 is the sole exception, per §10.1.

---

## 11. Toolchain installation instructions — ownership

D3 excludes the OpenModelica toolchain and the R runtime from every distributed artifact, so the
distribution must tell the user how to obtain them.

| Owner | Content | Phase |
|---|---|---|
| **Distribution documentation (primary)** | `INSTALL-TOOLCHAINS.md`, shipped in both artifacts: how to install OpenModelica and R, what each unlocks, and how to add the optional rpy2 component | **Phase 4** |
| **Functional help (reference only)** | At the point of use, states that the toolchain is not shipped, how availability is reported, and **links to** the shipped instructions | **Phase 5** |

Primary authorship is Phase 4 because the artifact ships the instructions and a user needs them
**before first launch** — help is only reachable after the product is already running. Phase 5
must reference, never duplicate: two copies would drift.

---

## 12. Frozen help decisions (Phase 5 implements)

| Decision | Choice | Rationale |
|---|---|---|
| **Format** | Markdown files plus one ordered index manifest | Readable as source, diffable, already the repository's documentation format, and `QTextBrowser` renders it natively with no new dependency |
| **Location** | `gui/pyxcybsim_workbench/resources/help/` | Inside the GUI package, so it ships by the same package-data mechanism as the existing resources |
| **Packaging** | Explicit `[tool.setuptools.package-data]` pattern for `gui*`; loaded via `importlib.resources` | A path relative to the project root cannot work in D1 or D2, where no repository exists. Depends on the §7.2 verification |
| **Book-derived skeleton** | **Demoted to an optional appendix**, shown only when a local `book/` checkout is present and labelled as a book outline | It costs nothing for repository users who have the book and is already tested, but it must never again be the primary source: `/book` is gitignored, so today the help degrades to one line for every clone and every distribution |
| **Rendering** | Switch `main_window.py:531` from `setPlainText` to the Markdown-aware setter on the same `QTextBrowser` | Markdown would otherwise display as raw source |
| **Truthfulness check** | A `sandbox` test asserting every action identifier declared in the help index exists in the real action surface — `ArtifactActionPolicy` capability fields (`action_policy.py:56-70`) and the menu action object names in `actions.py` | The action surface is already declarative and machine-readable, so no new registry is needed. Help naming a removed action fails the test |

**Known contract break, deliberate and assigned.**
`tests/gui/test_workbench_info_service.py:47-71` currently pins the book-derived behavior and
the literal string `"initial help skeleton"`. It **will fail** once help is repository-owned.
Phase 5 rewrites it to pin the new contract; it must not weaken the About and Environment
assertions at `:15-36` and `:39-44`.

### 12.1 Implementation record (Phase 5, 2026-09-23)

Every frozen decision above was implemented as frozen; none was revised.

| Decision | As implemented |
|---|---|
| Format | 14 Markdown topics plus `index.json` (schema `pyxcybsim-help-index-v1`): ordered groups *Getting started*, *Standard workflow*, *Advanced workflow*, *External runtimes*, *Reference*; each topic declares its `modes` and the `actions` it documents; a `commands` block maps each declared action to its reproducible command |
| Location / packaging | `gui/pyxcybsim_workbench/resources/help/`, shipped by the existing `resources/help/**` pattern; loaded by `workbench_info_service.help_resource_root()` through `importlib.resources`. No `pyproject.toml` change was needed |
| Book-derived skeleton | Demoted: `build_help_sections()` and `format_help_skeleton()` now feed only an *Appendix: book outline* topic, appended last and only when a local `book/` checkout exists, labelled "not usage help" |
| Rendering | `_create_help_dialog()` — a topic index (`QTreeWidget`), a `QTextBrowser` using `setMarkdown`, Previous/Next buttons, in-help links resolved to topics; external links never opened. Object name, `exec()` modality and 760×520 size preserved |
| Truthfulness check | `tests/gui/test_workbench_info_service.py`: every declared action must be an `ArtifactActionPolicy` `can_*` field or a menu key registered by `install_default_actions`, read statically from `actions.py`; a Qt cross-check proves the static scan equals the installed action map |
| Degradation | A missing or malformed index yields one explanatory *Help unavailable* page plus diagnostics, never an exception |

Three observations recorded while grounding the help in the code, each a pre-existing
behaviour. The first two have since been fixed; the help describes the third truthfully
instead of changing it:

- **Detach is Advanced-only — resolved 2026-09-23, before promotion.** Both detach
  affordances (project-tree **Detach Copy** and the generated-notebook **Detach** button) now
  require `ArtifactActionPolicy.can_detach` *and* `WorkbenchMode.can_detach_generated_artifacts`,
  composed once in `action_policy.effective_detach_allowed()`, and the help states this as fact.
  As originally found, the mode property had no caller and Detach Copy was enabled in both
  modes.
- **D3 detection is surfaced on demand — resolved 2026-09-23 (follow-up #2).** The existing
  Advanced-mode **External › Preflight Modelica/FMU** action opens an *External runtime
  availability* window (OpenModelica, FMPy, the three R states, and the PKNCA package once R is
  found). Probing runs only on that request, on a background worker, cached for the session and
  re-run by **Refresh**; this is the lazy-probe amendment of §3, now implemented. A probe that
  cannot complete (timeout, OS error) shows *Could not be checked*, not absence. As originally
  found, `probe_external_runtimes()` had no GUI caller.
- **Generation works without `scripts/` — resolved 2026-09-23 (follow-up #3).** The
  generators now live in shipped packages (`core/models_py/specs/generation.py` and
  `core/scenarios/experiment_specs/scaffolds/`). The Workbench services call them directly, and
  `scripts/*.py` are thin developer CLIs over the same code. Default outputs are next to the
  source (§5), and a default inside a distributed installation is refused. The help now states
  generation works on every route. As originally found, the three services imported or loaded
  `scripts/*.py`, absent from the wheel and both artifacts — measured in the accepted D1 artifact
  (`ModuleNotFoundError: No module named 'scripts'`).
- **Project-local models bind, and declared paths resolve in the project, on every route —
  resolved 2026-09-24 (follow-up #4; G1, G2 and G3 in the readiness roadmap).**
  - An `.experimentspec` belongs to its *owning project*: the nearest folder at or above it with
    `.pyxcybsim/config.json` or `pyproject.toml`, otherwise its own folder. A distributed
    installation never counts. This is derived from the specification's path alone, so the
    Workbench, runners, notebooks and the shipped Python agree.
  - The dotted `MODEL module` is resolved in that project first (`<root>/<a>/<b>/<c>.py`, loaded
    by path under a unique module name), and otherwise by import.
  - When two different files could provide one declaration (project and shipped, or project and
    importable), binding is refused as *ambiguous*. A shipped model hidden on `sys.path` is
    refused as *shadowed*.
  - Relative `package_path`, `fmu_path`, `working_directory` and the real-driver default output
    resolve against the same project root.
  - Generated model modules are recognised as GENERATED/STALE_GENERATED anywhere in a project,
    by their codegen provenance header anchored to their own location.
  - Previously, a module generated in a D1/D2 project could not be bound (dotted import reached
    only the installed `app/`), and relative external paths resolved under the installation.

---

## 13. Documentation lifecycle closure

Per [`documentation_lifecycle.md`](documentation_lifecycle.md):

- **Promoted to canonical `doc/`:** this document. It records stable boundaries, ownership
  rules, and frozen decisions that outlive the session that produced them.
- **Retained as operational evidence under `notes/`:** the licence-audit report and the pytest
  logs under `notes/agent-runs/2026-09-15/`. They demonstrate particular executions and are not
  authoritative for contracts.
- **Archived:** nothing. No document was superseded by this phase.
- **`BOOK_CANDIDATE`:** the *user-facing narrative* of obtaining, installing, and launching
  PyxCybSim — the prose a reader would want in a user guide, as distinct from the ownership and
  decision record kept here. Its natural destination is the PyxCybSim book's user-guide chapter
  (`book/chapters/00a_pyxcybsim_user_guide.tex`), which is Phase 7 of
  `docsource_extension_external_layer.md`. Repository documentation would misplace it: this
  document exists to fix decisions for implementers, not to teach a reader. **Not written here,
  and no `.tex` file is touched.**

---

## 14. Open items this phase deliberately did not close

| Item | Owner |
|---|---|
| All licence determinations, obstacles O1-O9, unresolved items U1-U7 | **Phase 3** |
| Selection of the freeze tool and the installer tool | **Phase 4**, gated on Phase 3 clearing their licences (U5) |
| Whether GUI resources reach a built wheel (§7.2) | **Phase 4**, empirically |
| Regenerating or demoting `requirements.txt` (§7.1) | **Phase 4** |
| The `om_ml.yml` / `om_env` name collision (§6) | **Phase 4** |
| `tools/agent/**` authorization for the detection refactor (§10.3) | **Phase 4** precondition |
