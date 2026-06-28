# V1.0 Phase 5I Audit - Strict Source Version and Documentation Cleanup

## 1. Scope and strict policy decision

This audit prepares the repository for the strict V1.0 source-version policy:

```text
VERSION: 1.0
```

is to become the only active accepted `.experimentspec` source version. Older
source literals (`0.1`, `0.1.1`, `0.2`, `0.3`, and `0.4`) should no longer be
part of the active parser/validator contract after the implementation phase.

This phase did not change parser, validator, lowering, execution, tests,
examples, notebooks, book sources, or runtime behavior. It only records the
required changes for later phases.

Searches used during the audit included:

```text
0.1
0.1.1
0.2
0.3
0.4
1.0
SUPPORTED
VERSION
version
requires .experimentspec version
pyxcybsim_experimentspec
ExperimentSpec_Architecture_doc
EXPERIMENTSPEC_V0_1_IMPLEMENTATION_PLAN
VERSION: 0.
V0.1
V0.2
V0.3
V0.4
V0.5
V0.6
V0.7
V0.8
V0.9
V0.9.1
```

## 2. Source-version handling in code

### `core/scenarios/experiment_specs/parser.py`

The parser does not define the global accepted source-version set. It does
syntactically require a `VERSION:` line and then applies section-level feature
gates before IR construction.

Version-related definitions:

```python
_POPULATION_VERSIONS = {"0.2", "0.3", "0.4", "1.0"}
_METRICS_VERSIONS = {"0.3", "0.4", "1.0"}
_FULL_CONTRACT_VERSIONS = {"0.4", "1.0"}
```

Feature-gated sections:

- `COVARIATES` and `POPULATION` require `_POPULATION_VERSIONS`.
- `METRICS` requires `_METRICS_VERSIONS`.
- `SUMMARIES`, `DYNAMIC_INPUT`, `DYNAMIC_STATE_JUMPS`, `RESIDUAL_ERROR`,
  `OCCASIONS`, and `IOV` require `_FULL_CONTRACT_VERSIONS`.

Other version-facing text:

- The `parse_experiment_spec` docstring still describes parsing "controlled
  v0.1" sources.
- `_RESERVED_SECTIONS` still mentions future/development labels such as
  `v0.2` and `v0.5`.
- Several diagnostics mention `v0.1` wording for engine and dataset limitations.

Strict-policy impact:

- Parser section-gate sets can become `{"1.0"}` or, preferably, the gates can
  be removed where every accepted source is now `1.0`.
- Diagnostics should stop presenting old versions as selectable active
  contracts.
- The parser remains one of the files that must change in phase 5J, but the
  accepted-version rejection itself is in the validator.

### `core/scenarios/experiment_specs/validator.py`

The validator is the primary location where accepted source-version literals are
defined.

Version definitions:

```python
_SUPPORTED_VERSIONS = {"0.1", "0.1.1", "0.2", "0.3", "0.4", "1.0"}
_ABSOLUTE_DOSE_VERSIONS = {"0.1.1", "0.2", "0.3", "0.4", "1.0"}
_POPULATION_VERSIONS = {"0.2", "0.3", "0.4", "1.0"}
_METRICS_VERSIONS = {"0.3", "0.4", "1.0"}
_FULL_CONTRACT_VERSIONS = {"0.4", "1.0"}
```

Important gates and diagnostics:

- `_validate_top_level` rejects unsupported versions and currently reports
  `0.1, 0.1.1, 0.2, 0.3, 0.4, or 1.0`.
- Model-kind validation for nonlinear/hybrid models reports `VERSION: 0.4 or
  1.0`.
- Dynamic input, dynamic state jumps, residual error, occasions, IOV, summaries,
  population, absolute dose grids, and metrics have version gates and old-version
  diagnostic wording.
- Many messages still say `v0.1` for unsupported modes, dataset forms, and
  transitional limitations.

Strict-policy impact:

- `_SUPPORTED_VERSIONS` should become `{"1.0"}`.
- Feature-gate constants should either become `{"1.0"}` or be removed if they
  no longer express a meaningful distinction.
