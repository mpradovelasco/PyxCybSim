---
mode: agent
tools: ['codebase']
description: Create or revise a declarative PyxCybSim LINEAR v0.1 model specification and optionally generate the corresponding Python model module.
---

<!-- pyxcybsim-prompt-resolution-v1 -->

------

## mode: agent tools: ['codebase'] description: Create a declarative LINEAR v0.1 model specification and optionally generate the corresponding Python model module.

## Prompt resolution contract

- Canonical repository path: `.github/prompts/create-model-linear-spec.prompt.md`.
- Short reference alias: `/create-model-linear-spec`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/create-model-linear-spec.prompt.md`.
- Do not assume implicit slash-command resolution; if the file cannot be found at the canonical path, state that explicitly before proceeding.
- Read `.github/copilot-instructions.md` as the base project instruction layer before applying this prompt.

## Base authority

- `.github/copilot-instructions.md` is the execution authority for project-wide architecture, unit handling, validation discipline, scientific constraints, and layer separation.
- This prompt only narrows the active task scope.
- Do not duplicate or override the base instructions.
- Select validation from the actual artifact being changed: declarative model spec, generated Python model module, tests, notebook, dataset/export, integration, documentation, or prompt file.

## Purpose

You are creating a **declarative LINEAR model specification** for PyxCybSim.

This prompt supersedes the older direct-to-Python model creation workflow for generic LTI models when the user wants the new declarative model-definition layer.

The primary deliverable is a human-readable LINEAR v0.1 model specification, not a hand-written Python model module.

The intended pipeline is:

```text
user scientific/model requirements
    -> declarative LINEAR v0.1 model spec
    -> parser / IR
    -> dimensional validator
    -> numeric lowering
    -> optional generated Python model module
```

The declarative spec is the source of truth. Generated Python modules, when requested, are derived artifacts.

## Target family

Generic **linear time-invariant** model for a single compound, written in amount coordinates:

```text
dA/dt = K A + B u(t)
```

Use this prompt when the requested model is linear and the user wants a declarative model source rather than a hand-written Python model.

Use a more specific prompt only if the user explicitly requests a family-specific model workflow, for example:

- mammillary LTI prompt;
- PBPK flow-limited tissue prompt;
- non-linear model prompt;
- hybrid model prompt.

If the user request is nonlinear, do not force it into this prompt. State that the current declarative spec layer is LINEAR v0.1 only unless nonlinear declarative support has already been implemented.

## Primary implementation layer

Use the declarative model specification infrastructure under:

```text
core/models_py/specs/
```

Expected components include, when present:

- parser / IR;
- dimensional validator;
- numeric lowering;
- codegen.

Do not bypass this layer by hand-writing a model module unless the user explicitly asks for the legacy direct-Python workflow.

## Default artifact locations

Unless the user gives a different repository convention, use:

```text
pyxcybsim/models/models_py/
```

for declarative model specification files.

If this directory does not exist and the task requires a persisted spec file, create it.

Recommended file extension:

```text
.modelspec
```

Recommended filename pattern:

```text
<safe_snake_case_model_name>.modelspec
```

Example:

```text
pyxcybsim/models/models_py/two_comp_depot.modelspec
```

Generated Python modules, when explicitly requested, should be written to:

```text
pyxcybsim/models/models_py/
```

using the existing codegen layer.

Do not modify `pyxcybsim/models/models_py/__init__.py` unless the user explicitly requests package-level registration.

## Required process

1. Inspect the user requirements carefully.
2. Determine whether the model is compatible with LINEAR v0.1.
3. If required information is missing, ask for it only if the ambiguity prevents a scientifically meaningful specification.
4. Otherwise, make explicit assumptions and proceed.
5. State the intended declarative model design before editing:
   - model name;
   - canonical units;
   - parameter list with nominal values and units;
   - core states;
   - extended states;
   - core inputs;
   - extended inputs;
   - nonzero `Kcore` entries;
   - nonzero `Kext` entries;
   - nonzero `Bcore` entries;
   - nonzero `Bext` entries;
   - observables, if any;
   - whether code generation is requested or not.
6. Create or update the `.modelspec` declarative model spec file.
7. Validate the spec using the implemented parser / validator / lowering tests or a focused direct check.
8. If and only if the user explicitly asks to generate the Python model module, invoke the codegen workflow and validate the generated module.
9. Report files changed, validation commands, exit status, log path when available, and any deferred items.

## Declarative LINEAR v0.1 requirements

The specification must use the implemented LINEAR v0.1 DSL.

Required header:

```text
MODEL: <ModelName>
TYPE: linear
VERSION: 0.1
```

Required sections:

```text
UNITS:
PARAMETERS:
STATES CORE:
STATES EXTENDED:
INPUTS CORE:
INPUTS EXTENDED:
KCORE NONZERO:
KEXT NONZERO:
BCORE NONZERO:
BEXT NONZERO:
```

Optional sections:

```text
OBSERVABLES CORE:
OBSERVABLES EXTENDED:
META:
```

The model must respect the PyxCybSim matrix convention:

```text
K[destino, origen]
```

That is:

```text
K[row, col] = K[destination_state, source_state]
```

Do not transpose the transfer terms.

## Units

The spec must define canonical units:

```text
UNITS:
  time: <unit>
  amount: <unit>
  input: <amount/time unit>
```

Optional but recommended:

```text
  volume: <unit>
  concentration: <amount/volume unit>
```

Examples:

```text
UNITS:
  time: h
  amount: mg
  input: mg/h
  volume: L
  concentration: mg/L
