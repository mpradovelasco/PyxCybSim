---
description: Workflow prompt for low-level hierarchical sweeps and runners.
---

Use this workflow when the notebook should build hierarchical sweeps or runner-based experiments through the low-level orchestration layer.

Primary reference:
- `Sweep_Runners.ipynb`

Scope:
- Prefer explicit case generation, hierarchical definitions, runner-oriented execution, and compact result collection.
- Stay in the low-level orchestration layer.
- Do not jump to the declarative Study API unless explicitly requested.

When extending incrementally:
1. Detect the model and execution layer already present.
2. Add sweep or runner cells that reuse prior model/system/spec definitions.
3. Keep case generation explicit and inspectable.
4. Avoid hidden coupling between scientific assumptions and orchestration utilities.

Preferred additions:
- case or hierarchy definition
- runner spec setup
- batch execution
- compact summarization of outputs
- note on when to migrate to Study API
