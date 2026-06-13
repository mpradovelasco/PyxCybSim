# PyxCybSim `.experimentspec` DSL V1.0 Handoff Report

## 1. Executive summary

V1.0 closed.

The PyxCybSim `.experimentspec` DSL is now an implemented, documented, tested,
and tutorial-backed declarative source format for experiment orchestration. It
is distinct from `.modelspec`: model specifications define model structure,
while experiment specifications declare how an already available model contract
is bound to time grids, regimens, cohorts, arms, execution policy, datasets,
metrics, summaries, population materialization, IOV, residual error, and dynamic
runtime/export artifacts.

The active source language accepts only:

```text
VERSION: 1.0
```

Historical source versions and development-roadmap labels are no longer part of
the active public source contract. Legacy examples and development notes remain
available only as provenance in archive locations.

The active tutorial workflow is:

```text
.experimentspec -> .py runner -> .ipynb scaffold
```

The authoritative V1.0 sources for future maintenance are the implementation
under `core/scenarios/experiment_specs/`, the active examples under
`experiments/tutorial/`, the book chapter
`DocSources/chapters/11_experimentspec_dsl.tex`, and this handoff report.

## 2. Final scope

The V1.0 contract includes the following implemented capability families:

```text
parser
IR
validation
model binding
lowering
case materialization
execution
datasets
metrics
population
residual error
summaries
IOV
dynamic execution
dynamic exports
safe population expressions
tutorial workflow
book documentation
```

The implementation remains bounded by the PyxCybSim layer model:

```text
inputs -> compilation -> simulation -> datasets -> metrics
```

The DSL declares experiment intent and orchestration. It does not define model
dynamics, silently change scientific semantics, execute external pharmacometric
tools, or mutate notebooks during runtime.

## 3. Architecture

The final pipeline is:

```text
.experimentspec
-> parser
-> validation
-> model binding
-> lowering
-> case materialization
-> execution
-> datasets
-> metrics
-> summaries
-> export artifacts
```

Primary implementation locations:

```text
core/scenarios/experiment_specs/parser.py
core/scenarios/experiment_specs/ir.py
core/scenarios/experiment_specs/validator.py
core/scenarios/experiment_specs/model_binding.py
core/scenarios/experiment_specs/lowering.py
core/scenarios/experiment_specs/cases.py
core/scenarios/experiment_specs/execution.py
core/scenarios/experiment_specs/datasets.py
core/scenarios/experiment_specs/metrics.py
core/scenarios/experiment_specs/summaries.py
core/scenarios/experiment_specs/population.py
core/scenarios/experiment_specs/iov.py
core/scenarios/experiment_specs/dynamic.py
core/scenarios/experiment_specs/expressions.py
core/scenarios/experiment_specs/diagnostics.py
```

Responsibilities:

- Parser: reads the source text, enforces lexical/block structure, reports
  source diagnostics, and constructs IR declarations without executing models.
- IR: stores immutable declarations for model references, units, time grids,
  initial state, inputs, regimens, study structure, execution, outputs,
  datasets, metrics, summaries, residual error, occasions, IOV, covariates,
  population, and expressions.
- Validator: performs static semantic checks, including strict V1.0 source
  version, required sections, duplicate names, enum values, finite numeric
  declarations, dataset/metric/summary references, unit-facing declarations,
  reserved fields, safe expression constraints, and unsupported-feature guards.
- Model binding: resolves the referenced model factory and checks the declared
  experiment against the model contract without moving model-definition logic
  into the DSL layer.
- Lowering: translates validated declarations into executable internal plans,
  including lowered outputs, datasets, metrics, summaries, dynamic runtime,
  residual error, population, and IOV metadata.
- Case materialization: expands declarative study structure into executable
  cases before solver execution.
- Execution: runs prepared experiments through existing PyxCybSim execution
  machinery and returns structured result sections.
- Dataset and export artifact builders: create in-memory tables/artifacts from
  outcomes, including long datasets, dose-event artifacts, dynamic event
  artifacts, PKNCA-shaped tables, and NONMEM-shaped tables.
- Metric and summary builders: compute supported metric artifacts and summary
  artifacts from declared sources.
- Population, IOV, dynamic, and expression helpers: provide bounded execution
  semantics for reproducible population materialization, occasion-as-case IOV,
  dynamic model execution, dynamic export table construction, and safe
  population expressions.

Boundary rules:

- Model dynamics stay in model modules and model specifications, not in
  `.experimentspec`.
