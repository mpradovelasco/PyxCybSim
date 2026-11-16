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

The qualified product selects the QtCore, QtGui, QtWidgets, QtSvg and QtTest
bindings from the reviewed Essentials wheel. QML/Quick, Designer, QtNetwork,
QtXml and the associated tools and plugins are excluded. The exact selection
and removed-file hashes are recorded as `qt_product_selection` in
`BUILD-PROVENANCE.json`. This selection preserves the Workbench's supported
functions; the embedded interpreter does not provide the excluded Qt APIs.
The optional Mesa/LLVM software OpenGL fallback `opengl32sw.dll` is also
excluded. Workbench uses raster graphics and does not require it. A user-owned
OpenGL program may need its own compatible driver or separately supplied
fallback; the system's graphics drivers are independent of this selection.

1. Obtain or build the PySide6 and shiboken6 distributions you want. They must match the
   Python version in `<installation>/python/` and be ABI-compatible with it. Check the bundled
   version first:

   ```
   <installation>\python\python.exe -c "import PySide6; print(PySide6.__version__)"
   ```

2. Back up the existing `app/PySide6/` and `app/shiboken6/` directories.

3. Close Workbench and replace them with your own compatible build. You can
   prepare reviewed local wheels in a fresh directory before copying the
   replacement `PySide6/` and `shiboken6/` trees into `app/`:

   ```
   "<installation>\python\python.exe" -m pip install --no-index --no-deps --no-compile --target "<new-qt-staging>" "<reviewed-PySide6-Essentials.whl>" "<reviewed-shiboken6.whl>"
   ```

   Keep the replacement's license and distribution metadata with it. Replacing
   the complete wheel may restore additional modules excluded from the qualified
   product. Review their security and redistribution implications before using
   or redistributing them; the original candidate's qualification applies to
   its recorded selection.

4. Launch `PyxCybSim-Workbench.cmd`. If the Workbench does not start, restore the backup — a
   version or ABI mismatch is the usual cause.

The Assistant's local mathematics renderer needs a matching QtSvg binding and shared
library from Qt 6.7 or later. Include QtSvg when replacing the Qt/PySide6 set.

PyxCybSim loads Qt through the ordinary Python import mechanism, so no relinking step and no
rebuild of PyxCybSim is required.

Use the companion source index for the exact candidate to identify the Qt
and Qt for Python source archives and build and patch evidence. Historical
Mesa/LLVM materials describe earlier candidates which included that fallback.
Match the current component index to the hashes of D1 and D2
before preparing a replacement or corresponding-source delivery.

## Scope

This applies to Qt and PySide6, and equally to **PyFMI**, which is also LGPL-3.0-only and
ships as a discrete, replaceable component under `app/`. For the remaining native
components and their terms, see `THIRD_PARTY_NOTICES.md`.

If you replace a component and intend to redistribute the result, note that PyxCybSim's own
code remains BSD-3-Clause and that the replaced component's terms are between you and its
authors.
