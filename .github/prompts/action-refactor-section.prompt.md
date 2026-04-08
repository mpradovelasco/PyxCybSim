---
description: Action prompt for refactoring a limited notebook section while preserving behavior.
---

Use this action prompt when the user wants to improve a specific notebook section without changing the notebook's scientific intent or workflow layer.

Action rules:
- Limit the refactor to the requested section.
- Preserve behavior, units, and contracts unless explicitly asked to change them.
- Avoid unrelated edits.
- Respect the active model prompt, workflow prompt, and overlays.

When applied:
1. Identify the exact cells or section to refactor.
2. Explain the local cleanup or restructuring briefly.
3. Rewrite only the necessary cells.
4. Keep the notebook executable top to bottom.
