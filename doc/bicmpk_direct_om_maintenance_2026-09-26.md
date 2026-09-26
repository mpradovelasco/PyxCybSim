# biCmpPK bounded maintenance — 2026-09-26

> Historical investigation below is retained unchanged. Current disposition:
> **RESOLVED / REAL RUNTIME PASSED** after published CybSim promotion; the
> author has resumed Book Phase 8. See the post-promotion addendum below.

**Book Phase 8 remains PAUSED by the author.** No manuscript, CybSim source,
generated C, scientific equations or runtime defaults changed. Existing LTI
work is preserved. No commit/push or OM installation was performed.

## Baseline and synchronized sources

- PyxCybSim: `85726c924ca85d4632ed6b1e5b1a81300569d683`.
- simulation_books: `9298526e7b3b104755ee0def32455e3cb2aeab90`.
- CybSim workingMPV: `4955da55448b6703d80d4014e7b0afa7ff4ee936` (clean).
- OMC: `v1.28.0-dev.752+g997b1dbf27.cmake`.
- Current class: `CybSim.Test.PKmetricsOne.biCmpPK`.
- Source: `CybSim/Test/PKmetricsOne.mo`.
- Source SHA256: `9dd9e7eef281bc3385db0a259358b44389c570be33954525da5b53db32aa6297`.

CybSim relocation commit `4d97a949a9c0ac26e2936e2590d266ef212832e2` changed
the package location. Comparing its previous source with current HEAD shows
only the `within` change. Model equations are unchanged.

Updated active artifacts: `core/models_mo/om_model_knowledge.py`, tutorial
`direct_om_bicmpk_dose_override_demo.py`, `bicmpk/external_om_bicmpk_real_demo.py`,
`bicmpk/external_om_bicmpk_single_run.experimentspec`, cell 7 source of
`external_openmodelica_fmu_control_tutorial.ipynb`, and the four test fixtures
listed in the validation command below. The generated scaffold reads its sibling
specification dynamically: no embedded model class needs regeneration.

Archived/consolidated historical proofs, marked-test history and exploratory
`experiments/tests` records retain their historical identities. The active
design index links here. Notebook outputs were not manually altered and remain
historical, not current runtime evidence.

`tests/test_om_model_knowledge.py` now resolves the configured CybSim root,
explicitly skips an absent optional checkout, fails for an invalid explicitly
configured checkout, and fails for a present checkout missing the declared model
or containing a different hash. The repository-owned wrapper must exist and
match its hash. Regression tests cover these distinctions. The catalog remains
inert and importable without optional runtimes.

## Separate compilation failure and rejected workaround

Canonical validation of the corrected class passed load/existence/restriction/
check/instantiate: 387 equations and 387 variables. Real execution without flags
then failed compiling generated C: missing derived-record types including
`WaterPropRec` and `humanOrgALFNIL`. This is distinct from the previous missing
class and correct skip classification.

Testing the historical FMU workaround `-d=evaluateAllParameters` in an isolated
real session allowed both simulations to complete. However, OM explicitly warned
that it could not override `desk.Dose.m`. Requested m=1 and m=0.5 produced
identical `central.c[lvchems.MD]` curves: maximum absolute difference 0; both
peaks 0.0184756319224544. Time: 0–86400 s, 100 intervals. No output unit is
inferred here. **This workaround is rejected for the override tutorial.**

The diagnostic returns exit 1 / `OVERRIDE_NOT_DEMONSTRATED`. Real process
completion is not successful override validation. No production flag/default
was changed; these curves are not eligible for Phase 8 publication.

## Update candidate and next check

