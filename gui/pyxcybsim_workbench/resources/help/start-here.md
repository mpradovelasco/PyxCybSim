# Start here

The PyxCybSim Workbench is a desktop window for writing declarative model and experiment
specifications, checking them, turning them into runnable Python, running internal
simulations, and inspecting the resulting datasets and metrics.

This help tells you **what to do, in what order, and what you get**. It does not explain why
PyxCybSim works the way it does; the PyxCybSim book covers theory, contracts and derivations.

## How this help is organised

Use the topic list on the left, the **Previous** and **Next** buttons, or the links inside each
page. Pages are grouped in the order most people need them:

- **Getting started** — [installing and launching](launch.md), then
  [projects and where files go](project-layout.md).
- **Standard workflow** — the protected, declarative path most work follows. Begin with
  [the Standard workflow](standard-workflow.md).
- **Advanced workflow** — Python and notebook work on top of the Standard path. Begin with
  [the Advanced workflow](advanced-workflow.md).
- **Assistant** — [ask a question or review scientific evidence](assistant-installed.md)
  in Workbench, Python or native IPython.
- **External runtimes** — [OpenModelica and FMUs](external-modelica-fmu.md), and
  [R and PKNCA](r-pknca.md). These toolchains are not part of PyxCybSim; the pages say what you
  need to add.
- **Reference** — [diagnostics and logs](diagnostics-logs.md), and
  [every GUI action as a command](command-reference.md).

## The two modes in one sentence each

- **Standard** (the default) protects generated files and keeps you on the declarative
  `.modelspec` → `.experimentspec` → run → inspect path.
- **Advanced** additionally exposes Python and notebook execution, detaching of generated
  files, and the Builder, External and Tools menus.

Switch between them with the mode selector at the right-hand end of the status bar.

Both modes are available to modelers using the portable or Windows installed
distribution. Advanced mode does not require a developer checkout or `om_env`.
Start with an external project; copy shipped tutorials from `app/experiments/`
before adapting them, as explained in [projects and where files go](project-layout.md).

## A first session

1. Launch the Workbench on your project folder — see [installing and launching](launch.md).
2. Open a `.modelspec` from the project tree and validate it — see
   [model specifications](modelspec.md).
3. Open an `.experimentspec`, validate it, then execute it — see
   [experiment specifications](experimentspec.md) and
   [running internal simulations](internal-simulation.md).
4. Read the results in the Monitor and save them — see [the Monitor](monitor.md).
5. Open the [Assistant](assistant-installed.md) to ask about the results. Choose or configure
   an [LLM profile](assistant-profiles.md) first. Creating a profile does not contact a provider.

## Further reading

The PyxCybSim book, chapter *Using PyxCybSim: System Guide*, gives the end-to-end picture, and
chapter *PyxCybSim Workbench* describes the Workbench itself. The book is a separate document;
it is not installed with the Workbench.
