# PyxCybSim prompt files

`copilot-instructions.md` is the only project-wide execution authority. Files under `.github/prompts/` are narrow task selectors. They should not restate the global architecture, unit, numerical, or validation policy except by referring to the canonical instruction file.

## Prompt taxonomy

- `flow-*`: selects the PyxCybSim architectural layer or workflow semantics. It is not a module/notebook action by itself.
- `flow-sim-modelica.prompt.md`: selects the external Modelica/OpenModelica/FMU simulation and experiment workflow.
- `module-*`: owns Python module creation, extension, and review semantics.
- `notebook-*` and `review-*-nb`: own notebook creation, evaluation, and diagnostic semantics.
- `create-model-*`: specialized Python model-module creation/revision prompts; pair with `flow-create-model-py` when building modules from templates.
- `model-*`: model-specific notebook prompts. Use them for notebooks, not for source-module refactors.
- `action-*`: generic action modifiers (`start`, `extend`, `refactor-section`, `plan-roadmap`, `execute-roadmap-phases`). Pair them with the appropriate artifact or flow prompt.
- `overlay-*`: notebook presentation/organization overlays. They inherit validation from the active notebook prompt.
- `session-*`: session close/resume/handoff prompts. They do not perform code edits unless explicitly stated.

## Composition rule

Use at most one prompt from each role unless the task explicitly needs more:

```text
copilot-instructions
+ one artifact prompt: module-* or notebook-*/review-*-nb or create-model-*
+ optional flow-* layer selector
+ optional action-* modifier
+ optional overlay-* presentation modifier
+ concrete user task
```

## Examples

Roadmap planning:

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/action-plan-roadmap.prompt.md
- .github/prompts/flow-study.prompt.md

Task: Plan the next .experimentspec capability. Do not implement code.
Output: phased roadmap with contracts, validation, risks, exclusions, and a ready-to-use Phase 1 prompt.
```

Roadmap phase execution:

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/action-execute-roadmap-phases.prompt.md

ROADMAP_EXECUTION_MODE = stop_after_each_phase

Task: Execute <Phase N> from <roadmap.md> using the roadmap-recorded ready-to-use phase prompt.
Validation: report exact commands, exit codes, and log/output summary.
```

Use `/action-plan-roadmap` for read-only roadmap planning. Use `/action-execute-roadmap-phases` to execute roadmap phases from an existing roadmap. The recommended default mode is `stop_after_each_phase`. Use `auto_continue_until_blocked` only when the roadmap allows continuation, the user explicitly selects that mode, validation passes, repository state is understood, and every continuation gate in the executor prompt passes.

External Modelica/FMU roadmap planning:

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/action-plan-roadmap.prompt.md
- .github/prompts/flow-sim-modelica.prompt.md
- .github/prompts/create-experiment-spec.prompt.md

Task: Plan .experimentspec support for external Modelica/FMU studies. Do not implement code.
Output: phased roadmap with contracts, affected files, validation, risks, exclusions, and a ready-to-use Phase 1 prompt.
```

External tutorial validation:

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/flow-sim-modelica.prompt.md

Task: Validate selected external OpenModelica/FMU tutorials or golden examples.
Validation: tools/agent/run_external_tutorials.py --mode fake-first
Optional real runtime: preflight_runtime.py modelica fmu, then run_external_tutorials.py --mode real-runtime
```

Module extension:

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/flow-metrics-lti.prompt.md
- .github/prompts/module-extend-python.prompt.md

Task: Extend core/metrics/moments.py ...
Validation: tools/agent/run_tests.py --scope sandbox --paths tests/test_moments_extended.py
```

Notebook repair:

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/review-failing-nb.prompt.md

Task: Diagnose and fix experiments/VdStudy/<notebook>.ipynb ...
Validation: tools/agent/run_notebook.py <notebook>.ipynb --clear-first --inplace
```
