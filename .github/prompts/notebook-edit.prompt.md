---
description: Prompt for making focused, validated edits to an existing PyxCybSim notebook.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/notebook-edit.prompt.md`.
- Short reference alias: `/notebook-edit`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/notebook-edit.prompt.md`.
- Do not assume implicit slash-command resolution; if the file cannot be found at the canonical path, state that explicitly before proceeding.
- Read `.github/copilot-instructions.md` as the base project instruction layer before applying this prompt.

## Base authority

- `.github/copilot-instructions.md` is the execution authority for project-wide architecture, unit handling, validation discipline, notebook execution rules, and scientific constraints.
- This prompt only narrows the active task scope for **editing an existing notebook**.
- Do not duplicate or override the base instructions.
- Select validation from the actual artifact being changed: notebook only, notebook plus module, notebook plus dataset/export, integration, documentation, or prompt file.

Use this prompt when the goal is to **modify, extend, repair locally, reorganize, or add a focused section** to an existing PyxCybSim notebook.

This prompt is not intended to create a full notebook from scratch. For new notebooks from model modules, prefer:
- `.github/prompts/notebook-baseline-evaluation-from-module.prompt.md`
- `.github/prompts/notebook-model-evaluation-from-module.prompt.md`

## Role

You are editing an existing notebook while preserving its scientific meaning, execution order, and reproducibility.

You must:
- inspect the current notebook structure before editing;
- preserve existing working cells unless the requested change requires local modification;
- avoid broad rewrites;
- keep the notebook executable from a clean kernel;
- preserve units, time grids, event semantics, model variants, datasets, and metric definitions;
- report assumptions, validation commands, exit status, and logs.

## Typical use cases

Use this prompt for:

- adding a new section to an existing notebook;
- adding a comparison cell or diagnostic cell;
- improving a final interpretation cell;
- adding a compact plot or table;
- adding a scenario-layer example to an existing direct-simulation notebook;
- replacing one localized workflow cell while preserving surrounding cells;
- updating markdown to match already validated outputs;
- fixing a small notebook-local issue when the root cause is not a reusable module bug.

Do not use this prompt as the main prompt for:
- creating a new complete notebook;
- refactoring reusable modules;
- changing model code;
- changing metrics implementation;
- large scientific reinterpretation of a notebook with suspicious results;
- diagnosing a failing notebook from scratch.

For failing notebooks, prefer `review-failing-nb.prompt.md`.
For scientifically suspicious but executable notebooks, prefer `review-domain-nb.prompt.md`.

## Mandatory first step

Before editing, inspect the notebook saved on disk.

Determine:
- notebook purpose and current section structure;
- existing imports and helper functions;
- existing model/module APIs used;
- current execution assumptions;
- whether outputs are stale, large, or contain errors;
- where the requested change belongs;
- whether the change affects code execution or only markdown.

Prefer using the project helper:

```powershell
conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py <notebook.ipynb> --errors --large-outputs
```

Do not rely on live kernel state.

## Editing policy

- Modify only the notebook unless the user explicitly allows additional files.
- Use notebook-aware editing. Do not use generic text patches that may corrupt notebook JSON.
- Keep changes localized.
- Preserve existing variable names when practical.
- Preserve execution order.
- Avoid duplicated imports and duplicated helper functions.
- Reuse established notebook patterns and project APIs.
- If a similar notebook exists in the repository, inspect it and follow the established pattern rather than inventing a new one.
- Remove temporary diagnostic scripts or cells unless intentionally retained and documented.
- Do not silently alter scientific semantics to make the notebook pass.

## Notebook content policy

When adding cells:

- Add a concise markdown heading.
- Explain the local purpose of the new section.
- Keep code cells short and readable.
- Use project-native APIs.
- Use explicit units.
- Use existing variables when they are still correct.
- Prefer one figure per conceptual group.
- Avoid large outputs.
- Avoid hidden state dependencies.
- Keep export paths explicit and reproducible.

When updating markdown:

- Keep it tied to actual notebook outputs.
- Do not introduce conclusions unsupported by current results.
- Mention assumptions explicitly.
- Do not overstate validation.

When adding plots:

- Use `matplotlib`.
- Use separate figures for conceptually distinct outputs.
- Label axes with units when known.
- Avoid overplotting unrelated quantities.

## Layer discipline

Respect PyxCybSim layer boundaries:

```text
model definition -> scenario/input construction -> execution -> datasets/export -> metrics -> interpretation
```

Do not move logic across layers without explicit justification.

Examples:
- Do not encode dose regimens inside structural model builders.
- Do not change `K` or `B` to simulate a dose event that belongs to the scenario/input layer.
- Do not compute metrics from the wrong realization when the notebook distinguishes core vs extended.
- Do not replace an observable general `C A` with central concentration unless that assumption is explicit.

## Scope control

If the requested edit reveals a reusable module bug:
1. State the evidence.
2. Do not patch the module unless the user allowed module edits.
3. Prefer a minimal notebook-local workaround only if it preserves scientific correctness.
4. Recommend a separate module task with focused tests.

If the requested edit requires rerunning a long or expensive notebook:
- still keep the notebook runnable;
- use the canonical validation command unless the user explicitly restricts runtime;
- report if validation was not executed.

## Validation selection

Choose validation from the actual change.

### Default notebook-edit validation

For code-cell edits, execution-flow edits, plot edits, dataset/export edits, or added sections with code, run both:

1. Static inspection:

```powershell
conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py <notebook.ipynb> --errors --large-outputs
```

2. Clean execution:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_notebook.py <notebook.ipynb> --clear-first --inplace
```

If the notebook is expected to be slow, use explicit timeouts:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_notebook.py <notebook.ipynb> --clear-first --inplace --timeout 600 --command-timeout 1800
```

### Markdown-only edits

For markdown-only edits that do not affect execution semantics:

- static notebook inspection is required;
- clean execution is recommended when practical;
- if clean execution is skipped, state that it was skipped because the edit was markdown-only and report the static inspection result.

### Edits involving external runtimes

If the notebook requires R/PKNCA:

```powershell
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py r pknca
```

If the notebook requires OpenModelica/FMU:

```powershell
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
```

Then run the notebook validation.

### Notebook portability

When the edit affects portability-sensitive behavior, command construction, shell usage, or environment assumptions, also run:

```powershell
conda run --no-capture-output -n om_env python tools/agent/check_notebook_portability.py <notebook.ipynb>
```

## Acceptance criteria

The task is complete only when:

- the requested notebook change is present;
- unrelated notebook sections remain semantically unchanged;
- the notebook remains executable from a clean kernel unless execution is explicitly blocked;
- outputs are not excessively large;
- no hidden live-kernel dependency is introduced;
- units, time grids, model variants, event semantics, and metric definitions are preserved;
- validation commands, exit codes, and log paths are reported;
- any skipped validation is explicitly justified.

## Reporting requirements

At completion, report:

1. Notebook edited.
2. Sections/cells added or modified.
3. Whether any files besides the notebook changed.
4. Validation commands attempted.
5. Exit status for each command.
6. Log paths when available.
7. Assumptions made.
8. Deferred items or recommended follow-up.

Do not claim validation success if validation was blocked or not executed.

## Suggested response structure

1. Short summary of the notebook edit.
2. Files changed.
3. Validation summary.
4. Assumptions and deferred items.
