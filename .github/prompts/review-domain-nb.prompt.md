---
description: Cross-layer workflow prompt for reviewing notebooks whose computation runs but results look physiologically or pharmacokinetically wrong.
---

Use this workflow when a notebook executes computationally but the results do not look plausible from the physiological, pharmacokinetic, or modeling-expert point of view.

This is a cross-layer expert-sanity workflow.
Do not assume a single layer.
The source may lie in one or more of these layers:
- model assumptions or parameters
- system realization and coordinate conventions
- units and time scales
- simulation setup
- orchestration and scenario definition
- event semantics
- dataset interpretation
- metric definitions or plotting/interpretation choices

Review protocol:
1. Inspect the whole notebook and build a short layer map.
2. Identify where the suspicious result first becomes visible.
3. Trace upstream scientific assumptions and transformations across cells.
4. Distinguish clearly between:
   - computational correctness
   - modeling assumptions
   - physiological or PK plausibility
   - interpretation or plotting artifacts
5. Propose the smallest set of notebook changes needed to make the analysis scientifically more defensible.
6. Preserve workflow structure unless it contributes directly to the issue.

If the user provides an external behavior note, guideline, or expert reference in the concrete prompt:
- treat it as an explicit review criterion
- compare notebook behavior against it
- state where the mismatch appears and in which layer it is likely introduced

When modifying cells:
- touch all affected cells if needed, but avoid broad rewrites
- make assumptions explicit
- suggest compact diagnostic plots or summary checks that can discriminate between competing explanations
