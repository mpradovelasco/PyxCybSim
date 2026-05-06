Date: 2026-05-05
Area: metrics, module
Topic: metrics-pknca-bioavailability

Objective:
Extend moment-based NCA functions with explicit bioavailability support and move
notebook-local PKNCA helper logic into reusable library functions with full test coverage.

State:
- Done:
  - `_validate_bioavailability(F, name)` helper inserted in `core/metrics/moments.py`
  - `_moment_metric_sensitivity` accepts `**extra_kwargs` forwarded to all metric_func calls
  - `CL_moments`: added `bioavailability: Any = 1.0`; formula is now `CL = (F * dose) / AUC_inf`
  - `Vss_moments`: added `bioavailability: Any = 1.0`; forwarded to `CL_moments` and sensitivity
  - `VCLz_moments`: added `bioavailability_iv: Any = 1.0` (IV CL path); internal `bioavailability`
    renamed to `bioavailability_ev_float` (flip-flop depot correction only); both fields reported
    in `info` dict (`bioavailability_ev`, `bioavailability_iv`)
  - 9 pure-Python PKNCA helpers appended at end of `core/models_r/pknca_wrapper.py`:
    `PKNCARawColumns`, `PKNCAMetricPick`, `infer_pknca_raw_columns`, `is_pknca_nonexcluded`,
    `pick_pknca_metric`, `group_pknca_raw_by_id`, `single_dose_interval_metrics`,
    `validate_pknca_table_alignment`, `build_route_pknca_tables_from_canonical`
  - `core/models_r/__init__.py`: all new symbols added to import block and `__all__`
  - `tests/test_moments_extended.py`: 10 new `@pytest.mark.sandbox` bioavailability tests appended
  - `tests/test_pknca_helpers.py`: new file, 27 `@pytest.mark.sandbox` tests
- Validated:
  - `conda run -n om_env python -c "from core.metrics.moments import ..."` → ALL IMPORTS OK
  - `pytest tests/test_moments_extended.py -m sandbox` → 17 passed
  - `pytest tests/test_pknca_helpers.py -m sandbox` → 27 passed
  - Combined run: 44/44 passed, 0 failed, 0 errors
- Pending:
  - None (session complete)

Issues:
- Remaining errors: none
- Fragile components:
  - Tests using `tail=False` with 24h horizon were ~0.8% off for slow-eliminating monoexponential
    profiles; fixed by switching to `tail=True` (default) or extending horizon to 48h.
  - `is` identity comparison with `np.False_` fails; use `not mask.iloc[n]` or `== False` instead.
- Missing information: none

Decisions:
- Bioavailability split in VCLz_moments: `bioavailability` (EV, flip-flop) and `bioavailability_iv`
  (IV CL) are kept as separate parameters. They represent fundamentally different quantities and
  must not be conflated even when both default to 1.0.
- `_validate_bioavailability` enforces F > 0 (strict). The pre-existing EV bioavailability check
  in VCLz_moments is kept as >= 0 (allows F=0 for EV depot when depot correction is skipped);
  only the IV bioavailability uses the strict validator.
- PKNCA helpers appended at module end (after PKNCAWrapper class) under a section comment.
  `import math as _math` is placed locally in that section (math not imported at module top).
- All new PKNCA helpers are pure-Python (no R dependency); safe to test with `sandbox` marker.
- `PKNCARawColumns` and `PKNCAMetricPick` are frozen dataclasses with `slots=True`.
- `infer_pknca_raw_columns` uses first-found alias matching; does not raise on missing columns.
- `build_route_pknca_tables_from_canonical` renames output columns to canonical
  `["subject","time","conc"]` / `["subject","time","dose"]` regardless of input names.

Files:
- core/metrics/moments.py (modified: _validate_bioavailability, _moment_metric_sensitivity,
  CL_moments, Vss_moments, VCLz_moments)
- core/models_r/pknca_wrapper.py (modified: appended PKNCA helpers section)
- core/models_r/__init__.py (modified: imports and __all__)
- tests/test_moments_extended.py (modified: 10 tests appended)
- tests/test_pknca_helpers.py (created: 27 tests)

Module-task notes:

  moments.py
  - Layer: metrics
  - Responsibility: NCA moment-based PK parameter estimation (CL, Vss, Vz)
  - Non-responsibilities: orchestration, dose event preprocessing, R integration
  - Public API changed:
    - CL_moments: +bioavailability kwarg (default 1.0, backward compatible)
    - Vss_moments: +bioavailability kwarg (default 1.0, backward compatible)
    - VCLz_moments: +bioavailability_iv kwarg (default 1.0, backward compatible);
      info dict gains bioavailability_ev and bioavailability_iv keys
    - _moment_metric_sensitivity: +**extra_kwargs (internal, forwarded to metric_func)
    - _validate_bioavailability: new internal helper
  - Unit contracts: _F is a plain float so pint units on dose_eff are preserved in CL computation
  - Tests: 17 sandbox tests pass

  pknca_wrapper.py (helpers section)
  - Layer: integration (pure-Python portion; R-dependent PKNCAWrapper unchanged)
  - Responsibility: column inference, metric extraction, table alignment, route splitting,
    interval spec construction from Python
  - Non-responsibilities: R NCA computation, RPy2 sessions, PKNCA result parsing
  - Dependencies: pandas, core.models_r.pknca_wrapper (IntervalSpec,
    DEFAULT_INTERVAL_METRICS_*, ConcentrationColumns, DoseColumns)
  - Tests: 27 sandbox tests pass

Validation:
- conda run -n om_env python -c "from core.metrics.moments import CL_moments, Vss_moments, VCLz_moments; import inspect; assert 'bioavailability' in inspect.signature(CL_moments).parameters; assert 'bioavailability_iv' in inspect.signature(VCLz_moments).parameters; from core.models_r.pknca_wrapper import infer_pknca_raw_columns, single_dose_interval_metrics, PKNCARawColumns; print('OK')"
- conda run -n om_env python -m pytest tests/test_moments_extended.py tests/test_pknca_helpers.py -m sandbox --tb=short -q --basetemp=.pytest_tmp

Constraints:
- conda env: om_env (use `conda run -n om_env` in non-interactive shells)
- run pytest from repo root only
- pint units: F must remain a plain float when applied to pint-unit quantities
- backward compatibility: all new parameters default to 1.0; no callers require changes
- do not merge orchestration concerns into moments.py or pknca_wrapper.py

Next step:
- Run the broader sandbox regression suite to confirm no regressions in adjacent modules:
  conda run -n om_env python -m pytest -m "sandbox and not slow" --tb=short -q --basetemp=.pytest_tmp -x
