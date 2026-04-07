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

## Testing and formatting

- Prefer changes that remain compatible with existing Ruff and pytest workflows.
- When adding logic, suggest where tests should be added.
- Do not reformat unrelated files.

## Communication

- Be concise, technical, and explicit.
- When uncertain, state assumptions clearly.
- Prefer actionable next steps over generic explanations.