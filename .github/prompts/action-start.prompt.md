---
description: Action prompt for creating the initial notebook scaffold or starter cells.
---

Use this action prompt when the user wants the first cells of a notebook or the first minimal executable scaffold.

Action rules:
- Work incrementally.
- Do not overbuild the notebook.
- Prefer a minimal but executable skeleton that can be extended later.
- Respect the active model prompt, workflow prompt, and any overlay already chosen.

When applied:
1. Create the smallest useful top-to-bottom executable starting point.
2. Include only essential markdown.
3. Keep cell roles explicit.
4. Mention the next natural extension points.
