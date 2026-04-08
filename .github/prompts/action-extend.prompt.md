---
description: Action prompt for extending an existing notebook without breaking its structure.
---

Use this action prompt when the user wants to add new capabilities or analyses to the current notebook while preserving consistency with previous cells.

Action rules:
- Inspect the current notebook first.
- Preserve existing imports, variables, helper functions, and narrative unless clearly inconsistent.
- Add targeted cells instead of broad rewrites.
- Respect the active model prompt, workflow prompt, and overlays.

When applied:
1. Identify insertion points.
2. Add only the cells needed for the requested extension.
3. Keep the notebook executable top to bottom after the change.
4. Flag duplicated logic that could later move to a module, but do not refactor it unless asked.
