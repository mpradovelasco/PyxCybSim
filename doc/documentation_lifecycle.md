# Documentation lifecycle

This policy keeps durable PyxCybSim knowledge in `doc/` and operational evidence
in `notes/`. It applies to human and agent-authored material.

## Documentation classes and locations

Canonical documentation describes current architecture, scientific contracts,
design decisions, validation methods, and maintained operating procedures. It
lives under the most specific existing area of `doc/`, including
`architecture/`, `design/`, `decisions/`, `operations/`, `validation/`,
`external-modelica-fmu/`, `declarative/`, and `gui/`. Historical material that
is useful but no longer normative lives under `doc/archive/` and must identify
its date or phase, implementation status, and current replacement.

Operational documentation consists of raw execution evidence, temporary
investigations, session handoffs, machine-specific output, and incomplete
working notes. It lives under `notes/` as described in
[`notes/README.md`](../notes/README.md) and normally remains ignored by Git.
Generated outputs belong in their generator-defined output locations; neither a
new timestamp nor successful generation makes them authoritative.

## Authority order

Resolve conflicts in this order:

1. Current repository code, tests, configuration, specifications, and canonical wrappers.
2. Current tracked design and operational documentation.
3. Current books, only when directly accessible and relevant.
4. Markdown under `notes/`.
5. Previous reports and session handoffs.

A note never overrides newer repository evidence. Preserve the implemented
behavior as current and retain only still-valid rationale or clearly labeled
historical context from a conflicting note.

## Promotion, archive, retention, and deletion

Promote or merge content when it records a stable boundary or contract,
scientific convention, declarative-specification rule, external-runtime
contract, validation method, accepted decision and rationale, persistent
limitation, repository ownership rule, or reproducibility requirement that is
not adequately documented. Rewrite it as canonical prose, remove session and
campaign language, verify it against current authority, and preserve provenance
only when it materially helps interpretation.

Archive completed roadmaps, superseded designs, phase histories, and recovery
narratives that retain historical value. Label each archive as implemented,
superseded, partially implemented, or abandoned and link its current
authoritative replacement when known.

Retain raw logs, transient debugging records, local details, incomplete
investigations, and handoffs under `notes/`. Delete a note only when canonical
sources preserve all useful content, it has no independent historical or
evidentiary value, contains no unresolved decision or unique provenance, and no
reference or tool depends on it. Archive when uncertain.

## Ownership of evidence and derived artifacts

The declaration, source, test, configuration, or generator owns the contract;
generated and derived evidence demonstrates a particular execution only. Keep
the exact command, exit code, runtime type, and log path in canonical validation
documentation only when they remain relevant to reproducibility. Otherwise keep
them in the dated agent-run directory.

Distinguish static inspection, fake-first validation, real-runtime validation,
focal validation, and full-scope validation. External Modelica, FMU, R/PKNCA,
or LLM evidence is valid only for the recorded source, environment, runtime,
command, and result. It must not be generalized into a current runtime claim
after those inputs change.

## Closure and book candidates

Every roadmap phase, long investigation, or implementation campaign closes by
doing exactly one of the following for each durable-looking note: promote or
merge it into current `doc/`, archive it with status and replacement, or retain
it explicitly as operational evidence. Canonical decisions must not remain only
in a session handoff.

Material whose natural destination is a CybSim or PyxCybSim book is recorded as
`BOOK_CANDIDATE` in the relevant audit or closure record. Identify the book and
why repository documentation would duplicate or misplace it. Do not edit an
external book repository unless that repository is explicitly in task scope.

## Continuous and periodic review

Run the lifecycle check at phase closure and before documentation-focused pull
requests:

```powershell
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
```

The check is intentionally objective: it inspects versionable notes, lifecycle
metadata, review dates, raw tracked artifacts, duplicate canonical filenames,
and Markdown links from active canonical documentation to transient session
paths. It does not interpret document semantics and does not scan ignored raw
logs. Review intentionally retained tracked notes no later than their
`review_by` date, with a maximum default review interval of 90 days. In
addition, perform a lightweight quarterly review of open investigations and
handoffs; a repository-wide historical audit is needed only when the policy or
inventory has materially drifted.

The baseline classification is recorded in
[`notes_audit_and_promotion_report.md`](notes_audit_and_promotion_report.md).
