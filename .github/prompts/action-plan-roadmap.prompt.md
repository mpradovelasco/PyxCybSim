---
description: Action prompt for producing a read-only phased technical roadmap before implementation.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/action-plan-roadmap.prompt.md`.
- Short reference alias: `/action-plan-roadmap`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/action-plan-roadmap.prompt.md`.
- Do not assume implicit slash-command resolution; if the file cannot be found at the canonical path, state that explicitly before proceeding.
- Read `.github/copilot-instructions.md` as the base project instruction layer before applying this prompt.

## Base authority

- `.github/copilot-instructions.md` is the execution authority for project-wide architecture, unit handling, validation discipline, and scientific constraints.
- This prompt only narrows the active task scope. Do not duplicate or override the base instructions.
- Select validation commands for the proposed phases from the actual artifacts and layers that each phase would change.

## Use this prompt

Use this prompt when the task is to design a technical roadmap, phased implementation plan, next-development plan, design plan, or phase definition for PyxCybSim.

This is a planning action. It is read-only by default.

Do not implement code, edit runtime files, update tests, change notebooks, regenerate artifacts, or modify model/experiment specifications unless the user explicitly asks for implementation or for prompt/documentation edits.

## Required behavior

Before proposing phases, reconstruct the relevant PyxCybSim layer boundaries:

- foundations;
- model infrastructure;
- declarative model specs;
- generated model modules;
- domain models;
- scenarios and input compilation;
- declarative experiment specs;
- execution engines and runners;
- datasets/export;
- metrics/R/PKNCA;
- OpenModelica/FMU/external model layer;
- tests, notebooks, documentation, and tooling.

Do not mix layers unless the dependency is explicit and justified.

Distinguish source artifacts from generated or derived artifacts. Do not plan direct edits to generated files when the source spec, parser, validator, lowering layer, generator, or binding layer is the true source.

## Artifact and flow pairing

Pair this action prompt with the dominant `flow-*` prompt for the layer being planned. Add an artifact prompt only when the roadmap is specifically about creating or changing that artifact family:

- `.experimentspec` planning: `flow-study.prompt.md` and, when relevant, `create-experiment-spec.prompt.md`;
- model-spec planning: `flow-model-lti.prompt.md` or `flow-model-nl.prompt.md` and the relevant `create-model-*.prompt.md`;
- metrics planning: `flow-metrics-lti.prompt.md` or `flow-pknca.prompt.md`;
- datasets/export planning: `flow-datasets.prompt.md`;
- simulation planning: `flow-sim-lti.prompt.md`, `flow-sim-nl.prompt.md`, or `flow-sim-hybrid.prompt.md`;
- OpenModelica/FMU/external-model planning: `flow-sim-modelica.prompt.md`, plus the relevant project guide if cited by the user.

If no single flow dominates, name the competing layers and choose the narrowest safe primary layer.

## Output contract

Produce a roadmap with:

1. Current context and assumptions.
2. Target capability.
3. Non-goals.
4. Affected layers and files.
5. Architectural contract.
6. Phase list.

For each phase include:

- phase name;
- objective;
- rationale;
- scope;
- editable files;
- read-only context files;
- implementation tasks;
- public/internal contracts;
- validation commands;
- acceptance criteria;
- risks and mitigations;
- explicit exclusions;
- dependencies on previous phases.

End with:

- recommended first implementation phase;
- a ready-to-use prompt for that phase;
- a standardized `Roadmap execution handoff` section;
- open questions only if they block safe implementation.

The ready-to-use implementation prompt must name the required prompt files, editable files, read-only context files, task, constraints, and validation commands for Phase 1.

The `Roadmap execution handoff` section must state:

- recommended executor prompt file: `.github/prompts/action-execute-roadmap-phases.prompt.md`;
- default execution mode: `ROADMAP_EXECUTION_MODE = stop_after_each_phase`;
- the first implementation phase prompt;
- that this planning prompt must not implement anything;
- that automatic continuation requires `.github/prompts/action-execute-roadmap-phases.prompt.md` and an explicit `ROADMAP_EXECUTION_MODE = auto_continue_until_blocked`.

## Scientific and software constraints

Do not implement code.
Do not edit generated files directly when the source spec or generator is the true source.
Do not introduce notebook, scenario, dataset, or metrics logic into model specification or codegen layers.
Do not introduce metrics logic into simulation orchestration, dataset/export semantics into metrics, or model-definition semantics into experiment lowering.

Do not silently change scientific semantics, units, dimensions, matrix orientation, state/input ordering, observables, dose/event semantics, time grids, solver behavior, dataset columns, metrics definitions, public APIs, or execution policy.

When planning LTI changes, preserve `K[j,i] = k_{i->j}`, with column as origin and row as destination. Preserve central observation versus general observable semantics. Respect route-dependent metrics semantics.

## Validation selection

Because this prompt is read-only by default, validation for the planning response is static inspection unless the user explicitly asked to edit prompt-system or documentation files.

For each proposed implementation phase, list the focused validation commands that should be run after that phase. Prefer canonical wrappers under `tools/agent/`, including:

- `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths <focused-tests>`;
- `conda run --no-capture-output -n om_env python tools/agent/run_notebook.py <notebook.ipynb> --clear-first --inplace`;
- `conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py <notebook.ipynb> --errors --large-outputs`;
- `conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py r pknca` for R/PKNCA work;
- `conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu` for Modelica/FMU work.

Report assumptions, unresolved blockers, and any intentionally deferred implementation.