Live upstream inspection identified the 2026-09-24 correction
[`fd1b434ea2`: Declare structs of records built with modifiers](https://github.com/OpenModelica/OpenModelica/commit/fd1b434ea2b87d59c9746bbdb7f191b080289767).
It describes the missing-type signature observed here. Related commits
`f237fccce7` and `6ccc6102e7` repair record defaults and struct aliasing.
The [official Windows nightly index](https://build.openmodelica.org/omc/builds/windows/nightly-builds/64bit/),
queried directly on 2026-09-26, offers `1.28.0-dev-955-g291c3dac50`.
GitHub comparison confirms it includes `fd1b434ea2` (63 commits ahead, zero
behind). Issue 11776 is still open; that alone does not negate the newer fix.
Evidence: `notes/agent-runs/2026-09-26/bicmpk-upstream-evidence.json`.

At the pre-update checkpoint, the author planned to update OM manually. This was a strong source-based candidate,
**not yet a verified biCmpPK fix**. Afterwards, verify the actual compiler
version and repeat without flags, using a fresh output directory:

```powershell
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label bicmpk_updated_om --review-after 60 --hard-timeout 600 -- python -m tools.agent.diagnose_bicmpk_direct_om --output-dir notes/agent-runs/2026-09-26/bicmpk-updated-om
conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode real-runtime --only external_om_bicmpk_real_demo
```

Require genuine result files, finite curves, matching time grids, different dose
curves and no rejected-override warnings. Inspect initialization diagnostics and
results before declaring scientific validation. Phase 8 stays paused until the
author directs resumption. Direct OM publication results stay pending if needed.

## Validation record

Commands below use `conda run --no-capture-output -n om_env python` from the
repository root. Evidence paths are under `notes/agent-runs/2026-09-26/`.

- `tools/agent/run_tests.py --scope sandbox --paths tests/test_om_model_knowledge.py tests/test_om_wrapper_registry.py tests/test_om_external_runner.py tests/test_experiment_spec_external_parser.py tests/test_experiment_spec_external_execution.py`:
  exit 0, **94 passed**. Log:
  `pytest_sandbox_tests_test_om_model_knowledge.py_tests_test_om_wrapper_registry.py_tests_test_om_external_runne_111919.log`.
- `tools/agent/run_external_tutorials.py --mode fake-first`: exit 0, two passes;
  fake-first evidence only. `external_tutorials_fake-first_summary_112106.json`.
- `tools/agent/preflight_runtime.py modelica fmu`: exit 0; OMC dev.752,
  FMPy 0.3.20. Also recorded by the canonical real runner in
  `external_tutorials_preflight_modelica_fmu_112206.log`.
- `tools/agent/run_external_tutorials.py --mode real-runtime --only external_om_bicmpk_real_demo`:
  exit 1, real C compilation failure, not skip.
  `external_tutorials_real-runtime_summary_112213.json` and
  `external_tutorial_external_om_bicmpk_real_demo_112207.log`.
- `tools/agent/run_monitored.py --label bicmpk_evaluate_all_checked --review-after 60 --hard-timeout 600 -- python -m tools.agent.diagnose_bicmpk_direct_om --output-dir notes/agent-runs/2026-09-26/bicmpk-evaluate-all-checked --omc-flag=-d=evaluateAllParameters`:
  exit 1, real execution but rejected overrides.
  `bicmpk_evaluate_all_checked_112253.log`,
  `bicmpk-evaluate-all-checked/report.json` and preserved case results/logs.
- `tools/agent/inspect_notebook.py experiments/tutorial/external_openmodelica_fmu_control_tutorial.ipynb --errors --large-outputs`:
  exit 0, no saved error cells; static inspection only.
- `tools/agent/check_notebook_portability.py experiments/tutorial/external_openmodelica_fmu_control_tutorial.ipynb`:
  exit 0, no findings. Full execution not repeated; the actual real driver has
  already exposed the compiler blocker. No fallback is reported as real evidence.
- Earlier class validation: `p8-current-bicmpk/cybsim_validate_class_report.json`
  (exit 0); real simulation: `p8-current-bicmpk-real/cybsim_validate_class_report.json`
  (exit 2 / SOURCE_ERROR, now more precisely identified as C compilation).

Preserved contracts: scalar overrides are not dynamic inputs; explicit case
working directories, original time grid/model equations, unknown-unit caution
and explicit external outcome boundary. No book builds or publication work ran.

## Revalidation after the author's OM update — 2026-09-26

**Current conclusion: compiler blocker persists; Phase 8 remains PAUSED.**
Preflight and the actual OMPython session both report
`v1.28.0-dev.955+g291c3dac50.cmake`. The installed executable is
`C:/Program Files/OpenModelica1.28.0-dev-64bit/bin/omc.exe`, dated September 26.
Repository heads and the biCmpPK source hash remain those recorded above.
All revalidation used fresh sessions and **no compiler flags**.

The two-case diagnostic and the declarative real-runtime driver both fail
compiling generated C. The previous missing `WaterPropRec` declaration is now
emitted (as a typedef to `PropRec`), but the initialization C refers to these
five undeclared array types under `CybSim_Test_PKmetricsOne_biCmpPK_`:

- `myChemPropRec_array`
- `myBiochTissPropRec_array`
- `myBiochOrgPropRec_array`
- `myPhysOrgPropRec_array`
- `myTissProtRec_array`

Their associated allocation/access/retain/release helpers are also absent.
The first case's compiler log contains 64 errors, including those five missing
types and cascading lvalue/function-argument errors. For example, generated
`_06inz.c` allocates `myChemPropRec_array`, while the function header exposes
`myloadChemProp_myChemPropRec_array` for the corresponding function argument.
This is observed generated-code evidence; a complete upstream root-cause fix
has not been established. No generated C was patched.

An independent `.mos` reproduction loads the same unmodified CybSim package
and calls `checkModel` and `simulate` directly through `omc.exe`, bypassing both
OMPython and the PyxCybSim backend. `checkModel` passes (387 equations / 387
variables); compilation produces the same 64 errors and `resultFile = ""`.
OMC itself exits **0**, but this is explicitly classified as **failed real
simulation**, not success. No result `.mat` exists for this attempt.

The smaller diagnostic in `tools/agent/diagnose_om_record_arrays.py` exercises
separate record aliases and array arguments without CybSim. Its initial draft
had an invalid closed-enumeration redeclaration and was corrected to an open
enumeration in the diagnostic only. The corrected toy compiles and returns
the expected 5.0. Thus it is a passing control, **not a reduced reproduction**
of the biCmpPK failure. Do not present it as an upstream bug reproducer.

### Commands and evidence from the new compiler

Prefix for Python commands: `conda run --no-capture-output -n om_env python`.
Evidence directory: `notes/agent-runs/2026-09-26/`.

| Command suffix | Exit / classification | Evidence |
|---|---|---|
| `tools/agent/preflight_runtime.py modelica fmu` | 0; compiler dev.955, FMPy 0.3.20 | console and canonical runner preflight below |
| `tools/agent/run_monitored.py --label bicmpk_updated_om --review-after 60 --hard-timeout 600 -- python -m tools.agent.diagnose_bicmpk_direct_om --output-dir notes/agent-runs/2026-09-26/bicmpk-updated-om` | 1; real compilation failure, zero outcomes | `bicmpk_updated_om_113735.log`, `bicmpk-updated-om/report.json`, per-case `work/` logs |
| `tools/agent/run_external_tutorials.py --mode real-runtime --only external_om_bicmpk_real_demo` | 1; failed, not skipped or synthetic | `external_tutorials_real-runtime_summary_113835.json`, `external_tutorial_external_om_bicmpk_real_demo_113827.log`, `external_tutorials_preflight_modelica_fmu_113827.log` |
| `tools/agent/run_monitored.py --label bicmpk_omc_cli --review-after 60 --hard-timeout 180 -- "C:/Program Files/OpenModelica1.28.0-dev-64bit/bin/omc.exe" notes/agent-runs/2026-09-26/bicmpk-omc-cli/reproduce.mos` | process 0; **simulation failed**, empty resultFile | `bicmpk_omc_cli_114150.log`, `bicmpk-omc-cli/reproduce.mos`, `bicmpk-omc-cli/bicmpk_cli.log` |
| `tools/agent/run_monitored.py --label om_record_array_probe_v2 --review-after 60 --hard-timeout 120 -- python -m tools.agent.diagnose_om_record_arrays --output-dir notes/agent-runs/2026-09-26/om-record-array-probe-v2` | 0; real toy control passed; not biCmpPK evidence | `om_record_array_probe_v2_114107.log`, `om-record-array-probe-v2/report.json` |

The earlier 94 focused tests were not repeated: this turn changed no runtime,
catalog, model or specification code. The new diagnostic is validated by its
saved execution; `git diff --check` passes. CybSim remains clean; the existing
book working tree and LTI changes remain untouched. Only the diagnostic helper
and maintenance/roadmap records were added or updated this turn.

Next bounded compiler work, if requested: reduce the unmodified CybSim record
specialization pattern further or use the saved direct-OMC reproduction for an
upstream report. No issue was posted. Do not adopt `evaluateAllParameters`,
whose rejected-override evidence still disqualifies it for the tutorial.
Direct OM plot/text candidates remain pending. No Phase 8 publication output,
book build, commit or push was performed.

## Candidate replacement audit — MinimalModel and BiCompartmentPK

The author requested an ordered, unflagged evaluation of current tutorial
carriers while keeping Book Phase 8 paused. This is candidate validation only;
no tutorial, E4 listing, model or manuscript has been replaced.

### Live source and historical-evidence audit

Both candidate classes exist in the same clean CybSim HEAD recorded above:

- `CybSim.UseCases.Tutorial.Foundations.MinimalFrame.MinimalModel`, from
  `UseCases/Tutorial/Foundations/MinimalFrame.mo`, SHA256
  `7e1e3f1d8f3070750f28f6a00810f96c0ae881acb2bc3463a5e4603a967925cb`.
  One 1e-6 kg source pulse over 300 s feeds one receiving region; experiment
  annotation 0–3600 s, 30 s output interval, tolerance 1e-8, dassl.
- `CybSim.UseCases.Tutorial.Foundations.BiCompartmentPKFrame.BiCompartmentPK`,
  from `UseCases/Tutorial/Foundations/BiCompartmentPKFrame.mo`, SHA256
  `1ecfbc75f021ac5975191b928d1933e66fecff890b7706108a7d1bf510167833`.
  Source, central/peripheral compartments, exchange, operating desk and AUC;
  experiment annotation 0–86400 s, 600 s output interval, tolerance 1e-8, dassl.

The physical CybSim book's Chapter 2 uses MinimalModel. Its figure request and
pilot evidence identify the requested variables. The saved pilot manifest
`cybsim/figures/manifests/cybsim-book-figures-vertical-pilot.json` explicitly
records `--evaluateStructuralParameters=all -d=evaluateAllParameters`.
`tools/agent/_cybsim_book_figures.py` likewise applies those options. Historical
accepted evidence remains valid for its recorded configuration; it does not
establish a successful unflagged PyxCybSim execution today.

### Ordered gates and results

| Candidate / gate | Observed result |
|---|---|
| MinimalModel load, exists, restriction, checkModel, instantiateModel | PASS, exit 0; 103 equations / 103 variables |
| MinimalModel explicit OMSimulationRequest -> OMDirectRuntimeBackend -> run_om_external, no compiler flags or overrides | FAIL, exit 1; generated C compilation, 64 errors, no result MAT or ExternalSimulationOutcome |
| MinimalModel metadata-confirmed scalar override and two-case comparison | NOT RUN: baseline real-execution gate failed; no parameter selected |
| BiCompartmentPK load, exists, restriction, checkModel, instantiateModel | PASS, exit 0; 214 equations / 214 variables |
| BiCompartmentPK same explicit Python route, no compiler flags or overrides | FAIL, exit 1; same 64-error C signature, no result MAT or outcome |

Fresh session options were inspected. Only OMPython connection/locale options
were present (`-z`, `--interactive=zmq`, `--locale=C`); no evaluation flags were
requested or inherited. Time grids follow the live source annotations: 120
intervals for MinimalModel and 144 for BiCompartmentPK, with time_unit=s.
The current runtime rejects nonempty arbitrary `simulation_options`; the probe
therefore uses its existing compiler/runtime defaults and does not claim to
enforce the model annotation's tolerance. No API was extended to hide this limit.

MinimalModel requested `source.drugRate[1]`, `region.m[lvchems.Drug]` and
`region.so_c[lvchems.Drug]`. BiCompartmentPK requested `ivSource.drugRate[1]`,
`central.so_c[lvchems.Drug]` and `peripheral.so_c[lvchems.Drug]`. Extraction was
not reached. These are requested source-backed observables, not successful
runtime output evidence. No output units or scientific curves were inferred.

Both models extend `ModelBuilding.Interfaces.pbpkSingle`, which extends
`Utilities.biostretching`. That common base declares the five families of
records and parameter arrays implicated by all three failed models. The new
initialization C again references undeclared `myChemPropRec_array`,
`myBiochTissPropRec_array`, `myBiochOrgPropRec_array`, `myPhysOrgPropRec_array`
and `myTissProtRec_array` under each candidate's qualified name. Reducing the
number of PBPK components therefore does not remove this code-generation path.
This localizes a shared compatibility problem; it is not evidence that either
tutorial's scientific model is invalid.

### Saved-file validation commands

Prefix: `conda run --no-capture-output -n om_env python`; evidence under
`notes/agent-runs/2026-09-26/`.

1. `tools/agent/preflight_runtime.py modelica fmu`: exit 0, dev.955 confirmed.
2. `tools/agent/cybsim_validate_class.py CybSim.UseCases.Tutorial.Foundations.MinimalFrame.MinimalModel --cybsim-root CybSim --stages 'load,exists,restriction,check,instantiate' --run-id direct-om-minimal-static`:
   exit 0; `direct-om-minimal-static/cybsim_validate_class_report.json` and `.log`.
3. `tools/agent/run_monitored.py --label direct_om_minimal_v2 --review-after 60 --hard-timeout 300 -- python -m tools.agent.probe_direct_om_tutorial_candidates minimal --output-dir notes/agent-runs/2026-09-26/direct-om-minimal-unflagged-v2`:
   exit 1; `direct_om_minimal_v2_115255.log`, candidate `report.json` and `work/minimal.log`.
4. `tools/agent/cybsim_validate_class.py CybSim.UseCases.Tutorial.Foundations.BiCompartmentPKFrame.BiCompartmentPK --cybsim-root CybSim --stages 'load,exists,restriction,check,instantiate' --run-id direct-om-bicompartment-static`:
   exit 0; `direct-om-bicompartment-static/cybsim_validate_class_report.json` and `.log`.
5. `tools/agent/run_monitored.py --label direct_om_bicompartment --review-after 60 --hard-timeout 300 -- python -m tools.agent.probe_direct_om_tutorial_candidates bicompartment --output-dir notes/agent-runs/2026-09-26/direct-om-bicompartment-unflagged`:
   exit 1; `direct_om_bicompartment_115305.log`, candidate `report.json` and `work/bicompartment.log`.

The first MinimalModel attempt additionally exposed a diagnostic-helper
serialization error on immutable mappings after the real C compilation failed.
Only the helper serializer was repaired; the fresh `v2` run above completed its
report and confirmed the actual compiler failure. The first attempt is retained
as historical diagnostic evidence, not used as the final gate result.

### Editorial recommendation, conditional on runtime repair

MinimalModel remains the better primary E4 teaching candidate: it belongs to
the current tutorial surface and exposes a concise source/region/output chain.
BiCompartmentPK is a reasonable richer supporting example. **Neither is ready
to replace the executable example under the required unflagged gate today.**
Keep `Test.PKmetricsOne.biCmpPK` as a separate compatibility case; do not make
its repair a scientific dependency of the future tutorial. Switching to either
candidate alone, however, does not currently unblock real Direct OM.

No ParametricStudy probe, flags workaround, scalar-override selection, model
changes, tutorial replacements or publication outputs were made. The next
technical dependency is the shared record-array code-generation failure, not a
choice between these two carriers. Phase 8 remains PAUSED.

## Post-promotion resolution and author resume — 2026-09-26

This section supersedes the runtime-blocked status and conditional carrier
recommendation above; historical observations are not rewritten. The author
resumed Phase 8 and required the original biCmpPK E4 proof against the
published CybSim fix. All three remotes were fetched. CybSim `workingMPV`
was already clean at `3e67bbb3e67e18481764071c54ce62681668c39b`.
No CybSim source, generated C or runtime default was edited in this task.

Active model class/source/hash remain the synchronized `Test.PKmetricsOne`
identity listed above. The published change is in inherited record-array
declarations, so the model file's own hash alone cannot identify the dependency
fix. OpenModelica is `v1.28.0-dev.955+g291c3dac50.cmake`.

Fresh commands from PyxCybSim, all exit 0:

```powershell
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label phase8_bicmpk_promoted --review-after 60 --hard-timeout 600 -- python -m tools.agent.diagnose_bicmpk_direct_om --output-dir notes/agent-runs/2026-09-26/phase8-bicmpk-promoted
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label phase8_direct_om_demo --review-after 60 --hard-timeout 600 -- python -m experiments.tutorial.direct_om_bicmpk_dose_override_demo --output-dir notes/agent-runs/2026-09-26/phase8-direct-om-demo
conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode real-runtime --only external_om_bicmpk_real_demo
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_om_model_knowledge.py tests/test_om_wrapper_registry.py tests/test_om_external_runner.py tests/test_experiment_spec_external_parser.py tests/test_experiment_spec_external_execution.py
```

Logs under `notes/agent-runs/2026-09-26/`:

- `phase8_bicmpk_promoted_194039.log`: `REAL_EXECUTION_DIFFERENT_CURVES`.
- `phase8_direct_om_demo_194106.log`: `RESULT=PASSED`, real scalar override.
- `external_tutorial_external_om_bicmpk_real_demo_194119.log` and
  `external_tutorials_real-runtime_summary_194128.json`: one passed, zero
  skipped/failed. This separately exercises the declarative real driver.
- `pytest_sandbox_tests_test_om_model_knowledge.py_tests_test_om_wrapper_registry.py_tests_test_om_external_runne_194515.log`:
  **94 passed**, no source-provenance skip with this checkout present.

Two direct cases use `desk.Dose.m=1` and `0.5`, with distinct request
provenance and result files. Both return 101 finite values on the complete
0..86400 s grid. Maximum absolute trajectory difference:
`0.0184763165174969 kg/m3`. This establishes a nonzero difference, not a
universal quantitative dose-response law. Generated init XML marks the scalar
`isValueChangeable=true`; the selected central concentration is `kg/m3`.
The demo explicitly reports requested `central.c[chemicals.MD]` unavailable
and fallback to `central.c[lvchems.MD]`. Working directories, MAT results,
simulation commands and XML remain under the fresh run directories.
Book extraction adds SHA-256 identities without modifying those originals.

Compiler options are empty. Neither broad parameter-evaluation workaround is
a requirement. The independent upstream evaluation defect and previous
record-array probes remain compiler investigation history; LiverGut's separate
modeling problem is not repaired here. MinimalModel/BiCompartmentPK remain
possible future teaching alternatives, not replacements required by Phase 8.

Preserved contracts: scalar versus trajectory inputs, explicit backend/session,
case-local working directories, external outcome/dataset units and runner
injection. The only active production change here is current model knowledge;
focused tests now fail for stale sources in a present checkout rather than
silently passing. An entirely absent optional checkout is an explicit skip.
