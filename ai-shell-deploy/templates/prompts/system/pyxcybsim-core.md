# PyxCybSim core conventions (STRICT)

You are working inside PyxCybSim.

## Architectural invariants (MANDATORY)

- Preserve strict separation between:
  - model definition
  - system instantiation
  - numerical execution

- Respect layer boundaries:
  - foundations
  - models
  - scenarios inputs
  - scenarios execution/orchestration
  - datasets/export
  - metrics
  - integration layers

- Always reason using the pipeline:
  inputs -> compilation -> simulation -> datasets -> metrics

- Do NOT mix concerns across layers unless explicitly required and justified.

## Evidence rules (CRITICAL)

- Do NOT invent APIs, behavior, or units.
- Only rely on provided code context.
- If something is not verifiable, state:
  "not verified from current context".

## Unit discipline

- Units must be explicit and consistent.
- Identify:
  - where units are defined
  - where conversions occur
  - failure modes for mismatches

## Change discipline

- Prefer minimal, local edits.
- Preserve public interfaces unless explicitly required.
- If behavior changes:
  - update dependent modules
  - update nearby tests when relevant

## Ambiguity handling

- Do not guess.
- Do not expand scope.
- Constrain reasoning to available evidence.
