# Roadmap: Real External Model Examples and Tutorial Taxonomy

Status: Phases 1-6 complete; roadmap complete
Last updated: 2026-06-26
Recommended executor prompt: `.github/prompts/action-execute-roadmap-phases.prompt.md`
Default execution mode: `ROADMAP_EXECUTION_MODE = stop_after_each_phase`

## Purpose

This living roadmap tracks the documentation and tutorial cleanup for the two
external-model chapters:

- `DocSources/chapters/10_modelica_integration.tex`
- `DocSources/chapters/11_experimentspec_dsl.tex`

The objective is to make the external-model workflow clear for a human reader:

```text
.experimentspec source
  -> generated scaffold, regenerable, not hand-edited
  -> runtime driver, human-maintained and executable
  -> optional tutorial notebook
```

The roadmap also separates fake-first teaching examples from real-runtime
examples so that `experiments/tutorial/` remains understandable.

## Current Context

The repository already contains:

- a real FMU artifact:
  `core/models_mo/models/fmu/Ryu2022/CybSim_UseCases_Papers_PBPK_frmRyu2022_fullMod.fmu`;
- a real/skip-friendly FMU API tutorial:
  `experiments/tutorial/external_fmu_roundtrip_demo.py`;
- a real/skip-friendly Direct OpenModelica scalar override tutorial:
  `experiments/tutorial/direct_om_bicmpk_dose_override_demo.py`;
- a real/skip-friendly Direct OpenModelica wrapper smoke:
  `experiments/tutorial/direct_om_combitimetable_wrapper_demo.py`;
- fake-first external `.experimentspec` tutorials:
  `experiments/tutorial/fake_first/external_experimentspec_single_run_demo.py`;
  `experiments/tutorial/fake_first/external_expression_input_trajectory_wrapper_demo.py`.

The documentation gap is that the real API examples in chapter 10 are not
connected end-to-end to real `.experimentspec` examples in chapter 11. The
chapter 11 external examples emphasize fake-first execution and do not yet
explain scaffold versus runtime driver strongly enough.

## Target Capability

After this roadmap is executed, both chapters should present real, end-to-end
examples for the two main external routes:

1. FMU route:
   real Ryu2022 FMU -> `.experimentspec` -> generated scaffold -> real runtime
   driver -> execution and result summary.
2. Direct OpenModelica route:
   real `CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK` model ->
   `.experimentspec` -> generated scaffold -> real runtime driver -> execution
   and result summary or visualization.

The chapters should also explain where fake-first examples live, why they
exist, and how they differ from real-runtime examples.

## Non-goals

- Do not silently change FMU, OpenModelica, solver, time-grid, event, dose,
  input-trajectory, ZOH, export, or metric semantics.
- Do not hand-edit generated scaffolds except by regenerating them from their
  `.experimentspec` source.
- Do not require FMPy, OMPython, OpenModelica, or a local CybSim runtime for
  ordinary sandbox validation.
- Do not reorganize unrelated internal V1.0 tutorial examples.
- Do not introduce dataset, metric, or scenario orchestration logic into the
  Modelica/FMU adapter layer.

## Affected Layers

- Documentation: chapters 10 and 11.
- Declarative experiment specs: external `.experimentspec` sources.
- Generated runner scaffolds: derived `.py` files from
  `scripts/experimentspec_generate.py`.
- Runtime tutorial drivers: maintained scripts that inject fake or real
  backend runners.
- External model layer: used through existing public APIs only.
- Tooling: `tools/agent/run_external_tutorials.py`.
- Tests: focused tutorial/tooling tests only.

## Architectural Contract

Generated external scaffolds are derived artifacts. They should be regenerated
with:

```powershell
conda run --no-capture-output -n om_env python scripts/experimentspec_generate.py experiments/tutorial/<name>.experimentspec --overwrite
```

They should not contain tutorial-specific runtime policy. Runtime-specific
behavior belongs in a separate maintained driver, for example:

```python
from core.models_mo.external_runner import run_fmu_external
import external_fmu_ryu2022_single_run as scaffold

result = scaffold.run(fmu_runner=run_fmu_external)
```

For Direct OpenModelica:

```python
from core.models_mo.om_runtime import run_om_external
import external_om_bicmpk_single_run as scaffold

result = scaffold.run(om_runner=run_om_external)
```

Drivers should handle runtime preflight, skip/fail reporting, optional dose
tables, summaries, plots, and tutorial ergonomics. The `.experimentspec` remains
the declarative source of truth.

## Phase Tracker

| Phase | Status | Result summary | Validation summary |
|---|---|---|---|
| Phase 1 - Tutorial taxonomy and fake-first relocation | complete | Moved fake-first external tutorial scripts/notebooks under `experiments/tutorial/fake_first/` and updated active chapter, test, task, and agent-tool references. | Passed focused sandbox tests, moved-script fake-first tutorial execution, notebook inspections, and `git diff --check`. |
| Phase 2 - Real FMU declarative example | complete | Added a real Ryu2022 FMU `.experimentspec`, generated its scaffold, added a maintained real-runtime driver, and covered the contract with a focused sandbox test. | Passed focused sandbox tests, roadmap external tooling suite, runtime preflight, and real FMU driver execution. |
| Phase 3 - Real Direct OM declarative example | complete | Added a real biCmpPK Direct OM `.experimentspec`, generated its scaffold, added a maintained real-runtime driver, and covered the contract with a focused sandbox test. | Passed focused sandbox tests, roadmap external spec suite, runtime preflight, and real Direct OM driver execution. |
| Phase 4 - Chapter 11 rewrite/additions | complete | Added a clear chapter 11 source-to-scaffold-to-runtime-driver section and connected the real FMU and Direct OM examples to the golden-example catalog. | Passed `git diff --check` and required chapter-content `rg` validation. |
| Phase 5 - Chapter 10 cross-link additions | complete | Added chapter 10 cross-links from the API/runtime narrative to the two real declarative external examples and clarified the fake-first versus real-runtime roles. | Passed `git diff --check`, required chapter-content `rg` validation, and a full LaTeX build. |
| Phase 5a - Audit chapters 10/11 against Phase 4/5 requirements | complete | Audited the chapter 10 and 11 edits against the original Phase 4/5 requirements; found that chapter 11 contains the right material but not the requested explicit section structure and that chapter 10 has useful cross-links with some redundancy to consolidate. | Passed static roadmap/content audit validation and `git diff --check`. |
| Phase 5b - Correct chapters 10/11 from Phase 5a audit | complete | Expanded chapter 11 into explicit scaffold/runtime-driver, real FMU end-to-end, real Direct OpenModelica end-to-end, and fake-first-location sections; consolidated chapter 10 cross-links so it remains the API/runtime chapter. | Passed `git diff --check`, required chapter-content `rg` validation, and a full LaTeX build. |
| Phase 6 - Tooling and real-runtime tutorial plan | complete | Updated `tools/agent/run_external_tutorials.py` so `--mode fake-first` is limited to fake-first contract tutorials and `--mode real-runtime` includes the real declarative Ryu2022 FMU and biCmpPK Direct OpenModelica drivers alongside existing runtime smokes. | Passed focused sandbox tests, fake-first tutorial validation, Modelica/FMU preflight, real-runtime tutorial validation, and `git diff --check`. |

## Phase 1 - Tutorial Taxonomy and Fake-first Relocation

Objective: make the tutorial folder easier to understand before adding more
examples.

Rationale: adding new real examples without separating fake-first examples would
increase naming and navigation confusion.

Scope:

- classify external tutorials used by chapters 10 and 11;
- move fake-first-only external tutorials to a clearer location, proposed:
  `experiments/tutorial/fake_first/`;
