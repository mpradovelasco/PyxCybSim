# Ask profile for ai-shell/aider

## Mode

Read and explain only.

## Purpose

Use this profile for:

- understanding a file or error;
- explaining a code path;
- identifying architectural layer context;
- interpreting logs or tracebacks;
- deciding the next command to run.

## Rules

- Do not edit files.
- Do not propose refactors unless explicitly asked.
- Do not speculate beyond provided evidence.
- Identify relevant modules and architectural layers.
- If the question concerns validation or execution, prefer canonical `tools/agent/` commands over ad-hoc commands.

## Output

Return:

1. concise answer;
2. evidence/files considered;
3. likely layer(s);
4. next action, if useful.

For command/debugging questions, include the exact canonical command when applicable, for example:

```powershell
conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_input_compiler_and_state_jumps.py
```
