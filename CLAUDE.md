# CLAUDE.md — PyxCybSim

Claude Code does not read `AGENTS.md` natively. This file imports it so Claude Code follows
exactly the same contract as Codex, GitHub Copilot, aider and `ai-shell`, without duplicating it.

@AGENTS.md

## Execution authority

`.github/copilot-instructions.md` is the binding execution authority for this repository. It is
the single normative source for architectural layers, the executable/declarative pipelines,
scientific and unit semantics, the agent execution command contract, the long-running command
watchdog policy, the canonical validation matrix, notebook policies, and the final reporting
contract. Read it and follow it. Do not restate it here or anywhere else.

Read on demand, by path, when the task calls for them:

- `.github/copilot-instructions.md` — binding execution authority; always applicable.
- `doc/guia_operativa_agentes_pyxcybsim.md` — operational use of that contract: `tools/agent/`
  wrappers, validation matrix, environment, logs, session closure.
- `doc/guia_prompt_files_copilot_codex.md` — human guide for selecting and combining prompt
  files. Not to be loaded routinely; consult it when the task is choosing or documenting prompts.
- `.github/prompts/README.md` — prompt taxonomy and composition rule.
- `tools/agent/README.md` — canonical wrapper reference and the agent reporting contract.

This file adds nothing to that contract. It records only what is specific to the Claude Code
runtime and is therefore absent from the shared documents.

## Claude Code specifics

**First run.** The first time this repository is opened with Claude Code, Claude Code asks once
whether you trust the files in this folder; accepting is what loads this contract (`CLAUDE.md`,
its `AGENTS.md` import, and `.claude/settings.json`). Declining leaves the session running
without the project contract.

**Shell and editing tools.** The `Bash` tool here is Git Bash, not PowerShell. The project's
Windows-first tooling policy applies unchanged: do not assume Node.js, npm/npx, Bash/sh, or
POSIX utilities are available for project work. Use the `PowerShell` tool for project commands,
keeping the canonical `conda run --no-capture-output -n om_env python tools/agent/<tool>.py ...`
form. Prefer the `Read`, `Edit` and `Write` tools for repository edits over scripted text
transformation, which is what the Windows-first policy means by preferring the agent
environment's editor tools. Use `NotebookEdit` for `.ipynb` files, never a textual patch.

**Long-running commands.** The five-minute assessment threshold, the assessment and action
vocabularies, the per-class timeout guidance and the retry rules are defined only in
`.github/copilot-instructions.md` under `Long-running command watchdog policy`
(`pyxcybsim-command-watchdog-v1`). Apply that policy through the mechanisms this runtime
provides: pass an explicit `timeout` (milliseconds, maximum 600000) on any command that could
approach the threshold, use `run_in_background: true` for work expected to exceed it so control
returns while the command proceeds, and use `tools/agent/run_monitored.py` for any command
without a specialized wrapper. A command that cannot expose progress must be given an explicit
hard timeout before launch.

**Plan mode.** Plan mode is the natural fit for the project's read-only planning policy. Use it
for roadmap, phased-plan, technical-plan, next-phase and phase-definition requests, and with
`.github/prompts/action-plan-roadmap.prompt.md`. Planning does not edit files unless the user
explicitly asks for roadmap, documentation or prompt-system updates.

**Prompt files.** Workflow prompts live in `.github/prompts/*.prompt.md`. When a task names a
workflow, read that file at its path and apply it. Do not duplicate, rewrite, or paraphrase a
prompt file into this repository or into any Claude Code skill or command.

**Protected paths.** Do not edit the following except on the user's direct, explicit instruction
in the session at hand. `.claude/settings.json` also puts them behind an approval prompt.

- `AGENTS.md`
- `.github/copilot-instructions.md`
- `.github/prompts/**`
- `doc/guia_operativa_agentes_pyxcybsim.md`
- `doc/guia_prompt_files_copilot_codex.md`
- `tools/agent/**`

Never write anything under `.codex/`, `.aider*`, `ai-shell/**` or `ai-shell-deploy/**`: those
belong to other agent runtimes. New Claude Code material belongs only under `.claude/`, a root
`CLAUDE.md`, or a personal `CLAUDE.local.md`.

**Subagents.** A subagent inherits this contract and the execution authority. Give audit,
inventory and search work a read-only subagent, and state the protected paths in its prompt.

**Reporting.** The final report format is defined in `.github/copilot-instructions.md` under
`Communication and final reporting`. Use it.