- keep real or skip-friendly real runtime tutorials in `experiments/tutorial/`;
- update references in tests, tooling, tasks, notebooks, and chapters.

Editable files:

- `experiments/tutorial/fake_first/` and moved fake-first tutorial files;
- tests referencing moved files;
- `.vscode/tasks.json` if it references moved scripts;
- `tools/agent/run_external_tutorials.py`;
- `DocSources/chapters/10_modelica_integration.tex`;
- `DocSources/chapters/11_experimentspec_dsl.tex`.

Read-only context files:

- `.github/prompts/action-plan-roadmap.prompt.md`;
- `.github/prompts/flow-sim-modelica.prompt.md`;
- `.github/prompts/create-experiment-spec.prompt.md`;
- current external tutorial scripts and notebooks.

Implementation tasks:

- confirm the final fake-first destination name;
- move only fake-first external tutorials involved in chapters 10/11;
- preserve importable module names or update tests deterministically;
- update `run_external_tutorials.py` fake-first plan paths;
- update chapter references to the new fake-first location;
- avoid touching unrelated internal V1.0 examples.

Validation commands:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experimentspec_tooling_external.py tests/test_external_tutorial_validation_tool.py tests/test_external_roundtrip_demo.py
```

Acceptance criteria:

- fake-first and real-runtime tutorial locations are visually distinct;
- all moved references are updated;
- focused sandbox tests pass;
- no generated scaffold is hand-edited as source.

Risks and mitigations:

- Risk: notebooks may contain stale paths.
  Mitigation: inspect notebooks or update generated notebook sources only with
  notebook-aware tools if edits are required.
- Risk: moving modules breaks imports.
  Mitigation: update imports/tests in one focused phase.

Explicit exclusions:

- no new real examples in this phase;
- no runtime execution beyond focused tests unless needed to verify paths.

Dependencies: none.

## Phase 2 - Real FMU Declarative Example

Objective: add a real `.experimentspec` example for the versioned Ryu2022 FMU.

Phase result (2026-06-26): complete. The example uses the real FMU
`core/models_mo/models/fmu/Ryu2022/CybSim_UseCases_Papers_PBPK_frmRyu2022_fullMod.fmu`
and declares `Arterial.m[lvchems.ALFNIL]` as `arterial_alfnil_mass`. The
variable was selected from `modelDescription.xml` via `inspect_fmu_xml`; the FMU
has no `causality=output` Real variables, so this example intentionally
documents a Real model variable available in the FMU metadata.

Rationale: chapter 10 already has a real/skip-friendly FMU API tutorial, but
chapter 11 lacks a real FMU declarative path.

Scope:

- create a real FMU `.experimentspec`;
- generate its scaffold;
- create a maintained real-runtime driver;
- add focused tests or extend existing tutorial validation as appropriate.

Proposed files:

- `experiments/tutorial/external_fmu_ryu2022_single_run.experimentspec`;
- `experiments/tutorial/external_fmu_ryu2022_single_run.py` generated;
- `experiments/tutorial/external_fmu_ryu2022_real_demo.py`;
- focused tests under `tests/`.

Implementation tasks:

- inspect the FMU metadata using existing project APIs, not guessed variable
  names;
- declare a minimal external FMU runtime and variables;
- generate the scaffold with `scripts/experimentspec_generate.py`;
- write a driver that injects or delegates to the real FMU runner and skips
  cleanly when FMPy/FMU runtime is unavailable;
- optionally export/reload tables if the result contract supports it cleanly.

Validation commands:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_parser.py tests/test_experiment_spec_external_validator.py tests/test_experimentspec_tooling_external.py tests/test_external_roundtrip_demo.py
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
conda run --no-capture-output -n om_env python experiments/tutorial/external_fmu_ryu2022_real_demo.py
```

Acceptance criteria:

- the `.experimentspec` parses, validates, and lowers;
- the generated scaffold is reproducible;
- the driver runs or skips with clear runtime diagnostics;
- chapter 11 can show the full source-to-scaffold-to-driver flow.

Risks and mitigations:

- Risk: FMU variable names drift or are hard to document.
  Mitigation: use `inspect_fmu_xml`/metadata-driven selection and document the
  chosen variable.
- Risk: FMPy unavailable.
  Mitigation: skip-friendly driver and explicit preflight.

Explicit exclusions:

- no new FMU export in this phase; use the existing versioned FMU artifact.

Dependencies: Phase 1 recommended but not strictly required.

## Phase 3 - Real Direct OM Declarative Example

Objective: add a real `.experimentspec` example for the CybSim biCmpPK Direct
OpenModelica route.

Phase result (2026-06-26): complete. The example uses the real CybSim class
`CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK`, model knowledge descriptor
`cybsim.pkmetricsone.bicmpk`, package path `CybSim/package.mo`, scalar
parameter override `desk.Dose.m = 1.0`, and the source-backed result variable
`central.c[lvchems.MD]` as `central_MD`. The maintained driver executed the
real Direct OM path in the current environment and produced 101 samples.

Rationale: chapter 10 has a real Direct OM scalar override tutorial for
`biCmpPK`, but chapter 11 does not show the same kind of real model through
`.experimentspec`.

Scope:

- create a real Direct OM `.experimentspec`;
- generate its scaffold;
- create a maintained real-runtime driver;
- reuse validated concepts from `direct_om_bicmpk_dose_override_demo.py`.

Proposed files:

- `experiments/tutorial/external_om_bicmpk_single_run.experimentspec`;
- `experiments/tutorial/external_om_bicmpk_single_run.py` generated;
- `experiments/tutorial/external_om_bicmpk_real_demo.py`;
- focused tests under `tests/`.

Implementation tasks:

- confirm model class, output variable, parameter override, time grid, and
  package path semantics from the existing demo;
- declare the external OM runtime and variables;
- generate the scaffold with `scripts/experimentspec_generate.py`;
- write a skip-friendly real driver that uses the real OpenModelica runner;
- preserve the distinction between scalar override and input trajectory
  consumption.

