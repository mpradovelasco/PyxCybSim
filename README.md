# PyxCybSim

**Python eXperiments for CybSim.**

See the [PyxCybSim 1.3.0 release notes](doc/operations/release_notes_1_3_0.md).

Workbench users configure LLM generation and embeddings through **Assistant →
Settings / workflows → Manage LLM profiles**, with explicit saves, credential
references and deliberate connection tests. See [LLM profile help](gui/pyxcybsim_workbench/resources/help/assistant-profiles.md).
No JSON editing or developer tool is needed for ordinary profile management.

## Mantenimiento de prompts y distribución D1/D2

Desde la raíz del repositorio, edita los prompts fuente registrados bajo
`.github/` y revisa la huella y el diff que muestra el informe de proyección.

```powershell
conda run --no-capture-output -n om_env python tools/agent/manage_prompt_projection.py --report
```

Ejecuta el mismo comando con `--update`. Si cambian los cuerpos proyectados,
usa `--update --acknowledge <Review-SHA256>` con la huella del diff revisado.
Ejecuta `--check` y las pruebas focales antes de confirmar juntos los
prompts fuente, la receta y los recursos generados.

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_prompts.py tests/test_manage_prompt_projection.py --timeout 1800
conda run --no-capture-output -n om_env python tools/agent/build_release_candidate.py --candidate "<nombre-nuevo>" --math-native "<export-matematico-aceptado>" --lxml-native "<export-lxml-aceptado>" --iscc "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
```

Usa un checkout limpio, Visual Studio 2022 Build Tools con MSVC v143 y
Windows SDK, CMake y un nombre de candidato nuevo. El ZIP portable, el
instalador, las huellas y el informe quedan en `dist/candidates/<candidato>/`.
Los logs quedan en `notes/agent-runs/`. La publicación requiere calificar
ambos productos en un host limpio, comprobar la equivalencia de la instalación
y su ciclo de vida, cerrar las puertas de proveedores y redistribución y
obtener aprobación expresa del autor.

Sustituye los marcadores del ejemplo por inputs aceptados. `--math-native`
selecciona el export de reconstrucción V8/ICU
revisado contra `packaging/math_native_runtime.json`; no es el lock de ruedas
`--runtime-lock`. El builder `tools/agent/build_math_native.py` genera una
`RUNTIME-LOCK-PROPOSAL.json` que debe revisarse antes de aceptar el lock.
Para cambios sólo de prompts puede reutilizarse el export aceptado y sus
recibos, conservando sus hashes y revisión de mantenimiento. Una reutilización
no es otra compilación nativa. `--lxml-native` fija el par de extensiones y
avisos según `packaging/lxml_native_runtime.json`; consulta
[reconstrucción y sustitución de lxml](REPLACING-LXML.md). En R4 esos inputs
se han reconstruido como `dist/r4math-v4` y `dist/r4lxml-v2`, con sus locks
revisados y pruebas de componentes. La calificación del candidato y sus
límites se mantienen en el registro R4. `dist/r4math` conserva la referencia
intermedia anterior. El
[procedimiento mantenido](doc/operations/release_candidate_windows.md#preparar-o-reutilizar-el-runtime-matemático)
describe ambas rutas y el
[servicing](doc/operations/release_candidate_windows.md#mantenimiento-de-los-componentes-distribuidos).
Las fuentes, límites y entrega del dossier figuran en
[materiales nativos R4](doc/validation/l7_r4_native_materials.md) y la
[calificación R4](doc/validation/l7_r4_release_qualification.md).

Los comandos anteriores son de desarrollo. En el producto usa **Help →
Workbench Help → Assistant**. Consulta el
[procedimiento de distribución](doc/operations/release_candidate_windows.md)
y el [mantenimiento de la proyección](doc/guia_operativa_agentes_pyxcybsim.md#81-mantener-la-proyección-de-prompts-instalados).

# PyxCybSim – Environment setup (Windows / Conda)

This project uses **Conda environments created by prefix** (not by name). 

PyxCybSim itself is **not included in the YAML files** and must be installed **after** environment creation.

This project uses also the CybSim Modelica package, which must be included under the PyxCybSim root with

```powershell
New-Item -ItemType Junction -Path ".\CybSim" -Target "C:\Path\to\CybSim"
```
It is included in .gitignore, and therefore it is not versioned from PyxCybSim repository.

## 1. Recommended Python Framework 

- Install Miniconda/Anaconda
- Avoid install spyder in base environment.
- Keep base environment as clean as possible
- Avoid mixing packages with the same name from different channels (this help avoiding variants of multithreading)
```powershell
conda config --env --set channel_priority strict  
```

----------

## 2. Base execution environment (Jupyter / OpenModelica)

### Create environment (change C:\DESARROLLOYDATOS\Areas\Working\Python by wished path and assure access to om_env.yml)

```powershell
conda env create --prefix C:\DESARROLLOYDATOS\Areas\Working\Python\om_env --file om_env.yml

