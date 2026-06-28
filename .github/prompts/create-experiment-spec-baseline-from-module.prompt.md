---
description: Create a minimal valid PyxCybSim .experimentspec baseline from an existing model module.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/create-experiment-spec-baseline-from-module.prompt.md`.
- Short reference alias: `/create-experiment-spec-baseline-from-module`.
- When referenced by short name, resolve exactly to `.github/prompts/create-experiment-spec-baseline-from-module.prompt.md`.
- Read `.github/copilot-instructions.md` and `.github/prompts/create-experiment-spec.prompt.md` before applying this prompt.

## Base authority

`.github/copilot-instructions.md` remains the authority for architecture, units, validation, Windows tooling, and scientific constraints. `.github/prompts/create-experiment-spec.prompt.md` remains the general artifact prompt for `.experimentspec` files. This prompt only narrows the task to the first minimal baseline declaration from an existing model module.

## Purpose

Create the smallest useful, valid `.experimentspec` baseline for an existing internal PyxCybSim model module or a Python module generated from a `.modelspec` source.

The result must be a declarative source file, not a notebook, not a runner, not model Python, and not an execution script.

## Required inputs

Before editing, identify or ask for:

- target `.experimentspec` path;
- model module path and factory name;
- generated `.modelspec` source path when the module is generated;
- intended time range, time unit, and amount/concentration unit conventions;
- initial state values and one minimal regimen/input;
- the single minimal study case or arm needed for a smoke baseline.

## Baseline scope

Include only the sections needed for one deterministic baseline:

```text
EXPERIMENT:
VERSION:
MODEL:
UNITS:
TIME:
INITIAL:
REGIMENS:
STUDY:
EXECUTION:
OUTPUTS:
DATASETS:
```

The baseline should include at least one long-format dataset when supported by the current experiment-spec version.

Out of scope by default:

- metrics;
- population, covariates, cohorts, or grids beyond one minimal case;
- dynamic inputs or dynamic state jumps;
- external Modelica/FMU runtime policy;
- notebook generation or notebook editing;
- runner generation or execution;
- model-module edits;
- arbitrary Python callables, `lambda`, `eval`, `exec`, imports, or notebook variables.

Add any out-of-scope item only when the concrete user task explicitly asks for it and current `.experimentspec` support exists.

## Required process

1. Inspect the model module and, if present, the `.modelspec` source that generated it.
2. Derive model binding, state names, input/regimen names, observable names, and unit assumptions from public metadata or source, not from guesses.
3. Draft the minimal baseline design before editing: model, units, time grid, initial state, regimen, study case, execution policy, outputs, and dataset.
4. Create or update only the target `.experimentspec` unless the user explicitly authorizes adjacent files.
5. Validate parser, static validation, model-bound validation, and lowering using implemented APIs or the narrowest existing tests through `tools/agent/`.
6. Execute the experiment, generate a runner, or create/extend a notebook only if explicitly requested after the baseline source exists.

## Follow-on path

After the baseline validates, the next task may use the general `.experimentspec` prompt to add metrics, datasets, population, dynamic behavior, or execution details:

```text
.github/prompts/create-experiment-spec.prompt.md
.github/prompts/flow-study.prompt.md
.github/prompts/<dominant-flow>.prompt.md
```

If a generated notebook already exists and must be extended, keep the `.experimentspec` as the reproducible source and use:

```text
.github/prompts/notebook-edit.prompt.md
.github/prompts/action-extend.prompt.md
.github/prompts/<dominant-flow>.prompt.md
```

## Validation and reporting

Use canonical repository wrappers where available. If no dedicated helper exists for the exact baseline validation, inspect the implemented experiment-spec APIs and use a small repository-local helper or focused tests rather than embedding long ad-hoc commands in the final workflow.

Report:

- model module and optional `.modelspec` inspected;
- `.experimentspec` file changed;
- selected version and included sections;
- assumptions about units, initial values, regimen, and outputs;
- validation commands, exit codes, and log paths if available;
- whether evidence is static, sandbox, generated-artifact, notebook, fake-first, or real-runtime.
