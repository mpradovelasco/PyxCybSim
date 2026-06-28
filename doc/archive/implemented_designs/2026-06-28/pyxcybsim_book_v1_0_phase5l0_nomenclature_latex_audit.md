# V1.0 Phase 5L.0 Audit - Book Nomenclature, Stale References, and LaTeX Readiness

## 1. Scope

This audit is limited to V1.0 phase 5L.0.  It inspects book and documentation
sources for old project nomenclature, stale references after the
`.experimentspec` V1.0 cleanup, and local Windows LaTeX operational readiness on
the current machine.

No book chapters, code, tests, notebooks, examples, `.modelspec` sources,
`.experimentspec` sources, archives, or source bundles were intentionally
modified in this phase.  The only created file is this report.

Inspected areas:

- `AGENTS.md`
- `.github/copilot-instructions.md`
- `.github/prompts/latex-operational-bootstrap-windows.prompt.md`
- `doc/guia_operativa_agentes_pyxcybsim.md`
- `doc/winedt-agent-brief.md`
- `DocSources/main.tex`
- `DocSources/preamble.tex`
- `DocSources/macros.tex`
- `DocSources/chapters/*.tex`
- `DocSources/references.bib`
- `DocSources/figures/`
- `DocSources/tables/`
- `README.md`
- `doc/`
- focused non-book scans in `scripts/`, `core/`, `tests/`, and `experiments/`

## 2. Local LaTeX Operational Status On This Machine

The machine-local prompt
`.github/prompts/latex-operational-local.prompt.md` does not exist.

The bootstrap prompt requires a successful isolated LaTeX probe before creating
that local prompt.  A first discovery attempt found MiKTeX tools in `PATH`, but
running several MiKTeX commands in the restricted sandbox attempted first-run
initialization under the user MiKTeX AppData tree and failed with access denied:

```text
path="C:\Users\SILEX PRO\AppData\Roaming\MiKTeX\2.9"
It seems that this is a fresh TeX installation.
Please finish the setup before proceeding.
```

Managed escalation was requested for MiKTeX version discovery, but the approval
reviewer rejected the action because unsandboxed MiKTeX first-run initialization
can create or modify user MiKTeX configuration.  That side effect is outside
this audit phase unless explicitly approved by the user.

As a result:

- no temporary LaTeX probe document was created;
- no full book compile was attempted;
- `.github/prompts/latex-operational-local.prompt.md` was not created;
- no MiKTeX or WinEdt configuration was edited.

Detected tool paths:

| Tool | Path | Version evidence | Status |
|---|---|---|---|
| `pdflatex.exe` | `C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe` | file metadata: ProductVersion `26.2`, FileVersion `4.26.0 (1.40.29)` | present, not probe-validated |
| `latexmk.exe` | `C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\latexmk.exe` | file metadata available, version command timed out during first-run/init behavior | present, not probe-validated |
| `biber.exe` | `C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\biber.exe` | file metadata available, version command timed out during first-run/init behavior | present, not probe-validated |
| `bibtex.exe` | `C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\bibtex.exe` | `MiKTeX-BibTeX 4.2 (MiKTeX 26.2)` | present |

Detected WinEdt path:

```text
C:\Program Files\WinEdt Team\WinEdt 11\WinEdt.exe
```

Source-folder and book-tooling evidence:

- Actual source folder spelling: `DocSources/`.
- Main file: `DocSources/main.tex`.
- Bibliography: `biblatex` with `backend=biber` and
  `\addbibresource{references.bib}` in `DocSources/preamble.tex`.
- Minted is used through `\usepackage[cache=true]{minted}`; the full book route
  therefore likely requires `-shell-escape` unless the existing minted cache is
  deliberately relied upon.
- Prior build artifacts exist under `DocSources/`, including `main.pdf`,
  `main.bcf`, `main.bbl`, `main.blg`, `main.log`, `main.run.xml`, and
  `_minted/`.
