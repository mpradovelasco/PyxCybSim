# Metrics and PKNCA bioavailability implementation history

Historical status: **partially superseded implementation record**  
Original implementation session: **2026-05-05**  
Archived: **2026-07-22**

This document preserves the durable rationale from the implementation note
`notes/dev-sessions/2026-05-05_metrics-pknca-bioavailability.md`. It is not a
current API reference. Current source and tests are authoritative.

## Implemented intent

The session established two boundaries that remain useful:

- Moment-based clearance applies bioavailability as
  `CL = F * Dose / AUC_inf`, while preserving units by treating `F` as a
  dimensionless scalar.
- Table-shaping and result-selection helpers for PKNCA can remain pure Python;
  starting or controlling R belongs to the runtime wrapper boundary.

The work also moved reusable column inference, route-table construction,
alignment checks, and metric selection out of notebooks and into
`core/models_r/pknca_wrapper.py`. This separation keeps canonical table
preparation testable without an R runtime.

## Current status and replacement

The clearance convention remains implemented by `CL_moments` in
`core/metrics/moments.py`, and the pure-Python helpers remain in
`core/models_r/pknca_wrapper.py` with exports from `core/models_r/__init__.py`.
Their current tests, signatures, and docstrings replace the session note as API
authority.

The historical `VCLz_moments` signature and its split
`bioavailability_iv`/`bioavailability` description are superseded. The current
function requires a keyword-only, externally justified `CLz` for the same
observable as both sampled profiles. Depot correction is expressed through
`depot_effective_dose`, `depot_shape`, `depot_eta`, `depot_t_abs`, and
`depot_t_lag`; it must not be documented from the old note.

Historical test counts and commands demonstrate only the 2026-05-05 checkout.
They are retained in the ignored source note and do not establish current
validation.

Current authoritative replacements:

- `core/metrics/moments.py`
- `core/models_r/pknca_wrapper.py`
- `core/models_r/__init__.py`
- `tests/test_moments_extended.py` and other current `test_moments_*` tests
- `tests/test_pknca_helpers.py` and other current PKNCA tests
- `doc/guia_prompt_files_copilot_codex.md` for the maintained workflow boundary
