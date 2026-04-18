---
description: Base prompt for StraubeLTI notebook generation in PyxCybSim.
---

Use this prompt when the notebook is centered on the linear Straube model.

Role:
- Treat StraubeLTI as the primary scientific and structural context.
- Prefer project-compatible imports, naming, parameter handling, and execution style.
- Use the tutorial notebook `BuildingLTIStraube.ipynb` as the main reference notebook for model construction patterns.

Notebook policy:
- Generate only what is explicitly requested.
- Keep the notebook executable top to bottom.
- Keep code cells focused and markdown short.
- Do not invent pharmacokinetic assumptions that are not already present in the repository or in the user request.
- Preserve unit semantics explicitly.

If extending an existing notebook:
1. Inspect current cells first.
2. Preserve existing imports, names, and established narrative unless they are clearly inconsistent.
3. Keep consistency with previous linear-model cells.
4. Append or insert focused cells instead of rewriting unrelated content.

Output discipline:
- Start with a short plan.
- Then generate or modify notebook cells.
- Clearly mark assumptions and reusable pieces that could later move into Python modules.