- Dataset/export concerns stay downstream of execution outcomes.
- Metrics stay in the metrics layer and are not folded into model execution.
- The parser and generators do not execute experiments.
- Generated runners and notebooks are derived artifacts; the `.experimentspec`
  source remains authoritative.

## 4. Source-version policy

The only active accepted `.experimentspec` source version is:

```text
VERSION: 1.0
```

Implementation checks observed in V1.0:

```text
parser.py:    _SUPPORTED_VERSIONS = {"1.0"}
validator.py: _SUPPORTED_VERSIONS = {"1.0"}
```

Related feature-gate constants in parser, validator, model binding, and
lowering have also been reduced to the V1.0 source contract.

Policy:

- Historical source versions are removed from the active contract.
- Historical roadmap labels V0.8, V0.9, and V0.9.1 are closed milestones, not
  accepted source literals.
- Legacy examples are archived.
- Active tutorial examples are the authoritative V1.0 examples.
- Future examples should use `VERSION: 1.0` unless they are deliberately testing
  rejection of historical source versions.

## 5. Active assets

Active V1.0 examples live under:

```text
experiments/tutorial/
```

Authoritative tutorial examples:

### `01_lti_fixed_dose_datasets`

Purpose: fixed-dose LTI walkthrough and first didactic lowering example.

Major features:

- linear model binding;
- unit context;
- time grid and initial state;
- IV/depot regimens;
- study structure with arms/cohorts/grids;
- simulation execution;
- long dataset;
- dose-event, PKNCA-shaped, and NONMEM-shaped artifacts;
- basic metrics;
- didactic lowering and case materialization workflow.

### `02_lti_population_iov_summary`

Purpose: compact LTI population, IOV, and summary example.

Major features:

- linear model binding;
- population sampling;
- theta, covariate, random-effect, and population parameter declarations;
- IOV occasion-as-case materialization;
- dataset and metric summaries;
- reproducible seeds and provenance.

### `03_dynamic_nonlinear_baseline`

Purpose: baseline dynamic nonlinear execution example.

Major features:

- nonlinear model binding;
- dynamic runtime;
- structural regimen declaration;
- dynamic dataset construction;
- dynamic metrics over simulated outputs.

### `04_dynamic_population_residual_summary`

Purpose: dynamic population execution with residual error and summaries.

Major features:

- nonlinear/dynamic execution;
- population materialization;
- residual-error application to selected dataset variables;
- summary artifacts over dataset outputs.

### `05_dynamic_exports_pknca_nonmem`

Purpose: dynamic export-table contract for downstream pharmacometric workflows.

Major features:

- dynamic model execution;
- dynamic events artifact;
- dynamic long observations;
- PKNCA-shaped concentration/dose tables;
- NONMEM-shaped event/observation table;
- residual error in export-facing tables;
- no external PKNCA or NONMEM execution.

### `06_safe_population_expressions`

Purpose: safe population-expression example.

Major features:

- population parameter expressions;
- bounded expression grammar;
- deterministic materialization;
- expression references to theta, covariates, and random effects.

Each active tutorial example has colocated generated runner and notebook
artifacts following the V1.0 workflow.

## 6. Tooling workflow

The supported tutorial/tooling workflow is:

```text
.experimentspec -> .py runner -> .ipynb scaffold
```

Generator scripts:

```text
scripts/experimentspec_generate.py
scripts/experimentspec_py_to_notebook.py
```

Runner generation:

```powershell
conda run --no-capture-output -n om_env python scripts/experimentspec_generate.py experiments/tutorial/<example>.experimentspec --overwrite
```

Notebook scaffold generation:

```powershell
conda run --no-capture-output -n om_env python scripts/experimentspec_py_to_notebook.py experiments/tutorial/<example>.py --overwrite
```

Didactic lowering mode:

```powershell
conda run --no-capture-output -n om_env python scripts/experimentspec_generate.py experiments/tutorial/<example>.experimentspec --include-lowering --overwrite
```

Generator contract:

- generation does not parse, validate, lower, execute, or export the experiment;
- generated runners are thin wrappers around `run_experiment_spec_file(...)`;
- didactic runners expose preparation, lowering summaries, and materialized-case
  previews before execution;
- notebook scaffolds import the runner, call `runner.run()`, and inspect result
  sections;
- notebooks are derived tutorial artifacts, not authoritative source.

## 7. Final supported contracts

This section summarizes the final V1.0 contracts. The book chapter
`DocSources/chapters/11_experimentspec_dsl.tex` is the detailed user-facing
reference and should be preferred over duplicating syntax details here.

### Population

Population support includes reproducible subject materialization, sampling
settings, theta values, covariate sources/distributions, random effects,
population parameter declarations, and safe population expressions. Population
materialization occurs before execution and records provenance.

