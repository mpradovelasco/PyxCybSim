# PKMetrics

Project utilities for PK modeling and metrics.

# PKMetrics – Environment setup (Windows / Conda)

This project uses **Conda environments created by prefix** (not by name).

PKMetrics itself is **not included in the YAML files** and must be installed **after** environment creation.

------

## 1. Base execution environment (Jupyter / OpenModelica)

### Create environment (change C:\DESARROLLOYDATOS\Areas\Working\Python by wished path )

```
conda env create -f om_env.yml --prefix C:\DESARROLLOYDATOS\Areas\Working\Python\om_env_clean

conda config --append envs_dirs C:\DESARROLLOYDATOS\Areas\Working\Python
```

### Activate

```
conda activate om_env
```

### Register Jupyter kernel

```
python -m ipykernel install --user --name om_env --display-name "Python (om_env)"
```

### Install PKMetrics (editable)

```
cd C:\DESARROLLOYDATOS\Areas\ProyectosNoFinanciados\PKMetrics
python -m pip install -e ".[excel]"
```

### Launch JupyterLab

```
jupyter lab
```

------

## 2. IDE environment (Spyder)

### Create spyder_env and install Spyder (use 6.0.x due to compatibility issues of 6.1.x)

```
conda create --prefix C:\DESARROLLOYDATOS\Areas\Working\Python\spyder_env -c conda-forge --override-channels --solver=classic python=3.12 "spyder=6.0.*" "spyder-kernels=3.0.*" -y
```

### Activate

```
conda activate om_env
```

### Install PKMetrics (editable)

```
cd C:\DESARROLLOYDATOS\Areas\ProyectosNoFinanciados\PKMetrics
python -m pip install -e ".[excel]"
```

### Launch Spyder

```
conda activate spyder_env
spyder
```

### Notes

- Extras are **not installed by default**.
- If an optional dependency is already installed in the environment, reinstalling the extra is **not required**.
- When updating the code on another machine, re-running `pip install -e .` is sufficient unless new dependencies have been added.

