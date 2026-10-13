# PyxCybSim agent execution tools

This package is intended to be copied into the repository root so that the final layout is:

```text
tools/
  __init__.py
  agent/
    __init__.py
    _common.py
    run_monitored.py
    env_check.py
    preflight_runtime.py
    run_tests.py
    run_notebook.py
    inspect_notebook.py
```

All commands should be launched from the PyxCybSim repository root, preferably through `om_env`:

```powershell
conda run -n om_env python tools/agent/env_check.py
```

The scripts deliberately do not install dependencies and do not modify production code.
They write command logs under:

```text
notes/agent-runs/YYYY-MM-DD/
```

The normative five-minute assessment and retry policy is defined only in
`.github/copilot-instructions.md` under `Long-running command watchdog policy`.

## Notes lifecycle check

Run the deterministic documentation-boundary check before documentation-focused
changes are closed:

```powershell
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
```

It checks only versionable notes and active canonical Markdown. Ignored raw logs
remain outside its inventory. Policy and lifecycle metadata are defined in
`doc/documentation_lifecycle.md` and `notes/README.md`.

## 0. Monitored command fallback

Use a specialized wrapper when one exists. For a command without one, the thin
CLI over the shared monitored runner accepts an argument list without shell
parsing:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --review-after 300 --hard-timeout 1800 -- <COMMAND> <ARGS>
```

It writes a durable log, closes stdin, emits periodic review records, preserves
ordinary exit codes, and distinguishes inactivity from hard timeout.

## 1. Environment check

```powershell
conda run -n om_env python tools/agent/env_check.py
conda run -n om_env python tools/agent/env_check.py --require excel
conda run -n om_env python tools/agent/env_check.py --require r --require fmu
```

Default required checks cover the project package, scientific stack, pytest, and notebook execution packages.
Optional groups can be made required with `--require`.

## 2. External runtime preflights

```powershell
conda run -n om_env python tools/agent/preflight_runtime.py jupyter
conda run -n om_env python tools/agent/preflight_runtime.py r rpy2 pknca
conda run -n om_env python tools/agent/preflight_runtime.py modelica fmu
conda run -n om_env python tools/agent/preflight_runtime.py llm
```

For R/PKNCA, the script first tries the project utility `core.models_r.utils_r_system` to detect a clean R execution context.

## 3. Test execution

```powershell
conda run -n om_env python tools/agent/run_tests.py --scope sandbox
conda run -n om_env python tools/agent/run_tests.py --scope sandbox-integration --paths tests/test_input_compiler_and_state_jumps.py
conda run -n om_env python tools/agent/run_tests.py --scope r --paths tests/test_utils_r_system.py
conda run -n om_env python tools/agent/run_tests.py --scope modelica --paths tests/test_fmu_interface.py tests/test_fmu_run_smoke.py
```

When `--basetemp` is omitted, each run atomically allocates its own directory
under `notes/agent-runs/YYYY-MM-DD/pytest-temp/`, using the same local-date
convention as the logs. The absolute path appears in the executed command;
concurrent runs use distinct directories.

Explicit `--basetemp <path>` overrides (including additional pytest arguments
after `--`) retain their existing interpretation and precedence. Pytest clears
a supplied basetemp when starting; explicit paths remain the caller's
responsibility. Temporary data is retained after success or failure. Cleanup
is a separately authorized maintenance operation, not part of this wrapper.

Scope-to-marker mapping:

| Scope | Pytest marker expression |
|---|---|
| `sandbox` | `sandbox and not slow` |
| `sandbox-integration` | `sandbox and integration and not slow` |
| `notebook` | `notebook and not slow` |
| `r` | `r and not slow` |
| `modelica` | `modelica and not slow` |
| `llm` | `llm and not slow` |
| `external` | `(r or modelica or llm) and not slow` |
| `safe` | `not r and not modelica and not llm and not slow` |
| `all` | `not slow` |

External scopes run preflights automatically unless `--preflight never` is passed.

## 4. Notebook execution

```powershell
conda run -n om_env python tools/agent/run_notebook.py experiments/VdStudy/Vdis_BjornssonFull.ipynb --clear-first --inplace
```

Useful variants:

```powershell
# Use a specific kernel name
conda run -n om_env python tools/agent/run_notebook.py path/to/notebook.ipynb --clear-first --kernel python3

# Preflight PKNCA before execution
conda run -n om_env python tools/agent/run_notebook.py path/to/notebook.ipynb --clear-first --preflight r --preflight pknca