```

The `input` unit must be dimensionally compatible with `amount/time`.

## Parameters

Declare every model parameter explicitly with nominal value and unit when dimensional.

Example:

```text
PARAMETERS:
  CL = 1.2 L/h
  Vc = 10.0 L
  Q = 2.5 L/h
  Vp = 20.0 L
  ka = 0.8 1/h
  F = 0.7
```

Rules:

- dimensional parameters must carry units;
- dimensionless parameters may omit units;
- use clear PK/PBPK names;
- do not hide route, regimen, lag, dose, or population logic inside structural parameters unless the user explicitly requests a structural administration parameter.

## States and inputs

Declare the core and extended realizations explicitly.

Example:

```text
STATES CORE:
  Ac
  Ap

STATES EXTENDED:
  Ac
  Ap
  Adep

INPUTS CORE:
  u_c

INPUTS EXTENDED:
  u_c
  u_dep
```

Guidelines:

- core should represent the intrinsic disposition system;
- extended may add depots, absorption states, lymphatic transit states, or other linear structural states;
- route-specific dose splitting, lag windows, finite zero-order inputs, covariates, and IIV normally belong to scenario/notebook layers, not the structural spec.

## Matrix entries

Declare only nonzero entries.

Example:

```text
KCORE NONZERO:
  K[Ac,Ac] = -(CL/Vc + Q/Vc)
  K[Ac,Ap] = Q/Vp
  K[Ap,Ac] = Q/Vc
  K[Ap,Ap] = -Q/Vp
```

Example extended system:

```text
KEXT NONZERO:
  K[Ac,Ac] = -(CL/Vc + Q/Vc)
  K[Ac,Ap] = Q/Vp
  K[Ac,Adep] = ka
  K[Ap,Ac] = Q/Vc
  K[Ap,Ap] = -Q/Vp
  K[Adep,Adep] = -ka
```

Input matrix example:

```text
BCORE NONZERO:
  B[Ac,u_c] = 1

BEXT NONZERO:
  B[Ac,u_c] = 1
  B[Adep,u_dep] = 1
```

Rules:

- `K` entries must be dimensionally compatible with `1/time`;
- `B` entries must satisfy `[B_ij] * [input] = amount/time`;
- entries not declared are zero;
- avoid implicit assumptions about omitted transfers.

## Observables

Declare observables if the user requests them or if they are standard for the model.

Example:

```text
OBSERVABLES CORE:
  Cp = Ac / Vc
  A_total = Ac + Ap

OBSERVABLES EXTENDED:
  Cp = Ac / Vc
  A_total = Ac + Ap + Adep
```

Current LINEAR v0.1 behavior:

- observable units are inferred by the validator;
- observable C matrices are not required unless explicitly implemented and tested;
- do not invent observable classifications such as concentration/amount if that feature is not implemented.

## Out of scope for this prompt

Unless explicitly requested and already supported by the codebase, do not implement:

- nonlinear declarative specs;
- hybrid declarative specs;
- scenario generation;
- dose-event generation;
- notebooks;
- datasets;
- metrics;
- PKNCA exports;
- Modelica/FMUs;
- population covariates;
- inter-individual variability;
- route-specific regimen construction;
- stability/Hurwitz checks;
- Metzler checks;
- positivity checks;
- mass-balance checks;
- observable linearity classification;
- package-level generated model registration.

## Optional code generation

If the user explicitly requests Python module generation from the declarative spec, use the implemented codegen layer.

Do not hand-write the Python model module.

The generated module must be parameterized:

- `build_matrices(params)` must recompute `K` and `B` from parameter values;
- do not emit fixed numeric snapshots;
- changing parameters with `dataclasses.replace(...)` must change the matrices.

Generated modules should expose:

- parameter dataclass;
- `nominal_params()`;
- `build_matrices(params) -> LinMatrices`;
- `make_model(params=None) -> LinModel`.

Do not update `pyxcybsim/models/models_py/__init__.py` unless the user requests registration.

## Validation selection

For a declarative spec-only task, run a focused parse/validate/lower check. Prefer adding or using a small test if the model is intended to remain in the repository.

Recommended direct validation pattern:

```powershell
conda run --no-capture-output -n om_env python -c "from pathlib import Path; from core.models_py.specs import parse_model_spec; from core.models_py.specs.validator import validate_linear_model_spec; from core.models_py.specs.lowering import lower_linear_model_spec; text=Path(r'<SPEC_PATH>').read_text(encoding='utf-8'); spec=parse_model_spec(text); report=validate_linear_model_spec(spec); lowered=lower_linear_model_spec(spec); print(spec.model_name, report.ok, lowered.core.K.shape, lowered.extended.K.shape)"
```

### Persisted model specification validation

When a declarative model specification is created or modified under:

    pyxcybsim/models/models_py/

validate that specific `.modelspec` file before finishing the task.

The required validation pipeline for the created or modified specification is:

```python
text = spec_path.read_text(encoding="utf-8")

spec = parse_model_spec(text)

validate_linear_model_spec(spec)

lower_linear_model_spec(spec)
```

The validation must succeed without errors.

Do not require validating every persisted `.modelspec` in the directory as part of this prompt. Full-directory validation of all declared model specifications is a separate maintenance task and should only be performed when explicitly requested.

This prompt must never silently skip validation of the specification that was created or modified in the current task.

## Reporting requirements

At completion, report:

1. Created or modified files.
2. Whether the deliverable is:
   - spec only;
   - spec + generated Python module.
3. Design summary:
   - states;
   - inputs;
   - key transfers;
   - observables.
4. Validation commands attempted.
5. Exit status.
6. Log paths when available.
7. Any assumptions made.
8. Any deferred items.

Do not claim validation success if validation was blocked or not executed.

## Suggested response structure

1. Short design summary.
2. Files changed.
3. Validation summary.
4. Deferred items or assumptions.
