# Replacing the Qt libraries

PyxCybSim uses Qt through PySide6 under the **LGPL-3.0-only** option of Qt for Python's
licence. That licence entitles you to replace the Qt and PySide6 libraries with your own
build. This document explains how, because the entitlement is only meaningful if it is
practical.

## Why the distribution is laid out the way it is

Qt and PySide6 ship as **discrete files inside a directory**, never fused into a single-file
executable. That is a deliberate constraint on the packaging form, not an accident of how it
was built: a one-file bundle would leave you no way to substitute the libraries.

Concretely, the artifact contains:

```
<installation>/
  python/                      the bundled Python runtime
  app/
    PySide6/                   Qt bindings and the Qt shared libraries
    shiboken6/                 the binding runtime PySide6 depends on
    ...                        PyxCybSim and its other dependencies
  PyxCybSim-Workbench.cmd      entry point
  LICENSE
  THIRD_PARTY_NOTICES.md
  REPLACING-QT.md              this file
```

## Replacing the libraries

1. Obtain or build the PySide6 and shiboken6 distributions you want. They must match the
   Python version in `<installation>/python/` and be ABI-compatible with it. Check the bundled
   version first:

   ```
   <installation>\python\python.exe -c "import PySide6; print(PySide6.__version__)"
   ```

2. Back up the existing `app/PySide6/` and `app/shiboken6/` directories.

3. Replace them with your own build, either by copying the directories in, or by installing
   into the same location:

   ```
   "<installation>\python\python.exe" -m pip install --target "<installation>\app" --upgrade "PySide6-Essentials==6.11.3"
   ```

4. Launch `PyxCybSim-Workbench.cmd`. If the Workbench does not start, restore the backup — a
   version or ABI mismatch is the usual cause.

The Assistant's local mathematics renderer needs a matching QtSvg binding and shared
library from Qt 6.7 or later. Include QtSvg when replacing the Qt/PySide6 set.

PyxCybSim loads Qt through the ordinary Python import mechanism, so no relinking step and no
rebuild of PyxCybSim is required.

Use the companion source index for the exact candidate to identify the Qt
and Qt for Python source archives, build and patch evidence, and software
OpenGL fallback materials. Match that index to the hashes of D1 and D2
before preparing a replacement or corresponding-source delivery.

## Scope

This applies to Qt and PySide6, and equally to **PyFMI**, which is also LGPL-3.0-only and
ships as a discrete, replaceable component under `app/`. For the remaining native
components and their terms, see `THIRD_PARTY_NOTICES.md`.

If you replace a component and intend to redistribute the result, note that PyxCybSim's own
code remains BSD-3-Clause and that the replaced component's terms are between you and its
authors.
