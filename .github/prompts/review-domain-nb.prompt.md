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

---

## PyxCybSim execution constraints

- Start by identifying the affected architectural layer: foundations, domain model, scenario inputs, scenario execution, datasets/export, metrics, R/Modelica integration, tests, docs, or infrastructure.
- Inspect the referenced files before editing. Treat user-provided files and project sources as authoritative.
- Preserve separation between model definition, system instantiation, numerical execution, scenario orchestration, datasets/export, and metrics.
- Preserve public APIs, import paths, units, dimensions, and numerical behavior unless the user explicitly requests a change.
- Use minimal coherent diffs. Do not reformat or refactor unrelated files.
- For Python code, prefer explicit contracts, top-level picklable functions when multiprocessing may apply, type hints where useful, concise technical docstrings, and deterministic behavior.
- When adding or changing behavior, add or update the smallest relevant tests and state the exact validation command.
- If evidence is insufficient, stop and state exactly what is missing instead of inventing implementation details.
