# PyxCybSim Source-Bundle Repository-Wide Audit

## 1. Scope and goal

This report records the implementation pass that followed the repository-wide
source-bundle audit. The goal was to make `scripts/build_sources_bundles.py`
produce focused, code-oriented bundles for ChatGPT/agent workflows while
preserving PyxCybSim runtime behavior and scientific semantics.

Active source bundles are now intended for implementation, tests, examples,
tooling, and agent workflows. They intentionally do not include:

- `DocSources/**`
- `doc/**`
- `doc/archive/**`

No committed files under `artifacts/sources_bundles/` were regenerated.

## 2. Files inspected

Inspected during this implementation pass:

- `scripts/build_sources_bundles.py`
- `doc/pyxcybsim_sources_bundle_repo_wide_audit.md`
- `core/`
- `core/modules_py/`
- `core/models_py/`
- `core/scenarios/`
- `core/metrics/`
- `core/models_r/`
- `core/models_mo/`
- `core/llm/`
- `experiments/tutorial/`
- `experiments/tests/SpiOMtest1.py`
- `scripts/`
- `tests/`
- `tools/agent/`
- `.github/prompts/`
- `.github/copilot-instructions.md`
- `AGENTS.md`
- `.vscode/tasks.json`
- `pyproject.toml`

## 3. Files changed

Changed files:

- `scripts/build_sources_bundles.py`
- `doc/pyxcybsim_sources_bundle_repo_wide_audit.md`

No runtime modules, model modules, test files, tutorial examples, notebooks,
book sources, archives, or committed generated bundle artifacts were modified.

## 4. Implemented bundle structure

Fresh temporary generation now produces 16 active bundles:

| Bundle | Purpose |
|---|---|
| `01_foundations` | Public API, config, units, and active foundational utilities. |
| `02_model_infrastructure` | LTI/NL/hybrid primitives and model operators. |
| `02_declarative_model_specs` | `.modelspec` sources, parser/IR/validator/lowering/codegen, model-spec generator tooling, and focused model-spec tests. |
| `02_domain_models` | Handwritten and generated Python domain model modules. |
| `03_scenarios_inputs` | Dose events, input options, input compilation, preprocessing, and grouping. |
| `04_declarative_experiment_specs` | Focused `.experimentspec` implementation bundle. |
| `04_declarative_experiment_tutorials` | Active tutorial `.experimentspec` declarations and `.py` runners only. |
| `04_declarative_experiment_tooling` | Experiment-spec runner and notebook-generation scripts. |
| `04_declarative_experiment_tests` | Focused experiment-spec DSL tests. |
| `04_scenarios_execution` | Engines, runners, sweeps, study API, study compilation, and Monte Carlo. |
| `05_datasets_export` | Dataset/export contracts, including PyxCybSim, NONMEM, PKNCA, dynamic-export tests, and exported-dose unit tests. |
| `05_metrics_r` | Metrics and R/PKNCA Python integration, plus focused metrics/R helper tests and active tutorial `calculateNCA.r`. |
| `06_modelica_fmu` | Modelica/FMU Python helpers, FMU tests, and the active OpenModelica script example without generated FMU artifacts. |
| `06_llm` | LLM implementation and focused LLM tests. |
| `07_tests` | Residual broad tests not already captured by focused bundles. |
| `08_agent_tooling` | Agent wrappers, prompts, global instructions, VS Code tasks, validation metadata, and source-bundle tooling. |

The former mixed optional bundle `06_optional_llm_modelica` was removed.
`--include-modelica` and `--include-llm` remain accepted as
backward-compatible no-op flags; the dedicated `06_modelica_fmu` and `06_llm`
bundles are emitted by default so active code is not hidden in
`99_unassigned`.

## 5. Active code removed from `99_unassigned`

The following active paths were classified into focused bundles:

- `core/modules_py/*.py` -> `01_foundations`
- `core/models_py/*.py` model primitives -> `02_model_infrastructure`
- `scripts/modelspec_generate.py` -> `02_declarative_model_specs`
- `tools/agent/generate_model_from_spec.py` -> `02_declarative_model_specs`
- `tests/test_model_spec_*.py` and `tests/test_modelspec_*.py` -> `02_declarative_model_specs`
- `core/scenarios/datasets.py` -> `05_datasets_export`
- `tests/test_pknca_units_resolution.py` -> `05_datasets_export`
- `core/models_mo/*.py` -> `06_modelica_fmu`
- `tests/test_fmu_*.py` -> `06_modelica_fmu`
- `experiments/tests/SpiOMtest1.py` -> `06_modelica_fmu`
- `scripts/example.py` -> `06_modelica_fmu`, as a dependency/example used by `SpiOMtest1.py`
- `core/llm/**/*.py` and `core/llm/tests/*.py` -> `06_llm`
- `tools/agent/*.py`, `tools/agent/README.md`, `.github/prompts/*.prompt.md`,
  `.github/copilot-instructions.md`, `AGENTS.md`, `.vscode/tasks.json`,
  `pyproject.toml`, and `normalize_notebooks.py` -> `08_agent_tooling`

Fresh default generation no longer emits `99_unassigned`.

## 6. Exclusions added

The default exclusion policy was expanded before adding broader per-bundle
suffix coverage. New or reinforced exclusions include:

