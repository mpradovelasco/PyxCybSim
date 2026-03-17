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

This app. avoids the version of output modifications in Notebooks. Execute from root of PKMetrics:

```
./setup_nbstripout.bat
```

### Launch JupyterLab or  VSCode as needed

```
jupyter lab
```

VSCode is started from GUI as Windows app.

------

## 3. IDE environment (Spyder)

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

