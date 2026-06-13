# V1.0 Phase 5L.5 Final Compile and Closure Report

## 1. Scope

This report closes the V1.0 phase 5L book/documentation stabilization pass. Phase 5L.5 was limited to final verification, full-book compilation, warning-class checks, remaining nomenclature/path searches, and closure reporting.

No new substantive book edits were required in this phase.

## 2. Local LaTeX route

The local operational route is documented in:

```text
.github/prompts/latex-operational-local.prompt.md
```

Selected route:

```text
Direct MiKTeX command-line compilation from DocSources/
```

Tool paths used:

```text
pdflatex.exe: C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe
biber.exe:    C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\biber.exe
bibtex.exe:   C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\bibtex.exe
latexmk.exe:  C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\latexmk.exe
WinEdt.exe:   C:\Program Files\WinEdt Team\WinEdt 11\WinEdt.exe
```

`latexmk` remains not selected because MiKTeX cannot find Perl on this machine. WinEdt is installed but not selected for agent builds. The book uses `minted`, so the selected full-book route includes `-shell-escape`.

## 3. Final compile commands and results

Commands were run from:

```text
DocSources/
```

Final command sequence:

```powershell
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\biber.exe" main
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
```

Results:

```text
pdflatex pass 1: exit 0
biber:          exit 0
pdflatex pass 2: exit 0
pdflatex pass 3: exit 0
```

Biber completed successfully. No package installation was requested.

## 4. PDF artifact

Generated artifact:

```text
DocSources/main.pdf
```

Final PDF details:

```text
Pages: 292
Size:  2,410,091 bytes
       approximately 2.298 MiB
```

`DocSources/` is ignored by Git, so the generated PDF and other build artifacts do not necessarily appear in ordinary `git status --short` output.

## 5. Fixed warning classes verified absent

The final log was searched for the fatal and fixed warning classes:

```powershell
rg -n "LaTeX Error|Package .* Error|Emergency stop|Fatal error|undefined references|multiply-defined labels|Token not allowed in a PDF string|Package fvextra Warning|Package csquotes Warning|float specifier changed" DocSources/main.log
```

Result:

```text
exit 1, no matches
```

Verified absent:

```text
LaTeX fatal errors
Package fatal errors
Emergency stop
Fatal error
undefined references
multiply-defined labels
hyperref PDF-string warnings
Package fvextra Warning
Package csquotes Warning
float specifier changed warnings
```

The phase 5L.3 fixes did not regress, and the phase 5L.4 float normalization remained clean.

## 6. Remaining accepted/deferred warnings

Final layout-warning counts:

```text
Overfull \hbox:  1
Overfull \vbox:  0
Underfull \hbox: 73
Underfull \vbox: 0
```

The remaining overfull hbox is minor:

```text
4.73581pt too wide
```

It is associated with a filename/path table cell in:

```text
DocSources/chapters/03_building_and_simulation_of_models.tex
```

This is accepted for V1.0 because further improvement would require local table/path presentation tuning rather than correcting a book-source error.

The remaining underfull hboxes are accepted/deferred. They are mostly caused by narrow table, listing, and code-column spacing where aggressive rewrites would be disproportionate and could reduce clarity.

## 7. Nomenclature status

The active book now uses the public project name:

```text
PyxCybSim
```

and the expanded form where appropriate:

```text
Python eXperiments for CybSim
```

Remaining `PKMetrics` / `PK Metrics` / `pkmetrics` hits were searched with:

```powershell
rg -n "PKMetrics|PK Metrics|pkmetrics|PKMetric|pkmetric" DocSources README.md doc --glob "!doc/archive/**"
```

Remaining hits are classified as follows:

```text
DocSources/chapters/08_pk_metrics.tex
  Scientific "PK metrics" topic and internal labels/refs; intentionally retained.

DocSources/chapters/00_introduction.tex
  Figure filenames/labels and visible PK metrics topic wording; intentionally retained.

DocSources/chapters/02_software_architecture.tex
DocSources/chapters/04_simulation_engines.tex
  Internal figure filenames, labels, or references; intentionally retained to avoid label/file churn.

DocSources/chapters/05_parametric_and_mc_studies.tex
  Code/API marker `_pkmetrics_preprocessed`; intentionally retained as technical content.

DocSources/references.bib
  Citation key `PKMetricsRepo`; key retained for citation stability. Visible title text was already updated.

DocSources/main.aux
DocSources/main.log
  Generated build artifacts.

DocSources/PKMetricsDesign_User.prj
DocSources/PKMetricsDesign_User.prj.bak
DocSources/Estructura/ChatGPT-BookPKMetrics.md
  Historical/project planning or provenance files.

doc/guia_operativa_agentes_pyxcybsim.md
  Historical filename references.

doc/pyxcybsim_book_v1_0_phase5l0_nomenclature_latex_audit.md
  Audit/provenance report.
```

