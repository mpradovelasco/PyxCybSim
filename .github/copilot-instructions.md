# Copilot instructions for PKMetrics

## Project style

- Prefer clear, modular, scalable designs over quick fixes.
- Preserve separation of concerns between:
  - model definition
  - numerical execution
  - experiment/scenario orchestration
  - metrics and datasets
- Avoid introducing hidden coupling between scientific logic and tooling utilities.
- Keep solutions explicit and easy to inspect.

## Python guidelines

- Write production-quality Python.
- Prefer readable, well-factored code with small functions.
- Preserve compatibility with the existing project structure and naming conventions.
- Avoid unnecessary dependencies.
- Use type hints where reasonable.
- Keep docstrings concise and technical.
- Do not silently change units semantics or model conventions.

## Scientific/modeling guidelines

- Be careful with units, dimensions, and numerical assumptions.
- Do not invent pharmacokinetic or systems-modeling assumptions.
- When modifying simulation or metrics code, preserve current API contracts unless explicitly requested.
- Prefer incremental changes over broad refactors.

## Notebooks

- Generate notebooks only when explicitly useful.
- Prefer notebooks that:
  - are executable top to bottom
  - contain short markdown explanations
  - keep code cells focused
  - avoid unnecessary duplication
- For PKMetrics notebooks, prefer examples that can later be migrated into reusable Python modules.

## Notebook evolution policy

- Treat notebook development as incremental unless the user explicitly requests a full rewrite.
- Before extending a notebook, inspect its current structure and identify the insertion points for new cells.
- Preserve naming, imports, helper functions, and narrative established by the existing cells unless they are clearly inconsistent.
- Prefer appending focused new sections over rewriting earlier sections.
- Avoid duplicating setup, imports, or utility code across distant cells.
- Keep the notebook executable top to bottom after every modification step.
- When adding a new analysis layer, maintain consistency with previous cells and state any new assumptions explicitly.

## Tutorial-reference policy

- When a task names a tutorial notebook, inspect that notebook first and use it as the primary structural reference.
- Reuse project-compatible imports, naming patterns, and coding idioms from the referenced tutorial when appropriate.
- Do not copy large tutorial blocks verbatim when a shorter and clearer notebook cell is sufficient.
- If a referenced tutorial notebook is not found, state that explicitly and proceed conservatively.


## Prompt composition policy

- Treat prompt composition as layered:
  - model prompt sets the scientific model context
  - workflow prompt sets the working layer or review mode
  - overlay prompt refines the intent without changing the chosen workflow layer
  - action prompt controls whether to create, extend, or refactor notebook cells
- Do not silently switch workflow layers when several prompt files are active.
- When prompts are combined, preserve the workflow layer unless the user explicitly requests a change.
- If a review workflow is active, diagnose across all relevant layers before proposing edits.

## Cross-layer notebook review policy

- Some notebook reviews necessarily span multiple layers.
- For failing notebooks or notebooks with scientifically suspicious results, inspect the whole notebook first and build a short map of the layers involved.
- Distinguish clearly between:
  - computational errors
  - API or orchestration errors
  - units or dimension errors
  - scientific or physiological plausibility issues
  - presentation or interpretation artifacts
- When fixing a notebook review issue, apply the smallest coherent set of edits across the affected cells.
- Preserve valid parts of the notebook and avoid broad rewrites unless explicitly requested.

## Testing and formatting

- Prefer changes that remain compatible with existing Ruff and pytest workflows.
- When adding logic, suggest where tests should be added.
- Do not reformat unrelated files.

## Communication

- Be concise, technical, and explicit.
- When uncertain, state assumptions clearly.
- Prefer actionable next steps over generic explanations.

## Execution policy for Copilot

- Before proposing edits, identify the affected architectural layer(s).
- For changes in simulation code, explicitly state:
  - preserved API contracts
  - unit assumptions
  - numerical assumptions
- Prefer minimal diffs.
- When modifying behavior, also suggest corresponding pytest coverage.
- Do not edit unrelated files.
- Do not introduce broad renaming or structural refactors unless explicitly requested.
- When uncertainty exists, stop and surface assumptions instead of guessing.

## Project-specific safeguards

- In PKMetrics, preserve the separation between:
  - reusable model templates
  - realized systems
  - simulation specifications
  - execution engines
  - exported datasets and metrics
- Never silently convert or reinterpret time, amount, or input units.
- Do not merge orchestration concerns into model definitions.
- In notebooks, prefer examples that can later migrate into reusable modules.