conda config --append envs_dirs C:\DESARROLLOYDATOS\Areas\Working\Python
```
Note that in the case that you only want update the environment then, from PyxCybSim folder execute:
```
conda env update -n om_env --file om_env.yml
```

### Activate

```
conda activate om_env
```

### Register Jupyter kernel

```
python -m ipykernel install --user --name om_env --display-name "Python (om_env)"
```

### Install PyxCybSim (editable) (change the path of PyxCybSim to your own path)

```
cd C:\DESARROLLOYDATOS\Areas\ProyectosNoFinanciados\PyxCybSim
python -m pip install -e ".[all]"
```

### Native notebook Assistant

Use `python -m pip install -e ".[llm-native,jupyter]"` for the native Assistant
and Jupyter tooling. The `llm-providers` extra selects the supported cloud SDKs
when needed. In a kernel with PyxCybSim installed, run
`%load_ext core.llm.ipython`. Use a configured profile ID in the example.

```ipython
%%pyxllm --profile local-profile
Explain the model assumptions.
```

The cell body is literal input. `prepare` is optional in the cell header.
The line form is `%pyxllm prepare --profile local-profile Explain the model`.
Preparation shows the question, model, and destination. Run `%pyxllm preview`
to review the selected context and copy the Send command for that request.
Use its `--confirm-remote` option only if you approve sending the displayed
request to the listed remote destinations. `%pyxllm result` shows the latest
outcome. `%pyxllm preview --exact` opens the complete serialized request
for audit. An empty or invalid replacement clears the pending preparation.
`%pyxllm cancel` clears it explicitly. Try the
[offline notebook smoke](experiments/tests/native_ipython_assistant_smoke.ipynb).

Jupyter AI is an explicit upstream extension opt-in. Use
`python -m pip install -e ".[jupyter,jupyter-ai]"` in a separate environment
to select Jupyter AI 3.2.0. PyxCybSim's ACP/MCP adapter is deferred to the
post-L7 agentic program.

Use `pyproject.toml` and the selected Conda YAML for current dependencies.
`requirements.txt` is a dated `uv pip compile` snapshot, including its
historical Jupyter AI beta entry. It is non-authoritative for installation.

### Configure `nbstripout` and optional `nbdime`

`nbstripout` is used to avoid tracking notebook output changes. It should be configured from PowerShell, inside the PyxCybSim repository (**preferred default)**:

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File .\setup_nbstripout_windows.ps1
```

This script configures the `nbstripout` Git filter locally in `.git/config`, normalizes the required notebook rules in `.gitattributes`, and removes stale local `nbdime`/`jupyternotebook` diff and merge driver settings by default. This avoids malformed notebook attributes or old machine-specific paths overriding a valid global or portable configuration.

If you want to keep an existing local `nbdime` configuration, use:

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File .\setup_nbstripout_windows.ps1 -KeepLocalNbdime
```

If `nbdime` is required for notebook development, enable it after running the setup script (**preferred default**):

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File .\enable_nbdime.ps1
```

By default, `enable_nbdime.ps1` registers portable local Git commands when the `nbdime` drivers are visible in `PATH`:

```text
git-nbdiffdriver diff
git-nbmergedriver merge %O %A %B %L %P
```

If those commands are not visible in `PATH`, the script falls back to the Python executable already configured by `setup_nbstripout_windows.ps1` in `filter.nbstripout.clean` and registers absolute driver paths from that environment. This keeps the no-argument command useful from ordinary PowerShell sessions and GUI-launched Git tools.

