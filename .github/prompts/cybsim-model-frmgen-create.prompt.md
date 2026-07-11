---
description: "Create a new CybSim frame-based Modelica model only after extracting the real frmRyu2022 pattern and required scientific inputs."
---

<!-- pyxcybsim-prompt-resolution-v1 -->

# Prompt resolution contract

- Canonical repository path: `.github/prompts/cybsim-model-frmgen-create.prompt.md`.
- Use this prompt when the task is to design or create a new CybSim Modelica model using the same general frame-based pattern as `CybSim.UseCases.Papers.PBPK.frmRyu2022`.
- This is a CybSim Modelica source-coding prompt. It is not a PyxCybSim Python model prompt, not a `.modelspec` prompt, not a `.experimentspec` prompt, and not the PyxCybSim external Modelica/FMU read/execution flow.
- Read `.github/copilot-instructions.md` first. If guidance conflicts, the global instruction layer remains the base authority.

# Repository and source context

Treat `CybSim/` as an independent Git repository even when it is reached through the PyxCybSim checkout. Before designing or editing current CybSim source, resolve and report PyxCybSim and CybSim roots, branches, HEADs, and relevant `status --short` separately. Do not use the outer Git status as CybSim provenance.

Before relying on source bundles, check their provenance with:

```powershell
conda run --no-capture-output -n om_env python tools/agent/cybsim_sources_context_check.py --cybsim-root CybSim --bundle-dir artifacts/cybsim_sources_bundles
```

If freshness is `STALE`, `MISSING`, or `UNVERIFIABLE`, treat the bundle only as a snapshot. Inspect the live CybSim source for current semantics, or stop if live source is unavailable and the design depends on freshness. Do not invent source provenance, package entries, frame details, result variables, or scientific assumptions.

# Required source analysis

Before designing or editing a new model, inspect the actual `frmRyu2022` source from `artifacts/cybsim_sources_bundles/04_usecases_and_tests.txt` or the live CybSim source if the bundle is unavailable. Reconstruct file boundaries from `FILE:` blocks. Also inspect related `package.mo`, `package.order`, and the generic frame template `ModelBuilding/Templates/emptyPBPKframe.mo` when available.

Derive the structure from source, not from memory or assumptions. The current source pattern to verify includes:

- `within CybSim.UseCases.Papers.PBPK;` and a package file such as `frmRyu2022.mo`;
- package extension of `ModelBuilding.Icons.modelsFrame`;
- local imports for CybSim physicochemical data, unit conversions, and user methods;
- a local `livingStructures` class with chemical, tissue, protein, species, and instance definitions;
- user models such as `fullMod`, `lumpedMod`, and `singlePK` extending `livingStructures` and `ModelBuilding.Interfaces.pbpkSingle`;
- application models extending `ModelBuilding.Interfaces.basicApp` or `metaApp`;
- protected desk classes extending `ModelBuilding.Operation.varsDesk`;
- explicit Modelica annotations and experiment annotations;
- `UseCases/Papers/PBPK/package.order` entries for the frame package.

Extract the package organization, package order, common frame/base model, model variants, connectors, public parameters, replaceable or redeclared components, shared submodels, annotations, examples, and validation assumptions before proposing a new model.

Generalize only the architecture pattern. Do not copy Ryu2022-specific chemicals, physiological constants, equations, parameters, component names, observables, or scientific claims unless the user explicitly supplies them as the new model definition.

# Required user inputs

Stop and ask for missing scientific or structural inputs before creating a source model. The task must provide:

- intended class/package target;
- physiological or PBPK structure;
- compartments, tissues, organs, and device/cyborg components if any;
- species, chemicals, metabolites or large compounds, and proteins/genes if any;
- parameters and units;
- equations, flows, partitioning, binding, clearance, and free-fraction assumptions;
- dose/input semantics;
- observables and intended result variables;
- intended simulations or experiment annotations.

# Design before implementation

For creation tasks, produce a design section before editing:

- intended class path;
- files to create or edit;
- package and `package.order` updates;
- frame/base class reuse;
- parameter and connector design;
- equation and connection structure;
- validation plan.

Make explicit which elements are mandatory for the new frame-generated model and which are optional or paper-specific.

# Modelica implementation rules

Preserve Modelica package conventions and OpenModelica compatibility:

- maintain `within` clauses, class names, file names, package nesting, `package.mo`, and `package.order`;
- preserve inheritance, connectors, replaceable/redeclared components, annotations, units, parameter values, and start values unless the design explicitly changes them;
- use existing CybSim frame/base classes, interfaces, unit conversion functions, and package naming conventions;
- avoid speculative model creation. Do not invent physiological constants, chemical parameters, equations, component names, FMU variables, external APIs, or PyxCybSim wrapper contracts.

Keep PyxCybSim `.experimentspec`, FMU export, Python wrappers, datasets, notebooks, and runners out of scope unless the user explicitly requests them after the CybSim source model is valid.

# Scientific consistency rules

Preserve the user-provided scientific model definition. Keep physiological hierarchy, PBPK compartment semantics, amount versus concentration semantics, flow and volume units, dose/input semantics, partitioning, clearance, free fractions, tissue/organ composition, and observables explicit. Stop instead of filling gaps with invented constants, equations, parameters, or variable names.

# Validation plan

Recommend exact source-level validation using the canonical CybSim wrappers:

- static inspection of changed `.mo`, `package.mo`, and `package.order` files;
- static source-bundle freshness check with `tools/agent/cybsim_sources_context_check.py` when bundle artifacts are used as context;
- real environment/package preflight with `tools/agent/cybsim_env_check.py --cybsim-root CybSim --load-package` when OpenModelica evidence is required;
- focused target validation with `tools/agent/cybsim_validate_class.py <CLASS> --cybsim-root CybSim --stages load,exists,restriction,check,instantiate`;
- bounded package/subtree validation with `tools/agent/cybsim_validate_package.py <PACKAGE> --cybsim-root CybSim --roots <ROOTS> --max-classes <N>`;
- matrix/fingerprint capture or comparison with `tools/agent/cybsim_validate_matrix.py --matrix <APPROVED_JSON> --mode capture|compare` only when an approved structured matrix supplies classes, variables, grids, solver options, tolerances, and baseline paths;
- optional FMU export only after source-level validation passes and only when explicitly requested.

Do not compose opaque ad hoc OpenModelica command chains when a canonical wrapper covers the operation. Clearly distinguish static, fake-first, skipped, and real OpenModelica evidence. Real runtime evidence requires command, exit code, runtime availability, and log/output location. All logs, reports, working directories, result files, and fingerprints must remain outside CybSim, normally under `notes/agent-runs/YYYY-MM-DD/`.

Stop instead of designing or editing when required scientific inputs are missing, the source context is stale or unverifiable and live source is unavailable, target CybSim files are dirty or concurrent edits are unclear, the runtime is required but unavailable, package roots/classes are missing, or a requested simulation/fingerprint baseline lacks an approved validation matrix.

# Required output

Return:

- scope and assumptions;
- required user inputs and any missing inputs;
- frame pattern extracted from `frmRyu2022`;
- file/package creation checklist;
- Modelica implementation rules;
- scientific consistency rules;
- OpenModelica validation plan;
- PyxCybSim boundary rules;
- refusal or stop conditions for missing scientific or structural information.
