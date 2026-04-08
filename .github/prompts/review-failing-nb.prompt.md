---
description: Cross-layer workflow prompt for reviewing notebooks that currently fail computationally.
---

Use this workflow when a notebook currently fails computationally and the review may span multiple PKMetrics layers.

This is a cross-layer diagnostic workflow.
Do not assume a single layer.
A failing notebook may involve several of these layers at once:
- model templates
- realized systems
- simulation specifications
- execution managers
- sweeps/runners
- dose events and datasets
- studies
- metrics

Review protocol:
1. Inspect the whole notebook and identify the execution path across cells.
2. Build a short layer map of the notebook before proposing fixes.
3. Locate the first failing cell and the upstream cells that define its inputs.
4. Classify the failure source: import/path, object creation, dimensions/units, API mismatch, solver/config, orchestration, dataset construction, or other.
5. Propose the smallest fix that restores consistent execution.
6. Preserve scientific intent and workflow choices unless they are themselves the direct source of failure.

If modifying cells:
- Touch all affected cells if necessary, but do not rewrite the notebook broadly.
- Keep consistency with successful cells that should remain valid.
- State explicitly which cells are causal upstream dependencies of the failure.
- After fixing, suggest one or two focused validation checks.

When useful, ask the user to provide the actual error output in the concrete prompt so the diagnosis can be grounded.