If Git is invoked from a tool or base environment that does not inherit the Conda environment `PATH`, enable `nbdime` using absolute driver paths (**PREFERRED OPTION**):

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File .\enable_nbdime.ps1 -UseAbsoluteDriverPaths -CondaEnvPath "C:\DesarrolloyDatos\Areas\Working\Python\om_env"
```

Replace the path with the absolute path of the local Conda environment. This mode is useful for GUI tools or shells that cannot find the `nbdime` driver commands through `PATH`.

To disable only the local `nbdime` diff/merge configuration:

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File .\disable_nbdime.ps1
```

This does not modify `.gitattributes` and does not disable `nbstripout`.

Useful checks:

```powershell
git check-attr filter diff merge -- "*.ipynb"
git config --show-origin --get-regexp "^(diff|merge)\.jupyternotebook"
git config --local --get filter.nbstripout.clean
git status --short
```

If Git emits a warning such as:

```text
unable to access 'C:\Users\<USER>/.config/git/attributes': Permission denied
```

it is usually a user-level Git attributes warning, independent from PyxCybSim notebook execution and tests. The setup, enable, and disable scripts accept:

```powershell
-FixUserGitAttributesWarning
```

to create the expected user Git attributes file when permissions allow it.

### Launch JupyterLab or  VSCode as needed

```
jupyter lab
```

VSCode is started from GUI as Windows app.

### ⚠️ Important VS Code Setup: Disabling "Hot Exit"

By default, VS Code uses a feature called "Hot Exit" that remembers your unsaved files and restores them from cache the next time you open the editor. While convenient for quick notes, **this can hide the actual state of the files in our Git repository and lead to confusion.**

Unfortunately, VS Code architecture prevents us from disabling this feature automatically via the project's `.vscode/settings.json` file. **Every team member needs to disable this manually in their global User Settings.**

**How to disable Hot Exit:**

1. Open VS Code Settings using the shortcut `Ctrl + ,` (Windows/Linux) or `Cmd + ,` (macOS).
2. **Crucial:** Ensure you have the **User** tab selected at the top (not Workspace).
3. Search for `hotExit` and change the setting to **`off`**. 
   *(VS Code will now prompt you to save any unsaved changes before closing).*
4. *(Optional but recommended)* Search for `restoreWindows` and set it to **`none`** if you prefer VS Code to open with a clean workspace instead of reopening previously saved tabs.

------

## 3. Inno Setup compiler for the Windows installer

PyxCybSim uses **Inno Setup 6** to build the D2 Windows installer from the accepted D1 portable payload. The canonical installer source is:

```text
packaging\pyxcybsim_workbench.iss
```

The project currently targets and validates the D2 packaging route with **Inno Setup 6**. Inno Setup 7 can be installed side by side for evaluation, but it should not replace version 6 in the canonical PyxCybSim D2 build without an explicit compatibility-validation step.

### Install Inno Setup 6 for the current user

Run the following from a **non-elevated PowerShell** session:

```powershell
winget install --id JRSoftware.InnoSetup -e -s winget --scope user
```

The WinGet manifest supports user-scoped installation and selects Inno Setup's current-user mode. The expected compiler location is:

```text
%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe
```

PyxCybSim does **not** require this directory to be added to `PATH`. For an interactive PowerShell session, define a short alias instead:

```powershell
Set-Alias iscc "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
```

Check that the compiler is available and inspect its version:

```powershell
Get-Item "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe" |
    Select-Object FullName, @{Name="ProductVersion";Expression={$_.VersionInfo.ProductVersion}}
```

or, after defining the alias:

```powershell
iscc
```

The graphical compiler/IDE is installed alongside the command-line compiler. It can normally be opened with:

```powershell
& "$env:LOCALAPPDATA\Programs\Inno Setup 6\Compil32.exe"
```

The GUI is optional for PyxCybSim packaging; reproducible builds should use `ISCC.exe`.

Use the version reported by the staged, accepted D1 payload's Workbench
`--version` command as `AppVersion`. Pass `installer-notices.txt`, a
byte-for-byte copy of `THIRD_PARTY_NOTICES.md` from that payload.

