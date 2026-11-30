# The Advanced workflow

Advanced mode keeps everything the Standard workflow offers and adds the work that needs
Python: running code and notebooks, editing Python files, and detaching generated files into
copies you own.

## Switching mode

Choose **advanced** in the mode selector at the right-hand end of the status bar; the label
beside it changes to *ADVANCED*. Choose **standard** to go back. The mode is remembered for the
next launch. There is no command-line option for it.

## What Advanced adds

| Area | In Advanced mode |
|---|---|
| Project tree | Also shows `core`, `models`, `scripts` and `tools` |
| Python files | Workbench can open otherwise unclassified Python files for editing when the file is eligible for Source editing |
| Run Selection | Runs the selected Python text, or the whole file if nothing is selected |
| Notebooks | Run controls require an editable notebook and an available kernel. Other actions depend on the document, cell and kernel state. See [notebooks and scripts](notebooks-scripts.md) |
| Detach | Makes an editable copy of a generated file (below) |
| Menus | The **Builder** and **External** menus, **View › Tools**, and **Document Mode: Subwindows** appear |

Generated files stay read-only in Advanced mode as well; Advanced never edits them in place.

## Detaching a generated file

Generated files — model modules, runners, notebooks — are rebuilt from their specification and
are therefore read-only. When you want to change one by hand, detach it:

1. Right-click the generated file in the project tree and choose **Detach Copy**, or press the
   **Detach** button shown on a generated notebook.
2. The Workbench writes `<name>__detached<suffix>` next to the original (adding a number if
   that name is taken) and opens it. The copy is yours and editable; the original stays as
   generated.

Detaching is an **Advanced-mode workflow**. Standard mode protects generated files from
detachment: there, **Detach Copy** and the notebook **Detach** button are disabled, and their
tooltip says that detaching generated artifacts requires Advanced mode. Switch to Advanced and
both become available at once, on files that can be detached — no need to reopen anything.
Switching back to Standard disables them again. Files that are not generated, such as your
specifications, cannot be detached in either mode.

A detached copy no longer follows its specification. If you regenerate from the specification,
the regenerated file and your copy diverge.

## Tools, Builder and External menus

The **Tools** menu applies a project theme or opens **Appearance Settings...**.
In Advanced mode, **View › Tools** opens the Tools panel, which also gives
access to **Workbench Help** and **Environment Info**. The lower **Tools** tab
points to that panel. See [Diagnostics and logs](diagnostics-logs.md) for what
each surface shows and when appearance settings are saved.

**Builder › Open Builder JSON** is available for an eligible Builder JSON
source. The other top-level Builder entries for validation and generation are
deferred. For **External** actions and runtime requirements, see
[OpenModelica and FMU workflows](external-modelica-fmu.md).

## Further reading

The PyxCybSim book, chapter *PyxCybSim Workbench*, describes the two modes and the difference
between authoritative, generated and detached files. For the Standard path this mode builds on,
see [the Standard workflow](standard-workflow.md).
