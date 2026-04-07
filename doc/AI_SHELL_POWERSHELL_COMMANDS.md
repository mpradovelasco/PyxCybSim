# AI Shell PowerShell commands for PKMetrics

This document describes five additional PowerShell commands that complement `ask` in the PKMetrics workflow.

## Commands

### `explain`
Explains a traceback, terminal error, warning, or command output.

Examples:

```powershell
Get-Content error.log | explain
python run_sim.py 2>&1 | explain
explain "OpenModelica failed to build the FMU"
```

Recommended use:
- OpenModelica or FMU errors
- Python tracebacks
- pytest failures
- shell warnings and command output

---

### `ai-status`
Shows the current ai-shell runtime status.

It reports:
- active backend
- repo root
- log directory
- whether `aider` is available
- `AIDER_MODEL`
- whether provider API keys are set

Example:

```powershell
ai-status
```

Recommended use:
- debugging user setup
- checking the current backend/model
- validating multi-user installations

---

### `ask-file`
Asks about a specific file and includes its content as context.

Examples:

```powershell
ask-file .\models_py\linmodels.py "Explain this module"
ask-file .\tests\test_linmodels.py "Suggest improvements"
```

Recommended use:
- understanding a model or utility file
- reviewing tests
- asking for refactoring suggestions

Note:
- this command is intentionally limited to files up to 200 KB

---

### `ask-last`
Uses the most recent PowerShell context.

It combines:
- last command from history
- `LASTEXITCODE`
- most recent PowerShell error

Examples:

```powershell
pytest
ask-last
```

```
python run_sim.py
ask-last
```

Recommended use:

- quick post-mortem after a failure
- understanding why a recent command failed

Note:
- this is a lightweight summary command, not a full terminal capture

---

### `ask-cmd`
Asks for a PowerShell command or short command sequence.

Examples:

```powershell
ask-cmd "find all FMU files and list their sizes"
ask-cmd "show all notebooks modified this week"
```

Recommended use:
- filesystem tasks
- repo inspection
- quick operational commands

---

## Integration

Copy the scripts into:

```text
ai-shell/bin/
```

Then expose them in the PowerShell profile in the same way as `ask`.

Suggested functions:

```powershell
function explain {
    param([Parameter(ValueFromRemainingArguments = $true)][string[]]$Text)
    & (Join-Path $AiShellBin "explain.ps1") @Text
}

function ai-status {
    & (Join-Path $AiShellBin "ai-status.ps1")
}

function ask-file {
    param(
        [string]$Path,
        [Parameter(ValueFromRemainingArguments = $true)][string[]]$Question
    )
    & (Join-Path $AiShellBin "ask-file.ps1") $Path @Question
}

function ask-last {
    & (Join-Path $AiShellBin "ask-last.ps1")
}

function ask-cmd {
    param([Parameter(ValueFromRemainingArguments = $true)][string[]]$Request)
    & (Join-Path $AiShellBin "ask-cmd.ps1") @Request
}
```

## Recommended rollout order

For PKMetrics, the most useful order is:

1. `ai-status`
2. `explain`
3. `ask-file`
4. `ask-cmd`
5. `ask-last`

This keeps the additions small, focused, and immediately useful in a simulation-heavy workflow.