```powershell
iscc /DPayloadDir="<extracted accepted D1 directory>" `
     /DOutDir="<output directory>" `
     /DAppVersion="<version from the staged D1 payload>" `
     /DThirdPartyNoticesFile="<path to installer-notices.txt>" `
     packaging\pyxcybsim_workbench.iss
```

The D2 installer packages the accepted D1 payload; it does not rebuild Python dependencies, resolve Conda environments, or regenerate the portable layout.

### Optional: install Inno Setup 7 side by side

Inno Setup 7 has a separate WinGet package and can coexist with Inno Setup 6. For a current-user installation of the 64-bit edition:

```powershell
winget install --id JRSoftware.InnoSetup.7 -e -s winget --scope user --architecture x64
```

The expected compiler location is:

```text
%LOCALAPPDATA%\Programs\Inno Setup 7\ISCC.exe
```

To use it explicitly without changing `PATH` or replacing the canonical version-6 alias:

```powershell
Set-Alias iscc7 "$env:LOCALAPPDATA\Programs\Inno Setup 7\ISCC.exe"
```

Check the installed version with:

```powershell
Get-Item "$env:LOCALAPPDATA\Programs\Inno Setup 7\ISCC.exe" |
    Select-Object FullName, @{Name="ProductVersion";Expression={$_.VersionInfo.ProductVersion}}
```

The corresponding GUI can normally be opened with:

```powershell
& "$env:LOCALAPPDATA\Programs\Inno Setup 7\Compil32.exe"
```

**Important:** Inno Setup 7 is useful for compatibility evaluation, but the current PyxCybSim D2 packaging contract names Inno Setup 6. Do not silently switch the release build to version 7; validate the `.iss` source and installer acceptance route first.

### Optional persistent aliases

`Set-Alias` affects only the current PowerShell session. If persistent aliases are useful on a developer machine, add them to the user's PowerShell profile rather than changing the system or user `PATH`:

```powershell
notepad $PROFILE
```

For example:

```powershell
Set-Alias iscc  "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
Set-Alias iscc7 "$env:LOCALAPPDATA\Programs\Inno Setup 7\ISCC.exe"
```

This keeps the toolchain explicit and allows versions 6 and 7 to coexist without ambiguity.

------

## 4. Installation of ai-shell (Optional)

This project includes a lightweight AI-enabled terminal interface (`ai-shell`) for PowerShell, built on top of Aider.

From ai-shell-deploy folder, execute:
```
./install-ai-shell.ps1 
```
to deploy the function. Or 
```
./install-ai-shell.ps1 -Force 
```
if files need to be overwritten. 
Close and open PowerShell to activate.
Examples of  use:

```
ask  "Hello"
```
It must respond something like
```
ai-shell is installed correctly.
Backend status: mock backend active.
```
Now, we install aider in an independent python module with:
```
python -m pip install aider-install
aider-install 
aider --version
```
Finally:
- Configure LLM API keys in permanent manner in aishell/config/user.local.ps1.
- Edit ai-shell/config/ai-shell.ps1 and substitute "mock" by "aider".
- Exit and execute a new powerShell session.
- Test again ask "hello". Now the real backend with the selected model must respond.




## Appendix: IDE environment (Spyder) — obsolete

### Create spyder_env and install Spyder (use 6.0.x due to compatibility issues of 6.1.x) 

From base environment:

```
conda create --prefix C:\DESARROLLOYDATOS\Areas\Working\Python\spyder_env --file spyder_env.yml
```

### Activate

```
conda activate spyder_env
```

### Install PyxCybSim (editable)

```
cd C:\DESARROLLOYDATOS\Areas\ProyectosNoFinanciados\PyxCybSim
python -m pip install -e ".[all]"
```

### Config nbstripout 

This app. avoids the version of output modifications in Notebooks. Execute from root of PyxCybSim:

```
./setup_nbstripout.bat
```

### Launch Spyder

```
spyder
```
Spyder 6.x seems to have conflict issues with other Conda packages, therefore it is not recommended to install in base either om_env.
### Notes

- Extras are **not installed by default**.
- If an optional dependency is already installed in the environment, reinstalling the extra is **not required**.
