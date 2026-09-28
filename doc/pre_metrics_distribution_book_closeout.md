# Pre-Metrics distribution and User Guide synchronization — execution evidence

Date: 2026-09-28. Bounded authorities: PM1 in
`pyxcybsim_next_product_stage_roadmap.md` and P9-pre in
`docsource_extension_external_layer.md`. **PM1 PASS / COMPLETE / AUTHOR APPROVED;
P9-pre PASS / COMPLETE / AUTHOR APPROVED.** Both bounded phases are closed on
the actual acceptance evidence below and the author decision recorded here.

## Author decision — 2026-09-28

The author formally approved the application, help and final book, including
the 122 tracked experiment files in portable/installed products; installation,
shipped examples and external-project separation; modeler/developer and
Standard/Advanced distinctions; the installation/project diagram; removal of
reader-facing D1/D2 terminology; all five wide figures without PDF page rotation;
the corrected nearly empty pages; and the visually reviewed final PDF.
The bounded removal of the nonexistent `acc.py` reference from the metrics
chapter is approved, with accumulation remaining future work.

| Repository | Approved feature commit | Approved main base |
|---|---|---|
| PyxCybSim | `11c4c07d3bb041e6530ebf569219332057eb5e91` | `55274ecb26fd014d613247626991a2a9f339ac55` |
| simulation_books | `2a6f532d4e134d8d520b5ee2fedba0e6346213a0` | `2ef59687dcd9659049fcc7bfafd726a084f4e5dc` |

Approved release PDF SHA-256:
`09c0196df7bb80bd173a8d98ca031dab36248ee0684090d2e3417679b1f3e0cc`.
Both fetched repositories matched these identities and were clean before this
approval record; the PDF was verified without regeneration.

The existing oversized architecture-table warning and historical architecture
`acc.py` / `vdis.py` inventory are accepted as deferred, nonblocking work.
They are not corrected by this approval.

The author now authorizes documentation-only approval commits on the existing
feature branches and fast-forward-only promotion to main, physical book first,
orchestration second. This supersedes the original review-only publication
boundary; earlier execution evidence and no-promotion statements below describe
the original phase closeout. No product or manuscript rebuild is required.

Metrics development remains **PLANNED / DEFINITION PENDING / NOT STARTED** and
requires a fresh consolidation/action-plan-roadmap. Book Phase 9 remains
**NOT STARTED / AUTHOR CODE-READINESS CONFIRMATION REQUIRED**. The inherited
LLM, database, Workbench Phase 18 and other future tracks retain their existing
status, authority and gates. This decision authorizes no later software or book phase.

## Repository and planning audit

Both remotes were fetched. Both checkouts started clean on main, tracking
origin/main, with matching local/remote main heads:

| Repository | Starting HEAD / origin/main | Work branch |
|---|---|---|
| PyxCybSim | `55274ecb26fd014d613247626991a2a9f339ac55` | `codex/pre-metrics-distribution-guide` |
| simulation_books | `2ef59687dcd9659049fcc7bfafd726a084f4e5dc` | `codex/pre-metrics-user-guide` |

The physical book checkout is
`C:/DesarrolloyDatos/Areas/PublicacionesYCharlas/Libros/Simulation/pyxcybsim`;
PyxCybSim's `book/` is a symbolic link to it. All manuscript edits/builds use
the physical tree. No existing changes were discarded. The final commit IDs
and pushed upstream refs are reported after committing (a commit cannot
truthfully embed its own SHA).

The complete **Planning inheritance audit** is the capability table in
`pyxcybsim_next_product_stage_roadmap.md`, including source, previous status,
implemented foundation, remaining work/dependencies, authority classification,
relationship and future-planning requirement. It preserves metrics/PKNCA,
LLM review-first and provider infrastructure, the descriptive service registry,
PostgreSQL-first protected/revisioned models and parameter database, frozen
studies/publications, Phase 18's backend-read-API gate, estimation,
optimization/design, sensitivity, reporting, batch comparison, publishing,
tutorial/book integration, external residuals, multi-user operations and staged
editor/language-service evolution. It does not impose a new capability order.
The conflict ledger retains closed-roadmap provenance without reopening it.