- `DocSources/**`
- `doc/**`
- `doc/archive/**`
- `experiments/archive/**`
- `artifacts/**`
- `notes/agent-runs/**`
- `.aider*`
- `.codex/**`
- `.agents/**`
- `.virtual_documents/**`
- `experiments/**/results/**`
- `core/models_mo/models/fmu/**`
- `*.ipynb`
- `*.pdf`
- `*.png`
- `*.jpg`
- `*.jpeg`
- `*.svg`
- `*.xlsx`
- `*.fmu`
- `DocSources/_minted*/**`

Existing cache/build exclusions remain in place, including `__pycache__/`,
`.pytest_cache/`, `.ruff_cache/`, `.mypy_cache/`, `.ipynb_checkpoints/`,
`.pytest_tmp/`, `.git/`, virtual environments, build/dist directories, and
egg-info directories.

## 7. Manifest and index observations

Temporary default generation:

- Output directory:
  `C:\Users\Public\Documents\Wondershare\CreatorTemp\pyxcybsim_bundle_impl_default_20260614`
- Bundle count: 16
- `99_unassigned`: not emitted
- `doc/**`: absent
- `DocSources/**`: absent
- archives/caches/notebooks/FMUs/binaries/results: absent

Temporary generation with `--include-modelica --include-llm`:

- Output directory:
  `C:\Users\Public\Documents\Wondershare\CreatorTemp\pyxcybsim_bundle_impl_optional_20260614`
- Bundle count: 16
- Manifest bundle names and counts matched the default generation
- This confirms the legacy optional flags do not reintroduce mixed optional
  bundles or alter active coverage.

Fresh default manifest counts:

| Bundle | Files |
|---|---:|
| `01_foundations` | 8 |
| `02_model_infrastructure` | 7 |
| `02_declarative_model_specs` | 37 |
| `02_domain_models` | 11 |
| `03_scenarios_inputs` | 5 |
| `04_declarative_experiment_specs` | 17 |
| `04_declarative_experiment_tutorials` | 12 |
| `04_declarative_experiment_tooling` | 2 |
| `04_declarative_experiment_tests` | 21 |
| `04_scenarios_execution` | 10 |
| `05_datasets_export` | 5 |
| `05_metrics_r` | 15 |
| `06_modelica_fmu` | 7 |
| `06_llm` | 13 |
| `07_tests` | 17 |
| `08_agent_tooling` | 61 |

## 8. Duplication policy

The script now supports a narrow `BundleSpec.allow_duplicates` flag for
cross-cutting contract surfaces. It is used for `05_datasets_export` so agents
can load dataset/export contracts without loading the full experiment-spec
implementation or broad test bundles.

Duplicated intentionally in `05_datasets_export`:

- `core/scenarios/experiment_specs/datasets.py`
- `tests/test_experiment_spec_datasets.py`
- `tests/test_experiment_spec_dynamic_exports.py`

The main experiment-spec implementation and test bundles remain complete.

## 9. Remaining `99_unassigned` items

None in fresh default temporary generation with the default source suffixes:

- `.py`
- `.modelspec`
- `.experimentspec`

Future active source additions that match these suffixes should cause
`99_unassigned` to reappear as a guardrail.

## 10. Validation

Commands executed from the repository root:

| Command | Exit code | Outcome |
|---|---:|---|
| `conda run --no-capture-output -n om_env python -m py_compile scripts/build_sources_bundles.py` | 0 | Passed before temporary generation. |
| `conda run --no-capture-output -n om_env python -m ruff check scripts/build_sources_bundles.py` | 0 | Passed before temporary generation. |
| `conda run --no-capture-output -n om_env python scripts/build_sources_bundles.py --output-dir C:\Users\Public\Documents\Wondershare\CreatorTemp\pyxcybsim_bundle_impl_default_20260614` | 0 | Generated 16 temporary bundles for inspection. |
| `conda run --no-capture-output -n om_env python scripts/build_sources_bundles.py --output-dir C:\Users\Public\Documents\Wondershare\CreatorTemp\pyxcybsim_bundle_impl_optional_20260614 --include-modelica --include-llm` | 0 | Generated 16 temporary bundles; counts matched default generation. |
| `conda run --no-capture-output -n om_env python -m ruff format --check scripts/build_sources_bundles.py` | Nonzero outcome reported by Ruff | Formatter reported that `scripts/build_sources_bundles.py` would be reformatted. |
| `conda run --no-capture-output -n om_env python -m ruff format scripts/build_sources_bundles.py` | 0 | Applied project formatting to the tooling script. |
| `conda run --no-capture-output -n om_env python -m py_compile scripts/build_sources_bundles.py` | 0 | Final syntax check passed after formatting. |
| `conda run --no-capture-output -n om_env python -m ruff check scripts/build_sources_bundles.py` | 0 | Final Ruff lint passed. |
| `conda run --no-capture-output -n om_env python -m ruff format --check scripts/build_sources_bundles.py` | 0 | Final Ruff format check passed. |
| `git diff --check` | 0 | No whitespace errors reported. |
| `git status --short` | 0 | Reported `M scripts/build_sources_bundles.py`, `?? doc/pyxcybsim_sources_bundle_repo_wide_audit.md`, and pre-existing `?? doc/pyxcybsim_sources_bundle_v1_0_audit.md`. |

Temporary output cleanup:

- Deleted
  `C:\Users\Public\Documents\Wondershare\CreatorTemp\pyxcybsim_bundle_impl_default_20260614`
- Deleted
  `C:\Users\Public\Documents\Wondershare\CreatorTemp\pyxcybsim_bundle_impl_optional_20260614`