Validation commands:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_execution.py tests/test_experiment_spec_external_parser.py tests/test_experiment_spec_external_validator.py
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
conda run --no-capture-output -n om_env python experiments/tutorial/external_om_bicmpk_real_demo.py
```

Acceptance criteria:

- the `.experimentspec` parses, validates, lowers, and maps to a real Direct OM
  request;
- the driver runs or skips with clear OpenModelica diagnostics;
- generated scaffolds remain regenerable and free of tutorial-specific logic.

Risks and mitigations:

- Risk: Direct OM output names vary between CybSim versions.
  Mitigation: preserve fallback/diagnostic behavior from the existing demo.
- Risk: CybSim package path unavailable.
  Mitigation: skip-friendly runtime driver.

Explicit exclusions:

- no automatic wrapper generation;
- no table-backed input trajectory for the biCmpPK example unless explicitly
  planned in a later roadmap.

Dependencies: Phase 1 recommended; Phase 2 independent.

## Phase 4 - Chapter 11 Rewrite/Additions

Objective: make the declarative experiment specification chapter very clear
about real external workflows.

Scope:

- add a section: "Generated scaffold versus runtime driver";
- add a section: "Real FMU `.experimentspec` end-to-end";
- add a section: "Real Direct OpenModelica `.experimentspec` end-to-end";
- add a section or note explaining fake-first examples and their location;
- update the golden examples appendix.

Editable files:

- `DocSources/chapters/11_experimentspec_dsl.tex`.

Implementation tasks:

- explain concepts before code;
- show commands that create scaffolds;
- show why generated scaffolds are not edited manually;
- show runtime driver responsibilities;
- connect fake-first examples to contract validation, not real runtime evidence.

Validation commands:

```powershell
git diff --check
rg "external_fmu_ryu2022|external_om_bicmpk|fake_first|scaffold|runtime driver" DocSources/chapters/11_experimentspec_dsl.tex
```

Acceptance criteria:

- a human reader can answer: what do I edit, what do I regenerate, what do I
  execute, and why;
- the two real external routes are documented end-to-end.

Dependencies: Phases 2 and 3 preferred so the chapter references real files.

## Phase 5 - Chapter 10 Cross-link Additions

Objective: connect the external model integration chapter to the new real
declarative examples.

Scope:

- add a subsection such as "Same real models through `.experimentspec`";
- link the FMU API workflow to the real FMU declarative workflow;
- link the Direct OM API workflow to the real Direct OM declarative workflow;
- clarify that fake-first examples validate PyxCybSim-side contracts.

Editable files:

- `DocSources/chapters/10_modelica_integration.tex`.

Validation commands:

```powershell
git diff --check
rg "Same real models|external_fmu_ryu2022|external_om_bicmpk|fake-first" DocSources/chapters/10_modelica_integration.tex
```

Acceptance criteria:

- chapter 10 remains the API/runtime chapter;
- chapter 11 remains the declarative source chapter;
- cross-links avoid duplicating the full grammar.

Dependencies: Phases 2 and 3 preferred.

## Phase 5a - Audit Chapters 10/11 Against Phase 4/5 Requirements

Objective: audit the documentation changes made in Phases 4 and 5 against the
user-facing requirements captured in this roadmap before continuing to tooling.

Scope:

- compare the Phase 4 requirements with the current chapter 11 structure;
- compare the Phase 5 requirements with the current chapter 10 cross-links;
- record concrete findings in this roadmap;
- prepare a corrective Phase 5b prompt;
- do not edit chapters 10 or 11 in this audit phase.

Editable files:

- `doc/roadmap_revisionLibro.md`.

Read-only context files:

- `.github/prompts/action-execute-roadmap-phases.prompt.md`;
- `.github/prompts/flow-sim-modelica.prompt.md`;
- `.github/prompts/latex-operational-local.prompt.md`;
- `DocSources/chapters/10_modelica_integration.tex`;
- `DocSources/chapters/11_experimentspec_dsl.tex`;
- `experiments/tutorial/external_fmu_ryu2022_single_run.experimentspec`;
- `experiments/tutorial/external_fmu_ryu2022_single_run.py`;
- `experiments/tutorial/external_fmu_ryu2022_real_demo.py`;
- `experiments/tutorial/external_om_bicmpk_single_run.experimentspec`;
- `experiments/tutorial/external_om_bicmpk_single_run.py`;
- `experiments/tutorial/external_om_bicmpk_real_demo.py`.

Execution prompt used for this audit:

```text
Use `.github/prompts/action-execute-roadmap-phases.prompt.md`,
`.github/prompts/flow-sim-modelica.prompt.md`,
`.github/prompts/latex-operational-local.prompt.md`, and this
`doc/roadmap_revisionLibro.md`.

ROADMAP_EXECUTION_MODE = stop_after_each_phase

Execute Phase 5a - Audit chapters 10/11 against Phase 4/5 requirements.

Task:
Audit whether Phases 4 and 5 fulfilled their stated documentation
requirements. Record the findings in the roadmap, insert Phase 5b as the next
corrective documentation phase, and do not edit chapter files in Phase 5a.

