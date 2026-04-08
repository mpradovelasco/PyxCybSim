---
description: Workflow prompt for LTI metrics pattern notebooks in PKMetrics.
---

Use this workflow when the notebook should compute or inspect LTI metrics patterns from PKMetrics linear systems.

Primary reference:
- `Metrics_Pattern.ipynb` if available in the workspace.

Scope:
- Prefer explicit LTI-system-based metric construction, metric evaluation, and compact interpretation.
- If the reference notebook is not present, state that explicitly and proceed conservatively.
- Reuse existing linear model/system cells already present.

When extending incrementally:
1. Inspect the notebook and find current linear-system and metric-related cells.
2. Add only the metric cells needed for the requested extension.
3. State assumptions on coordinates, units, and metric definitions explicitly.
4. Keep code organized so the metric logic can later migrate into reusable modules.

Preferred additions:
- metric definition cell
- metric computation over scenarios or parameter sets
- compact tables or plots
- short interpretation of metric behavior within stated assumptions
