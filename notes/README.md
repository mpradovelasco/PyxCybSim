# Operational notes and local evidence

`notes/` is the repository area for temporary work, session handoffs, raw or
near-raw execution evidence, and local investigations. It is not a canonical
architecture, design, scientific, or operational documentation tree. Durable
knowledge belongs under `doc/` and must be reconciled with current source,
tests, configuration, specifications, and canonical wrappers before promotion.

Recommended locations are:

```text
notes/agent-runs/YYYY-MM-DD/  # dated commands, logs, reports, and runtime evidence
notes/session-compress/       # temporary handoffs and compressed context
notes/investigations/         # incomplete or transient investigations
notes/local/                  # machine-specific material
```

Existing `notes/copilot-sessions/` and `notes/dev-sessions/` paths remain valid
for legacy evidence. Do not move them mechanically when a tool or historical
reference depends on their current path.

Raw logs stay in dated operational directories and normally remain ignored by
Git. A session handoff expires once its durable conclusions have been promoted
or merged and its remaining value is only evidentiary. No new durable standalone
design document may remain indefinitely under `notes/`.

If a Markdown note is intentionally versioned, it must live in an operational
subdirectory and start with lifecycle metadata:

```yaml
---
status: operational | investigation | historical
created: YYYY-MM-DD
review_by: YYYY-MM-DD
canonical_destination:
---
```

The `review_by` date is a review trigger, not an automatic deletion date.
Untracked or ignored raw logs do not require front matter. At phase or
investigation closure, promote durable content, archive historical content, or
explicitly retain the note as operational evidence.

See [Documentation lifecycle](../doc/documentation_lifecycle.md) for authority,
promotion, archive, deletion, book-candidate, and validation-evidence rules.