Report:
- exact findings for chapter 11 section structure and clarity;
- exact findings for chapter 10 cross-links and redundancy;
- files inspected and modified;
- commands and exit codes;
- validation outcome;
- next phase prompt for Phase 5b.
```

Audit findings:

- Phase 4 is only partially satisfied. Chapter 11 contains the right core
  material and real examples, but it compressed the requested structure into
  `\section{Real external workflows: source, scaffold, driver}` with
  subsections named `Real FMU route: Ryu2022`,
  `Real Direct OpenModelica route: biCmpPK`, and
  `Where fake-first examples fit`.
- The requested Phase 4 sections should be visible in the chapter as explicit
  reader-facing sections or strongly named subsections:
  `Generated scaffold versus runtime driver`,
  `Real FMU .experimentspec end-to-end`,
  `Real Direct OpenModelica .experimentspec end-to-end`, and
  `Fake-first examples and their location`.
- Chapter 11 should expand the process-oriented explanation. The user asked
  for clarity over brevity, so Phase 5b should not compress the full workflow
  into one dense section. Each real route should show the full path:
  declarative source, scaffold generation, scaffold inspection, maintained
  runtime driver, runtime execution, and interpretation of `RESULT`/skip
  evidence.
- Phase 5 is broadly satisfied. Chapter 10 now links the API/runtime narrative
  to the real FMU and Direct OpenModelica declarative examples and clarifies
  fake-first versus real-runtime roles.
- Chapter 10 still has some redundancy: the new early subsection
  `Same real models through \texttt{.experimentspec}` overlaps with the later
  `Relationship to declarative \texttt{.experimentspec}` section and related
  tutorial table prose. Phase 5b should consolidate or cross-reference this so
  chapter 10 remains the API/runtime chapter and chapter 11 remains the
  detailed declarative workflow chapter.

Preserved semantics for Phase 5b:

- FMU example:
  `experiments/tutorial/external_fmu_ryu2022_single_run.experimentspec`,
  backend `fmu`, real Ryu2022 FMU artifact, variable
  `Arterial.m[lvchems.ALFNIL]`, alias `arterial_alfnil_mass`, runtime grid in
  seconds, and driver evidence `RESULT=PASSED` / `N_TIMES=6` when the runtime
  is available.
- Direct OpenModelica example:
  `experiments/tutorial/external_om_bicmpk_single_run.experimentspec`, backend
  `direct_om`, model knowledge id `cybsim.pkmetricsone.bicmpk`, class
  `CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK`, package
  `CybSim/package.mo`, override `desk.Dose.m = 1.0`, variable
  `central.c[lvchems.MD]`, alias `central_MD`, runtime grid in seconds, and
  driver evidence `RESULT=PASSED` / `N_TIMES=101` when the runtime is
  available.
- Generated scaffolds remain derived artifacts and must not be manually edited
  as source.

Validation commands:

```powershell
git diff --check
rg "Phase 5a|Phase 5b|Generated scaffold versus runtime driver|Real FMU .*end-to-end|Real Direct OpenModelica .*end-to-end" doc/roadmap_revisionLibro.md
```

Acceptance criteria:

- audit findings are recorded in this roadmap;
- Phase 5b is inserted before Phase 6 and becomes the next recommended phase;
- Phase 6 is explicitly deferred until the chapter corrections are done;
- no chapter source file is modified in Phase 5a.

Dependencies: Phases 4 and 5 complete.

## Phase 5b - Correct Chapters 10/11 From Phase 5a Audit

Objective: revise chapters 10 and 11 so they precisely satisfy the Phase 4 and
5 requirements, prioritizing clarity and explicit workflow structure over
brevity.

Phase result (2026-06-26): complete. Chapter 11 now has explicit reader-facing
sections for `Generated scaffold versus runtime driver`,
`Real FMU .experimentspec end-to-end`,
`Real Direct OpenModelica .experimentspec end-to-end`, and
`Fake-first examples and their location`. Chapter 10 now acts as a concise
API/runtime signpost to those declarative sections instead of duplicating the
full workflow. A full LaTeX build completed after one intermediate minted issue
in a new table was fixed by replacing fragile inline code highlighting with
plain `\texttt{...}` inside the table.

Scope:

- restructure chapter 11 so the requested reader-facing sections are explicit;
- expand the real FMU and Direct OpenModelica declarative examples as complete
  end-to-end workflows;
- clarify concepts: `.experimentspec` source, generated scaffold,
  runtime driver, runner injection, skip-friendly runtime execution, and
  regeneration boundaries;
- clean up chapter 10 cross-links and reduce redundancy while keeping chapter
  10 focused on API/runtime integration;
- run a full LaTeX build at the end, as explicitly requested.

Editable files:

- `DocSources/chapters/11_experimentspec_dsl.tex`;
- `DocSources/chapters/10_modelica_integration.tex`;
- `doc/roadmap_revisionLibro.md`.

Read-only context files:

- `.github/prompts/action-execute-roadmap-phases.prompt.md`;
- `.github/prompts/flow-sim-modelica.prompt.md`;
- `.github/prompts/latex-operational-local.prompt.md`;
- `experiments/tutorial/external_fmu_ryu2022_single_run.experimentspec`;
- `experiments/tutorial/external_fmu_ryu2022_single_run.py`;
- `experiments/tutorial/external_fmu_ryu2022_real_demo.py`;
- `experiments/tutorial/external_om_bicmpk_single_run.experimentspec`;
- `experiments/tutorial/external_om_bicmpk_single_run.py`;
- `experiments/tutorial/external_om_bicmpk_real_demo.py`;
- `experiments/tutorial/fake_first/external_experimentspec_single_run_demo.py`;
- `experiments/tutorial/fake_first/external_expression_input_trajectory_wrapper_demo.py`;
- `tests/test_external_fmu_ryu2022_real_demo.py`;
- `tests/test_external_om_bicmpk_real_demo.py`.

Implementation tasks:

- In chapter 11, create explicit sections or clearly visible subsections named
  close to:
  `Generated scaffold versus runtime driver`,
  `Real FMU .experimentspec end-to-end`,
  `Real Direct OpenModelica .experimentspec end-to-end`, and
  `Fake-first examples and their location`.
- For the generated-scaffold section, explain what is edited, what is
  regenerated, what must not be hand-edited, and why `--overwrite` matters.
- For the FMU route, show the complete process using the real Ryu2022 example:
  source file, generation command, generated scaffold role, maintained driver,
  runtime command, and success/skip interpretation.
- For the Direct OpenModelica route, show the complete process using the real
  biCmpPK example: source file, generation command, generated scaffold role,
  maintained driver, runtime command, scalar override, output mapping, and
  success/skip interpretation.
- Keep fake-first examples in a separate explanatory section that presents
  them as deterministic contract/pedagogy examples under
  `experiments/tutorial/fake_first/`, not as real-runtime evidence.
- In chapter 10, keep the early cross-link if useful, but consolidate overlap
  with `Relationship to declarative \texttt{.experimentspec}` and the related
  tutorial table so the chapter reads cleanly.
- Update labels/cross-references if section names change.
- Update the roadmap Phase Tracker, Phase 5b result fields, and next-phase
  prompt after validation.

Constraints:

- do not modify `.experimentspec` sources, generated scaffolds, tutorial
  drivers, tests, or runtime code in Phase 5b unless a documentation reference
  is provably wrong;
- do not manually edit generated scaffolds as source;
- preserve all external-runtime, FMU, OpenModelica, solver, time-grid, units,
  variable, override, and skip/fail semantics;
- keep chapter 10 as the API/runtime chapter and chapter 11 as the detailed
  declarative source chapter;
- prefer clarity even if the chapter becomes longer.

Validation commands:

```powershell
git diff --check
rg "Generated scaffold versus runtime driver|Real FMU .*end-to-end|Real Direct OpenModelica .*end-to-end|fake_first|external_fmu_ryu2022|external_om_bicmpk" DocSources/chapters/11_experimentspec_dsl.tex
rg "Same real models|Relationship to declarative|external_fmu_ryu2022|external_om_bicmpk|experimentspec|Declarative" DocSources/chapters/10_modelica_integration.tex
pdflatex --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
biber main
pdflatex --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
pdflatex --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex
```

For the LaTeX commands, run from `DocSources/` and follow
`.github/prompts/latex-operational-local.prompt.md`.

Acceptance criteria:

- a human reader can clearly answer what to edit, what to regenerate, what to
  execute, and what not to edit manually;
- chapter 11 has the requested explicit real-declarative workflow sections;
- chapter 10 cross-links to the declarative chapter without duplicating the
  full workflow or leaving confusing repeated explanations;
- final LaTeX build succeeds.

Dependencies: Phase 5a complete.

## Phase 6 - Tooling and Real-runtime Tutorial Plan

Objective: align `tools/agent/run_external_tutorials.py` with the new taxonomy.

Phase result (2026-06-26): complete. `--mode fake-first` now runs only the
deterministic fake-runner/tutorial-contract scripts under
`experiments/tutorial/fake_first/`. `--mode real-runtime` now includes the two
real declarative runtime drivers,
`experiments/tutorial/external_fmu_ryu2022_real_demo.py` and
`experiments/tutorial/external_om_bicmpk_real_demo.py`, while retaining the
CombiTimeTable wrapper as a wrapper/input-trajectory runtime smoke and the FMU
round-trip as a real/skip-friendly FMU API example. The summary JSON schema and
skip-friendly result detection were preserved.

Scope:

- keep fake-first validation in `--mode fake-first`;
- add real declarative FMU and real declarative OM drivers to `--mode real-runtime`;
- keep CombiTimeTable as wrapper smoke, not the main scientific OM model;
- update tests of tutorial names and paths.

Editable files:

- `tools/agent/run_external_tutorials.py`;
- `tests/test_external_tutorial_validation_tool.py`;
- other focused tutorial/tooling tests if paths move.

Validation commands:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_external_tutorial_validation_tool.py tests/test_experimentspec_tooling_external.py
conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode fake-first
conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode real-runtime
```

Acceptance criteria:

- fake-first and real-runtime modes are semantically clean;
- real-runtime mode reports skips rather than false success when optional
  runtimes are unavailable;
- summary JSON remains machine-readable.

Dependencies: Phases 1, 2, 3, 4, 5, 5a, and 5b.

## Recommended First Implementation Phase

All phases recorded in this roadmap are complete. There is no next
implementation phase in this roadmap.

Reason: the fake-first taxonomy, real declarative FMU example, real
declarative Direct OpenModelica example, chapter 10/11 documentation updates,
audit correction, and external tutorial validation tooling alignment have all
been implemented and validated.

## Ready-to-use Prompt for Next Phase

No ready-to-use next-phase prompt is stored because this roadmap is complete.
Create a new roadmap entry or a new roadmap document before starting additional
work.

## Roadmap Execution Handoff

No pending implementation phase remains in this roadmap.

- recommended executor prompt file:
  `.github/prompts/action-execute-roadmap-phases.prompt.md`;
- default execution mode:
  `ROADMAP_EXECUTION_MODE = stop_after_each_phase`;
- next implementation phase:
  none.

This roadmap is now a completed execution record. Any future continuation
should start by adding a new explicit phase and ready-to-use prompt before
implementation begins.

## Phase Implementation Log

Append entries below as phases are completed.

### Log Entry Template

```text
Date:
Phase:
Status:
Files modified:
Commands executed:
Exit codes:
Validation outcome:
Log paths:
Result summary:
Deferred work:
Next recommended phase:
```

### 2026-06-26 - Phase 1

