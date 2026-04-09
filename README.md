# PKMetrics

Project utilities for PK modeling and metrics.

# PKMetrics – Environment setup (Windows / Conda)

This project uses **Conda environments created by prefix** (not by name). 

PKMetrics itself is **not included in the YAML files** and must be installed **after** environment creation.

This project uses also the CybSim Modelica package, which must be included under the PKMetrics root with

```powershell
New-Item -ItemType Junction -Path ".\CybSim" -Target "C:PathtoCybSim"
```
It is included in .gitignore, and therefore it is not versioned from PKMetrics repository.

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
Note that in the case that you only want update the environment then, from PKMetrics folder execute:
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

### Install PKMetrics (editable) (change the path of PKMetrics to your own path)

```
cd C:\DESARROLLOYDATOS\Areas\ProyectosNoFinanciados\PKMetrics
python -m pip install -e ".[all]"
```

### Config nbstripout 

This app. avoids the tracking of output modifications in Notebooks. Execute in PowerShell and from root of PKMetrics:

```powershell
powershell -ExecutionPolicy Bypass -File .\setup_nbstripout_windows.ps1
```

If nbdime is required (to develop new notebooks) execute:
```powershell
powershell -ExecutionPolicy Bypass -File .\enable_nbdime.ps1
```
And to disable:
```powershell
powershell -ExecutionPolicy Bypass -File .\disable_nbdime.ps1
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

## Overview
The setup provides:

- `ask` → natural language queries from PowerShell
- integration with the PKMetrics repository
- user-specific model and API configuration
- clean separation between shared tooling and personal settings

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



## 4. PKMetrics Copilot prompt pack

This pack provides a reusable prompt-file layout for GitHub Copilot in VS Code, oriented to incremental notebook work and model creation in PKMetrics.

### Folder layout

- `.github/copilot-instructions.md`
- `.github/prompts/*.prompt.md`

### Prompt families for Notebook creation

#### 1. Base model prompts

- `model-straube-lti`
- `model-straube-nl`

These set the scientific/model context and point Copilot to the relevant tutorial notebook.

#### 2. Workflow prompts

Single-layer workflows:
- `flow-model-lti`
- `flow-model-nl`
- `flow-sim-lti`
- `flow-sim-nl`
- `flow-sim-hybrid`
- `flow-sweeps`
- `flow-datasets`
- `flow-study`
- `flow-pknca`
- `flow-metrics-lti`

Cross-layer review workflows:
- `review-failing-nb`
- `review-domain-nb`

The review workflows are intentionally **not** tied to a single layer. They first build a short layer map of the notebook and only then propose minimal fixes.

#### 3. Overlay prompts

- `overlay-op`
- `overlay-hierarchy`
- `overlay-results`

Overlays refine the current intent without changing the chosen workflow layer.

#### 4. Action prompts

- `action-start`
- `action-extend`
- `action-refactor-section`

Action prompts control how Copilot should modify the notebook in the current turn.

### Recommended composition

Use at most:
- 1 base model prompt
- 1 workflow prompt
- optionally 1 overlay
- optionally 1 action prompt

Good examples:

```text
/model-straube-lti
/flow-sim-lti
/action-start
Create the initial cells for a baseline linear experiment.
```

```text
/model-straube-nl
/flow-model-nl
/overlay-op
/action-extend
Extend the current notebook with three operating points and a compact comparison plot.
```

```text
/flow-datasets
/overlay-hierarchy
/action-extend
Add cohorts, subjects, therapies, and a compact summary of results.
```

```text
/review-failing-nb
Review the current notebook, find the first causal failure path, and propose the smallest coherent fix.
```

```text
/review-domain-nb
Use the attached behavior note as the expert criterion and review the notebook for scientific plausibility.
```

### Tutorial notebooks expected by the prompts

The prompts refer to these notebooks by name:

- `BuildingNonLinStraube.ipynb`
- `BuildingLTIStraube.ipynb`
- `SimulationManager_LinModel.ipynb`
- `SimulationManager_NonLinModel.ipynb`
- `SimulationManager_Hybrid.ipynb`
- `Sweep_Runners.ipynb`
- `Hybrid_dataset.ipynb`
- `Hybrid_studyAPI.ipynb`
- `PKNCA_dataset.ipynb` (future)
- `Metrics_Pattern.ipynb` (future)

If one of them is renamed later, update the corresponding `.prompt.md` file manually.

### Design principles encoded

- incremental notebook construction
- executable top-to-bottom notebooks
- small focused cells
- explicit unit and modeling assumptions
- preservation of PKMetrics architectural boundaries
- minimal diffs when extending or reviewing notebooks
- cross-layer diagnosis for notebook review workflows

### Suggested workflow in practice

1. Start with a model prompt and a workflow prompt.
2. Use `action-start` to get the first executable scaffold.
3. Grow the notebook incrementally with `action-extend`.
4. Add an overlay only when the intent becomes systematic.
5. Use a review workflow when the notebook fails or when results are not scientifically plausible.



### Prompt families for models creation

### 1. Included templates:
- `modelLTI.py`: generic LTI template
- `modelLTI_mammillary.py`: mammillary LTI template with generic extension
- `modelLTI_pbpk_flt.py`: flow-limited PBPK LTI template with n tissues
- `modelNL.py`: generic non-linear / hybrid template

### 2. Prompt files for model families:
- `.github/prompts/flow-create-model-py.prompt.md`
- `.github/prompts/create-model-lti.prompt.md`
- `.github/prompts/create-model-lti-mammillary.prompt.md`
- `.github/prompts/create-model-lti-pbpk-flt.prompt.md`
- `.github/prompts/create-model-nl.prompt.md`
- `.github/prompts/create-model-hybrid.prompt.md`

Recommended slash commands:
- generic linear model -> `/create-model-lti`
- mammillary linear model -> `/create-model-lti-mammillary`
- PBPK FLT linear model -> `/create-model-lti-pbpk-flt`
- pure non-linear model -> `/create-model-nl`
- hybrid non-linear model -> `/create-model-hybrid`

### 3. Shared conventions preserved by the templates:
- explicit `UNSET` sentinel for required parameters with no supplied value
- `is_hurwitz(...)` checks in the dedicated LTI templates
- `Kext` treated as a generic extension, not only as a depot extension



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

### Install PKMetrics (editable)

```
cd C:\DESARROLLOYDATOS\Areas\ProyectosNoFinanciados\PKMetrics
python -m pip install -e ".[all]"
```

### Config nbstripout 

This app. avoids the version of output modifications in Notebooks. Execute from root of PKMetrics:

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