- `.gitignore` already ignores
  `.github/prompts/latex-operational-local.prompt.md`.

Recommended local LaTeX status decision:

- Treat local LaTeX as **tool-discovered but not operationally validated** on
  this machine.
- Before any future full compile or layout pass, obtain explicit user approval
  either to let MiKTeX finish first-run user setup outside Codex or to run the
  minimal bootstrap probe with the possible user AppData initialization side
  effect.
- After that approval/setup, rerun the bootstrap exactly and create
  `.github/prompts/latex-operational-local.prompt.md` only after the minimal
  probe succeeds.

## 3. Summary Of PKMetrics/PyxCybSim Nomenclature Findings

Active book source scan for
`PKMetrics|PK Metrics|pkmetrics|PKMetric|pkmetric` found 125 matches in
`DocSources/main.tex`, `preamble.tex`, `macros.tex`, `references.bib`, and
`DocSources/chapters/`.

Distribution in active book sources:

| File | Matches | Main classification |
|---|---:|---|
| `DocSources/chapters/00_introduction.tex` | 4 | figure file/label names and visible "PK Metrics" chapter node |
| `DocSources/chapters/02_software_architecture.tex` | 3 | figure file/label names |
| `DocSources/chapters/04_simulation_engines.tex` | 2 | figure label references |
| `DocSources/chapters/05_parametric_and_mc_studies.tex` | 2 | internal marker `_pkmetrics_preprocessed` |
| `DocSources/chapters/08_pk_metrics.tex` | 111 | mostly LaTeX labels and references with `pkmetrics` prefixes |
| `DocSources/references.bib` | 3 | bibliography entry still named/titled `PKMetrics` |

Additional non-chapter/book-adjacent matches:

| Area | Matches | Main classification |
|---|---:|---|
| `doc/guia_operativa_agentes_pyxcybsim.md` | 2 | historical document filename `Ayuda_IA_PKMetrics.md` |
| `DocSources/figures/*.svg` | 2 | visible SVG text in source assets |
| `DocSources/PKMetricsDesign_User.prj*` | 4 | WinEdt/project provenance paths |
| `DocSources/Estructura/ChatGPT-BookPKMetrics.md` | 2 | planning/provenance note |
| `core/metrics/*.py` | 4 | code/API provenance references to `CybSimPKMetrics` |

Important interpretation:

- Visible prose has already mostly moved to `PyxCybSim`.
- The largest remaining book cluster is not visible prose; it is label names
  such as `sec:pkmetrics_*`, `eq:pkmetrics_*`, and `tab:pkmetrics_*`.
- The visible public-facing stale items are concentrated in figures/assets,
  bibliography metadata, the title expansion, and a small number of path/name
  examples.

## 4. Chapter-By-Chapter Audit