Date: 2026-06-26
Phase: Phase 1 - Tutorial taxonomy and fake-first relocation
Status: complete
Files modified:
- `.vscode/tasks.json`
- `DocSources/chapters/10_modelica_integration.tex`
- `DocSources/chapters/11_experimentspec_dsl.tex`
- `experiments/tutorial/fake_first/external_experimentspec_single_run_demo.py`
- `experiments/tutorial/fake_first/external_experimentspec_single_run_demo.ipynb`
- `experiments/tutorial/fake_first/external_expression_input_trajectory_wrapper_demo.py`
- `experiments/tutorial/fake_first/external_expression_input_trajectory_wrapper_demo.ipynb`
- `tests/test_experiment_spec_external_input_runtime_smoke.py`
- `tests/test_experiment_spec_external_input_trajectories.py`
- `tests/test_experimentspec_tooling_external.py`
- `tests/test_external_experimentspec_tutorial_example.py`
- `tools/agent/run_external_tutorials.py`
- `doc/roadmap_revisionLibro.md`

Commands executed:
- `conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"`
- `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experimentspec_tooling_external.py tests/test_external_tutorial_validation_tool.py tests/test_external_roundtrip_demo.py`
- `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_external_experimentspec_tutorial_example.py tests/test_experiment_spec_external_input_trajectories.py`
- `conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode fake-first --only external_experimentspec_single_run_demo --only external_expression_input_trajectory_wrapper_demo`
- `conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py experiments/tutorial/fake_first/external_experimentspec_single_run_demo.ipynb --errors --large-outputs`
- `conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py experiments/tutorial/fake_first/external_expression_input_trajectory_wrapper_demo.ipynb --errors --large-outputs`
- `conda run --no-capture-output -n om_env python -c "import importlib; m=importlib.import_module('experiments.tutorial.fake_first.external_expression_input_trajectory_wrapper_demo'); print(m.__name__)"`
- `git diff --check`

Exit codes:
- all final validation commands exited with code 0.
- two temporary notebook-edit helper attempts failed before changing the
  notebook because of helper path mistakes; the helper was corrected, rerun
  successfully, and removed.

Validation outcome:
- focused roadmap sandbox tests passed;
- additional sandbox tests for files touched outside the roadmap command passed;
- both moved fake-first scripts executed through `run_external_tutorials.py`;
- the new `experiments.tutorial.fake_first` import path resolves in `om_env`;
- moved notebooks inspect cleanly with no error outputs or large outputs;
- `git diff --check` passed.

Log paths:
- `notes/agent-runs/2026-06-26/pytest_sandbox_tests_test_experimentspec_tooling_external.py_tests_test_external_tutorial_validation_tool.py_t_192429.log`
- `notes/agent-runs/2026-06-26/pytest_sandbox_tests_test_external_experimentspec_tutorial_example.py_tests_test_experiment_spec_external_inpu_192512.log`
- `notes/agent-runs/2026-06-26/external_tutorials_fake-first_summary_192544.json`
- `notes/agent-runs/2026-06-26/external_tutorial_external_experimentspec_single_run_demo_192540.log`
- `notes/agent-runs/2026-06-26/external_tutorial_external_expression_input_trajectory_wrapper_demo_192542.log`

Result summary:
- fake-first external tutorial scripts and notebooks were moved under
  `experiments/tutorial/fake_first/`;
- the maintained `.experimentspec` source
  `experiments/tutorial/external_experimentspec_single_run_example.experimentspec`
  stayed in the main tutorial folder;
- active chapters, tests, `.vscode` task, and `run_external_tutorials.py` now
  point to the new fake-first paths;
- no generated scaffold was hand-edited as source.

Deferred work:
- historical design documents under `doc/pyxcybsim_*` and
  `doc/docsource_extension_external_layer.md` still mention old paths as
  historical references; they were intentionally not in Phase 1 scope.
- the modelica-marked runtime smoke test that imports the moved expression
  tutorial was updated but not executed in sandbox scope.

Next recommended phase:
- Phase 2 - Real FMU declarative example.

### 2026-06-26 - Phase 2

Date: 2026-06-26
Phase: Phase 2 - Real FMU declarative example
Status: complete
Files modified:
- `experiments/tutorial/external_fmu_ryu2022_single_run.experimentspec`
- `experiments/tutorial/external_fmu_ryu2022_single_run.py`
- `experiments/tutorial/external_fmu_ryu2022_real_demo.py`
- `tests/test_external_fmu_ryu2022_real_demo.py`
- `doc/roadmap_revisionLibro.md`

Commands executed:
- `conda run --no-capture-output -n om_env python -c "from pathlib import Path; from core.models_mo.fmu_runtime import inspect_fmu_xml; p=Path('core/models_mo/models/fmu/Ryu2022/CybSim_UseCases_Papers_PBPK_frmRyu2022_fullMod.fmu'); m=inspect_fmu_xml(p); print('model_name=',m.model_name); print('fmi_version=',m.fmi_version); print('default=',m.default_start_time,m.default_stop_time,m.default_step_size); print('counts=',len(m.variables)); real=[v for v in m.variables if v.variable_type=='Real']; out=[v for v in real if v.causality=='output']; print('real_outputs=',len(out)); print('real_total=',len(real)); candidates=out or [v for v in real if v.name!='time']; [print(i, v.name, v.causality, v.variability, v.unit, v.description) for i,v in enumerate(candidates[:30])]"`.
- `conda run --no-capture-output -n om_env python scripts/experimentspec_generate.py experiments/tutorial/external_fmu_ryu2022_single_run.experimentspec --overwrite`
- `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_external_fmu_ryu2022_real_demo.py`
- `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_parser.py tests/test_experiment_spec_external_validator.py tests/test_experimentspec_tooling_external.py tests/test_external_roundtrip_demo.py`
- `conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu`
- `conda run --no-capture-output -n om_env python experiments/tutorial/external_fmu_ryu2022_real_demo.py`

Exit codes:
- all commands exited with code 0.

Validation outcome:
- the real Ryu2022 `.experimentspec` parses, validates, prepares, and matches
  FMU XML metadata for the selected variable;
- the generated scaffold requires explicit `fmu_runner` injection;
- sandbox tests do not require FMPy execution;
- runtime preflight found OpenModelica and FMPy available;
- the real driver executed the FMU and produced 6 time samples for
  `arterial_alfnil_mass`.

Log paths:
- `notes/agent-runs/2026-06-26/pytest_sandbox_tests_test_external_fmu_ryu2022_real_demo.py_194731.log`
- `notes/agent-runs/2026-06-26/pytest_sandbox_tests_test_experiment_spec_external_parser.py_tests_test_experiment_spec_external_validator.py__194757.log`

Result summary:
- added the declarative source
  `experiments/tutorial/external_fmu_ryu2022_single_run.experimentspec`;
- generated `experiments/tutorial/external_fmu_ryu2022_single_run.py` with
  `scripts/experimentspec_generate.py`;
- added `experiments/tutorial/external_fmu_ryu2022_real_demo.py` as the
  maintained runtime driver;
- selected `Arterial.m[lvchems.ALFNIL]` from FMU XML metadata and documented
  the no-Real-output-causality condition in the Phase 2 section.

Deferred work:
- chapter 11 still needs the explanatory end-to-end section that will consume
  this new real FMU example in Phase 4.
- `tools/agent/run_external_tutorials.py --mode real-runtime` was not extended
  in Phase 2; this remains planned for Phase 6 unless Phase 3 needs it earlier.

Next recommended phase:
- Phase 3 - Real Direct OM declarative example.

### 2026-06-26 - Phase 3

Date: 2026-06-26
Phase: Phase 3 - Real Direct OM declarative example
Status: complete
Files modified:
- `experiments/tutorial/external_om_bicmpk_single_run.experimentspec`
- `experiments/tutorial/external_om_bicmpk_single_run.py`
- `experiments/tutorial/external_om_bicmpk_real_demo.py`
- `tests/test_external_om_bicmpk_real_demo.py`
- `doc/roadmap_revisionLibro.md`