## Distribution implementation

The existing D1 builder installs the application wheel into `app/`. Experiments
are reference resources, not a Python import package. The selected design adds
an explicit sorted `git ls-files -z experiments/` copy after that installation.
Each working-tree file is copied byte-for-byte; missing/linked sources fail the
build. No ignored or untracked runtime output is selected. The builder records
path, byte count and SHA-256 for every file in `BUILD-PROVENANCE.json`.
Generic wheel metadata and `packaging/pyxcybsim_workbench.iss` are unchanged.
The installer still copies only the already accepted portable payload.

All **122 tracked files, 28,009,806 bytes** are shipped under `app/experiments/`.
Representative trees include `tutorial/specchap`, `tutorial/ryu2022` and
`tutorial/bicmpk`; the specchap fixed-dose declaration is present. Tracked
reference notebooks, images and study results are retained: no authoritative
archival/internal-only exclusion policy was found. Existing project licensing
boundaries remain unchanged. Shipping sources does not remove their optional
runtime or external model-library prerequisites.

The clean-host acceptance script verifies every manifest hash and the complete
experiment tree, shipped models, all help topics and absence of installation
`.pyxcybsim` state. Existing generation/model-resolution, Qt, thread and FMU
checks remain in the same acceptance. Installer lifecycle acceptance also
compares the entire installed payload with the accepted archive and checks
external project preservation after uninstall.

Changed help: `launch.md`, `project-layout.md`, `start-here.md`,
`experimentspec.md`, `notebooks-scripts.md`, `external-modelica-fmu.md`.
The whole help tree, `modelspec.md` and `index.json` were inspected; unaffected
topics/index remain unchanged. Help now explains obtaining the product,
external `--project-root`, copy-before-edit/generation, replaceable examples,
project-only tree, independent Standard/Advanced modes and optional toolchains.

### Frozen artifact identities

Artifacts are under `dist/pre-metrics/artifacts/` (local, not committed).
The provenance explicitly records the feature branch and dirty source snapshot
used to build; this is not misrepresented as a clean-main or final-commit build.
Later changes are roadmap/manuscript/QA records, not product payload changes.

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| `PyxCybSim-1.2.0-portable-win64-d1-pre-metrics.zip` | 396489035 | `21e38e3b06f4c2780681f820e42d60df947f9be4b475044797d8d6ffd4d52706` |
| `PyxCybSim-1.2.0-installer-win64.exe` | 280341485 | `e2e54577e56b612c742d3a14d3ec90baefc8cd0405b4b02475638d626c680f2f` |
| `PyxCybSim-1.1.99-TEST-FIXTURE-DO-NOT-DISTRIBUTE.exe` | 280341484 | `48a2d4ece42439a76f497b3233879d1c72b5cdba01af6e24fd1606ab111e452e` |

The portable archive contains 14,360 files (generated Python caches excluded).
`portable-manifest.json` contains the full inventory and source fingerprints.
The 1.1.99 fixture exists only to test upgrade mechanics, not as a release.

## Validation interpretation and limitations

- Environment/preflight passed; focused sandbox: 77 passed; full sandbox:
  2742 passed, 1 skipped, 35 deselected, 25 warnings. The optional local LLM
  endpoint skip is not evidence of provider execution.
- Portable and Inno builds passed. Clean Windows Sandbox portable acceptance
  passed with no Conda/user Python/OpenModelica/R; both shipped FMU backends
  exercised real native runtimes. This is not fake-first external evidence.
