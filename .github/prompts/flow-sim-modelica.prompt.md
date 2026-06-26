---
description: "Workflow guidance for PyxCybSim simulations and experiments that use external Modelica, OpenModelica, or FMU models."
---

<!-- pyxcybsim-prompt-resolution-v1 -->

# Prompt resolution contract

- Canonical prompt path: `.github/prompts/flow-sim-modelica.prompt.md`.
- Use this prompt for tasks involving PyxCybSim experiments, simulations, planning, datasets, or metrics that depend on external Modelica/OpenModelica/FMU models.
- This is a `flow-*` prompt: it selects the dominant workflow/layer and must be combined with an action or implementation prompt when needed.
- When a task names `flow-sim-modelica`, `flow-sim-modelica.prompt.md`, `Modelica`, `OpenModelica`, or `FMU` in the context of PyxCybSim simulations/experiments, resolve that request to this file.
- Always read `.github/copilot-instructions.md` first. If prompt guidance conflicts, `.github/copilot-instructions.md` remains the base authority.

# Base authority

This prompt does not replace the canonical project instructions. It narrows the layer, contract, and validation choices for external Modelica/OpenModelica/FMU work.

Use together with prompts such as:

- `action-plan-roadmap.prompt.md` for planning-only phased roadmaps.
- `create-experiment-spec.prompt.md` for declarative experiment specification work.
- `flow-study.prompt.md`, `flow-datasets.prompt.md`, or `flow-sweeps.prompt.md` when those are the dominant study shape.
- `module-extend-python.prompt.md` only when implementation is explicitly requested.

# Scope

Use this prompt for work involving:

- OpenModelica / OMPython session usage.
- FMU export, inspection, metadata extraction, and simulation.
- External model adapters.
- External model runners and case runners.
- Case-level mapping from PyxCybSim scenarios to external model requests.
- Future `.experimentspec` integration for external Modelica/FMU studies.
- Datasets and metrics derived from external model outcomes, only through explicit adapter or result contracts.

Do not use this prompt to implement ordinary Python structural/runtime models unless the task explicitly crosses into external Modelica/FMU integration.

# Layer boundaries

Respect the PyxCybSim layer boundaries:

- Modelica/FMU support belongs to the external model layer, normally under `core/models_mo/`.
- `.experimentspec` syntax, parsing, validation, IR, and lowering belong to `core/scenarios/experiment_specs/`.
- Scenario execution belongs to `core/scenarios/`.
- Dataset/export support belongs to dataset/export layers.
- Metrics belong to `core/metrics/` or the R/PKNCA-related layers.

Preserve these contracts:

- Parsing must not simulate.
- Validation must reject invalid declarations with diagnostics and must not silently change scientific semantics.
- Lowering must bind declarations to explicit execution contracts.
- Runtime adapters must not redefine declarative syntax.
- Scenario, dataset, and metric logic must not be embedded inside Modelica adapter definitions.
- Generated or exported FMU artifacts are outputs, not source; do not manually edit them as source files.

# Modelica/FMU contracts

Preserve, inspect, and document the following when they are relevant to the task:

- External model variable names and PyxCybSim-to-external variable mappings.
- Units and unit metadata when available.
- Time units, simulation start/end times, and output grids.
- Input trajectories, table inputs, piecewise inputs, and event semantics.
- Parameter override semantics.
- Initial state and start-value semantics.
- Solver, backend, tolerance, and runtime options.
- Result column names, output provenance, and diagnostics.
- Error messages from OpenModelica, FMU tools, OMPython, or external runners.
- The distinction between FMU export, FMU metadata inspection, FMU simulation, direct OpenModelica execution, and `.experimentspec` execution.

Do not normalize away external-tool diagnostics unless a caller-facing diagnostic preserves the original cause and enough context for debugging.

# `.experimentspec` policy

- Do not assume `engine = modelica` is executable unless current repository code proves it.
- If `engine = modelica` is reserved or rejected by the current parser/validator, do not bypass validation.
- For new declarative support, phase changes through parser/IR, validator, model binding, lowering, execution binding, datasets, tests, and documentation.
- Invalid `.experimentspec` declarations must be rejected with diagnostics rather than compensated for during runtime execution.
- External-model syntax must remain declarative and explicit. Do not introduce arbitrary Python callables in `.experimentspec`.
- Keep external execution contracts explicit: backend, model reference, variable mapping, parameters, inputs, outputs, time grid, and optional solver/runtime options should be inspectable before execution.

# Planning behavior

When this prompt is combined with `action-plan-roadmap.prompt.md`, produce a phased roadmap and do not implement code.

For Modelica/OpenModelica/FMU experiment planning, phases should normally separate:

1. Audit and current contract confirmation.
2. Inert IR/parser support, if needed.
3. Validation and model binding.
4. Lowering to external model execution contracts.
5. Runtime execution binding.
6. Input trajectory, table input, and event support.
7. Dataset/export support.
8. Metrics, only after dataset contracts are stable.
9. Tutorial examples and documentation.
10. Optional integration tests requiring OpenModelica/FMU dependencies.

Each phase should state affected files, layer boundaries, new or preserved contracts, validation, risks, exclusions, and a ready-to-use next prompt when applicable.

# Implementation behavior

When implementation is explicitly requested:

- Make minimal changes in the correct layer.
- Do not create hidden coupling between `.experimentspec` code and `core/models_mo`.
- Do not put notebook logic in reusable modules.
- Do not put scenario, dataset, or metric logic inside Modelica adapter definitions.
- Do not change scientific semantics, solver semantics, time semantics, event semantics, or parameter semantics without an explicit task requirement.
- Add or update tests at the layer being changed.
- Keep optional OpenModelica/FMU dependency tests gracefully skipped or appropriately marked when dependencies are unavailable.
- Preserve public APIs unless the task explicitly authorizes an API change and the migration path is documented.

# Validation selection

Choose validation from the layer actually changed. Prefer repository wrappers under `tools/agent/`.

For prompt/documentation-only changes:

```powershell
git diff --check
rg "flow-sim-modelica|Modelica|OpenModelica|FMU" .github doc/guia_prompt_files_copilot_codex.md AGENTS.md
```

For external adapter/runner changes, prefer discovered focused tests such as:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_external_adapter.py tests/test_external_runner.py tests/test_om_external_runner.py
```

For FMU metadata/runtime changes, prefer discovered focused tests such as:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_fmu_runtime.py tests/test_fmu_interface.py
```

For external `.experimentspec` parser, validator, or execution-contract changes, prefer discovered focused tests such as:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_parser.py tests/test_experiment_spec_external_validator.py tests/test_experiment_spec_external_execution.py
```

For selected external tutorial or golden-example validation, prefer:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode fake-first
```

For optional real-runtime tutorial evidence, preflight first:

```powershell
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode real-runtime
```

For real OpenModelica/FMU integration, only run dependency-requiring tests when the runtime is available:

```powershell
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope modelica --paths tests/test_fmu_run_smoke.py tests/test_direct_om_bicmpk_real_smoke.py tests/test_direct_om_combitimetable_wrapper_smoke.py
```

If OpenModelica, OMPython, or FMU tooling is unavailable, report the skip reason clearly instead of weakening the test or changing runtime contracts.
