# F2 — JupyterLab Dash maintenance

2026-11-04. **IMPLEMENTED / DISPOSABLE-CLONE VALIDATED / LOCAL ONLY.**
Independent environment-maintenance workstream on
`codex/f2-jupyterlab-dash-maintenance`, based on published main
`26310124733bc83eac528631e270f8f847688d13`. No UX2-R-F commit is an ancestor or
dependency of this change. Initial tree/index clean; live remote main was verified
with `git ls-remote --heads origin main codex/l6-ux2-r-f-scientific-smoke`.
No remote writes, publication or author acceptance were performed.

## Diagnosis and minimum change

The operative Windows environment contains Python 3.12.13, Dash 4.4.1, Plotly
7.1.0, JupyterLab 4.6.4, ipykernel 7.3.0 and jupyterlab-dash 0.1.0a3 (Conda-forge
noarch `py_0`). Its only `pip check` complaint is:
`jupyterlab-dash 0.1.0a3 is not supported on this platform`.
This demonstrates a platform-metadata failure, not a demonstrated Python-3.12
runtime regression in PyxCybSim or a reason to downgrade Python.

The [maintainer's archived repository](https://github.com/plotly/jupyterlab-dash)
and [package documentation](https://pypi.org/project/jupyterlab-dash/) identify an
old viewer extension without Windows support. [Current Dash documentation](https://dash.plotly.com/dash-in-jupyter)
describes native notebook integration from Dash 2.11 onward. Its separate
`jupyterlab` tab mode still documents a Lab-3-specific extension requirement;
that mode is not the migration target or a claim of Lab-4 compatibility here.

Baseline static inspection of all 45 tracked notebooks and tracked Python sources found
no imports of Dash/Plotly/JupyterDash, `jupyterlab_dash` or `AppViewer`. No tracked
Jupyter configuration or active installation instruction requires the old viewer.
The only active dependency declaration is `om_env.yml`; historical UX2-D/UX2-R
incident records remain unchanged. `requirements.txt` identifies itself as a
dated generated developer snapshot, not the authoritative current environment
lock, and is not regenerated. `pyproject.toml` does not require the legacy package.

`om_env.yml` removes jupyterlab-dash, retains Plotly/JupyterLab and sets the relevant
Dash minimum to 2.11 for the native notebook API. This does not upgrade the
installed Dash 4.4.1. No speculative compatibility shim or product migration is
necessary. Other dependency declarations remain unchanged.

## Environment isolation and evidence limits

Operative prefix: `C:/DesarrolloyDatos/Areas/Working/Python/om_env`.
Only read-only inventory/import/lint/lifecycle commands run there. Package
installation/removal occurs exclusively in the disposable clone:
`C:/Users/usuario/AppData/Local/Temp/pyx-f2-20261104-retry`.

The first clone at sibling `pyx-f2-20261104` reached verification but hit its
600-second bound (exit 124). It is incomplete, not validation evidence. The
watchdog observed progressing CPU activity at 300 seconds. A fresh-prefix retry
with a 1,200-second bound completed in 182.703 seconds. The completed clone's
normal offline removal dry-run resolved exactly one UNLINK, no FETCH/LINK or
unrelated upgrade. Execution removed only jupyterlab-dash. A complete installed
version-set comparison verifies that sole package delta. `pip check` then passes.

This validates the inherited installed graph using a clone and resolved removal,
not a cold re-solve of every unpinned Conda/pip dependency in `om_env.yml`. It is
not a new portable lock or qualification of R/Modelica/FMU/Jupyter-AI workflows.
The operative package remains installed deliberately; this task has **not applied
the maintenance to the author's operative environment**. Future application needs
its own reviewed removal plan; do not use broad prune/upgrade to repair this item.
Before/after JSON snapshots confirm identical operative package versions and
Conda/dist-info metadata hashes. This is not an all-files filesystem hash claim.

The synthetic notebook executes a real IPython kernel pinned to the clone's
absolute Python, asserts that identity, emits Plotly MIME, starts native inline
Dash on an ephemeral loopback-only port, and checks layout and a callback over
HTTP. Saved outputs include the inline iframe and success receipt. Kernel exit
ends the test server. Jupyter data/config/runtime and IPython paths are isolated
under the ignored evidence directory; no user kernelspec is installed. Browser
visual behavior, separate Lab tabs, hosted proxies and real-provider/scientific
smoke are not qualified by this test.

## Reproduction commands and receipts

Run at the repository root. `P` below means
`conda run --no-capture-output -n om_env python tools/agent/run_monitored.py`;
`C` means the same command using `--prefix <clone>` instead of `-n om_env`.
Each row gives the exact remaining arguments; all log basenames are under
`notes/agent-runs/2026-11-04/`. Clone paths above replace `<clone>` and `<partial>`.

| Prefix and arguments | Exit | Log |
|---|---:|---|
| P `--label f2_import_before --hard-timeout 120 -- python -c "from pathlib import Path; import sys, core; print(sys.executable); print(core.__file__); assert Path(core.__file__).resolve().is_relative_to(Path.cwd().resolve())"` | 0 | `f2_import_before_145201.log` |
| P `--label f2_versions_before --hard-timeout 120 -- python -m pip show dash plotly jupyterlab ipykernel jupyterlab-dash` | 0 | `f2_versions_before_145300.log` |
| P `--label f2_pip_before --hard-timeout 120 -- python -m pip check` | 1, expected platform incident | `f2_pip_before_145310.log` |
| P `--label f2_conda_inventory --hard-timeout 120 -- conda list -n om_env jupyterlab-dash --json` | 0 | `f2_conda_inventory_145340.log` |
| P `--label f2_guard_before --hard-timeout 120 -- python tools/agent/check_dash_environment.py inventory --output notes/agent-runs/2026-11-04/f2-operative-before.json` | 0 | `f2_guard_before_145528.log` |
| P `--label f2_clone --hard-timeout 600 -- conda create --yes --offline --prefix <partial> --clone C:/DesarrolloyDatos/Areas/Working/Python/om_env` | 124, timeout | `f2_clone_145537.log` |
| P `--label f2_clone_retry --hard-timeout 1200 -- conda create --yes --offline --prefix <clone> --clone C:/DesarrolloyDatos/Areas/Working/Python/om_env` | 0 | `f2_clone_retry_150741.log` |
| C `--label f2_clone_import --hard-timeout 120 -- python -c "from pathlib import Path; import sys, core; print(sys.executable); print(core.__file__); assert Path(core.__file__).resolve().is_relative_to(Path.cwd().resolve())"` | 0 | `f2_clone_import_151235.log` |
| P `--label f2_remove_plan --hard-timeout 180 -- conda remove --prefix <clone> --offline --dry-run --json jupyterlab-dash` | 0 | `f2_remove_plan_151242.log` |
| C `--label f2_clone_before --hard-timeout 120 -- python tools/agent/check_dash_environment.py inventory --output notes/agent-runs/2026-11-04/f2-clone-before.json` | 0 | `f2_clone_before_151346.log` |
| P `--label f2_remove_clone --hard-timeout 180 -- conda remove --prefix <clone> --offline --yes jupyterlab-dash` | 0 | `f2_remove_clone_151405.log` |
| C `--label f2_pip_after --hard-timeout 120 -- python -m pip check` | 0 | `f2_pip_after_151443.log` |
| C `--label f2_clone_delta --hard-timeout 120 -- python tools/agent/check_dash_environment.py inventory --output notes/agent-runs/2026-11-04/f2-clone-after.json --compare notes/agent-runs/2026-11-04/f2-clone-before.json --removed-package jupyterlab-dash` | 0 | `f2_clone_delta_151448.log` |
| C `--label f2_fixture --hard-timeout 120 -- python tools/agent/check_dash_environment.py fixture --output notes/agent-runs/2026-11-04/f2_native_dash.ipynb --kernel-root notes/agent-runs/2026-11-04/f2-jupyter-data` | 0 | `f2_fixture_151445.log` |
| C `--label f2_saved_notebook --hard-timeout 120 -- python tools/agent/check_dash_environment.py verify --output notes/agent-runs/2026-11-04/f2_native_dash.ipynb` | 0 | `f2_saved_notebook_151715.log` |
| P `--label f2_guard_after --hard-timeout 120 -- python tools/agent/check_dash_environment.py inventory --output notes/agent-runs/2026-11-04/f2-operative-after.json --compare notes/agent-runs/2026-11-04/f2-operative-before.json` | 0, UNCHANGED | `f2_guard_after_151714.log` |
| P `--label f2_ruff_final --hard-timeout 120 -- python -m ruff check tools/agent/check_dash_environment.py` | 0 | `f2_ruff_final_151714.log` |

Earlier helper Ruff also passed (`f2_ruff_150116.log`, same command, label
`f2_ruff`). No suppressed package diagnostics or production import workarounds.

The notebook command, including process-only isolation:

```powershell
$f2Prefix = Join-Path $env:TEMP 'pyx-f2-20261104-retry'
$f2Evidence = Join-Path (Get-Location) 'notes/agent-runs/2026-11-04'
$env:JUPYTER_PATH = Join-Path $f2Evidence 'f2-jupyter-data'
$env:JUPYTER_CONFIG_DIR = Join-Path $f2Evidence 'f2-jupyter-config'
$env:JUPYTER_RUNTIME_DIR = Join-Path $f2Evidence 'f2-jupyter-runtime'
$env:IPYTHONDIR = Join-Path $f2Evidence 'f2-ipython'
$env:PYTHONNOUSERSITE = '1'
conda run --no-capture-output --prefix $f2Prefix python tools/agent/run_notebook.py notes/agent-runs/2026-11-04/f2_native_dash.ipynb --clear-first --inplace --kernel f2-disposable --timeout 60 --command-timeout 180
conda run --no-capture-output --prefix $f2Prefix python tools/agent/run_tests.py --scope sandbox --paths tests/test_runtime_detection.py tests/test_agent_run_tests.py --timeout 180 --maxfail 1 -- -o cache_dir=notes/agent-runs/2026-11-04/f2-cache
```

Notebook: exit 0, Jupyter preflight failures 0,
`nbconvert_notes_agent-runs_2026-11-04_f2_native_dash.ipynb_151514.log`.
Tests: **55 PASS**, exit 0,
`pytest_sandbox_tests_test_runtime_detection.py_tests_test_agent_run_tests.py_151526.log`;
QSettings guard UNCHANGED. Clone and incomplete first prefix are explicitly
temporary validation artifacts, retained for review, not product storage.

Documentation closure: P `--label f2_lifecycle --hard-timeout 120 -- python
tools/agent/check_notes_lifecycle.py`, exit 0, `f2_lifecycle_151856.log`.
`git diff --check` and the staged equivalent pass (exit 0); their output and
the exact final local commit/ref receipts are in the task closeout.

## Scope and review

Changed files: environment declaration, `tools/agent/check_dash_environment.py`,
this report and the additive LLM roadmap entry. The helper inventories metadata
or generates/verifies a synthetic fixture; it never installs/uninstalls packages.
No notebooks, generated requirements, scientific code or Assistant runtime changed.
Review removal-plan/version-delta receipts and native-kernel evidence before
applying maintenance to an operative environment. F2 publication/independent
acceptance and any broader Jupyter/provider qualification remain separate gates.
**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**

## Author technical acceptance — 2026-11-04

F2 is technically accepted as part of the complete F2 + D1–D4 publication authorized
by the author after **PASS — D1–D4 BLOCKER CLOSED**, implementation
`96d07fc5bf12b255bb1ea42721db290ac8050ec5`. Integration commit
`d57f852f4dc7c16c9a4e03063988265a45e78b6d` retains the original
`e426fa9603cd68ec399b6edab329d233b87855c2` provenance. See the
[campaign acceptance record](assistant_document_context_d1_d4.md#author-technical-acceptance-and-publication-authorization--2026-11-04).
The operative `om_env` remains unmodified; no environment cleanup or installation
is claimed. Real-provider scientific-functional and global L6-UX2 acceptance
remain pending. Historical evidence above is retained unchanged.