- Installer acceptance passed on a clean Windows Sandbox: labelled fixture
  installation, upgrade to 1.2.0, same-version reinstall, installed clean-host
  acceptance, explicit-project launches, complete payload equality and
  uninstall. All 14,360 accepted files were byte-identical, with only declared
  installer-owned files and regenerable Python caches allowed as extras.
  Installation-owned experiments disappeared with the installation; external
  configuration, source sentinel and three generated project files survived.
- No scientific source, DSL grammar, metric algorithm, model parameter,
  units/order/dose/event/solver semantics or external runtime contract changed.
- Persistent Hyper-V reboot acceptance and optional R/rpy2/PKNCA acceptance
  were not rerun: this phase does not change their contracts. Old acceptance
  evidence is not represented as a current run.
- Initial Windows PowerShell host-harness launch failed to resolve
  `Get-FileHash`; rerunning the unchanged acceptance assertions under `pwsh`
  passed. This was a host environment issue, not a product fix. The copied
  local harness only adds hidden window style for its Sandbox launch.
- Initial focused Ruff found the builder's inherited `timezone.utc` UP017
  warning. Focused hygiene passed with that existing warning excluded; the
  unrelated source was not reformatted. New QA/freeze helpers pass Ruff.
- An initial PDF render invocation lost comma-list quoting in PowerShell;
  corrected quoting passed. This was a command-argument error, not a PDF defect.
- Conda rejected a draft multiline inline PowerShell static-audit argument
  before running the audit. The saved `audit_pre_metrics_closeout.ps1` route
  through the canonical monitor passed; no product/environment settings were
  changed to compensate.

## Book result and visual/PDF QA

Edited physical manuscript files: `chapters/00a_pyxcybsim_user_guide.tex`,
`chapters/12_pyxcybsim_workbench.tex`, `preamble.tex`, and the explicitly requested
single stale-module sentence in `chapters/08_pk_metrics.tex`. Added editable
TikZ `figures/installation-project.tex`. The repository intentionally tracks
`build/book/pyxcybsim-book.pdf`; it is regenerated by the release builder.

Section 2.2.1 first describes obtaining portable/installed products and choosing
an external project. Optional toolchains precede the developer route in 2.2.3.
Conda/om_env are development options, and Standard/Advanced are independent of
the user's role. Script examples first use the shipped interpreter. The guide
and Workbench chapter cross-reference Figure 2.1 (physical PDF page 31), whose
blue/green/orange vector boxes distinguish shipped canonical references,
user-owned sources/state and generated/exported project artifacts.
Reader-facing release-phase labels are absent from all chapter TeX. Scientific
phase terminology and example identifiers are preserved. `acc.py` is absent
from the metrics chapter; dedicated accumulation implementation remains pending.

All five `workbenchLandscape` uses were audited. The shared environment now
uses a `sidewaysfigure` float through `rotating`, with a fixed content direction,
the same 6.25-inch cap and ordinary portrait headers/page numbers. Removed
`pdflscape`, landscape entry/exit clearing, the hand-positioned page number and
two obsolete 8-mm offsets. Neither `main.tex` nor the `openany,twoside` policy
changed. No screenshot file changed or was resampled.

| PDF | Pages | SHA-256 | Rotation |
|---|---:|---|---|
| Baseline | 450 | `1ecf9120579ceb76e0fab88f227e66db736f6c5b35c85839cdf8e4f1258b939a` | Five rotated pages: 32, 35, 432, 438, 440 |
| Final development | 450 | `f6beb30c7a21f0203dbd7daee16f7b3adab5bc54a81462a3729daba65afe6f8d` | All 450 pages rotation 0 |
| Final release | 450 | `09c0196df7bb80bd173a8d98ca031dab36248ee0684090d2e3417679b1f3e0cc` | All 450 pages rotation 0 |