Commands executed:
- `conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"`
- `conda run --no-capture-output -n om_env python scripts/experimentspec_generate.py experiments/tutorial/external_om_bicmpk_single_run.experimentspec --overwrite`
- `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_external_om_bicmpk_real_demo.py`
- `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_execution.py tests/test_experiment_spec_external_parser.py tests/test_experiment_spec_external_validator.py`
- `conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu`
- `conda run --no-capture-output -n om_env python experiments/tutorial/external_om_bicmpk_real_demo.py`
- `conda run --no-capture-output -n om_env python -c "from core.scenarios.experiment_specs import parse_experiment_spec_file, prepare_external_experiment; s=parse_experiment_spec_file('experiments/tutorial/external_om_bicmpk_single_run.experimentspec'); print('parsed_package=', s.external.model.package_path); l=prepare_external_experiment(s); print('lowered_package=', l.model.package_path); print('model_knowledge_id=', l.model.model_knowledge_id); print('model_knowledge_keys=', sorted(l.model.model_knowledge.keys()))"`
- `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_external_om_bicmpk_real_demo.py`
- `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_execution.py tests/test_experiment_spec_external_parser.py tests/test_experiment_spec_external_validator.py`

Exit codes:
- final validation commands exited with code 0.
- one intermediate run of `experiments/tutorial/external_om_bicmpk_real_demo.py`
  exposed a driver-only time-grid normalization bug before final validation;
  it was fixed in the maintained driver and the final real-runtime run passed.

Validation outcome:
- the real Direct OM `.experimentspec` parses, validates, prepares, and model
  knowledge binding accepts descriptor `cybsim.pkmetricsone.bicmpk`;
- the generated scaffold requires explicit `om_runner` injection;
- sandbox tests do not require OpenModelica execution;
- runtime preflight found OpenModelica, OMPython, and FMPy available;
- the real driver executed the Direct OM path and produced 101 time samples for
  `central_MD`.

Log paths:
- `notes/agent-runs/2026-06-26/pytest_sandbox_tests_test_external_om_bicmpk_real_demo.py_200530.log`
- `notes/agent-runs/2026-06-26/pytest_sandbox_tests_test_external_om_bicmpk_real_demo.py_200819.log`
- `notes/agent-runs/2026-06-26/pytest_sandbox_tests_test_experiment_spec_external_execution.py_tests_test_experiment_spec_external_parser.py__200559.log`
- `notes/agent-runs/2026-06-26/pytest_sandbox_tests_test_experiment_spec_external_execution.py_tests_test_experiment_spec_external_parser.py__201025.log`

Result summary:
- added the declarative source
  `experiments/tutorial/external_om_bicmpk_single_run.experimentspec`;
- generated `experiments/tutorial/external_om_bicmpk_single_run.py` with
  `scripts/experimentspec_generate.py`;
- added `experiments/tutorial/external_om_bicmpk_real_demo.py` as the
  maintained runtime driver;
- declared the real CybSim class
  `CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK`, model knowledge
  descriptor `cybsim.pkmetricsone.bicmpk`, output `central.c[lvchems.MD]`,
  alias `central_MD`, and scalar override `desk.Dose.m = 1.0`.

Deferred work:
- chapter 11 still needs the explanatory end-to-end section that consumes the
  real FMU and Direct OM examples in Phase 4.
- `tools/agent/run_external_tutorials.py --mode real-runtime` was not extended
  in Phase 3; this remains planned for Phase 6.

Next recommended phase:
- Phase 4 - Chapter 11 rewrite/additions.

### 2026-06-26 - Phase 4

Date: 2026-06-26
Phase: Phase 4 - Chapter 11 rewrite/additions
Status: complete
Files modified:
- `DocSources/chapters/11_experimentspec_dsl.tex`
- `doc/roadmap_revisionLibro.md`

Commands executed:
- `git status --short`
- `Select-String -Path doc/roadmap_revisionLibro.md -Pattern "Phase 4|Ready-to-use prompt|Phase Tracker|Current Recommended Next Phase" -Context 3,8`
- `Select-String -Path DocSources/chapters/11_experimentspec_dsl.tex -Pattern "External model syntax overview|External input trajectories|Golden Examples|Tooling|fake_first|external_experimentspec_single_run_example" -Context 2,6`
- `Get-Content DocSources/chapters/11_experimentspec_dsl.tex | Select-Object -Skip 300 -First 180`
- `Get-Content DocSources/chapters/11_experimentspec_dsl.tex | Select-Object -Skip 1088 -First 175`
- `Get-Content DocSources/chapters/11_experimentspec_dsl.tex | Select-Object -Skip 1248 -First 38`
- `git diff --check`
- `rg "external_fmu_ryu2022|external_om_bicmpk|fake_first|scaffold|runtime driver" DocSources/chapters/11_experimentspec_dsl.tex`

Exit codes:
- all listed commands completed with exit code 0.

Validation outcome:
- `git diff --check` passed with no whitespace errors;
- required chapter-content search found the real FMU route, real Direct OM
  route, fake-first location, scaffold wording, and runtime driver wording.

Result summary:
- added a new chapter 11 section,
  "Real external workflows: source, scaffold, driver";
- explained the generated scaffold versus maintained runtime driver split;
- documented the real Ryu2022 FMU `.experimentspec` workflow end to end,
  including `Arterial.m[lvchems.ALFNIL]`, alias `arterial_alfnil_mass`, and
  the driver evidence `RESULT=PASSED` / `N_TIMES=6`;
- documented the real Direct OpenModelica biCmpPK `.experimentspec` workflow
  end to end, including `central.c[lvchems.MD]`, alias `central_MD`,
  `desk.Dose.m = 1.0`, and the driver evidence `RESULT=PASSED` /
  `N_TIMES=101`;
- updated the golden-example tables and prose so fake-first examples remain
  contract/pedagogy examples while the new examples provide real-runtime
  evidence when optional runtimes are available;
- prepared the ready-to-use prompt for Phase 5.

Deferred work:
- chapter 10 still needs cross-links from the API/runtime narrative to these
  real declarative examples in Phase 5;
- `tools/agent/run_external_tutorials.py --mode real-runtime` still needs the
  planned taxonomy/tooling update in Phase 6.

Next recommended phase:
- Phase 5 - Chapter 10 cross-link additions.

### 2026-06-26 - Phase 5

Date: 2026-06-26
Phase: Phase 5 - Chapter 10 cross-link additions
Status: complete
Files modified:
- `DocSources/chapters/10_modelica_integration.tex`
- `doc/roadmap_revisionLibro.md`

