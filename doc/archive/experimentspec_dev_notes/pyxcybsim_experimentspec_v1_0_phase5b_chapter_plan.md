# V1.0 Phase 5B Plan - `.experimentspec` DSL Book Chapter

This audit prepares the writing plan for the future `.experimentspec` DSL
chapter. It does not create or edit LaTeX book sources.

## 1. Sources inspected

### Repository and agent guidance

- `AGENTS.md`
- `.github/copilot-instructions.md`
- `doc/guia_operativa_agentes_pyxcybsim.md`
- `.github/prompts/latex-operational-bootstrap-windows.prompt.md`
- `.github/prompts/latex-operational-local.prompt.md` existence check

The local LaTeX operational prompt was not present. The local LaTeX route is
therefore not validated by this audit, and no book compilation was attempted.

### LaTeX book structure and style

The detected LaTeX source folder spelling on disk is:

- `DocSources/`

Inspected:

- `DocSources/main.tex`
- `DocSources/preamble.tex`
- `DocSources/macros.tex`
- `DocSources/chapters/`
- `DocSources/chapters/06_dosing_events_and_datasets.tex`
- `DocSources/chapters/07_study_api_standard_studies.tex`
- `DocSources/chapters/08_pk_metrics.tex`
- `DocSources/chapters/09_r_integration.tex`
- `DocSources/chapters/10_modelica_integration.tex`

### Technical documentation

Primary sources inspected:

- `doc/pyxcybsim_experimentspec_v1_0_phase1_contracts_and_examples_audit.md`
- `doc/pyxcybsim_experimentspec_v1_0_phase1b_source_version_audit.md`
- `doc/pyxcybsim_experimentspec_v0_8_closure_audit.md`
- `doc/pyxcybsim_experimentspec_v0_9_closure_audit.md`
- `doc/pyxcybsim_experimentspec_v0_9_1_closure_audit.md`

Additional relevant audit files were listed under
`doc/pyxcybsim_experimentspec_*.md`; the phase 1 V1.0 audit is the preferred
synthesis source for earlier phase details.

### Tutorial examples

Inspected under `experiments/tutorial/`:

- `01_lti_fixed_dose_datasets.experimentspec`
- `01_lti_fixed_dose_datasets.py`
- `01_lti_fixed_dose_datasets.ipynb`
- `02_lti_population_iov_summary.experimentspec`
- `03_dynamic_nonlinear_baseline.experimentspec`
- `04_dynamic_population_residual_summary.experimentspec`
- `05_dynamic_exports_pknca_nonmem.experimentspec`
- `06_safe_population_expressions.experimentspec`

### Fallback implementation sources

Used only to resolve contract and grammar details not explicit in the docs:

- `core/scenarios/experiment_specs/`
- `core/scenarios/experiment_specs/ir.py`
- `core/scenarios/experiment_specs/parser.py`
- `core/scenarios/experiment_specs/validator.py`
- `tests/test_experiment_spec_*.py` file inventory

## 2. LaTeX structure and style conventions

The book is a `book` document with chapters included from `DocSources/main.tex`.
Current chapter inputs run from `chapters/00_introduction` through
`chapters/10_modelica_integration`.

Recommended future chapter file:

- `DocSources/chapters/11_experimentspec_dsl.tex`

Recommended future title:

```latex
\chapter{Declarative Experiment Specifications}
\label{chap:experimentspecDsl}
```

The chapter should be added after `10_modelica_integration` in a later writing
phase, not in this audit phase.

Observed style conventions:

- Chapters use `\chapter{...}` or `\chapter[short]{long}`.
- Chapter labels use `chap:...`.
- Section labels commonly use `sec:...`; subsection labels use `subsec:...`.
- Tables use `table` plus `tabular` for compact tables and `longtable` for
  larger reference tables.
- Existing chapter-local appendices use `\chapterappendix[short]{long}` and
  `\chaptersubappendix{...}` rather than a global book appendix.
- Inline filenames and paths use `\texttt{...}` and the project macros
  `\filepath{...}` and `\nb{...}`.
