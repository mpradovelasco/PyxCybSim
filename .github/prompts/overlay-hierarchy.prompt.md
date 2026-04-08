---
description: Overlay for cohort/subject/therapy hierarchy in notebooks.
---

Use this overlay when the notebook should add or refine cohort, subject, or therapy hierarchy while preserving the current workflow layer.

Overlay rules:
- Do not change the current workflow layer.
- Keep the hierarchy explicit and easy to inspect.
- Reuse existing scientific objects, simulation definitions, and outputs when possible.
- Avoid hidden defaults.

When applied:
1. Identify the current experimental hierarchy already present.
2. Add focused cells for cohorts, subjects, therapies, or related summaries.
3. Keep execution order top-to-bottom consistent.
4. Make assumptions and hierarchy semantics explicit.