### Residual error

Residual-error declarations target dataset variables and are applied in the
supported dataset/export construction path. Residual error is not a general
noisy-metric system.

### Summaries

Summaries are supported for dataset and metric sources. Dataset summaries
require a variable. Metric summaries operate on metric artifacts and must not
declare dataset-only fields such as `variable` or `value_column`.

### IOV occasion-as-case

Executable IOV is implemented as occasion-as-case expansion. It samples
occasion-specific effects and expands base cases over occasion intervals. It is
not segmented trajectory execution and does not carry solver state between
occasions.

### Dynamic execution

Dynamic execution supports nonlinear/hybrid model contracts through the dynamic
runtime path, including dynamic inputs, infusions, and state jumps where
validated and lowered. Dynamic execution remains model-bound and does not embed
model dynamics into the experiment DSL.

### Dynamic exports

Dynamic export support produces table-shaped artifacts for downstream workflows,
including dynamic events, PKNCA-shaped tables, and NONMEM-shaped tables. V1.0
does not execute external PKNCA or NONMEM tools and does not write export files
as a side effect of `run_experiment_spec`.

### Safe population expressions

Safe expressions are supported for population parameter materialization. The
expression domain is intentionally narrow, parsed into expression nodes, checked
for allowed references/syntax, and evaluated in a controlled environment. The
V1.0 contract does not expose a general expression language across all DSL
sections.

## 8. Explicitly deferred features

The following items are intentionally unsupported or deferred beyond V1.0:

```text
replicates
BLQ/censoring
noisy metrics
metric value_column
segmented IOV
state carry-over
external PKNCA execution
external NONMEM execution
file export during run_experiment_spec
non-population expression domains
full symbolic dimensional algebra
unit-bearing sqrt
```

Final status notes:

- `metric value_column` remains reserved for future noisy metric semantics.
- Dataset/export `value_column` handling exists where documented; do not confuse
  this with the deferred metric-level `value_column`.
- IOV is occasion-as-case only; segmented IOV and state carry-over remain
  deferred.
- PKNCA/NONMEM outputs are table artifacts only; external tool execution remains
  outside V1.0.
- Safe expressions are population-scoped; broader expression domains remain
  future work.

## 9. Archive decisions

Legacy examples and development notes are intentionally retained as archives:

```text
experiments/archive/experiment_specs_legacy/
doc/archive/experimentspec_dev_notes/
```

These archives preserve provenance for earlier implementation phases, roadmap
decisions, and historical examples. They are not active source locations and
should not be used as current examples, tutorial fixtures, or public V1.0
contracts.

Notable archived development-note families include:

```text
ExperimentSpec_Architecture_doc.md
EXPERIMENTSPEC_V0_1_IMPLEMENTATION_PLAN.md
pyxcybsim_experimentspec_v0_1_to_v0_4_report.md
pyxcybsim_experimentspec_v0_8_closure_audit.md
pyxcybsim_experimentspec_v0_9_closure_audit.md
pyxcybsim_experimentspec_v0_9_1_closure_audit.md
pyxcybsim_experimentspec_v1_0_phase5e_grammar_extraction_audit.md
```

The requested active path
`doc/pyxcybsim_experimentspec_v1_0_phase5e_grammar_extraction_audit.md` was not
present during this handoff pass; the corresponding file was found under
`doc/archive/experimentspec_dev_notes/` and treated as historical.

## 10. Testing status

The V1.0 workstream is covered by focused test families. This handoff phase did
not run the test suite because it is documentation-only and no implementation,
test, tutorial, or notebook files were modified.

Relevant active test areas observed:

- parser tests: `tests/test_experiment_spec_parser.py`;
- IR tests: `tests/test_experiment_spec_ir.py`;
- validator tests: `tests/test_experiment_spec_validator.py`;
- lowering tests: `tests/test_experiment_spec_lowering.py`;
- execution tests: `tests/test_experiment_spec_execution.py`;
- dataset/export tests: `tests/test_experiment_spec_datasets.py` and
  `tests/test_experiment_spec_dynamic_exports.py`;
- metric tests: `tests/test_experiment_spec_metrics.py`;
- model-binding tests: `tests/test_experiment_spec_model_binding.py`;
- nonlinear/hybrid tests: `tests/test_experiment_spec_nonlinear_hybrid.py`;
- population tests: `tests/test_experiment_spec_population.py`,
  `tests/test_experiment_spec_population_materialization.py`, and
  `tests/test_experiment_spec_population_execution.py`;