- Cross-references use standard `\label`, `\ref`, and `cleveref`.

## 3. Code/listing environments available from `preamble.tex`

The preamble uses `minted`, not `listings`.

Available project-standard environments and macros:

- `pkmPython`
- `pkmPythonLines`
- `pkmModelica`
- `pkmModelicaLines`
- `\pkmcodepy{...}` and alias `\codepy{...}`
- `\pkmcodemo{...}` and alias `\codemo{...}`
- `\filepath{...}`
- `\nb{...}`

There is no dedicated `.experimentspec` listing environment in the current
preamble. The future chapter should not add a new environment unless necessary.
Recommended approach:

- Use `pkmPython` or `pkmPythonLines` for generated Python runner snippets.
- Use the existing minted infrastructure for `.experimentspec` snippets. If a
  language-neutral block is needed, prefer a local `minted{text}` block styled
  consistently with the chapter rather than introducing a new global
  environment.
- Use `\filepath{...}` for paths and `\codepy{...}` for short Python API names.

## 4. Proposed chapter file and title

Future file:

- `DocSources/chapters/11_experimentspec_dsl.tex`

Future title:

```latex
\chapter{Declarative Experiment Specifications}
\label{chap:experimentspecDsl}
```

Short title, if the table of contents needs one:

```latex
\chapter[Experiment specifications]{Declarative Experiment Specifications}
```

## 5. Proposed main chapter outline

### 5.1 Motivation and scope

Purpose:

- Explain why `.experimentspec` exists: reproducible, declarative, inspectable
  study definitions that sit above the simulation engine.
- Clarify that the chapter documents the implemented V1.0 source contract, not
  a speculative roadmap.
- State that the DSL is the source of truth for tutorial experiments and the
  generated Python runner and notebook are derived artifacts.

Suggested label:

- `sec:experimentspecMotivation`

### 5.2 Relationship between `.modelspec` and `.experimentspec`

Purpose:

- Distinguish model declarations from experiment declarations.
- `.modelspec` defines model structure and generated model code.
- `.experimentspec` binds to an existing model factory and declares how the
  model is simulated, sampled, summarized, and exported.

Key point:

- Do not imply that `.experimentspec` changes model-definition semantics.

Suggested label:

- `sec:experimentspecModelspecRelationship`

### 5.3 Architectural pipeline

Present the pipeline:

```text
.experimentspec
  -> parser / typed IR
  -> validation
  -> model binding
  -> lowering
  -> case materialization
  -> execution
  -> datasets / metrics / summaries / artifacts
```

Mention the current implementation modules only as orientation, not as a user
API:

- `parser.py`
- `ir.py`
- `validator.py`
- `model_binding.py`
- `lowering.py`
- `cases.py`
- `lti_cases.py`
- `execution.py`
- `datasets.py`
- `metrics.py`
- `summaries.py`

Suggested label:

- `sec:experimentspecPipeline`

### 5.4 Source version policy

State that V1.0 tutorial examples use:

```text
VERSION: 1.0
```

Explain that earlier source versions exist for compatibility and audit history,
but book examples for the V1.0 DSL should use `VERSION: 1.0`.

Avoid claiming unsupported features are part of V1.0. The source-version audit
specifically excludes external PKNCA execution, external NONMEM execution,
replicates, segmented IOV, broader IOV targets, BLQ/censoring, and general
expression support outside population parameters.

Suggested label:

- `sec:experimentspecVersionPolicy`

### 5.5 Core syntax overview

Introduce the major top-level sections without turning the main narrative into
a grammar appendix:

- `EXPERIMENT`
- `VERSION`
- `MODEL`
- `UNITS`
- `TIME`
- `INITIAL`
- `INPUT_OPTIONS`
- `DYNAMIC_INPUT`
- `DYNAMIC_STATE_JUMPS`
- `REGIMENS`
- `STUDY`
- `EXECUTION`
- `OUTPUTS`
- `DATASETS`
- `COVARIATES`
- `POPULATION`
- `METRICS`
- `SUMMARIES`
- `RESIDUAL_ERROR`
- `OCCASIONS`
- `IOV`
- `META`

