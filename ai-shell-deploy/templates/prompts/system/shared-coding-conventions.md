# Shared ai-shell/aider coding and validation conventions

## General

- Keep edits minimal and reviewable.
- Do not modify unrelated code.
- Prefer explicit logic over implicit behavior.
- Do not add dependencies unless explicitly justified and accepted.
- Do not weaken tests to make a change pass.

## Python

- Preserve module structure and public imports.
- Use existing utilities before introducing new ones.
- Keep error handling explicit.
- Avoid hidden side effects.
- Keep numerical kernels float-only where existing model builders or solvers expect magnitudes.

## Notebooks

- Treat `.ipynb` files on disk as the source of truth.
- Do not rely on live VS Code notebook kernels as final validation.
- Clear large outputs before asking an agent to inspect a notebook unless outputs are the object of review.
- Final notebook validation requires `tools/agent/run_notebook.py`.

## Testing

Use the canonical wrapper:

```powershell
conda run -n om_env python tools/agent/run_tests.py --scope sandbox
```

Use the narrowest scope compatible with the change. Use external scopes (`r`,
`modelica`, `llm`) only when the runtime is relevant and available.

## Terminal workflow

- Read before touching.
- Plan before multi-file edits.
- Validate after edits using `tools/agent/`.
- Report command, exit code, and log path.
- Do not convert environment/runtime failures into project-code edits.