- Tests asserting old-version feature gates should be rewritten as strict
  source-version rejection tests or converted to `VERSION: 1.0`.
- Error messages should no longer imply that older versions are valid active
  choices.

### `core/scenarios/experiment_specs/ir.py`

The IR stores the version as a string field:

```python
version: str
```

No accepted-version contract is defined here.

Strict-policy impact:

- No semantic change is expected in `ir.py`.
- Optional documentation comments can be adjusted only if they imply old active
  source contracts.

### `core/scenarios/experiment_specs/model_binding.py`

Model binding has its own full-contract gate:

```python
_FULL_CONTRACT_VERSIONS = {"0.4", "1.0"}
```

It rejects nonlinear/hybrid model kinds unless the spec version is in that set,
with diagnostics that currently mention `VERSION: 0.4 or 1.0`.

Strict-policy impact:

- This constant should become `{"1.0"}` or the gate should be simplified because
  only `1.0` will reach model-bound validation.
- Diagnostics should be updated to the strict source-version policy.

### `core/scenarios/experiment_specs/lowering.py`

Lowering has an absolute-dose gate:

```python
_ABSOLUTE_DOSE_VERSIONS = {"0.1.1", "0.2", "0.3", "0.4", "1.0"}
```

The absolute-dose lowering diagnostic reports the old accepted list. Other
comments and diagnostics refer to historical `v0.1` and `v0.3` phases.

Strict-policy impact:

- The gate should become `{"1.0"}` or be removed if the validator guarantees the
  strict policy before lowering.
- Diagnostics should not present old versions as active contracts.
- Provenance can still record `experiment_version`; that remains useful.

### `core/scenarios/experiment_specs/execution.py`

No accepted-version set is defined in execution. There are historical phase
messages and comments referring to `v0.1`, `v0.3`, and `v0.4`.

Strict-policy impact:

- Runtime behavior should not need a semantic change.
- Any user-facing old-version wording should be cleaned up only if it can be
  done without changing execution semantics.

## 3. Tests requiring update

The tests contain both old-version fixtures and explicit compatibility/feature
gate assertions. The strict phase should distinguish tests that should be
converted to `VERSION: 1.0` from tests that should be deleted or rewritten to
assert rejection of old source literals.

### Old-version usage by file

| Test file | Old-version usage | Classification and phase 5J action |
|---|---:|---|
| `tests/test_experiment_spec_datasets.py` | `0.1` fixture | Convert embedded fixture to `VERSION: 1.0` unless it intentionally checks old rejection. |
| `tests/test_experiment_spec_dose_grid.py` | `0.1`, `0.1.1` fixtures and gate test | Convert normal fixtures to `1.0`; rewrite/delete `test_absolute_assignment_requires_v0_1_1_version`. |
| `tests/test_experiment_spec_execution.py` | `0.1`, `0.4` fixtures | Convert execution fixtures to `1.0`; keep behavior assertions. |
| `tests/test_experiment_spec_iov_execution.py` | `0.4`, `1.0` fixtures | Convert `0.4` IOV fixtures to `1.0`; keep `1.0` tutorial-oriented checks. |
| `tests/test_experiment_spec_iov_lti_execution.py` | `0.4` fixtures | Convert IOV/LTI fixtures to `1.0`. |
| `tests/test_experiment_spec_lowering.py` | `0.1`, `0.4` fixtures | Convert baseline and dynamic lowering fixtures to `1.0`; adjust old diagnostics. |
| `tests/test_experiment_spec_metrics.py` | `0.3` fixtures and feature-gate test | Convert metric fixtures to `1.0`; rewrite/delete pre-v0.3 metrics gate tests. |
| `tests/test_experiment_spec_model_binding.py` | `0.1`, `0.4` fixtures | Convert fixtures to `1.0`; update nonlinear/hybrid version-gate expectations. |
| `tests/test_experiment_spec_nonlinear_hybrid.py` | `0.3`, `0.4` fixtures and gate test | Convert normal fixtures to `1.0`; rewrite `.replace("VERSION: 0.4", "VERSION: 0.3")` gate test as strict old-version rejection or unsupported-model test. |
| `tests/test_experiment_spec_parser.py` | `0.1`, `0.3`, `0.4`, `1.0` fixtures | Convert parser success fixtures to `1.0`; keep only targeted old-version rejection tests. |
| `tests/test_experiment_spec_population.py` | `0.2` fixtures and feature-gate tests | Convert population fixtures to `1.0`; rewrite/delete pre-v0.2 population gate tests. |
| `tests/test_experiment_spec_population_materialization.py` | `0.2` fixture | Convert to `1.0`. |
| `tests/test_experiment_spec_population_execution.py` | direct legacy example path | Stop depending on `experiments/experiment_specs/tests/two_comp_depot_v0_2_population.experimentspec`; use an inline `1.0` fixture or a tutorial example if the semantics match. |
| `tests/test_experiment_spec_validator.py` | `0.1`, `0.3`, `0.4`, `1.0` fixtures and accepted-version test | Change accepted-version test to only `1.0`; convert normal fixtures; add explicit rejection coverage for old literals. |
| `tests/test_experimentspec_tutorial_examples.py` | `1.0` tutorial examples | Should remain active; no old-version conversion required. |