# Execute to a separate notebook artifact instead of in-place
conda run -n om_env python tools/agent/run_notebook.py path/to/notebook.ipynb --clear-first --no-inplace --output notes/agent-runs/executed.ipynb
```

By default, `run_notebook.py` executes in-place, because that is the intended full-validation authority for saved notebooks.
For `--no-inplace`, `--clear-first` clears only a temporary copy, not the source notebook.

## 5. Notebook inspection

```powershell
conda run -n om_env python tools/agent/inspect_notebook.py path/to/notebook.ipynb --errors --large-outputs
conda run -n om_env python tools/agent/inspect_notebook.py path/to/notebook.ipynb --cells
```

The inspection script never modifies the notebook. It returns exit code 1 if error outputs are present.

## 6. CybSim frame manifests and validation campaigns

Phase 8R2I introduces two CybSim operational commands. Inspect their installed CLI
contracts before preparing a concrete manifest or campaign:

```powershell
conda run --no-capture-output -n om_env python tools/agent/cybsim_validate_frame_manifest.py --manifest CybSim_book/source_audit/frame_inventory.json --cybsim-root path/to/CybSim --run-id phase8r2i
conda run --no-capture-output -n om_env python tools/agent/cybsim_validate_campaign.py --campaign path/to/campaign.json --cybsim-root path/to/CybSim --run-id phase8r2i
```

`cybsim_validate_frame_manifest.py` validates the versioned frame graph and its
live-source or historical provenance. It covers nested classes, visibility,
inheritance/redeclarations, instance relationships, frame-local ontology, desk
chains, executable models, and GUI/manual-review evidence without modifying the
independent CybSim repository. It accepts the Phase 8R1
`cybsim-frame-inventory-v1` document and reports its normalized
`cybsim-frame-manifest-v1` representation. Use `--json-out` only for an
explicitly safe report path outside the CybSim root.

`cybsim_validate_campaign.py` consumes a
`cybsim-validation-campaign-v1` document and coordinates independent source,
structural, runtime, fingerprint, documentary, and GUI/manual-review gates. Use
`--json-out` only for an explicitly safe report path outside the CybSim root.
Its policy is:

```text
continue_independent_validation = true
phase_success_requires_all_required_gates = true
```

A failed gate therefore does not suppress later independent evidence, while any
required gate that does not pass prevents aggregate campaign success. Reports,
logs, and generated validation artifacts must remain under
`notes/agent-runs/YYYY-MM-DD/` or another explicitly safe path outside
`CYBSIM_ROOT`.

## 7. CybSim book figure operations

`cybsim_book_figures.py` provides the stable
`cybsim-book-figure-request-v1` workflow and an explicit compatibility path for
the successful `cybsim-book-figure-campaign-pilot-v0` campaign. Detailed
contracts, profiles, derived paths, review separation, and the capture protocol
are documented in `doc/cybsim_book_figure_operations.md`.

Generate the deterministic pre-capture sheet before requesting manual OMEdit
views:

```powershell
conda run --no-capture-output -n om_env python tools/agent/cybsim_book_figures.py prepare --campaign <request> --simulation-root C:\path\to\Simulation --cybsim-root C:\path\to\CybSim
```

Production requests then use the same evidence verbs:

```powershell
conda run --no-capture-output -n om_env python tools/agent/cybsim_book_figures.py audit --campaign <request> --simulation-root C:\path\to\Simulation --cybsim-root C:\path\to\CybSim
conda run --no-capture-output -n om_env python tools/agent/cybsim_book_figures.py build --campaign <request> --simulation-root C:\path\to\Simulation --cybsim-root C:\path\to\CybSim --plot-data <artifact>=<normalized.csv>
conda run --no-capture-output -n om_env python tools/agent/cybsim_book_figures.py verify --campaign <request> --simulation-root C:\path\to\Simulation --cybsim-root C:\path\to\CybSim
conda run --no-capture-output -n om_env python tools/agent/cybsim_book_figures.py report --campaign <request> --simulation-root C:\path\to\Simulation --cybsim-root C:\path\to\CybSim
```

An explicitly authorized phase-aware artifact uses the request's exact phase
on build and the current roadmap phase on subsequent whole-campaign evidence
operations. Manual, scientific, and source-derived lanes remain distinct:

```powershell
conda run --no-capture-output -n om_env python tools/agent/cybsim_book_figures.py build --campaign <request> --simulation-root C:\path\to\Simulation --cybsim-root C:\path\to\CybSim --artifact <manual-artifact> --execution-phase <manual-phase>
conda run --no-capture-output -n om_env python tools/agent/cybsim_book_figures.py build --campaign <request> --simulation-root C:\path\to\Simulation --cybsim-root C:\path\to\CybSim --artifact <scientific-artifact> --execution-phase <scientific-phase> --plot-data <scientific-artifact>=<normalized.csv>
conda run --no-capture-output -n om_env python tools/agent/cybsim_book_figures.py audit --campaign <request> --simulation-root C:\path\to\Simulation --cybsim-root C:\path\to\CybSim --execution-phase <current-roadmap-phase>
```

The explicit phase is external execution authorization; generated evidence
cannot self-authorize. It is bound to the immutable deferred request,
artifact-local dependencies, runtime/source identities, output hashes,
normalized dataset, and scientific checks. Technical completion retains
`author_review_required` until a separate structured approval matches.
The generic outcome distinguishes declared future work, ready current work,
technically completed work awaiting review, and exact current approval.
Historical requests activated with `phase10g` retain their original
`PRE10G_*` and `PHASE10G_*` labels and summary fields.

A `book_native` request uses a versioned Simulation, CybSim, or PyxCybSim
source and deterministic exact-copy production. It requires neither an OMEdit
raw nor scientific execution evidence; source and publication hashes form its
provenance and review binding.

Production-v1 `prepare` and `build` also accept a repeatable, unique
`--artifact <artifact-id>` selector:

```powershell
conda run --no-capture-output -n om_env python tools/agent/cybsim_book_figures.py prepare --campaign <request> --simulation-root C:\path\to\Simulation --cybsim-root C:\path\to\CybSim --artifact <artifact-id>
conda run --no-capture-output -n om_env python tools/agent/cybsim_book_figures.py build --campaign <request> --simulation-root C:\path\to\Simulation --cybsim-root C:\path\to\CybSim --artifact <artifact-id>
```

Scoped `prepare` reads the committed book-owned capture sheet as its baseline
and replaces only selected structured records. Scoped `build` rebuilds selected
artifacts in request order and merges them with existing unselected manifest
records. Unknown and duplicate IDs are rejected. `audit`, `verify`, `report`,
and the pilot compatibility path remain whole-manifest operations.
Unselected artifacts retain matching artifact-local approval bindings; a
campaign-wide package fingerprint change alone does not demote them.

The request never supplies output paths, pixel thresholds, checksums,
provenance versions, freshness, validation, or review. Tooling derives those
values. Raw captures remain under
`latex/figures/manual-input/<campaign>/`; publication outputs are separate and
no upscale is allowed. Technical validation and author review remain
independent. Computer Use is optional and GUI content must never be fabricated.

For a composite publication figure, production v1 declares several typed raw
`acquisitions` and one deterministic grid `composition`. `prepare` groups the
raws under the publication artifact, derives
`<artifact>__<subview>_raw.png`, and calculates the 300-dpi minimum width and
height for each eventual tile. Capture each OMEdit view independently; do not
arrange a final plate manually. Dialog acquisitions must say
`CLASS_DEFAULT_DIALOG` or `SPECIALIZED_INSTANCE_DIALOG`; the latter records the
declaration class, carrier class, and instance path. The build preserves every
raw, rejects upscaling, and composes a lossless plate deterministically. Each
typed raw's provenance records original and post-trim dimensions, exact tile
dimensions and physical inclusion size, applicable native-pixel minima, and
effective width, height, and limiting DPI using the current gap, span, aspect,
and trim rules.

For scientific plots, a `flow-sim-modelica` runtime adapter supplies normalized
display-unit data. The library writes deterministic CSV, vector PDF, and review
PNG outputs; `--plot-data ARTIFACT_ID=CSV` is the CLI binding for existing
normalized runtime evidence.

Each generated production artifact also stores its own dependency record and
fingerprint. A scoped build updates only rebuilt artifact fingerprints. Changes
to an unselected raw, normalized CSV, CybSim source, request, or generator
mark its preserved record stale and remain stale under whole-manifest audit and
verification until that artifact is rebuilt. The campaign fingerprint is
retained as a compatibility baseline whenever preserved records still refer to
older dependencies;
pre-existing manifests without artifact fingerprints fall back to that baseline
conservatively.

The original pilot remains runnable without migration:

```powershell
conda run --no-capture-output -n om_env python tools/agent/cybsim_book_figures.py audit --campaign cybsim-book-figures-vertical-pilot --simulation-root C:\path\to\Simulation --cybsim-root C:\path\to\CybSim
conda run --no-capture-output -n om_env python tools/agent/cybsim_book_figures.py build --campaign cybsim-book-figures-vertical-pilot --simulation-root C:\path\to\Simulation --cybsim-root C:\path\to\CybSim --mat C:\path\to\MinimalModel_res.mat
conda run --no-capture-output -n om_env python tools/agent/cybsim_book_figures.py verify --campaign cybsim-book-figures-vertical-pilot --simulation-root C:\path\to\Simulation --cybsim-root C:\path\to\CybSim
conda run --no-capture-output -n om_env python tools/agent/cybsim_book_figures.py report --campaign cybsim-book-figures-vertical-pilot --simulation-root C:\path\to\Simulation --cybsim-root C:\path\to\CybSim
```

The compatibility scientific build uses a real MAT result or runs the live
class through OpenModelica. The current development compiler requires
`--evaluateStructuralParameters=all -d=evaluateAllParameters` to eliminate
unused parameter-loader functions before C code generation; this changes no
model parameter or simulation setting. The generated manifest keeps freshness,
validation, and author-review state independent. Author-assisted manual OMEdit
captures remain preserved under the book-owned manual-input tree; the build
creates exact-byte publication derivatives and records raw/derivative hashes,
dimensions, effective DPI, transformation metadata, and semantic-review input.
Missing or invalid required GUI captures make the aggregate command
non-successful even when the scientific plot passes.

## Agent reporting contract

When an agent uses these tools, its final report should include:

- exact command;
- exit code;
- log path;
- preflight status when external runtimes are involved;
- whether validation was full notebook execution or targeted pytest execution.