| Chapter path | Approx. stale/PKMetrics hits | Mechanical vs conceptual | Old examples/paths? | Polish level |
|---|---:|---|---|---|
| `DocSources/chapters/00_introduction.tex` | 4 | Mostly mechanical for figure asset/label names; visible "PK Metrics" is a chapter/topic label, not old project name | Uses `pkmetrics_workflow.png`; SVG source still says `PKMetrics` | Moderate because introduction/title/figures are public-facing |
| `DocSources/chapters/01_mathematical_foundations.tex` | 0 | No nomenclature action identified | No | Minor |
| `DocSources/chapters/02_software_architecture.tex` | 3 | Mechanical for figure file/label names; figure source needs visual asset review | Uses `pkmetrics_architecture.png`; SVG source title says `PKMetrics software architecture` | Moderate |
| `DocSources/chapters/03_building_and_simulation_of_models.tex` | 0 PKMetrics hits; 2 true `VERSION: 0.1` examples | Conceptual classification needed because these are `.modelspec`, not `.experimentspec`, source versions | No `.experimentspec` archive references found | Moderate; keep model-spec semantics unless model-spec version policy changes |
| `DocSources/chapters/04_simulation_engines.tex` | 2 | Label/reference-only; likely mechanical if labels are renamed | No stale paths found | Minor |
| `DocSources/chapters/05_parametric_and_mc_studies.tex` | 2 | Code/API reference to `_pkmetrics_preprocessed`; requires technical decision before renaming | No stale paths found | Moderate because it names an internal marker |
| `DocSources/chapters/06_dosing_events_and_datasets.tex` | 0 | No nomenclature action identified | No | Minor |
| `DocSources/chapters/07_study_api_standard_studies.tex` | 0 | No nomenclature action identified | No | Minor |
| `DocSources/chapters/08_pk_metrics.tex` | 111 | Mostly LaTeX label namespace, not public-facing project name | No stale archive path found | Moderate if label namespace cleanup is desired; minor if labels may remain |
| `DocSources/chapters/09_r_integration.tex` | 0 PKMetrics hits in active search | No project-name replacement needed; PKNCA wording should be handled in a later PKMetrics-specific phase | No stale archive path found | Minor for nomenclature, separate PK/NCA review deferred |
| `DocSources/chapters/10_modelica_integration.tex` | 0 | No nomenclature action identified | No | Minor |
| `DocSources/chapters/11_experimentspec_dsl.tex` | 0 PKMetrics hits; `VERSION: 1.0` only for `.experimentspec` examples | Already aligned with strict V1.0 policy | Active tutorial paths use `experiments/tutorial/` | Minor |

Book front matter:

- `DocSources/main.tex` title uses `PyxCybSim`, but the expansion currently says
  `Python eXperiments for Cyborgs modeling and Simulation`.  The requested
  expanded form is `Python eXperiments for CybSim`; this is a public-facing
  replacement candidate.
- `DocSources/preamble.tex` PDF title uses `PyxCybSim` and appears current.

## 5. Stale Path/Reference Audit After `.experimentspec` Archiving

Current active `.experimentspec` book chapter paths appear correct:

- `DocSources/chapters/11_experimentspec_dsl.tex` references
  `experiments/tutorial/specchap/01_lti_fixed_dose_datasets.experimentspec`,
  the matching generated `.py`, and the matching `.ipynb`.
- The same chapter describes the V1.0 tutorial set under
  `experiments/tutorial/specchap/`.
- Tutorial `.experimentspec` files under `experiments/tutorial/specchap/` all
  declare `VERSION: 1.0`.
- `experiments/experiment_specs/` no longer exists.
- `experiments/archive/experiment_specs_legacy/` exists and contains the
  archived legacy examples.

Remaining non-archive stale-path hits are mainly in the previous cleanup audit:

- `doc/pyxcybsim_experimentspec_v1_0_phase5i_strict_version_doc_cleanup_audit.md`
  still records `experiments/experiment_specs/`,
  `ExperimentSpec_Architecture_doc`, and
  `EXPERIMENTSPEC_V0_1_IMPLEMENTATION_PLAN`.

Classification: historical/internal note.  It should not be rewritten as public
V1.0 documentation, but it may be archived or explicitly marked as superseded in
a later documentation cleanup phase.

README path issues:

- `README.md` uses the current project name, but its editable-install examples
  still show `C:\DESARROLLOYDATOS\Areas\ProyectosNoFinanciados\PyxCybSim`,
  which omits the current `SciSimulationIDE` path segment on this machine.
- `README.md` also contains `C:PathtoCybSim`, which is a placeholder typo rather
  than a usable Windows path.

Classification: stale path/documentation examples.  Update later, not in this
audit phase.

## 6. Old `.experimentspec` Version-Reference Audit

The active `.experimentspec` chapter is aligned with strict V1.0:

- `DocSources/chapters/11_experimentspec_dsl.tex` contains `VERSION: 1.0`
  references and explicitly says earlier development literals should not be
  used in new examples.
- No `VERSION: 0.x` `.experimentspec` example was found in that chapter.
- `experiments/tutorial/*.experimentspec` all use `VERSION: 1.0`.

