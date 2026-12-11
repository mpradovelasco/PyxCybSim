# PyxCybSim

**Python eXperiments for CybSim** is an open-source Python toolkit and Windows
desktop Workbench for building mechanistic models, simulating experiments, and
analyzing their results. It supports pharmacokinetics (PK, how drug amounts and
concentrations change over time), pharmacodynamics (PD, how exposure relates to
effects), and physiologically based pharmacokinetics (PBPK, which represents
tissues and physiological processes explicitly).

Use PyxCybSim's Python models for self-contained studies. CybSim is a separate
Modelica model library that PyxCybSim can use through its external integration,
alongside other compatible Modelica models and Functional Mock-up Units
(FMUs).

[Download v1.3.0](https://github.com/mpradovelasco/PyxCybSim/releases/tag/v1.3.0) ·
[Release notes](doc/operations/release_notes_1_3_0.md) ·
[Known issues in v1.3.0](doc/operations/known_issues_1_3_0.md) ·
[Workbench user guide](gui/pyxcybsim_workbench/resources/help/start-here.md)

## Getting started

Choose a **Windows x64** distribution from the stable v1.3.0 release. Both
include Python and run independently of Conda and the source checkout.

| Distribution | How to start |
| --- | --- |
| **D1 portable ZIP** | Extract the whole ZIP to a writable folder, keep its directory structure, and run `PyxCybSim-Workbench.cmd`. |
| **D2 per-user installer** | Run the installer and open **PyxCybSim Workbench** from the Start menu. The installer is unsigned, so Windows may display a SmartScreen warning or apply local policy. |

Compare the SHA-256 hash of your download with `SHA256SUMS.txt` on the release
page. The accompanying `SOURCE` ZIP contains third-party sources, licenses, and
rebuild instructions. For verification commands, migration from 1.2.0 RC13,
and launch options, see the [release notes](doc/operations/release_notes_1_3_0.md#installation-and-migration-from-120)
and [launch guide](gui/pyxcybsim_workbench/resources/help/launch.md).

## For scientific users and modelers

Start with **File › Open Project** and select a writable folder outside the
installation. Copy a shipped tutorial and its companion files from
`app/experiments/tutorial/` into that project before adapting it. Start with
the two-compartment dosing study in Standard mode.
[Project layout](gui/pyxcybsim_workbench/resources/help/project-layout.md) ·
[Standard workflow](gui/pyxcybsim_workbench/resources/help/standard-workflow.md) ·
[Two-compartment example](experiments/tutorial/specchap/01_lti_fixed_dose_datasets.experimentspec)

1. **Define the model.** Open or create a `.modelspec`, declare its parameters,
   states, inputs, observables, and units, then validate it. Generate a Python
   model module if the experiment needs one. [Model specifications](gui/pyxcybsim_workbench/resources/help/modelspec.md)
2. **Design the experiment.** Select the model in an `.experimentspec` and
   declare the time grid, dosing regimens, and outputs. Add arms, cohorts, or
   sweeps as needed. Save, validate, and use **Bind/Lower Experiment** to check
   the model references and prepare runnable cases. [Experiment specifications](gui/pyxcybsim_workbench/resources/help/experimentspec.md)
3. **Run and analyze.** Use **Execute Experiment** for internal studies.
   In **Monitor**, inspect the declared datasets, metrics, summaries, plots, and
   provenance, then choose **Save Artifacts** to export the results.
   [Simulation](gui/pyxcybsim_workbench/resources/help/internal-simulation.md) ·
   [Monitor and exports](gui/pyxcybsim_workbench/resources/help/monitor.md)

**Standard** mode is the default and protects generated files. **Advanced**
mode exposes additional tools for Python, notebooks, and external runtime
checks. Both modes are available in D1 and D2. [Advanced workflow](gui/pyxcybsim_workbench/resources/help/advanced-workflow.md)

## For developers and contributors

The repository workflow uses Git, Windows PowerShell, and Conda. PyxCybSim
requires Python 3.12 or later. The development environment, `om_env`, uses
Python 3.12.
From a Conda-enabled PowerShell session, run the following for a new checkout
and environment.

```powershell
git clone https://github.com/mpradovelasco/PyxCybSim.git
Set-Location PyxCybSim
conda env create --name om_env --file om_env.yml
conda run --no-capture-output -n om_env python tools/agent/install_editable.py
conda run --no-capture-output -n om_env python tools/agent/env_check.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox
```

The editable-install wrapper verifies that Python imports from the checkout.
For a custom Conda prefix, environment updates, Jupyter kernel registration,
notebook Git filters, editor settings, and the optional CybSim checkout, see the
[Windows developer setup guide](doc/operations/developer_setup_windows.md).
Current dependencies are declared in [pyproject.toml](pyproject.toml) and
[om_env.yml](om_env.yml). The [April 2026 requirements snapshot](doc/archive/requirements-2026-04-18.txt)
is retained for historical reference only. It includes a former Jupyter AI beta
dependency. See the [archive record](doc/archive/README.md) for its provenance.

## Architecture and modeling workflows

| Layer | Role |
| --- | --- |
| [Model definitions and runtime](core/models_py/) | Reusable linear time-invariant (LTI), nonlinear, and hybrid model primitives. Model specs in [`models/models_py/`](models/models_py/) are parsed, validated, and lowered before generation of Python model modules. |
| [Experiment declarations and binding](core/scenarios/experiment_specs/) | Parse and validate `.experimentspec` sources, bind their model and unit contracts, and lower studies into executable cases. |
| [Scenario execution](core/scenarios/) | Compile dose events into simulation inputs and state jumps as configured. Runners and simulation managers execute individual cases, sweeps, and studies. The [Study API](core/scenarios/study_api.py) provides a Python entry point. |
| [Datasets](core/scenarios/datasets.py) and [metrics](core/metrics/) | Structure trajectories and dosing records for inspection and export. Compute requested PK metrics from trajectories or model realizations, depending on the method. |
| [External models](core/models_mo/) | Bind compatible Modelica models and FMUs and bring their trajectories into the dataset and metrics workflow. Workbench can validate external experiment specs and generate runners or notebooks for execution outside the window. [External workflow](gui/pyxcybsim_workbench/resources/help/external-modelica-fmu.md) |

## Optional integrations

- **OpenModelica and FMUs.** Install OpenModelica and the relevant model
  libraries for direct Modelica execution or FMU export. D1 and D2 include
  FMPy to run compatible Windows x64 FMUs, subject to each FMU's runtime
  requirements. [External toolchains](INSTALL-TOOLCHAINS.md)
- **Jupyter.** Use a compatible Jupyter environment for notebook cell execution.
  Workbench can open and inspect notebooks and their saved outputs independently
  of the kernel. [Notebooks and scripts](gui/pyxcybsim_workbench/resources/help/notebooks-scripts.md) ·
  [Developer notebook setup](doc/operations/developer_setup_windows.md#jupyter-and-notebook-assistants)
- **R and PKNCA.** Export PKNCA-ready dose and concentration tables directly.
  To compute noncompartmental metrics through the in-process bridge, add R,
  the PKNCA package, and rpy2. [R and PKNCA workflows](gui/pyxcybsim_workbench/resources/help/r-pknca.md)
- **Workbench Assistant.** Configure generation and embeddings in
  **Assistant › Settings / workflows › Manage LLM profiles**. Save profiles
  explicitly, use credential references, and run connection tests on demand.
  Local HTTP or cloud routes depend on the configured service and any provider
  requirements. [LLM profile help](gui/pyxcybsim_workbench/resources/help/assistant-profiles.md)
- **Codex Agent.** D1 and D2 run independently of Codex. To enable the
  integration, supply the compatible Codex runtime separately using
  **Codex › Optional Codex runtime…**. Available operations depend on project
  context and permissions. [Version and setup details](doc/operations/release_notes_1_3_0.md#ai-assistance-and-scientific-execution)

## Building and packaging

The Windows release process uses a clean checkout, the 64-bit `om_env`
environment, Visual Studio 2022 Build Tools with MSVC v143 and a Windows SDK,
and CMake. The builder freezes and verifies D1 before packaging that payload
as D2 with Inno Setup 6.

- [Build and qualify a Windows release candidate](doc/operations/release_candidate_windows.md)
  and review the [native runtime rebuild and reuse procedure](doc/operations/release_candidate_windows.md#preparar-o-reutilizar-el-runtime-matemático).
- [Install Inno Setup and compile D2 manually](doc/operations/inno_setup_windows.md)
  from the accepted D1 payload.
- [Maintain the installed prompt catalog](doc/operations/release_candidate_windows.md#cambiar-prompts)
  by editing registered prompt sources, reviewing the projection, and running
  the prescribed checks.
- [Replace the distributed Qt components](REPLACING-QT.md) or
  [rebuild and replace lxml](REPLACING-LXML.md).

## Documentation, licensing, and contributing

- **Learn by example.** [Tutorials](experiments/tutorial/) ·
  [Declarative study examples](experiments/tutorial/specchap/) ·
  [Workbench Help](gui/pyxcybsim_workbench/resources/help/start-here.md)
- **Contribute.** Read the repository instructions before editing and use the
  closest test scope for your change. [Project instructions](AGENTS.md) ·
  [Architecture and scientific contracts](.github/copilot-instructions.md#pyxcybsim-architectural-layer-policy) ·
  [Agent tools](tools/agent/README.md) · [Tests](tests/) ·
  [Prompt workflows](.github/prompts/README.md)
- **Licensing.** PyxCybSim is released under the BSD 3-Clause License.
  Distributed third-party components have their own terms.
  [License](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES.md)
