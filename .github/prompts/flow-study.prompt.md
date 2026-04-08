---
description: Workflow prompt for declarative high-level studies.
---

Use this workflow when the notebook should be organized around the declarative Study API or another high-level study abstraction.

Primary reference:
- `Hybrid_studyAPI.ipynb`

Scope:
- Prefer declarative study structure over low-level orchestration.
- Keep the notebook focused on study definition, execution, and structured result presentation.
- Do not fall back to low-level runner code unless explicitly requested.

When extending incrementally:
1. Inspect any existing model/system/manager cells already present.
2. Add only the study-layer cells needed for the requested extension.
3. Reuse previously defined scientific objects where sensible.
4. Keep the declarative layer explicit and inspectable.

Preferred additions:
- study configuration
- cohort/subject/therapy or case declarations
- execution through the study layer
- structured result summaries
- brief note on what remains declarative versus what belongs in reusable Python code