### Tests to preserve as strict-policy guards

Phase 5J should add or retain focused tests that:

- accept `VERSION: 1.0`;
- reject `VERSION: 0.1`;
- reject `VERSION: 0.1.1`;
- reject `VERSION: 0.2`;
- reject `VERSION: 0.3`;
- reject `VERSION: 0.4`;
- report a clear diagnostic such as "Unsupported VERSION" with expected
  `1.0`.

## 4. Active tutorial examples and legacy examples

### Active tutorial examples

All six tutorial examples are already V1.0 and should remain active:

| File | Version | Recommendation |
|---|---:|---|
| `experiments/tutorial/specchap/01_lti_fixed_dose_datasets.experimentspec` | `1.0` | Keep active. |
| `experiments/tutorial/specchap/02_lti_population_iov_summary.experimentspec` | `1.0` | Keep active. |
| `experiments/tutorial/specchap/03_dynamic_nonlinear_baseline.experimentspec` | `1.0` | Keep active. |
| `experiments/tutorial/specchap/04_dynamic_population_residual_summary.experimentspec` | `1.0` | Keep active. |
| `experiments/tutorial/specchap/05_dynamic_exports_pknca_nonmem.experimentspec` | `1.0` | Keep active. |
| `experiments/tutorial/specchap/06_safe_population_expressions.experimentspec` | `1.0` | Keep active. |

### Legacy examples under `experiments/experiment_specs/`

The legacy example folder is tracked and contains only older development source
versions:

| File | Version | Recommendation |
|---|---:|---|
| `experiments/experiment_specs/tests/two_comp_depot_v0_1_smoke.experimentspec` | `0.1` | Archive or delete after tests no longer reference it. |
| `experiments/experiment_specs/tests/two_comp_depot_v0_1_1_absolute_dose_grid.experimentspec` | `0.1.1` | Archive or delete after dose-grid tests are converted. |
| `experiments/experiment_specs/tests/two_comp_depot_v0_2_population.experimentspec` | `0.2` | Archive or delete after `test_experiment_spec_population_execution.py` is converted. |
| `experiments/experiment_specs/tests/two_comp_depot_v0_3_dataset_metrics.experimentspec` | `0.3` | Archive or delete after metric fixtures are converted. |
| `experiments/experiment_specs/tests/two_comp_depot_v0_3_matrix_metrics.experimentspec` | `0.3` | Archive or delete after metric fixtures are converted. |
| `experiments/experiment_specs/tests/two_comp_depot_v0_3_matrix_only_metrics.experimentspec` | `0.3` | Archive or delete after metric fixtures are converted. |
| `experiments/experiment_specs/tests/two_comp_depot_v0_3_moment_metrics.experimentspec` | `0.3` | Archive or delete after metric fixtures are converted. |
| `experiments/experiment_specs/tests/two_comp_depot_v0_3_vclz_moments.experimentspec` | `0.3` | Archive or delete after metric fixtures are converted. |
| `experiments/experiment_specs/tests/simple_tmdd_nonlinear_v0_4_dataset.experimentspec` | `0.4` | Archive or delete after dynamic/nonlinear tests are converted. |
| `experiments/experiment_specs/tests/simple_tmdd_nonlinear_v0_4_execution.experimentspec` | `0.4` | Archive or delete after dynamic/nonlinear tests are converted. |
| `experiments/experiment_specs/tests/straube_hybrid_v0_4_declaration.experimentspec` | `0.4` | Archive or delete after hybrid tests are converted. |
| `experiments/experiment_specs/tests/straube_hybrid_v0_4_execution.experimentspec` | `0.4` | Archive or delete after hybrid tests are converted. |
| `experiments/experiment_specs/tests/straube_hybrid_v0_4_dataset.experimentspec` | `0.4` | Archive or delete after hybrid dataset tests are converted. |