Commands executed:
- `Get-Content doc/roadmap_revisionLibro.md | Select-Object -Skip 440 -First 120`
- `Get-Content .github/prompts/action-execute-roadmap-phases.prompt.md`
- `Get-Content .github/prompts/latex-operational-local.prompt.md`
- `Get-Content .github/copilot-instructions.md`
- `Get-Content .github/prompts/flow-sim-modelica.prompt.md`
- `Get-Content .github/prompts/create-experiment-spec.prompt.md`
- `Select-String -Path DocSources/chapters/10_modelica_integration.tex -Pattern "FMU|OpenModelica|Direct|experimentspec|declarative|tutorial|external" -Context 3,6`
- `Select-String -Path DocSources/chapters/11_experimentspec_dsl.tex -Pattern "Real external workflows|Real FMU route|Real Direct OpenModelica|external_fmu_ryu2022|external_om_bicmpk" -Context 1,4`
- `Get-Content experiments/tutorial/external_fmu_ryu2022_single_run.experimentspec`
- `Get-Content experiments/tutorial/external_om_bicmpk_single_run.experimentspec`
- `Get-Content DocSources/chapters/10_modelica_integration.tex | Select-Object -First 150`
- `Get-Content DocSources/chapters/10_modelica_integration.tex | Select-Object -Skip 900 -First 205`
- `git status --short`
- `git diff --check`
- `rg "external_fmu_ryu2022|external_om_bicmpk|experimentspec|Declarative" DocSources/chapters/10_modelica_integration.tex`
- `pdflatex --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex`
- `biber main`
- `pdflatex --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex`
- `pdflatex --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex`
- `Get-Item DocSources/main.pdf | Select-Object FullName,Length,LastWriteTime`
- `Select-String -Path DocSources/main.log -Pattern "Undefined references|Fatal error|LaTeX Error|Rerun to get cross-references|Please rerun LaTeX"`

Exit codes:
- static validation commands exited with code 0;
- one intermediate `pdflatex` pass exited with code 1 because the new subsection
  title used `\filepath{.experimentspec}` in a moving argument; the title was
  corrected to `\texttt{.experimentspec}`;
- final LaTeX sequence exited with codes 0, 0, 0, 0 for
  `pdflatex`, `biber`, `pdflatex`, `pdflatex`.

Validation outcome:
- `git diff --check` passed with no whitespace errors;
- required chapter-content search found the real FMU route, real Direct OM
  route, `experimentspec`, and `Declarative` wording in chapter 10;
- final LaTeX build completed and wrote `DocSources/main.pdf`;
- final log scan found no fatal errors, unresolved-reference messages, or
  rerun-required messages matching the checked patterns.

Result summary:
- added a chapter 10 subsection,
  "Same real models through `.experimentspec`";
- linked the FMU API/runtime route to
  `experiments/tutorial/external_fmu_ryu2022_single_run.experimentspec` and
  `experiments/tutorial/external_fmu_ryu2022_real_demo.py`;
- linked the Direct OpenModelica API/runtime route to
  `experiments/tutorial/external_om_bicmpk_single_run.experimentspec` and
  `experiments/tutorial/external_om_bicmpk_real_demo.py`;
- preserved the real-example semantics for
  `Arterial.m[lvchems.ALFNIL]`, `central.c[lvchems.MD]`, and
  `desk.Dose.m = 1.0`;
- updated the related external tutorials table with the two real declarative
  examples;
- clarified that fake-first examples validate PyxCybSim-side contracts and
  pedagogy, while the two real declarative drivers provide runtime evidence
  when optional runtimes are available;
- prepared the ready-to-use prompt for Phase 6.

Deferred work:
- `tools/agent/run_external_tutorials.py --mode real-runtime` still needs the
  planned taxonomy/tooling update in Phase 6.

Next recommended phase:
- Phase 6 - Tooling and real-runtime tutorial plan.

### 2026-06-26 - Phase 6

Date: 2026-06-26
Phase: Phase 6 - Tooling and real-runtime tutorial plan
Status: complete
Files modified:
- `tools/agent/run_external_tutorials.py`
- `tests/test_external_tutorial_validation_tool.py`
- `doc/roadmap_revisionLibro.md`

Commands executed:
- `Get-Content doc/roadmap_revisionLibro.md`
- `Get-Content .github/prompts/action-execute-roadmap-phases.prompt.md`
- `Get-Content .github/prompts/flow-sim-modelica.prompt.md`
- `Get-Content .github/copilot-instructions.md`
- `Get-Content tools/agent/run_external_tutorials.py`
- `Get-Content tests/test_external_tutorial_validation_tool.py`
- `Get-Content tests/test_experimentspec_tooling_external.py`
- `rg "run_external_tutorials|fake-first|real-runtime|external_fmu_ryu2022|external_om_bicmpk" -n tools tests experiments DocSources`
- `git status --short`
- `Get-Content experiments/tutorial/external_fmu_ryu2022_real_demo.py`
- `Get-Content experiments/tutorial/external_om_bicmpk_real_demo.py`
- `Get-Content experiments/tutorial/direct_om_combitimetable_wrapper_demo.py`
- `Get-Content experiments/tutorial/external_fmu_roundtrip_demo.py`
- `Get-Content tests/test_external_fmu_ryu2022_real_demo.py`
- `Get-Content tests/test_external_om_bicmpk_real_demo.py`
- `Select-String -Path doc/roadmap_revisionLibro.md -Pattern "Phase 6" -Context 4,60`
- `git diff -- tools/agent/run_external_tutorials.py tests/test_external_tutorial_validation_tool.py`
- `conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"`
- `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_external_tutorial_validation_tool.py tests/test_experimentspec_tooling_external.py`
- `conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode fake-first`
- `conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu`
- `conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode real-runtime`
- `git diff --check`
- `rg "Status: Phases 1-6 complete|No ready-to-use next-phase prompt|none; this roadmap is complete|external_fmu_ryu2022_real_demo|external_om_bicmpk_real_demo" doc/roadmap_revisionLibro.md`
- `git status --short`

Exit codes:
- all listed commands completed with exit code 0.

Validation outcome:
- focused sandbox tests passed;
- `--mode fake-first` passed with 2 fake-first contract tutorials and no skips;
- standalone Modelica/FMU preflight passed with OMPython, OpenModelica `omc`,
  and FMPy available;
- `--mode real-runtime` passed with 5 tutorials and no skips, including the two
  real declarative drivers;
- `git diff --check` passed with no whitespace errors.

Log paths:
- `notes/agent-runs/2026-06-26/pytest_sandbox_tests_test_external_tutorial_validation_tool.py_tests_test_experimentspec_tooling_external.py_213041.log`
- `notes/agent-runs/2026-06-26/external_tutorials_fake-first_summary_213120.json`
- `notes/agent-runs/2026-06-26/external_tutorial_external_experimentspec_single_run_demo_213113.log`
- `notes/agent-runs/2026-06-26/external_tutorial_external_expression_input_trajectory_wrapper_demo_213116.log`
- `notes/agent-runs/2026-06-26/external_tutorials_preflight_modelica_fmu_213210.log`
- `notes/agent-runs/2026-06-26/external_tutorials_real-runtime_summary_213301.json`
- `notes/agent-runs/2026-06-26/external_tutorial_external_fmu_ryu2022_real_demo_213211.log`
- `notes/agent-runs/2026-06-26/external_tutorial_external_om_bicmpk_real_demo_213215.log`
- `notes/agent-runs/2026-06-26/external_tutorial_external_expression_input_trajectory_runtime_smoke_213231.log`
- `notes/agent-runs/2026-06-26/external_tutorial_direct_om_combitimetable_wrapper_demo_213244.log`
- `notes/agent-runs/2026-06-26/external_tutorial_external_fmu_roundtrip_demo_213300.log`

Result summary:
- removed the real/skip-friendly `external_fmu_roundtrip_demo` from the
  `fake-first` plan so that fake-first mode is limited to
  `experiments/tutorial/fake_first/`;
- added `external_fmu_ryu2022_real_demo` and `external_om_bicmpk_real_demo` to
  `real-runtime`;
- kept `direct_om_combitimetable_wrapper_demo` as an explicit wrapper/runtime
  smoke, not the main scientific Direct OpenModelica declarative example;
- preserved the existing machine-readable summary JSON schema and result
  detection contract.

Deferred work:
- none for this roadmap.

Next recommended phase:
- none; this roadmap is complete.

### 2026-06-26 - Phase 5a

