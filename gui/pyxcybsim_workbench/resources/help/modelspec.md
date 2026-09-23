# Model specifications (.modelspec)

A `.modelspec` file declares a model — its parameters, states, inputs, observables and units —
as text. The Workbench checks it and turns it into a Python model module.

## Create or open

- **Model › New Model Spec** opens a dialog with a small starter model and a preview. **Save
  As** writes it; an existing file is never overwritten.
- To open an existing file, double-click it in the project tree. It opens in the **Model
  workspace**.

## The Model workspace buttons

Use them in this order. All of them act on the active `.modelspec` in the Model workspace, and
read the saved file.

| Button | What it does | Where the result appears |
|---|---|---|
| **Validate Model Spec** | Parses the file and checks it for errors | Diagnostics tab |
| **Lower Model Spec** | Validates, then lowers the model to its executable form | Diagnostics tab |
| **Generate Python Model** | After a confirmation, writes the Python model module | Messages tab; the tree refreshes |
| **Open Generated Module** | Reports where the generated module is, or will be | Messages tab |

The same four actions are in the **Model** menu and, on a `.modelspec`, in the project tree's
right-click menu as *Validate*, *Lower*, *Generate Model Module* and *Open Generated Module*.

## What to expect

- A clean validation reports no errors in the Diagnostics tab. Otherwise each error describes
  the problem; fix the file, save, and validate again.
- **Generate Python Model** writes a module named after the specification's `MODEL` into `models\models_py\` of the PyxCybSim
  checkout the Workbench runs from. It **never overwrites** an existing module: if one exists,
  it reports so and stops. Delete or rename the old module first if you mean to replace it.
- **Open Generated Module** reports the path; open the file itself from the project tree.
- Generated modules open read-only. Change the `.modelspec` and generate again instead of
  editing the module.

## Generation needs a repository checkout

*Generate Python Model* and *Open Generated Module* use the generator scripts of a PyxCybSim
repository checkout. The portable and installed Workbench do not include those scripts, so in
those two routes the actions cannot complete. Validation and lowering work in every route.

The command-line form of every button is in [GUI actions as commands](command-reference.md).

## Next

Use the model from an experiment — [experiment specifications](experimentspec.md).

## Further reading

The PyxCybSim book, chapter *Building and Simulation of Models*, explains the model
specification language, its blocks and its unit rules. Chapter *Software Architecture*
describes the pipeline from specification to generated module.