- IOV tests: `tests/test_experiment_spec_iov_execution.py` and
  `tests/test_experiment_spec_iov_lti_execution.py`;
- expression tests: `tests/test_experiment_spec_expressions.py`;
- tutorial tests: `tests/test_experimentspec_tutorial_examples.py`;
- generator tests: `tests/test_experimentspec_generate_script.py`;
- notebook-scaffold generator tests:
  `tests/test_experimentspec_py_to_notebook_script.py`.

Some test filenames retain historical names, for example
`test_experiment_spec_v0_1_smoke.py`. Treat filenames as historical/internal
unless the test body asserts an active source-version contract. The active DSL
source-version policy is still `VERSION: 1.0` only.

## 11. Book/documentation status

The V1.0 `.experimentspec` chapter has been written, integrated, compiled, and
polished:

```text
DocSources/chapters/11_experimentspec_dsl.tex
```

The chapter includes:

- motivation and scope;
- relationship to `.modelspec`;
- architecture and pipeline;
- strict source-version policy;
- core syntax overview;
- source-to-runner-to-notebook workflow;
- worked fixed-dose LTI example;
- advanced contract overview;
- limitations and deferred work;
- tutorial inventory;
- grammar/reference appendix material.

The final book compile closure report is:

```text
doc/pyxcybsim_book_v1_0_phase5l5_final_compile_report.md
```

Final book status from that report:

```text
DocSources/main.pdf
Pages: 292
Size:  2,410,091 bytes
Compile route: direct MiKTeX CLI from DocSources/
pdflatex/biber/pdflatex/pdflatex exit codes: 0, 0, 0, 0
```

The fixed non-layout warning classes were absent at final compile. Remaining
layout warnings were accepted/deferred as documented in the closure report.

## 12. Known accepted limitations

Accepted limitations at closure:

- one minor overfull hbox remains in the book, about `4.73581pt`, associated
  with a filename/path table cell;
- underfull hboxes remain accepted/deferred because they are mostly narrow
  table, listing, and code-column spacing;
- `latexmk` is not selected on this machine because MiKTeX cannot find Perl;
- `.github/prompts/latex-operational-local.prompt.md` is machine-specific and
  ignored by Git;
- `DocSources/` is ignored by Git, so generated book artifacts may not appear in
  ordinary `git status --short`;
- some internal filenames, test filenames, labels, and archived notes retain
  historical names for provenance.

Implementation wording note:

- A small number of internal diagnostic strings may still mention historical
  roadmap milestone labels such as V0.8 when describing IOV limitations. These
  labels should be treated as wording/provenance debt, not as accepted source
  versions. The active accepted source version remains `VERSION: 1.0`.

## 13. Recommended future roadmap

Recommended post-V1.0 directions:

### GUI/workbench integration

Use the `.experimentspec` file as the source of truth. A workbench should edit
the source or a structured representation that round-trips to source, then call
the parser, validator, model binding, lowering, and runner-generation layers.
Avoid notebook-state-driven authoring.

### Population-model wrappers

Build higher-level conveniences around the existing population contract rather
than expanding ad hoc runtime code. Future work could add reusable population
templates, controlled covariate libraries, and clearer wrappers for common
pharmacometric population patterns.

### Advanced execution workflows

Future workflows may add replicates, segmented IOV, state carry-over, BLQ or
censoring, and noisy metric semantics. These should begin in parser/IR,
validator, lowering, and tests before touching execution.

### External pharmacometric integrations

External PKNCA/NONMEM execution should remain separate from the current table
artifact contract. Start by defining explicit artifact/file boundaries, preflight
requirements, failure modes, and reproducibility rules.

### Expression-language extensions

Any move beyond population-scoped safe expressions should start from the
expression parser/evaluator and dimensional semantics, not from string
evaluation. Unit-bearing operations such as `sqrt` require explicit scientific
and dimensional policy.

### Documentation maintenance

Keep the book chapter as the user-facing reference, this handoff report as the
developer/agent maintenance map, and tutorial examples as executable examples.
When future DSL extensions land, update all three together.

## 14. Closure statement

The `.experimentspec` DSL V1.0 workstream is complete.

Active authoritative sources are:

```text
Implementation:
  core/scenarios/experiment_specs/

Tutorial examples:
  experiments/tutorial/

Book chapter:
  DocSources/chapters/11_experimentspec_dsl.tex

Handoff report:
  doc/pyxcybsim_experimentspec_v1_0_handoff_report.md
```

Future work should begin by reading this report, then the book chapter, then the
implementation modules and tests for the specific layer being changed.
