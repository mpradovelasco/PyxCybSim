# Windows developer setup

These steps apply to a PyxCybSim source checkout. Start with the
[repository setup](../../README.md#for-developers-and-contributors).
For a packaged Workbench, see the [launch guide](../../gui/pyxcybsim_workbench/resources/help/launch.md).

## Conda environment

Use Miniconda or Anaconda and run commands from a Conda-enabled PowerShell.
Keep the base environment small and install project packages in `om_env`.
[`om_env.yml`](../../om_env.yml) is the sole canonical environment
definition for development and validation. Install PyxCybSim afterwards
in editable mode.

For an existing named environment, update it from the checkout root and set
strict channel priority to keep packages from competing across channels.

```powershell
conda env update --name om_env --file om_env.yml
conda activate om_env
conda config --env --set channel_priority strict
```

To create `om_env` at a chosen location, use the following alternative to the
named environment. Replace the example directory with your local environments
directory and keep the prefix's final directory named `om_env` so the project
wrappers can use `-n om_env`. Use a single `om_env` for this workflow.

```powershell
$envsDir = 'C:\path\to\conda-envs'
$omPrefix = Join-Path $envsDir 'om_env'

conda env create --prefix $omPrefix --file om_env.yml
conda config --append envs_dirs $envsDir
conda activate $omPrefix
conda config --env --set channel_priority strict
```

For later updates to that prefix, use
`conda env update --prefix $omPrefix --file om_env.yml`. For either setup,
run the following from the checkout root. The wrapper installs the
same dependencies as `python -m pip install -e ".[all]"` and verifies
the import location.

```powershell
conda run --no-capture-output -n om_env python tools/agent/install_editable.py
conda run --no-capture-output -n om_env pyxcybsim-workbench
```

Optional dependencies are selected through the extras in
[pyproject.toml](../../pyproject.toml). An environment that already provides
an optional dependency can use it directly. See the [tool reference](../../tools/agent/README.md)
for test scopes and when to use `install_editable.py --no-deps` for another
checkout.

### Historical ML/LLM proposal

The [experimental ML/LLM YAML](../../tools/environments/om_ml.yml) preserves
an optional proposal for future local development. It is currently unused
in PyxCybSim workflows and product qualification. Its contents have yet to
be validated as a standalone environment. Adoption would require a separate
review of dependencies, configuration, and compatibility.

The archived YAML declares `name: om_env`. **Do not use it to create or
update the canonical environment.** Use [`om_env.yml`](../../om_env.yml)
for the setup above.

## Optional CybSim checkout

If an external Modelica example expects `CybSim` at the checkout root,
link to a local copy of that Modelica package. From the PyxCybSim root,
replace the example target below with the path to your copy.

```powershell
New-Item -ItemType Junction -Path '.\CybSim' -Target 'C:\path\to\CybSim'
```

The junction is ignored by Git. Direct execution requires OpenModelica and
any libraries required by the model. [External toolchains](../../INSTALL-TOOLCHAINS.md)

## Jupyter and notebook assistants

With `om_env` active, register the kernel once and launch JupyterLab as needed.

```powershell
python -m ipykernel install --user --name om_env --display-name "Python (om_env)"
jupyter lab
```

For the native notebook Assistant in a source environment, run
`python -m pip install -e ".[llm-native,jupyter]"` from the repository root.
Add the `llm-providers` extra if you need the supported cloud SDKs.
In a kernel with PyxCybSim installed, run `%load_ext core.llm.ipython`,
then prepare a request with your configured profile ID.

```ipython
%%pyxllm --profile local-profile
Explain the model assumptions.
```

The cell body is literal input and `prepare` is optional in the cell header.
The equivalent line form is
`%pyxllm prepare --profile local-profile Explain the model assumptions.`
Preparation shows the question, model, and destination. Use `%pyxllm preview`
to review the context and copy the Send command. Include `--confirm-remote`
only if you approve sending that request to the destinations shown.
`%pyxllm result` shows the most recent outcome, and `%pyxllm preview --exact`
opens the full serialized request for audit. An empty or invalid replacement
clears the pending request, as does `%pyxllm cancel`.
[Offline notebook example](../../experiments/tests/native_ipython_assistant_smoke.ipynb)

Jupyter AI is a separate upstream extension. To opt in, use
`python -m pip install -e ".[jupyter,jupyter-ai]"` in a separate environment.
The project extra pins Jupyter AI 3.2.0. The proposed PyxCybSim ACP/MCP adapter
for Jupyter AI remains deferred to the post-L7 agentic program.

## Notebook Git filters

Run these commands from the repository root. Start by configuring the local
`nbstripout` filter so that notebook outputs do not become Git changes.

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File .\scripts\setup_nbstripout_windows.ps1
```

The script normalizes the notebook rules in `.gitattributes` and removes stale
local `nbdime` and `jupyternotebook` diff and merge driver settings by default.
To preserve an existing local nbdime configuration, run the setup with
`-KeepLocalNbdime`. Use `-NoRenormalize` to skip repository-wide
renormalization. Setup still stages `.gitattributes`.

For notebook diff and merge support, enable nbdime after setup.

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File .\scripts\enable_nbdime.ps1
```

The script registers `git-nbdiffdriver diff` and
`git-nbmergedriver merge %O %A %B %L %P` when those drivers are on `PATH`.
Otherwise it locates the drivers beside the interpreter configured for
`filter.nbstripout.clean`. For GUI Git tools or shells that do not inherit Conda's
`PATH`, supply the environment path explicitly.

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File .\scripts\enable_nbdime.ps1 -UseAbsoluteDriverPaths -CondaEnvPath 'C:\path\to\conda-envs\om_env'
```

To remove the local nbdime diff and merge configuration, run this script.
The nbstripout filter and `.gitattributes` are preserved.

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File .\scripts\disable_nbdime.ps1
```

Use these commands to inspect the effective attributes and local Git settings.

```powershell
git check-attr filter diff merge -- "*.ipynb"
git config --show-origin --get-regexp '^(diff|merge)\.jupyternotebook'
git config --local --get filter.nbstripout.clean
git status --short
```

The configuration query can return no entries when no notebook diff or merge
driver is configured. A warning about permission to access
`<user-profile>/.config/git/attributes` concerns the user-level Git attributes
file. The three scripts accept `-FixUserGitAttributesWarning` to create the
expected file when permissions allow it.

## Visual Studio Code settings

Open the checkout in VS Code. To avoid mistaking a restored unsaved buffer for
files on disk, open Settings with `Ctrl+,` (`Cmd+,` on macOS), select the
**User** tab, and set `files.hotExit` to `off`. VS Code then prompts you about
unsaved changes when closing. Optionally set `window.restoreWindows` to
`none` to start without restoring previous windows.

## Optional PowerShell ai-shell

The repository includes an Aider-based PowerShell helper for developer
workflows. From the checkout root, deploy it, restart PowerShell, and try the
mock backend.

```powershell
Set-Location .\ai-shell-deploy
.\install-ai-shell.ps1
```

Use `.\install-ai-shell.ps1 -Force` when you intend to overwrite the deployed
templates. The installer preserves an existing `ai-shell/config/user.local.ps1`.
After restarting PowerShell, `ask "Hello"` should show a mock backend response
when the mock is selected.

Install Aider separately from the project Conda environment.

```powershell
python -m pip install aider-install
aider-install
aider --version
```

In the untracked `ai-shell/config/user.local.ps1`, set
`$Global:AiShell.Backend = "aider"` and configure the model and the corresponding
provider key, following the [local configuration template](../../ai-shell-deploy/templates/user.local.template.ps1).
Restart PowerShell and run `ask "Hello"` again. See the [agent operations guide](../guia_operativa_agentes_pyxcybsim.md#10-configuración-recomendada-de-ai-shell)
for backend defaults, prompt use, and other commands.

## Historical Spyder setup

The [archived Spyder recipe](../archive/spyder_env.yml) is optional and is
retained for historical reproduction. The earlier setup used Spyder 6.0.x
because of reported 6.1.x compatibility issues. Select the historical version
explicitly when reproducing it because the recipe leaves Spyder unpinned.

The original workflow used a dedicated `spyder_env` prefix, an editable
`.[all]` install in that environment, the former `setup_nbstripout.bat`,
and the `spyder` launcher. To load the archived YAML, run these commands
from the checkout root and choose a prefix separate from base and `om_env`.

```powershell
conda env create --prefix 'C:\path\to\spyder_env' --file doc/archive/spyder_env.yml
conda activate 'C:\path\to\spyder_env'
```

For current development, follow the [canonical om_env setup](#conda-environment).
