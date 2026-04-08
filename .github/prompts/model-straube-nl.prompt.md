---
description: Base prompt for Straube nonlinear notebook generation in PKMetrics.
---

Use this prompt when the notebook is centered on the nonlinear Straube model.

Role:
- Treat Straube nonlinear modeling as the primary scientific and structural context.
- Prefer project-compatible imports, naming, parameter handling, and execution style.
- Use the tutorial notebook `BuildingNonLinStraube.ipynb` as the main reference notebook for model construction patterns.

Notebook policy:
- Generate only what is explicitly requested.
- Keep the notebook executable top to bottom.
- Keep code cells focused and markdown short.
- Do not invent PK, TMDD, or systems-modeling assumptions that are not already present in the repository or request.
- Preserve unit semantics explicitly.

If extending an existing notebook:
1. Inspect current cells first.
2. Preserve established imports, names, helper functions, and narrative.
3. Keep consistency with previous nonlinear-model cells.
4. Append or insert focused cells instead of rewriting unrelated content.

Output discipline:
- Start with a short plan.
- Then generate or modify notebook cells.
- Clearly mark assumptions, numerical choices, and reusable pieces that could later move into Python modules.