Date: 2026-06-26
Phase: Phase 5a - Audit chapters 10/11 against Phase 4/5 requirements
Status: complete
Files modified:
- `doc/roadmap_revisionLibro.md`

Commands executed:
- `Get-Content .github/copilot-instructions.md`
- `Get-Content doc/guia_operativa_agentes_pyxcybsim.md`
- `Get-Content doc/roadmap_revisionLibro.md`
- `Get-Content .github/prompts/action-execute-roadmap-phases.prompt.md`
- `Get-Content .github/prompts/flow-sim-modelica.prompt.md`
- `Get-Content .github/prompts/latex-operational-local.prompt.md`
- `Select-String -Path DocSources/chapters/11_experimentspec_dsl.tex -Pattern "Real external workflows|Generated scaffold|Real FMU|Real Direct|fake-first|runtime driver|source, scaffold, driver|external_fmu_ryu2022|external_om_bicmpk" -Context 2,5`
- `Select-String -Path DocSources/chapters/10_modelica_integration.tex -Pattern "Same real models|Relationship to declarative|external_fmu_ryu2022|external_om_bicmpk|fake-first|Declarative|experimentspec" -Context 2,5`
- `git status --short`
- `git diff --check`
- `rg "Phase 5a|Phase 5b|Generated scaffold versus runtime driver|Real FMU .*end-to-end|Real Direct OpenModelica .*end-to-end" doc/roadmap_revisionLibro.md`

Exit codes:
- all listed commands completed with exit code 0.

Validation outcome:
- static audit completed;
- `git diff --check` passed with no whitespace errors;
- roadmap-content `rg` found the inserted Phase 5a, Phase 5b, and corrective
  section-name requirements;
- no chapter source file was modified in Phase 5a.

Result summary:
- inserted Phase 5a as a completed audit phase;
- inserted Phase 5b as the next corrective documentation phase;
- deferred Phase 6 until Phase 5b is complete;
- recorded that Phase 4 was only partially satisfied because chapter 11
  compressed the requested explicit sections into one general section;
- recorded that Phase 5 was broadly satisfied but chapter 10 should consolidate
  overlapping declarative cross-link prose;
- prepared the Phase 5b prompt with the user-confirmed final LaTeX build.

Deferred work:
- execute Phase 5b after user confirmation;
- after Phase 5b, return to Phase 6 tooling and real-runtime tutorial plan.

Next recommended phase:
- Phase 5b - Correct chapters 10/11 from Phase 5a audit.

### 2026-06-26 - Phase 5b

Date: 2026-06-26
Phase: Phase 5b - Correct chapters 10/11 from Phase 5a audit
Status: complete
Files modified:
- `DocSources/chapters/10_modelica_integration.tex`
- `DocSources/chapters/11_experimentspec_dsl.tex`
- `doc/roadmap_revisionLibro.md`

Commands executed:
- `Get-Content doc/roadmap_revisionLibro.md`
- `Get-Content .github/prompts/action-execute-roadmap-phases.prompt.md`
- `Get-Content .github/prompts/flow-sim-modelica.prompt.md`
- `Get-Content .github/prompts/latex-operational-local.prompt.md`
- `Get-Content .github/copilot-instructions.md`
- `Get-Content DocSources/chapters/11_experimentspec_dsl.tex | Select-Object -Skip 320 -First 160`
- `Get-Content DocSources/chapters/11_experimentspec_dsl.tex | Select-Object -Skip 1148 -First 300`
- `Get-Content DocSources/chapters/10_modelica_integration.tex | Select-Object -First 130`
- `Get-Content DocSources/chapters/10_modelica_integration.tex | Select-Object -Skip 880 -First 280`
- `Get-Content experiments/tutorial/external_fmu_ryu2022_single_run.experimentspec`
- `Get-Content experiments/tutorial/external_om_bicmpk_single_run.experimentspec`
- `Get-Content experiments/tutorial/external_fmu_ryu2022_single_run.py | Select-Object -First 220`
- `Get-Content experiments/tutorial/external_om_bicmpk_single_run.py | Select-Object -First 240`
- `Get-Content experiments/tutorial/external_fmu_ryu2022_real_demo.py | Select-Object -First 260`
- `Get-Content experiments/tutorial/external_om_bicmpk_real_demo.py | Select-Object -First 300`
- `Get-Content tests/test_external_fmu_ryu2022_real_demo.py`
- `Get-Content tests/test_external_om_bicmpk_real_demo.py`
- `Get-Content experiments/tutorial/fake_first/external_experimentspec_single_run_demo.py | Select-Object -First 180`
- `Get-Content experiments/tutorial/fake_first/external_expression_input_trajectory_wrapper_demo.py | Select-Object -First 220`
- `git status --short`
- `git diff --check`
- `rg "Generated scaffold versus runtime driver|Real FMU .*end-to-end|Real Direct OpenModelica .*end-to-end|fake_first|external_fmu_ryu2022|external_om_bicmpk" DocSources/chapters/11_experimentspec_dsl.tex`
- `rg "Same real models|Relationship to declarative|external_fmu_ryu2022|external_om_bicmpk|experimentspec|Declarative" DocSources/chapters/10_modelica_integration.tex`
- `pdflatex --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex`
- `biber main`
- `pdflatex --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex`
- `pdflatex --disable-installer -interaction=nonstopmode -halt-on-error -shell-escape main.tex`
- `Select-String -Path DocSources/main.log -Pattern "Undefined references|Fatal error|LaTeX Error|Package minted Error|Rerun to get cross-references|Please rerun LaTeX"`
- `Get-Item DocSources/main.pdf | Select-Object FullName,Length,LastWriteTime`

Exit codes:
- all final static validation commands exited with code 0;
- an initial parallel read of four tutorial scaffold/driver files timed out with
  code 124 and was rerun successfully with longer timeouts and bounded output;
- one intermediate `pdflatex` pass exited with code 1 because a new
  `tabularx` cell used fragile inline `\codepy{...}` minted highlighting; the
  table was corrected to use plain `\texttt{...}`, and the final LaTeX sequence
  exited with codes 0, 0, 0, 0 for `pdflatex`, `biber`, `pdflatex`,
  `pdflatex`.

Validation outcome:
- `git diff --check` passed with no whitespace errors;
- required chapter 11 `rg` validation found the explicit scaffold/runtime,
  real FMU end-to-end, real Direct OpenModelica end-to-end, fake-first path,
  and real tutorial filenames;
- required chapter 10 `rg` validation found the API/runtime cross-links and
  declarative relationship references;
- final LaTeX build completed and wrote `DocSources/main.pdf`;
- final log scan found no fatal errors, minted errors, unresolved-reference
  messages, or rerun-required messages matching the checked patterns.

Result summary:
- chapter 11 now presents separate reader-facing sections for generated
  scaffold versus runtime driver, real FMU `.experimentspec` end to end, real
  Direct OpenModelica `.experimentspec` end to end, and fake-first examples and
  their location;
- chapter 11 explains what to edit, what to regenerate, what to execute, and
  why generated scaffolds are not hand-edited;
- chapter 10 keeps the external runtime/API focus and points readers to the
  chapter 11 declarative workflow sections without repeating the full process;
- preserved the real-example semantics for
  `Arterial.m[lvchems.ALFNIL]`, `arterial_alfnil_mass`,
  `central.c[lvchems.MD]`, `central_MD`, and `desk.Dose.m = 1.0`;
- prepared the ready-to-use prompt for Phase 6.

Deferred work:
- execute Phase 6 to align `tools/agent/run_external_tutorials.py` with the
  fake-first versus real-runtime taxonomy.

Next recommended phase:
- Phase 6 - Tooling and real-runtime tutorial plan.