Current active references to `experiments/experiment_specs/`:

- `tests/test_experiment_spec_population_execution.py` directly reads
  `experiments/experiment_specs/tests/two_comp_depot_v0_2_population.experimentspec`.
- Development documentation and repository tree snapshots refer to the folder.

Recommended archive destination for phase 5K:

```text
experiments/archive/experiment_specs_legacy/
```

If the project prefers deletion over archival, phase 5K should first ensure that
all tests and public documentation reference only `experiments/tutorial/`.

## 5. Documentation references to old versions

### Book chapter

`DocSources/chapters/11_experimentspec_dsl.tex` still presents old source
versions as accepted active compatibility literals.

Required phase 5J book edits:

- Replace the main text statement that earlier source versions remain accepted
  for compatibility.
- Replace the Appendix B accepted-version list with only `1.0`.
- Reword any remaining `0.1` through `0.4` source-literal discussion as
  historical implementation context only, or remove it entirely if the chapter
  should avoid historical versioning.

Recommended wording:

```text
For the V1.0 book and tutorial contract, `VERSION: 1.0` is the only active
accepted `.experimentspec` source version. Earlier development literals were
milestone contracts and are not part of the stable source language.
```

The chapter can still mention V0.5 through V0.9.1 as internal development
milestones only if that wording is explicitly non-contractual.

### `DocSources/main.tex`

No old-version source-contract wording was identified in `DocSources/main.tex`.

### `doc/`

The `doc/` folder contains several historical audit, design, and implementation
planning files that refer to old version literals as active or compatible. These
documents are now superseded by the V1.0 book chapter, Appendix A/B, tutorial
examples, tests, and the phase 5E grammar extraction audit.

Some files remain useful as historical implementation rationale, but they should
not remain beside public-facing current documentation without an archive marker
or cleanup decision.

## 6. Candidate `doc/` files for removal/archive

