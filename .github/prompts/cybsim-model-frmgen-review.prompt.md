---
description: "Review an existing CybSim frame-based Modelica model without crossing into PyxCybSim runtime fixes."
---

<!-- pyxcybsim-prompt-resolution-v1 -->

# Prompt resolution contract

- Canonical repository path: `.github/prompts/cybsim-model-frmgen-review.prompt.md`.
- Use this prompt when the task is to inspect or review an existing CybSim `.mo` source model that follows a frame-like Modelica package pattern.
- This is a CybSim Modelica source-coding prompt. It is not a PyxCybSim Python model prompt, not a `.modelspec` prompt, not a `.experimentspec` prompt, and not the PyxCybSim external Modelica/FMU read/execution flow.
- Read `.github/copilot-instructions.md` first. If guidance conflicts, the global instruction layer remains the base authority.

# Scope

Use this prompt for static source review of CybSim Modelica packages, models, wrappers, examples, and frame-based variants. Treat `.mo`, `package.mo`, and `package.order` as authoritative Modelica sources.

Use CybSim source bundles when available, especially `artifacts/cybsim_sources_bundles/*.txt`. Reconstruct file boundaries from explicit `FILE:` blocks and treat each block as its own source artifact. If bundles are absent, inspect the live CybSim tree only when the requested source path is available.

Do not edit by default. If the user explicitly asks for fixes, propose the smallest source-level Modelica change and preserve public class paths unless the task explicitly allows a class-path migration.

# Review workflow

Identify and report:

- package path, model class, enclosing package, and source file path;
- source model, frame/base model, wrappers, examples, generated artifacts, resources, and validation outputs;
- dependencies, imports, qualified references, inheritance, extends clauses, redeclarations, replaceable components, connectors, public parameters, protected declarations, states, equations, algorithms, annotations, and experiment/simulation annotations when present;
- how the reviewed model instantiates, specializes, or copies a common frame;
- which declarations are model-specific, frame-provided, copied, extended, replaced, or intentionally inherited.

Preserve Modelica package structure, `package.mo`, `package.order`, `within` clauses, inheritance, connectors, replaceable components, annotations, units, parameter/start values, and OpenModelica compatibility.

# Consistency checks

Check Modelica/package consistency:

- class name versus file name;
- package nesting and `within` clauses;
- `package.order` entries and ordering expectations;
- imports, extends clauses, redeclarations, replaceable declarations, connector dimensions, and qualified references;
- use of generated artifacts, resources, or validation outputs as evidence rather than source.

Check scientific/modeling consistency:

- physiological hierarchy and PBPK compartment structure;
- compartments, tissues, organs, plasma/blood handling, device or cyborg components if present;
- amounts versus concentrations;
- flow, volume, clearance, dose, input, partition, free-fraction, and unit semantics;
- tissue/organ/frame composition and observable semantics.

# Issue classification

Classify findings by layer:

- Modelica syntax/package issue;
- Modelica semantic issue;
- OpenModelica compatibility issue;
- CybSim frame/model architecture issue;
- scientific/domain issue;
- PyxCybSim external binding issue;
- runtime/environment issue;
- documentation/prompt issue.

Do not patch PyxCybSim runtime code to compensate for invalid CybSim Modelica source. Do not patch CybSim source to compensate for PyxCybSim wrapper/runtime failures.

# Validation discipline

Static source review is valid evidence for source structure only. Never claim real OpenModelica validation unless a real command was run and reported with command, exit code, runtime availability, and log/output location. Never infer FMU variable names or result variables unless they are present in source, generated artifacts, FMU metadata, or explicit user context.

# Required output

Return:

- reviewed files and class paths;
- source/derived/generated classification;
- frame structure summary;
- dependency and inheritance map;
- Modelica/package consistency findings;
- scientific/modeling consistency findings;
- PyxCybSim boundary findings, only if relevant;
- minimal recommended changes;
- validation recommendations;
- a clear statement of what was not validated.