Mention that `DISTRIBUTIONS` and `MODELICA` are reserved/unsupported in the
current parser.

Suggested label:

- `sec:experimentspecSyntaxOverview`

### 5.6 Workflow: source to runner to notebook

Explain the tutorial tooling:

```text
.experimentspec -> generated .py runner -> generated .ipynb scaffold
```

Use the first tutorial as the concrete file set:

- `experiments/tutorial/01_lti_fixed_dose_datasets.experimentspec`
- `experiments/tutorial/01_lti_fixed_dose_datasets.py`
- `experiments/tutorial/01_lti_fixed_dose_datasets.ipynb`

Suggested label:

- `sec:experimentspecWorkflow`

### 5.7 Worked example: fixed-dose LTI datasets

This should be the detailed narrative center of the chapter.

Example:

- `experiments/tutorial/01_lti_fixed_dose_datasets`

Recommended flow:

1. Show the source identity: `EXPERIMENT`, `VERSION`, and `MODEL`.
2. Explain units, time grid, initial state, and input options.
3. Explain the two dose tags and regimens: IV and depot.
4. Explain the study grid over dose `D`.
5. Explain arms and how each arm binds dose tags to the grid value.
6. Explain execution mode, output variables, datasets, and metrics.
7. Move to the generated runner and notebook cells.

Suggested label:

- `sec:experimentspecWorkedExample`

### 5.8 Lowering and materialized cases

Use the didactic cells in the first generated notebook and runner. The chapter
should show the workflow in this order:

```python
spec, lowered = runner.prepare()
runner.print_lowering_summary(lowered)
cases = runner.materialize_cases_preview(lowered, limit=5)
result = runner.run()
```

Explain:

- `runner.prepare()` parses, validates, binds the model, and lowers the source
  declaration without running the solver.
- `runner.print_lowering_summary(lowered)` exposes model binding, execution
  mode, outputs, datasets, metrics, and declared study structure.
- `runner.materialize_cases_preview(lowered, limit=5)` expands the study into
  concrete execution cases without executing simulations.
- `runner.run()` is the first step that executes the experiment.

Suggested label:

- `sec:experimentspecLoweringCases`

### 5.9 Advanced-contract overview

Keep this section short and route details to Appendix A and Appendix B.

Topics:

- Population and covariates.
- Safe population expressions.
- Residual error and observed values.
- IOV occasion-as-case.
- Dynamic execution.
- Dynamic export tables for PKNCA-like and NONMEM-like consumers.
- Summary artifacts.

Use examples 02 through 06 as signposts, not as full walkthroughs.

Suggested label:

- `sec:experimentspecAdvancedOverview`

### 5.10 Limitations and deferred work

State known limitations from the V1.0 source-version and closure audits:

- Dynamic exports are table-only; external PKNCA and NONMEM execution are not
  part of the DSL execution contract.
- Residual error is an observation-layer transformation and metrics use clean
  `VALUE` unless a dataset/export explicitly selects `OBS_VALUE`.
- IOV is occasion-as-case, not segmented trajectory carryover.
- Safe expressions are limited to population parameter expressions.
- Replicates, BLQ/censoring, broader IOV targets, and general expression
  placement are deferred.

Suggested label:

- `sec:experimentspecLimitations`

### 5.11 Summary

Close by emphasizing:

- The source file is declarative.
- The runner and notebook are inspectable derived artifacts.
- Lowering and case materialization provide pre-execution transparency.
- Appendices provide the broader example map and grammar/reference.

Suggested label:

- `sec:experimentspecSummary`

## 6. Detailed worked example plan: `01_lti_fixed_dose_datasets`

The first tutorial should be the main chapter's detailed worked example because
it exercises the full educational workflow without requiring population,
dynamic execution, or residual-error concepts.

Recommended subsection sequence:

1. Source file identity
   - `EXPERIMENT: LTIFixedDoseDatasets`
   - `VERSION: 1.0`
   - `MODEL: core.models_py.models.two_comp_depot`
   - `kind: linear`
2. Numerical frame
   - Units: `time: h`, `amount: mg`, `concentration: mg/L`.
   - Time: `start: 0 h`, `stop: 24 h`, `dt: 1 h`.
   - Initial states: `Ac`, `Ap`, `Adep`.
3. Dosing declarations
   - `iv_100` bolus into `Ac` with tag `iv`.
   - `depot_100` bolus into `Adep` with tag `depot`.
4. Study declaration
   - Cohort `nominal`.
   - Parameter overrides for `CL`, `Vc`, `Q`, `Vp`, `ka`.
   - Grid `D = [30, 100] mg`.
   - Arms `IV` and `DEPOT`, each mapping the relevant dose tag to `D`.
5. Execution declaration
   - Linear execution.
   - Serial mode.
   - `group_by: regimen`.
   - `compile_inputs_from: dose_events`.
   - `return_params: true`.
6. Outputs and datasets
   - Observable `Cp`.
   - State `Ac`.
   - Observation dataset.
   - Dose-event artifact.
7. Metrics
   - `auc_cp`
   - `cmax_cp`
   - `tmax_cp`
8. Didactic notebook path
   - Source `.experimentspec`
   - Parse / validate / bind / lower
   - Materialized cases
   - Execute
   - Inspect datasets, artifacts, metrics, and summaries

Recommended listing choices:

- Use a short `.experimentspec` excerpt for each concept rather than one large
  full-file listing in the main chapter.
- Put the full source or near-full source in an appendix only if space permits.
- Use `pkmPythonLines` for the runner snippet that contains `prepare()`,
  `print_lowering_summary()`, `materialize_cases_preview()`, and `run()`.

## 7. Appendix A plan: golden examples overview

Appendix A should be a chapter-local appendix created with:

```latex
\chapterappendix[Golden `.experimentspec` examples]{Golden `.experimentspec` examples}
```

It should include a table with the following columns:

- Example filename/stem
- Model used
- Model kind
- Main DSL features covered
- Generated artifacts
- Purpose in tutorial/book

Proposed table content:

| Example stem | Model used | Model kind | Main DSL features covered | Generated artifacts | Purpose |
| --- | --- | --- | --- | --- | --- |
| `01_lti_fixed_dose_datasets` | `two_comp_depot`, `extended` | linear | fixed bolus regimens, dose grid, arms, outputs, observation dataset, dose-event artifact, AUC/Cmax/Tmax metrics | generated `.py`, generated `.ipynb`, observations, doses, metric artifacts | main worked example and first notebook walkthrough |
| `02_lti_population_iov_summary` | `two_comp_depot`, `extended` | linear | population sampling, covariates, random effects, occasion-as-case IOV, metrics, summaries | generated `.py`, generated `.ipynb`, observations, doses, AUC metric, summary artifacts | population and IOV contract overview |
| `03_dynamic_nonlinear_baseline` | `simple_tmdd_hybrid` | nonlinear | dynamic infusion input, dynamic state jump, nonlinear execution, output sampling, dynamic metrics | generated `.py`, generated `.ipynb`, observations, AUC/Cmax metrics | baseline dynamic/nonlinear example |
| `04_dynamic_population_residual_summary` | `simple_tmdd_hybrid` | nonlinear | dynamic execution, population random effects, residual error, clean and observed value summaries | generated `.py`, generated `.ipynb`, observations with `VALUE`/`OBS_VALUE`, summary artifacts | residual observation layer and summary behavior |
| `05_dynamic_exports_pknca_nonmem` | `simple_tmdd_hybrid` | nonlinear | dynamic event artifact, PKNCA-style tables, NONMEM-style table, residual error, `VALUE`/`OBS_VALUE` selection | generated `.py`, generated `.ipynb`, dynamic events, PKNCA-like and NONMEM-like DataFrames | table-only export contract overview |
| `06_safe_population_expressions` | `two_comp_depot`, `extended` | linear | covariates, random effects, safe algebraic population expressions, expression functions and units | generated `.py`, generated `.ipynb`, observations, summaries | safe expression syntax and population-parameter derivations |