| Path | Git status | Summary | Superseded by | Recommended action |
|---|---|---|---|---|
| `doc/ExperimentSpec_Architecture_doc.md` | tracked | Early architecture and workflow documentation; references old active examples. | Book chapter architecture/pipeline sections and Appendix B. | Archive or delete. Archive if historical design rationale is desired. |
| `doc/EXPERIMENTSPEC_V0_1_IMPLEMENTATION_PLAN.md` | tracked | Initial V0.1 implementation plan. | V1.0 implementation, tests, and book chapter. | Delete or archive as historical planning. |
| `doc/pyxcybsim_experimentspec_v0_1_to_v0_4_report.md` | tracked | Development report covering V0.1 through V0.4. | Appendix B and current tests. | Archive. |
| `doc/pyxcybsim_experimentspec_v0_1_to_v0_8_current_report.md` | tracked | Older "current" report that predates V1.0. | Book chapter and phase 5E audit. | Archive or delete. |
| `doc/pyxcybsim_experimentspec_v0_8_closure_audit.md` | tracked | V0.8 closure audit. | Book chapter advanced-contract overview and Appendix B. | Archive. |
| `doc/pyxcybsim_experimentspec_v0_8_phase9_iov_occasion_as_case_design_audit.md` | tracked | IOV occasion-as-case design audit. | Appendix B IOV reference and tests. | Archive. |
| `doc/pyxcybsim_experimentspec_v0_8_phase11_lti_iov_bridge_audit.md` | tracked | LTI/IOV bridge audit. | Appendix B IOV and LTI references. | Archive. |
| `doc/pyxcybsim_experimentspec_v0_9_phase1_dynamic_pknca_nonmem_export_audit.md` | tracked | Dynamic PKNCA/NONMEM export audit. | Appendix B dataset/export reference. | Archive. |
| `doc/pyxcybsim_experimentspec_v0_9_closure_audit.md` | tracked | V0.9 closure audit. | Book chapter and Appendix B. | Archive. |
| `doc/pyxcybsim_experimentspec_v0_9_1_phase1_safe_algebraic_expressions_audit.md` | tracked | Safe population expression audit. | Appendix B expression reference and tests. | Archive. |
| `doc/pyxcybsim_experimentspec_v0_9_1_closure_audit.md` | tracked | V0.9.1 closure audit. | Book chapter and Appendix B. | Archive. |
| `doc/pyxcybsim_experimentspec_v1_0_phase1_contracts_and_examples_audit.md` | tracked | V1.0 contract/examples audit, but still records old accepted versions. | Book chapter, tutorial examples, and this phase 5I audit. | Archive after phase 5J updates or consolidate unique notes into final handoff. |
| `doc/pyxcybsim_experimentspec_v1_0_phase1b_source_version_audit.md` | tracked | Earlier source-version audit recommending compatibility. | Superseded by strict policy decision. | Archive after phase 5J. |
| `doc/pyxcybsim_experimentspec_v1_0_phase5b_chapter_plan.md` | untracked | Chapter writing plan accepted in prior work. | Implemented chapter. | Archive with phase notes or keep until final handoff; do not treat as public current spec. |
| `doc/pyxcybsim_experimentspec_v1_0_phase5e_grammar_extraction_audit.md` | untracked | Grammar extraction audit used for Appendix B. | Appendix B, but useful as source trace. | Keep until phase 5K decision; archive rather than delete if traceability matters. |

Recommended archive destination for obsolete development documentation:

```text
doc/archive/experimentspec_dev_notes/
```

If the repository prefers a leaner `doc/`, phase 5K can delete fully superseded
planning docs and archive only the design audits that contain rationale not
captured in tests or the book.

## 7. Recommended phase 5J changes

Phase 5J should enforce the strict source-version policy in code, tests, and the
book chapter without moving/deleting legacy artifacts yet.

Likely code changes:

- `core/scenarios/experiment_specs/validator.py`
  - Set `_SUPPORTED_VERSIONS = {"1.0"}`.
  - Simplify or update `_ABSOLUTE_DOSE_VERSIONS`, `_POPULATION_VERSIONS`,
    `_METRICS_VERSIONS`, and `_FULL_CONTRACT_VERSIONS`.
  - Update diagnostics to say only `1.0` is accepted.
  - Keep semantic validation behavior unchanged for accepted V1.0 specs.
- `core/scenarios/experiment_specs/parser.py`
  - Simplify section feature gates or align them to strict `1.0`.
  - Update parser docstrings and diagnostic wording that still says `v0.1`,
    `v0.2`, `v0.3`, `v0.4`, or future milestones as active source contracts.
- `core/scenarios/experiment_specs/model_binding.py`
  - Align `_FULL_CONTRACT_VERSIONS` with strict `1.0`, or remove the gate if
    validator rejection makes it redundant.
  - Update nonlinear/hybrid version diagnostics.
- `core/scenarios/experiment_specs/lowering.py`
  - Align `_ABSOLUTE_DOSE_VERSIONS` with strict `1.0`, or remove the gate if
    validator rejection makes it redundant.
  - Update old accepted-version diagnostics.
- `core/scenarios/experiment_specs/ir.py`
  - No required semantic change expected.
- `core/scenarios/experiment_specs/execution.py`
  - No required semantic change expected. Update only user-facing stale wording
    if tests expose it.

