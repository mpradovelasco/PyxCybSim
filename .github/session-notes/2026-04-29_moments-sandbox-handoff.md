# Session Handoff: Moments Extension And Sandbox Triage

## Task Goal

Extend `core/metrics/moments.py` with moment-based PK metrics:

- `CL_moments()`
- `Vss_moments()`
- `VCLz_moments()`

Then validate with the repository sandbox pytest suite and fix minimal compatibility issues encountered while walking the suite forward.

## Files Modified

- `core/metrics/moments.py`
  - Added `CL_moments`, `Vss_moments`, `VCLz_moments`, terminal slope helpers, and sensitivity helpers.
  - Reconciled `VCLz_moments` with `CybSimPKMetrics.md` equations `{e:VzDepotInside}` and `{e:dep2plasmaratio}`.
- `core/metrics/__init__.py`
  - Re-exported new moments metrics.
- `core/api.py`
  - Re-exported new moments metrics and `auc`/`aumc`.
- `tests/test_moments_extended.py`
  - Added focused sandbox tests for CL, Vss, infusion correction, and VCLz.
- `core/scenarios/engines/simulation_manager_nl.py`
  - Added deprecated `A_unit` alias support for `A_out_unit`.
  - Added numeric/dimensionless time fallback `1.0` when NL time units cannot be inferred.
- `tests/test_grouping_regression.py`
  - Updated stale `_run_nl_grouped` fake signature to accept `return_mats` and `A_out_unit`.
- `core/ownSetting/units.py`
  - Treated numeric unit sentinels such as `1.0` as dimensionless-compatible.
  - Returned plain arrays for dimensionless canonical/output state units.
- `tests/test_nl_dose_events_u_dim.py`
  - Updated stale `Case` import to `core.scenarios.sweeps`.
  - Replaced obsolete `Case(id=...)` with `meta["case_id"]`.

## Tests Marked / Pytest Marker Strategy

- Repository policy says to prefer sandbox tests for agent environments.
- New tests in `tests/test_moments_extended.py` are marked `pytest.mark.sandbox`.
- Existing integration-like sandbox tests are run with:
  - `-m sandbox`
  - `-x` for broad follow-up runs to stop at the next unrelated failure.
- Requested broad command shape:
  - `python -m pytest tests core\llm\tests -m sandbox -vv -s --tb=short -x --basetemp=.pytest_tmp`

## Environment Commands That Work

From repository root:

```powershell
conda activate om_env
python -c "import sys; print(sys.executable)"
python -m pytest --version
python -m pytest tests/test_<target>.py -vv -s --tb=short --basetemp=.pytest_tmp
python -m pytest tests core\llm\tests -m sandbox -vv -s --tb=short -x --basetemp=.pytest_tmp
```

Working interpreter observed:

```text
C:\DESARROLLOYDATOS\Areas\Working\Python\om_env\python.exe
```

Pytest observed:

```text
pytest 9.0.3
```

## Known Command Pitfalls

- `conda run -n om_env ...` does not work in this shell. It reports:

```text
EnvironmentNameNotFound: Could not find conda environment: om_env
NoWritableEnvsDirError: No writeable envs directories configured.
```

- `conda activate om_env; python ...` does work and uses the expected `om_env` interpreter.
- Pytest cache writes may warn due to permission errors under `.pytest_cache`.
- Use `--basetemp=.pytest_tmp` to avoid the earlier Windows temp permission issue.

## Current Failing Test

Broad sandbox currently stops at:

```text
tests/test_return_mats_regression.py::test_nl_run_one_keeps_uniform_api_but_mats_is_none
```

## Exact Error Message

```text
TypeError: SimulationManagerNL.run_one() got an unexpected keyword argument 'return_mats'
```

Command used:

```powershell
conda activate om_env; python -m pytest tests core\llm\tests -m sandbox -vv -s --tb=short -x --basetemp=.pytest_tmp
```

Last broad run status before this stop:

```text
24 passed, 1 skipped, 5 deselected, then stopped at the failure above.
```

## Fixes Already Applied

- Resolved `/module-extend-python` and followed `.github/copilot-instructions.md`.
- Read source equation file:
  - `C:\DESARROLLOYDATOS\Areas\PublicacionesYCharlas\Revistas\CybSimMetrics\DesTeoricoGeneral\CybSimPKMetrics.md`
- Corrected `VCLz_moments()` to use:
  - no flip-flop: `Vz = CLz / lambda_z_EV`
  - flip-flop: `Vz = CLz / lambda_z_EV - F * dose_ev / cp_z0`
- Added explicit `bioavailability` parameter for the `F` term.
- Fixed NL `A_unit` alias handling.
- Fixed stale grouped NL test fake signature.
- Fixed scalar dimensionless unit compatibility for `1.0` unit metadata.
- Fixed stale `Case` import and constructor usage in `tests/test_nl_dose_events_u_dim.py`.
- Focused tests passed for:
  - `tests/test_canonical_units_followups.py`
  - `tests/test_grouping_regression.py`
  - `tests/test_input_compiler_and_state_jumps.py`
  - `tests/test_nl_dose_events_u_dim.py`
  - `tests/test_moments_extended.py` during broad run

## Next Recommended Step

Investigate `tests/test_return_mats_regression.py` and `core/scenarios/engines/simulation_manager_nl.py`.

Likely intended compatibility behavior:

- `SimulationManagerNL.run_one(..., return_mats=True)` should be accepted for uniform manager API compatibility.
- Since NL systems do not expose matrices, return a result whose `mats` attribute is `None`.
- This may require adding a `mats: Any = None` field to `SimResultNL` and accepting `return_mats` in `SimulationManagerNL.run_one`, `run`, and `run_many` without changing real NL simulation behavior.

Do not continue implementation until explicitly requested.