The appendix should reference the generated notebooks as didactic artifacts but
should not claim notebook execution is required to define the contract.

## 8. Appendix B plan: complete grammar/reference

Appendix B should be a chapter-local appendix created with:

```latex
\chapterappendix[`.experimentspec` grammar and reference]{`.experimentspec` grammar and reference}
```

Recommended content:

1. Scope and version
   - Canonical examples use `VERSION: 1.0`.
   - Earlier accepted versions are compatibility versions, not the chapter's
     main source style.
2. Lexical and block conventions
   - Line-oriented declarations.
   - Top-level section headers.
   - Nested block indentation.
   - Scalar values, lists, quantities, booleans, strings, and dictionaries.
3. Top-level declarations
   - `EXPERIMENT`
   - `VERSION`
4. Section reference
   - `MODEL`
   - `UNITS`
   - `TIME`
   - `INITIAL`
   - `INPUT_OPTIONS`
   - `DYNAMIC_INPUT`
   - `DYNAMIC_STATE_JUMPS`
   - `REGIMENS`
   - `STUDY`
   - `EXECUTION`
   - `OUTPUTS`
   - `DATASETS`
   - `COVARIATES`
   - `POPULATION`
   - `METRICS`
   - `SUMMARIES`
   - `RESIDUAL_ERROR`
   - `OCCASIONS`
   - `IOV`
   - `META`
5. Enumerated values from the typed IR
   - model kinds: `linear`, `nonlinear`, `hybrid`
   - execution engine: `lin`
   - execution modes: `simulation`, `metrics_only`
   - dynamic input kinds: `zero`, `constant`, `piecewise_constant`, `infusion`
   - dose event kinds: `bolus`, `infusion`
   - time grid kinds: `range`, `values`
   - output source kinds: `observable`, `state`
   - dataset source kinds: `output`, `state`, `state_sum`
   - residual error kinds: `none`, `additive`, `proportional`, `combined`,
     `lognormal`
   - IOV distribution and transform: `Normal`, `lognormal`
   - metric kinds: `auc`, `aumc`, `cmax`, `tmax`, `clast`,
     `vss_matrix`, `vz_terminal_matrix`, `cl_matrix`, `clz_matrix`,
     `mrt_matrix`, `cl_moments`, `vss_moments`, `mrt_moments`,
     `vclz_moments`
   - metric source kinds: `dataset`, `model`, `artifact`
   - summary source kinds: `dataset`, `metric`
   - summary statistics: `n`, `mean`, `sd`, `median`, `p05`, `p95`
   - population distributions: `Normal`, `LogNormal`, `Uniform`,
     `Categorical`, `MVNormal`
6. Safe expression reference
   - Supported only for population parameter expressions.
   - Operators: unary `+`, unary `-`, binary `+`, `-`, `*`, `/`, `**`, and
     legacy `^`.
   - Functions: `exp`, `log`, `sqrt`, `min`, `max`, `clip`.
   - No arbitrary Python calls, imports, `eval`, or general expressions in
     other sections.
7. Unsupported/reserved syntax
   - `DISTRIBUTIONS`
   - `MODELICA`
   - callable/free input functions
   - external PKNCA execution
   - external NONMEM execution
   - segmented IOV carryover
   - expression placement outside supported population parameters
8. Validation and lowering notes
   - Static validation.
   - Model-bound validation.
   - Lowered descriptors.
   - Materialized case expansion.

Grammar reconstruction status:

- The appendix can be reconstructed from the current docs, tutorial examples,
  `ir.py`, `parser.py`, and validator tests.
- The implementation does not expose a single formal EBNF grammar file.
- For an exact grammar appendix, a follow-up grammar extraction task is
  recommended before chapter writing. That task should derive section-by-section
  grammar from parser helper functions and lock it against tests.