Old-version hits in active book sources are not `.experimentspec` source
versions:

- `DocSources/chapters/03_building_and_simulation_of_models.tex` contains
  `VERSION: 0.1` in two `.modelspec` examples.
- `DocSources/chapters/02_software_architecture.tex` and
  `DocSources/chapters/03_building_and_simulation_of_models.tex` discuss the
  `v0.1` declarative model-spec layer.

Classification: code/API/source-family reference.  Do not change during this
audit.  A separate model-spec version policy decision would be needed before
rewording these.

Old `.experimentspec` version hits in non-archive `doc/` are concentrated in
`doc/pyxcybsim_experimentspec_v1_0_phase5i_strict_version_doc_cleanup_audit.md`.
Classification: historical/internal note; it can remain for provenance or be
archived later.

## 7. References That Should Remain Historical

These should not be blindly replaced:

- `doc/guia_operativa_agentes_pyxcybsim.md` references
  `Ayuda_IA_PKMetrics.md` as a historical document filename.
- `core/metrics/moments.py` references `CybSimPKMetrics` sections/equations as
  mathematical provenance.
- `core/metrics/ltimetrics.py` references the `CybSimPKMetrics` matrix
  convention.  This is provenance for the `K[j,i] = k_{i->j}` convention.
- `DocSources/PKMetricsDesign_User.prj` and `.bak` appear to be WinEdt/project
  provenance files with old external paths.
- `DocSources/Estructura/ChatGPT-BookPKMetrics.md` appears to be a planning note
  rather than active book narrative.
- Prior audit documents under `doc/` and `doc/archive/` that discuss old
  `.experimentspec` versions and folders should remain historical unless they
  are explicitly consolidated or archived.

## 8. Recommended Replacement Policy

Use `PyxCybSim` as the public project name.

Use `Python eXperiments for CybSim` as the expanded form.

Recommended classifications:

| Case | Policy |
|---|---|
| Public-facing old project name in title, abstract, preface, captions, visible figure text, README, or active docs | Replace `PKMetrics` with `PyxCybSim` or the expanded form as context requires |
| Visible figure text saying `PKMetrics` | Update the source asset and regenerated rendered asset in a later figure-safe phase |
| Bibliography entry for the current repository | Rename key/title from `PKMetricsRepo` / `PKMetrics Project Repository (local)` to a PyxCybSim form, unless old key stability is needed for citations |
| LaTeX labels such as `sec:pkmetrics_*` | Optional mechanical cleanup only; not public-facing, but broad label renaming should be done as a separate LaTeX-reference phase |
| `PK Metrics` as the scientific topic/chapter name | Usually keep; this is not the old project name |
| `_pkmetrics_preprocessed` internal marker | Do not rename in book text unless the code/API marker is also deliberately renamed |
| `CybSimPKMetrics` in metric code/docs | Preserve as provenance, possibly with wording such as "formerly documented in CybSimPKMetrics" if exposed to public prose |
| Archived/internal notes | Leave unchanged or archive/consolidate; do not rewrite historical evidence |

## 9. Recommended Polish Phases

Recommend multiple small phases rather than one broad rewrite:

1. **5L.1 nomenclature replacement only**
   - Update public-facing project name and expansion.
   - Fix `DocSources/main.tex` expanded subtitle.
   - Update visible figure SVG text and rendered assets only if the phase allows
     asset regeneration.
   - Update bibliography current-repository metadata.

2. **5L.2 stale paths/version references**
   - Update README path examples and placeholder path.
   - Decide whether non-archive prior audit documents remain active, get
     archived, or are marked superseded.
   - Confirm no public docs reference `experiments/experiment_specs/` as active.
   - Leave `.modelspec VERSION: 0.1` unchanged unless a model-spec version
     policy phase is opened.

