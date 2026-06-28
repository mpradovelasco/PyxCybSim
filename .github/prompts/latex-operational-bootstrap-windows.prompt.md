---
description: Bootstrap prompt for auditing Windows LaTeX tooling and generating the local PyxCybSim LaTeX operation prompt.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt Resolution Contract

- Canonical repository path: `.github/prompts/latex-operational-bootstrap-windows.prompt.md`.
- Short reference alias: `/latex-operational-bootstrap-windows`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/latex-operational-bootstrap-windows.prompt.md`.
- Apply this prompt under the active repository instructions.
- Use the WinEdt/MiKTeX briefing, `doc/winedt-agent-brief.md`, as the operational reference for tool discovery.
- This prompt creates a machine-specific local LaTeX operation route. It does not authorize book edits.

## Purpose

Use this prompt before substantive LaTeX book editing or compilation work in PyxCybSim when `.github/prompts/latex-operational-local.prompt.md` does not exist.

The workflow must:

- inspect the local Windows LaTeX environment;
- detect MiKTeX command-line tools;
- detect WinEdt if present;
- choose the safest available compilation route for this machine;
- validate that route with a temporary minimal LaTeX document only;
- generate `.github/prompts/latex-operational-local.prompt.md` with the validated machine-specific route;
- ensure `.github/prompts/latex-operational-local.prompt.md` is ignored by Git;
- avoid modifying real book sources, MiKTeX configuration, WinEdt installation files, or WinEdt local configuration unless explicitly approved by the user.

## Mandatory Local Prompt Policy

Before any substantive LaTeX book editing or compilation task, the agent must check for:

```text
.github/prompts/latex-operational-local.prompt.md
```

If it exists:

- read it and follow it;
- do not regenerate it automatically;
- do not rerun the bootstrap unless the user explicitly requests a refresh or the local prompt is clearly stale.

If it does not exist:

- run/follow this bootstrap prompt first;
- create it only after a successful temporary LaTeX probe;
- do not proceed to substantive book editing until the local prompt exists or the user explicitly accepts working without validated local LaTeX operations.

## Scope And Prohibitions

Allowed in this bootstrap:

- static inspection of repository instructions, prompt files, `.gitignore`, and the local LaTeX source folder shape;
- command discovery for MiKTeX and WinEdt;
- creating temporary probe files under `notes/agent-runs/<date>/latex-probe/` or another clearly temporary project-local path;
- compiling only the temporary minimal probe document;
- creating `.github/prompts/latex-operational-local.prompt.md` after successful probe validation;
- adding `.github/prompts/latex-operational-local.prompt.md` to `.gitignore` if missing.

Not allowed in this bootstrap:

- editing real book sources;
- writing inside `Docsources/` or `DocSources/` unless the user explicitly requests it;
- compiling the real book;
- modifying Python code, notebooks, `.experimentspec`, `.modelspec`, model code, or generated model modules;
- installing software or LaTeX packages without user approval;
- changing MiKTeX configuration without user approval;
- modifying WinEdt installation files under `%B`;
- modifying WinEdt local configuration under `%b` unless the user explicitly approves a user-local WinEdt change.

LaTeX environment failures must not be converted into project-code changes.

## LaTeX Source Folder Policy

Ask the user for the LaTeX source folder if it is not obvious from the task.

If the user does not specify a folder, assume:

```text
Docsources/
```

Notes:

- The folder is expected to be inside the repository but local-only and not versioned.
- Do not assume the LaTeX source folder is tracked by Git.
- On Windows, path casing may differ, for example `DocSources/`; record the actual detected spelling in the local prompt.
- Inspect only enough to identify `main.tex`, `chapters/`, bibliography files, and project structure. Do not edit these files during bootstrap.

Main file discovery policy:

1. Prefer an explicit user-provided main `.tex`.
2. Otherwise check `<source-folder>/main.tex`.
3. If multiple plausible main files exist, ask the user before choosing.
4. Do not compile the real main file during bootstrap.

## MiKTeX Discovery

Prefer direct MiKTeX command-line compilation for unattended agent operation when available.

Run these discovery commands from PowerShell and record command, exit code, tool path, and version output:

```powershell
pdflatex --version
latexmk --version
biber --version
bibtex --version
```

Use `Get-Command` or equivalent to record resolved executable paths when tools are in `PATH`.

If a tool is not found in `PATH`, search common MiKTeX locations such as:

```text
%LOCALAPPDATA%\Programs\MiKTeX\miktex\bin\x64\
C:\Program Files\MiKTeX\miktex\bin\
```

Do not install MiKTeX, install packages, enable on-the-fly installation, or modify MiKTeX settings unless explicitly approved by the user.

Preferred direct CLI probe:

```powershell
pdflatex -interaction=nonstopmode -halt-on-error main.tex
```

Possible full-project routes to record in the local prompt, depending on actual tool availability and project needs:

```text
pdflatex -> biber -> pdflatex -> pdflatex
pdflatex -> bibtex -> pdflatex -> pdflatex
latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex
```

Decide based on actual tool availability and evidence from the real project structure, but validate only with the temporary probe.

## WinEdt Discovery

Look for WinEdt, but do not assume it is in `PATH`.

Check typical paths:

```text
C:\CTEX\WinEdt\WinEdt.exe
C:\Program Files\WinEdt Team\WinEdt\WinEdt.exe
C:\Program Files\WinEdt Team\WinEdt 11\WinEdt.exe
```

If necessary, use controlled recursive searches:

```powershell
where /R "C:\Program Files" WinEdt.exe
where /R "C:\CTEX" WinEdt.exe
```

Record whether WinEdt is present and the detected path, but prefer direct MiKTeX CLI unless WinEdt is the safer or requested route.

Important WinEdt command-line mechanisms:

- switches:
  - `-V`: virgin mode, avoids restoring previous session state;
  - `-C`: allow multiple instances;
  - `-B`: base directory override, `%B`;
  - `-I`: local directory override, `%b`;
- final bracketed macros:
  - `[PDFTeXify]`;
  - `[SaveAllDoc; PDFTeXify; ViewPDF]`;
  - `[PDFTeXify; Exit]`;
  - `[Exit]`.

WinEdt is a GUI Windows application. It may not be suitable for fully unattended CI or headless operation. Use WinEdt CLI only if:

- WinEdt is installed;
- it can be invoked cleanly in the current desktop session;
- the user wants or benefits from WinEdt's configured `PDFTeXify` workflow;
- the command can run noninteractively in the current session.

WinEdt configuration policy:

- Inspect local user configuration only under `%b`, normally `%APPDATA%\WinEdt`.
- Avoid modifying `%B`, the WinEdt installation directory.
- `WinEdtEx.ini` under `%b` is the appropriate place for user-local macro declarations if a custom macro is ever explicitly approved.
- Do not create or edit custom WinEdt macros during bootstrap unless the user explicitly approves it.

## Workflow Decision Policy

Choose the safest available route:

1. Prefer MiKTeX direct CLI when `pdflatex` is available and can compile the temporary probe.
2. Prefer `latexmk` only if it is available and suitable for the project route.
3. Use WinEdt CLI only as a fallback or user-preferred alternative under the constraints above.
4. If no route validates, do not create a success local prompt.

For the local prompt, classify bibliography handling as one of:

- `no bibliography`;
- `BibTeX`;
- `Biber`;
- `unknown`.

Use evidence from real source inspection only, such as `references.bib`, `\bibliography`, `biblatex`, `.bcf`, `.bbl`, or project conventions. Do not modify book files while inspecting.

## Mandatory Temporary Probe

Before creating `.github/prompts/latex-operational-local.prompt.md`, validate the selected route with a temporary minimal document.

Create a temporary folder under a safe project-local path, for example:

```text
notes/agent-runs/<date>/latex-probe/
```

Create `main.tex` with exactly this minimal content:

```latex
\documentclass{article}
\begin{document}
PyxCybSim LaTeX operational probe.
\end{document}
```

Compile from the temporary folder using the selected route.

The probe must:

- not write inside `Docsources/`, `DocSources/`, or any real book source folder;
- not modify real book files;
- confirm that a PDF is produced;
- record exact command(s), working directory, executable path(s), exit code(s), log path(s), and output PDF path.

If the probe fails:

- do not create `.github/prompts/latex-operational-local.prompt.md` as a success prompt;
- report command, exit code, tool path, log path, likely cause, and minimum user action needed;
- do not change project code to compensate for environment failures.

## Local Prompt Contents

If the probe succeeds, create:

```text
.github/prompts/latex-operational-local.prompt.md
```

This file is machine-specific and must not be versioned.

It must include:

- Windows environment summary;
- LaTeX source folder default: `Docsources/`;
- actual detected source folder spelling, if any;
- detected MiKTeX tool paths and versions for `pdflatex`, `latexmk`, `biber`, and `bibtex`;
- detected WinEdt path, if any;
- chosen compilation route;
- exact compile command(s);
- working directory policy;
- main `.tex` discovery policy;
- bibliography policy: `no bibliography`, `BibTeX`, `Biber`, or `unknown`;
- log parsing and reporting policy;
- rule not to modify real book sources during environment checks;
- rule not to introduce soft/manual source line breaks inside ordinary `.tex`
  prose paragraphs; editors may wrap long source lines automatically, and
  source line breaks should be kept only when required for LaTeX parsing,
  semantics, structural readability, or environments where line breaks are part
  of the artifact;
- rule not to install software without user approval;
- rule not to edit WinEdt installation `%B`;
- rule to use `%APPDATA%\WinEdt` / `%b` only if user-local WinEdt changes are explicitly approved;
- validated probe command and date;
- validation PDF path;
- known limitations.

Recommended local prompt structure:

```markdown
# Local LaTeX Operational Prompt

