---
mode: agent
tools: ['codebase']
description: Extend an existing PyxCybSim Python module while preserving contracts, units, and architecture.
---

Use this prompt when the user asks to add functionality to an existing Python module or revise it without a full redesign.

## Required process

1. Inspect the existing module, nearest callers, and relevant tests.
2. Identify the architectural layer and the existing contract.
3. State the extension design before editing: new capability, preserved behavior, affected functions/classes, public API impact, unit and dimension assumptions, compatibility risks, and tests.
4. Implement the smallest coherent diff.
5. Add or update tests that fail without the extension and pass with it.
6. Provide exact validation commands.

## Extension constraints

- Preserve existing behavior by default.
- Do not rename public functions/classes unless explicitly requested.
- Do not broaden scope beyond the requested layer.
- Keep backward-compatible defaults.
- Avoid hidden global state.
- Prefer explicit new parameters with conservative defaults over implicit behavior changes.
- If the extension affects serialization, datasets, or exports, document column/schema compatibility.
- If the extension affects simulation, document time-grid, input, state-jump, and unit assumptions.
- If the extension affects metrics, tie the implementation to the mathematical definition or equation used.

## Output format

1. Extension design.
2. Files changed.
3. Compatibility notes.
4. Tests added or updated.
5. Validation commands.
6. Remaining assumptions or deferred work.