All MediaBoxes remain 432 × 648 points. Wide figures now occupy physical pages
33, 36, 432, 438 and 440 (printed 13, 16, 412, 418 and 420). Captions/labels and
cross-references resolve, with consistent normal-page navigation. The complete
450-page inventories and 23 contact sheets were reviewed, with 130-DPI detail
renders for the introduction, diagram, all wide figures and their neighbors.
All 450 development/release thumbnail images are byte-identical.

Neither baseline nor final inventory contains a fully empty page. The observed
landscape-transition defect was a nearly empty baseline page 31 immediately
before the first screenshot; the new float policy lets that prose flow normally.
Initial development QA also caught a three-line guide ending on an extra page;
condensing the closing checklist removed that isolated page in the final build.
There are no unintended blank pages around the five corrected figures. Existing
chapter endings, dedicated figures and front matter were retained.

No final overfull boxes or unresolved references/citations. One pre-existing
architecture-table warning remains: `Float too large ... 36.67894pt`, source
`chapters/02_software_architecture.tex:234`. Its sparse lead-in/full-page table
at physical pages 77–78 is outside the Workbench screenshot correction; the
identical warning is recorded in Phase 8 development/release logs. The same
architecture chapter's older proposed `acc.py`/`vdis.py` inventory also remains
future editorial-review context; this task removes the specifically requested
metrics-chapter reference without starting the metrics chapter campaign.

Book evidence is curated in physical
`pyxcybsim/figures/reports/pre-phase9/`; complete local render/build evidence is
under `notes/agent-runs/2026-09-28/book-development-final/` and `book-release/`.
Curated log/JSON copies normalize line endings and trailing whitespace for Git;
raw local logs remain unchanged. The staged diff checks were repeated after
this evidence-only normalization.

## Final continuation boundary

NEXT SOFTWARE CAMPAIGN: **Metrics development — PLANNED / DEFINITION PENDING**;
fresh consolidation/action-plan-roadmap required before implementation.
Other inherited tracks remain candidates or retain their existing authority,
especially Workbench Phase 18. No future capability was implemented.

NEXT BOOK PHASE: **Phase 9 — Metrics Chapter v1 Completion — NOT STARTED**,
still subject to the existing author code-readiness gate. Phases 9–12 were not
renumbered. Metrics implementation was NOT started. Book Phase 9 was NOT
started. No promotion to main was performed.

## Exact validation commands and durable evidence

Commands below were run from PyxCybSim through `conda run --no-capture-output
-n om_env python tools/agent/run_monitored.py` unless they are canonical
`run_tests.py` commands. The logged child command is recorded verbatim alongside
its exit code; timeout/review values and execution cwd are in each log header.
This is the monitor's argument rendering, not shell-escaped copy/paste syntax:
keep a PowerShell `-Command` script and each comma-separated `--pages` value
as one quoted argument when reproducing a call.
Book wrapper commands explicitly enter the physical book directory and invoke
the required `powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1
-Clean` and `-Clean -Release`. Tool paths were passed through the builder's
existing environment overrides; Windows PowerShell's native module directory
was added only to that child process's module search path.

