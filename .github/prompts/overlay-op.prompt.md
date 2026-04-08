---
description: Overlay for notebooks that compare several operating points.
---

Use this overlay when the current notebook should compare several operating points while preserving the current workflow layer.

Overlay rules:
- Do not change the workflow layer already chosen by the user.
- Reuse existing model, system, simulation, or study objects.
- Make operating-point definitions explicit and inspectable.
- Keep result comparison compact.

When applied:
1. Identify what the notebook already uses as the base operating point.
2. Add only the cells required to define and simulate the additional operating points.
3. Present the comparison in a compact and technically clear way.
4. State assumptions explicitly.