3. **5L.3 LaTeX labels/references/warnings**
   - Decide whether to rename `pkmetrics` label namespaces.
   - Run a real book compile after the local LaTeX prompt is validated.
   - Address undefined references, duplicate labels, citation warnings, and
     bibliography warnings only after compile evidence exists.

4. **5L.4 layout/overfull boxes**
   - Handle overfull boxes, table widths, figure placement, and minted/code
     wrapping based on compile logs.

5. **5L.5 final compile/report**
   - Run the validated local compile route.
   - Report command sequence, exit codes, PDF path, warnings, and known
     residual issues.

This split is recommended because the remaining work spans distinct risk
classes: public prose, figure assets, internal LaTeX labels, README/local paths,
historical documentation, and machine-specific LaTeX validation.

## 10. Risks And Open Decisions

- The local LaTeX route is not validated.  MiKTeX appears installed, but
  first-run user setup is incomplete or blocked in the restricted sandbox.
- Creating `.github/prompts/latex-operational-local.prompt.md` should wait until
  the bootstrap probe succeeds.
- The book uses `minted`; full compilation likely needs `-shell-escape` unless
  the existing `_minted/` cache is intentionally reused.
- Renaming LaTeX labels from `pkmetrics_*` to `pyxcybsim_*` is not semantically
  necessary, but if done it should be a single controlled reference phase.
- Figure source assets still contain visible `PKMetrics` text.  Updating the SVG
  without regenerating matching PNG/PDF assets would leave inconsistent outputs.
- `.modelspec VERSION: 0.1` is a separate source-family policy issue and should
  not be conflated with `.experimentspec VERSION: 1.0`.
- Prior audit documents in non-archive `doc/` still contain obsolete
  `.experimentspec` paths and versions as historical findings.  Decide whether
  these remain public docs or move to archive.
- The README contains machine-specific or stale checkout path examples that
  should be generalized or updated later.

## 11. Validation Commands

Commands executed during the audit:

```powershell
Get-Content -Raw -LiteralPath '...\AGENTS.md'
Get-Content -Raw -LiteralPath '...\.github\copilot-instructions.md'
Get-Content -Raw -LiteralPath '...\doc\guia_operativa_agentes_pyxcybsim.md'
Get-ChildItem -LiteralPath '...\.github\prompts' | Select-Object -ExpandProperty Name
Get-Content -Raw -LiteralPath '...\.github\prompts\latex-operational-bootstrap-windows.prompt.md'
Get-Content -Raw -LiteralPath '...\doc\winedt-agent-brief.md'
Get-Command pdflatex -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source
pdflatex --version
Get-Command latexmk -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source
latexmk --version
Get-Command biber -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source
biber --version
bibtex --version
git -C '...\PyxCybSim' check-ignore -v .github/prompts/latex-operational-local.prompt.md
rg -n "PKMetrics|PK Metrics|pkmetrics|PKMetric|pkmetric" DocSources README.md doc
rg -n "PyxCybSim|Python eXperiments for CybSim|CybSim" DocSources README.md doc
rg -n "experiments[/\\]experiment_specs|doc[/\\]pyxcybsim_experimentspec_|ExperimentSpec_Architecture_doc|EXPERIMENTSPEC_V0_1_IMPLEMENTATION_PLAN" DocSources README.md doc --glob "!doc/archive/**"
rg -n "VERSION:\s*0\.|V0\.1|V0\.2|V0\.3|V0\.4|0\.1\.1|0\.2|0\.3|0\.4" DocSources README.md doc --glob "!doc/archive/**"
rg -n "from pkmetrics|import pkmetrics|pkmetrics\.|/pkmetrics|\\pkmetrics|PKMetrics" DocSources README.md doc scripts core tests --glob "!doc/archive/**" --glob "!experiments/archive/**"
```

Final validation commands to run after creating this report:

```powershell
git diff --check
git status --short
```

Expected validation interpretation:

- `git diff --check` should pass with exit code 0.
- `git status --short` should show this report as the only intentional created
  file, plus any pre-existing repository state that was already present before
  this audit.