Canonical test entry points (the logs also record their expanded pytest child):

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_portable_experiments.py tests/test_d2_installer_contract.py tests/gui/test_workbench_info_service.py tests/gui/test_workbench_explicit_project_root.py tests/gui/test_workbench_generation_installed_layout.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox
```

<!-- validation-command-ledger -->

| Validation class | Exact logged command | Exit | Log |
|---|---|---:|---|
| book development build | `pwsh -NoProfile -Command Set-Location -LiteralPath 'C:/DesarrolloyDatos/Areas/PublicacionesYCharlas/Libros/Simulation/pyxcybsim'; & powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Clean; exit $LASTEXITCODE` | 0 | `notes/agent-runs/2026-09-28/pre_metrics_book_development_134136.log` |
| visual/PDF QA | `C:/Users/usuario/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe tools/agent/audit_book_pdf.py notes/agent-runs/2026-09-28/book-development/pyxcybsim-book.pdf notes/agent-runs/2026-09-28/book-development --pages 29,30,31,32,33,34,35,36,37,432,433,434,438,439,440,441,442` | 0 | `notes/agent-runs/2026-09-28/pre_metrics_book_development_details_134342.log` |
| visual/PDF QA | `C:/Users/usuario/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe tools/agent/audit_book_pdf.py notes/agent-runs/2026-09-28/book-development-final/pyxcybsim-book.pdf notes/agent-runs/2026-09-28/book-development-final --render --pages 29,30,31,32,33,34,35,36,37,38,39,40,431,432,433,437,438,439,440,441` | 0 | `notes/agent-runs/2026-09-28/pre_metrics_book_development_final_qa_134601.log` |
| visual/PDF QA | `C:/Users/usuario/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe tools/agent/audit_book_pdf.py notes/agent-runs/2026-09-28/book-development/pyxcybsim-book.pdf notes/agent-runs/2026-09-28/book-development --render` | 0 | `notes/agent-runs/2026-09-28/pre_metrics_book_development_qa_134302.log` |
| book development build | `pwsh -NoProfile -Command Set-Location -LiteralPath 'C:/DesarrolloyDatos/Areas/PublicacionesYCharlas/Libros/Simulation/pyxcybsim'; & powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Clean; exit $LASTEXITCODE` | 0 | `notes/agent-runs/2026-09-28/pre_metrics_book_development_refined_134426.log` |
| book release build | `pwsh -NoProfile -Command Set-Location -LiteralPath 'C:/DesarrolloyDatos/Areas/PublicacionesYCharlas/Libros/Simulation/pyxcybsim'; & powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Clean -Release; exit $LASTEXITCODE` | 0 | `notes/agent-runs/2026-09-28/pre_metrics_book_release_134601.log` |
| visual/PDF QA | `C:/Users/usuario/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe tools/agent/audit_book_pdf.py notes/agent-runs/2026-09-28/book-release/pyxcybsim-book.pdf notes/agent-runs/2026-09-28/book-release --render --pages 30,31,32,33,35,36,39,431,432,433,437,438,439,440,441` | 0 | `notes/agent-runs/2026-09-28/pre_metrics_book_release_qa_134733.log` |
| clean-host portable | `powershell -NoProfile -ExecutionPolicy Bypass -File dist/pre-metrics/harness/run_sandbox_gate.ps1 -Gate pre-metrics-d1p0 -Files C:\DesarrolloyDatos\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\dist\pre-metrics/artifacts/PyxCybSim-1.2.0-portable-win64-d1-pre-metrics.zip,C:\DesarrolloyDatos\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\dist\pre-metrics/artifacts/expected_d1_sha256.txt,C:\DesarrolloyDatos\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim/packaging/clean_host_acceptance.py -GuestScript d1p0_guest.ps1 -TimeoutMinutes 20` | 1 | `notes/agent-runs/2026-09-28/pre_metrics_d1_clean_host_131801.log` |
| clean-host portable | `pwsh -NoProfile -ExecutionPolicy Bypass -File dist/pre-metrics/harness/run_sandbox_gate.ps1 -Gate pre-metrics-d1p0 -Files C:\DesarrolloyDatos\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\dist\pre-metrics/artifacts/PyxCybSim-1.2.0-portable-win64-d1-pre-metrics.zip,C:\DesarrolloyDatos\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\dist\pre-metrics/artifacts/expected_d1_sha256.txt,C:\DesarrolloyDatos\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim/packaging/clean_host_acceptance.py -GuestScript d1p0_guest.ps1 -TimeoutMinutes 20` | 0 | `notes/agent-runs/2026-09-28/pre_metrics_d1_clean_host_pwsh_131824.log` |
| installer acceptance | `pwsh -NoProfile -ExecutionPolicy Bypass -File dist/pre-metrics/harness/run_sandbox_gate.ps1 -Gate pre-metrics-d2p0 -Files C:\DesarrolloyDatos\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\dist\pre-metrics/artifacts/PyxCybSim-1.2.0-portable-win64-d1-pre-metrics.zip,C:\DesarrolloyDatos\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\dist\pre-metrics/artifacts/expected_d1_sha256.txt,C:\DesarrolloyDatos\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\dist\pre-metrics/artifacts/PyxCybSim-1.2.0-installer-win64.exe,C:\DesarrolloyDatos\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\dist\pre-metrics/artifacts/PyxCybSim-1.1.99-TEST-FIXTURE-DO-NOT-DISTRIBUTE.exe,C:\DesarrolloyDatos\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\dist\pre-metrics/artifacts/expected_d2_sha256.txt,C:\DesarrolloyDatos\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\dist\pre-metrics/artifacts/expected_fixture_sha256.txt,C:\DesarrolloyDatos\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim/packaging/clean_host_acceptance.py,C:\DesarrolloyDatos\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim/packaging/d2_installer_checks.py,C:\DesarrolloyDatos\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim/packaging/verify_payload_equivalence.py -GuestScript d2p0_guest.ps1 -TimeoutMinutes 30` | 0 | `notes/agent-runs/2026-09-28/pre_metrics_d2_acceptance_132922.log` |
| installer input equivalence | `python packaging/verify_payload_equivalence.py dist/pre-metrics/artifacts/PyxCybSim-1.2.0-portable-win64-d1-pre-metrics.zip 21e38e3b06f4c2780681f820e42d60df947f9be4b475044797d8d6ffd4d52706 C:/PyxAcc/pm1-payload/PyxCybSim-1.2.0-portable` | 0 | `notes/agent-runs/2026-09-28/pre_metrics_d2_input_equivalence_132401.log` |
| installer input equivalence | `python E:/PyxCybSimAcceptance/kit/stage_d2_payload.py dist/pre-metrics/artifacts/PyxCybSim-1.2.0-portable-win64-d1-pre-metrics.zip dist/pre-metrics/artifacts/expected_d1_sha256.txt C:/PyxAcc/pm1-payload` | 0 | `notes/agent-runs/2026-09-28/pre_metrics_d2_staging_132316.log` |
| environment/preflight | `python tools/agent/env_check.py` | 0 | `notes/agent-runs/2026-09-28/pre_metrics_environment_132040.log` |
| portable-build | `python tools/agent/freeze_portable_candidate.py dist/pre-metrics/portable dist/pre-metrics/artifacts` | 0 | `notes/agent-runs/2026-09-28/pre_metrics_freeze_131533.log` |
| installer-build | `C:/Users/usuario/AppData/Local/Programs/Inno Setup 6/ISCC.exe /DPayloadDir=C:/PyxAcc/pm1-payload/PyxCybSim-1.2.0-portable /DOutDir=C:\DesarrolloyDatos\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\dist\pre-metrics\artifacts packaging/pyxcybsim_workbench.iss` | 0 | `notes/agent-runs/2026-09-28/pre_metrics_installer_build_132611.log` |
| installer-build | `C:/Users/usuario/AppData/Local/Programs/Inno Setup 6/ISCC.exe /DPayloadDir=C:/PyxAcc/pm1-payload/PyxCybSim-1.2.0-portable /DOutDir=C:\DesarrolloyDatos\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\dist\pre-metrics\artifacts /DAppVersion=1.1.99 /DOutputBase=PyxCybSim-1.1.99-TEST-FIXTURE-DO-NOT-DISTRIBUTE packaging/pyxcybsim_workbench.iss` | 0 | `notes/agent-runs/2026-09-28/pre_metrics_installer_upgrade_fixture_132720.log` |
| static | `pwsh -NoProfile -File tools/agent/audit_pre_metrics_closeout.ps1 -BookRoot C:/DesarrolloyDatos/Areas/PublicacionesYCharlas/Libros/Simulation -EvidenceRoot notes/agent-runs/2026-09-28` | 0 | `notes/agent-runs/2026-09-28/pre_metrics_integrated_static_135030.log` |
| static | `python -m ruff check --extend-ignore UP017 packaging/build_portable.py packaging/clean_host_acceptance.py tests/test_portable_experiments.py tests/gui/test_workbench_info_service.py tools/agent/freeze_portable_candidate.py` | 0 | `notes/agent-runs/2026-09-28/pre_metrics_new_code_hygiene_131624.log` |
| static | `python tools/agent/check_notes_lifecycle.py` | 0 | `notes/agent-runs/2026-09-28/pre_metrics_notes_lifecycle_134936.log` |
| visual/PDF QA | `C:/Users/usuario/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe tools/agent/audit_book_pdf.py C:/DesarrolloyDatos/Areas/PublicacionesYCharlas/Libros/Simulation/pyxcybsim/build/book/pyxcybsim-book.pdf notes/agent-runs/2026-09-28/book-baseline` | 0 | `notes/agent-runs/2026-09-28/pre_metrics_pdf_baseline_131919.log` |
| visual/PDF QA | `C:/Users/usuario/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe tools/agent/audit_book_pdf.py C:/DesarrolloyDatos/Areas/PublicacionesYCharlas/Libros/Simulation/pyxcybsim/build/book/pyxcybsim-book.pdf notes/agent-runs/2026-09-28/book-baseline --pages 31 32 33 34 35 36 431 432 433 437 438 439 440 441` | 2 | `notes/agent-runs/2026-09-28/pre_metrics_pdf_baseline_render_132055.log` |
| visual/PDF QA | `C:/Users/usuario/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe tools/agent/audit_book_pdf.py C:/DesarrolloyDatos/Areas/PublicacionesYCharlas/Libros/Simulation/pyxcybsim/build/book/pyxcybsim-book.pdf notes/agent-runs/2026-09-28/book-baseline --pages 31,32,33,34,35,36,431,432,433,437,438,439,440,441` | 0 | `notes/agent-runs/2026-09-28/pre_metrics_pdf_baseline_render_quoted_132109.log` |
| static | `python -m ruff check tools/agent/audit_book_pdf.py tools/agent/freeze_portable_candidate.py` | 0 | `notes/agent-runs/2026-09-28/pre_metrics_pdf_tool_hygiene_132344.log` |
| portable-build | `python packaging/build_portable.py --out dist/pre-metrics/portable --conda-prefix C:/DesarrolloyDatos/Areas/Working/Python/om_env` | 0 | `notes/agent-runs/2026-09-28/pre_metrics_portable_build_131317.log` |
| static | `python -m ruff check packaging/build_portable.py packaging/clean_host_acceptance.py tests/test_portable_experiments.py tests/gui/test_workbench_info_service.py` | 1 | `notes/agent-runs/2026-09-28/pre_metrics_ruff_131430.log` |
| sandbox/focused | `C:\DesarrolloyDatos\Areas\Working\Python\om_env\python.exe -m pytest -m sandbox and not slow -vv --tb short --maxfail=1 --basetemp .pytest_tmp -s` | 0 | `notes/agent-runs/2026-09-28/pytest_sandbox_all_testpaths_131306.log` |
| sandbox/focused | `C:\DesarrolloyDatos\Areas\Working\Python\om_env\python.exe -m pytest tests/test_portable_experiments.py tests/test_d2_installer_contract.py tests/gui/test_workbench_info_service.py tests/gui/test_workbench_explicit_project_root.py tests/gui/test_workbench_generation_installed_layout.py -m sandbox and not slow -vv --tb short --maxfail=1 --basetemp .pytest_tmp -s` | 0 | `notes/agent-runs/2026-09-28/pytest_sandbox_tests_test_portable_experiments.py_tests_test_d2_installer_contract.py_tests_gui_test_workbench_131222.log` |
