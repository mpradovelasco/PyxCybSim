# UX2-SF conversational usability and compaction recovery

## Baseline and author evidence

Local and live published `main` matched
`f71cd67e69fc703294ddb5aba77c8cd0a5176b18` on 2026-11-05. The single
registered worktree was clean and at that commit on the UX2-E branch. The
implementation uses `codex/l6-ux2-sf-conversation-usability` in the same
checkout and installed `om_env`. No concurrent agent was active in this task.

**AUTHOR UX2-E SMOKE — PASS WITH FOCAL FINDINGS**

The author used Question, `gpt-6-luna`, Fixed max 8,192, Light, Ask each time
and automatic compaction. The author reported about three eligible completed
exchanges. Manual compaction produced
`continuity_invalid_summary_size_or_format;characters=1015;limit=754`.
The author rejected the ratio-derived failure and the need to press Cancel
after the completed failure. The report also identifies poorly arranged
recovery actions, dense History storage settings and broad Reasoning help.
The original conversation and generated summary are unavailable for replay.

Classification is focal implementation with debugging and saved-file
validation. The authoritative code is in `core/llm` and the Workbench
Assistant service and widgets. Derived Audit, RAM summaries, logs and Qt
settings receipts are evidence. The campaign leaves scientific execution
layers and stored History schema outside the editable set.

## SF1 contract

The starting plan kept the two most recent eligible pairs and took a bounded
oldest whole-pair prefix. Light calculated the target as previous summary
characters plus 75% of the new framed text, bounded by the selected level and
the preparation's output-derived character clamp. For example, 1,006 framed
characters with no previous summary yield 754. The exact framed length of the
author's run is unknown. The same target constrained the prompt, lexical
feasibility and result validation. Nine sections and scientific checks applied
after that size gate.

Strict levels now express synthesis goals. The existing 6,000-character
maximum available in Light serves as the application cap for strict summaries
at all levels. RDX continues to admit input, serialization and the reserved
output against applicable provider and model limits. Deliberately reduced
fidelity keeps its existing hard target and separately bound approval.

A bounded local floor uses the required section structure, complete recognized
quantities and protected quotations. The feasibility check compares that
optimistic floor with the text being replaced and the RDX-framed history
representation, including a previous summary, speaker roles, safety framing
and applicable route serialization. It skips dispatch when the plan cannot
help. Candidate checks run after validity, quantities, pins and loss-decision
validation. A useful replacement shrinks historical message and summary
bodies and improves the comparable request representation without growing
any measured dimension. This conservative rule excludes apparent savings
from bookkeeping alone. Measured UTF-8 bytes, characters and estimated
model-context units are separate.

An accepted Summary represents **COMPACTED**. A typed **UNCHANGED** represents
no eligible history or no useful replacement. Invalid, incomplete, stale,
unauthorized or scientifically rejected output represents **FAILED**. Only an
accepted result changes coverage or lineage. The Workbench locally checks
the actual pending stage before installing an automatic replacement. A fitting
question can proceed through ordinary Send on a no-op. Unresolved capacity
pressure keeps the draft and requires a request adjustment.

## SF2 starting lifecycle and correction

The worker queues one terminal result and the UI polls it. The original
`poll_result()` captured its delivery callback, called `shutdown()` and
released `_job` and `execution_active` before running the callback. Starting
compaction had projected an active operation through the Context overview.
Failed validation returned through a path that updated the notice and
continuity controls but skipped the overview refresh. Cancel was always
enabled. The observation is consistent with a stale projection after worker
release. A deterministic native Qt test checks the distinction.

The correction separates completed-job detachment from cancellation and
refreshes the overview and controls after terminal delivery or transition.
Cancel remains available for pending work or approval and late delivery from
a cancelled job cannot take ownership again.

## SF3 recovery contract

The starting Workbench combined a continuity-specific message table with the
core D3 decision table. The fixed grid preserved empty cells when actions
were hidden. A single cause table will supply the primary explanation and
ordered actions. The Workbench will show one recommended action, group
secondary choices, and retain technical diagnostics in Audit. Changing the
synthesis level has no bearing on the strict character ceiling.

## SF4 context and Settings contract

The starting header used capacity unknown for both a missing preparation
and a prepared request on an unverified route. Accepted compaction counted
generation-input framing in the byte comparison. History administration
was interleaved with ordinary Assistant settings. The new presentation
distinguishes those budget states, measures the replaced text bodies, and
puts the existing storage controls in a collapsed section. Opening and
expanding it retain the same read-only policy projection. Measurement,
permission changes and administration remain explicit actions.

**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**