Likely test changes:

- Convert embedded old-version fixtures to `VERSION: 1.0`.
- Replace old feature-gate tests with strict old-version rejection tests.
- Update expected diagnostics.
- Stop direct test dependency on `experiments/experiment_specs/`.
- Keep tutorial example tests as active V1.0 regression coverage.

Likely book changes:

- `DocSources/chapters/11_experimentspec_dsl.tex`
  - Present only `VERSION: 1.0` as accepted.
  - Reword old version references as historical, or remove them.
  - Keep Appendix B grammar/reference otherwise unchanged unless the strict
    wording requires small consistency edits.

Suggested focused validation for phase 5J:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_parser.py tests/test_experiment_spec_validator.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_datasets.py tests/test_experiment_spec_metrics.py tests/test_experiment_spec_population.py tests/test_experiment_spec_population_execution.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_execution.py tests/test_experiment_spec_lowering.py tests/test_experiment_spec_model_binding.py tests/test_experiment_spec_nonlinear_hybrid.py tests/test_experiment_spec_iov_execution.py tests/test_experiment_spec_iov_lti_execution.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experimentspec_tutorial_examples.py
```

## 8. Recommended phase 5K archive/deletion plan

Phase 5K should happen only after phase 5J has removed active code/test
dependencies on old source literals and the legacy examples folder.

Recommended order:

1. Confirm no tests, scripts, or public docs reference
   `experiments/experiment_specs/`.
2. Move tracked legacy examples from:

   ```text
   experiments/experiment_specs/
   ```

   to:

   ```text
   experiments/archive/experiment_specs_legacy/
   ```

   preserving the `tests/` subfolder if archival is chosen.
3. Alternatively delete `experiments/experiment_specs/` if the user confirms no
   historical examples should remain in the repository.
4. Archive obsolete development documentation to:

   ```text
   doc/archive/experimentspec_dev_notes/
   ```

   or delete the files whose planning content is fully superseded.
5. Update any remaining references in public docs from old development docs to
   the book chapter and tutorial examples.
6. Re-run search for `VERSION: 0.`, `experiments/experiment_specs`, and obsolete
   doc filenames.

Recommended files to archive/delete in phase 5K:

- `experiments/experiment_specs/`
- `doc/ExperimentSpec_Architecture_doc.md`
- `doc/EXPERIMENTSPEC_V0_1_IMPLEMENTATION_PLAN.md`
- `doc/pyxcybsim_experimentspec_v0_*.md`
- `doc/pyxcybsim_experimentspec_v1_0_phase1_contracts_and_examples_audit.md`
- `doc/pyxcybsim_experimentspec_v1_0_phase1b_source_version_audit.md`

Files from previous planning phases that are untracked should be explicitly
decided before cleanup:

- `doc/pyxcybsim_experimentspec_v1_0_phase5b_chapter_plan.md`
- `doc/pyxcybsim_experimentspec_v1_0_phase5e_grammar_extraction_audit.md`

## 9. Risks

- Old source-version fixtures are spread across many tests. A mechanical
  replacement to `VERSION: 1.0` could accidentally erase important negative
  coverage. Phase 5J should preserve focused rejection tests for all old
  literals.
- Parser, validator, model binding, and lowering each contain their own
  version-gate constants. Updating only `_SUPPORTED_VERSIONS` would enforce the
  policy at the top level, but stale diagnostics and redundant gates would
  remain confusing.
- `tests/test_experiment_spec_population_execution.py` currently depends on a
  legacy `.experimentspec` file. Archiving `experiments/experiment_specs/`
  before converting this test would break validation.
- The book chapter currently documents old versions as accepted. If code changes
  first and book wording is not updated in the same phase, the public contract
  will be inconsistent.
- Some `doc/` files are tracked historical records. Deleting them removes
  traceability; archiving keeps history but requires clear labeling so they are
  not mistaken for current public documentation.

## 10. Validation

Validation required for this audit phase:

```powershell
git diff --check
git status --short
```

This audit intentionally did not run tests, compile the book, move files, delete
files, or modify runtime behavior.
