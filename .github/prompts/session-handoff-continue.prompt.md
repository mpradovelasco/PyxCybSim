# Prompt: session-handoff-continue

## Resolution

This prompt must be referenced explicitly by path:

`.github/prompts/session-handoff-continue.prompt.md`

Short-name resolution, when supported by the active agent instructions:

`/session-handoff-continue` -> `.github/prompts/session-handoff-continue.prompt.md`

## Purpose

Continue a PyxCybSim agent task from a previous session handoff note without losing architectural, scientific, testing, or environment context.

Use this prompt only after a previous session created a Markdown handoff note under `notes/session-compress/`.

## Required inputs

Before acting, read fully:

1. `.github/copilot-instructions.md`
2. The latest or user-specified file under `notes/session-compress/`
3. Any prompt file referenced by that handoff note
4. Any source document explicitly cited by the task or by the handoff note

If any required file is missing, stop and ask the user to provide it. Do not continue from memory.

## Continuation workflow

1. Summarize the handoff in at most one short technical paragraph.
2. Identify the active architectural layer(s): foundations, domain models, scenario inputs, scenario execution, datasets/export, metrics, integration, tests, or documentation/tooling.
3. List the files that must be inspected before further edits.
4. Inspect those files before proposing changes.
5. Resume only from the next unresolved step described in the handoff. Do not redo completed work unless validation shows it is necessary.
6. Preserve minimal diffs and avoid unrelated edits.
7. If the handoff describes a failing test, reproduce that focused failure first before changing production code, unless the handoff already contains a validated minimal fix.

## Environment and command policy

The project Conda environment is `om_env`.

Use commands from the repository root. Do not run pytest from the user home directory.

Preferred validation pattern:

```powershell
conda run -n om_env python -c "import sys; print(sys.executable)"
conda run -n om_env python -m pytest tests core\llm\tests -m "sandbox and not slow" -vv -s --tb=short -x --basetemp=.pytest_tmp
```

If `conda run -n om_env ...` is unavailable in the current shell, an interactive shell may use:

```powershell
conda activate om_env
python -c "import sys; print(sys.executable)"
python -m pytest tests core\llm\tests -m "sandbox and not slow" -vv -s --tb=short -x --basetemp=.pytest_tmp
```

Use `python -m pytest`, not bare `pytest`.

For focused work, run the narrowest relevant test path first, then the broader sandbox suite.

Do not install dependencies or alter project code to mask an environment problem unless the user explicitly requests that.

## Missing-source policy

If the task or handoff cites a source such as `CybSimPKMetrics.pdf`, a notebook, a paper, a dataset, or a prompt file, verify that it is accessible before using it as authority.

If it is missing, stop and request it. Do not reconstruct scientific formulas, API contracts, or validation criteria from memory when a cited source is unavailable.

## Blocked-action policy

Stop and report when:

- a required source is missing;
- the selected Python interpreter is not `om_env` or lacks required packages;
- pytest cannot run because of permissions, collection from the wrong root, or unavailable dependencies;
- filesystem or execution permissions are required;
- the remaining context is again below approximately 10%.

When blocked, report the exact command or file operation attempted, the exact error, and the minimum action needed from the user.

## Expected output

At the end of the continuation session, report:

- files changed;
- validation commands run;
- test results;
- unresolved issues, if any;
- whether a new session handoff note was created.
