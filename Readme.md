# PKMetrics

Project utilities for PK modeling and metrics.

## Installation

PKMetrics is designed to be used in an existing Python/Conda environment (e.g. `om_env`).

From the project root (where `pyproject.toml` is located):

### Base installation (core functionality)

Installs PKMetrics in editable mode (recommended for development and notebooks):

```
pip install -e .
```

### Optional features

Some features require additional optional dependencies. These are provided as *extras*.

#### Excel export support

To enable export to Excel (`.xlsx` files):

```
pip install -e ".[excel]"
```

(Requires `openpyxl`.)

### Notes

- Extras are **not installed by default**.
- If an optional dependency is already installed in the environment, reinstalling the extra is **not required**.
- When updating the code on another machine, re-running `pip install -e .` is sufficient unless new dependencies have been added.

