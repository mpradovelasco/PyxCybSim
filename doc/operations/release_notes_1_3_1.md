# PyxCybSim 1.3.1

The version date is **2026-12-12**. The qualified source commit is
`c38d5bc725879068e73e218f5bad952be1a312ee`.

## Corrections

- **Dosing and grouping.** Approximate boluses preserve duration and amount
  across time units. Automatically grouped delayed infusions contribute only
  during their scheduled interval in the linear and hybrid solvers.
- **Nonlinear state jumps.** The solver resumes integration from the physical
  event time and returns results on the requested reporting grid.
- **Sampled moments.** The observed profile and the integrated exponential tail
  use disjoint intervals. The tail starts at the last observation with its
  measured concentration and requires an admissible declining terminal fit.
- **Studies and examples.** Expert sweep nodes compile with their case order
  and metadata intact. The shipped `Sweep_Runners.ipynb` stores subject, therapy,
  and administration context as case metadata. ModelSpec CLI dry-run
  regressions again exercise the delivered linear and hybrid specification
  sources.

## DG03 compatibility change

An inadmissible `tail=True` request now raises `ValueError`. This includes
calls that omit the argument and use its default, even where an earlier
release silently returned a finite value. The policy covers the sampled
moment routes and the affected derived metrics, including extrapolated
`MRT_moments` and single-dose `Rbar_moments`. Use `tail=False` when the
intended estimand is the observed finite window. For an infinite-horizon
analysis, review the terminal samples and document the fit and its
admissibility. Reassess saved studies selectively when the affected
conditions apply and the result matters to the conclusion.
[Technical notice for 1.3.0](https://github.com/mpradovelasco/PyxCybSim/blob/main/doc/operations/known_issues_1_3_0.md)

## Windows x64 downloads and migration

Verify the portable ZIP, installer, or SOURCE ZIP against `SHA256SUMS.txt`.
Use `Get-FileHash -Algorithm SHA256 <file>` in PowerShell. Extract D1 into a
new writable directory and run `PyxCybSim-Workbench.cmd`. D2 installs per
user and launches from the Start menu. D2 is unsigned and subject to the
machine's Windows security policy.

For a D2 installation of **1.3.0**, close Workbench and back up your projects
and data. Move any additions you made inside the application directory to an
external folder. Uninstall 1.3.0, install 1.3.1 into a clean destination,
then reopen the project and verify its data. This is the verified migration
route from the public 1.3.0 installer.

Both formats use embedded Python 3.12.16. The Windows qualification covered
launch, installation, payload identity, representative corrective checks and
the shipped sweep tutorial. The tutorial produced 18 grouped results, six
per therapy. Use a compatible Jupyter environment for Workbench notebook cell
execution. External runtimes remain optional and retain their documented
requirements. See the [toolchain guide](https://github.com/mpradovelasco/PyxCybSim/blob/v1.3.1/INSTALL-TOOLCHAINS.md).

PyxCybSim is distributed free of charge under the BSD 3-Clause License, which
permits commercial use. SOURCE accompanies both Windows formats and includes
the corresponding sources, notices and replacement instructions.
[License](https://github.com/mpradovelasco/PyxCybSim/blob/v1.3.1/LICENSE) ·
[Third-party notices](https://github.com/mpradovelasco/PyxCybSim/blob/v1.3.1/THIRD_PARTY_NOTICES.md) ·
[Qt replacement](https://github.com/mpradovelasco/PyxCybSim/blob/v1.3.1/REPLACING-QT.md) ·
[lxml replacement](https://github.com/mpradovelasco/PyxCybSim/blob/v1.3.1/REPLACING-LXML.md)
