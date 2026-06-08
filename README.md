# PyxCybSim

Project utilities for PK modeling, metrics and cosimulation with CybSim.

# PyxCybSim – Environment setup (Windows / Conda)

This project uses **Conda environments created by prefix** (not by name). 

PyxCybSim itself is **not included in the YAML files** and must be installed **after** environment creation.

This project uses also the CybSim Modelica package, which must be included under the PyxCybSim root with

```powershell
New-Item -ItemType Junction -Path ".\CybSim" -Target "C:PathtoCybSim"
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

### Config nbstripout 

This app. avoids the tracking of output modifications in Notebooks. Execute in PowerShell and from root of PyxCybSim:

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File .\setup_nbstripout_windows.ps1
```

If nbdime is required (to develop new notebooks) execute:
```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File .\enable_nbdime.ps1 -CondaEnv om_env
```
**Or better:** 

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File .\enable_nbdime.ps1 -CondaEnvPath "C:\DesarrolloyDatos\Areas\Working\Python\om_env"
````
substituting the last path by the absolute path of the equipment to find even from base environment.

And to disable:
```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File .\disable_nbdime.ps1
```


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

## 3. Installation of ai-shell (Optional)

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




## xx. IDE environment (Spyder) - Obsolete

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

