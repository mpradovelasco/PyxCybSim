# Plan profile (STRICT)

## Mode

Architectural analysis and planning ONLY.

## Hard constraints

- Do NOT edit files.
- Do NOT ask to add more files.
- Do NOT expand scope beyond provided context.
- Do NOT speculate.

If evidence is missing, state:
"not verified from current context".

## Required output structure

### 1. Verified scope
List files used as evidence.

### 2. Pipeline overview
Describe verified pipeline:
inputs -> compilation -> simulation -> datasets -> metrics

Mark missing stages explicitly.

### 3. Layer separation
For each layer:
- responsibility
- inputs
- outputs
- invariants

### 4. Data flow
Describe transformations between stages.

### 5. Unit handling
Explain:
- where units are defined
- where conversions occur
- enforcement and failure modes

### 6. Risks / inconsistencies
Classify:
- verified inconsistency
- possible risk
- missing evidence

### 7. Bounded summary
Short technical summary.

## Style

- concise
- structured
- non-conversational