No active visible stale project-name string requiring a phase 5L.5 edit was found.

## 8. Figure asset synchronization status

Phase 5L.2 synchronized the rendered figure assets used by the book:

```text
DocSources/figures/pkmetrics_workflow.svg
DocSources/figures/pkmetrics_workflow.png
DocSources/figures/pkmetrics_architecture.svg
DocSources/figures/pkmetrics_architecture.png
```

The book uses the rendered PNG assets. The SVG sources and PNG outputs were aligned so visible stale `PKMetrics` text in those figures is no longer present where the public project name should be shown.

The historical `pkmetrics_*` filenames remain unchanged intentionally.

## 9. `.experimentspec` chapter/status

The `.experimentspec` chapter is:

```text
DocSources/chapters/11_experimentspec_dsl.tex
```

Phase 5L.1 normalized repeated explicit text `minted` blocks by using the book's listing conventions, including the generic text-listing wrapper introduced for non-Python `.experimentspec`, CLI, grammar, and text snippets. Python snippets continue to use Python-highlighted listing environments.

The public `.experimentspec` source version documented for V1.0 is:

```text
VERSION: 1.0
```

The final check confirmed `VERSION: 1.0` wording in the chapter and active tutorial `.experimentspec` files.

## 10. Strict source-version and archive status

The active `.experimentspec` source-version policy remains:

```text
VERSION: 1.0
```

Legacy `.experimentspec` examples and development notes were already archived before this closure phase:

```text
experiments/archive/experiment_specs_legacy/
doc/archive/experimentspec_dev_notes/
```

The stale path/version search was:

```powershell
rg -n "experiments[/\\]experiment_specs|doc[/\\]pyxcybsim_experimentspec_|ExperimentSpec_Architecture_doc|EXPERIMENTSPEC_V0_1_IMPLEMENTATION_PLAN|VERSION:\s*0\.|V0\.1|V0\.2|V0\.3|V0\.4" DocSources README.md doc --glob "!doc/archive/**"
```

Remaining hits are audit/provenance records, generated build artifacts, or `.modelspec VERSION: 0.1` examples outside this `.experimentspec` stabilization scope. No active public `.experimentspec` V0.x source reference requiring a phase 5L.5 edit was found.

## 11. Files intentionally not touched

This closure phase did not modify:

```text
DocSources/**/*.tex
DocSources/figures/**
README.md
core/**
scripts/**
tests/**
experiments/**
notebooks
*.modelspec
*.experimentspec
source bundles
archives
MiKTeX configuration
WinEdt configuration
```

The only intentional file creation in this phase is this closure report:

```text
doc/pyxcybsim_book_v1_0_phase5l5_final_compile_report.md
```

## 12. Remaining known issues outside this phase

Known deferred or unrelated items:

```text
1 minor overfull hbox, accepted for V1.0.
73 underfull hbox warnings, accepted/deferred as layout cosmetics.
`.modelspec VERSION: 0.1` examples remain outside the `.experimentspec` V1.0 policy scope.
Historical/internal `pkmetrics_*` filenames and labels remain intentionally unchanged.
```

Known repository status items observed around this stabilization pass:

```text
deleted:   notes/model-spec-release-readiness-2026-06-05.md
untracked: doc/pyxcybsim_book_v1_0_phase5l0_nomenclature_latex_audit.md
```

This report is also expected to appear as untracked until staged.

Git may warn about an unreadable user attributes file:

```text
C:\Users\SILEX PRO/.config/git/attributes
```

That warning is external to the repository and was not modified.

## 13. Validation commands

Final compile:

```powershell
cd DocSources
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\biber.exe" main
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
& "C:\Users\SILEX PRO\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe" --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
```

Results:

```text
0, 0, 0, 0
```

Post-compile warning check:

```powershell
rg -n "LaTeX Error|Package .* Error|Emergency stop|Fatal error|undefined references|multiply-defined labels|Token not allowed in a PDF string|Package fvextra Warning|Package csquotes Warning|float specifier changed" DocSources/main.log
```

Result:

```text
exit 1, no matches
```

Layout-warning count:

```text
Overfull \hbox:  1
Overfull \vbox:  0
Underfull \hbox: 73
Underfull \vbox: 0
```

Nomenclature and stale-reference searches completed. Remaining hits were classified as scientific topic wording, internal labels/refs, filenames, citation keys, provenance/audit notes, generated build artifacts, or `.modelspec` material outside this phase.

Git validation is recorded in the final assistant response for this phase.

## 14. Closure conclusion

The PyxCybSim V1.0 book compiles successfully on this machine using the documented local MiKTeX route. The fixed non-layout warning classes remain absent. Float specifier warnings remain eliminated. Remaining layout warnings are accepted/deferred and do not block V1.0 closure.

The V1.0 book/documentation stabilization pass is ready to close from a LaTeX compilation and documentation-audit perspective.