Known ambiguous areas to resolve before writing Appendix B:

- Exact indentation/block rules and error behavior.
- Exact accepted scalar/list/dictionary quoting forms.
- Exact grammar for dynamic input event blocks and dynamic state jumps.
- Exact compact forms accepted inside `REGIMENS`.
- Exact per-metric option requirements for matrix and moment metrics.
- Exact population distribution parameter forms, especially categorical and
  multivariate declarations.
- Exact syntax for metadata and labels using shell-like splitting.

## 9. Technical sources to cite/use for each section

| Future section | Primary sources |
| --- | --- |
| Motivation and scope | V1.0 phase 1 contracts/examples audit; tutorial examples |
| `.modelspec` relationship | `.github/copilot-instructions.md`; AGENTS declarative source policy; V1.0 phase 1 audit |
| Pipeline | V1.0 phase 1 audit; V0.8/V0.9/V0.9.1 closure audits; `core/scenarios/experiment_specs/` |
| Version policy | V1.0 phase 1b source-version audit |
| Core syntax | tutorial examples; `ir.py`; `parser.py`; `validator.py` |
| Workflow | `scripts/experimentspec_generate.py`; `scripts/experimentspec_py_to_notebook.py`; generated first tutorial runner/notebook |
| Worked example | `01_lti_fixed_dose_datasets.experimentspec`; generated `.py`; generated `.ipynb` |
| Lowering/materialized cases | first generated runner and notebook; `lowering.py`; `cases.py`; `lti_cases.py` |
| Advanced contracts | tutorial examples 02-06; V0.8, V0.9, V0.9.1 closure audits |
| Limitations | V1.0 phase 1b source-version audit; closure audits |
| Appendix A | all six tutorial examples |
| Appendix B | `ir.py`, `parser.py`, `validator.py`, experiment-spec tests |

## 10. Ambiguities or missing contract details

The main narrative can be written safely from the inspected documentation and
golden examples. The grammar/reference appendix needs one additional
implementation-focused extraction pass if it is expected to be exact rather
than descriptive.

Specific ambiguities:

- The accepted `.experimentspec` language is implemented by parser helper
  functions, not by a standalone grammar file.
- Several old audit documents use historical version labels; the future chapter
  should consistently present `VERSION: 1.0` as the V1.0 source style.
- The current LaTeX preamble has no dedicated DSL environment; listing style
  should be chosen conservatively from the existing minted setup.
- `DocSources/` is inside the repository but not necessarily versioned, so the
  future author must not assume chapter sources are tracked by Git.
- The local LaTeX operational prompt is missing, so compilation behavior on this
  machine is not yet validated.

## 11. Risks

- Writing Appendix B without a grammar extraction pass could accidentally
  document unsupported syntax.
- Adding a new LaTeX listing environment would create avoidable preamble churn.
- Treating generated notebooks as normative could blur the distinction between
  source contract and didactic artifact.
- Compiling without the local LaTeX operational prompt may mix environment
  failures with project changes.
- Dynamic export wording must remain precise: generated PKNCA/NONMEM outputs
  are table-shaped artifacts, not external tool execution.
- Residual-error wording must preserve the clean `VALUE` versus observed
  `OBS_VALUE` distinction.
- IOV wording must preserve occasion-as-case semantics and avoid implying
  segmented trajectory carryover.

## 12. Recommended next phase

Recommended V1.0 phase 5C sequence:

1. If `.github/prompts/latex-operational-local.prompt.md` is still missing,
   run/follow the bootstrap prompt and validate the local LaTeX route before
   substantive book writing or compilation.
2. Perform a focused grammar extraction pass for Appendix B if the appendix is
   expected to be exact.
3. Create `DocSources/chapters/11_experimentspec_dsl.tex`.
4. Add the chapter to `DocSources/main.tex`.
5. Use the existing chapter style, minted environments, labels, chapter-local
   appendices, and table conventions.
6. Compile only through the validated local LaTeX route and report LaTeX logs
   without converting environment failures into Python or DSL code changes.
