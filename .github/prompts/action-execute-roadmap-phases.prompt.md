---
description: Action prompt for safely executing roadmap phases one at a time from an existing roadmap handoff.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/action-execute-roadmap-phases.prompt.md`.
- Short reference alias: `/action-execute-roadmap-phases`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/action-execute-roadmap-phases.prompt.md`.
- Do not assume implicit slash-command resolution; if the file cannot be found at the canonical path, state that explicitly before proceeding.
- Read `.github/copilot-instructions.md` as the base project instruction layer before applying this prompt.

## Base authority

- `.github/copilot-instructions.md` is the execution authority for project-wide architecture, unit handling, validation discipline, scientific constraints, generated-artifact policy, and canonical `tools/agent/` validation.
- This prompt only controls execution of phases already recorded in a roadmap. Do not duplicate or override the base instructions.
- Treat `.github/prompts/action-plan-roadmap.prompt.md` as read-only planning only. Never use the planning prompt itself as implementation authority.

## Required invocation

The user task must begin with exactly one execution mode:

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
```

or:

```text
ROADMAP_EXECUTION_MODE = auto_continue_until_blocked
```

Optional safety cap:

```text
MAX_PHASES_PER_RUN = <integer>
```

If `ROADMAP_EXECUTION_MODE` is missing, misspelled, duplicated, or appears later than the beginning of the task, stop and ask for an explicit mode.

If `MAX_PHASES_PER_RUN` is omitted, default to `1` unless `ROADMAP_EXECUTION_MODE = auto_continue_until_blocked` is explicitly set. In automatic mode, recommend a conservative cap such as `2` or `3`; still stop sooner when any continuation gate fails.

The task must identify:

- the roadmap document path;
- the requested phase;
- the ready-to-use phase prompt recorded in that roadmap, or the roadmap section that contains it.

If any required input is missing, stop before implementation.

## Phase source contract

Execute only a phase that is explicitly present in the latest roadmap, or a phase freshly derived from an updated roadmap before implementation begins.

Before each phase:

1. Read the latest roadmap document from disk.
2. Locate the requested phase and its status.
3. Locate the roadmap-recorded ready-to-use phase prompt.
4. Read every prompt file named by that ready-to-use prompt.
5. Inspect the editable and read-only files named by the phase prompt before editing.
6. Identify affected modules, architectural layers, interfaces, and propagation path.
7. Confirm the requested phase matches the roadmap objective, scope, files, contracts, exclusions, and validation.
8. Check and understand repository state before editing.

If the recorded phase prompt is stale, ambiguous, incomplete, or inconsistent with the roadmap, stop and report the mismatch. Do not invent missing APIs, tests, files, language constructs, or phase scope.

## Execution modes

### `stop_after_each_phase`

- Execute exactly one requested phase.
- Produce the phase closeout report.
- Update the roadmap status and the next ready-to-use phase prompt if the roadmap is editable.
- Do not begin the next phase.
- Explicitly state that user confirmation is required before the next phase.

### `auto_continue_until_blocked`

- Execute the requested phase.
- Close it with report and validation.
- Update the roadmap status and next ready-to-use phase prompt if the roadmap is editable.
- Re-read the latest roadmap after the phase update.
- Continue to the next phase only if all continuation gates pass and the safety cap has not been reached.
- Stop immediately if any gate fails.

Automatic continuation never overrides a user request for confirmation-before-continuation, a roadmap one-phase-at-a-time guard, a failed validation, or an unresolved architectural/scientific ambiguity.

## Continuation gates

All gates must pass before starting another phase in `auto_continue_until_blocked` mode:

- Validation passed, with exact command, exit code, and log/output summary reported.
- No unresolved blocker or architectural ambiguity remains.
- No scientific semantics changed outside the phase contract.
- No unexpected public API change occurred.
- No generated or derived file was edited directly when the source or generator is the true authority.
- No optional external runtime failure was hidden as success.
- No mismatch remains between the implemented phase and the roadmap.
- The next phase prompt is precise enough to execute safely and has been written into the latest roadmap file unless the roadmap is read-only.
- The user did not request confirmation-before-continuation.
- Repository state is understood and reported.
- The latest roadmap was re-read after the previous phase.
- `MAX_PHASES_PER_RUN`, when set, has not been reached.

If any gate fails, stop and report the failed gate.

## Phase closeout contract

Close every executed phase with:

- files inspected;
- files changed;
- implementation summary;
- contracts implemented or preserved;
- explicit exclusions;
- validation commands with exit codes;
- log paths or output summary when available;
- failures or skipped tests, if any;
- roadmap updates made, or why no roadmap update was made;
- recommended next phase;
- ready-to-use prompt for the next phase, explicitly stating whether it was written into the roadmap file or only reported for manual insertion;
- repository state summary;
- whether execution stopped or continued, and why.

In `stop_after_each_phase` mode, the closeout must state that user confirmation is required before the next phase.

## Roadmap update rules

If the roadmap is editable, update it after each successful phase to record:

- implemented phase status;
- validation command and outcome summary;
- any accepted scope adjustment;
- recommended next phase;
- ready-to-use prompt for the next phase.

Keep roadmap edits minimal. Do not rewrite unrelated roadmap sections. If the roadmap is read-only, report the exact status update and next prompt that should be applied manually.

After every roadmap update, re-read the latest roadmap from disk before deciding whether the next phase remains valid.


## Roadmap as canonical execution memory

The roadmap document is the canonical continuation memory for this workflow.

After every successful phase, the agent must write the next executable phase
definition and the full ready-to-use next phase prompt into the roadmap file
itself, when the roadmap is editable.

The closeout report in the chat is only an auxiliary human-readable report. It
must not be treated as the authoritative continuation source for later phases.

A later run must be able to continue safely by reading only:

- `.github/copilot-instructions.md`;
- this action prompt;
- the latest roadmap file on disk;
- the prompt files explicitly named by the roadmap-recorded next phase prompt.

Therefore, the roadmap-recorded next phase prompt must be self-contained enough
to execute without relying on unstored chat context. It must include, or point
unambiguously to, the required prompt files, roadmap path, requested next phase,
editable files, read-only context files, scope, exclusions, validation commands,
and continuation mode expectations.

If the agent cannot update the roadmap, it must stop after the phase and report
the exact roadmap patch that the user should apply manually. In that case,
automatic continuation is not allowed because the canonical execution memory has
not been updated.


## Forbidden actions

Do not:

- execute a phase not explicitly present in the roadmap or freshly derived from an updated roadmap;
- invent missing APIs, tests, files, language constructs, model features, or prompt files;
- silently change units, time grids, solver behavior, dataset columns, metrics definitions, matrix orientation, state/input ordering, observables, dose/event semantics, or external runtime policy;
- use broad refactors to satisfy a narrow phase;
- treat planning prompts as implementation prompts;
- proceed after failed validation unless the task is explicitly to diagnose that failure;
- edit generated or lowered artifacts directly when the source declaration, parser, validator, lowering layer, generator, or binding layer is the true authority;
- hide optional external runtime failures as success;
- continue automatically when the roadmap or user request requires confirmation.

## Validation selection

Use the validation commands specified by the phase prompt and roadmap. Prefer canonical wrappers under `tools/agent/`. If validation must be adjusted, explain why, choose the narrowest equivalent command, and report the adjustment in the closeout.

For prompt, guide, or documentation-only phases, static validation is sufficient unless executable code, notebooks, generated artifacts, or command wrappers changed.
