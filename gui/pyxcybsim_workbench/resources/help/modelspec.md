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
- **Generate Python Model** writes a module named after the specification's `MODEL` into the
  folder of the `.modelspec`: for `models\models_py\two_comp_depot.modelspec` that is
  `models\models_py\two_comp_depot.py`. It **never overwrites** an existing module: if one
  exists, it reports so and stops. Delete or rename the old module first if you mean to
  replace it.
- Nothing is ever generated inside the Workbench's own installation folder. If the
  `.modelspec` is stored there — for example one of the bundled models — generation stops and
  says so; copy the file into your project and generate from the copy.
- **Open Generated Module** reports the path; open the file itself from the project tree.
- Generated modules open read-only. Change the `.modelspec` and generate again instead of
  editing the module. In Advanced mode you can detach an editable copy — see
  [the Advanced workflow](advanced-workflow.md).

## Generation works in every route

*Generate Python Model* and *Open Generated Module* work the same from a repository checkout,
the portable folder and the installed Workbench, and write the same file. They do not need the
`scripts` or `tools` folders of a checkout. The developer command
`scripts/modelspec_generate.py` of a checkout uses the same generator.

The command-line form of every button is in [GUI actions as commands](command-reference.md).

## Using a generated model in an experiment

An `.experimentspec` names its model by module, for example
`module: models.models_py.two_comp_depot`.

- In a repository checkout, a module generated next to a `.modelspec` in the checkout's own
  `models\models_py\` folder is found by that name.
- **In the portable and installed Workbench, a model module generated inside your project is
  written correctly, but an experiment cannot find it yet**: `models.models_py.<name>` refers
  only to the models shipped with the Workbench, such as `two_comp_depot`. A successful
  generation therefore does not yet make the model usable from an experiment there. Support for
  project models in those routes is planned.

## Next

Use the model from an experiment — [experiment specifications](experimentspec.md).

## Further reading

The PyxCybSim book, chapter *Building and Simulation of Models*, explains the model
specification language, its blocks and its unit rules. Chapter *Software Architecture*
describes the pipeline from specification to generated module.
