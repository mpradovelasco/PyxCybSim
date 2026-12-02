# PyxCybSim 1.3.0

**Version date: December 1, 2026** (`2026-12-01`). This date identifies the
product version. Build and publication dates are recorded separately.

PyxCybSim is distributed free of charge under the BSD-3-Clause license, which
permits commercial use. Third-party components remain subject to their own
license terms.

## Workbench

- The validated workflows support opening external projects, navigating project
  contents, and restoring session state. Help describes the available menus,
  diagnostics, and operations.
- Source checks the contents and identity of regular files on local fixed NTFS
  volumes on Windows, preserves drafts when conflicts occur, and protects
  generated sources and installed resources. Review and Undo depend on file
  attribution and a verified file revision.
- Monitor retains the most recent valid result and keeps it available for export
  after a later failure, partial result, or cancellation. Experiment keeps the
  diagnostics from the most recent attempt.
- Notebooks support navigation, editing, and explicit cell execution with a
  persistent kernel. Notebook saving, kernel state, and result export are
  managed separately.

## AI assistance and scientific execution

- Codex Agent is optional. When the integration is available, it supports
  general project tasks, shell, Python, and Git tools, and change review.
  Codex-managed workflows and the SIWC path retain their respective contracts.
- The D1 and D2 Windows distributions are built without the Codex runtime.
  Workbench can run independently. Obtain Codex 0.167.1 for Windows and its
  official supporting components, then select **Codex › Optional Codex runtime…**
  to inspect the runtime or select its executable. D2 reports runtime
  availability during installation. You can add the runtime later without
  reinstalling PyxCybSim. [Official Codex 0.167.1 distribution](https://github.com/openai/codex/releases/tag/rust-v0.167.1)
- Codex Agent can use six PyxCybSim scientific operations covering discovery,
  inspection, validation, Bind/Lower, execution, and result queries. Their use
  depends on the project context and applicable permissions.
- Workbench provides assistance profiles for local HTTP, OpenAI, Gemini, and
  Groq. Availability depends on each profile's configuration, SDKs or services,
  and applicable permissions. Codex-managed uses its external integration.
  SIWC coverage is limited to the pilots and tests specified in the documentation.
- Workbench supports declarative `.modelspec` models and `.experimentspec`
  experiments. A version 1.2 experiment can resolve a model from a project's
  Modelica package and produce trajectories, datasets, and exports through
  qualified workflows.
- Scientific regression testing confirmed four LTI cases with five CSV files
  byte-for-byte identical to the P1-C reference, along with the TMDD case
  `DynamicNonlinearBaseline` and its two metrics. External execution evidence
  includes representative OpenModelica and FMU cases through the runner and
  the declarative workflow.

## Optional requirements and limitations

- Cell execution requires a compatible Jupyter environment. Opening, navigating,
  or restoring a notebook leaves cell execution under explicit user control.
- Compiling or running models directly with OpenModelica requires a compatible
  OpenModelica installation and the corresponding model libraries. The
  distributions include FMPy to run compatible 64-bit Windows FMUs. An FMU
  must contain code or binaries usable on the target machine and meet its own
  runtime requirements. Both distributions were verified with real FMI 2.0 and
  OpenModelica cases. OpenModelica is sensitive to deeply nested Windows paths.
  Qualification of the parallel execution path is pending. See the
  [runtime requirements](../../INSTALL-TOOLCHAINS.md).
- The timing window between renames, recovery behavior, and covered file systems
  for Source are documented in the
  [Source integrity report](../validation/workbench_source_integrity_b1.md).
  Power-loss durability is outside the scope of the verified guarantees.
- Codex-managed was verified with local synthetic cases in both distributions
  and one authenticated turn in D2 RC5. Separate records document historical
  D2-L RC2 coverage and limits on observing the effective model and using Undo.
  See the [installed-product qualification report](../validation/pyxcybsim_1_3_gate_f.md).

## Installation and migration from 1.2.0

Download either the D1 portable ZIP or the D2 installer for Windows x64, along
with the `SOURCE` ZIP and `SHA256SUMS.txt`. Compare the SHA-256 hash of your
chosen distribution with the entry for the same filename in the checksum file.
To calculate the hash in PowerShell, run `Get-FileHash -Algorithm SHA256 <file>`.

Consult `THIRD_PARTY_NOTICES.md` and the component replacement guides included
with the product. The `SOURCE` ZIP contains the corresponding sources, licenses,
and rebuilding instructions.

- **D1 portable distribution.** Extract the complete ZIP into a new writable
  directory, preserve its directory structure, and launch
  `PyxCybSim-Workbench.cmd`.
- **D2 per-user installer.** Run the installer and launch PyxCybSim Workbench
  from the Start menu. The installer is distributed without an Authenticode
  signature. Windows may show a SmartScreen warning or block the file depending
  on the machine's security policy. Verify the download source and SHA-256 hash
  before running it.
- **Migrating from 1.2.0 L7 RC13.** Close Workbench and make a verified backup
  of any projects, source files, results, profiles, personas, history, and other
  local data you want to keep. Move any files you created inside the application
  directory to a location outside it. Uninstall 1.2.0 and perform a clean
  installation of 1.3.0 into an available destination directory. Explicitly
  reopen the project and verify access to its data before removing the backup.
  A clean installation is the supported migration procedure from RC13.