Generated by `.github/prompts/latex-operational-bootstrap-windows.prompt.md` on <date>.

## Environment Summary
...

## Source Folder Policy
Default source folder: `Docsources/`.
Actual detected local folder: `<path-or-not-found>`.
This folder is local-only and must not be assumed to be tracked by Git.

## Detected Tools
...

## Chosen Route
...

## Validation Probe
...

## Operating Rules
...

## Known Limitations
...
```

## Git Ignore Requirement

Ensure `.gitignore` contains:

```gitignore
.github/prompts/latex-operational-local.prompt.md
```

Do not ignore `.github/prompts/latex-operational-bootstrap-windows.prompt.md`.

Verify with:

```powershell
git check-ignore -v .github/prompts/latex-operational-local.prompt.md
```

## Reporting Requirements

At the end of the bootstrap, report:

- files inspected;
- whether `Docsources/` or equivalent local source folder exists;
- detected MiKTeX tool paths and versions;
- detected WinEdt path, if any;
- chosen route and why;
- temporary probe folder;
- exact probe command(s), exit code(s), and PDF path;
- whether `.github/prompts/latex-operational-local.prompt.md` was created;
- whether `.gitignore` was updated;
- validation commands and exit codes;
- explicit confirmation that no real book sources, Python code, DSL files, notebooks, WinEdt installation files, or MiKTeX installation/configuration were modified.
