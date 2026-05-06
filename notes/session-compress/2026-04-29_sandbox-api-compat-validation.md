# Session Note: Sandbox API Compatibility Validation

## Files Changed

- `core/scenarios/engines/simulation_manager_nl.py`
  - Added uniform `return_mats` API compatibility for non-linear runs.
  - Added `mats=None` to `SimResultNL`, since non-linear systems do not expose linear matrix realizations.
- `core/scenarios/runners.py`
  - Propagated `return_mats` through runner paths consistently.
- `core/scenarios/engines/simulation_manager_split.py`
  - Converted quantity-valued uniform `dt` to solver-time float in segmented split state-jump execution.

## Validation

- `tests/test_return_mats_regression.py` passed.
- Focused split unit regression passed:
  - `tests/test_units_cross_layers.py::test_split_manager_converts_state_jumps_and_outputs_requested_unit`
- Sandbox suite passed:
  - `107 passed, 1 skipped, 5 deselected`

## Environment Caveat

- `conda run -n om_env ...` failed in this shell because the environment was not discoverable through `conda run`.
- `conda activate om_env; python -m pytest ...` worked and used the expected `om_env` interpreter.
- Final broad validation required filesystem permission approval because pytest hit `.pytest_tmp` permission issues during temp-directory cleanup/access.

## Next Step

- Review the diff.
- Commit if acceptable.
